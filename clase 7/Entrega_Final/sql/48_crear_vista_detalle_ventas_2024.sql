-- [RECONSTRUIDO 06/12/2026] TicketUP SA | TP Final BI | Script 48 (B2 + B3)
-- Vista de grano TICKET: conserva compra_id para COUNT DISTINCT y permite filtrar
-- por mes, club y evento sin duplicar compras. periodo_id = mes de CELEBRACIÓN del evento.
-- Columnas y orden según el inventario V5 (12 columnas).

-- B2 | Vista
CREATE OR REPLACE VIEW ticketup_bi.vw_detalle_ventas_2024 AS
SELECT
    c.compra_id,
    c.fecha_compra,
    c.moneda,
    dc.ticket_id,
    dc.importe_pagado::numeric(18,2) AS monto_vendido_ars,
    e.event_code AS evento,
    e.event_type AS tipo_evento,
    e.sport_organization_code AS entidad_deportiva,
    e.fecha_evento,
    (EXTRACT(YEAR FROM e.fecha_evento) * 100 + EXTRACT(MONTH FROM e.fecha_evento))::integer AS periodo_id,
    EXTRACT(MONTH FROM e.fecha_evento)::integer AS numero_mes,
    CASE EXTRACT(MONTH FROM e.fecha_evento)::integer
        WHEN 1 THEN 'Enero' WHEN 2 THEN 'Febrero' WHEN 3 THEN 'Marzo'
        WHEN 4 THEN 'Abril' WHEN 5 THEN 'Mayo' WHEN 6 THEN 'Junio'
        WHEN 7 THEN 'Julio' WHEN 8 THEN 'Agosto' WHEN 9 THEN 'Septiembre'
        WHEN 10 THEN 'Octubre' WHEN 11 THEN 'Noviembre' WHEN 12 THEN 'Diciembre'
    END AS nombre_mes
FROM ticketup.compra AS c
JOIN ticketup.detalle_compra AS dc ON dc.compra_id = c.compra_id
JOIN ticketup.ticket AS t ON t.ticket_id = dc.ticket_id
JOIN ticketup.ubicacion_evento AS ue ON ue.ubicacion_evento_id = t.ubicacion_evento_id
JOIN ticketup.evento AS e ON e.event_code = ue.event_code
WHERE c.estado_compra = 'APROBADA'
  AND c.fecha_compra >= DATE '2024-01-01'
  AND c.fecha_compra <  DATE '2025-01-01'
  AND c.moneda = 'ARS'
  AND e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento <  DATE '2025-01-01';

-- B3 | Validación. Esperado: 39 compras | 244 tickets | 9 eventos | ARS 9.900.000 | 0 repetidos.
SELECT COUNT(DISTINCT compra_id) AS compras_aprobadas,
       COUNT(DISTINCT ticket_id) AS tickets_vendidos,
       COUNT(DISTINCT evento) AS eventos_con_ventas,
       SUM(monto_vendido_ars) AS monto_vendido_ars,
       COUNT(*) - COUNT(DISTINCT ticket_id) AS tickets_repetidos
FROM ticketup_bi.vw_detalle_ventas_2024;
