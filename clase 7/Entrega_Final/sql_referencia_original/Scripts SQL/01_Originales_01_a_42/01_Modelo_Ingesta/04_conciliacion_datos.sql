-- TicketUP SA | Controles adicionales de conciliación
-- Ejecutar después de 01 -> importación CSV -> 02 -> 03.
-- No modifica ninguna tabla.

-- A. ¿Se preservaron todos los tickets de origen?
SELECT
    (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS filas_origen,
    (SELECT COUNT(*) FROM ticketup.ticket) AS filas_destino,
    (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets s
     LEFT JOIN ticketup.ticket t ON t.ticket_id = s.ticket_id
     WHERE t.ticket_id IS NULL) AS tickets_no_cargados;
-- Esperado: 100000 | 100000 | 0.

-- B. ¿Conservamos los 13 atributos de origen al reconstruir el dato?
-- dim_user='0' se interpreta provisionalmente como NULL en ticket.
SELECT COUNT(*) AS registros_con_diferencias
FROM ticketup.stg_scanned_tickets s
JOIN ticketup.ticket t ON t.ticket_id=s.ticket_id
JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id=t.ubicacion_evento_id
JOIN ticketup.evento e ON e.event_code=u.event_code
JOIN ticketup.pais p ON p.country_code=e.country_code
WHERE s.purchase_reference IS DISTINCT FROM t.purchase_reference
   OR s.type IS DISTINCT FROM t.type
   OR s.grandstand IS DISTINCT FROM u.grandstand
   OR s.sector IS DISTINCT FROM u.sector
   OR s.event_code IS DISTINCT FROM e.event_code
   OR s.event_type IS DISTINCT FROM e.event_type
   OR s.mean_price::NUMERIC(14,6) IS DISTINCT FROM t.mean_price
   OR s.country_name IS DISTINCT FROM p.country_name
   OR s.country_code IS DISTINCT FROM e.country_code
   OR s.sport_organization_code IS DISTINCT FROM e.sport_organization_code
   OR CASE WHEN BTRIM(s.dim_user) IN ('0','') OR s.dim_user IS NULL
           THEN NULL ELSE s.dim_user END IS DISTINCT FROM t.dim_user
   OR s.updated_at::TIMESTAMP(6) IS DISTINCT FROM t.updated_at;
-- Esperado: 0.

-- C. ¿Cuántos tickets hay por país?
SELECT p.country_name AS pais, COUNT(*) AS tickets
FROM ticketup.ticket t
JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id=t.ubicacion_evento_id
JOIN ticketup.evento e ON e.event_code=u.event_code
JOIN ticketup.pais p ON p.country_code=e.country_code
GROUP BY p.country_name ORDER BY p.country_name;
-- Esperado: Colombia 50537 | Mexico 49463.

-- D. ¿Cómo se distribuyen los registros por tipo de ticket?
SELECT type, COUNT(*) AS tickets
FROM ticketup.ticket
GROUP BY type ORDER BY tickets DESC;
-- Esperado: TICKET 57507, EVENT_COURTESY 19915,
-- SUBSCRIPTION 15629, OTHERS 5456, SUBSCRIPTION_COURTESY 1493.

-- E. ¿Cuántos registros quedaron sin usuario identificado?
SELECT COUNT(*) AS tickets_usuario_sin_identificar
FROM ticketup.ticket WHERE dim_user IS NULL;
-- Esperado: 5459. La columna dim_user en staging conserva el valor original.
