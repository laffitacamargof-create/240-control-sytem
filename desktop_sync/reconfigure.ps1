$ErrorActionPreference = "Stop"
$InstallRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Wizard = Join-Path $InstallRoot "ControlSystem240Onboarding.exe"
if (-not (Test-Path $Wizard)) { throw "No se encontró el asistente de reconfiguración." }
$TaskName = "240 Control System - Desktop Sync"
try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction Stop } catch {}
try {
    $process = Start-Process -FilePath $Wizard -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "La reconfiguración fue cancelada o no se completó." }
} finally {
    try { Start-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch {}
}
Write-Host "Reconfiguración completada. Las credenciales de plataforma no se almacenan."
