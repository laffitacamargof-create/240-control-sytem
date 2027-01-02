# Autoactualizacion del sincronizador de escritorio de 240 Control System.
#
# Se ejecuta solo: al iniciar sesion, al arrancar el sincronizador, cada 6 horas
# mientras esta conectado y a diario. Consulta el canal oficial de releases
# desktop-v* en el servidor (GitHub), y si hay una version mas nueva descarga el
# instalador, verifica su SHA-256 (obligatorio) y lo instala en silencio.
# El usuario nunca tiene que buscar ni ejecutar un instalador a mano.
param(
    [switch]$Force,
    [int]$MinIntervalHours = 6
)
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$Owner = "laffitacamargof-create"
$Repo = "240-control-sytem"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\ControlSystem240"
$StateDir = Join-Path $env:LOCALAPPDATA "ControlSystem240"
$VersionFile = Join-Path $InstallRoot "version.txt"
$StateFile = Join-Path $StateDir "last-update-check.txt"
$LogFile = Join-Path $StateDir "updater.log"
New-Item -ItemType Directory -Force -Path $StateDir | Out-Null

function Write-UpdateLog([string]$Message) {
    $line = "{0} {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $Message
    Add-Content -Path $LogFile -Value $line -Encoding UTF8
    Write-Output $line
}

# Una sola comprobacion a la vez, aunque coincidan logon, tarea y agente.
$Mutex = New-Object System.Threading.Mutex($false, "Global\ControlSystem240-Updater")
if (-not $Mutex.WaitOne(0)) {
    Write-UpdateLog "Otra comprobacion de actualizaciones ya esta en curso; se omite."
    exit 0
}

$TempInstaller = $null
$Stage = "consulta"
try {
    if (-not $Force -and (Test-Path $StateFile)) {
        $LastCheck = [datetime]::MinValue
        if ([datetime]::TryParse((Get-Content $StateFile -Raw).Trim(), [ref]$LastCheck)) {
            if ((Get-Date) -lt $LastCheck.AddHours($MinIntervalHours)) {
                Write-UpdateLog "Comprobacion reciente ($LastCheck); se omite hasta cumplir $MinIntervalHours h."
                exit 0
            }
        }
    }

    $Current = "0.0.0"
    if (Test-Path $VersionFile) { $Current = (Get-Content $VersionFile -Raw).Trim() }
    $Headers = @{ "User-Agent" = "ControlSystem240-Updater"; "Accept" = "application/vnd.github+json" }

    # Canal del sincronizador: solo releases desktop-vX.Y.Z publicadas.
    # Nunca la release generica mas reciente: ahi puede caer Android o la web.
    $Releases = Invoke-RestMethod -Uri "https://api.github.com/repos/$Owner/$Repo/releases?per_page=30" -Headers $Headers -TimeoutSec 30
    $Candidates = @()
    foreach ($Release in @($Releases)) {
        if ($Release.draft -or $Release.prerelease) { continue }
        if ([string]$Release.tag_name -match '^desktop-v(\d+\.\d+\.\d+)$') {
            $Candidates += [pscustomobject]@{ Version = [version]$Matches[1]; Release = $Release }
        }
    }
    # Consulta correcta: desde aqui rige el intervalo minimo entre chequeos.
    Set-Content -Path $StateFile -Value (Get-Date -Format "o") -Encoding UTF8
    if ($Candidates.Count -eq 0) {
        Write-UpdateLog "El servidor no publica ninguna version desktop-v*; nada que actualizar."
        exit 0
    }
    $Best = $Candidates | Sort-Object Version -Descending | Select-Object -First 1
    $Latest = $Best.Version.ToString()
    if ($Best.Version -le [version]$Current) {
        Write-UpdateLog "Control System 240 ya esta actualizado ($Current)."
        exit 0
    }

    $Stage = "descarga"
    # Instalador con panel: nombre que el bot no sobrescribe; si no esta,
    # el oficial de la release (desde 0.3.9 es el mismo instalador nativo).
    $Asset = $Best.Release.assets | Where-Object { $_.name -eq "ControlSystem240-Setup-panel-$Latest.exe" } | Select-Object -First 1
    if (-not $Asset) { $Asset = $Best.Release.assets | Where-Object { $_.name -eq "ControlSystem240-Setup.exe" } | Select-Object -First 1 }
    if (-not $Asset) { throw "La version $Latest no contiene el instalador oficial." }
    $TempInstaller = Join-Path $env:TEMP "ControlSystem240-Setup-$Latest.exe"
    Invoke-WebRequest -Uri $Asset.browser_download_url -OutFile $TempInstaller -Headers $Headers -TimeoutSec 900
    $Hash = (Get-FileHash -Path $TempInstaller -Algorithm SHA256).Hash.ToLowerInvariant()

    # Verificacion obligatoria: sin SHA-256 del servidor no se instala nada.
    $Stage = "verificacion"
    $Expected = $null
    $ChecksumAsset = $Best.Release.assets | Where-Object { $_.name -eq "SHA256SUMS-panel-$Latest.txt" } | Select-Object -First 1
    if (-not $ChecksumAsset) { $ChecksumAsset = $Best.Release.assets | Where-Object { $_.name -eq "SHA256SUMS.txt" } | Select-Object -First 1 }
    if ($ChecksumAsset) {
        $ChecksumFile = Join-Path $env:TEMP "ControlSystem240-SHA256SUMS.txt"
        Invoke-WebRequest -Uri $ChecksumAsset.browser_download_url -OutFile $ChecksumFile -Headers $Headers -TimeoutSec 60
        $Line = Get-Content $ChecksumFile | Where-Object { $_ -match [regex]::Escape($Asset.name) + '\s*$' } | Select-Object -First 1
        if ($Line) { $Expected = ($Line -split '\s+')[0].ToLowerInvariant() }
    }
    if (-not $Expected -and $Asset.digest -match '^sha256:([0-9a-fA-F]{64})$') {
        $Expected = $Matches[1].ToLowerInvariant()
    }
    if (-not $Expected) { throw "La version $Latest no publica SHA-256; no se instala sin verificar." }
    if ($Expected -ne $Hash) { throw "La verificacion SHA-256 del instalador no coincide." }

    $Stage = "instalacion"
    Write-UpdateLog "Actualizando automaticamente $Current -> $Latest (SHA-256 verificado)."
    $Process = Start-Process -FilePath $TempInstaller -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS" -Wait -PassThru
    if ($Process.ExitCode -ne 0) { throw "El instalador termino con codigo $($Process.ExitCode)." }
    $Installed = ""
    if (Test-Path $VersionFile) { $Installed = (Get-Content $VersionFile -Raw).Trim() }
    if ($Installed -ne $Latest) { throw "La version instalada ($Installed) no coincide con la publicada ($Latest)." }
    Write-UpdateLog "Actualizacion instalada: $Current -> $Latest"
    # El instalador cierra el agente al actualizar; dejarlo corriendo de nuevo.
    try { Start-ScheduledTask -TaskName "240 Control System - Desktop Sync" -ErrorAction Stop } catch { }
    exit 0
}
catch {
    Write-UpdateLog "Actualizacion no aplicada en etapa '$Stage': $($_.Exception.Message)"
    # Sin conexion o descarga fallida: no es error del usuario; se reintenta
    # en el proximo chequeo. Verificacion/instalacion si devuelven error.
    if ($Stage -eq "consulta" -or $Stage -eq "descarga") { exit 0 }
    exit 1
}
finally {
    if ($TempInstaller -and (Test-Path $TempInstaller)) { Remove-Item $TempInstaller -Force -ErrorAction SilentlyContinue }
    $Mutex.ReleaseMutex()
    $Mutex.Dispose()
}
