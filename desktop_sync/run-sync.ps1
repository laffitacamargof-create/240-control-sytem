$ErrorActionPreference = "Stop"
$InstallRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Exe = Join-Path $InstallRoot "ControlSystem240.exe"
if (-not (Test-Path $Exe)) { throw "No se encontro ControlSystem240.exe." }
# Al conectarse, primero autoactualizarse segun el servidor (con intervalo
# minimo interno). Si no hay conexion o falla, se sincroniza igual.
$Updater = Join-Path $InstallRoot "update.ps1"
if (Test-Path $Updater) {
    try {
        & powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File $Updater
    } catch {
        Write-Warning "No se pudo comprobar actualizaciones: $($_.Exception.Message)"
    }
}
& $Exe --interval 30
exit $LASTEXITCODE
