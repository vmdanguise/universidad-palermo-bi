-- [RECONSTRUIDO 06/12/2026] TicketUP SA | TP Final BI | Script 49 - Bloque 2
-- Vista de grano INTENTO DE ACCESO para eventos celebrados en 2024.
-- Columnas y orden según el inventario V5 (11 columnas). Se valida con 49_B3.
-- El asistente puede ser distinto del comprador: se usa asistente_dim_user.
CREATE OR REPLACE VIEW ticketup_bi.vw_asistencia_2024 AS
SELECT
    e.event_code AS evento,
    e.sport_organization_code AS entidad_deportiva,
    e.fecha_evento,
    EXTRACT(YEAR FROM e.fecha_evento)::integer AS anio_evento,
    EXTRACT(MONTH FROM e.fecha_evento)::integer AS numero_mes,
    CASE EXTRACT(MONTH FROM e.fecha_evento)::integer
        WHEN 1 THEN 'Enero' WHEN 2 THEN 'Febrero' WHEN 3 THEN 'Marzo'
        WHEN 4 THEN 'Abril' WHEN 5 THEN 'Mayo' WHEN 6 THEN 'Junio'
        WHEN 7 THEN 'Julio' WHEN 8 THEN 'Agosto' WHEN 9 THEN 'Septiembre'
        WHEN 10 THEN 'Octubre' WHEN 11 THEN 'Noviembre' WHEN 12 THEN 'Diciembre'
    END AS nombre_mes,
    a.asistente_dim_user,
    a.resultado,
    a.origen_dato,
    CASE WHEN a.resultado = 'PERMITIDO' THEN 1 ELSE 0 END AS ingreso_permitido,
    CASE WHEN a.resultado = 'DENEGADO' THEN 1 ELSE 0 END AS acceso_denegado
FROM ticketup.registro_acceso AS a
JOIN ticketup.evento AS e ON e.event_code = a.event_code
WHERE e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento <  DATE '2025-01-01';
