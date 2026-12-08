# TicketUP - Cube SIN Docker (Node.js 20+), contra el PostgreSQL de la demo local.
#   Playground: http://localhost:4000    API SQL (protocolo Postgres): localhost:15432 (cube/cube)
# La ruta del curso contiene '&', que rompe npx/cmd: se invoca node directamente.
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path (Join-Path $aqui 'node_modules\@cubejs-backend\server'))) {
    Push-Location $aqui; npm install --no-audit --no-fund; Pop-Location
}
# El postinstall de @cubejs-backend/native tampoco corre con '&' en la ruta: se baja el binario a mano.
$nativo = Join-Path $aqui 'node_modules\@cubejs-backend\native'
if (-not (Get-ChildItem $nativo -Recurse -Filter *.node -ErrorAction SilentlyContinue)) {
    Push-Location $nativo
    node (Join-Path $aqui 'node_modules\@cubejs-infra\post-installer\dist\bin.js')
    Pop-Location
}
$pgbin = python -c "import pgserver._commands as c; print(c.POSTGRES_BIN_PATH)"
& (Join-Path $pgbin 'psql.exe') -h 127.0.0.1 -p 55432 -U postgres -d ticketup_tp -q -v ON_ERROR_STOP=1 `
    -f (Join-Path $aqui 'preparar_rol_cube_local.sql')
if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar el rol ticketup_cube (iniciar antes demo_local\iniciar_demo.ps1)' }

try { $ok = (Invoke-WebRequest 'http://localhost:4000/readyz' -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { $ok = $false }
if (-not $ok) {
    $node = (Get-Command node).Source
    $srv  = Join-Path $aqui 'node_modules\@cubejs-backend\server\bin\server'
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{
        CommandLine = "`"$node`" `"$srv`""; CurrentDirectory = $aqui }
    if ($r.ReturnValue -ne 0) { throw "No se pudo iniciar Cube (codigo $($r.ReturnValue))" }
    $limite = (Get-Date).AddSeconds(90)
    do {
        Start-Sleep 3
        try { $ok = (Invoke-WebRequest 'http://localhost:4000/readyz' -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { $ok = $false }
    } until ($ok -or (Get-Date) -gt $limite)
    if (-not $ok) { throw 'Cube no respondio en el puerto 4000' }
}
Write-Host 'Cube listo: http://localhost:4000  (SQL: psql -h 127.0.0.1 -p 15432 -U cube, clave cube)'
