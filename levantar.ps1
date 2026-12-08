# =====================================================================
# TicketUP - levanta la entrega final completa con Docker (Windows).
# Uso (desde la raíz del repo):
#     powershell -ExecutionPolicy Bypass -File levantar.ps1          # levantar
#     powershell -ExecutionPolicy Bypass -File levantar.ps1 -Bajar   # detener
#     powershell -ExecutionPolicy Bypass -File levantar.ps1 -Reset   # borrar datos y recrear
# Requisito: Docker Desktop encendido en modo contenedores LINUX.
# =====================================================================
param([switch]$Bajar, [switch]$Reset)
$ErrorActionPreference = 'Stop'
$docker = Join-Path $PSScriptRoot 'clase 7\Entrega_Final\docker'

docker info --format '{{.OSType}}' 2>$null | Out-String | Set-Variable os
if ($LASTEXITCODE -ne 0) { throw 'Docker no responde. Encendé Docker Desktop y volvé a intentar.' }
if ($os.Trim() -ne 'linux') { throw "Docker está en modo '$($os.Trim())'. Cambiá a contenedores Linux (menú de Docker Desktop)." }

Push-Location $docker
try {
    if ($Bajar) { docker compose down; return }
    if ($Reset) { docker compose down -v }
    docker compose up -d --build
    if ($LASTEXITCODE -ne 0) { throw 'docker compose up falló.' }
    Write-Host "`nEsperando la carga de la base y la configuración del tablero (3-5 min la primera vez)..."
    docker compose wait configurador | Out-Null
    docker compose logs --no-log-prefix configurador | Select-Object -Last 8
} finally { Pop-Location }
