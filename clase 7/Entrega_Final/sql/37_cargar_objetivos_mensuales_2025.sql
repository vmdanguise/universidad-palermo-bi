-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 4 | Pregunta 1 | Script 37
-- Metas SIMULADAS enero–marzo 2025 para ATS, RCA y SAN (9 filas).
-- Valores tomados de la hoja "V4 Ejemplo Clase 4" del diccionario.
BEGIN;

INSERT INTO ticketup_bi.dim_periodo (periodo_id, fecha_inicio, anio, numero_mes, nombre_mes)
VALUES (202501, DATE '2025-01-01', 2025, 1, 'Enero'),
       (202502, DATE '2025-02-01', 2025, 2, 'Febrero'),
       (202503, DATE '2025-03-01', 2025, 3, 'Marzo')
ON CONFLICT (periodo_id) DO NOTHING;

INSERT INTO ticketup_bi.dim_entidad_deportiva (codigo_fuente, nombre_entidad, origen_dato)
SELECT o.sport_organization_code, 'Entidad deportiva ' || o.sport_organization_code || ' (demostración)', 'SIMULADO'
FROM ticketup.organizacion_deportiva o
WHERE o.sport_organization_code IN ('ATS', 'RCA', 'SAN')
ON CONFLICT (codigo_fuente) DO NOTHING;

INSERT INTO ticketup_bi.fact_objetivo_mensual
    (periodo_id, entidad_id, objetivo_tickets, objetivo_monto_ars,
     porcentaje_cumplimiento_estimado, estimado_por, observacion, origen_dato)
SELECT v.periodo_id, e.entidad_id, v.tickets, v.monto, v.estimado, 'ANALISTA_DEMO',
       'Meta de escenario de prueba clase 4', 'SIMULADO'
FROM (VALUES
    (202501, 'ATS', 1000, 12000000, 85), (202501, 'RCA', 1500, 18000000, 78), (202501, 'SAN',  800,  9000000, 94),
    (202502, 'ATS', 1200, 14500000, 91), (202502, 'RCA', 1600, 20000000, 82), (202502, 'SAN',  950, 11000000, 90),
    (202503, 'ATS', 1300, 15000000, 88), (202503, 'RCA', 1700, 21000000, 87), (202503, 'SAN', 1000, 12000000, 96)
) AS v(periodo_id, codigo, tickets, monto, estimado)
JOIN ticketup_bi.dim_entidad_deportiva e ON e.codigo_fuente = v.codigo
ON CONFLICT (periodo_id, entidad_id) DO NOTHING;

COMMIT;
