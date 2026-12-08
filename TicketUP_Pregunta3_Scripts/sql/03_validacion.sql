-- =====================================================================
-- TicketUP - Script 03: controles post-carga (reconciliacion y calidad)
-- =====================================================================

-- 1) Reconciliacion: lo que entro al staging vs lo que quedo en el DW
SELECT (SELECT count(*) FROM stg.scanned_tickets_raw)              AS filas_csv,
       (SELECT count(*) FROM dw.fact_escaneo)                      AS filas_fact,
       (SELECT round(sum(mean_price::numeric), 2) FROM stg.scanned_tickets_raw) AS total_precio_csv,
       (SELECT sum(precio) FROM dw.fact_escaneo)                   AS total_precio_fact;

-- 2) Volumen por dimension
SELECT 'paises' AS dimension, count(*) FROM dw.dim_pais
UNION ALL SELECT 'organizaciones', count(*) FROM dw.dim_organizacion
UNION ALL SELECT 'eventos',        count(*) FROM dw.dim_evento
UNION ALL SELECT 'ubicaciones',    count(*) FROM dw.dim_ubicacion
UNION ALL SELECT 'tipos_entrada',  count(*) FROM dw.dim_tipo_entrada
UNION ALL SELECT 'usuarios',       count(*) FROM dw.dim_usuario
UNION ALL SELECT 'fechas',         count(*) FROM dw.dim_fecha;

-- 3) Alertas de calidad de datos (no se rechazan, se marcan para analizar)
SELECT 'referencia_compra vacia'           AS alerta, count(*) FROM dw.fact_escaneo WHERE referencia_compra IS NULL
UNION ALL
SELECT 'carga masiva BARCODE_FROM_CSV',    count(*) FROM dw.fact_escaneo WHERE es_carga_csv
UNION ALL
SELECT 'escaneo sin usuario (dim_user=0)', count(*) FROM dw.fact_escaneo f
       JOIN dw.dim_usuario u USING (usuario_key) WHERE u.es_anonimo
UNION ALL
SELECT 'TICKET pago con precio 0',         count(*) FROM dw.fact_escaneo f
       JOIN dw.dim_tipo_entrada t USING (tipo_key) WHERE t.codigo_tipo = 'TICKET' AND f.precio = 0;

-- 4) Consulta de ejemplo: asistencia y recaudacion por evento
SELECT e.codigo_evento, o.codigo_org, p.codigo_pais,
       count(*)                                   AS escaneos,
       count(*) FILTER (WHERE t.es_cortesia)      AS cortesias,
       sum(f.precio)                              AS recaudacion
FROM dw.fact_escaneo f
JOIN dw.dim_evento       e USING (evento_key)
JOIN dw.dim_organizacion o ON o.org_key  = e.org_key
JOIN dw.dim_pais         p ON p.pais_key = o.pais_key
JOIN dw.dim_tipo_entrada t USING (tipo_key)
GROUP BY 1, 2, 3
ORDER BY escaneos DESC
LIMIT 5;
