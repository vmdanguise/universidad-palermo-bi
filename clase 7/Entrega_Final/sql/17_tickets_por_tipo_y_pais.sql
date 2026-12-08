-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Pregunta adicional 5: tickets del CSV por tipo y país.
-- El original 17 no se conservó; se reemplaza por esta consulta exploratoria (solo lectura).
SELECT p.country_name AS pais,
       t.type AS tipo_ticket,
       COUNT(*) AS cantidad_tickets,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY p.country_name), 2) AS porcentaje_en_pais
FROM ticketup.ticket t
JOIN ticketup.stg_scanned_tickets s ON s.ticket_id = t.ticket_id
JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id = t.ubicacion_evento_id
JOIN ticketup.evento e ON e.event_code = u.event_code
JOIN ticketup.pais p ON p.country_code = e.country_code
GROUP BY p.country_name, t.type
ORDER BY p.country_name, cantidad_tickets DESC;
