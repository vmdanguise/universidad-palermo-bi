-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 3 | Pregunta 4 | Script 33
-- Controles del escenario de fidelidad (solo lectura).

-- Control 1: volumen y exclusiones del escenario.
SELECT c.estado_compra,
       EXTRACT(YEAR FROM c.fecha_compra AT TIME ZONE 'UTC')::INT AS anio_compra,
       c.moneda,
       COUNT(DISTINCT c.compra_id) AS compras,
       COUNT(d.ticket_id) AS tickets,
       SUM(d.importe_pagado) AS importe
FROM ticketup.compra c
JOIN ticketup.detalle_compra d ON d.compra_id = c.compra_id
WHERE c.referencia_externa LIKE 'DEMO_BI_C3_FID_%'
GROUP BY 1, 2, 3
ORDER BY 2, 1;
-- Esperado: 2023 APROBADA 1/3; 2024 APROBADA 36/234 (ARS 9.330.000); 2024 PENDIENTE 1/2.

-- Control 2: ningún ticket aparece en dos compras ni en dos detalles.
SELECT COUNT(*) AS tickets_duplicados
FROM (SELECT ticket_id FROM ticketup.detalle_compra GROUP BY ticket_id HAVING COUNT(*) > 1) x;
-- Esperado: 0.

-- Control 3: los 100.000 tickets del CSV siguen intactos.
SELECT (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS registros_csv,
       (SELECT COUNT(*) FROM ticketup.ticket t
          JOIN ticketup.stg_scanned_tickets s ON s.ticket_id = t.ticket_id) AS tickets_originales_presentes;
-- Esperado: 100000 | 100000.
