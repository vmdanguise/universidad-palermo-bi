-- TicketUP SA · Clase 3 · PREGUNTA 1 · Paso 20
-- ¿Qué eventos vendieron más tickets durante 2024?
-- Ejecutar EN SUPABASE después de la implementación V2 (scripts 01 a 15).
-- Solo agrega campos/tablas: no elimina registros existentes ni los modifica.
-- Diseño coherente con el modelo ER y diccionario V3.
BEGIN;

-- Fecha de celebración: se usará para otras preguntas de la clase 3.
-- No se deriva de updated_at ni del nombre de los eventos originales.
ALTER TABLE ticketup.evento
  ADD COLUMN IF NOT EXISTS fecha_evento DATE;
ALTER TABLE ticketup.evento
  ADD COLUMN IF NOT EXISTS origen_fecha TEXT NOT NULL DEFAULT 'PENDIENTE';

-- Una compra corresponde a una operación comercial, no a un escaneo de acceso.
CREATE TABLE IF NOT EXISTS ticketup.compra (
    compra_id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dim_user           TEXT NOT NULL REFERENCES ticketup.usuario(dim_user),
    fecha_compra       TIMESTAMPTZ NOT NULL,
    estado_compra      TEXT NOT NULL
                       CHECK (estado_compra IN ('APROBADA','PENDIENTE','CANCELADA','REEMBOLSADA')),
    moneda             CHAR(3) NOT NULL,
    referencia_externa TEXT,
    origen_dato        TEXT NOT NULL DEFAULT 'SIMULADO'
                       CHECK (origen_dato IN ('SIMULADO','VERIFICADO'))
);

-- Detalle de los tickets asociados a cada compra.
-- Clave por ticket: versión académica sin reventas posteriores.
CREATE TABLE IF NOT EXISTS ticketup.detalle_compra (
    ticket_id       TEXT PRIMARY KEY REFERENCES ticketup.ticket(ticket_id),
    compra_id       BIGINT NOT NULL REFERENCES ticketup.compra(compra_id),
    precio_lista    NUMERIC(14,2) NOT NULL CHECK (precio_lista >= 0),
    descuento       NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (descuento >= 0),
    importe_pagado  NUMERIC(14,2) NOT NULL DEFAULT 0 CHECK (importe_pagado >= 0),
    origen_dato     TEXT NOT NULL DEFAULT 'SIMULADO'
                    CHECK (origen_dato IN ('SIMULADO','VERIFICADO')),
    CONSTRAINT ck_descuento_no_supera_precio CHECK (descuento <= precio_lista),
    CONSTRAINT ck_importe_no_supera_neto CHECK (importe_pagado <= precio_lista - descuento)
);

CREATE INDEX IF NOT EXISTS ix_compra_estado_fecha
  ON ticketup.compra (estado_compra, fecha_compra);
CREATE INDEX IF NOT EXISTS ix_compra_usuario
  ON ticketup.compra (dim_user);
CREATE INDEX IF NOT EXISTS ix_detalle_compra_compra
  ON ticketup.detalle_compra (compra_id);

COMMIT;

-- Comprobación básica: deben aparecer compra, detalle_compra y fecha_evento.
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'ticketup'
  AND table_name IN ('compra','detalle_compra')
ORDER BY table_name;
