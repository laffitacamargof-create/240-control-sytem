# Construye ControlSystem240-Setup.exe como ejecutable nativo Windows x64.
# Sustituye a Inno Setup, cuyo cargador es siempre de 32 bits.
# Requiere: dist\ControlSystem240.exe, dist\ControlSystem240Manager.exe,
# dist\ControlSystem240Onboarding.exe y dist\version.txt (PyInstaller x64),
# y Visual Studio con herramientas C++ x64 (windows-latest los incluye).
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Dist = Join-Path $Root "dist"
$SetupDir = Join-Path $Dist "setup"
New-Item -ItemType Directory -Force -Path $SetupDir | Out-Null

$Version = (Get-Content (Join-Path $Dist "version.txt") -Raw).Trim()
if (-not $Version) { throw "dist/version.txt esta vacio" }

foreach ($exe in @("ControlSystem240.exe", "ControlSystem240Manager.exe", "ControlSystem240Onboarding.exe")) {
  $path = Join-Path $Dist $exe
  if (-not (Test-Path $path)) { throw "Falta la carga util: $path" }
  $bytes = [System.IO.File]::ReadAllBytes($path)
  $peOffset = [BitConverter]::ToInt32($bytes, 0x3C)
  $machine = [BitConverter]::ToUInt16($bytes, $peOffset + 4)
  if ($machine -ne 0x8664) { throw "$exe no es x64 (machine=0x$($machine.ToString('X4')))" }
}

function RcPath([string]$path) { return $path.Replace("\", "\\") }
$rc = @"
1 ICON "$(RcPath (Join-Path $Root 'app.ico'))"
101 RCDATA "$(RcPath (Join-Path $Dist 'ControlSystem240.exe'))"
102 RCDATA "$(RcPath (Join-Path $Dist 'ControlSystem240Manager.exe'))"
103 RCDATA "$(RcPath (Join-Path $Dist 'ControlSystem240Onboarding.exe'))"
104 RCDATA "$(RcPath (Join-Path $PSScriptRoot 'install.ps1'))"
105 RCDATA "$(RcPath (Join-Path $PSScriptRoot 'update.ps1'))"
106 RCDATA "$(RcPath (Join-Path $PSScriptRoot 'run-sync.ps1'))"
107 RCDATA "$(RcPath (Join-Path $PSScriptRoot 'reconfigure.ps1'))"
108 RCDATA "$(RcPath (Join-Path $Dist 'version.txt'))"
"@
$rcFile = Join-Path $Dist "payload.rc"
Set-Content -Path $rcFile -Value $rc -Encoding ASCII

$vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
$vsPath = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vsPath) { throw "No se encontro Visual Studio con herramientas C++ x64" }
$vcvars = Join-Path $vsPath "VC\Auxiliary\Build\vcvars64.bat"
$installerC = Join-Path $PSScriptRoot "installer.c"
$setupExe = Join-Path $SetupDir "ControlSystem240-Setup.exe"
$build = "call `"$vcvars`" && rc /nologo /fo `"$Dist\payload.res`" `"$rcFile`" && " +
  "cl /nologo /O2 /utf-8 /DCS240_VERSION=L\`"$Version\`" /Fe:`"$setupExe`" `"$installerC`" `"$Dist\payload.res`" " +
  "/link /SUBSYSTEM:WINDOWS /ENTRY:wWinMainCRTStartup /MACHINE:X64 user32.lib gdi32.lib shell32.lib ole32.lib advapi32.lib uuid.lib"
cmd /c $build
if ($LASTEXITCODE -ne 0) { throw "La compilacion del instalador x64 fallo" }

$bytes = [System.IO.File]::ReadAllBytes($setupExe)
$peOffset = [BitConverter]::ToInt32($bytes, 0x3C)
$machine = [BitConverter]::ToUInt16($bytes, $peOffset + 4)
if ($machine -ne 0x8664) { throw "El instalador no es x64 (machine=0x$($machine.ToString('X4')))" }
Write-Host "Instalador x64 construido: $setupExe (version $Version)"
