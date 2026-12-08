-- [NUEVO 06/12/2026] TicketUP SA | TP Final BI | Script 54 (solo lectura)
-- Conciliación del esquema estrella ticketup_dw contra el modelo operacional y las vistas
-- ticketup_bi usadas por el tablero. Todas las filas deben dar OK.
WITH v24 AS (
    SELECT * FROM ticketup_dw.vw_ventas_detalle
    WHERE estado_compra = 'APROBADA' AND moneda = 'ARS'
      AND fecha_compra >= DATE '2024-01-01' AND fecha_compra < DATE '2025-01-01'
      AND anio_evento = 2024
), a24 AS (
    SELECT * FROM ticketup_dw.vw_accesos_detalle WHERE anio_evento = 2024
), fid AS (
    SELECT cliente, SUM(importe_pagado) AS monto,
           RANK() OVER (ORDER BY COUNT(*) DESC, SUM(importe_pagado) DESC) AS pos
    FROM v24 WHERE equipo_afinidad IS NOT NULL GROUP BY cliente
)
SELECT control, esperado, obtenido,
       CASE WHEN obtenido = esperado THEN 'OK' ELSE 'REVISAR' END AS estado
FROM (VALUES
  ('01 fact_venta_ticket = detalle_compra',
     (SELECT COUNT(*) FROM ticketup.detalle_compra)::numeric, (SELECT COUNT(*) FROM ticketup_dw.fact_venta_ticket)::numeric),
  ('02 fact_acceso = registro_acceso',
     (SELECT COUNT(*) FROM ticketup.registro_acceso)::numeric, (SELECT COUNT(*) FROM ticketup_dw.fact_acceso)::numeric),
  ('03 dim_evento = evento',
     (SELECT COUNT(*) FROM ticketup.evento)::numeric, (SELECT COUNT(*) FROM ticketup_dw.dim_evento)::numeric),
  ('04 Ventas 2024 tickets (vs vw_ventas_eventos_2024)',
     (SELECT SUM(tickets_vendidos) FROM ticketup_bi.vw_ventas_eventos_2024)::numeric, (SELECT COUNT(*) FROM v24)::numeric),
  ('05 Ventas 2024 compras (vs vw_detalle_ventas_2024)',
     (SELECT COUNT(DISTINCT compra_id) FROM ticketup_bi.vw_detalle_ventas_2024)::numeric,
     (SELECT COUNT(DISTINCT compra_id) FROM v24)::numeric),
  ('06 Ventas 2024 monto ARS',
     (SELECT SUM(monto_vendido_ars) FROM ticketup_bi.vw_ventas_eventos_2024), (SELECT SUM(importe_pagado) FROM v24)),
  ('07 Asistencia 2024 ingresos permitidos',
     (SELECT SUM(ingreso_permitido) FROM ticketup_bi.vw_asistencia_2024)::numeric,
     (SELECT SUM(ingreso_permitido) FROM a24)::numeric),
  ('08 Asistencia 2024 asistentes únicos',
     11::numeric, (SELECT COUNT(DISTINCT asistente) FROM a24 WHERE ingreso_permitido = 1)::numeric),
  ('09 Fidelidad: monto del top 1 global',
     (SELECT monto_invertido_ars FROM ticketup_bi.vw_fidelizacion_top10_global_2024 WHERE posicion = 1),
     (SELECT monto FROM fid WHERE pos = 1)),
  ('10 Tickets sin evento con fecha (deben ser 0 en 2024)',
     0::numeric, (SELECT COUNT(*) FROM v24 WHERE fecha_evento IS NULL)::numeric)
) AS t(control, esperado, obtenido)
ORDER BY control;
