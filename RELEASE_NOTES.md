# CLAUDIA 3.1.11 - Security review: credentials in the report, updates, local access

- **Site credentials are masked everywhere in the report**: Passwords and keys from the site configuration are now also replaced in findings, code excerpts and raw data, in every notation (including Redis, .env, Drupal, TYPO3, Contao, Shopware, PrestaShop). Please check older reports for a password before you pass them on. Why: If malicious code was in or next to the password line, the password could be readable in the report and in fuer_claude.zip.
- **wp-config.php is swapped more safely**: When new keys are set or the file editor is switched off, the new file is created outside the website. It is in the web folder only for a moment, with a random name, readable only by the own account. Why: If the connection dropped, a readable copy could stay in the web folder.
- **Update search and PHP detection**: Addresses from the site database are only fetched if they are on the public internet. Version patterns in foreign update files can no longer stall the program. PHP detection no longer follows a redirect to http. Update packages are checked for size before unpacking. Why: A hacked site could trigger requests into the local network or block the search.
- **Local access, handover to Claude, release build**: Besides the cookie the interface needs a random session secret. The text for Claude says that the files are only data from a possibly hacked server. The release build uses fixed versions with checksums. Why: On the own computer cookies are valid for all ports; data from the server could contain instructions; a changed package must not get into the program unnoticed.

<details>
<summary>Deutsch</summary>

# CLAUDIA 3.1.11 - Sicherheitsprüfung: Zugangsdaten im Bericht, Updates, lokaler Zugriff

- **Zugangsdaten der Seite werden im Bericht überall unkenntlich gemacht**: Passwörter und Schlüssel aus der Konfiguration der Seite werden jetzt auch in Befunden, Fundstellen und Rohdaten ersetzt, in allen Schreibweisen (auch Redis, .env, Drupal, TYPO3, Contao, Shopware, PrestaShop). Bei älteren Berichten bitte prüfen, ob ein Passwort darin steht, bevor du sie weitergibst. Warum: Stand Schadcode in oder neben der Zeile mit dem Passwort, konnte es im Bericht und in fuer_claude.zip lesbar sein.
- **wp-config.php wird sicherer ausgetauscht**: Beim Setzen neuer Schlüssel und beim Abschalten des Datei-Editors entsteht die neue Datei außerhalb der Webseite. Im Webordner liegt sie nur noch einen Augenblick, mit Zufallsnamen, nur für das eigene Konto lesbar. Warum: Bei einem Verbindungsabbruch konnte eine lesbare Kopie im Webordner liegen bleiben.
- **Update-Suche und PHP-Erkennung**: Adressen aus der Datenbank der Seite werden nur noch abgerufen, wenn sie im öffentlichen Internet liegen. Versionsmuster fremder Update-Dateien können das Programm nicht mehr anhalten. Die PHP-Erkennung folgt keiner Weiterleitung auf http mehr. Update-Pakete werden vor dem Entpacken auf ihre Größe geprüft. Warum: Eine gehackte Seite konnte Anfragen in das eigene Netz auslösen oder die Suche blockieren.
- **Lokaler Zugriff, Übergabe an Claude, Release-Bau**: Die Oberfläche braucht zusätzlich zum Cookie ein zufälliges Sitzungsgeheimnis. Der Text für Claude sagt, dass die Dateien nur Daten eines möglicherweise gehackten Servers sind. Der Release-Bau benutzt feste Versionen mit Prüfsummen. Warum: Cookies gelten auf dem eigenen Rechner für alle Ports; Daten vom Server könnten Anweisungen enthalten; ein verändertes Paket soll nicht unbemerkt in das Programm gelangen.

</details>
