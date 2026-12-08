# TicketUP SA – Informe final del Trabajo Práctico de BI

**Asignatura:** Business Intelligence & Analytics · Maestría en IA – Universidad de Palermo
**Docente:** Ing. Rocío Vargas  
**Integrantes:** Carlos Alfredo Absueta Escalona · Vicente Matías Danguise · Carlos Emanuel Delgado Garay · Juan Andrés Mercado  
**Versión:** Entrega final V6 – 07/12/2026 (consolida la versión de Carlos Absueta del 04/12/2026)

| Componente | Herramienta (local y gratuita) | Dónde |
|---|---|---|
| SGDB | PostgreSQL 16 (embebido, o `postgres:16` en Docker) | `sql/`, `python/ejecutar_entrega.py` |
| Herramienta BI | Metabase Open Source v0.65 | `demo_local/`, `evidencias/metabase/` |
| Cubo OLAP / capa semántica | Cube Core v1.8 | `cube/`, `evidencias/cube/` |
| Contenedores | Docker Compose (Postgres + Metabase + Cube) | `docker/` |
| Investigación tecnológica | Metabase (y Cube como anexo) | `docs/03_Investigacion_Metabase.md` |
| Presentación | Guion de unos 23 minutos | `docs/04_Guion_Presentacion.md` |

> **Procedencia de los datos.** El CSV `scanned_tickets.csv` (100.000 tickets escaneados) es la única fuente real. Las ventas, la asistencia y la fidelidad de 2024 y los objetivos y ventas de 2025 son **escenarios SIMULADOS** que se cargan por SQL, porque el CSV no tiene compras, pagos, fechas de evento, QR ni afinidad. Sirven para demostrar el modelo y las métricas. **No son actividad comercial real** de TicketUP.

---

## Índice

1. Resumen ejecutivo
2. Contexto, objetivo y alcance
3. Arquitectura de la solución
4. P1.a – Modelo operacional (ER)
5. P1.b – Modelo analítico (dimensional / DW)
6. P2 – Diccionario de datos
7. P3 – Implementación en el SGDB
8. P4 – Consultas SQL y resultados
9. P5 – Integración con la herramienta de BI (Metabase)
10. Técnicas OLAP y cubo (Cube)
11. Calidad de datos, seguridad y limitaciones
12. Conclusiones
13. Anexos: trazabilidad de scripts, evidencias, ejecución y fuentes

---

## 1. Resumen ejecutivo

TicketUP SA vende entradas electrónicas para eventos deportivos y controla el ingreso con QR. La solución recorre el ciclo completo de BI:

- **Fuente:** el CSV de 100.000 tickets se carga sin cambios en un staging y se normaliza en un **modelo operacional de 20 tablas** (esquema `ticketup`).
- **Reglas operativas:** se resuelven por SQL las tres consultas pedidas (stock, validación de QR y relocalización de asientos) y cuatro preguntas propias del grupo. Las reglas de integridad se garantizan con CHECK, índices únicos parciales y triggers.
- **Capa analítica (dos niveles):**
  - **`ticketup_bi`**: constelación de hechos mensuales (objetivo vs. venta por club y mes) y 8 vistas de consumo con 88 columnas.
  - **`ticketup_dw`**: estrella de detalle con grano ticket vendido y grano intento de acceso, más 5 dimensiones conformadas.
- **Consumo:**
  - **Metabase**: tablero de 4 pestañas con filtros por período, club, evento, tipo de evento y equipo de afinidad.
  - **Cube**: cubo semántico con medidas, dimensiones y pre-agregaciones, accesible por REST y por SQL.
- **Herramientas:** todo corre en la notebook, sin licencias y sin depender de Internet.
- **Control:** la carga completa se recrea en unos 30 s con un solo comando. Los **38 controles automáticos dan OK**: 28 del script 52 y 10 del 54. Además, Cube concilia 8 de 8 cifras con el tablero.

| Indicador clave (datos simulados) | Valor |
|---|---|
| Ventas 2024 | 39 compras aprobadas · 244 tickets · 9 eventos · ARS 9.900.000 |
| Evento líder 2024 | `DEMO_BI_C3_FID_EVT_ATS_2` (14/09/2024): 57 tickets, ARS 2.675.000 |
| Asistencia 2024 | 20 intentos · 19 permitidos · 1 denegado · 11 asistentes únicos · 6 eventos con accesos |
| Club con mayor convocatoria | ATS: 5 asistentes únicos y 7 ingresos (RCA 4/6, SAN 3/6) |
| Mes con más eventos | Julio: 3 eventos organizados, 2 de ellos con accesos (escenario de asistencia) |
| Asistencia media | 3,17 ingresos por evento (anual) · 1,58 ingresos por mes calendario |
| Fan más fiel | `DEMO_BI_C3_FID_ATS_U12`: 12 tickets, ARS 580.000 |
| Objetivos ene–mar 2025 | Objetivo 11.050 tickets / ARS 132.500.000 · Cumplimiento **92,17 %** en tickets y **93,09 %** en monto |

---

## 2. Contexto, objetivo y alcance

### 2.1 Objetivo

Diseñar e implementar una solución de BI para TicketUP SA que responda dos tipos de preguntas:

- **Operativas (OLTP):** disponibilidad de entradas, validación de QR y pago, y relocalización.
- **Analíticas (OLAP):** ventas, convocatoria, actividad mensual, fidelidad y cumplimiento de objetivos por club y mes.

La solución debe además mostrar esas respuestas en una herramienta de BI con filtros y técnicas OLAP.

### 2.2 Alcance

- Modelos ER y dimensional, diccionario de datos, DDL y datos de prueba, consultas, vistas de apoyo, tablero BI y cubo OLAP.
- Investigación tecnológica sobre **Metabase** (documento aparte) y guion de la presentación.
- **Fuera de alcance:** procesos ETL productivos e incrementales, conciliación compra–pago automática, generación criptográfica de QR y concurrencia distribuida.

### 2.3 Convención de procedencia

| Origen | Uso en este informe |
|---|---|
| CSV original (100.000 registros) | Distribuciones reales de tickets por evento, tipo, país y organización. **No equivale a ventas cobradas.** |
| Escenarios SQL `DEMO_BI_*` (SIMULADOS) | Reglas de stock, QR y relocalización (2026), ventas, asistencia y fidelidad 2024, y objetivos y ventas 2025. |
| Archivos `resultados/*.txt` | Salida real de cada script en la ejecución del 06/12/2026. Todas las cifras de este informe salen de ahí. |
| Metabase / Cube | Evidencia funcional de la capa de consumo (`evidencias/`). |
| Looker Studio (Supabase) | Antecedente: tablero de 4 páginas de Carlos, con capturas de las 4 páginas en `evidencias/looker_studio/` (sección 10.4). |

### 2.4 Evolución respecto de la versión anterior

La versión del 04/12/2026 se implementó en **Supabase + Looker Studio**. Para la entrega final:

1. **Base:** se migró a **PostgreSQL local**. Los scripts que no se pudieron recuperar de Supabase se **reconstruyeron** a partir del diccionario V4/V5 y de los resultados documentados. Llevan la marca `[RECONSTRUIDO 06/12/2026]` y sus cifras coinciden con las de la versión anterior.
2. **Modelo:** se agregó la estrella de detalle `ticketup_dw` (scripts 53–54). Así el modelo analítico cubre ventas, asistencia y fidelidad, además de objetivos.
3. **Consumo:** Looker Studio se reemplazó por **Metabase** (tablero de 4 pestañas) y se sumó **Cube** como cubo OLAP. Ambos corren localmente, sin Docker o con Docker.

Los supuestos de la reconstrucción están en `PREGUNTAS_PENDIENTES.md`, secciones A1 a A8.

> **El primer prototipo y por qué se cambió de herramienta.** El prototipo de Carlos Absueta (Supabase + Looker Studio) **cumplió su función**: validó el modelo operacional, las reglas de negocio, las vistas de 2024 y la conexión de una herramienta BI con un rol de solo lectura. También demostró las primeras técnicas OLAP: *slice* y *dice* con los controles de entidad deportiva, período, mes y equipo de sus 4 páginas (sección 10.4). En ese prototipo el "cubo" eran **vistas SQL agregadas en PostgreSQL** filtradas desde Looker Studio, sin un motor de cubos. Después **lo encaramos con otras herramientas, Metabase y Cube, para probar los resultados**. Las mismas cifras se reprodujeron de forma independiente: 244 tickets, ARS 9.900.000, ATS_U12 con ARS 580.000 y 92,17 % / 93,09 %. Además, se sumaron las operaciones OLAP que faltaban (roll-up, drill-down y pivot) y pre-agregaciones. Que dos implementaciones distintas lleguen a los mismos números es la mejor prueba de que el modelo es correcto.

---

## 3. Arquitectura de la solución

```mermaid
flowchart LR
    CSV["scanned_tickets.csv<br/>100.000 filas"] -->|COPY| STG["ticketup.stg_scanned_tickets<br/>(13 columnas texto)"]
    STG -->|02 normalización| OLTP["ticketup<br/>20 tablas operacionales"]
    DEMO["Escenarios DEMO_BI_*<br/>(SIMULADOS, scripts 07–40)"] --> OLTP
    OLTP -->|36–41| BI["ticketup_bi<br/>constelación mensual<br/>+ 8 vistas"]
    OLTP -->|53| DW["ticketup_dw<br/>estrella de detalle"]
    BI -->|rol ticketup_dashboard_ro| MB["Metabase :3000<br/>tablero 4 pestañas"]
    DW --> MB
    DW -->|rol ticketup_cube| CUBE["Cube :4000 / SQL :15432<br/>cubos + pre-agregaciones"]
    BI --> CUBE
```

| Capa | Componente | Función |
|---|---|---|
| 1 · Fuente | `scanned_tickets.csv` | Datos reales. Se preservan íntegros en el staging. |
| 2 · Operación | Esquema `ticketup` (PostgreSQL 16) | Modelo normalizado, reglas de integridad, compras, pagos, QR, accesos y afinidad. |
| 3a · Analítica agregada | Esquema `ticketup_bi` | Constelación objetivo/venta mensual y vistas de consumo del tablero. |
| 3b · Analítica de detalle | Esquema `ticketup_dw` | Estrella con grano ticket y grano acceso. Es la base del cubo. |
| 4 · Presentación | Metabase | KPIs, gráficos, filtros, pivot y drill-down. |
| 4 · Cubo / semántica | Cube | Métricas únicas y reutilizables con APIs REST y SQL, y pre-agregaciones. |

**Despliegue.** Hay dos modos equivalentes (ver el `README.md` de la entrega):

- **Sin Docker (probado):** PostgreSQL embebido (`pgserver`), Metabase con Java portable y Cube sobre Node.js.
- **Docker Compose (`docker/docker-compose.yml`):** `postgres:16`, un cargador efímero, `metabase/metabase:v0.65.x` y `cubejs/cube:v1.8`.

---

## 4. P1.a – Modelo operacional (ER)

### 4.1 Diagrama

- **Diagrama editable:** `diagramas/01_Modelo_ER_ticketup.drawio`, con las tablas agrupadas por área y un color por área.
- **Imagen:** `diagramas/01_ER.png`.
- **Versión Mermaid:** `diagramas/diagramas.md`.

![Modelo ER – esquema ticketup](../diagramas/01_ER.png)

El diagrama se generó leyendo el catálogo real de la base (`diagramas/generar_diagramas.py`). Tiene 20 tablas y 25 FK. Resumen de relaciones:

| Dominio | Tablas | Relaciones principales |
|---|---|---|
| Staging | `stg_scanned_tickets` | 13 columnas originales como texto (R18). |
| Catálogos | `pais`, `organizacion_deportiva`, `tipo_ticket` | `evento` → `pais`, `organizacion_deportiva`; `ticket` → `tipo_ticket`. |
| Eventos y ubicaciones | `evento`, `ubicacion_evento` | `ubicacion_evento` → `evento` (UNIQUE event_code + grandstand + sector, R09). |
| Clientes y tickets | `usuario`, `ticket` | `ticket` → `usuario`, `ubicacion_evento`, `tipo_ticket`. |
| Aforo y asientos | `aforo_sector`, `localidad`, `asignacion_localidad`, `historial_relocalizacion` | `aforo_sector`, `localidad` → `ubicacion_evento`; `asignacion_localidad` → `localidad`, `ticket`; historial → localidad de origen y de destino. |
| Pago y acceso | `pago_ticket`, `credencial_qr`, `registro_acceso` | `pago_ticket`, `credencial_qr` → `ticket`; `registro_acceso` → `credencial_qr` (FK compuesta qr_id + ticket_id), `evento`, `usuario` (asistente). |
| Comercial | `compra`, `detalle_compra` | `compra` → `usuario` (comprador); `detalle_compra` → `compra`, `ticket`. |
| Afinidad | `equipo`, `equipo_evento`, `usuario_equipo` | `equipo_evento` → `equipo`, `evento`; `usuario_equipo` → `usuario`, `equipo`. |

### 4.2 Decisiones de diseño

- **Staging inmutable:** el CSV se conserva tal cual. El valor `dim_user = '0'` se mantiene en el staging y se convierte en `NULL` en `ticket`, para no afirmar la identidad de un usuario no verificado.
- **Ubicación del evento:** se identifica por evento + tribuna + sector. El sector solo no identifica una ubicación (R09).
- **Compra y pago se modelan aparte** (`compra`/`detalle_compra` vs. `pago_ticket`). Una venta es una compra **APROBADA** (R01). Nunca se deduce de un ticket escaneado. La conciliación automática entre compra y pago queda como limitación (R16).
- **`evento.fecha_evento`** se modela explícitamente con su `origen_fecha`. **No** se usa `ticket.updated_at` como fecha del evento (R17).
- **Afinidad explícita:** `usuario_equipo` registra la afinidad declarada (en este caso, simulada). No se infiere de una compra aislada (R08).

### 4.3 Reglas de integridad implementadas y probadas

El script 12 intenta violar cada regla. Las 7 pruebas devuelven **BLOQUEADO OK**:

| Regla | Implementación | Prueba (script 12) |
|---|---|---|
| R10 Aforo | `CHECK (bloqueadas + reservadas + confirmadas <= capacidad_total)` | Ocupación mayor que la capacidad: BLOQUEADO OK |
| R11 Asiento único | `UNIQUE (ubicacion_evento_id, fila, numero)` | Asiento duplicado: BLOQUEADO OK |
| R12 Vigencia | Índices únicos parciales (`WHERE vigente`) por ticket y por localidad | Segunda asignación vigente: BLOQUEADO OK |
| R13 Mismo evento | Trigger que valida ticket y localidad del mismo evento | Asiento de otro evento: BLOQUEADO OK |
| R14 QR activo | Índice único parcial: un QR activo por ticket; token único | Segundo QR activo: BLOQUEADO OK |
| R15 Ingreso | Índice único parcial: un PERMITIDO por ticket; trigger de evento | Doble ingreso y QR de otro evento: BLOQUEADO OK |

### 4.4 Consultas operacionales pedidas (escenario `DEMO_BI_STOCK_2026`, simulado)

**Stock por evento (script 08):**

| Modalidad | Capacidad | Bloqueadas | Reservadas | Confirmadas | Disponibles |
|---|---:|---:|---:|---:|---:|
| No numeradas | 100 | 6 | 10 | 60 | 24 |
| Numeradas | 10 | 1 | 1 | 2 | 6 |
| **Total** | **110** | **7** | **11** | **62** | **30** |

**Validación de QR (script 11).** Dado un QR y un evento, la consulta responde si el ticket está pago y si puede ingresar:

| Caso | QR | ¿Pago? | ¿Ingresa? | Motivo |
|---|---|:-:|:-:|---|
| Válido | `DEMO_BI_QR_TK01` | Sí | **Sí** | Habilitado |
| Pago pendiente | `DEMO_BI_QR_TK02` | No | No | Pago no aprobado |
| QR deshabilitado | `DEMO_BI_QR_TK03` | Sí | No | QR deshabilitado |
| Evento distinto | `DEMO_BI_QR_TK01` en `ALZ_VS_BCH_042024` | Sí | No | QR de otro evento |
| QR inexistente | `DEMO_BI_QR_INEXISTENTE` | – | No | QR inexistente |

**Relocalización (scripts 14–15).** El ticket TK03 se movió del asiento A3 al A4, con una sola asignación vigente. Queda un registro en `historial_relocalizacion` y el asiento A3 vuelve a estar disponible. Los 100.000 tickets originales siguen presentes.

### 4.5 Preguntas nuevas del grupo (sobre el CSV real)

| # | Pregunta | Resultado (script) |
|---|---|---|
| N1 | ¿Qué eventos concentran más tickets? | `ATS_2024_PARTIDO_7` con 10.759, `ATS_2024_PARTIDO_6` con 10.690 y `SAN_2024_PARTIDO_1` con 10.579, sobre 35 eventos (16) |
| N2 | ¿Cómo se distribuyen los tipos de ticket por país? | Colombia: TICKET 54,85 %, EVENT_COURTESY 37,52 %. México: TICKET 60,22 %, SUBSCRIPTION 25,67 % (17) |
| N3 | ¿Qué organización concentra más tickets? | RCA 39,67 %, ATS 32,16 %, SAN 17,30 %, ALZ 8,86 % (18) |
| N4 | ¿Cuál es el precio medio registrado por evento? | Máximo en `NAC_VS_AME_1_2024II` (COP 250.736,84). Hay 3 eventos con precio 0 (cortesías). El valor es `mean_price` informado y no acredita un cobro (19) |

---

## 5. P1.b – Modelo analítico (dimensional / DW)

### 5.1 Procesos, hechos y granos

| Proceso de negocio | Hecho | Grano | Medidas | Esquema |
|---|---|---|---|---|
| Venta de tickets | `fact_venta_ticket` | 1 fila por ticket vendido (línea de `detalle_compra`) | importe pagado (aditiva), conteo de tickets, conteo distinto de compras | `ticketup_dw` |
| Control de acceso | `fact_acceso` | 1 fila por intento de lectura de QR | ingreso permitido (0/1), acceso denegado (0/1), conteo distinto de asistentes | `ticketup_dw` |
| Planificación comercial | `fact_objetivo_mensual` | club × mes | objetivo de tickets, objetivo de monto ARS, % estimado por el analista (no aditivo) | `ticketup_bi` |
| Venta mensual | `fact_venta_mensual` | club × mes | tickets vendidos y monto ARS | `ticketup_bi` |

**Dimensiones conformadas:**

- `dim_fecha`: 1.461 días de 2023 a 2026.
- `dim_evento`: 53 eventos, con tipo, país, escenario y origen de la fecha.
- `dim_entidad`: 9 clubes u organizaciones.
- `dim_cliente`: 21.946 clientes, con equipo de afinidad.
- `dim_ubicacion`: 185 ubicaciones (tribuna y sector).

En `ticketup_bi`, `dim_periodo` y `dim_entidad_deportiva` son las versiones reducidas, al grano mes y club, que comparten los dos hechos mensuales.

**Fidelidad.** No es un hecho aparte: es una **agregación de `fact_venta_ticket` por cliente**, con tickets y monto. Por equipo se usa la afinidad de `dim_cliente`. Así se evita duplicar ventas.

### 5.2 Diagramas

- Constelación: `diagramas/02_Modelo_Dimensional_Constelacion_ticketup_bi.drawio`, con imagen en `diagramas/02_Constelacion.png`. Muestra 4 tablas, 4 FK y la vista de cumplimiento.
- Estrella: `diagramas/03_Modelo_Estrella_ticketup_dw.drawio`, con imagen en `diagramas/03_Estrella.png`. Muestra 7 tablas y 9 FK.
- Vistas de consumo: `diagramas/04_Vistas_consumo.png`. Muestra las 8 vistas de `ticketup_bi` y las 2 de `ticketup_dw` con sus dependencias.
- Versiones Mermaid de todos: `diagramas/diagramas.md`. La coherencia con el catálogo se valida en `diagramas/validacion_diagramas.txt` (TODO OK).

![Constelación ticketup_bi](../diagramas/02_Constelacion.png)

![Estrella de detalle ticketup_dw](../diagramas/03_Estrella.png)

![Vistas de consumo y sus dependencias](../diagramas/04_Vistas_consumo.png)

Vista integrada de los dos niveles:

```mermaid
erDiagram
    dim_fecha ||--o{ fact_venta_ticket : "fecha_compra_id"
    dim_fecha ||--o{ fact_acceso : "fecha_acceso_id"
    dim_ubicacion ||--o{ fact_venta_ticket : ubicacion_key
    dim_evento ||--o{ fact_venta_ticket : evento_key
    dim_cliente ||--o{ fact_venta_ticket : cliente_key
    dim_entidad ||--o{ dim_evento : entidad_key
    dim_evento ||--o{ fact_acceso : evento_key
    dim_cliente ||--o{ fact_acceso : asistente_key
    dim_fecha ||--o{ dim_evento : fecha_evento_id
    dim_periodo ||--o{ fact_objetivo_mensual : periodo_id
    dim_entidad_deportiva ||--o{ fact_objetivo_mensual : entidad_id
    dim_periodo ||--o{ fact_venta_mensual : periodo_id
    dim_entidad_deportiva ||--o{ fact_venta_mensual : entidad_id
```

### 5.3 Clasificación: constelación de hechos

- Hay **cuatro hechos** con granos distintos (ticket, intento de acceso, objetivo club × mes y venta club × mes) que **comparten dimensiones conformadas**: fecha o período, entidad, evento y cliente. Por eso el conjunto es una **constelación (galaxia)**, no una estrella aislada.
- Cada hecho, visto por separado, es una **estrella**: las dimensiones son planas y desnormalizadas. Por ejemplo, `dim_evento` ya trae tipo, país y escenario.
- Hay dos referencias de dimensión a dimensión, ambas desde `dim_evento`:
  - Hacia `dim_entidad`, para conformar el club organizador entre ventas y accesos.
  - Hacia `dim_fecha`, para la fecha del evento, distinta de la fecha de compra o de acceso.
- Son **outriggers** acotados, de un solo nivel. No se normalizan jerarquías en cascada: país, tipo y escenario siguen desnormalizados en `dim_evento`. Por eso el modelo es esencialmente una estrella y **no un copo de nieve**, aunque tenga esos dos rasgos *snowflake*. La alternativa sería copiar el club y la fecha en cada hecho, a costa de redundancia.
- La comparación entre objetivo y venta es un **drill-across**: cada hecho se agrega por separado al grano común (club × mes) y después se combinan por las dimensiones conformadas, en la vista `vw_cumplimiento_objetivos_mensuales`.

### 5.4 Objetivos y KPIs: ¿estructura física u *on-the-fly*?

| Elemento | Decisión | Justificación |
|---|---|---|
| Objetivo mensual de tickets y monto | **Físico** (`fact_objetivo_mensual`) | Es un dato de entrada que define el área comercial y no se puede derivar. Tiene grano propio (club × mes) y varía mes a mes (R21 / V4-03). |
| Estimación del analista (%) | **Físico**, no aditivo | Es un juicio de planificación, no un cumplimiento medido (R22 / V4-04). |
| Venta mensual | **Físico** (`fact_venta_mensual`), con atribución única al club responsable | El escenario 2025 se carga agregado. En producción se derivaría de `fact_venta_ticket` (ver limitaciones). |
| % de cumplimiento, brechas y diferencia contra la estimación | **On-the-fly**: vista convencional, no materializada | Es un **ratio no aditivo**. Debe recalcularse en cada nivel como Σ ventas / Σ objetivo, nunca como promedio de porcentajes. Al calcularse al consultar, nunca queda desactualizado si cambia un objetivo o una venta. `NULLIF` evita la división por cero, y el `LEFT JOIN` distingue "venta no disponible" de "venta 0" (R23 / V4-05 a R28 / V4-10). |

---

## 6. P2 – Diccionario de datos

El diccionario final se genera desde el catálogo real de la base, para que coincida exactamente con lo implementado. Incluye descripciones funcionales y reglas:

- `diccionario/TicketUP_Diccionario_Final.xlsx`, con las hojas Portada, Diccionario, Vistas, Reglas y Resumen.
- `diccionario/TicketUP_Diccionario_Final.md`, en el formato del ejemplo de la cátedra: Tabla | Campo | Descripción | Tipo | Clave | Regla.
- Se regenera con `python diccionario/generar_diccionario.py`.

**Cobertura** (verificada automáticamente: ninguna columna queda sin descripción):

| Esquema | Tablas | Columnas | Vistas | Columnas de vistas |
|---|---:|---:|---:|---:|
| `ticketup` (operacional, incluye el staging) | 20 | 107 | – | – |
| `ticketup_bi` (constelación mensual) | 4 | 30 | 8 | 88 |
| `ticketup_dw` (estrella de detalle) | 7 | 51 | 2 | 42 |
| **Total** | **31** | **188** | **10** | **130** |

**Catálogo de reglas (R01–R41):**

- R01–R18: reglas operativas y de negocio del V4.
- R19–R28: reglas del modelo de objetivos, antes V4-01 a V4-10. Se citan siempre con **doble referencia**, por ejemplo "R23 / V4-05".
- R29–R41: reglas nuevas de la V6, como el grano de la estrella, el calendario conformado, la fidelidad como agregación, el universo 2024, el Top 10, la procedencia y el rol de solo lectura.

| V6 / V4 | Regla | Implementación |
|---|---|---|
| R19 / V4-01 | Grano de objetivos (período + entidad) | UNIQUE en `fact_objetivo_mensual` |
| R20 / V4-02 | Grano de ventas mensuales | UNIQUE en `fact_venta_mensual` |
| R21 / V4-03 | Meta variable en el tiempo | CHECK + diseño |
| R22 / V4-04 | Estimación del analista | CHECK + diseño |
| R23 / V4-05 | Cumplimiento por tickets | Vista `vw_cumplimiento_objetivos_mensuales` |
| R24 / V4-06 | Cumplimiento por importe | Vista |
| R25 / V4-07 | Brechas y diferencia contra la estimación | Vista |
| R26 / V4-08 | Ventas ausentes = NULL, no 0 % | Vista (`LEFT JOIN`) |
| R27 / V4-09 | Atribución única a club | CHECK en `regla_atribucion` |
| R28 / V4-10 | Vistas no materializadas | Todas las vistas BI y DW |

La columna *Antecedente* del diccionario indica el código original de cada regla, para mantener la trazabilidad con la versión de Carlos Absueta.

---

## 7. P3 – Implementación en el SGDB

- **Motor:** PostgreSQL 16, gratuito. Una base `ticketup_tp` con los esquemas `ticketup`, `ticketup_bi` y `ticketup_dw`.
- **Scripts:** `sql/01` a `sql/54`, 59 archivos, ejecutados en orden por `python/ejecutar_entrega.py`. El orquestador:
  1. Recrea la base.
  2. Corre el DDL inicial.
  3. Hace `COPY` del CSV al staging.
  4. Ejecuta los 60 pasos.
  5. Guarda la salida de cada uno en `resultados/<script>.txt`.
  6. Corta la ejecución ante el primer error.
- **Agrupación de los scripts:**
  - DDL: 01, 05, 20, 29, 36, 39 y 53.
  - Datos de prueba (INSERT): 02, 07, 09, 10, 14, 21, 24, 30, 34, 37 y 40.
  - Vistas de apoyo: 41, 47, 48, 49_B2, 50_B3 y 51_B3.
  - Seguridad: 44 y 51_B5.
  - Controles: 03, 04, 06, 12, 23, 26, 33, 35, 38, 42, 43, 45, 52 y 54.
- **Volumen cargado:**
  - 100.277 tickets: los 100.000 del CSV y 277 de los escenarios.
  - 53 eventos, 43 compras, 252 detalles de compra y 23 registros de acceso.
  - 9 combinaciones club × mes de objetivos y de ventas para 2025.
- **Control integral:**
  - `52_control_integral_final.sql`: 28 controles OK. Cubre el CSV íntegro, el conteo de tablas, vistas y columnas, el stock, las ventas, la asistencia, la fidelidad y el cumplimiento.
  - `54_validar_hechos_detalle_dw.sql`: 10 controles OK. Concilia la estrella con el modelo operacional y con las vistas del tablero.

---

## 8. P4 – Consultas SQL y resultados

### 8.1 ¿Qué eventos vendieron más tickets en 2024?

Universo: compra **APROBADA**, fechada en 2024, en ARS, de un evento de 2024 (R01–R03). Vista `vw_ventas_eventos_2024`, script 47.

| # | Evento | Club | Fecha | Tickets | Monto ARS |
|---:|---|---|---|---:|---:|
| 1 | DEMO_BI_C3_FID_EVT_ATS_2 | ATS | 14/09/2024 | 57 | 2.675.000 |
| 2 | DEMO_BI_C3_FID_EVT_RCA_2 | RCA | 07/12/2024 | 57 | 2.305.000 |
| 3 | DEMO_BI_C3_FID_EVT_SAN_2 | SAN | 24/08/2024 | 57 | 1.935.000 |
| 4 | DEMO_BI_C3_FID_EVT_ATS_1 | ATS | 09/03/2024 | 21 | 935.000 |
| 5 | DEMO_BI_C3_FID_EVT_RCA_1 | RCA | 22/06/2024 | 21 | 805.000 |
| 6 | DEMO_BI_C3_FID_EVT_SAN_1 | SAN | 17/02/2024 | 21 | 675.000 |
| 7 | DEMO_BI_C3_EVT_A | RCA | 15/04/2024 | 5 | 280.000 |
| 8 | DEMO_BI_C3_EVT_B | RCA | 20/07/2024 | 3 | 200.000 |
| 9 | DEMO_BI_C3_EVT_C | RCA | 12/11/2024 | 2 | 90.000 |
| | **Total** | | | **244** | **9.900.000** |

El empate en 57 tickets se resuelve por monto. El script 22 de la clase 3 se ejecuta antes de la carga de fidelidad, por eso muestra solo los eventos A, B y C (5, 3 y 2 tickets). La vista final incluye todos los escenarios de 2024.

### 8.2 ¿Qué club convocó más fans en 2024? (scripts 24–26)

Se mide con asistentes **distintos** con ingreso PERMITIDO en eventos de 2024 (R04–R05), no con usuarios que se declaran hinchas.

| Club | Asistentes únicos | Ingresos permitidos | Eventos con ingresos |
|---|---:|---:|---:|
| **ATS** | **5** | **7** | 2 |
| RCA | 4 | 6 | 2 |
| SAN | 3 | 6 | 2 |

La suma 5 + 4 + 3 da 12, pero el total de asistentes únicos es 11, porque una persona ingresó a eventos de dos clubes. El conteo distinto **no es aditivo**.

### 8.3 ¿Qué mes tuvo más eventos? Asistencia media mensual y anual

Scripts 27–28 y vista `vw_actividad_mensual_2024`, script 50.

- **Julio** es el mes con más eventos: 2 eventos con asistencia en el escenario del script 27, y 3 eventos organizados en 2024 si se cuentan todos los escenarios.
- **Media anual:** 19 ingresos / 6 eventos con accesos = **3,17 ingresos por evento**.
- **Media mensual de calendario:** 19 / 12 = **1,58**. Considerando solo los 5 meses con eventos, la media es 3,80.
- En 2024 se organizaron 15 eventos simulados. De ellos, 6 tuvieron registros de acceso.

### 8.4 ¿Quiénes son los fans más fieles? (scripts 30–33 y vistas 51_B3)

Orden: tickets aprobados en 2024 de mayor a menor, luego monto de mayor a menor, y después el comprador, de forma determinística con `ROW_NUMBER` (R07).

| # | Comprador | Tickets | Monto ARS |
|---:|---|---:|---:|
| 1 | DEMO_BI_C3_FID_ATS_U12 | 12 | 580.000 |
| 2 | DEMO_BI_C3_FID_RCA_U12 | 12 | 500.000 |
| 3 | DEMO_BI_C3_FID_SAN_U12 | 12 | 420.000 |
| 4 | DEMO_BI_C3_FID_ATS_U11 | 11 | 505.000 |
| 5 | DEMO_BI_C3_FID_RCA_U11 | 11 | 435.000 |
| 6 | DEMO_BI_C3_FID_SAN_U11 | 11 | 365.000 |
| 7 | DEMO_BI_C3_FID_ATS_U10 | 10 | 470.000 |
| 8 | DEMO_BI_C3_FID_RCA_U10 | 10 | 405.000 |
| 9 | DEMO_BI_C3_FID_SAN_U10 | 10 | 340.000 |
| 10 | DEMO_BI_C3_FID_ATS_U09 | 9 | 435.000 |

El Top 10 por equipo de afinidad (ATS, RCA y SAN, 10 posiciones cada uno, 30 filas) está en `vw_fidelizacion_top10_equipo_2024`. El volumen de compra en un año es una aproximación a la fidelidad, pero no prueba recurrencia entre temporadas.

### 8.5 Objetivos y cumplimiento ene–mar 2025 (scripts 36–43)

| Período | Club | % tickets | % monto | Brecha tickets | Brecha ARS |
|---|---|---:|---:|---:|---:|
| 202501 | ATS | 87,00 | 89,17 | −130 | −1.300.000 |
| 202501 | RCA | 80,67 | 82,78 | −290 | −3.100.000 |
| 202501 | SAN | 96,88 | 99,44 | −25 | −50.000 |
| 202502 | ATS | 96,67 | 96,55 | −40 | −500.000 |
| 202502 | RCA | 82,50 | 83,75 | −280 | −3.250.000 |
| 202502 | SAN | 96,84 | 96,36 | −30 | −400.000 |
| 202503 | ATS | **108,46** | **109,33** | +110 | +1.400.000 |
| 202503 | RCA | 88,82 | 89,05 | −190 | −2.300.000 |
| 202503 | SAN | **101,00** | **102,92** | +10 | +350.000 |

**Trimestre por club**, calculado como Σ venta / Σ objetivo:

- ATS: 98,29 % en tickets y 99,04 % en monto.
- RCA: 84,17 % y 85,34 %.
- SAN: 98,36 % y 99,69 %.
- **Total:** 10.185 / 11.050 tickets = **92,17 %** y ARS 123.350.000 / 132.500.000 = **93,09 %**.

RCA es el club con mayor brecha en los tres meses: es el foco de acción comercial.

---

## 9. P5 – Integración con la herramienta de BI (Metabase)

### 9.1 Conexión y modelo semántico

- **Conexión:** Metabase se conecta a `ticketup_tp` con el rol **`ticketup_dashboard_ro`**. El rol tiene solo `SELECT` sobre `ticketup_bi` y `ticketup_dw` y no ve el esquema operacional (scripts 44 y 51_B5 verifican que no puede insertar, actualizar ni borrar).
- **Esquemas sincronizados:** solo `ticketup_bi` y `ticketup_dw` (filtro de inclusión).
- **Medidas:** se definen como preguntas del *query builder* sobre las vistas. Ejemplos: compras como conteo distinto de `compra_id`, monto como suma de `monto_vendido_ars`, fans únicos como conteo distinto de asistentes con ingreso permitido, y % de cumplimiento como suma sobre suma.
- **Reglas de negocio:** quedan en las vistas del DW. La herramienta no las duplica.
- **Configuración reproducible:** `demo_local/configurar_metabase.py` crea por API la conexión, 20 preguntas y el tablero, y verifica que cada pregunta devuelva las cifras de referencia.

### 9.2 Tablero "TicketUP – Tablero BI (entrega final)" – 4 pestañas

| Pestaña | Tarjetas | Pregunta de negocio |
|---|---|---|
| **Ventas 2024** | 4 KPIs (39 compras, 244 tickets, ARS 9.900.000, 9 eventos), ranking de eventos, monto por mes y club (drill-down), cubo pivot mes × club con subtotales | P1 – eventos que más vendieron |
| **Asistencia 2024** | KPIs de ingresos (19), denegados (1) y fans únicos (11); fans e ingresos por club; asistencia media por evento y mes; eventos organizados por mes | P2 y P3 – convocatoria y actividad mensual |
| **Fidelización 2024** | Top 10 global, monto del Top 10 por equipo y Top 10 por equipo de afinidad | P4 – fans más fieles |
| **Objetivos 2025** | % de cumplimiento en tickets (92,17 %) y en monto (93,09 %), objetivo vs. venta por período y matriz con semáforo (verde ≥ 100 %, amarillo 90–100 %, rojo < 90 %) | KPIs de objetivos |

**Filtros del tablero:**

- **Período** (fecha del evento).
- **Club** (entidad deportiva).
- **Evento**.
- **Tipo de evento**.
- **Equipo de afinidad**, en la pestaña de fidelización.

Cada filtro se vincula a la columna correspondiente de cada tarjeta. Las tarjetas que no tienen esa dimensión no se ven afectadas.

### 9.3 Evidencias

Capturas generadas automáticamente con `demo_local/capturas_metabase.py`, sobre el tablero real, el 06/12/2026:

| Archivo | Contenido |
|---|---|
| `evidencias/metabase/01_Ventas_2024.png` | KPIs de ventas, ranking, gráfico mensual por club y cubo pivot |
| `evidencias/metabase/02_Asistencia_2024.png` | KPIs de asistencia, convocatoria por club y actividad mensual |
| `evidencias/metabase/03_Fidelizacion_2024.png` | Top 10 global y por equipo |
| `evidencias/metabase/04_Objetivos_2025.png` | Cumplimiento global, objetivo vs. venta y matriz con semáforo |
| `evidencias/looker_studio/` | Antecedente: las 4 páginas del tablero de Looker Studio de Carlos, más la página 4 con el filtro ATS (*slice*) |

---

## 10. Técnicas OLAP y cubo (Cube)

### 10.1 Técnicas en Metabase

| Técnica | Dónde se demuestra |
|---|---|
| **Slice** | Filtro *Club* = ATS: todo el tablero queda recortado a un club. Equivale a la página 4 de Looker Studio. |
| **Dice** | *Club* = RCA y SAN combinado con *Período* = julio a diciembre de 2024. |
| **Pivoting** | Tarjeta "Cubo: mes del evento × club" con el mes en filas, el club en columnas y las medidas tickets y monto. Desde la configuración se rotan los ejes. |
| **Roll-up / drill-up** | La misma tabla pivot muestra totales por mes, por club y general. En los gráficos temporales se cambia la granularidad de mes a trimestre o año. |
| **Drill-down** | Clic en una barra de "Monto vendido por mes del evento y club", luego *Desglosar por* Evento, y después *Ver estos registros* para llegar a los tickets. |
| **Drill-across** | Objetivo vs. venta en la pestaña Objetivos 2025: dos hechos combinados por las dimensiones conformadas período y club. |

### 10.2 Cubo OLAP con Cube

El modelo `cube/model/cubes/*.yml` define un cubo semántico sobre la estrella `ticketup_dw`:

- **Cubos de hechos:**
  - `ventas`: tickets, compras distintas, monto y precio medio. Incluye el segmento `universo_2024`, que reproduce el universo de las vistas del tablero.
  - `accesos`: intentos, ingresos, denegados, fans únicos y media de ingresos por evento.
  - `objetivos`: objetivos y ventas mensuales. El % de cumplimiento se recalcula como cociente de sumas en cada nivel.
- **Dimensiones conformadas:** `eventos` (club, tipo, país, escenario y fecha con jerarquía día, mes, trimestre y año), `clientes` (equipo de afinidad) y `ubicaciones`.
- **Pre-agregaciones** (el equivalente a un agregado MOLAP; Cube las elige automáticamente cuando una consulta encaja):
  - `mensual_por_club`: tickets y monto por mes, club, tipo de evento, estado y moneda.
  - `mensual_por_club_2024`: lo mismo restringido al segmento `universo_2024`. Responde el roll-up por club, el drill-down mensual y el pivot.
- **APIs:**
  - REST en `/cubejs-api/v1/load`.
  - SQL compatible con PostgreSQL, con `MEASURE(...)`: puerto 15433 en Docker y 15432 sin Docker.
  - Playground en http://localhost:4010 (Docker) o http://localhost:4000 (sin Docker).

**Conciliación** (`cube/probar_cube.py`): 8 de 8 consultas sin error. Ventas 39 / 244 / 9.900.000; asistencia 20 / 19 / 1 / 11 / 6 / 3,17; asistencia por club ATS 7/5, RCA 6/4 y SAN 6/3; objetivos 92,17 % y 93,09 %. Salidas en `resultados/cube_pruebas_api.txt` y `resultados/cube_api_sql.txt`.

Por la API SQL, el roll-up de evento a club da:

| Club | Tickets | Monto ARS |
|---|---:|---:|
| ATS | 78 | 3.610.000 |
| RCA | 88 | 3.680.000 |
| SAN | 78 | 2.610.000 |

### 10.3 Movimientos OLAP en el Cube Playground (evidencia)

Las capturas se generan con `python cube/capturas_cube.py` sobre el cubo real. La franja superior indica el movimiento y el resultado. Todas las cifras corresponden a **datos simulados** `DEMO_BI_*`. El paso a paso desde la pantalla vacía, con una captura por clic, está en la guía `docs/06_Guia_Cube_Playground.md`.

| # | Movimiento | Consulta | Resultado |
|---|---|---|---|
| 1 | Roll-up evento → club | `ventas.tickets` por `eventos.club`, segmento `universo_2024` | ATS 78 · RCA 88 · SAN 78 = 244 |
| 2 | Drill-down club → evento | filtro club = ATS, por `eventos.evento` | EVT_ATS_2: 57 · EVT_ATS_1: 21 |
| 3 | Drill-down año → mes | `ventas.fecha_evento` por mes (2024) × club | picos de 57 en ago, sep y dic |
| 4 | Pivot | la misma consulta en tabla cruzada | meses × clubes, rotable |
| 5 | Slice | cubo `accesos` con la fecha fija en 2024 | ATS 7/5 · RCA 6/4 · SAN 6/3 |
| 6 | Dice | club ∈ {ATS, RCA} × sector | ATS 56/22 · RCA 62/26 (GENERAL/VIP) |
| 7 | KPI no aditivo | cubo `objetivos` por club y total | 98,29 / 84,17 / 98,36 % → total 92,17 % |
| 8 | SQL generado | pestaña *Generated SQL* | consulta resuelta desde la pre-agregación |

![Roll-up de evento a club](../evidencias/cube/02_rollup_evento_a_club.png)

![Drill-down de ATS a sus eventos](../evidencias/cube/03_drilldown_club_a_evento_ATS.png)

![Drill-down temporal por mes y club](../evidencias/cube/04_drilldown_tiempo_mes_por_club.png)

![Pivot meses por club](../evidencias/cube/05_pivot_mes_por_club.png)

![Slice de asistencia 2024](../evidencias/cube/06_slice_asistencia_2024.png)

![Dice ATS y RCA por sector](../evidencias/cube/07_dice_ATS_RCA_por_sector.png)

![KPI de cumplimiento de objetivos 2025](../evidencias/cube/08_kpi_cumplimiento_objetivos_2025.png)

![SQL generado contra la pre-agregación](../evidencias/cube/09_sql_generado_preagregacion.png)

**Nota técnica.** En Windows, Cube Store, el almacén de pre-agregaciones, no funciona. En la demo sin Docker, las pre-agregaciones se materializan en PostgreSQL, en el esquema `ticketup_cube_preagg`, con el rol `ticketup_cube`, que solo tiene permiso de escritura en ese esquema. En Docker se usa Cube Store, que es la configuración recomendada.

### 10.4 Antecedente: tablero de Looker Studio de Carlos (Supabase)

El primer prototipo de Carlos Absueta tiene 4 páginas sobre las vistas de Supabase, consumidas con el rol `ticketup_dashboard_ro`. Sus cifras son las mismas que dan la base local, Metabase y Cube. Las capturas se tomaron el 07/12/2026 del reporte publicado. Todas corresponden a **datos simulados** `DEMO_BI_*`.

| Página | Contenido | Filtros (*slice* / *dice*) | Cifras |
|---|---|---|---|
| 1. Cumplimiento de Tickets | Objetivo vs. vendido por período y club, ene–mar 2025 | Entidad deportiva, período | 11.050 / 10.185 → 92,17 %; brecha −865 |
| 2. Cumplimiento monetario | Lo mismo en ARS | Entidad deportiva, período | 132,5 M / 123,35 M → 93,09 %; brecha −9,15 M |
| 3. Eventos y Asistencia | Ventas por evento y club, asistencia y análisis mensual 2024 | Entidad deportiva, mes del evento | 244 tickets · 9 eventos · ARS 9.900.000 · 39 compras; 19 ingresos · 11 únicos · 1 denegado |
| 4. Fidelización de Clientes | Top 10 general y por equipo, 2024 | Equipos | #1 ATS_U12: 12 tickets, ARS 580.000 |

![Looker Studio, página 1: cumplimiento de tickets](../evidencias/looker_studio/Pagina_1_Cumplimiento_Tickets_2025.png)

![Looker Studio, página 2: cumplimiento monetario](../evidencias/looker_studio/Pagina_2_Cumplimiento_Monetario_2025.png)

![Looker Studio, página 3: eventos y asistencia 2024](../evidencias/looker_studio/Pagina_3_Eventos_y_Asistencia_2024.png)

![Looker Studio, página 4: fidelización de clientes 2024](../evidencias/looker_studio/Pagina_4_Fidelizacion_Clientes_2024.png)

![Looker Studio, página 4 con el filtro Equipos = ATS (slice)](../evidencias/looker_studio/Pagina_4_Filtro_ATS_2024.png)

---

## 11. Calidad de datos, seguridad y limitaciones

### 11.1 Calidad y linaje

- El staging conserva los 100.000 registros originales. Los controles 01–02 del script 52 verifican que estén todos los tickets del CSV.
- Todos los escenarios llevan el prefijo `DEMO_BI_*` y la marca SIMULADO, también en las vistas. Una métrica sobre ellos demuestra el funcionamiento, no la actividad real.
- No se equiparan `mean_price`, `updated_at` ni la lectura de un QR con un ingreso económico cobrado.
- **Moneda (R03):** los importes de los escenarios se definieron en ARS en el script 34. Los importes COP ficticios se reinterpretaron como ARS **sin convertir**. No se hace conversión multimoneda sin una tasa verificada.
- Se distingue entre asistentes únicos e ingresos, y se respeta el año del evento.
- Los objetivos y ventas mensuales usan un único club responsable por evento, para no duplicar importes entre participantes.

### 11.2 Seguridad

- **Mínimo privilegio:** `ticketup_dashboard_ro` para la herramienta BI (solo lectura de `ticketup_bi` y `ticketup_dw`) y `ticketup_cube` para el cubo (lectura, más escritura solo en su esquema de pre-agregaciones). Ninguno accede al esquema operacional.
- Las claves de demo están documentadas en el README y **no deben usarse en producción**. El enlace público del tablero se habilita solo en el entorno local, para las capturas.

### 11.3 Limitaciones y próximos pasos

- Los escenarios 2024 y 2025 son simulados: hay que reemplazarlos por compras y accesos reales.
- `fact_venta_mensual` se carga agregada. En producción se derivaría de `fact_venta_ticket` con un ETL incremental y conciliación compra–pago (R16).
- Los scripts reconstruidos deben compararse con los originales si se recuperan de Supabase (`PREGUNTAS_PENDIENTES.md`, A1).
- **Escalabilidad:** índices sobre claves y fechas (ya presentes en `ticketup_dw`), partición de los hechos por año, pre-agregaciones de Cube con refresco programado y caché de Metabase.
- **Seguridad por país u organizador:** con vistas filtradas por rol, con el plan Pro de Metabase o con el contexto de seguridad de Cube.

---

## 12. Conclusiones

La solución cubre el ciclo completo pedido en el enunciado:

- **Datos:** ingesta preservada del CSV, modelo operacional normalizado con reglas que impiden la sobreventa, el doble ingreso y los asientos duplicados, y respuestas operativas verificables (stock 30, 5 casos de QR, relocalización con historial).
- **Modelo analítico:** una constelación con hechos de detalle (ticket y acceso) y hechos mensuales (objetivo y venta) que comparten dimensiones conformadas.
- **KPIs:** los no aditivos, como el cumplimiento y los asistentes únicos, se calculan *on-the-fly* y con la fórmula correcta.
- **Consumo:** tablero Metabase de 4 pestañas con filtros por período, club, evento y tipo de evento, que demuestra slice, dice, pivot, roll-up, drill-down y drill-across.
- **Cubo:** Cube centraliza las métricas y las expone por REST y por SQL, con pre-agregaciones.
- **Herramientas:** todo es gratuito, corre en una notebook y se recrea con un comando. La consistencia está verificada con 38 controles SQL y 8 conciliaciones del cubo.

Desde la perspectiva del negocio (con datos simulados), el tablero permite decidir en tres niveles:

- **Operativo:** disponibilidad y control de acceso.
- **Táctico:** calendario de eventos, convocatoria por club y campañas a los compradores más fieles.
- **Estratégico:** seguimiento de objetivos, donde RCA requiere acción comercial porque quedó entre el 81 % y el 89 % en los tres meses.

---

## 13. Anexos

### Anexo A. Trazabilidad de scripts

| Grupo | Scripts | Contenido |
|---|---|---|
| Ingesta | 01–04 | DDL inicial, staging y COPY del CSV, normalización, verificación (8 tablas, 100.000 tickets) y conciliación |
| Modelo V2 y reglas | 05–06, 12 | Aforo, localidad, asignación, historial, pago, QR, acceso, con triggers e índices parciales; pruebas de integridad |
| Consultas originales | 07–11, 14–15 | Escenario de stock, pagos y QR, intento de acceso, stock, validación de QR y relocalización |
| Preguntas nuevas | 16–19 | N1–N4 sobre el CSV real |
| Clase 3 (2024) | 20–35 | Compras, ventas, asistencia, fidelidad, ajuste a ARS (34) y control (35) |
| Clase 4 (2025) | 36–43 | Constelación de objetivos y ventas mensuales, vista de cumplimiento y controles |
| Capa de consumo | 44–51 | Rol de solo lectura, auditorías y las 8 vistas del tablero con sus permisos |
| Entrega final | 52–54 | Control integral (28), estrella `ticketup_dw` y su conciliación (10) |

Los scripts reconstruidos y la renumeración están detallados en `PREGUNTAS_PENDIENTES.md`, A1. Los originales recuperados están en `sql_referencia_original/`.

### Anexo B. Ejecución

Ver el `README.md` en la raíz de la entrega. Resumen del modo sin Docker:

1. `powershell -ExecutionPolicy Bypass -File demo_local\iniciar_demo.ps1` levanta PostgreSQL y Metabase, y crea la base si no existe.
2. `python demo_local\configurar_metabase.py` crea el tablero.
3. `powershell -ExecutionPolicy Bypass -File cube\iniciar_cube.ps1` levanta Cube. Después, `python cube\probar_cube.py` lo valida.

### Anexo C. Fuentes

- `Enunciado_TP_Final_BI_TicketUP.pdf`.
- Informe técnico de Carlos (04/12/2026), diccionario V4/V5, diagramas ER V3 y dimensional V4, y capturas de Looker Studio (`clase 7/extraido/Entregables/`).
- `scanned_tickets.csv`.
- Documentación oficial de PostgreSQL, Metabase y Cube (referencias completas en `docs/03_Investigacion_Metabase.md`).
