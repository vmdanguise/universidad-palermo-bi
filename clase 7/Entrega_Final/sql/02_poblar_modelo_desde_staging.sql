-- [RECONSTRUIDO 06/12/2026] TicketUP SA | Actividad inicial | Script 02
-- Original no disponible: reconstruido a partir del diccionario V4 (hoja "Mapa CSV")
-- y de los controles esperados del script 04.
-- Requisito previo: 01 ejecutado y CSV importado en ticketup.stg_scanned_tickets
-- (el ejecutor ejecutar_entrega.py hace la importación con COPY).
-- Normaliza staging en las 7 tablas iniciales. No modifica staging.
BEGIN;

INSERT INTO ticketup.pais (country_code, country_name)
SELECT DISTINCT ON (country_code) country_code, country_name
FROM ticketup.stg_scanned_tickets
WHERE country_code IS NOT NULL
ORDER BY country_code, country_name
ON CONFLICT (country_code) DO NOTHING;

INSERT INTO ticketup.organizacion_deportiva (sport_organization_code)
SELECT DISTINCT sport_organization_code
FROM ticketup.stg_scanned_tickets
WHERE sport_organization_code IS NOT NULL
ON CONFLICT DO NOTHING;

INSERT INTO ticketup.evento (event_code, sport_organization_code, country_code, event_type)
SELECT DISTINCT ON (event_code) event_code, sport_organization_code, country_code, event_type
FROM ticketup.stg_scanned_tickets
ORDER BY event_code
ON CONFLICT (event_code) DO NOTHING;

INSERT INTO ticketup.ubicacion_evento (event_code, grandstand, sector)
SELECT DISTINCT event_code, grandstand, sector
FROM ticketup.stg_scanned_tickets
ON CONFLICT (event_code, grandstand, sector) DO NOTHING;

-- dim_user = '0' o vacío se considera no atribuible: no entra al catálogo.
INSERT INTO ticketup.usuario (dim_user)
SELECT DISTINCT BTRIM(dim_user)
FROM ticketup.stg_scanned_tickets
WHERE dim_user IS NOT NULL AND BTRIM(dim_user) NOT IN ('0', '')
ON CONFLICT DO NOTHING;

INSERT INTO ticketup.tipo_ticket (type)
SELECT DISTINCT type FROM ticketup.stg_scanned_tickets
ON CONFLICT DO NOTHING;

INSERT INTO ticketup.ticket
    (ticket_id, ubicacion_evento_id, dim_user, type, purchase_reference, mean_price, updated_at)
SELECT s.ticket_id,
       u.ubicacion_evento_id,
       CASE WHEN s.dim_user IS NULL OR BTRIM(s.dim_user) IN ('0', '') THEN NULL
            ELSE BTRIM(s.dim_user) END,
       s.type,
       s.purchase_reference,
       s.mean_price::NUMERIC(14,6),
       s.updated_at::TIMESTAMP(6)
FROM ticketup.stg_scanned_tickets s
JOIN ticketup.ubicacion_evento u
  ON u.event_code = s.event_code AND u.grandstand = s.grandstand AND u.sector = s.sector
ON CONFLICT (ticket_id) DO NOTHING;

COMMIT;

SELECT
  (SELECT COUNT(*) FROM ticketup.pais) AS paises,
  (SELECT COUNT(*) FROM ticketup.organizacion_deportiva) AS organizaciones,
  (SELECT COUNT(*) FROM ticketup.evento) AS eventos,
  (SELECT COUNT(*) FROM ticketup.ubicacion_evento) AS ubicaciones,
  (SELECT COUNT(*) FROM ticketup.usuario) AS usuarios,
  (SELECT COUNT(*) FROM ticketup.tipo_ticket) AS tipos_ticket,
  (SELECT COUNT(*) FROM ticketup.ticket) AS tickets;
-- Esperado: 2 | 9 | 35 | 518 | 21893 | 5 | 100000.
