"""Ordner auf dem PC (gleich in allen Programmen):

- roaming_dir: Einstellungen, Verbindungen, Profile (persönlich, wandern mit dem Benutzerprofil)
  Windows %APPDATA%\\<Name>, Mac ~/Library/Application Support/<Name>, Linux ~/.<slug>
- local_dir: Protokolle, Zwischenspeicher, Sperrdatei (nur dieser PC, jederzeit neu erzeugbar)
  Windows %LOCALAPPDATA%\\<Name>, Mac ~/Library/Caches/<Name>, Linux ~/.cache/<slug>
- logs_dir: local_dir/Protokolle (Mac: ~/Library/Logs/<Name>)
- cache_dir: local_dir/cache

Tests: <PRÄFIX>_HOME lenkt roaming um, <PRÄFIX>_LOCAL_DIR / _LOG_DIR / _CACHE einzeln; ist nur _HOME gesetzt, liegt local in dessen Unterordner
'local' (nie das echte Benutzerprofil)."""
from __future__ import annotations

import os
import shutil
import sys
from typing import Dict, List

from ..app import AppInfo

LOG_NAME = "programm.log"


def roaming_dir(app: AppInfo) -> str:
    env = app.env("HOME")
    if env:
        return env
    home = os.path.expanduser("~")
    if os.name == "nt":
        return os.path.join(os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming"), app.name)
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Application Support", app.name)
    return os.path.join(home, "." + app.slug)


def local_dir(app: AppInfo) -> str:
    env = app.env("LOCAL_DIR")
    if env:
        return env
    if app.env("HOME"):
        return os.path.join(app.env("HOME") or "", "local")
    home = os.path.expanduser("~")
    if os.name == "nt":
        return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local"), app.name)
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Caches", app.name)
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(home, ".cache"), app.slug)


def logs_dir(app: AppInfo) -> str:
    env = app.env("LOG_DIR")
    if env:
        return env
    if sys.platform == "darwin" and not app.env("HOME") and not app.env("LOCAL_DIR"):
        return os.path.join(os.path.expanduser("~"), "Library", "Logs", app.name)
    return os.path.join(local_dir(app), "Protokolle")


def cache_dir(app: AppInfo) -> str:
    return app.env("CACHE") or os.path.join(local_dir(app), "cache")


def log_file(app: AppInfo) -> str:
    return os.path.join(logs_dir(app), LOG_NAME)


def migrate(app: AppInfo, legacy: Dict[str, str]) -> List[str]:
    """Einmalig alte Orte übernehmen: legacy = {"logs": alter Protokollordner, "cache": alter Zwischenspeicher}.
    Protokolle werden verschoben (vorhandene neue nie überschrieben), alter Zwischenspeicher gelöscht. Verweise (Symlinks) werden nie angefasst."""
    done: List[str] = []
    old_logs = legacy.get("logs") or ""
    if old_logs and os.path.isdir(old_logs) and not os.path.islink(old_logs) and os.path.abspath(old_logs) != os.path.abspath(logs_dir(app)):
        try:
            os.makedirs(logs_dir(app), exist_ok=True)
            for n in os.listdir(old_logs):
                src, dst = os.path.join(old_logs, n), os.path.join(logs_dir(app), n)
                if os.path.isfile(src) and not os.path.islink(src) and not os.path.exists(dst):
                    shutil.move(src, dst)
            shutil.rmtree(old_logs, ignore_errors=True)
            done.append("logs")
        except OSError:
            pass
    old_cache = legacy.get("cache") or ""
    if old_cache and os.path.isdir(old_cache) and not os.path.islink(old_cache) and os.path.abspath(old_cache) != os.path.abspath(cache_dir(app)):
        shutil.rmtree(old_cache, ignore_errors=True)
        if not os.path.exists(old_cache):
            done.append("cache")
    return done
