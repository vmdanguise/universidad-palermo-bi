-- TICKETUP SA | Script 49 - Bloque 4
-- Habilitar SOLO LECTURA para la vista de asistencia del dashboard.
-- Ejecutar como el usuario administrador del SQL Editor de Supabase.

GRANT USAGE ON SCHEMA ticketup_bi TO ticketup_dashboard_ro;
GRANT SELECT ON TABLE ticketup_bi.vw_asistencia_2024 TO ticketup_dashboard_ro;

-- Verificacion de privilegios (ejecutar luego de los GRANT)
SELECT
    has_schema_privilege('ticketup_dashboard_ro', 'ticketup_bi', 'USAGE') AS puede_ver_esquema,
    has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.vw_asistencia_2024', 'SELECT') AS puede_leer_vista,
    has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.vw_asistencia_2024', 'INSERT') AS puede_insertar,
    has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.vw_asistencia_2024', 'UPDATE') AS puede_actualizar,
    has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.vw_asistencia_2024', 'DELETE') AS puede_eliminar;

-- Esperado: true, true, false, false, false.
