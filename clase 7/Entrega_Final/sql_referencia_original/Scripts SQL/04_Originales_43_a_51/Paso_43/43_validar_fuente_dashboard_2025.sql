-- TICKETUP SA | TP Final BI | Paso 43
-- Verificacion SOLO LECTURA del dataset de objetivos y ventas 2025.
-- Requiere haber ejecutado correctamente los scripts 36 a 42.
-- No crea, modifica ni elimina objetos de la base.
-- Ejecutar el bloque completo en Supabase SQL Editor.

SELECT
    COUNT(*) AS combinaciones_mes_club,
    COUNT(DISTINCT periodo_id) AS periodos,
    COUNT(DISTINCT entidad_deportiva) AS entidades,
    SUM(objetivo_tickets) AS objetivo_tickets_total,
    SUM(tickets_vendidos) AS tickets_vendidos_total,
    ROUND(100.0 * SUM(tickets_vendidos)::numeric / NULLIF(SUM(objetivo_tickets), 0), 2)
        AS cumplimiento_tickets_global_pct,
    (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS registros_csv_original,
    (SELECT COUNT(*)
       FROM ticketup.ticket t
       INNER JOIN ticketup.stg_scanned_tickets s ON s.ticket_id = t.ticket_id)
        AS tickets_originales_presentes
FROM ticketup_bi.vw_cumplimiento_objetivos_mensuales
WHERE periodo_id BETWEEN 202501 AND 202503
  AND entidad_deportiva IN ('ATS', 'RCA', 'SAN');

-- Esperado de las ejecuciones previas:
-- combinaciones_mes_club = 9; periodos = 3; entidades = 3;
-- objetivo_tickets_total = 11050; tickets_vendidos_total = 10185;
-- cumplimiento_tickets_global_pct = 92.17;
-- registros_csv_original = 100000; tickets_originales_presentes = 100000.
-- Si el resultado no coincide, NO cambiar datos: revisar fuente y joins.
