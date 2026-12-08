# Validación de los aportes de Carlos Absueta (07/12/2026)

## Método

Cada punto de la lista que envió Carlos se comparó con tres fuentes:

1. **El material que entregó:** carpeta `clase 7/extraido/`, con el informe docx, el diccionario V5, los .drawio, las capturas, los CSV exportados de Supabase y los SQL recuperados.
2. **La base reconstruida y ejecutada localmente y en Docker:** 60 pasos y 38/38 controles OK.
3. **El enunciado del TP.**

**Límite de la validación.** No hubo acceso directo a Supabase ni al tablero de Looker Studio:

- El enlace `datastudio.google.com/reporting/b17587c8-…` pide iniciar sesión con `vmdanguise@gmail.com`.
- El perfil de Chrome con esa sesión estaba en uso y bloqueado.
- No se intentó extraer credenciales.

Por eso las páginas 1 a 3 del tablero se validan solo con lo que describe el informe de Carlos (ver C1 en `PREGUNTAS_PENDIENTES.md`).

## Resultado por punto

| # | Lo que informa Carlos | Evidencia revisada | Veredicto |
|---|---|---|---|
| 1 | Modelo entidad-relación (ER) | `TicketUP_Modelo_ER_V3_Clase3.drawio`: vista integral V2 (14 entidades, 16 relaciones con cardinalidad) más la ampliación V3 (equipo, equipo_evento, usuario_equipo, compra y detalle_compra), 40 aristas en total. | **Validado.** Coincide con las 20 tablas implementadas. Detalles: el ER incluye `TIPO_CAMBIO_DIARIO` como tabla *opcional*, que nunca se implementó. Tampoco muestra `stg_scanned_tickets` ni `registro_acceso.asistente_dim_user`, que se agregó después, en el script 24. El ER final regenerado está en `diagramas/01_*`. |
| 2 | Modelo dimensional | `..._V4_Constelacion_Resumen_RECONSTRUIDO.drawio` y `..._Clase4_Objetivos_P1.drawio`: `dim_periodo`, `dim_entidad_deportiva`, `fact_objetivo_mensual` y `fact_venta_mensual`. | **Validado, pero parcial.** Cubre solo el modelo de **objetivos 2025**, y el propio archivo dice "RECONSTRUIDO". El enunciado pide además un modelo analítico para ventas, asistencia y fidelidad. Carlos lo resolvió con vistas sobre el modelo operacional, sin hechos ni dimensiones. Esta entrega suma la estrella `ticketup_dw`. |
| 3 | Base de datos implementada en Supabase | Exportaciones de `information_schema` (`Inventario_8_Vistas_2026.csv` y `Detalle_88_Columnas_Vistas_2026.csv`) y el informe. | **Validado indirectamente.** Las 88 columnas de las 8 vistas exportadas de Supabase coinciden **88 de 88, en nombre y tipo**, con la base reconstruida. El conteo físico del diccionario V4 (24 tablas y 137 atributos) también coincide con el actual: `ticketup` tiene 20 tablas y 107 columnas, `ticketup_bi` 4 tablas y 30 columnas. |
| 4 | Carga de datos y pruebas | Cifras documentadas en el informe y el diccionario, y `Verificacion_Importe_ATS_U12_2024.webp`. | **Validado.** La reconstrucción reproduce todas las cifras de Carlos: ventas 2024 (39 / 244 / 9.900.000), asistencia (19 ingresos, 11 únicos), ATS_U12 con 12 tickets y ARS 580.000, y cumplimiento de 92,17 % y 93,09 %. |
| 5 | Desarrollo y validación de consultas SQL | Se recuperaron completos 2 scripts (27 y 28) más unos 30 parciales en `extraido/Scripts SQL`. La nota de Carlos `NOTA_SOBRE_SQL_FALTANTES.md` admite que **no pudo recuperar el resto** de los DDL, INSERT, vistas y permisos. | **Validado en resultados, incompleto en archivos.** Las consultas existieron, porque sus resultados están documentados, pero no se entregaron los .sql. Para tener un set ejecutable, se reconstruyeron 29 scripts, marcados `[RECONSTRUIDO 06/12/2026]`. Si Carlos los encuentra en el *SQL Editor* de Supabase, conviene compararlos (A1). |
| 6 | Creación de tablas y vistas analíticas | Las 8 vistas con 88 columnas y las 4 tablas de `ticketup_bi`. | **Validado** (ver punto 3). |
| 7 | Diccionario de datos | `TicketUP_Diccionario_V5_88_Columnas_Verificadas.xlsx`, hojas V4 y V5. | **Validado.** Es la base del diccionario final V6, que conserva sus descripciones y reglas. Las reglas V4-01 a V4-10 se citan ahora con doble referencia: R19 / V4-01 … R28 / V4-10. |
| 8 | Dashboard de 4 páginas en Looker Studio | Solo dos capturas, ambas de la **página 4**. En su informe, Carlos dice que la página 3 tiene un "desglose concreto pendiente de insertar" y que faltan las capturas de las páginas 1 a 3. | **Parcialmente validado.** La página 4 está evidenciada: Top 10 global y por equipo, con filtro ATS/RCA/SAN. Las páginas 1 y 2, de objetivos 2025, y la 3, de análisis complementarios, **no se pudieron verificar**. Tampoco consta que existan filtros por período, evento o tipo de evento, que el enunciado pide. El tablero Metabase de esta entrega cubre esos filtros. |
| 9 | Técnica OLAP Slice and Dice | Captura de la página 4 con el control "Equipos" = ATS. | **Validado como *slice*.** Filtrar por una sola dimensión, el equipo, es un *slice*. Un *dice* requiere restringir dos o más dimensiones a la vez, y no hay evidencia de eso. Alcanza para el requisito mínimo, que es ejemplificar al menos una técnica. Esta entrega suma *dice*, *pivot*, *roll-up*, *drill-down* y *drill-across* en Metabase y Cube. |
| 10 | Informe técnico del proyecto BI | `TicketUP_SA_Informe_Tecnico_BI_Consolidado.docx` (04/12/2026), con 9 secciones y 4 anexos. | **Validado.** Es la base del informe final V6. Su alcance **excluye expresamente** la investigación tecnológica y la presentación ("responsabilidad de otro integrante"). |

## Conclusión

La lista de Carlos es **correcta en lo esencial**: todo lo que declara tiene evidencia, directa o indirecta, y las cifras se reproducen exactamente. Las salvedades son tres:

- El **modelo dimensional** cubre solo objetivos, no ventas, asistencia ni fidelidad.
- Los **scripts SQL originales** no se entregaron completos.
- Del **dashboard** solo está evidenciada la página 4, y la técnica OLAP demostrada es *slice*, no *dice*.

### Rol del prototipo

El trabajo de Carlos fue el **primer prototipo** y sirvió para lo que tenía que servir: validar el modelo, las reglas, las vistas de 2024 y la conexión de BI con un rol de solo lectura en una herramienta real. También mostró una primera técnica OLAP, el *slice* por equipo. Ahí no hubo un motor de cubos: el "cubo" eran vistas SQL agregadas en Supabase, consumidas por Looker Studio con consultas personalizadas. **Después se encaró con otra herramienta (Metabase + Cube, locales y gratuitas) para probar los resultados.** Las cifras del prototipo se reprodujeron exactamente y se completaron las técnicas OLAP restantes.

### Lo que **no** estaba en el trabajo de Carlos y se completó en esta entrega

| Requisito del enunciado | Estado anterior | Cómo quedó |
|---|---|---|
| P1.b: modelo analítico de ventas, asistencia y fidelidad | Vistas sobre el modelo operacional | Estrella `ticketup_dw` (scripts 53–54) y cubo Cube |
| P3: scripts DDL e INSERT completos | 2 completos y unos 30 parciales | 59 scripts ejecutables, 38/38 controles OK |
| P5: filtros por período, club, evento y tipo | Solo filtro por equipo evidenciado | Metabase: Período, Club, Evento, Tipo y Equipo |
| P5: técnicas OLAP | *Slice* | *Slice*, *dice*, *pivot*, *roll-up*, *drill-down* y *drill-across* |
| Parte 2: investigación tecnológica | No hecha | `docs/03_Investigacion_Metabase.md` |
| Parte 3: presentación | No hecha | `docs/04_Guion_Presentacion.md` |
| Entorno reproducible | Supabase y Looker, en la nube y con cuenta | Notebook sin Docker y con Docker (`resultados/docker_prueba_integral.txt`) |
