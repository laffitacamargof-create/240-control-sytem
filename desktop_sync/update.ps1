$param([switch]$SmokeTest)
$ErrorActionPreference = "Stop"
$LogDir = Join-Path $env:LOCALAPPDATA "ControlSystem240"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
Start-Transcript -Path (Join-Path $LogDir "updater.log") -Append | Out-Null
$Owner = "laffitacamargof-create"
$Repo = "240-control-sytem"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\ControlSystem240"
$VersionFile = Join-Path $InstallRoot "version.txt"
if ($SmokeTest) { Write-Output "Updater script loaded successfully."; exit 0 }
$Current = "0.0.0"
if (Test-Path $VersionFile) { $Current = (Get-Content $VersionFile -Raw).Trim() }
$Release = $null
try {
  $Release = Invoke-RestMethod -Uri "https://api.github.com/repos/$Owner/$Repo/releases/latest" -Headers @{ "User-Agent" = "ControlSystem240-Updater" }
} catch {
  $status = 0
  try { $status = [int]$_.Exception.Response.StatusCode } catch {}
  if ($status -eq 404) {
    Write-Output "Todavía no existe una Release oficial publicada; no hay actualización que instalar."
    Stop-Transcript | Out-Null
    exit 0
  }
  throw
}
$Latest = ([string]$Release.tag_name).Replace("desktop-v", "").TrimStart("v")
try { $IsNewer = [version]$Latest -gt [version]$Current } catch { throw "Versión inválida recibida desde GitHub." }
if (-not $IsNewer) { Write-Output "Control System 240 ya está actualizado ($Current)."; exit 0 }
$Asset = $Release.assets | Where-Object { $_.name -eq "ControlSystem240-Setup.exe" } | Select-Object -First 1
if (-not $Asset) { throw "La versión $Latest no contiene el instalador oficial." }
$TempInstaller = Join-Path $env:TEMP "ControlSystem240-Setup-$Latest.exe"
Invoke-WebRequest -Uri $Asset.browser_download_url -OutFile $TempInstaller
$Hash = (Get-FileHash -Path $TempInstaller -Algorithm SHA256).Hash.ToLowerInvariant()
$ChecksumAsset = $Release.assets | Where-Object { $_.name -eq "SHA256SUMS.txt" } | Select-Object -First 1
if ($ChecksumAsset) {
  $ChecksumFile = Join-Path $env:TEMP "ControlSystem240-SHA256SUMS.txt"
  Invoke-WebRequest -Uri $ChecksumAsset.browser_download_url -OutFile $ChecksumFile
  $Expected = (Get-Content $ChecksumFile | Where-Object { $_ -match "ControlSystem240-Setup.exe$" } | Select-Object -First 1).Split(" ")[0].ToLowerInvariant()
  if ($Expected -ne $Hash) { Remove-Item $TempInstaller -Force; throw "La verificación SHA-256 del instalador no coincide." }
} elseif ($Asset.digest -and $Asset.digest -match "^sha256:(.+)$" -and $Hash -ne $Matches[1].ToLowerInvariant()) {
  Remove-Item $TempInstaller -Force
  throw "La verificación SHA-256 del instalador no coincide."
}
$Process = Start-Process -FilePath $TempInstaller -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS" -Wait -PassThru
if ($Process.ExitCode -ne 0) { throw "El instalador terminó con código $($Process.ExitCode)." }
Write-Output "Actualización instalada: $Current -> $Latest"
