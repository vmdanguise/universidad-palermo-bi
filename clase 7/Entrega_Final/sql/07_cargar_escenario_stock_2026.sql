-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Etapa 2 | Script 07
-- Escenario INVENTADO para la pregunta de stock: evento DEMO_BI_STOCK_2026.
-- Diseño reconstruido para que el script 08 (original) devuelva:
--   capacidad 110 = 7 bloqueadas + 11 reservadas + 62 confirmadas + 30 disponibles.
--   NO NUMERADAS (GENERAL_DEMO): 100 = 6 + 10 + 60 + 24.
--   NUMERADAS (NUMERADA_DEMO, asientos A1..A10): 10 = 1 + 1 + 2 + 6.
-- Crea los tickets TK01..TK03 y sus asientos; pagos y QR en 09; relocalización en 14.
BEGIN;

INSERT INTO ticketup.evento (event_code, sport_organization_code, country_code, event_type)
VALUES ('DEMO_BI_STOCK_2026', 'RCA', 'COL', 'SIMULACION')
ON CONFLICT (event_code) DO NOTHING;

INSERT INTO ticketup.ubicacion_evento (event_code, grandstand, sector)
VALUES ('DEMO_BI_STOCK_2026', 'TRIBUNA_DEMO', 'GENERAL_DEMO'),
       ('DEMO_BI_STOCK_2026', 'TRIBUNA_DEMO', 'NUMERADA_DEMO')
ON CONFLICT (event_code, grandstand, sector) DO NOTHING;

-- Sector general: se controla por contadores de cupos.
INSERT INTO ticketup.aforo_sector
    (ubicacion_evento_id, capacidad_total, cupos_bloqueados, cupos_reservados, cupos_confirmados, origen_dato)
SELECT ubicacion_evento_id, 100, 6, 10, 60, 'SIMULADO'
FROM ticketup.ubicacion_evento
WHERE event_code = 'DEMO_BI_STOCK_2026' AND sector = 'GENERAL_DEMO'
ON CONFLICT (ubicacion_evento_id) DO NOTHING;

-- Sector numerado: 10 asientos físicos; A10 en mantenimiento.
INSERT INTO ticketup.localidad (ubicacion_evento_id, fila, numero, estado_fisico, origen_dato)
SELECT u.ubicacion_evento_id, 'A', n::TEXT,
       CASE WHEN n = 10 THEN 'MANTENIMIENTO' ELSE 'HABILITADA' END, 'SIMULADO'
FROM ticketup.ubicacion_evento u
CROSS JOIN generate_series(1, 10) AS n
WHERE u.event_code = 'DEMO_BI_STOCK_2026' AND u.sector = 'NUMERADA_DEMO'
ON CONFLICT (ubicacion_evento_id, fila, numero) DO NOTHING;

INSERT INTO ticketup.ticket
    (ticket_id, ubicacion_evento_id, dim_user, type, purchase_reference, mean_price, updated_at)
SELECT 'DEMO_BI_STOCK_TK0' || n, u.ubicacion_evento_id, NULL, 'TICKET',
       'DEMO_BI_STOCK_REF', 50000, TIMESTAMP '2026-01-15 10:00:00'
FROM ticketup.ubicacion_evento u
CROSS JOIN generate_series(1, 3) AS n
WHERE u.event_code = 'DEMO_BI_STOCK_2026' AND u.sector = 'NUMERADA_DEMO'
ON CONFLICT (ticket_id) DO NOTHING;

-- Asignaciones vigentes: TK01 -> A1 CONFIRMADA | TK02 -> A2 RESERVADA | TK03 -> A3 CONFIRMADA
-- (TK03 se relocaliza a A4 en el script 14). El trigger impide asientos de otro evento.
INSERT INTO ticketup.asignacion_localidad (ticket_id, localidad_id, estado, vigente_desde, origen_dato)
SELECT v.ticket_id, l.localidad_id, v.estado, TIMESTAMPTZ '2026-01-15 10:05:00+00', 'SIMULADO'
FROM (VALUES ('DEMO_BI_STOCK_TK01', '1', 'CONFIRMADA'),
             ('DEMO_BI_STOCK_TK02', '2', 'RESERVADA'),
             ('DEMO_BI_STOCK_TK03', '3', 'CONFIRMADA')) AS v(ticket_id, numero, estado)
JOIN ticketup.ubicacion_evento u
  ON u.event_code = 'DEMO_BI_STOCK_2026' AND u.grandstand = 'TRIBUNA_DEMO' AND u.sector = 'NUMERADA_DEMO'
JOIN ticketup.localidad l
  ON l.ubicacion_evento_id = u.ubicacion_evento_id AND l.fila = 'A' AND l.numero = v.numero
WHERE NOT EXISTS (SELECT 1 FROM ticketup.asignacion_localidad a WHERE a.ticket_id = v.ticket_id);

COMMIT;

SELECT a.ticket_id, l.fila || l.numero AS asiento, a.estado
FROM ticketup.asignacion_localidad a
JOIN ticketup.localidad l ON l.localidad_id = a.localidad_id
WHERE a.ticket_id LIKE 'DEMO_BI_STOCK_TK%' AND a.vigente_hasta IS NULL
ORDER BY a.ticket_id;
-- Esperado: TK01 A1 CONFIRMADA | TK02 A2 RESERVADA | TK03 A3 CONFIRMADA.
