-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 3 | Pregunta 2 | Script 25
-- ¿Qué entidad deportiva tuvo mayor convocatoria de fans en 2024? (solo lectura)
-- Fan único = asistente distinto con ingreso PERMITIDO (regla R04); filtro por
-- fecha del evento en 2024 (R05). Un mismo fan cuenta una vez por entidad.
SELECT
    e.sport_organization_code AS entidad_deportiva,
    COUNT(DISTINCT a.asistente_dim_user) AS fans_unicos_2024,
    COUNT(*) AS ingresos_permitidos_2024,
    COUNT(DISTINCT e.event_code) AS eventos_con_ingresos,
    RANK() OVER (ORDER BY COUNT(DISTINCT a.asistente_dim_user) DESC) AS posicion,
    'DATOS SIMULADOS' AS procedencia
FROM ticketup.registro_acceso a
JOIN ticketup.evento e ON e.event_code = a.event_code
WHERE a.resultado = 'PERMITIDO'
  AND e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento <  DATE '2025-01-01'
GROUP BY e.sport_organization_code
ORDER BY fans_unicos_2024 DESC, entidad_deportiva;
-- Esperado: ATS 5 fans (7 ingresos); RCA 4 (6); SAN 3 (6). Mayor convocatoria: ATS.
