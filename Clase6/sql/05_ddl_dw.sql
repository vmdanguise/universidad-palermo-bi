-- =====================================================================
-- TicketUP - TP Final - Script 05: modelo ANALITICO (DW, constelacion)
-- 4 tablas de hechos que comparten dimensiones conformadas:
--   fact_ticket          grano: 1 ticket vigente (venta + asistencia)
--   fact_evento          grano: 1 evento (snapshot agregado: capacidad, ocupacion)
--   fact_venta_producto  grano: 1 producto dentro de una compra (merch / tours)
--   fact_objetivo_venta  grano: 1 club x 1 mes (meta comercial, carga manual)
-- Dimensiones planas (estrella): no hay copo de nieve.
-- =====================================================================
DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
SET search_path = dw;

-- ---------------- Dimensiones ----------------
CREATE TABLE dim_fecha (
    fecha_key      int         PRIMARY KEY,               -- AAAAMMDD
    fecha          date        NOT NULL UNIQUE,
    anio           smallint    NOT NULL,
    semestre       smallint    NOT NULL CHECK (semestre IN (1, 2)),
    trimestre      smallint    NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    mes            smallint    NOT NULL CHECK (mes BETWEEN 1 AND 12),
    nombre_mes     varchar(12) NOT NULL,
    anio_mes       char(7)     NOT NULL,                  -- 2024-08 (atributo conformado con dim_mes)
    mes_key        int         NOT NULL,                  -- AAAAMM (para cruzar con hechos mensuales)
    dia            smallint    NOT NULL,
    dia_semana     smallint    NOT NULL,                  -- 1 = lunes ... 7 = domingo
    nombre_dia     varchar(10) NOT NULL,
    es_fin_semana  boolean     NOT NULL
);

CREATE TABLE dim_mes (                                     -- dimension reducida de dim_fecha
    mes_key     int         PRIMARY KEY,                   -- AAAAMM
    anio        smallint    NOT NULL,
    semestre    smallint    NOT NULL,
    trimestre   smallint    NOT NULL,
    mes         smallint    NOT NULL,
    nombre_mes  varchar(12) NOT NULL,
    anio_mes    char(7)     NOT NULL UNIQUE
);

CREATE TABLE dim_organizacion (
    org_key      serial      PRIMARY KEY,
    codigo_org   varchar(10) NOT NULL UNIQUE,              -- clave natural (sport_organization_code)
    nombre       varchar(80) NOT NULL,
    ciudad       varchar(60) NOT NULL,
    pais         varchar(60) NOT NULL,                     -- desnormalizado desde PAIS
    moneda       char(3)     NOT NULL,
    disciplina   varchar(30) NOT NULL,                     -- desnormalizado desde DISCIPLINA
    es_cliente   boolean     NOT NULL
);

CREATE TABLE dim_evento (
    evento_key   serial       PRIMARY KEY,
    codigo       varchar(40)  NOT NULL UNIQUE,             -- event_code
    nombre       varchar(120) NOT NULL,
    disciplina   varchar(30)  NOT NULL,                    -- tipo de evento: Futbol / Basquet / Tenis
    rama         varchar(10)  NOT NULL,
    temporada    varchar(10)  NOT NULL,
    organizador  varchar(80)  NOT NULL,
    rival        varchar(80)  NOT NULL,                    -- 'No aplica' en tenis
    es_clasico   boolean      NOT NULL,                    -- precio con recargo de clasico / final
    recinto      varchar(80)  NOT NULL,
    ciudad       varchar(60)  NOT NULL,
    fecha_hora   timestamp    NOT NULL,
    estado       varchar(12)  NOT NULL
);

CREATE TABLE dim_ubicacion (
    ubicacion_key serial      PRIMARY KEY,
    sector_id     int         NOT NULL UNIQUE,             -- clave natural
    recinto       varchar(80) NOT NULL,
    tribuna       varchar(60) NOT NULL,
    sector        varchar(60) NOT NULL,
    categoria     varchar(10) NOT NULL CHECK (categoria IN ('POPULAR', 'PLATEA', 'PALCO')),
    es_numerado   boolean     NOT NULL
);

CREATE TABLE dim_cliente (
    cliente_key     serial       PRIMARY KEY,
    dim_user        int          NOT NULL UNIQUE,          -- clave natural
    nombre_completo varchar(130) NOT NULL,
    pais            varchar(60)  NOT NULL,
    rango_etario    varchar(10)  NOT NULL,
    anio_alta       smallint     NOT NULL,
    es_anonimo      boolean      NOT NULL
);

CREATE TABLE dim_tipo_ticket (
    tipo_key        serial       PRIMARY KEY,
    tipo            varchar(30)  NOT NULL UNIQUE,
    descripcion     varchar(120) NOT NULL,
    es_cortesia     boolean      NOT NULL,
    es_abono        boolean      NOT NULL,
    genera_ingreso  boolean      NOT NULL
);

CREATE TABLE dim_canal (
    canal_key   smallserial PRIMARY KEY,
    canal       varchar(12) NOT NULL UNIQUE,
    grupo       varchar(12) NOT NULL                       -- DIGITAL / PRESENCIAL / SIN_CARGO
);

CREATE TABLE dim_producto (
    producto_key  serial      PRIMARY KEY,
    producto_id   int         NOT NULL UNIQUE,
    nombre        varchar(80) NOT NULL,
    tipo          varchar(15) NOT NULL                     -- MERCHANDISING / TOUR
);

-- ---------------- Hechos ----------------
CREATE TABLE fact_ticket (
    ticket_id          char(24)      PRIMARY KEY,          -- dimension degenerada (QR)
    purchase_reference uuid          NOT NULL,             -- dimension degenerada
    fecha_evento_key   int           NOT NULL REFERENCES dim_fecha(fecha_key),   -- rol 1
    fecha_compra_key   int           NOT NULL REFERENCES dim_fecha(fecha_key),   -- rol 2
    evento_key         int           NOT NULL REFERENCES dim_evento(evento_key),
    org_key            int           NOT NULL REFERENCES dim_organizacion(org_key),
    ubicacion_key      int           NOT NULL REFERENCES dim_ubicacion(ubicacion_key),
    cliente_key        int           NOT NULL REFERENCES dim_cliente(cliente_key),
    tipo_key           int           NOT NULL REFERENCES dim_tipo_ticket(tipo_key),
    canal_key          smallint      NOT NULL REFERENCES dim_canal(canal_key),
    cantidad           smallint      NOT NULL DEFAULT 1,                          -- tickets emitidos
    vendido            smallint      NOT NULL CHECK (vendido IN (0, 1)),          -- genera ingreso
    cortesia           smallint      NOT NULL CHECK (cortesia IN (0, 1)),
    asistio            smallint      NOT NULL CHECK (asistio IN (0, 1)),          -- escaneo OK
    monto_local        numeric(12,2) NOT NULL CHECK (monto_local >= 0),
    monto_usd          numeric(12,2) NOT NULL CHECK (monto_usd >= 0)
);
CREATE INDEX ix_ft_fecha_evento ON fact_ticket (fecha_evento_key);
CREATE INDEX ix_ft_fecha_compra ON fact_ticket (fecha_compra_key);
CREATE INDEX ix_ft_evento       ON fact_ticket (evento_key);
CREATE INDEX ix_ft_org          ON fact_ticket (org_key);
CREATE INDEX ix_ft_cliente      ON fact_ticket (cliente_key);

CREATE TABLE fact_evento (
    evento_key         int           PRIMARY KEY REFERENCES dim_evento(evento_key),
    org_key            int           NOT NULL REFERENCES dim_organizacion(org_key),
    fecha_evento_key   int           NOT NULL REFERENCES dim_fecha(fecha_key),
    realizado          smallint      NOT NULL CHECK (realizado IN (0, 1)),       -- 1 = finalizado
    capacidad          int           NOT NULL,
    tickets_emitidos   int           NOT NULL,
    tickets_vendidos   int           NOT NULL,
    cortesias          int           NOT NULL,
    asistentes         int           NOT NULL,
    fans_distintos     int           NOT NULL,                                     -- NO aditiva
    recaudacion_local  numeric(14,2) NOT NULL,
    recaudacion_usd    numeric(14,2) NOT NULL
);
CREATE INDEX ix_fe_fecha ON fact_evento (fecha_evento_key);

CREATE TABLE fact_venta_producto (
    purchase_reference uuid          NOT NULL,             -- dimension degenerada
    producto_key       int           NOT NULL REFERENCES dim_producto(producto_key),
    fecha_compra_key   int           NOT NULL REFERENCES dim_fecha(fecha_key),
    org_key            int           NOT NULL REFERENCES dim_organizacion(org_key),
    cliente_key        int           NOT NULL REFERENCES dim_cliente(cliente_key),
    canal_key          smallint      NOT NULL REFERENCES dim_canal(canal_key),
    cantidad           smallint      NOT NULL CHECK (cantidad > 0),
    monto_local        numeric(12,2) NOT NULL CHECK (monto_local >= 0),
    monto_usd          numeric(12,2) NOT NULL CHECK (monto_usd >= 0),
    PRIMARY KEY (purchase_reference, producto_key)
);

CREATE TABLE fact_objetivo_venta (
    org_key                    int           NOT NULL REFERENCES dim_organizacion(org_key),
    mes_key                    int           NOT NULL REFERENCES dim_mes(mes_key),
    tickets_objetivo           int           NOT NULL CHECK (tickets_objetivo >= 0),
    monto_objetivo_local       numeric(14,2) NOT NULL CHECK (monto_objetivo_local >= 0),
    monto_objetivo_usd         numeric(14,2) NOT NULL CHECK (monto_objetivo_usd >= 0),
    pct_cumplimiento_estimado  numeric(5,1),               -- estimacion del analista (no aditiva)
    PRIMARY KEY (org_key, mes_key)
);
