-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Etapa 2 | Script 14
-- Relocalización del ticket TK03 del asiento A3 al A4 (pregunta de disponibilidad).
-- Cierra la asignación vigente (no la borra), crea la nueva y deja historial.
-- Se valida con el script 15 (original).
BEGIN;

DO $$
DECLARE
    v_a3 BIGINT;
    v_a4 BIGINT;
    v_ahora TIMESTAMPTZ := TIMESTAMPTZ '2026-01-18 09:00:00+00';
BEGIN
    SELECT MAX(l.localidad_id) FILTER (WHERE l.numero = '3'),
           MAX(l.localidad_id) FILTER (WHERE l.numero = '4')
      INTO v_a3, v_a4
    FROM ticketup.localidad l
    JOIN ticketup.ubicacion_evento u ON u.ubicacion_evento_id = l.ubicacion_evento_id
    WHERE u.event_code = 'DEMO_BI_STOCK_2026' AND u.sector = 'NUMERADA_DEMO' AND l.fila = 'A';

    IF EXISTS (SELECT 1 FROM ticketup.historial_relocalizacion
               WHERE ticket_id = 'DEMO_BI_STOCK_TK03' AND localidad_destino_id = v_a4) THEN
        RAISE NOTICE 'La relocalización A3 -> A4 ya estaba registrada';
        RETURN;
    END IF;

    UPDATE ticketup.asignacion_localidad
       SET vigente_hasta = v_ahora
     WHERE ticket_id = 'DEMO_BI_STOCK_TK03' AND localidad_id = v_a3 AND vigente_hasta IS NULL;

    INSERT INTO ticketup.asignacion_localidad (ticket_id, localidad_id, estado, vigente_desde, origen_dato)
    VALUES ('DEMO_BI_STOCK_TK03', v_a4, 'CONFIRMADA', v_ahora, 'SIMULADO');

    INSERT INTO ticketup.historial_relocalizacion
        (ticket_id, localidad_origen_id, localidad_destino_id, fecha_cambio, motivo, origen_dato)
    VALUES ('DEMO_BI_STOCK_TK03', v_a3, v_a4, v_ahora, 'Cambio solicitado por el cliente (demo)', 'SIMULADO');
END;
$$;

COMMIT;
