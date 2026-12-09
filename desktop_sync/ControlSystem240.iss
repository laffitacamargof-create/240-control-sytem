#define MyAppName "240 Control System"
#define MyAppVersion GetEnv("CS240_APP_VERSION")
#define MyAppPublisher "240 Control System"
#define MyAppExeName "ControlSystem240.exe"

[Setup]
AppId={{8A77A8F0-5D62-4B5D-A69A-240C0240A240}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\ControlSystem240
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist\setup
OutputBaseFilename=ControlSystem240-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesInstallIn64BitMode=x64
CloseApplications=yes
RestartApplications=no

[Files]
Source: "..\dist\ControlSystem240.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\ControlSystem240Manager.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\ControlSystem240Onboarding.exe"; DestDir: "{tmp}"; Flags: dontcopy
Source: "install.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "update.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "run-sync.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "reconfigure.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\version.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\240 Control System\Administrador de escritorio"; Filename: "{app}\ControlSystem240Manager.exe"
Name: "{autodesktop}\240 Control System"; Filename: "{app}\ControlSystem240Manager.exe"
Name: "{userprograms}\240 Control System\Reconfigurar sincronización"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\reconfigure.ps1"""
Name: "{userprograms}\240 Control System\Sincronizar ahora"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--once"
Name: "{userprograms}\240 Control System\Buscar actualizaciones"; Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\update.ps1"""

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\install.ps1"""; Flags: postinstall waituntilterminated skipifsilent; Description: "Configurar data.CAB y sincronización automática"; StatusMsg: "Configurando sincronización segura..."

[Code]
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  if WizardSilent then begin
    try
      ExtractTemporaryFile('ControlSystem240Onboarding.exe');
      if Exec(ExpandConstant('{tmp}\\ControlSystem240Onboarding.exe'), '--validate-config', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
        Result := ResultCode = 0
      else
        Result := False;
    except
      Result := False;
    end;
    if not Result then
      MsgBox('La instalación silenciosa requiere una configuración DPAPI válida, con tokens y contraseña local.', mbError, MB_OK);
    Exit;
  end;
  try
    ExtractTemporaryFile('ControlSystem240Onboarding.exe');
    if not Exec(ExpandConstant('{tmp}\ControlSystem240Onboarding.exe'), '', '', SW_SHOW, ewWaitUntilTerminated, ResultCode) then
      Result := False
    else
      Result := ResultCode = 0;
  except
    Result := False;
  end;
  if not Result then
    MsgBox('No se completó la verificación del servidor. No se instalará el programa.', mbError, MB_OK);
end;

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -Command ""Unregister-ScheduledTask -TaskName '240 Control System - Desktop Sync' -Confirm:$false -ErrorAction SilentlyContinue; Unregister-ScheduledTask -TaskName '240 Control System - Actualizaciones' -Confirm:$false -ErrorAction SilentlyContinue"""; Flags: runhidden

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\ControlSystem240"
