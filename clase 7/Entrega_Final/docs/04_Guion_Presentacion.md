# TicketUP – TP Final – Parte 3: Guion de presentación (≈ 23 minutos)

> **Duración objetivo:** 20–25 minutos (el enunciado admite entre 10 y 30) + preguntas del jurado.
> **Oradores (propuesta, a confirmar por el grupo):** Vicente Danguise (apertura, arquitectura y cierre) · Carlos Absueta (modelos y KPIs: es el autor del ER, la constelación y el tablero Looker original) · Andrés Mercado (maneja la demo de Metabase y Cube) · Carlos DG (investigación tecnológica).
> **Pantallas de la demo:** Metabase en http://localhost:3000 · Cube Playground en http://localhost:4000.
> **Regla de oro:** cada vez que se muestre una cifra de 2024 o 2025, aclarar que proviene de **datos simulados**. Solo el CSV de 100.000 tickets escaneados es el conjunto provisto por la cátedra.

---

## 1. Checklist previo (30 minutos antes)

| # | Verificación | Cómo |
|---|---|---|
| 1 | PostgreSQL 16 + Metabase levantados | `powershell -ExecutionPolicy Bypass -File demo_local\iniciar_demo.ps1` (sin Docker) o `docker compose up -d` (ver README) |
| 2 | Metabase responde | Abrir http://localhost:3000/api/health → `{"status":"ok"}`; iniciar sesión (`admin@ticketup.local` / `TicketUP-BI-2026!`) y dejar abierto el tablero (URL en `demo_local\tablero_url.txt`) |
| 3 | Cube responde | `powershell -ExecutionPolicy Bypass -File cube\iniciar_cube.ps1`, luego `python cube\probar_cube.py`, que debe dar 8/8. Abrir http://localhost:4000 |
| 4 | Pestañas del navegador preparadas, en este orden | (1) diapositivas, (2) tablero Metabase – Ventas 2024, (3) Cube Playground, (4) carpeta `evidencias/` |
| 5 | Filtros del tablero **limpios** (sin valores aplicados) | Botón "Restablecer" en el tablero |
| 6 | Plan B listo | Capturas de `evidencias/` abiertas en un visor de imágenes, en el orden de la demo |
| 7 | Notebook enchufada, notificaciones desactivadas, zoom del navegador en 110–125 % | — |

---

## 2. Guion por bloques

| # | Bloque | Tiempo | Acumulado | Quién habla | Qué se muestra en pantalla |
|---|---|---:|---:|---|---|
| 1 | Apertura y problema | 2:00 | 2:00 | Vicente Danguise | Portada + diapositiva del problema |
| 2 | Arquitectura y datos de origen | 2:30 | 4:30 | Vicente Danguise | Diagrama OLTP → BI/DW → Metabase / Cube |
| 3 | Modelo operacional y reglas | 2:30 | 7:00 | Carlos Absueta | ER resumido; stock y QR |
| 4 | Modelo dimensional y KPIs | 3:00 | 10:00 | Carlos Absueta | Constelación `ticketup_bi` + estrella `ticketup_dw`; tabla de KPIs |
| 5 | **Demo Metabase en vivo** | 6:00 | 16:00 | Andrés Mercado (maneja) + Carlos Absueta (narra cifras) | http://localhost:3000 |
| 6 | Demo Cube (capa semántica / OLAP) | 2:00 | 18:00 | Andrés Mercado | http://localhost:4000 |
| 7 | Investigación: Metabase | 3:30 | 21:30 | Carlos DG | Diapositivas de arquitectura, costos, ventajas/desventajas, comparación |
| 8 | Conclusiones y cierre | 1:30 | 23:00 | Vicente Danguise | Diapositiva de conclusiones |
| — | Preguntas del jurado | 5–10 | — | Los tres | Sección 5 de este guion |

> **Si el tiempo aprieta:** recortar el bloque 3 a 1:30 (solo stock y QR) y el bloque 6 a 1:00 (solo Playground). Total ≈ 20 minutos.

---

## 3. Detalle de cada bloque (qué decir)

### Bloque 1 – Apertura y problema (Vicente Danguise, 2:00)

- "Somos [nombres]. Presentamos el proyecto de BI de **TicketUP SA**, una ticketera de eventos deportivos que vende entradas con QR."
- Problema de negocio: la empresa necesita **vender sin sobreventa**, **controlar el acceso** con QR y **analizar** ventas, asistencia, fidelidad de hinchas y cumplimiento de objetivos comerciales.
- Preguntas que responde el tablero: ¿qué eventos venden más?, ¿qué club convoca más?, ¿qué mes tiene más eventos?, ¿quiénes son los hinchas más fieles?, ¿cumplimos los objetivos de venta?
- Aclarar desde el inicio: "Los escenarios 2024 y 2025 son **simulados**; el dataset real es un CSV de 100.000 tickets escaneados."

### Bloque 2 – Arquitectura y datos de origen (Vicente Danguise, 2:30)

- Cifras del CSV: **100.000 tickets escaneados**, **Colombia 50.537 / México 49.463**, **35 eventos**.
- Flujo: CSV → **PostgreSQL 16** esquema operacional `ticketup` (**20 tablas**) → esquema analítico `ticketup_bi` (constelación mensual + **8 vistas**) y esquema estrella `ticketup_dw` (hechos de grano **ticket** y **acceso**) → **Metabase** para tableros y **Cube** como capa semántica / cubo OLAP.
- Contar la evolución: "Empezamos con **Supabase + Looker Studio**; Carlos armó el tablero en Looker, donde la página 4 con el filtro de equipos era un ejemplo de *slice*. Para la defensa migramos todo a una **notebook local** con PostgreSQL, Metabase y Cube: no dependemos de Internet y el costo de licencias es cero."
- Seguridad: Metabase se conecta con el rol **`ticketup_dashboard_ro`**, solo lectura sobre las 8 vistas, sin acceso al esquema operacional.

### Bloque 3 – Modelo operacional y reglas (Carlos Absueta, 2:30)

- Tablas clave: eventos, sectores con cupo, compras, tickets, pagos, QR e intentos de acceso.
- **Stock de la demo:** "La capacidad del evento es **110** = **7 bloqueadas + 11 reservadas + 62 confirmadas + 30 disponibles**. La suma cierra exactamente: es la regla que impide la sobreventa."
- **Validación de QR, 5 casos:** **válido**, **pago pendiente**, **QR deshabilitado**, **QR de otro evento** e **inexistente**. Solo el primero permite el ingreso; cada intento queda registrado (permitido o denegado), y eso alimenta el hecho de accesos.

### Bloque 4 – Modelo dimensional y KPIs (Carlos Absueta, 3:00)

- `ticketup_bi`: **2 hechos mensuales** (`fact_objetivo_mensual`, `fact_venta_mensual`) que comparten `dim_periodo` y `dim_entidad_deportiva` → **constelación de hechos** (no copo de nieve: las dimensiones no se normalizan en sub-dimensiones).
- `ticketup_dw`: estrella de detalle con `fact_venta_ticket` (un ticket por fila) y `fact_acceso` (un intento de lectura de QR por fila), con dimensiones conformadas de fecha, evento, entidad, cliente y ubicación. La fidelidad no es un hecho aparte: es una agregación de ventas por cliente.
- **Objetivo físico vs. cumplimiento *on-the-fly*:** el objetivo se guarda porque es un dato de entrada; el **% de cumplimiento se calcula en una vista no materializada**, como **suma de ventas / suma de objetivos**, nunca como promedio de porcentajes (es un ratio no aditivo).
- KPIs: recaudación, tickets vendidos, compras aprobadas, ingresos permitidos/denegados, asistentes únicos (conteo distinto), ingresos promedio por evento, ranking de fidelidad, % de cumplimiento en tickets y en monto.

### Bloque 5 – Demo Metabase en vivo (Andrés Mercado maneja, Carlos Absueta narra; 6:00)

Abrir **http://localhost:3000** → colección TicketUP → tablero de **4 pestañas**. Mostrar primero los filtros: **Período, Club, Evento, Tipo de evento** y, en Fidelización, **Equipo de afinidad**.

| Paso | Acción en pantalla | Qué decir (cifras exactas) |
|---|---|---|
| 5.1 | Pestaña **Ventas 2024** | "En 2024 (simulado) hubo **39 compras aprobadas**, **244 tickets**, en **9 eventos**, por **ARS 9.900.000**. El evento líder es **DEMO_BI_C3_FID_EVT_ATS_2**, con **57 tickets** y **ARS 2.675.000**." |
| 5.2 | **Drill-down:** clic en una barra de *"Monto vendido por mes del evento y club"* → *Desglosar por* → **Evento** | "Esto es *drill-down*: bajamos de mes a evento sin escribir SQL. Para volver (*roll-up*) quitamos el desglose." |
| 5.3 | Pestaña **Asistencia 2024** | "Hubo **20 intentos de acceso**: **19 permitidos** y **1 denegado**; **11 asistentes únicos**; **6 eventos con accesos**, sobre **15 eventos organizados** en 2024." |
| 5.4 | Gráfico por club | "Por club: **ATS 7 ingresos / 5 hinchas**, **RCA 6 / 4**, **SAN 6 / 3**. **ATS es el club que más convocó.** Ojo: 5 + 4 + 3 da 12, pero hay 11 únicos, porque un hincha fue a eventos de dos clubes; el conteo distinto no se suma." |
| 5.5 | Gráfico *"Eventos organizados por mes 2024"* | "**Julio** es el mes con más eventos del escenario de asistencia (**2**). La media es **3,17 ingresos por evento** y **1,58 de promedio mensual** calendario (19 / 12 meses)." |
| 5.6 | **Slice:** filtro *Club* = ATS | "Esto es *slice*: fijamos una dimensión. Es lo mismo que hacía la página 4 del Looker Studio de Carlos con el filtro de equipos." |
| 5.7 | **Dice:** Club = RCA + SAN y Período = jul–dic | "*Dice*: filtramos en dos dimensiones a la vez." Luego **restablecer filtros**. |
| 5.8 | Volver a **Ventas 2024**: tarjeta *"Cubo: mes del evento × club"* | "Tabla pivot con **mes en filas y club en columnas**, con tickets y monto. Los totales por mes, por club y general son el *roll-up*. Desde la configuración rotamos filas y columnas: eso es *pivoting*." |
| 5.9 | Pestaña **Fidelización 2024** | "Top 1: **ATS_U12** con **12 tickets** y **ARS 580.000**; le siguen **RCA_U12** con **ARS 500.000** y **SAN_U12** con **ARS 420.000**." |
| 5.10 | Pestaña **Objetivos 2025** | "Enero a marzo de 2025: objetivo **11.050 tickets / ARS 132.500.000**; ventas **10.185 tickets / ARS 123.350.000**. Cumplimiento **92,17 % en tickets** y **93,09 % en monto**, calculado como suma sobre suma en una vista *on-the-fly*." |
| 5.11 | (Opcional, si sobra tiempo) Abrir la pregunta del KPI y mostrar el SQL de la vista | "La herramienta no recalcula la regla de negocio: la lee de la vista del DW." |

### Bloque 6 – Demo Cube (Andrés Mercado, 2:00)

Abrir **http://localhost:4000** (Cube Playground).

1. Mostrar el modelo (pestaña *Data Model*): cubos `ventas`, `accesos` y `objetivos` sobre `ticketup_dw` y `ticketup_bi`.
   - **Medidas:** tickets, compras (conteo distinto), monto, fans únicos, % de cumplimiento como cociente de sumas.
   - **Dimensiones conformadas:** `eventos` (club, tipo, fecha), `clientes` y `ubicaciones`.
2. Armar en vivo en *Playground*: medidas `ventas.tickets` y `ventas.monto`, dimensión `eventos.club` y filtro (segmento) `ventas.universo_2024`, luego *Run Query*.
   - Resultado esperado: ATS 78 / 3.610.000, RCA 88 / 3.680.000, SAN 78 / 2.610.000. Suman 244 tickets y ARS 9.900.000, igual que Metabase.
   - Mostrar la pestaña **Generated SQL**.
3. Agregar el tiempo `ventas.fecha_evento` por **mes** con el rango 2024. Esa consulta la responde la **pre-agregación** `mensual_por_club`.
4. API SQL (opcional): `psql -h 127.0.0.1 -p 15432 -U cube -d db`, con clave `cube`, ejecutando `SELECT eventos.club, MEASURE(ventas.tickets) FROM ventas CROSS JOIN eventos WHERE ventas.universo_2024 GROUP BY 1;`. La salida está en `resultados/cube_api_sql.txt`.
4. Qué decir: "Cube es nuestro **cubo OLAP / capa semántica**: define las métricas una sola vez, y con **pre-agregaciones** responde rápido aunque crezca el volumen. Metabase es la cara visible; Cube garantiza que todos calculen igual."

### Bloque 7 – Investigación: Metabase (Carlos DG, 3:30)

- **Qué es y arquitectura:** BI open source (AGPL); un **JAR** Java/Clojure con servidor web en el puerto 3000; **base de aplicación** H2 para demo y PostgreSQL/MySQL para producción; conectores para más de 20 motores; **query builder** (habilita pivot y drill-through) y **SQL nativo**; modelos y métricas como capa semántica liviana; caché, permisos por grupos, API REST, *embedding*, alertas y suscripciones. Despliegue: JAR, Docker (`metabase/metabase`) o Metabase Cloud.
- **Costos (lista, verificados el 06/12/2026):** Open Source **gratis**; **Starter** USD 100/mes con 5 usuarios (+USD 6 por usuario); **Pro** USD 575/mes con 10 usuarios (+USD 12), mismo precio en la nube o autoalojado; **Enterprise** desde USD 20.000/año. Para 30 usuarios: Starter ≈ USD 2.705/año, Pro ≈ USD 8.810/año, contra USD 5.040/año de Power BI Pro.
- **Ventajas:** gratis, rápida de instalar, fácil para usuarios de negocio, web multiplataforma, consulta en vivo.
- **Desventajas:** capa semántica básica; seguridad por filas y SSO solo en Pro; pivot solo sobre preguntas del *query builder*; el rendimiento depende del DW.
- **Cuándo sí / cuándo no:** sí, con un DW bien modelado, presupuesto bajo y usuarios de negocio; no, si se necesita un modelado complejo tipo DAX, RLS sin presupuesto o reportes paginados.
- **Comparación** en una diapositiva: Looker Studio (gratis, solo nube, nuestro antecedente), Power BI (modelado más fuerte, Windows y licencias), Superset (gratis con RLS, más técnico).

### Bloque 8 – Conclusiones (Vicente Danguise, 1:30)

- Integridad en el OLTP (stock 110 que cierra, 5 casos de QR), simplicidad en el modelo analítico (constelación + estrella de detalle) y KPIs bien agregados (suma/suma, conteo distinto).
- Metabase + Cube cubren visualización, autoservicio y OLAP sin costo de licencias.
- Próximos pasos: reemplazar los escenarios simulados por datos reales, carga incremental, seguridad por país (vistas filtradas o plan Pro) y pre-agregaciones en Cube.
- "Muchas gracias. ¿Preguntas?"

---

## 4. Plan B si falla la demo

| Falla | Síntoma | Acción inmediata (máx. 30 s) |
|---|---|---|
| Metabase no carga | La página de http://localhost:3000 no responde o queda en "Initializing" | Decir "pasamos a las capturas de la misma demo" y mostrar `evidencias/` en el orden del bloque 5. No intentar reiniciar frente al jurado. |
| PostgreSQL caído | Las tarjetas muestran error de conexión | Igual que el anterior; si hay tiempo al final, reiniciar con el script de inicio y volver a la demo. |
| Un filtro no responde o devuelve vacío | Tarjetas en blanco | Botón "Restablecer filtros"; si persiste, mostrar la captura correspondiente. |
| Drill-down/pivot no se ve bien | Menú distinto o tabla muy ancha | Usar la pregunta pivot guardada; si falla, captura. |
| Cube no levanta | http://localhost:4000 no responde (correr `cube\iniciar_cube.ps1`, que no necesita Docker) | Explicar Cube con la diapositiva y las capturas del Playground en `evidencias/`; aclarar que es un componente complementario y que el tablero no depende de él. |
| Proyector / resolución | Texto ilegible | Zoom del navegador al 125–150 % y ocultar la barra lateral de Metabase. |

**Regla:** nunca depurar en vivo. Quien maneja la notebook (Andrés Mercado) cambia a las capturas mientras quien narra (Carlos Absueta) sigue leyendo las cifras de la tabla del bloque 5, que son las mismas.

---

## 5. Preguntas probables del jurado y respuestas sugeridas

| # | Pregunta | Respuesta corta |
|---|---|---|
| 1 | ¿Por qué Metabase y no Looker Studio o Power BI? | Porque corre completo en la notebook, sin licencias ni Internet, se conecta en vivo a PostgreSQL y su *query builder* cubre slice, dice, pivot y drill-down. Looker Studio obliga a exponer la base a la nube (lo usamos con Supabase) y Power BI requiere Windows para crear y licencias Pro para compartir. |
| 2 | ¿Los datos son reales? | Solo el CSV de 100.000 tickets escaneados (Colombia 50.537 / México 49.463, 35 eventos). Los escenarios de ventas, asistencia, fidelidad (2024) y objetivos (2025) son **simulados** para poder demostrar los KPIs; los importes se expresan en ARS. |
| 3 | ¿Por qué el cumplimiento total es 92,17 % y no el promedio de los porcentajes mensuales? | Porque el porcentaje es un ratio no aditivo: se calcula como Σ ventas / Σ objetivo = 10.185 / 11.050 = 92,17 %. Promediar porcentajes daría el mismo peso a meses con objetivos distintos. |
| 4 | ¿Por qué el KPI de cumplimiento es una vista no materializada? | Porque depende de dos hechos que pueden cambiar (objetivo y venta); calculándolo *on-the-fly* nunca queda desactualizado. Con este volumen el costo de cálculo es despreciable; si creciera, se podría materializar o usar una pre-agregación en Cube. |
| 5 | ¿Por qué es una constelación y no un copo de nieve? | Porque hay **dos hechos** (objetivos y ventas mensuales) que comparten dimensiones conformadas (período y entidad). Copo de nieve sería normalizar una dimensión en sub-dimensiones, cosa que no hicimos. |
| 6 | ¿Por qué 5 + 4 + 3 hinchas da 12 si hay 11 asistentes únicos? | Porque un mismo hincha asistió a eventos de dos clubes. El conteo distinto no es aditivo entre grupos; por eso el total se calcula sobre el conjunto completo. |
| 7 | ¿Cómo se protege la base? | Metabase usa el rol `ticketup_dashboard_ro`: solo `SELECT` sobre las 8 vistas del tablero, sin `INSERT/UPDATE/DELETE` y sin acceso al esquema operacional. Lo verificamos con `has_table_privilege`. |
| 8 | ¿Qué es OLAP en su solución? | Las operaciones OLAP (slice, dice, drill-down, roll-up y pivot) se hacen en el tablero de Metabase; el cubo multidimensional explícito (medidas, dimensiones, jerarquías temporales y pre-agregaciones) está en Cube, sobre la estrella `ticketup_dw`. |
| 9 | ¿Para qué sirve Cube si ya tienen Metabase? | Para definir las métricas una sola vez y servirlas a cualquier herramienta (API SQL en 15432, REST en `/cubejs-api/v1/load`), y para acelerar consultas con pre-agregaciones cuando crece el volumen. Metabase es la visualización; Cube, la capa semántica. |
| 10 | ¿Cuánto costaría en producción? | Open Source: licencia 0, solo servidor y operación. Si se necesita la nube gestionada: Starter ≈ USD 2.705/año para 30 usuarios; si se necesita seguridad por filas o SSO: Pro ≈ USD 8.810/año. Precios de lista verificados el 06/12/2026. |
| 11 | ¿Qué limitaciones tiene Metabase? | Capa semántica básica, pivot solo con el *query builder*, seguridad por filas y SSO solo en Pro, y el rendimiento depende de la base de origen (no tiene motor en memoria). |
| 12 | ¿Cómo escalaría a millones de tickets? | Índices sobre claves y fechas (ya están en `ticketup_dw`), particionar los hechos por año, carga incremental, pre-agregaciones en Cube y caché de Metabase; para producción, Metabase en Docker con base de aplicación PostgreSQL. |
| 13 | ¿Por qué H2 en la demo si no se recomienda? | Porque es una demo local de un solo usuario. Para producción se migra a PostgreSQL con el comando de migración de Metabase, sin rehacer tableros. |
| 14 | ¿Cómo se garantiza que no haya sobreventa? | Por las reglas del modelo operacional: la capacidad se reparte en estados excluyentes (110 = 7 + 11 + 62 + 30) y solo se confirma lo disponible; el control de QR rechaza los casos inválidos (pago pendiente, QR deshabilitado, otro evento, inexistente). |
| 15 | ¿Qué cambió respecto del tablero de Looker Studio? | Mismas preguntas de negocio y mismas vistas, pero ahora local, con 4 pestañas, filtros por período, club, evento y tipo, pivot y drill-down nativos, más el cubo en Cube. La página 4 de Looker (filtro de equipos = slice) se reproduce con el filtro *Club*. |
| 16 | ¿Por qué en Cube la suma de tickets por **equipo** no da 244, y RCA tiene 88 por club pero 78 por equipo? | Son dos ejes distintos. **Por club** (entidad organizadora del evento) los 244 tickets se reparten ATS 78 / RCA 88 / SAN 78. **Por equipo de afinidad** quedan 10 tickets (ARS 570.000) "sin equipo", que son los de los eventos DEMO_BI_C3_EVT_A, B y C, cuyos compradores no declararon afinidad. La regla R08 no infiere la afinidad, por eso no se les asigna equipo. Esos 10 tickets son los que faltan en RCA (88 − 10 = 78). No es un error de carga: el club organiza el evento, el equipo es la afinidad del hincha. |

---

## 6. Tarjeta de cifras clave (para tener a mano)

| Tema | Cifra |
|---|---|
| CSV (real) | 100.000 tickets escaneados · Colombia 50.537 / México 49.463 · 35 eventos |
| Ventas 2024 (simulado) | 39 compras aprobadas · 244 tickets · 9 eventos · ARS 9.900.000 · líder DEMO_BI_C3_FID_EVT_ATS_2: 57 tickets, ARS 2.675.000 |
| Asistencia 2024 (simulado) | 20 intentos · 19 permitidos · 1 denegado · 11 asistentes únicos · 6 eventos con accesos · 15 eventos organizados |
| Por club | ATS 7 ingresos / 5 hinchas · RCA 6 / 4 · SAN 6 / 3 → ATS convocó más |
| Promedios | Julio: mes con más eventos (3 organizados, 2 con accesos) · 3,17 ingresos por evento · 1,58 promedio mensual calendario |
| Fidelidad 2024 (simulado) | ATS_U12: 12 tickets, ARS 580.000 · RCA_U12: ARS 500.000 · SAN_U12: ARS 420.000 |
| Objetivos ene–mar 2025 (simulado) | Objetivo 11.050 tickets / ARS 132.500.000 · Ventas 10.185 / ARS 123.350.000 · Cumplimiento 92,17 % tickets / 93,09 % monto (suma/suma, vista *on-the-fly*) |
| Stock demo | Capacidad 110 = 7 bloqueadas + 11 reservadas + 62 confirmadas + 30 disponibles |
| QR demo | 5 casos: válido · pago pendiente · QR deshabilitado · otro evento · inexistente |
| Modelo | `ticketup` 20 tablas · `ticketup_bi` constelación (2 hechos + 2 dimensiones) + 8 vistas · `ticketup_dw` estrella de detalle (ticket y acceso) |
| URLs | Metabase http://localhost:3000 · Cube Playground http://localhost:4000 · Cube SQL API puerto 15432 · REST `/cubejs-api/v1/load` |
| Costos Metabase (06/12/2026) | OSS gratis · Starter USD 100/mes (5 usuarios) · Pro USD 575/mes (10 usuarios) · Enterprise desde USD 20.000/año |
