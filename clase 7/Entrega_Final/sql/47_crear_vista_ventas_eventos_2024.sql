-- [RECONSTRUIDO 06/12/2026] TicketUP SA | TP Final BI | Script 47 (B1 + B2 + B3)
-- Vista de grano EVENTO para la página "Ventas 2024" del tablero.
-- Universo idéntico a 46_B2: compra APROBADA con fecha_compra en 2024, moneda ARS,
-- evento celebrado en 2024. Columnas y orden según el inventario V5 (11 columnas).
-- compras_con_tickets_en_evento NO se suma entre eventos (una compra puede abarcar varios).

-- B1 | Vista
CREATE OR REPLACE VIEW ticketup_bi.vw_ventas_eventos_2024 AS
SELECT
    e.event_code AS evento,
    e.event_type AS tipo_evento,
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
    e.origen_fecha,
    COUNT(DISTINCT c.compra_id) AS compras_con_tickets_en_evento,
    COUNT(DISTINCT dc.ticket_id) AS tickets_vendidos,
    SUM(dc.importe_pagado)::numeric(18,2) AS monto_vendido_ars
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
  AND e.fecha_evento <  DATE '2025-01-01'
GROUP BY e.event_code, e.event_type, e.sport_organization_code, e.fecha_evento, e.origen_fecha;

-- B2A | Ranking (solo lectura)
SELECT evento, entidad_deportiva, fecha_evento, tickets_vendidos, monto_vendido_ars
FROM ticketup_bi.vw_ventas_eventos_2024
ORDER BY tickets_vendidos DESC, monto_vendido_ars DESC, evento;

-- B2B | Totales. Esperado: 9 eventos | 244 tickets | ARS 9.900.000.
SELECT COUNT(*) AS eventos_con_ventas,
       SUM(tickets_vendidos) AS tickets_vendidos,
       SUM(monto_vendido_ars) AS monto_vendido_ars
FROM ticketup_bi.vw_ventas_eventos_2024;
