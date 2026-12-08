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
    def tearDown(self):
        startsplash._current = None

    def test_theme_comes_from_app_toml(self):
        try:
            from conejito_fw.ui_splash import render
        except ImportError:
            self.skipTest("Pillow fehlt")
        t = startsplash.theme()
        render.check_theme(t)                                       # alle Farben aus der custom.css von CLAUDIA
        self.assertEqual((t["splash_bg"], t["accent"]), ("#FFFFFF", "#E96413"))      # Weiß mit Logo-Orange
        self.assertTrue(os.path.isfile(startsplash.logo_path()))

    def test_failure_never_raises(self):
        startsplash._current = None
        with mock.patch.object(startsplash, "wanted", return_value=True), mock.patch.object(startsplash, "theme", side_effect=OSError("weg")):
            self.assertIsNone(startsplash.start())
        startsplash.status("x")
        startsplash.done()

    def test_not_windows_gives_none(self):
        from conejito_fw import ui_splash
        with mock.patch.object(startsplash, "wanted", return_value=True), mock.patch.object(sys, "platform", "linux"), \
                mock.patch.object(startsplash, "theme", return_value={}):
            self.assertIsNone(startsplash.start())
        self.assertIn("Windows", ui_splash.reason())

    def test_no_tkinter_any_more(self):
        with open(startsplash.__file__, encoding="utf-8") as fh:
            self.assertNotIn("import tkinter", fh.read())           # Absturzursache von 3.1.4

    def test_min_and_max_times(self):
        self.assertGreaterEqual(startsplash.MIN_SECONDS, 2.0)       # "immer sichtbar": nie nur kurz aufblitzen
        self.assertLess(startsplash.MIN_SECONDS, startsplash.MAX_SECONDS)


if __name__ == "__main__":
    unittest.main()
