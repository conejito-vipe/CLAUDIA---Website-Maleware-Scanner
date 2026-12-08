"""Startbildschirm der einzelnen Programmdatei (Windows). Erscheint sofort beim Start, noch vor dem Laden der schweren Bausteine, und bleibt
mindestens MIN_SECONDS sichtbar (auch wenn das Programmfenster sehr schnell da ist), bis das Programmfenster geladen ist.

Läuft in einem eigenen Faden mit eigenem tkinter-Fenster (nur Standardbibliothek plus claudia.tkskin). Auf dem Mac gibt es ihn nicht: Cocoa erlaubt
Fenster nur im Haupt-Faden. Ein Fehler hier darf den Start nie stören: ohne tkinter oder ohne Logo gibt es einfach keinen Startbildschirm,
der Grund steht im Programmprotokoll."""
from __future__ import annotations

import os
import sys
import threading
import time
from typing import Optional

MIN_SECONDS = 2.0          # so lange mindestens sichtbar
MAX_SECONDS = 90.0         # Notausstieg: schließt sich selbst, falls das Programmfenster nie meldet
WIDTH, HEIGHT = 520, 330

_current: Optional["StartSplash"] = None


class StartSplash:
    def __init__(self) -> None:
        self._t0 = time.monotonic()
        self._close = threading.Event()
        self._made = threading.Event()
        self._status = "Programm wird gestartet ..."
        self.failed = ""
        self._keep: list = []      # tkinter-Objekte bleiben bis Programmende hier: nie in einem fremden Faden freigeben (sonst Tcl-Absturz 0x80000003)
        self._thread = threading.Thread(target=self._run, name="claudia-startsplash", daemon=True)

    # ---- aus dem Haupt-Faden
    def start(self, wait: float = 2.0) -> None:
        self._thread.start()
        self._made.wait(wait)                                  # kurz warten, damit das Fenster steht, bevor die schweren Bausteine geladen werden

    def status(self, text: str) -> None:
        self._status = text

    def done(self) -> None:
        self._close.set()

    def visible_for(self) -> float:
        return time.monotonic() - self._t0

    # ---- im eigenen Faden
    def _run(self) -> None:
        try:
            import tkinter as tk
            from . import tkskin
            root = tk.Tk()
            self._keep.append(root)
            root.withdraw()
            root.overrideredirect(True)                          # ohne Rahmen: ein Startbildschirm, kein Fenster zum Wegklicken
            try:
                root.attributes("-topmost", True)
            except tk.TclError:
                pass
            try:
                scale = max(1.0, root.winfo_fpixels("1i") / 96.0)
            except tk.TclError:
                scale = 1.0
            w, h = int(WIDTH * scale), int(HEIGHT * scale)
            sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
            root.geometry("%dx%d+%d+%d" % (w, h, max(0, (sw - w) // 2), max(0, (sh - h) // 2 - 20)))
            skin = tkskin.Skin(root, scale, os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets"), False, "Starte ...")
            self._keep.append(skin)
            for ch in skin.buttons.winfo_children():
                ch.destroy()
            try:
                root.configure(highlightthickness=1, highlightbackground=tkskin.ACCENT)
            except tk.TclError:
                pass
            state = {"pct": 4.0}

            def tick() -> None:
                elapsed = self.visible_for()
                if elapsed > MAX_SECONDS or (self._close.is_set() and elapsed >= MIN_SECONDS):
                    root.destroy()
                    return
                if self._close.is_set():
                    state["pct"] = max(state["pct"], 96.0)
                    skin.title_var.set("Fertig")
                else:
                    state["pct"] += (92.0 - state["pct"]) * 0.05             # läuft langsamer, je weiter er ist, und erreicht 100 % nie vor dem Programmfenster
                    skin.title_var.set(self._status)
                skin.set_pct(int(state["pct"]))
                root.after(60, tick)
            self._keep.append(tick)
            root.deiconify()
            root.update()
            self._made.set()
            root.after(60, tick)
            root.mainloop()
        except Exception as e:                                   # noqa: BLE001  (der Start darf nie an der Anzeige scheitern)
            self.failed = "%s: %s" % (type(e).__name__, e)
            try:
                sys.stderr.write("Startbildschirm nicht möglich (%s)\n" % self.failed)
            except Exception:                                    # noqa: BLE001
                pass
        finally:
            self._made.set()
            try:
                import gc
                gc.collect()                                     # Reste dieses Fadens hier aufräumen, nicht später in einem anderen
            except Exception:                                    # noqa: BLE001
                pass


def wanted() -> bool:
    """Nur in der Programmdatei unter Windows, nicht beim Selbsttest und nicht, wenn schon ein Startfenster (Launcher) da ist."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return False
    if os.environ.get("CLAUDIA_NO_SPLASH"):
        return False
    args = sys.argv[1:]
    return "--selftest" not in args and "--parent-pid" not in args


def start() -> Optional[StartSplash]:
    global _current
    if _current is not None or not wanted():
        return _current
    _current = StartSplash()
    _current.start()
    return _current


def status(text: str) -> None:
    if _current is not None:
        _current.status(text)


def done() -> None:
    """Das Programmfenster ist geladen (oder der Start endet): der Startbildschirm schließt sich, sobald die Mindestzeit um ist."""
    if _current is not None:
        _current.done()
