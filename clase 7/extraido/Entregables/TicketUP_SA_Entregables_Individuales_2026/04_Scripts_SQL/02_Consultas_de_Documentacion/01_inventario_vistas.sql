-- Consulta de auditoría documental. Solo lectura.
SELECT v.table_schema AS esquema, v.table_name AS vista, COUNT(c.column_name) AS cantidad_columnas
FROM information_schema.views v
LEFT JOIN information_schema.columns c ON c.table_schema = v.table_schema AND c.table_name = v.table_name
WHERE v.table_schema = 'ticketup_bi'
GROUP BY v.table_schema, v.table_name
ORDER BY v.table_name;
