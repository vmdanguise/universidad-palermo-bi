#!/usr/bin/env sh
# TicketUP - levanta la entrega final completa con Docker (Linux / macOS / Git Bash).
#   ./levantar.sh          levantar
#   ./levantar.sh bajar    detener
#   ./levantar.sh reset    borrar datos y recrear
set -e
cd "$(dirname "$0")/clase 7/Entrega_Final/docker"

docker info >/dev/null 2>&1 || { echo "Docker no responde. Encendé Docker y volvé a intentar."; exit 1; }

case "${1:-}" in
  bajar) docker compose down; exit 0 ;;
  reset) docker compose down -v ;;
esac

docker compose up -d --build
echo
echo "Esperando la carga de la base y la configuración del tablero (3-5 min la primera vez)..."
docker compose wait configurador >/dev/null
docker compose logs --no-log-prefix configurador | tail -n 8
