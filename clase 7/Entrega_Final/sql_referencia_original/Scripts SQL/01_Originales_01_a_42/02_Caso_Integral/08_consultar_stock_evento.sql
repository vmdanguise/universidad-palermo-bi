-- TicketUP SA | Etapa 2 | 08 - Primera pregunta de la profesora
-- ¿Cuál es el stock de localidades disponibles para un evento dado?
-- Este ejemplo usa SOLAMENTE el evento inventado DEMO_BI_STOCK_2026.
-- Distingue sectores generales por cupos y sectores numerados por asientos.

WITH detalle AS (
    -- A. Localidades no numeradas: capacidad menos contadores de ocupación.
    SELECT
        'NO NUMERADAS'::TEXT AS modalidad,
        SUM(a.capacidad_total)::BIGINT AS capacidad,
        SUM(a.cupos_bloqueados)::BIGINT AS bloqueadas,
        SUM(a.cupos_reservados)::BIGINT AS reservadas,
        SUM(a.cupos_confirmados)::BIGINT AS confirmadas,
        SUM(a.capacidad_total - a.cupos_bloqueados
            - a.cupos_reservados - a.cupos_confirmados)::BIGINT AS disponibles
    FROM ticketup.aforo_sector AS a
    JOIN ticketup.ubicacion_evento AS u
      ON u.ubicacion_evento_id = a.ubicacion_evento_id
    WHERE u.event_code = 'DEMO_BI_STOCK_2026'

    UNION ALL

    -- B. Localidades numeradas: contar asientos físicos según estado/asignación.
    SELECT
        'NUMERADAS'::TEXT AS modalidad,
        COUNT(*)::BIGINT AS capacidad,
        COUNT(*) FILTER (WHERE l.estado_fisico <> 'HABILITADA')::BIGINT AS bloqueadas,
        COUNT(*) FILTER (
            WHERE l.estado_fisico = 'HABILITADA'
              AND a.estado = 'RESERVADA'
        )::BIGINT AS reservadas,
        COUNT(*) FILTER (
            WHERE l.estado_fisico = 'HABILITADA'
              AND a.estado = 'CONFIRMADA'
        )::BIGINT AS confirmadas,
        COUNT(*) FILTER (
            WHERE l.estado_fisico = 'HABILITADA'
              AND a.asignacion_id IS NULL
        )::BIGINT AS disponibles
    FROM ticketup.localidad AS l
    JOIN ticketup.ubicacion_evento AS u
      ON u.ubicacion_evento_id = l.ubicacion_evento_id
    LEFT JOIN ticketup.asignacion_localidad AS a
      ON a.localidad_id = l.localidad_id
     AND a.vigente_hasta IS NULL
    WHERE u.event_code = 'DEMO_BI_STOCK_2026'
)
SELECT modalidad, capacidad, bloqueadas, reservadas, confirmadas, disponibles
FROM (
    SELECT * FROM detalle
    UNION ALL
    SELECT 'TOTAL'::TEXT,
           SUM(capacidad), SUM(bloqueadas), SUM(reservadas),
           SUM(confirmadas), SUM(disponibles)
    FROM detalle
) AS resultado
ORDER BY CASE WHEN modalidad = 'TOTAL' THEN 1 ELSE 0 END, modalidad;
