-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Clase 3 | Pregunta 4 | Script 32
-- Top 10 de clientes de toda la ticketera en 2024 (solo lectura). Mismas reglas que 31,
-- sin exigir afinidad: participa cualquier comprador con compras aprobadas.
WITH resumen AS (
    SELECT c.dim_user,
           COUNT(DISTINCT c.compra_id) AS compras_aprobadas_2024,
           COUNT(DISTINCT d.ticket_id) AS tickets_aprobados_2024,
           SUM(d.importe_pagado) AS gasto_ars_2024
    FROM ticketup.compra c
    JOIN ticketup.detalle_compra d ON d.compra_id = c.compra_id
    WHERE c.estado_compra = 'APROBADA'
      AND c.fecha_compra >= TIMESTAMPTZ '2024-01-01 00:00:00+00'
      AND c.fecha_compra <  TIMESTAMPTZ '2025-01-01 00:00:00+00'
    GROUP BY c.dim_user
)
SELECT ROW_NUMBER() OVER (ORDER BY tickets_aprobados_2024 DESC, gasto_ars_2024 DESC, dim_user) AS posicion,
       dim_user AS cliente, compras_aprobadas_2024, tickets_aprobados_2024, gasto_ars_2024,
       'DATOS SIMULADOS' AS procedencia
FROM resumen
ORDER BY posicion
LIMIT 10;
-- Esperado: ATS_U12, RCA_U12, SAN_U12 (12 tickets), luego U11 y U10 de cada equipo y ATS_U09.
