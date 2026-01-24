; Inno Setup Script for Kismon Windows Installer
; Requires Inno Setup 6.0 or later: https://jrsoftware.org/isinfo.php

#define MyAppName "Kismon"
#define MyAppVersion "1.0.5"
#define MyAppPublisher "Patrick Salecker"
#define MyAppURL "https://www.salecker.org/software/kismon.html"
#define MyAppExeName "kismon.exe"

[Setup]
; NOTE: The value of AppId uniquely identifies this application.
AppId={{8F3D2A4C-9B7E-4A1D-8C3E-5F6A7B8C9D0E}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
LicenseFile=COPYING
InfoBeforeFile=docs\INSTALL_NOW.md
OutputDir=dist
OutputBaseFilename=Install-Kismon-{#MyAppVersion}
; SetupIconFile=files\kismon.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked; OnlyBelowVersion: 6.1; Check: not IsAdminInstallMode

[Files]
; Main executable and dependencies (from PyInstaller build)
Source: "dist\kismon\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Documentation
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "COPYING"; DestDir: "{app}"; Flags: ignoreversion
Source: "docs\WINDOWS_INSTALL_GUIDE.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "docs\TESTING.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "docs\CROSS_PLATFORM_CHANGES.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "docs\README.md"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: quicklaunchicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
  GTKInstalled: Boolean;
begin
  Result := True;

  // Check if GTK is installed
  GTKInstalled := FileExists(ExpandConstant('{pf}\GTK3-Runtime\bin\libgtk-3-0.dll')) or
                  FileExists(ExpandConstant('{pf64}\GTK3-Runtime\bin\libgtk-3-0.dll')) or
                  DirExists('C:\msys64\mingw64\bin');

  if not GTKInstalled then
  begin
    if MsgBox('GTK3 Runtime is required to run Kismon but was not detected on your system.' + #13#10 + #13#10 +
              'Would you like to visit the download page to install GTK3 Runtime?' + #13#10 + #13#10 +
              'Option 1 (Recommended): Download MSYS2 from https://www.msys2.org/' + #13#10 +
              'Option 2: Download GTK3 Runtime from GitHub' + #13#10 + #13#10 +
              'Click Yes to open installation instructions, or No to continue anyway.',
              mbConfirmation, MB_YESNO) = IDYES then
    begin
      ShellExec('open', 'https://www.msys2.org/', '', '', SW_SHOWNORMAL, ewNoWait, ResultCode);
      Result := False; // Cancel installation to let user install GTK first
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    // Create config directory in user's AppData
    CreateDir(ExpandConstant('{localappdata}\Kismon'));
  end;
end;
