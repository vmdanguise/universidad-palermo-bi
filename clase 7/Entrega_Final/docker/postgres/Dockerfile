# TicketUP - PostgreSQL 16 con la base de aplicación de Metabase creada al iniciar.
# La base analítica ticketup_tp la crea el servicio "cargador" (imagen herramientas).
FROM postgres:16

ENV TZ=America/Argentina/Buenos_Aires \
    POSTGRES_USER=postgres \
    POSTGRES_DB=postgres

COPY docker/init/ /docker-entrypoint-initdb.d/

HEALTHCHECK --interval=5s --timeout=3s --retries=20 CMD pg_isready -U postgres || exit 1
