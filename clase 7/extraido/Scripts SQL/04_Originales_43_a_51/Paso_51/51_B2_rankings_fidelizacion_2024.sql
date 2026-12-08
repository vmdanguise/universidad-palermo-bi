-- TICKETUP SA | SCRIPT 51 / BLOQUE 2
-- RANKINGS DE FIDELIZACION - SOLO LECTURA
-- Ejecutar B2.1 y B2.2 por separado tras validar B1.
-- Unidad de análisis: COMPRADOR de la compra aprobada, no asistente al evento.
-- Orden: cantidad de tickets DESC, gasto en ARS DESC, identificador ASC.
-- NO se multiplica el monto de la compra por el número de tickets: se suma
-- detalle_compra.importe_pagado, una sola vez por ticket.

-- B2.1 | Top 10 de COMPRADORES a nivel TICKETERA durante 2024.
WITH ventas AS (
    SELECT
        c.dim_user AS comprador_dim_user,
        c.compra_id,
        dc.ticket_id,
        dc.importe_pagado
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
      AND e.fecha_evento < DATE '2025-01-01'
), resumen AS (
    SELECT
        comprador_dim_user,
        COUNT(DISTINCT compra_id) AS compras_aprobadas,
        COUNT(DISTINCT ticket_id) AS tickets_comprados,
        SUM(importe_pagado)::numeric(18,2) AS monto_invertido_ars
    FROM ventas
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
SELECT * FROM ordenado
WHERE posicion <= 10
ORDER BY posicion;

-- B2.2 | Top 10 POR EQUIPO DE AFINIDAD (usuario_equipo), no por entidad/club.
-- Se computan las compras totales del usuario afiliado en 2024;
-- NO implica que compró entradas para partidos de su equipo.
-- Un usuario puede aparecer en varios equipos si tiene varias afinidades.
WITH ventas AS (
    SELECT
        c.dim_user AS comprador_dim_user,
        c.compra_id,
        dc.ticket_id,
        dc.importe_pagado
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
      AND e.fecha_evento < DATE '2025-01-01'
), resumen AS (
    SELECT
        eq.equipo_id,
        eq.nombre_equipo,
        af.dim_user AS comprador_dim_user,
        COUNT(DISTINCT v.compra_id) AS compras_aprobadas,
        COUNT(DISTINCT v.ticket_id) AS tickets_comprados,
        SUM(v.importe_pagado)::numeric(18,2) AS monto_invertido_ars
    FROM ventas v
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
SELECT * FROM ordenado
WHERE posicion_equipo <= 10
ORDER BY equipo_id, posicion_equipo;
