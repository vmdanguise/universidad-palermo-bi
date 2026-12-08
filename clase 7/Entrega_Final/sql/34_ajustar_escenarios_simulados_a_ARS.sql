-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 3 | Script 34
-- Redefine la moneda de las compras simuladas de clase 3 (scripts 21 y 30) a ARS.
-- Regla R03: NO es una conversión COP -> ARS. Los importes son ficticios y se
-- reinterpretan como pesos argentinos para comparar en una sola moneda.
-- Los pagos simulados del escenario de asistencia ya se cargaron en ARS (script 24).
BEGIN;

UPDATE ticketup.compra
   SET moneda = 'ARS'
 WHERE origen_dato = 'SIMULADO'
   AND moneda <> 'ARS'
   AND (referencia_externa LIKE 'DEMO_BI_C3_REF_%' OR referencia_externa LIKE 'DEMO_BI_C3_FID_%');

UPDATE ticketup.pago_ticket
   SET moneda = 'ARS'
 WHERE origen_dato = 'SIMULADO'
   AND ticket_id LIKE 'DEMO_BI_C3_ASI_%'
   AND moneda IS DISTINCT FROM 'ARS';

COMMIT;

SELECT moneda, COUNT(*) AS compras
FROM ticketup.compra
WHERE origen_dato = 'SIMULADO'
GROUP BY moneda;
-- Esperado: ARS 43.
