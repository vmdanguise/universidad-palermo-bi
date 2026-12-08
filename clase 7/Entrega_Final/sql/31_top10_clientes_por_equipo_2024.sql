-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 3 | Pregunta 4 | Script 31
-- Top 10 de clientes por equipo de afinidad en 2024 (solo lectura).
-- Regla R07: cantidad de tickets aprobados DESC; desempate por importe ARS DESC.
-- Regla R08: la afinidad proviene de usuario_equipo, no se infiere por la compra.
-- Se ejecuta antes de 34: no filtra moneda (todas las compras simuladas comparten
-- una sola moneda). La versión final del dashboard es la vista 51_B3 (con ARS).
WITH ventas AS (
    SELECT c.dim_user, c.compra_id, d.ticket_id, d.importe_pagado
    FROM ticketup.compra c
    JOIN ticketup.detalle_compra d ON d.compra_id = c.compra_id
    WHERE c.estado_compra = 'APROBADA'
      AND c.fecha_compra >= TIMESTAMPTZ '2024-01-01 00:00:00+00'
      AND c.fecha_compra <  TIMESTAMPTZ '2025-01-01 00:00:00+00'
), resumen AS (
    SELECT ue.equipo_id, v.dim_user,
           COUNT(DISTINCT v.ticket_id) AS tickets_aprobados_2024,
           SUM(v.importe_pagado) AS gasto_ars_2024
    FROM ventas v
    JOIN ticketup.usuario_equipo ue ON ue.dim_user = v.dim_user
    GROUP BY ue.equipo_id, v.dim_user
), ranking AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY equipo_id
                                 ORDER BY tickets_aprobados_2024 DESC, gasto_ars_2024 DESC, dim_user) AS posicion
    FROM resumen
)
SELECT equipo_id, posicion, dim_user AS cliente, tickets_aprobados_2024, gasto_ars_2024,
       'DATOS SIMULADOS' AS procedencia
FROM ranking
WHERE posicion <= 10
ORDER BY equipo_id, posicion;
-- Esperado: 30 filas; primer puesto de cada equipo U12 con 12 tickets
-- (ATS 580.000; RCA 500.000; SAN 420.000).
