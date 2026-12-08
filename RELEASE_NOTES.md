# CLAUDIA 3.1.5 - Update for the exe as well, crash after connecting fixed

- **Program update in the exe and the Mac app**: "Install update" now also works in the built versions. Installed with the Windows installer: CLAUDIA downloads CLAUDIA-Setup-<version>.exe, checks the SHA-256, closes and runs the installer silently over the existing installation (same folder, Inno rolls back on errors by itself), then CLAUDIA restarts. Portable folder and Mac app: the matching ZIP is downloaded, checked and extracted next to the program; after closing, the old folder or CLAUDIA.app is renamed and the new version is put in its place (if that fails, it is renamed back). The old version is removed on the next start of the new version. Nothing in the program is changed before it closes. Why: In the exe the button was greyed out and the new version had to be downloaded by hand.
- **Crash after connecting (exe) fixed**: The exe closed without a message when connecting to the server. Why: Image and text objects of the start screen (tkinter) were released by garbage collection in another thread while paramiko was loading; Tcl then aborts hard (Windows error 0x80000003).

<details>
<summary>Deutsch</summary>

# CLAUDIA 3.1.5 - Update auch für die exe, Absturz nach dem Verbinden behoben

- **Programm-Update auch in der exe und der Mac-App**: "Update installieren" funktioniert jetzt auch in den gebauten Fassungen. Vom Windows-Installer eingerichtet: CLAUDIA lädt CLAUDIA-Setup-<Version>.exe, prüft die SHA-256, beendet sich und spielt den Installer still über die vorhandene Installation (gleicher Ordner, Inno rollt bei Fehlern selbst zurück), danach startet CLAUDIA neu. Portabler Ordner und Mac-App: Das passende ZIP wird geladen, geprüft und neben dem Programm entpackt; nach dem Beenden wird der alte Ordner bzw. CLAUDIA.app umbenannt und die neue Fassung an seine Stelle gesetzt (scheitert das, wird zurückbenannt). Der alte Stand wird beim nächsten Start der neuen Version entfernt. Vor dem Beenden wird am Programm nichts verändert. Warum: In der exe war der Knopf ausgegraut, die neue Version musste von Hand geladen werden.
- **Absturz nach dem Verbinden (exe) behoben**: Die exe schloss sich beim Verbinden mit dem Server ohne Meldung. Warum: Bild- und Textobjekte des Startbilds (tkinter) wurden vom Aufräumen des Speichers in einem anderen Faden freigegeben, während paramiko geladen wurde; Tcl bricht dann hart ab (Windows-Fehler 0x80000003).

</details>
