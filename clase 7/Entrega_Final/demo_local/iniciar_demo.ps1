# =====================================================================
# TicketUP - Entrega final: demo LOCAL SIN DOCKER
#   1) PostgreSQL 16 embebido (paquete Python pgserver) en 127.0.0.1:55432
#   2) Base ticketup_tp: si no existe, se recrea con ejecutar_entrega.py
#   3) Metabase portable (Java 21 + metabase.jar de Clase6\metabase\herramientas)
# Los procesos se lanzan con Win32_Process para que sobrevivan al cierre de la consola.
# Uso:  powershell -ExecutionPolicy Bypass -File iniciar_demo.ps1
# Requisitos: Python 3.11+ con pgserver y psycopg[binary]; haber corrido una vez
#             Clase6\metabase\instalar.ps1 (descarga Java y Metabase, ~600 MB).
# =====================================================================
$ErrorActionPreference = 'Stop'
$aqui    = Split-Path -Parent $MyInvocation.MyCommand.Path
$entrega = Split-Path -Parent $aqui
$raiz    = Split-Path -Parent (Split-Path -Parent $entrega)
$herr    = Join-Path $raiz 'Clase6\metabase\herramientas'
$pgdata  = Join-Path $herr 'pgdata'
$puerto  = 55432
$env:PYTHONIOENCODING = 'utf-8'

function Lanzar([string]$linea, [string]$dir) {
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create `
        -Arguments @{ CommandLine = $linea; CurrentDirectory = $dir }
    if ($r.ReturnValue -ne 0) { throw "No se pudo lanzar: $linea (codigo $($r.ReturnValue))" }
}

if (-not (Test-Path (Join-Path $herr 'metabase.jar'))) {
    throw "Falta Metabase portable. Ejecutar antes: $raiz\Clase6\metabase\instalar.ps1"
}

# --- PostgreSQL ---------------------------------------------------------
$pgbin = python -c "import pgserver._commands as c; print(c.POSTGRES_BIN_PATH)"
if (-not (Test-Path (Join-Path $pgdata 'PG_VERSION'))) {
    Write-Host 'Creando cluster PostgreSQL...'
    & (Join-Path $pgbin 'initdb.exe') -D $pgdata -U postgres --auth=trust --encoding=UTF8 --locale=C | Out-Null
}
& (Join-Path $pgbin 'pg_isready.exe') -h 127.0.0.1 -p $puerto *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Iniciando PostgreSQL en el puerto $puerto..."
    $log = Join-Path $herr 'postgres.log'
    Lanzar "`"$(Join-Path $pgbin 'pg_ctl.exe')`" start -D `"$pgdata`" -l `"$log`" -o `"-p $puerto -h 127.0.0.1`"" $herr
    $limite = (Get-Date).AddSeconds(60)
    do {
        Start-Sleep 1
        & (Join-Path $pgbin 'pg_isready.exe') -h 127.0.0.1 -p $puerto *> $null
    } until ($LASTEXITCODE -eq 0 -or (Get-Date) -gt $limite)
    if ($LASTEXITCODE -ne 0) { throw "PostgreSQL no respondio. Ver $log" }
}

$hay = & (Join-Path $pgbin 'psql.exe') -h 127.0.0.1 -p $puerto -U postgres -d postgres -tAc `
    "select count(*) from pg_database where datname='ticketup_tp'"
if ("$hay".Trim() -ne '1') {
    Write-Host 'Creando la base ticketup_tp (scripts 01-54, ~30 s)...'
    python (Join-Path $entrega 'python\ejecutar_entrega.py')
    if ($LASTEXITCODE -ne 0) { throw 'Fallo la carga de la base. Ver resultados\' }
}

# --- Metabase -----------------------------------------------------------
try { $ok = (Invoke-RestMethod 'http://localhost:3000/api/health' -TimeoutSec 3).status -eq 'ok' } catch { $ok = $false }
if (-not $ok) {
    Write-Host 'Iniciando Metabase (1-3 minutos)...'
    $java = Join-Path $herr 'jre21\bin\java.exe'
    $cmd  = "cmd.exe /c set MB_JETTY_PORT=3000&& set `"MB_DB_FILE=$(Join-Path $herr 'metabase.db')`"&& " +
            "set MB_CHECK_FOR_UPDATES=false&& set MB_ANON_TRACKING_ENABLED=false&& " +
            "`"$java`" -Duser.timezone=GMT --add-opens java.base/java.nio=ALL-UNNAMED -jar metabase.jar " +
            "> metabase.log 2> metabase.err.log"
    Lanzar $cmd $herr
    $limite = (Get-Date).AddMinutes(6)
    do {
        Start-Sleep 5
        try { $ok = (Invoke-RestMethod 'http://localhost:3000/api/health' -TimeoutSec 3).status -eq 'ok' } catch { $ok = $false }
    } until ($ok -or (Get-Date) -gt $limite)
    if (-not $ok) { throw "Metabase no respondio. Ver $herr\metabase.log" }
}
Write-Host ''
Write-Host 'Listo.'
Write-Host '  PostgreSQL : postgresql://postgres@127.0.0.1:55432/ticketup_tp'
Write-Host '  Metabase   : http://localhost:3000   (admin@ticketup.local / TicketUP-BI-2026!)'
Write-Host '  Si el tablero no existe:  python demo_local\configurar_metabase.py'
