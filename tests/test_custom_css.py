"""Programmfarben in claudia/web/custom.css (3.1.7): die Oberfläche hat dieselben Farben wie vorher (System hell/dunkel, Design hell), app.css enthält keine Farbpalette,
das Startbild liest seine Farben ebenfalls dort."""
import os
import re
import shutil
import sys
import tempfile
import threading
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as fh:
        return fh.read()


class Files(unittest.TestCase):
    def test_palette_only_in_custom_css(self):
        app = re.sub(r"/\*.*?\*/", "", read("claudia", "web", "app.css"), flags=re.S)
        self.assertEqual(re.findall(r"--(?:bg|accent|ok|warn|crit|info|skip)[a-z-]*\s*:\s*#", app), [])
        from conejito_fw.ui_web import theme
        self.assertEqual(theme.missing(read("claudia", "web", "custom.css")), [])

    def test_served_after_app_css(self):
        html = read("claudia", "web", "index.html")
        self.assertLess(html.index("/app.css"), html.index("/custom.css"))


@unittest.skipIf(sync_playwright is None, "Playwright nicht installiert")
class Browser(unittest.TestCase):
    def test_same_colors_as_before(self):
        from claudia import server
        base = tempfile.mkdtemp(prefix="claudia_css_")
        self.addCleanup(shutil.rmtree, base, True)
        with mock.patch.dict(os.environ, {"CLAUDIA_NO_UPDATE_CHECK": "1", "CLAUDIA_REPORTS": base + "/b"}):
            srv = server.make_server(directory=base + "/d")
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            self.addCleanup(srv.shutdown)
            with sync_playwright() as pw:
                br = pw.chromium.launch()
                cases = (("light", "", "#0f1b28", "#4aa3ff"), ("dark", "", "#0e1920", "#4cc3d4"),       # Werte vor dem Umzug (3.1.6)
                         ("light", "light", "#edf2f7", "#1f6fd1"), ("dark", "light", "#edf2f7", "#1f6fd1"))
                for scheme, th, bg, acc in cases:
                    pg = br.new_page(color_scheme=scheme)
                    pg.goto(srv.entry_url())
                    pg.wait_for_selector("#dashbtn")
                    if th:
                        pg.evaluate("t => document.documentElement.setAttribute('data-theme', t)", th)
                    got = pg.evaluate("() => ['--bg', '--accent'].map(k => getComputedStyle(document.documentElement).getPropertyValue(k).trim())")
                    self.assertEqual(got, [bg, acc], (scheme, th))
                br.close()


if __name__ == "__main__":
    unittest.main()
