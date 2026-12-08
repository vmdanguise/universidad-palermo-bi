# =====================================================================
# TicketUP - Inicia PostgreSQL 16 (puerto fijo 55432) y Metabase (3000)
# 1) Si la base no existe, la crea y carga todo el TP (scripts 01..08).
# 2) Levanta Metabase con Java 21 portable y espera a que responda.
# Uso:  powershell -ExecutionPolicy Bypass -File iniciar.ps1
# =====================================================================
$ErrorActionPreference = 'Stop'
$aqui   = Split-Path -Parent $MyInvocation.MyCommand.Path
$clase6 = Split-Path -Parent $aqui
$herr   = Join-Path $aqui 'herramientas'
$pgdata = Join-Path $herr 'pgdata'
$puerto = 55432
$uri    = "postgresql://postgres@127.0.0.1:$puerto/postgres"
$env:PYTHONIOENCODING = 'utf-8'

# --- PostgreSQL (binarios incluidos en el paquete pgserver de Python) ---
$pgbin = python -c "import pgserver._commands as c; print(c.POSTGRES_BIN_PATH)"
$pgctl = Join-Path $pgbin 'pg_ctl.exe'
if (-not (Test-Path (Join-Path $pgdata 'PG_VERSION'))) {
    Write-Host 'Creando cluster PostgreSQL...'
    & (Join-Path $pgbin 'initdb.exe') -D $pgdata -U postgres --auth=trust --encoding=UTF8 --locale=C | Out-Null
}
& $pgctl status -D $pgdata *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Iniciando PostgreSQL en el puerto $puerto..."
    # Sin pipe: pg_ctl hereda la salida al postmaster y el pipe nunca se cierra
    Start-Process -FilePath $pgctl -WindowStyle Hidden -ArgumentList `
        'start', '-D', "`"$pgdata`"", '-l', "`"$(Join-Path $herr 'postgres.log')`"", '-o', "`"-p $puerto -h 127.0.0.1`""
}
$limite = (Get-Date).AddSeconds(60)
do {
    Start-Sleep 1
    & (Join-Path $pgbin 'pg_isready.exe') -h 127.0.0.1 -p $puerto *> $null
} until ($LASTEXITCODE -eq 0 -or (Get-Date) -gt $limite)
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL no respondio. Ver herramientas\postgres.log' }
$hayDw = & (Join-Path $pgbin 'psql.exe') -h 127.0.0.1 -p $puerto -U postgres -d postgres -tAc "select count(*) from pg_views where viewname='v_bi_objetivos'"
if ("$hayDw".Trim() -ne '1') {
    Write-Host 'Cargando el TP (OLTP, datos, DW, vistas BI)...'
    python (Join-Path $clase6 'python\ejecutar_todo.py') $uri
}

# --- Metabase ---
try { $ok = (Invoke-RestMethod 'http://localhost:3000/api/health' -TimeoutSec 3).status -eq 'ok' } catch { $ok = $false }
if (-not $ok) {
    Write-Host 'Iniciando Metabase (la primera vez tarda 1-3 minutos)...'
    # El PostgreSQL embebido no trae la base de zonas horarias: solo acepta GMT
    $env:MB_JETTY_PORT = '3000'
    $env:MB_DB_FILE = Join-Path $herr 'metabase.db'
    $env:MB_CHECK_FOR_UPDATES = 'false'
    $env:MB_ANON_TRACKING_ENABLED = 'false'
    Start-Process -FilePath (Join-Path $herr 'jre21\bin\java.exe') `
        -ArgumentList '-Duser.timezone=GMT', '--add-opens', 'java.base/java.nio=ALL-UNNAMED', '-jar', 'metabase.jar' `
        -WorkingDirectory $herr -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $herr 'metabase.log') -RedirectStandardError (Join-Path $herr 'metabase.err.log')
    $limite = (Get-Date).AddMinutes(6)
    do {
        Start-Sleep 5
        try { $ok = (Invoke-RestMethod 'http://localhost:3000/api/health' -TimeoutSec 3).status -eq 'ok' } catch { $ok = $false }
    } until ($ok -or (Get-Date) -gt $limite)
    if (-not $ok) { throw 'Metabase no respondio. Ver herramientas\metabase.log' }
}
Write-Host 'Listo:  http://localhost:3000'
