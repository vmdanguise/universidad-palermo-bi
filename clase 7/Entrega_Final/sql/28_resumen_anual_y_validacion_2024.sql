-- TicketUP SA | Clase 3 | Pregunta 3 | Script 28
-- Resumen anual de asistencia, dos interpretaciones útiles del promedio:
-- (A) asistencia media ANUAL POR EVENTO = ingresos permitidos / eventos de 2024.
-- (B) asistencia media MENSUAL DEL AÑO = ingresos permitidos / 12 meses calendario.
-- Complemento: promedio por mes CON ACTIVIDAD (meses con al menos un evento).
-- Los registros de 2025 y los ingresos DENEGADOS quedan fuera del cómputo.

WITH asistencia_eventos AS (
    SELECT
        e.event_code,
        date_trunc('month', e.fecha_evento)::date AS mes,
        COUNT(DISTINCT a.ticket_id) FILTER (
            WHERE a.resultado = 'PERMITIDO'
              AND a.origen_dato = 'SIMULADO'
        ) AS asistentes
    FROM ticketup.evento AS e
    LEFT JOIN ticketup.registro_acceso AS a ON a.event_code = e.event_code
    WHERE e.event_code LIKE 'DEMO_BI_C3_ASI_%'
      AND e.fecha_evento >= DATE '2024-01-01'
      AND e.fecha_evento < DATE '2025-01-01'
    GROUP BY e.event_code, e.fecha_evento
)
SELECT
    COUNT(*) AS eventos_2024,
    COALESCE(SUM(asistentes), 0) AS asistencias_2024,
    ROUND(AVG(asistentes)::numeric, 2) AS asistencia_media_anual_por_evento,
    ROUND((SUM(asistentes)::numeric / 12), 2) AS asistencia_media_mensual_12_meses,
    COUNT(DISTINCT mes) AS meses_con_eventos,
    ROUND((SUM(asistentes)::numeric / NULLIF(COUNT(DISTINCT mes), 0)), 2)
      AS asistencia_media_por_mes_con_eventos,
    'DATOS SIMULADOS' AS procedencia
FROM asistencia_eventos;
-- Esperado: 6 | 19 | 3.17 | 1.58 | 5 | 3.80.

-- Control independiente: estados/años del escenario de prueba.
SELECT
    EXTRACT(YEAR FROM e.fecha_evento)::integer AS anio_evento,
    a.resultado,
    COUNT(*) AS intentos
FROM ticketup.registro_acceso AS a
JOIN ticketup.evento AS e ON e.event_code = a.event_code
WHERE e.event_code LIKE 'DEMO_BI_C3_ASI_%'
GROUP BY EXTRACT(YEAR FROM e.fecha_evento), a.resultado
ORDER BY anio_evento, a.resultado;
-- Esperado: 2024 / PERMITIDO / 19; 2024 / DENEGADO / 1;
--           2025 / PERMITIDO / 2.

-- Control: los 100.000 tickets originales del CSV siguen presentes.
SELECT
    (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS registros_csv,
    (SELECT COUNT(*) FROM ticketup.ticket t
     JOIN ticketup.stg_scanned_tickets s ON s.ticket_id = t.ticket_id)
     AS tickets_originales_presentes;
-- Esperado: 100000 | 100000.