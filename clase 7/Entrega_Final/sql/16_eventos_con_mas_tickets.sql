-- TicketUP SA | Pregunta adicional 4: eventos con mayor cantidad de tickets del CSV.
-- La unión con staging excluye DEMO_BI_STOCK_TK01, TK02 y TK03.
SELECT e.event_code, e.event_type, COUNT(t.ticket_id) AS cantidad_tickets
FROM ticketup.ticket t
INNER JOIN ticketup.stg_scanned_tickets s ON t.ticket_id = s.ticket_id
INNER JOIN ticketup.ubicacion_evento u ON t.ubicacion_evento_id = u.ubicacion_evento_id
INNER JOIN ticketup.evento e ON u.event_code = e.event_code
GROUP BY e.event_code, e.event_type
ORDER BY cantidad_tickets DESC;
