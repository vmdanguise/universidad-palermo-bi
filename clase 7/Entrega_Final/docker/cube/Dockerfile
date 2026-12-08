# TicketUP - Cube Core v1.8 con el modelo semántico (cubos ventas, accesos, objetivos
# y dimensiones conformadas) copiado en la imagen. La conexión se define en docker-compose.yml.
FROM cubejs/cube:v1.8

COPY cube/model/ /cube/conf/model/

# La imagen no trae curl: el chequeo usa el fetch de Node.
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=30 \
  CMD node -e "fetch('http://localhost:4000/readyz').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
