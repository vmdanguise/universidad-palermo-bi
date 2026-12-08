-- ============================================================================
-- TicketUP SA | Script 45: Auditoría de fuentes para página 3 (año 2024)
-- Objetivo: verificar estructuras para ventas, asistencia y fidelización.
-- Solo lectura: no crea, altera ni elimina objetos o registros.
-- Fuente: modelo operacional del esquema ticketup, scripts de clase 3.
-- IMPORTANTE: ejecutar CADA BLOQUE por separado en Supabase SQL Editor.
-- ============================================================================

-- BLOQUE 1 / 3 - Inventario de tablas de interés
-- Esperado: 11 filas; revisar que estado = PRESENTE en todas.
WITH tablas_esperadas(area, tabla) AS (
    VALUES
      ('Base original', 'stg_scanned_tickets'),
      ('Base original', 'ticket'),
      ('Eventos', 'evento'),
      ('Eventos', 'organizacion_deportiva'),
      ('Ventas', 'compra'),
      ('Ventas', 'detalle_compra'),
      ('Asistencia', 'registro_acceso'),
      ('Fidelizacion', 'equipo'),
      ('Fidelizacion', 'equipo_evento'),
      ('Fidelizacion', 'usuario_equipo'),
      ('Fidelizacion', 'usuario')
)
SELECT
    e.area,
    e.tabla,
    CASE WHEN t.table_name IS NOT NULL THEN 'PRESENTE' ELSE 'NO ENCONTRADA' END AS estado,
    (SELECT COUNT(*)
       FROM information_schema.columns c
      WHERE c.table_schema = 'ticketup'
        AND c.table_name = e.tabla) AS cantidad_columnas
FROM tablas_esperadas e
LEFT JOIN information_schema.tables t
       ON t.table_schema = 'ticketup'
      AND t.table_name = e.tabla
      AND t.table_type = 'BASE TABLE'
ORDER BY e.area, e.tabla;

-- BLOQUE 2 / 3 - Diccionario técnico (columnas y tipos)
-- Esperado: varias filas. Exportar a CSV si la captura no muestra todo.
SELECT
    table_name AS tabla,
    ordinal_position AS posicion,
    column_name AS columna,
    data_type AS tipo_dato,
    is_nullable AS admite_null
FROM information_schema.columns
WHERE table_schema = 'ticketup'
  AND table_name IN (
    'stg_scanned_tickets', 'ticket', 'evento', 'organizacion_deportiva',
    'compra', 'detalle_compra', 'registro_acceso',
    'equipo', 'equipo_evento', 'usuario_equipo', 'usuario'
  )
ORDER BY table_name, ordinal_position;

-- BLOQUE 3 / 3 - Recuento exacto de filas por tabla
-- Ejecutar SOLO si el bloque 1 confirma la presencia de TODAS las tablas.
-- Estos totales son del contenido de la tabla; NO equivalen automáticamente
-- a compras aprobadas de 2024, asistentes permitidos ni fans únicos.
SELECT 'compra' AS tabla, COUNT(*) AS filas FROM ticketup.compra
UNION ALL
SELECT 'detalle_compra', COUNT(*) FROM ticketup.detalle_compra
UNION ALL
SELECT 'registro_acceso', COUNT(*) FROM ticketup.registro_acceso
UNION ALL
SELECT 'equipo', COUNT(*) FROM ticketup.equipo
UNION ALL
SELECT 'equipo_evento', COUNT(*) FROM ticketup.equipo_evento
UNION ALL
SELECT 'usuario_equipo', COUNT(*) FROM ticketup.usuario_equipo
UNION ALL
SELECT 'evento', COUNT(*) FROM ticketup.evento
UNION ALL
SELECT 'ticket', COUNT(*) FROM ticketup.ticket
UNION ALL
SELECT 'stg_scanned_tickets', COUNT(*) FROM ticketup.stg_scanned_tickets
ORDER BY tabla;

-- Próximos pasos (NO incluidos en este script):
--   46: creación de vistas analíticas 2024, una vez comprobadas las columnas.
--   47: GRANT SELECT de vistas al usuario ticketup_dashboard_ro.
--   48: consultas de verificación y conexión con Data Studio.
-- NOTA: se distinguirán explicitamente escenarios SIMULADOS del CSV original.
