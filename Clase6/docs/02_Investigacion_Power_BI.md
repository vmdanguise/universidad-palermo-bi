# TicketUP – TP Final – Parte 2: Investigación tecnológica: Microsoft Power BI

> **Materia:** Business Intelligence & Analytics – Maestría en Inteligencia Artificial, Universidad de Palermo
> **Tecnología investigada:** Microsoft Power BI (y su integración con Microsoft Fabric)
> **Contexto de aplicación:** data warehouse PostgreSQL 16 de TicketUP SA (modelo constelación)
> **Fecha de relevamiento:** noviembre de 2026

---

## 1. Descripción general y arquitectura

Microsoft Power BI es una plataforma de *business intelligence* de autoservicio y de nivel empresarial que permite conectarse a fuentes heterogéneas, transformar y modelar datos, definir métricas y publicar reportes interactivos en la web, en móviles o embebidos en otras aplicaciones. Desde 2023 forma parte de **Microsoft Fabric**, la plataforma analítica unificada de Microsoft, con la que comparte capacidad, gobierno y almacenamiento (OneLake).

### 1.1 Componentes

| Componente | Función principal |
|---|---|
| **Power BI Desktop** | Aplicación gratuita para Windows donde se conectan fuentes, se transforma con Power Query, se modela (relaciones, medidas DAX) y se diseñan reportes (`.pbix` / `.pbip`). |
| **Power BI Service** (dentro de Fabric) | Servicio SaaS para publicar, compartir, programar refrescos, crear *dashboards*, apps, suscripciones y alertas, y administrar *workspaces* y permisos. |
| **On-premises data gateway** | Agente instalado en la red de la organización que conecta de forma segura el Service con fuentes no públicas (por ejemplo, un PostgreSQL on-premise). Modos estándar y personal. |
| **Power BI Mobile** | Apps para iOS y Android con vistas optimizadas y alertas. |
| **Power BI Report Server** | Servidor on-premise para reportes `.pbix` y paginados; se licencia con SQL Server Enterprise + Software Assurance o capacidad equivalente, y recibe funciones con retraso respecto del Service. |
| **Power BI Embedded** | Servicio (SKUs A de Azure o F de Fabric) para embeber reportes en aplicaciones propias. |

### 1.2 Motor analítico: VertiPaq / Analysis Services tabular

El núcleo de Power BI es el motor de **Analysis Services Tabular**. Los modelos semánticos (antes *datasets*) se almacenan en **VertiPaq**, un motor columnar en memoria con alta compresión (diccionario, codificación por valor, *run-length encoding*) que permite consultar cientos de millones de filas con respuesta interactiva. Las consultas combinan el *Storage Engine* (escaneo columnar) y el *Formula Engine* (evaluación de DAX). Por diseño, el motor favorece **esquemas estrella** (dimensiones con relaciones uno-a-muchos hacia tablas de hechos), lo que se alinea directamente con el modelo constelación de TicketUP.

### 1.3 Modos de conectividad

| Modo | Cómo funciona | Cuándo conviene |
|---|---|---|
| **Import** | Los datos se copian y comprimen en VertiPaq; se actualizan por refresco programado o incremental. | Máximo rendimiento y todas las funciones DAX; volúmenes que entran en el límite del modelo (1 GB en Pro, 100 GB en PPU, mayor en capacidades F). |
| **DirectQuery** | Cada interacción genera consultas SQL nativas contra la fuente; no se almacenan datos en el modelo. | Datos muy voluminosos o que requieren latencia casi real; depende del rendimiento de la base de origen. PostgreSQL soporta DirectQuery. |
| **Direct Lake** | Exclusivo de Fabric: el motor lee directamente archivos Delta/Parquet en OneLake, cargando columnas a memoria bajo demanda, sin refresco por copia. | Lakehouses o Warehouses de Fabric con grandes volúmenes; combina rendimiento cercano a Import con frescura cercana a DirectQuery. |
| **Modelos compuestos** | Combinan tablas en Import, DirectQuery y/o Direct Lake, y permiten tablas de agregación y modo *Dual*. | Dimensiones en Import + hechos detallados en DirectQuery, o extender un modelo publicado con datos locales. |

Existe además la **conexión en vivo** (*live connection*) a un modelo semántico ya publicado o a Analysis Services, que permite separar el equipo que modela del que diseña reportes.

### 1.4 Lenguajes: Power Query (M) y DAX

- **Power Query / lenguaje M:** motor ETL ligero y funcional con más de un centenar de conectores. Aplica *query folding*: traduce los pasos de transformación a SQL nativo de la fuente cuando es posible (PostgreSQL lo soporta). Se reutiliza en Excel y en los *Dataflows Gen2* de Fabric.
- **DAX (Data Analysis Expressions):** lenguaje de fórmulas para medidas, columnas calculadas, tablas calculadas y seguridad. Su concepto central es el **contexto de filtro** (y la transición de contexto con `CALCULATE`). Incluye funciones de inteligencia de tiempo (`TOTALYTD`, `SAMEPERIODLASTYEAR`, `DATEADD`) que requieren una tabla calendario marcada, rol que cumple `dim_fecha` en TicketUP.

### 1.5 Relación con Microsoft Fabric y OneLake

Microsoft Fabric unifica bajo una misma capacidad (medida en *Capacity Units*, CU) Data Factory, Data Engineering (Spark), Data Warehouse, Data Science, Real-Time Intelligence y Power BI. **OneLake** es el *data lake* lógico único de la organización, en formato abierto Delta Parquet, con *shortcuts* a ADLS Gen2 o Amazon S3 y *mirroring* de bases operacionales. Para Power BI esto implica: (a) modelos Direct Lake sobre OneLake; (b) facturación unificada mediante SKUs F; (c) gobierno centralizado (linaje, etiquetas de sensibilidad de Microsoft Purview, endosos); y (d) funciones de IA como **Copilot en Power BI**, que requiere una capacidad Fabric paga.

### 1.6 Diagrama de arquitectura (aplicado a TicketUP)

```mermaid
flowchart LR
    PG["PostgreSQL 16 - DW TicketUP"] --> GW["On-premises data gateway"]
    XL["Excel y SharePoint - objetivos de venta"] --> PQ
    API["APIs REST y archivos CSV"] --> PQ
    PG --> PQ["Power Query M en Power BI Desktop"]
    PQ --> MOD["Modelo semántico VertiPaq - medidas DAX y RLS"]
    MOD --> REP["Reportes PBIX o PBIP"]
    REP -->|"Publicar"| SVC["Power BI Service en Microsoft Fabric"]
    GW -->|"Refresco programado o DirectQuery"| SVC
    OL["OneLake - Lakehouse y Warehouse Delta"] -->|"Direct Lake"| SVC
    SVC --> WEB["Navegador - Apps y Dashboards"]
    SVC --> MOB["Power BI Mobile"]
    SVC --> M365["Teams, Excel y PowerPoint"]
    SVC --> EMB["Power BI Embedded"]
    SVC --> XMLA["XMLA endpoint - herramientas externas"]
```

---

## 2. Casos de uso típicos

**Casos de uso generales:** tableros ejecutivos de KPIs con *drill-down*; análisis de ventas por producto, canal, región y período; seguimiento de presupuesto vs. real combinando datos transaccionales con objetivos en Excel; monitoreo operativo casi en tiempo real (DirectQuery o Real-Time Intelligence); reportes paginados; analítica embebida en portales de clientes; y autoservicio analítico sobre modelos semánticos certificados.

**Aplicación a TicketUP SA:**

| Tablero | Tablas del DW | Métricas DAX de ejemplo | Usuarios |
|---|---|---|---|
| **Ventas** | `fact_ticket`, `dim_fecha`, `dim_evento`, `dim_tipo_ticket`, `dim_canal`, `dim_ubicacion` | Recaudación total, tickets vendidos, ticket promedio, ventas YoY, mix por canal (web, app, punto de venta), ventas por deporte (fútbol, básquet, tenis) y país (Colombia, México) | Gerencia comercial, dirección |
| **Asistencia y control de acceso** | `fact_evento`, `fact_ticket`, `dim_evento`, `dim_ubicacion`, `dim_organizacion` | % de ocupación (asistentes / capacidad), tasa de *no-show* (tickets vendidos sin lectura QR), ingresos por franja horaria | Operaciones, organizadores |
| **Fidelidad de clientes** | `fact_ticket`, `dim_cliente`, `dim_fecha` | Clientes recurrentes, frecuencia de compra, gasto por cliente, segmentación RFM, retención por cohorte | Marketing / CRM |
| **Cumplimiento de objetivos** | `fact_objetivo_venta`, `fact_ticket`, `dim_mes`, `dim_organizacion`, `dim_canal` | % de cumplimiento (real / objetivo), desvío absoluto, proyección de cierre de mes | Dirección, gerentes regionales |

El modelo constelación se representa en Power BI con las dimensiones compartidas (`dim_organizacion`, `dim_canal`, etc.) filtrando simultáneamente a varias tablas de hechos. Un punto de diseño relevante es la **diferencia de granularidad**: `fact_objetivo_venta` está a nivel mensual (`dim_mes`), mientras `fact_ticket` está a nivel diario (`dim_fecha`). Se recomienda relacionar `dim_fecha` con `dim_mes` o incorporar en `dim_fecha` la clave de mes, de modo que las medidas de cumplimiento se evalúen siempre a nivel de mes o superior.

---

## 3. Requerimientos e integración con fuentes de datos y herramientas BI

### 3.1 Requerimientos técnicos

- **Power BI Desktop:** Windows 10/11 o Windows Server de 64 bits; no hay versión nativa para macOS ni Linux (se recurre a máquinas virtuales o a la edición web del Service). Se recomiendan 8 GB de RAM o más, ya que el modelo Import se carga en memoria.
- **Power BI Service:** navegador moderno y cuenta organizacional de Microsoft Entra ID (no se admiten cuentas personales).
- **Gateway:** servidor Windows de 64 bits con salida HTTPS hacia Azure (sin puertos entrantes), cercano a la fuente y siempre encendido.

### 3.2 Conector PostgreSQL

Power BI incluye un **conector nativo para PostgreSQL** basado en el proveedor **Npgsql** (ya incluido en Desktop, sin instalación aparte). Soporta **Import** y **DirectQuery**, *query folding*, consultas SQL nativas y cifrado SSL/TLS (con certificados autofirmados puede requerirse instalarlos en el cliente y en el gateway). Para que el Service **refresque** un PostgreSQL on-premise o en red privada, como el DW de TicketUP, se requiere el **on-premises data gateway**; si la base estuviera en un servicio cloud accesible (por ejemplo, Azure Database for PostgreSQL), puede prescindirse de él.

### 3.3 Otras fuentes e integraciones

- **Fuentes:** Excel, CSV, SharePoint/OneDrive, SQL Server, Azure SQL, Fabric Lakehouse/Warehouse, Databricks, Snowflake, BigQuery, Redshift, Oracle, MySQL, Salesforce, Dynamics 365, OData y APIs REST (vía `Web.Contents`), entre otras.
- **Microsoft 365:** "Analizar en Excel" (tablas dinámicas sobre el modelo semántico), reportes en pestañas de **Teams**, complemento de **PowerPoint** con reportes en vivo y suscripciones por correo.
- **XMLA endpoint:** disponible en PPU y capacidades F; permite usar Tabular Editor, DAX Studio o SSMS para despliegues automatizados y particionamiento avanzado.
- **DevOps y APIs:** formato **PBIP** (TMDL/PBIR) versionable en Git, *deployment pipelines* y REST API para automatizar refrescos, administración y *embedding*.

### 3.4 Seguridad

- **Row-Level Security (RLS):** roles definidos con expresiones DAX que filtran filas según el usuario (`USERPRINCIPALNAME()`). En TicketUP se recomienda RLS dinámica para que cada gerente regional vea solo su país (Colombia o México) o cada organizador solo sus eventos (`dim_organizacion`).
- **Object-Level Security (OLS):** oculta tablas o columnas sensibles (por ejemplo, datos personales de `dim_cliente`).
- Autenticación con Microsoft Entra ID, acceso condicional, MFA, etiquetas de sensibilidad de Purview, roles de *workspace* (Admin, Member, Contributor, Viewer) y registros de auditoría.

---

## 4. Modelo de costos / licenciamiento

Power BI combina **licencias por usuario** y **licencias por capacidad**. Los precios siguientes son precios de lista en USD publicados por Microsoft, con pago anual, verificados en noviembre de 2026. **Los precios varían según región, moneda, acuerdo comercial (EA, CSP) e impuestos locales**, por lo que deben validarse antes de presupuestar.

### 4.1 Licencias por usuario

| Licencia | Precio de lista | Características principales |
|---|---|---|
| **Power BI Desktop** | Gratis | Creación de modelos y reportes locales. |
| **Free (Fabric free)** | Gratis | Uso personal en "Mi área de trabajo"; **no permite compartir** ni colaborar. En capacidades F64 o superiores habilita el consumo como lector. |
| **Pro** | USD 14 usuario/mes (incluida en Microsoft 365 E5) | Publicar, compartir y colaborar; modelos de hasta **1 GB**; **8 refrescos/día**. |
| **Premium Per User (PPU)** | USD 24 usuario/mes (add-on de USD 14 para quienes ya tienen Pro o E5) | Modelos de hasta **100 GB**, **48 refrescos/día**, XMLA lectura/escritura, *deployment pipelines*, refresco incremental avanzado. El contenido en *workspaces* PPU solo lo consumen usuarios PPU. |

### 4.2 Licencias por capacidad (Microsoft Fabric, SKUs F)

Las capacidades F se facturan a **USD 0,18 por CU-hora** (región East US) en pago por uso (*pay-as-you-go*), con posibilidad de pausar o escalar, o con reserva anual con descuento cercano al 40 %.

| SKU | CU | Pay-as-you-go (USD/mes) | Reservado 1 año (USD/mes) |
|---|---|---|---|
| F2 | 2 | 262,80 | 156,33 |
| F4 | 4 | 525,60 | — |
| F8 | 8 | 1.051,20 | — |
| F16 | 16 | 2.102,40 | — |
| F32 | 32 | 4.204,80 | — |
| F64 | 64 | 8.409,60 | 5.002,67 |

*Nota: los valores reservados de F4 a F32 no se incluyen porque no fueron relevados para este informe.*

Puntos clave:

- **Desde F64**, los lectores pueden consumir contenido con licencia **Free** y rol **Viewer**; los autores que publican siguen necesitando Pro o PPU.
- **Por debajo de F64**, todos los lectores también necesitan Pro o PPU; las capacidades chicas aportan las cargas de Fabric (Lakehouse, Warehouse, Spark, Direct Lake, Copilot) pero no eliminan las licencias por usuario.
- Los **SKUs P** (Power BI Premium por capacidad) están en proceso de retiro y Microsoft los reemplaza por SKUs F equivalentes (P1 ≈ F64).
- **Punto de equilibrio:** F64 reservado (USD 5.002,67/mes) ÷ USD 14 ≈ **357 lectores**. Por debajo de esa cantidad, licenciar Pro para todos resulta más económico.
- **Power BI Embedded (SKUs A de Azure):** desde A1 a aproximadamente USD 1,0081/hora (del orden de USD 736/mes si se mantiene encendida 730 horas), facturada por hora y pausable; orientada a embeber reportes para usuarios externos sin licencia Power BI.

### 4.3 Ejemplo de costos para TicketUP

Supuesto: **5 autores/analistas** (equipo de BI) y **25 lectores gerenciales** (dirección, comercial, operaciones y marketing en Colombia y México); total 30 usuarios.

| Escenario | Cálculo | USD/mes | USD/año |
|---|---|---|---|
| **A. Pro para los 30** | 30 × 14 | **420,00** | **5.040,00** |
| B. PPU para los 30 | 30 × 24 | 720,00 | 8.640,00 |
| C. F2 reservado + Pro para los 30 | 156,33 + 420 | 576,33 | 6.915,96 |
| D. F64 reservado + Pro para 5 autores | 5.002,67 + 70 | 5.072,67 | 60.872,04 |
| E. F64 PAYG + Pro para 5 autores | 8.409,60 + 70 | 8.479,60 | 101.755,20 |

El escenario A es el más conveniente: con 30 usuarios, un DW cuyo modelo comprimido se estima (de forma aproximada) por debajo de 1 GB y hasta 8 refrescos diarios, Pro cubre las necesidades. PPU se justificaría solo con modelos de más de 1 GB, más refrescos o XMLA de escritura. F64 recién sería competitivo con unos 357 lectores o más, por ejemplo si TicketUP abriera tableros a cientos de organizadores (caso en que también debería evaluarse Embedded). Si los usuarios ya tienen Microsoft 365 E5, Pro no tiene costo adicional.

---

## 5. Ventajas y desventajas

| Ventajas | Desventajas |
|---|---|
| Costo de entrada muy bajo (Desktop gratis, Pro a USD 14) y excelente relación costo/funcionalidad. | Desktop solo para Windows; equipos con macOS/Linux requieren virtualización. |
| Integración nativa con Microsoft 365 (Excel, Teams, PowerPoint, SharePoint) y Entra ID. | Fuerte dependencia del ecosistema Microsoft/Azure (*vendor lock-in*). |
| Motor VertiPaq muy performante y modelado semántico robusto (DAX, RLS/OLS). | DAX tiene una curva de aprendizaje pronunciada (contexto de filtro, transición de contexto). |
| Más de cien conectores (PostgreSQL nativo con DirectQuery) y Power Query con *query folding*. | Límites de Pro (1 GB por modelo, 8 refrescos/día) obligan a escalar a PPU o capacidad; requiere gateway para fuentes on-premise. |
| Integración con Fabric/OneLake, Direct Lake y Copilot. | Licenciamiento complejo (Free, Pro, PPU, F, A, P en retiro) y cambios frecuentes de precios. |
| Actualizaciones mensuales y gran comunidad, documentación y certificaciones (PL-300). | Menor flexibilidad de diseño visual que Tableau para visualizaciones muy personalizadas. |
| Gobierno empresarial: linaje, etiquetas de sensibilidad, auditoría, *deployment pipelines*, Git. | Report Server on-premise queda rezagado en funcionalidades y no hay despliegue on-premise completo. |

---

## 6. Cuándo se recomienda usarla y cuándo no

### 6.1 Recomendaciones

| Se recomienda Power BI cuando… | No se recomienda (o conviene evaluar alternativas) cuando… |
|---|---|
| La organización ya utiliza Microsoft 365, Teams o Azure. | Los usuarios trabajan mayoritariamente en macOS/Linux y deben crear contenido. |
| Se busca una solución de bajo costo para decenas o pocos cientos de usuarios. | Se requiere una solución 100 % on-premise, *open source* o sin nube por regulación estricta. |
| Existe un DW con modelo dimensional (estrella o constelación), como el de TicketUP. | Se necesita analítica embebida para miles de usuarios externos con presupuesto muy acotado. |
| Se necesita autoservicio gobernado con seguridad por filas. | La organización está estandarizada en Google Cloud y prioriza un modelo semántico basado en código (LookML). |
| Se planea escalar hacia un *lakehouse* y funciones de IA (Fabric, Copilot). | Se prioriza la exploración visual libre y altamente personalizada por analistas expertos. |

### 6.2 Comparación breve con alternativas

| Criterio | Power BI | Tableau | Looker | Qlik Sense | Metabase | Apache Superset |
|---|---|---|---|---|---|---|
| Proveedor / tipo | Microsoft, comercial | Salesforce, comercial | Google Cloud, comercial | Qlik, comercial | Open source + versión cloud paga | Open source (Apache) |
| Fortaleza principal | Costo, ecosistema M365, DAX | Visualización y exploración | Capa semántica LookML gobernada | Motor asociativo en memoria | Simplicidad, rápida adopción | Gratuito, flexible, SQL-first |
| Modelado semántico | Fuerte (tabular, DAX) | Medio (modelo de datos, *Tableau Semantics*) | Muy fuerte (LookML, código) | Fuerte (script de carga) | Básico | Básico (datasets y métricas) |
| Despliegue | SaaS (Fabric) + Report Server | Cloud y Server on-premise | Principalmente cloud (GCP) | SaaS y Client-Managed | Autoalojado o cloud | Autoalojado (o servicios gestionados como Preset) |
| Desktop multiplataforma | No (solo Windows) | Sí (Windows y macOS) | Web | Web | Web | Web |
| Costo relativo | Bajo | Alto | Alto (cotización) | Medio–alto | Bajo / gratis | Gratis (costo de infraestructura y operación) |
| Conector PostgreSQL | Sí, nativo | Sí, nativo | Sí | Sí | Sí | Sí |

*La comparación de costos es cualitativa: los precios de las alternativas no se relevaron en este informe y dependen de cotizaciones y ediciones.*

---

## 7. Conclusión aplicada a TicketUP

Power BI resulta una elección adecuada para TicketUP SA por cuatro razones. Primero, VertiPaq está optimizado para modelos dimensionales: la constelación del DW (tres hechos con dimensiones compartidas) se traslada de forma directa y DAX expresa con naturalidad recaudación, ocupación, *no-show* por QR, recurrencia y cumplimiento de objetivos. Segundo, el conector nativo de PostgreSQL (Npgsql), el *query folding* y el gateway resuelven la integración con el PostgreSQL 16 existente sin migrar datos. Tercero, el costo es bajo: Pro para 30 usuarios cuesta USD 5.040 al año, muy por debajo de F64, que solo se justificaría desde unos 357 lectores. Por último, RLS segmenta la información por país u organizador sin duplicar reportes.

Se recomienda: (1) iniciar con licencias **Pro** y modelo en modo **Import** con refresco programado vía gateway; (2) implementar RLS dinámica por país/organización y OLS sobre datos personales de clientes; (3) versionar el proyecto en formato **PBIP** con Git; y (4) reevaluar el licenciamiento si el modelo supera 1 GB, si se requieren más de 8 refrescos diarios (escalar a PPU) o si TicketUP decide ofrecer tableros a organizadores externos (evaluar Embedded o una capacidad Fabric). A mediano plazo, la migración del DW a un Warehouse/Lakehouse de Fabric con **Direct Lake** y el uso de **Copilot** son caminos de evolución posibles, aunque no imprescindibles para el alcance actual.

---

## 8. Referencias

1. Microsoft. *Power BI pricing*. https://www.microsoft.com/en-us/power-platform/products/power-bi/pricing
2. Microsoft. *Microsoft Fabric pricing*. https://azure.microsoft.com/en-us/pricing/details/microsoft-fabric/
3. Microsoft Learn. *Power BI service features by license type*. https://learn.microsoft.com/en-us/power-bi/fundamentals/service-features-license-type
4. Microsoft Learn. *Microsoft Fabric concepts and licenses*. https://learn.microsoft.com/en-us/fabric/enterprise/licenses
5. Microsoft Learn. *Power BI Premium Per User*. https://learn.microsoft.com/en-us/fabric/enterprise/powerbi/service-premium-per-user-faq
6. Microsoft Learn. *What is Power BI?* https://learn.microsoft.com/en-us/power-bi/fundamentals/power-bi-overview
7. Microsoft Learn. *Semantic model modes in the Power BI service*. https://learn.microsoft.com/en-us/power-bi/connect-data/service-dataset-modes-understand
8. Microsoft Learn. *Direct Lake overview*. https://learn.microsoft.com/en-us/fabric/fundamentals/direct-lake-overview
9. Microsoft Learn. *Use composite models in Power BI Desktop*. https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-composite-models
10. Microsoft Learn. *PostgreSQL database connector (Power Query)*. https://learn.microsoft.com/en-us/power-query/connectors/postgresql
11. Microsoft Learn. *What is an on-premises data gateway?* https://learn.microsoft.com/en-us/data-integration/gateway/service-gateway-onprem
12. Microsoft Learn. *Semantic model connectivity with the XMLA endpoint*. https://learn.microsoft.com/en-us/fabric/enterprise/powerbi/service-premium-connect-tools
13. Microsoft Learn. *Row-level security (RLS) with Power BI*. https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security
14. Microsoft Learn. *What is OneLake?* https://learn.microsoft.com/en-us/fabric/onelake/onelake-overview
15. Microsoft Learn. *Power BI Report Server*. https://learn.microsoft.com/en-us/power-bi/report-server/get-started
16. Microsoft. *Power BI Embedded pricing*. https://azure.microsoft.com/en-us/pricing/details/power-bi-embedded/
17. Microsoft Learn. *Power BI Desktop project (PBIP)*. https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview
