$ErrorActionPreference = "Stop"
$InstallRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Manager = Join-Path $InstallRoot "ControlSystem240Manager.exe"
if (-not (Test-Path $Manager)) { throw "No se encontró el administrador local." }
# The manager prompts for the local administrator password before exposing settings.
Start-Process -FilePath $Manager -Wait
