$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = (Get-Command python -ErrorAction Stop).Source
Write-Host "Instalando dependencias del sincronizador..."
& $Python -m pip install --upgrade requests pywin32
if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias." }
$Client = Join-Path $Root "sync_client.py"
Write-Host "Configura ahora data.CAB y pega el token del negocio correcto."
& $Python $Client --setup
if ($LASTEXITCODE -ne 0) { throw "No se pudo guardar la configuración DPAPI." }
$TaskName = "240 Control System - Desktop Sync"
$Action = New-ScheduledTaskAction -Execute $Python -Argument ('"' + $Client + '"')
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 2) -ExecutionTimeLimit ([TimeSpan]::Zero)
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Sincroniza data.CAB solo cuando OptimaVentas la deja cerrada y estable." -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
Write-Host "Instalación completada. La tarea arranca al iniciar sesión en Windows."
Write-Host "El sincronizador no escribe ni reemplaza data.CAB."
