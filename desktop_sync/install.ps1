param([switch]$SkipUpdateCheckStart)
$ErrorActionPreference = "Stop"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\ControlSystem240"
$Exe = Join-Path $InstallRoot "ControlSystem240.exe"
$Config = Join-Path $env:LOCALAPPDATA "ControlSystem240\sync-config.dpapi"
if (-not (Test-Path $Exe)) { throw "No se encontró ControlSystem240.exe en $InstallRoot" }
if (-not (Test-Path $Config)) { throw "Falta la configuración protegida. Ejecuta nuevamente el instalador y completa el alta con el servidor." }
$TaskName = "240 Control System - Desktop Sync"
$Runner = Join-Path $InstallRoot "run-sync.ps1"
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Runner + '"' )
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 2) -ExecutionTimeLimit ([TimeSpan]::Zero)
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Sincroniza una copia estable de data.CAB sin modificar el original." -Force | Out-Null
# Primera sincronizacion verificada antes de arrancar el residente (sin
# carrera entre --once y el residente por la misma configuracion).
$FirstSyncOk = $true
try {
    & $Exe --once
    if ($LASTEXITCODE -ne 0) { $FirstSyncOk = $false }
} catch { $FirstSyncOk = $false }
Start-ScheduledTask -TaskName $TaskName
$Updater = Join-Path $InstallRoot "update.ps1"
$UpdateAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Updater + '"')
$UpdateLogonTrigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$UpdateDailyTrigger = New-ScheduledTaskTrigger -Daily -At 3:15am
$UpdatePeriodicTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddHours(6) -RepetitionInterval (New-TimeSpan -Hours 6) -RepetitionDuration (New-TimeSpan -Days 3650)
Register-ScheduledTask -TaskName "240 Control System - Actualizaciones" -Action $UpdateAction -Trigger @($UpdateLogonTrigger, $UpdateDailyTrigger, $UpdatePeriodicTrigger) -Principal $Principal -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20)) -Description "Busca actualizaciones oficiales de 240 Control System." -Force | Out-Null
if (-not $SkipUpdateCheckStart) { Start-ScheduledTask -TaskName "240 Control System - Actualizaciones" }
Write-Host "Instalación completada. Alta remota y configuración local verificadas antes de instalar."
Write-Host "El sincronizador no escribe, elimina ni reemplaza el data.CAB original."
if (-not $FirstSyncOk) { Write-Warning "Primera sincronizacion pendiente; el residente reintentara solo."; exit 2 }
Write-Host "Primera sincronizacion verificada."
