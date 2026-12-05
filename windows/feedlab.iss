; FeedLab LSCX installer (Inno Setup 6). Built by windows\build.ps1 from build\FeedLab.
#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif

[Setup]
; FeedLab LSCX: own AppId, folder, registry key and shortcuts, so it lives next to FeedLab
AppId={{00404F43-465F-4BFB-8AF1-FDC0DAC38670}
AppName=FeedLab LSCX
AppVersion={#MyAppVersion}
AppVerName=FeedLab LSCX {#MyAppVersion}
AppPublisher=IZ0JNY
AppPublisherURL=https://github.com/IZ0JNY/FeedLab-LSC
AppSupportURL=https://github.com/IZ0JNY/FeedLab-LSC/issues
DefaultDirName={localappdata}\Programs\FeedLab-LSCX
DefaultGroupName=FeedLab LSCX
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist
OutputBaseFilename=FeedLab-LSCX-Setup-{#MyAppVersion}
SetupIconFile=feedlab.ico
UninstallDisplayIcon={app}\feedlab.ico
UninstallDisplayName=FeedLab LSCX {#MyAppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
CloseApplications=yes
; an existing FeedLab folder is reported by the [Code] below (one message, with what is kept)
DirExistsWarning=no
VersionInfoVersion={#MyAppVersion}
VersionInfoCompany=IZ0JNY
VersionInfoDescription=FeedLab LSCX setup - 23/13/9/6/3 cm feed design
VersionInfoProductName=FeedLab LSCX
VersionInfoProductVersion={#MyAppVersion}
VersionInfoCopyright=(c) Ivan De Cesaris IZ0JNY - GPLv3
LicenseFile=..\LICENSE

ShowLanguageDialog=yes
UsePreviousLanguage=no

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
italian.AppComment=Progettazione di feed/illuminatori a microonde
english.AppComment=Microwave feed/illuminator design
italian.InBrowser=nel browser
english.InBrowser=in the browser
italian.AlreadyThere=FeedLab LSCX è già presente nella cartella:%n%n%1%n%nI file del programma verranno sovrascritti con questa versione ({#MyAppVersion}). La cartella output, i progetti, le simulazioni e le impostazioni non vengono toccati.%n%nContinuare?
english.AlreadyThere=FeedLab LSCX is already in the folder:%n%n%1%n%nThe program files will be overwritten with this version ({#MyAppVersion}). The output folder, projects, simulations and settings are not touched.%n%nContinue?

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Registry]
; language chosen in the installer = default language of the app (changeable in the app sidebar)
Root: HKCU; Subkey: "Software\FeedLab-LSC"; ValueType: string; ValueName: "Language"; ValueData: "{language}"; Flags: uninsdeletekey

[InstallDelete]
Type: filesandordirs; Name: "{app}\app"
; clean upgrade: no packages left over from the previous version
Type: filesandordirs; Name: "{app}\python"
; Start-menu entry "in the browser" of a previous install in the other language (recreated below)
Type: files; Name: "{autoprograms}\FeedLab LSCX (nel browser).lnk"
Type: files; Name: "{autoprograms}\FeedLab LSCX (in the browser).lnk"
; shortcuts of the versions named «FeedLab LSC» (up to 0.3.1): the program is now FeedLab LSCX (5/12/2026)
Type: files; Name: "{autoprograms}\FeedLab LSC.lnk"
Type: files; Name: "{autoprograms}\FeedLab LSC (nel browser).lnk"
Type: files; Name: "{autoprograms}\FeedLab LSC (in the browser).lnk"
Type: files; Name: "{autodesktop}\FeedLab LSC.lnk"
; launcher of versions up to 0.4.10 (modified copy of pythonw.exe): no longer used
Type: files; Name: "{app}\python\FeedLab.exe"

[Files]
Source: "..\build\FeedLab\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\FeedLab LSCX"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m feedlab.desktop"; WorkingDir: "{app}\app"; IconFilename: "{app}\feedlab.ico"; AppUserModelID: "IZ0JNY.FeedLabLSC"; Comment: "{cm:AppComment}"
Name: "{autoprograms}\FeedLab LSCX ({cm:InBrowser})"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m feedlab.desktop --browser"; WorkingDir: "{app}\app"; IconFilename: "{app}\feedlab.ico"; AppUserModelID: "IZ0JNY.FeedLabLSC"
Name: "{autodesktop}\FeedLab LSCX"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m feedlab.desktop"; WorkingDir: "{app}\app"; IconFilename: "{app}\feedlab.ico"; AppUserModelID: "IZ0JNY.FeedLabLSC"; Tasks: desktopicon

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-m feedlab.desktop"; WorkingDir: "{app}\app"; Description: "{cm:LaunchProgram,FeedLab LSCX}"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\app"

[Code]
// Existing FeedLab folder: say so and ask before overwriting it (classic installer behaviour).
// Only the program files (python\, app\ and the files of the package) are replaced: output\ and everything
// else in the folder, Documents\FeedLab-LSC and %APPDATA%\FeedLab-LSC are not touched. Silent installs do not ask.
var
  Asked: Boolean;

function Confirm(const D: String): Boolean;
begin
  Result := True;
  if Asked or WizardSilent then
    exit;
  Result := MsgBox(FmtMessage(CustomMessage('AlreadyThere'), [D]), mbConfirmation, MB_YESNO) = IDYES;
  Asked := Result;
end;

function PrevDir(var D: String): Boolean;
var
  K: String;
begin
  K := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{00404F43-465F-4BFB-8AF1-FDC0DAC38670}_is1';
  Result := RegQueryStringValue(HKCU, K, 'InstallLocation', D) or RegQueryStringValue(HKLM, K, 'InstallLocation', D);
  if Result then
  begin
    D := RemoveBackslash(D);
    Result := (D <> '') and DirExists(D);
  end;
end;

// FeedLab already installed: ask right away, before the wizard
function InitializeSetup(): Boolean;
var
  D: String;
begin
  Result := True;
  if PrevDir(D) then
    Result := Confirm(D);
end;

// folder chosen by hand (or a portable copy) that already exists
function NextButtonClick(CurPageID: Integer): Boolean;
var
  D: String;
begin
  Result := True;
  if (CurPageID = wpSelectDir) or (CurPageID = wpReady) then
  begin
    D := RemoveBackslash(WizardDirValue);
    if DirExists(D) then
      Result := Confirm(D);
  end;
end;
