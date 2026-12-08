-- TICKETUP SA | Script 49 - Bloque 3
-- Validacion de vw_asistencia_2024 (SOLO LECTURA).
-- Ejecutar las dos consultas por separado para comparar sus resultados.

-- B3.1 - Totales de 2024
SELECT
    COUNT(*) AS registros_acceso,
    COALESCE(SUM(ingreso_permitido), 0) AS ingresos_permitidos,
    COALESCE(SUM(acceso_denegado), 0) AS accesos_denegados,
    COUNT(DISTINCT asistente_dim_user) FILTER (
        WHERE ingreso_permitido = 1
    ) AS asistentes_unicos_permitidos,
    COUNT(DISTINCT evento) AS eventos_con_accesos
FROM ticketup_bi.vw_asistencia_2024;

-- Esperado: 20 registros, 19 permitidos, 1 denegado,
--           11 asistentes distintos permitidos, 6 eventos.

-- B3.2 - Distribucion por entidad deportiva
SELECT
    entidad_deportiva,
    COUNT(*) AS intentos_acceso,
    COALESCE(SUM(ingreso_permitido), 0) AS ingresos_permitidos,
    COALESCE(SUM(acceso_denegado), 0) AS accesos_denegados,
    COUNT(DISTINCT evento) AS eventos_con_accesos,
    COUNT(DISTINCT asistente_dim_user) FILTER (
        WHERE ingreso_permitido = 1
    ) AS asistentes_unicos_entidad
FROM ticketup_bi.vw_asistencia_2024
GROUP BY entidad_deportiva
ORDER BY entidad_deportiva;

-- Esperado: ATS 7 ingresos permitidos; RCA 6; SAN 6, con 1 denegado.
-- NO sumar asistentes_unicos_entidad para calcular asistentes globales:
-- una persona puede aparecer en varias entidades/eventos.
