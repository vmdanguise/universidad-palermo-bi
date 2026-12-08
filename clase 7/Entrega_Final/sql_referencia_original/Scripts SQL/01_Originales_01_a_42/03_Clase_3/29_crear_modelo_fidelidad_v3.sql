-- TicketUP SA | Clase 3 | Pregunta 4 | Script 29
-- ¿Qué clientes son los más fieles por equipo y en toda la ticketera?
-- Ampliación incremental compatible con los scripts 20–28.
-- No borra, actualiza ni vuelve a cargar los 100.000 registros del CSV.
-- Alineado con el Diccionario de Datos V3.

BEGIN;

-- Un equipo no es necesariamente lo mismo que una organización deportiva.
CREATE TABLE IF NOT EXISTS ticketup.equipo (
    equipo_id       TEXT PRIMARY KEY,
    nombre_equipo   TEXT NOT NULL,
    origen_dato     TEXT NOT NULL DEFAULT 'SIMULADO'
                    CHECK (origen_dato IN ('SIMULADO', 'VERIFICADO'))
);

-- Un evento puede involucrar más de un equipo.
CREATE TABLE IF NOT EXISTS ticketup.equipo_evento (
    event_code TEXT NOT NULL REFERENCES ticketup.evento(event_code),
    equipo_id  TEXT NOT NULL REFERENCES ticketup.equipo(equipo_id),
    rol        TEXT NOT NULL DEFAULT 'PARTICIPANTE'
               CHECK (rol IN ('LOCAL','VISITANTE','PARTICIPANTE')),
    PRIMARY KEY (event_code, equipo_id)
);

-- La afinidad NO se deduce automáticamente de comprar una entrada.
CREATE TABLE IF NOT EXISTS ticketup.usuario_equipo (
    dim_user           TEXT NOT NULL REFERENCES ticketup.usuario(dim_user),
    equipo_id          TEXT NOT NULL REFERENCES ticketup.equipo(equipo_id),
    fecha_declaracion  DATE,
    origen_afinidad    TEXT NOT NULL DEFAULT 'SIMULADA'
                       CHECK (origen_afinidad IN ('DECLARADA','SIMULADA')),
    PRIMARY KEY (dim_user, equipo_id)
);

CREATE INDEX IF NOT EXISTS ix_equipo_evento_equipo
  ON ticketup.equipo_evento(equipo_id);
CREATE INDEX IF NOT EXISTS ix_usuario_equipo_equipo
  ON ticketup.usuario_equipo(equipo_id);

COMMIT;

-- Resultado esperado: 3 nuevas tablas y 20 tablas en total en ticketup.
SELECT
  (SELECT COUNT(*) FROM information_schema.tables
   WHERE table_schema='ticketup' AND table_type='BASE TABLE') AS total_tablas,
  (SELECT COUNT(*) FROM information_schema.tables
   WHERE table_schema='ticketup' AND table_name IN
   ('equipo','equipo_evento','usuario_equipo')) AS tablas_fidelidad,
  (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS registros_csv,
  (SELECT COUNT(*) FROM ticketup.ticket t
   JOIN ticketup.stg_scanned_tickets s ON s.ticket_id=t.ticket_id)
   AS tickets_originales_presentes;
