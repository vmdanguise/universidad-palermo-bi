-- =====================================================================
-- TicketUP - TP Final - Script 08: capa semantica para la herramienta BI
-- Power BI importa las tablas del esquema dw (modelo constelacion) y
-- estas vistas planas sirven para Metabase / Excel / consultas ad hoc.
-- Requiere 05, 06 y 07 (v_cumplimiento_objetivo).
-- =====================================================================
SET search_path = dw;

-- Ventas y asistencia a nivel ticket con todos los atributos de filtro
CREATE OR REPLACE VIEW v_bi_ventas AS
SELECT f.ticket_id,
       fe.fecha        AS fecha_evento,
       fe.anio, fe.semestre, fe.trimestre, fe.mes, fe.nombre_mes, fe.anio_mes,
       fc.fecha        AS fecha_compra,
       fc.anio_mes     AS anio_mes_compra,
       o.codigo_org, o.nombre AS club, o.pais, o.moneda,
       e.codigo AS evento_codigo, e.nombre AS evento, e.disciplina AS tipo_evento,
       e.rama, e.temporada, e.rival, e.es_clasico,
       u.tribuna, u.sector, u.categoria,
       c.nombre_completo AS cliente, c.rango_etario, c.es_anonimo,
       t.tipo AS tipo_ticket, t.es_abono, t.es_cortesia,
       ca.canal, ca.grupo AS grupo_canal,
       f.cantidad, f.vendido, f.cortesia, f.asistio, f.monto_local, f.monto_usd
FROM fact_ticket f
JOIN dim_fecha        fe ON fe.fecha_key     = f.fecha_evento_key
JOIN dim_fecha        fc ON fc.fecha_key     = f.fecha_compra_key
JOIN dim_organizacion o  ON o.org_key        = f.org_key
JOIN dim_evento       e  ON e.evento_key     = f.evento_key
JOIN dim_ubicacion    u  ON u.ubicacion_key  = f.ubicacion_key
JOIN dim_cliente      c  ON c.cliente_key    = f.cliente_key
JOIN dim_tipo_ticket  t  ON t.tipo_key       = f.tipo_key
JOIN dim_canal        ca ON ca.canal_key     = f.canal_key;

-- Un registro por evento (asistencia, ocupacion, recaudacion)
CREATE OR REPLACE VIEW v_bi_eventos AS
SELECT e.codigo AS evento_codigo, e.nombre AS evento, e.disciplina AS tipo_evento,
       e.rama, e.temporada, e.es_clasico, e.estado,
       o.nombre AS club, o.pais,
       d.fecha, d.anio, d.mes, d.nombre_mes, d.anio_mes, d.nombre_dia, d.es_fin_semana,
       fe.realizado, fe.capacidad, fe.tickets_emitidos, fe.tickets_vendidos, fe.cortesias,
       fe.asistentes, fe.fans_distintos,
       ROUND(100.0 * fe.asistentes / fe.capacidad, 1) AS pct_ocupacion,
       fe.recaudacion_local, fe.recaudacion_usd
FROM fact_evento fe
JOIN dim_evento       e ON e.evento_key = fe.evento_key
JOIN dim_organizacion o ON o.org_key    = fe.org_key
JOIN dim_fecha        d ON d.fecha_key  = fe.fecha_evento_key;

-- Ranking de fidelidad por club (para la pagina "Fans")
CREATE OR REPLACE VIEW v_bi_fans AS
SELECT o.nombre AS club, d.anio, c.nombre_completo AS fan, c.pais,
       SUM(f.cantidad)  AS tickets,
       SUM(f.asistio)   AS asistencias,
       SUM(f.monto_local) AS monto_local,
       SUM(f.monto_usd) AS monto_usd,
       RANK() OVER (PARTITION BY o.org_key, d.anio
                    ORDER BY SUM(f.cantidad) DESC, SUM(f.monto_local) DESC) AS puesto_club
FROM fact_ticket f
JOIN dim_organizacion o ON o.org_key     = f.org_key
JOIN dim_cliente      c ON c.cliente_key = f.cliente_key
JOIN dim_fecha        d ON d.fecha_key   = f.fecha_evento_key
WHERE NOT c.es_anonimo
GROUP BY o.org_key, o.nombre, d.anio, c.cliente_key, c.nombre_completo, c.pais;

-- Objetivo vs. real por club y mes, con una fecha (1er dia del mes) para
-- que el filtro de periodo del tablero aplique tambien a los objetivos
CREATE OR REPLACE VIEW v_bi_objetivos AS
SELECT make_date(anio, mes, 1) AS mes_inicio,
       anio, mes, nombre_mes, anio_mes, trimestre, semestre,
       club, disciplina AS tipo_evento, pais, moneda,
       tickets_objetivo, tickets_reales,
       monto_objetivo_local, monto_real_local,
       monto_objetivo_usd, monto_real_usd,
       pct_cumplimiento_estimado
FROM v_cumplimiento_objetivo;

-- Control: las vistas devuelven filas
SELECT 'v_bi_ventas' AS vista, COUNT(*) AS filas FROM v_bi_ventas
UNION ALL SELECT 'v_bi_eventos', COUNT(*) FROM v_bi_eventos
UNION ALL SELECT 'v_bi_fans', COUNT(*) FROM v_bi_fans
UNION ALL SELECT 'v_cumplimiento_objetivo', COUNT(*) FROM v_cumplimiento_objetivo
UNION ALL SELECT 'v_bi_objetivos', COUNT(*) FROM v_bi_objetivos;
