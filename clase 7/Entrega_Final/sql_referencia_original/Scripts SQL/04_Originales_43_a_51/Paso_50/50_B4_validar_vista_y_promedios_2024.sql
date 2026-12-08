-- TicketUP SA | Script 50 - Bloque 4
-- Validacion mensual y anual despues de crear la vista.
-- Ejecutar las consultas por separado en Supabase para ver ambas tablas de resultados.

-- B4.1: detalle de los 12 meses
SELECT
    periodo_id,
    nombre_mes,
    eventos_organizados,
    eventos_con_accesos,
    intentos_acceso,
    ingresos_permitidos,
    accesos_denegados,
    asistentes_unicos_mes,
    promedio_ingresos_por_evento_con_accesos
FROM ticketup_bi.vw_actividad_mensual_2024
ORDER BY numero_mes;

-- B4.2: totales y promedios anuales
-- NO SUMAR asistentes_unicos_mes: medir personas distintas globalmente.
SELECT
    SUM(eventos_organizados) AS eventos_organizados_2024,
    SUM(eventos_con_accesos) AS eventos_con_accesos_2024,
    SUM(intentos_acceso) AS intentos_acceso_2024,
    SUM(ingresos_permitidos) AS ingresos_permitidos_2024,
    SUM(accesos_denegados) AS accesos_denegados_2024,
    (
        SELECT COUNT(DISTINCT asistente_dim_user)
        FROM ticketup_bi.vw_asistencia_2024
        WHERE resultado = 'PERMITIDO'
    ) AS asistentes_unicos_2024,
    ROUND(
        SUM(ingresos_permitidos)::numeric / NULLIF(SUM(eventos_con_accesos), 0), 2
    ) AS media_ingresos_por_evento_con_registros_2024,
    ROUND(
        SUM(ingresos_permitidos)::numeric / 12, 2
    ) AS promedio_mensual_ingresos_calendario_2024
FROM ticketup_bi.vw_actividad_mensual_2024;

-- Referencias previamente observadas: 15 eventos organizados (origen_fecha SIMULADO),
-- 6 eventos con accesos, 20 intentos, 19 ingresos permitidos, 1 denegado,
-- 11 asistentes unicos permitidos. Promedio por evento con acceso: 19/6 = 3.17;
-- promedio mensual de ingresos para los 12 meses calendario: 19/12 = 1.58.
-- Esas dos medias tienen denominadores distintos: NO llamarlas indistintamente "asistencia media".
