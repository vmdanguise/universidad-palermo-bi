-- [RECONSTRUIDO 06/12/2026] TicketUP SA | TP Final BI | Script 44
-- Rol de solo lectura para la herramienta BI (Metabase / Cube / Looker Studio).
-- En Supabase la contraseña se definió a mano y nunca se compartió.
-- En el entorno LOCAL de demostración se usa una contraseña conocida y documentada
-- en README.md: no reutilizarla en ningún entorno real.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ticketup_dashboard_ro') THEN
        CREATE ROLE ticketup_dashboard_ro LOGIN PASSWORD 'TicketUP-RO-Demo-2026'
            NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    END IF;
END;
$$;

DO $$
BEGIN
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO ticketup_dashboard_ro', current_database());
END;
$$;

GRANT USAGE ON SCHEMA ticketup_bi TO ticketup_dashboard_ro;
GRANT SELECT ON TABLE ticketup_bi.vw_cumplimiento_objetivos_mensuales TO ticketup_dashboard_ro;

SELECT
    has_schema_privilege('ticketup_dashboard_ro', 'ticketup_bi', 'USAGE') AS puede_ver_esquema,
    has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.vw_cumplimiento_objetivos_mensuales', 'SELECT') AS puede_leer_vista,
    has_table_privilege('ticketup_dashboard_ro', 'ticketup_bi.fact_objetivo_mensual', 'INSERT') AS puede_insertar_hechos,
    has_schema_privilege('ticketup_dashboard_ro', 'ticketup', 'USAGE') AS ve_esquema_operacional;
-- Esperado: true | true | false | false.
