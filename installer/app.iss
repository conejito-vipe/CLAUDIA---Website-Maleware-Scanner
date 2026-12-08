; CLAUDIA-Installer: die gemeinsame Vorlage des CONEJITO Frameworks (conejito_fw_setup\template.iss) mit den Angaben von CLAUDIA.
; Die Vorlage regelt Installation nur für den aktuellen Benutzer, SmartScreen-Hinweis, Update-, Reparatur- und Downgrade-Abfrage,
; das stille Update im Programm, das Entfernen alter Programmdateien und die Deinstallation (Protokolle und Zwischenspeicher immer;
; Einstellungen, Verbindungen und Server-Fingerabdrücke in %APPDATA%\CLAUDIA nur nach Rückfrage; Berichte in Dokumente nie).
; Die Version kommt vom Build (/DAppVersion=...). Die AppId bleibt gleich, damit bestehende Installationen aktualisiert werden.
; Hinweis: SmartScreen zeigt einen Herausgeber nur bei signierten Dateien (siehe README).

#define AppShortName "CLAUDIA"
#define AppGuid "B7C3E9A2-5D41-4F6B-8A17-3C9D2E6F0B54"
#define AppExe "CLAUDIA.exe"
#define AppIcon "..\claudia\assets\claudia.ico"
#define AuthorName "conejito-vipe"
#define AppArtDir "."

; Zusätzlich beim Wechsel von der Python-Fassung (start.bat, eigene .venv): alte Dateien entfernen. Nutzerdaten liegen in %APPDATA%\CLAUDIA.
[InstallDelete]
Type: filesandordirs; Name: "{app}\claudia"
Type: filesandordirs; Name: "{app}\tests"
Type: filesandordirs; Name: "{app}\tools"
Type: filesandordirs; Name: "{app}\.venv"
Type: files; Name: "{app}\start.bat"
Type: files; Name: "{app}\start.command"
Type: files; Name: "{app}\install.command"
Type: files; Name: "{app}\pruefen.bat"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.venv"
Type: files; Name: "{app}\CLAUDIA.lnk"

#include "..\conejito_fw_setup\template.iss"
