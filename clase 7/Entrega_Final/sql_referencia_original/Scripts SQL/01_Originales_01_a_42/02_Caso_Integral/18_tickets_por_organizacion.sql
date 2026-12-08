-- TicketUP SA | Pregunta adicional 6: tickets por organización deportiva.
SELECT o.sport_organization_code AS organizacion,
       COUNT(t.ticket_id) AS cantidad_tickets,
       ROUND(COUNT(t.ticket_id) * 100.0 / SUM(COUNT(t.ticket_id)) OVER (), 2) AS porcentaje_total
FROM ticketup.ticket t
INNER JOIN ticketup.stg_scanned_tickets s ON t.ticket_id = s.ticket_id
INNER JOIN ticketup.ubicacion_evento u ON t.ubicacion_evento_id = u.ubicacion_evento_id
INNER JOIN ticketup.evento e ON u.event_code = e.event_code
INNER JOIN ticketup.organizacion_deportiva o ON e.sport_organization_code = o.sport_organization_code
GROUP BY o.sport_organization_code
ORDER BY cantidad_tickets DESC;
