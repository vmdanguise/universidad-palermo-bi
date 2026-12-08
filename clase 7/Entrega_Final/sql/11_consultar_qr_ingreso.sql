-- TicketUP SA | Etapa 2 | 11 - Segunda pregunta de la profesora
-- Dado un QR, ¿está pago y puede ingresar a un evento determinado?
-- SOLO CONSULTA: no crea ni cambia registros.
-- Cinco casos de prueba; modificar los códigos/identificadores en "escenarios"
-- para evaluar otros tickets y eventos.

WITH escenarios (orden, caso, codigo_qr, evento_solicitado) AS (
    VALUES
      (1, 'QR válido: pago aprobado', 'DEMO_BI_QR_TK01', 'DEMO_BI_STOCK_2026'),
      (2, 'Pago pendiente', 'DEMO_BI_QR_TK02', 'DEMO_BI_STOCK_2026'),
      (3, 'QR deshabilitado', 'DEMO_BI_QR_TK03', 'DEMO_BI_STOCK_2026'),
      (4, 'Evento distinto del ticket', 'DEMO_BI_QR_TK01',
         COALESCE((SELECT e.event_code
                   FROM ticketup.evento AS e
                   WHERE e.event_code <> 'DEMO_BI_STOCK_2026'
                   ORDER BY e.event_code LIMIT 1), 'EVENTO_NO_EXISTENTE')),
      (5, 'QR no registrado', 'DEMO_BI_QR_INEXISTENTE', 'DEMO_BI_STOCK_2026')
),
revision AS (
    SELECT
        s.orden, s.caso, s.codigo_qr, s.evento_solicitado,
        q.qr_id, q.ticket_id, q.activo,
        q.emitido_en, q.expira_en,
        u.event_code AS evento_del_ticket,
        p.estado_pago,
        COALESCE(p.estado_pago = 'APROBADO', FALSE) AS esta_pago,
        EXISTS (
           SELECT 1
           FROM ticketup.localidad AS l
           WHERE l.ubicacion_evento_id = t.ubicacion_evento_id
        ) AS sector_con_asientos,
        EXISTS (
           SELECT 1
           FROM ticketup.asignacion_localidad AS a
           JOIN ticketup.localidad AS l ON l.localidad_id = a.localidad_id
           WHERE a.ticket_id = t.ticket_id
             AND a.vigente_hasta IS NULL
             AND a.estado = 'CONFIRMADA'
             AND l.estado_fisico = 'HABILITADA'
        ) AS asiento_confirmado,
        EXISTS (
           SELECT 1 FROM ticketup.registro_acceso AS r
           WHERE r.ticket_id = q.ticket_id
             AND r.resultado = 'PERMITIDO'
        ) AS ingreso_previo
    FROM escenarios AS s
    LEFT JOIN ticketup.credencial_qr AS q
           ON q.codigo_qr = s.codigo_qr
    LEFT JOIN ticketup.ticket AS t
           ON t.ticket_id = q.ticket_id
    LEFT JOIN ticketup.ubicacion_evento AS u
           ON u.ubicacion_evento_id = t.ubicacion_evento_id
    LEFT JOIN ticketup.pago_ticket AS p
           ON p.ticket_id = t.ticket_id
),
evaluacion AS (
    SELECT *,
           (
             qr_id IS NOT NULL
             AND activo IS TRUE
             AND emitido_en <= CURRENT_TIMESTAMP
             AND (expira_en IS NULL OR expira_en > CURRENT_TIMESTAMP)
             AND evento_del_ticket = evento_solicitado
             AND esta_pago
             AND NOT ingreso_previo
             AND (NOT sector_con_asientos OR asiento_confirmado)
           ) AS puede_ingresar
    FROM revision
)
SELECT
    caso,
    codigo_qr,
    evento_solicitado,
    ticket_id,
    estado_pago,
    CASE WHEN qr_id IS NULL THEN NULL ELSE esta_pago END AS esta_pago,
    COALESCE(puede_ingresar, FALSE) AS puede_ingresar,
    CASE
      WHEN qr_id IS NULL THEN 'QR inexistente'
      WHEN activo IS NOT TRUE THEN 'QR deshabilitado'
      WHEN emitido_en > CURRENT_TIMESTAMP THEN 'QR todavía no emitido'
      WHEN expira_en IS NOT NULL AND expira_en <= CURRENT_TIMESTAMP THEN 'QR vencido'
      WHEN evento_del_ticket IS DISTINCT FROM evento_solicitado THEN 'QR de otro evento'
      WHEN NOT esta_pago THEN 'Pago no aprobado'
      WHEN ingreso_previo THEN 'Ingreso ya registrado'
      WHEN sector_con_asientos AND NOT asiento_confirmado
           THEN 'Sin asiento habilitado y confirmado'
      ELSE 'Habilitado para ingresar (simulación)'
    END AS motivo
FROM evaluacion
ORDER BY orden;
