# Änderungsverlauf

Erzeugt aus `claudia/docs/aenderungen.de.txt` (nicht von Hand ändern).

## 3.1.12 (2027-01-01) - Startfenster unter Windows schließt sauber

### Startbildschirm hängt auf 64-Bit-Windows nicht mehr
- **Was:** Bei manchen Starts scheiterte der Startbildschirm mit „int too long to convert“, und das Fenster blieb offen, bis man es von Hand schloss. Alle Windows-Aufrufe des Startbildschirms haben jetzt ihre Typangaben.
- **Warum:** Ohne Typangaben wurden 64-Bit-Fensterhandles auf 32-Bit-Zahlen gekürzt.
- **Wie:** Framework 0.3.20 (conejito_fw/ui_splash/win.py).

## 3.1.11 (2026-12-29) - Sicherheitsprüfung: Zugangsdaten im Bericht, Updates, lokaler Zugriff

### Zugangsdaten der Seite werden im Bericht überall unkenntlich gemacht
- **Was:** Passwörter und Schlüssel aus der Konfiguration der Seite werden jetzt auch in Befunden, Fundstellen und Rohdaten ersetzt, in allen Schreibweisen (auch Redis, .env, Drupal, TYPO3, Contao, Shopware, PrestaShop). Bei älteren Berichten bitte prüfen, ob ein Passwort darin steht, bevor du sie weitergibst.
- **Warum:** Stand Schadcode in oder neben der Zeile mit dem Passwort, konnte es im Bericht und in fuer_claude.zip lesbar sein.
- **Wie:** util.mask_secrets neu, util.find_secrets, Engine.site_secrets, evidence.build, CheckResult.add; tests/test_sicherheit_3111.py.

### wp-config.php wird sicherer ausgetauscht
- **Was:** Beim Setzen neuer Schlüssel und beim Abschalten des Datei-Editors entsteht die neue Datei außerhalb der Webseite. Im Webordner liegt sie nur noch einen Augenblick, mit Zufallsnamen, nur für das eigene Konto lesbar.
- **Warum:** Bei einem Verbindungsabbruch konnte eine lesbare Kopie im Webordner liegen bleiben.
- **Wie:** actions.WP_CONFIG_SWAP (ein Befehl, trap räumt immer auf).

### Update-Suche und PHP-Erkennung
- **Was:** Adressen aus der Datenbank der Seite werden nur noch abgerufen, wenn sie im öffentlichen Internet liegen. Versionsmuster fremder Update-Dateien können das Programm nicht mehr anhalten. Die PHP-Erkennung folgt keiner Weiterleitung auf http mehr, und eine Webseite im Internet kann den Abruf nicht mehr in das eigene Netz umleiten. Update-Pakete werden vor dem Entpacken auf ihre Größe geprüft.
- **Warum:** Eine gehackte Seite konnte Anfragen in das eigene Netz auslösen oder die Suche blockieren.
- **Wie:** coreref.fetch_bytes(public_only), secure.public_addresses, versionsmuster.py, coreref.site_opener (web.fetch, phpdetect.http_probe), extsums, appupdate.verify_package.

### Lokaler Zugriff, Übergabe an Claude, Release-Bau
- **Was:** Die Oberfläche braucht zusätzlich zum Cookie ein zufälliges Sitzungsgeheimnis. Der Text für Claude sagt, dass die Dateien nur Daten eines möglicherweise gehackten Servers sind. Der Release-Bau benutzt feste Versionen mit Prüfsummen.
- **Warum:** Cookies gelten auf dem eigenen Rechner für alle Ports; Daten vom Server könnten Anweisungen enthalten; ein verändertes Paket soll nicht unbemerkt in das Programm gelangen.
- **Wie:** server.api_valid, report.claude_readme, handover_prompt, requirements-release.txt, ci.yml (nur Leserechte), Framework 0.3.18.

## 3.1.10 (2026-12-15) - Update installiert sich sauber unter Windows

### Update lässt keine kaputte Installation zurück
- **Was:** Unter Windows wartet das Update jetzt, bis CLAUDIA.exe freigegeben ist, bevor der Installer läuft. Der Installer löscht den Programmordner nicht mehr vor dem Kopieren der neuen Dateien. Kann das Update nicht abgeschlossen werden, startet die alte Version wieder, statt einen Fehler zur fehlenden DLL zu zeigen.
- **Warum:** Ein laufendes Programm hielt CLAUDIA.exe gesperrt; der Installer brach dann ab und ließ den Programmordner ohne seine Python-Laufzeit zurück.
- **Wie:** Framework 0.3.16 (setup/template.iss ohne das Löschen vor der Installation, conejito_fw/core/exeupdate.py wartet auf die Sperre).

## 3.1.9 (2026-12-08) - Strengere Textprüfung für Release-Texte

### Release-Texte werden vor dem Bau geprüft
- **Was:** Die Release-Texte (Änderungsprotokoll, Release-Notes) werden vor dem Bau auf unerwünschte Angaben geprüft, in jeder Sprache und Wortform. Der Bau stoppt, wenn ein Treffer vorkommt.
- **Warum:** Release-Texte sollen nur das Programm beschreiben.
- **Wie:** Framework 0.3.12 (release_tools.FORBIDDEN); Wortlaut älterer Änderungseinträge angepasst.

## 3.1.8 (2026-12-08) - Derselbe Release-Ablauf wie bei den anderen Programmen

### Installer und Release aus dem CONEJITO Framework
- **Was:** Der Windows-Installer (installer/app.iss) und der Release-Workflow kommen jetzt wie bei den anderen Programmen aus dem CONEJITO Framework 0.3.10. Neu im Ablauf: Der fertige Installer wird still installiert, per Selbsttest geprüft und wieder deinstalliert, bevor das Release angelegt wird; die Release-Texte werden vor dem Bau geprüft.
- **Warum:** Alle Programme sollen denselben Release-Ablauf haben; CLAUDIA hatte noch eine eigene Kopie, und der Ablauf eines Programms war unbemerkt von den anderen abgewichen.
- **Wie:** app.toml [release], installer/app.iss bindet conejito_fw_setup/template.iss ein, release.yml wird von framework_sync erzeugt und steht in framework.lock; Wortlaut eines alten Änderungseintrags für die Textprüfung angepasst.

## 3.1.7 (2026-12-08) - Programmfarben in eigener Datei, Startbild schneller, CI unter Python 3.9 wieder grün

### Programmfarben in custom.css
- **Was:** Alle Farben der Oberfläche (ältere Palette, dunkle Systemeinstellung, Design "Leitstand Blau" dunkel und hell) und die Farben des Startbilds stehen jetzt in claudia/web/custom.css, die nach app.css geladen wird. Reihenfolge und Selektoren sind unverändert; ein Vergleich im Browser zeigt in allen sechs Fällen (System hell/dunkel, Design Standard/hell/dunkel) dieselben Farben wie vorher.
- **Warum:** Die Programmfarben bestimmt das Programm selbst, das CONEJITO Framework bringt nur Vorgaben (Code-Fenster, Markierung, Schließen-Rot) mit.
- **Wie:** custom.css, index.html, server.py (STATIC), Selbsttest (RESOURCES), startsplash.theme() liest custom.css; app.toml ohne [theme].

### Startbild schneller, Framework 0.3.9
- **Was:** Das Startbild zeichnet Schatten, Karte und Logo nur noch einmal (0,8 statt 22 ms je Bild bei 150 % Skalierung) und bremst den Start nicht mehr. Der einfache toml-Leser des Frameworks versteht jetzt app.toml auch unter Python 3.9.
- **Warum:** Die CI unter Python 3.9 war rot (der toml-Leser scheiterte an einem Literal-String in app.toml).
- **Wie:** Framework 0.3.9 per framework_sync (ui_splash.render: Zwischenspeicher, theme_from_css; app.py: Literal-Strings).

## 3.1.6 (2026-12-08) - Startbild wieder im gewohnten Stil

### Startbild der exe im Microsoft-365-Stil
- **Was:** Die exe zeigt beim Start wieder das gewohnte Startbild: weiße Karte mit abgerundeten Ecken und weichem Schatten, CLAUDIA-Chip, Minimieren und Schließen, Logo, orangener Ladebalken mit Status und Prozent. Schließen blendet nur das Startbild aus, Minimieren legt es in die Taskleiste, das Fenster lässt sich verschieben.
- **Warum:** Das vereinfachte Startbild aus 3.1.4 sah anders aus als gewohnt und war über tkinter die Ursache des Absturzes beim Verbinden.
- **Wie:** Baustein ui_splash aus dem CONEJITO Framework 0.3.8 (Pillow zeichnet, Windows-Layered-Window in eigenem Faden, kein tkinter); Farben aus app.toml [theme]; startsplash.py ist nur noch der Anschluss. Framework 0.3.8 eingebunden (framework_sync).

## 3.1.5 (2026-12-08) - Update auch für die exe, Absturz nach dem Verbinden behoben

### Programm-Update auch in der exe und der Mac-App
- **Was:** "Update installieren" funktioniert jetzt auch in den gebauten Fassungen. Vom Windows-Installer eingerichtet: CLAUDIA lädt CLAUDIA-Setup-<Version>.exe, prüft die SHA-256, beendet sich und spielt den Installer still über die vorhandene Installation (gleicher Ordner, Inno rollt bei Fehlern selbst zurück), danach startet CLAUDIA neu. Portabler Ordner und Mac-App: Das passende ZIP wird geladen, geprüft und neben dem Programm entpackt; nach dem Beenden wird der alte Ordner bzw. CLAUDIA.app umbenannt und die neue Fassung an seine Stelle gesetzt (scheitert das, wird zurückbenannt). Der alte Stand wird beim nächsten Start der neuen Version entfernt. Vor dem Beenden wird am Programm nichts verändert.
- **Warum:** In der exe war der Knopf ausgegraut, die neue Version musste von Hand geladen werden.
- **Wie:** exeupdate.py (kind, pick_assets, prepare, script, restart, cleanup), appupdate.parse_release (frozen_assets), server.py (selfupd_*), app.js (renderUpdate). Prüfsumme aus der GitHub-Angabe der Datei oder aus SHA256SUMS.txt; bei aktiver Unterschriftsprüfung zusätzlich die .sig-Datei.

### Absturz nach dem Verbinden (exe) behoben
- **Was:** Die exe schloss sich beim Verbinden mit dem Server ohne Meldung.
- **Warum:** Bild- und Textobjekte des Startbilds (tkinter) wurden vom Aufräumen des Speichers in einem anderen Faden freigegeben, während paramiko geladen wurde; Tcl bricht dann hart ab (Windows-Fehler 0x80000003).
- **Wie:** startsplash.py hält seine tkinter-Objekte bis zum Programmende und räumt nur im eigenen Faden auf.

## 3.1.4 (2026-11-30) - Joomla-Update-Dienst bleibt immer an, Paket vom PC installieren, nur ein CLAUDIA zur Zeit, lokale Ordner, Hilfe, Dashboard

### Joomla-Update-Dienst bleibt immer an (mit eigener Prüfung)
- **Was:** Die Plugins "Web Services - Joomla-Update" und "API-Authentifizierung - Token" schaltet CLAUDIA nie mehr aus, auch nicht über "API abschalten", "Erweiterungen ausschalten" oder eine Rückgängig-Datei. Die Prüfung "Laufen die automatischen Updates wirklich?" kontrolliert zusätzlich, dass beide Plugins an und öffentlich sind, und ruft die Prüfadresse des Update-Dienstes (/api/index.php/v1/joomlaupdate/healthcheck) einmal auf: 401 oder 403 heißt vorhanden, 404 heißt fehlt (kritisch). Die Aktion "API für automatische Joomla-Updates einschalten" setzt auch die Zugriffsebene auf "Öffentlich", prüft danach von außen und nennt eine erkannte Firewall-Erweiterung.
- **Warum:** Das Plugin des Update-Dienstes war (vermutlich durch eine ältere Version von CLAUDIA) ausgeschaltet. Die Anmeldung beim Update-Dienst scheiterte mit "Resource not found", und niemand merkte es.
- **Wie:** actions.py (NEVER_DISABLE_SQL in jedem Ausschalt-Befehl, never_disable), checks/auto_updates.py (Zugriffsebene, health_verdict).

### Erweiterung vom PC installieren
- **Was:** Neue Aktion "Erweiterung vom PC installieren (Paket hochladen)" nach der Update-Suche: Das ZIP, das du im Browser beim Hersteller geladen hast, wird auf dem PC geprüft (ZIP, Joomla-Manifest, keine Pfade nach außen), über die SSH-Verbindung übertragen, auf dem Server mit der SHA-256-Prüfsumme verglichen und mit Joomlas eigenem Befehl installiert. Vorher Sicherung, ein älteres Paket wird abgelehnt, danach Versionskontrolle. Scheitert ein Update am Bot-Schutz des Herstellers, verweist die Meldung auf diese Aktion.
- **Warum:** Der Download-Server von JCE liefert Programmen wie curl nur eine 12 KB große Bot-Schutz-Seite statt des Pakets.
- **Wie:** extsums.inspect_upload, server.py (/api/upload-package, nur im Speicher), actions.py (_run_install_upload).

### Nur ein CLAUDIA zur Zeit, Wächter gegen Hänger
- **Was:** Ein zweiter Start holt das Fenster des laufenden CLAUDIA nach vorn, statt ein zweites Programm zu öffnen. Bleibt das Lebenszeichen der Seite bei sichtbarem Fenster 45 Sekunden aus, schreibt CLAUDIA einmal die Stapel aller Programmteile ins Protokoll.
- **Warum:** Zwei gleichzeitige Programme schreiben dieselben Dateien; bei einem weißen Fenster fehlte die Spur.
- **Wie:** instance.py (Sperrdatei, Bitte-Datei, Watchdog), window.py (focus), app.js (Lebenszeichen alle 5 Sekunden).

### Ordner, Selbsttest, Deinstallation
- **Was:** Protokolle, Zwischenspeicher und Sperrdatei liegen jetzt unter %LOCALAPPDATA%\CLAUDIA (Einstellungen, Verbindungen und Berichte bleiben, wo sie waren); alte Protokolle werden umgezogen. Der Selbsttest startet wie bei CONEJITO den Server in einem Wegwerf-Ordner und fragt Startseite, alle Oberflächen-Dateien und /api/init ab; die Codezeilen werden beim Bauen gezählt. Die Deinstallation im Programm und die über Windows entfernen dasselbe: Protokolle und Zwischenspeicher immer, Einstellungen und Verbindungen nur nach Rückfrage, Berichte in Dokumente nie.
- **Warum:** Gleiche Struktur wie CLAUDIOS und CONEJITO; die Deinstallation über Windows hinterließ Daten.
- **Wie:** paths.py, support.py, coreref.py, uninstall.py, claudia.iss (UninstallDelete, CurUninstallStepChanged), __main__.py (server_selftest), build_exe.py.

### Weniger Fehlalarme bei Erweiterungen
- **Was:** Mitgelieferte Zusatz-Erweiterungen (z. B. com_osmeta/extensions/*) gelten als Installationsdateien. "Lange nicht aktualisiert" meldet keine Kern-Erweiterungen und keine Teile eines Pakets mehr; hat Joomla die Update-Quelle kürzlich geprüft und liegt kein Update bereit, zählt die Erweiterung als aktuell, egal wie alt das Datum im Manifest ist. Paket-Sammlungen mit entpackten Unterordnern (Convert Forms, Helix Ultimate) werden geprüft statt "Paketaufbau nicht unterstützt".
- **Warum:** 114 fehlende Dateien, 37 alte Erweiterungen und 12 unbekannte Daten im Bericht waren größtenteils normal.
- **Wie:** checks/ext_integrity.py, checks/joomla_einstellungen.py, checks/auswertung_umgebung.py, extsums.resolve_package.

### Oberfläche
- **Was:** Die Hilfe hat eine stehende Seitenleiste, einen eigenen Schließen-Knopf und schließt mit Esc. Wird eine andere Webseite gewählt, während noch eine Verbindung besteht, trennt CLAUDIA sie nach einem Hinweis. Neue Fußzeile "vibecoded for humans not systems with Claude (Anthropic) by conejito-vipe · <Anzahl> Zeilen Python-Code."; die Anzahl wird beim Bauen gezählt und mit Tausenderpunkt gezeigt. Im Dashboard steht die Auswertung je Webseite (kritisch, prüfen, Info, gleich eingerückt); ein Klick auf eine Seite unter "Befunde je Seite" zeigt deren Auswertung, "Aktionen verwalten" ist nicht mehr leer. Das Support-Paket zeigt erst eine Vorschau und wird über "Speichern unter ..." abgelegt. Im Update-Fenster sitzt das X in der Ecke.
- **Warum:** Rückmeldungen vom 29.11.
- **Wie:** app.js, app.css, docs.js, docs.css, window.py (save_support_package), server.py.

### Startbild, Prüfung im Hintergrund, Update-Fenster, Support-Paket, Hilfe
- **Was:** (1) Die Programmdatei (exe) zeigt beim Start sofort ein Startbild (Windows), mindestens 2 Sekunden lang, bis das Programmfenster da ist. (2) Läuft eine Prüfung und du wechselst zu einer anderen Seite, blinkt der Schritt "Prüfung" langsam, du kommst jederzeit zurück; ist sie fertig, blinkt "Ergebnis", ohne dich wegzuschalten. (3) Auf der Prüfseite springen Radar und Text nicht mehr (feste Größen, lange Meldungen werden gekürzt). (4) Das Update-Fenster zeigt installierte und neue Version als Karten, "Das ist neu" und kompakte Schaltflächen in einer Reihe; die Release-Seite steht klein darunter. (5) Scheitert ein Erweiterungs-Update am Bot-Schutz, gibt es keine Wiederholungen mehr, sondern zwei Klicks: Paket im Browser laden, Paket vom PC installieren (mit Prüfsumme). (6) Support-Paket: sofortige Rückmeldung, Vorschau direkt unter dem Knopf, sichtbare Fehler, zuverlässig auch beim ersten Klick. (7) Hilfe: Schließen-Kreuz oben rechts am Fensterrand, Themenliste läuft beim Scrollen mit. (8) Fußzeile: "vibecoded for humans not systems by conejito-vipe with Claude (Anthropic) · N Zeilen Python-Code".
- **Warum:** Das Startbild fehlte im exe-Build, der Rückweg zu einer laufenden Prüfung fehlte, JCE liefert dem Programm nur eine Bot-Schutz-Seite, und das Support-Paket zeigte nach dem Klick nichts. Fehlalarme bei Erweiterungen: script.php gilt als Installationsdatei, vendor-Bibliotheken ohne Paketeintrag nur noch als Hinweis (die Hintertür-Suche prüft sie weiter).
- **Wie:** startsplash.py, exe_main.py, app.js/app.css (renderFrame, updateRun, renderUpdate, supportBox), docs.js/docs.css, actions.py (_run_update_extensions, Code 43).

## 3.1.3 (2026-11-28) - Radar dreht sich, Prüfungsansicht ohne Bildlauf, Statusleiste, Dashboard mit Profilnamen, "in Ordnung" ist grün

### Radar
- **Was:** Der Strahl dreht sich in der Prüfungsansicht immer und lässt die Funde aufleuchten, auch wenn in Windows die Animationseffekte ausgeschaltet sind.
- **Warum:** Bei ausgeschalteten Animationseffekten stand das Radar still.
- **Wie:** radar.js (Option motion), app.js.

### Prüfungsansicht und Statusleiste
- **Was:** Im Programmfenster gibt es keinen Bildlauf mehr, wenn alles hineinpasst; die Prüfungsansicht ist kompakter. Die Zeile "vibecoded with Claude ..." mit der Zahl der Programmzeilen steht unten rechts in der Statusleiste. "nur lesend" steht grün hinter der Verbindung, die doppelte Angabe rechts entfällt.
- **Warum:** Die Seite war immer 72 Pixel höher als der sichtbare Bereich, und unten blieb viel Platz ungenutzt.
- **Wie:** app.css (Mindesthöhe im Programmfenster), index.html, app.js.

### Dashboard
- **Was:** Jede Seite trägt den Namen ihres Verbindungsprofils als Überschrift (z. B. "Kinderperspektive"); Server und Ordner stehen klein darunter.
- **Warum:** Die langen Serveradressen waren unübersichtlich.
- **Wie:** server.py (Profilname je Seite), app.js.

### "In Ordnung" ist grün
- **Was:** Auflistungen wie Protokolldateien, geplante Aufgaben, bekannte Einbindungen, Servereinstellungen, JCE-Profile oder die Abdeckung der Protokolle gelten als Erläuterung. Prüfungen, die sonst nur "in Ordnung" melden, sind grün. Eine falsche Markierung bei "keine Sicherheits-Erweiterung" ist behoben; das bleibt ein Hinweis.
- **Warum:** Mehrere Prüfungen standen blau, obwohl im Detail alles in Ordnung war.
- **Wie:** checks/logs.py, database.py, dbarea.py, online.py, zusatz.py, security_ext.py.

### Setup
- **Was:** Die Seite "Bereit zur Installation" zeigt keine Bildlaufleisten mehr.
- **Warum:** Der Inhalt ist kurz, die Leisten störten.
- **Wie:** claudia.iss.

## 3.1.2 (2026-11-28) - Weißes Fenster beim Start, Abbrechen und Trennen, Abruf von außen, Setup bündig

### Weißes Fenster beim Start
- **Was:** Das Fenstersymbol setzt jetzt pywebview selbst im Fenster-Thread. Hängt der Start trotzdem, schreibt CLAUDIA nach 25 Sekunden die Stelle jedes Programmteils ins Protokoll und öffnet die Oberfläche nach 40 Sekunden zusätzlich im Standardbrowser.
- **Warum:** Nach dem ersten Start blieb das Fenster weiß und Windows meldete "reagiert nicht". Das Symbol wurde aus einem Hintergrund-Thread direkt am Fenster gesetzt; dabei konnten sich Fenster und Programm gegenseitig blockieren.
- **Wie:** window.py (start(icon=...), faulthandler.dump_traceback_later, Ausweg Browser).

### Abbrechen und Trennen
- **Was:** Abbrechen gibt die Prüfung nach spätestens vier Sekunden frei, auch wenn ein Test gerade auf eine Antwort wartet; ein neuer Lauf ist sofort möglich. Trennen beendet eine laufende Prüfung und schließt die Verbindung wirklich.
- **Warum:** Nach dem Abbrechen hieß es "Es läuft bereits eine Prüfung", und nach dem Trennen blieb die alte Verbindung im Hintergrund bestehen.
- **Wie:** server.py (cancel_run; ein abgelöster Lauf schreibt keine Ergebnisse mehr).

### Abruf von außen (Startseite und Standardadressen)
- **Was:** Ist die Startseite von diesem PC aus nicht erreichbar, werden die externen Tests sofort mit Begründung übersprungen. Sonst zeigt der Fortschritt jede Adresse, die Zeitgrenzen sind kürzer, und nach drei Fehlversuchen oder 45 Sekunden wird der Rest ausgelassen. Auch langsam tröpfelnde Antworten enden spätestens zur Frist.
- **Warum:** "Von außen: System und Version erkennen" stand über drei Minuten still (zwölf Adressen nacheinander bis zur Zeitgrenze) und reagierte kaum auf Abbrechen.
- **Wie:** checks/extern.py, checks/web.py.

### Abrufe von außen ohne Sperre der eigenen Adresse
- **Was:** Die Tests von außen rufen die Webseite mit 1,5 Sekunden Pause ab. Bremst die Seite (Antwort 429) oder antwortet sie dreimal nacheinander nicht, hört CLAUDIA mit allen weiteren Abrufen von außen auf und sagt das im Ergebnis, statt "alles in Ordnung" zu melden. Vor dem Start erklärt ein Hinweis, die eigene Internet-Adresse in der Firewall-Erweiterung bzw. beim Hoster freizuschalten.
- **Warum:** Nach den Abrufen typischer Fundorte (.env, Sicherungsdateien) war die Seite vom PC aus nicht mehr erreichbar, über Mobilfunk aber schon: Die eigene Adresse war gesperrt.
- **Wie:** checks/extern.py (site_fetch, Pause über CLAUDIA_SITE_PAUSE), app.js (Hinweis in der Testauswahl).

### Kleinigkeiten
- **Was:** Versionsangaben (z. B. "Joomla 6.2.1") gelten als Erläuterung, nicht als Hinweis. Zwischen den Voreinstellungen und "Protokolle auf deinen PC sichern" steht derselbe Abstand wie zwischen den anderen Kacheln. Im Setup beginnen Unterzeile und Inhalt auf jeder Seite bündig mit der Überschrift.
- **Warum:** Rückmeldungen nach dem Test von 3.1.1.
- **Wie:** checks/system.py, checks/wp.py, app.css, claudia.iss.

## 3.1.1 (2026-11-28) - JCE-Update, Startproblem, weniger Fehlalarme bei Erweiterungen, Oberfläche und Setup

### JCE und andere Erweiterungs-Updates
- **Was:** "Erweiterungen aktualisieren" lädt das Paket jetzt selbst auf den Server (nur https, auch bei Umleitungen), prüft, dass es ein ZIP ist, vergleicht die Prüfsumme des Herstellers und installiert dann aus der Datei. Liefert der Download-Server eine Hinweisseite statt des Pakets, wird es mit Browser-Kennung wiederholt und der Seitentitel ins Protokoll geschrieben.
- **Warum:** JCE 3.0.6 scheiterte viermal mit "Unable to install extension". Joomla hatte bei der Adresse index.php?...&file=pkg_jce_306.zip nur eine 11,7 KB kleine Seite geladen.
- **Wie:** actions.py nutzt für Updates denselben geprüften Weg wie die Installation von Sicherheits-Erweiterungen (extension:install --path statt --url).

### Programmprotokoll und Start
- **Was:** Die Windows- und Mac-Programmdatei schreibt ein Protokoll (Windows: %APPDATA%\CLAUDIA\protokoll\claudia.log), auch Abstürze. Bleibt das Fenster nach dem Start weiß, lädt CLAUDIA die Seite nach 15 Sekunden einmal neu. Nach dem Schließen endet der Prozess sicher. Das Support-Paket enthält die letzten Zeilen des Protokolls.
- **Warum:** Nach dem Schließen über das X blieb beim nächsten Start das Fenster weiß, und es gab kein Protokoll zur Fehlersuche.
- **Wie:** installer/exe_main.py (Protokoll, faulthandler, os._exit), window.py (Neuladen), support.py.

### Installationsprüfung in der Programmdatei
- **Was:** Die Meldung "PRUEFSUMMEN.txt fehlt" erscheint in der Windows-/Mac-Programmdatei nicht mehr.
- **Warum:** Dort stecken alle Programmteile in der Programmdatei selbst; eine Dateiliste gibt es nicht.
- **Wie:** integritaet.py erkennt die Programmdatei.

### Erweiterungen gegen das Paket des Herstellers: weniger Fehlalarme, Codefenster
- **Was:** Verglichen werden nur die Dateien, die das Manifest aufzählt (der admin-Ordner gehört nach administrator/). Paket-Sammlungen mit eingebettetem ZIP und ZIPs mit Oberordner werden geöffnet. Dateien einer gemeinsamen Bibliothek, die identisch mit der Datei aus einem anderen Paket sind (z. B. osmylicensesmanager von Joomlashack), und Dateien, die sich nur in Zeilenenden unterscheiden, gelten als in Ordnung. Echte Abweichungen zeigen ein Codefenster mit der Gegenüberstellung. Joomla-eigene Erweiterungen und Paket-Sammlungen stehen nicht mehr unter "nicht prüfbar"; Update-Adressen ohne https werden per https versucht.
- **Warum:** Der Bericht meldete 11 geänderte, 48 zusätzliche und 301 fehlende Dateien, die größtenteils aus der falschen Zuordnung stammten.
- **Wie:** extsums.py (resolve_package, target_entries, normalized_equal), checks/ext_integrity.py.

### Bedrohungslage
- **Was:** Zusatz-Plugins anderer Erweiterungen (z. B. das ConvertForms-Plugin für AcyMailing) werden nicht mehr mit dem Produkt verwechselt. Nennt eine Meldung die behobene Version und ist die installierte schon neuer, entfällt der Hinweis.
- **Warum:** Das ConvertForms-Plugin "acymailing" wurde als AcyMailing mit kritischer Lücke gemeldet.
- **Wie:** checks/threat.py (Plugin-Gruppen), intel.py (fixed_by_text).

### Ergebnisse: "in Ordnung" ist in Ordnung
- **Was:** Eine Prüfung, die nur Erläuterungen und ein "in Ordnung" enthält, steht als "In Ordnung" statt als "Hinweis".
- **Warum:** Hinweis oben, im Detail aber alles in Ordnung war widersprüchlich.
- **Wie:** model.py.

### Temp-Ordner
- **Was:** "Temp-Ordner leeren" zeigt Anzahl der Dateien und Größe je Ordner.
- **Warum:** Damit man entscheiden kann, ob sich das Leeren lohnt.
- **Wie:** actions.py.

### Oberfläche
- **Was:** Deinstallieren ist ein Papierkorb unten in der Seitenleiste. Die Symbole der Navigation behalten ihre Form (SVG statt Zeichen, die Windows als bunte Emojis zeigte). Aus Dashboard und Hilfe sind die Schritte wieder anklickbar. Die Leiste "Prüfung starten" und die Fußleiste verdecken die Bildlaufleiste nicht mehr. Die Fensterknöpfe zeigen beim Darüberfahren eine Farbe. Hinweis-Kästen (z. B. Update-Suche) sind im dunklen Design lesbar. Die Symbole im Dashboard sind normal groß. Der Radar zeigt nur gefundene Stufen in ihrer Farbe, kritische Funde in Rot (vorher Bernstein) nah an der Mitte, aber nie ganz darin.
- **Warum:** Rückmeldungen nach dem Test von 3.1.0.
- **Wie:** app.js, app.css, radar.js, index.html.

### Setup
- **Was:** Das Bild der Windows-Meldung ist kleiner und vollständig sichtbar, der Text steht bündig zur Überschrift, das kleine Logo oben rechts ist transparent, auf der letzten Seite steht das Logo mittig.
- **Warum:** Rückmeldungen nach dem Test von 3.1.0.
- **Wie:** claudia.iss, wizard.bmp, wizard_small.bmp (32 Bit mit Alphakanal), hinweis_smartscreen.bmp.

## 3.1.0 (2026-11-27) - Dashboard mit Diagrammen, Hilfe im Hauptfenster, Prüfung der Installation und Fehlerbehebungen

### Dashboard mit Diagrammen
- **Was:** Das Dashboard öffnet sich jetzt im Hauptfenster wie die Prüfung. Oben stehen Kennzahlen, darunter Balken je Seite, eine Auswertung in Sätzen, ein Verlaufsdiagramm mit kritischen Funden und Hinweisen und die Seiten im Detail. Die Befunde sind anklickbar und zeigen, was geprüft wird und warum es wichtig ist.
- **Warum:** Die Übersicht war nur Text und hatte keine Aussage auf einen Blick.
- **Wie:** Die Verlaufsdaten enthalten jetzt die Befunde der letzten Prüfung und den Verlauf je Seite (verlauf.py). Die Ansicht steht in app.js und app.css.

### Hilfe im selben Fenster
- **Was:** Handbuch, Prüfkatalog und Änderungsverlauf öffnen sich im Hauptfenster mit derselben Seitenleiste, nicht mehr in einem eigenen Fenster.
- **Warum:** Ein zweites Fenster passte nicht zur übrigen Oberfläche.
- **Wie:** Die Hilfe ist eine Ansicht wie Verbindung und Ergebnis, der Knopf Hilfe steht oben rechts.

### Oberfläche
- **Was:** Die Seitenleiste hat Symbole mit Text darunter und passt sich der Bildschirmhöhe an, ohne eigenen Scrollbalken. Sprache, Hilfe und Verbindung stehen oben. Die Fußleiste zeigt nur den Status. Der Innenbereich ist dunkel, das Blau kommt aus dem Logo. Die Version steht nur noch in der Titelleiste.
- **Warum:** Das Layout sollte dem festgelegten Entwurf "Leitstand Blau" entsprechen.
- **Wie:** index.html und app.css (Design 3.1).

### Fenster maximieren
- **Was:** Das Programmfenster lässt sich mit der Schaltfläche in der Titelleiste, per Doppelklick auf die Leiste oder mit Win+Pfeil nach oben maximieren und wieder verkleinern. Auch das Setup-Fenster hat jetzt eine Maximieren-Schaltfläche und lässt sich vergrößern.
- **Warum:** Auf großen Bildschirmen blieb das Fenster klein, und ein Maximieren per Tastatur wurde von der Oberfläche nicht erkannt.
- **Wie:** window.py meldet den echten Fensterzustand an die Seite (is_maximized, Ereignisse maximized und restored), app.js übernimmt ihn. Im Programmfenster war zudem der Abstand unter der Titelleiste doppelt (app.css). Im Setup ist WizardResizable aktiv (claudia.iss).

### Updates: Ladeanzeige
- **Was:** Während die Updatesuche läuft, erscheint eine Ladeanzeige. Der Text "null" bei der Anzeige der installierten Version ist weg.
- **Warum:** Ein Fehler bei der Anzeige der installierten Version.
- **Wie:** Die Ladeanzeige ersetzt den Text, und die Version fällt auf die Versionsangabe des Programms zurück.

### Sicherheits-Erweiterung installieren
- **Was:** Der Knopf "Installieren" steht jetzt direkt bei der Erweiterung, nicht unter der Liste. Die Bestätigung erscheint wie bisher unten.
- **Warum:** Man sollte beim gewünschten Werkzeug installieren können.
- **Wie:** securityOffer() in app.js.

### Joomla: Automatische Updates bleiben beim Abschalten der API an
- **Was:** Die Aktion "Joomla-API abschalten" schaltet die zwei Plugins des Update-Dienstes nicht mehr aus. Die automatischen Core-Updates laufen damit weiter.
- **Warum:** Die API-Plugins und die Plugins des Update-Dienstes überschnitten sich. Dadurch ging mit der API auch die Automatik aus.
- **Wie:** _run_disable_api schließt AUTOUPDATE_PLUGIN_SQL aus. Die Warnung im Katalog nennt die beiden Plugins.

### Joomla: Erweiterungen installieren (z. B. JCE)
- **Was:** Das Paket wird zuerst auf dem Server geladen, die Prüfsumme aus dem Herstellermanifest wird verglichen und erst dann installiert. Fehlt die Prüfsumme oder ist sie falsch, passiert nichts.
- **Warum:** Die Installation direkt aus dem Link schlug bei JCE 3.0.6 fehl.
- **Wie:** _joomla_install_checked in actions.py. Der Befehl extension:install --path installiert die lokal geladene Datei.

### Installation prüfen
- **Was:** CLAUDIA vergleicht die Dateien des Programms mit PRUEFSUMMEN.txt. Fehlt eine Datei oder ist sie verändert, erscheint oben eine Meldung mit der Liste. Fehlt die Liste selbst, wird das gesagt.
- **Warum:** Fehlende Dateien blieben bisher unbemerkt.
- **Wie:** claudia/integritaet.py, Endpunkt /api/integritaet.

### Setup
- **Was:** Auf der Abschlussseite steht das CLAUDIA-Logo. Vor dem Abschluss erklärt eine Seite die Windows-Meldung "Der Computer wurde durch Windows geschützt" mit dem Bild dazu. Das Setup erkennt eine ältere Version auch dann, wenn sie keinen Registry-Eintrag hat (z. B. die Python-Fassung).
- **Warum:** Die Meldung verunsichert Nutzer, und eine ältere Version wurde nicht erkannt.
- **Wie:** installer/claudia.iss, Bilder wizard.bmp, wizard_small.bmp und hinweis_smartscreen.bmp.

## 3.0.0 (2026-11-26) - Neue Oberfläche: Seitenleiste mit Logo, Fußleiste und das Blau des Logos

### Neue Oberfläche
- **Was:** Die Oberfläche wirkt jetzt wie ein Programm statt wie eine Webseite. Links steht eine Seitenleiste mit dem Logo, den vier Schritten (Verbindung, Tests auswählen, Prüfung, Ergebnis) und unten Updates, Dashboard und Hilfe. Unten steht eine feste Fußleiste mit dem Verbindungsstatus, der Sprachwahl und der Version; der bisherige Hinweistext steht unter dem Inhalt. Die Farben stammen aus dem Logo (Blau der Lupe als Akzent, dunkles Marineblau im dunklen Modus, helles Blau im hellen Modus). Ändert sich nichts an Funktionen, Prüfungen und Berichten.
- **Warum:** Der Entwurf "Leitstand Blau" wurde gewählt, weil er sich wie ein Desktop-Programm bedienen lässt und das Dashboard und die Hilfe immer erreichbar bleiben.
- **Wie:** Reine Änderung an app.css und index.html (Seitenleiste als feste Spalte, Fußleiste als eigenes Element), kleine Anpassung in app.js für Fußleiste und Version. Auf schmalen Fenstern (unter 760 px) rutscht die Seitenleiste wieder nach oben.

### Versionsnummer
- **Was:** Die erste Ziffer steigt auf 3, weil sich das Aussehen des Programms deutlich ändert.
- **Warum:** Nutzer erkennen so, dass es ein größerer Schritt ist.
- **Wie:** Version in claudia/__init__.py, pyproject.toml und installer/claudia.iss.

## 2.20.0 (2026-11-26) - Externer Modus: Prüfung nur von außen, ohne Serverzugang (alle sieben Systeme)

### Externer Modus
- **Was:** Auf der Startseite gibt es "Externer Modus: nur von außen prüfen (ohne Serverzugang)". Nötig ist nur die Adresse der Webseite. CLAUDIA erkennt das System selbst (Joomla, WordPress, Drupal, TYPO3, Contao, PrestaShop, Shopware) und zeigt nur die Prüfungen, die von außen möglich sind: 10 bis 11 je System (Quelltext, Sicherheits-Header, CSP, Cookies, TLS, Sperrliste, Bedrohungslage, offene Schnittstellen und Dateien des Systems plus die drei neuen Prüfungen unten). Der Bericht vermerkt den externen Modus.
- **Warum:** Wer kein SSH hat (Kundenseite, fremde Seite, Erstkontakt) bekam bisher nur eine kleine Auswahl und musste wissen, welche. Jetzt reicht die Adresse, und es ist klar, was geprüft wurde und was ohne Serverzugang nicht geprüft werden kann.
- **Wie:** CheckDef kennt "extern"; Settings.extern lässt die Engine alle anderen Prüfungen auslassen (Prüfungen mit lokaler Protokolldatei bleiben möglich). Beim Verbinden ruft App._connect_external Startseite und einige Standardadressen ab und wählt das System; es lässt sich auch von Hand wählen. Es entsteht keine SSH-Verbindung (runner ist None).

### Neue Prüfung: System und Version von außen (alle Systeme)
- **Was:** ext_fingerprint erkennt das System an Generator-Angabe, Ordnern, Kopfzeilen, Cookies und Anmeldeseiten und liest die Version, wo sie sichtbar ist: WordPress (Generator, Feed, readme.html), Joomla (Manifest, Sprachdatei), Drupal (CHANGELOG.txt, sonst nur die Hauptversion), TYPO3 (Anmeldeseite), Shopware (/api/_info/version). Bei Contao und PrestaShop ist die Version von außen nicht verlässlich lesbar; das steht offen im Bericht. Die Version wird online bewertet (WordPress stable-check, Joomla-Updateliste, Drupal-Releases, Packagist-Meldungen für TYPO3, Contao, PrestaShop, Shopware).
- **Warum:** Die Version entscheidet, ob bekannte Lücken offen sind. Was von außen lesbar ist, sieht auch ein Angreifer.
- **Wie:** Reine Funktionen detect() (gewichtete Merkmale, Mindestabstand zum Zweiten, sonst "nicht erkannt") und parse_version() in claudia/checks/extern.py. Aufrufe, die dieselbe Seite wie eine Fehlerseite liefern ("weiche 404"), zählen nicht.

### Neue Prüfung: sichtbare Erweiterungen (alle Systeme)
- **Was:** ext_components liest aus dem Quelltext, welche Plugins, Themes, Module, Komponenten, Erweiterungen oder Pakete eingebunden sind. WordPress: Version über readme.txt und Vergleich mit api.wordpress.org (veraltete Plugins werden gemeldet). PrestaShop: Version über config.xml der Module. Kernpakete (z. B. Contao-Kern, Shopware-Storefront) werden nicht aufgelistet.
- **Warum:** Erweiterungen sind der häufigste Einstieg; ihre Namen sind für jeden Besucher lesbar.
- **Wie:** Muster je System in claudia/checks/extern.py; höchstens 25 Zusatzabrufe, nur öffentliche Dateien.

### Neue Prüfung: vergessene und sensible Dateien (alle Systeme)
- **Was:** ext_files ruft typische Fundorte ab: .env, .git, Konfigurations-Sicherungen (wp-config.php.bak, configuration.php.bak, settings.php.bak, LocalConfiguration.php.bak u. a.), Datenbank-Dumps, ZIP-Sicherungen, Protokolle, Installationsordner, Verzeichnislisten, den privaten JWT-Schlüssel bei Shopware. Je System kommen eigene Pfade dazu (insgesamt über 70).
- **Warum:** Vergessene Sicherungen enthalten oft Zugangsdaten und werden täglich automatisch gesucht.
- **Wie:** Ein Treffer zählt nur bei Status 200, abweichender Fehlerseite und passendem Inhalt (Signatur je Datei). Inhalte werden nie gespeichert oder gemeldet, nur der Pfad.

### Schaltdatei: Freischaltung ohne neues Release (Vorbereitung)
- **Was:** CLAUDIA kann eine signierte Schaltdatei (SW1) annehmen, die Freischaltung und Sperren steuert. Sie wird im Fenster "Lizenz" in das Eingabefeld eingefügt und beim Start gelesen. Prüfung, Verbindung, Hilfe, Updates und der Rückweg bleiben immer frei. Es ist noch kein öffentlicher Schlüssel eingetragen: bis dahin wird jede Schaltdatei verworfen und es ändert sich nichts.
- **Warum:** Einstellungen lassen sich später ändern, ohne dass alle Nutzer ein neues Programm einspielen müssen.
- **Wie:** claudia/schalt.py prüft eine Ed25519-Unterschrift mit eigenem Zweck, die Schlüsselkennung und eine laufende Nummer, die nie sinken darf. Ungültige oder ältere Dateien ändern nichts. Der Abruf per Adresse (nur https, ohne Weiterleitung) ist vorhanden, aber abgeschaltet (SCHALT_URL leer); CLAUDIA bleibt vollständig offline.

### Intern
- **Was:** Neue Datei claudia/checks/extern.py, tests/test_extern.py (35 Tests); die Menge EXTERN_IDS in registry.py markiert die schon vorhandenen externen Prüfungen.
- **Warum:** Eine Liste an einer Stelle statt Markierungen in 14 Dateien.
- **Wie:** check(..., extern=True) oder Aufnahme in EXTERN_IDS; die drei neuen Kennungen stehen in common_checks der Systeme.

## 2.19.0 (2026-11-26) - Automatische Updates: jetzt auch für Drupal, TYPO3, Contao, PrestaShop, Shopware und WooCommerce

### Prüfung: Laufen die automatischen Updates wirklich? (alle Systeme)
- **Was:** Die Prüfung gibt es jetzt für alle sieben Systeme. Drupal: ob 'Update Manager' und 'Automatic Updates' eingeschaltet sind, wann Cron zuletzt lief und wann zuletzt nach Updates gesucht wurde, ob die Seite über Composer verwaltet wird. TYPO3: Scheduler-Aufgaben, überfällige Aufgaben, letzter Lauf. Contao: Cron-Zeitplan (tl_cron_job), Contao Manager im Webordner. PrestaShop: Module '1-Click-Upgrade' (autoupgrade) und 'Cronjobs', deren Version und letzter Lauf. Shopware: geplante Aufgaben (überfällig, fehlgeschlagen), Einstellungen zu auto_update, Composer. WooCommerce (bei WordPress): Action Scheduler, also überfällige und fehlgeschlagene Aufgaben. Jedes System zeigt eigene Texte; ausdrücklich gesagt wird, wenn ein System Kern-Updates nicht selbst einspielt (außer Drupal mit dem Modul 'Automatic Updates').
- **Warum:** Ein stillstehender Zeitplan ist die häufigste Ursache dafür, dass Update-Hinweise, Aufräumen und Hintergrundaufgaben ausbleiben, ohne dass es jemand merkt. Ob ein System sich selbst aktualisiert, ist bei diesen Systemen nicht die Regel; die Prüfung sagt das offen, statt eine Sicherheit vorzutäuschen.
- **Wie:** Nur lesende Abfragen (SELECT auf config, key_value, tx_scheduler_task, sys_registry, tl_cron_job, module, cronjobs, scheduled_task, actionscheduler_actions) und wenige lesende Shell-Aufrufe (composer.lock, contao-manager, crontab, Suche nach auto_update in Konfigurationsdateien). Fehlende Tabellen gelten als "nicht vorhanden", fehlender Datenbankzugang als "nicht prüfbar". Die Bewertung steckt in reinen Funktionen (claudia/checks/auto_updates_cms.py), die mit Beispieldaten geprüft werden. Noch nicht gegen echte Server geprüft: Tabellen- und Feldnamen sowie das Format der Zeitwerte; bei einer Abweichung erscheint die Zeile als "nicht prüfbar", nicht als Fehler.

### Intern
- **Was:** Neue Datei claudia/checks/auto_updates_cms.py und tests/test_auto_updates_cms.py; CheckDef kennt "texts" (eigene Texte je System).
- **Warum:** Eine Prüfung mit gleicher Kennung kann je System passende Beschreibungen zeigen, ohne vier Kopien.
- **Wie:** view() setzt nach der Textersetzung die Texte des jeweiligen Systems ein; die Zulassungsliste common_checks von Drupal (von TYPO3, Contao, PrestaShop, Shopware mitgenutzt) enthält "auto_updates".

## 2.18.0 (2026-11-24) - Einzelne Programmdatei und Release-Workflow

### Einzelne Programmdatei ohne Python-Einrichtung (Windows, Mac)
- **Was:** Zusätzlich zum bisherigen Paket gibt es CLAUDIA als einzelne Programmdatei: unter Windows als Installer (CLAUDIA-Setup-….exe) oder als tragbarer Ordner mit CLAUDIA.exe, auf dem Mac als CLAUDIA.app (Apple Silicon). Python und alle Bausteine sind enthalten; beim ersten Start wird nichts eingerichtet oder geladen. Diese Fassung aktualisiert sich nicht selbst: die Update-Anzeige verweist auf die Release-Seite, "Update installieren" ist dort nicht möglich. Bei der Deinstallation entfallen die Python-Umgebung und der Programmordner (die Datei bzw. App löscht man selbst); Berichte, Verbindungen und Einstellungen lassen sich wie bisher entfernen.
- **Warum:** Wer kein Python hat oder kein PowerShell-Skript starten möchte, kann CLAUDIA mit einem Doppelklick öffnen. Eine laufende Programmdatei kann ihren eigenen Programmcode nicht durch ein Update ersetzen; ein Versuch würde die Installation beschädigen.
- **Wie:** PyInstaller (tools/build_exe.py) packt den Programmcode samt Oberfläche, Hilfetexten, Sprachdateien und Listen in ein Paket; die Quelltexte liegen mit im Paket, weil das Kapitel "Technik" sie liest. Der Einstieg (installer/exe_main.py) lenkt fehlende Konsolenausgabe ins Leere und startet dieselbe Funktion wie das Python-Paket. "--selftest" prüft im gebauten Programm, ob alle Programmdaten vorhanden sind. appupdate.FROZEN sperrt install() ohne etwas zu laden oder zu ändern. Gebaut wird nur auf dem jeweiligen System (Windows und Mac lassen sich nicht auf Linux bauen), siehe Release-Workflow.

### Release-Workflow (GitHub Actions)
- **Was:** Der Workflow "Release" (nur auf Knopfdruck) führt die Tests aus, baut Paket, Windows-Installer, Windows-Ordner und Mac-App, prüft jede Programmdatei mit dem Selbsttest und legt dann direkt den GitHub-Release v<Version> an: Release Notes als Text, alle Dateien als Anhang, SHA256SUMS.txt und die Zeile "SHA-256: …" für die Prüfsumme des Pakets. Existiert das Tag schon, werden die Dateien ersetzt und der Text aktualisiert.
- **Warum:** Ein Lauf liefert alle Dateien mit zueinander passenden Prüfsummen; von Hand kann dabei nichts vergessen oder vertauscht werden. Das Programm installiert ein Update nur, wenn der Release CLAUDIA_v<Version>.zip und dessen SHA-256 enthält.
- **Wie:** Fünf Jobs (tests, package, windows, mac, release); nur der letzte hat Schreibrecht (contents: write), alle Aktionen sind auf einen Commit festgelegt. tools/release_body.py erzeugt SHA256SUMS.txt und den Text und lehnt ab, wenn RELEASE_NOTES.md nicht zur Version gehört oder das Paket fehlt. Prüfsummen weiterer Dateien stehen nur in SHA256SUMS.txt, nicht im Text, damit nie eine falsche Zeile als Prüfsumme des Pakets gelesen wird.

### Release Notes: Englisch mit Umschaltung auf Deutsch
- **Was:** Die Release Notes stehen auf GitHub zuerst auf Englisch, Deutsch folgt in einem aufklappbaren Block. Im Programm richtet sich die Anzeige nach der Sprache der Oberfläche. Der Text nennt nur, was technisch geändert wurde und warum.
- **Warum:** Auf GitHub liest eine internationale Leserschaft; das Programm soll trotzdem in der gewählten Sprache anzeigen.
- **Wie:** tools/build_release.py schreibt RELEASE_NOTES.md aus den Änderungstexten (beide Sprachen); appupdate.notes_for_lang schneidet den passenden Teil heraus und blendet Prüfsummenzeile und Dateiliste aus.

### Prüfung: Laufen die automatischen Updates wirklich?
- **Was:** Neue Prüfung (Joomla und WordPress). Joomla ab 5.4: prüft die Einstellung "Automatische Updates" und die Update-Quelle, die API-Plugins, die der Update-Dienst von joomla.org braucht, die Update-Quelle, ein bereitliegendes, aber nicht installiertes Kern-Update, Offline-Modus und Mailversand und ruft /api der eigenen Seite einmal mit und einmal ohne Browser-Kennung auf. Erkennt Firewall-Erweiterungen (z. B. HTProtect, Admin Tools), zeigt ihre Einstellungen zu API, Updates und Bot-Filtern und Einträge ihres Protokolls zu /api. WordPress: prüft WP-Cron (Zeitplan überfällig, wp-cron.php gesperrt, DISABLE_WP_CRON ohne Cronjob) und Versionsverwaltung im Ordner. Neue Aktion "API für automatische Joomla-Updates einschalten" (zwei Plugins, mit Sicherung und Rückgängig-Datei). Die Aktion "Joomla-API abschalten" und der Hinweis in der Prüfung "API-Zugang" nennen jetzt, dass damit die automatischen Core-Updates ab Joomla 5.4 entfallen.
- **Warum:** Die bisherige Prüfung "Lässt sich die Seite automatisch aktualisieren?" prüft nur, ob ein Update im Backend gelingt (Rechte, Platz, PHP). Eine Seite kann sich so problemlos von Hand aktualisieren lassen und trotzdem nie von selbst: Der Update-Dienst von joomla.org stößt die Updates über die API an, und eine Firewall, ein abgeschalteter API-Zugang oder eine falsche Update-Quelle verhindern das, ohne dass etwas auffällt.
- **Wie:** Rein lesende Abfragen (Einstellungen aus der Erweiterungstabelle, Update-Quellen, Aktivitätsprotokoll) und zwei Aufrufe von /api über curl des Servers (nur Statuscode, Antwortart, Server-Kennung). Eine Antwort gilt als "vor Joomla abgewiesen", wenn sie ein Fehlercode mit HTML statt JSON ist; unterscheiden sich die Antworten mit und ohne Browser-Kennung, wird ein Bot-Filter gemeldet. Einstellungen von Firewall-Erweiterungen werden nach Stichworten gefiltert, Werte mit Schlüssel-Bezug (token, secret, key, license) nicht angezeigt. Nicht prüfbar von hier: Zugriff von joomla.org und die Anmeldung beim Update-Dienst.

### Intern
- **Was:** Neue Dateien installer/exe_main.py, tools/build_exe.py, tools/release_body.py, .github/workflows/release.yml, tests/test_exe_build.py, claudia/checks/auto_updates.py, tests/test_auto_updates.py, tests/test_autoupdate_action.py; installer/claudia.iss kennt jetzt zusätzlich /DFrozenApp=1; der alte Workflow build-windows.yml entfällt (ersetzt durch release.yml).
- **Warum:** Ein einziger Weg zum Release statt zwei getrennter.
- **Wie:** Die Inno-Setup-Datei bleibt für beide Fassungen dieselbe (gleiche Programm-ID), damit eine Installation von der Python-Fassung auf die Programmdatei als Update läuft und alte Startdateien entfernt werden.

## 2.17.0 (2026-11-24) - Dashboard und mehr

### Dashboard: Übersicht, Vergleich, Verwaltung
- **Was:** Neuer Knopf "Dashboard". Er zeigt je Seite den letzten Stand, den Verlauf als Kurve, was seit der vorigen Prüfung neu, behoben oder unverändert ist, die Zahl der behobenen Funde und ausgeführten Aktionen sowie Hinweise (letzte Prüfung oder Sicherung zu alt). Nach der Verbindung zeigt es auch Sicherungen und Quarantäne-Ordner auf dem Server und bietet dafür Sicherung anlegen, alte Sicherungen löschen sowie Quarantäne zurückholen oder löschen an. Der Verlauf einer Seite lässt sich in zwei Schritten löschen.
- **Warum:** Wer mehrere Seiten betreut, sieht auf einen Blick, wo etwas offen ist und ob eine Behebung gewirkt hat.
- **Wie:** Nach jeder vollständig gelaufenen Prüfung und jeder ausgeführten Aktion schreibt CLAUDIA einen kurzen Eintrag in verlauf.json (nur Zeit, Seite, CMS, Version, Zählstände, Kurzbezeichnungen, Aktionen; keine Passwörter oder Dateiinhalte, keine Übertragung). Behoben gilt nur, wenn die Prüfung beim zweiten Mal wirklich gelaufen ist. Die Verwaltung nutzt die vorhandenen, getesteten Aktionen mit Vorschau und Bestätigung. Das Zurückspielen einer Vollsicherung gibt es bewusst nicht automatisch, weil es nicht rückgängig zu machen ist.

### Nachkontrolle, Sicherung prüfen, Export, Support-Paket
- **Was:** Im Dashboard erinnert die Nachkontrolle: Drei Tage nach einer Bereinigung (z. B. Schadcode entfernt, Konten gesperrt) erscheint ein Hinweis, die Seite noch einmal zu prüfen; die spätere Prüfung zeigt, ob seit vor der Bereinigung etwas Neues aufgetaucht ist. "Sicherung prüfen" öffnet die Archive einer Sicherung nur lesend und meldet, ob sie vollständig lesbar sind. Der Verlauf lässt sich als CSV und je Seite als Bericht (HTML) in den Berichte-Ordner speichern. Das Support-Paket ist eine kurze Textdatei für ein GitHub-Issue.
- **Warum:** Schadsoftware kommt oft zurück, und eine Sicherung, die sich nicht öffnen lässt, merkt man sonst erst im Ernstfall. Bei einem Fehler hilft ein Paket mit Versionen, Prüfstatus und Update-Protokoll mehr als eine Beschreibung aus dem Gedächtnis.
- **Wie:** Die Sicherungsprüfung nutzt gzip -t und tar tzf, ändert nichts und akzeptiert nur Sicherungen aus der Liste des Programms. In CSV-Dateien werden Zellen, die mit =, +, - oder @ beginnen, entschärft; der Bericht schreibt alle Texte HTML-sicher. Das Support-Paket enthält keine Passwörter, keine Serveradresse, keinen Benutzernamen, keinen Seitenordner und keine Texte der Funde.

### Digitale Unterschrift für Updates und Wissensdaten (vorbereitet)
- **Was:** Programm-Updates und neue Wissensdaten (Fundmuster, Schwachstellenlisten in advisories.json) können mit einer digitalen Unterschrift (Ed25519) geprüft werden. Neue Wissensdaten lädt CLAUDIA getrennt vom Programm und nutzt sie ab dem nächsten Lauf. Die Prüfung ist eingeschaltet, sobald im Programm ein öffentlicher Schlüssel des Autors hinterlegt ist; bis dahin gilt unverändert die Prüfsumme, und es wird nichts zusätzlich geladen.
- **Warum:** Die Prüfsumme steht auf derselben Release-Seite wie das Paket. Eine Unterschrift mit dem privaten Schlüssel des Autors, der nie im Programm liegt, schützt auch dann, wenn die Release-Seite verändert würde.
- **Wie:** Ohne gültige Unterschrift wird nichts installiert und nichts übernommen; eine Unterschrift gilt nur für ihren Zweck (Programm oder Wissensdaten). Wissensdaten müssen alle Abschnitte der mitgelieferten Fassung enthalten und einen neueren Stand haben, und die Unterschrift wird bei jedem Lesen erneut geprüft. Neues Werkzeug tools/signieren.py (Schlüsselpaar erzeugen, unterschreiben, prüfen); der private Schlüssel liegt nie im Repository.

### Intern
- **Was:** Neue Module claudia/verlauf.py, claudia/signatur.py, claudia/wissen.py und claudia/support.py, neue Tests (Verlauf, Dashboard-Erweiterungen, Signatur, Browser-Test des Dashboards); die Liste der noch nicht übersetzten Texte (tests/uebersetzung_offen.json) enthält die neuen Texte.
- **Warum:** Neue Funktionen sollen wie die übrigen mit Tests abgesichert sein, die Schutzfunktionen mit Wirksamkeitsbeweis und die Oberfläche im echten Browser.
- **Wie:** Verhalten der bisherigen Funktionen unverändert; die Aktion backup_now ist auch ohne vorherige Prüfung nutzbar, sobald verbunden wurde (für die Verwaltung im Dashboard).

## 2.16.1 (2026-11-23) - Härtung und Aufräumen

### Code-Prüfung: Eingaben, Laufzeit, XML
- **Was:** Eingaben aus der Konfiguration des Servers (Datenbankname, Präfix, Benutzer, Host und weitere) werden strenger geprüft: Ein angehängter Zeilenumbruch wurde bisher durchgelassen. Fremdes XML (Update-Listen, Erweiterungs-Manifeste) wird überall gleich und sicher gelesen, auch die Update-Liste von joomla.org. Zahlen aus Server-Ausgaben werden nur noch als echte Ziffern akzeptiert. Das Schwärzen von Zugangsdaten braucht bei Dateien mit sehr vielen unvollständigen Einträgen nicht mehr Minuten, sondern Sekunden. Abgebrochene Verbindungen zum lokalen Fenster erzeugen keine Fehlerausgabe mehr.
- **Warum:** Eine Code-Prüfung mit Angriffsmustern, Zufallseingaben und Last auf dem lokalen Server hat diese Stellen gefunden. Eine Lücke wurde nicht ausgenutzt, die Schutzfunktionen sind jetzt aber mit Tests samt Wirksamkeitsbeweis abgesichert.
- **Wie:** Neue Hilfsfunktionen util.parse_xml und util.digits; die Regeln der Eingabeprüfung enden mit \Z statt $. Neue Tests test_sicherheitsfunktionen.py (jede Schutzfunktion wird absichtlich entschärft, der Test muss dann scheitern) und test_stress_robustheit.py.

### Aufgeräumt
- **Was:** Doppelter Code zusammengeführt (gemeinsame Hilfsfunktionen der Bewertungen, Versionszyklus für TYPO3, Contao, PrestaShop und Shopware), ungenutzte Importe entfernt, die Werkzeug-Ordner .hypothesis, .pytest_cache und .ruff_cache kommen nicht mehr ins Paket, die GitHub-Actions sind auf feste Commit-Stände festgelegt.
- **Warum:** Weniger Kopien bedeuten weniger Abweichungen zwischen Kopien, das ist die häufigste Ursache für Lücken.
- **Wie:** Verhalten unverändert; bestehende Tests nicht verändert.

## 2.16.0 (2026-11-22) - Programm-Update

### CLAUDIA sucht beim Start nach neuen Versionen
- **Was:** Beim Start prüft CLAUDIA im Hintergrund, ob auf GitHub eine neuere Version vorliegt. Ein Fenster zeigt die Release Notes und bietet "Abbrechen", "Update überspringen" und "Update installieren" an; der Knopf "Updates" oben sucht auf Wunsch jederzeit.
- **Warum:** Neue Prüfungen und Korrekturen sollen ohne neues Herunterladen von Hand ankommen, aber nie ohne dein Einverständnis.
- **Wie:** Das Paket wird geladen, mit der veröffentlichten Prüfsumme (SHA-256) verglichen, der Programmordner gesichert und erst dann ausgetauscht. Bei einem Fehler wird der alte Stand automatisch wiederhergestellt und das Protokoll update.log geschrieben. Danach startet CLAUDIA neu; Verbindungen, Einstellungen und Berichte bleiben unverändert. Ohne veröffentlichte Prüfsumme wird nicht installiert, sondern auf die Release-Seite verwiesen.

## 2.15.0 (2026-11-22) - Weitere Einbruchswege

### Neue Prüfungen nach Recherche zu aktuellen Angriffen
- **Was:** Neu für WordPress: "Versteckter Code" (Code, der Benutzer verbirgt, unpassende db.php, versteckte PHP-Dateien, Platzhalter-Plugins, Dateinamen aus bekannten Angriffen) und "Versteckte Optionen" (Base64-Code in der Datenbank, WebSocket-Skripte in Plugin-Einstellungen). Neu für Joomla: "Bekannte Angriffe" (Helix3 unter 3.1.2, JCE unter 2.9.99.5, cox.json, Defacement-Skripte in Template-Parametern). Neu für alle Systeme: "Nicht löschbare Dateien und Ordner" (Einträge mit gesetztem Schreibschutz-Merkmal oder fremdem Besitzer, die sich auch bei richtigen Rechten nicht per FTP löschen lassen; beheben kann das nur der Hoster bzw. root) und "Spam für Suchmaschinen" (fremde Sitemaps, robots.txt, ads.txt). Erweitert: Die Skimmer-Suche meldet WebSocket-Verbindungen zu unbekannten Adressen und Code, der eine Administrator-Leiste oder ein Touch-Gerät prüft; die Prozess-Prüfung zeigt Shared-Memory-Segmente des Kontos.
- **Warum:** 2026 wurden selbstheilende WordPress-Schadsoftware (Dateien, Datenbank und Shared Memory gleichzeitig, mit unsichtbarem Administrator), die Helix3- und JCE-Lücken bei Joomla, Skimmer mit WebSocket in WooCommerce-Shops und Spam-Sitemaps beobachtet. Diese Spuren fehlten bisher.
- **Wie:** Alles ist rein lesend und zeigt Treffer als Hinweis, nicht als Beweis. Die Dateinamen und Versionen stammen aus öffentlichen Berichten; Angreifer ändern sie, deshalb ersetzt die Prüfung keine Bereinigung durch Fachleute.

### Name überall CLAUDIA
- **Was:** Das Release-Paket heißt jetzt CLAUDIA_v<Version>.zip und entpackt sich in den Ordner CLAUDIA; die Dokumentation heißt CLAUDIA_Dokumentation.html. Auch Anleitung, Handbuch und Installer schreiben den Namen und die Ordner Dokumente\CLAUDIA und %APPDATA%\CLAUDIA in Großbuchstaben.
- **Warum:** Der Name soll überall gleich aussehen.
- **Wie:** Vorhandene Daten bleiben erhalten (Windows unterscheidet Groß- und Kleinschreibung bei Ordnern nicht; unter Mac und Linux wird ein vorhandener Ordner weiter verwendet).

### Intern
- **Was:** Neue Datei claudia/checks/zusatz.py mit reinen Bewertungsfunktionen (evaluate_*), erweiterte skimmer.py und konto.py.
- **Warum:** Die Bewertung ist mit Beispieltexten prüfbar, ohne Server.
- **Wie:** Neuer Test test_zusatz.py; bestehende Tests wurden nur in den Prüfungszahlen angepasst (siehe Änderungsbericht).

## 2.14.0 (2026-11-22) - Installer

### Installer für Windows und Mac (ohne Administratorrechte)
- **Was:** Für Windows gibt es einen Installer (CLAUDIA-Setup-<Version>.exe), der CLAUDIA in deinen Benutzerordner (%LOCALAPPDATA%\\Programs\\CLAUDIA) installiert, mit Eintrag im Startmenü, auf Wunsch einer Verknüpfung auf dem Desktop und einem Eintrag unter „Installierte Apps“. Für den Mac gibt es install.command (Ziel ~/Applications/CLAUDIA). Beide erkennen eine vorhandene Installation und fragen, ob aktualisiert werden soll (bei niedrigerer Version), neu installiert oder zurückgestellt werden soll.
- **Warum:** Einfacher Einstieg ohne Entpacken und Suchen des Ordners; Update ohne Datenverlust.
- **Wie:** Beim Update werden nur Programmcode ersetzt; deine Verbindungen, Einstellungen und Berichte (Ordner CLAUDIA unter %APPDATA% bzw. ~/Library/Application Support) und die Python-Umgebung .venv bleiben erhalten. Der Installer braucht keine Administratorrechte, ist wie das Programm nicht code-signiert (SmartScreen-Hinweis siehe README) und wird auf GitHub (Actions, windows-latest) gebaut. Wurde CLAUDIA mit dem Installer eingerichtet, bietet „Deinstallieren“ im Programm den Programmordner nicht mehr an; der Weg ist dann Einstellungen > Apps.

### Intern
- **Was:** Neue Datei installer/claudia.iss (Inno Setup), Workflow .github/workflows/build-windows.yml (nur manuell), install.command, uninstall.installed_by_setup().
- **Warum:** Der Installer kann nur auf Windows gebaut werden; das Linux-Testsystem prüft Skripte und Logik.
- **Wie:** Neuer Test test_installer.py; der Installer selbst wird praktisch auf Windows und Mac geprüft.

## 2.13.0 (2026-11-21) - Shopware

### Shopware-Seiten werden erkannt und geprüft
- **Was:** CLAUDIA erkennt jetzt Shopware 6 (ab Version 6.5, Composer-Installation) und zeigt eigene Prüfungen: Kern (Version aus composer.lock, Support-Phase nach einer eingebauten Tabelle, Sicherheitsmeldungen von Packagist, Vergleich der Pakete shopware/core, administration und storefront mit dem Original von GitHub), Einstellungen (.env, Entwicklungsmodus, APP_SECRET, Rechte der .env und des privaten JWT-Schlüssels), frei abrufbare Dateien und Seiten, Pakete, Plugins und Apps (Sicherheitsmeldungen, soweit bei Packagist geführt), Administrator-Konten, HTTPS der Shop-Adressen, Integrationen mit Administratorrechten, Webhooks sowie Code in Erlebniswelten, Produkten, Kategorien, Textbausteinen und Einstellungen.
- **Warum:** Shopware-Shops werden wie die anderen Systeme angegriffen, meist über Plugins von Dritten. Typische Spuren sind ein neues Administrator-Konto, eine neue Integration mit vollen Rechten, ein Skript in einem Textbaustein (Zahlungsdaten-Abgreifer), ein Webhook zu einer fremden Adresse und eine abrufbare .env.
- **Wie:** Alles ist rein lesend. Die .env wird nur als Text gelesen und nie ausgeführt; Datenbank-Zugangsdaten, APP_SECRET, Mail-Zugangsdaten und Zugriffsschlüssel von Integrationen werden nie angezeigt oder gespeichert (vom APP_SECRET nur die Länge). Der Inhalt der JWT-Schlüsseldateien wird nicht gelesen, nur ihre Rechte. Shopware speichert keinen Zeitpunkt der letzten Anmeldung; dazu gibt es deshalb keine Aussage. Shopware 5 wird als nicht mehr unterstützt gemeldet, aber nicht geprüft. Für Shopware gibt es noch keine Lösungen auf Knopfdruck. Wichtig: Die Prüfungen wurden bisher nur an einer nachgebauten Testwelt erprobt, nicht an einem echten Shopware-Server; Antwortformate von Packagist und GitHub sowie Tabellen- und Feldnamen können abweichen. Fehlt etwas, melden die Prüfungen 'nicht prüfbar', statt zu raten. Rückmeldungen aus der Praxis sind willkommen (Testdaten-Ticket auf GitHub).

### Intern
- **Was:** Die Shopware-Prüfungen wurden mit einer nachgebauten Shopware-Testwelt (SQLite-Datenbank mit user, integration, webhook, sales_channel_domain, cms_slot_translation u. a.) abgesichert. Die Versionsvergleiche in den Sicherheitsmeldungen verstehen jetzt vierteilige Versionen (6.6.10.0); das gilt auch für PrestaShop (1.7.8.11).
- **Warum:** Mit dreiteiligen Versionen hätten Sicherheitsmeldungen zu Shopware und älteren PrestaShop-Versionen nie angeschlagen.
- **Wie:** Neue Tests; am Verhalten der übrigen Prüfungen ändert sich nichts.

## 2.12.0 (2026-11-21) - PrestaShop

### PrestaShop-Seiten werden erkannt und geprüft
- **Was:** CLAUDIA erkennt jetzt PrestaShop (Versionen 1.7, 8 und 9; 1.6 eingeschränkt) und zeigt eigene Prüfungen: Kern (Version aus app/AppKernel.php, Support-Phase nach einer eingebauten Tabelle, Sicherheitsmeldungen von Packagist, Vergleich der Ordner classes, controllers und src mit dem Original von GitHub), Einstellungen (parameters.php, Entwicklungsmodus, cookie_key, Installations- und Verwaltungsordner, Dateirechte), frei abrufbare Dateien und Seiten, Module und Overrides (Sicherheitsmeldungen, soweit ein Modul bei Packagist geführt wird), Mitarbeiterkonten und Super-Administratoren, HTTPS- und Webservice-Einstellungen sowie Code in Seiten, Produkten, Kategorien und Textblöcken.
- **Warum:** PrestaShop-Shops werden genauso angegriffen wie die anderen Systeme, meist über Module von Dritten. Typische Spuren sind ein neues Super-Administrator-Konto, ein Skript in einem Textblock (Zahlungsdaten-Abgreifer), ein liegengebliebener Installationsordner und eine abrufbare Einstellungsdatei.
- **Wie:** Alles ist rein lesend. Die Einstellungsdateien werden nur als Text gelesen und nie ausgeführt; Datenbank-Zugangsdaten, cookie_key, secret und Webservice-Schlüssel werden nie angezeigt oder gespeichert (vom cookie_key nur die Länge). Für PrestaShop gibt es noch keine Lösungen auf Knopfdruck. Wichtig: Die Prüfungen wurden bisher nur an einer nachgebauten Testwelt erprobt, nicht an einem echten PrestaShop-Server; Antwortformate von Packagist und GitHub sowie Tabellen- und Feldnamen können abweichen. Fehlt etwas, melden die Prüfungen 'nicht prüfbar', statt zu raten. Rückmeldungen aus der Praxis sind willkommen (Testdaten-Ticket auf GitHub).

### Intern
- **Was:** Die PrestaShop-Prüfungen wurden mit einer nachgebauten PrestaShop-Testwelt (SQLite-Datenbank mit ps_employee, ps_configuration, ps_webservice_*, ps_cms_lang u. a.) abgesichert.
- **Warum:** Ohne Test hätten Tippfehler in Abfragen oder Abschnittsmarken erst beim Praxistest auffallen können.
- **Wie:** Nur neue Tests; am Verhalten der übrigen Prüfungen ändert sich nichts.

## 2.11.0 (2026-11-21) - Contao

### Contao-Seiten werden erkannt und geprüft
- **Was:** CLAUDIA erkennt jetzt Contao (ab Version 4.13, Composer-Installation; ältere Versionen werden erkannt und als nicht mehr unterstützt gemeldet) und zeigt eigene Prüfungen: Kern (Version, Support-Ende nach einer eingebauten Tabelle, Sicherheitsmeldungen von Packagist, Vergleich der Kern-Pakete contao/core-bundle, manager-bundle und installation-bundle mit dem Original von GitHub), Einstellungen (.env, config/parameters.yaml, ältere localconfig.php: auffällige Befehle, Entwicklungsmodus, APP_DEBUG, APP_SECRET, TRUSTED_HOSTS, erlaubte Upload-Dateitypen und HTML-Tags, Mindest-Passwortlänge, Dateirechte), frei abrufbare Dateien, Install-Tool, Contao Manager und Entwicklungs-Eingang, Pakete aus composer.lock (Sicherheitsmeldungen von Packagist, Entwicklungs-Pakete auf dem Live-Server, eigene Pakete), Backend-Administratoren (auch ohne Zwei-Faktor-Anmeldung) und Code in Inhaltselementen, Modulen und Seitenlayouts. Dazu laufen die allgemeinen Prüfungen, die nichts Systemspezifisches lesen.
- **Warum:** Contao-Seiten werden genauso angegriffen wie die anderen Systeme, meist über veraltete Erweiterungen. Typische Spuren sind ein neues Administrator-Konto, ein Skript in einem Inhaltselement und eine liegengebliebene .env oder ein erreichbarer Contao Manager.
- **Wie:** Alles ist rein lesend. Die Einstellungsdateien werden nur als Text gelesen und nie ausgeführt; Datenbank-Zugangsdaten, APP_SECRET und Mail-Zugangsdaten werden nie angezeigt oder gespeichert (vom APP_SECRET nur die Länge). Für Contao gibt es noch keine Lösungen auf Knopfdruck. Grenzen: Die Original-Pakete von GitHub haben keine veröffentlichte Prüfsumme (nur die https-Quelle); Antwortformate von Packagist und GitHub sowie Tabellen- und Feldnamen von Contao sind noch nicht gegen einen echten Server geprüft; fehlt etwas, meldet die Prüfung 'nicht prüfbar'. Die Support-Tabelle stammt von endoflife.date (Stand 2026-11), weil contao.org nicht abrufbar war. Ein Contao-Logo wird nicht angezeigt, weil keine freigegebene Quelle vorliegt.

### Intern
- **Was:** Die Contao-Prüfungen wurden mit einer nachgebauten Contao-Testwelt (Composer, SQLite-Datenbank mit tl_user, tl_content, tl_module, tl_layout) abgesichert. Eine Prüfung fehlte bisher in der Technik-Doku-Liste (TYPO3), das ist behoben.
- **Warum:** Ohne Test hätten Tippfehler in Abfragen oder Abschnittsmarken erst beim Praxistest auffallen können.
- **Wie:** Reine Korrektur und Test; am Verhalten der übrigen Prüfungen ändert sich nichts.

## 2.10.1 (2026-11-20) - Lizenz

### Lizenz neu gefasst
- **Was:** Die Lizenz (LICENSE, LIZENZ.txt, Abschnitt in den READMEs) ist neu: nutzbar nur für Privatpersonen und gemeinnützige Organisationen, keine kommerzielle Nutzung, keine Änderung und keine Weitergabe ohne Zustimmung des Urhebers. Parteien und Gruppen, die vom Verfassungsschutz als rechtsextremistische Bestrebung eingestuft oder verboten sind, sind ausgeschlossen. Die Fußzeile heißt jetzt "vibecoded" und nennt conejito-vipe.
- **Warum:** Die bisherige Freeware-Lizenz erlaubte berufliche Nutzung, Änderung und Weitergabe. Das ist nicht mehr gewollt. Die Anknüpfung an den Verfassungsschutz macht den Ausschluss nachprüfbar.
- **Wie:** Reine Text-Änderung; am Programm und an den Prüfungen ändert sich nichts.

## 2.10.0 (2026-11-19) - TYPO3

### TYPO3-Seiten werden erkannt und geprüft
- **Was:** CLAUDIA erkennt jetzt TYPO3 (ab Version 11, klassische und Composer-Installation; ältere Versionen werden erkannt und als nicht mehr unterstützt gemeldet) und zeigt eigene Prüfungen: Kern (Version, Support-Ende, Sicherheitsmeldungen, Vergleich aller Dateien der Systemerweiterungen mit dem Original-Paket von get.typo3.org), Einstellungsdatei (settings.php und additional.php: auffällige Befehle, Fehlerausgabe, devIPmask, trustedHostsPattern, Schlüssellänge, Passwortverfahren, Schreibrechte, freigeschaltetes Install-Tool), frei abrufbare Dateien und Install-Tool, Erweiterungen (Sicherheitsmeldungen von Packagist, überholte Erweiterungen, Entwicklungs-Erweiterungen, eigene Pakete), Backend-Administratoren und Code in Inhalten und Templates. Dazu laufen die allgemeinen Prüfungen, die nichts Systemspezifisches lesen.
- **Warum:** TYPO3-Seiten werden genauso angegriffen wie Joomla, WordPress und Drupal, meist über veraltete Erweiterungen. Typische Spuren sind ein neues Administrator-Konto, ein Skript in einem Inhaltselement und ein dauerhaft freigeschaltetes Install-Tool.
- **Wie:** Alles ist rein lesend. Die Einstellungsdatei wird nur als Text gelesen und nie ausgeführt; Datenbank-Zugangsdaten, Verschlüsselungsschlüssel und Install-Tool-Passwort werden nie angezeigt oder gespeichert. Für TYPO3 gibt es noch keine Lösungen auf Knopfdruck und keine Sicherheits-Erweiterungen zum Installieren; das kommt nur nach ausdrücklicher Freigabe in einem späteren Release. Grenzen: Antwortformate von get.typo3.org und Packagist sowie Tabellen- und Feldnamen von TYPO3 sind noch nicht gegen einen echten Server geprüft; fehlt etwas, meldet die Prüfung 'nicht prüfbar'. Ein TYPO3-Logo wird nicht angezeigt, weil keine freigegebene Quelle vorliegt.

### Intern
- **Was:** Die Prüfung der Erweiterungsliste und die Abschnittsmarken der Server-Ausgabe wurden mit einer nachgebauten TYPO3-Testwelt (klassisch und Composer) abgesichert. Der Autorenname im Programm und in der Doku lautet jetzt conejito-vipe.
- **Warum:** Ein Abschnittsmarker in der Server-Ausgabe hätte die Erweiterungsliste nach der ersten Erweiterung abgeschnitten; das fiel erst im Test auf.
- **Wie:** Reine Korrektur und Test; am Verhalten der übrigen Prüfungen ändert sich nichts.

## 2.9.0 (2026-11-18) - Mac-Unterstützung

### CLAUDIA läuft auch auf dem Mac
- **Was:** Neue Startdatei start.command für macOS (Doppelklick im Finder). Sie sucht Python 3.9 oder neuer, richtet fehlendes Python automatisch ein (offizieller Installer von python.org, Signatur geprüft, macOS fragt nach dem Mac-Passwort) und startet CLAUDIA. Programmdaten liegen unter ~/Library/Application Support/CLAUDIA, Berichte unter ~/Documents/CLAUDIA/Berichte. Das Programmfenster hat auf dem Mac den normalen Fensterrahmen, das CLAUDIA-Symbol erscheint im Dock, Fehlermeldungen kommen als Mac-Fenster, und die Deinstallation nennt den Weg, das von start.command installierte Python zu entfernen.
- **Warum:** Auch Mac-Nutzer sollen ihre Seiten prüfen können, ohne etwas von Hand einzurichten. Windows und die Prüfungen bleiben unverändert.
- **Wie:** Das Programm startet sich auf Mac und Linux in einer eigenen Sitzung, damit es ein geschlossenes Terminal-Fenster überlebt. Das Release-Paket legt start.command mit Ausführrecht ab. Neue Tests prüfen die Startdatei (Syntax, Python-Suche), die Speicherorte, die Browser-Suche, das Fenster und das Paket; GitHub prüft zusätzlich auf einem macOS-Rechner. Grenze: Auf einem echten Mac ist das noch nicht getestet; Fenster, Dock-Symbol und die Python-Einrichtung zeigt erst dein Praxistest.

## 2.8.1 (2026-11-18) - Automatischer Testlauf auf GitHub

### Intern
- **Was:** Der automatische Testlauf auf GitHub ist repariert. Unter Linux läuft die ganze Testsuite, unter Windows nur die Auswahl aus tests/windows_tests.txt (Start, Fenster, Deinstallation, Icons, Berichte, Dokumentation). Die Tests funktionieren jetzt auch als normaler Benutzer (nicht nur als Administrator), lassen sich von einem auf dem Rechner echt installierten PHP nicht mehr beeinflussen, und Pillow sowie Python 3.9 werden im Testlauf richtig eingerichtet; die Browser-Tests laufen nur unter Python 3.13.
- **Warum:** Die Tests bauen einen Linux-Server nach (Linux-Befehle, Linux-Dateirechte), weil CLAUDIA dem Webserver Linux-Befehle schickt. Unter Windows kann das nicht gelingen. Der Lauf war deshalb rot, obwohl am Programm nichts kaputt war.
- **Wie:** Reine Test- und Werkzeug-Änderung; am Programm und an den Prüfungen ändert sich nichts. Grenze: Der Windows-Lauf ersetzt den Praxistest mit echtem Fenster und start.bat nicht.

## 2.8.0 (2026-11-17) - Drupal

### Drupal-Seiten werden erkannt und geprüft
- **Was:** CLAUDIA erkennt jetzt Drupal (ab Version 8; Drupal 7 wird erkannt und als nicht mehr unterstützt gemeldet) und zeigt eigene Prüfungen: Kern (Version, Sicherheitsupdates, Vergleich aller Dateien im Ordner core mit dem Original-Paket von drupal.org), settings.php (auffällige Befehle, update_free_access, trusted_host_patterns, Schreibrechte), frei abrufbare Dateien und Schnittstellen (settings.php, composer-Dateien, JSON:API, Installationsseite, Ordnerlisten), Module und Themes (Sicherheitsupdates, unsichere und nicht mehr betreute Versionen laut drupal.org), Administrator-Konten, Einstellungen in der Datenbank (Fehlermeldungen, offene Registrierung, Entwicklungsmodule, Rechte der Rolle der Besucher) und Code in Beiträgen, Blöcken und Kommentaren. Dazu laufen die allgemeinen Prüfungen, die nichts Systemspezifisches lesen (Webshells, PHP in Uploads, Rechte, Cronjobs, Zugriffsprotokolle, Header u. a.).
- **Warum:** Drupal-Seiten werden genauso angegriffen wie Joomla und WordPress, meist über veraltete Module. Die Muster (neues Administrator-Konto, Code in Inhalten, manipulierte Kerndateien) sind dieselben.
- **Wie:** Alles ist rein lesend. Die Verbindung zur Datenbank nutzt die Zugangsdaten aus der settings.php; sie werden nie angezeigt oder gespeichert. Für Drupal gibt es noch keine Lösungen auf Knopfdruck und keine Sicherheits-Erweiterungen zum Installieren; das kommt nur nach ausdrücklicher Freigabe in einem späteren Release. Grenzen: Antwortformat von updates.drupal.org sowie Tabellen- und Feldnamen von Drupal sind noch nicht gegen einen echten Server geprüft; fehlt etwas, meldet die Prüfung 'nicht prüfbar'. Das Drupal-Logo wird nicht angezeigt, weil keine freigegebene Quelle vorliegt.

### Intern
- **Was:** Der Umbau auf Profile (2.6.0) trägt jetzt ein drittes System; die Auswahl der gemeinsamen Prüfungen je System steht im Profil. Ein neuer Test-Läufer (tools/run_tests.py) wiederholt scheiternde, bekannt flackernde Tests zweimal und vermerkt das im Ergebnis.
- **Warum:** Mehr Systeme brauchen eine einheitliche Stelle für ihre Besonderheiten, und flackernde Tests sollen weder echte Fehler verdecken noch den Lauf unnötig scheitern lassen.
- **Wie:** Reiner Umbau und Test-Werkzeug; am Verhalten der Prüfungen ändert sich nichts. Das Ergebnis eines Laufs steht in tests/ERGEBNIS.txt, offene flackernde Tests nennen den Befehl für eine manuelle Wiederholung.

## 2.7.0 (2026-11-17) - WooCommerce-Prüfungen

### Neue Prüfungen für Onlineshops mit WooCommerce
- **Was:** Ist auf einer WordPress-Seite WooCommerce installiert, kommen sechs Prüfungen dazu: Überblick (installiert, aktiv, Datenbank-Update ausgeführt), API-Schlüssel (verwaiste, nie benutzte, lange unbenutzte und solche mit Schreibrecht), Webhooks (aktive Webhooks, die Bestell- oder Kundendaten an Auffang-Adressen, reine IP-Adressen oder unbekannte Empfänger senden), Zahlungsarten (eingeschaltete Zahlungsarten, Testmodus, Programmcode in Titeln und Beschreibungen), Konten mit der Rolle Shop-Manager (neu angelegte fallen auf) und frei abrufbare Shop-Daten (Bestell- und Kunden-Schnittstelle ohne Anmeldung, Protokolle und Ordnerlisten).
- **Warum:** Ein Shop sammelt Kundendaten und Zahlungen und wird deshalb gezielt angegriffen. Typische Spuren sind ein heimlich angelegter API-Schlüssel, ein Webhook, der jede Bestellung kopiert, oder ein Skript im Beschreibungstext einer Zahlungsart. Diese Dinge stehen in der Datenbank und werden von einer reinen Dateisuche nicht gefunden.
- **Wie:** Alles ist rein lesend. Schlüssel, Geheimwörter und Zugangsdaten der Zahlungsanbieter werden nie ausgegeben oder gespeichert. Ohne WooCommerce werden die Prüfungen mit einem Hinweis übersprungen. Die Prüfungen stehen im Bereich "Plugins & Themes" in einem eigenen Abschnitt "Onlineshop (WooCommerce) prüfen" und im Maßnahmenplan bei den Zugängen. Grenze: Die Namen der WooCommerce-Tabellen und -Einträge sind gegen einen echten Shop noch nicht geprüft; fehlt eine Tabelle, meldet die Prüfung "nicht prüfbar" statt zu raten. Zapier, Make und Slack (Adressen aus der offiziellen Dokumentation der Anbieter) geben nur einen Hinweis, weil ihre Adressen vielen Kunden gehören und nicht sagen, wem das Konto gehört. Empfänger von Webhooks, die Sie kennen, tragen Sie unter den erlaubten Adressen ein.

## 2.6.0 (2026-11-17) - Umbau auf Profile je System

### Profile je System
- **Was:** Alles, was sich zwischen Joomla und WordPress unterscheidet (Namen, Ordner, Pflichtmodule, Hinweise zum Einschalten, Store, Version, Verzeichnisse für Sicherheits-Erweiterungen), steht jetzt an einer Stelle im Profil des Systems. Die Prüfungen, der Bericht und der Server lesen dort nach, statt eigene Fallunterscheidungen zu haben.
- **Warum:** Weitere Systeme (zum Beispiel WooCommerce, Drupal, TYPO3) lassen sich später ergänzen, indem man ein Profil anlegt, ohne an vielen Stellen im Programm zu suchen.
- **Wie:** Reiner Umbau, das Verhalten ist gleich geblieben. Die bestehenden Tests liefen unverändert durch; neu ist ein Test, der prüft, dass jedes Profil vollständig ist. Stellen, die wirklich anders arbeiten (zum Beispiel das Lesen der Konfiguration und die WordPress-eigenen Prüfungen), bleiben vorerst getrennt.

## 2.5.0 (2026-11-16) - Radar, neue Prüfungen, Hoster-Liste, Oberfläche

### Radar-Anzeige während der Prüfung
- **Was:** Zusätzlich zu den Texten zeigt die laufende Prüfung ein Radar. Jeder Test ist ein Punkt, der beim Ergebnis aufleuchtet; die gerade laufende Prüfung ist hervorgehoben, kritische Funde erscheinen kräftig in Bernstein.
- **Warum:** Wer das Fenster nebenbei offen lässt, sieht auf einen Blick, wie weit die Prüfung ist und ob etwas Auffälliges dabei ist.
- **Wie:** Die Anzeige ist nur eine Zugabe und ändert keine Ergebnisse. Bei "Animationen reduzieren" in Windows erscheint ein ruhiges Standbild.

### Neue Prüfung: DNS-Änderungen
- **Was:** Die Prüfung "DNS-Änderungen seit der gespeicherten Basis" vergleicht Nameserver, Mail-Server, Adresse der Webseite, SPF und DMARC mit einem Stand, den du früher gespeichert hast, und meldet entfernte und neue Einträge.
- **Warum:** Wer Konto oder Domain übernimmt, ändert oft DNS-Einträge, zum Beispiel für Phishing-Mails oder Weiterleitungen. Eine Abweichung vom gespeicherten Stand fällt sofort auf.
- **Wie:** Es werden nur öffentliche DNS-Einträge über den Server abgefragt und nur mit deinem Häkchen auf deinem Computer gespeichert. Ist ein Eintrag nicht abfragbar, wird er nicht verglichen.

### Vergleich mit der Basis: .htaccess und .user.ini
- **Was:** Änderungen an .htaccess- und .user.ini-Dateien erscheinen im Vergleich immer als eigener Befund, auch wenn sich bei einem Update viele andere Dateien ändern.
- **Warum:** In diesen Dateien lassen sich Weiterleitungen und vor jede Seite geladener Fremdcode verstecken. Bisher gingen sie bei vielen Änderungen in der Masse unter.
- **Wie:** Neue .htaccess-Dateien in Upload-Ordnern bleiben weiterhin ein eigener, kritischer Befund.

### Neue Prüfungen: Joomla-Einstellungen, Umgebung, Mailversand
- **Was:** Joomla-Einstellungen aus der Datenbank (Textfilter, erlaubte Upload-Endungen, Registrierung, Zwei-Faktor-Anmeldung, Admin-Anmeldungen, Alter der Erweiterungen), WordPress-Zwei-Faktor, Klartext-Zugangsdaten, Alter der letzten Sicherung, TLS-Versionen, Cookie-Schutz, veraltete JavaScript-Bibliotheken und der Mailversand (eingeschränkt: Absender, Mailprotokoll, Warteschlange).
- **Warum:** Viele Einfallstore liegen in Einstellungen und nicht in Dateien. Offene Registrierung, fehlende Zwei-Faktor-Anmeldung oder eine uralte Sicherung fallen sonst nicht auf.
- **Wie:** Nur lesend. Die Feldnamen der Joomla-Tabellen wurden nur gegen nachgebildete Daten geprüft, nicht gegen eine echte Joomla-Datenbank. Neue Gruppe "Joomla-Einstellungen".

### Hoster-Liste statt Maßnahmenplan
- **Was:** Der Bereich "Maßnahmenplan (Empfehlung)" entfällt, weil er die Hinweise darunter doppelte. Neu ist eine Liste aller Punkte, die nur der Hoster ändern kann, samt vorbereiteter Mail an den Support. Im Bericht steht sie ebenfalls.
- **Warum:** Einstellungen wie gesperrte PHP-Funktionen, PHP-Version oder Mailserver lassen sich im Programm nicht ändern. Die Liste spart das Zusammensuchen.
- **Wie:** Die Texte sind Vorschläge; bitte vor dem Absenden lesen. "Zuerst ein Rückweg" steht jetzt rot, die Abstände vor "Warnung" und "Sicherung vorher" sind einheitlich.

### Klarere Befunde
- **Was:** Zugriffsprotokolle: Abgewehrte oder nicht gefundene Zugriffe sind überall grün, erfolgreiche rot. Reste abgebrochener Updates: Es wird nach update.php gesucht (extract.php gehört zum Joomla-Kern). Fehlende Paketdateien (zum Beispiel 1082 PHP-Dateien) werden erklärt und nach Installationsdateien getrennt. SPF mit ?all wird erklärt. "Gefährliche Funktionen" zeigt, welche Erweiterungen sie verwenden. Unbekannte Datei im Kernordner: Die rote Markierung zeigt die Stelle, eindeutige Zuordnung eigene/fremde Datei.
- **Warum:** Befunde sollen eindeutig sein und erklären, was zu tun ist.
- **Wie:** Die Zuordnung von extract.php beruht auf einem Schluss (gleiche Änderungszeit wie ein Kerndatei) und wurde nicht an einer echten Installation geprüft.

### Oberfläche
- **Was:** Deinstallations-Dialog neu aufgebaut (Schließen-Knopf oben rechts, Knöpfe unten fest, gleiche Größe wie im Hauptfenster, nichts ragt über die Bildlaufleiste). Logo bündig mit der Linie unter der Navigation. Link zur Anleitung für den Safe-Browsing-Schlüssel im Startformular und im Befund; Adressen in Befunden sind anklickbar. Empfehlungen für Erweiterungen: erst frei nutzbare, dann unter eigener Überschrift weitere. Das Hilfefenster bleibt während der Prüfung bedienbar und verschiebbar. Ordner früherer Versionen werden beim Start übernommen (umbenannt, sonst kopiert und geprüft).
- **Warum:** Einheitliche Größen, Abstände und Beschriftungen in allen Fenstern; der Link spart die Suche nach der Anleitung für den Safe-Browsing-Schlüssel.
- **Wie:** Nur unter Linux im Browser getestet, noch nicht im Windows-Fenster.

## 2.4.1 (2026-11-14) - Härtung, Integrität, Maßnahmenplan, weniger Fehlalarme

### Härtung per Knopfdruck
- **Was:** Neue Aktionen für fehlende Sicherheits-Header, HSTS (rot markiert, mit zweiter Bestätigung), Ordnerlisten, XML-RPC (WordPress) und Dateirechte. Neu ist auch die Aktion "Joomla-API (Web-Services) abschalten".
- **Warum:** Viele Einfallstore sind keine Schadsoftware, sondern offene Türen, die sich mit wenigen Änderungen schließen lassen.
- **Wie:** Jede Aktion zeigt vorher die Befehle, legt eine geprüfte Sicherung an, bricht ohne gültige Sicherung ab und nennt den Rückweg (meist rueckgaengig.sql oder rueckgaengig.txt).

### Integrität von Themes und Erweiterungen
- **Was:** Neue Prüfungen vergleichen WordPress-Themes und Joomla-Erweiterungen mit dem Originalpaket des Herstellers. Dazu kommt die Prüfung "E-Mail-Schutz (SPF, DMARC, DKIM)".
- **Warum:** Eine veränderte Datei in einem Theme oder einer Erweiterung ist ein häufiger Weg für Hintertüren, und fehlender E-Mail-Schutz erleichtert Betrug im Namen der Seite.
- **Wie:** Nur lesend. Die Vergleiche wurden bisher nur mit nachgebildeten Antworten getestet, nicht gegen echte Server.

### Maßnahmenplan und Erinnerung
- **Was:** Das Ergebnis zeigt einen Maßnahmenplan in sinnvoller Reihenfolge (erst sichern, dann Schadcode entfernen, dann Zugänge erneuern). Nach 14 Tagen erinnert das Programm an einen neuen Vergleich mit der gespeicherten Basis.
- **Warum:** Passwörter vor dem Entfernen des Schadcodes zu erneuern, hilft nicht. Und ein alter Vergleich sagt wenig über den heutigen Zustand.
- **Wie:** Der Plan ist eine Empfehlung und kein Beweis, dass die Seite sauber ist. Die Erinnerung braucht keinen Hintergrunddienst.

### Weniger Fehlalarme, klarere Farben
- **Was:** Entwicklungsdateien von Bibliotheken im Joomla-Kern und Zuweisungen in Sicherheits-Erweiterungen lösen keinen kritischen Fund mehr aus. Treffer ohne Befehl sind grün. In der Angriffsliste sind abgewehrte Versuche grün, nur erfolgreiche rot.
- **Warum:** Zu viele rote Meldungen verdecken die echten.
- **Wie:** Fundstellen mit Befehl bleiben rot. Die Erkennung beruht weiter auf bekannten Mustern.

### Sicherheits-Erweiterung und Sicherungsordner
- **Was:** Die Empfehlung einer Sicherheits-Erweiterung steht nur noch oben. Sicherungsordner auf dem Server heißen jetzt claudia-sicherung-... (Quarantäne: claudia-quarantaene-...); Ordner früherer Versionen bleiben sichtbar und löschbar.
- **Warum:** Der Name soll zum Programm passen, und die Empfehlung soll nicht doppelt erscheinen.
- **Wie:** Direkt installierbar sind WordPress-Erweiterungen und bei Joomla Securitycheck, HTProtect und Admin Tools Core (Update-Server laut Manifest des Pakets, nur gegen nachgebildete Antworten getestet). Die übrigen Joomla-Erweiterungen bleiben ein Link zur Store-Seite.

### Programmfenster, Start und Deinstallation
- **Was:** Das Fenster öffnet mittig, lässt sich in der Größe ändern und wird mit dem X beendet. Die Hilfe hat ein X. Der rote Knopf "Deinstallieren" steht über der Fußzeile. start.bat richtet Python selbst ein und legt eine Verknüpfung mit Symbol an. Hat start.bat Python von python.org installiert, nennt die Deinstallation den Windows-Weg zum Entfernen.
- **Warum:** Wer ohne Python-Erfahrung startet, soll nicht ohne Ergebnis dastehen.
- **Wie:** Nur unter Linux getestet, noch nicht unter Windows.

### Hinweis zu Windows und Virenschutz
- **Was:** README und Handbuch weisen darauf hin, dass Windows oder ein Virenschutz CLAUDIA als Schadsoftware melden kann.
- **Warum:** CLAUDIA baut SSH-Verbindungen auf, und genau das erkennen Schutzprogramme.
- **Wie:** Das Programm verbindet sich nur, wenn du es willst, und nur verschlüsselt.

## 2.4.0 (2026-11-11) - Neue Prüfungen, zwei neue Aktionen, neues Aussehen

### Vergleich mit gespeicherter Basis
- **Was:** Neue Prüfung "Vergleich mit gespeicherter Basis". Sie berechnet SHA-256-Prüfsummen aller PHP-, JS- und .htaccess-Dateien und listet die Upload-Ordner. Verglichen wird mit einem Lauf, den du früher selbst gespeichert hast; gemeldet werden neue, geänderte und gelöschte Dateien. Eine neue PHP-Datei in einem Upload-Ordner ist kritisch.
- **Warum:** Gegen einen Zustand, den du für sauber hältst, fällt jede Abweichung auf, auch wenn der Code selbst unauffällig aussieht.
- **Wie:** Gespeichert wird nur mit gesetztem Häkchen und nur auf deinem Computer (Pfade und Prüfsummen, keine Inhalte, keine Zugangsdaten). Im Ergebnis zeigt die Prüfung, ob eine Basis vorhanden ist, und bietet "Basis löschen" an. Ehrliche Grenzen: Nach einem Update ändern sich viele Dateien (ab 150 Änderungen meldet die Prüfung "vermutlich ein Update"); speichere die Basis dann neu. Auf Shared Hosting kann der Lauf einige Minuten dauern (Belastung "hoch", höchstens 30.000 Dateien bis 2 MB).

### Plugins gegen das Original prüfen (WordPress)
- **Was:** Neue Prüfung "Plugin-Dateien gegen das Original prüfen". Für jedes installierte Plugin ruft das Programm die veröffentlichten Prüfsummen von wordpress.org ab und vergleicht sie mit den Dateien auf dem Server.
- **Warum:** Ein verändertes Plugin ist ein häufiger Weg für Hintertüren, auch wenn die Versionsnummer unauffällig ist.
- **Wie:** Geänderte PHP-Dateien sind kritisch, zusätzliche PHP-Dateien eine Warnung, fehlende Dateien ein Hinweis. Plugins ohne Prüfsummen (Premium, nicht auf wordpress.org) werden als "nicht prüfbar" gemeldet. Es werden einzelne Abrufe nacheinander gemacht, höchstens 60 Plugins (einstellbar). Ehrliche Grenze: Die Auswertung ist gegen Beispieldaten getestet, nicht gegen die Live-Schnittstelle.

### Skimmer-Suche (Kartendaten-Diebstahl)
- **Was:** Neue Prüfung "Skimmer-Suche". Sie sucht in Dateien nach Code, der Kartenfelder ausliest und an eine fremde Adresse sendet.
- **Warum:** Skimmer in Online-Shops stehlen Zahlungsdaten und fallen kaum auf.
- **Wie:** Gemeldet wird nur, wenn Kartenfelder, ein Sendeaufruf und eine fremde Adresse in derselben Datei vorkommen (eigene Adresse, bekannte Zahlungsanbieter und eine eigene Liste sind ausgenommen). Verschleierter Code ist kritisch, sonst Warnung; verschleierte Skript-Lader werden als Hinweis gelistet. Ehrliche Grenze: Das ist eine Mustersuche und kein Beweis; ein Shop mit eigener Zahlungsanbindung kann einen Treffer auslösen.

### Weitere Installationen: Schnellscan
- **Was:** Die Prüfung "Weitere Webseiten auf demselben Webspace" kann auf Wunsch jede gefundene Installation kurz untersuchen (Optionen: Schnellscan, Auswahl der Namen, Zeitgrenze).
- **Warum:** Eine vergessene Zweitseite ist oft die Einbruchstelle für den ganzen Webspace.
- **Wie:** Höchstens 10 Installationen, nur lesend: PHP in Upload-Ordnern (kritisch), Hintertür-Muster (Warnung), veraltete Version (Warnung).

### Joomla-API ohne Anmeldung (CVE-2023-23752)
- **Was:** Neue Prüfung "Joomla-API: Konfiguration ohne Anmeldung". Ein einzelner Abruf von diesem PC aus, nur bei Joomla 4.0.0 bis 4.2.7 oder unbekannter Version.
- **Warum:** Die Lücke gibt jedem Besucher die Datenbank-Zugangsdaten und wird massenhaft ausgenutzt.
- **Wie:** Die Antwort wird nie angezeigt oder gespeichert; gemeldet wird nur, ob Zugangsdaten sichtbar sind.

### Sicherungen anderer Tools: Abruf von außen
- **Was:** Die Prüfung "Sicherungs-Tool vorhanden?" prüft zusätzlich, ob die Sicherungen von Akeeba, UpdraftPlus u. a. von außen abrufbar sind.
- **Warum:** Eine öffentlich abrufbare Sicherung enthält Datenbank und Zugangsdaten; sie kann außerdem den Befall enthalten.
- **Wie:** Je Speicherordner ein einzelner Abruf der neuesten Datei, nur die ersten Bytes, der Inhalt wird nie gezeigt.

### Genauere Dateiprüfungen
- **Was:** Die Hintertür-Suche findet jetzt auch PHP-Code in Dateien, die wie Bilder oder Textdateien aussehen (Bildkopf mit PHP dahinter, include auf Bild- oder Textdateien). "Kürzlich geänderte Dateien" wertet zusätzlich die Statusänderung (ctime) aus, höchstens als Hinweis oder Warnung.
- **Warum:** Angreifer tarnen Code als Bild. Und das Änderungsdatum lässt sich fälschen, die Statusänderung nicht so leicht.
- **Wie:** Dateigröße ist begrenzt. Nach "Schreibrecht für alle entfernen" ändert sich die ctime vieler Dateien; das Ergebnis weist darauf hin.

### Weniger Fehlalarme durch bekannte Erweiterungen
- **Was:** Dateien bekannter Sicherheits- und Sicherungs-Erweiterungen werden nicht mehr als Hintertür gemeldet.
- **Warum:** Früher genügte ein Stichwort im Pfad; eine Hintertür namens akeeba.php im Bilder-Ordner wäre durchgerutscht.
- **Wie:** Die Positivliste (known_tools.json, mit Stand-Datum) gilt nur, wenn der Pfad im Ordner der Erweiterung liegt UND der Inhalt deren Kennung enthält.

### Neue Aktion: .htaccess im Hauptordner zurücksetzen
- **Was:** Ersetzt die .htaccess im Hauptordner durch die Standarddatei (Joomla: htaccess.txt aus dem geprüften Original-Paket, WordPress: Standardblock). Harmlose eigene Regeln und Blöcke bekannter Plugins werden auf Wunsch übernommen.
- **Warum:** Eine manipulierte .htaccess leitet Besucher um oder führt Code aus, ohne dass eine Datei auffällt.
- **Wie:** Die Vorschau zeigt jede Änderung als Vergleich (rot = entfällt, grün = neu). Auffällige Regeln und auto_prepend_file werden nicht übernommen. Die alte Datei liegt als htaccess.vorher im Sicherungsordner, dazu rueckgaengig.txt. Danach ruft das Programm die Startseite ab; bei einem Serverfehler wird der alte Stand sofort hergestellt.

### Neue Aktion: Eingeschleusten Code in der Datenbank entfernen
- **Was:** Entfernt aus den von dir gewählten Datenbank-Einträgen genau die Skript- und Frame-Blöcke, die die Prüfung als schädlich oder verdächtig eingestuft hat. Der Rest des Eintrags bleibt.
- **Warum:** Schadcode in Artikeln, Modulen und Optionen kehrt sonst nach jedem Aufräumen der Dateien zurück.
- **Wie:** Vorschau je Eintrag; vorher wird der alte Wert jedes Eintrags als UPDATE-Befehl in rueckgaengig.sql gesichert und geprüft, ohne gültige Sicherung bricht die Aktion ab. Nicht angefasst werden serialisierte WordPress-Werte, Werte über 1 MB und Einträge ohne eindeutigen Treffer; der Grund steht im Ergebnis. Danach Cache leeren und neu prüfen.

### Joomla-Erweiterungen aus dem Verzeichnis: Installation nur mit geprüfter Adresse
- **Was:** Das Programm installiert eine Joomla-Erweiterung nur, wenn der Hersteller eine öffentliche Update-Adresse (https) anbietet, die Erweiterung ohne Bezahlschranke nutzbar ist und der Eintrag ein Stand-Datum trägt. Sonst zeigt die Karte den Link zum Verzeichnis und eine Anleitung "Von URL installieren".
- **Warum:** Eine nicht geprüfte Adresse soll nie unbemerkt zu einer Installation führen.
- **Wie:** Derzeit ist nur Akeeba Backup so hinterlegt; weitere Adressen werden erst nach Prüfung aufgenommen.

### Neues Aussehen: Start-, Programm- und Deinstallationsfenster
- **Was:** Start-, Deinstallations- und Programmfenster haben dasselbe Aussehen: rahmenlos mit abgerundeten Ecken, Schatten, orangem Namensfeld "CLAUDIA", Logo, schmalem orangem Fortschrittsbalken. Neues Logo und neues Favicon. Das Programmfenster hat eine eigene Titelleiste mit Minimieren, Maximieren und Schließen. Im Programmfenster steht der Name CLAUDIA als orange Schrift ohne Feld; Logo und Name sind auf der Seite um 40 % größer. Der Name wird überall CLAUDIA geschrieben (Oberfläche, Berichte, Dokumentation). Ordner- und Dateinamen auf dem PC (z. B. %APPDATA%\CLAUDIA) bleiben unverändert, damit vorhandene Profile gefunden werden. Die frühere Zeile mit dem Akronym unter dem Namen entfällt.
- **Warum:** Ein einheitlicher, ruhiger Auftritt; das Startfenster zeigt den Fortschritt in Prozent.
- **Wie:** Das Startfenster benutzt PySide6 (Paket PySide6-Essentials, etwa 80 MB, wird beim ersten Start in der Python-Umgebung eingerichtet). Beim allerersten Start läuft diese Einrichtung noch in der Konsole, weil PySide6 erst danach vorhanden ist. Schlägt die Einrichtung fehl, nutzt das Programm ein einfaches tkinter-Fenster im gleichen Farbton (ohne Schatten und runde Ecken). Beim Deinstallieren kann die laufende Python-Umgebung nicht selbst gelöscht werden; ein unsichtbarer Helfer entfernt sie, sobald das Fenster zu ist. Ehrliche Grenzen: Die Fenster sind unter Windows noch nicht von uns getestet. Mit der Umgebungsvariable CLAUDIA_NO_FRAMELESS bekommt das Programmfenster wieder den normalen Rahmen, mit CLAUDIA_NO_QT bleibt das Startfenster in tkinter.

### Zähler: Zeilen reinen Python-Codes
- **Was:** Die Fußzeile zeigt hinter dem Vermerk "vibecoded by conejito-vipe with love" die Anzahl der Zeilen reinen Python-Codes.
- **Warum:** Ein ehrlicher Einblick in den Umfang des Programms.
- **Wie:** tools/count_loc.py zählt mit dem Python-Parser nur Zeilen mit Code, ohne Leerzeilen, Kommentare und Docstrings, in claudia/ und tools/ (ohne Tests). Der Release-Bau schreibt den Wert in claudia/loc.json.

## 2.3.3 (2026-11-10) - Quarantäne-Ordner im Programm löschen

### Neue Aktion: Quarantäne-Ordner auf dem Server löschen
- **Was:** Zeigt die Quarantäne-Ordner dieser Seite (~/claudia-quarantaene-...) mit Anzahl der noch enthaltenen Dateien, Größe und Ursprungspfaden. Die angehakten Ordner werden samt Inhalt und Liste gelöscht. Es ist nichts vorausgewählt.
- **Warum:** Bisher ließ sich eine Quarantäne nur von Hand per SFTP entfernen. Schadcode soll nicht dauerhaft auf dem Server liegen bleiben, wenn klar ist, dass nichts zurückgeholt werden muss.
- **Wie:** Die Vorschau zeigt je Ordner den Befehl rm -rf. Das Skript prüft je Ordner: Name passt, liegt im Home-Verzeichnis, ist kein Verweis, enthält die Liste QUARANTAENE.txt und gehört laut Liste zu dieser Seite. Sonst wird er übersprungen; fremde Ordner, Ordner anderer Seiten und Verweise werden nie angefasst. Danach wird kontrolliert, dass der Ordner weg ist. Ehrliche Grenzen: Gelöscht ist endgültig, es gibt keinen Rückweg und keine Sicherung (einzelne Dateien vorher mit "Dateien aus der Quarantäne zurückholen" retten). Ein vollständig zurückgeholter, leerer Ordner erscheint ebenfalls in der Liste.

## 2.3.2 (2026-11-10) - Quarantäne: Verschieben und Zurückholen

### Hintertüren in Quarantäne verschieben statt löschen
- **Was:** Die Aktion "Hintertüren und PHP-Dateien in images" löscht nichts mehr. Die angehakten Dateien werden in einen Quarantäne-Ordner ~/claudia-quarantaene-<Datum> außerhalb des Web-Ordners verschoben (Rechte 700). In der Quarantäne liegen sie ohne Ausführrecht (600) und ohne die Endung .php, als d/<Nr>.q. Die Liste QUARANTAENE.txt hält je Datei Ursprungspfad, Rechte, Besitzer, Größe, Datum und SHA-256 fest.
- **Warum:** Eine gelöschte Datei ist weg, auch wenn sie zu Unrecht gemeldet wurde. Ein Verschieben lässt sich umkehren und belegt, was entfernt wurde.
- **Wie:** Die Liste wird vor dem Verschieben geschrieben, die Prüfsumme nach dem Verschieben verglichen. Sonderfälle: Verweise (Symlinks) und Dateien in Ordnern, die über einen Verweis aus der Seite hinausführen, werden übersprungen; die Nummer macht gleiche Dateinamen aus verschiedenen Ordnern eindeutig; liegt die Quarantäne auf einem anderen Dateisystem, wird kopiert, die Prüfsumme verglichen und erst dann das Original entfernt (sonst bleibt es); Dateien mit weiteren festen Verknüpfungen (Hardlinks) werden verschoben, ein Hinweis nennt die übrigen Namen. Liegt das Home-Verzeichnis im Seitenordner, bricht die Aktion ohne Änderung ab. Ehrliche Grenzen: Den Webroot des Hosters kennt das Programm nicht; geprüft wird nur, ob das Home-Verzeichnis im Seitenordner liegt (zusätzlich liegt eine Zugriffssperre im Quarantäne-Ordner). Die frühere Archiv-Sicherung dateien.tgz entfällt; die Quarantäne selbst ist die Sicherung. Alte Quarantäne-Ordner löscht das Programm nicht; das geht von Hand per SFTP.

### Neue Aktion: Dateien aus der Quarantäne zurückholen
- **Was:** Zeigt die Dateien in den Quarantäne-Ordnern dieser Seite (nichts vorausgewählt), zeigt vorab eine Vorschau mit den Befehlen und holt nach deiner Bestätigung die angehakten Dateien an ihren Ursprungsort zurück, mit den ursprünglichen Rechten.
- **Warum:** Eine zu Unrecht verschobene Datei (z. B. eine eigene) soll ohne Handarbeit zurückkommen.
- **Wie:** Je Datei wird vorher geprüft: liegt noch in der Quarantäne, gehört zu dieser Seite, SHA-256 gleich der Liste, Ursprungsordner vorhanden, beschreibbar und in der Seite, Ursprungsort leer. Liegt dort schon etwas (auch ein Verweis), wird genau diese Datei übersprungen; nie wird etwas überschrieben und nie ein Ordner angelegt. Die Angaben stammen aus der Liste auf dem Server, nicht aus der Auswahl. Das Protokoll steht in ZURUECK.txt. Ehrliche Grenzen: Den Besitzer kann das Programm ohne Administratorrechte nicht setzen (Hinweis im Ergebnis); die Aktion stellt auch echte Schadsoftware wieder her, wenn du sie auswählst.

## 2.3.1 (2026-11-09) - Liste beim Entfernen, PHP-Sperre, Kontrolle danach, CSP-Prüfung

### Hintertüren entfernen: Auswahl je Datei und Liste mit Prüfsummen
- **Was:** Beim Entfernen von Hintertüren und PHP-Dateien im Bilder-Ordner hakst du selbst an, welche Dateien weg sollen. Neben dem gesicherten Archiv liegt jetzt die Datei QUARANTAENE.txt mit SHA-256, Größe, Rechten, Änderungsdatum und Pfad jeder entfernten Datei.
- **Warum:** So bleibt nachvollziehbar, was entfernt wurde, und Dateien, die du kennst, bleiben unberührt.
- **Wie:** Nur angehakte Dateien werden gesichert (dateien.tgz, wird gezählt), gelistet und gelöscht; Dateien außerhalb der Seite oder ohne Meldung der Prüfung werden ignoriert. Ehrliche Grenze: Das ist ein geprüftes Archiv mit Liste, kein Verschieben in einen Quarantäne-Ordner; zurückholen geht per tar (Befehl steht in der Liste), eine Rückhol-Funktion im Programm gibt es nicht.

### PHP-Ausführung im Bilder-Ordner sperren
- **Was:** Neue Aktion: Im Ordner images (WordPress: wp-content/uploads) wird eine .htaccess angelegt oder ergänzt, die PHP-Dateien dort sperrt. Danach prüft das Programm per https mit zwei harmlosen Testdateien (.txt und .php), ob die Sperre wirkt und Bilder weiter ausgeliefert werden.
- **Warum:** Ein Bilder-Ordner braucht kein PHP; eine eingeschleuste Hintertür dort läuft dann nicht mehr, bis die Einbruchstelle geschlossen ist.
- **Wie:** Vorschau mit dem genauen Inhalt, vorher Kopie einer vorhandenen .htaccess (htaccess.vorher) und rueckgaengig.txt. Wirkt die Sperre nicht, macht sie Fehler oder ist der Abruf nicht möglich, wird der alte Stand sofort wiederhergestellt; die Testdateien werden immer gelöscht. Ehrliche Grenzen: Nur für Apache und kompatible Server (nginx ignoriert .htaccess, das erkennt der Test); die https-Adresse der Seite muss eingetragen sein; die Sperre ersetzt nicht das Entfernen der Hintertüren. Getestet gegen einen nachgebildeten Webserver, nicht gegen eine echte Seite.

### Kontrolle nach der Aktion
- **Was:** Nach einer erfolgreichen Aktion führt das Programm die dazugehörigen Prüfungen noch einmal aus (nur lesend) und zeigt im Ergebnis „Vorher“ und „Jetzt“ (Anzahl kritischer Befunde und Warnungen).
- **Warum:** Du siehst sofort, ob die Aktion gewirkt hat, ohne die ganze Prüfung zu wiederholen.
- **Wie:** Jeder Aktion sind eine oder zwei Prüfungen zugeordnet (z. B. Hintertüren entfernen: webshells und php_in_uploads). Verglichen wird mit dem Stand der letzten Prüfung in dieser Sitzung. Ehrliche Grenzen: Gezählt werden Befunde, nicht Dateien (bleibt ein Eintrag einer Sammelmeldung übrig, bleibt die Zahl gleich); der gespeicherte Prüfbericht bleibt unverändert; ohne vorherige Prüfung in der Sitzung gibt es keinen Vergleich; Updates und Sicherungen haben keine Kontrolle.

### Schreibschutz und Dateiwächter
- **Was:** Aktionen, die Dateien ändern, prüfen vorher, ob die Ordner beschreibbar sind, und brechen sonst ohne Änderung ab. In der Vorschau steht ein Hinweis auf Dateiwächter.
- **Warum:** Ein Schreibschutz (Rechte, Sicherheits-Erweiterung, Hoster) lässt Änderungen scheitern oder macht sie wieder rückgängig; besser, du erfährst es vorher.
- **Wie:** Test auf Schreibrecht im Ordner. Ehrliche Grenze: Einen Dateiwächter selbst erkennt das Programm nicht sicher; der Hinweis ist allgemein.

### Neue Prüfung: Content-Security-Policy (CSP)
- **Was:** Das Programm prüft, ob eine CSP gesetzt ist (Kopfzeile oder <meta>-Tag), zeigt jede Regel und erklärt einzeln, was sie bewirkt, und nennt Schwächen. Ist keine gesetzt, erklärt es den Nutzen und erzeugt aus den Adressen deiner Startseite einen Vorschlag für die .htaccess (zuerst im Testmodus Report-Only).
- **Warum:** Eine CSP kann eingeschleusten Schadcode im Browser deiner Besucher blockieren, statt ihn auszuführen. Sie ersetzt keine Updates, ist aber eine wirksame zweite Verteidigungslinie.
- **Wie:** Ein einzelner Abruf der Startseite, nur lesend; der Vorschlag wird nur angezeigt. Ehrliche Grenzen: Der Vorschlag beruht nur auf der Startseite (Unterseiten, Zahlungsanbieter, Karten, Statistik können mehr brauchen); der Verwaltungsbereich braucht meist lockerere Regeln; die Syntax der CSP wird erklärt, nicht vollständig validiert; getestet gegen einen nachgebildeten Webserver.

### Dokumentation: Tech Doku, gemeinsame Stile, Leerzeilen
- **Was:** Der Bereich heißt jetzt „Tech Doku“. Im Änderungsverlauf steht vor Warum und Wie eine Leerzeile, wie im restlichen Hilfebereich. Alle Stile der Dokumentation stehen in einer Datei (docs.css) mit Variablen für Abstände, Farben und Schrift am Anfang.
- **Warum:** Ein einheitliches Bild und weniger doppelter Stil-Code.
- **Wie:** docs.css wird vom Hilfe-Fenster und von der eigenständigen HTML-Datei gemeinsam verwendet.

## 2.3.0 (2026-11-09) - Konten und Erweiterungen sperren, Fundstellen im Code, Herkunft der Angriffe

### Verdächtige Konten sperren, Dauerzugänge widerrufen, Sitzungen beenden
- **Was:** Drei neue Aktionen: Benutzerkonten sperren (Joomla: block=1; WordPress: Rollen entziehen und Passwort entwerten), API-Tokens bzw. Anwendungs-Passwörter ausgewählter Benutzer löschen, alle gespeicherten Sitzungen beenden. Du wählst die Einträge selbst in der Liste aus.
- **Warum:** Ein Passwortwechsel allein beendet weder die Sitzung eines Angreifers noch seinen Token; ein von ihm angelegtes Konto bleibt sein Dauerzugang.
- **Wie:** Vorschau mit den genauen Befehlen, ausdrückliche Bestätigung, vorher Sicherung der betroffenen Tabelle (ohne gültige Sicherung wird abgebrochen), bei Sperren und Ausschalten zusätzlich eine Rückgängig-Datei im Sicherungsordner. Der letzte aktive Administrator kann nicht gesperrt werden. Ehrliche Grenzen: Der Speicherort der Joomla-Tokens ist durch die API-Dokumentation von Joomla 4.2 belegt; Joomla 5 und 6 wurden nicht einzeln gegen den Quelltext geprüft (die Prüfung meldet abweichende Schreibweisen als Gegenprobe). Sitzungen werden nicht gesichert, weil sie kurzlebig sind. Auch du wirst abgemeldet.

### Verwundbare Erweiterung oder Plugin ausschalten
- **Was:** Eine Erweiterung (Joomla) bzw. ein Plugin (WordPress) mit bekannter Sicherheitslücke lässt sich mit einem Klick ausschalten, bis ein Update verfügbar ist.
- **Warum:** Solange die verwundbare Komponente läuft, kann der Angreifer nach dem Aufräumen zurückkommen; Ausschalten schließt die Tür sofort.
- **Wie:** Joomla: Tabelle extensions (enabled = 0), WordPress: WP-CLI (plugin deactivate). Vorher Sicherung und Rückgängig-Datei. Der Joomla-Kern, Anmelde- und Zwei-Faktor-Erweiterungen sowie erkannte Sicherheits- und Sicherungs-Erweiterungen werden nie ausgeschaltet. Ehrliche Grenze: Die Dateien bleiben liegen und sind weiter angreifbar; aktualisieren oder löschen bleibt nötig.

### Fundstellen mit Datei, Zeile und rot markiertem Code
- **Was:** Bei Schadcode-Mustern, Datenbank-Treffern und unbekannten Dateien in Kernordnern zeigt das Ergebnis den genauen Ort und den Code der Umgebung in einem schwarzen Code-Fenster; die Treffer-Stelle ist rot markiert. Auch im TXT- und HTML-Bericht.
- **Warum:** Ein Hinweis ohne Ort lässt sich nicht beurteilen; so siehst du selbst, ob es Schadcode oder ein harmloser Treffer ist.
- **Wie:** Zu jeder Fundstelle werden je 2 Zeilen davor und danach gelesen (höchstens 30 Stellen, 300 Zeichen pro Zeile), nur lesend; der Code wird angezeigt, nie ausgeführt. Ehrliche Grenze: Bei sehr langen Zeilen wird gekürzt; die Markierung zeigt den Treffer, nicht die ganze Schadfunktion.

### Genauere Bewertung bei Mustern, Hex-Folgen und Kernordnern
- **Was:** Zusammengesetzte Funktionsnamen werden nach Form unterschieden (Namensliste in einer Sicherheits-Erweiterung wie htprotect ist ein Hinweis, ein Aufruf mit zusammengesetztem Namen ein Fund). Lange \x..-Folgen werden entschlüsselt: nur wenn ein Befehl darin steht, wird gewarnt (Binärdaten in Krypto-Bibliotheken sind harmlos). Zusätzliche Dateien in Kernordnern werden getrennt: Programmdateien (PHP) kritisch bzw. Warnung mit Code, reine Text- und Konfigurationsdateien (README, XML, JSON) nur als Hinweis; Dateien, die zu einer installierten Erweiterung gehören, sind als solche gekennzeichnet.
- **Warum:** Vorher erzeugten harmlose Dateien offizieller Erweiterungen und Krypto-Bibliotheken Alarm, der echte Funde verdeckte.
- **Wie:** Form (Liste oder Aufruf), Ort, Herkunft der Datei und entschlüsselter Inhalt entscheiden, nicht das Wort allein. Ehrliche Grenze: Hex-Befehle werden erst ab 8 Hex-Paaren erkannt; ob eine Datei unverändert ist, kann das Programm nicht prüfen (Empfehlung: Erweiterung über den Updater neu installieren).

### Herkunft der Angreifer mit Länderflagge
- **Was:** Bei "Häufigste Absender" steht vor der IP die Flagge des Landes, in dem das Netz registriert ist.
- **Warum:** Zeigt auf einen Blick, woher Scans kommen.
- **Wie:** Offizielle RDAP-Auskunft der fünf Regional-Registries (ARIN, RIPE NCC, APNIC, LACNIC, AFRINIC), die Adresse wird über die IANA-Liste bestimmt; abgefragt wird nur das gekürzte Netz (letztes Byte unkenntlich), nie die volle IP. Ehrliche Grenzen: Das ist das Registrierungsland, nicht der genaue Standort; die Abfrage wurde im Entwicklungsumfeld nur mit nachgebildeten Antworten getestet, nicht live. Flaggen: Twemoji Country Flags (Schrift: MIT; Grafik: CC BY 4.0, Twitter/X und Mitwirkende).

### Offizielle Logos, Profilname und Sterne
- **Was:** Im Verbindungsfenster steht neben dem CMS-Namen dessen offizielles Logo. Unter "verbunden" steht erst der Profilname, dann die Serveradresse. Installierbare Werkzeuge zeigen, wenn WordPress.org sie liefert, ihre Bewertung.
- **Warum:** Schneller erkennbar, was du vor dir hast.
- **Wie:** Die Logos werden zur Laufzeit von den offiziellen Servern geladen und unverändert angezeigt, nicht mitgeliefert. Quellen: extensions.joomla.org und de.wordpress.org/plugins gelten als geprüft; die Auswahl ist bewusst klein. Ehrliche Grenzen: Ob die Marken-Richtlinie von Joomla ein Logo in Programmen erlaubt, ist nicht geklärt; konkrete JED-Angaben werden nicht angezeigt; das Programm vertraut bekannten Sicherheits- und Sicherungs-Erweiterungen, fragt aber nicht jede beliebige Erweiterung bei JED ab; die Element-Kennung von Akeeba Backup für Joomla ist nicht gegen eine Installation geprüft.

### Deinstallation in eigenem Fenster
- **Was:** Der Knopf "Deinstallieren" sitzt unten rechts; die Deinstallation läuft in einem eigenen Fenster in Größe und Aufbau des Startfensters, die Auswahl ist lesbar.
- **Warum:** Das Programm kann sich nicht selbst löschen, während es läuft.
- **Wie:** Ein eigener Prozess aus einer Kopie im Temp-Ordner wartet, bis CLAUDIA beendet ist, löscht nur die ausgewählten Dinge (Pfadprüfung) und entfernt Python als Letztes mit winget in einer eigenen Konsole. Ehrliche Grenze: Dieses Fenster (Tk) konnte im Entwicklungsumfeld nicht gestartet werden; getestet sind Planung, Pfadschutz und Ablauf mit Attrappen. Fehlt tkinter, läuft die Deinstallation in der Konsole.

### Hilfebereich als ein Bereich, Statusfenster ohne Scroll-Fehler
- **Was:** "Prüfkatalog, Aktionen und Technik" ist ein Bereich mit Inhaltsverzeichnis, Sprungmarken und "zurück zum Inhaltsverzeichnis" bei jedem Eintrag. Jeder Eintrag erklärt erst Was und Warum, dann Wie, dann der Code in einem eingeklappten schwarzen Fenster mit grüner Schrift und Kopieren-Knopf. Einheitlicher Stil mit Leerzeile nach Aufzählungen und vor Zwischenüberschriften. Im Fenster für Serverbefehle springt das Statusfenster nach oben-Scrollen nicht mehr fest, und "Zum aktuellen Stand" führt zurück nach unten.
- **Warum:** Ein roter Faden für Laien und Profis; der Fehler verhinderte, dem laufenden Befehl zu folgen.
- **Wie:** Der Bereich wird aus Prüfungen, Aktionen und Programmcode erzeugt; die Scroll-Position wurde vor dem Neuzeichnen ausgelesen statt danach.

### Nicht in 2.3.0
- **Was:** Aus dem Plan sind vier Punkte noch offen: PHP-Sperre im Upload-Ordner per .htaccess mit Web-Test und Rückgängig, Quarantäne mit Liste und Auswahl einzelner Dateien beim Entfernen von Web-Shells, automatische Prüfung vor und nach einer Aktion, Schutzliste mit Nur-Lesen-Hinweis.
- **Warum:** Sie ändern Dateien auf dem Server; sie sollen erst erscheinen, wenn Vorschau, Sicherung und Rückgängig gründlich getestet sind.
- **Wie:** Geplant für 2.3.1.

## 2.2.0 (2026-11-08) - Konto & Dauerzugänge, Technik-Kapitel, Sicherungs-Tool, Support-Ende

### Technik-Kapitel in der Dokumentation
- **Was:** Neuer Reiter "Technik" mit den echten Befehlen, Datenbankabfragen, Skripten, Konstanten und Funktionen hinter jeder Prüfung und Aktion, dazu eine Erklärung in einfachen Worten und die Grundlagen (Verbindung, Skript-Ausführung, Datenbankzugriff, Sicherung).
- **Warum:** Wer dem Programm Zugriff auf einen Server gibt, soll jeden Schritt nachlesen und prüfen können.
- **Wie:** Der Code wird beim Erzeugen der Dokumentation aus dem Programmcode gelesen (nicht abgeschrieben) und ist deshalb immer aktuell. Durchsuchbar, mit Kopieren-Knöpfen, im Programm und in der HTML-Datei. Ehrliche Grenze: Die Erklärungstexte sind von Hand geschrieben; ein Test stellt sicher, dass jede Prüfung und Aktion einen hat.

### Sicherungen verständlicher und geschützt
- **Was:** Die Vorschau jeder Aktion sagt, was gesichert wird (voll, gezielt, nur Protokoll oder keine). Jede Sicherung enthält eine MANIFEST.txt. Liegt der Sicherungsordner im öffentlichen Bereich der Seite, wird er geschützt und es gibt eine Warnung.
- **Warum:** Eine Sicherung im Webordner kann Zugangsdaten und Schadcode enthalten und darf nie aus dem Internet erreichbar sein.
- **Wie:** Zufallsnamen, .htaccess mit Sperre, index.html, Hinweis im Ergebnis. Ehrliche Grenze: Nicht jeder Server beachtet die .htaccess; der Ordner sollte außerhalb des Webspaces liegen.

### Neue Gruppe "Konto & Dauerzugänge"
- **Was:** Prüft Cronjobs, SSH-Schlüssel, laufende Prozesse, Start-Dateien der Shell, angemeldete Sitzungen, WordPress-Cron und die Joomla-API mit Tokens.
- **Warum:** Angreifer setzen sich oft außerhalb der Seitendateien fest; kein Datei-Scan findet das.
- **Wie:** Nur lesend. Rohtexte werden nicht gespeichert, Passwörter maskiert, von SSH-Schlüsseln nur Fingerabdrücke, von Tokens nur die Anzahl. Ehrliche Grenzen: ps, crontab und ssh-keygen sind je nach Hoster gesperrt (dann meldet die Prüfung ihre Grenze); Cronjobs im Kundenbereich des Hosters sind nicht sichtbar; der Speicherort der Joomla-Tokens ist nicht gegen jede Version geprüft.

### Support-Ende von Joomla und WordPress
- **Was:** Meldet, wenn die installierte Joomla-Reihe keine Sicherheitsfixes mehr bekommt oder bald nicht mehr bekommt; bei WordPress, wie weit die Reihe hinter der neuesten liegt.
- **Warum:** Auf einer Reihe ohne Sicherheitsfixes bleibt jede neue Lücke offen.
- **Wie:** Vergleich mit einer Liste (Quelle endoflife.date, Stand angegeben). Ehrliche Grenze: Die Termine wurden nicht gegen jede Ankündigung des Projekts einzeln geprüft; WordPress hat keine festen Fristen.

### Sicherungs-Tool erkennen und installieren
- **Was:** Das Programm erkennt Akeeba Backup, UpdraftPlus, Duplicator, BackWPup und WPvivid und ob sie eingeschaltet sind. Fehlt eines, bietet es die Installation mit denselben Karten und derselben Vorschau wie bei Sicherheits-Erweiterungen an.
- **Warum:** Ohne Sicherung bleibt nach einem Hack oder fehlgeschlagenen Update nur der Neuaufbau.
- **Wie:** WordPress per WP-CLI mit Einschalten und Prüfsummenkontrolle, vorher Sicherung und Bestätigung. Joomla: nur Link und Anleitung, weil keine geprüfte öffentliche Update-Adresse hinterlegt ist. Ehrliche Grenze: Es wird nicht geprüft, wann zuletzt gesichert wurde und wo die Sicherungen liegen.

### Schutz auf Server-Ebene und .htaccess-Blöcke
- **Was:** Hinweise auf Server-Schutz (z. B. ModSecurity, Imunify360) und BulletProof Security werden erkannt. In der .htaccess werden Blöcke von bekannten Programmen gekennzeichnet; unbekannte Blöcke werden aufgelistet.
- **Warum:** Wer Schutz durch den Hoster hat, soll nicht fälschlich "kein Schutz" lesen; Regeln von Plugins sollen von Fremdregeln unterscheidbar sein.
- **Wie:** Der Inhalt jedes Blocks wird weiter geprüft; ein Block-Name mildert keine Bewertung, weil auch ein Angreifer seine Regeln in einen solchen Block schreiben kann.

## 2.1.0 (2026-11-07) - Eigenes Programmfenster, Zugangsschutz, Sicherheits-Erweiterungen, Aktionskatalog

### Ein Fenster statt Browser-Tab
- **Was:** CLAUDIA läuft in einem eigenen Programmfenster. Das Startfenster erscheint nur beim Start und schließt sich, sobald das Programmfenster geladen ist. Danach ist genau ein Fenster offen; Schließen beendet das Programm.
- **Warum:** Ein Browser-Tab wirkt wie eine Webseite, bleibt offen und kann versehentlich neu geöffnet oder von anderen Seiten angesprochen werden.
- **Wie:** Reihenfolge der Wege: eigenes Fenster mit pywebview (Edge-Engine von Windows), sonst Edge/Chrome im App-Modus mit eigenem Temp-Profil, zuletzt der normale Browser mit Lebenszeichen (Programm endet nach 90 Sekunden ohne Lebenszeichen). Beim Schließen während einer Prüfung wird nachgefragt.

### Einmal-Startschlüssel statt Token in der Seite
- **Was:** Der Zugang gelingt nur über einen Startschlüssel, der einmal und höchstens 120 Sekunden gilt und nur an das eigene Fenster geht. Danach gilt ein Cookie (HttpOnly, SameSite=Strict). Die Seite enthält keinen Schlüssel mehr.
- **Warum:** Ein Token im Seitentext kann von anderen Skripten gelesen werden; ein normaler Browser-Tab hätte die Seite einfach öffnen können.
- **Wie:** Der Server tauscht den Schlüssel gegen ein Sitzungs-Cookie und verlangt für jede API-Anfrage Cookie und Kopfzeile X-Claudia. Höchstens 4 Sitzungen. Ehrliche Grenze: Wer den Programmcode auf dem PC ändert, wird dadurch nicht aufgehalten.

### Bremse bei falschen Anmeldungen
- **Was:** Nach 5 fehlgeschlagenen Anmeldungen am Server gibt es 10 Minuten Pause; zwischen zwei Versuchen mindestens 1,5 Sekunden.
- **Warum:** Verhindert, dass das Programm als Passwort-Rater gegen einen Server missbraucht wird.
- **Wie:** Zähler im Programm, Fehlermeldung 429 mit Erklärung.

### Startfenster lesbar
- **Was:** Das Startfenster nutzt dunklen Hintergrund und die Schrift der Kommandozeile (Consolas bzw. eine andere Festbreitenschrift).
- **Warum:** Die vorherige Schrift war schlecht lesbar.
- **Wie:** Die erste verfügbare Schrift aus Consolas, Cascadia Mono, Lucida Console, DejaVu Sans Mono, Courier New wird genommen.

### Sicherheits-Erweiterung installieren
- **Was:** Fehlt auf dem Server eine Firewall oder ein Scanner, zeigt das Programm Karten mit Bild, Kurzbeschreibung und Link zur Store-Seite und bietet die Installation an.
- **Warum:** Ohne Schutzschicht bleibt die Seite zwischen Bekanntwerden einer Lücke und dem Update angreifbar.
- **Wie:** WordPress per WP-CLI aus wordpress.org mit Einschalten und Prüfsummenkontrolle. Joomla nur offen nutzbare Erweiterungen mit öffentlicher Update-Adresse (https), sonst nur Store-Link. Immer Vorschau, Bestätigung und vorherige Sicherung. Bilder werden an den Bytes geprüft (kein SVG) und nur von festen Hosts geladen.

### Aktionskatalog in der Dokumentation
- **Was:** Neuer Reiter "Aktionen" mit Was, Wie (die Befehle), Warum, Warnung, Rückweg, Risiko und Sicherung zu jeder Aktion; durchsuchbar, im Programm und in der HTML-Datei.
- **Warum:** Wer Änderungen am Server erlaubt, soll vorher nachlesen können, was genau passiert.
- **Wie:** Der Katalog wird aus den Aktionsdefinitionen des Programms erzeugt und ist deshalb immer aktuell.

### Deinstallation kennt pywebview
- **Was:** Der Eintrag "Eigene Python-Umgebung" nennt jetzt auch das Fenster-Bauteil pywebview.
- **Warum:** pywebview liegt in derselben Umgebung und wird mit ihr entfernt.
- **Wie:** Gleicher Löschweg wie zuvor.

## 2.0.1 (2026-11-06) - Korrekturen aus echten Läufen, Deinstallation, Härtung

### Update-Anzeige nie mehr falsch beruhigend
- **Was:** "Keine Updates" erscheint nur noch, wenn die Suche nachweislich funktioniert hat. Sonst steht dort "Ergebnis nicht verlässlich" mit den Gründen.
- **Warum:** Auf einer echten Seite meldete das Programm "keine Updates", obwohl fünf Erweiterungen veraltet waren. Die Joomla-Kommandozeile kann still scheitern.
- **Wie:** Das Ergebnis der Kommandozeile wird mit der Tabelle #__updates, dem Zeitstempel der Update-Quellen und einer Gegenprobe verglichen. Die Gegenprobe fragt von diesem PC aus jeden Update-Server einzeln per https ab (nacheinander, mit Pause, höchstens 60 Server) und vergleicht die Versionen.

### PHP-Auswahlprogramm bei Hostern
- **Was:** Auf manchen Servern ist "php" nur ein Auswahlprogramm ("Multiple PHP versions found"). Das Programm sucht jetzt ein echtes PHP und benennt den Fall.
- **Warum:** Vorher wurden daraus falsche kritische Befunde (Syntaxfehler, fehlende Module, falsche Einstellungen).
- **Wie:** Jeder Kandidat wird mit "php -v" geprüft; nur eine echte Versionszeile zählt. Ohne brauchbares PHP wird nichts bewertet, sondern erklärt, warum.

### Syntaxfehler mit Erklärung
- **Was:** Der Befund nennt Zeile, PHP-Meldung, die betroffene Zeile (Geheimnisse maskiert), den Grund und wie eine gültige Zeile aussieht.
- **Warum:** "Syntaxfehler" allein hilft nicht beim Beheben.
- **Wie:** Auswertung der Ausgabe von php -l; als kritisch gilt nur ein echter PHP-Parse-Fehler.

### PHP-Module erklärt
- **Was:** Zu zip, json, mbstring, xml, openssl usw. steht, wofür sie gebraucht werden. "Fehlt" wird nur gemeldet, wenn das PHP der Webseite sicher gemessen wurde.
- **Warum:** Die Kommandozeilen-PHP kann andere Module haben als der Webserver.
- **Wie:** Version der Kommandozeile und der Webseite werden verglichen; bei Abweichung nur ein Hinweis. Das Zertifikat (z. B. Let's Encrypt) ist von OpenSSL in PHP unabhängig; das steht jetzt dabei.

### Bedrohungslage nur für Installiertes
- **Was:** Meldungen erscheinen nur zu Erweiterungen, die auf dem Server vorhanden sind. Die allgemeine Liste neuester Meldungen entfällt.
- **Warum:** Meldungen zu fremden Produkten erzeugten Fehlalarme und Unruhe.
- **Wie:** Abgleich über Hersteller/Produkt aus der Meldung; allgemeine Wörter wie "joomla" oder "system" zählen nie als Treffer.

### SQL-Installationsskripte nur bei Auffälligkeit
- **Was:** Die SQL-Dateien bekannter Erweiterungen werden nicht mehr aufgelistet. Es erscheint nur eine Warnung, wenn ein Skript etwas Unpassendes enthält, mit genauer Begründung.
- **Warum:** Normale Installationsskripte sind harmlos und verwirrten.
- **Wie:** Inhaltsprüfung auf Benutzer-/Rechte-Änderungen, PHP-Code, Dateizugriffe, Datenbank-Konten und zentrale Einstellungen.

### Bewertungen als Sterne
- **Was:** Die JED-Bewertungen werden als Sternreihe gezeigt, in der Oberfläche und im Bericht.
- **Warum:** Der reine Text war schwer lesbar.
- **Wie:** Der Anteil gefüllter Sterne folgt der Bewertung; die Zahl steht daneben.

### Google-Safe-Browsing-Schlüssel in den Verbindungsdaten
- **Was:** Der Schlüssel lässt sich direkt im Verbindungsformular eintragen.
- **Warum:** Die Funktion war nur tief in den Prüfungsoptionen zu finden.
- **Wie:** Das Feld steht unter den Verbindungsdaten; der Schlüssel bleibt im Arbeitsspeicher, wird nie gespeichert und nie in Berichte geschrieben. An Google geht nur die Adresse der Seite.

### Deinstallation
- **Was:** Knopf "Deinstallieren" im Programm und im Startfenster. Er zeigt alles, was das Programm auf dem PC angelegt hat, und löscht nur Angehaktes.
- **Warum:** Es fehlte ein sauberer Weg, die eigene Python-Umgebung, den Zwischenspeicher und Python selbst wieder zu entfernen.
- **Wie:** Liste mit Größe und Erklärung, Bestätigung, dann löscht ein sichtbares Skript nach dem Beenden. Verbindungen, Berichte und der Programmordner sind nie vorgewählt; Python nur, wenn start.bat es selbst installiert hat.

### Größeres Hilfefenster, Fußzeile, US-Englisch
- **Was:** Das Hilfefenster ist etwa doppelt so groß. Fußzeile: "vibecoded by conejito-vipe with love". Englisch ist jetzt US-Englisch mit US-Flagge.
- **Warum:** Der Hilfetext ist im kleinen Fenster schwer lesbar; US-Englisch und Flagge entsprechen der gewählten Sprachvariante.
- **Wie:** Fenstergröße in app.css, Texte in claudia/lang/en.json.

### Härtung nach Sicherheitsprüfung des Codes
- **Was:** Mehrere Angriffsflächen geschlossen.
- **Warum:** Der geprüfte Server kann selbst manipuliert sein und gezielt gebaute Daten liefern.
- **Wie:** Schadstellen-Suche ohne verschachtelte Suchmuster (kein Dauerlauf bei gebauten Dateien); Datenbankname, Präfix, Benutzer und Host aus der Konfiguration werden streng geprüft (keine Optionen, kein SQL); Rückfall auf veraltete SSH-Verfahren nur nach ausdrücklicher Bestätigung; Windows-Gerätenamen (nul, con, com1) in gesicherten Protokollen entschärft; Einstellungen und Zwischenspeicher atomar geschrieben; Anfrage-Token wird vor dem Lesen des Inhalts geprüft, Größen- und Zeitlimit, zusätzliche CSP-Regeln; ungenutzter Code entfernt.

## 2.0.0 (2026-11-05) - CLAUDIA: neuer Name, WordPress, Englisch, viele neue Prüfungen

### Neuer Name, Logo und Claim
- **Was:** Das Programm heißt jetzt CLAUDIA, mit eigenem technischen Logo.
- **Warum:** Das Programm prüft nicht mehr nur Joomla und braucht einen eigenen, merkbaren Namen.
- **Wie:** Paket claudia, Startdatei start.bat, Logo in Oberfläche und Bericht.

### WordPress-Bereich
- **Was:** Eigene Erkennung und eigene Prüfungen und Aktionen für WordPress, im gleichen Aufbau wie bei Joomla.
- **Warum:** Viele Seiten laufen mit WordPress und haben andere Einfallstore (Plugins, mu-plugins, Anwendungspasswörter).
- **Wie:** Wird WordPress erkannt, erscheint der WordPress-Bereich automatisch; Kern-Prüfsummen kommen von api.wordpress.org.

### Englisch mit Flaggen
- **Was:** Oberfläche, Berichte und Dokumentation gibt es auf Deutsch und Englisch; Umschalten über Flaggen oben rechts.
- **Warum:** Mehr Menschen sollen das Programm nutzen können; weitere Sprachen sollen leicht hinzukommen.
- **Wie:** Sprachdateien in claudia/lang (nur abweichender Text), Werkzeug tools/i18n.py zum Anlegen, Prüfen und Abgleichen.

### Technische Symbole
- **Was:** Statt bunter Emoticons zeigen Oberfläche und Berichte einfache, technische Symbole.
- **Warum:** Einheitliches, ruhiges Bild, das sich auch drucken lässt.
- **Wie:** Symbolsatz in claudia/icons.json, im HTML-Bericht als SVG.

### Nur verschlüsselte Verbindungen
- **Was:** SSH/SFTP und https; die Art der Verschlüsselung steht in der Verbindungsanzeige.
- **Warum:** Zugangsdaten und Berichte dürfen nie unverschlüsselt übertragen werden.
- **Wie:** Schwache Verfahren werden gemeldet; es gibt keinen unverschlüsselten Weg.

### Joomla-Kern gegen Original-Prüfsummen, Kern neu einspielen
- **Was:** Veränderte, zusätzliche und fehlende Kerndateien werden gefunden; eine Aktion spielt den Kern neu ein.
- **Warum:** Manipulierte Kerndateien sind eine häufige Hintertür und mit bloßem Auge nicht zu erkennen.
- **Wie:** Vergleich mit dem offiziellen Paket der installierten Version; ersetzt werden nur Kerndateien, nach Sicherung und mit Bestätigung.

### PHP-Einstellungen, Konfigurationsdatei, Safe Browsing
- **Was:** Prüfung gefährlicher PHP-Einstellungen, der Integrität der Konfigurationsdatei und (mit eigenem Schlüssel) der Google-Safe-Browsing-Listen.
- **Warum:** Unsichere Einstellungen und eingeschleuste Zeilen in der Konfiguration sind typische Folgen eines Hacks.
- **Wie:** PHP-Werte über die Kommandozeile gelesen (die Webseite kann abweichen); der API-Schlüssel wird maskiert und nie gespeichert.

### Bedrohungslage, Malware-Muster, versteckte Strukturen, .htaccess
- **Was:** Vor jedem Lauf werden aktuelle Einträge (Joomla Vulnerable Extensions List, NVD/CVE) eingelesen; neue Muster für bekannte Hintertüren, versteckte Dateien und auffällige .htaccess-Regeln.
- **Warum:** Angriffe ändern sich laufend; versteckte Dateien und manipulierte .htaccess sind häufige Verstecke.
- **Wie:** Eingebaute Listen mit Stand plus Online-Abfrage; ohne Internet bleibt der eingebaute Stand aktiv.

### Sicherheits-Erweiterung und Empfehlungen
- **Was:** Prüfung, ob eine Firewall- oder Sicherheits-Erweiterung installiert ist; sonst Empfehlungen mit Bewertungen aus dem Joomla Extensions Directory.
- **Warum:** Prüfen allein schützt nicht; eine laufende Schutzschicht fehlt oft.
- **Wie:** Bewertungen mit Stand und Rundungshinweis (security_tools.json).

### Update-Tauglichkeit und Aufräumen alter Sicherungen
- **Was:** Prüfung, ob sich Joomla/WordPress automatisch aktualisieren lässt; alte Sicherungen und alte Aktionsprotokolle lassen sich löschen (jeweils die neueste bleibt).
- **Warum:** Fehlgeschlagene Updates haben meist Rechte-, Speicher- oder Modulgründe; Sicherungen füllen sonst den Webspace.
- **Wie:** Karte "Updates" und Aktion "Alte Sicherungen löschen" (nur Ausgewähltes).

## 1.5.1 - Updates oben, Wiederholungen, grüne Originalzeile

### Update-Karte und Wiederholungen
- **Was:** Eigene Karte "Updates" oben im Ergebnis; fehlgeschlagene Erweiterungs-Updates werden bis zu 3-mal erneut versucht.
- **Warum:** Manche Erweiterungen brauchen erst eine andere; Updates sind das Wichtigste nach einem Vorfall.
- **Wie:** Jeder Versuch steht im Statusfenster; Erweiterungen ohne Kommandozeilen-Installer (z. B. OSMap) zeigen Download-Adresse und Backend-Weg.

### Originalzeile in Grün, JCE über die Datenbank, images/tmp
- **Was:** Bei Joomla-Kerndateien steht die Originalzeile grün unter der roten Schadzeile; schädliche JCE-Profile lassen sich direkt am Befund löschen; images/tmp wird nur genannt, wenn es existiert.
- **Warum:** Weniger Rätselraten beim Bereinigen; keine Meldungen über Ordner, die es nicht gibt.
- **Wie:** Abruf des Originals von GitHub durch deinen PC; JCE-Löschung mit Vorschau und Sicherung.

### Freeware-Fußzeile
- **Was:** Neuer Text: Freeware, ohne Gewährleistung, Änderungen auf eigene Gefahr.
- **Warum:** Klare Aussage zu Haftung und Verwendung.
- **Wie:** Fußzeile der Oberfläche und LIZENZ.txt.

## 1.5 - Cluster, Datenbank-Bereich, Reihenfolge der Lösungen

### Prüfungen in Clustern
- **Was:** Zusammengehörige Prüfungen stehen in einer Klammer mit Beschreibung des Vorgehens.
- **Warum:** Übersicht über das, was ein Vorgehen abdeckt.
- **Wie:** "Cluster auswählen/abwählen" schaltet alle um.

### Bereich "Datenbank" (optional)
- **Was:** Eigene Verbindung, Rechte-Prüfung, Suche nach eingeschleustem Code in allen Textspalten, Aufbau-Auffälligkeiten, aktuelle Vorfälle.
- **Warum:** Viele Angriffe liegen in der Datenbank, nicht in Dateien.
- **Wie:** Nur lesende SELECT-Abfragen; das Passwort bleibt im Arbeitsspeicher.

### Lösungen in empfohlener Reihenfolge
- **Was:** Nummerierte Schritte mit "Warum jetzt?", Temp-Ordner, alte Sicherungen, JCE ohne Sicherung als bewusste Ausnahme, Schadcode-Ausschnitte.
- **Warum:** Die Reihenfolge entscheidet, ob neue Hintertüren entstehen.
- **Wie:** Es erscheinen nur Schritte, die für die Seite nötig sind.

### Eine Startdatei, PHP-Erkennung
- **Was:** Nur noch start.bat; die PHP-Version wird erkannt statt eingetragen.
- **Warum:** Weniger Fehlbedienung.
- **Wie:** Erkennung aus Webantwort, .htaccess und Prozessen.

## 1.4 - Startbildschirm, Erweiterungs-Updates, Statusfenster

### Startbildschirm mit Fortschritt
- **Was:** Statt eines schwarzen Fensters zeigt ein Startfenster jeden Schritt mit Prozentwert.
- **Warum:** Man sieht, dass etwas passiert.
- **Wie:** Der Prozentwert ist eine Schätzung nach festen Gewichten.

### Erweiterungs-Updates und Statusfenster
- **Was:** Erweiterungs-Updates zum Anklicken, mit Sicherung vorher und Versionskontrolle nachher; ein Statusfenster zeigt jeden Befehl und die Antwort.
- **Warum:** Veraltete Erweiterungen sind das häufigste Einfallstor.
- **Wie:** Joomla-Befehl extension:install mit der Download-Adresse aus dem Update-Verzeichnis; nur gegen Testumgebungen geprüft.

### Temp-Ordner, JCE-Profile, Schadcode-Dateien
- **Was:** Aktionen zum Leeren von tmp, Löschen schädlicher JCE-Profile und Entfernen gemeldeter Webshell-Dateien.
- **Warum:** Das sind die häufigsten Reste nach einem Hack.
- **Wie:** Immer nach Sicherung und Bestätigung; Code in normalen Dateien bleibt Handarbeit.

## 1.3 - Protokolle sichern

### Protokolle auf den PC sichern
- **Was:** Zugriffs- und Fehlerprotokolle werden auf deinen PC kopiert.
- **Warum:** Viele Hoster löschen alte Protokolle; danach lässt sich ein Einbruch nicht mehr nachvollziehen.
- **Wie:** Erst suchen, dann bestätigen, dann sichern; Größe und SHA-256 werden geprüft; Wiederholung kopiert nur Neues.

## 1.2 - Übergabe an Claude, Online-Listen, erste Lösungen

### An Claude übergeben und Online-Abgleich
- **Was:** Ein Knopf bereitet die Berichte vor; die aktuelle Liste verwundbarer Erweiterungen wird online verglichen.
- **Warum:** Auswertung und Abgleich sollen einfacher sein.
- **Wie:** Das Programm lädt nichts hoch und kennt dein Claude-Konto nicht.

### Lösungen auf Knopfdruck
- **Was:** Feste Aktionen: Schreibrechte, Cache leeren, Joomla aktualisieren.
- **Warum:** Wiederkehrende Handgriffe sollen sicher und nachvollziehbar sein.
- **Wie:** Vorschau, Bestätigung, Sicherung, Abbruch ohne gültige Sicherung.

## 1.1 - Weniger Fehlalarme

### Fehlalarme reduziert
- **Was:** Bilder, Cache-Dateien, leere index.php, übliche Dateinamen, Schutzregeln und Update-Wellen lösen keinen Alarm mehr aus; Angriffsversuche zählen nur bei Antwort 2xx als kritisch.
- **Warum:** Der erste echte Lauf zeigte zu viele harmlose Treffer.
- **Wie:** Feinere Regeln und Ausnahmen; abgewehrte Versuche erscheinen als Hinweis.

### Verbindungstest mit Countdown
- **Was:** Zeitgrenze pro Schritt, Abbrechen-Knopf.
- **Warum:** Hängende Verbindungen sollen nicht blockieren.
- **Wie:** Countdown bis 45 Sekunden.

## 1.0 - Erste Fassung

### Prüfungen, Oberfläche, Bericht
- **Was:** SSH-Verbindung, Prüfkatalog für Joomla (Webshells, Dateien, Rechte, Erweiterungen, Protokolle, Datenbank), Oberfläche im Browser, Bericht und ZIP-Export, Startdatei für Windows.
- **Warum:** Nach einem Hack sollten Spuren schnell und ohne Server-Änderung gefunden werden.
- **Wie:** Alle Prüfungen nur lesend; Ergebnis mit Farben und Empfehlung.

