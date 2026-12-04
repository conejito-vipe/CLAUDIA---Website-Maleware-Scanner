"""Nur ein Programm zur Zeit, und ein Wächter gegen ein eingefrorenes Fenster (aus CLAUDIA 3.1.4; Vorbild CLAUDIOS ui/instance.py und core/crashlog.py).

Doppelstart: Zwei Programme würden dieselben Profile und Protokolle gleichzeitig schreiben, und zwei Fenster mit getrennten Verbindungen
verwirren. Die Sperre ist eine Datei im lokalen Programmordner, die das Betriebssystem beim Ende des Prozesses selbst freigibt
(auch nach einem Absturz bleibt keine tote Sperre zurück). Ein zweiter Start legt nur eine Bitte-Datei ab; das laufende Programm holt
dann sein Fenster nach vorn und löscht die Datei. Antwortet es nicht, zeigt der zweite Start einen Hinweis.

Wächter: Die Seite meldet sich alle paar Sekunden beim lokalen Server (/api/ping). Bleibt die Meldung bei sichtbarem Fenster länger als
WATCHDOG_SECONDS aus, schreibt der Wächter einmal die Stapel aller Threads ins Programmprotokoll (nur Datei- und Funktionsnamen, keine Werte).
Ein verdecktes oder minimiertes Fenster wird vom Browserbaustein gedrosselt; dafür gilt die längere Frist HIDDEN_SECONDS."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from typing import Any, Callable, Optional

LOCK_NAME = "programm.lock"
FOCUS_NAME = "programm.focus"
WATCHDOG_SECONDS = 45.0
HIDDEN_SECONDS = 200.0


class Lock:
    """Gehaltene Sperre. release() gibt sie frei (sonst tut es das Betriebssystem beim Prozessende)."""

    def __init__(self, path: str, handle: Any):
        self.path = path
        self._h = handle

    def release(self) -> None:
        h, self._h = self._h, None
        if h is None:
            return
        try:
            if os.name == "nt":
                import msvcrt
                h.seek(0)
                msvcrt.locking(h.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(h.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        try:
            h.close()
        except OSError:
            pass


def _try_lock(h: Any) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            h.seek(0)
            msvcrt.locking(h.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(h.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def acquire(folder: str) -> Optional[Lock]:
    """Die Sperre oder None, wenn das Programm schon läuft. Ist der Ordner nicht beschreibbar, wird ohne Sperre gestartet (nie blockieren)."""
    try:
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, LOCK_NAME)
        h = open(path, "a+", encoding="utf-8")
    except OSError:
        return Lock("", None)
    if not _try_lock(h):
        h.close()
        return None
    try:
        h.seek(0)
        h.truncate()
        h.write(json.dumps({"pid": os.getpid(), "start": int(time.time())}))
        h.flush()
    except OSError:
        pass
    return Lock(path, h)


def request_focus(folder: str, wait: float = 3.0, step: float = 0.1) -> bool:
    """Bittet das laufende Programm, sein Fenster nach vorn zu holen. True, wenn es die Bitte innerhalb von wait Sekunden abgeholt hat."""
    path = os.path.join(folder, FOCUS_NAME)
    try:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(str(os.getpid()))
    except OSError:
        return False
    end = time.monotonic() + wait
    while time.monotonic() < end:
        if not os.path.exists(path):
            return True
        time.sleep(step)
    try:
        os.remove(path)
    except OSError:
        pass
    return False


def watch_focus(folder: str, on_focus: Callable[[], None], stop: threading.Event, interval: float = 0.5) -> threading.Thread:
    """Holt Bitte-Dateien eines zweiten Starts ab und ruft on_focus auf."""
    path = os.path.join(folder, FOCUS_NAME)
    try:
        os.remove(path)                                  # alte Bitte von früher nicht als neue werten
    except OSError:
        pass

    def run() -> None:
        while not stop.wait(interval):
            if os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    continue
                try:
                    on_focus()
                except Exception as e:                   # noqa: BLE001  (Fenster gerade im Auf- oder Abbau)
                    print("Fenster nach vorn holen ging nicht: %r" % e, file=sys.stderr, flush=True)
    t = threading.Thread(target=run, name="fw-focus", daemon=True)
    t.start()
    return t


def already_running_notice(app_name: str, translate: Optional[Callable[[str], str]] = None) -> None:
    """Hinweis, wenn das laufende Programm sein Fenster nicht nach vorn holen konnte."""
    text = "%s läuft bereits. Das Fenster ist eventuell minimiert oder auf einem anderen Bildschirm." % app_name
    if translate:
        try:
            text = translate(text)
        except Exception:                                # noqa: BLE001
            pass
    print(text, flush=True)
    if os.name == "nt" and getattr(sys, "frozen", False):
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, app_name, 0x40 | 0x40000)    # MB_ICONINFORMATION | MB_TOPMOST
        except Exception:                                # noqa: BLE001
            pass


class Watchdog:
    """Schreibt die Stapel aller Threads ins Protokoll, wenn sich die Seite zu lange nicht meldet (eingefrorenes oder weißes Fenster)."""

    def __init__(self, last_beat: Callable[[], float], hidden: Callable[[], bool], active: Callable[[], bool],
                 seconds: float = WATCHDOG_SECONDS, hidden_seconds: float = HIDDEN_SECONDS, out: Any = None,
                 clock: Callable[[], float] = time.monotonic):
        self.last_beat, self.hidden, self.active = last_beat, hidden, active
        self.seconds, self.hidden_seconds = seconds, hidden_seconds
        self.out = out
        self.clock = clock
        self.fired = False
        self.reports = 0

    def tick(self) -> bool:
        """Ein Prüfschritt. True, wenn gerade ein Bericht geschrieben wurde."""
        if not self.active():
            return False
        quiet = self.clock() - self.last_beat()
        limit = self.hidden_seconds if self.hidden() else self.seconds
        if quiet <= limit:
            self.fired = False                           # die Seite meldet sich wieder: beim nächsten Hänger erneut berichten
            return False
        if self.fired:
            return False
        self.fired = True
        self.reports += 1
        self._report(quiet)
        return True

    def _report(self, quiet: float) -> None:
        out = self.out or sys.stderr
        try:
            print("Wächter: Die Seite meldet sich seit %d s nicht (Fenster hängt oder ist weiß). Stapel aller Threads:" % int(quiet), file=out, flush=True)
            import faulthandler
            faulthandler.dump_traceback(file=out, all_threads=True)
        except Exception:                                # noqa: BLE001  (Protokoll nicht beschreibbar: nichts weiter tun)
            pass

    def start(self, stop: threading.Event, interval: float = 5.0) -> threading.Thread:
        def run() -> None:
            while not stop.wait(interval):
                self.tick()
        t = threading.Thread(target=run, name="fw-watchdog", daemon=True)
        t.start()
        return t
