-- TicketUP SA · Clase 3 · PREGUNTA 1 · Paso 21
-- Escenario 100% SIMULADO: 4 eventos, 5 compras y 13 tickets nuevos.
-- A: 5 ventas aprobadas de 2024 + 2 tickets de compra pendiente.
-- B: 3 ventas aprobadas de 2024.
-- C: 2 ventas aprobadas de 2024.
-- D: 1 venta aprobada de 2025 (debe excluirse del ranking 2024).
-- Se usa COP para todas las compras de esta demostración.
-- Seguro para repetir: usa códigos DEMO_BI_C3_ y no duplica compras de la prueba.
BEGIN;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM ticketup.pais WHERE country_code = 'COL')
     OR NOT EXISTS (SELECT 1 FROM ticketup.organizacion_deportiva
                    WHERE sport_organization_code = 'RCA')
     OR NOT EXISTS (SELECT 1 FROM ticketup.tipo_ticket WHERE type = 'TICKET') THEN
    RAISE EXCEPTION 'Faltan catálogos previos COL / RCA / TICKET; revisar la carga V2';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM information_schema.tables
                 WHERE table_schema='ticketup' AND table_name='compra') THEN
    RAISE EXCEPTION 'Ejecutar primero el script 20 (compras V3)';
  END IF;
END;
$$;

INSERT INTO ticketup.usuario(dim_user)
SELECT u FROM (VALUES
  ('DEMO_BI_C3_U01'), ('DEMO_BI_C3_U02'), ('DEMO_BI_C3_U03'),
  ('DEMO_BI_C3_U04'), ('DEMO_BI_C3_U05')
) x(u)
ON CONFLICT (dim_user) DO NOTHING;

INSERT INTO ticketup.evento
   (event_code, sport_organization_code, country_code, event_type,
    fecha_evento, origen_fecha)
VALUES
  ('DEMO_BI_C3_EVT_A','RCA','COL','SIMULACION',DATE '2024-04-15','SIMULADO'),
  ('DEMO_BI_C3_EVT_B','RCA','COL','SIMULACION',DATE '2024-07-20','SIMULADO'),
  ('DEMO_BI_C3_EVT_C','RCA','COL','SIMULACION',DATE '2024-11-12','SIMULADO'),
  ('DEMO_BI_C3_EVT_D','RCA','COL','SIMULACION',DATE '2025-03-15','SIMULADO')
ON CONFLICT (event_code) DO NOTHING;

-- Sectores GENERAL y VIP para mostrar que el precio depende de la ubicación.
INSERT INTO ticketup.ubicacion_evento (event_code,grandstand,sector)
SELECT v.event_code, 'TRIBUNA_DEMO', v.sector
FROM (VALUES
 ('DEMO_BI_C3_EVT_A','GENERAL'),('DEMO_BI_C3_EVT_A','VIP'),
 ('DEMO_BI_C3_EVT_B','GENERAL'),('DEMO_BI_C3_EVT_B','VIP'),
 ('DEMO_BI_C3_EVT_C','GENERAL'),('DEMO_BI_C3_EVT_C','VIP'),
 ('DEMO_BI_C3_EVT_D','GENERAL'),('DEMO_BI_C3_EVT_D','VIP')
) AS v(event_code,sector)
ON CONFLICT (event_code,grandstand,sector) DO NOTHING;

-- Las compras simuladas no se imputan a los 100.000 tickets del CSV.
DO $$
DECLARE
  lote RECORD;
  i INTEGER;
  v_compra_id BIGINT;
  v_ubicacion_id BIGINT;
  v_ticket_id TEXT;
  v_sector TEXT;
  v_precio NUMERIC(14,2);
BEGIN
  FOR lote IN
    SELECT * FROM (VALUES
      ('DEMO_BI_C3_EVT_A','DEMO_BI_C3_U01','DEMO_BI_C3_REF_A24',
       TIMESTAMPTZ '2024-03-01 12:00:00+00','APROBADA', 5),
      ('DEMO_BI_C3_EVT_B','DEMO_BI_C3_U02','DEMO_BI_C3_REF_B24',
       TIMESTAMPTZ '2024-06-10 12:00:00+00','APROBADA', 3),
      ('DEMO_BI_C3_EVT_C','DEMO_BI_C3_U03','DEMO_BI_C3_REF_C24',
       TIMESTAMPTZ '2024-10-05 12:00:00+00','APROBADA', 2),
      ('DEMO_BI_C3_EVT_A','DEMO_BI_C3_U04','DEMO_BI_C3_REF_PEND24',
       TIMESTAMPTZ '2024-03-02 12:00:00+00','PENDIENTE', 2),
      ('DEMO_BI_C3_EVT_D','DEMO_BI_C3_U05','DEMO_BI_C3_REF_D25',
       TIMESTAMPTZ '2025-02-05 12:00:00+00','APROBADA', 1)
    ) AS v(event_code,dim_user,referencia,fecha,estado,cantidad)
  LOOP
    INSERT INTO ticketup.compra
      (dim_user,fecha_compra,estado_compra,moneda,referencia_externa,origen_dato)
    SELECT lote.dim_user,lote.fecha,lote.estado,'COP',lote.referencia,'SIMULADO'
    WHERE NOT EXISTS (
       SELECT 1 FROM ticketup.compra
       WHERE referencia_externa = lote.referencia AND origen_dato = 'SIMULADO'
    );

    SELECT compra_id INTO v_compra_id
    FROM ticketup.compra
    WHERE referencia_externa = lote.referencia AND origen_dato = 'SIMULADO'
    ORDER BY compra_id
    LIMIT 1;
    IF v_compra_id IS NULL THEN
      RAISE EXCEPTION 'No se identificó la compra simulada %', lote.referencia;
    END IF;

    FOR i IN 1..lote.cantidad LOOP
      v_ticket_id := lote.referencia || '_TK' || LPAD(i::TEXT,2,'0');
      v_sector := CASE WHEN i % 2 = 0 THEN 'VIP' ELSE 'GENERAL' END;
      v_precio := CASE
        WHEN lote.event_code = 'DEMO_BI_C3_EVT_A' THEN
          CASE WHEN v_sector = 'VIP' THEN 80000 ELSE 40000 END
        WHEN lote.event_code = 'DEMO_BI_C3_EVT_B' THEN
          CASE WHEN v_sector = 'VIP' THEN 100000 ELSE 50000 END
        WHEN lote.event_code = 'DEMO_BI_C3_EVT_C' THEN
          CASE WHEN v_sector = 'VIP' THEN 60000 ELSE 30000 END
        ELSE CASE WHEN v_sector = 'VIP' THEN 40000 ELSE 20000 END
      END;

      SELECT ubicacion_evento_id INTO v_ubicacion_id
      FROM ticketup.ubicacion_evento
      WHERE event_code = lote.event_code
        AND grandstand = 'TRIBUNA_DEMO'
        AND sector = v_sector;
      IF v_ubicacion_id IS NULL THEN
        RAISE EXCEPTION 'Falta ubicación de prueba para % / %',lote.event_code,v_sector;
      END IF;

      INSERT INTO ticketup.ticket
         (ticket_id,ubicacion_evento_id,dim_user,type,
          purchase_reference,mean_price,updated_at)
      VALUES
         (v_ticket_id,v_ubicacion_id,lote.dim_user,'TICKET',
          lote.referencia,v_precio,CURRENT_TIMESTAMP::TIMESTAMP)
      ON CONFLICT (ticket_id) DO NOTHING;

      INSERT INTO ticketup.detalle_compra
         (ticket_id,compra_id,precio_lista,descuento,importe_pagado,origen_dato)
      VALUES
         (v_ticket_id,v_compra_id,v_precio,0,
          CASE WHEN lote.estado = 'APROBADA' THEN v_precio ELSE 0 END,
          'SIMULADO')
      ON CONFLICT (ticket_id) DO NOTHING;
    END LOOP;
  END LOOP;
END;
$$;
COMMIT;

SELECT COUNT(*) AS tickets_demo_clase3
FROM ticketup.ticket
WHERE ticket_id LIKE 'DEMO_BI_C3_REF_%_TK%';
-- Resultado esperado: 13.
