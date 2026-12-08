-- TicketUP SA | Script 46 — Bloque 2
-- Ranking de ventas por evento (escenario académico 2024)
-- SOLO LECTURA: no modifica tablas, datos, permisos ni vistas.
-- Ejecutar primero BLOQUE 2A y revisar el ranking.
-- Luego ejecutar BLOQUE 2B para verificar los totales.

-- ============================================================
-- BLOQUE 2A | Ventas aprobadas de 2024 por evento celebrado en 2024
-- ============================================================
SELECT
    e.event_code AS evento,
    e.event_type AS tipo_evento,
    e.sport_organization_code AS entidad_deportiva,
    e.fecha_evento,
    COUNT(DISTINCT c.compra_id) AS compras_con_tickets_en_evento,
    COUNT(DISTINCT dc.ticket_id) AS tickets_vendidos,
    SUM(dc.importe_pagado) AS monto_vendido_ars
FROM ticketup.compra AS c
JOIN ticketup.detalle_compra AS dc
    ON dc.compra_id = c.compra_id
JOIN ticketup.ticket AS t
    ON t.ticket_id = dc.ticket_id
JOIN ticketup.ubicacion_evento AS ue
    ON ue.ubicacion_evento_id = t.ubicacion_evento_id
JOIN ticketup.evento AS e
    ON e.event_code = ue.event_code
WHERE c.estado_compra = 'APROBADA'
  AND c.fecha_compra >= '2024-01-01'
  AND c.fecha_compra <  '2025-01-01'
  AND c.moneda = 'ARS'
  AND e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento <  DATE '2025-01-01'
GROUP BY
    e.event_code, e.event_type, e.sport_organization_code, e.fecha_evento
ORDER BY
    tickets_vendidos DESC, monto_vendido_ars DESC, evento;

-- ============================================================
-- BLOQUE 2B | Conciliación general del mismo conjunto
-- Ejecutar de forma independiente. Resultados esperados de la
-- auditoría anterior: 39 compras, 244 tickets, ARS 99.000.000.
-- ============================================================
SELECT
    COUNT(DISTINCT c.compra_id) AS compras_aprobadas,
    COUNT(DISTINCT dc.ticket_id) AS tickets_vendidos,
    SUM(dc.importe_pagado) AS monto_vendido_ars,
    COUNT(DISTINCT e.event_code) AS eventos_con_ventas
FROM ticketup.compra AS c
JOIN ticketup.detalle_compra AS dc
    ON dc.compra_id = c.compra_id
JOIN ticketup.ticket AS t
    ON t.ticket_id = dc.ticket_id
JOIN ticketup.ubicacion_evento AS ue
    ON ue.ubicacion_evento_id = t.ubicacion_evento_id
JOIN ticketup.evento AS e
    ON e.event_code = ue.event_code
WHERE c.estado_compra = 'APROBADA'
  AND c.fecha_compra >= '2024-01-01'
  AND c.fecha_compra <  '2025-01-01'
  AND c.moneda = 'ARS'
  AND e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento <  DATE '2025-01-01';

-- NOTA: compras_con_tickets_en_evento no debe sumarse entre
-- eventos, ya que una misma compra podría incluir varios eventos.
-- La cifra de asistentes/ingresos se calculará por separado desde
-- ticketup.registro_acceso, no desde las compras.
