"""Deinstallation: im Programm und über Windows entfernen dasselbe (aus CLAUDIA 3.1.4).

- lokale Daten (Protokolle, Zwischenspeicher, Sperrdatei): vorausgewählt
- persönliche Daten (app.personal_files im Roaming-Ordner): nur angehakt, nie vorausgewählt
- Programm: über den Deinstaller des Setups (unins000.exe, still), zuletzt

Die Liste (plan) entsteht nur aus selbst berechneten Pfaden; die Oberfläche schickt nur Kennungen. validate() lehnt Unbekanntes, Verweise und
Pfade außerhalb der erlaubten Ordner ab. Gelöscht wird nach dem Beenden durch ein sichtbares Skript (.cmd bzw. .sh), weil Windows laufende
Dateien nicht löschen kann. Das Setup-Gegenstück steht in setup/template.iss ([UninstallDelete] und CurUninstallStepChanged)."""
from __future__ import annotations

import os
import re
import tempfile
from typing import Any, Dict, List, Optional

from ..app import AppInfo
from . import paths
from .instance import LOCK_NAME

MAX_WALK = 50_000


def _size(path: str) -> Dict[str, int]:
    files = size = 0
    if os.path.isfile(path):
        return {"files": 1, "bytes": os.path.getsize(path)}
    for root, _dirs, fs in os.walk(path):
        for f in fs:
            files += 1
            try:
                size += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
            if files > MAX_WALK:
                return {"files": files, "bytes": size}
    return {"files": files, "bytes": size}


def setup_uninstaller(root: str) -> str:
    try:
        names = sorted(n for n in os.listdir(root) if re.match(r"(?i)^unins\d{3}\.exe\Z", n))
    except OSError:
        return ""
    return os.path.join(root, names[0]) if names else ""


def plan(app: AppInfo, root: str) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []

    def add(iid: str, label: str, path: str, why: str, default: bool, kind: str = "dir", personal: bool = False) -> None:
        ex = os.path.exists(path)
        it = {"id": iid, "label": label, "path": path, "why": why, "default": default and ex, "exists": ex, "personal": personal, "kind": kind}
        it.update(_size(path) if ex else {"files": 0, "bytes": 0})
        items.append(it)

    add("cache", "Zwischenspeicher", paths.cache_dir(app), "Wird bei Bedarf neu geladen.", True)
    add("logs", "Programmprotokolle", paths.logs_dir(app), "Protokolle für die Fehlersuche. Sie enthalten keine Passwörter.", True)
    add("lock", "Sperrdatei gegen den Doppelstart", os.path.join(paths.local_dir(app), LOCK_NAME), "Wird beim nächsten Start neu angelegt.", True, "file")
    for i, name in enumerate(app.personal_files):
        p = os.path.join(paths.roaming_dir(app), name)
        add("personal%d" % i, name, p, "Deine Daten. Nur entfernen, wenn du das Programm nicht mehr nutzen willst.", False, "dir" if os.path.isdir(p) else "file", True)
    unins = setup_uninstaller(root)
    if unins:
        add("setup", "Programm (über die Windows-Deinstallation)", unins,
            "Entfernt das Programm, die Verknüpfungen und den Eintrag unter Windows 'Apps'. Dasselbe passiert bei der Deinstallation über Windows.", True, "setup")
    return items


def _plain(path: str) -> bool:
    return not os.path.islink(path)


def validate(app: AppInfo, items: List[Dict[str, Any]], ids: List[str], root: str) -> List[Dict[str, Any]]:
    by_id = {i["id"]: i for i in items}
    inside = [os.path.abspath(p) for p in (root, paths.roaming_dir(app), paths.local_dir(app), paths.logs_dir(app))]
    chosen = []
    for iid in ids:
        it = by_id.get(str(iid))
        if not it:
            raise ValueError("Unbekannter Eintrag: %s" % str(iid)[:40])
        p = it["path"]
        if re.search(r'["\n\r\x00%]', p) or len(p) < 8 or os.path.dirname(p) == p:
            raise ValueError("Unsicherer Pfad: %s" % p[:80])
        if it["exists"] and not _plain(p):
            raise ValueError("Der Pfad ist ein Verweis und wird nicht gelöscht: %s" % p)
        ap = os.path.normcase(os.path.abspath(p))
        if not any(ap == os.path.normcase(b) or ap.startswith(os.path.normcase(b) + os.sep) for b in inside):
            raise ValueError("Pfad liegt außerhalb der erlaubten Ordner: %s" % p[:80])
        if it["exists"]:
            chosen.append(it)
    chosen.sort(key=lambda i: i["kind"] == "setup")
    return chosen


def build_script(app: AppInfo, items: List[Dict[str, Any]], pids: List[int], windows: Optional[bool] = None) -> str:
    win = (os.name == "nt") if windows is None else windows
    pids = [int(p) for p in pids if int(p) > 0]
    if win:
        L = ["@echo off", "chcp 65001 >nul", "title %s deinstallieren" % app.name, 'cd /d "%TEMP%"', "echo.",
             "echo  %s wird deinstalliert. Dieses Fenster zeigt jeden Schritt." % app.name, "echo."]
        for p in pids:
            L += [":w%d" % p, 'tasklist /fi "PID eq %d" 2>nul | find "%d" >nul' % (p, p), "if not errorlevel 1 (timeout /t 1 /nobreak >nul & goto w%d)" % p]
        for i in items:
            q = '"%s"' % i["path"]
            if i["kind"] == "setup":
                L += ["echo  Entferne das Programm (Windows-Deinstallation) ...", 'start "" /wait %s /SILENT /SUPPRESSMSGBOXES /NORESTART' % q,
                      "if exist %s (echo    FEHLER: bitte unter Windows Einstellungen - Apps deinstallieren) else (echo    erledigt)" % q]
                continue
            L.append("echo  Entferne: %s" % re.sub(r"[&|<>^%]", "", i["label"]))
            L.append(("del /f /q %s 2>nul" % q) if i["kind"] == "file" else ("rmdir /s /q %s 2>nul" % q))
            L.append("if exist %s (echo    FEHLER: bitte von Hand loeschen: %s) else (echo    erledigt)" % (q, i["path"]))
        L += ['rmdir "%s" 2>nul' % paths.roaming_dir(app), 'rmdir "%s" 2>nul' % paths.local_dir(app), "echo.",
              "echo  Fertig. Mit einer beliebigen Taste schliessen.", "pause >nul", '(goto) 2>nul & del "%~f0"']
        return "\r\n".join(L) + "\r\n"
    import shlex
    L = ["#!/bin/sh", 'cd "${TMPDIR:-/tmp}"', "echo %s" % shlex.quote("%s wird deinstalliert." % app.name)]
    for p in pids:
        L.append("while kill -0 %d 2>/dev/null; do sleep 1; done" % p)
    for i in items:
        if i["kind"] == "setup":
            continue
        L.append("echo %s" % shlex.quote("Entferne: " + i["label"]))
        L.append("rm -rf -- %s" % shlex.quote(i["path"]))
    L += ["rmdir %s 2>/dev/null" % shlex.quote(paths.roaming_dir(app)), "rmdir %s 2>/dev/null" % shlex.quote(paths.local_dir(app)), 'rm -f -- "$0"']
    return "\n".join(L) + "\n"


def write_script(app: AppInfo, items: List[Dict[str, Any]], pids: List[int]) -> str:
    win = os.name == "nt"
    fd, path = tempfile.mkstemp(prefix="%s-deinstallation-" % app.slug, suffix=".cmd" if win else ".sh")
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
        fh.write(build_script(app, items, pids))
    if not win:
        os.chmod(path, 0o700)
    return path


def launch(script: str) -> None:
    import subprocess
    if os.name == "nt":
        subprocess.Popen(["cmd", "/c", script], creationflags=0x00000010, cwd=tempfile.gettempdir(), close_fds=True)
    else:
        subprocess.Popen(["/bin/sh", script], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, cwd=tempfile.gettempdir())
