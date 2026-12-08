-- =====================================================================
-- TicketUP - TP Final - Script 04: consultas sobre el modelo OPERACIONAL
-- Punto 1.a del enunciado + 4 preguntas nuevas del grupo (N1 a N4).
-- Requiere 01, 02 y 03.
-- =====================================================================
SET search_path = oltp;

-- ---------------------------------------------------------------------
-- O1. Stock de localidades / entradas disponibles por evento
-- ---------------------------------------------------------------------
-- O1.a Resumen por evento (eventos de 2025 en preventa)
SELECT event_code, evento, fecha_hora::date AS fecha, capacidad, ocupados, vendidos,
       disponibles, pct_ocupacion
FROM v_stock_evento
WHERE estado_evento = 'programado'
ORDER BY fecha_hora;

-- O1.b Detalle por localidad de un evento (el palco del clasico esta agotado)
SELECT tribuna, sector, es_numerado, precio, capacidad, vendidos, sin_cargo, disponibles, pct_ocupacion
FROM v_stock_evento_sector
WHERE event_code = 'RCA_VS_BAQ_1_2025I'
ORDER BY precio;

-- ---------------------------------------------------------------------
-- O2. Validacion de tickets: dado un QR, ¿esta pago? ¿habilita el ingreso?
-- Uso en puerta:  SELECT * FROM fn_validar_qr('<qr>', now());
-- Aqui se toma un ejemplo de cada caso y se simula la lectura 1 hora
-- antes del inicio del evento.
-- ---------------------------------------------------------------------
WITH casos AS (
    (SELECT 'Pago, evento 2025, sin ingreso previo' AS caso, t.ticket_id
     FROM ticket t JOIN v_estado_pago_compra v USING (purchase_reference)
     WHERE t.event_code = 'RCA_VS_BAQ_1_2025I' AND v.estado_pago = 'PAGADA' AND t.estado = 'activo'
     ORDER BY t.ticket_id LIMIT 1)
    UNION ALL
    (SELECT 'Cortesia (sin cargo)', t.ticket_id
     FROM ticket t
     WHERE t.event_code = 'ATS_2025_PARTIDO_1' AND t.type = 'EVENT_COURTESY'
     ORDER BY t.ticket_id LIMIT 1)
    UNION ALL
    (SELECT 'Transferencia pendiente', t.ticket_id
     FROM ticket t JOIN v_estado_pago_compra v USING (purchase_reference)
     WHERE v.estado_pago = 'PENDIENTE'
     ORDER BY t.ticket_id LIMIT 1)
    UNION ALL
    (SELECT 'Pago rechazado (ticket anulado)', t.ticket_id
     FROM ticket t JOIN v_estado_pago_compra v USING (purchase_reference)
     WHERE v.estado_pago = 'IMPAGA'
     ORDER BY t.ticket_id LIMIT 1)
    UNION ALL
    (SELECT 'Evento suspendido', t.ticket_id
     FROM ticket t JOIN evento e USING (event_code)
     WHERE e.estado = 'suspendido'
     ORDER BY t.ticket_id LIMIT 1)
    UNION ALL
    (SELECT 'QR que ya ingreso', t.ticket_id
     FROM ticket t WHERE t.estado = 'usado'
     ORDER BY t.ticket_id LIMIT 1)
    UNION ALL
    SELECT 'QR inexistente', 'ffffffffffffffffffffffff'::char(24)
)
SELECT c.caso, v.ticket_id, v.evento, v.localidad, v.asiento, v.tipo,
       v.estado_pago, v.esta_pago, v.habilita_ingreso, v.motivo
FROM casos c
LEFT JOIN ticket t ON t.ticket_id = c.ticket_id
LEFT JOIN evento e ON e.event_code = t.event_code
CROSS JOIN LATERAL fn_validar_qr(c.ticket_id,
                                 COALESCE(e.fecha_hora, timestamp '2025-02-08 20:00') - interval '1 hour') v;

-- ---------------------------------------------------------------------
-- O3. Disponibilidad de ubicaciones (asientos numerados) para relocalizacion
-- ---------------------------------------------------------------------
-- O3.a Asientos libres por sector de un evento
SELECT tribuna, sector, precio, COUNT(*) AS asientos_libres,
       string_agg(fila || numero, ', ' ORDER BY fila, numero) FILTER (WHERE fila = 'A') AS libres_fila_A
FROM fn_asientos_libres('ATS_2025_PARTIDO_1')
GROUP BY tribuna, sector, precio
ORDER BY precio;

-- O3.b Opciones de relocalizacion para un ticket numerado concreto:
--      asientos libres del mismo evento y diferencia de precio a cobrar / devolver
WITH tk AS (
    SELECT t.ticket_id, t.event_code, t.sector_id, t.mean_price, a.fila, a.numero
    FROM ticket t JOIN asiento a ON a.asiento_id = t.asiento_id
    WHERE t.event_code = 'ATS_2025_PARTIDO_1' AND t.type = 'TICKET' AND t.estado = 'activo'
    ORDER BY t.ticket_id LIMIT 1
)
SELECT tk.ticket_id, tk.fila || tk.numero AS asiento_actual,
       l.sector AS sector_destino, l.fila || l.numero AS asiento_libre,
       l.precio - tk.mean_price AS diferencia_precio,
       CASE WHEN l.sector_id = tk.sector_id THEN 'Mismo sector' ELSE 'Cambio de sector' END AS tipo_cambio
FROM tk
CROSS JOIN LATERAL fn_asientos_libres(tk.event_code) l
ORDER BY (l.sector_id <> tk.sector_id), abs(ascii(l.fila) - ascii(tk.fila)), abs(l.numero - tk.numero)
LIMIT 8;

-- O3.c Historial de relocalizaciones realizadas
SELECT r.fecha::date, r.ticket_id, e.nombre AS evento, s.sector,
       a1.fila || a1.numero AS asiento_anterior, a2.fila || a2.numero AS asiento_nuevo, r.motivo
FROM relocalizacion r
JOIN ticket  t  ON t.ticket_id   = r.ticket_id
JOIN evento  e  ON e.event_code  = t.event_code
JOIN asiento a1 ON a1.asiento_id = r.asiento_anterior
JOIN asiento a2 ON a2.asiento_id = r.asiento_nuevo
JOIN sector  s  ON s.sector_id   = a2.sector_id
ORDER BY r.fecha;

-- =====================================================================
-- Preguntas nuevas del grupo
-- =====================================================================

-- ---------------------------------------------------------------------
-- N1. ¿Que eventos tuvieron mas ausentismo (no-show)? Tickets vigentes
--     que no registraron ingreso OK, por tipo de entrada.
--     Uso: dimensionar sobreventa controlada / reventa oficial de abonos.
-- ---------------------------------------------------------------------
SELECT e.event_code, e.nombre, d.nombre AS disciplina,
       COUNT(*)                                             AS tickets_vigentes,
       COUNT(*) FILTER (WHERE t.estado = 'usado')           AS ingresaron,
       COUNT(*) FILTER (WHERE t.estado = 'activo')          AS no_show,
       ROUND(100.0 * COUNT(*) FILTER (WHERE t.estado = 'activo') / COUNT(*), 1) AS pct_no_show,
       ROUND(100.0 * COUNT(*) FILTER (WHERE t.estado = 'activo' AND tt.es_abono)
             / NULLIF(COUNT(*) FILTER (WHERE tt.es_abono), 0), 1)               AS pct_no_show_abonos,
       ROUND(100.0 * COUNT(*) FILTER (WHERE t.estado = 'activo' AND tt.es_cortesia)
             / NULLIF(COUNT(*) FILTER (WHERE tt.es_cortesia), 0), 1)            AS pct_no_show_cortesias
FROM ticket t
JOIN evento      e  ON e.event_code = t.event_code
JOIN disciplina  d  ON d.disciplina_code = e.disciplina_code
JOIN tipo_ticket tt ON tt.type = t.type
WHERE e.estado = 'finalizado' AND t.estado <> 'anulado'
GROUP BY e.event_code, e.nombre, d.nombre
ORDER BY pct_no_show DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- N2. ¿Cual es la situacion de cobranza por canal y medio de pago?
--     Tasa de rechazo de pagos y montos pendientes de acreditar.
-- ---------------------------------------------------------------------
SELECT c.canal, p.medio,
       COUNT(*)                                                    AS intentos,
       COUNT(*) FILTER (WHERE p.estado = 'aprobado')               AS aprobados,
       COUNT(*) FILTER (WHERE p.estado = 'rechazado')              AS rechazados,
       COUNT(*) FILTER (WHERE p.estado = 'pendiente')              AS pendientes,
       ROUND(100.0 * COUNT(*) FILTER (WHERE p.estado = 'rechazado') / COUNT(*), 1) AS pct_rechazo,
       SUM(ROUND(p.monto / tc.unidades_por_usd, 2)) FILTER (WHERE p.estado = 'pendiente') AS usd_pendiente
FROM pago p
JOIN compra c ON c.purchase_reference = p.purchase_reference
JOIN LATERAL (SELECT DISTINCT o.country_code
              FROM ticket t JOIN evento e ON e.event_code = t.event_code
              JOIN organizacion o ON o.sport_organization_code = e.organizacion_code
              WHERE t.purchase_reference = c.purchase_reference
              UNION
              SELECT o.country_code
              FROM compra_producto cp JOIN producto pr ON pr.producto_id = cp.producto_id
              JOIN organizacion o ON o.sport_organization_code = pr.organizacion_code
              WHERE cp.purchase_reference = c.purchase_reference
              LIMIT 1) org ON true
JOIN pais pa ON pa.country_code = org.country_code
JOIN tipo_cambio tc ON tc.moneda = pa.moneda
                   AND tc.anio = EXTRACT(YEAR FROM p.fecha_pago)
                   AND tc.mes  = EXTRACT(MONTH FROM p.fecha_pago)
GROUP BY c.canal, p.medio
ORDER BY c.canal, intentos DESC;

-- ---------------------------------------------------------------------
-- N3. ¿Cuanto aportan el merchandising y los tours por club (2024)?
--     ¿Que porcentaje de las compras con tickets suma merchandising?
-- ---------------------------------------------------------------------
WITH lineas AS (
    SELECT pr.organizacion_code, pr.tipo, cp.purchase_reference,
           cp.cantidad, cp.cantidad * cp.precio_unitario AS importe
    FROM compra_producto cp
    JOIN producto pr ON pr.producto_id = cp.producto_id
    JOIN compra   c  ON c.purchase_reference = cp.purchase_reference
    JOIN v_estado_pago_compra v ON v.purchase_reference = c.purchase_reference
    WHERE c.fecha_compra >= DATE '2024-01-01' AND c.fecha_compra < DATE '2025-01-01'
      AND v.estado_pago = 'PAGADA'
),
compras_tickets AS (
    SELECT e.organizacion_code, COUNT(DISTINCT t.purchase_reference) AS compras_con_ticket,
           COUNT(DISTINCT t.purchase_reference) FILTER (
               WHERE EXISTS (SELECT 1 FROM compra_producto cp WHERE cp.purchase_reference = t.purchase_reference)
           ) AS con_merch
    FROM ticket t
    JOIN evento e ON e.event_code = t.event_code
    JOIN tipo_ticket tt ON tt.type = t.type
    WHERE tt.type = 'TICKET' AND e.fecha_hora < DATE '2025-01-01'
    GROUP BY e.organizacion_code
)
SELECT o.nombre AS club, p.moneda,
       SUM(l.cantidad) FILTER (WHERE l.tipo = 'MERCHANDISING') AS unidades_merch,
       SUM(l.importe)  FILTER (WHERE l.tipo = 'MERCHANDISING') AS ingreso_merch,
       SUM(l.cantidad) FILTER (WHERE l.tipo = 'TOUR')          AS personas_tour,
       SUM(l.importe)  FILTER (WHERE l.tipo = 'TOUR')          AS ingreso_tours,
       ROUND(100.0 * ct.con_merch / NULLIF(ct.compras_con_ticket, 0), 1) AS pct_compras_ticket_con_merch
FROM lineas l
JOIN organizacion o ON o.sport_organization_code = l.organizacion_code
JOIN pais p ON p.country_code = o.country_code
LEFT JOIN compras_tickets ct ON ct.organizacion_code = l.organizacion_code
GROUP BY o.nombre, p.moneda, ct.con_merch, ct.compras_con_ticket
ORDER BY p.moneda, ingreso_merch DESC NULLS LAST;

-- ---------------------------------------------------------------------
-- N4. ¿Como se distribuye el ingreso al recinto? Picos por franja de
--     15 minutos y puerta, para dimensionar personal de control de acceso.
--     (Se muestran las 10 franjas mas cargadas de 2024.)
-- ---------------------------------------------------------------------
SELECT d.nombre AS disciplina,
       (EXTRACT(EPOCH FROM (e.fecha_hora - te.fecha_hora_escaneo)) / 900)::int * 15 AS minutos_antes_inicio,
       te.puerta,
       COUNT(*)                                       AS ingresos,
       ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT e.event_code), 1) AS ingresos_por_evento
FROM ticket_escaneado te
JOIN ticket t      ON t.ticket_id = te.ticket_id
JOIN evento e      ON e.event_code = t.event_code
JOIN disciplina d  ON d.disciplina_code = e.disciplina_code
WHERE te.resultado = 'OK'
GROUP BY d.nombre, minutos_antes_inicio, te.puerta
ORDER BY ingresos_por_evento DESC
LIMIT 10;
