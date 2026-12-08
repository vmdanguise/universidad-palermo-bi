-- =====================================================================
-- TicketUP - Clase 3 - Script 05: las mismas preguntas sobre el DATA WAREHOUSE
-- =====================================================================
SET search_path = dw;

-- @@ P1 DW - Eventos con mas tickets vendidos en 2024
SELECT e.codigo, e.nombre, o.nombre AS organizacion,
       SUM(f.vendido) AS tickets_vendidos, SUM(f.cantidad) AS tickets_emitidos
FROM fact_ticket f
JOIN dim_evento e       ON e.evento_key = f.evento_key
JOIN dim_organizacion o ON o.org_key    = f.org_key
JOIN dim_fecha d        ON d.fecha_key  = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY e.codigo, e.nombre, o.nombre
ORDER BY tickets_vendidos DESC
LIMIT 5;

-- @@ P2 DW - Entidad deportiva que convoco mas fans en 2024
SELECT o.nombre AS organizacion,
       SUM(f.asistio) AS asistentes,
       COUNT(DISTINCT f.cliente_key) FILTER (WHERE f.asistio = 1 AND NOT c.es_anonimo) AS fans_identificados
FROM fact_ticket f
JOIN dim_organizacion o ON o.org_key     = f.org_key
JOIN dim_cliente c      ON c.cliente_key = f.cliente_key
JOIN dim_fecha d        ON d.fecha_key   = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY o.nombre
ORDER BY asistentes DESC;

-- @@ P3a DW - Eventos y asistencia media por mes (2024)
SELECT d.anio_mes                                           AS mes,
       COUNT(DISTINCT f.evento_key)                          AS eventos,
       SUM(f.asistio)                                        AS asistentes,
       ROUND(SUM(f.asistio) * 1.0 / COUNT(DISTINCT f.evento_key), 1) AS asistencia_media_por_evento
FROM fact_ticket f
JOIN dim_fecha d ON d.fecha_key = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY d.anio_mes
ORDER BY eventos DESC, mes;

-- @@ P3b DW - Asistencia media anual (2024)
SELECT COUNT(DISTINCT f.evento_key)                                   AS eventos,
       SUM(f.asistio)                                                 AS asistentes_anio,
       ROUND(SUM(f.asistio) * 1.0 / COUNT(DISTINCT f.evento_key), 1)  AS asistencia_media_por_evento,
       ROUND(SUM(f.asistio) * 1.0 / COUNT(DISTINCT d.mes), 1)         AS asistencia_media_mensual
FROM fact_ticket f
JOIN dim_fecha d ON d.fecha_key = f.fecha_evento_key
WHERE d.anio = 2024;

-- @@ P4a DW - Top 10 de fans por equipo
SELECT * FROM (
    SELECT o.nombre AS equipo,
           ROW_NUMBER() OVER (PARTITION BY o.nombre
                              ORDER BY SUM(f.cantidad) DESC, SUM(f.monto_local) DESC) AS puesto,
           c.nombre_completo AS fan, SUM(f.cantidad) AS tickets, SUM(f.monto_local) AS monto_local
    FROM fact_ticket f
    JOIN dim_organizacion o ON o.org_key     = f.org_key
    JOIN dim_cliente c      ON c.cliente_key = f.cliente_key
    JOIN dim_fecha d        ON d.fecha_key   = f.fecha_evento_key
    WHERE d.anio = 2024 AND NOT c.es_anonimo
    GROUP BY o.nombre, c.cliente_key, c.nombre_completo
) r
WHERE puesto <= 10
ORDER BY equipo, puesto;

-- @@ P4b DW - Top 10 de fans de la ticketera
SELECT c.nombre_completo AS fan, SUM(f.cantidad) AS tickets, SUM(f.monto_usd) AS monto_usd
FROM fact_ticket f
JOIN dim_cliente c ON c.cliente_key = f.cliente_key
JOIN dim_fecha d   ON d.fecha_key   = f.fecha_evento_key
WHERE d.anio = 2024 AND NOT c.es_anonimo
GROUP BY c.cliente_key, c.nombre_completo
ORDER BY tickets DESC, monto_usd DESC
LIMIT 10;
