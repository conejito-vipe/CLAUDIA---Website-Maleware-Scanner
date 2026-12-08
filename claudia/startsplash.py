"""Startbildschirm der Programmdatei (Windows): Anschluss an conejito_fw.ui_splash (Microsoft-365-Stil mit abgerundeten Ecken und weichem
Schatten, gezeichnet mit Pillow, gezeigt als Layered Window in einem eigenen Faden). Kein tkinter mehr: In 3.1.4 gaben fremde Fäden
Tcl-Objekte des alten Startbilds frei und CLAUDIA stürzte beim Verbinden ab (0x80000003).

Farben kommen aus claudia/web/custom.css (Programmfarben), nicht aus dem Framework. Erscheint sofort beim Start, bleibt mindestens MIN_SECONDS sichtbar,
bis das Programmfenster geladen ist. Ein Fehler hier stört den Start nie: ohne Pillow, ohne custom.css oder ohne Farben gibt es einfach keinen
Startbildschirm, der Grund steht im Programmprotokoll."""
from __future__ import annotations

import os
import sys
from typing import Any, Dict, Optional

MIN_SECONDS = 2.0          # so lange mindestens sichtbar
MAX_SECONDS = 90.0         # Notausstieg im Framework-Baustein (SplashWindow.max_seconds)

_current: Optional[Any] = None


CUSTOM_CSS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "custom.css")


def theme() -> Dict[str, str]:
    """Farben des Startbilds aus der custom.css von CLAUDIA (--splash-*, --splash-accent)."""
    from conejito_fw.ui_splash import render
    with open(CUSTOM_CSS, encoding="utf-8") as fh:
        return render.theme_from_css(fh.read())


def logo_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "claudia_logo.png")


def wanted() -> bool:
    """Nur in der Programmdatei unter Windows, nicht beim Selbsttest und nicht, wenn schon ein Startfenster (Launcher) da ist."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return False
    if os.environ.get("CLAUDIA_NO_SPLASH"):
        return False
    args = sys.argv[1:]
    return "--selftest" not in args and "--parent-pid" not in args


def start() -> Optional[Any]:
    global _current
    if _current is not None or not wanted():
        return _current
    try:
        from conejito_fw import ui_splash
        from . import APP_NAME
        _current = ui_splash.start(theme(), APP_NAME, logo_path(), MIN_SECONDS)
        if _current is not None:
            _current.status("Programm wird gestartet ...")
        if _current is None or ui_splash.reason():
            sys.stderr.write("Startbildschirm nicht möglich (%s)\n" % (ui_splash.reason() or "unbekannt"))
    except Exception as e:                                       # noqa: BLE001  (der Start darf nie an der Anzeige scheitern)
        sys.stderr.write("Startbildschirm nicht möglich (%s: %s)\n" % (type(e).__name__, e))
        _current = None
    return _current


def status(text: str) -> None:
    if _current is not None:
        _current.status(text)


def done() -> None:
    """Das Programmfenster ist geladen (oder der Start endet): der Startbildschirm schließt sich, sobald die Mindestzeit um ist."""
    if _current is not None:
        _current.done()
