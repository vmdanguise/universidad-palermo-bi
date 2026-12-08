-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Actividad inicial | Script 03
-- Verificación rápida posterior a 02 (solo lectura). El control detallado está en 04.
SELECT 'stg_scanned_tickets' AS tabla, COUNT(*) AS filas FROM ticketup.stg_scanned_tickets
UNION ALL SELECT 'pais', COUNT(*) FROM ticketup.pais
UNION ALL SELECT 'organizacion_deportiva', COUNT(*) FROM ticketup.organizacion_deportiva
UNION ALL SELECT 'evento', COUNT(*) FROM ticketup.evento
UNION ALL SELECT 'ubicacion_evento', COUNT(*) FROM ticketup.ubicacion_evento
UNION ALL SELECT 'usuario', COUNT(*) FROM ticketup.usuario
UNION ALL SELECT 'tipo_ticket', COUNT(*) FROM ticketup.tipo_ticket
UNION ALL SELECT 'ticket', COUNT(*) FROM ticketup.ticket
ORDER BY tabla;
-- Esperado: 100000 en staging y ticket; 35 eventos; 518 ubicaciones; 21893 usuarios.
