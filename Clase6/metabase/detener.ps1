# TicketUP - Detiene Metabase y PostgreSQL (los datos quedan guardados)
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$herr = Join-Path $aqui 'herramientas'
Get-CimInstance Win32_Process -Filter "Name = 'java.exe'" |
    Where-Object { $_.CommandLine -like '*metabase.jar*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host "Metabase detenido (PID $($_.ProcessId))" }
$pgbin = python -c "import pgserver._commands as c; print(c.POSTGRES_BIN_PATH)"
& (Join-Path $pgbin 'pg_ctl.exe') stop -D (Join-Path $herr 'pgdata') -m fast
