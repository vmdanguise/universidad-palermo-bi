-- =====================================================================
-- TicketUP - TP Final - Script 03: vistas y funciones de apoyo (OLTP)
-- Resuelven las consultas operativas del punto 1.a del enunciado:
--   * stock de localidades por evento        -> v_stock_evento_sector
--   * validacion de QR (pago + habilitacion)  -> v_estado_pago_compra, fn_validar_qr()
--   * disponibilidad de asientos numerados    -> fn_asientos_libres()
-- =====================================================================
SET search_path = oltp;

-- ---------------------------------------------------------------------
-- Stock: cupo, vendidos y disponibles por evento y localidad.
-- Ocupa lugar todo ticket no anulado (pago, abono, cortesia o acreditacion).
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_stock_evento_sector AS
SELECT e.event_code,
       e.nombre                                   AS evento,
       e.fecha_hora,
       e.estado                                   AS estado_evento,
       e.organizacion_code,
       tr.grandstand                              AS tribuna,
       s.sector,
       s.es_numerado,
       es.precio,
       es.capacidad,
       COUNT(t.ticket_id)                                         AS ocupados,
       COUNT(t.ticket_id) FILTER (WHERE tt.genera_ingreso)        AS vendidos,
       COUNT(t.ticket_id) FILTER (WHERE NOT tt.genera_ingreso)    AS sin_cargo,
       es.capacidad - COUNT(t.ticket_id)                          AS disponibles,
       ROUND(100.0 * COUNT(t.ticket_id) / es.capacidad, 1)        AS pct_ocupacion
FROM evento_sector es
JOIN evento       e  ON e.event_code  = es.event_code
JOIN sector       s  ON s.sector_id   = es.sector_id
JOIN tribuna      tr ON tr.tribuna_id = s.tribuna_id
LEFT JOIN ticket  t  ON t.event_code  = es.event_code
                    AND t.sector_id   = es.sector_id
                    AND t.estado     <> 'anulado'
LEFT JOIN tipo_ticket tt ON tt.type = t.type
GROUP BY e.event_code, e.nombre, e.fecha_hora, e.estado, e.organizacion_code,
         tr.grandstand, s.sector, s.es_numerado, es.precio, es.capacidad;

-- Stock total por evento (capacidad habilitada = suma de localidades)
CREATE OR REPLACE VIEW v_stock_evento AS
SELECT event_code, evento, fecha_hora, estado_evento, organizacion_code,
       SUM(capacidad)   AS capacidad,
       SUM(ocupados)    AS ocupados,
       SUM(vendidos)    AS vendidos,
       SUM(disponibles) AS disponibles,
       ROUND(100.0 * SUM(ocupados) / SUM(capacidad), 1) AS pct_ocupacion
FROM v_stock_evento_sector
GROUP BY event_code, evento, fecha_hora, estado_evento, organizacion_code;

-- ---------------------------------------------------------------------
-- Estado de pago de cada compra: suma de pagos aprobados vs. monto total.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_estado_pago_compra AS
SELECT c.purchase_reference,
       c.dim_user,
       c.canal,
       c.monto_total,
       COALESCE(SUM(p.monto) FILTER (WHERE p.estado = 'aprobado'), 0)  AS pagado,
       COUNT(p.pago_id) FILTER (WHERE p.estado = 'pendiente')          AS pagos_pendientes,
       COUNT(p.pago_id) FILTER (WHERE p.estado = 'rechazado')          AS pagos_rechazados,
       CASE
           WHEN c.monto_total = 0 THEN 'SIN_CARGO'
           WHEN COALESCE(SUM(p.monto) FILTER (WHERE p.estado = 'aprobado'), 0) >= c.monto_total THEN 'PAGADA'
           WHEN COUNT(p.pago_id) FILTER (WHERE p.estado = 'pendiente') > 0 THEN 'PENDIENTE'
           ELSE 'IMPAGA'
       END AS estado_pago
FROM compra c
LEFT JOIN pago p ON p.purchase_reference = c.purchase_reference
GROUP BY c.purchase_reference, c.dim_user, c.canal, c.monto_total;

-- ---------------------------------------------------------------------
-- Validacion de un QR en la puerta.
-- p_momento permite simular la lectura en cualquier fecha (los datos son 2024/2025).
-- Habilita el ingreso si:
--   1) el QR existe y el ticket no esta anulado
--   2) la compra esta PAGADA o el ticket es sin cargo (cortesia / acreditacion)
--   3) el evento no esta suspendido
--   4) la lectura cae en la ventana de ingreso (4 h antes a 2 h despues del inicio)
--   5) el ticket no registra ya un ingreso OK (evita QR duplicados)
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_validar_qr(p_ticket char(24), p_momento timestamp DEFAULT now())
RETURNS TABLE (ticket_id char(24), evento varchar, fecha_evento timestamp, localidad text,
               asiento text, tipo varchar, estado_ticket varchar, estado_pago text,
               esta_pago boolean, habilita_ingreso boolean, motivo text)
LANGUAGE sql STABLE AS $$
    WITH datos AS (
        SELECT t.ticket_id, e.nombre AS evento, e.fecha_hora, e.estado AS estado_evento,
               tr.grandstand || ' / ' || s.sector AS localidad,
               a.fila || '-' || a.numero AS asiento,
               t.type, t.estado, tt.genera_ingreso, vp.estado_pago,
               EXISTS (SELECT 1 FROM ticket_escaneado x
                       WHERE x.ticket_id = t.ticket_id AND x.resultado = 'OK') AS ya_ingreso
        FROM ticket t
        JOIN evento e       ON e.event_code = t.event_code
        JOIN sector s       ON s.sector_id  = t.sector_id
        JOIN tribuna tr     ON tr.tribuna_id = s.tribuna_id
        JOIN tipo_ticket tt ON tt.type = t.type
        JOIN v_estado_pago_compra vp ON vp.purchase_reference = t.purchase_reference
        LEFT JOIN asiento a ON a.asiento_id = t.asiento_id
        WHERE t.ticket_id = p_ticket
    )
    SELECT ticket_id, evento, fecha_hora, localidad, asiento, type, estado, estado_pago,
           (estado_pago IN ('PAGADA', 'SIN_CARGO')) AS esta_pago,
           (estado <> 'anulado' AND estado_pago IN ('PAGADA', 'SIN_CARGO')
            AND estado_evento <> 'suspendido' AND NOT ya_ingreso
            AND p_momento BETWEEN fecha_hora - interval '4 hours' AND fecha_hora + interval '2 hours') AS habilita_ingreso,
           CASE
               WHEN estado_evento = 'suspendido'                THEN 'RECHAZAR: evento suspendido (ticket anulado)'
               WHEN estado = 'anulado'                          THEN 'RECHAZAR: ticket anulado'
               WHEN estado_pago NOT IN ('PAGADA', 'SIN_CARGO')  THEN 'RECHAZAR: compra ' || lower(estado_pago)
               WHEN ya_ingreso                                  THEN 'RECHAZAR: el QR ya registro un ingreso'
               WHEN p_momento < fecha_hora - interval '4 hours' THEN 'RECHAZAR: todavia no abrio el ingreso'
               WHEN p_momento > fecha_hora + interval '2 hours' THEN 'RECHAZAR: el ingreso ya cerro'
               ELSE 'HABILITAR'
           END AS motivo
    FROM datos
    UNION ALL
    SELECT p_ticket, NULL, NULL, NULL, NULL, NULL, NULL, NULL, false, false, 'RECHAZAR: QR inexistente'
    WHERE NOT EXISTS (SELECT 1 FROM ticket t WHERE t.ticket_id = p_ticket);
$$;

-- ---------------------------------------------------------------------
-- Asientos libres de un evento (para venta, relocalizacion o cambios).
-- p_sector_id NULL = todos los sectores numerados del evento.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION fn_asientos_libres(p_event_code varchar, p_sector_id int DEFAULT NULL)
RETURNS TABLE (sector_id int, tribuna varchar, sector varchar, precio numeric,
               asiento_id int, fila varchar, numero int)
LANGUAGE sql STABLE AS $$
    SELECT s.sector_id, tr.grandstand, s.sector, es.precio, a.asiento_id, a.fila, a.numero
    FROM evento_sector es
    JOIN sector  s  ON s.sector_id   = es.sector_id AND s.es_numerado
    JOIN tribuna tr ON tr.tribuna_id = s.tribuna_id
    JOIN asiento a  ON a.sector_id   = s.sector_id
    WHERE es.event_code = p_event_code
      AND (p_sector_id IS NULL OR es.sector_id = p_sector_id)
      AND NOT EXISTS (SELECT 1 FROM ticket t
                      WHERE t.event_code = es.event_code
                        AND t.asiento_id = a.asiento_id
                        AND t.estado IN ('activo', 'usado'))
    ORDER BY s.sector_id, a.fila, a.numero;
$$;
