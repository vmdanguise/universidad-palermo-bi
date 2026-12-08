-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 3 | Pregunta 4 | Script 30
-- Escenario SIMULADO de fidelización. Reconstruido para reproducir los controles del
-- script 35 y el Top 10 verificado en Supabase/Looker (ATS_U12: 1 compra, 12 tickets, 580.000).
--   * 3 equipos DEMO_BI_C3_FID_{ATS,RCA,SAN}; 6 eventos 2024 (2 por equipo).
--   * 36 clientes: U01..U12 por equipo con afinidad SIMULADA; Uk compra k tickets en 1 compra.
--   * Precio: cada 3.er ticket es VIP. ATS 35.000/75.000; RCA 30.000/65.000; SAN 25.000/55.000.
--   * 2 compras de control fuera del universo 2024: 1 PENDIENTE (2 tickets) y 1 de 2023 (3).
--   Totales: 38 compras, 239 tickets, 234 aprobados en 2024, ARS 9.330.000.
-- SUPUESTO: fechas de eventos y compras (no constaban en la documentación).
-- Se carga en COP, como el script 21; el script 34 redefine las compras de clase 3 a ARS.
BEGIN;

INSERT INTO ticketup.equipo (equipo_id, nombre_equipo, origen_dato)
VALUES ('DEMO_BI_C3_FID_ATS', 'Equipo ATS (simulado)', 'SIMULADO'),
       ('DEMO_BI_C3_FID_RCA', 'Equipo RCA (simulado)', 'SIMULADO'),
       ('DEMO_BI_C3_FID_SAN', 'Equipo SAN (simulado)', 'SIMULADO')
ON CONFLICT (equipo_id) DO NOTHING;

CREATE TEMP TABLE fid_evento (equipo TEXT, nro INT, pais TEXT, fecha DATE, general NUMERIC, vip NUMERIC) ON COMMIT DROP;
INSERT INTO fid_evento VALUES
  ('ATS', 1, 'MEX', DATE '2024-03-09', 35000, 75000),
  ('ATS', 2, 'MEX', DATE '2024-09-14', 35000, 75000),
  ('RCA', 1, 'COL', DATE '2024-06-22', 30000, 65000),
  ('RCA', 2, 'COL', DATE '2024-12-07', 30000, 65000),
  ('SAN', 1, 'MEX', DATE '2024-02-17', 25000, 55000),
  ('SAN', 2, 'MEX', DATE '2024-08-24', 25000, 55000);

INSERT INTO ticketup.evento (event_code, sport_organization_code, country_code, event_type, fecha_evento, origen_fecha)
SELECT 'DEMO_BI_C3_FID_EVT_' || equipo || '_' || nro, equipo, pais, 'SIMULACION', fecha, 'SIMULADO'
FROM fid_evento
ON CONFLICT (event_code) DO NOTHING;

INSERT INTO ticketup.ubicacion_evento (event_code, grandstand, sector)
SELECT 'DEMO_BI_C3_FID_EVT_' || f.equipo || '_' || f.nro, 'TRIBUNA_DEMO', s.sector
FROM fid_evento f CROSS JOIN (VALUES ('GENERAL'), ('VIP')) AS s(sector)
ON CONFLICT (event_code, grandstand, sector) DO NOTHING;

INSERT INTO ticketup.equipo_evento (event_code, equipo_id, rol)
SELECT 'DEMO_BI_C3_FID_EVT_' || equipo || '_' || nro, 'DEMO_BI_C3_FID_' || equipo, 'LOCAL'
FROM fid_evento
ON CONFLICT (event_code, equipo_id) DO NOTHING;

INSERT INTO ticketup.usuario (dim_user)
SELECT 'DEMO_BI_C3_FID_' || e.equipo || '_U' || LPAD(k::TEXT, 2, '0')
FROM (VALUES ('ATS'), ('RCA'), ('SAN')) AS e(equipo) CROSS JOIN generate_series(1, 12) AS k
ON CONFLICT DO NOTHING;

INSERT INTO ticketup.usuario_equipo (dim_user, equipo_id, fecha_declaracion, origen_afinidad)
SELECT 'DEMO_BI_C3_FID_' || e.equipo || '_U' || LPAD(k::TEXT, 2, '0'),
       'DEMO_BI_C3_FID_' || e.equipo, DATE '2024-01-02', 'SIMULADA'
FROM (VALUES ('ATS'), ('RCA'), ('SAN')) AS e(equipo) CROSS JOIN generate_series(1, 12) AS k
ON CONFLICT (dim_user, equipo_id) DO NOTHING;

-- Plan de compras: U01..U06 compran para el evento 1 del equipo; U07..U12, para el evento 2.
CREATE TEMP TABLE fid_compra (referencia TEXT, dim_user TEXT, evento TEXT, fecha TIMESTAMPTZ,
                              estado TEXT, cantidad INT, general NUMERIC, vip NUMERIC) ON COMMIT DROP;
INSERT INTO fid_compra
SELECT 'DEMO_BI_C3_FID_' || f.equipo || '_U' || LPAD(k::TEXT, 2, '0') || '_C1',
       'DEMO_BI_C3_FID_' || f.equipo || '_U' || LPAD(k::TEXT, 2, '0'),
       'DEMO_BI_C3_FID_EVT_' || f.equipo || '_' || f.nro,
       (f.fecha - 20 + k)::TIMESTAMP AT TIME ZONE 'UTC' + INTERVAL '12 hours',
       'APROBADA', k, f.general, f.vip
FROM fid_evento f
CROSS JOIN generate_series(1, 12) AS k
WHERE (k <= 6 AND f.nro = 1) OR (k > 6 AND f.nro = 2);

INSERT INTO fid_compra VALUES
  ('DEMO_BI_C3_FID_ATS_U01_PEND', 'DEMO_BI_C3_FID_ATS_U01', 'DEMO_BI_C3_FID_EVT_ATS_1',
   TIMESTAMPTZ '2024-03-01 12:00:00+00', 'PENDIENTE', 2, 35000, 75000),
  ('DEMO_BI_C3_FID_SAN_U02_2023', 'DEMO_BI_C3_FID_SAN_U02', 'DEMO_BI_C3_FID_EVT_SAN_1',
   TIMESTAMPTZ '2023-12-15 12:00:00+00', 'APROBADA', 3, 25000, 55000);

INSERT INTO ticketup.compra (dim_user, fecha_compra, estado_compra, moneda, referencia_externa, origen_dato)
SELECT c.dim_user, c.fecha, c.estado, 'COP', c.referencia, 'SIMULADO'
FROM fid_compra c
WHERE NOT EXISTS (SELECT 1 FROM ticketup.compra x
                  WHERE x.referencia_externa = c.referencia AND x.origen_dato = 'SIMULADO');

CREATE TEMP TABLE fid_ticket ON COMMIT DROP AS
SELECT c.referencia, c.estado, c.evento,
       c.referencia || '_TK' || LPAD(i::TEXT, 2, '0') AS ticket_id,
       CASE WHEN i % 3 = 0 THEN 'VIP' ELSE 'GENERAL' END AS sector,
       CASE WHEN i % 3 = 0 THEN c.vip ELSE c.general END AS precio,
       c.dim_user, c.fecha
FROM fid_compra c CROSS JOIN LATERAL generate_series(1, c.cantidad) AS i;

INSERT INTO ticketup.ticket (ticket_id, ubicacion_evento_id, dim_user, type, purchase_reference, mean_price, updated_at)
SELECT t.ticket_id, u.ubicacion_evento_id, t.dim_user, 'TICKET', t.referencia, t.precio,
       (t.fecha AT TIME ZONE 'UTC')::TIMESTAMP
FROM fid_ticket t
JOIN ticketup.ubicacion_evento u
  ON u.event_code = t.evento AND u.grandstand = 'TRIBUNA_DEMO' AND u.sector = t.sector
ON CONFLICT (ticket_id) DO NOTHING;

INSERT INTO ticketup.detalle_compra (ticket_id, compra_id, precio_lista, descuento, importe_pagado, origen_dato)
SELECT t.ticket_id, c.compra_id, t.precio, 0,
       CASE WHEN t.estado = 'APROBADA' THEN t.precio ELSE 0 END, 'SIMULADO'
FROM fid_ticket t
JOIN ticketup.compra c ON c.referencia_externa = t.referencia AND c.origen_dato = 'SIMULADO'
ON CONFLICT (ticket_id) DO NOTHING;

COMMIT;

SELECT
  (SELECT COUNT(*) FROM ticketup.equipo WHERE equipo_id LIKE 'DEMO_BI_C3_FID_%') AS equipos,
  (SELECT COUNT(*) FROM ticketup.usuario_equipo WHERE dim_user LIKE 'DEMO_BI_C3_FID_%') AS afinidades,
  (SELECT COUNT(*) FROM ticketup.compra WHERE referencia_externa LIKE 'DEMO_BI_C3_FID_%') AS compras,
  (SELECT COUNT(*) FROM ticketup.ticket WHERE ticket_id LIKE 'DEMO_BI_C3_FID_%') AS tickets;
-- Esperado: 3 | 36 | 38 | 239.
