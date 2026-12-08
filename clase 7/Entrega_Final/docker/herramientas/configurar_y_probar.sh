#!/bin/sh
# Arma el tablero de Metabase (si no existe) y concilia las cifras del cubo.
# Corre dentro de la red de compose, por eso usa los nombres de servicio.
set -e
python demo_local/configurar_metabase.py --docker --si-no-existe \
  --url http://metabase:3000 --url-publica "${MB_URL_PUBLICA:-http://localhost:3001}"
python cube/probar_cube.py http://cube:4000
echo
echo "================================================================"
echo " TicketUP listo"
echo "   Metabase : ${MB_URL_PUBLICA:-http://localhost:3001}  (admin@ticketup.local / TicketUP-BI-2026!)"
echo "   Cube     : ${CUBE_URL_PUBLICA:-http://localhost:4010}  (Playground)"
echo "================================================================"
