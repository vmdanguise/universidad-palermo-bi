# Validación de los aportes de Carlos Absueta (07/12/2026)

## Método

Cada punto de la lista que envió Carlos se comparó con tres fuentes:

1. **El material que entregó:** carpeta `clase 7/extraido/`, con el informe docx, el diccionario V5, los .drawio, las capturas, los CSV exportados de Supabase y los SQL recuperados.
2. **La base reconstruida y ejecutada localmente y en Docker:** 60 pasos y 38/38 controles OK.
3. **El enunciado del TP.**

**Tablero de Looker Studio.** Las 4 páginas del reporte publicado (`datastudio.google.com/reporting/b17587c8-46e3-478e-94bf-52e9efd91de1`) se capturaron el 07/12/2026 con la sesión del grupo. Las capturas están en `evidencias/looker_studio/` y al final de este documento.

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
| 8 | Dashboard de 4 páginas en Looker Studio | Capturas de las 4 páginas del reporte publicado (`evidencias/looker_studio/Pagina_1…4_*.png`) más las 2 originales de la página 4 con el filtro ATS. | **Validado.** 1) *Cumplimiento de Tickets*: 11.050 / 10.185 → 92,17 %, brecha −865. 2) *Cumplimiento monetario*: ARS 132,5 M / 123,35 M → 93,09 %. 3) *Eventos y Asistencia*: 244 tickets, 9 eventos, ARS 9.900.000, 39 compras; 19 ingresos, 11 únicos y 1 denegado. 4) *Fidelización*: Top 10 global y por equipo, #1 ATS_U12 con 12 tickets y ARS 580.000. Filtros: entidad deportiva y período (págs. 1–2), entidad y mes del evento (pág. 3) y equipo (pág. 4). Todas las cifras coinciden con las de esta entrega. |
| 9 | Técnica OLAP Slice and Dice | Controles de filtro de las 4 páginas; captura de la página 4 con "Equipos" = ATS. | **Validado.** Los controles de entidad deportiva, período y mes recortan el cubo de vistas (*slice*), y combinados restringen dos dimensiones a la vez (*dice*). Esta entrega suma *pivot*, *roll-up*, *drill-down* y *drill-across* en Metabase y Cube. |
| 10 | Informe técnico del proyecto BI | `TicketUP_SA_Informe_Tecnico_BI_Consolidado.docx` (04/12/2026), con 9 secciones y 4 anexos. | **Validado.** Es la base del informe final V6. Su alcance **excluye expresamente** la investigación tecnológica y la presentación ("responsabilidad de otro integrante"). |

## Conclusión

La lista de Carlos es **correcta**: todo lo que declara tiene evidencia, incluidas las 4 páginas del tablero de Looker Studio, y las cifras se reproducen exactamente en la base local, en Metabase y en Cube. La entrega final amplía su trabajo, sin corregirlo: suma la estrella de detalle para ventas, asistencia y fidelidad, un set de scripts ejecutable de punta a punta y las demás técnicas OLAP.

### Rol del prototipo

El trabajo de Carlos fue el **primer prototipo** y sirvió para lo que tenía que servir: validar el modelo, las reglas, las vistas de 2024 y la conexión de BI con un rol de solo lectura en una herramienta real. También mostró una primera técnica OLAP, el *slice* por equipo. Ahí no hubo un motor de cubos: el "cubo" eran vistas SQL agregadas en Supabase, consumidas por Looker Studio con consultas personalizadas. **Después se encaró con otra herramienta (Metabase + Cube, locales y gratuitas) para probar los resultados.** Las cifras del prototipo se reprodujeron exactamente y se completaron las técnicas OLAP restantes.

### Lo que **no** estaba en el trabajo de Carlos y se completó en esta entrega

| Requisito del enunciado | Estado anterior | Cómo quedó |
|---|---|---|
| P1.b: modelo analítico de ventas, asistencia y fidelidad | Vistas sobre el modelo operacional | Estrella `ticketup_dw` (scripts 53–54) y cubo Cube |
| P3: scripts DDL e INSERT completos | 2 completos y unos 30 parciales | 59 scripts ejecutables, 38/38 controles OK |
| P5: filtros por período, club, evento y tipo | Entidad deportiva, período, mes del evento y equipo | Metabase: Período, Club, Evento, Tipo y Equipo |
| P5: técnicas OLAP | *Slice* y *dice* con los controles de filtro | *Slice*, *dice*, *pivot*, *roll-up*, *drill-down* y *drill-across* |
| Parte 2: investigación tecnológica | No hecha | `docs/03_Investigacion_Metabase.md` |
| Parte 3: presentación | No hecha | `docs/04_Guion_Presentacion.md` |
| Entorno reproducible | Supabase y Looker, en la nube y con cuenta | Notebook sin Docker y con Docker (`resultados/docker_prueba_integral.txt`) |


## Capturas del tablero de Looker Studio (prototipo de Carlos)

Capturadas el 07/12/2026 del reporte publicado. Todas las cifras corresponden a **datos simulados** `DEMO_BI_*`.

**Página 1. Cumplimiento de Tickets (enero–marzo 2025):** 11.050 objetivo / 10.185 vendidos → 92,17 %.

![Looker Studio, página 1: cumplimiento de objetivos de tickets](../evidencias/looker_studio/Pagina_1_Cumplimiento_Tickets_2025.png)

**Página 2. Cumplimiento monetario (ARS, enero–marzo 2025):** 132.500.000 / 123.350.000 → 93,09 %.

![Looker Studio, página 2: cumplimiento de objetivos monetarios](../evidencias/looker_studio/Pagina_2_Cumplimiento_Monetario_2025.png)

**Página 3. Eventos y Asistencia 2024:** 244 tickets, 9 eventos, ARS 9.900.000, 39 compras; 19 ingresos, 11 asistentes únicos y 1 acceso denegado.

![Looker Studio, página 3: eventos y asistencia 2024](../evidencias/looker_studio/Pagina_3_Eventos_y_Asistencia_2024.png)

**Página 4. Fidelización de Clientes 2024:** Top 10 general y Top 10 por equipo; #1 ATS_U12 con 12 tickets y ARS 580.000.

![Looker Studio, página 4: fidelización de clientes](../evidencias/looker_studio/Pagina_4_Fidelizacion_Clientes_2024.png)

**Página 4 con el filtro Equipos = ATS** (captura original de Carlos, *slice*):

![Looker Studio, página 4 con filtro ATS](../evidencias/looker_studio/Pagina_4_Filtro_ATS_2024.png)