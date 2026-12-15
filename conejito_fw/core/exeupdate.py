"""Programm-Update der gebauten Fassungen (aus CLAUDIA 3.1.5): Windows-Installer, Windows portabel, Mac-App.

kind(name)                     -> 'setup' | 'portable' | 'mac' | ''  (Quelltext-Fassung)
asset_name(name, kind, v)      -> Dateiname im Release (wie conejito_fw_release/release_tools.KINDS)
prepare(info, name, kind, d)   -> lädt über update.download_verified (SHA256SUMS.txt, optional .sig), legt bereit; am laufenden Programm
                                  ändert sich nichts. {'ok': True, 'plan': {...}} oder {'ok': False, 'error': ...}
restart(plan, d)               -> schreibt das Hilfsskript und startet es losgelöst; danach muss sich das Programm beenden.
cleanup(d, version)            -> beim Start: alten Stand eines erfolgreichen Updates entfernen (nur den im Plan genannten Ordner).

Ablauf nach dem Beenden: Setup still über die vorhandene Installation (Inno rollt selbst zurück) bzw. Ordner/.app umbenennen zu
"<name>.alt-<alt>", neue Fassung einsetzen, bei Fehler zurückbenennen; dann neu starten."""
from __future__ import annotations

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

from . import update

PLAN_FILE = "exe_update.json"


class ExeUpdateError(Exception):
    pass


def app_path(executable: Optional[str] = None, platform: Optional[str] = None) -> str:
    exe = os.path.abspath(executable or sys.executable)
    if (platform or sys.platform) == "darwin":
        app = os.path.dirname(os.path.dirname(os.path.dirname(exe)))
        return app if app.lower().endswith(".app") else ""
    return os.path.dirname(exe)


def kind(frozen: Optional[bool] = None, platform: Optional[str] = None, executable: Optional[str] = None) -> str:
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


def asset_name(name: str, k: str, version: str) -> str:
    pat = {"setup": "{n}-Setup-{v}.exe", "portable": "{n}_v{v}_Windows.zip", "mac": "{n}_v{v}_Mac.zip"}.get(k, "")
    return pat.format(n=name, v=version) if pat else ""


def installable(info: Dict[str, Any], name: str, k: str) -> bool:
    assets = info.get("assets") or {}
    n = asset_name(name, k, str(info.get("latest") or ""))
    return bool(k and info.get("newer") and n in assets and "SHA256SUMS.txt" in assets)


def _safe_rel(n: str) -> Optional[str]:
    n = n.replace("\\", "/")
    if n.startswith("/") or re.match(r"^[A-Za-z]:", n):
        return None
    parts = [p for p in n.split("/") if p not in ("", ".")]
    return None if any(p == ".." for p in parts) else "/".join(parts)


def extract_windows(zip_path: str, dest: str, exe: str) -> str:
    """Entpackt das portable Paket; Rückgabe: Ordner mit <exe>. Pfade nach außen und fehlende exe werden abgelehnt."""
    try:
        z = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile:
        raise ExeUpdateError("Der Download ist keine gültige ZIP-Datei.") from None
    with z:
        infos = [i for i in z.infolist() if not i.filename.endswith("/")]
        rels = [_safe_rel(i.filename) for i in infos]
        if any(r is None for r in rels):
            raise ExeUpdateError("Das Paket enthält unzulässige Pfade.")
        if sum(i.file_size for i in infos) > 2_000_000_000:
            raise ExeUpdateError("Das Paket ist ungewöhnlich groß entpackt.")
        exes = [r for r in rels if r and r.split("/")[-1].lower() == exe.lower() and r.count("/") <= 1]
        if not exes:
            raise ExeUpdateError("Im Paket fehlt %s." % exe)
        base = os.path.abspath(dest)
        for i, rel in zip(infos, rels, strict=True):
            target = os.path.abspath(os.path.join(base, rel))
            if os.path.commonpath([base, target]) != base:
                raise ExeUpdateError("Unzulässiger Zielpfad: %s" % rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(i) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)
    sub = os.path.dirname(min(exes, key=len))
    return os.path.join(base, sub) if sub else base


def extract_mac(zip_path: str, dest: str, name: str, runner: Callable[..., Any] = subprocess.run) -> str:
    r = runner(["/usr/bin/ditto", "-x", "-k", zip_path, dest], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
    if getattr(r, "returncode", 1) != 0:
        raise ExeUpdateError("Das Mac-Paket ließ sich nicht entpacken.")
    app = os.path.join(dest, name + ".app")
    if not os.path.isfile(os.path.join(app, "Contents", "MacOS", name)):
        raise ExeUpdateError("Im Paket fehlt %s.app." % name)
    return app


def prepare(info: Dict[str, Any], name: str, k: str, data_dir: str, root: Optional[str] = None, verify_sig=None,
            download: Callable[..., str] = update.download_verified, runner: Callable[..., Any] = subprocess.run) -> Dict[str, Any]:
    staging, tmp = "", ""
    try:
        version, current = str(info.get("latest") or ""), str(info.get("current") or "")
        if not installable(info, name, k):
            raise ExeUpdateError("Für diese Fassung gibt es im Release keine passende Datei. Bitte von der Release-Seite laden.")
        root = os.path.abspath(root or app_path())
        upd = os.path.join(data_dir, "update")
        os.makedirs(upd, exist_ok=True)
        tmp = download(info, asset_name(name, k, version), upd, verify_sig)
        plan: Dict[str, Any] = {"kind": k, "name": name, "root": root, "version": version, "old": current}
        if k == "setup":
            with open(tmp, "rb") as fh:
                if fh.read(2) != b"MZ":
                    raise ExeUpdateError("Der Download ist kein Windows-Programm.")
            plan["setup"], tmp = tmp, ""
        else:
            staging = os.path.join(os.path.dirname(root), ".%s.update-%s" % (os.path.basename(root), version))
            shutil.rmtree(staging, ignore_errors=True)
            try:
                os.makedirs(staging)
            except OSError as e:
                raise ExeUpdateError("Neben dem Programmordner kann nicht geschrieben werden (%s). Bitte von der Release-Seite laden." % e) from e
            plan["new"] = extract_windows(tmp, staging, name + ".exe") if k == "portable" else extract_mac(tmp, staging, name, runner)
            plan["staging"], plan["alt"] = staging, "%s.alt-%s" % (root, current)
        with open(os.path.join(upd, PLAN_FILE), "w", encoding="utf-8") as fh:
            json.dump(plan, fh)
        return {"ok": True, "plan": plan}
    except (ExeUpdateError, update.UpdateError, OSError, ValueError) as e:
        if staging:
            shutil.rmtree(staging, ignore_errors=True)
        return {"ok": False, "error": str(e) or type(e).__name__}
    finally:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass


def _cmd_q(p: str) -> str:
    if '"' in p or "\n" in p or "\r" in p:
        raise ExeUpdateError("Unzulässiger Pfad.")
    return '"%s"' % p.replace("%", "%%")


def script(plan: Dict[str, Any], pid: int, log: str) -> str:
    k, root, name = plan["kind"], plan["root"], plan["name"]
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
    exe = ntpath.join(root, name + ".exe")
    lines = ["@echo off", "chcp 65001 >nul", "set n=0", ":wait",
             'tasklist /FI "PID eq %d" /NH 2>nul | find /I %s >nul || goto cont' % (pid, _cmd_q(name)),
             "set /a n+=1", "if %n% geq 120 goto cont", "timeout /t 1 /nobreak >nul", "goto wait",
             ":cont", "timeout /t 2 /nobreak >nul"]
    if k == "setup":
        # Der Installer ersetzt CLAUDIA.exe nur, wenn Windows die Datei freigibt. Deshalb wird gewartet, bis ein Verschieben
        # (und Zurückverschieben) der Programmdatei klappt; gelingt das nicht, startet das alte Programm und der Installer läuft nicht.
        exe_q = _cmd_q(exe)
        lines += ["set n=0", ":lock",
                  "move /y %s %s >nul 2>&1 && move /y %s %s >nul 2>&1 && goto free" % (exe_q, _cmd_q(exe + ".sperre"), _cmd_q(exe + ".sperre"), exe_q),
                  "set /a n+=1", "if %n% geq 60 goto stuck", "timeout /t 1 /nobreak >nul", "goto lock",
                  ":free", "%s /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=%s" % (_cmd_q(plan["setup"]), _cmd_q(log + ".setup")),
                  "echo %%errorlevel%% > %s" % _cmd_q(log), "del %s >nul 2>&1" % _cmd_q(plan["setup"]), "goto launch",
                  ":stuck", "echo gesperrt > %s" % _cmd_q(log), "del %s >nul 2>&1" % _cmd_q(plan["setup"]),
                  ":launch"]
    else:
        lines += ["set n=0", ":ren1",
                  "move %s %s >nul 2>&1 && goto put" % (_cmd_q(root), _cmd_q(plan["alt"])),
                  "set /a n+=1", "if %n% geq 15 goto fail", "timeout /t 1 /nobreak >nul", "goto ren1",
                  ":put", "move %s %s >nul 2>&1 && goto good" % (_cmd_q(plan["new"]), _cmd_q(root)),
                  "ren %s %s >nul 2>&1" % (_cmd_q(plan["alt"]), _cmd_q(ntpath.basename(root))),
                  ":fail", "echo failed > %s" % _cmd_q(log), "goto launch",
                  ":good", "echo ok > %s" % _cmd_q(log),
                  ":launch", "rd /s /q %s >nul 2>&1" % _cmd_q(plan["staging"])]
    lines += ['start "" %s' % _cmd_q(exe), '(goto) 2>nul & del "%~f0"', ""]
    return "\r\n".join(lines)


def restart(plan: Dict[str, Any], data_dir: str, popen: Callable[..., Any] = subprocess.Popen) -> Optional[int]:
    upd = os.path.join(data_dir, "update")
    win = plan.get("kind") != "mac"
    try:
        os.makedirs(upd, exist_ok=True)
        text = script(plan, os.getpid(), os.path.join(upd, "exe_update_result.txt"))
        fd, path = tempfile.mkstemp(prefix="update-", suffix=".cmd" if win else ".sh", dir=upd)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        if win:
            p = popen(["cmd", "/d", "/c", path], cwd=upd, creationflags=0x00000008 | 0x00000200 | 0x08000000, close_fds=True,
                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.chmod(path, 0o700)
            p = popen(["/bin/sh", path], cwd=upd, start_new_session=True, close_fds=True,
                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return p.pid
    except (OSError, ExeUpdateError):
        return None


def cleanup(data_dir: str, current: str) -> str:
    pf = os.path.join(data_dir, "update", PLAN_FILE)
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
