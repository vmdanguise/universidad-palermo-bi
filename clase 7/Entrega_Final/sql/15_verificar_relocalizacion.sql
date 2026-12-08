-- TicketUP SA | Etapa 2 | 15 - Validación de la relocalización A3 -> A4
-- SOLO LECTURA. Ejecutar después del script 14.
-- Debe haber: una asignación vigente a A4, una relocalización documentada,
-- A3 libre, 100.000 tickets originales presentes y 100.003 tickets en total.

WITH ids AS (
    SELECT
        MAX(l.localidad_id) FILTER (WHERE l.fila = 'A' AND l.numero = '3') AS id_a3,
        MAX(l.localidad_id) FILTER (WHERE l.fila = 'A' AND l.numero = '4') AS id_a4
    FROM ticketup.localidad AS l
    JOIN ticketup.ubicacion_evento AS u
      ON u.ubicacion_evento_id = l.ubicacion_evento_id
    WHERE u.event_code = 'DEMO_BI_STOCK_2026'
      AND u.grandstand = 'TRIBUNA_DEMO'
      AND u.sector = 'NUMERADA_DEMO'
)
SELECT
    (SELECT COUNT(*) FROM ticketup.asignacion_localidad a
     WHERE a.ticket_id = 'DEMO_BI_STOCK_TK03'
       AND a.vigente_hasta IS NULL) AS asignaciones_vigentes_tk03,
    (SELECT l.fila || l.numero
     FROM ticketup.asignacion_localidad a
     JOIN ticketup.localidad l ON l.localidad_id = a.localidad_id
     WHERE a.ticket_id = 'DEMO_BI_STOCK_TK03'
       AND a.vigente_hasta IS NULL) AS asiento_actual_tk03,
    (SELECT COUNT(*) FROM ticketup.historial_relocalizacion h, ids
     WHERE h.ticket_id = 'DEMO_BI_STOCK_TK03'
       AND h.localidad_origen_id = ids.id_a3
       AND h.localidad_destino_id = ids.id_a4) AS movimientos_a3_a4,
    (SELECT NOT EXISTS (
       SELECT 1 FROM ticketup.asignacion_localidad a, ids
       WHERE a.localidad_id = ids.id_a3 AND a.vigente_hasta IS NULL
    )) AS asiento_a3_disponible,
    (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS registros_csv,
    (SELECT COUNT(*) FROM ticketup.ticket t
     JOIN ticketup.stg_scanned_tickets s ON s.ticket_id = t.ticket_id
    ) AS tickets_originales_presentes,
    (SELECT COUNT(*) FROM ticketup.ticket) AS tickets_totales;
