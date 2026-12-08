# TicketUP - herramientas Python de la entrega:
#   cargador     -> python/ejecutar_entrega.py   (recrea ticketup_tp: 59 scripts / 60 pasos)
#   configurador -> demo_local/configurar_metabase.py + cube/probar_cube.py
# El CSV (datos/) y la salida (resultados/) se montan como volúmenes.
FROM python:3.12-slim

ENV PYTHONIOENCODING=utf-8 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN pip install "psycopg[binary]==3.3.*"

WORKDIR /entrega
COPY python/ python/
COPY sql/ sql/
COPY demo_local/configurar_metabase.py demo_local/
COPY cube/probar_cube.py cube/probar_cube_sql.py cube/
COPY docker/herramientas/configurar_y_probar.sh /usr/local/bin/configurar_y_probar
RUN sed -i 's/\r$//' /usr/local/bin/configurar_y_probar && chmod +x /usr/local/bin/configurar_y_probar \
    && mkdir -p datos resultados

CMD ["python", "python/ejecutar_entrega.py", "postgresql://postgres:postgres@postgres:5432/postgres"]
