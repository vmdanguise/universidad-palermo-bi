-- [RECONSTRUIDO 06/12/2026] TicketUP SA | TP Final BI | Script 51 - Bloque 5
-- Consolida los permisos de solo lectura de las vistas 2024 (equivale a 47_B3, 48_B4,
-- 50_B5 y 51_B5 originales). 49_B4 (original) ya otorgó vw_asistencia_2024.
GRANT USAGE ON SCHEMA ticketup_bi TO ticketup_dashboard_ro;
GRANT SELECT ON TABLE
    ticketup_bi.vw_ventas_eventos_2024,
    ticketup_bi.vw_detalle_ventas_2024,
    ticketup_bi.vw_asistencia_2024,
    ticketup_bi.vw_actividad_mensual_2024,
    ticketup_bi.vw_fidelizacion_detalle_2024,
    ticketup_bi.vw_fidelizacion_top10_global_2024,
    ticketup_bi.vw_fidelizacion_top10_equipo_2024
TO ticketup_dashboard_ro;

SELECT v.table_name AS vista,
       has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.' || v.table_name, 'SELECT') AS puede_leer,
       has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.' || v.table_name, 'INSERT') AS puede_insertar,
       has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.' || v.table_name, 'UPDATE') AS puede_actualizar,
       has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.' || v.table_name, 'DELETE') AS puede_eliminar
FROM information_schema.views v
WHERE v.table_schema = 'ticketup_bi'
ORDER BY v.table_name;
-- Esperado: 8 vistas con true | false | false | false.
