-- TicketUP SA | Clase 3 | Pregunta 3 | Script 27
-- Mes con mayor cantidad de eventos en 2024 y asistencia media por evento, por mes.
-- Fuente: escenario simulado DEMO_BI_C3_ASI_ (script 24 corregido).
-- Definiciones:
-- * Evento organizado: fecha_evento de 2024 y código del escenario de asistencia.
-- * Asistencia: tickets distintos con al menos un ingreso PERMITIDO asociado al evento.
-- * Media mensual: asistencias totales / eventos organizados en ese mes.
-- * Mes sin eventos: 0 eventos, 0 asistencias, media NULL (no se divide por 0).
-- Los valores NO representan la operación real de TicketUP SA.

WITH calendario AS (
    SELECT gs::date AS mes
    FROM generate_series(DATE '2024-01-01', DATE '2024-12-01', INTERVAL '1 month') AS gs
),
asistencia_eventos AS (
    SELECT
        e.event_code,
        date_trunc('month', e.fecha_evento)::date AS mes,
        COUNT(DISTINCT a.ticket_id) FILTER (
            WHERE a.resultado = 'PERMITIDO'
              AND a.origen_dato = 'SIMULADO'
        ) AS asistentes
    FROM ticketup.evento AS e
    LEFT JOIN ticketup.registro_acceso AS a
        ON a.event_code = e.event_code
    WHERE e.event_code LIKE 'DEMO_BI_C3_ASI_%'
      AND e.fecha_evento >= DATE '2024-01-01'
      AND e.fecha_evento < DATE '2025-01-01'
    GROUP BY e.event_code, e.fecha_evento
),
resumen AS (
    SELECT
        c.mes,
        COUNT(ev.event_code) AS eventos_organizados,
        COALESCE(SUM(ev.asistentes), 0) AS asistencias_totales,
        ROUND(AVG(ev.asistentes)::numeric, 2) AS asistencia_media_por_evento
    FROM calendario AS c
    LEFT JOIN asistencia_eventos AS ev ON ev.mes = c.mes
    GROUP BY c.mes
)
SELECT
    to_char(mes, 'YYYY-MM') AS mes,
    eventos_organizados,
    asistencias_totales,
    asistencia_media_por_evento,
    CASE
        WHEN eventos_organizados > 0
         AND eventos_organizados = MAX(eventos_organizados) OVER ()
        THEN 'MAYOR CANTIDAD DE EVENTOS'
        ELSE ''
    END AS observacion,
    'DATOS SIMULADOS' AS procedencia
FROM resumen
ORDER BY mes;

-- Esperado: meses con actividad: abril 1 evento / 3 asistencias;
-- mayo 1/4; julio 2/6; octubre 1/3; noviembre 1/3.
-- Mes con más eventos: julio (2). Total anual: 6 eventos y 19 asistencias.