# TicketUP – TP Final – Parte 2: Investigación tecnológica: Metabase

> **Materia:** Business Intelligence & Analytics – Maestría en Inteligencia Artificial, Universidad de Palermo
> **Docente:** Ing. Rocío Vargas
> **Integrantes:** Carlos Alfredo Absueta Escalona · Vicente Matías Danguise · Carlos Emanuel Delgado Garay · Juan Andrés Mercado
> **Tecnología investigada:** Metabase (edición Open Source, con referencia a Metabase Cloud, Pro y Enterprise)
> **Tecnología complementaria (anexo):** Cube, como capa semántica / cubo OLAP
> **Contexto de aplicación:** PostgreSQL 16 local de TicketUP SA: esquema operacional `ticketup`, esquema analítico `ticketup_bi` (constelación mensual) y esquema estrella de detalle `ticketup_dw`
> **Fecha de relevamiento:** diciembre de 2026 (precios verificados el 06/12/2026)

> **Aclaración sobre los datos:** las cifras de 2024 y 2025 que aparecen en este documento provienen de **escenarios simulados** construidos para el TP. Solo el CSV de 100.000 tickets escaneados corresponde al conjunto de datos provisto por la cátedra.

---

## 1. Descripción general y arquitectura

**Metabase** es una herramienta de *business intelligence* de código abierto, orientada al autoservicio, que permite que usuarios sin conocimientos de SQL formulen preguntas sobre una base de datos, armen tableros interactivos y los compartan, mientras que los analistas técnicos pueden trabajar directamente en SQL. Nació en 2015 en San Francisco y se distribuye bajo licencia **AGPL** en su edición Open Source; la empresa Metabase Inc. comercializa además una versión gestionada en la nube (**Metabase Cloud**) y ediciones comerciales (**Pro** y **Enterprise**) con funciones de gobierno, seguridad y *embedding* avanzado.

A diferencia de Power BI (motor en memoria VertiPaq con modelo importado), Metabase **no almacena una copia de los datos**: funciona como una capa de consulta que traduce cada pregunta en SQL nativo y la ejecuta contra la base de origen (un enfoque equivalente al *DirectQuery* de Power BI o al modo en vivo de Looker Studio). Esto significa que el rendimiento depende en gran medida del diseño del *data warehouse* subyacente, lo cual se alinea con la decisión del grupo de resolver el modelado dimensional en PostgreSQL y no en la herramienta de visualización.

### 1.1 Componentes principales

| Componente | Función |
|---|---|
| **Servidor Metabase (JAR)** | Aplicación única empaquetada como archivo `metabase.jar`. El *backend* está escrito en **Clojure** y corre sobre la **JVM** (Java 21 o superior en las versiones actuales); el *frontend* es una aplicación web en React/TypeScript servida por un servidor **Jetty** embebido, por defecto en el puerto 3000. |
| **Base de aplicación (*application database*)** | Guarda los metadatos de Metabase: usuarios, grupos, permisos, preguntas, tableros, colecciones, configuración de conexiones, caché de resultados y registros de uso. **No** guarda los datos de negocio. |
| **Drivers / conectores** | Módulos que saben conectarse a cada motor de base de datos (en su mayoría vía JDBC), leer su metadata y traducir consultas a su dialecto SQL. |
| **Procesador de consultas** | Recibe las preguntas expresadas en **MBQL** (*Metabase Query Language*, la representación interna del *query builder*) o en SQL nativo, aplica permisos, filtros de tablero y límites, y genera el SQL definitivo para el driver. |
| **Capa semántica / Data Studio** | Metadatos enriquecidos de tablas y columnas, modelos, métricas, medidas, segmentos y glosario. |
| **Tareas programadas** | Sincronización de metadata, escaneo de valores de campos (para listas desplegables de filtros), envío de suscripciones y alertas, refresco de caché. |
| **API REST** | Todo lo que hace la interfaz web pasa por una API REST pública, utilizable para automatización e integración. |

### 1.2 Base de aplicación: H2 frente a PostgreSQL/MySQL

Al ejecutar el JAR sin configuración adicional, Metabase crea una base **H2** embebida (archivo `metabase.db.mv.db` junto al JAR). Es cómoda para pruebas y demostraciones locales —es lo que usa la demo de TicketUP en la notebook—, pero la documentación oficial **desaconseja H2 en producción**: es un archivo único que puede corromperse ante cortes abruptos, no admite varias instancias en paralelo y complica los respaldos. Para producción se recomienda una base **PostgreSQL** (preferida) o **MySQL/MariaDB**, configurada mediante variables de entorno:

```bash
export MB_DB_TYPE=postgres
export MB_DB_DBNAME=metabaseappdb
export MB_DB_HOST=localhost
export MB_DB_PORT=5432
export MB_DB_USER=metabase
export MB_DB_PASS=********
java -jar metabase.jar
```

Existe un comando de migración (`load-from-h2`) para pasar el contenido de una instancia H2 a PostgreSQL sin rehacer tableros, lo cual permite empezar con H2 y migrar al pasar a producción.

### 1.3 Conectores y drivers

Metabase incluye de fábrica conectores para más de veinte motores: **PostgreSQL**, MySQL/MariaDB, SQL Server, Oracle, BigQuery, Snowflake, Redshift, Databricks, ClickHouse, Athena, Presto/Trino/Starburst, Spark SQL, Druid, Vertica, SQLite, H2 y MongoDB (único NoSQL oficial), entre otros. Además existen **drivers de la comunidad** que se instalan copiando un JAR en la carpeta `plugins/` (por ejemplo, DuckDB). También permite **subir archivos CSV**, que se convierten en tablas dentro de una base conectada que tenga habilitada esa opción.

Al conectar una base, Metabase ejecuta una **sincronización** (*sync*, por defecto cada hora) para descubrir esquemas, tablas, columnas y claves foráneas, y un **escaneo** (*scan/fingerprinting*) que muestrea valores para inferir tipos semánticos (moneda, categoría, fecha, ciudad) y alimentar los filtros desplegables. En instalaciones con muchos esquemas puede restringirse qué esquemas se sincronizan.

### 1.4 *Query builder* frente a SQL nativo

Metabase ofrece dos formas de construir una pregunta:

- **Query builder (editor gráfico):** el usuario elige una tabla o modelo y encadena pasos de *Filtrar*, *Resumir* (métrica + agrupación), *Unir* (joins), *Columnas personalizadas* (expresiones como `SumIf`, `CountIf`, `case`) y *Ordenar/Limitar*. La pregunta se guarda en MBQL, por lo que Metabase "entiende" su estructura: puede aplicar filtros de tablero automáticamente, ofrecer **drill-through** (clic sobre un punto para ver el detalle o desagregar por otra dimensión) y construir **tablas pivot** con subtotales. Las tablas pivot solo están disponibles para preguntas del *query builder*.
- **Editor SQL nativo:** para consultas complejas (CTE, funciones de ventana). Admite **variables** (`{{periodo}}`) y **filtros de campo** que se conectan a los filtros del tablero, *snippets* reutilizables y referencias a otras preguntas guardadas (`{{#123}}`). Su desventaja es que Metabase no puede ofrecer el mismo nivel de *drill-through* ni pivot sobre SQL libre; la práctica recomendada es resolver la lógica compleja en una **vista** o en un **modelo** y explorar luego con el *query builder*.

### 1.5 Capa semántica: metadatos, modelos, métricas y medidas

- **Metadatos de tablas (*Table metadata*)**: nombres amigables, descripciones, tipos semánticos, visibilidad y relaciones de clave foránea (que habilitan los "joins implícitos" al filtrar por columnas de tablas relacionadas).
- **Modelos (*models*)**: preguntas curadas (en SQL o en el *query builder*) que se presentan como si fueran tablas limpias, con metadata propia. Pueden **persistirse** (materializarse) en la base de origen en un esquema auxiliar.
- **Métricas (*metrics*)**: agregaciones reutilizables y oficiales ("recaudación = suma de importe pagado"), con dimensiones curadas. Cuando se edita la definición, todas las preguntas que la usan se actualizan.
- **Medidas, segmentos y glosario**: segmentos son filtros con nombre (por ejemplo, "compras aprobadas"); el glosario documenta términos de negocio. En versiones recientes estas piezas se gestionan desde **Data Studio**, junto con **Transforms** (trabajos SQL o Python programados para preparar tablas).

Se trata de una capa semántica **liviana**: no reemplaza a un modelo tabular como el de Power BI ni a LookML, y las métricas quedan atadas a una fuente de datos concreta. Por eso, cuando se necesita una capa semántica compartida entre varias herramientas, se la complementa con productos como Cube o dbt (ver Anexo A).

### 1.6 Caché

Metabase puede guardar resultados de preguntas en la base de aplicación para no reconsultar la fuente. En la edición Open Source existe una política de caché por defecto de tipo **adaptativa** (el tiempo de vida es proporcional a la duración promedio de la consulta). Las políticas por **duración**, por **horario**, la configuración por base, tablero o pregunta y el **refresco preventivo** (*preemptive caching*) son funciones de Pro/Enterprise.

### 1.7 Visualización, tableros y técnicas OLAP

Los **tableros** (*dashboards*) admiten **pestañas**, tarjetas de texto, filtros (fecha, categoría, número, ID, ubicación) que se vinculan a columnas de cada tarjeta, **filtros cruzados** (clic en un gráfico filtra el resto), **comportamiento de clic personalizado** (navegar a otro tablero o pregunta pasando parámetros) y **X-rays** (tableros automáticos de exploración). Las visualizaciones incluyen tabla, **pivot**, barras, líneas, áreas, combinadas, torta, embudo, mapa, número, progreso, indicador (*gauge*), cascada y *scatter*.

En términos OLAP, la herramienta permite: **slice** (fijar un valor de una dimensión con un filtro), **dice** (combinar filtros en varias dimensiones), **drill-down / roll-up** (cambiar la granularidad temporal o desagregar desde el menú de drill-through) y **pivot** (rotar dimensiones entre filas y columnas en la tabla pivot, con subtotales y totales generales).

### 1.8 Permisos y seguridad

- **Grupos de usuarios** con permisos sobre **datos** (qué bases/esquemas/tablas puede consultar cada grupo y si puede usar el *query builder* o también SQL nativo) y sobre **colecciones** (ver o curar preguntas y tableros).
- Autenticación con usuario y contraseña, **Google Sign-In** y LDAP básico en Open Source; **SAML, JWT, OIDC, SCIM**, **seguridad por filas y columnas** (*row and column security*), suplantación de conexión (*impersonation*) y *database routing* están reservados a Pro/Enterprise.
- Una buena práctica, independiente de la edición, es conectar Metabase con un **usuario de base de datos de solo lectura**, de modo que ni siquiera un error de configuración permita modificar datos. TicketUP aplica esta práctica con el rol `ticketup_dashboard_ro` (sección 7).

### 1.9 *Embedding*, API REST, alertas y suscripciones

- ***Embedding*:** enlaces públicos (sin login), **guest/static embedding** mediante iframes firmados con JWT (disponible en Open Source con la marca "Powered by Metabase") y, en Pro/Enterprise, *modular embedding* (SDK para React), *full-app embedding*, marca blanca y aislamiento por *tenant*.
- **API REST:** todas las operaciones (crear preguntas, ejecutar consultas, administrar usuarios) se exponen vía HTTP con sesión o **API keys**; la documentación OpenAPI se publica en la propia instancia. En TicketUP se utilizó para automatizar la configuración del tablero de demostración. La **serialización** (exportar/importar contenido como YAML para control de versiones) es función de Pro.
- **Alertas y suscripciones:** envío programado de tableros o preguntas por **correo** (requiere servidor SMTP en Open Source) o **Slack**, y alertas cuando un resultado cumple una condición (por ejemplo, "cumplimiento menor al 90 %").
- **IA:** el asistente **Metabot** (consultas en lenguaje natural, generación y corrección de SQL) puede usarse con una clave propia de un proveedor de IA en todas las ediciones, y existe un servidor **MCP** para conectar agentes externos.

### 1.10 Opciones de despliegue

| Opción | Descripción | Uso recomendado |
|---|---|---|
| **JAR** | `java -jar metabase.jar` con un JRE 21+. Puerto configurable con `MB_JETTY_PORT`. | Pruebas locales y demos (es lo que usa la notebook de la defensa, con un JRE portable). Para producción, ejecutarlo como servicio con base de aplicación PostgreSQL. |
| **Docker** | Imagen oficial `metabase/metabase` (OSS) o `metabase/metabase-enterprise` (Pro/Enterprise). `docker run -d -p 3000:3000 --name metabase metabase/metabase`. | Opción recomendada por el fabricante para autoalojar en producción, con volumen o base PostgreSQL externa y un *reverse proxy* con HTTPS. |
| **Kubernetes / nubes** | Despliegues en AWS (Elastic Beanstalk, ECS), GCP, Azure o Kubernetes con *charts* de la comunidad. | Organizaciones con infraestructura propia y alta disponibilidad. |
| **Metabase Cloud** | Servicio gestionado por el fabricante (actualizaciones, respaldos, SMTP, elección de región). | Equipos que no quieren operar servidores. |

### 1.11 Diagrama de arquitectura aplicado a TicketUP

```mermaid
flowchart LR
    CSV["CSV 100.000 tickets escaneados"] --> OLTP["PostgreSQL 16 - esquema ticketup (20 tablas)"]
    OLTP -->|"SQL de carga"| BI["ticketup_bi - constelación mensual + 8 vistas"]
    OLTP -->|"Script 53"| DW["ticketup_dw - estrella de detalle (ticket y acceso)"]
    BI -->|"rol ticketup_dashboard_ro (solo lectura)"| MB["Metabase (JAR o Docker) :3000"]
    DW --> MB
    DW --> CUBE["Cube - capa semántica / OLAP"]
    MB --> APPDB[("Base de aplicación H2 (demo) o PostgreSQL (producción)")]
    CUBE -->|"API SQL :15432"| CLI["Clientes SQL / BI"]
    CUBE -->|"REST /cubejs-api/v1/load"| APP["Aplicaciones"]
    CUBE --> PG4000["Playground :4000"]
    MB --> USR["Navegador: tablero de 4 pestañas"]
    MB --> SUB["Suscripciones por correo / Slack"]
```

---

## 2. Casos de uso típicos

**Casos generales:**

1. **Autoservicio analítico en pymes y *startups*:** equipos sin analistas dedicados que necesitan responder preguntas rápidas sobre su base operacional o su *warehouse*.
2. **Tableros operativos y ejecutivos** sobre un *data warehouse* (PostgreSQL, BigQuery, Snowflake, Redshift), con filtros y suscripciones semanales por correo.
3. **Analítica embebida** en productos SaaS, mostrando a cada cliente sus propios datos (con *guest embedding* en Open Source o *modular embedding* y aislamiento por *tenant* en Pro).
4. **Exploración ad hoc por analistas** con el editor SQL, guardando las consultas como preguntas reutilizables.
5. **Monitoreo y alertas** (stock bajo, caída de ventas, errores) enviados a Slack o correo.
6. **Entornos académicos y de prototipado**, por su costo de licencia nulo y su instalación en minutos.

**Aplicación a TicketUP SA:**

| Necesidad de negocio | Fuente | Uso de Metabase |
|---|---|---|
| Ventas por evento y por mes | `vw_ventas_eventos_2024`, `vw_detalle_ventas_2024` | Números clave (compras, tickets, recaudación), ranking de eventos, drill-down mes → evento |
| Asistencia y control de acceso | `vw_asistencia_2024`, `vw_actividad_mensual_2024`, `ticketup_dw.fact_acceso` | Ingresos permitidos/denegados, asistentes únicos, convocatoria por club, pivot club × mes |
| Fidelización de hinchas | `vw_fidelizacion_detalle_2024`, `vw_fidelizacion_top10_global_2024`, `vw_fidelizacion_top10_equipo_2024` | Top 10 global y por equipo, por tickets y por importe |
| Cumplimiento de objetivos | `vw_cumplimiento_objetivos_mensuales` | Objetivo vs. real, brecha y porcentaje de cumplimiento por club y mes |
| Alertas comerciales (evolución) | Mismas vistas | Suscripción semanal a gerencia; alerta si el cumplimiento mensual cae bajo un umbral |

---

## 3. Requerimientos e integración con fuentes de datos y herramientas BI

### 3.1 Requerimientos técnicos

- **Servidor:** cualquier sistema donde corra Java (Windows, Linux, macOS; x86 o ARM). Para una instalación pequeña se sugieren del orden de 1–2 vCPU y 2–4 GB de RAM para la JVM; el consumo crece con la cantidad de usuarios concurrentes y la complejidad de los tableros (estimación orientativa; el dimensionamiento real depende del uso).
- **Java:** JRE **21 o superior** para las versiones actuales (Metabase 53 abandonó las versiones anteriores a Java 21; la documentación más reciente recomienda Eclipse Temurin y menciona Java 25 para las últimas versiones, por lo que conviene verificar la versión exigida por cada *release*). La demo de TicketUP usa Metabase **v0.65.6** con un **JRE 21 portable**.
- **Docker** (alternativa): el contenedor ya incluye la JVM, por lo que no hace falta instalar Java.
- **Base de aplicación:** H2 (incluida) para pruebas; PostgreSQL o MySQL/MariaDB para producción.
- **Clientes:** solo un navegador moderno; no hay aplicación de escritorio, por lo que creadores y lectores trabajan desde cualquier sistema operativo.
- **Red:** el servidor debe poder alcanzar las bases de datos de origen; para exponerlo a usuarios externos se recomienda un *reverse proxy* con HTTPS.

### 3.2 Integración con PostgreSQL

El conector de PostgreSQL es nativo (driver JDBC de PostgreSQL incluido). Se configuran host, puerto, base, usuario y contraseña, opcionalmente **SSL** y **túnel SSH**, y se puede limitar la sincronización a determinados esquemas. Metabase reconoce claves primarias y foráneas, lo que habilita los *joins* implícitos, y lee vistas convencionales y materializadas como si fueran tablas. Las consultas se ejecutan en vivo contra PostgreSQL: el diseño de índices, vistas y agregados en el DW impacta directamente en la velocidad del tablero.

### 3.3 Integración con otras herramientas

- **Capas semánticas y transformación:** puede consumir tablas generadas por **dbt** o conectarse a **Cube** a través de su API SQL compatible con PostgreSQL (Cube se presenta como una base PostgreSQL más).
- **Colaboración:** suscripciones por correo y Slack; exportación a CSV, XLSX, JSON, PNG y PDF.
- **Aplicaciones propias:** *embedding* por iframe o SDK, y API REST para automatización (aprovisionar usuarios, clonar tableros, ejecutar preguntas).
- **Agentes de IA:** servidor MCP y Metabot.

---

## 4. Modelo de costos / licenciamiento

Metabase cobra **por plan y por usuario con cuenta**, no por volumen de datos, cantidad de tableros ni cantidad de consultas. Los visitantes de enlaces públicos, de *guest embeds* y los destinatarios de suscripciones por correo **no** cuentan como usuarios. Los precios siguientes son **precios de lista en USD, sin impuestos**, tomados de la página oficial de precios de Metabase (versión de la página del 09/11/2026, consultada el **06/12/2026**). Pueden cambiar; deben verificarse antes de presupuestar.

### 4.1 Planes

| Plan | Despliegue | Precio de lista | Usuarios incluidos | Usuario adicional | Principales diferencias |
|---|---|---|---|---|---|
| **Open Source** | Autoalojado | **Gratis** (licencia AGPL) | Ilimitados | — | Query builder, SQL, modelos, métricas, tableros, pivot, drill-through, suscripciones (con SMTP propio), *guest embedding* con marca, API keys. Soporte solo de la comunidad. |
| **Starter** | Solo Metabase Cloud | **USD 100/mes** (USD 1.080/año, ≈ USD 90/mes con pago anual) | 5 | USD 6/mes (USD 65/año) | Las funciones de Open Source, gestionadas: alojamiento, respaldos, actualizaciones, correo administrado, SOC 2, soporte con SLA de 3 días. |
| **Pro** | Cloud o autoalojado (mismo precio) | **USD 575/mes** (USD 6.210/año, ≈ USD 517,50/mes con pago anual) | 10 | USD 12/mes (USD 130/año) | SAML/JWT/OIDC/SCIM, seguridad por filas y columnas, caché granular y preventiva, serialización, analítica de uso, *embedding* modular y marca blanca, colecciones oficiales y verificación de contenido. |
| **Enterprise** | Cloud o autoalojado | **Desde USD 20.000/año** (cotización) | A medida | A medida | Mismas funciones que Pro; agrega ingeniero de éxito dedicado, SLA de 1 día, facturación a medida y opciones de *single-tenant* o *air-gapped* con costo extra. |

Complementos con cargo: servicio de IA gestionado (primer millón de *tokens* gratis, luego USD 3,75 por millón; también puede usarse una clave propia sin cargo de Metabase), almacenamiento integrado en Cloud (1 millón de filas gratis, luego desde USD 2/mes), *Transforms* avanzados por ejecución e instancia de desarrollo para Pro/Enterprise (USD 100/mes). Starter y Pro tienen **14 días de prueba gratuita**.

### 4.2 Costo total de Open Source

La licencia es gratuita, pero el costo real incluye **infraestructura y operación**: un servidor o VM (orientativamente, decenas de USD por mes en una nube pública para una instancia chica), una base PostgreSQL para la aplicación, respaldos, actualizaciones, HTTPS, SMTP y horas de un perfil técnico. Para una organización sin equipo de infraestructura, Starter puede resultar más barato que el tiempo de operación.

### 4.3 Ejemplo para TicketUP (mismo supuesto que la investigación de Clase 6)

Supuesto: **5 autores/analistas** y **25 lectores** (30 usuarios con cuenta).

| Escenario | Cálculo (pago anual) | USD/año aprox. |
|---|---|---|
| **A. Open Source autoalojado** | Licencia 0 + infraestructura y operación | 0 de licencia (+ costo de servidor y horas técnicas) |
| **B. Starter (Cloud)** | 1.080 + 25 × 65 | **2.705** |
| C. Pro (Cloud o propio) | 6.210 + 20 × 130 | 8.810 |
| D. Enterprise | Cotización | ≥ 20.000 |
| *Referencia: Power BI Pro* | 30 × USD 14 × 12 | *5.040* |
| *Referencia: Looker Studio* | Gratis; Pro: USD 9 por usuario/proyecto/mes solo para quien crea en espacios Pro | *0 a 540 (5 creadores con Pro)* |

Para el alcance del TP, **Open Source** es suficiente. En una operación real con Colombia y México, si se necesitara que cada gerente vea solo su país (seguridad por filas) o inicio de sesión corporativo (SAML), habría que pasar a **Pro**; alternativamente, en Open Source puede resolverse con vistas filtradas y grupos con permisos por tabla, a costa de duplicar contenido.

---

## 5. Ventajas y desventajas

| Ventajas | Desventajas |
|---|---|
| Licencia Open Source gratuita y sin límite de usuarios; código auditable. | La licencia AGPL obliga a publicar modificaciones si se redistribuye una versión alterada; algunas empresas la evitan por política. |
| Instalación en minutos (un JAR o un contenedor) y curva de aprendizaje muy baja para usuarios de negocio. | Capa semántica liviana: métricas atadas a una fuente, sin un lenguaje de modelado comparable a DAX o LookML. |
| *Query builder* que permite a no técnicos filtrar, agrupar, hacer drill-through y pivot sin SQL. | Las tablas pivot y buena parte del drill-through no funcionan sobre preguntas en SQL nativo. |
| Multiplataforma (todo vía web), sin aplicación de escritorio exclusiva de Windows. | Sin motor en memoria propio: el rendimiento depende de la base de origen y de su modelado. |
| Consulta en vivo: los datos siempre están actualizados, sin refrescos programados ni *gateway*. | Seguridad por filas/columnas, SSO empresarial, caché granular y serialización solo en Pro/Enterprise (salto de USD 0 a USD 575/mes). |
| API REST completa, *embedding*, suscripciones y alertas incluidas en Open Source. | Menor flexibilidad visual que Power BI o Tableau (formatos, visualizaciones personalizadas, diseño pixel a pixel). |
| Precio no depende de volumen de datos, tableros ni consultas. | La base H2 por defecto no sirve para producción; autoalojar exige operar JVM, base de aplicación, respaldos y actualizaciones. |
| Comunidad activa y lanzamientos frecuentes. | Cambios frecuentes en la interfaz y en el empaquetado de funciones entre ediciones. |

---

## 6. Cuándo se recomienda usarla y cuándo no

### 6.1 Recomendaciones

| Se recomienda Metabase cuando… | No se recomienda (o conviene evaluar alternativas) cuando… |
|---|---|
| Ya existe un DW o una base SQL bien modelada (estrella/constelación) y se busca exponerla rápido. | Los datos están dispersos en planillas y APIs y se necesita un ETL potente dentro de la herramienta (Power BI con Power Query es más fuerte). |
| El presupuesto de licencias es nulo o muy bajo y hay capacidad técnica para autoalojar. | Se requiere seguridad por filas o SSO corporativo pero no hay presupuesto para Pro. |
| Los usuarios son de negocio y necesitan autoservicio simple. | Se necesitan cálculos analíticos complejos (inteligencia de tiempo avanzada, modelos tabulares, escenarios *what-if*). |
| Hay usuarios en distintos sistemas operativos o se trabaja 100 % web. | La organización está estandarizada en Microsoft 365 o Google Workspace y prioriza la integración nativa. |
| Se quiere embeber tableros en una aplicación propia. | Se requieren reportes paginados o con diseño de impresión estricto. |
| Se quiere mantener los datos en infraestructura propia (soberanía de datos). | La base de origen es lenta y no se puede optimizar ni agregar una capa de agregados. |

### 6.2 Comparación con Looker Studio, Power BI y Apache Superset

| Criterio | **Metabase** | **Looker Studio** (renombrado *Data Studio* en 2026) | **Power BI** | **Apache Superset** |
|---|---|---|---|---|
| Proveedor / tipo | Metabase Inc.; Open Source (AGPL) + Cloud/Pro | Google; SaaS gratuito + Pro | Microsoft; comercial (SaaS en Fabric) | Apache Software Foundation; Open Source (Apache 2.0); versión gestionada: Preset |
| Despliegue | Autoalojado (JAR/Docker) o Cloud | Solo nube de Google | SaaS + Desktop Windows; Report Server *on-premise* limitado | Autoalojado (Docker/Kubernetes) o Preset Cloud |
| Motor de datos | Consulta en vivo a la fuente | Consulta en vivo (con caché) o extractos | VertiPaq en memoria (Import), DirectQuery, Direct Lake | Consulta en vivo a la fuente |
| Facilidad para usuario de negocio | Muy alta (*query builder*) | Alta (arrastrar y soltar) | Media (DAX tiene curva pronunciada) | Media–baja (orientado a SQL) |
| Modelado semántico | Básico (modelos, métricas, segmentos) | Básico (campos calculados por fuente) | Fuerte (modelo tabular, DAX, RLS/OLS) | Básico (*datasets*, métricas, columnas calculadas) |
| Pivot / drill-down | Sí (pivot con subtotales; drill-through) | Sí (tablas dinámicas; desglose por jerarquías) | Sí (matriz, jerarquías, drill-through) | Sí (pivot table; drill-by/drill-to-detail) |
| Seguridad por filas | Solo Pro/Enterprise | Credenciales del lector / filtros por correo electrónico | Sí, en Pro | Sí (RLS por rol), incluida |
| Conector PostgreSQL | Nativo | Nativo (requiere IP pública/accesible desde Google) | Nativo (Npgsql); requiere *gateway* para bases locales | Nativo (SQLAlchemy) |
| Costo de licencia (lista, dic. 2026) | OSS gratis; Starter USD 100/mes (5 usuarios); Pro USD 575/mes (10 usuarios) | Gratis; Pro USD 9 por usuario/proyecto/mes | Pro USD 14 por usuario/mes; PPU USD 24 | Gratis; Preset: 5 usuarios gratis, Professional USD 20 por usuario/mes (anual) |
| Uso en TicketUP | **Herramienta de la defensa final** (local) | Antecedente: tablero de Carlos sobre Supabase (página 4 con filtro de equipos = *slice*) | Investigación de Clase 6 | Alternativa evaluada |

*Precios de Looker Studio, Power BI y Preset tomados de sus páginas oficiales o de fuentes que las citan, consultadas en diciembre de 2026; valores aproximados, verificar antes de presupuestar.*

**Lectura de la comparación para TicketUP:** Looker Studio fue útil en la etapa con Supabase porque es gratuito y web, pero obliga a exponer la base a Internet y no permite trabajar sin conexión; Power BI ofrece el mejor modelado semántico pero requiere Windows para crear contenido y licencias para compartir; Superset es gratuito e incluye RLS, pero su operación (varios servicios: web, *workers*, Redis, base de metadatos) y su orientación a SQL lo hacen menos amigable para usuarios de negocio. Metabase quedó como el mejor equilibrio para una **demo local, sin costo y sin depender de la nube**, sobre un DW ya modelado en PostgreSQL.

---

## 7. Aplicación en TicketUP

### 7.1 Conexión segura a PostgreSQL

Metabase se conectó al PostgreSQL 16 local con el rol **`ticketup_dashboard_ro`**, creado por el script `44_crear_rol_dashboard_solo_lectura.sql` (el mismo rol que antes usaba Looker Studio contra Supabase). El rol tiene:

- `CONNECT` sobre la base y `USAGE` sobre el esquema `ticketup_bi`;
- `SELECT` exclusivamente sobre las **8 vistas** del tablero (scripts 44, 49_B4 y 51_B5): `vw_cumplimiento_objetivos_mensuales`, `vw_ventas_eventos_2024`, `vw_detalle_ventas_2024`, `vw_asistencia_2024`, `vw_actividad_mensual_2024`, `vw_fidelizacion_detalle_2024`, `vw_fidelizacion_top10_global_2024` y `vw_fidelizacion_top10_equipo_2024`;
- **sin** `INSERT`, `UPDATE` ni `DELETE`, y **sin acceso al esquema operacional** `ticketup` (verificado con `has_table_privilege` y `has_schema_privilege` en los mismos scripts).

De este modo se aplica el principio de **mínimo privilegio**: aunque alguien escriba SQL nativo en Metabase, no puede leer datos personales del OLTP ni modificar los hechos. Para la exploración del esquema de detalle `ticketup_dw` y el cubo, se usa una conexión de lectura análoga.

### 7.2 Tablero de 4 pestañas

| Pestaña | Contenido principal (datos simulados) |
|---|---|
| **Ventas 2024** | Números clave: 39 compras aprobadas, 244 tickets, 9 eventos, ARS 9.900.000. Ranking de eventos: líder `DEMO_BI_C3_FID_EVT_ATS_2` con 57 tickets y ARS 2.675.000. Evolución mensual por club con drill-down a evento. Cubo pivot mes del evento × club (tickets y monto ARS) con subtotales. |
| **Asistencia 2024** | 20 intentos de acceso: 19 permitidos y 1 denegado; 11 asistentes únicos; 6 eventos con accesos (de 15 organizados en 2024). Convocatoria por club: ATS 7 ingresos / 5 hinchas, RCA 6 / 4, SAN 6 / 3. Julio es el mes con más eventos del escenario (2); media de 3,17 ingresos por evento y 1,58 de promedio mensual calendario. |
| **Fidelización 2024** | Top 10 global y por equipo: ATS_U12 (12 tickets, ARS 580.000), RCA_U12 (ARS 500.000), SAN_U12 (ARS 420.000). |
| **Objetivos 2025** | Enero–marzo 2025: objetivo 11.050 tickets / ARS 132.500.000; ventas 10.185 tickets / ARS 123.350.000; cumplimiento **92,17 %** en tickets y **93,09 %** en monto, por club y mes, con brecha y semáforo. |

**Filtros del tablero:** *Período* (fecha del evento), *Club* (entidad deportiva), *Evento*, *Tipo de evento* y, en la pestaña de fidelización, *Equipo de afinidad*. Cada filtro se vincula a la columna correspondiente de cada tarjeta; si una tarjeta no tiene esa dimensión, el filtro simplemente no la afecta (por ejemplo, *Evento* no aplica a la pestaña de objetivos, cuyo grano es club × mes).

### 7.3 Técnicas OLAP demostradas

- **Slice:** elegir un único club en el filtro *Club* (equivale a la página 4 de Looker Studio con el filtro de equipos).
- **Dice:** combinar *Período* = julio–diciembre y *Club* = RCA y SAN.
- **Pivoting y roll-up:** tarjeta *"Cubo: mes del evento × club"* (pestaña Ventas 2024), construida con el *query builder*: **mes en filas, club en columnas**, tickets y monto ARS como medidas, con totales por mes, por club y total general; desde la configuración se rotan filas y columnas (club × mes).
- **Drill-down / roll-up:** en el gráfico *"Monto vendido por mes del evento y club"*, clic sobre una barra → menú de drill-through → desagregar por **evento**; para volver, se quita el desglose o se cambia la granularidad temporal (mes → trimestre → año).

### 7.4 Decisiones de modelado reflejadas en la herramienta

- El KPI de cumplimiento se calcula en una **vista convencional (no materializada, *on-the-fly*)**: el objetivo se guarda físicamente porque es un dato de entrada, pero el porcentaje es un **ratio no aditivo**. El total del trimestre se calcula como **Σ ventas / Σ objetivo** (10.185 / 11.050 = 92,17 %), nunca como promedio de porcentajes mensuales. En Metabase esto se respeta definiendo la métrica como `Sum(tickets_vendidos) / Sum(objetivo_tickets)` en lugar de promediar la columna de porcentaje.
- Los **asistentes únicos** se calculan con conteo distinto: la suma por club (5 + 4 + 3 = 12) supera los 11 únicos totales porque un mismo hincha ingresó a eventos de más de un club; el conteo distinto no es aditivo entre clubes.
- El modelo analítico mensual es una **constelación de hechos** (`fact_objetivo_mensual` y `fact_venta_mensual` comparten `dim_periodo` y `dim_entidad_deportiva`), lo que permite el *drill-across* objetivo vs. real.

---

## 8. Conclusión

Metabase resultó adecuada para TicketUP porque: (1) se apoya en el modelado ya resuelto en PostgreSQL y no obliga a duplicar lógica en la herramienta; (2) su costo de licencia es nulo y corre íntegramente en una notebook, sin depender de Internet durante la defensa; (3) el *query builder* cubre las técnicas OLAP exigidas (slice, dice, pivot y drill-down) sin SQL; y (4) permite aplicar seguridad a nivel de base con un rol de solo lectura. Sus límites —capa semántica liviana y funciones de gobierno solo en Pro— se mitigan con un buen DW y, si se requiere, con una capa semántica externa como Cube. Para un despliegue real se recomienda Docker con base de aplicación PostgreSQL, HTTPS, respaldos y, si TicketUP necesitara seguridad por país u organizador, evaluar el plan Pro.

---

## Anexo A. Cube como capa semántica / OLAP complementaria

**Cube** (antes Cube.js) es una **capa semántica universal** de código abierto (*Cube Core*, licencia Apache 2.0) con una versión gestionada, **Cube Cloud**. Se ubica entre el DW y las herramientas de consumo: se define una vez el modelo de negocio y se lo expone, con las mismas reglas, a herramientas BI, aplicaciones y agentes de IA.

**Conceptos principales:**

- **Cubos** (`cubes`): cada uno se apoya en una tabla o consulta SQL (por ejemplo, `ticketup_dw.fact_venta_ticket`) y declara **medidas** (`count`, `sum`, `count_distinct`, ratios: tickets, recaudación, compras distintas, asistentes únicos) y **dimensiones** (evento, club, fecha con granularidades día/mes/trimestre/año, estado de compra). Las relaciones (`joins`) entre cubos reproducen el esquema estrella.
- **Vistas** (`views`): fachadas que combinan medidas y dimensiones de varios cubos para un público determinado.
- **Pre-agregaciones** (`pre_aggregations`): tablas de agregados que Cube construye y refresca automáticamente (por ejemplo, tickets por club y mes) y guarda en **Cube Store**; las consultas que encajan con una pre-agregación se responden sin tocar la base de origen. Es el equivalente moderno de un cubo MOLAP o de las tablas de agregación.
- **APIs:** **API SQL** compatible con el protocolo de PostgreSQL (en Cube Core se habilita con `CUBEJS_PG_SQL_PORT`; en TicketUP, puerto **15432**), donde los cubos aparecen como tablas y se consulta con `MEASURE(...)`; **API REST** con el endpoint **`/cubejs-api/v1/load`** (consulta JSON con `measures`, `dimensions`, `timeDimensions` y `filters`); además GraphQL, y en Cube Cloud, APIs DAX/MDX.
- **Playground** (modo desarrollo, puerto **4000**): interfaz web para explorar el modelo, armar consultas, ver el SQL generado y probar pre-agregaciones.

**Despliegue en TicketUP:** dos variantes con el mismo modelo (`cube/model/cubes/*.yml`: cubos `ventas`, `accesos`, `objetivos` y dimensiones conformadas `eventos`, `clientes`, `ubicaciones`); puertos 4000 (Playground y REST) y 15432 (API SQL).
- **Docker** (`docker/docker-compose.yml`, imagen `cubejs/cube:v1.8`): las pre-agregaciones se guardan en Cube Store, que es la configuración recomendada.
- **Sin Docker** (Node.js, `cube/iniciar_cube.ps1`), probada en la notebook el 06/12/2026. Cube Store no funciona en Windows: las pre-agregaciones se materializan en PostgreSQL, en el esquema `ticketup_cube_preagg`. `cube/probar_cube.py` concilia por API REST las cifras del tablero, con 8/8 pruebas sin error (`resultados/cube_pruebas_api.txt`).

**Costos:** Cube Core es gratuito y autoalojado. Cube Cloud (página oficial consultada el 06/12/2026): plan *Free* para desarrollo (hasta 1.000 consultas diarias), *Starter* USD 40 por desarrollador/mes, *Premium* USD 80 por desarrollador/mes y *Enterprise* a medida, más costos de cómputo por hora en despliegues dedicados (aproximado, verificar).

**Por qué complementa a Metabase:**

1. **Una sola definición de las métricas:** la regla "cumplimiento = Σ ventas / Σ objetivo" o "asistentes únicos = conteo distinto" vive en Cube y la consumen por igual Metabase, una planilla, una aplicación o un agente, evitando que cada herramienta la recalcule distinto.
2. **Rendimiento:** las pre-agregaciones resuelven el principal punto débil de Metabase (no tiene motor en memoria) cuando el volumen crece, por ejemplo al pasar de los datos simulados al CSV de 100.000 tickets o a millones de registros.
3. **Integración transparente:** como la API SQL habla el protocolo de PostgreSQL, Metabase puede conectarse a Cube como si fuera una base PostgreSQL más.
4. **Concepto OLAP explícito:** medidas, dimensiones y jerarquías temporales materializan el cubo multidimensional visto en la materia, mientras Metabase aporta la capa de visualización y autoservicio.

La contracara es una pieza más para operar (un servicio Node/Rust con su caché) y un modelo que se escribe en YAML o JavaScript, lo que requiere perfil técnico.

---

## Referencias

1. Metabase. *Pricing* (página y referencia de precios, versión 09/11/2026; consultada el 06/12/2026). https://www.metabase.com/pricing/
2. Metabase. *Understanding Metabase plans*. https://www.metabase.com/understanding-plans
3. Metabase Docs. *Installing Metabase*. https://www.metabase.com/docs/latest/installation-and-operation/installing-metabase
4. Metabase Docs. *Running the Metabase OSS JAR file*. https://www.metabase.com/docs/latest/installation-and-operation/running-the-metabase-jar-file
5. Metabase Docs. *Running Metabase on Docker*. https://www.metabase.com/docs/latest/installation-and-operation/running-metabase-on-docker
6. Metabase Docs. *Configuring the Metabase application database*. https://www.metabase.com/docs/latest/installation-and-operation/configuring-application-database
7. Metabase Docs. *Migrating from H2*. https://www.metabase.com/docs/latest/installation-and-operation/migrating-from-h2
8. Metabase Docs. *Databases* (conectores oficiales y de la comunidad). https://www.metabase.com/docs/latest/databases/connecting
9. Metabase Docs. *Pivot tables*. https://www.metabase.com/docs/latest/questions/visualizations/pivot-table
10. Metabase Docs. *Metrics*. https://www.metabase.com/docs/latest/data-modeling/semantic-layer/metrics
11. Metabase Docs. *Models*. https://www.metabase.com/docs/latest/data-modeling/models/models
12. Metabase Docs. *Caching query results*. https://www.metabase.com/docs/latest/configuring-metabase/caching
13. Metabase Docs. *Permissions overview*. https://www.metabase.com/docs/latest/permissions/introduction
14. Metabase Docs. *Embedding overview*. https://www.metabase.com/docs/latest/embedding/introduction
15. Metabase Docs. *API*. https://www.metabase.com/docs/latest/api
16. Metabase. *Metabase 53 release notes* (requisito de Java 21+). https://www.metabase.com/releases/metabase-53
17. Metabase. *Releases en GitHub*. https://github.com/metabase/metabase/releases
18. Google Cloud. *Looker Studio / Data Studio – Pricing*. https://cloud.google.com/looker-studio
19. Google Cloud Docs. *Data Studio Pro subscription overview*. https://docs.cloud.google.com/data-studio/pro-subscription-overview
20. Microsoft. *Power BI pricing*. https://www.microsoft.com/en-us/power-platform/products/power-bi/pricing
21. Apache Superset. *Documentation*. https://superset.apache.org/docs/intro
22. Preset. *Pricing* (consultado en diciembre de 2026). https://preset.io/pricing/
23. Cube Docs. *SQL API*. https://docs.cube.dev/reference/core-data-apis/sql-api
24. Cube Docs. *REST API*. https://docs.cube.dev/product/apis-integrations/rest-api
25. Cube Docs. *Pre-aggregations*. https://docs.cube.dev/product/caching/using-pre-aggregations
26. Cube. *Pricing* (consultado el 06/12/2026). https://cube.dev/pricing
27. Cube Docs. *Connecting Metabase to Cube*. https://docs.cube.dev/product/configuration/visualization-tools/metabase
28. TicketUP SA. Scripts SQL del TP: `44_crear_rol_dashboard_solo_lectura.sql`, `41_crear_vista_cumplimiento_objetivos.sql`, `49_B4_permisos_vista_asistencia_2024.sql`, `51_B5_permisos_dashboard_vistas_2024.sql`, `53_crear_hechos_detalle_dw.sql` (carpeta `sql/`).
