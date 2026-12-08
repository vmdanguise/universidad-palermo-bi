-- =====================================================================
-- TicketUP - TP Final - Script 01: modelo OPERACIONAL (OLTP, ~3FN)
-- Motor: PostgreSQL 16 (gratuito)
-- Parte del modelo de la Clase 3 (Clase3_Scripts/sql/01_ddl_oltp.sql) y
-- agrega lo que pide el enunciado final:
--   * disciplina (futbol, basquet, tenis) para filtrar por tipo de evento
--   * asientos numerados reales -> disponibilidad y relocalizacion
--   * merchandising y tours de estadio (producto, compra_producto)
--   * objetivos mensuales de venta por club (objetivo_venta)
-- Lo nuevo respecto de la Clase 3 esta marcado con  -- [TP]
-- Regla general de integridad referencial: ON DELETE NO ACTION
-- (no se puede borrar un padre que tenga hijos).
-- =====================================================================
DROP SCHEMA IF EXISTS oltp CASCADE;
CREATE SCHEMA oltp;
SET search_path = oltp;

-- ---------- Geografia y monedas ----------
CREATE TABLE pais (
    country_code  char(3)      PRIMARY KEY,                 -- COL, MEX (CSV)
    country_name  varchar(60)  NOT NULL UNIQUE,             -- CSV
    descripcion   varchar(200),
    moneda        char(3)      NOT NULL                     -- ISO 4217: COP, MXN
);

CREATE TABLE tipo_cambio (
    moneda            char(3)       NOT NULL,
    anio              smallint      NOT NULL,
    mes               smallint      NOT NULL CHECK (mes BETWEEN 1 AND 12),
    unidades_por_usd  numeric(12,4) NOT NULL CHECK (unidades_por_usd > 0),
    PRIMARY KEY (moneda, anio, mes)
);

-- ---------- Entidades deportivas ----------
CREATE TABLE disciplina (                                    -- [TP]
    disciplina_code  varchar(10) PRIMARY KEY,                -- FUTBOL, BASQUET, TENIS
    nombre           varchar(30) NOT NULL UNIQUE,
    es_por_equipos   boolean     NOT NULL                    -- tenis = false (no hay rival club)
);

CREATE TABLE organizacion (
    sport_organization_code  varchar(10) PRIMARY KEY,        -- CSV: RCA, ATS, ...
    nombre                   varchar(80) NOT NULL,
    ciudad                   varchar(60) NOT NULL,
    country_code             char(3)     NOT NULL REFERENCES pais(country_code),
    disciplina_code          varchar(10) NOT NULL REFERENCES disciplina(disciplina_code),  -- [TP]
    es_cliente               boolean     NOT NULL            -- true: vende con TicketUP; false: solo rival
);

CREATE TABLE recinto (
    recinto_id         serial      PRIMARY KEY,
    nombre             varchar(80) NOT NULL,
    ciudad             varchar(60) NOT NULL,
    capacidad_total    int         NOT NULL CHECK (capacidad_total > 0),
    organizacion_code  varchar(10) NOT NULL REFERENCES organizacion(sport_organization_code),
    UNIQUE (organizacion_code, nombre)
);

CREATE TABLE tribuna (
    tribuna_id  serial      PRIMARY KEY,
    grandstand  varchar(60) NOT NULL,                        -- CSV
    recinto_id  int         NOT NULL REFERENCES recinto(recinto_id),
    UNIQUE (recinto_id, grandstand)
);

CREATE TABLE sector (
    sector_id    serial      PRIMARY KEY,
    sector       varchar(60) NOT NULL,                       -- CSV
    es_numerado  boolean     NOT NULL,
    tribuna_id   int         NOT NULL REFERENCES tribuna(tribuna_id),
    UNIQUE (tribuna_id, sector)
);

CREATE TABLE asiento (
    asiento_id  serial     PRIMARY KEY,
    fila        varchar(5) NOT NULL,
    numero      int        NOT NULL CHECK (numero > 0),
    sector_id   int        NOT NULL REFERENCES sector(sector_id),
    UNIQUE (sector_id, fila, numero)
);

-- ---------- Calendario deportivo ----------
CREATE TABLE temporada (
    temporada_id  smallserial PRIMARY KEY,
    codigo        varchar(10) NOT NULL UNIQUE,               -- 2024-II
    anio          smallint    NOT NULL,
    semestre      smallint    NOT NULL CHECK (semestre IN (1, 2)),
    fecha_desde   date        NOT NULL,
    fecha_hasta   date        NOT NULL,
    CHECK (fecha_hasta >= fecha_desde)
);

CREATE TABLE evento (
    event_code         varchar(40)  PRIMARY KEY,             -- CSV
    event_type         varchar(20)  NOT NULL DEFAULT 'EVENT',-- CSV
    disciplina_code    varchar(10)  NOT NULL REFERENCES disciplina(disciplina_code),  -- [TP]
    nombre             varchar(120) NOT NULL,
    fecha_hora         timestamp    NOT NULL,
    estado             varchar(12)  NOT NULL CHECK (estado IN ('programado', 'finalizado', 'suspendido')),
    rama               varchar(10)  NOT NULL CHECK (rama IN ('GENERAL', 'FEMENINO')),
    es_clasico         boolean      NOT NULL DEFAULT false,  -- [TP] clasico / final: alta demanda, precio con recargo
    temporada_id       smallint     NOT NULL REFERENCES temporada(temporada_id),
    recinto_id         int          NOT NULL REFERENCES recinto(recinto_id),
    organizacion_code  varchar(10)  NOT NULL REFERENCES organizacion(sport_organization_code),
    rival_code         varchar(10)  REFERENCES organizacion(sport_organization_code),  -- NULL en tenis
    CHECK (rival_code IS NULL OR rival_code <> organizacion_code)
);

-- Localidad habilitada para un evento: precio y cupo (stock inicial)
CREATE TABLE evento_sector (
    event_code  varchar(40)   NOT NULL REFERENCES evento(event_code),
    sector_id   int           NOT NULL REFERENCES sector(sector_id),
    precio      numeric(12,2) NOT NULL CHECK (precio >= 0),  -- moneda del pais del organizador
    capacidad   int           NOT NULL CHECK (capacidad > 0),
    PRIMARY KEY (event_code, sector_id)
);

-- ---------- Clientes y ventas ----------
CREATE TABLE usuario (
    dim_user          int          PRIMARY KEY,              -- CSV (0 = anonimo)
    nombre            varchar(60)  NOT NULL,
    apellido          varchar(60)  NOT NULL,
    documento         varchar(20)  UNIQUE,
    email             varchar(120) UNIQUE,
    fecha_nacimiento  date,
    country_code      char(3)      REFERENCES pais(country_code),
    fecha_alta        date         NOT NULL,
    es_anonimo        boolean      NOT NULL DEFAULT false,
    CHECK (es_anonimo OR (documento IS NOT NULL AND email IS NOT NULL))
);

CREATE TABLE compra (
    purchase_reference  uuid          PRIMARY KEY,           -- CSV
    dim_user            int           NOT NULL REFERENCES usuario(dim_user),
    fecha_compra        timestamp     NOT NULL,
    monto_total         numeric(12,2) NOT NULL CHECK (monto_total >= 0),  -- tickets + productos
    canal               varchar(12)   NOT NULL CHECK (canal IN ('web', 'app', 'boleteria', 'cortesia', 'carga_lote'))
);

CREATE TABLE pago (
    pago_id             serial        PRIMARY KEY,
    purchase_reference  uuid          NOT NULL REFERENCES compra(purchase_reference),
    monto               numeric(12,2) NOT NULL CHECK (monto > 0),
    medio               varchar(15)   NOT NULL CHECK (medio IN ('credito', 'debito', 'efectivo', 'transferencia')),
    estado              varchar(10)   NOT NULL CHECK (estado IN ('aprobado', 'rechazado', 'pendiente')),
    fecha_pago          timestamp     NOT NULL
);

CREATE TABLE tipo_ticket (
    type            varchar(30)  PRIMARY KEY,                -- CSV: TICKET, SUBSCRIPTION, ...
    descripcion     varchar(120) NOT NULL,
    es_cortesia     boolean      NOT NULL,
    es_abono        boolean      NOT NULL,
    genera_ingreso  boolean      NOT NULL                    -- true = cuenta como vendido
);

CREATE TABLE ticket (
    ticket_id           char(24)      PRIMARY KEY,           -- codigo QR (CSV)
    purchase_reference  uuid          NOT NULL REFERENCES compra(purchase_reference),
    type                varchar(30)   NOT NULL REFERENCES tipo_ticket(type),
    event_code          varchar(40)   NOT NULL,
    sector_id           int           NOT NULL,
    asiento_id          int           REFERENCES asiento(asiento_id),   -- NULL si no es numerado
    mean_price          numeric(12,2) NOT NULL CHECK (mean_price >= 0), -- precio pagado (CSV)
    estado              varchar(10)   NOT NULL CHECK (estado IN ('activo', 'anulado', 'usado')),
    updated_at          timestamp     NOT NULL,              -- CSV
    FOREIGN KEY (event_code, sector_id) REFERENCES evento_sector(event_code, sector_id)
);

-- Un asiento solo puede tener un ticket vigente por evento
CREATE UNIQUE INDEX ux_asiento_evento
    ON ticket (event_code, asiento_id)
    WHERE asiento_id IS NOT NULL AND estado IN ('activo', 'usado');

CREATE TABLE ticket_escaneado (
    escaneo_id          bigserial   PRIMARY KEY,
    ticket_id           char(24)    NOT NULL REFERENCES ticket(ticket_id),
    fila                varchar(5),
    numero_asiento      int,
    fecha_hora_escaneo  timestamp   NOT NULL,
    puerta              varchar(10) NOT NULL,
    resultado           varchar(10) NOT NULL CHECK (resultado IN ('OK', 'rechazado', 'duplicado'))
);

-- Un ticket tiene como maximo un ingreso valido: asistencia = escaneos OK
CREATE UNIQUE INDEX ux_escaneo_ok ON ticket_escaneado (ticket_id) WHERE resultado = 'OK';

CREATE TABLE relocalizacion (
    reloc_id          serial       PRIMARY KEY,
    ticket_id         char(24)     NOT NULL REFERENCES ticket(ticket_id),
    asiento_anterior  int          REFERENCES asiento(asiento_id),
    asiento_nuevo     int          NOT NULL REFERENCES asiento(asiento_id),
    fecha             timestamp    NOT NULL,
    motivo            varchar(200),
    CHECK (asiento_anterior IS DISTINCT FROM asiento_nuevo)
);

-- ---------- Merchandising y tours ----------                [TP]
CREATE TABLE producto (
    producto_id        serial        PRIMARY KEY,
    organizacion_code  varchar(10)   NOT NULL REFERENCES organizacion(sport_organization_code),
    tipo               varchar(15)   NOT NULL CHECK (tipo IN ('MERCHANDISING', 'TOUR')),
    nombre             varchar(80)   NOT NULL,
    precio_lista       numeric(12,2) NOT NULL CHECK (precio_lista >= 0),  -- moneda del club
    activo             boolean       NOT NULL DEFAULT true,
    UNIQUE (organizacion_code, nombre)
);

CREATE TABLE compra_producto (
    purchase_reference  uuid          NOT NULL REFERENCES compra(purchase_reference),
    producto_id         int           NOT NULL REFERENCES producto(producto_id),
    cantidad            smallint      NOT NULL CHECK (cantidad > 0),
    precio_unitario     numeric(12,2) NOT NULL CHECK (precio_unitario >= 0),
    PRIMARY KEY (purchase_reference, producto_id)
);

-- ---------- Objetivos comerciales (carga manual de analistas) ----------  [TP]
CREATE TABLE objetivo_venta (
    organizacion_code  varchar(10)   NOT NULL REFERENCES organizacion(sport_organization_code),
    anio               smallint      NOT NULL,
    mes                smallint      NOT NULL CHECK (mes BETWEEN 1 AND 12),
    tickets_objetivo   int           NOT NULL CHECK (tickets_objetivo >= 0),
    monto_objetivo     numeric(14,2) NOT NULL CHECK (monto_objetivo >= 0),  -- moneda del club
    pct_cumplimiento_estimado numeric(5,1) CHECK (pct_cumplimiento_estimado >= 0),  -- estimacion del analista
    registrado_por     varchar(30)   NOT NULL,
    fecha_registro     timestamp     NOT NULL,
    observaciones      varchar(200),
    PRIMARY KEY (organizacion_code, anio, mes)
);

-- ---------- Indices sobre FK y columnas de filtro ----------
CREATE INDEX ix_evento_org       ON evento (organizacion_code);
CREATE INDEX ix_evento_fecha     ON evento (fecha_hora);
CREATE INDEX ix_compra_usuario   ON compra (dim_user);
CREATE INDEX ix_compra_fecha     ON compra (fecha_compra);
CREATE INDEX ix_pago_compra      ON pago (purchase_reference);
CREATE INDEX ix_ticket_compra    ON ticket (purchase_reference);
CREATE INDEX ix_ticket_evento    ON ticket (event_code, sector_id);
CREATE INDEX ix_ticket_tipo      ON ticket (type);
CREATE INDEX ix_escaneo_ticket   ON ticket_escaneado (ticket_id);
CREATE INDEX ix_reloc_ticket     ON relocalizacion (ticket_id);
CREATE INDEX ix_cprod_producto   ON compra_producto (producto_id);
