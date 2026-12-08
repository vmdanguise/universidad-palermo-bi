-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 4 | Pregunta 2 | Script 40
-- Nueve resúmenes de ventas SIMULADOS enero–marzo 2025 (10.185 tickets, ARS 123.350.000).
-- Valores de la hoja "V4 Ejemplo Clase 4". No se derivan del CSV ni de compra.
BEGIN;

INSERT INTO ticketup_bi.fact_venta_mensual
    (periodo_id, entidad_id, tickets_vendidos, monto_vendido_ars, origen_dato, referencia_carga, observacion)
SELECT v.periodo_id, e.entidad_id, v.tickets, v.monto, 'SIMULADO', 'DEMO_C4_VENTAS_2025',
       'Resumen mensual simulado para el ejemplo de clase 4'
FROM (VALUES
    (202501, 'ATS',  870, 10700000), (202501, 'RCA', 1210, 14900000), (202501, 'SAN',  775,  8950000),
    (202502, 'ATS', 1160, 14000000), (202502, 'RCA', 1320, 16750000), (202502, 'SAN',  920, 10600000),
    (202503, 'ATS', 1410, 16400000), (202503, 'RCA', 1510, 18700000), (202503, 'SAN', 1010, 12350000)
) AS v(periodo_id, codigo, tickets, monto)
JOIN ticketup_bi.dim_entidad_deportiva e ON e.codigo_fuente = v.codigo
ON CONFLICT (periodo_id, entidad_id) DO NOTHING;

COMMIT;

SELECT COUNT(*) AS filas, SUM(tickets_vendidos) AS tickets, SUM(monto_vendido_ars) AS monto_ars
FROM ticketup_bi.fact_venta_mensual WHERE referencia_carga = 'DEMO_C4_VENTAS_2025';
-- Esperado: 9 | 10185 | 123350000.00.
