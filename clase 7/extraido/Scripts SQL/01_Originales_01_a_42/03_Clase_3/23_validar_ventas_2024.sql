-- TicketUP SA · Clase 3 · PREGUNTA 1 · Paso 23
-- Control 1: escenario simulado + preservación de los tickets originales.
SELECT
  (SELECT COUNT(*) FROM ticketup.stg_scanned_tickets) AS registros_csv,
  (SELECT COUNT(*) FROM ticketup.ticket t
   JOIN ticketup.stg_scanned_tickets s ON s.ticket_id=t.ticket_id)
    AS tickets_originales_presentes,
  (SELECT COUNT(*) FROM ticketup.ticket
   WHERE ticket_id LIKE 'DEMO_BI_C3_REF_%_TK%') AS tickets_demo_clase3,
  (SELECT COUNT(*) FROM ticketup.compra
   WHERE origen_dato='SIMULADO' AND referencia_externa LIKE 'DEMO_BI_C3_REF_%')
    AS compras_demo_clase3,
  (SELECT COUNT(*) FROM ticketup.detalle_compra d
   JOIN ticketup.ticket t ON t.ticket_id=d.ticket_id
   WHERE t.ticket_id LIKE 'DEMO_BI_C3_REF_%_TK%') AS detalles_demo_clase3;

-- Esperado: 100000 | 100000 | 13 | 5 | 13.

-- Control 2: incluye pendientes y operaciones de 2025 para demostrar
-- por qué no deben incluirse en el ranking de VENTAS APROBADAS DE 2024.
SELECT
  c.estado_compra,
  EXTRACT(YEAR FROM c.fecha_compra AT TIME ZONE 'UTC')::INTEGER AS anio_compra,
  COUNT(DISTINCT c.compra_id) AS compras,
  COUNT(d.ticket_id) AS tickets,
  SUM(d.importe_pagado) AS importe_pagado_demo,
  MIN(c.origen_dato) AS procedencia
FROM ticketup.compra c
JOIN ticketup.detalle_compra d ON d.compra_id = c.compra_id
WHERE c.referencia_externa LIKE 'DEMO_BI_C3_REF_%'
  AND c.origen_dato='SIMULADO'
GROUP BY c.estado_compra, EXTRACT(YEAR FROM c.fecha_compra AT TIME ZONE 'UTC')
ORDER BY anio_compra, c.estado_compra;

-- Esperado en datos ficticios:
-- 2024 APROBADA: 3 compras, 10 tickets.
-- 2024 PENDIENTE: 1 compra, 2 tickets.
-- 2025 APROBADA: 1 compra, 1 ticket.
