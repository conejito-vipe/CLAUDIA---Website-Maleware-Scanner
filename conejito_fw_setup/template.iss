; CONEJITO Framework - Inno-Setup-Vorlage (aus CLAUDIA 3.1.4) für alle Programme: Installation nur für den aktuellen Benutzer, ohne Administratorrechte,
; Programmdatei aus PyInstaller (dist-exe\_work\dist\<Name>). Das Programm legt neben diese Datei ein kleines installer\app.iss mit
;   #define AppShortName "NAME"      #define AppGuid "GUID ohne Klammern"      #define AppExe "NAME.exe"      #define AppIcon "..\paket\assets\logo.ico"
; und bindet die Vorlage ein:  #include "..\conejito_fw_setup\template.iss"  (framework_sync kopiert setup/ nach conejito_fw_setup/).
; Seiten: Lizenz (DE/EN), SmartScreen-Hinweis mit Bild, Ziel, Bereit (ohne Bildlaufleisten), Fertig. Texte bündig zur Überschrift.
; Deinstallation wie im Programm: lokale Daten immer, persönliche Daten (PersonalDir) nur nach Rückfrage, still nie.
; Bilder: wizard.bmp, wizard_small.bmp (32 Bit mit Alpha), hinweis_smartscreen.bmp erzeugt tools/make_installer_art.py aus dem Logo.
; Update: alte Programmdateien (_internal) werden zuerst entfernt, ein laufendes Programm wird geschlossen, nach stiller Aktualisierung
; (Update im Programm) startet das Programm wieder. Das ist der beste Stand aus CLAUDIA und CLAUDIOS, er gilt für alle Programme.
; Optional im Programm-app.iss VOR dem Include: AppFullName (langer Name, Standard = AppShortName), LicenseDe (deutsche Lizenzdatei, Standard
; ..\LIZENZ.txt), AppSrcDir (Ordner der gebauten Dateien, Standard ..\dist-exe\_work\dist\<Name>), PersonalDir (persönlicher Ordner für die
; Rückfrage), KeepAuditLog (1 = Scan-Protokoll logs\audit.jsonl bleibt erhalten). Weitere Dateien oder Löschregeln: eigene
; Abschnitte (Files, InstallDelete, UninstallDelete, ...) VOR dem Include in der app.iss (Inno erlaubt jeden Abschnitt mehrfach; die Vorlage
; endet mit dem Code-Abschnitt, alles dahinter würde als Programmcode gelesen). In Kommentaren nie Abschnittsnamen in eckigen Klammern
; schreiben: Tests der Programme suchen die Abschnitte im Text.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
; Persönlicher Ordner (Einstellungen, Verbindungen): wird nur nach Rückfrage entfernt. Standard = %APPDATA%\<Name> (CLAUDIA).
#ifndef PersonalDir
  #define PersonalDir "{userappdata}\" + AppShortName
#endif
; 1 = Protokoll behalten: logs\audit.jsonl (Tageslimits, Missbrauchsschutz) bleibt bei jeder Deinstallation erhalten; der Ordner
; tools und cache werden entfernt, andere Protokolle auch. Standard 0 = ganzer lokaler Ordner entfernen (CLAUDIA).
#ifndef KeepAuditLog
  #define KeepAuditLog 0
#endif
#ifndef AuthorName
  #define AuthorName "conejito-vipe"
#endif
#ifndef AppFullName
  #define AppFullName AppShortName
#endif
#ifndef LicenseDe
  #define LicenseDe "..\LIZENZ.txt"
#endif
#ifndef AppSrcDir
  #define AppSrcDir "..\dist-exe\_work\dist\" + AppShortName
#endif
#ifndef AppArtDir
  #define AppArtDir "."
#endif
#ifndef WizardSmallFile
  #define WizardSmallFile "wizard_small.bmp"
#endif

[Setup]
AppId={{{#AppGuid}}
AppName={#AppFullName}
AppVersion={#AppVersion}
AppPublisher=GitHub - {#AuthorName}
AppPublisherURL=https://github.com/{#AuthorName}
AppCopyright=Copyright (c) 2026 {#AuthorName}
VersionInfoVersion={#AppVersion}.0
VersionInfoCompany={#AuthorName}
VersionInfoDescription={#AppFullName} Setup
VersionInfoProductName={#AppShortName}
DefaultDirName={localappdata}\Programs\{#AppShortName}
DefaultGroupName={#AppShortName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
WizardResizable=yes
WizardImageAlphaFormat=defined
OutputDir=Output
OutputBaseFilename={#AppShortName}-Setup-{#AppVersion}
LicenseFile=..\LICENSE
SetupIconFile={#AppIcon}
WizardImageFile={#AppArtDir}\wizard.bmp
WizardSmallImageFile={#AppArtDir}\{#WizardSmallFile}
UninstallDisplayName={#AppFullName}
UninstallDisplayIcon={app}\{#AppExe}
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"; LicenseFile: "{#LicenseDe}"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\LICENSE"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "{#AppArtDir}\hinweis_smartscreen.bmp"; DestDir: "{tmp}"; Flags: dontcopy
Source: "{#AppSrcDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#AppShortName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#AppShortName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{#AppShortName}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Check: WizardSilent; Flags: nowait

[InstallDelete]
; Programmdateien der alten Version entfernen (Reste verhindern); Einstellungen und Berichte liegen außerhalb und bleiben erhalten.
Type: filesandordirs; Name: "{app}\_internal"

[UninstallDelete]
; Dasselbe wie die Deinstallation im Programm: Protokolle, Zwischenspeicher und Sperrdatei (nur dieser PC, neu erzeugbar) immer;
; persönliche Daten (PersonalDir) nur nach Rückfrage (CurUninstallStepChanged); Berichte in Dokumente nie.
#if KeepAuditLog
Type: filesandordirs; Name: "{localappdata}\{#AppShortName}\tools"
Type: filesandordirs; Name: "{localappdata}\{#AppShortName}\cache"
#else
Type: filesandordirs; Name: "{localappdata}\{#AppShortName}"
#endif
Type: filesandordirs; Name: "{userappdata}\{#AppShortName}\cache"
Type: filesandordirs; Name: "{userappdata}\{#AppShortName}\protokoll"
Type: files; Name: "{userappdata}\{#AppShortName}\launcher.log"

[CustomMessages]
german.SmartTitle=Windows-Meldung beim Start
german.SmartSub=Warum Windows warnt und was du tun kannst
german.SmartText={#AppShortName} ist ein kostenloses Programm ohne Herstellerzertifikat. Deshalb kann Windows (Microsoft Defender SmartScreen) beim ersten Start die Meldung „Der Computer wurde durch Windows geschützt“ anzeigen. Das liegt am fehlenden Zertifikat, nicht an einem Fund.%n%nSo geht es weiter: Klicke auf „Weitere Informationen“ (falls sichtbar) und dann auf „Trotzdem ausführen“. Der Quelltext ist offen einsehbar: github.com/conejito-vipe.
english.SmartTitle=Windows message at start
english.SmartSub=Why Windows warns and what you can do
english.SmartText={#AppShortName} is a free program without a publisher certificate. Therefore Windows (Microsoft Defender SmartScreen) may show the message "Windows protected your PC" when it starts for the first time. This is due to the missing certificate, not to a finding.%n%nTo continue: click "More info" (if shown) and then "Run anyway". The source code is open: github.com/conejito-vipe.
german.UpdateAsk={#AppShortName} %1 ist bereits installiert. Die neue Version ist %2.%nSoll auf %2 aktualisiert werden? Deine Verbindungen, Einstellungen und Berichte bleiben erhalten.
english.UpdateAsk={#AppShortName} %1 is already installed. The new version is %2.%nUpdate to %2? Your connections, settings and reports are kept.
german.SameAsk={#AppShortName} %1 ist bereits installiert.%nSoll sie neu installiert (repariert) werden? Deine Daten bleiben erhalten.
english.SameAsk={#AppShortName} %1 is already installed.%nReinstall (repair) it? Your data is kept.
german.OlderAsk=Es ist bereits eine NEUERE Version (%1) installiert als diese (%2).%nTrotzdem auf %2 zurückstellen? Deine Daten bleiben erhalten.
english.OlderAsk=A NEWER version (%1) is already installed than this one (%2).%nDowngrade to %2 anyway? Your data is kept.
german.PersonalAsk=Sollen auch deine Einstellungen und gespeicherten Daten (zum Beispiel Verbindungen oder Verlauf) entfernt werden?%n%nOrdner: %1%n%nNein behält sie für eine spätere Installation. Deine Berichte im Ordner Dokumente bleiben in jedem Fall erhalten.
english.PersonalAsk=Also remove your settings and saved data (for example connections or history)?%n%nFolder: %1%n%nNo keeps them for a later installation. Your reports in the Documents folder are kept in any case.

[Code]
const
  UninstKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{{#AppGuid}}_is1';

function VerPart(var S: String): Integer;
var P: Integer;
begin
  P := Pos('.', S);
  if P = 0 then begin Result := StrToIntDef(S, 0); S := ''; end
  else begin Result := StrToIntDef(Copy(S, 1, P - 1), 0); Delete(S, 1, P); end;
end;

function CompareVer(A, B: String): Integer;
var I, X, Y: Integer;
begin
  Result := 0;
  for I := 1 to 4 do
  begin
    X := VerPart(A); Y := VerPart(B);
    if X < Y then begin Result := -1; Exit; end;
    if X > Y then begin Result := 1; Exit; end;
  end;
end;

function ReadInstalledVersion(var Old: String): Boolean;
begin
  Result := RegQueryStringValue(HKCU, UninstKey, 'DisplayVersion', Old) or
            RegQueryStringValue(HKLM, UninstKey, 'DisplayVersion', Old);
end;

var
  SmartPage: TWizardPage;

procedure AlignWithHeading;
var D: Integer;
begin
  { Unterzeile und Seiteninhalt beginnen bündig mit der Überschrift (Inno rückt sie sonst ein) }
  D := WizardForm.PageDescriptionLabel.Left - WizardForm.PageNameLabel.Left;
  if D > 0 then
  begin
    WizardForm.PageDescriptionLabel.Left := WizardForm.PageNameLabel.Left;
    WizardForm.PageDescriptionLabel.Width := WizardForm.PageDescriptionLabel.Width + D;
  end;
  D := WizardForm.InnerNotebook.Left - WizardForm.PageNameLabel.Left;
  if D > 0 then
  begin
    WizardForm.InnerNotebook.Left := WizardForm.PageNameLabel.Left;
    WizardForm.InnerNotebook.Width := WizardForm.InnerNotebook.Width + D;
  end;
end;

procedure InitializeWizard;
var Txt: TNewStaticText; Pic: TBitmapImage; Hint: String;
begin
  AlignWithHeading;
  WizardForm.ReadyMemo.ScrollBars := ssNone;          { "Bereit zur Installation": keine Bildlaufleisten (der Inhalt ist kurz) }
  { Hinweis zur Windows-Meldung: nach der Installation, vor der letzten Seite }
  SmartPage := CreateCustomPage(wpInstalling, CustomMessage('SmartTitle'), CustomMessage('SmartSub'));
  Pic := TBitmapImage.Create(SmartPage);
  Pic.Parent := SmartPage.Surface;
  Pic.Stretch := True;
  Pic.Width := ScaleX(210); Pic.Height := ScaleY(196);
  Pic.Left := SmartPage.SurfaceWidth - Pic.Width; Pic.Top := ScaleY(4);
  Pic.Anchors := [akTop, akRight];                 { bleibt am rechten Rand, auch wenn das Fenster größer wird }
  ExtractTemporaryFile('hinweis_smartscreen.bmp');
  Pic.Bitmap.LoadFromFile(ExpandConstant('{tmp}\hinweis_smartscreen.bmp'));
  Txt := TNewStaticText.Create(SmartPage);
  Txt.Parent := SmartPage.Surface;
  Txt.Left := 0; Txt.Top := ScaleY(4);
  Txt.AutoSize := False; Txt.WordWrap := True;
  Txt.Width := Pic.Left - ScaleX(16);
  Txt.Height := ScaleY(240);
  Txt.Anchors := [akLeft, akTop, akRight];
  Hint := CustomMessage('SmartText');
  StringChange(Hint, '%n', #13#10);       { StringChange verändert die Variable selbst }
  Txt.Caption := Hint;
end;

function InitializeSetup(): Boolean;
var Old, Msg: String; C: Integer;
begin
  Result := True;
  if not ReadInstalledVersion(Old) then Exit;
  if WizardSilent then Exit;
  C := CompareVer(Old, '{#AppVersion}');
  if C < 0 then Msg := FmtMessage(CustomMessage('UpdateAsk'), [Old, '{#AppVersion}'])
  else if C = 0 then Msg := FmtMessage(CustomMessage('SameAsk'), [Old])
  else Msg := FmtMessage(CustomMessage('OlderAsk'), [Old, '{#AppVersion}']);
  Result := MsgBox(Msg, mbConfirmation, MB_YESNO) = IDYES;
end;

procedure RemoveLogsExceptAudit(Dir: String);
{ Protokolle löschen, logs\audit.jsonl (Tageslimits) bleibt: sonst setzt eine Neuinstallation die Limits zurück. }
var FindRec: TFindRec;
begin
  if not FindFirst(Dir + '\*', FindRec) then Exit;
  try
    repeat
      if (FindRec.Name <> '.') and (FindRec.Name <> '..') then begin
        if (FindRec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then DelTree(Dir + '\' + FindRec.Name, True, True, True)
        else if LowerCase(FindRec.Name) <> 'audit.jsonl' then DeleteFile(Dir + '\' + FindRec.Name);
      end;
    until not FindNext(FindRec);
  finally
    FindClose(FindRec);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var Dir: String;
begin
  if CurUninstallStep <> usPostUninstall then Exit;
  if {#KeepAuditLog} then RemoveLogsExceptAudit(ExpandConstant('{localappdata}\{#AppShortName}\logs'));
  Dir := ExpandConstant('{#PersonalDir}');
  if not DirExists(Dir) then Exit;
  if UninstallSilent then Exit;                    { still (auch aus dem Programm heraus): persönliche Daten bleiben, das Programm hat selbst gefragt }
  if MsgBox(FmtMessage(CustomMessage('PersonalAsk'), [Dir]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    DelTree(Dir, True, True, True)
  else
    RemoveDir(Dir);                                { nur wenn leer }
end;
