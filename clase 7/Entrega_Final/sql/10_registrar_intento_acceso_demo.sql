-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Etapa 2 | Script 10
-- Registra el intento DENEGADO del ticket TK02 (pago pendiente).
-- Es el único registro de acceso fuera del escenario de asistencia (23 = 22 + 1).
-- No se registra ingreso de TK01, para que el script 11 siga mostrándolo habilitado.
BEGIN;

INSERT INTO ticketup.registro_acceso
    (qr_id, ticket_id, event_code, fecha_intento, resultado, motivo, origen_dato)
SELECT q.qr_id, q.ticket_id, 'DEMO_BI_STOCK_2026', TIMESTAMPTZ '2026-01-20 18:30:00+00',
       'DENEGADO', 'Pago no aprobado', 'SIMULADO'
FROM ticketup.credencial_qr q
WHERE q.codigo_qr = 'DEMO_BI_QR_TK02'
  AND NOT EXISTS (SELECT 1 FROM ticketup.registro_acceso r WHERE r.ticket_id = q.ticket_id);

COMMIT;

SELECT ticket_id, event_code, resultado, motivo
FROM ticketup.registro_acceso WHERE event_code = 'DEMO_BI_STOCK_2026';
-- Esperado: 1 fila DEMO_BI_STOCK_TK02 / DENEGADO.
