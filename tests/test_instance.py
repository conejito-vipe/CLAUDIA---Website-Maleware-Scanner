"""3.1.4: Nur ein CLAUDIA zur Zeit (Sperre, Bitte an das laufende Programm), Wächter gegen ein eingefrorenes Fenster, lokale Ordner für
Protokolle und Zwischenspeicher, gleiche Deinstallation im Programm und über Windows."""
import io
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from claudia import instance, paths, uninstall  # noqa: E402


class Sperre(unittest.TestCase):
    def test_second_acquire_fails_and_release_frees(self):
        d = tempfile.mkdtemp(prefix="claudia_lock_")
        a = instance.acquire(d)
        self.assertIsNotNone(a)
        self.assertIsNone(instance.acquire(d))
        a.release()
        b = instance.acquire(d)
        self.assertIsNotNone(b)
        b.release()

    def test_unwritable_folder_never_blocks(self):
        with mock.patch("claudia.instance.open", side_effect=OSError("nein"), create=True):
            lk = instance.acquire(tempfile.mkdtemp())
        self.assertIsNotNone(lk)
        lk.release()

    def test_focus_request_answered(self):
        d = tempfile.mkdtemp(prefix="claudia_focus_")
        hits = []
        stop = threading.Event()
        instance.watch_focus(d, lambda: hits.append(1), stop, interval=0.05)
        try:
            self.assertTrue(instance.request_focus(d, wait=3))
            time.sleep(0.1)
            self.assertEqual(hits, [1])
        finally:
            stop.set()

    def test_focus_request_unanswered(self):
        d = tempfile.mkdtemp(prefix="claudia_focus_")
        self.assertFalse(instance.request_focus(d, wait=0.3))
        self.assertFalse(os.path.exists(os.path.join(d, instance.FOCUS_NAME)))           # keine Bitte bleibt liegen


class Waechter(unittest.TestCase):
    def make(self, beat, hidden=False, active=True):
        now = [100.0]
        out = io.StringIO()
        w = instance.Watchdog(lambda: beat[0], lambda: hidden, lambda: active, seconds=45, hidden_seconds=200, out=out, clock=lambda: now[0])
        return w, now, out

    def test_reports_once_per_hang(self):
        beat = [100.0]
        w, now, out = self.make(beat)
        now[0] = 140
        self.assertFalse(w.tick())
        now[0] = 150
        with mock.patch("faulthandler.dump_traceback") as dump:
            self.assertTrue(w.tick())
            self.assertFalse(w.tick())                                                      # nur einmal je Hänger
            dump.assert_called_once()
        self.assertIn("meldet sich seit 50 s nicht", out.getvalue())
        beat[0] = 150                                                                       # Seite meldet sich wieder
        self.assertFalse(w.tick())
        now[0] = 300
        with mock.patch("faulthandler.dump_traceback"):
            self.assertTrue(w.tick())
        self.assertEqual(w.reports, 2)

    def test_hidden_window_gets_longer_limit_and_inactive_never_reports(self):
        w, now, _ = self.make([100.0], hidden=True)
        now[0] = 250
        self.assertFalse(w.tick())
        w2, now2, _ = self.make([100.0], active=False)
        now2[0] = 10_000
        self.assertFalse(w2.tick())


class Ordner(unittest.TestCase):
    def test_local_dirs_follow_test_home(self):
        home = tempfile.mkdtemp(prefix="claudia_home_")
        with mock.patch.dict(os.environ, {"CLAUDIA_HOME": home}, clear=False):
            for k in ("CLAUDIA_LOCAL_DIR", "CLAUDIA_LOG_DIR", "CLAUDIA_CACHE"):
                os.environ.pop(k, None)
            self.assertEqual(paths.local_dir(), os.path.join(home, "local"))
            self.assertTrue(paths.logs_dir().startswith(paths.local_dir()))
            self.assertEqual(paths.cache_dir(), os.path.join(home, "local", "cache"))
            from claudia import coreref, support
            self.assertEqual(coreref.cache_dir(), paths.cache_dir())
            self.assertEqual(os.path.dirname(support.programm_protokoll()), paths.logs_dir())

    def test_windows_local_appdata(self):
        with mock.patch.dict(os.environ, {"LOCALAPPDATA": r"C:\Users\x\AppData\Local"}, clear=False), mock.patch.object(paths.os, "name", "nt"):
            for k in ("CLAUDIA_LOCAL_DIR", "CLAUDIA_HOME"):
                os.environ.pop(k, None)
            self.assertTrue(paths.local_dir().endswith("CLAUDIA"))
            self.assertIn("AppData", paths.local_dir())

    def test_migrate_moves_logs_and_drops_old_cache(self):
        home = tempfile.mkdtemp(prefix="claudia_home_")
        os.makedirs(os.path.join(home, "protokoll"))
        os.makedirs(os.path.join(home, "cache", "x"))
        open(os.path.join(home, "protokoll", "claudia.log"), "w").write("alt\n")
        open(os.path.join(home, "profile.json"), "w").write("[]")
        with mock.patch.dict(os.environ, {"CLAUDIA_HOME": home}, clear=False):
            for k in ("CLAUDIA_LOCAL_DIR", "CLAUDIA_LOG_DIR", "CLAUDIA_CACHE"):
                os.environ.pop(k, None)
            self.assertEqual(sorted(paths.migrate(home)), ["cache", "logs"])
            self.assertEqual(open(os.path.join(paths.logs_dir(), "claudia.log")).read(), "alt\n")
        self.assertFalse(os.path.exists(os.path.join(home, "protokoll")))
        self.assertFalse(os.path.exists(os.path.join(home, "cache")))
        self.assertTrue(os.path.exists(os.path.join(home, "profile.json")))                # persönliche Daten bleiben


class Deinstallation(unittest.TestCase):
    def test_plan_has_local_items_and_setup_last(self):
        home = tempfile.mkdtemp(prefix="claudia_home_")
        root = tempfile.mkdtemp(prefix="claudia_root_")
        open(os.path.join(root, "unins000.exe"), "w").close()
        with mock.patch.dict(os.environ, {"CLAUDIA_HOME": home}, clear=False):
            for k in ("CLAUDIA_LOCAL_DIR", "CLAUDIA_LOG_DIR", "CLAUDIA_CACHE"):
                os.environ.pop(k, None)
            os.makedirs(paths.cache_dir())
            os.makedirs(paths.logs_dir())
            open(os.path.join(home, "profile.json"), "w").write("[]")
            items = uninstall.plan(root, home, os.path.join(home, "Berichte"))
            by = {i["id"]: i for i in items}
            self.assertTrue(by["cache"]["default"] and by["logs"]["default"])
            self.assertFalse(by["profiles"]["default"])                                      # persönlich: nur angehakt
            self.assertEqual(by["setup"]["kind"], "setup")
            chosen = uninstall.validate(items, ["setup", "cache", "logs", "profiles"], root, home)
            self.assertEqual(chosen[-1]["id"], "setup")
            cmd = uninstall.build_script(chosen, [1], home, windows=True)
            self.assertIn("/SILENT /SUPPRESSMSGBOXES", cmd)
            self.assertLess(cmd.index("profile.json"), cmd.index("unins000.exe"))
            self.assertIn(paths.local_dir(), cmd)
            sh = uninstall.build_script(chosen, [1], home, windows=False)
            self.assertNotIn("unins000", sh)


class ZweiterStart(unittest.TestCase):
    def test_second_start_hands_over_and_exits(self):
        home = tempfile.mkdtemp(prefix="claudia_home_")
        env = dict(os.environ, CLAUDIA_HOME=home, CLAUDIA_REPORTS=os.path.join(home, "b"), PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8",
                   CLAUDIA_TEST_NO_WINDOW="1", CLAUDIA_NO_UPDATE_CHECK="1")
        env.pop("CLAUDIA_MULTI", None)
        first = subprocess.Popen([sys.executable, "-u", "-m", "claudia"], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
        try:
            t0 = time.time()
            while time.time() - t0 < 20:
                if "CLAUDIA_READY" in first.stdout.readline():
                    break
            second = subprocess.run([sys.executable, "-u", "-m", "claudia"], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=30)
            self.assertEqual(second.returncode, 0)
            self.assertIn("läuft bereits", second.stdout)
            self.assertNotIn("CLAUDIA_READY", second.stdout)
            self.assertIsNone(first.poll())                                                  # das erste läuft weiter
        finally:
            first.terminate()
            first.wait(10)


if __name__ == "__main__":
    unittest.main()
