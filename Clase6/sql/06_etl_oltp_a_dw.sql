-- =====================================================================
-- TicketUP - TP Final - Script 06: ETL  oltp -> dw  (INSERT ... SELECT)
-- Reglas de negocio que se aplican UNA sola vez, aqui:
--   * los tickets anulados no entran al DW
--   * vendido = 1 solo si el tipo genera ingreso (TICKET, SUBSCRIPTION)
--   * asistio = 1 solo con escaneo OK (duplicados y rechazos no cuentan)
--   * montos en USD con la cotizacion del mes de la compra
--   * merchandising / tours: solo compras pagadas
-- Requiere 01..03 y 05. Es re-ejecutable (vacia y recarga el DW).
-- =====================================================================
SET search_path = dw;
BEGIN;
TRUNCATE fact_ticket, fact_evento, fact_venta_producto, fact_objetivo_venta,
         dim_fecha, dim_mes, dim_organizacion, dim_evento, dim_ubicacion, dim_cliente,
         dim_tipo_ticket, dim_canal, dim_producto RESTART IDENTITY;

-- ---------------- Dimensiones ----------------
INSERT INTO dim_fecha
SELECT to_char(d, 'YYYYMMDD')::int, d,
       EXTRACT(YEAR FROM d), CASE WHEN EXTRACT(MONTH FROM d) <= 6 THEN 1 ELSE 2 END,
       EXTRACT(QUARTER FROM d), EXTRACT(MONTH FROM d),
       (ARRAY['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto',
              'Septiembre','Octubre','Noviembre','Diciembre'])[EXTRACT(MONTH FROM d)],
       to_char(d, 'YYYY-MM'), to_char(d, 'YYYYMM')::int,
       EXTRACT(DAY FROM d), EXTRACT(ISODOW FROM d),
       (ARRAY['Lunes','Martes','Miercoles','Jueves','Viernes','Sabado','Domingo'])[EXTRACT(ISODOW FROM d)],
       EXTRACT(ISODOW FROM d) IN (6, 7)
FROM generate_series(DATE '2023-12-01', DATE '2025-12-31', INTERVAL '1 day') AS g(d);

INSERT INTO dim_mes
SELECT DISTINCT mes_key, anio, semestre, trimestre, mes, nombre_mes, anio_mes
FROM dim_fecha;

INSERT INTO dim_organizacion (codigo_org, nombre, ciudad, pais, moneda, disciplina, es_cliente)
SELECT o.sport_organization_code, o.nombre, o.ciudad, p.country_name, p.moneda, d.nombre, o.es_cliente
FROM oltp.organizacion o
JOIN oltp.pais p       ON p.country_code = o.country_code
JOIN oltp.disciplina d ON d.disciplina_code = o.disciplina_code;

INSERT INTO dim_evento (codigo, nombre, disciplina, rama, temporada, organizador, rival, es_clasico,
                        recinto, ciudad, fecha_hora, estado)
SELECT e.event_code, e.nombre, d.nombre, e.rama, t.codigo, o.nombre, COALESCE(rv.nombre, 'No aplica'),
       e.es_clasico, r.nombre, r.ciudad, e.fecha_hora, e.estado
FROM oltp.evento e
JOIN oltp.disciplina   d  ON d.disciplina_code = e.disciplina_code
JOIN oltp.temporada    t  ON t.temporada_id = e.temporada_id
JOIN oltp.organizacion o  ON o.sport_organization_code = e.organizacion_code
LEFT JOIN oltp.organizacion rv ON rv.sport_organization_code = e.rival_code
JOIN oltp.recinto      r  ON r.recinto_id = e.recinto_id;

-- categoria: el sector mas barato del recinto es POPULAR, el mas caro PALCO
INSERT INTO dim_ubicacion (sector_id, recinto, tribuna, sector, categoria, es_numerado)
SELECT s.sector_id, r.nombre, tr.grandstand, s.sector,
       CASE DENSE_RANK() OVER (PARTITION BY r.recinto_id ORDER BY pm.precio_medio)
            WHEN 1 THEN 'POPULAR' WHEN 2 THEN 'PLATEA' ELSE 'PALCO' END,
       s.es_numerado
FROM oltp.sector s
JOIN oltp.tribuna tr ON tr.tribuna_id = s.tribuna_id
JOIN oltp.recinto r  ON r.recinto_id  = tr.recinto_id
JOIN (SELECT sector_id, AVG(precio) AS precio_medio FROM oltp.evento_sector GROUP BY sector_id) pm
     ON pm.sector_id = s.sector_id;

INSERT INTO dim_cliente (dim_user, nombre_completo, pais, rango_etario, anio_alta, es_anonimo)
SELECT u.dim_user,
       CASE WHEN u.es_anonimo THEN 'Sin usuario (boleteria)' ELSE u.nombre || ' ' || u.apellido END,
       COALESCE(p.country_name, 'Sin dato'),
       CASE WHEN u.fecha_nacimiento IS NULL THEN 'Sin dato'
            WHEN age(DATE '2024-12-31', u.fecha_nacimiento) < INTERVAL '26 years' THEN '18-25'
            WHEN age(DATE '2024-12-31', u.fecha_nacimiento) < INTERVAL '36 years' THEN '26-35'
            WHEN age(DATE '2024-12-31', u.fecha_nacimiento) < INTERVAL '51 years' THEN '36-50'
            ELSE '51+' END,
       EXTRACT(YEAR FROM u.fecha_alta),
       u.es_anonimo
FROM oltp.usuario u
LEFT JOIN oltp.pais p ON p.country_code = u.country_code;

INSERT INTO dim_tipo_ticket (tipo, descripcion, es_cortesia, es_abono, genera_ingreso)
SELECT type, descripcion, es_cortesia, es_abono, genera_ingreso FROM oltp.tipo_ticket;

INSERT INTO dim_canal (canal, grupo) VALUES
    ('web', 'DIGITAL'), ('app', 'DIGITAL'), ('boleteria', 'PRESENCIAL'),
    ('cortesia', 'SIN_CARGO'), ('carga_lote', 'SIN_CARGO');

INSERT INTO dim_producto (producto_id, nombre, tipo)
SELECT producto_id, nombre, tipo FROM oltp.producto;

-- ---------------- Hechos ----------------
INSERT INTO fact_ticket
SELECT t.ticket_id, t.purchase_reference,
       to_char(e.fecha_hora,   'YYYYMMDD')::int,
       to_char(c.fecha_compra, 'YYYYMMDD')::int,
       de.evento_key, dorg.org_key, du.ubicacion_key, dc.cliente_key, dt.tipo_key, dca.canal_key,
       1,
       CASE WHEN tt.genera_ingreso THEN 1 ELSE 0 END,
       CASE WHEN tt.es_cortesia    THEN 1 ELSE 0 END,
       CASE WHEN EXISTS (SELECT 1 FROM oltp.ticket_escaneado te
                         WHERE te.ticket_id = t.ticket_id AND te.resultado = 'OK') THEN 1 ELSE 0 END,
       t.mean_price,
       ROUND(t.mean_price / tc.unidades_por_usd, 2)
FROM oltp.ticket t
JOIN oltp.compra       c   ON c.purchase_reference = t.purchase_reference
JOIN oltp.tipo_ticket  tt  ON tt.type = t.type
JOIN oltp.evento       e   ON e.event_code = t.event_code
JOIN oltp.organizacion o   ON o.sport_organization_code = e.organizacion_code
JOIN oltp.pais         p   ON p.country_code = o.country_code
JOIN oltp.tipo_cambio  tc  ON tc.moneda = p.moneda
                          AND tc.anio   = EXTRACT(YEAR  FROM c.fecha_compra)
                          AND tc.mes    = EXTRACT(MONTH FROM c.fecha_compra)
JOIN dim_evento        de   ON de.codigo      = t.event_code
JOIN dim_organizacion  dorg ON dorg.codigo_org = o.sport_organization_code
JOIN dim_ubicacion     du   ON du.sector_id   = t.sector_id
JOIN dim_cliente       dc   ON dc.dim_user    = c.dim_user
JOIN dim_tipo_ticket   dt   ON dt.tipo        = t.type
JOIN dim_canal         dca  ON dca.canal      = c.canal
WHERE t.estado <> 'anulado';

-- Snapshot por evento: incluye eventos sin ventas y la capacidad habilitada
INSERT INTO fact_evento
SELECT de.evento_key, dorg.org_key, to_char(e.fecha_hora, 'YYYYMMDD')::int,
       CASE WHEN e.estado = 'finalizado' THEN 1 ELSE 0 END,
       cap.capacidad,
       COUNT(f.ticket_id),
       COALESCE(SUM(f.vendido), 0),
       COALESCE(SUM(f.cortesia), 0),
       COALESCE(SUM(f.asistio), 0),
       COUNT(DISTINCT f.cliente_key) FILTER (WHERE f.asistio = 1 AND NOT dc.es_anonimo),
       COALESCE(SUM(f.monto_local), 0),
       COALESCE(SUM(f.monto_usd), 0)
FROM oltp.evento e
JOIN dim_evento       de   ON de.codigo = e.event_code
JOIN dim_organizacion dorg ON dorg.codigo_org = e.organizacion_code
JOIN (SELECT event_code, SUM(capacidad) AS capacidad
      FROM oltp.evento_sector GROUP BY event_code) cap ON cap.event_code = e.event_code
LEFT JOIN fact_ticket f  ON f.evento_key = de.evento_key
LEFT JOIN dim_cliente dc ON dc.cliente_key = f.cliente_key
GROUP BY de.evento_key, dorg.org_key, e.fecha_hora, e.estado, cap.capacidad;

INSERT INTO fact_venta_producto
SELECT cp.purchase_reference, dp.producto_key,
       to_char(c.fecha_compra, 'YYYYMMDD')::int,
       dorg.org_key, dc.cliente_key, dca.canal_key,
       cp.cantidad,
       cp.cantidad * cp.precio_unitario,
       ROUND(cp.cantidad * cp.precio_unitario / tc.unidades_por_usd, 2)
FROM oltp.compra_producto cp
JOIN oltp.compra       c   ON c.purchase_reference = cp.purchase_reference
JOIN oltp.v_estado_pago_compra v ON v.purchase_reference = c.purchase_reference
JOIN oltp.producto     pr  ON pr.producto_id = cp.producto_id
JOIN oltp.organizacion o   ON o.sport_organization_code = pr.organizacion_code
JOIN oltp.pais         p   ON p.country_code = o.country_code
JOIN oltp.tipo_cambio  tc  ON tc.moneda = p.moneda
                          AND tc.anio   = EXTRACT(YEAR  FROM c.fecha_compra)
                          AND tc.mes    = EXTRACT(MONTH FROM c.fecha_compra)
JOIN dim_producto      dp   ON dp.producto_id  = cp.producto_id
JOIN dim_organizacion  dorg ON dorg.codigo_org = o.sport_organization_code
JOIN dim_cliente       dc   ON dc.dim_user     = c.dim_user
JOIN dim_canal         dca  ON dca.canal       = c.canal
WHERE v.estado_pago = 'PAGADA';

-- Objetivo: el monto en USD se calcula con la cotizacion del mes objetivo
INSERT INTO fact_objetivo_venta
SELECT dorg.org_key, ov.anio * 100 + ov.mes,
       ov.tickets_objetivo, ov.monto_objetivo,
       ROUND(ov.monto_objetivo / tc.unidades_por_usd, 2),
       ov.pct_cumplimiento_estimado
FROM oltp.objetivo_venta ov
JOIN dim_organizacion dorg ON dorg.codigo_org = ov.organizacion_code
JOIN oltp.tipo_cambio tc   ON tc.moneda = dorg.moneda AND tc.anio = ov.anio AND tc.mes = ov.mes;

COMMIT;

-- ---------------- Reconciliacion OLTP vs DW ----------------
SELECT 'tickets vigentes'  AS control,
       (SELECT COUNT(*) FROM oltp.ticket WHERE estado <> 'anulado')::numeric AS oltp,
       (SELECT COUNT(*) FROM dw.fact_ticket)::numeric                      AS dw
UNION ALL
SELECT 'monto tickets (local)',
       (SELECT SUM(mean_price) FROM oltp.ticket WHERE estado <> 'anulado'),
       (SELECT SUM(monto_local) FROM dw.fact_ticket)
UNION ALL
SELECT 'ingresos OK',
       (SELECT COUNT(*) FROM oltp.ticket_escaneado WHERE resultado = 'OK'),
       (SELECT SUM(asistentes) FROM dw.fact_evento)
UNION ALL
SELECT 'objetivos club-mes',
       (SELECT COUNT(*) FROM oltp.objetivo_venta),
       (SELECT COUNT(*) FROM dw.fact_objetivo_venta);
