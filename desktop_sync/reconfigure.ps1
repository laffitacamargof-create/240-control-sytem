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
& $Exe --setup --cab $dialog.FileName
if ($LASTEXITCODE -ne 0) { throw "No se pudo guardar la configuración DPAPI." }
Write-Host "Configuración actualizada. La tarea de sincronización continuará con la nueva base y token."
