-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Etapa 2 | Script 09
-- Estados de pago y credenciales QR de los tres tickets inventados (casos del script 11).
-- TK01: pago APROBADO + QR activo   -> habilitado.
-- TK02: pago PENDIENTE + QR activo  -> pago no aprobado.
-- TK03: pago APROBADO + QR inactivo -> QR deshabilitado.
BEGIN;

INSERT INTO ticketup.pago_ticket (ticket_id, estado_pago, importe, moneda, fecha_estado, origen_dato)
VALUES ('DEMO_BI_STOCK_TK01', 'APROBADO', 50000, 'ARS', TIMESTAMPTZ '2026-01-15 10:10:00+00', 'SIMULADO'),
       ('DEMO_BI_STOCK_TK02', 'PENDIENTE', 50000, 'ARS', TIMESTAMPTZ '2026-01-15 10:10:00+00', 'SIMULADO'),
       ('DEMO_BI_STOCK_TK03', 'APROBADO', 50000, 'ARS', TIMESTAMPTZ '2026-01-15 10:10:00+00', 'SIMULADO')
ON CONFLICT (ticket_id) DO NOTHING;

INSERT INTO ticketup.credencial_qr (ticket_id, codigo_qr, activo, emitido_en, expira_en, origen_dato)
VALUES ('DEMO_BI_STOCK_TK01', 'DEMO_BI_QR_TK01', TRUE,  TIMESTAMPTZ '2026-01-15 10:15:00+00', NULL, 'SIMULADO'),
       ('DEMO_BI_STOCK_TK02', 'DEMO_BI_QR_TK02', TRUE,  TIMESTAMPTZ '2026-01-15 10:15:00+00', NULL, 'SIMULADO'),
       ('DEMO_BI_STOCK_TK03', 'DEMO_BI_QR_TK03', FALSE, TIMESTAMPTZ '2026-01-15 10:15:00+00', NULL, 'SIMULADO')
ON CONFLICT (codigo_qr) DO NOTHING;

COMMIT;

SELECT q.codigo_qr, q.ticket_id, q.activo, p.estado_pago
FROM ticketup.credencial_qr q
JOIN ticketup.pago_ticket p ON p.ticket_id = q.ticket_id
WHERE q.codigo_qr LIKE 'DEMO_BI_QR_TK%'
ORDER BY q.codigo_qr;
