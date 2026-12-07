"""Startbildschirm der Programmdatei: wann er gewünscht ist, und dass er den Start nie stören kann (auch ohne tkinter)."""
import os
import sys
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from claudia import startsplash  # noqa: E402


class Wanted(unittest.TestCase):
    def test_only_frozen_windows(self):
        with mock.patch.object(sys, "platform", "win32"), mock.patch.object(sys, "frozen", True, create=True), mock.patch.object(sys, "argv", ["CLAUDIA.exe"]):
            self.assertTrue(startsplash.wanted())
        with mock.patch.object(sys, "platform", "darwin"), mock.patch.object(sys, "frozen", True, create=True):
            self.assertFalse(startsplash.wanted())          # Mac: Fenster nur im Haupt-Faden
        with mock.patch.object(sys, "platform", "win32"), mock.patch.object(sys, "frozen", False, create=True):
            self.assertFalse(startsplash.wanted())          # aus dem Quellcode startet das Startfenster (Launcher)

    def test_not_for_selftest_launcher_or_switch(self):
        base = dict(platform="win32")
        with mock.patch.object(sys, "platform", "win32"), mock.patch.object(sys, "frozen", True, create=True):
            for argv in (["CLAUDIA.exe", "--selftest"], ["CLAUDIA.exe", "--parent-pid", "5"]):
                with mock.patch.object(sys, "argv", argv):
                    self.assertFalse(startsplash.wanted(), argv)
            with mock.patch.object(sys, "argv", ["CLAUDIA.exe"]), mock.patch.dict(os.environ, {"CLAUDIA_NO_SPLASH": "1"}):
                self.assertFalse(startsplash.wanted())
        self.assertEqual(base["platform"], "win32")


class NeverBreaksStart(unittest.TestCase):
    def test_without_tkinter_no_exception_and_no_hang(self):
        real = __import__

        def no_tk(name, *a, **k):
            if name == "tkinter" or name.startswith("tkinter."):
                raise ImportError("kein tkinter")
            return real(name, *a, **k)
        s = startsplash.StartSplash()
        t0 = time.monotonic()
        with mock.patch("builtins.__import__", side_effect=no_tk):
            s.start(wait=3.0)
        self.assertLess(time.monotonic() - t0, 2.5)          # meldet sofort "fertig", wartet nicht auf ein Fenster, das es nicht gibt
        self.assertIn("ImportError", s.failed)
        s.done()                                             # darf nicht werfen

    def test_module_functions_are_safe_without_splash(self):
        startsplash._current = None
        startsplash.status("x")
        startsplash.done()

    def test_min_and_max_times(self):
        self.assertGreaterEqual(startsplash.MIN_SECONDS, 2.0)       # "immer sichtbar": nie nur kurz aufblitzen
        self.assertLess(startsplash.MIN_SECONDS, startsplash.MAX_SECONDS)

    def test_visible_for_counts_up(self):
        s = startsplash.StartSplash()
        time.sleep(0.05)
        self.assertGreater(s.visible_for(), 0.04)
        self.assertIsInstance(threading.current_thread(), threading.Thread)


if __name__ == "__main__":
    unittest.main()
