-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 3 | Pregunta 2 | Script 24 CORREGIDO
-- ¿Qué entidad deportiva tuvo mayor convocatoria (fans únicos) en 2024?
-- Original no disponible. Reconstruido para reproducir los resultados documentados
-- en los scripts 26, 27, 28, 35, 49 y 50:
--   * 7 eventos DEMO_BI_C3_ASI_: 6 en 2024 (abr, may, jul x2, oct, nov) y 1 en 2025.
--   * 22 tickets / 22 intentos: 2024 -> 19 PERMITIDOS + 1 DENEGADO (SAN); 2025 -> 2 PERMITIDOS.
--   * ATS 7 ingresos / 5 fans; RCA 6 / 4; SAN 6 / 3; 11 fans distintos (F01 asiste a ATS y SAN).
-- SUPUESTO: reparto de eventos por entidad (ATS abr+may, RCA jul+oct, SAN jul+nov).
-- Agrega asistente_dim_user: quien ingresa puede ser distinto del comprador.
BEGIN;

ALTER TABLE ticketup.registro_acceso
  ADD COLUMN IF NOT EXISTS asistente_dim_user TEXT REFERENCES ticketup.usuario(dim_user);
CREATE INDEX IF NOT EXISTS ix_acceso_asistente ON ticketup.registro_acceso (asistente_dim_user);

INSERT INTO ticketup.usuario (dim_user)
SELECT 'DEMO_BI_C3_ASI_F' || LPAD(n::TEXT, 2, '0') FROM generate_series(1, 12) AS n
ON CONFLICT DO NOTHING;

INSERT INTO ticketup.evento (event_code, sport_organization_code, country_code, event_type, fecha_evento, origen_fecha)
VALUES
  ('DEMO_BI_C3_ASI_ATS_202404', 'ATS', 'MEX', 'SIMULACION', DATE '2024-04-20', 'SIMULADO'),
  ('DEMO_BI_C3_ASI_ATS_202405', 'ATS', 'MEX', 'SIMULACION', DATE '2024-05-18', 'SIMULADO'),
  ('DEMO_BI_C3_ASI_RCA_202407', 'RCA', 'COL', 'SIMULACION', DATE '2024-07-06', 'SIMULADO'),
  ('DEMO_BI_C3_ASI_SAN_202407', 'SAN', 'MEX', 'SIMULACION', DATE '2024-07-27', 'SIMULADO'),
  ('DEMO_BI_C3_ASI_RCA_202410', 'RCA', 'COL', 'SIMULACION', DATE '2024-10-12', 'SIMULADO'),
  ('DEMO_BI_C3_ASI_SAN_202411', 'SAN', 'MEX', 'SIMULACION', DATE '2024-11-23', 'SIMULADO'),
  ('DEMO_BI_C3_ASI_RCA_202503', 'RCA', 'COL', 'SIMULACION', DATE '2025-03-08', 'SIMULADO')
ON CONFLICT (event_code) DO NOTHING;

INSERT INTO ticketup.ubicacion_evento (event_code, grandstand, sector)
SELECT event_code, 'TRIBUNA_DEMO', 'GENERAL' FROM ticketup.evento
WHERE event_code LIKE 'DEMO_BI_C3_ASI_%'
ON CONFLICT (event_code, grandstand, sector) DO NOTHING;

-- Un ticket por intento. Comprador = asistente (simplificación del escenario).
CREATE TEMP TABLE asi_carga (nro INT, event_code TEXT, fan TEXT, resultado TEXT, precio NUMERIC) ON COMMIT DROP;
INSERT INTO asi_carga VALUES
  ( 1, 'DEMO_BI_C3_ASI_ATS_202404', 'F01', 'PERMITIDO', 35000),
  ( 2, 'DEMO_BI_C3_ASI_ATS_202404', 'F02', 'PERMITIDO', 35000),
  ( 3, 'DEMO_BI_C3_ASI_ATS_202404', 'F03', 'PERMITIDO', 35000),
  ( 4, 'DEMO_BI_C3_ASI_ATS_202405', 'F01', 'PERMITIDO', 35000),
  ( 5, 'DEMO_BI_C3_ASI_ATS_202405', 'F02', 'PERMITIDO', 35000),
  ( 6, 'DEMO_BI_C3_ASI_ATS_202405', 'F04', 'PERMITIDO', 35000),
  ( 7, 'DEMO_BI_C3_ASI_ATS_202405', 'F05', 'PERMITIDO', 35000),
  ( 8, 'DEMO_BI_C3_ASI_RCA_202407', 'F06', 'PERMITIDO', 30000),
  ( 9, 'DEMO_BI_C3_ASI_RCA_202407', 'F07', 'PERMITIDO', 30000),
  (10, 'DEMO_BI_C3_ASI_RCA_202407', 'F08', 'PERMITIDO', 30000),
  (11, 'DEMO_BI_C3_ASI_SAN_202407', 'F10', 'PERMITIDO', 25000),
  (12, 'DEMO_BI_C3_ASI_SAN_202407', 'F11', 'PERMITIDO', 25000),
  (13, 'DEMO_BI_C3_ASI_SAN_202407', 'F01', 'PERMITIDO', 25000),
  (14, 'DEMO_BI_C3_ASI_RCA_202410', 'F06', 'PERMITIDO', 30000),
  (15, 'DEMO_BI_C3_ASI_RCA_202410', 'F07', 'PERMITIDO', 30000),
  (16, 'DEMO_BI_C3_ASI_RCA_202410', 'F09', 'PERMITIDO', 30000),
  (17, 'DEMO_BI_C3_ASI_SAN_202411', 'F10', 'PERMITIDO', 25000),
  (18, 'DEMO_BI_C3_ASI_SAN_202411', 'F11', 'PERMITIDO', 25000),
  (19, 'DEMO_BI_C3_ASI_SAN_202411', 'F01', 'PERMITIDO', 25000),
  (20, 'DEMO_BI_C3_ASI_SAN_202411', 'F12', 'DENEGADO',  25000),
  (21, 'DEMO_BI_C3_ASI_RCA_202503', 'F02', 'PERMITIDO', 30000),
  (22, 'DEMO_BI_C3_ASI_RCA_202503', 'F06', 'PERMITIDO', 30000);

INSERT INTO ticketup.ticket (ticket_id, ubicacion_evento_id, dim_user, type, purchase_reference, mean_price, updated_at)
SELECT 'DEMO_BI_C3_ASI_TK' || LPAD(c.nro::TEXT, 2, '0'), u.ubicacion_evento_id,
       'DEMO_BI_C3_ASI_' || c.fan, 'TICKET', 'DEMO_BI_C3_ASI_REF', c.precio,
       (e.fecha_evento - 10)::TIMESTAMP
FROM asi_carga c
JOIN ticketup.evento e ON e.event_code = c.event_code
JOIN ticketup.ubicacion_evento u ON u.event_code = c.event_code AND u.sector = 'GENERAL'
ON CONFLICT (ticket_id) DO NOTHING;

-- El intento denegado corresponde a un pago PENDIENTE; los demás están aprobados.
INSERT INTO ticketup.pago_ticket (ticket_id, estado_pago, importe, moneda, fecha_estado, origen_dato)
SELECT 'DEMO_BI_C3_ASI_TK' || LPAD(c.nro::TEXT, 2, '0'),
       CASE WHEN c.resultado = 'PERMITIDO' THEN 'APROBADO' ELSE 'PENDIENTE' END,
       c.precio, 'ARS', (e.fecha_evento - 10)::TIMESTAMPTZ, 'SIMULADO'
FROM asi_carga c JOIN ticketup.evento e ON e.event_code = c.event_code
ON CONFLICT (ticket_id) DO NOTHING;

INSERT INTO ticketup.credencial_qr (ticket_id, codigo_qr, activo, emitido_en, origen_dato)
SELECT 'DEMO_BI_C3_ASI_TK' || LPAD(c.nro::TEXT, 2, '0'),
       'DEMO_BI_C3_ASI_QR' || LPAD(c.nro::TEXT, 2, '0'), TRUE,
       (e.fecha_evento - 9)::TIMESTAMPTZ, 'SIMULADO'
FROM asi_carga c JOIN ticketup.evento e ON e.event_code = c.event_code
ON CONFLICT (codigo_qr) DO NOTHING;

INSERT INTO ticketup.registro_acceso
    (qr_id, ticket_id, event_code, fecha_intento, resultado, motivo, origen_dato, asistente_dim_user)
SELECT q.qr_id, q.ticket_id, c.event_code,
       e.fecha_evento + TIME '19:00' + c.nro * INTERVAL '1 minute',
       c.resultado,
       CASE WHEN c.resultado = 'DENEGADO' THEN 'Pago no aprobado' END,
       'SIMULADO', 'DEMO_BI_C3_ASI_' || c.fan
FROM asi_carga c
JOIN ticketup.evento e ON e.event_code = c.event_code
JOIN ticketup.credencial_qr q ON q.codigo_qr = 'DEMO_BI_C3_ASI_QR' || LPAD(c.nro::TEXT, 2, '0')
WHERE NOT EXISTS (SELECT 1 FROM ticketup.registro_acceso r WHERE r.ticket_id = q.ticket_id);

COMMIT;

SELECT (SELECT COUNT(*) FROM ticketup.ticket WHERE ticket_id LIKE 'DEMO_BI_C3_ASI_%') AS tickets_asi,
       (SELECT COUNT(*) FROM ticketup.registro_acceso WHERE event_code LIKE 'DEMO_BI_C3_ASI_%') AS intentos_asi;
-- Esperado: 22 | 22.
