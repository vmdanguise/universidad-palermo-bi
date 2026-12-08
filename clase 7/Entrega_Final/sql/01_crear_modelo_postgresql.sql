-- TicketUP SA | Actividad inicial | Punto 3
-- PostgreSQL 14+ | Diseño relacional basado en scanned_tickets.csv
-- EJECUTAR PRIMERO. Para un trabajo nuevo, utilizar una base de datos vacía.

CREATE SCHEMA IF NOT EXISTS ticketup;

-- Tabla de recepción: 13 columnas exactamente como vienen en el CSV.
-- Se usan TEXT para preservar los valores originales antes de validarlos.
CREATE TABLE IF NOT EXISTS ticketup.stg_scanned_tickets (
    ticket_id               TEXT,
    purchase_reference      TEXT,
    type                    TEXT,
    grandstand              TEXT,
    sector                  TEXT,
    event_code              TEXT,
    event_type              TEXT,
    mean_price              TEXT,
    country_name            TEXT,
    country_code            TEXT,
    sport_organization_code TEXT,
    dim_user                TEXT,
    updated_at              TEXT
);

CREATE TABLE IF NOT EXISTS ticketup.pais (
    country_code TEXT PRIMARY KEY,
    country_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ticketup.organizacion_deportiva (
    sport_organization_code TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS ticketup.evento (
    event_code               TEXT PRIMARY KEY,
    sport_organization_code  TEXT NOT NULL REFERENCES ticketup.organizacion_deportiva(sport_organization_code),
    country_code             TEXT NOT NULL REFERENCES ticketup.pais(country_code),
    event_type               TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ticketup.ubicacion_evento (
    ubicacion_evento_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_code          TEXT NOT NULL REFERENCES ticketup.evento(event_code),
    grandstand          TEXT NOT NULL,
    sector              TEXT NOT NULL,
    CONSTRAINT uq_ubicacion_evento UNIQUE (event_code, grandstand, sector)
);

CREATE TABLE IF NOT EXISTS ticketup.usuario (
    dim_user TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS ticketup.tipo_ticket (
    type TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS ticketup.ticket (
    ticket_id            TEXT PRIMARY KEY,
    ubicacion_evento_id  BIGINT NOT NULL REFERENCES ticketup.ubicacion_evento(ubicacion_evento_id),
    dim_user             TEXT REFERENCES ticketup.usuario(dim_user),
    type                 TEXT NOT NULL REFERENCES ticketup.tipo_ticket(type),
    purchase_reference   TEXT,
    mean_price           NUMERIC(14,6) NOT NULL CHECK (mean_price >= 0),
    updated_at           TIMESTAMP(6) NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_ticket_ubicacion ON ticketup.ticket (ubicacion_evento_id);
CREATE INDEX IF NOT EXISTS ix_ticket_usuario ON ticketup.ticket (dim_user);
CREATE INDEX IF NOT EXISTS ix_ticket_type ON ticketup.ticket (type);
CREATE INDEX IF NOT EXISTS ix_ticket_purchase_ref ON ticketup.ticket (purchase_reference);
