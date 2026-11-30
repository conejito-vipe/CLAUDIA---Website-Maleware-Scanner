"""Wo CLAUDIA auf dem PC Dateien ablegt (wie CONEJITO und CLAUDIOS):

- Einstellungen, Verbindungen, Berichte (persönlich, wandern mit dem Benutzerprofil): Windows %APPDATA%\\CLAUDIA (server.data_dir)
- Protokolle, Zwischenspeicher, Sperrdatei (nur dieser PC, jederzeit neu erzeugbar): Windows %LOCALAPPDATA%\\CLAUDIA

Mac: ~/Library/Logs/CLAUDIA und ~/Library/Caches/CLAUDIA. Linux: ~/.cache/claudia.
Für Tests: CLAUDIA_LOCAL_DIR, sonst bei gesetztem CLAUDIA_HOME dessen Unterordner 'local' (nie das echte Benutzerprofil)."""
from __future__ import annotations

import os
import shutil
import sys

LOG_NAME = "claudia.log"


def local_dir() -> str:
    env = os.environ.get("CLAUDIA_LOCAL_DIR")
    if env:
        return env
    home_env = os.environ.get("CLAUDIA_HOME")
    if home_env:
        return os.path.join(home_env, "local")
    home = os.path.expanduser("~")
    if os.name == "nt":
        return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local"), "CLAUDIA")
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Caches", "CLAUDIA")
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.join(home, ".cache"), "claudia")


def logs_dir() -> str:
    env = os.environ.get("CLAUDIA_LOG_DIR")
    if env:
        return env
    if sys.platform == "darwin" and not os.environ.get("CLAUDIA_HOME") and not os.environ.get("CLAUDIA_LOCAL_DIR"):
        return os.path.join(os.path.expanduser("~"), "Library", "Logs", "CLAUDIA")
    return os.path.join(local_dir(), "Protokolle")


def cache_dir() -> str:
    env = os.environ.get("CLAUDIA_CACHE")
    if env:
        return env
    return os.path.join(local_dir(), "cache")


def legacy_dirs(data_dir: str) -> dict:
    """Frühere Orte (bis 3.1.3) im persönlichen Ordner: Protokolle und Zwischenspeicher."""
    return {"logs": os.path.join(data_dir, "protokoll"), "cache": os.path.join(data_dir, "cache")}


def migrate(data_dir: str) -> list:
    """Einmalig: Protokolle aus dem alten Ort übernehmen, alten Zwischenspeicher löschen (lädt bei Bedarf neu). Fehler werden still übergangen."""
    done = []
    old = legacy_dirs(data_dir)
    if os.path.abspath(old["logs"]) != os.path.abspath(logs_dir()) and os.path.isdir(old["logs"]) and not os.path.islink(old["logs"]):
        try:
            os.makedirs(logs_dir(), exist_ok=True)
            for n in os.listdir(old["logs"]):
                src, dst = os.path.join(old["logs"], n), os.path.join(logs_dir(), n)
                if os.path.isfile(src) and not os.path.exists(dst):
                    shutil.move(src, dst)
            shutil.rmtree(old["logs"], ignore_errors=True)
            done.append("logs")
        except OSError:
            pass
    if os.path.abspath(old["cache"]) != os.path.abspath(cache_dir()) and os.path.isdir(old["cache"]) and not os.path.islink(old["cache"]):
        shutil.rmtree(old["cache"], ignore_errors=True)
        if not os.path.exists(old["cache"]):
            done.append("cache")
    return done
