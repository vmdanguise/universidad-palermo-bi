-- TicketUP SA · Clase 3 · Pregunta 2 · Paso 26
-- Validar simulación, exclusiones temporales e integridad de registros originales.

-- Control 1: conservar datos originales y aislar nuevos tickets DEMO.
SELECT
    (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS registros_csv,
    (SELECT COUNT(*) FROM ticketup.ticket t
       JOIN ticketup.stg_scanned_tickets s ON s.ticket_id=t.ticket_id)
      AS tickets_originales_presentes,
    (SELECT COUNT(*) FROM ticketup.ticket
       WHERE ticket_id LIKE 'DEMO_BI_C3_ASI_%') AS tickets_simulados_p2,
    (SELECT COUNT(*) FROM ticketup.registro_acceso
       WHERE event_code LIKE 'DEMO_BI_C3_ASI_%') AS intentos_simulados_p2;
-- Esperado: 100000 | 100000 | 22 | 22.

-- Control 2: distribución por año y estado de ingreso del escenario.
SELECT
    EXTRACT(YEAR FROM e.fecha_evento)::INTEGER AS anio_evento,
    a.resultado,
    COUNT(*) AS intentos,
    COUNT(DISTINCT a.asistente_dim_user) AS personas_distintas,
    MIN(a.origen_dato) AS procedencia
FROM ticketup.registro_acceso a
JOIN ticketup.evento e ON e.event_code = a.event_code
WHERE e.event_code LIKE 'DEMO_BI_C3_ASI_%'
GROUP BY EXTRACT(YEAR FROM e.fecha_evento), a.resultado
ORDER BY anio_evento, a.resultado;
-- Esperado:
-- 2024 PERMITIDO 19 ingresos (11 personas únicas entre las entidades)
-- 2024 DENEGADO   1 intento
-- 2025 PERMITIDO  2 ingresos.

-- Control 3: que el mismo asistente que ingresa a distintos eventos
-- se cuente una sola vez por entidad, pero sí en cada entidad visitada.
SELECT
    e.sport_organization_code AS entidad_deportiva,
    COUNT(a.ticket_id) AS ingresos_permitidos_2024,
    COUNT(DISTINCT a.asistente_dim_user) AS fans_unicos_2024,
    COUNT(a.ticket_id) - COUNT(DISTINCT a.asistente_dim_user)
      AS ingresos_repetidos_de_mismos_fans
FROM ticketup.registro_acceso a
JOIN ticketup.evento e ON e.event_code = a.event_code
WHERE e.event_code LIKE 'DEMO_BI_C3_ASI_%'
  AND e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento < DATE '2025-01-01'
  AND a.resultado = 'PERMITIDO'
GROUP BY e.sport_organization_code
ORDER BY fans_unicos_2024 DESC, entidad_deportiva;
-- Esperado: ATS 7/5/2; RCA 6/4/2; SAN 6/3/3.
