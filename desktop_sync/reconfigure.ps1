$ErrorActionPreference = "Stop"
$InstallRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Exe = Join-Path $InstallRoot "ControlSystem240.exe"
if (-not (Test-Path $Exe)) { throw "No se encontró ControlSystem240.exe." }
$TaskName = "240 Control System - Desktop Sync"
try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction Stop } catch {}
& $Exe --change-cab
if ($LASTEXITCODE -ne 0) { throw "No se pudo cambiar el archivo local del negocio vinculado." }
Start-ScheduledTask -TaskName $TaskName
Write-Host "Archivo local actualizado. Se conserva la misma cadena, negocio y token de sincronización."
