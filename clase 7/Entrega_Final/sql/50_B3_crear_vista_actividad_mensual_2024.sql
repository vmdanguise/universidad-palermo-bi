-- [RECONSTRUIDO 06/12/2026] TicketUP SA | TP Final BI | Script 50 - Bloque 3
-- Vista mensual (12 filas) que separa dos universos:
--   * eventos organizados: fecha_evento en 2024 y origen_fecha SIMULADO (15 en el año);
--   * actividad de acceso: registros de vw_asistencia_2024 (6 eventos, 20 intentos).
-- Mes sin accesos: promedio NULL (sin observación), no cero.
-- Columnas y orden según el inventario V5 (11 columnas). Se valida con 50_B4.
CREATE OR REPLACE VIEW ticketup_bi.vw_actividad_mensual_2024 AS
WITH calendario AS (
    SELECT gs::date AS mes FROM generate_series(DATE '2024-01-01', DATE '2024-12-01', INTERVAL '1 month') AS gs
), eventos AS (
    SELECT EXTRACT(MONTH FROM fecha_evento)::integer AS numero_mes,
           COUNT(DISTINCT event_code) AS eventos_organizados
    FROM ticketup.evento
    WHERE fecha_evento >= DATE '2024-01-01'
      AND fecha_evento <  DATE '2025-01-01'
      AND origen_fecha = 'SIMULADO'
    GROUP BY 1
), accesos AS (
    SELECT numero_mes,
           COUNT(DISTINCT evento) AS eventos_con_accesos,
           COUNT(*) AS intentos_acceso,
           SUM(ingreso_permitido) AS ingresos_permitidos,
           SUM(acceso_denegado) AS accesos_denegados,
           COUNT(DISTINCT asistente_dim_user) FILTER (WHERE ingreso_permitido = 1) AS asistentes_unicos_mes
    FROM ticketup_bi.vw_asistencia_2024
    GROUP BY numero_mes
)
SELECT
    (EXTRACT(YEAR FROM c.mes) * 100 + EXTRACT(MONTH FROM c.mes))::integer AS periodo_id,
    EXTRACT(YEAR FROM c.mes)::integer AS anio_evento,
    EXTRACT(MONTH FROM c.mes)::integer AS numero_mes,
    CASE EXTRACT(MONTH FROM c.mes)::integer
        WHEN 1 THEN 'Enero' WHEN 2 THEN 'Febrero' WHEN 3 THEN 'Marzo'
        WHEN 4 THEN 'Abril' WHEN 5 THEN 'Mayo' WHEN 6 THEN 'Junio'
        WHEN 7 THEN 'Julio' WHEN 8 THEN 'Agosto' WHEN 9 THEN 'Septiembre'
        WHEN 10 THEN 'Octubre' WHEN 11 THEN 'Noviembre' WHEN 12 THEN 'Diciembre'
    END AS nombre_mes,
    COALESCE(ev.eventos_organizados, 0)::bigint AS eventos_organizados,
    COALESCE(ac.eventos_con_accesos, 0)::bigint AS eventos_con_accesos,
    COALESCE(ac.intentos_acceso, 0)::bigint AS intentos_acceso,
    COALESCE(ac.ingresos_permitidos, 0)::bigint AS ingresos_permitidos,
    COALESCE(ac.accesos_denegados, 0)::bigint AS accesos_denegados,
    COALESCE(ac.asistentes_unicos_mes, 0)::bigint AS asistentes_unicos_mes,
    ROUND(ac.ingresos_permitidos::numeric / NULLIF(ac.eventos_con_accesos, 0), 2)
        AS promedio_ingresos_por_evento_con_accesos
FROM calendario AS c
LEFT JOIN eventos AS ev ON ev.numero_mes = EXTRACT(MONTH FROM c.mes)::integer
LEFT JOIN accesos AS ac ON ac.numero_mes = EXTRACT(MONTH FROM c.mes)::integer;
