$ErrorActionPreference = "Stop"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\ControlSystem240"
$TaskName = "240 Control System - Desktop Sync"
$Runner = Join-Path $InstallRoot "run-sync.ps1"
if (-not (Test-Path $Runner)) { throw "No se encontró el ejecutor de sincronización." }
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Runner + '"' )
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 2) -ExecutionTimeLimit ([TimeSpan]::Zero)
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Sincroniza una copia estable de data.CAB en segundo plano." -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
$Updater = Join-Path $InstallRoot "update.ps1"
$UpdateAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Updater + '"')
$UpdateTrigger = New-ScheduledTaskTrigger -Daily -At 3:15am
Register-ScheduledTask -TaskName "240 Control System - Actualizaciones" -Action $UpdateAction -Trigger $UpdateTrigger -Principal $Principal -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20)) -Description "Busca actualizaciones oficiales." -Force | Out-Null
Write-Host "Sincronización automática configurada. No se escribe ni reemplaza data.CAB."
