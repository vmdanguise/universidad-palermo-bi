-- =====================================================================
-- TicketUP - Clase 3 - Script 04: ETL  oltp  ->  dw (modelo estrella)
-- Uso:  psql -f 04_etl_oltp_a_dw.sql
-- Mismo patron que 02_carga.sql de la clase anterior:
--   abrir etl.carga_log -> cargar dimensiones (upsert) -> cargar hechos -> cerrar log.
-- Es idempotente: correrlo dos veces no duplica filas (ON CONFLICT).
-- Las dimensiones se actualizan como SCD tipo 1 (se pisa el valor anterior).
-- =====================================================================
\set ON_ERROR_STOP on

-- 0) Abrir registro de carga
INSERT INTO etl.carga_log (archivo) VALUES ('oltp -> dw (Clase 3)')
RETURNING carga_id AS carga_id \gset

BEGIN;

-- 1) Dimensiones -------------------------------------------------------
INSERT INTO dw.dim_pais (codigo_pais, nombre_pais)
SELECT country_code, country_name
FROM oltp.pais
ON CONFLICT (codigo_pais) DO UPDATE SET nombre_pais = EXCLUDED.nombre_pais;

INSERT INTO dw.dim_organizacion (codigo_org, pais_key, nombre, ciudad, nombre_pais, moneda, es_cliente)
SELECT o.sport_organization_code, dp.pais_key, o.nombre, o.ciudad, p.country_name, p.moneda, o.es_cliente
FROM oltp.organizacion o
JOIN oltp.pais     p  ON p.country_code  = o.country_code
JOIN dw.dim_pais   dp ON dp.codigo_pais  = o.country_code
ON CONFLICT (codigo_org) DO UPDATE
   SET pais_key    = EXCLUDED.pais_key,
       nombre      = EXCLUDED.nombre,
       ciudad      = EXCLUDED.ciudad,
       nombre_pais = EXCLUDED.nombre_pais,
       moneda      = EXCLUDED.moneda,
       es_cliente  = EXCLUDED.es_cliente;

-- El evento se aplana con temporada, recinto y rival (desnormalizacion de la estrella)
INSERT INTO dw.dim_evento (codigo_evento, tipo_evento, rama, org_key,
                           nombre, fecha_hora_evento, temporada, rival, recinto, estado)
SELECT e.event_code, e.event_type, e.rama, dorg.org_key,
       e.nombre, e.fecha_hora, t.codigo, rv.nombre, r.nombre, e.estado
FROM oltp.evento e
JOIN oltp.temporada          t    ON t.temporada_id = e.temporada_id
JOIN oltp.recinto            r    ON r.recinto_id   = e.recinto_id
LEFT JOIN oltp.organizacion  rv   ON rv.sport_organization_code = e.rival_code
JOIN dw.dim_organizacion     dorg ON dorg.codigo_org = e.organizacion_code
ON CONFLICT (codigo_evento) DO UPDATE
   SET tipo_evento       = EXCLUDED.tipo_evento,
       rama              = EXCLUDED.rama,
       org_key           = EXCLUDED.org_key,
       nombre            = EXCLUDED.nombre,
       fecha_hora_evento = EXCLUDED.fecha_hora_evento,
       temporada         = EXCLUDED.temporada,
       rival             = EXCLUDED.rival,
       recinto           = EXCLUDED.recinto,
       estado            = EXCLUDED.estado;

-- recinto > tribuna > sector se aplana en una sola fila (misma clave natural que la clase anterior)
INSERT INTO dw.dim_ubicacion (org_key, tribuna, sector, recinto)
SELECT dorg.org_key, upper(tr.grandstand), upper(s.sector), r.nombre
FROM oltp.sector s
JOIN oltp.tribuna        tr   ON tr.tribuna_id = s.tribuna_id
JOIN oltp.recinto        r    ON r.recinto_id  = tr.recinto_id
JOIN dw.dim_organizacion dorg ON dorg.codigo_org = r.organizacion_code
ON CONFLICT (org_key, tribuna, sector) DO UPDATE SET recinto = EXCLUDED.recinto;

INSERT INTO dw.dim_tipo_entrada (codigo_tipo, es_cortesia, es_abono, genera_ingreso)
SELECT type, es_cortesia, es_abono, genera_ingreso
FROM oltp.tipo_ticket
ON CONFLICT (codigo_tipo) DO UPDATE
   SET es_cortesia    = EXCLUDED.es_cortesia,
       es_abono       = EXCLUDED.es_abono,
       genera_ingreso = EXCLUDED.genera_ingreso;

INSERT INTO dw.dim_usuario (id_usuario_origen, es_anonimo, nombre_completo, rango_etario, pais)
SELECT u.dim_user,
       u.es_anonimo,
       CASE WHEN u.es_anonimo THEN 'Sin usuario' ELSE u.nombre || ' ' || u.apellido END,
       CASE WHEN u.fecha_nacimiento IS NULL THEN 'Sin dato'
            WHEN extract(year FROM age(date '2024-12-31', u.fecha_nacimiento)) <= 25 THEN '18-25'
            WHEN extract(year FROM age(date '2024-12-31', u.fecha_nacimiento)) <= 35 THEN '26-35'
            WHEN extract(year FROM age(date '2024-12-31', u.fecha_nacimiento)) <= 50 THEN '36-50'
            ELSE '51+' END,
       coalesce(p.country_name, 'Sin dato')
FROM oltp.usuario u
LEFT JOIN oltp.pais p ON p.country_code = u.country_code
ON CONFLICT (id_usuario_origen) DO UPDATE
   SET es_anonimo      = EXCLUDED.es_anonimo,
       nombre_completo = EXCLUDED.nombre_completo,
       rango_etario    = EXCLUDED.rango_etario,
       pais            = EXCLUDED.pais;

-- Calendario: cubre fechas de compra y fechas de evento
INSERT INTO dw.dim_fecha
SELECT to_char(d, 'YYYYMMDD')::int, d,
       extract(year FROM d), extract(quarter FROM d), extract(month FROM d),
       (ARRAY['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto',
              'Septiembre','Octubre','Noviembre','Diciembre'])[extract(month FROM d)],
       extract(day FROM d), extract(isodow FROM d),
       (ARRAY['Lunes','Martes','Miercoles','Jueves','Viernes','Sabado','Domingo'])[extract(isodow FROM d)],
       extract(isodow FROM d) IN (6, 7)
FROM generate_series(
        (SELECT least(min(c.fecha_compra), (SELECT min(fecha_hora) FROM oltp.evento))::date FROM oltp.compra c),
        (SELECT greatest(max(c.fecha_compra), (SELECT max(fecha_hora) FROM oltp.evento))::date FROM oltp.compra c),
        interval '1 day') AS g(d)
ON CONFLICT (fecha_key) DO NOTHING;

-- 2) Hecho fact_venta: 1 fila = 1 ticket vigente (los anulados no son venta) ------
INSERT INTO dw.fact_venta AS f (
    ticket_id, referencia_compra, evento_key, org_key, ubicacion_key, tipo_key, usuario_key,
    fecha_evento_key, fecha_compra_key, cantidad, cantidad_vendida, monto_local, monto_usd,
    asistio, carga_id)
SELECT tk.ticket_id,
       tk.purchase_reference::text,
       de.evento_key,
       de.org_key,
       du.ubicacion_key,
       dt.tipo_key,
       dus.usuario_key,
       to_char(e.fecha_hora,   'YYYYMMDD')::int,
       to_char(c.fecha_compra, 'YYYYMMDD')::int,
       1,
       CASE WHEN tt.genera_ingreso THEN 1 ELSE 0 END,
       tk.mean_price,
       round(tk.mean_price / tc.unidades_por_usd, 2),          -- cotizacion del mes de la compra
       CASE WHEN EXISTS (SELECT 1 FROM oltp.ticket_escaneado te
                         WHERE te.ticket_id = tk.ticket_id
                           AND te.resultado = 'OK') THEN 1 ELSE 0 END,
       :carga_id
FROM oltp.ticket tk
JOIN oltp.compra       c   ON c.purchase_reference = tk.purchase_reference
JOIN oltp.evento       e   ON e.event_code         = tk.event_code
JOIN oltp.tipo_ticket  tt  ON tt.type              = tk.type
JOIN oltp.sector       s   ON s.sector_id          = tk.sector_id
JOIN oltp.tribuna      tr  ON tr.tribuna_id        = s.tribuna_id
JOIN oltp.organizacion o   ON o.sport_organization_code = e.organizacion_code
JOIN oltp.pais         p   ON p.country_code       = o.country_code
JOIN oltp.tipo_cambio  tc  ON tc.moneda = p.moneda
                          AND tc.anio   = extract(year  FROM c.fecha_compra)
                          AND tc.mes    = extract(month FROM c.fecha_compra)
JOIN dw.dim_evento       de  ON de.codigo_evento = tk.event_code
JOIN dw.dim_ubicacion    du  ON du.org_key = de.org_key
                            AND du.tribuna = upper(tr.grandstand)
                            AND du.sector  = upper(s.sector)
JOIN dw.dim_tipo_entrada dt  ON dt.codigo_tipo       = tk.type
JOIN dw.dim_usuario      dus ON dus.id_usuario_origen = c.dim_user
WHERE tk.estado <> 'anulado'
ON CONFLICT (ticket_id) DO UPDATE
   SET evento_key       = EXCLUDED.evento_key,
       org_key          = EXCLUDED.org_key,
       ubicacion_key    = EXCLUDED.ubicacion_key,
       tipo_key         = EXCLUDED.tipo_key,
       usuario_key      = EXCLUDED.usuario_key,
       fecha_evento_key = EXCLUDED.fecha_evento_key,
       fecha_compra_key = EXCLUDED.fecha_compra_key,
       cantidad_vendida = EXCLUDED.cantidad_vendida,
       monto_local      = EXCLUDED.monto_local,
       monto_usd        = EXCLUDED.monto_usd,
       asistio          = EXCLUDED.asistio,          -- cambia cuando el fan ingresa
       carga_id         = EXCLUDED.carga_id,
       fecha_carga      = now();

-- Si un evento se suspendio despues de una carga, sus tickets anulados salen del hecho
DELETE FROM dw.fact_venta f
USING oltp.ticket tk
WHERE tk.ticket_id = f.ticket_id
  AND tk.estado = 'anulado';

-- 3) Hecho fact_evento: 1 fila = 1 evento (se recalcula desde fact_venta) ---------
INSERT INTO dw.fact_evento AS f (
    evento_key, org_key, fecha_evento_key, realizado, capacidad,
    tickets_emitidos, tickets_vendidos, cortesias, asistentes, fans_distintos,
    recaudacion_local, recaudacion_usd, carga_id)
SELECT de.evento_key,
       de.org_key,
       to_char(de.fecha_hora_evento, 'YYYYMMDD')::int,
       CASE WHEN de.estado = 'finalizado' THEN 1 ELSE 0 END,
       cap.capacidad,
       count(v.ticket_id),
       coalesce(sum(v.cantidad_vendida), 0),
       count(*) FILTER (WHERE dt.es_cortesia),
       coalesce(sum(v.asistio), 0),
       count(DISTINCT v.usuario_key) FILTER (WHERE v.asistio = 1 AND NOT dus.es_anonimo),
       coalesce(sum(v.monto_local), 0),
       coalesce(sum(v.monto_usd), 0),
       :carga_id
FROM dw.dim_evento de
JOIN (SELECT event_code, sum(capacidad) AS capacidad
      FROM oltp.evento_sector
      GROUP BY event_code) cap ON cap.event_code = de.codigo_evento
LEFT JOIN dw.fact_venta       v   ON v.evento_key   = de.evento_key
LEFT JOIN dw.dim_tipo_entrada dt  ON dt.tipo_key    = v.tipo_key
LEFT JOIN dw.dim_usuario      dus ON dus.usuario_key = v.usuario_key
GROUP BY de.evento_key, de.org_key, de.fecha_hora_evento, de.estado, cap.capacidad
ON CONFLICT (evento_key) DO UPDATE
   SET org_key           = EXCLUDED.org_key,
       fecha_evento_key  = EXCLUDED.fecha_evento_key,
       realizado         = EXCLUDED.realizado,
       capacidad         = EXCLUDED.capacidad,
       tickets_emitidos  = EXCLUDED.tickets_emitidos,
       tickets_vendidos  = EXCLUDED.tickets_vendidos,
       cortesias         = EXCLUDED.cortesias,
       asistentes        = EXCLUDED.asistentes,
       fans_distintos    = EXCLUDED.fans_distintos,
       recaudacion_local = EXCLUDED.recaudacion_local,
       recaudacion_usd   = EXCLUDED.recaudacion_usd,
       carga_id          = EXCLUDED.carga_id;

-- 4) Cerrar registro de carga
UPDATE etl.carga_log c
   SET fin             = clock_timestamp(),
       filas_leidas    = (SELECT count(*) FROM oltp.ticket),
       filas_validas   = (SELECT count(*) FROM oltp.ticket WHERE estado <> 'anulado'),
       fact_insertadas = (SELECT count(*) FROM dw.fact_venta WHERE carga_id = c.carga_id),
       estado          = 'OK'
 WHERE c.carga_id = :carga_id;

COMMIT;

-- 5) Reconciliacion rapida (mismo espiritu que 03_validacion.sql)
SELECT (SELECT count(*) FROM oltp.ticket WHERE estado <> 'anulado') AS tickets_oltp,
       (SELECT count(*) FROM dw.fact_venta)                         AS filas_fact_venta,
       (SELECT sum(mean_price) FROM oltp.ticket WHERE estado <> 'anulado') AS monto_oltp,
       (SELECT sum(monto_local) FROM dw.fact_venta)                 AS monto_fact,
       (SELECT count(*) FROM oltp.ticket_escaneado WHERE resultado = 'OK') AS ingresos_oltp,
       (SELECT sum(asistentes) FROM dw.fact_evento)                 AS ingresos_fact;
