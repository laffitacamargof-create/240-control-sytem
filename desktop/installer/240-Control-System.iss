; Inno Setup installer for 240 Control System
#define ProductName "240 Control System"
#define ProductVersion "0.1.0"

[Setup]
AppId={{7D5D1A3B-3C6F-4F8E-9A12-240C0A7E2026}
AppName={#ProductName}
AppVersion={#ProductVersion}
AppPublisher=240 Control System
DefaultDirName={localappdata}\Programs\240 Control System
DefaultGroupName={#ProductName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=..\..\dist\installer
OutputBaseFilename=240-Control-System-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName={#ProductName}
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "..\..\dist\ControlSystem240\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\dist\240Sync.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[Icons]
Name: "{group}\240 Control System"; Filename: "{app}\ControlSystem240.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\240 Control System"; Filename: "{app}\ControlSystem240.exe"; WorkingDir: "{app}"; Tasks: desktopicon

Name: "{userstartup}\240 Control System Sync"; Filename: "{app}\240Sync.exe"; WorkingDir: "{app}"

[Run]
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "Instalando el runtime de Microsoft Edge WebView2..."; Flags: waituntilterminated
Filename: "{app}\ControlSystem240.exe"; Description: "Abrir 240 Control System"; WorkingDir: "{app}"; Flags: postinstall nowait skipifsilent
