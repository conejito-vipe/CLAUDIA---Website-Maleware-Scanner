"""Support-Paket im echten Browser (claudia/web/app.js: dashSupport, supportShow, supportApi, supportSave):
Fenster-Programm meldet sich spät, Abbrechen im Speichern-Dialog, Fehler beim Speichern und beim Erstellen, Vorschau bleibt beim Neuzeichnen,
Abbrechen der Vorschau. Das Fenster-Programm (pywebview) wird im Browser nachgebildet; es wird nichts außerhalb des Testordners geschrieben."""
import glob
import os
import shutil
import sys
import tempfile
import threading
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, "Playwright nicht installiert")
class Support(unittest.TestCase):
    def setUp(self):
        from claudia import server
        self.base = tempfile.mkdtemp(prefix="claudia_uisupport_")
        self.addCleanup(shutil.rmtree, self.base, True)
        env = mock.patch.dict(os.environ, {"CLAUDIA_NO_UPDATE_CHECK": "1", "CLAUDIA_NO_RESTART": "1", "CLAUDIA_REPORTS": self.base + "/b"})
        env.start()
        self.addCleanup(env.stop)
        self.srv = server.make_server(directory=self.base + "/d")
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.shutdown)
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.br = self.pw.chromium.launch()
        self.addCleanup(self.br.close)

    def page(self, init=""):
        pg = self.br.new_page(viewport={"width": 1200, "height": 800})
        if init:
            pg.add_init_script(init)
        pg.goto(self.srv.entry_url())
        pg.wait_for_selector("#dashbtn")
        pg.click("#dashbtn")
        pg.wait_for_selector("text=Support-Paket erstellen")
        pg.click("text=Support-Paket erstellen")
        pg.wait_for_selector("#support-msg textarea")
        return pg

    def saved(self):
        return glob.glob(os.path.join(self.base, "b", "support_*.txt"))

    def test_late_window_api_is_awaited_and_path_shown(self):
        # pywebview ist da, die API meldet sich aber erst nach 0,8 s: der erste Klick muss warten statt in den Notfall-Weg zu gehen
        pg = self.page("""window.__calls = 0; window.pywebview = {};
            setTimeout(() => { window.pywebview.api = { save_support_package: async () => { window.__calls++; return 'C:\\\\Users\\\\x\\\\support.txt'; } }; }, 800);""")
        pg.click("#support-msg >> text=Speichern unter")
        pg.wait_for_selector("#support-msg .notice.ok")
        self.assertIn("support.txt", pg.inner_text("#support-msg .notice.ok"))
        self.assertEqual(pg.evaluate("window.__calls"), 1)
        self.assertEqual(self.saved(), [])                                   # kein zusätzlicher Notfall-Weg

    def test_cancel_in_save_dialog(self):
        pg = self.page("window.pywebview = { api: { save_support_package: async () => null } };")
        pg.click("#support-msg >> text=Speichern unter")
        pg.wait_for_selector("#support-msg .notice.warn")
        self.assertIn("abgebrochen", pg.inner_text("#support-msg .notice.warn"))
        self.assertTrue(pg.is_visible("#support-msg textarea"))             # Vorschau bleibt, neuer Versuch möglich

    def test_error_while_saving_is_visible(self):
        pg = self.page("window.pywebview = { api: { save_support_package: async () => { throw new Error('Datenträger voll'); } } };")
        pg.click("#support-msg >> text=Speichern unter")
        pg.wait_for_selector("#support-msg .notice.warn")
        self.assertIn("Datenträger voll", pg.inner_text("#support-msg .notice.warn"))

    def test_window_without_api_falls_back_after_waiting(self):
        # pywebview-Objekt da, API kommt nie: nach höchstens 3 s Notfall-Weg (Datei im Berichte-Ordner)
        pg = self.page("window.pywebview = {};")
        pg.click("#support-msg >> text=Speichern unter")
        pg.wait_for_selector("#support-msg .notice.ok >> text=Gespeichert:", timeout=8000)
        self.assertEqual(len(self.saved()), 1)

    def test_preview_survives_rerender_and_cancel_clears(self):
        pg = self.page()
        text = pg.input_value("#support-msg textarea")
        self.assertIn("CLAUDIA Support-Paket", text)
        pg.evaluate("render()")                                               # Seite neu zeichnen (z. B. Lebenszeichen, Sprachwechsel)
        pg.wait_for_selector("#support-msg textarea")
        self.assertEqual(pg.input_value("#support-msg textarea"), text)
        pg.click("#support-msg >> text=Abbrechen")
        self.assertEqual(pg.locator("#support-msg textarea").count(), 0)
        self.assertEqual(self.saved(), [])

    def test_error_while_creating_is_visible(self):
        pg = self.br.new_page(viewport={"width": 1200, "height": 800})
        pg.route("**/api/support-package", lambda r: r.fulfill(status=500, content_type="application/json", body='{"error": "Kaputt beim Erstellen"}'))
        pg.goto(self.srv.entry_url())
        pg.wait_for_selector("#dashbtn")
        pg.click("#dashbtn")
        pg.click("text=Support-Paket erstellen")
        pg.wait_for_selector("#support-msg .notice.err")
        self.assertIn("Kaputt beim Erstellen", pg.inner_text("#support-msg .notice.err"))
        self.assertTrue(pg.is_enabled("text=Support-Paket erstellen"))       # Knopf wieder frei


if __name__ == "__main__":
    unittest.main()
