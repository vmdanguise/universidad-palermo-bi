-- =====================================================================
-- TicketUP - Clase 3 - Script 02: DATA WAREHOUSE (modelo estrella)
-- Motor: PostgreSQL 16
-- Requisito: haber corrido TicketUP_Pregunta3_Scripts/sql/01_ddl.sql
--            (crea los esquemas stg, dw, etl, las dimensiones y dw.fact_escaneo).
-- Este script NO borra nada de la clase anterior: agrega columnas a las
-- dimensiones existentes y crea dos tablas de hechos nuevas que comparten
-- esas mismas dimensiones (dimensiones conformadas):
--   dw.fact_venta  : 1 fila = 1 ticket emitido (venta + asistencia)
--   dw.fact_evento : 1 fila = 1 evento (hecho agregado / snapshot)
-- Las columnas nuevas quedan NULL-ables porque dw ya puede tener filas
-- cargadas desde el CSV; el ETL (script 04) las completa.
-- =====================================================================
SET search_path = dw;

-- ---------- Dimensiones de la clase anterior, extendidas ----------
ALTER TABLE dw.dim_organizacion
    ADD COLUMN IF NOT EXISTS nombre       varchar(80),
    ADD COLUMN IF NOT EXISTS ciudad       varchar(60),
    ADD COLUMN IF NOT EXISTS nombre_pais  varchar(60),   -- desnormalizado: evita el join con dim_pais
    ADD COLUMN IF NOT EXISTS moneda       char(3),
    ADD COLUMN IF NOT EXISTS es_cliente   boolean;

ALTER TABLE dw.dim_evento
    ADD COLUMN IF NOT EXISTS nombre             varchar(120),
    ADD COLUMN IF NOT EXISTS fecha_hora_evento  timestamp,
    ADD COLUMN IF NOT EXISTS temporada          varchar(10),   -- 2024-I, 2024-II
    ADD COLUMN IF NOT EXISTS rival              varchar(80),   -- nombre del visitante
    ADD COLUMN IF NOT EXISTS recinto            varchar(80),
    ADD COLUMN IF NOT EXISTS estado             varchar(12);

ALTER TABLE dw.dim_usuario
    ADD COLUMN IF NOT EXISTS nombre_completo  varchar(130),
    ADD COLUMN IF NOT EXISTS rango_etario     varchar(10),     -- 18-25, 26-35, 36-50, 51+
    ADD COLUMN IF NOT EXISTS pais             varchar(60);

ALTER TABLE dw.dim_tipo_entrada
    ADD COLUMN IF NOT EXISTS genera_ingreso   boolean;         -- true = cuenta como "vendido"

ALTER TABLE dw.dim_ubicacion
    ADD COLUMN IF NOT EXISTS recinto          varchar(80);

-- dim_fecha, dim_pais: se usan tal como quedaron en la clase anterior.

-- ---------- Hecho nuevo 1: venta (grano = 1 ticket emitido) ----------
CREATE TABLE IF NOT EXISTS dw.fact_venta (
    ticket_id          char(24)      PRIMARY KEY,                -- dimension degenerada (QR)
    referencia_compra  varchar(36)   NOT NULL,                   -- dimension degenerada
    evento_key         int           NOT NULL REFERENCES dw.dim_evento(evento_key),
    org_key            smallint      NOT NULL REFERENCES dw.dim_organizacion(org_key),
    ubicacion_key      int           NOT NULL REFERENCES dw.dim_ubicacion(ubicacion_key),
    tipo_key           smallint      NOT NULL REFERENCES dw.dim_tipo_entrada(tipo_key),
    usuario_key        int           NOT NULL REFERENCES dw.dim_usuario(usuario_key),
    fecha_evento_key   int           NOT NULL REFERENCES dw.dim_fecha(fecha_key),  -- rol 1 de dim_fecha
    fecha_compra_key   int           NOT NULL REFERENCES dw.dim_fecha(fecha_key),  -- rol 2 de dim_fecha
    cantidad           smallint      NOT NULL DEFAULT 1,         -- aditiva: tickets emitidos
    cantidad_vendida   smallint      NOT NULL CHECK (cantidad_vendida IN (0, 1)),  -- 1 si genera ingreso
    monto_local        numeric(12,2) NOT NULL CHECK (monto_local >= 0),  -- aditiva dentro de una moneda
    monto_usd          numeric(12,2) NOT NULL CHECK (monto_usd  >= 0),  -- aditiva en todo el DW
    asistio            smallint      NOT NULL CHECK (asistio IN (0, 1)),  -- 1 si tuvo ingreso OK
    carga_id           int           NOT NULL REFERENCES etl.carga_log(carga_id),
    fecha_carga        timestamptz   NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_fv_evento       ON dw.fact_venta (evento_key);
CREATE INDEX IF NOT EXISTS ix_fv_org          ON dw.fact_venta (org_key);
CREATE INDEX IF NOT EXISTS ix_fv_usuario      ON dw.fact_venta (usuario_key);
CREATE INDEX IF NOT EXISTS ix_fv_fecha_evento ON dw.fact_venta (fecha_evento_key);
CREATE INDEX IF NOT EXISTS ix_fv_tipo         ON dw.fact_venta (tipo_key);

-- ---------- Hecho nuevo 2: evento (grano = 1 evento) ----------
CREATE TABLE IF NOT EXISTS dw.fact_evento (
    evento_key         int           PRIMARY KEY REFERENCES dw.dim_evento(evento_key),
    org_key            smallint      NOT NULL REFERENCES dw.dim_organizacion(org_key),
    fecha_evento_key   int           NOT NULL REFERENCES dw.dim_fecha(fecha_key),
    realizado          smallint      NOT NULL CHECK (realizado IN (0, 1)),  -- aditiva: cuenta eventos
    capacidad          int           NOT NULL,          -- aditiva
    tickets_emitidos   int           NOT NULL,          -- aditiva
    tickets_vendidos   int           NOT NULL,          -- aditiva
    cortesias          int           NOT NULL,          -- aditiva
    asistentes         int           NOT NULL,          -- aditiva (personas que ingresaron)
    fans_distintos     int           NOT NULL,          -- NO aditiva entre eventos
    recaudacion_local  numeric(14,2) NOT NULL,
    recaudacion_usd    numeric(14,2) NOT NULL,
    carga_id           int           NOT NULL REFERENCES etl.carga_log(carga_id)
);

CREATE INDEX IF NOT EXISTS ix_fe_fecha ON dw.fact_evento (fecha_evento_key);
CREATE INDEX IF NOT EXISTS ix_fe_org   ON dw.fact_evento (org_key);
