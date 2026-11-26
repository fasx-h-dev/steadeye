; Inno Setup recipe for Steadeye's Windows installer.
; Build: build camera/VCamSample.sln (Release x64), then the app with PyInstaller (dist\Steadeye), then:
;   ISCC.exe installer.iss
; Result: ..\installer\Steadeye-Setup-<version>.exe
; Needs admin once (like most camera apps): it installs Steadeye Camera, the built-in virtual camera, which
; Windows only allows for the whole computer. Installs into Program Files.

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
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=admin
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
; Steadeye Camera needs Windows 11 (build 22000+); on Windows 10 the app still works with OBS Virtual Camera
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Steadeye\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Steadeye Camera: helper next to the app, camera code in ProgramData (readable by the Windows camera service)
Source: "camera\x64\Release\VCamSample.exe"; DestDir: "{app}\camera"; DestName: "SteadeyeCamera.exe"; Flags: ignoreversion
Source: "camera\x64\Release\VCamSampleSource.dll"; DestDir: "{commonappdata}\Steadeye\camera"; DestName: "SteadeyeCameraSource.dll"; Flags: ignoreversion regserver 64bit restartreplace uninsrestartdelete; OnlyBelowVersion: 0; MinVersion: 10.0.22000

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\Steadeye.exe"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Steadeye.exe"; Tasks: desktopicon

[Run]
; start as the normal user (not as admin)
Filename: "{app}\Steadeye.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent runasoriginaluser

; Note: your eye pictures and settings in %LOCALAPPDATA%\Steadeye are kept on uninstall (your data, your choice).
