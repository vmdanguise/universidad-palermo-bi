-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Etapa 2 | Script 12
-- Prueba negativa de las reglas R10–R15: cada operación DEBE fallar.
-- Cada intento corre en un sub-bloque con EXCEPTION, que deshace sus cambios:
-- el script no deja datos nuevos.
CREATE TEMP TABLE IF NOT EXISTS resultado_pruebas (regla TEXT, prueba TEXT, resultado TEXT);
TRUNCATE resultado_pruebas;

DO $$
DECLARE
    v_ubic_csv BIGINT;
    v_loc_a1 BIGINT;
    v_loc_a5 BIGINT;
    v_qr_tk01 BIGINT;
    v_ticket_csv TEXT;
BEGIN
    SELECT l.localidad_id INTO v_loc_a1 FROM ticketup.localidad l
      JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id = l.ubicacion_evento_id
     WHERE u.event_code = 'DEMO_BI_STOCK_2026' AND l.fila = 'A' AND l.numero = '1';
    SELECT l.localidad_id INTO v_loc_a5 FROM ticketup.localidad l
      JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id = l.ubicacion_evento_id
     WHERE u.event_code = 'DEMO_BI_STOCK_2026' AND l.fila = 'A' AND l.numero = '5';
    SELECT qr_id INTO v_qr_tk01 FROM ticketup.credencial_qr WHERE codigo_qr = 'DEMO_BI_QR_TK01';
    SELECT s.ticket_id INTO v_ticket_csv FROM ticketup.stg_scanned_tickets s ORDER BY s.ticket_id LIMIT 1;

    BEGIN
        UPDATE ticketup.aforo_sector SET cupos_confirmados = capacidad_total
         WHERE ubicacion_evento_id IN (SELECT ubicacion_evento_id FROM ticketup.ubicacion_evento
                                       WHERE event_code = 'DEMO_BI_STOCK_2026');
        INSERT INTO resultado_pruebas VALUES ('R10', 'Ocupación mayor a la capacidad', 'NO BLOQUEADO');
    EXCEPTION WHEN check_violation THEN
        INSERT INTO resultado_pruebas VALUES ('R10', 'Ocupación mayor a la capacidad', 'BLOQUEADO OK');
    END;

    BEGIN
        INSERT INTO ticketup.localidad (ubicacion_evento_id, fila, numero)
        SELECT ubicacion_evento_id, 'A', '1' FROM ticketup.localidad WHERE localidad_id = v_loc_a1;
        INSERT INTO resultado_pruebas VALUES ('R11', 'Asiento duplicado', 'NO BLOQUEADO');
    EXCEPTION WHEN unique_violation THEN
        INSERT INTO resultado_pruebas VALUES ('R11', 'Asiento duplicado', 'BLOQUEADO OK');
    END;

    BEGIN
        INSERT INTO ticketup.asignacion_localidad (ticket_id, localidad_id) VALUES ('DEMO_BI_STOCK_TK01', v_loc_a5);
        INSERT INTO resultado_pruebas VALUES ('R12', 'Segunda asignación vigente del mismo ticket', 'NO BLOQUEADO');
    EXCEPTION WHEN unique_violation THEN
        INSERT INTO resultado_pruebas VALUES ('R12', 'Segunda asignación vigente del mismo ticket', 'BLOQUEADO OK');
    END;

    BEGIN
        INSERT INTO ticketup.asignacion_localidad (ticket_id, localidad_id) VALUES (v_ticket_csv, v_loc_a5);
        INSERT INTO resultado_pruebas VALUES ('R13', 'Asiento de otro evento', 'NO BLOQUEADO');
    EXCEPTION WHEN raise_exception THEN
        INSERT INTO resultado_pruebas VALUES ('R13', 'Asiento de otro evento', 'BLOQUEADO OK');
    END;

    BEGIN
        INSERT INTO ticketup.credencial_qr (ticket_id, codigo_qr) VALUES ('DEMO_BI_STOCK_TK01', 'DEMO_BI_QR_TK01_BIS');
        INSERT INTO resultado_pruebas VALUES ('R14', 'Segundo QR activo para el mismo ticket', 'NO BLOQUEADO');
    EXCEPTION WHEN unique_violation THEN
        INSERT INTO resultado_pruebas VALUES ('R14', 'Segundo QR activo para el mismo ticket', 'BLOQUEADO OK');
    END;

    BEGIN
        INSERT INTO ticketup.registro_acceso (qr_id, ticket_id, event_code, resultado)
        SELECT v_qr_tk01, 'DEMO_BI_STOCK_TK01', event_code, 'PERMITIDO'
        FROM ticketup.evento WHERE event_code <> 'DEMO_BI_STOCK_2026' ORDER BY event_code LIMIT 1;
        INSERT INTO resultado_pruebas VALUES ('R15', 'Ingreso con QR de otro evento', 'NO BLOQUEADO');
    EXCEPTION WHEN raise_exception THEN
        INSERT INTO resultado_pruebas VALUES ('R15', 'Ingreso con QR de otro evento', 'BLOQUEADO OK');
    END;

    BEGIN
        INSERT INTO ticketup.registro_acceso (qr_id, ticket_id, event_code, resultado)
        VALUES (v_qr_tk01, 'DEMO_BI_STOCK_TK01', 'DEMO_BI_STOCK_2026', 'PERMITIDO');
        INSERT INTO ticketup.registro_acceso (qr_id, ticket_id, event_code, resultado)
        VALUES (v_qr_tk01, 'DEMO_BI_STOCK_TK01', 'DEMO_BI_STOCK_2026', 'PERMITIDO');
        INSERT INTO resultado_pruebas VALUES ('R15', 'Dos ingresos PERMITIDOS del mismo ticket', 'NO BLOQUEADO');
    EXCEPTION WHEN unique_violation THEN
        INSERT INTO resultado_pruebas VALUES ('R15', 'Dos ingresos PERMITIDOS del mismo ticket', 'BLOQUEADO OK');
    END;
END;
$$;

SELECT regla, prueba, resultado FROM resultado_pruebas ORDER BY regla, prueba;
-- Esperado: 7 filas con BLOQUEADO OK.
