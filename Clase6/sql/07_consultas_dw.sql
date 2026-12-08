-- =====================================================================
-- TicketUP - TP Final - Script 07: consultas sobre el modelo ANALITICO
-- Punto 1.b del enunciado (ventas, asistencia, fidelidad y objetivos)
-- y KPIs del punto 4. Requiere 05 y 06.
-- =====================================================================
SET search_path = dw;

-- ---------------------------------------------------------------------
-- A1. ¿Que eventos vendieron mas tickets durante 2024?
--     Vendido = tipo que genera ingreso (TICKET / SUBSCRIPTION), no anulado.
-- ---------------------------------------------------------------------
SELECT e.codigo, e.nombre, e.disciplina, o.nombre AS club,
       SUM(f.vendido)  AS tickets_vendidos,
       SUM(f.cantidad) AS tickets_emitidos,
       SUM(f.monto_usd) AS recaudacion_usd
FROM fact_ticket f
JOIN dim_evento e       ON e.evento_key = f.evento_key
JOIN dim_organizacion o ON o.org_key    = f.org_key
JOIN dim_fecha d        ON d.fecha_key  = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY e.codigo, e.nombre, e.disciplina, o.nombre
ORDER BY tickets_vendidos DESC, recaudacion_usd DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- A2. ¿Que entidad / club convoco a mas fans durante 2024?
--     Convocar = asistencia real (escaneo OK). Se informa ademas la cantidad
--     de fans identificados distintos y la ocupacion media.
-- ---------------------------------------------------------------------
SELECT o.nombre AS club, o.disciplina, o.pais,
       SUM(fe.realizado)                                       AS eventos,
       SUM(fe.asistentes)                                      AS asistentes,
       ROUND(SUM(fe.asistentes) * 1.0 / SUM(fe.realizado), 1)  AS asistentes_por_evento,
       ROUND(100.0 * SUM(fe.asistentes) / SUM(fe.capacidad), 1) AS pct_ocupacion,
       fans.fans_distintos
FROM fact_evento fe
JOIN dim_organizacion o ON o.org_key   = fe.org_key
JOIN dim_fecha d        ON d.fecha_key = fe.fecha_evento_key
JOIN LATERAL (SELECT COUNT(DISTINCT f.cliente_key) AS fans_distintos
              FROM fact_ticket f
              JOIN dim_cliente c ON c.cliente_key = f.cliente_key
              JOIN dim_fecha d2  ON d2.fecha_key  = f.fecha_evento_key
              WHERE f.org_key = o.org_key AND f.asistio = 1 AND NOT c.es_anonimo AND d2.anio = 2024) fans ON true
WHERE d.anio = 2024 AND fe.realizado = 1
GROUP BY o.org_key, o.nombre, o.disciplina, o.pais, fans.fans_distintos
ORDER BY asistentes DESC;

-- ---------------------------------------------------------------------
-- A3. ¿Que mes tuvo mas eventos organizados? Asistencia media mensual y anual.
--     Se usa fact_evento (grano evento): COUNT de eventos sin DISTINCT.
-- ---------------------------------------------------------------------
-- A3.a Por mes
SELECT d.anio_mes, d.nombre_mes,
       SUM(fe.realizado)                                       AS eventos,
       SUM(fe.asistentes)                                      AS asistentes,
       ROUND(SUM(fe.asistentes) * 1.0 / SUM(fe.realizado), 1)  AS asistencia_media_por_evento
FROM fact_evento fe
JOIN dim_fecha d ON d.fecha_key = fe.fecha_evento_key
WHERE d.anio = 2024 AND fe.realizado = 1
GROUP BY d.anio_mes, d.nombre_mes
ORDER BY eventos DESC, asistentes DESC;

-- A3.b Anual
SELECT d.anio,
       SUM(fe.realizado)                                                AS eventos,
       COUNT(DISTINCT d.mes)                                            AS meses_con_eventos,
       SUM(fe.asistentes)                                               AS asistentes_anio,
       ROUND(SUM(fe.asistentes) * 1.0 / SUM(fe.realizado), 1)           AS asistencia_media_por_evento,
       ROUND(SUM(fe.asistentes) * 1.0 / COUNT(DISTINCT d.mes), 1)       AS asistencia_media_mensual
FROM fact_evento fe
JOIN dim_fecha d ON d.fecha_key = fe.fecha_evento_key
WHERE d.anio = 2024 AND fe.realizado = 1
GROUP BY d.anio;

-- ---------------------------------------------------------------------
-- A4. Fans mas fieles: top 10 por equipo y top 10 de la ticketera
--     Criterio: tickets comprados (vigentes, con o sin cargo) y, como desempate,
--     monto invertido. Por equipo en moneda local; ticketera en USD.
-- ---------------------------------------------------------------------
-- A4.a Top 10 por equipo
SELECT club, puesto, fan, tickets, monto_local, moneda
FROM (
    SELECT o.nombre AS club, o.moneda, c.nombre_completo AS fan,
           SUM(f.cantidad) AS tickets, SUM(f.monto_local) AS monto_local,
           ROW_NUMBER() OVER (PARTITION BY o.org_key
                              ORDER BY SUM(f.cantidad) DESC, SUM(f.monto_local) DESC) AS puesto
    FROM fact_ticket f
    JOIN dim_organizacion o ON o.org_key     = f.org_key
    JOIN dim_cliente c      ON c.cliente_key = f.cliente_key
    JOIN dim_fecha d        ON d.fecha_key   = f.fecha_evento_key
    WHERE d.anio = 2024 AND NOT c.es_anonimo
    GROUP BY o.org_key, o.nombre, o.moneda, c.cliente_key, c.nombre_completo
) r
WHERE puesto <= 10
ORDER BY club, puesto;

-- A4.b Top 10 de la ticketera (por cantidad de tickets)
SELECT RANK() OVER (ORDER BY SUM(f.cantidad) DESC, SUM(f.monto_usd) DESC) AS puesto,
       c.nombre_completo AS fan, c.pais,
       SUM(f.cantidad)  AS tickets,
       SUM(f.monto_usd) AS monto_usd,
       COUNT(DISTINCT f.evento_key) AS eventos,
       string_agg(DISTINCT o.codigo_org, ', ') AS clubes
FROM fact_ticket f
JOIN dim_cliente c      ON c.cliente_key = f.cliente_key
JOIN dim_organizacion o ON o.org_key     = f.org_key
JOIN dim_fecha d        ON d.fecha_key   = f.fecha_evento_key
WHERE d.anio = 2024 AND NOT c.es_anonimo
GROUP BY c.cliente_key, c.nombre_completo, c.pais
ORDER BY tickets DESC, monto_usd DESC
LIMIT 10;

-- A4.c Top 10 de la ticketera (por monto invertido en USD)
SELECT RANK() OVER (ORDER BY SUM(f.monto_usd) DESC) AS puesto,
       c.nombre_completo AS fan, c.pais,
       SUM(f.monto_usd) AS monto_usd, SUM(f.cantidad) AS tickets
FROM fact_ticket f
JOIN dim_cliente c ON c.cliente_key = f.cliente_key
JOIN dim_fecha d   ON d.fecha_key   = f.fecha_evento_key
WHERE d.anio = 2024 AND NOT c.es_anonimo
GROUP BY c.cliente_key, c.nombre_completo, c.pais
ORDER BY monto_usd DESC
LIMIT 10;

-- =====================================================================
-- Objetivos y KPIs (drill-across: venta real vs. objetivo por club y mes)
-- Regla: el mes de la venta es el de la COMPRA (el objetivo es comercial).
-- Patron: se agrega cada hecho al grano comun (club x mes) y despues se unen.
-- La vista v_cumplimiento_objetivo resuelve el calculo "on-the-fly".
-- =====================================================================
CREATE OR REPLACE VIEW v_cumplimiento_objetivo AS
WITH real AS (
    SELECT f.org_key, d.mes_key,
           SUM(f.vendido)     AS tickets_reales,
           SUM(f.monto_local) AS monto_real_local,
           SUM(f.monto_usd)   AS monto_real_usd
    FROM fact_ticket f
    JOIN dim_fecha d ON d.fecha_key = f.fecha_compra_key
    GROUP BY f.org_key, d.mes_key
)
SELECT o.org_key, o.codigo_org, o.nombre AS club, o.disciplina, o.pais, o.moneda,
       m.mes_key, m.anio, m.mes, m.nombre_mes, m.anio_mes, m.trimestre, m.semestre,
       ob.tickets_objetivo,
       COALESCE(r.tickets_reales, 0)                                         AS tickets_reales,
       ROUND(100.0 * COALESCE(r.tickets_reales, 0) / NULLIF(ob.tickets_objetivo, 0), 1)  AS pct_cumpl_tickets,
       ob.monto_objetivo_local,
       COALESCE(r.monto_real_local, 0)                                       AS monto_real_local,
       ROUND(100.0 * COALESCE(r.monto_real_local, 0) / NULLIF(ob.monto_objetivo_local, 0), 1) AS pct_cumpl_monto,
       ob.monto_objetivo_usd,
       COALESCE(r.monto_real_usd, 0)                                         AS monto_real_usd,
       ob.pct_cumplimiento_estimado
FROM fact_objetivo_venta ob
JOIN dim_organizacion o ON o.org_key = ob.org_key
JOIN dim_mes m          ON m.mes_key = ob.mes_key
LEFT JOIN real r        ON r.org_key = ob.org_key AND r.mes_key = ob.mes_key;

-- K1. Cumplimiento mensual por club (muestra: 2do semestre 2024, futbol de Colombia)
SELECT club, anio_mes, tickets_objetivo, tickets_reales, pct_cumpl_tickets,
       monto_objetivo_local, monto_real_local, pct_cumpl_monto, pct_cumplimiento_estimado,
       CASE WHEN pct_cumpl_monto >= 100 THEN 'Cumplido'
            WHEN pct_cumpl_monto >= 80  THEN 'En riesgo'
            ELSE 'No cumplido' END AS semaforo
FROM v_cumplimiento_objetivo
WHERE anio = 2024 AND semestre = 2 AND disciplina = 'Futbol' AND pais = 'Colombia'
ORDER BY club, anio_mes;

-- K2. Cumplimiento anual 2024 por club (roll-up del mes al anio)
SELECT club, disciplina, moneda,
       SUM(tickets_objetivo)                                                  AS tickets_objetivo,
       SUM(tickets_reales)                                                    AS tickets_reales,
       ROUND(100.0 * SUM(tickets_reales) / SUM(tickets_objetivo), 1)          AS pct_cumpl_tickets,
       SUM(monto_objetivo_local)                                              AS monto_objetivo_local,
       SUM(monto_real_local)                                                  AS monto_real_local,
       ROUND(100.0 * SUM(monto_real_local) / SUM(monto_objetivo_local), 1)    AS pct_cumpl_monto,
       COUNT(*) FILTER (WHERE pct_cumpl_monto >= 100)                         AS meses_cumplidos,
       COUNT(*)                                                               AS meses_con_objetivo
FROM v_cumplimiento_objetivo
WHERE anio = 2024
GROUP BY club, disciplina, moneda
ORDER BY pct_cumpl_monto DESC;

-- K3. Cumplimiento por trimestre y pais en USD (monedas comparables)
SELECT pais, anio, trimestre,
       SUM(monto_objetivo_usd)                                             AS objetivo_usd,
       SUM(monto_real_usd)                                                 AS real_usd,
       ROUND(100.0 * SUM(monto_real_usd) / SUM(monto_objetivo_usd), 1)     AS pct_cumpl_usd
FROM v_cumplimiento_objetivo
WHERE anio = 2024
GROUP BY ROLLUP (pais), anio, trimestre
ORDER BY anio, trimestre, pais NULLS LAST;

-- K4. Precision de la estimacion del analista vs. el cumplimiento real
SELECT club,
       ROUND(AVG(pct_cumplimiento_estimado), 1)                        AS estimado_medio,
       ROUND(AVG(pct_cumpl_tickets), 1)                                AS real_medio,
       ROUND(AVG(abs(pct_cumplimiento_estimado - pct_cumpl_tickets)), 1) AS error_absoluto_medio_pp
FROM v_cumplimiento_objetivo
WHERE anio = 2024
GROUP BY club
ORDER BY error_absoluto_medio_pp DESC;

-- ---------------------------------------------------------------------
-- K5. Tablero de KPIs generales 2024 por club (ocupacion, no-show,
--     ticket medio, % cortesias, venta digital, merchandising por asistente)
-- ---------------------------------------------------------------------
WITH t AS (
    SELECT f.org_key,
           SUM(f.cantidad) AS emitidos, SUM(f.vendido) AS vendidos, SUM(f.cortesia) AS cortesias,
           SUM(f.asistio) AS asistentes, SUM(f.monto_usd) AS recaudacion_usd,
           SUM(f.vendido) FILTER (WHERE ca.grupo = 'DIGITAL') AS vendidos_digital
    FROM fact_ticket f
    JOIN dim_fecha d ON d.fecha_key = f.fecha_evento_key
    JOIN dim_evento e ON e.evento_key = f.evento_key
    JOIN dim_canal ca ON ca.canal_key = f.canal_key
    WHERE d.anio = 2024 AND e.estado = 'finalizado'
    GROUP BY f.org_key
), cap AS (
    SELECT fe.org_key, SUM(fe.capacidad) AS capacidad
    FROM fact_evento fe JOIN dim_fecha d ON d.fecha_key = fe.fecha_evento_key
    WHERE d.anio = 2024 AND fe.realizado = 1
    GROUP BY fe.org_key
), m AS (
    SELECT v.org_key, SUM(v.monto_usd) AS merch_usd
    FROM fact_venta_producto v JOIN dim_fecha d ON d.fecha_key = v.fecha_compra_key
    WHERE d.anio = 2024
    GROUP BY v.org_key
)
SELECT o.nombre AS club, o.disciplina,
       ROUND(100.0 * t.emitidos / cap.capacidad, 1)                AS pct_ocupacion_vendida,
       ROUND(100.0 * (t.emitidos - t.asistentes) / t.emitidos, 1)  AS pct_no_show,
       ROUND(t.recaudacion_usd / NULLIF(t.vendidos, 0), 2)         AS ticket_medio_usd,
       ROUND(100.0 * t.cortesias / t.emitidos, 1)                  AS pct_cortesias,
       ROUND(100.0 * t.vendidos_digital / NULLIF(t.vendidos, 0), 1) AS pct_venta_digital,
       ROUND(COALESCE(m.merch_usd, 0) / NULLIF(t.asistentes, 0), 2) AS merch_usd_por_asistente
FROM t
JOIN dim_organizacion o ON o.org_key = t.org_key
JOIN cap ON cap.org_key = t.org_key
LEFT JOIN m ON m.org_key = t.org_key
ORDER BY pct_ocupacion_vendida DESC;

-- =====================================================================
-- Operaciones OLAP en SQL (las mismas se muestran en el dashboard)
-- =====================================================================
-- Slice: un solo corte (disciplina = Futbol) | Dice: subcubo pais x temporada x categoria
SELECT o.pais, e.temporada, u.categoria, SUM(f.vendido) AS vendidos, SUM(f.monto_usd) AS usd
FROM fact_ticket f
JOIN dim_organizacion o ON o.org_key = f.org_key
JOIN dim_evento e       ON e.evento_key = f.evento_key
JOIN dim_ubicacion u    ON u.ubicacion_key = f.ubicacion_key
WHERE e.disciplina = 'Futbol'                                   -- slice
  AND e.temporada IN ('2024-I', '2024-II')                      -- dice
  AND u.categoria IN ('PLATEA', 'PALCO')                        -- dice
GROUP BY o.pais, e.temporada, u.categoria
ORDER BY o.pais, e.temporada, u.categoria;

-- Pivoting: disciplina en filas, trimestres en columnas (asistentes 2024)
SELECT e.disciplina,
       SUM(f.asistio) FILTER (WHERE d.trimestre = 1) AS "T1",
       SUM(f.asistio) FILTER (WHERE d.trimestre = 2) AS "T2",
       SUM(f.asistio) FILTER (WHERE d.trimestre = 3) AS "T3",
       SUM(f.asistio) FILTER (WHERE d.trimestre = 4) AS "T4",
       SUM(f.asistio)                                AS total
FROM fact_ticket f
JOIN dim_evento e ON e.evento_key = f.evento_key
JOIN dim_fecha d  ON d.fecha_key  = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY e.disciplina
ORDER BY total DESC;

-- Roll-up / drill-down sobre la jerarquia de tiempo: anio > semestre > mes
SELECT d.anio, d.semestre, d.nombre_mes, d.mes,
       SUM(f.monto_usd) AS recaudacion_usd,
       GROUPING(d.semestre, d.mes) AS nivel     -- 0 = mes, 1 = semestre, 3 = anio
FROM fact_ticket f
JOIN dim_fecha d ON d.fecha_key = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY d.anio, ROLLUP (d.semestre, (d.mes, d.nombre_mes))
ORDER BY d.anio, d.semestre NULLS LAST, d.mes NULLS LAST;
