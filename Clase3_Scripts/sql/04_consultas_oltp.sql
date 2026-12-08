-- =====================================================================
-- TicketUP - Clase 3 - Script 04: preguntas sobre el modelo TRANSACCIONAL
-- =====================================================================
SET search_path = oltp;

-- @@ P1 OLTP - Eventos con mas tickets vendidos en 2024
SELECT e.event_code, e.nombre, o.nombre AS organizacion,
       COUNT(*) FILTER (WHERE NOT tt.es_cortesia) AS tickets_vendidos,
       COUNT(*)                                   AS tickets_emitidos
FROM ticket t
JOIN tipo_ticket  tt ON tt.type = t.type
JOIN evento       e  ON e.event_code = t.event_code
JOIN organizacion o  ON o.sport_organization_code = e.organizacion_code
WHERE t.estado <> 'anulado'
  AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
GROUP BY e.event_code, e.nombre, o.nombre
ORDER BY tickets_vendidos DESC
LIMIT 5;

-- @@ P2 OLTP - Entidad deportiva que convoco mas fans en 2024
SELECT o.nombre AS organizacion,
       COUNT(DISTINCT te.ticket_id)                       AS asistentes,
       COUNT(DISTINCT c.dim_user) FILTER (WHERE c.dim_user <> 0) AS fans_identificados
FROM ticket_escaneado te
JOIN ticket       t ON t.ticket_id = te.ticket_id
JOIN compra       c ON c.purchase_reference = t.purchase_reference
JOIN evento       e ON e.event_code = t.event_code
JOIN organizacion o ON o.sport_organization_code = e.organizacion_code
WHERE te.resultado = 'OK'
  AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
GROUP BY o.nombre
ORDER BY asistentes DESC;

-- @@ P3a OLTP - Eventos y asistencia media por mes (2024)
WITH asistencia AS (
    SELECT e.event_code, e.fecha_hora,
           (SELECT COUNT(*) FROM ticket_escaneado te
            JOIN ticket t ON t.ticket_id = te.ticket_id
            WHERE t.event_code = e.event_code AND te.resultado = 'OK') AS asistentes
    FROM evento e
    WHERE e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
)
SELECT to_char(fecha_hora, 'YYYY-MM')   AS mes,
       COUNT(*)                         AS eventos,
       SUM(asistentes)                  AS asistentes,
       ROUND(AVG(asistentes), 1)        AS asistencia_media_por_evento
FROM asistencia
GROUP BY to_char(fecha_hora, 'YYYY-MM')
ORDER BY eventos DESC, mes;

-- @@ P3b OLTP - Asistencia media anual (2024)
WITH asistencia AS (
    SELECT e.event_code, to_char(e.fecha_hora, 'YYYY-MM') AS mes,
           (SELECT COUNT(*) FROM ticket_escaneado te
            JOIN ticket t ON t.ticket_id = te.ticket_id
            WHERE t.event_code = e.event_code AND te.resultado = 'OK') AS asistentes
    FROM evento e
    WHERE e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
)
SELECT COUNT(*)                                       AS eventos,
       SUM(asistentes)                                AS asistentes_anio,
       ROUND(AVG(asistentes), 1)                      AS asistencia_media_por_evento,
       ROUND(SUM(asistentes) * 1.0 / COUNT(DISTINCT mes), 1) AS asistencia_media_mensual
FROM asistencia;

-- @@ P4a OLTP - Top 10 de fans por equipo (tickets y monto en moneda local)
WITH por_fan AS (
    SELECT o.nombre AS equipo, u.dim_user, u.nombre || ' ' || u.apellido AS fan,
           COUNT(*)           AS tickets,
           SUM(t.mean_price)  AS monto_local
    FROM ticket t
    JOIN compra       c ON c.purchase_reference = t.purchase_reference
    JOIN usuario      u ON u.dim_user = c.dim_user
    JOIN evento       e ON e.event_code = t.event_code
    JOIN organizacion o ON o.sport_organization_code = e.organizacion_code
    WHERE t.estado <> 'anulado' AND u.dim_user <> 0
      AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
    GROUP BY o.nombre, u.dim_user, u.nombre, u.apellido
),
ranking AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY equipo
                                 ORDER BY tickets DESC, monto_local DESC) AS puesto
    FROM por_fan
)
SELECT equipo, puesto, fan, tickets, monto_local
FROM ranking
WHERE puesto <= 10
ORDER BY equipo, puesto;

-- @@ P4b OLTP - Top 10 de fans de la ticketera (monto llevado a USD)
SELECT u.nombre || ' ' || u.apellido               AS fan,
       COUNT(*)                                    AS tickets,
       SUM(ROUND(t.mean_price / tc.unidades_por_usd, 2)) AS monto_usd
FROM ticket t
JOIN compra       c  ON c.purchase_reference = t.purchase_reference
JOIN usuario      u  ON u.dim_user = c.dim_user
JOIN evento       e  ON e.event_code = t.event_code
JOIN organizacion o  ON o.sport_organization_code = e.organizacion_code
JOIN pais         p  ON p.country_code = o.country_code
JOIN tipo_cambio  tc ON tc.moneda = p.moneda
                    AND tc.anio   = EXTRACT(YEAR  FROM c.fecha_compra)
                    AND tc.mes    = EXTRACT(MONTH FROM c.fecha_compra)
WHERE t.estado <> 'anulado' AND u.dim_user <> 0
  AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
GROUP BY u.dim_user, u.nombre, u.apellido
ORDER BY tickets DESC, monto_usd DESC
LIMIT 10;
