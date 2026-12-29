"""3.1.4: Erweiterung vom PC installieren (Paket hochladen), für Pakete hinter einem Bot-Schutz (z. B. JCE).

Geprüft auf dem PC (ZIP, Manifest, keine Pfade nach außen), übertragen über die SSH-Verbindung, Prüfsumme auf dem Server, Sicherung zuerst,
keine ältere Version, Kontrolle der installierten Version; Server-Weg mit eigener Größengrenze."""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.request
import zipfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import test_actions2 as t2  # noqa: E402
from claudia import actions, extsums  # noqa: E402

CHOICES = [{"name": "php8.3", "version": "PHP 8.3.6", "default": True}]
MAN = '<?xml version="1.0"?><extension type="component" method="upgrade"><name>com_demo2</name><version>%s</version><files><filename>demo2.php</filename></files></extension>'

# php-Ersatz: installiert nur echte ZIP-Dateien aus tmp/ und setzt dann die Version
PHP = r'''
if [ "$1" = "-v" ]; then echo "PHP 8.3.6 (cli)"; exit 0; fi
echo "php $*" >> "$HOME/php_calls.txt"
case "$2" in
  extension:install)
    f="${3#--path=}"
    case "$f" in tmp/claudia-upload-*.zip) ;; *) echo "falscher Pfad $f" >&2; exit 1;; esac
    [ "$(head -c 2 "$f")" = PK ] || { echo "kein zip"; exit 1; }
    python3 "$(dirname "$(command -v php8.3)")/setver.py" "$CLAUDIA_TEST_DB"; echo "Extension installed successfully.";;
  cache:clean) echo "Cache cleaned";;
esac'''


def pkg(version="2.0.0", extra=None, top=""):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr(top + "demo2.xml", MAN % version)
        z.writestr(top + "demo2.php", "<?php echo 1;\n")
        for k, v in (extra or {}).items():
            z.writestr(k, v)
    return b.getvalue()


class Pruefung(unittest.TestCase):
    def test_inspect_ok_and_with_top_folder(self):
        i = extsums.inspect_upload(pkg())
        self.assertEqual((i["type"], i["element"], i["version"]), ("component", "com_demo2", "2.0.0"))
        self.assertEqual(len(i["sha256"]), 64)
        self.assertEqual(extsums.inspect_upload(pkg(top="com_demo2-2.0.0/"))["element"], "com_demo2")

    def test_inspect_rejects(self):
        with self.assertRaisesRegex(ValueError, "Bot-Schutzes"):
            extsums.inspect_upload(b"<!DOCTYPE html><html><title>Loader</title></html>")
        with self.assertRaisesRegex(ValueError, "keine ZIP"):
            extsums.inspect_upload(b"hallo")
        with self.assertRaisesRegex(ValueError, "außerhalb"):
            extsums.inspect_upload(pkg(extra={"../../evil.php": "x"}))
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("readme.txt", "x")
        with self.assertRaisesRegex(ValueError, "Manifest"):
            extsums.inspect_upload(b.getvalue())
        with self.assertRaisesRegex(ValueError, "Manifest"):                                  # Entity-Bombe wird nicht gelesen
            extsums.inspect_upload(pkg(extra={"x.xml": '<!DOCTYPE x [<!ENTITY a "b">]><extension type="component"/>'}).replace(b"demo2.xml", b"demo2.txt"))

    def test_element_rules(self):
        def el(xml):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr("m.xml", xml)
            return extsums.inspect_upload(b.getvalue())
        self.assertEqual(el('<extension type="package"><name>JCE</name><packagename>jce</packagename><version>2.9.80</version></extension>')["element"], "pkg_jce")
        p = el('<extension type="plugin" group="system"><name>x</name><version>1</version><files><filename plugin="abc">abc.php</filename></files></extension>')
        self.assertEqual((p["element"], p["group"]), ("abc", "system"))


class Ausfuehren(unittest.TestCase):
    def setUp(self):
        self.r, self.w = t2.world()
        t2.sql(self.w, "INSERT INTO j_extensions (extension_id,name,type,element,folder,client_id,enabled,manifest_cache,params) VALUES (900,'Demo','component','com_demo2','',1,1,?,'{}')", '{"version":"1.0.0"}')
        os.makedirs(os.path.join(self.w["site"], "cli"), exist_ok=True)
        open(os.path.join(self.w["site"], "cli", "joomla.php"), "w").write("<?php\n")
        b = os.path.dirname(self.r.extra_path.split(os.pathsep)[0] + "/x")
        t2.script(os.path.join(b, "php8.3"), PHP)

    def ctx(self, data):
        return {"upload": dict(extsums.inspect_upload(data), data=data)}

    def test_backup_first_transfer_checksum_install_verify(self):
        data = pkg()
        res = actions.run_action(self.r, self.w["site_rel"], "install_upload", {"php": "php8.3"}, CHOICES, context=self.ctx(data))
        self.assertTrue(res["ok"], res)
        titles = [s["title"] for s in res["steps"]]
        self.assertLess(titles.index("Sicherung prüfen"), titles.index("Paket übertragen und Prüfsumme vergleichen"))
        self.assertLess(titles.index("Paket auf diesem PC prüfen"), titles.index("Sicherung prüfen"))
        self.assertIn("Prüfsumme (sha256) stimmt", " ".join(s["output"] for s in res["steps"]))
        self.assertIn("Version kontrollieren", titles)
        self.assertEqual(t2.rows(self.w, "SELECT json_extract(manifest_cache,'$.version') FROM j_extensions WHERE extension_id=900")[0][0], "2.0.0")
        self.assertEqual([n for n in os.listdir(os.path.join(self.w["site"], "tmp")) if n.startswith("claudia-upload")], [])     # Datei wieder weg

    def test_older_package_refused_before_backup(self):
        t2.sql(self.w, "UPDATE j_extensions SET manifest_cache=? WHERE extension_id=900", '{"version":"3.0.0"}')
        res = actions.run_action(self.r, self.w["site_rel"], "install_upload", {"php": "php8.3"}, CHOICES, context=self.ctx(pkg("2.0.0")))
        self.assertFalse(res["ok"])
        self.assertIn("älter", res["error"])
        self.assertFalse(res.get("backup_dir"))
        self.assertFalse(os.path.exists(os.path.join(self.w["home"], "php_calls.txt")))

    def test_changed_package_refused(self):
        c = self.ctx(pkg())
        c["upload"]["data"] = pkg("2.0.1")
        res = actions.run_action(self.r, self.w["site_rel"], "install_upload", {"php": "php8.3"}, CHOICES, context=c)
        self.assertFalse(res["ok"])
        self.assertIn("verändert", res["error"])

    def test_no_upload(self):
        res = actions.run_action(self.r, self.w["site_rel"], "install_upload", {"php": "php8.3"}, CHOICES, context={})
        self.assertFalse(res["ok"])
        self.assertIn("auswählen", res["error"])

    def test_offered_only_after_update_check_and_not_for_wordpress(self):
        info = {"php": "", "php_candidates": [{"name": "php8.3", "version": "PHP 8.3.6"}]}
        ids = lambda upd, cms="joomla": [a["id"] for a in actions.available([], dict(info, cms=cms), "8.3", upd)]
        self.assertNotIn("install_upload", ids({}))
        self.assertIn("install_upload", ids({"checked": True, "ext_updates": []}))
        self.assertNotIn("install_upload", ids({"checked": True}, "wordpress"))

    def test_preview(self):
        up = {k: v for k, v in extsums.inspect_upload(pkg()).items()}
        txt = "\n".join(actions.commands_preview("install_upload", {"php": "php8.3", "upload_info": up}, CHOICES))
        self.assertIn(up["sha256"], txt)
        self.assertIn("extension:install --path=tmp/claudia-upload-XXXXXX.zip", txt)
        with self.assertRaises(actions.ActionError):
            actions.commands_preview("install_upload", {"php": "php8.3"}, CHOICES)


class ServerWeg(unittest.TestCase):
    def test_upload_endpoint_checks_and_limits(self):
        os.environ["CLAUDIA_NO_UPDATE_CHECK"] = "1"
        from claudia.server import make_server
        srv = make_server(tempfile.mkdtemp(prefix="claudia_up_"), 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            import http.cookiejar
            jar = http.cookiejar.CookieJar()
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPCookieProcessor(jar))
            token = op.open(srv.entry_url(), timeout=10).geturl().partition("#t=")[2]

            def post(data, hdr=None):
                req = urllib.request.Request(srv.url + "api/upload-package", data=data, method="POST",
                                             headers=dict({"X-Claudia": token, "Content-Type": "application/zip", "X-Name": "com_demo2.zip"}, **(hdr or {})))
                try:
                    r = op.open(req, timeout=10)
                    return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read() or b"{}")
            code, j = post(pkg())
            self.assertEqual(code, 200, j)
            self.assertEqual(j["element"], "com_demo2")
            self.assertNotIn("data", j)
            self.assertEqual(srv.app.upload["sha256"], j["sha256"])
            from claudia.server import ApiError
            a_ = {"id": "install_upload", "params": {}}
            with self.assertRaises(ApiError):                                                     # andere Prüfsumme als das gewählte Paket
                srv.app._extra(a_, {"upload": "0" * 64})
            self.assertEqual(srv.app._extra(a_, {"upload": j["sha256"]})["upload_info"]["sha256"], j["sha256"])
            code, j = post(b"<html>Loader</html>")
            self.assertEqual(code, 400)
            self.assertIn("Bot-Schutz", j["error"])
            req = urllib.request.Request(srv.url + "api/upload-package", data=pkg(), method="POST", headers={"Content-Type": "application/zip"})
            with self.assertRaises(urllib.error.HTTPError) as cm:                                  # ohne X-Claudia (fremde Seite): abgewiesen
                op.open(req, timeout=10)
            self.assertEqual(cm.exception.code, 403)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
