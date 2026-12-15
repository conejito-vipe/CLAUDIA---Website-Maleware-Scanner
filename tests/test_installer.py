"""Installer: Inno-Skript, Workflow, Mac-Skript und Erkennung einer Installation durch den Windows-Installer."""
import os, re, tempfile, unittest
from claudia import __version__, uninstall

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rd(*p):
    return open(os.path.join(ROOT, *p), encoding="utf-8").read()


def iss():
    """Das Inno-Skript, wie der Compiler es sieht: app.iss mit der eingebundenen Framework-Vorlage, {#AppShortName} ersetzt."""
    return (rd("installer", "app.iss") + "\n" + rd("conejito_fw_setup", "template.iss")).replace("{#AppShortName}", "CLAUDIA")


class InstallerTests(unittest.TestCase):
    def test_iss_per_user(self):
        s = iss()
        self.assertIn("PrivilegesRequired=lowest", s)
        self.assertIn(r"{localappdata}\Programs\CLAUDIA", s)
        self.assertIn('#define AppShortName "CLAUDIA"', s)
        self.assertIn("conejito-vipe", s)

    def test_iss_code_compiles_in_principle(self):
        """Der Inno-Compiler läuft nur im Windows-Build; typische Fehler hier schon abfangen."""
        s = iss()
        code = s.split("\n[Code]")[1]
        # StringChange und Delete verändern ihr erstes Argument: es muss eine Variable sein, kein Aufruf
        for fn in ("StringChange", "Delete"):
            for m in re.finditer(fn + r"\(\s*([^,]+),", code):
                self.assertRegex(m.group(1).strip(), r"^[A-Za-z_]\w*$", "%s braucht eine Variable: %s" % (fn, m.group(0)))
        # Die Seite mit Logo und SmartScreen-Hinweis muss erhalten bleiben
        self.assertIn("procedure InitializeWizard;", code)
        self.assertIn("hinweis_smartscreen.bmp", code)
        self.assertIn("function ReadInstalledVersion", code)
        self.assertIn("WizardResizable=yes", s)
        self.assertIn("WizardImageAlphaFormat=defined", s)                  # kleines Logo transparent
        self.assertIn("WizardForm.ReadyMemo.ScrollBars := ssNone;", code)   # keine Bildlaufleisten auf "Bereit zur Installation"
        self.assertIn("WizardForm.PageDescriptionLabel.Left := WizardForm.PageNameLabel.Left;", code)   # auf allen Seiten bündig zur Überschrift
        self.assertIn("WizardForm.InnerNotebook.Left := WizardForm.PageNameLabel.Left;", code)
        self.assertLess(code.index("AlignWithHeading;"), code.index("CreateCustomPage"))
        import struct
        with open(os.path.join(ROOT, "installer", "wizard_small.bmp"), "rb") as f:
            d = f.read()
        self.assertEqual(struct.unpack("<H", d[28:30])[0], 32)               # 32 Bit mit Alphakanal
        self.assertEqual(d[struct.unpack("<I", d[10:14])[0] + 3], 0)        # Ecke durchsichtig

    def test_iss_keeps_user_data(self):
        s = iss()
        tpl = rd("conejito_fw_setup", "template.iss").replace("{#AppShortName}", "CLAUDIA")       # die Regeln der Vorlage; app.iss ergänzt nur den Wechsel von der Python-Fassung
        inst = s.split("\n[InstallDelete]")[1].split("\n[UninstallDelete]")[0]       # CLAUDIA-eigene Löschregeln (die Vorlage löscht nichts mehr vorab)
        self.assertNotIn("{userappdata}", inst)                              # Nutzerdaten (Einstellungen, Berichte) werden nie vorab gelöscht
        # Windows-Deinstallation wie im Programm: lokale Daten immer, persönliche nur nach Rückfrage (Nein vorbelegt), still nie
        un = tpl.split("\n[UninstallDelete]")[1].split("\n[CustomMessages]")[0]
        self.assertIn('Name: "{localappdata}\\CLAUDIA"', un)
        for line in un.splitlines():
            if "{userappdata}" in line:
                self.assertRegex(line, r"CLAUDIA\\(cache|protokoll|launcher\.log)\"")
        code = s.split("\n[Code]")[1]
        proc = code.split("procedure CurUninstallStepChanged")[1]
        self.assertIn("if UninstallSilent then Exit;", proc)
        self.assertIn("MB_DEFBUTTON2", proc)
        self.assertLess(proc.index("UninstallSilent"), proc.index("DelTree"))
        self.assertIn("PersonalAsk", s)

    def test_workflow_manual(self):
        s = rd(".github", "workflows", "release.yml")
        self.assertIn("workflow_dispatch", s)
        self.assertIn("installer\\app.iss", s)
        self.assertFalse(os.path.exists(os.path.join(ROOT, ".github", "workflows", "build-windows.yml")))        # ersetzt durch release.yml

    def test_mac_script(self):
        s = rd("install.command")
        self.assertIn("$HOME/Applications/CLAUDIA", s)
        self.assertNotIn("sudo", s)
        self.assertTrue(os.access(os.path.join(ROOT, "install.command"), os.X_OK))

    def test_installed_by_setup(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(uninstall.installed_by_setup(d))
            open(os.path.join(d, "unins000.exe"), "w").close()
            self.assertTrue(uninstall.installed_by_setup(d))
            self.assertFalse(uninstall.installed_by_setup(os.path.join(d, "nix")))


if __name__ == "__main__":
    unittest.main()
