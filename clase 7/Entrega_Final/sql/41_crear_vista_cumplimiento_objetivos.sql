-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 4 | Pregunta 2 | Script 41
-- Vista convencional (no materializada) de cumplimiento de objetivos.
-- Expresiones de la hoja "V4 Vista BI V4"; columnas y orden según V5 (18 columnas).
-- LEFT JOIN: un objetivo sin ventas queda VENTAS_NO_DISPONIBLES con KPI NULL (V4-08).
CREATE OR REPLACE VIEW ticketup_bi.vw_cumplimiento_objetivos_mensuales AS
SELECT
    p.periodo_id,
    p.anio,
    p.numero_mes,
    p.nombre_mes,
    e.codigo_fuente AS entidad_deportiva,
    o.objetivo_tickets,
    o.objetivo_monto_ars,
    o.porcentaje_cumplimiento_estimado AS cumplimiento_estimado_analista_pct,
    v.tickets_vendidos,
    v.monto_vendido_ars,
    ROUND(100.0 * v.tickets_vendidos / NULLIF(o.objetivo_tickets, 0), 2) AS cumplimiento_real_tickets_pct,
    ROUND(100.0 * v.monto_vendido_ars / NULLIF(o.objetivo_monto_ars, 0), 2) AS cumplimiento_real_monto_pct,
    v.tickets_vendidos - o.objetivo_tickets AS brecha_tickets,
    v.monto_vendido_ars - o.objetivo_monto_ars AS brecha_monto_ars,
    ROUND(100.0 * v.tickets_vendidos / NULLIF(o.objetivo_tickets, 0), 2)
        - o.porcentaje_cumplimiento_estimado AS diferencia_vs_estimacion_pp,
    CASE WHEN v.venta_mensual_id IS NULL THEN 'VENTAS_NO_DISPONIBLES'
         ELSE 'VENTAS_DISPONIBLES' END AS estado_datos_ventas,
    o.origen_dato AS origen_objetivo,
    v.origen_dato AS origen_venta
FROM ticketup_bi.fact_objetivo_mensual o
JOIN ticketup_bi.dim_periodo p ON p.periodo_id = o.periodo_id
JOIN ticketup_bi.dim_entidad_deportiva e ON e.entidad_id = o.entidad_id
LEFT JOIN ticketup_bi.fact_venta_mensual v
       ON v.periodo_id = o.periodo_id AND v.entidad_id = o.entidad_id;

SELECT periodo_id, entidad_deportiva, cumplimiento_real_tickets_pct, cumplimiento_real_monto_pct,
       brecha_tickets, brecha_monto_ars, diferencia_vs_estimacion_pp
FROM ticketup_bi.vw_cumplimiento_objetivos_mensuales
ORDER BY periodo_id, entidad_deportiva;
-- Esperado (ej.): 202501 ATS 87.00 | 89.17 | -130 | -1300000 | 2.00; 202503 ATS 108.46 | 109.33 | 110.
