# CLAUDIA 3.1.10 - Update installs cleanly on Windows

- **Update no longer leaves a broken installation**: On Windows the update now waits until CLAUDIA.exe is released before the installer runs. The installer no longer deletes the program folder before copying the new files. If the update cannot complete, the old version starts again instead of showing a missing-DLL error. Why: A running program locked CLAUDIA.exe; the installer then stopped and left the program folder without its Python runtime.

<details>
<summary>Deutsch</summary>

# CLAUDIA 3.1.10 - Update installiert sich sauber unter Windows

- **Update lässt keine kaputte Installation zurück**: Unter Windows wartet das Update jetzt, bis CLAUDIA.exe freigegeben ist, bevor der Installer läuft. Der Installer löscht den Programmordner nicht mehr vor dem Kopieren der neuen Dateien. Kann das Update nicht abgeschlossen werden, startet die alte Version wieder, statt einen Fehler zur fehlenden DLL zu zeigen. Warum: Ein laufendes Programm hielt CLAUDIA.exe gesperrt; der Installer brach dann ab und ließ den Programmordner ohne seine Python-Laufzeit zurück.

</details>
