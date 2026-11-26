; Inno Setup recipe for Steadeye's Windows installer.
; Build: first build the app with PyInstaller (dist\Steadeye), then:
;   "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
; Result: ..\installer\Steadeye-Setup-<version>.exe
; Installs per user (no admin needed) into %LOCALAPPDATA%\Programs\Steadeye.

#define AppName "Steadeye"
#define AppVersion "1.0.0"
#define AppPublisher "Faisal Alfatehi"
#define AppURL "https://github.com/fasx-h-dev/steadeye"

[Setup]
; AppId identifies Steadeye to Windows for upgrades/uninstall. Never change it after the first release.
AppId={{D8A3E52A-872E-45B3-989C-7C6065697607}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
LicenseFile=LICENSE
OutputDir=..\installer
OutputBaseFilename=Steadeye-Setup-{#AppVersion}
SetupIconFile=assets\steadeye.ico
UninstallDisplayIcon={app}\Steadeye.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Steadeye\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\Steadeye.exe"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Steadeye.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Steadeye.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

; Note: your eye pictures and settings in %LOCALAPPDATA%\Steadeye are kept on uninstall (your data, your choice).
