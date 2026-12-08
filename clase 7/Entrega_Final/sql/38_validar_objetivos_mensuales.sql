-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 4 | Pregunta 1 | Script 38 (solo lectura)
SELECT p.periodo_id, p.nombre_mes, e.codigo_fuente AS entidad,
       o.objetivo_tickets, o.objetivo_monto_ars, o.porcentaje_cumplimiento_estimado,
       o.estimado_por, o.origen_dato
FROM ticketup_bi.fact_objetivo_mensual o
JOIN ticketup_bi.dim_periodo p ON p.periodo_id = o.periodo_id
JOIN ticketup_bi.dim_entidad_deportiva e ON e.entidad_id = o.entidad_id
ORDER BY p.periodo_id, e.codigo_fuente;
-- Esperado: 9 filas; suma objetivo_tickets 11.050; suma objetivo_monto_ars 132.500.000.

SELECT COUNT(DISTINCT periodo_id) AS periodos, COUNT(DISTINCT entidad_id) AS entidades,
       COUNT(*) AS objetivos, SUM(objetivo_tickets) AS tickets, SUM(objetivo_monto_ars) AS monto_ars
FROM ticketup_bi.fact_objetivo_mensual;
-- Esperado: 3 | 3 | 9 | 11050 | 132500000.00.
