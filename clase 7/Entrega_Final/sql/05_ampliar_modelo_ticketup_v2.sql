-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Etapa 2 | Script 05
-- Original no disponible. Reconstruido desde el diccionario V4 (tipos, nulos, PK/FK,
-- defaults, restricciones) y las reglas R10–R16. Nombres de triggers según script 06.
-- Agrega 7 tablas operativas: aforo, asientos, asignaciones, pagos, QR, accesos y
-- relocalizaciones. No modifica los 100.000 tickets originales.
BEGIN;

-- R10: bloqueadas + reservadas + confirmadas <= capacidad (sectores no numerados).
CREATE TABLE IF NOT EXISTS ticketup.aforo_sector (
    ubicacion_evento_id BIGINT PRIMARY KEY
                        REFERENCES ticketup.ubicacion_evento(ubicacion_evento_id),
    capacidad_total     INTEGER NOT NULL CHECK (capacidad_total >= 0),
    cupos_bloqueados    INTEGER NOT NULL DEFAULT 0 CHECK (cupos_bloqueados >= 0),
    cupos_reservados    INTEGER NOT NULL DEFAULT 0 CHECK (cupos_reservados >= 0),
    cupos_confirmados   INTEGER NOT NULL DEFAULT 0 CHECK (cupos_confirmados >= 0),
    origen_dato         TEXT NOT NULL DEFAULT 'SIMULADO'
                        CHECK (origen_dato IN ('SIMULADO','VERIFICADO')),
    actualizado_en      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_aforo_no_supera_capacidad
        CHECK (cupos_bloqueados + cupos_reservados + cupos_confirmados <= capacidad_total)
);

-- R11: un asiento físico es único por ubicación, fila y número.
CREATE TABLE IF NOT EXISTS ticketup.localidad (
    localidad_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ubicacion_evento_id BIGINT NOT NULL REFERENCES ticketup.ubicacion_evento(ubicacion_evento_id),
    fila                TEXT NOT NULL,
    numero              TEXT NOT NULL,
    estado_fisico       TEXT NOT NULL DEFAULT 'HABILITADA'
                        CHECK (estado_fisico IN ('HABILITADA','BLOQUEADA','MANTENIMIENTO')),
    origen_dato         TEXT NOT NULL DEFAULT 'SIMULADO'
                        CHECK (origen_dato IN ('SIMULADO','VERIFICADO')),
    CONSTRAINT uq_localidad UNIQUE (ubicacion_evento_id, fila, numero)
);

-- R12: historial de asignaciones; solo una vigente por ticket y por asiento.
CREATE TABLE IF NOT EXISTS ticketup.asignacion_localidad (
    asignacion_id  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id      TEXT NOT NULL REFERENCES ticketup.ticket(ticket_id),
    localidad_id   BIGINT NOT NULL REFERENCES ticketup.localidad(localidad_id),
    estado         TEXT NOT NULL DEFAULT 'CONFIRMADA'
                   CHECK (estado IN ('RESERVADA','CONFIRMADA')),
    vigente_desde  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    vigente_hasta  TIMESTAMPTZ,
    origen_dato    TEXT NOT NULL DEFAULT 'SIMULADO'
                   CHECK (origen_dato IN ('SIMULADO','VERIFICADO')),
    CONSTRAINT ck_asignacion_vigencia CHECK (vigente_hasta IS NULL OR vigente_hasta > vigente_desde)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_asignacion_ticket_vigente
    ON ticketup.asignacion_localidad (ticket_id) WHERE vigente_hasta IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS ux_asignacion_localidad_vigente
    ON ticketup.asignacion_localidad (localidad_id) WHERE vigente_hasta IS NULL;

-- R16: el estado de pago por ticket es independiente de la compra comercial.
CREATE TABLE IF NOT EXISTS ticketup.pago_ticket (
    ticket_id     TEXT PRIMARY KEY REFERENCES ticketup.ticket(ticket_id),
    estado_pago   TEXT NOT NULL
                  CHECK (estado_pago IN ('PENDIENTE','APROBADO','RECHAZADO','REEMBOLSADO')),
    importe       NUMERIC(14,6) CHECK (importe IS NULL OR importe >= 0),
    moneda        CHAR(3),
    fecha_estado  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    origen_dato   TEXT NOT NULL DEFAULT 'SIMULADO'
                  CHECK (origen_dato IN ('SIMULADO','VERIFICADO'))
);

-- R14: código QR único y una sola credencial activa por ticket.
CREATE TABLE IF NOT EXISTS ticketup.credencial_qr (
    qr_id        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id    TEXT NOT NULL REFERENCES ticketup.ticket(ticket_id),
    codigo_qr    TEXT NOT NULL,
    activo       BOOLEAN NOT NULL DEFAULT TRUE,
    emitido_en   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expira_en    TIMESTAMPTZ,
    origen_dato  TEXT NOT NULL DEFAULT 'SIMULADO'
                 CHECK (origen_dato IN ('SIMULADO','VERIFICADO')),
    CONSTRAINT uq_credencial_codigo UNIQUE (codigo_qr),
    CONSTRAINT uq_credencial_qr_ticket UNIQUE (qr_id, ticket_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_credencial_activa_ticket
    ON ticketup.credencial_qr (ticket_id) WHERE activo;

-- R15: se registran todos los intentos; solo un PERMITIDO por ticket.
-- FK compuesta: el QR usado debe pertenecer al ticket informado.
CREATE TABLE IF NOT EXISTS ticketup.registro_acceso (
    acceso_id     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    qr_id         BIGINT NOT NULL,
    ticket_id     TEXT NOT NULL,
    event_code    TEXT NOT NULL REFERENCES ticketup.evento(event_code),
    fecha_intento TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resultado     TEXT NOT NULL CHECK (resultado IN ('PERMITIDO','DENEGADO')),
    motivo        TEXT,
    origen_dato   TEXT NOT NULL DEFAULT 'SIMULADO'
                  CHECK (origen_dato IN ('SIMULADO','VERIFICADO')),
    CONSTRAINT fk_acceso_qr_ticket FOREIGN KEY (qr_id, ticket_id)
        REFERENCES ticketup.credencial_qr (qr_id, ticket_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_acceso_permitido_ticket
    ON ticketup.registro_acceso (ticket_id) WHERE resultado = 'PERMITIDO';
CREATE INDEX IF NOT EXISTS ix_acceso_evento ON ticketup.registro_acceso (event_code);

CREATE TABLE IF NOT EXISTS ticketup.historial_relocalizacion (
    relocalizacion_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticket_id            TEXT NOT NULL REFERENCES ticketup.ticket(ticket_id),
    localidad_origen_id  BIGINT NOT NULL REFERENCES ticketup.localidad(localidad_id),
    localidad_destino_id BIGINT NOT NULL REFERENCES ticketup.localidad(localidad_id),
    fecha_cambio         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    motivo               TEXT,
    origen_dato          TEXT NOT NULL DEFAULT 'SIMULADO'
                         CHECK (origen_dato IN ('SIMULADO','VERIFICADO')),
    CONSTRAINT ck_relocalizacion_distinta CHECK (localidad_origen_id <> localidad_destino_id)
);

-- R13: el asiento asignado debe pertenecer al mismo evento que el ticket.
CREATE OR REPLACE FUNCTION ticketup.fn_validar_evento_asignacion()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_evento_ticket TEXT;
    v_evento_localidad TEXT;
BEGIN
    SELECT u.event_code INTO v_evento_ticket
    FROM ticketup.ticket t
    JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id = t.ubicacion_evento_id
    WHERE t.ticket_id = NEW.ticket_id;

    SELECT u.event_code INTO v_evento_localidad
    FROM ticketup.localidad l
    JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id = l.ubicacion_evento_id
    WHERE l.localidad_id = NEW.localidad_id;

    IF v_evento_ticket IS DISTINCT FROM v_evento_localidad THEN
        RAISE EXCEPTION 'El ticket % (evento %) no puede ocupar un asiento del evento %',
            NEW.ticket_id, v_evento_ticket, v_evento_localidad;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS tr_validar_evento_asignacion ON ticketup.asignacion_localidad;
CREATE TRIGGER tr_validar_evento_asignacion
    BEFORE INSERT OR UPDATE OF ticket_id, localidad_id ON ticketup.asignacion_localidad
    FOR EACH ROW EXECUTE FUNCTION ticketup.fn_validar_evento_asignacion();

-- R15: el intento de acceso debe corresponder al evento del ticket.
CREATE OR REPLACE FUNCTION ticketup.fn_validar_evento_acceso()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_evento_ticket TEXT;
BEGIN
    SELECT u.event_code INTO v_evento_ticket
    FROM ticketup.ticket t
    JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id = t.ubicacion_evento_id
    WHERE t.ticket_id = NEW.ticket_id;

    IF v_evento_ticket IS DISTINCT FROM NEW.event_code THEN
        RAISE EXCEPTION 'El ticket % pertenece al evento %, no a %',
            NEW.ticket_id, v_evento_ticket, NEW.event_code;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS tr_validar_evento_acceso ON ticketup.registro_acceso;
CREATE TRIGGER tr_validar_evento_acceso
    BEFORE INSERT OR UPDATE OF ticket_id, event_code ON ticketup.registro_acceso
    FOR EACH ROW EXECUTE FUNCTION ticketup.fn_validar_evento_acceso();

COMMIT;
