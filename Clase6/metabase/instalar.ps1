# =====================================================================
# TicketUP - Metabase portable: descarga Java 21 (Temurin JRE) y Metabase
# en Clase6\metabase\herramientas. No instala nada en el sistema ni
# modifica el Java que ya exista en la PC.
# Uso:  powershell -ExecutionPolicy Bypass -File instalar.ps1
# =====================================================================
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'      # acelera Invoke-WebRequest
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$herr = Join-Path $aqui 'herramientas'
$version = 'v0.65.6.x'
New-Item -ItemType Directory -Force $herr | Out-Null

# --- Java 21 portable ---
$jre = Join-Path $herr 'jre21'
if (-not (Test-Path (Join-Path $jre 'bin\java.exe'))) {
    Write-Host 'Descargando Java 21 (Eclipse Temurin JRE)...'
    $zip = Join-Path $herr 'jre21.zip'
    Invoke-WebRequest 'https://api.adoptium.net/v3/binary/latest/21/ga/windows/x64/jre/hotspot/normal/eclipse' -OutFile $zip
    $tmp = Join-Path $herr 'jre_tmp'
    Expand-Archive $zip -DestinationPath $tmp -Force
    Move-Item (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName $jre
    Remove-Item $zip, $tmp -Recurse -Force
}
& (Join-Path $jre 'bin\java.exe') -version

# --- Metabase ---
$jar = Join-Path $herr 'metabase.jar'
if (-not (Test-Path $jar)) {
    Write-Host "Descargando Metabase $version (~500 MB)..."
    Invoke-WebRequest "https://downloads.metabase.com/$version/metabase.jar" -OutFile $jar
}
Write-Host ("metabase.jar: {0:N0} MB" -f ((Get-Item $jar).Length / 1MB))
Write-Host 'Instalacion completa. Siguiente paso: iniciar.ps1'
