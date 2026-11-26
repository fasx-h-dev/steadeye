; Inno Setup recipe for Steadeye's Windows installer.
; Build: build camera_ds/softcam.sln (Release, x64 AND Win32), then the app with PyInstaller (dist\Steadeye),
; then:  ISCC.exe installer.iss
; Result: ..\installer\Steadeye-Setup-<version>.exe
; Needs admin once (like most camera apps): it installs Steadeye Camera, Steadeye's own virtual webcam
; (Windows 10 and 11), which Windows only allows for the whole computer. Installs into Program Files.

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
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\Steadeye\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; Steadeye Camera (based on Softcam, MIT): 64-bit and 32-bit, so every video app can see it
Source: "camera_ds\dist\bin\x64\softcam.dll"; DestDir: "{commonappdata}\Steadeye\camera_ds\x64"; Flags: ignoreversion regserver 64bit restartreplace uninsrestartdelete
Source: "camera_ds\dist\bin\Win32\softcam.dll"; DestDir: "{commonappdata}\Steadeye\camera_ds\x86"; Flags: ignoreversion regserver 32bit restartreplace uninsrestartdelete

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\Steadeye.exe"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Steadeye.exe"; Tasks: desktopicon

[InstallDelete]
; old Windows-11-only prototype helper from earlier test builds
Type: filesandordirs; Name: "{app}\camera"

[Run]
; remove the old prototype camera registration if an earlier test build left it behind
Filename: "{sys}\regsvr32.exe"; Parameters: "/s /u ""{commonappdata}\Steadeye\camera\SteadeyeCameraSource.dll"""; Flags: runhidden skipifdoesntexist; Check: FileExists(ExpandConstant('{commonappdata}\Steadeye\camera\SteadeyeCameraSource.dll'))
; start as the normal user (not as admin)
Filename: "{app}\Steadeye.exe"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent runasoriginaluser

; Note: your eye pictures and settings in %LOCALAPPDATA%\Steadeye are kept on uninstall (your data, your choice).
