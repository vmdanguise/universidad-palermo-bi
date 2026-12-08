-- TicketUP SA · Clase 3 · PREGUNTA 1 · Paso 22
-- ¿Qué eventos vendieron más tickets DURANTE 2024?
-- Se considera venta: ticket en detalle_compra con compra APROBADA.
-- La fecha es la de COMPRA, no la de escaneo (updated_at) ni la del evento.
-- Convención: año calendario de UTC; adaptar huso según operación real.
-- Se distinguen resultados con datos simulados vs verificados.
SELECT
  e.event_code,
  e.fecha_evento,
  e.country_code,
  COUNT(DISTINCT d.ticket_id) AS tickets_vendidos_2024,
  COUNT(DISTINCT c.compra_id) AS compras_aprobadas_2024,
  CASE
    WHEN COUNT(*) FILTER (WHERE c.origen_dato = 'SIMULADO'
                           OR d.origen_dato = 'SIMULADO') > 0
      THEN 'CONTIENE DATOS SIMULADOS'
    ELSE 'DATOS VERIFICADOS'
  END AS evidencia
FROM ticketup.compra AS c
JOIN ticketup.detalle_compra AS d
  ON d.compra_id = c.compra_id
JOIN ticketup.ticket AS t
  ON t.ticket_id = d.ticket_id
JOIN ticketup.ubicacion_evento AS u
  ON u.ubicacion_evento_id = t.ubicacion_evento_id
JOIN ticketup.evento AS e
  ON e.event_code = u.event_code
WHERE c.estado_compra = 'APROBADA'
  AND c.fecha_compra >= TIMESTAMPTZ '2024-01-01 00:00:00+00'
  AND c.fecha_compra <  TIMESTAMPTZ '2025-01-01 00:00:00+00'
GROUP BY e.event_code, e.fecha_evento, e.country_code
ORDER BY tickets_vendidos_2024 DESC, e.event_code;

-- Para la prueba preparada: Evento A = 5; B = 3; C = 2.
-- No aparecerá D (venta 2025), ni los 2 tickets de compra pendiente.
-- Los 100.000 tickets escaneados no figurarán como ventas sin
-- evidencia transaccional en COMPRA/DETALLE_COMPRA.
