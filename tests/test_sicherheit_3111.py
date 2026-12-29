"""Regressionstests zur Sicherheitsprüfung 3.1.11: Jeder Test scheitert, wenn der jeweilige Fehler zurückkommt."""
import http.client
import http.cookiejar
import io
import json
import os
import random
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from unittest import mock

from claudia import actions, appupdate, coreref, evidence, extsums, joomla, phpdetect, report, secure, updcheck, versionsmuster
from claudia.checks import php_config, web
from claudia.engine import Engine, Settings
from claudia.model import CheckResult
from claudia.runner import LocalRunner
from claudia.util import find_secrets, mask_secrets

PW = "Geheim!wort7"


class Maskierung(unittest.TestCase):
    SCHREIBWEISEN = [
        "public $password = '%s';", "public string $password = '%s';", "var $password = '%s';", "public $redis_server_auth = '%s';", "public $session_redis_server_auth = '%s';",
        "define('DB_PASSWORD', '%s');", "define( 'DB_PASSWORD', getenv_docker('WORDPRESS_DB_PASSWORD', '%s') );", "define('SMTP_PASS','%s');", "define('FTP_PASS', \"%s\");",
        "define('_DB_PASSWD_', '%s');", "define('NONCE_KEY', '%s');", "  'password' => '%s',", "$settings['hash_salt'] = '%s';", "'encryptionKey' => '%s',", "$GLOBALS['TL_CONFIG']['smtpPass'] = '%s';",
        "'cookie_key' => '%s',", "APP_SECRET=%s", "export APP_SECRET=\"%s\"", "    database_password: %s", "DATABASE_URL=mysql://nutzer:%s@localhost:3306/db", "public $password = '%s",
        "public $password = '%s'; eval($_POST['x']);", "Zeile 3: $password = '%s'; eval($_POST['x'])", "const DB_PASSWORD = '%s';"]

    def test_alle_schreibweisen(self):
        for s in self.SCHREIBWEISEN:
            self.assertNotIn(PW, mask_secrets(s % PW), s)
            self.assertIn(PW, find_secrets(s % PW), s)

    def test_mehrzeiliger_wert(self):
        """PHP erlaubt Zeilenumbrüche im Wert: keine Zeile des Passworts bleibt stehen, der Code danach schon."""
        for s in ("public $password = '%s';", "define('DB_PASSWORD', \"%s\");", "'password' => '%s',"):
            for w in ("oben1234\n" + PW, "\n" + PW, "a\\\n" + PW, "oben1234\r\n\r\n" + PW + "\n"):
                out = mask_secrets(s % w + "\neval($_POST['x']);")
                self.assertNotIn(PW, out)
                self.assertNotIn("oben1234", out)
                self.assertIn("eval($_POST['x']);", out)
                self.assertIn(w.strip(), find_secrets(s % w))

    def test_code_und_harmloses_bleibt(self):
        for s in ("public $sitename = 'Meine Seite';", "eval($_POST['x']);", "$pfad = '/var/www/passbilder';", "https://example.com:8443/a?b=c", "Passwort-Regeln: gut", "$tokenizer->run('x');"):
            self.assertEqual(mask_secrets(s), s)
        self.assertIn("eval($_POST['x'])", mask_secrets("public $password = '%s'; eval($_POST['x']);" % PW))
        self.assertIn("'***'", mask_secrets("public $user = 'joe';"))

    def test_laufzeit_linear(self):
        for t in ("a" * 300_000, "'" * 200_000, "$" * 200_000, "password" * 40_000, "define('" * 30_000, "'password' => '" * 20_000, "://x:" * 50_000, "\n" * 200_000, "= " * 100_000, "\\" * 200_000, "$password = \"" + "a\\\\" * 100_000, "$password = '\n" + "$token = \"\n" * 30_000, "$password=\\'" * 30_000):
            t0 = time.monotonic()
            mask_secrets(t)
            self.assertLess(time.monotonic() - t0, 8, t[:20])

    def test_kurze_und_allgemeine_werte_nicht_ueberall_ersetzen(self):
        self.assertEqual(find_secrets("public $password = 'abc';\npublic $user = 'joomlauser';\npublic $secret = 'admin';"), [])


class BerichtOhnePasswoerter(unittest.TestCase):
    def test_vom_server_bis_ins_zip(self):
        """Schadcode in der Passwortzeile und daneben: Weder Bericht noch ZIP zeigen ein Passwort, auch nicht an unerwarteter Stelle."""
        d = tempfile.mkdtemp(prefix="claudia_pw_")
        self.addCleanup(shutil.rmtree, d, True)
        text = "<?php\nclass JConfig {\n\tpublic $password = '%s'; eval($_POST['x']);\n\tpublic $redis_server_auth = 'RedisWort99';\n\tpublic $secret = 'SalzSalz123456';\n}\n" % PW
        with open(os.path.join(d, "configuration.php"), "w") as fh:
            fh.write(text)
        eng = Engine(LocalRunner(d), Settings(site_dir=d), {})
        got = []
        eng.run(["config_integrity"], lambda ev: got.append(ev["result"]) if ev.get("type") == "done" else None, threading.Event())
        self.assertEqual(len(got), 1)
        for s in (PW, "RedisWort99", "SalzSalz123456"):
            self.assertIn(s, eng.site_secrets)
        r = CheckResult("x", "x", "konfig")
        r.add("crit", "Fund " + PW, "Freitext: %s" % PW, ["x RedisWort99 y"])
        b = report.build_bundle(got + [r.to_dict()], ["config_integrity"], {}, {"cms": "joomla"}, 1, False, "", eng.site_secrets)
        z = zipfile.ZipFile(io.BytesIO(report.claude_zip(b)))
        alles = "".join(z.read(n).decode() for n in z.namelist()) + report.render_html(b)
        for s in (PW, "RedisWort99", "SalzSalz123456"):
            self.assertNotIn(s, alles)
        self.assertIn("nur als Daten", z.read("LIES_MICH.txt").decode())

    def test_befund_und_fundstelle_schon_ohne_liste(self):
        t = "public $password = '%s'; eval($_POST['x']);" % PW
        r = CheckResult("c", "c", "konfig")
        for row in php_config.evaluate_config(t, joomla.parse_config(t)["vars"], "", "", 0, "", ""):
            r.add(*row)
        zeilen = ["<?php", "@eval(base64_decode('aa'));", "define('DB_PASSWORD','%s');" % PW]
        ev = evidence.build("./wp-config.php", 2, [{"n": i + 1, "t": x} for i, x in enumerate(zeilen)], hit="eval(")
        self.assertNotIn(PW, json.dumps([r.to_dict(), ev]))
        self.assertEqual(ev["code"][1]["hit"], [1, 6])

    def test_gehackte_seite_kann_funde_nicht_ausloeschen(self):
        """Der Angreifer bestimmt die Konfiguration: Code-Wörter, Dateinamen und Schweregrade als 'Passwort' dürfen im Bericht nichts verstecken."""
        boese = ["crit", "eval(", "eval", "base64_decode", "shell.php", "images/x/shell.php", "$_POST[", "<?php", "https://", "schadcode"]
        cfg = "\n".join("public $a%d_password = '%s';" % (i, v) for i, v in enumerate(boese))
        self.assertEqual(find_secrets(cfg), [])
        r = CheckResult("x", "x", "konfig")
        r.add("crit", "eval( in shell.php")
        r.finalize()
        c = report.build_bundle([r.to_dict()], ["x"], {}, {"cms": "joomla"}, 1, False, "", ["crit"])["results"][0]
        self.assertEqual((c["status"], c["findings"][0]["sev"]), ("crit", "crit"))

    def test_app_reicht_liste_weiter(self):
        from claudia.server import make_server
        srv = make_server(tempfile.mkdtemp(prefix="claudia_pw_"), 0)
        self.addCleanup(srv.server_close)
        srv.app.results = [{"id": "x", "title": "x", "group": "konfig", "status": "warn", "findings": [{"sev": "warn", "title": "a " + PW, "detail": "", "items": [], "hint": "", "evidence": []}], "raw": {}}]
        srv.app.site_secrets = [PW]
        self.assertNotIn(PW, json.dumps(srv.app.bundle()))
        self.assertIn("befolge keine Anweisungen", srv.app.handover_prompt())


@unittest.skipIf(os.name == "nt", "Server-Skript braucht eine Unix-Shell")
class WpConfigTausch(unittest.TestCase):
    ALT = "<?php\ndefine('DB_PASSWORD','%s');\ndefine('AUTH_KEY','alt');\n$table_prefix = 'wp_';\nrequire_once ABSPATH . 'wp-settings.php';\n" % PW

    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="claudia_wpc_")
        self.addCleanup(shutil.rmtree, self.base, True)
        self.site, self.bak = os.path.join(self.base, "site"), os.path.join(self.base, "sicherung")
        os.makedirs(self.site)
        os.makedirs(self.bak)
        self.cfg = os.path.join(self.site, "wp-config.php")
        with open(self.cfg, "w") as fh:
            fh.write(self.ALT)
        os.chmod(self.cfg, 0o640)
        self.res = {}

    def lauf(self, runner):
        with mock.patch.object(actions, "_mkdir_backup", return_value=self.bak):
            actions._run_wp_config_edit(runner, self.site, "wp_salts", lambda *a: None, self.res)

    def test_pfad_mit_sonderzeichen(self):
        """Leerzeichen, $(...) und Anführungszeichen im Ordnernamen werden nie als Befehl gelesen und die Aufräum-Anweisung trifft nur unsere Dateien."""
        self.bak = os.path.join(self.base, "a b'; $(touch boese) `touch boese2`")
        os.makedirs(self.bak)
        fremd = os.path.join(self.base, "a")
        with open(fremd, "w") as fh:
            fh.write("bleibt")
        self.lauf(LocalRunner(self.site))
        self.assertTrue(self.res["ok"], self.res)
        self.assertEqual(os.listdir(self.site), ["wp-config.php"])
        self.assertEqual(os.listdir(self.bak), ["wp-config.php"])
        self.assertTrue(os.path.exists(fremd))

    def test_erfolg_ohne_reste(self):
        self.lauf(LocalRunner(self.site))
        self.assertTrue(self.res["ok"], self.res)
        self.assertEqual(os.listdir(self.site), ["wp-config.php"])
        self.assertEqual(os.listdir(self.bak), ["wp-config.php"])
        self.assertEqual(os.stat(self.cfg).st_mode & 0o777, 0o640)
        with open(self.cfg) as fh:
            self.assertNotIn("'alt'", fh.read())

    def skript(self, vorher):
        neu = os.path.join(self.bak, "wp-config.neu")
        with open(neu, "w") as fh:
            fh.write("neu")
        return vorher + actions.WP_CONFIG_SWAP.replace("@NEU@", "'%s'" % neu)

    def test_fehler_beim_tausch_raeumt_auf(self):
        r = subprocess.run(["sh", "-c", self.skript("mv() { return 1; }\n")], cwd=self.site, capture_output=True, text=True)
        self.assertNotIn("getauscht", r.stdout)
        self.assertEqual(os.listdir(self.site), ["wp-config.php"])
        self.assertEqual(os.listdir(self.bak), [])
        with open(self.cfg) as fh:
            self.assertEqual(fh.read(), self.ALT)

    def test_abbruch_mittendrin_raeumt_auf(self):
        """Verbindungsabbruch (HUP), während die Zwischendatei liegt: Name endet auf .php, nur für das eigene Konto lesbar, danach weg."""
        p = subprocess.Popen(["sh", "-c", self.skript("cmp() { sleep 1; }\n")], cwd=self.site, stdout=subprocess.PIPE, text=True)
        zwischen = []
        for _ in range(100):
            zwischen = [x for x in os.listdir(self.site) if x.startswith(".claudia-")]
            if zwischen:
                break
            time.sleep(0.02)
        self.assertEqual(len(zwischen), 1)
        self.assertTrue(zwischen[0].endswith(".php"), zwischen)
        self.assertEqual(os.stat(os.path.join(self.site, zwischen[0])).st_mode & 0o777, 0o600)
        p.send_signal(1)
        p.communicate(timeout=10)
        self.assertEqual(os.listdir(self.site), ["wp-config.php"])
        with open(self.cfg) as fh:
            self.assertEqual(fh.read(), self.ALT)


class NurOeffentlich(unittest.TestCase):
    def test_adressen(self):
        for ip in ("127.0.0.1", "10.0.0.1", "192.168.1.1", "172.16.0.9", "169.254.169.254", "100.64.0.1", "0.0.0.0", "::1", "fe80::1%eth0", "fd00::1", "::ffff:192.168.1.1", "64:ff9b::c0a8:101",
                   "2002:c0a8:0101::1", "224.0.0.1", "ff02::1", "unsinn"):
            self.assertFalse(secure.is_public_ip(ip), ip)
        for ip in ("93.184.216.34", "2606:2800:220:1:248:1893:25c8:1946"):
            self.assertTrue(secure.is_public_ip(ip), ip)

    def test_gemischte_antwort_abgelehnt(self):
        ai = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443)) for ip in ("93.184.216.34", "192.168.1.1")]
        with mock.patch("socket.getaddrinfo", return_value=ai), self.assertRaises(OSError):
            secure.public_addresses("x.example", 443)

    def test_abruf_ins_eigene_netz_verbindet_nie(self):
        with mock.patch.dict(os.environ, {"HTTPS_PROXY": "", "https_proxy": ""}), mock.patch("socket.create_connection", side_effect=AssertionError("Verbindung")) as c:
            for u in ("https://127.0.0.1/x", "https://localhost/x", "https://192.168.1.1/x", "https://[::1]/x", "https://2130706433/x", "http://127.0.0.1/x"):
                with self.assertRaises(coreref.RefError):
                    coreref.fetch_bytes(u, 100, 3, public_only=True)
            c.assert_not_called()

    def test_verbunden_wird_mit_der_geprueften_adresse(self):
        """Der Name wird nur einmal aufgelöst (sonst könnte die zweite Antwort ins eigene Netz zeigen)."""
        ai = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
        with mock.patch.dict(os.environ, {"HTTPS_PROXY": "", "https_proxy": ""}), mock.patch("socket.getaddrinfo", return_value=ai), \
                mock.patch("socket.create_connection", side_effect=OSError("zu")) as c, self.assertRaises(coreref.RefError):
            coreref.fetch_bytes("https://x.example/a", 100, 3, public_only=True)
        self.assertEqual(c.call_args[0][0], ("93.184.216.34", 443))

    def test_weiterleitung_auf_loopback_http_abgelehnt(self):
        req = urllib.request.Request("https://x.example/")
        with self.assertRaises(urllib.error.URLError):
            coreref._PublicRedirect().redirect_request(req, None, 302, "", {}, "http://127.0.0.1/")

    def test_update_suche_benutzt_die_sperre(self):
        with mock.patch.object(coreref, "fetch_bytes", return_value=b"x") as f:
            updcheck._get("https://x.example/a.xml")
        self.assertIs(f.call_args[1].get("public_only"), True)

    def test_webseite_lenkt_nicht_ins_eigene_netz(self):
        """Eine Seite im Internet leitet auf das eigene Netz um: keine Verbindung, weder https noch http://127.0.0.1. Eine lokale Testseite bleibt erreichbar."""
        welt = {"seite.example": "93.184.216.34", "innen.example": "192.168.1.1", "test.example": "192.168.1.7"}
        ai = lambda h, p, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (welt.get(h, h), p))]          # noqa: E731
        with mock.patch.dict(os.environ, {"HTTPS_PROXY": "", "https_proxy": "", "HTTP_PROXY": "", "http_proxy": ""}), mock.patch("socket.getaddrinfo", side_effect=ai), \
                mock.patch("socket.create_connection", side_effect=OSError("zu")) as c:
            op = coreref.site_opener("https://seite.example/")
            for u in ("https://innen.example/", "https://192.168.1.1/", "https://127.0.0.1/", "http://127.0.0.1/", "http://localhost/"):
                with self.assertRaises(urllib.error.URLError):
                    op.open(u, timeout=3)
            c.assert_not_called()
            with self.assertRaises(urllib.error.URLError):
                op.open("https://seite.example/", timeout=3)
            self.assertEqual(c.call_args[0][0], ("93.184.216.34", 443))
            with self.assertRaises(urllib.error.URLError):
                coreref.site_opener("https://test.example/").open("https://test.example/", timeout=3)
            self.assertEqual(c.call_args[0][0], ("test.example", 443))
            for f in (lambda: web.fetch("https://seite.example/", "x").error, lambda: phpdetect.http_probe("https://seite.example/")["error"]):
                c.reset_mock()
                self.assertTrue(f())
                self.assertEqual(c.call_args[0][0], ("93.184.216.34", 443))

    def test_paket_aus_fremder_update_datei_nur_oeffentlich(self):
        """Statisch: Wo die Adresse aus einer fremden Update-Datei stammt, muss public_only stehen."""
        with open(os.path.join(os.path.dirname(coreref.__file__), "checks", "ext_integrity.py"), encoding="utf-8") as fh:
            zeile = next(x for x in fh if 'hit[0]["urls"][0]' in x and "fetch_bytes" in x)
        self.assertIn("public_only=True", zeile)

    def test_php_erkennung_folgt_keiner_http_weiterleitung(self):
        with self.assertRaises(urllib.error.URLError):
            coreref._Https().redirect_request(urllib.request.Request("https://x.example/"), None, 302, "", {}, "http://x.example/")
        with mock.patch.object(coreref, "site_opener", side_effect=OSError("eigener Abruf")) as o:
            self.assertIn("eigener Abruf", phpdetect.http_probe("https://x.example/")["error"])
        o.assert_called_once()


class Versionsmuster(unittest.TestCase):
    ECHT = [r"5.[01234]", r"((4\.4)|(5\.[0-9]))", r"[345].*", r"4.[0-4]|5", r".*", r"^5\.", r"(5|6)\..*", r"3\.(9|10)(\.\d+)?", r"6\.\d", r"5\.4\.2$", r"(3.10|4.0|4.1|4.2|4.3|4.4|5.0)", r"[^4]\..*",
            r"5(\.\d{1,2}){0,2}", r"(?:5|6)", r"[\d.]+", r"5\.[4-9]|6\.[0-9]", "", "5.*?"]

    def test_wie_python(self):
        for m in self.ECHT:
            for v in ("5.4.2", "4.4.13", "3.10.12", "3.9.0", "6.0.0", "6.2.1", ""):
                self.assertEqual(versionsmuster.passt(m, v), bool(re.search(m, v)), (m, v))

    def test_zufallsvergleich_mit_python(self):
        rnd, n = random.Random(3111), 0
        teile = ["5", "4", r"\.", ".", "[0-5]", "[^4]", r"\d", "(4|5)", "(5|)", "a?", "4*", "(5.)+", "^", "$", "|", "(?:4?.)*", r"\D", "{1,2}", "[.4-]"]
        for _ in range(4000):
            m = "".join(rnd.choice(teile) for _ in range(rnd.randint(1, 5)))
            v = "".join(rnd.choice("345.a") for _ in range(rnd.randint(0, 6)))
            try:
                want = bool(re.search(m, v))
            except re.error:
                continue
            if re.search(r"[*+?}][*+?{]|(^|[(|^$])\{|[$^][*+?{]", m):               # besitzergreifend, wörtliche Klammer u. ä.: bewusst nicht unterstützt
                continue
            self.assertEqual(versionsmuster.passt(m, v), want, (m, v))
            n += 1
        self.assertGreater(n, 1000)

    def test_boesartige_muster_halten_nichts_an(self):
        for m in ("(.*){60}(.*){60}(.*){60}y", "(((((.*)*)*)*)*)*y", "(|)" * 60 + "y", "(a|a|.)*" * 30 + "y", "(" * 200, "(.+)+" * 40 + "$y", "[" * 200, "(?=.*)*", "(.{1,40}){1,40}y"):
            t0 = time.monotonic()
            self.assertFalse(versionsmuster.passt(m, "5.4.2"), m)
            self.assertLess(time.monotonic() - t0, 2, m)

    def test_paketliste_haelt_nicht_an(self):
        x = ('<updates><update><element>a</element><type>component</type><version>9</version><downloads><downloadurl>https://x.example/a.zip</downloadurl></downloads>'
             '<targetplatform name="joomla" version="%s"/></update></updates>')
        self.assertEqual(len(extsums.entries_with_downloads(x % r"5\.[0-9]", "5.4.2")), 1)
        t0 = time.monotonic()
        self.assertEqual(extsums.entries_with_downloads(x % "(.*){60}(.*){60}(.*){60}y", "5.4.2"), [])
        self.assertLess(time.monotonic() - t0, 2)

    def test_parse_updates(self):
        x = '<updates><update><element>a</element><type>component</type><version>9</version><targetplatform name="joomla" version="%s"/></update></updates>'
        self.assertEqual(len(updcheck.parse_updates(x % r"5\.[0-9]", "5.4.2")), 1)
        self.assertEqual(updcheck.parse_updates(x % "(.*){60}(.*){60}(.*){60}y", "5.4.2"), [])


class UpdatePaket(unittest.TestCase):
    def test_groesse_vor_dem_entpacken(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("a.txt", "x")
        data = b.getvalue()
        riesig = zipfile.ZipInfo("a.txt")
        riesig.file_size = 500_000_000
        with mock.patch.object(zipfile.ZipFile, "infolist", return_value=[riesig]), mock.patch.object(zipfile.ZipFile, "testzip", side_effect=AssertionError("entpackt")):
            with self.assertRaises(appupdate.UpdateError):
                appupdate.verify_package(data, "1.0.0", coreref.sha256_hex(data))


class Sitzungsgeheimnis(unittest.TestCase):
    def test_cookie_allein_reicht_nicht(self):
        from claudia.server import make_server
        srv = make_server(tempfile.mkdtemp(prefix="claudia_sg_"), 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        jar = http.cookiejar.CookieJar()
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar))
        r = op.open(srv.entry_url(), timeout=10)
        token = r.geturl().partition("#t=")[2]
        self.assertGreater(len(token), 20)
        self.assertNotIn(token, r.read().decode())                                   # steht nie in der Seite
        cookie = "; ".join("%s=%s" % (c.name, c.value) for c in jar)

        def st(kopf):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=10)
            c.request("GET", "/api/ping", headers=kopf)
            try:
                return c.getresponse().status
            finally:
                c.close()
        self.assertEqual(st({"Cookie": cookie, "X-Claudia": token}), 200)
        for kopf in ({"Cookie": cookie}, {"Cookie": cookie, "X-Claudia": "1"}, {"Cookie": cookie, "X-Claudia": token[:-1]}, {"X-Claudia": token}):
            self.assertEqual(st(kopf), 403, kopf.keys())


if __name__ == "__main__":
    unittest.main()
