-- SQL PERSONALIZADA para el conector PostgreSQL de Google Data Studio.
-- Copiar SOLAMENTE la consulta SELECT siguiente (sin estos comentarios).
-- No colocar punto y coma si la interfaz advierte sobre SQL embebido.
SELECT
    periodo_id,
    entidad_deportiva,
    objetivo_tickets,
    tickets_vendidos,
    cumplimiento_estimado_analista_pct,
    cumplimiento_real_tickets_pct,
    cumplimiento_real_monto_pct,
    origen_objetivo,
    origen_venta
FROM ticketup_bi.vw_cumplimiento_objetivos_mensuales
WHERE periodo_id BETWEEN 202501 AND 202503
  AND entidad_deportiva IN ('ATS', 'RCA', 'SAN')
