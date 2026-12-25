$ErrorActionPreference = "Stop"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\ControlSystem240"
$Exe = Join-Path $InstallRoot "ControlSystem240.exe"
if (-not (Test-Path $Exe)) { throw "No se encontró ControlSystem240.exe en $InstallRoot" }
# The guided wizard handles license validation, chain selection/creation,
# business creation, local password, CAB selection and server-side token provisioning.
& $Exe --setup
if ($LASTEXITCODE -ne 0) { throw "No se pudo completar el alta del establecimiento del negocio y su sincronización." }
$TaskName = "240 Control System - Desktop Sync"
$Runner = Join-Path $InstallRoot "run-sync.ps1"
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Runner + '"' )
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 2) -ExecutionTimeLimit ([TimeSpan]::Zero)
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Sincroniza una copia de data.CAB cuando OptimaVentas la deja cerrada y estable." -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
$Updater = Join-Path $InstallRoot "update.ps1"
$UpdateAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Updater + '"')
$UpdateLogonTrigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$UpdateDailyTrigger = New-ScheduledTaskTrigger -Daily -At 3:15am
$UpdatePeriodicTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddHours(6) -RepetitionInterval (New-TimeSpan -Hours 6) -RepetitionDuration (New-TimeSpan -Days 3650)
Register-ScheduledTask -TaskName "240 Control System - Actualizaciones" -Action $UpdateAction -Trigger @($UpdateLogonTrigger, $UpdateDailyTrigger, $UpdatePeriodicTrigger) -Principal $Principal -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20)) -Description "Busca actualizaciones oficiales de Control System 240." -Force | Out-Null
Start-ScheduledTask -TaskName "240 Control System - Actualizaciones"
Write-Host "Instalación completada. Sincronización al iniciar sesión y actualizaciones diarias."
Write-Host "El programa no escribe ni reemplaza data.CAB."
