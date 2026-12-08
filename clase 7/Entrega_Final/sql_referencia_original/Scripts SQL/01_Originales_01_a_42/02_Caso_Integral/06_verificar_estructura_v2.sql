-- TicketUP SA | Etapa 2 | Consultas de verificación SIN modificar datos

-- 1. ¿Existen las 7 nuevas tablas?
SELECT table_name
FROM information_schema.tables
WHERE table_schema='ticketup'
  AND table_name IN (
    'aforo_sector','localidad','asignacion_localidad','pago_ticket',
    'credencial_qr','registro_acceso','historial_relocalizacion'
  )
ORDER BY table_name;
-- Esperado: 7 filas.

-- 2. ¿Cuántos registros hay en las tablas base después de la ampliación?
SELECT 'ticket_original' AS tabla, COUNT(*) AS filas FROM ticketup.ticket
UNION ALL
SELECT 'staging_original', COUNT(*) FROM ticketup.stg_scanned_tickets
UNION ALL
SELECT 'localidad_nueva', COUNT(*) FROM ticketup.localidad
UNION ALL
SELECT 'pago_ticket_nueva', COUNT(*) FROM ticketup.pago_ticket
UNION ALL
SELECT 'qr_nueva', COUNT(*) FROM ticketup.credencial_qr;
-- Esperado: 100000, 100000 y 0 en las tablas nuevas (si es la primera ejecución).

-- 3. ¿Existen los dos triggers de integridad?
SELECT trigger_name, event_object_table
FROM information_schema.triggers
WHERE trigger_schema='ticketup'
  AND trigger_name IN ('tr_validar_evento_asignacion','tr_validar_evento_acceso')
GROUP BY trigger_name, event_object_table
ORDER BY trigger_name;
-- Esperado: 2 triggers (pueden figurar más filas según los eventos asociados).
