-- TicketUP SA | Clase 3 | Script 35 (solo lectura)
-- Conciliación conjunta de todas las etapas mediante controles observables.
-- NO crea, inserta, actualiza ni elimina datos.
-- Ejecutar solo cuando estén aplicados los scripts 01 a 34 y el CSV.
-- Valores esperados basados en las capturas y datos simulados compartidos.
SELECT control, esperado, obtenido,
       CASE WHEN obtenido = esperado THEN 'OK' ELSE 'REVISAR' END AS estado
FROM (
  SELECT control, esperado, obtenido FROM (VALUES
    ('Tablas del esquema ticketup'::TEXT, 20::BIGINT, (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'ticketup' AND table_type='BASE TABLE')::BIGINT),
    ('Registros del CSV'::TEXT, 100000::BIGINT, (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets)::BIGINT),
    ('Tickets originales presentes'::TEXT, 100000::BIGINT, (SELECT COUNT(*) FROM ticketup.ticket t JOIN ticketup.stg_scanned_tickets s ON s.ticket_id=t.ticket_id)::BIGINT),
    ('Tickets simulados ventas P1'::TEXT, 13::BIGINT, (SELECT COUNT(*) FROM ticketup.ticket WHERE ticket_id LIKE 'DEMO_BI_C3_REF_%_TK%')::BIGINT),
    ('Tickets simulados asistencia P2'::TEXT, 22::BIGINT, (SELECT COUNT(*) FROM ticketup.ticket WHERE ticket_id LIKE 'DEMO_BI_C3_ASI_%')::BIGINT),
    ('Intentos simulados asistencia P2'::TEXT, 22::BIGINT, (SELECT COUNT(*) FROM ticketup.registro_acceso WHERE event_code LIKE 'DEMO_BI_C3_ASI_%')::BIGINT),
    ('Eventos 2024 asistencia P3'::TEXT, 6::BIGINT, (SELECT COUNT(*) FROM ticketup.evento WHERE event_code LIKE 'DEMO_BI_C3_ASI_%' AND fecha_evento >= DATE '2024-01-01' AND fecha_evento < DATE '2025-01-01')::BIGINT),
    ('Ingresos permitidos 2024 P3'::TEXT, 19::BIGINT, (SELECT COUNT(*) FROM ticketup.registro_acceso a JOIN ticketup.evento e ON e.event_code=a.event_code WHERE e.event_code LIKE 'DEMO_BI_C3_ASI_%' AND e.fecha_evento >= DATE '2024-01-01' AND e.fecha_evento < DATE '2025-01-01' AND a.resultado='PERMITIDO')::BIGINT),
    ('Equipos simulados fidelidad P4'::TEXT, 3::BIGINT, (SELECT COUNT(*) FROM ticketup.equipo WHERE equipo_id LIKE 'DEMO_BI_C3_FID_%')::BIGINT),
    ('Clientes con afinidad P4'::TEXT, 36::BIGINT, (SELECT COUNT(*) FROM ticketup.usuario_equipo WHERE dim_user LIKE 'DEMO_BI_C3_FID_%')::BIGINT),
    ('Compras simuladas P4'::TEXT, 38::BIGINT, (SELECT COUNT(*) FROM ticketup.compra WHERE origen_dato='SIMULADO' AND referencia_externa LIKE 'DEMO_BI_C3_FID_%')::BIGINT),
    ('Tickets simulados fidelidad P4'::TEXT, 239::BIGINT, (SELECT COUNT(*) FROM ticketup.ticket WHERE ticket_id LIKE 'DEMO_BI_C3_FID_%')::BIGINT),
    ('Ventas aprobadas en 2024 P4'::TEXT, 234::BIGINT, (SELECT COUNT(*) FROM ticketup.detalle_compra d JOIN ticketup.compra c ON c.compra_id=d.compra_id WHERE d.ticket_id LIKE 'DEMO_BI_C3_FID_%' AND c.estado_compra='APROBADA' AND c.fecha_compra >= TIMESTAMPTZ '2024-01-01 00:00:00+00' AND c.fecha_compra < TIMESTAMPTZ '2025-01-01 00:00:00+00')::BIGINT),
    ('Compras clase 3 en ARS'::TEXT, 43::BIGINT, (SELECT COUNT(*) FROM ticketup.compra WHERE origen_dato='SIMULADO' AND moneda='ARS' AND (referencia_externa LIKE 'DEMO_BI_C3_FID_%' OR referencia_externa LIKE 'DEMO_BI_C3_REF_%'))::BIGINT),
    ('Pagos simulados asistencia en ARS'::TEXT, 22::BIGINT, (SELECT COUNT(*) FROM ticketup.pago_ticket WHERE origen_dato='SIMULADO' AND moneda='ARS' AND ticket_id LIKE 'DEMO_BI_C3_ASI_%')::BIGINT)
  ) AS v(control, esperado, obtenido)
) AS resultados
ORDER BY control;
