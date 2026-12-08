-- =====================================================================
-- TicketUP - Script 02: carga del CSV (se ejecuta en cada carga)
-- Uso:  psql -v archivo=/datos/scanned_tickets.csv -f 02_carga.sql
-- Es idempotente: correrlo dos veces con el mismo archivo no duplica nada.
-- =====================================================================
\set ON_ERROR_STOP on

-- 0) Abrir registro de carga
INSERT INTO etl.carga_log (archivo) VALUES (:'archivo')
RETURNING carga_id AS carga_id \gset

-- 1) EXTRACT: CSV -> staging (copia fiel, todo texto)
TRUNCATE stg.scanned_tickets_raw;
-- \copy no reemplaza variables, por eso se arma el comando y luego se ejecuta
\set cmd_copy '\\copy stg.scanned_tickets_raw FROM ' :'archivo' ' WITH (FORMAT csv, HEADER true, ENCODING ''UTF8'')'
:cmd_copy

BEGIN;

-- 2) VALIDAR: filas que no cumplen reglas -> stg.rechazos
CREATE TEMP TABLE validas ON COMMIT DROP AS
SELECT r.*,
       CASE
         WHEN r.ticket_id IS NULL OR r.ticket_id !~ '^[0-9a-f]{24}$'        THEN 'ticket_id vacio o con formato invalido'
         WHEN count(*) OVER (PARTITION BY r.ticket_id) > 1                   THEN 'ticket_id duplicado dentro del archivo'
         WHEN r.event_code IS NULL                                           THEN 'event_code vacio'
         WHEN r.sport_organization_code IS NULL OR r.country_code IS NULL    THEN 'organizacion o pais vacio'
         WHEN r.grandstand IS NULL OR r.sector IS NULL                       THEN 'tribuna o sector vacio'
         WHEN r.type IS NULL                                                 THEN 'type vacio'
         WHEN r.mean_price IS NULL OR r.mean_price !~ '^\d+(\.\d+)?$'        THEN 'mean_price no numerico o negativo'
         WHEN r.dim_user IS NULL OR r.dim_user !~ '^\d+$'                    THEN 'dim_user no numerico'
         WHEN r.updated_at IS NULL
           OR r.updated_at !~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}'        THEN 'updated_at con formato invalido'
       END AS motivo
FROM stg.scanned_tickets_raw r;

INSERT INTO stg.rechazos (carga_id, ticket_id, motivo, fila)
SELECT :carga_id, ticket_id, motivo, to_jsonb(v) - 'motivo'
FROM validas v
WHERE motivo IS NOT NULL;

DELETE FROM validas WHERE motivo IS NOT NULL;

-- 3) TRANSFORM + LOAD de dimensiones (solo agrega lo nuevo)
INSERT INTO dw.dim_pais (codigo_pais, nombre_pais)
SELECT DISTINCT upper(trim(country_code)), trim(country_name)
FROM validas
ON CONFLICT (codigo_pais) DO NOTHING;

INSERT INTO dw.dim_organizacion (codigo_org, pais_key)
SELECT DISTINCT upper(trim(v.sport_organization_code)), p.pais_key
FROM validas v
JOIN dw.dim_pais p ON p.codigo_pais = upper(trim(v.country_code))
ON CONFLICT (codigo_org) DO NOTHING;

INSERT INTO dw.dim_evento (codigo_evento, tipo_evento, rama, org_key)
SELECT DISTINCT ON (v.event_code)
       trim(v.event_code),
       trim(v.event_type),
       CASE WHEN v.event_code ILIKE '%FEM%' THEN 'FEMENINO' ELSE 'GENERAL' END,
       o.org_key
FROM validas v
JOIN dw.dim_organizacion o ON o.codigo_org = upper(trim(v.sport_organization_code))
ON CONFLICT (codigo_evento) DO NOTHING;

INSERT INTO dw.dim_ubicacion (org_key, tribuna, sector)
SELECT DISTINCT o.org_key, upper(trim(v.grandstand)), upper(trim(v.sector))
FROM validas v
JOIN dw.dim_organizacion o ON o.codigo_org = upper(trim(v.sport_organization_code))
ON CONFLICT (org_key, tribuna, sector) DO NOTHING;

INSERT INTO dw.dim_tipo_entrada (codigo_tipo, es_cortesia, es_abono)
SELECT DISTINCT upper(trim(type)),
       upper(type) LIKE '%COURTESY%',
       upper(type) LIKE 'SUBSCRIPTION%'
FROM validas
ON CONFLICT (codigo_tipo) DO NOTHING;

INSERT INTO dw.dim_usuario (id_usuario_origen, es_anonimo)
SELECT DISTINCT dim_user::int, dim_user::int = 0
FROM validas
ON CONFLICT (id_usuario_origen) DO NOTHING;

INSERT INTO dw.dim_fecha
SELECT to_char(d, 'YYYYMMDD')::int, d,
       extract(year FROM d), extract(quarter FROM d), extract(month FROM d),
       (ARRAY['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto',
              'Septiembre','Octubre','Noviembre','Diciembre'])[extract(month FROM d)],
       extract(day FROM d), extract(isodow FROM d),
       (ARRAY['Lunes','Martes','Miercoles','Jueves','Viernes','Sabado','Domingo'])[extract(isodow FROM d)],
       extract(isodow FROM d) IN (6, 7)
FROM generate_series(
        (SELECT min(updated_at::timestamp)::date FROM validas),
        (SELECT max(updated_at::timestamp)::date FROM validas),
        interval '1 day') AS g(d)
ON CONFLICT (fecha_key) DO NOTHING;

-- 4) LOAD de la tabla de hechos (upsert: inserta nuevos, actualiza si el registro es mas reciente)
CREATE TEMP TABLE resultado_fact ON COMMIT DROP AS
WITH upsert AS (
    INSERT INTO dw.fact_escaneo AS f (
        ticket_id, referencia_compra, evento_key, ubicacion_key, tipo_key, usuario_key,
        fecha_key, hora_escaneo, fecha_hora_escaneo, precio, es_carga_csv, carga_id)
    SELECT v.ticket_id,
           nullif(nullif(trim(v.purchase_reference), ''), 'NaN'),   -- el CSV trae 'NaN' literal
           e.evento_key,
           u.ubicacion_key,
           t.tipo_key,
           us.usuario_key,
           to_char(v.updated_at::timestamp, 'YYYYMMDD')::int,
           extract(hour FROM v.updated_at::timestamp),
           v.updated_at::timestamp,
           v.mean_price::numeric(12,2),
           coalesce(v.purchase_reference = 'BARCODE_FROM_CSV', false),
           :carga_id
    FROM validas v
    JOIN dw.dim_organizacion o  ON o.codigo_org     = upper(trim(v.sport_organization_code))
    JOIN dw.dim_evento       e  ON e.codigo_evento  = trim(v.event_code)
    JOIN dw.dim_ubicacion    u  ON u.org_key = o.org_key
                               AND u.tribuna = upper(trim(v.grandstand))
                               AND u.sector  = upper(trim(v.sector))
    JOIN dw.dim_tipo_entrada t  ON t.codigo_tipo    = upper(trim(v.type))
    JOIN dw.dim_usuario      us ON us.id_usuario_origen = v.dim_user::int
    ON CONFLICT (ticket_id) DO UPDATE
       SET referencia_compra  = EXCLUDED.referencia_compra,
           evento_key         = EXCLUDED.evento_key,
           ubicacion_key      = EXCLUDED.ubicacion_key,
           tipo_key           = EXCLUDED.tipo_key,
           usuario_key        = EXCLUDED.usuario_key,
           fecha_key          = EXCLUDED.fecha_key,
           hora_escaneo       = EXCLUDED.hora_escaneo,
           fecha_hora_escaneo = EXCLUDED.fecha_hora_escaneo,
           precio             = EXCLUDED.precio,
           es_carga_csv       = EXCLUDED.es_carga_csv,
           carga_id           = EXCLUDED.carga_id,
           fecha_carga        = now()
     WHERE EXCLUDED.fecha_hora_escaneo > f.fecha_hora_escaneo   -- solo si el dato es mas nuevo
    RETURNING (xmax = 0) AS insertada
)
SELECT count(*) FILTER (WHERE insertada)     AS ins,
       count(*) FILTER (WHERE NOT insertada) AS upd
FROM upsert;

-- 5) Cerrar registro de carga
UPDATE etl.carga_log c
   SET fin               = clock_timestamp(),
       filas_leidas      = (SELECT count(*) FROM stg.scanned_tickets_raw),
       filas_validas     = (SELECT count(*) FROM validas),
       filas_rechazadas  = (SELECT count(*) FROM stg.rechazos r WHERE r.carga_id = c.carga_id),
       fact_insertadas   = (SELECT ins FROM resultado_fact),
       fact_actualizadas = (SELECT upd FROM resultado_fact),
       estado            = 'OK'
 WHERE c.carga_id = :carga_id;

COMMIT;

SELECT carga_id, filas_leidas, filas_validas, filas_rechazadas,
       fact_insertadas, fact_actualizadas, fin - inicio AS duracion, estado
FROM etl.carga_log WHERE carga_id = :carga_id;
