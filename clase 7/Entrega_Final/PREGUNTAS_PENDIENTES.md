# Preguntas pendientes y supuestos — Entrega final TicketUP SA

Fecha: 06/12/2026. Estas preguntas se registraron mientras armaba la entrega sin poder consultarlos.
Ninguna bloquea la ejecución: en cada caso se tomó el supuesto indicado y queda marcado en los archivos.

## A. Para Carlos (vuelve el martes)

| # | Pregunta | Supuesto aplicado | Dónde impacta |
|---|----------|-------------------|---------------|
| A1 | ¿Conservás los SQL originales que faltan? Con la numeración nueva son 02, 03, 05, 07, 09, 10, 12, 14, 17, 24 (corregido), 25, 30–34, 36–42, 44, 47, 48, 49_B2, 50_B3 y 51_B5 (29 scripts). | Se **reconstruyeron** a partir del diccionario V4/V5, las reglas y los resultados esperados de los scripts originales. Cada archivo comienza con `[RECONSTRUIDO 06/12/2026]`. Se **renumeraron**: el 09 original (asignar localidades) se integró al 07; 10→09, 12→10 y 13→12. Ya no hay script 13. Los permisos 47_B3, 48_B4, 50_B5 y 51_B5 quedaron en 51_B5. Los scripts 52–54 son **nuevos** (control final y estrella `ticketup_dw`). Todas las cifras de control dan OK (38/38, ver `resultados/52_*.txt` y `54_*.txt`). Si aparecen los originales, conviene compararlos con los reconstruidos. | `sql/` |
| A2 | En 46_B2 el comentario dice "ARS 99.000.000", pero los LEEME 47/48/51 dicen 9.900.000. ¿Es una errata? | Se toma **ARS 9.900.000**, que es lo que da la base reconstruida (FID 9.330.000 + C3 570.000). | Informe, tablero |
| A3 | ¿Tenés capturas de las páginas 1 a 3 de Looker Studio? | Las evidencias se rehicieron con el tablero local de Metabase (4 páginas). **Resuelta el 07/12/2026:** se suman las capturas de las 4 páginas de Looker Studio (`evidencias/looker_studio/`). | `evidencias/` |
| A4 | Script 24: ¿cómo se repartían por entidad los 6 eventos ASI de 2024? | ATS abril + mayo; RCA julio + octubre; SAN julio + noviembre; RCA marzo 2025. Reproduce ATS 7/5, RCA 6/4, SAN 6/3, 11 personas únicas y 1 DENEGADO de SAN. | 24, vistas 49/50 |
| A5 | Script 30: ¿fechas de los eventos FID y precios por sector? | 2 eventos por equipo en 2024; Uk compra k tickets; cada 3.er ticket es VIP (ATS 35.000/75.000, RCA 30.000/65.000, SAN 25.000/55.000). Reproduce el Top 10 de las capturas (ATS_U12 580.000, RCA_U12 500.000, SAN_U12 420.000, ATS_U11 505.000...). Hay 2 compras de control fuera del universo: 1 PENDIENTE y 1 de 2023. | 30–33, 51 |
| A6 | Script 34: ¿solo cambia la moneda COP→ARS sin convertir importes? | Sí (regla R03): los importes ficticios se reinterpretan como ARS. Se documenta como limitación. | 34, informe |
| A7 | Escenario de stock (07): ¿cómo se repartían 110 = 7 + 11 + 62 + 30 entre los sectores general y numerado? | GENERAL_DEMO 100 = 6/10/60/24; NUMERADA_DEMO 10 asientos = 1 en mantenimiento, 1 reservado, 2 confirmados y 6 libres. | 07 |
| A8 | ¿El intento de acceso número 23 (fuera del escenario ASI) era del ticket TK02 con pago pendiente? | Sí, un intento DENEGADO de `DEMO_BI_STOCK_TK02`. | 10 |

## B. Para vos (al volver)

> **Actualización 07/12/2026.** Respondidas: B1 y B5 a B9. B2 a B4 se toman como aceptadas, porque no hubo objeciones. Los PDF de B6 se generaron el 07/12/2026 (`docs/pdf/`).

| # | Pregunta | Estado actual |
|---|----------|---------------|
| B1 | ¿Puedo **encender Docker Desktop** en modo contenedores Linux? | **RESUELTA:** "cambiá lo que necesites". Docker está probado de punta a punta con imágenes propias (`docker/postgres`, `docker/cube` y `docker/herramientas`). Un solo `docker compose up -d --build` carga la base (38/38 OK), levanta Metabase y Cube, arma el tablero y concilia el cubo (8/8). Ver `resultados/docker_prueba_integral.txt`. |
| B2 | Herramienta BI para la defensa: ¿Metabase local (lo que dejé armado) o volvemos a Looker Studio contra Supabase? | Se presenta Metabase local. Looker Studio queda como antecedente documentado. |
| B3 | Para la capa OLAP/"cubos" elegí **Cube** (cubo semántico con API SQL/REST). ¿Les sirve o prefieren solo las preguntas de Metabase con pivot y drill-down? | El modelo está en `cube/model/cubes/`. Corre **sin Docker** (`cube/iniciar_cube.ps1`) y concilia 8/8 cifras con el tablero (`cube/probar_cube.py`). En Windows, Cube Store falla, así que en la demo local las pre-agregaciones se guardan en PostgreSQL (esquema `ticketup_cube_preagg`, rol `ticketup_cube`). En Docker se usa Cube Store. |
| B4 | ¿Mantengo la tecnología de investigación en **Metabase** (la que usamos) o prefieren Looker Studio? | Se adaptó la investigación de Clase 6 a Metabase, con una comparación contra Looker Studio y Power BI. |
| B5 | ¿Nombres reales de los integrantes y de la cátedra para la carátula? | **RESUELTA:** Carlos Absueta E., Vicente Matías Danguise, Carlos Delgado Garay y Andrés Mercado, en orden alfabético por apellido (confirmado por el grupo). **Docente:** Ing. Rocío Vargas, tomado de las láminas de la cátedra. Cada PDF abre con una carátula que tiene el logo de la UP (`docs/recursos/logo_up.png`, sacado de palermo.edu), la materia, la docente y los integrantes. Para cambiar algún dato, se edita en las constantes de `docs/generar_pdfs.py`. El reparto de oradores del guion sigue siendo una **propuesta a confirmar**. ¿El nombre de Andrés Mercado lleva segundo nombre o segundo apellido? |
| B6 | ¿En qué formato se entrega el informe: **Markdown, Word o PDF**? | **RESPONDIDA y RESUELTA (07/12/2026): PDF.** `python docs/generar_pdfs.py` (pandoc 3.9 → HTML → Chromium) genera en `docs/pdf/` el informe (27 págs.), la investigación (17), el guion (10), la validación del prototipo (4) y la guía de Cube (15), con diagramas y capturas embebidos. |
| B7 | Diccionario V6: las reglas V4-01…V4-10 se **renumeraron como R19–R28**, y se agregaron R29–R41. ¿Les parece bien o prefieren conservar los códigos V4-xx? | **RESUELTA:** se citan las dos anotaciones ("R23 / V4-05") en el diccionario (xlsx y md, regenerados) y en el informe (sección 6, con la tabla de equivalencias). |
| B8 | La constelación dibuja solo la vista de cumplimiento. Las otras 7 vistas de 2024 en `ticketup_bi` leen del esquema operacional y solo se nombran en una nota. ¿Las dibujamos también? | **RESPONDIDA:** dibujar todas. El dibujo está en curso en `diagramas/generar_diagramas.py` (vistas en la constelación y en la estrella, más `04_Vistas_consumo`). |
| B9 | En Cube, al cruzar ventas por **equipo de afinidad**, 10 tickets (ARS 570.000) quedan sin equipo. Son los eventos DEMO_BI_C3_EVT_A, B y C, cuyos compradores no tienen afinidad declarada. Por eso RCA suma 78 tickets por equipo y 88 por club. | **RESUELTA:** la aclaración está en el guion, sección 5, pregunta 16. |

## C. Validación del trabajo de Carlos (07/12/2026)

Ver `docs/05_Validacion_Aportes_Carlos.md`. Todo lo que Carlos declara tiene evidencia, incluidas las capturas de las 4 páginas del tablero de Looker Studio. El grupo confirmó que su trabajo es correcto.

| # | Pregunta | Estado |
|---|----------|--------|
| C1 | ¿Pueden compartir las capturas de las páginas 1 a 3 del reporte de Looker Studio? | **RESUELTA (07/12/2026).** Se capturaron las 4 páginas del reporte publicado con la sesión del grupo: `evidencias/looker_studio/Pagina_1…4_*.png`. Están en el informe (10.4) y en la validación. Por indicación del grupo, el trabajo de Carlos se da por correcto y no requiere más validación. |
