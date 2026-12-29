# Release-Ablauf (für alle Programme mit dem CONEJITO Framework)

So wie bei CLAUDIA. Claude legt Releases selbst als **Entwurf** an, der Nutzer veröffentlicht.

## 1. Vorbereiten (Claude, lokal)
1. Arbeit auf einem Arbeitszweig. Commits nur mit der Zeile `Co-Authored-By: ...` (kein Session-Link).
2. Version an allen Stellen anheben: `<paket>/__init__.py`, `pyproject.toml`, `installer/app.iss` (`#define AppVersion`), `app.toml` (`version`).
3. Änderungsverlauf DE/EN: `<paket>/docs/aenderungen.de.txt` und `.en.txt`, Format `## x.y.z | Datum | Titel`, je Punkt `### Titel` mit `Was:`, `Warum:`, `Wie:`.
4. `python tools/build_release.py`: Codezeilen zählen (`python -m conejito_fw.core.loc . <paket> --write`), CHANGELOG.md/.de.md
   (`release_tools.py changelog`), RELEASE_NOTES.md, Dokumentation, Prüfsummen.
5. projekt.json und Website: `python <framework>/tools/release_prepare.py . $(Zahlen des Programms)` (CLAUDIA: `$(python tools/website_numbers.py)`).
   Pflegt projekt.json selbst (Version, Stand, Framework, Zahlen, Änderungen; nur lokal) und richtet docs/ danach aus (Version, Datum,
   Zahlen, Release-Block DE/EN, Projektumschalter, canonical/og, robots.txt, sitemap.xml). Fehlen Website-Angaben: beim Nutzer abfragen,
   `website_setup.py . --set key=wert`. Die Projektseite beschreibt nur das Projekt: keine Lizenz-, Schlüssel-, Preis-, Pro/Admin- oder
   CONEJITO-Themen (Abbruch bei Fund). docs/ mit dem Release committen, projekt.json nie.
6. Sprachdateien prüfen: keine Platzhalter-Fehler, keine ungenutzten Einträge.
7. Vollständige Testsuite im Hintergrund, Ergebnisdatei lesen; danach Code-Test und Pen-Test
   (Mutationstests der Schutzfunktionen: jeder Mutant muss auffallen).
8. `python conejito_fw_release/release_tools.py check RELEASE_NOTES.md CHANGELOG.md`: keine Lizenz-, Preis-, Zahlungs- oder Rabattangaben.
9. `python tools/framework_sync.py --check`: Framework-Kopie unverändert, projekt.json nicht eingecheckt.

## 2. Freigeben (Claude)
1. Arbeitszweig per Fast-Forward nach `main` (nur wenn `origin/main` Vorfahr ist): `git push origin HEAD:main`.
2. Entwurf starten:
   `gh api -X POST repos/<owner>/<repo>/actions/workflows/release.yml/dispatches -f ref=main -f 'inputs[draft]=true'`
3. Lauf beobachten (`gh run watch <id> --exit-status`). Jobs: tests -> package -> windows (EXE, Selbsttest, Setup) -> mac -> release.
4. Entwurf per REST prüfen (`gh api repos/<owner>/<repo>/releases`): alle Dateien (Setup, Windows-ZIP, Mac-ZIP, Paket, SHA256SUMS.txt),
   Text ohne verbotene Angaben. Link an den Nutzer.

## 3. Veröffentlichen (Nutzer)
Der Nutzer klickt im Entwurf auf "Publish release".

## Feste Regeln
- Verwaltungstool, Übergabe-Dateien, projekt.json und private Schlüssel kommen nie auf GitHub (nur in die Übergabe-ZIP).
- Actions an Commit-SHAs gebunden, minimale Rechte (nur der release-Job darf schreiben), Downloads mit erzwungener Prüfsumme.
- Der Selbsttest der gebauten Programmdatei ist Pflicht; Code != 0 bricht den Release ab.

## Für alle Programme gleich (feste Bausteine der Vorlage)
- **Mac ist Pflicht:** Mac-Job, Version in Info.plist, ad hoc Signatur, Selbsttest, ZIP `dist-exe/<APP>_v<Version>_Mac.zip` (die Vorlage legt das ZIP selbst an, immer aus der signierten App).
- **Installation gleich:** Windows-Installer aus der gemeinsamen Vorlage `conejito_fw_setup/template.iss` (nur für den Benutzer, Update-/Reparatur-/Downgrade-Abfrage, alte Dateien beim Update entfernen, laufendes Programm schließen, Neustart nach stillem Update, saubere Deinstallation). Programmspezifisches (langer Name, Lizenz, Zusatzdateien) steht nur in der kleinen `installer/app.iss`. Der Lauf installiert still, prüft das installierte Programm (Selbsttest) und deinstalliert wieder.
- **Bilder im Installer:** `AppArtDir` (Ordner, z. B. `art`) und `WizardSmallFile` (Name des kleinen Bildes) in der `installer/app.iss` einstellen; das SmartScreen-Bild `hinweis_smartscreen.bmp` liegt im selben Ordner.
- **Prüfsummen:** `SHA256SUMS.txt` und zu jeder Release-Datei `<name>.sha256` (Format `<Prüfsumme>  <Name>`).

## Programmspezifisch (optional, app.toml [release])
- `lock = "requirements-release.txt"`: Tests und Bau installieren genau die Versionen dieser Sperrdatei und prüfen ihre Prüfsummen (`pip --require-hashes`); `deps` wird dann nicht benutzt. Sie muss auch pip, pyinstaller, pillow und hypothesis enthalten. Erzeugen und erneuern: `uv pip compile --universal --python-version 3.12 --generate-hashes <eingabe> -o requirements-release.txt`.
- `build_cmd = "python tools/ci.py"`: die Vorlage ruft `<befehl> package dist`, `<befehl> exe dist-exe` und `<befehl> installer` auf.
  Ergebnis: `dist/<APP>_v<Version>.zip` + `RELEASE_NOTES.md`, `dist-exe/_work/dist/<APP>/<APP>.exe` (+ `dist-exe/<APP>_v*_Windows.zip`), `installer/Output/<APP>-Setup-<Version>.exe`.
- `mac_steps = ["...", "..."]`: ersetzt den Mac-Bau-Schritt; danach muss `dist-exe/_work/dist/<APP>.app` existieren.
- `pre_build = ["..."]`: Vorbereitung vor dem Bau (Windows und Mac), z. B. Symbole erzeugen.
- `pre_tests = ["..."]`: Vorbereitung der Tests (Linux), z. B. Systembibliotheken oder `pip install -e .[dev]`; `test_cmd = "..."`: eigener Testbefehl (läuft im Ordner `tests`), ersetzt `tests = unittest|pytest`.
- Inno Setup wird vor dem Installer-Bau immer in fester Version installiert (tools/framework_sync.py, INNO); `<befehl> installer` ruft nur noch ISCC auf.
- `windows_checks` / `mac_checks = ["..."]`: weitere Prüfungen nach dem Selbsttest (z. B. Prüfwerkzeuge einrichten).
- Ohne die Schlüssel: die Standardbefehle (`tools/build_release.py`, `tools/build_exe.py`, `installer/app.iss`).
