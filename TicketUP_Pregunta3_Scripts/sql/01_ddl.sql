-- =====================================================================
-- TicketUP - Script 01: estructura (se ejecuta una sola vez)
-- =====================================================================
CREATE SCHEMA IF NOT EXISTS stg;   -- capa de aterrizaje (staging)
CREATE SCHEMA IF NOT EXISTS dw;    -- capa data warehouse (modelo estrella)
CREATE SCHEMA IF NOT EXISTS etl;   -- control y auditoria de cargas

-- ---------- Control de cargas ----------
CREATE TABLE IF NOT EXISTS etl.carga_log (
    carga_id             serial PRIMARY KEY,
    archivo              text        NOT NULL,
    inicio               timestamptz NOT NULL DEFAULT now(),
    fin                  timestamptz,
    filas_leidas         int,
    filas_validas        int,
    filas_rechazadas     int,
    fact_insertadas      int,
    fact_actualizadas    int,
    estado               varchar(20) NOT NULL DEFAULT 'EN_CURSO'
);

-- ---------- Staging: copia fiel del CSV, todo como texto ----------
CREATE TABLE IF NOT EXISTS stg.scanned_tickets_raw (
    ticket_id               text,
    purchase_reference      text,
    type                    text,
    grandstand              text,
    sector                  text,
    event_code              text,
    event_type              text,
    mean_price              text,
    country_name            text,
    country_code            text,
    sport_organization_code text,
    dim_user                text,
    updated_at              text
);

CREATE TABLE IF NOT EXISTS stg.rechazos (
    carga_id   int  NOT NULL REFERENCES etl.carga_log(carga_id),
    ticket_id  text,
    motivo     text NOT NULL,
    fila       jsonb NOT NULL,
    registrado timestamptz NOT NULL DEFAULT now()
);

-- ---------- Dimensiones ----------
CREATE TABLE IF NOT EXISTS dw.dim_pais (
    pais_key     smallserial PRIMARY KEY,
    codigo_pais  char(3)     NOT NULL UNIQUE,
    nombre_pais  varchar(60) NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.dim_organizacion (
    org_key     smallserial PRIMARY KEY,
    codigo_org  varchar(10) NOT NULL UNIQUE,
    pais_key    smallint    NOT NULL REFERENCES dw.dim_pais(pais_key)
);

CREATE TABLE IF NOT EXISTS dw.dim_evento (
    evento_key     serial PRIMARY KEY,
    codigo_evento  varchar(40) NOT NULL UNIQUE,
    tipo_evento    varchar(20) NOT NULL,
    rama           varchar(10) NOT NULL,          -- FEMENINO / GENERAL (derivado del codigo)
    org_key        smallint    NOT NULL REFERENCES dw.dim_organizacion(org_key)
);

CREATE TABLE IF NOT EXISTS dw.dim_ubicacion (
    ubicacion_key  serial PRIMARY KEY,
    org_key        smallint    NOT NULL REFERENCES dw.dim_organizacion(org_key),
    tribuna        varchar(60) NOT NULL,
    sector         varchar(60) NOT NULL,
    UNIQUE (org_key, tribuna, sector)
);

CREATE TABLE IF NOT EXISTS dw.dim_tipo_entrada (
    tipo_key     smallserial PRIMARY KEY,
    codigo_tipo  varchar(30) NOT NULL UNIQUE,
    es_cortesia  boolean     NOT NULL,
    es_abono     boolean     NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.dim_usuario (
    usuario_key        serial PRIMARY KEY,
    id_usuario_origen  int     NOT NULL UNIQUE,
    es_anonimo         boolean NOT NULL           -- dim_user = 0 -> sin usuario identificado
);

CREATE TABLE IF NOT EXISTS dw.dim_fecha (
    fecha_key      int         PRIMARY KEY,       -- formato AAAAMMDD
    fecha          date        NOT NULL UNIQUE,
    anio           smallint    NOT NULL,
    trimestre      smallint    NOT NULL,
    mes            smallint    NOT NULL,
    nombre_mes     varchar(12) NOT NULL,
    dia            smallint    NOT NULL,
    dia_semana     smallint    NOT NULL,          -- 1 = lunes ... 7 = domingo
    nombre_dia     varchar(10) NOT NULL,
    es_fin_semana  boolean     NOT NULL
);

-- ---------- Tabla de hechos: 1 fila = 1 ticket escaneado ----------
CREATE TABLE IF NOT EXISTS dw.fact_escaneo (
    ticket_id           char(24)      PRIMARY KEY,
    referencia_compra   varchar(36),                  -- dimension degenerada
    evento_key          int           NOT NULL REFERENCES dw.dim_evento(evento_key),
    ubicacion_key       int           NOT NULL REFERENCES dw.dim_ubicacion(ubicacion_key),
    tipo_key            smallint      NOT NULL REFERENCES dw.dim_tipo_entrada(tipo_key),
    usuario_key         int           NOT NULL REFERENCES dw.dim_usuario(usuario_key),
    fecha_key           int           NOT NULL REFERENCES dw.dim_fecha(fecha_key),
    hora_escaneo        smallint      NOT NULL,
    fecha_hora_escaneo  timestamp     NOT NULL,
    precio              numeric(12,2) NOT NULL CHECK (precio >= 0),
    es_carga_csv        boolean       NOT NULL,       -- purchase_reference = 'BARCODE_FROM_CSV'
    carga_id            int           NOT NULL REFERENCES etl.carga_log(carga_id),
    fecha_carga         timestamptz   NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_fact_evento    ON dw.fact_escaneo (evento_key);
CREATE INDEX IF NOT EXISTS ix_fact_ubicacion ON dw.fact_escaneo (ubicacion_key);
CREATE INDEX IF NOT EXISTS ix_fact_fecha     ON dw.fact_escaneo (fecha_key);
CREATE INDEX IF NOT EXISTS ix_fact_usuario   ON dw.fact_escaneo (usuario_key);
CREATE INDEX IF NOT EXISTS ix_fact_compra    ON dw.fact_escaneo (referencia_compra);
