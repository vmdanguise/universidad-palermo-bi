# TicketUP - Detiene Metabase y PostgreSQL de la demo local (sin Docker).
$aqui   = Split-Path -Parent $MyInvocation.MyCommand.Path
$raiz   = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $aqui))
$herr   = Join-Path $raiz 'Clase6\metabase\herramientas'
Get-CimInstance Win32_Process -Filter "Name='java.exe'" |
    Where-Object { $_.CommandLine -like '*metabase.jar*' } |
    ForEach-Object { Write-Host "Deteniendo Metabase (PID $($_.ProcessId))"; Stop-Process -Id $_.ProcessId -Force }
$pgbin = python -c "import pgserver._commands as c; print(c.POSTGRES_BIN_PATH)"
& (Join-Path $pgbin 'pg_ctl.exe') stop -D (Join-Path $herr 'pgdata') -m fast
