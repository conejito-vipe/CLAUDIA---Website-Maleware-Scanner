"""Programmprotokoll und Absturz-Spur der gebauten Programmdatei (aus CLAUDIA installer/exe_main.py und CLAUDIOS core/crashlog.py).

Ohne Konsole (PyInstaller --windowed) gibt es keine Standardausgabe. open_streams() leitet Ausgabe, Warnungen und harte Abstürze (faulthandler)
in logs_dir/programm.log; über MAX_BYTES wird die Datei zu programm.alt.log (die vorige alte wird ersetzt). Geschrieben werden nur Datei- und
Funktionsnamen, keine Werte. Für den Selbsttest im Build-Workflow lenkt <PRÄFIX>_SELFTEST_OUT die Ausgabe in eine Datei."""
from __future__ import annotations

import datetime
import os
import platform
import sys
from typing import Any, Optional, TextIO

from ..app import AppInfo
from . import paths

MAX_BYTES = 2 * 1024 * 1024


def open_log(app: AppInfo) -> TextIO:
    path = paths.log_file(app)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        if os.path.getsize(path) > MAX_BYTES:
            os.replace(path, path[:-4] + ".alt.log")
    except OSError:
        pass
    f = open(path, "a", encoding="utf-8", errors="replace", buffering=1)
    f.write("\n===== %s %s | %s | %s | Python %s | %s =====\n" % (
        app.name, app.version, datetime.datetime.now().isoformat(timespec="seconds"), platform.platform(), platform.python_version(),
        " ".join(sys.argv[1:]) or "-"))
    return f


def open_streams(app: AppInfo) -> Optional[TextIO]:
    """Fehlende Standardausgaben ersetzen (Programmprotokoll, sonst ins Leere). Rückgabe: geöffnete Protokolldatei oder None."""
    out = app.env("SELFTEST_OUT")
    if out and "--selftest" in sys.argv:
        try:
            sys.stdout = sys.stderr = open(out, "w", encoding="utf-8")
            return None
        except OSError:
            pass
    if getattr(sys, "stdout", None) is not None and getattr(sys, "stderr", None) is not None:
        return None
    try:
        log: Optional[TextIO] = open_log(app)
    except OSError:
        log = None
    for name in ("stdout", "stderr"):
        if getattr(sys, name, None) is None:
            try:
                setattr(sys, name, log or open(os.devnull, "w", encoding="utf-8"))
            except OSError:
                pass
    if log is not None:
        try:
            import faulthandler
            faulthandler.enable(log, all_threads=True)
        except Exception:                                # noqa: BLE001
            pass
        try:
            import logging
            logging.basicConfig(level=logging.WARNING, stream=log, format="%(asctime)s %(name)s %(levelname)s: %(message)s")
        except Exception:                                # noqa: BLE001
            pass
    return log


def tail(app: AppInfo, max_chars: int = 20000) -> str:
    """Letzte Zeilen des Programmprotokolls (für das Support-Paket)."""
    try:
        with open(paths.log_file(app), "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()[-max_chars:]
    except OSError:
        return ""


def hard_exit(rc: Any) -> None:
    """Gebaute Programmdatei: Prozess sicher beenden, auch wenn noch ein Hintergrundfaden hängt (sonst bleibt sie unsichtbar im Speicher)."""
    for st in (sys.stdout, sys.stderr):
        try:
            st.flush()
        except Exception:                                # noqa: BLE001
            pass
    os._exit(int(rc or 0))
