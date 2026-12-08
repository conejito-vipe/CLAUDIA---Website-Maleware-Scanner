"""Startbild der gebauten Programme (exe) im Stil des Microsoft-365-Startfensters, ohne Qt und ohne tkinter.

  render.py   zeichnet das Bild mit Pillow (Farben nur aus dem Projekt: app.toml [theme], Schlüssel render.KEYS)
  win.py      zeigt es unter Windows als Layered Window in einem eigenen Faden

start(theme, name, logo) gibt das laufende Startbild zurück oder None (nicht Windows, Pillow fehlt, Farben fehlen); status(text) und done()
sind ohne laufendes Startbild wirkungslos. Ein Fehler hier stört den Programmstart nie, der Grund steht in .failed bzw. im Rückgabewert von reason()."""
from __future__ import annotations

import sys
from typing import Any, Dict, Optional

_current: Optional[Any] = None
_reason = ""


def start(theme: Dict[str, Any], name: str, logo: str, min_seconds: float = 2.0) -> Optional[Any]:
    global _current, _reason
    if _current is not None:
        return _current
    if sys.platform != "win32":
        _reason = "nur unter Windows"
        return None
    try:
        from .win import SplashWindow
        _current = SplashWindow(theme, name, logo, min_seconds).start()
    except Exception as e:                                               # noqa: BLE001
        _reason = "%s: %s" % (type(e).__name__, e)
        return None
    if _current.failed:
        _reason = _current.failed
    return _current


def status(text: str) -> None:
    if _current is not None:
        _current.status(text)


def done() -> None:
    if _current is not None:
        _current.done()


def reason() -> str:
    return _reason or (getattr(_current, "failed", "") if _current is not None else "")
