-- =====================================================================
-- TicketUP - Clase 3 - Script 01: modelo TRANSACCIONAL (OLTP, ~3FN)
-- Motor: PostgreSQL 16
-- Extiende el modelo transaccional de la Actividad grupal integral
-- (TicketUP_Pregunta3_Ingesta_de_Datos.md, seccion 3) para responder:
--   P1 eventos con mas tickets vendidos en 2024
--   P2 entidad deportiva que convoco mas fans en el anio
--   P3 mes con mas eventos y asistencia media mensual / anual
--   P4 top 10 de fans por equipo y a nivel ticketera (tickets y monto)
-- Se mantienen los nombres de tablas y columnas de la clase anterior.
-- Lo NUEVO de esta clase esta marcado con  -- [NUEVO]
-- =====================================================================
DROP SCHEMA IF EXISTS oltp CASCADE;
CREATE SCHEMA oltp;          -- base operativa (la que usa la boleteria)
SET search_path = oltp;

-- ---------- Geografia y monedas ----------
CREATE TABLE pais (
    country_code  char(3)      PRIMARY KEY,                -- COL, MEX
    country_name  varchar(60)  NOT NULL UNIQUE,
    descripcion   varchar(200),
    moneda        char(3)      NOT NULL                    -- ISO 4217: COP, MXN
);

-- [NUEVO] Cotizacion mensual: los precios estan en moneda local y la
-- P4 compara fans de Colombia y Mexico, por eso se llevan a USD.
CREATE TABLE tipo_cambio (
    moneda            char(3)       NOT NULL,
    anio              smallint      NOT NULL,
    mes               smallint      NOT NULL CHECK (mes BETWEEN 1 AND 12),
    unidades_por_usd  numeric(12,4) NOT NULL CHECK (unidades_por_usd > 0),
    PRIMARY KEY (moneda, anio, mes)
);

-- ---------- Entidades deportivas ----------
CREATE TABLE organizacion (
    sport_organization_code  varchar(10) PRIMARY KEY,      -- ALZ, ATS, RCA...
    nombre                   varchar(80) NOT NULL,
    ciudad                   varchar(60) NOT NULL,          -- [NUEVO]
    country_code             char(3)     NOT NULL REFERENCES pais(country_code),
    es_cliente               boolean     NOT NULL           -- [NUEVO] true: vende con TicketUP; false: solo es rival
);

CREATE TABLE recinto (
    recinto_id          serial      PRIMARY KEY,
    nombre              varchar(80) NOT NULL,
    ciudad              varchar(60) NOT NULL,
    capacidad_total     int         NOT NULL CHECK (capacidad_total > 0),
    organizacion_code   varchar(10) NOT NULL REFERENCES organizacion(sport_organization_code),
    UNIQUE (organizacion_code, nombre)
);

CREATE TABLE tribuna (
    tribuna_id   serial      PRIMARY KEY,
    grandstand   varchar(60) NOT NULL,                      -- grandstand del CSV
    recinto_id   int         NOT NULL REFERENCES recinto(recinto_id),
    UNIQUE (recinto_id, grandstand)
);

CREATE TABLE sector (
    sector_id    serial      PRIMARY KEY,
    sector       varchar(60) NOT NULL,                      -- sector del CSV
    es_numerado  boolean     NOT NULL,
    tribuna_id   int         NOT NULL REFERENCES tribuna(tribuna_id),
    UNIQUE (tribuna_id, sector)
);

CREATE TABLE asiento (
    asiento_id   serial      PRIMARY KEY,
    fila         varchar(5)  NOT NULL,
    numero       int         NOT NULL,
    sector_id    int         NOT NULL REFERENCES sector(sector_id),
    UNIQUE (sector_id, fila, numero)
);

-- ---------- Calendario deportivo ----------
-- [NUEVO] Temporada: TicketUP planifica por temporada (2024-I, 2024-II, 2025-I)
CREATE TABLE temporada (
    temporada_id  smallserial PRIMARY KEY,
    codigo        varchar(10) NOT NULL UNIQUE,              -- 2024-II
    anio          smallint    NOT NULL,
    semestre      smallint    NOT NULL CHECK (semestre IN (1, 2)),
    fecha_desde   date        NOT NULL,
    fecha_hasta   date        NOT NULL,
    CHECK (fecha_hasta >= fecha_desde)
);

CREATE TABLE evento (
    event_code         varchar(40)  PRIMARY KEY,            -- event_code del CSV
    event_type         varchar(20)  NOT NULL DEFAULT 'EVENT',
    nombre             varchar(120) NOT NULL,
    fecha_hora         timestamp    NOT NULL,               -- fecha del partido (el CSV no la trae)
    estado             varchar(12)  NOT NULL CHECK (estado IN ('programado', 'finalizado', 'suspendido')),
    rama               varchar(10)  NOT NULL CHECK (rama IN ('GENERAL', 'FEMENINO')),   -- [NUEVO]
    temporada_id       smallint     NOT NULL REFERENCES temporada(temporada_id),        -- [NUEVO]
    recinto_id         int          NOT NULL REFERENCES recinto(recinto_id),
    organizacion_code  varchar(10)  NOT NULL REFERENCES organizacion(sport_organization_code),  -- organizador (local)
    rival_code         varchar(10)  REFERENCES organizacion(sport_organization_code),           -- [NUEVO] visitante
    CHECK (rival_code IS NULL OR rival_code <> organizacion_code)
);

-- Localidad habilitada para un evento: precio y cupo.
-- Es la "tarifa por localidad": el mismo sector cambia de precio segun el evento (*).
CREATE TABLE evento_sector (
    event_code  varchar(40)   NOT NULL REFERENCES evento(event_code),
    sector_id   int           NOT NULL REFERENCES sector(sector_id),
    precio      numeric(12,2) NOT NULL CHECK (precio >= 0),  -- moneda del pais del organizador
    capacidad   int           NOT NULL CHECK (capacidad > 0),
    PRIMARY KEY (event_code, sector_id)
);

-- ---------- Clientes y ventas ----------
CREATE TABLE usuario (
    dim_user          int          PRIMARY KEY,             -- dim_user del CSV (0 = anonimo)
    nombre            varchar(60)  NOT NULL,
    apellido          varchar(60)  NOT NULL,
    documento         varchar(20)  UNIQUE,
    email             varchar(120) UNIQUE,
    fecha_nacimiento  date,
    country_code      char(3)      REFERENCES pais(country_code),
    fecha_alta        date         NOT NULL,                -- [NUEVO]
    es_anonimo        boolean      NOT NULL DEFAULT false,  -- [NUEVO] fila 0 = ventas sin usuario
    CHECK (es_anonimo OR (documento IS NOT NULL AND email IS NOT NULL))
);

CREATE TABLE compra (
    purchase_reference  uuid          PRIMARY KEY,          -- purchase_reference del CSV
    dim_user            int           NOT NULL REFERENCES usuario(dim_user),
    fecha_compra        timestamp     NOT NULL,
    monto_total         numeric(12,2) NOT NULL CHECK (monto_total >= 0),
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
    type            varchar(30)  PRIMARY KEY,               -- TICKET, SUBSCRIPTION, ...
    descripcion     varchar(120) NOT NULL,
    es_cortesia     boolean      NOT NULL,
    es_abono        boolean      NOT NULL,                  -- [NUEVO]
    genera_ingreso  boolean      NOT NULL                   -- [NUEVO] true = cuenta como "vendido"
);

CREATE TABLE ticket (
    ticket_id           char(24)      PRIMARY KEY,          -- codigo QR
    purchase_reference  uuid          NOT NULL REFERENCES compra(purchase_reference),
    type                varchar(30)   NOT NULL REFERENCES tipo_ticket(type),
    event_code          varchar(40)   NOT NULL,
    sector_id           int           NOT NULL,
    asiento_id          int           REFERENCES asiento(asiento_id),   -- NULL si no es numerado
    mean_price          numeric(12,2) NOT NULL CHECK (mean_price >= 0), -- precio pagado
    estado              varchar(10)   NOT NULL CHECK (estado IN ('activo', 'anulado', 'usado')),
    updated_at          timestamp     NOT NULL,
    -- [NUEVO] el sector tiene que estar habilitado para ese evento
    FOREIGN KEY (event_code, sector_id) REFERENCES evento_sector(event_code, sector_id)
);

-- Un asiento solo puede tener un ticket vigente por evento (clase anterior)
CREATE UNIQUE INDEX ux_asiento_evento
    ON ticket (event_code, asiento_id)
    WHERE asiento_id IS NOT NULL AND estado IN ('activo', 'usado');

CREATE TABLE ticket_escaneado (
    escaneo_id          bigserial   PRIMARY KEY,
    ticket_id           char(24)    NOT NULL REFERENCES ticket(ticket_id),
    fila                varchar(5),
    numero_asiento      int,
    fecha_hora_escaneo  timestamp   NOT NULL,               -- updated_at del CSV
    puerta              varchar(10) NOT NULL,
    resultado           varchar(10) NOT NULL CHECK (resultado IN ('OK', 'rechazado', 'duplicado'))
);

-- [NUEVO] Un ticket tiene como maximo un ingreso valido: asistencia = escaneos OK
CREATE UNIQUE INDEX ux_escaneo_ok ON ticket_escaneado (ticket_id) WHERE resultado = 'OK';

CREATE TABLE relocalizacion (
    reloc_id          serial       PRIMARY KEY,
    ticket_id         char(24)     NOT NULL REFERENCES ticket(ticket_id),
    asiento_anterior  int          REFERENCES asiento(asiento_id),
    asiento_nuevo     int          NOT NULL REFERENCES asiento(asiento_id),
    fecha             timestamp    NOT NULL,
    motivo            varchar(200)
);

-- ---------- Indices sobre las FK que usan las consultas de la clase ----------
CREATE INDEX ix_evento_org      ON evento (organizacion_code);
CREATE INDEX ix_evento_fecha    ON evento (fecha_hora);
CREATE INDEX ix_compra_usuario  ON compra (dim_user);
CREATE INDEX ix_ticket_compra   ON ticket (purchase_reference);
CREATE INDEX ix_ticket_evento   ON ticket (event_code);
CREATE INDEX ix_ticket_tipo     ON ticket (type);
CREATE INDEX ix_escaneo_ticket  ON ticket_escaneado (ticket_id);
