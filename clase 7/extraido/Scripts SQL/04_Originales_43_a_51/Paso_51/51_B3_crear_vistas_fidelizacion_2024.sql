-- TICKETUP SA | SCRIPT 51 / BLOQUE 3
-- CREACION DE VISTAS ANALITICAS DE FIDELIZACION 2024
-- Ejecutar SOLO si B1 y B2 fueron revisados.
-- Crea/reemplaza vistas en ticketup_bi; no cambia las tablas operacionales.
-- Las vistas reflejan la foto actual de PostgreSQL, no una extracción materializada.

-- B3.1 | Vista base: una fila por ticket adquirido en compra APROBADA.
CREATE OR REPLACE VIEW ticketup_bi.vw_fidelizacion_detalle_2024 AS
SELECT
    c.compra_id,
    c.dim_user AS comprador_dim_user,
    dc.ticket_id,
    e.event_code AS evento,
    e.sport_organization_code AS entidad_deportiva,
    c.fecha_compra,
    e.fecha_evento,
    EXTRACT(MONTH FROM e.fecha_evento)::integer AS numero_mes,
    CASE EXTRACT(MONTH FROM e.fecha_evento)::integer
        WHEN 1 THEN 'Enero' WHEN 2 THEN 'Febrero' WHEN 3 THEN 'Marzo'
        WHEN 4 THEN 'Abril' WHEN 5 THEN 'Mayo' WHEN 6 THEN 'Junio'
        WHEN 7 THEN 'Julio' WHEN 8 THEN 'Agosto' WHEN 9 THEN 'Septiembre'
        WHEN 10 THEN 'Octubre' WHEN 11 THEN 'Noviembre' WHEN 12 THEN 'Diciembre'
    END AS nombre_mes,
    c.moneda,
    dc.importe_pagado::numeric(18,2) AS monto_invertido_ars,
    c.origen_dato AS origen_compra,
    dc.origen_dato AS origen_detalle
FROM ticketup.compra c
JOIN ticketup.detalle_compra dc ON dc.compra_id = c.compra_id
JOIN ticketup.ticket t ON t.ticket_id = dc.ticket_id
JOIN ticketup.ubicacion_evento ub ON ub.ubicacion_evento_id = t.ubicacion_evento_id
JOIN ticketup.evento e ON e.event_code = ub.event_code
WHERE c.estado_compra = 'APROBADA'
  AND c.fecha_compra >= DATE '2024-01-01'
  AND c.fecha_compra < DATE '2025-01-01'
  AND c.moneda = 'ARS'
  AND e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento < DATE '2025-01-01';

-- B3.2 | Vista Top 10 global.
CREATE OR REPLACE VIEW ticketup_bi.vw_fidelizacion_top10_global_2024 AS
WITH resumen AS (
    SELECT
        comprador_dim_user,
        COUNT(DISTINCT compra_id) AS compras_aprobadas,
        COUNT(DISTINCT ticket_id) AS tickets_comprados,
        SUM(monto_invertido_ars)::numeric(18,2) AS monto_invertido_ars
    FROM ticketup_bi.vw_fidelizacion_detalle_2024
    GROUP BY comprador_dim_user
), ordenado AS (
    SELECT
        ROW_NUMBER() OVER (
            ORDER BY tickets_comprados DESC, monto_invertido_ars DESC,
                     comprador_dim_user ASC
        ) AS posicion,
        comprador_dim_user,
        compras_aprobadas,
        tickets_comprados,
        monto_invertido_ars
    FROM resumen
)
SELECT posicion, comprador_dim_user, compras_aprobadas,
       tickets_comprados, monto_invertido_ars
FROM ordenado
WHERE posicion <= 10;

-- B3.3 | Vista Top 10 por EQUIPO DE AFINIDAD.
-- La clasificación usa la asociación declarada/simulada en usuario_equipo.
-- No equivale a compra de entradas del equipo; ese análisis requeriría
-- atribución adicional a eventos mediante equipo_evento.
CREATE OR REPLACE VIEW ticketup_bi.vw_fidelizacion_top10_equipo_2024 AS
WITH resumen AS (
    SELECT
        eq.equipo_id,
        eq.nombre_equipo,
        af.dim_user AS comprador_dim_user,
        COUNT(DISTINCT v.compra_id) AS compras_aprobadas,
        COUNT(DISTINCT v.ticket_id) AS tickets_comprados,
        SUM(v.monto_invertido_ars)::numeric(18,2) AS monto_invertido_ars
    FROM ticketup_bi.vw_fidelizacion_detalle_2024 v
    JOIN ticketup.usuario_equipo af ON af.dim_user = v.comprador_dim_user
    JOIN ticketup.equipo eq ON eq.equipo_id = af.equipo_id
    GROUP BY eq.equipo_id, eq.nombre_equipo, af.dim_user
), ordenado AS (
    SELECT
        ROW_NUMBER() OVER (
            PARTITION BY equipo_id
            ORDER BY tickets_comprados DESC, monto_invertido_ars DESC,
                     comprador_dim_user ASC
        ) AS posicion_equipo,
        equipo_id,
        nombre_equipo,
        comprador_dim_user,
        compras_aprobadas,
        tickets_comprados,
        monto_invertido_ars
    FROM resumen
)
SELECT posicion_equipo, equipo_id, nombre_equipo, comprador_dim_user,
       compras_aprobadas, tickets_comprados, monto_invertido_ars
FROM ordenado
WHERE posicion_equipo <= 10;

-- Respuesta esperada: Success. No rows returned.
