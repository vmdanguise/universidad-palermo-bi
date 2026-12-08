-- [NUEVO 06/12/2026] TicketUP SA | TP Final BI | Script 52 (solo lectura)
-- Control integral de la entrega: reúne las cifras de referencia de los scripts
-- 04, 08, 15, 35, 42, 45B, 46–51 y del inventario V5. Todas las filas deben dar OK.
SELECT control, esperado, obtenido,
       CASE WHEN obtenido = esperado THEN 'OK' ELSE 'REVISAR' END AS estado
FROM (VALUES
  ('01 Registros del CSV', 100000::NUMERIC, (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets)::NUMERIC),
  ('02 Tickets originales presentes', 100000,
     (SELECT COUNT(*) FROM ticketup.ticket t JOIN ticketup.stg_scanned_tickets s ON s.ticket_id = t.ticket_id)::NUMERIC),
  ('03 Tickets totales (100.000 + 3 + 13 + 22 + 239)', 100277, (SELECT COUNT(*) FROM ticketup.ticket)::NUMERIC),
  ('04 Tablas físicas ticketup', 20,
     (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'ticketup' AND table_type = 'BASE TABLE')::NUMERIC),
  ('05 Tablas físicas ticketup_bi', 4,
     (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'ticketup_bi' AND table_type = 'BASE TABLE')::NUMERIC),
  ('06 Vistas ticketup_bi', 8, (SELECT COUNT(*) FROM information_schema.views WHERE table_schema = 'ticketup_bi')::NUMERIC),
  ('07 Columnas de las 8 vistas', 88,
     (SELECT COUNT(*) FROM information_schema.columns c JOIN information_schema.views v
        ON v.table_schema = c.table_schema AND v.table_name = c.table_name
      WHERE c.table_schema = 'ticketup_bi')::NUMERIC),
  ('08 Eventos', 53, (SELECT COUNT(*) FROM ticketup.evento)::NUMERIC),
  ('09 Compras', 43, (SELECT COUNT(*) FROM ticketup.compra)::NUMERIC),
  ('10 Detalles de compra', 252, (SELECT COUNT(*) FROM ticketup.detalle_compra)::NUMERIC),
  ('11 Registros de acceso', 23, (SELECT COUNT(*) FROM ticketup.registro_acceso)::NUMERIC),
  ('12 Equipo / equipo_evento / usuario_equipo', 3006036,
     ((SELECT COUNT(*) FROM ticketup.equipo) * 1000000 + (SELECT COUNT(*) FROM ticketup.equipo_evento) * 1000
      + (SELECT COUNT(*) FROM ticketup.usuario_equipo))::NUMERIC),
  ('13 Stock disponible DEMO_BI_STOCK_2026', 30,
     ((SELECT SUM(capacidad_total - cupos_bloqueados - cupos_reservados - cupos_confirmados)
         FROM ticketup.aforo_sector a JOIN ticketup.ubicacion_evento u USING (ubicacion_evento_id)
        WHERE u.event_code = 'DEMO_BI_STOCK_2026')
      + (SELECT COUNT(*) FROM ticketup.localidad l JOIN ticketup.ubicacion_evento u USING (ubicacion_evento_id)
         LEFT JOIN ticketup.asignacion_localidad a ON a.localidad_id = l.localidad_id AND a.vigente_hasta IS NULL
         WHERE u.event_code = 'DEMO_BI_STOCK_2026' AND l.estado_fisico = 'HABILITADA' AND a.asignacion_id IS NULL))::NUMERIC),
  ('14 Ventas 2024: compras aprobadas', 39, (SELECT COUNT(DISTINCT compra_id) FROM ticketup_bi.vw_detalle_ventas_2024)::NUMERIC),
  ('15 Ventas 2024: tickets', 244, (SELECT SUM(tickets_vendidos) FROM ticketup_bi.vw_ventas_eventos_2024)::NUMERIC),
  ('16 Ventas 2024: eventos con ventas', 9, (SELECT COUNT(*) FROM ticketup_bi.vw_ventas_eventos_2024)::NUMERIC),
  ('17 Ventas 2024: monto ARS', 9900000, (SELECT SUM(monto_vendido_ars) FROM ticketup_bi.vw_ventas_eventos_2024)),
  ('18 Asistencia 2024: intentos', 20, (SELECT COUNT(*) FROM ticketup_bi.vw_asistencia_2024)::NUMERIC),
  ('19 Asistencia 2024: permitidos', 19, (SELECT SUM(ingreso_permitido) FROM ticketup_bi.vw_asistencia_2024)::NUMERIC),
  ('20 Asistencia 2024: asistentes únicos', 11,
     (SELECT COUNT(DISTINCT asistente_dim_user) FROM ticketup_bi.vw_asistencia_2024 WHERE ingreso_permitido = 1)::NUMERIC),
  ('21 Eventos organizados 2024 (SIMULADO)', 15, (SELECT SUM(eventos_organizados) FROM ticketup_bi.vw_actividad_mensual_2024)),
  ('22 Filas vw_actividad_mensual_2024', 12, (SELECT COUNT(*) FROM ticketup_bi.vw_actividad_mensual_2024)::NUMERIC),
  ('23 Media ingresos por evento con accesos', 3.17,
     (SELECT ROUND(SUM(ingresos_permitidos)::numeric / NULLIF(SUM(eventos_con_accesos), 0), 2) FROM ticketup_bi.vw_actividad_mensual_2024)),
  ('24 Top 10 global: filas', 10, (SELECT COUNT(*) FROM ticketup_bi.vw_fidelizacion_top10_global_2024)::NUMERIC),
  ('25 Top 10 por equipo: filas', 30, (SELECT COUNT(*) FROM ticketup_bi.vw_fidelizacion_top10_equipo_2024)::NUMERIC),
  ('26 ATS_U12: monto ARS', 580000,
     (SELECT monto_invertido_ars FROM ticketup_bi.vw_fidelizacion_top10_global_2024
       WHERE comprador_dim_user = 'DEMO_BI_C3_FID_ATS_U12')),
  ('27 Cumplimiento global tickets 2025 %', 92.17,
     (SELECT ROUND(100.0 * SUM(tickets_vendidos) / SUM(objetivo_tickets), 2) FROM ticketup_bi.vw_cumplimiento_objetivos_mensuales)),
  ('28 Cumplimiento global monto 2025 %', 93.09,
     (SELECT ROUND(100.0 * SUM(monto_vendido_ars) / SUM(objetivo_monto_ars), 2) FROM ticketup_bi.vw_cumplimiento_objetivos_mensuales))
) AS v(control, esperado, obtenido)
ORDER BY control;
