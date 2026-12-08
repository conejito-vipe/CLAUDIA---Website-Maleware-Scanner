"""Programm-Update der gebauten Fassungen (claudia/exeupdate.py): Erkennung, Auswahl der Release-Datei, Prüfsumme, Entpacken,
Hilfsskript, Aufräumen und der Dialog-Weg über server.py. Nie ins Netz, nie am echten Programm."""
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from claudia import appupdate, coreref, exeupdate  # noqa: E402

P = appupdate.DOWNLOAD_PREFIX + "v9.9.0/"


def win_zip(top="CLAUDIA", evil=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(top + "/CLAUDIA.exe", b"MZneu")
        z.writestr(top + "/_internal/base.dll", b"dll")
        if evil:
            z.writestr(evil, b"x")
    return buf.getvalue()


def release(assets, body="SHA-256: " + "a" * 64):
    return {"tag_name": "v9.9.0", "body": body, "assets": assets}


class Kind(unittest.TestCase):
    def test_source_is_empty(self):
        self.assertEqual(exeupdate.kind(frozen=False), "")

    def test_windows_setup_and_portable(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        exe = os.path.join(d, "CLAUDIA.exe")
        open(exe, "wb").close()
        self.assertEqual(exeupdate.kind(True, "win32", exe), "portable")
        open(os.path.join(d, "unins000.exe"), "wb").close()
        self.assertEqual(exeupdate.kind(True, "win32", exe), "setup")

    def test_mac_bundle(self):
        exe = "/Applications/CLAUDIA.app/Contents/MacOS/CLAUDIA"
        self.assertEqual(exeupdate.kind(True, "darwin", exe), "mac")
        self.assertEqual(exeupdate.app_path(exe, "darwin"), "/Applications/CLAUDIA.app")
        self.assertEqual(exeupdate.kind(True, "darwin", "/tmp/x/CLAUDIA"), "")


class Assets(unittest.TestCase):
    def test_pick_with_digest_and_sums(self):
        r = release([
            {"name": "CLAUDIA-Setup-9.9.0.exe", "browser_download_url": P + "CLAUDIA-Setup-9.9.0.exe", "digest": "sha256:" + "b" * 64, "size": 5},
            {"name": "CLAUDIA_v9.9.0_Windows.zip", "browser_download_url": P + "CLAUDIA_v9.9.0_Windows.zip"},
            {"name": "SHA256SUMS.txt", "browser_download_url": P + "SHA256SUMS.txt"},
            {"name": "CLAUDIA_v9.9.0_Mac.zip", "browser_download_url": "https://evil.example/CLAUDIA_v9.9.0_Mac.zip"}])
        info = appupdate.parse_release(r, "3.1.4")
        fa = info["frozen_assets"]
        self.assertEqual(fa["setup"]["sha256"], "b" * 64)
        self.assertEqual(fa["portable"]["sha256"], "")
        self.assertEqual(fa["portable"]["sums_url"], P + "SHA256SUMS.txt")
        self.assertNotIn("mac", fa)                      # fremde Adresse wird nie angeboten
        self.assertTrue(exeupdate.installable(info, "setup"))
        self.assertTrue(exeupdate.installable(info, "portable"))
        self.assertFalse(exeupdate.installable(info, "mac"))
        self.assertFalse(exeupdate.installable(info, ""))


class Download(unittest.TestCase):
    def fetch(self, files):
        def f(url, *a):
            if url not in files:
                raise coreref.RefError("404")
            return files[url]
        return f

    def test_sha_from_sums_list(self):
        data = win_zip()
        sha = hashlib.sha256(data).hexdigest()
        a = {"name": "CLAUDIA_v9.9.0_Windows.zip", "url": P + "w.zip", "sha256": "", "sums_url": P + "S"}
        f = self.fetch({P + "w.zip": data, P + "S": ("%s  CLAUDIA_v9.9.0_Windows.zip\n%s  andere.zip\n" % (sha, "0" * 64)).encode()})
        self.assertEqual(exeupdate.download(a, f), data)

    def test_wrong_sha_refused(self):
        a = {"name": "x.exe", "url": P + "x.exe", "sha256": "0" * 64}
        with self.assertRaises(exeupdate.ExeUpdateError):
            exeupdate.download(a, self.fetch({P + "x.exe": b"MZ"}))

    def test_missing_in_sums_refused(self):
        a = {"name": "x.exe", "url": P + "x.exe", "sha256": "", "sums_url": P + "S"}
        with self.assertRaises(exeupdate.ExeUpdateError):
            exeupdate.download(a, self.fetch({P + "x.exe": b"MZ", P + "S": b"%s  y.exe\n" % (b"0" * 64)}))

    def test_signature_required_when_active(self):
        data = b"MZ"
        a = {"name": "x.exe", "url": P + "x.exe", "sha256": hashlib.sha256(data).hexdigest(), "sig_url": ""}
        with mock.patch.object(exeupdate.signatur, "aktiv", return_value=True):
            with self.assertRaises(exeupdate.ExeUpdateError):
                exeupdate.download(a, self.fetch({P + "x.exe": data}))


class Extract(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)

    def test_windows_ok(self):
        new = exeupdate.extract_windows(win_zip(), self.d)
        self.assertTrue(os.path.isfile(os.path.join(new, "CLAUDIA.exe")))

    def test_windows_traversal_refused(self):
        for evil in ("../boese.exe", "/abs.exe", "C:/x.exe"):
            with self.assertRaises(exeupdate.ExeUpdateError):
                exeupdate.extract_windows(win_zip(evil=evil), self.d)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(self.d), "boese.exe")))

    def test_windows_needs_exe(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("CLAUDIA/readme.txt", "x")
        with self.assertRaises(exeupdate.ExeUpdateError):
            exeupdate.extract_windows(buf.getvalue(), self.d)

    def test_mac_ditto_failure(self):
        with self.assertRaises(exeupdate.ExeUpdateError):
            exeupdate.extract_mac("x.zip", self.d, runner=lambda *a, **k: mock.Mock(returncode=1))


class Prepare(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.base)
        self.root = os.path.join(self.base, "CLAUDIA")
        os.makedirs(self.root)
        with open(os.path.join(self.root, "CLAUDIA.exe"), "wb") as fh:
            fh.write(b"MZalt")
        self.data = os.path.join(self.base, "daten")

    def info(self, k, blob):
        n = exeupdate.asset_name(k, "9.9.0")
        return {"version": "9.9.0", "frozen_assets": {k: {"name": n, "url": P + n, "sha256": hashlib.sha256(blob).hexdigest()}}}, {P + n: blob}

    def test_portable_prepares_without_touching_program(self):
        blob = win_zip()
        info, files = self.info("portable", blob)
        r = exeupdate.prepare(info, "portable", self.data, fetch=lambda u, *a: files[u], root=self.root, current="3.1.4")
        self.assertTrue(r["ok"], r)
        plan = r["plan"]
        with open(os.path.join(self.root, "CLAUDIA.exe"), "rb") as fh:
            self.assertEqual(fh.read(), b"MZalt")                                  # laufendes Programm unverändert
        self.assertTrue(os.path.isfile(os.path.join(plan["new"], "CLAUDIA.exe")))
        self.assertEqual(plan["alt"], self.root + ".alt-3.1.4")
        self.assertEqual(os.path.dirname(plan["staging"]), self.base)             # gleiches Laufwerk: Umbenennen statt Kopieren

    def test_setup_needs_windows_program(self):
        info, files = self.info("setup", b"kein exe")
        r = exeupdate.prepare(info, "setup", self.data, fetch=lambda u, *a: files[u], root=self.root, current="3.1.4")
        self.assertFalse(r["ok"])
        info, files = self.info("setup", b"MZsetup")
        r = exeupdate.prepare(info, "setup", self.data, fetch=lambda u, *a: files[u], root=self.root, current="3.1.4")
        self.assertTrue(r["ok"], r)
        self.assertTrue(os.path.isfile(r["plan"]["setup"]))

    def test_bad_sha_leaves_no_staging(self):
        blob = win_zip()
        info, files = self.info("portable", blob)
        info["frozen_assets"]["portable"]["sha256"] = "0" * 64
        r = exeupdate.prepare(info, "portable", self.data, fetch=lambda u, *a: files[u], root=self.root, current="3.1.4")
        self.assertFalse(r["ok"])
        self.assertEqual(sorted(os.listdir(self.base)), ["CLAUDIA", "daten"])

    def test_not_newer(self):
        info, files = self.info("portable", win_zip())
        self.assertFalse(exeupdate.prepare(info, "portable", self.data, fetch=lambda u, *a: files[u], root=self.root, current="9.9.0")["ok"])


class Script(unittest.TestCase):
    def test_portable_script(self):
        plan = {"kind": "portable", "root": r"C:\Users\a b\CLAUDIA", "new": r"C:\Users\a b\.CLAUDIA.update-9.9.0\CLAUDIA",
                "staging": r"C:\Users\a b\.CLAUDIA.update-9.9.0", "alt": r"C:\Users\a b\CLAUDIA.alt-3.1.4"}
        s = exeupdate.script(plan, 4321, r"C:\d\log.txt")
        self.assertIn('"PID eq 4321"', s)
        self.assertIn('move "C:\\Users\\a b\\CLAUDIA" "C:\\Users\\a b\\CLAUDIA.alt-3.1.4"', s)
        self.assertIn('start "" "C:\\Users\\a b\\CLAUDIA\\CLAUDIA.exe"', s)
        self.assertIn('ren "C:\\Users\\a b\\CLAUDIA.alt-3.1.4" "CLAUDIA"', s)
        self.assertIn("\r\n", s)

    def test_percent_escaped_and_quote_refused(self):
        plan = {"kind": "setup", "root": r"C:\100%\CLAUDIA", "setup": r"C:\d\CLAUDIA-Setup-9.9.0.exe"}
        s = exeupdate.script(plan, 1, r"C:\d\l.txt")
        self.assertIn("100%%", s)
        self.assertIn("/VERYSILENT", s)
        plan["root"] = 'C:\\x"&calc'
        with self.assertRaises(exeupdate.ExeUpdateError):
            exeupdate.script(plan, 1, r"C:\d\l.txt")

    def test_mac_script_quotes(self):
        plan = {"kind": "mac", "root": "/Users/a b/CLAUDIA.app", "new": "/Users/a b/.u/CLAUDIA.app", "staging": "/Users/a b/.u",
                "alt": "/Users/a b/CLAUDIA.app.alt-3.1.4"}
        s = exeupdate.script(plan, 7, "/tmp/l; rm -rf ~")
        self.assertIn("'/Users/a b/CLAUDIA.app'", s)
        self.assertIn("'/tmp/l; rm -rf ~'", s)

    def test_restart_starts_detached(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        calls = []
        plan = {"kind": "mac", "root": "/A/CLAUDIA.app", "new": "/A/.u/CLAUDIA.app", "staging": "/A/.u", "alt": "/A/CLAUDIA.app.alt-1.0.0"}
        pid = exeupdate.restart(plan, d, popen=lambda args, **k: calls.append((args, k)) or mock.Mock(pid=99))
        self.assertEqual(pid, 99)
        self.assertTrue(calls[0][1].get("start_new_session"))


class Cleanup(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.base)
        self.data = os.path.join(self.base, "daten")
        os.makedirs(os.path.join(self.data, "update"))
        self.root = os.path.join(self.base, "CLAUDIA")
        os.makedirs(self.root)

    def plan(self, **kw):
        p = {"kind": "portable", "root": self.root, "alt": self.root + ".alt-3.1.4", "version": "9.9.0"}
        p.update(kw)
        with open(os.path.join(self.data, "update", exeupdate.PLAN_FILE), "w") as fh:
            json.dump(p, fh)
        return p

    def test_removes_alt_after_success(self):
        p = self.plan()
        os.makedirs(p["alt"])
        self.assertEqual(exeupdate.cleanup(self.data, "9.9.0"), p["alt"])
        self.assertFalse(os.path.exists(p["alt"]))
        self.assertTrue(os.path.isdir(self.root))

    def test_keeps_alt_if_update_failed(self):
        p = self.plan()
        os.makedirs(p["alt"])
        self.assertEqual(exeupdate.cleanup(self.data, "3.1.4"), "")
        self.assertTrue(os.path.isdir(p["alt"]))

    def test_never_deletes_foreign_folder(self):
        other = os.path.join(self.base, "Dokumente")
        os.makedirs(other)
        self.plan(alt=other)
        self.assertEqual(exeupdate.cleanup(self.data, "9.9.0"), "")
        self.assertTrue(os.path.isdir(other))


if __name__ == "__main__":
    unittest.main()
