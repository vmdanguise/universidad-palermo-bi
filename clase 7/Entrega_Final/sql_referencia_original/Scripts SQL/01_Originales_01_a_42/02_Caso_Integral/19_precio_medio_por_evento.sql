-- TicketUP SA | Pregunta adicional 7: promedio del campo mean_price por evento.
-- No asumir que mean_price es ingreso cobrado ni comparar distintas monedas.
SELECT e.event_code, e.country_code,
       COUNT(t.ticket_id) AS cantidad_tickets,
       ROUND(AVG(t.mean_price)::NUMERIC, 2) AS precio_medio_registrado
FROM ticketup.ticket t
INNER JOIN ticketup.stg_scanned_tickets s ON t.ticket_id = s.ticket_id
INNER JOIN ticketup.ubicacion_evento u ON t.ubicacion_evento_id = u.ubicacion_evento_id
INNER JOIN ticketup.evento e ON u.event_code = e.event_code
GROUP BY e.event_code, e.country_code
ORDER BY precio_medio_registrado DESC NULLS LAST;
