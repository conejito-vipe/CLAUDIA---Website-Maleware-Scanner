"""CONEJITO Framework im Programm (von framework_sync geschrieben, nicht von Hand ändern; Änderungen nur im Framework-Repository).

Prüft mit den Angaben dieses Programms (app.toml): Kopie unverändert, app.toml passt zum Programm, die eingebundenen Bausteine laufen,
projekt.json bleibt lokal, Website und Release-Texte enthalten nichts, was dort nicht stehen darf."""
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

try:
    import tomllib
except ImportError:                                  # Python < 3.11
    tomllib = None


def _cfg():
    with open(os.path.join(ROOT, "app.toml"), "rb") as fh:
        return tomllib.load(fh)


def _parts():
    import json
    with open(os.path.join(ROOT, "framework.lock"), encoding="utf-8") as fh:
        return json.load(fh).get("teile") or ["core", "hilfe", "lizenz", "nutzer", "ui_qt", "ui_web", "website", "setup", "release"]


def _package_dir(cfg):
    pkg = cfg.get("package") or ""
    for base in (ROOT, os.path.join(ROOT, "src")):
        if pkg and os.path.isfile(os.path.join(base, pkg, "__init__.py")):
            return os.path.join(base, pkg)
    return ""


@unittest.skipIf(tomllib is None, "braucht Python 3.11+")
class ConejitoFramework(unittest.TestCase):
    def test_copy_unchanged_and_projekt_local(self):
        from conejito_fw import check
        self.assertEqual(check.problems(ROOT), [])

    def test_app_toml_matches_program(self):
        from conejito_fw import app
        info = app.load(os.path.join(ROOT, "app.toml"))
        pdir = _package_dir(_cfg())
        if pdir:
            m = re.search(r'__version__\s*=\s*["\']([^"\']+)', open(os.path.join(pdir, "__init__.py"), encoding="utf-8").read())
            self.assertTrue(m, "__version__ fehlt im Paket")
            self.assertEqual(info.version, m.group(1), "Version in app.toml und im Paket weichen ab")
            from conejito_fw.core import selftest
            self.assertEqual(selftest.resources_missing(pdir, info.resources), [])

    def test_core_with_program_info(self):
        from conejito_fw import app
        from conejito_fw.core import instance, paths
        info = app.load(os.path.join(ROOT, "app.toml"))
        tmp = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"%s_HOME" % (info.env_prefix or info.slug.upper()): tmp}):
            for p in (paths.roaming_dir(info), paths.local_dir(info), paths.logs_dir(info), paths.cache_dir(info)):
                self.assertTrue(os.path.abspath(p).startswith(os.path.abspath(tmp)), p)      # Tests nie im echten Benutzerprofil
            lock = instance.acquire(paths.local_dir(info))
            self.assertIsNotNone(lock)
            self.assertIsNone(instance.acquire(paths.local_dir(info)))                       # Doppelstart erkannt
            lock.release()
            again = instance.acquire(paths.local_dir(info))
            self.assertIsNotNone(again)
            again.release()

    def test_website(self):
        cfg = _cfg()
        if "website" not in _parts() or not cfg.get("website"):
            self.skipTest("keine Website")
        from conejito_fw import website
        web = cfg["website"]
        self.assertEqual(website.missing(cfg, ROOT), [])
        allowed = [str(x) for x in web.get("erlaubt") or []]
        pages = ["docs/index.html"] + [str(x) for x in web.get("spiegel") or []]
        if os.path.isfile(os.path.join(ROOT, "docs", "assets", "scripts.js")):
            pages.append("docs/assets/scripts.js")
        own = next(p["name"] for p in website.projects() if p["id"] == web["projekt"])
        for rel in pages:
            text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
            self.assertEqual(website.forbidden_hits(text, allowed), [], rel)
            if rel.endswith(".html"):
                self.assertEqual(text.count("<!-- FW:PROJEKTE -->"), 1, rel)
                block = text.split("<!-- FW:PROJEKTE -->", 1)[1].split("<!-- /FW:PROJEKTE -->", 1)[0]
                self.assertNotIn(">%s</a>" % own, block, rel)                                   # eigenes Projekt nicht im Umschalter
                self.assertNotRegex(text, r'<nav class="(projbar|fw-projekte)"', rel)          # kein zweiter, alter Umschalter
        for f in ("robots.txt", "sitemap.xml", "llms.txt"):
            self.assertIn(web["url"], open(os.path.join(ROOT, "docs", f), encoding="utf-8").read(), f)
        index = open(os.path.join(ROOT, "docs", "index.html"), encoding="utf-8").read()
        self.assertEqual([h for h in website.seo_hints(index) if h.startswith("WICHTIG")], [])          # Titel, Beschreibung, Sprache, eine h1
        self.assertEqual(website.forbidden_hits(open(os.path.join(ROOT, "docs", "llms.txt"), encoding="utf-8").read(), allowed), [])

    def test_release_texts(self):
        if "release" not in _parts():
            self.skipTest("kein Release-Baustein")
        sys.path.insert(0, os.path.join(ROOT, "conejito_fw_release"))
        try:
            import release_tools
        finally:
            sys.path.pop(0)
        for f in ("RELEASE_NOTES.md",):
            p = os.path.join(ROOT, f)
            if os.path.isfile(p):
                self.assertEqual(release_tools.check_text(open(p, encoding="utf-8").read()), [], f)


if __name__ == "__main__":
    unittest.main()
