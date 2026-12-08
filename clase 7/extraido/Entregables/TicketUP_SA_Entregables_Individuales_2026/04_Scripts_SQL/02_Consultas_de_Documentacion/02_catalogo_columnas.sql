-- Consulta de auditoría documental. Solo lectura.
SELECT c.table_name AS vista, c.ordinal_position AS posicion, c.column_name AS columna,
       c.data_type AS tipo_dato, c.is_nullable AS admite_nulos
FROM information_schema.columns c
WHERE c.table_schema = 'ticketup_bi'
  AND c.table_name IN (SELECT table_name FROM information_schema.views WHERE table_schema='ticketup_bi')
ORDER BY c.table_name, c.ordinal_position;
