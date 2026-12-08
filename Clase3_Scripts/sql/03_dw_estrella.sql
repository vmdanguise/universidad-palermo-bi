-- =====================================================================
-- TicketUP - Clase 3 - Script 03: DATA WAREHOUSE (modelo estrella)
-- 1 tabla de hechos (fact_ticket) + 6 dimensiones. Se carga desde oltp.
-- Grano: 1 fila = 1 ticket vigente (no anulado).
-- =====================================================================
DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
SET search_path = dw;

-- ---------------- Dimensiones ----------------
CREATE TABLE dim_fecha (
    fecha_key   int         PRIMARY KEY,          -- AAAAMMDD
    fecha       date        NOT NULL UNIQUE,
    anio        smallint    NOT NULL,
    mes         smallint    NOT NULL,
    nombre_mes  varchar(12) NOT NULL,
    anio_mes    char(7)     NOT NULL,             -- 2024-08
    trimestre   smallint    NOT NULL,
    semestre    smallint    NOT NULL,             -- 1 = temporada I, 2 = temporada II
    dia_semana  smallint    NOT NULL              -- 1 = lunes ... 7 = domingo
);

CREATE TABLE dim_organizacion (
    org_key      serial      PRIMARY KEY,
    codigo_org   varchar(10) NOT NULL UNIQUE,
    nombre       varchar(80) NOT NULL,
    pais         varchar(60) NOT NULL,            -- desnormalizado desde PAIS
    moneda       char(3)     NOT NULL
);

CREATE TABLE dim_evento (
    evento_key   serial       PRIMARY KEY,
    codigo       varchar(40)  NOT NULL UNIQUE,
    nombre       varchar(120) NOT NULL,
    recinto      varchar(80)  NOT NULL,           -- desnormalizado desde RECINTO
    ciudad       varchar(60)  NOT NULL,
    fecha_hora   timestamp    NOT NULL,
    estado       varchar(12)  NOT NULL
);

CREATE TABLE dim_ubicacion (
    ubicacion_key serial      PRIMARY KEY,
    sector_id     int         NOT NULL UNIQUE,    -- clave del sistema origen
    recinto       varchar(80) NOT NULL,
    tribuna       varchar(60) NOT NULL,           -- RECINTO > TRIBUNA > SECTOR aplanados
    sector        varchar(60) NOT NULL,
    es_numerado   boolean     NOT NULL
);

CREATE TABLE dim_cliente (
    cliente_key     serial       PRIMARY KEY,
    dim_user        int          NOT NULL UNIQUE,
    nombre_completo varchar(130) NOT NULL,
    pais            varchar(60),
    es_anonimo      boolean      NOT NULL         -- dim_user = 0
);

CREATE TABLE dim_tipo_ticket (
    tipo_key     serial       PRIMARY KEY,
    tipo         varchar(30)  NOT NULL UNIQUE,
    descripcion  varchar(120) NOT NULL,
    es_cortesia  boolean      NOT NULL
);

-- ---------------- Hechos ----------------
CREATE TABLE fact_ticket (
    ticket_id         char(24)      PRIMARY KEY,  -- dimension degenerada (QR)
    fecha_evento_key  int           NOT NULL REFERENCES dim_fecha(fecha_key),
    fecha_compra_key  int           NOT NULL REFERENCES dim_fecha(fecha_key),
    evento_key        int           NOT NULL REFERENCES dim_evento(evento_key),
    org_key           int           NOT NULL REFERENCES dim_organizacion(org_key),
    ubicacion_key     int           NOT NULL REFERENCES dim_ubicacion(ubicacion_key),
    cliente_key       int           NOT NULL REFERENCES dim_cliente(cliente_key),
    tipo_key          int           NOT NULL REFERENCES dim_tipo_ticket(tipo_key),
    cantidad          smallint      NOT NULL DEFAULT 1,  -- 1 por ticket emitido
    vendido           smallint      NOT NULL,            -- 1 si no es cortesia
    asistio           smallint      NOT NULL,            -- 1 si tuvo escaneo OK
    monto_local       numeric(12,2) NOT NULL,            -- precio pagado en la moneda del club
    monto_usd         numeric(12,2) NOT NULL             -- convertido con TIPO_CAMBIO del mes de compra
);

-- =====================================================================
-- Carga (ETL simple con INSERT ... SELECT desde el esquema oltp)
-- =====================================================================
INSERT INTO dim_fecha
SELECT to_char(d, 'YYYYMMDD')::int, d, EXTRACT(YEAR FROM d), EXTRACT(MONTH FROM d),
       (ARRAY['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto',
              'Septiembre','Octubre','Noviembre','Diciembre'])[EXTRACT(MONTH FROM d)],
       to_char(d, 'YYYY-MM'), EXTRACT(QUARTER FROM d),
       CASE WHEN EXTRACT(MONTH FROM d) <= 6 THEN 1 ELSE 2 END, EXTRACT(ISODOW FROM d)
FROM generate_series(DATE '2024-01-01', DATE '2025-12-31', INTERVAL '1 day') AS g(d);

INSERT INTO dim_organizacion (codigo_org, nombre, pais, moneda)
SELECT o.sport_organization_code, o.nombre, p.country_name, p.moneda
FROM oltp.organizacion o JOIN oltp.pais p ON p.country_code = o.country_code;

INSERT INTO dim_evento (codigo, nombre, recinto, ciudad, fecha_hora, estado)
SELECT e.event_code, e.nombre, r.nombre, r.ciudad, e.fecha_hora, e.estado
FROM oltp.evento e JOIN oltp.recinto r ON r.recinto_id = e.recinto_id;

INSERT INTO dim_ubicacion (sector_id, recinto, tribuna, sector, es_numerado)
SELECT s.sector_id, r.nombre, tr.grandstand, s.sector, s.es_numerado
FROM oltp.sector s
JOIN oltp.tribuna tr ON tr.tribuna_id = s.tribuna_id
JOIN oltp.recinto r  ON r.recinto_id  = tr.recinto_id;

INSERT INTO dim_cliente (dim_user, nombre_completo, pais, es_anonimo)
SELECT u.dim_user, u.nombre || ' ' || u.apellido, p.country_name, u.dim_user = 0
FROM oltp.usuario u LEFT JOIN oltp.pais p ON p.country_code = u.country_code;

INSERT INTO dim_tipo_ticket (tipo, descripcion, es_cortesia)
SELECT type, descripcion, es_cortesia FROM oltp.tipo_ticket;

INSERT INTO fact_ticket
SELECT t.ticket_id,
       to_char(e.fecha_hora,   'YYYYMMDD')::int,
       to_char(c.fecha_compra, 'YYYYMMDD')::int,
       de.evento_key, dorg.org_key, du.ubicacion_key, dc.cliente_key, dt.tipo_key,
       1,
       CASE WHEN tt.es_cortesia THEN 0 ELSE 1 END,
       CASE WHEN EXISTS (SELECT 1 FROM oltp.ticket_escaneado te
                         WHERE te.ticket_id = t.ticket_id AND te.resultado = 'OK') THEN 1 ELSE 0 END,
       t.mean_price,
       ROUND(t.mean_price / tc.unidades_por_usd, 2)
FROM oltp.ticket t
JOIN oltp.compra       c   ON c.purchase_reference = t.purchase_reference
JOIN oltp.tipo_ticket  tt  ON tt.type = t.type
JOIN oltp.evento       e   ON e.event_code = t.event_code
JOIN oltp.organizacion o   ON o.sport_organization_code = e.organizacion_code
JOIN oltp.pais         p   ON p.country_code = o.country_code
JOIN oltp.tipo_cambio  tc  ON tc.moneda = p.moneda
                          AND tc.anio   = EXTRACT(YEAR  FROM c.fecha_compra)
                          AND tc.mes    = EXTRACT(MONTH FROM c.fecha_compra)
JOIN dim_evento        de   ON de.codigo     = t.event_code
JOIN dim_organizacion  dorg ON dorg.codigo_org = o.sport_organization_code
JOIN dim_ubicacion     du   ON du.sector_id  = t.sector_id
JOIN dim_cliente       dc   ON dc.dim_user   = c.dim_user
JOIN dim_tipo_ticket   dt   ON dt.tipo       = t.type
WHERE t.estado <> 'anulado';
