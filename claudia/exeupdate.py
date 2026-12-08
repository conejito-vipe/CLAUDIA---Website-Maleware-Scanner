"""Programm-Update der gebauten Fassungen (Windows-Installer, Windows portabel, Mac-App).

Ablauf: passende Datei des Releases laden, gegen die veröffentlichte SHA-256 prüfen (GitHub-Prüfsumme der Datei oder SHA256SUMS.txt),
vorbereiten (Installer speichern bzw. ZIP neben den Programmordner entpacken), dann beenden. Ein kleines Hilfsskript wartet auf das Ende
des Programms, spielt die neue Fassung ein und startet CLAUDIA neu:
- Installer: Inno Setup still über die vorhandene Installation (gleiche AppId, gleicher Ordner; Inno rollt bei Fehlern selbst zurück).
- Portabel / Mac: Programmordner bzw. CLAUDIA.app wird zu "<name>.alt-<alte Version>" umbenannt, die neue Fassung an seine Stelle gesetzt;
  scheitert das, wird zurückbenannt. Der alte Stand wird beim nächsten Start der neuen Version entfernt.
Vor dem Beenden wird nichts am Programm verändert: scheitert Laden, Prüfung oder Entpacken, bleibt alles, wie es war.
Persönliche Daten (Verbindungen, Einstellungen, Berichte) liegen außerhalb des Programmordners und werden nie angefasst.
"""
from __future__ import annotations

import io
import json
import ntpath
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import zipfile
from typing import Any, Callable, Dict, Optional

from . import __version__, coreref, signatur

MAX_FILE = 400_000_000
PLAN_FILE = "exe_update.json"
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


class ExeUpdateError(Exception):
    pass


# ------------------------------------------------------------------------------------------------ Art der Fassung
def app_path(executable: Optional[str] = None, platform: Optional[str] = None) -> str:
    """Was ersetzt wird: unter Windows der Programmordner mit CLAUDIA.exe, auf dem Mac das Paket CLAUDIA.app."""
    exe = os.path.abspath(executable or sys.executable)
    if (platform or sys.platform) == "darwin":
        app = os.path.dirname(os.path.dirname(os.path.dirname(exe)))          # .../CLAUDIA.app/Contents/MacOS/CLAUDIA
        return app if app.lower().endswith(".app") else ""
    return os.path.dirname(exe)


def kind(frozen: Optional[bool] = None, platform: Optional[str] = None, executable: Optional[str] = None) -> str:
    """'setup' (vom Windows-Installer eingerichtet), 'portable' (Windows-Ordner), 'mac' (CLAUDIA.app) oder '' (Quelltext-Fassung)."""
    if not (getattr(sys, "frozen", False) if frozen is None else frozen):
        return ""
    plat = platform or sys.platform
    root = app_path(executable, plat)
    if not root:
        return ""
    if plat == "darwin":
        return "mac"
    if plat == "win32":
        try:
            if any(re.match(r"(?i)^unins\d{3}\.exe\Z", n) for n in os.listdir(root)):
                return "setup"
        except OSError:
            pass
        return "portable"
    return ""


def asset_name(k: str, version: str) -> str:
    return {"setup": "CLAUDIA-Setup-%s.exe", "portable": "CLAUDIA_v%s_Windows.zip", "mac": "CLAUDIA_v%s_Mac.zip"}.get(k, "") % version if k else ""


def pick_assets(data: Dict[str, Any], version: str, prefix: str) -> Dict[str, Dict[str, Any]]:
    """Dateien der gebauten Fassungen aus der Release-Antwort: {art: {name, url, size, sha256, sums_url, sig_url}}; nur Downloads dieses Projekts."""
    assets = [a for a in (data.get("assets") or []) if isinstance(a, dict) and str(a.get("browser_download_url") or "").startswith(prefix)]
    by = {str(a.get("name") or ""): a for a in assets}
    sums = str((by.get("SHA256SUMS.txt") or {}).get("browser_download_url") or "")
    out: Dict[str, Dict[str, Any]] = {}
    for k in ("setup", "portable", "mac"):
        n = asset_name(k, version)
        a = by.get(n)
        if not a:
            continue
        dig = str(a.get("digest") or "").lower()
        sha = dig[7:] if dig.startswith("sha256:") and SHA_RE.match(dig[7:]) else ""
        out[k] = {"name": n, "url": str(a["browser_download_url"]), "size": int(a.get("size") or 0), "sha256": sha, "sums_url": sums,
                  "sig_url": str((by.get(n + ".sig") or {}).get("browser_download_url") or "")}
    return out


def installable(info: Dict[str, Any], k: str) -> bool:
    a = (info.get("frozen_assets") or {}).get(k) or {}
    return bool(k and a.get("url") and (a.get("sha256") or a.get("sums_url")))


# ------------------------------------------------------------------------------------------------ Laden und prüfen
def expected_sha(a: Dict[str, Any], fetch: Callable[..., bytes]) -> str:
    if a.get("sha256"):
        return str(a["sha256"]).lower()
    if not a.get("sums_url"):
        raise ExeUpdateError("Für diese Datei ist keine Prüfsumme veröffentlicht. Bitte von der Release-Seite laden.")
    try:
        txt = fetch(a["sums_url"], 100_000, 30).decode("utf-8", "replace")
    except coreref.RefError as e:
        raise ExeUpdateError("Die Prüfsummenliste konnte nicht geladen werden: %s" % str(e)[:200])
    for line in txt.splitlines():
        parts = line.strip().split()
        if len(parts) == 2 and parts[1].lstrip("*") == a["name"] and SHA_RE.match(parts[0].lower()):
            return parts[0].lower()
    raise ExeUpdateError("In der Prüfsummenliste fehlt %s. Es wurde nichts verändert." % a["name"])


def download(a: Dict[str, Any], fetch: Callable[..., bytes]) -> bytes:
    want = expected_sha(a, fetch)
    try:
        data = fetch(a["url"], MAX_FILE, 600)
    except coreref.RefError as e:
        raise ExeUpdateError("Der Download ist gescheitert: %s" % str(e)[:200])
    got = coreref.sha256_hex(data)
    if got != want:
        raise ExeUpdateError("Die Prüfsumme des Downloads stimmt nicht (erwartet %s…, erhalten %s…). Es wurde nichts verändert." % (want[:16], got[:16]))
    if signatur.aktiv():
        if not str(a.get("sig_url") or ""):
            raise ExeUpdateError("Für diese Datei ist keine digitale Unterschrift veröffentlicht. Bitte von der Release-Seite laden.")
        try:
            sig = fetch(a["sig_url"], 4096, 30)
        except coreref.RefError as e:
            raise ExeUpdateError("Die Unterschrift konnte nicht geladen werden: %s" % str(e)[:200])
        if not signatur.verify("release", data, sig):
            raise ExeUpdateError("Die digitale Unterschrift stimmt nicht. Es wurde nichts verändert.")
    return data


def _safe_rel(name: str) -> Optional[str]:
    n = name.replace("\\", "/")
    if n.startswith("/") or re.match(r"^[A-Za-z]:", n):
        return None
    parts = [p for p in n.split("/") if p not in ("", ".")]
    return None if any(p == ".." for p in parts) else "/".join(parts)


def extract_windows(data: bytes, dest: str) -> str:
    """Entpackt das portable Windows-Paket nach dest. Rückgabe: Ordner, in dem CLAUDIA.exe liegt. Wirft ExeUpdateError."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise ExeUpdateError("Der Download ist keine gültige ZIP-Datei.")
    infos = [i for i in z.infolist() if not i.filename.endswith("/")]
    rels = [_safe_rel(i.filename) for i in infos]
    if any(r is None for r in rels):
        raise ExeUpdateError("Das Paket enthält unzulässige Pfade.")
    if sum(i.file_size for i in infos) > 2_000_000_000:
        raise ExeUpdateError("Das Paket ist ungewöhnlich groß entpackt.")
    exes = [r for r in rels if r and r.split("/")[-1].lower() == "claudia.exe" and r.count("/") <= 1]
    if not exes:
        raise ExeUpdateError("Im Paket fehlt CLAUDIA.exe.")
    base = os.path.abspath(dest)
    for i, rel in zip(infos, rels):
        target = os.path.abspath(os.path.join(base, rel))
        if os.path.commonpath([base, target]) != base:
            raise ExeUpdateError("Unzulässiger Zielpfad: %s" % rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with z.open(i) as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)
    sub = os.path.dirname(sorted(exes, key=len)[0])
    return os.path.join(base, sub) if sub else base


def extract_mac(zip_path: str, dest: str, runner: Callable[..., Any] = subprocess.run) -> str:
    """Entpackt das Mac-Paket mit ditto (erhält Verknüpfungen und Rechte im .app-Paket). Rückgabe: Pfad der neuen CLAUDIA.app."""
    r = runner(["/usr/bin/ditto", "-x", "-k", zip_path, dest], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    if getattr(r, "returncode", 1) != 0:
        raise ExeUpdateError("Das Mac-Paket ließ sich nicht entpacken.")
    app = os.path.join(dest, "CLAUDIA.app")
    if not os.path.isfile(os.path.join(app, "Contents", "MacOS", "CLAUDIA")):
        raise ExeUpdateError("Im Paket fehlt CLAUDIA.app.")
    return app


# ------------------------------------------------------------------------------------------------ Vorbereiten
def prepare(info: Dict[str, Any], k: str, data_dir: str, progress: Optional[Callable[[int, str], None]] = None,
            fetch: Optional[Callable[..., bytes]] = None, root: Optional[str] = None, current: str = __version__,
            runner: Callable[..., Any] = subprocess.run) -> Dict[str, Any]:
    """Lädt und prüft das Update und legt es bereit. Am laufenden Programm wird nichts verändert. Wirft nie.
    Rückgabe {'ok': True, 'plan': {...}} oder {'ok': False, 'error': '...'}."""
    from .appupdate import log_line, update_dir, vcmp, VERSION_RE
    fetch = fetch or coreref.fetch_bytes

    def step(p: int, t: str) -> None:
        log_line(data_dir, "[%3d %%] %s" % (p, t))
        if progress:
            progress(p, t)
    staging = ""
    try:
        version = str(info.get("version") or "")
        if not VERSION_RE.match(version) or vcmp(version, current) <= 0:
            raise ExeUpdateError("Keine neuere Version.")
        a = (info.get("frozen_assets") or {}).get(k) or {}
        if not installable(info, k):
            raise ExeUpdateError("Für diese Fassung gibt es im Release keine passende Datei. Bitte von der Release-Seite laden.")
        root = os.path.abspath(root or app_path())
        step(5, "Lade %s" % a["name"])
        data = download(a, fetch)
        step(60, "Prüfsumme stimmt, bereite die neue Fassung vor")
        upd = update_dir(data_dir)
        os.makedirs(upd, exist_ok=True)
        plan: Dict[str, Any] = {"kind": k, "root": root, "version": version, "old": current}
        if k == "setup":
            if data[:2] != b"MZ":
                raise ExeUpdateError("Der Download ist kein Windows-Programm.")
            path = os.path.join(upd, a["name"])
            with open(path, "wb") as fh:
                fh.write(data)
            plan["setup"] = path
        else:
            staging = os.path.join(os.path.dirname(root), ".%s.update-%s" % (os.path.basename(root), version))
            shutil.rmtree(staging, ignore_errors=True)
            try:
                os.makedirs(staging)
            except OSError as e:
                raise ExeUpdateError("Neben dem Programmordner kann nicht geschrieben werden (%s). Bitte von der Release-Seite laden." % e)
            if k == "portable":
                plan["new"] = extract_windows(data, staging)
            else:
                zp = os.path.join(upd, a["name"])
                with open(zp, "wb") as fh:
                    fh.write(data)
                plan["new"] = extract_mac(zp, staging, runner)
                os.remove(zp)
            plan["staging"] = staging
            plan["alt"] = "%s.alt-%s" % (root, current)
        with open(os.path.join(upd, PLAN_FILE), "w", encoding="utf-8") as fh:
            json.dump(plan, fh)
        step(95, "Bereit, CLAUDIA startet neu")
        return {"ok": True, "plan": plan}
    except (ExeUpdateError, coreref.RefError, OSError, ValueError) as e:
        if staging:
            shutil.rmtree(staging, ignore_errors=True)
        log_line(data_dir, "FEHLER: %s" % e)
        return {"ok": False, "error": str(e) or type(e).__name__}


# ------------------------------------------------------------------------------------------------ Hilfsskript und Neustart
def _cmd_q(p: str) -> str:
    """Pfad für eine .cmd-Datei: in Anführungszeichen, % verdoppelt (Windows-Pfade enthalten nie ")."""
    if '"' in p or "\n" in p or "\r" in p:
        raise ExeUpdateError("Unzulässiger Pfad.")
    return '"%s"' % p.replace("%", "%%")


def script(plan: Dict[str, Any], pid: int, log: str) -> str:
    """Text des Hilfsskripts (.cmd unter Windows, sh auf dem Mac)."""
    k, root = plan["kind"], plan["root"]
    if k == "mac":
        q = shlex.quote
        return "\n".join([
            "#!/bin/sh",
            "i=0; while kill -0 %d 2>/dev/null && [ $i -lt 120 ]; do sleep 0.5; i=$((i+1)); done; sleep 1" % pid,
            "if mv %s %s; then" % (q(root), q(plan["alt"])),
            "  if mv %s %s; then echo ok > %s; else mv %s %s; echo failed > %s; fi" % (q(plan["new"]), q(root), q(log), q(plan["alt"]), q(root), q(log)),
            "else echo failed > %s; fi" % q(log),
            "rm -rf %s" % q(plan["staging"]),
            "open %s" % q(root),
            'rm -f "$0"', ""])
    exe = ntpath.join(root, "CLAUDIA.exe")
    lines = ["@echo off", "chcp 65001 >nul", "set n=0",
             ":wait",
             'tasklist /FI "PID eq %d" /NH 2>nul | find /I "CLAUDIA" >nul || goto cont' % pid,
             "set /a n+=1", "if %n% geq 120 goto cont", "timeout /t 1 /nobreak >nul", "goto wait",
             ":cont", "timeout /t 2 /nobreak >nul"]
    if k == "setup":
        lines += ['%s /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=%s' % (_cmd_q(plan["setup"]), _cmd_q(log + ".setup")),
                  "echo %%errorlevel%% > %s" % _cmd_q(log),
                  "del %s >nul 2>&1" % _cmd_q(plan["setup"])]
    else:
        lines += ["set n=0",
                  ":ren1",
                  "move %s %s >nul 2>&1 && goto put" % (_cmd_q(root), _cmd_q(plan["alt"])),
                  "set /a n+=1", "if %n% geq 15 goto fail", "timeout /t 1 /nobreak >nul", "goto ren1",
                  ":put",
                  "move %s %s >nul 2>&1 && goto good" % (_cmd_q(plan["new"]), _cmd_q(root)),
                  "ren %s %s >nul 2>&1" % (_cmd_q(plan["alt"]), _cmd_q(ntpath.basename(root))),
                  ":fail", "echo failed > %s" % _cmd_q(log), "goto launch",
                  ":good", "echo ok > %s" % _cmd_q(log),
                  ":launch", "rd /s /q %s >nul 2>&1" % _cmd_q(plan["staging"])]
    lines += ["start \"\" %s" % _cmd_q(exe), '(goto) 2>nul & del "%~f0"', ""]
    return "\r\n".join(lines)


def restart(plan: Dict[str, Any], data_dir: str, popen: Callable[..., Any] = subprocess.Popen) -> Optional[int]:
    """Schreibt das Hilfsskript und startet es losgelöst. Danach muss sich das Programm beenden. Rückgabe: Prozessnummer oder None."""
    from .appupdate import update_dir
    upd = update_dir(data_dir)
    log = os.path.join(upd, "exe_update_ergebnis.txt")
    win = plan.get("kind") != "mac"
    try:
        os.makedirs(upd, exist_ok=True)
        text = script(plan, os.getpid(), log)
        fd, path = tempfile.mkstemp(prefix="claudia-update-", suffix=".cmd" if win else ".sh", dir=upd)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        if win:
            flags = 0x00000008 | 0x00000200 | 0x08000000                           # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
            p = popen(["cmd", "/d", "/c", path], cwd=upd, creationflags=flags, close_fds=True,
                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.chmod(path, 0o700)
            p = popen(["/bin/sh", path], cwd=upd, start_new_session=True, close_fds=True,
                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return p.pid
    except (OSError, ExeUpdateError):
        return None


def cleanup(data_dir: str, current: str = __version__) -> str:
    """Beim Start: lief ein Update dieser Fassung erfolgreich (laufende Version = Zielversion), wird der alte Stand (.alt-…) entfernt.
    Gelöscht wird nur der im Plan genannte Ordner und nur, wenn er neben dem Programm liegt und richtig benannt ist. Rückgabe: entfernter Pfad oder ''."""
    from .appupdate import update_dir
    pf = os.path.join(update_dir(data_dir), PLAN_FILE)
    try:
        with open(pf, encoding="utf-8") as fh:
            plan = json.load(fh)
    except (OSError, ValueError):
        return ""
    if not isinstance(plan, dict) or str(plan.get("version")) != current:
        return ""
    removed = ""
    root, alt = str(plan.get("root") or ""), str(plan.get("alt") or "")
    if root and alt and os.path.dirname(alt) == os.path.dirname(root) and os.path.basename(alt).startswith(os.path.basename(root) + ".alt-") \
            and os.path.isdir(alt) and not os.path.islink(alt):
        shutil.rmtree(alt, ignore_errors=True)
        removed = alt
    try:
        os.remove(pf)
    except OSError:
        pass
    return removed
