-- TicketUP SA | Script 50 - Bloque 1
-- Cantidad de eventos ORGANIZADOS por mes de 2024 (origen de fecha simulado).
-- Solo lectura. Ejecutar primero.

SELECT
    EXTRACT(MONTH FROM e.fecha_evento)::integer AS numero_mes,
    CASE EXTRACT(MONTH FROM e.fecha_evento)::integer
        WHEN 1 THEN 'Enero'
        WHEN 2 THEN 'Febrero'
        WHEN 3 THEN 'Marzo'
        WHEN 4 THEN 'Abril'
        WHEN 5 THEN 'Mayo'
        WHEN 6 THEN 'Junio'
        WHEN 7 THEN 'Julio'
        WHEN 8 THEN 'Agosto'
        WHEN 9 THEN 'Septiembre'
        WHEN 10 THEN 'Octubre'
        WHEN 11 THEN 'Noviembre'
        WHEN 12 THEN 'Diciembre'
    END AS nombre_mes,
    COUNT(DISTINCT e.event_code) AS eventos_organizados
FROM ticketup.evento AS e
WHERE e.fecha_evento >= DATE '2024-01-01'
  AND e.fecha_evento < DATE '2025-01-01'
  AND e.origen_fecha = 'SIMULADO'
GROUP BY 1, 2
ORDER BY 1;

-- Referencia de la auditoria anterior: 15 eventos de 2024 con origen_fecha SIMULADO.
-- No confundir con 9 eventos con ventas ni con 6 eventos con registros de acceso.
