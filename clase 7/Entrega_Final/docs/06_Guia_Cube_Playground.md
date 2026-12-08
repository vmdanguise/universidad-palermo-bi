# TicketUP SA – Guía paso a paso del Cube Playground

**Docente:** Ing. Rocío Vargas  
**Integrantes:** Carlos Alfredo Absueta Escalona · Vicente Matías Danguise · Carlos Emanuel Delgado Garay · Juan Andrés Mercado  
**Herramienta:** Cube Core v1.8 (cubo OLAP / capa semántica), sobre la estrella `ticketup_dw` y la constelación `ticketup_bi`.  
**Datos:** escenarios **simulados** `DEMO_BI_*` (2024 y 2025).

Esta guía muestra, desde la pantalla vacía hasta el resultado, cómo hacer en el Playground cada operación OLAP. En cada captura, el **recuadro rojo** marca el control que hay que tocar. Las capturas se generan solas con `python cube/guia_playground.py`, así que reflejan la versión real del cubo.

| # | Operación | Resultado esperado |
|---|---|---|
| 1 | Roll-up evento → club | ATS 78 · RCA 88 · SAN 78 = 244 tickets |
| 2 | Drill-down club → evento | EVT_ATS_2: 57 tickets / ARS 2.675.000 |
| 3 | Drill-down año → mes | tickets por mes y club (pre-agregación) |
| 4 | Pivot | meses × clubes, rotable |
| 5 | Slice asistencia 2024 | ATS 7/5 · RCA 6/4 · SAN 6/3 · 11 únicos |
| 6 | Dice club × sector | ATS 56/22 · RCA 62/26 (GENERAL/VIP) |
| 7 | KPI no aditivo | 92,17 % tickets · 93,09 % monto |
| 8 | SQL generado y APIs | SQL, SQL API y REST de la misma consulta |

**Antes de empezar:** el entorno tiene que estar levantado (`levantar.ps1` en la raíz del repo). Cube en http://localhost:4010 (Docker) o http://localhost:4000 (sin Docker). No pide usuario.


## 0. Abrir el Playground y conocer la pantalla

**Paso 1.** Abrir **http://localhost:4010** (Docker) o http://localhost:4000 (sin Docker). Se abre la pestaña **Playground**.

![Paso 1](../evidencias/cube/guia/01_pantalla_vacia.png)

> A la izquierda, los **6 cubos**: `accesos`, `clientes`, `eventos`, `objetivos`, `ubicaciones` y `ventas`. A la derecha, las secciones **Filters**, **Chart** y las pestañas de resultado. Todavía no hay consulta: *No results available*.

**Paso 2.** Clic en el cubo **ventas** para desplegar sus miembros.

![Paso 2](../evidencias/cube/guia/02_miembros_del_cubo.png)

> Cada icono indica el tipo de miembro: **#** medida (lo que se suma: `tickets`, `monto`, `compras`), **Aa** dimensión de texto, **reloj** dimensión de tiempo (`fecha_evento`) y **embudo** segmento (`universo_2024` = ventas aprobadas 2024 en ARS).


## 1. Primera consulta y ROLL-UP: tickets por club

**Paso 3.** Clic en la medida **# tickets**.

![Paso 3](../evidencias/cube/guia/03_elegir_medida.png)

> La medida queda resaltada en color arena y se agrega a la consulta.

**Paso 4.** Clic en el segmento **universo_2024**.

![Paso 4](../evidencias/cube/guia/04_elegir_segmento.png)

> Aparece como filtro en **Filters**: limita al mismo universo que usan las vistas del tablero de Metabase.

**Paso 5.** Desplegar el cubo **eventos** y hacer clic en la dimensión **Aa club**.

![Paso 5](../evidencias/cube/guia/05_elegir_dimension.png)

> `eventos` es una dimensión conformada: la comparten los cubos de ventas y de accesos.

**Paso 6.** Clic en **Run Query**.

![Paso 6](../evidencias/cube/guia/06_run_query.png)

> El botón se habilita en cuanto la consulta tiene al menos una medida o dimensión.

**Paso 7.** Abrir **Chart** y elegir **Bar**.

![Paso 7](../evidencias/cube/guia/07_resultado_rollup.png)

> **Resultado:** ATS 78 · RCA 88 · SAN 78 = **244 tickets**. Es un *roll-up*: los tickets de cada evento se suben al nivel club. Arriba a la derecha, el **rayo** indica que respondió la pre-agregación `mensual_por_club_2024`.


## 2. DRILL-DOWN: de club (ATS) a sus eventos

**Paso 8.** Pasar el mouse sobre **club** y hacer clic en su **embudo** para filtrarlo.

![Paso 8](../evidencias/cube/guia/08_filtro_embudo.png)

> Se agrega un filtro `eventos.club` en **Filters**.

**Paso 9.** En el filtro elegir el operador **equals** y escribir **ATS**.

![Paso 9](../evidencias/cube/guia/09_filtro_ats.png)

> El filtro queda `eventos.club equals ATS`.

**Paso 10.** Bajar un nivel: clic en **club** para quitarlo de las dimensiones (el filtro queda) y clic en **Aa evento** (con *Show all members* si no se ve).

![Paso 10](../evidencias/cube/guia/10_cambiar_nivel.png)

> Se reemplaza el nivel club por el nivel evento de la misma jerarquía.

**Paso 11.** Agregar también **# monto** y hacer clic en **Run Query**.

![Paso 11](../evidencias/cube/guia/11_resultado_drilldown.png)

> **Resultado:** `DEMO_BI_C3_FID_EVT_ATS_2` con 57 tickets y ARS 2.675.000, y `..._ATS_1` con 21 tickets y ARS 935.000 (suman los 78 de ATS).


## 3. DRILL-DOWN en el tiempo: año > mes

**Paso 12.** Volver a la consulta por club. En **ventas** desplegar el reloj **fecha_evento** y elegir **month**.

![Paso 12](../evidencias/cube/guia/12_granularidad.png)

> La jerarquía de tiempo es year > quarter > month > week > day. Elegir *month* es bajar dos niveles desde el año.

**Paso 13.** En **Filters**, en la fila de `ventas.fecha_evento`, elegir **Custom** y el rango **2024-01-01 — 2024-12-31**.

![Paso 13](../evidencias/cube/guia/13_rango_fechas.png)

> El filtro de fecha es el *slice* temporal (año 2024).

**Paso 14.** **Run Query** y elegir **Bar**.

![Paso 14](../evidencias/cube/guia/14_resultado_mensual.png)

> **Resultado:** tickets por mes del evento y club. Picos de 57 en agosto (SAN), septiembre (ATS) y diciembre (RCA). La consulta usa la pre-agregación mensual (rayo).


## 4. PIVOT: rotar meses y clubes

**Paso 15.** Con la misma consulta, en **Chart** elegir **Table**.

![Paso 15](../evidencias/cube/guia/15_tabla_cruzada.png)

> La tabla cruzada muestra los **meses en filas** y los **clubes en columnas**.

**Paso 16.** Abrir **Pivot**: arrastrar `eventos.club` de **Y axis** (columnas) a **X axis** (filas) y `ventas.fecha_evento` de **X axis** a **Y axis**.

![Paso 16](../evidencias/cube/guia/16_configurar_pivot.png)

> Rotar los ejes no cambia los datos, solo la presentación: eso es *pivoting*.

**Paso 17.** Ejes después de arrastrar.

![Paso 17](../evidencias/cube/guia/17_pivot_rotado.png)

> Club queda en **X axis** (filas); mes y medidas en **Y axis** (columnas).

**Paso 18.** Cerrar el panel **Pivot**.

![Paso 18](../evidencias/cube/guia/18_resultado_pivot.png)

> **Resultado:** ahora los **clubes están en filas** y los **meses en columnas**. Los datos son los mismos (244 tickets).


## 5. SLICE: asistencia del año 2024

**Paso 19.** **Reset** (arriba a la izquierda) y desplegar el cubo **accesos**. Elegir **# ingresos**, **# fans_unicos** y **# denegados**.

![Paso 19](../evidencias/cube/guia/19_cubo_accesos.png)

> Es otro hecho (intentos de lectura de QR) que comparte la dimensión `eventos`.

**Paso 20.** Agregar **eventos › club**, filtrar `accesos.fecha_evento` en 2024 (Custom) y **Run Query**.

![Paso 20](../evidencias/cube/guia/20_resultado_slice.png)

> **Resultado:** ingresos / fans únicos: ATS 7/5 · RCA 6/4 · SAN 6/3. **ATS es el club que más convocó.** 5 + 4 + 3 = 12, pero el total es **11 únicos**: el conteo distinto no es aditivo.


## 6. DICE: sub-cubo de dos clubes por sector

**Paso 21.** Medida **tickets** + segmento **universo_2024**; dimensiones **eventos › club** y **ubicaciones › sector**; filtro `eventos.club equals` **ATS** y **RCA** (dos valores).

![Paso 21](../evidencias/cube/guia/21_dos_dimensiones.png)

> Restringir dos o más dimensiones a la vez es un *dice*.

**Paso 22.** **Run Query** y **Bar**.

![Paso 22](../evidencias/cube/guia/22_resultado_dice.png)

> **Resultado:** ATS GENERAL 56 · VIP 22 (= 78) y RCA GENERAL 62 · VIP 26 (= 88). SAN queda afuera del sub-cubo.


## 7. KPI no aditivo: cumplimiento de objetivos 2025

**Paso 23.** Cubo **objetivos**: medidas objetivo_tickets, tickets_vendidos, cumplimiento_tickets_pct y cumplimiento_monto_pct, por **club**.

![Paso 23](../evidencias/cube/guia/23_kpi_por_club.png)

> **Resultado:** ATS 98,29 % · RCA 84,17 % · SAN 98,36 % (tickets).

**Paso 24.** *Roll-up* al total: quitar la dimensión **club** y volver a ejecutar.

![Paso 24](../evidencias/cube/guia/24_kpi_total.png)

> **Resultado:** 11.050 / 10.185 → **92,17 %** en tickets y **93,09 %** en monto. El promedio de los tres % daría 93,61 %: Cube recalcula Σ vendido / Σ objetivo en cada nivel, por eso el total es correcto.


## 8. La capa semántica: SQL generado y APIs

**Paso 25.** Con cualquier consulta ejecutada, abrir la pestaña **Generated SQL**.

![Paso 25](../evidencias/cube/guia/25_generated_sql.png)

> Es el SQL que Cube arma a partir del modelo YAML (en este caso, contra la pre-agregación).

**Paso 26.** Pestaña **SQL API**.

![Paso 26](../evidencias/cube/guia/26_sql_api.png)

> La misma consulta en SQL con `MEASURE(...)`, para usarla desde Metabase, psql o cualquier cliente PostgreSQL (puerto 15433 en Docker, usuario `cube` / `cube`).

**Paso 27.** Pestaña **REST API**.

![Paso 27](../evidencias/cube/guia/27_rest_api.png)

> La misma consulta como JSON para `/cubejs-api/v1/load`: una métrica definida una vez, servida a todas las herramientas.


## Atajos y problemas frecuentes

| Situación | Qué hacer |
|---|---|
| No aparece un miembro | Usar **Show all members** o el buscador *Search cubes and members*. |
| *Run Query* está gris | La consulta no tiene medidas ni dimensiones todavía. |
| El rayo dice *not accelerated* | La consulta no encaja con una pre-agregación; igual responde, leyendo la tabla de hechos. |
| Empezar de cero | Botón **Reset** o pestaña nueva con **+**. |
| Volver a una consulta | La URL del navegador guarda la consulta completa: se puede copiar y compartir. |
| RCA da 78 en vez de 88 | Pasa al cruzar por **equipo de afinidad**: 10 tickets no tienen equipo (regla R08). Por club son 88. |
