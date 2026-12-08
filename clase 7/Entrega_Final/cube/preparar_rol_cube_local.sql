-- TicketUP - Rol de Cube para la demo local SIN Docker (Windows).
-- Cube Store no está soportado en Windows: las pre-agregaciones se guardan en
-- PostgreSQL (CUBEJS_EXTERNAL_DEFAULT=false), en un esquema propio de Cube.
-- El rol lee ticketup_dw / ticketup_bi y solo escribe en ticketup_cube_preagg.
-- No forma parte del modelo del TP; lo ejecuta iniciar_cube.ps1 (idempotente).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ticketup_cube') THEN
        CREATE ROLE ticketup_cube LOGIN PASSWORD 'TicketUP-Cube-Demo-2026';
    END IF;
END $$;

GRANT CONNECT ON DATABASE ticketup_tp TO ticketup_cube;
GRANT USAGE ON SCHEMA ticketup_dw, ticketup_bi TO ticketup_cube;
GRANT SELECT ON ALL TABLES IN SCHEMA ticketup_dw, ticketup_bi TO ticketup_cube;

CREATE SCHEMA IF NOT EXISTS ticketup_cube_preagg AUTHORIZATION ticketup_cube;
