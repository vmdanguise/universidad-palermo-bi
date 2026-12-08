# TicketUP – TP Final – Business Intelligence & Analytics

**Maestría en Inteligencia Artificial – Universidad de Palermo**
**Caso:** TicketUP SA, venta de tickets electrónicos con control de acceso por QR para fútbol, básquet y tenis en Colombia y México.

| Parte del enunciado | Dónde está resuelta |
|---|---|
| Parte 1 – P1.a Modelo operacional | Sección 2 · `sql/01_ddl_oltp.sql`, `sql/03_vistas_oltp.sql`, `sql/04_consultas_oltp.sql` |
| Parte 1 – P1.b Modelo dimensional y KPIs | Sección 3 · `sql/05_ddl_dw.sql`, `sql/06_etl_oltp_a_dw.sql` |
| Parte 1 – P2 Diccionario de datos | Sección 4 · `../Clase5/diccionario_datos.html` |
| Parte 1 – P3 Implementación (DDL, datos, vistas) | Sección 5 · `sql/01` a `sql/08`, `python/` |
| Parte 1 – P4 Consultas SQL | Sección 6 · `sql/04_consultas_oltp.sql`, `sql/07_consultas_dw.sql`, `resultados/` |
| Parte 1 – P5 Herramienta de BI | Sección 7 · `docs/03_Guia_Power_BI.md` |
| Parte 2 – Investigación tecnológica | `docs/02_Investigacion_Power_BI.md` |
| Parte 3 – Presentación | `docs/04_Guion_Presentacion.md` |
| Parte 4 – Informe final | Este documento |

---

## 1. Contexto y alcance

TicketUP vende entradas para clubes y torneos (las "organizaciones"). Cada entrada es un QR que se valida en la puerta del recinto. El negocio necesita dos cosas distintas:

1. **Operación transaccional (OLTP):** vender sin sobrevender, saber si un QR está pago y si habilita el ingreso, y relocalizar asientos.
2. **Análisis (OLAP):** ventas, asistencia, fidelidad de los fans y cumplimiento de objetivos comerciales por club y mes.

Por eso se diseñaron dos modelos: uno operacional normalizado (esquema `oltp`) y un data warehouse dimensional (esquema `dw`). Un ETL en SQL carga el segundo a partir del primero. Todo corre sobre **PostgreSQL 16**, que es gratuito.

El trabajo continúa lo hecho en las clases 3 y 4: se reutilizan los códigos del CSV `scanned_tickets` (`sport_organization_code`, `event_code`, `grandstand`, `sector`, `type`, `dim_user`, `purchase_reference`, `mean_price`) y la constelación con `FACT_OBJETIVO_VENTA` definida en `Clase4/docs/01_paso_a_constelacion.md`.

### Supuestos de negocio

| # | Supuesto |
|---|---|
| S1 | **Vendido** = ticket no anulado de tipo `TICKET` o `SUBSCRIPTION` (`genera_ingreso = true`). Cortesías y acreditaciones (`EVENT_COURTESY`, `SUBSCRIPTION_COURTESY`, `OTHERS`) ocupan lugar, pero no se cuentan como vendidas. |
| S2 | **Asistencia** = escaneo con resultado `OK`. Los escaneos `duplicado` o `rechazado` no cuentan. Un índice único parcial garantiza un solo `OK` por ticket. |
| S3 | **Stock** = capacidad habilitada de la localidad (`evento_sector.capacidad`) menos los tickets no anulados. |
| S4 | **Pago**: una compra está pagada si la suma de pagos `aprobado` cubre `monto_total`. Una compra con monto 0 es `SIN_CARGO`. |
| S5 | Los montos se guardan en la **moneda local** del club (COP o MXN). Para comparar países se pasa a USD con la cotización del **mes de la compra** (`tipo_cambio`). |
| S6 | El **objetivo comercial** se mide contra la **fecha de compra**, no contra la fecha del evento. El área comercial fija metas de venta, no de asistencia. |
| S7 | El usuario `dim_user = 0` representa la venta anónima en boletería. Se excluye de los rankings de fans. |

---

## 2. P1.a – Modelo operacional (ER)

### 2.1 Diagrama entidad-relación

```mermaid
erDiagram
    PAIS ||--o{ ORGANIZACION : "tiene"
    PAIS ||--o{ USUARIO : "reside"
    DISCIPLINA ||--o{ ORGANIZACION : "practica"
    DISCIPLINA ||--o{ EVENTO : "clasifica"
    ORGANIZACION ||--o{ RECINTO : "administra"
    RECINTO ||--o{ TRIBUNA : "contiene"
    TRIBUNA ||--o{ SECTOR : "contiene"
    SECTOR ||--o{ ASIENTO : "contiene"
    TEMPORADA ||--o{ EVENTO : "agrupa"
    RECINTO ||--o{ EVENTO : "aloja"
    ORGANIZACION ||--o{ EVENTO : "organiza"
    ORGANIZACION |o--o{ EVENTO : "es rival en"
    EVENTO ||--|{ EVENTO_SECTOR : "habilita"
    SECTOR ||--o{ EVENTO_SECTOR : "se vende en"
    USUARIO ||--o{ COMPRA : "realiza"
    COMPRA ||--o{ PAGO : "se cobra con"
    COMPRA ||--o{ TICKET : "emite"
    COMPRA ||--o{ COMPRA_PRODUCTO : "incluye"
    TIPO_TICKET ||--o{ TICKET : "tipifica"
    EVENTO_SECTOR ||--o{ TICKET : "cupo de"
    ASIENTO |o--o{ TICKET : "asignado a"
    TICKET ||--o{ TICKET_ESCANEADO : "se valida"
    TICKET ||--o{ RELOCALIZACION : "se reubica"
    ASIENTO ||--o{ RELOCALIZACION : "destino"
    ORGANIZACION ||--o{ PRODUCTO : "vende"
    PRODUCTO ||--o{ COMPRA_PRODUCTO : "se compra"
    ORGANIZACION ||--o{ OBJETIVO_VENTA : "tiene meta"
    PAIS ||--o{ TIPO_CAMBIO : "moneda"

    EVENTO {
        varchar event_code PK
        varchar disciplina_code FK
        timestamp fecha_hora
        varchar estado
        boolean es_clasico
        varchar organizacion_code FK
        varchar rival_code FK
    }
    EVENTO_SECTOR {
        varchar event_code PK
        int sector_id PK
        numeric precio
        int capacidad
    }
    COMPRA {
        uuid purchase_reference PK
        int dim_user FK
        timestamp fecha_compra
        numeric monto_total
        varchar canal
    }
    PAGO {
        int pago_id PK
        uuid purchase_reference FK
        numeric monto
        varchar estado
    }
    TICKET {
        char ticket_id PK
        uuid purchase_reference FK
        varchar type FK
        varchar event_code FK
        int sector_id FK
        int asiento_id FK
        numeric mean_price
        varchar estado
    }
    TICKET_ESCANEADO {
        bigint escaneo_id PK
        char ticket_id FK
        timestamp fecha_hora_escaneo
        varchar resultado
    }
    RELOCALIZACION {
        int reloc_id PK
        char ticket_id FK
        int asiento_anterior FK
        int asiento_nuevo FK
    }
    OBJETIVO_VENTA {
        varchar organizacion_code PK
        smallint anio PK
        smallint mes PK
        int tickets_objetivo
        numeric monto_objetivo
    }
```

Hay 21 tablas en tercera forma normal aproximada. Respecto de la Clase 3 se agregaron `disciplina`, `producto`, `compra_producto` y `objetivo_venta`, y en `evento` las columnas `disciplina_code` y `es_clasico`. El detalle de cada columna está en el diccionario de datos (sección 4).

### 2.2 Decisiones de diseño y reglas de integridad

| Requerimiento | Cómo lo resuelve el modelo |
|---|---|
| No sobrevender | `evento_sector.capacidad` define el cupo por localidad. La vista `v_stock_evento_sector` calcula los disponibles. |
| Un asiento, un ticket | Índice único parcial `ux_asiento_evento (event_code, asiento_id) WHERE estado IN ('activo','usado')`. Un ticket anulado libera el asiento. |
| El ticket se vende en una localidad habilitada | FK compuesta `ticket(event_code, sector_id) → evento_sector`. |
| Un QR, un ingreso | Índice único parcial `ux_escaneo_ok (ticket_id) WHERE resultado = 'OK'`. |
| ¿Está pago? | `pago` es 1:N con `compra` (reintentos, pagos parciales). La vista `v_estado_pago_compra` devuelve `PAGADA` / `PENDIENTE` / `IMPAGA` / `SIN_CARGO`. |
| Relocalización auditable | `ticket.asiento_id` guarda el asiento vigente y `relocalizacion` el historial (anterior → nuevo, motivo, fecha). Un CHECK impide que el asiento anterior y el nuevo sean el mismo. |
| Tenis no tiene rival | `evento.rival_code` admite NULL. Un CHECK impide que el rival sea el mismo organizador. |
| Datos válidos | CHECK sobre dominios (`estado`, `canal`, `medio`, `resultado`, `rama`), importes ≥ 0, mes entre 1 y 12, `fecha_hasta ≥ fecha_desde`. |
| Borrado seguro | Todas las FK son `ON DELETE NO ACTION`: no se puede borrar un padre que tenga hijos. |

### 2.3 Consultas operacionales pedidas (resultados reales del set de prueba)

**O1 – Stock de localidades por evento** (`v_stock_evento`, `v_stock_evento_sector`). Para el clásico en preventa `RCA_VS_BAQ_1_2025I`:

| Tribuna | Sector | Precio (COP) | Capacidad | Vendidos | Sin cargo | Disponibles | % Ocup. |
|---|---|---:|---:|---:|---:|---:|---:|
| SUR_GRANDSTAND | SUR_GRANDSTAND | 16.000 | 400 | 49 | 0 | 351 | 12,3 |
| OCCIDENTAL_BAJA_GRANDSTAND | OCCIDENTAL_BAJA | 78.000 | 60 | 10 | 0 | 50 | 16,7 |
| BOX_RCA | PALCO_2 | 468.000 | 12 | 8 | 4 | **0** | **100,0** |

El palco está agotado: es el caso de prueba que se generó a propósito.

**O2 – Validación de QR** (`fn_validar_qr(qr, momento)`). Se valida en este orden: evento suspendido → ticket anulado → pago → QR ya usado → ventana de ingreso (de 4 h antes a 2 h después del inicio). Resultado de la simulación 1 h antes de cada evento:

| Caso | Estado de pago | ¿Está pago? | ¿Habilita? | Motivo |
|---|---|:-:|:-:|---|
| Ticket pago, evento 2025 | PAGADA | Sí | **Sí** | HABILITAR |
| Cortesía | SIN_CARGO | Sí | **Sí** | HABILITAR |
| Transferencia sin acreditar | PENDIENTE | No | No | RECHAZAR: compra pendiente |
| Pago rechazado | IMPAGA | No | No | RECHAZAR: ticket anulado |
| Evento suspendido | PAGADA | Sí | No | RECHAZAR: evento suspendido (ticket anulado) |
| QR ya utilizado | PAGADA | Sí | No | RECHAZAR: el QR ya registró un ingreso |
| QR inexistente | – | No | No | RECHAZAR: QR inexistente |

**O3 – Disponibilidad para relocalización** (`fn_asientos_libres(evento, sector)`). En `ATS_2025_PARTIDO_1` quedan 28 asientos libres en SECCION_7 y 7 en PALCOS. La consulta O3.b propone, para un ticket concreto (asiento D1), los asientos libres más cercanos: primero los del mismo sector y luego por distancia de fila y número. También calcula la diferencia de precio a cobrar o devolver. La consulta O3.c lista las 10 relocalizaciones registradas, con su motivo.

### 2.4 Preguntas nuevas del grupo (N1–N4)

| # | Pregunta | Hallazgo en el set de prueba |
|---|---|---|
| N1 | ¿Qué eventos tienen más ausentismo (no-show) y en qué tipo de entrada? | El mayor no-show lo tiene el básquet de Halcones (20 %). En abonos y cortesías el ausentismo llega al 40–57 %. Esto justifica una reventa oficial de abonos no usados. |
| N2 | ¿Cómo se comporta la cobranza por canal y medio de pago? | El crédito se rechaza en el 9,7 % de los casos (web y app). El débito casi nunca. Hay unos USD 1.586 en transferencias pendientes de acreditar. |
| N3 | ¿Cuánto aportan el merchandising y los tours por club? ¿Qué % de compras de tickets suma merch? | Entre el 10 % y el 20 % de las compras con tickets incluyen merchandising. Racing Caribe (COP 9,9 M) y Atlético Sierra (MXN 108 mil) son los que más facturan. |
| N4 | ¿Cuándo y por qué puerta ingresa la gente? | En fútbol el pico es entre 30 y 45 minutos antes del inicio por la puerta P1 (popular), con unos 13 ingresos por evento por franja de 15 minutos. Sirve para dimensionar el personal de control. |

---

## 3. P1.b – Modelo dimensional (data warehouse)

### 3.1 Hechos y granos

| Tabla de hechos | Grano | Medidas | Dimensiones |
|---|---|---|---|
| `fact_ticket` | 1 ticket vigente | cantidad, vendido, cortesía, asistió, monto_local, monto_usd | fecha (evento y compra, *role-playing*), evento, organización, ubicación, cliente, tipo_ticket, canal; degeneradas: ticket_id, purchase_reference |
| `fact_evento` | 1 evento (snapshot) | realizado, capacidad, emitidos, vendidos, cortesías, asistentes, fans_distintos (no aditiva), recaudación | fecha, evento, organización |
| `fact_venta_producto` | 1 producto dentro de una compra | cantidad, monto_local, monto_usd | fecha_compra, producto, organización, cliente, canal |
| `fact_objetivo_venta` | 1 club × 1 mes | tickets_objetivo, monto_objetivo_local/usd, pct_cumplimiento_estimado (no aditiva) | mes, organización |

`fact_evento` existe porque las preguntas "mes con más eventos" y "asistencia media por evento" necesitan contar eventos, **incluidos los que no tuvieron ventas**, y conocer la capacidad. Calcularlo desde `fact_ticket` obligaría a usar `COUNT(DISTINCT)` y no incluiría esos eventos.

### 3.2 Diagrama (constelación)

```mermaid
erDiagram
    DIM_FECHA ||--o{ FACT_TICKET : "fecha_evento_key"
    DIM_FECHA ||--o{ FACT_TICKET : "fecha_compra_key"
    DIM_EVENTO ||--o{ FACT_TICKET : "evento_key"
    DIM_ORGANIZACION ||--o{ FACT_TICKET : "org_key"
    DIM_UBICACION ||--o{ FACT_TICKET : "ubicacion_key"
    DIM_CLIENTE ||--o{ FACT_TICKET : "cliente_key"
    DIM_TIPO_TICKET ||--o{ FACT_TICKET : "tipo_key"
    DIM_CANAL ||--o{ FACT_TICKET : "canal_key"
    DIM_EVENTO ||--|| FACT_EVENTO : "evento_key"
    DIM_FECHA ||--o{ FACT_EVENTO : "fecha_evento_key"
    DIM_ORGANIZACION ||--o{ FACT_EVENTO : "org_key"
    DIM_PRODUCTO ||--o{ FACT_VENTA_PRODUCTO : "producto_key"
    DIM_FECHA ||--o{ FACT_VENTA_PRODUCTO : "fecha_compra_key"
    DIM_ORGANIZACION ||--o{ FACT_VENTA_PRODUCTO : "org_key"
    DIM_CLIENTE ||--o{ FACT_VENTA_PRODUCTO : "cliente_key"
    DIM_CANAL ||--o{ FACT_VENTA_PRODUCTO : "canal_key"
    DIM_MES ||--o{ FACT_OBJETIVO_VENTA : "mes_key"
    DIM_ORGANIZACION ||--o{ FACT_OBJETIVO_VENTA : "org_key"
    DIM_MES ||..o{ DIM_FECHA : "conformada por mes_key"

    FACT_TICKET {
        char ticket_id PK
        int fecha_evento_key FK
        int fecha_compra_key FK
        int evento_key FK
        int org_key FK
        smallint vendido
        smallint asistio
        numeric monto_local
        numeric monto_usd
    }
    FACT_OBJETIVO_VENTA {
        int org_key PK
        int mes_key PK
        int tickets_objetivo
        numeric monto_objetivo_local
        numeric monto_objetivo_usd
        numeric pct_cumplimiento_estimado
    }
    DIM_MES {
        int mes_key PK
        smallint anio
        smallint mes
        char anio_mes
    }
    DIM_FECHA {
        int fecha_key PK
        date fecha
        int mes_key
        char anio_mes
    }
```

### 3.3 Clasificación del modelo: **constelación (galaxia)**

- Hay **cuatro tablas de hechos** con granos distintos que **comparten dimensiones conformadas** (`dim_organizacion`, `dim_fecha`, `dim_cliente`, `dim_canal`). Eso es una constelación, no una estrella aislada.
- Cada hecho, visto por separado, forma una **estrella**: las dimensiones son planas y desnormalizadas (`dim_organizacion` ya tiene país, moneda y disciplina; `dim_evento` tiene organizador, rival, temporada y recinto). **No es copo de nieve**: ninguna dimensión depende de otra mediante una FK.
- `dim_mes` es una **dimensión reducida** (*shrunken*) de `dim_fecha`: tiene el mismo `mes_key` y los mismos atributos de mes, año, trimestre y semestre. Por eso un filtro de período en el tablero aplica a la vez sobre ventas y objetivos.

### 3.4 KPIs de objetivos: ¿físico u *on-the-fly*?

| Elemento | Decisión | Justificación |
|---|---|---|
| Objetivo mensual de tickets y monto | **Físico** (`fact_objetivo_venta`) | Es un **dato de entrada** que cargan los analistas y no se puede derivar de otra cosa. Tiene su propio grano (club × mes) y su propio ciclo de carga. Guardarlo en `fact_ticket` repetiría el objetivo en cada ticket y rompería la aditividad. |
| Estimación del analista (% esperado) | **Físico**, no aditivo | También es un dato de entrada, con fecha de registro. Se promedia, nunca se suma. |
| Venta real del mes | **On-the-fly** | Sale de `fact_ticket` agrupando por `fecha_compra_key → mes_key`. Guardarla duplicaría información que puede quedar desactualizada si se anulan tickets o se recarga el DW. |
| % de cumplimiento | **On-the-fly** (vista `v_cumplimiento_objetivo` y medidas DAX) | Es un **ratio**: no se puede sumar entre meses ni entre clubes, hay que recalcularlo en cada nivel de agregación (Σreal / Σobjetivo). Si se guardara el % mensual, el % anual tendría que salir de promediar porcentajes, lo cual es un error. |

La combinación real vs. objetivo es un **drill-across**: cada hecho se agrega por separado al grano común (organización × mes) y después se unen por las dimensiones conformadas.

### 3.5 Respuestas a las preguntas de negocio (2024, set de prueba)

**¿Qué eventos vendieron más tickets?** Atlético Sierra vs Águilas Metropolitanas (`ATS_2024_PARTIDO_3_II`), con 198 tickets vendidos. Le siguen ATS vs Monterrey Norte (183) y el clásico Racing Caribe vs Barranquilla Unidos (179). En recaudación lidera ATS vs Monterrey (USD 9.688) porque el precio en México es más alto.

**¿Qué club convocó más fans?** Racing Caribe, con 1.176 asistentes en 9 partidos (130,7 por partido) y 71 fans identificados distintos. Segundo, Atlético Sierra: 1.003 asistentes en 8 partidos.

**¿Qué mes tuvo más eventos y cuál fue la asistencia media?**

| Métrica | Valor |
|---|---|
| Mes con más eventos | **Agosto 2024**: 8 eventos, 677 asistentes |
| Mes con más asistentes | Octubre 2024: 7 eventos, 729 asistentes |
| Total anual | 48 eventos realizados en 10 meses, 4.320 asistentes |
| Asistencia media por evento | 90,0 |
| Asistencia media mensual | 432,0 |

**Top 10 de fans.** Por equipo, por ejemplo: Atlético Sierra → Carlos Castillo, 136 tickets; Alianza → Lucía Suárez, 77. Para toda la ticketera:

| Criterio | 1.º | 2.º | 3.º |
|---|---|---|---|
| Por tickets | Carlos Herrera (COL), 217 tickets, 11 eventos | Carlos Castillo (MEX), 151 | Natalia Restrepo (COL), 114 |
| Por monto (USD) | Carlos Castillo, USD 8.551 | Emiliano Restrepo, USD 4.865 | Carlos Herrera, USD 3.803 |

Los dos rankings no coinciden: en Colombia se compran muchos tickets baratos y en México menos tickets pero más caros. Por eso se informan ambos y el ranking de toda la ticketera se calcula en USD.

**Cumplimiento de objetivos 2024 (anual, Σreal/Σobjetivo)**

| Club | % tickets | % monto | Meses cumplidos / con objetivo |
|---|---:|---:|---:|
| Santos del Desierto | 100,8 | **105,1** | 4 / 11 |
| Open de Bogotá | 90,4 | 94,0 | 1 / 2 |
| Titanes de Barranquilla | 97,4 | 92,8 | 3 / 9 |
| Atlético Sierra | 91,3 | 90,2 | 2 / 11 |
| Racing Caribe | 91,0 | 89,2 | 3 / 11 |
| Abierto de Monterrey | 97,6 | 89,1 | 1 / 2 |
| Llaneros del Meta | 83,3 | 87,0 | 3 / 11 |
| Halcones de Jalisco | 85,7 | 83,7 | 2 / 9 |
| Alianza del Norte FC | 81,3 | **76,0** | 1 / 11 |

En USD, México superó la meta en el tercer trimestre (103,4 %) y Colombia en el cuarto (116,9 %). Comparadas con el cumplimiento real, las estimaciones de los analistas se equivocan en promedio entre 6,6 y 12,4 puntos porcentuales (consulta K4).

---

## 4. P2 – Diccionario de datos

Está en **`Clase5/diccionario_datos.html`**, como tabla HTML con las columnas *Tabla | Campo | Descripción | Tipo | Clave | Regla*. Cubre las 21 tablas del esquema `oltp` y las 13 del esquema `dw`, e incluye una sección de relaciones y otra de reglas de integridad y de negocio.

---

## 5. P3 – Implementación en PostgreSQL 16

| Script | Contenido |
|---|---|
| `sql/01_ddl_oltp.sql` | Esquema `oltp`: 21 tablas, PK, FK, UNIQUE, CHECK, índices únicos parciales e índices sobre FK |
| `sql/02_datos_prueba_oltp.sql` | INSERTs de prueba generados por `python/generar_datos_prueba.py` (semilla fija) |
| `sql/03_vistas_oltp.sql` | `v_stock_evento_sector`, `v_stock_evento`, `v_estado_pago_compra`, `fn_validar_qr()`, `fn_asientos_libres()` |
| `sql/04_consultas_oltp.sql` | O1–O3 y N1–N4 |
| `sql/05_ddl_dw.sql` | Esquema `dw`: 9 dimensiones y 4 hechos |
| `sql/06_etl_oltp_a_dw.sql` | ETL `INSERT … SELECT` re-ejecutable con reconciliación OLTP vs DW |
| `sql/07_consultas_dw.sql` | A1–A4, vista `v_cumplimiento_objetivo`, KPIs K1–K5 y operaciones OLAP |
| `sql/08_vistas_bi.sql` | Vistas planas para la herramienta de BI (`v_bi_ventas`, `v_bi_eventos`, `v_bi_fans`) |

**Volumen del set de prueba:** 9 clubes clientes (5 de fútbol, 2 de básquet, 2 torneos de tenis) y 15 rivales; 55 eventos (48 finalizados, 1 suspendido, 6 en preventa 2025); 191 usuarios; 2.413 compras; 2.398 pagos (2.280 aprobados, 97 rechazados, 21 pendientes); 5.319 tickets (4.320 usados, 927 activos, 72 anulados); 4.449 escaneos (4.320 OK, 123 duplicados, 6 rechazados); 10 relocalizaciones; 561 líneas de merchandising y tours; 77 objetivos club-mes.

El set incluye a propósito los casos borde: un palco agotado, un evento suspendido, pagos rechazados, pendientes y reintentos, QR duplicados, cortesías, abonos, compras anónimas, un torneo sin rival y meses con objetivo pero sin partidos.

**Reconciliación del ETL** (salida de `06_etl_oltp_a_dw.sql`):

| Control | OLTP | DW |
|---|---:|---:|
| Tickets vigentes | 5.247 | 5.247 |
| Monto tickets (moneda local) | 135.239.306 | 135.239.306 |
| Ingresos OK | 4.320 | 4.320 |
| Objetivos club-mes | 77 | 77 |

**Cómo ejecutarlo**

```powershell
pip install psycopg[binary] pgserver        # pgserver: PostgreSQL 16 embebido, sin instalación
cd Clase6
python python\ejecutar_todo.py                       # levanta PG embebido en Clase6\.pgdata
python python\ejecutar_todo.py "postgresql://usuario:clave@localhost:5432/ticketup"   # o contra un servidor propio
```

El script regenera los datos, ejecuta los scripts 01 a 08 en orden y guarda las salidas en `resultados/`. Cada script también se puede ejecutar a mano en pgAdmin o DBeaver, en el mismo orden.

---

## 6. P4 – Consultas SQL

Las consultas están comentadas en `sql/04_consultas_oltp.sql` (operacionales) y `sql/07_consultas_dw.sql` (analíticas y KPIs). Las salidas completas están en `resultados/04_consultas_oltp.txt` y `resultados/07_consultas_dw.txt`. Las principales decisiones técnicas fueron:

- **Ranking por grupo** con `ROW_NUMBER() OVER (PARTITION BY club ORDER BY tickets DESC, monto DESC)`. El monto sirve de desempate.
- **Drill-across** real vs. objetivo: se agrega `fact_ticket` por `org_key × mes_key` en un CTE y después se hace `LEFT JOIN` desde `fact_objetivo_venta`. Así, un mes con objetivo y sin ventas aparece con 0 %.
- **Ratios no aditivos**: siempre como `SUM(num) / SUM(den)` en el nivel de agregación pedido, nunca como promedio de porcentajes.
- **OLAP en SQL**: *slice* (`disciplina = 'Futbol'`), *dice* (país × temporada × categoría), *pivoting* (`SUM … FILTER` por trimestre) y *roll-up* (`GROUP BY anio, ROLLUP(semestre, mes)` con `GROUPING()` para indicar el nivel).

---

## 7. P5 – Integración con Power BI

La guía completa está en `docs/03_Guia_Power_BI.md`: conexión, modelo, medidas DAX, páginas del tablero y técnicas OLAP. En resumen:

- **Conexión:** conector nativo de PostgreSQL, en modo **Import**. Se importan las tablas del esquema `dw`. El volumen es chico y se refresca una vez por día después del ETL.
- **Modelo:** la misma constelación. `dim_fecha` tiene una relación activa con `fecha_evento_key` y otra inactiva con `fecha_compra_key` (se activa con `USERELATIONSHIP`). `dim_mes` filtra a `fact_objetivo_venta` y a `dim_fecha`, así un mismo segmentador de período actúa sobre ventas y objetivos.
- **Medidas:** Tickets vendidos, Recaudación USD, Asistentes, % Ocupación, % No-show, Eventos, Asistencia media, Objetivo tickets y monto, **% Cumplimiento** (Σreal/Σobjetivo con `USERELATIONSHIP` a la fecha de compra) y semáforo.
- **Páginas:** 1) Resumen ejecutivo; 2) Ventas y eventos; 3) Asistencia y acceso; 4) Fans; 5) Objetivos y cumplimiento.
- **Filtros pedidos:** período (año, semestre, mes), club, evento y tipo de evento (disciplina), sincronizados en todas las páginas.
- **OLAP:** *drill-down/up* año → semestre → mes → día en la jerarquía de fechas, *slice and dice* con segmentadores, *pivoting* en la matriz disciplina × trimestre, *drill-across* real vs. objetivo y *drill-through* del club al detalle de eventos.

Si no se dispone de Windows o de licencias, el mismo tablero se puede armar en **Metabase** (open source) sobre las vistas de `sql/08_vistas_bi.sql`. La guía incluye la equivalencia.

---

## 8. Conclusiones

1. Separar OLTP y DW permite que la operación (stock, QR, relocalización) tenga integridad fuerte en el motor (FK compuestas, índices únicos parciales, CHECK) y que el análisis trabaje sobre un modelo simple, con las reglas de negocio aplicadas una sola vez en el ETL.
2. La **constelación** es el modelo adecuado: las preguntas mezclan granos distintos (ticket, evento, producto, club-mes) que solo se pueden combinar sin errores por medio de dimensiones conformadas.
3. Los **objetivos** se guardan físicamente porque son datos de entrada, y el **cumplimiento** se calcula *on-the-fly* porque es un ratio no aditivo.
4. Sobre los datos de prueba: Racing Caribe y Atlético Sierra concentran ventas y asistencia; agosto es el mes con más eventos; Santos del Desierto es el único club que superó la meta anual de monto; y Alianza del Norte FC (76 %) necesita revisar sus metas o su estrategia comercial.

> **Limitación:** los datos son sintéticos y se generaron para probar el modelo. Los porcentajes de ocupación son bajos (20–30 %) porque solo se habilitaron tres localidades de muestra por recinto. Las conclusiones de negocio ilustran el uso del modelo y no describen la realidad de TicketUP.
