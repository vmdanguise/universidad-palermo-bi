-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 4 | Script 42 (solo lectura)
-- Control final de la capa analítica y conservación del CSV original.
SELECT control, esperado, obtenido,
       CASE WHEN obtenido = esperado THEN 'OK' ELSE 'REVISAR' END AS estado
FROM (VALUES
  ('Tablas del esquema ticketup_bi', 4::NUMERIC,
     (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'ticketup_bi' AND table_type = 'BASE TABLE')::NUMERIC),
  ('Periodos', 3, (SELECT COUNT(*) FROM ticketup_bi.dim_periodo)::NUMERIC),
  ('Entidades', 3, (SELECT COUNT(*) FROM ticketup_bi.dim_entidad_deportiva)::NUMERIC),
  ('Objetivos', 9, (SELECT COUNT(*) FROM ticketup_bi.fact_objetivo_mensual)::NUMERIC),
  ('Ventas mensuales', 9, (SELECT COUNT(*) FROM ticketup_bi.fact_venta_mensual)::NUMERIC),
  ('Objetivo tickets total', 11050, (SELECT SUM(objetivo_tickets) FROM ticketup_bi.fact_objetivo_mensual)),
  ('Objetivo ARS total', 132500000, (SELECT SUM(objetivo_monto_ars) FROM ticketup_bi.fact_objetivo_mensual)),
  ('Tickets vendidos total', 10185, (SELECT SUM(tickets_vendidos) FROM ticketup_bi.fact_venta_mensual)),
  ('Monto vendido ARS total', 123350000, (SELECT SUM(monto_vendido_ars) FROM ticketup_bi.fact_venta_mensual)),
  ('Cumplimiento global tickets %', 92.17,
     (SELECT ROUND(100.0 * SUM(tickets_vendidos) / SUM(objetivo_tickets), 2) FROM ticketup_bi.vw_cumplimiento_objetivos_mensuales)),
  ('Cumplimiento global monto %', 93.09,
     (SELECT ROUND(100.0 * SUM(monto_vendido_ars) / SUM(objetivo_monto_ars), 2) FROM ticketup_bi.vw_cumplimiento_objetivos_mensuales)),
  ('Registros del CSV', 100000, (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets)::NUMERIC),
  ('Tickets originales presentes', 100000,
     (SELECT COUNT(*) FROM ticketup.ticket t JOIN ticketup.stg_scanned_tickets s ON s.ticket_id = t.ticket_id)::NUMERIC)
) AS v(control, esperado, obtenido)
ORDER BY control;
