$ErrorActionPreference = "Stop"
$InstallRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Exe = Join-Path $InstallRoot "ControlSystem240.exe"
if (-not (Test-Path $Exe)) { throw "No se encontró ControlSystem240.exe." }
Add-Type -AssemblyName System.Windows.Forms
$dialog = New-Object System.Windows.Forms.OpenFileDialog
$dialog.Title = "Selecciona la base de datos local de OptimaVentas"
$dialog.Filter = "Bases Access (*.CAB;*.mdb)|*.CAB;*.mdb|Todos los archivos (*.*)|*.*"
$dialog.FileName = "data.CAB"
$dialog.CheckFileExists = $true
if ($dialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { exit 0 }
$TaskName = "240 Control System - Desktop Sync"
try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction Stop } catch {}
& $Exe --setup --cab $dialog.FileName
if ($LASTEXITCODE -ne 0) { throw "No se pudo guardar la configuración DPAPI." }
$Runner = Join-Path $InstallRoot "run-sync.ps1"
$SyncAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Runner + '"')
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 2) -ExecutionTimeLimit ([TimeSpan]::Zero)
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $SyncAction -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Sincroniza data.CAB cuando OptimaVentas la deja cerrada y estable." -Force | Out-Null
$Updater = Join-Path $InstallRoot "update.ps1"
$UpdateAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $Updater + '"')
$UpdateTrigger = New-ScheduledTaskTrigger -Daily -At 3:15am
Register-ScheduledTask -TaskName "240 Control System - Actualizaciones" -Action $UpdateAction -Trigger $UpdateTrigger -Principal $Principal -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20)) -Description "Busca actualizaciones oficiales de Control System 240." -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host "Configuración actualizada. La sincronización y las actualizaciones quedaron programadas."
