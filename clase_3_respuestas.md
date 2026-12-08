# TicketUP – Clase 3 – Caso de uso It 1: respuestas

> **Consigna (00-caso-de-uso-it-1.pdf):** TicketUP SA quiere planificar mejoras operativas para la temporada I de 2025 y necesita saber:
>
> 1. ¿Qué eventos vendieron más tickets durante 2024?
> 2. ¿Qué entidad deportiva convocó a más fans durante todo el año?
> 3. ¿Qué mes tuvo la mayor cantidad de eventos organizados? ¿Cuál es la asistencia media mensual? ¿Y la anual?
> 4. ¿Qué fan es el más fiel a su equipo? Top ten de clientes por equipo y top ten de clientes de toda la ticketera, teniendo en cuenta la cantidad de tickets comprados y el monto invertido (*).
> 5. ¿Qué tipo de decisiones podrían apalancar estos datos?
>
> (*) Los montos de las localidades varían según la ubicación elegida.
>
> **Entregables:** modelo ER modificado, diccionario de datos y código SQL con datos de prueba que muestren que el problema queda resuelto.

---

## 1. Qué se hizo

```mermaid
flowchart LR
    A["Modelo transaccional<br>DER de la Pregunta 3 extendido<br>(esquema oltp)"] -->|"ETL: INSERT ... SELECT"| B["Data warehouse<br>modelo estrella<br>(esquema dw)"]
    A -.->|"consultas complejas"| R["Respuestas P1 a P4"]
    B -->|"consultas simples"| R
```

1. Se partió del **DER de la Pregunta 3** (actividad grupal) y se le agregó lo mínimo para responder las preguntas.
2. Se cargaron **datos sintéticos** en ese modelo transaccional.
3. Con esos datos se cargó un **modelo estrella**, que es la primera estructura del data warehouse.
4. Cada pregunta se resolvió **dos veces**, una sobre cada modelo. Las dos versiones devuelven el mismo resultado. La diferencia está en qué tan complicada es cada consulta.

**Scripts** (carpeta `Clase3_Scripts/sql/`, PostgreSQL 16):

| Script | Contenido |
|---|---|
| `01_ddl_oltp.sql` | Tablas del modelo transaccional (esquema `oltp`). |
| `02_datos_sinteticos.sql` | Datos de prueba. Lo genera `Clase3_Scripts/generar_datos.py`. |
| `03_dw_estrella.sql` | Tablas del modelo estrella (esquema `dw`) y su carga desde `oltp`. |
| `04_consultas_oltp.sql` | Preguntas 1 a 4 sobre el modelo transaccional. |
| `05_consultas_dw.sql` | Las mismas preguntas sobre el data warehouse. |

Se ejecutan en ese orden en cualquier PostgreSQL 16, por ejemplo con `psql -f 01_ddl_oltp.sql`, y así con los demás.

---

## 2. DER extendido (modelo transaccional)

**Qué hace falta para responder cada pregunta y dónde está**

| Pregunta | Dato necesario | Dónde está |
|---|---|---|
| P1. Eventos con más ventas en 2024 | Fecha del evento y distinción entre tickets vendidos y cortesías | `EVENTO.fecha_hora`, `TIPO_TICKET.es_cortesia` (ya estaban) |
| P2. Club que convocó más fans | Quién entró realmente al estadio | `TICKET_ESCANEADO.resultado = 'OK'` (ya estaba) |
| P3. Mes con más eventos y asistencia media | Fecha del evento y asistentes por evento | `EVENTO.fecha_hora` + `TICKET_ESCANEADO` (ya estaban) |
| P4. Fans más fieles (tickets y monto) | Fan identificado, precio según la ubicación y **una moneda común** | `USUARIO`, `COMPRA.dim_user`, `EVENTO_SECTOR.precio`, `TICKET.mean_price` (ya estaban) + **`TIPO_CAMBIO` (nueva)** |

El DER de la Pregunta 3 ya tenía casi todo lo necesario. **Lo único que falta es `TIPO_CAMBIO`**: los clubes de Colombia venden en pesos colombianos (COP) y los de México en pesos mexicanos (MXN). Sin una cotización no se pueden sumar los montos para el top ten de toda la ticketera.

**Cambios respecto del DER de la Pregunta 3**

- **Nueva tabla `TIPO_CAMBIO`**: cotización mensual de cada moneda contra el dólar. El monto de cada ticket se convierte con la cotización del mes en que se hizo la compra.
- **Nuevo índice sobre `EVENTO.fecha_hora`**: todas las preguntas filtran por año o agrupan por mes.
- `capacidad_total` y `asientos_disponibles` de `EVENTO` siguen calculándose en una vista, como en la Pregunta 3, y no se guardan en la tabla.
```mermaid
erDiagram
    PAIS ||--o{ ORGANIZACION : tiene
    PAIS ||--o{ USUARIO : "reside en"
    PAIS ||--o{ TIPO_CAMBIO : "cotiza su moneda"
    ORGANIZACION ||--o{ RECINTO : administra
    ORGANIZACION ||--o{ EVENTO : organiza
    RECINTO ||--o{ TRIBUNA : tiene
    TRIBUNA ||--o{ SECTOR : contiene
    SECTOR ||--o{ ASIENTO : contiene
    RECINTO ||--o{ EVENTO : aloja
    EVENTO ||--o{ EVENTO_SECTOR : habilita
    SECTOR ||--o{ EVENTO_SECTOR : "se vende en"
    USUARIO ||--o{ COMPRA : realiza
    COMPRA ||--o{ PAGO : "se paga con"
    COMPRA ||--|{ TICKET : genera
    TIPO_TICKET ||--o{ TICKET : clasifica
    EVENTO_SECTOR ||--o{ TICKET : "precio y lugar"
    ASIENTO |o--o{ TICKET : asigna
    TICKET ||--o{ TICKET_ESCANEADO : registra
    TICKET ||--o{ RELOCALIZACION : historial

    PAIS {
        char country_code PK
        string country_name
        string descripcion
        char moneda "COP, MXN"
    }
    TIPO_CAMBIO {
        char moneda PK "NUEVA"
        int anio PK
        int mes PK
        decimal unidades_por_usd
    }
    ORGANIZACION {
        string sport_organization_code PK
        string nombre
        char country_code FK
    }
    RECINTO {
        int recinto_id PK
        string nombre
        string ciudad
        int capacidad_total
        string organizacion_code FK
    }
    TRIBUNA {
        int tribuna_id PK
        string grandstand
        int recinto_id FK
    }
    SECTOR {
        int sector_id PK
        string sector
        bool es_numerado
        int tribuna_id FK
    }
    ASIENTO {
        int asiento_id PK
        string fila
        int numero
        int sector_id FK
    }
    EVENTO {
        string event_code PK
        string event_type
        string nombre
        timestamp fecha_hora "indexada"
        string estado
        int recinto_id FK
        string organizacion_code FK
    }
    EVENTO_SECTOR {
        string event_code PK
        int sector_id PK
        decimal precio "varia por localidad"
        int capacidad
    }
    USUARIO {
        int dim_user PK "0 = anonimo"
        string nombre
        string apellido
        string documento
        string email
        date fecha_nacimiento
        char country_code FK
    }
    COMPRA {
        uuid purchase_reference PK
        int dim_user FK
        timestamp fecha_compra
        decimal monto_total
        string canal
    }
    PAGO {
        int pago_id PK
        uuid purchase_reference FK
        decimal monto
        string medio
        string estado
        timestamp fecha_pago
    }
    TIPO_TICKET {
        string type PK
        string descripcion
        bool es_cortesia
    }
    TICKET {
        string ticket_id PK "QR"
        uuid purchase_reference FK
        string type FK
        string event_code FK
        int sector_id FK
        int asiento_id FK
        decimal mean_price
        string estado
        timestamp updated_at
    }
    TICKET_ESCANEADO {
        int escaneo_id PK
        string ticket_id FK
        string fila
        int numero_asiento
        timestamp fecha_hora_escaneo
        string puerta
        string resultado
    }
    RELOCALIZACION {
        int reloc_id PK
        string ticket_id FK
        int asiento_anterior FK
        int asiento_nuevo FK
        timestamp fecha
        string motivo
    }
```

---

## 3. Modelo estrella (data warehouse)

El modelo transaccional sirve para **operar**: vender, cobrar y controlar el acceso. Está normalizado para no repetir datos, pero eso obliga a recorrer muchas tablas cada vez que se quiere analizar algo. El data warehouse reorganiza los mismos datos para **analizar**:

- **Tabla de hechos `FACT_TICKET`**. Grano: **1 fila = 1 ticket vigente**, o sea no anulado. Las medidas ya vienen calculadas:
    - `cantidad`: siempre 1.
    - `vendido`: 1 si no es cortesía.
    - `asistio`: 1 si tuvo un escaneo OK.
    - `monto_local` y `monto_usd`: lo pagado, en moneda local y en dólares.
- **Dimensiones**: fecha, evento, organización, ubicación, cliente y tipo de ticket. Son tablas "planas", desnormalizadas. Por ejemplo, `DIM_UBICACION` reúne recinto, tribuna y sector en una sola fila.
- **`DIM_FECHA` cumple dos roles**: fecha del evento y fecha de compra.
- **Se carga** con un `INSERT ... SELECT` desde el esquema `oltp` (script `03_dw_estrella.sql`). Las reglas de negocio se aplican **una sola vez, en la carga**:
    - los tickets anulados no se cargan;
    - una cortesía no cuenta como venta;
    - se asiste solo con un escaneo OK, sin contar los duplicados;
    - los montos se convierten con la cotización del mes de compra.

```mermaid
erDiagram
    DIM_FECHA ||--o{ FACT_TICKET : "fecha del evento"
    DIM_FECHA ||--o{ FACT_TICKET : "fecha de compra"
    DIM_EVENTO ||--o{ FACT_TICKET : ""
    DIM_ORGANIZACION ||--o{ FACT_TICKET : ""
    DIM_UBICACION ||--o{ FACT_TICKET : ""
    DIM_CLIENTE ||--o{ FACT_TICKET : ""
    DIM_TIPO_TICKET ||--o{ FACT_TICKET : ""

    FACT_TICKET {
        string ticket_id PK "dimension degenerada"
        int fecha_evento_key FK
        int fecha_compra_key FK
        int evento_key FK
        int org_key FK
        int ubicacion_key FK
        int cliente_key FK
        int tipo_key FK
        int cantidad "medida"
        int vendido "medida"
        int asistio "medida"
        decimal monto_local "medida"
        decimal monto_usd "medida"
    }
    DIM_FECHA {
        int fecha_key PK "AAAAMMDD"
        date fecha
        int anio
        int mes
        string nombre_mes
        string anio_mes
        int trimestre
        int semestre "temporada I o II"
        int dia_semana
    }
    DIM_EVENTO {
        int evento_key PK
        string codigo
        string nombre
        string recinto
        string ciudad
        timestamp fecha_hora
        string estado
    }
    DIM_ORGANIZACION {
        int org_key PK
        string codigo_org
        string nombre
        string pais
        char moneda
    }
    DIM_UBICACION {
        int ubicacion_key PK
        int sector_id
        string recinto
        string tribuna
        string sector
        bool es_numerado
    }
    DIM_CLIENTE {
        int cliente_key PK
        int dim_user
        string nombre_completo
        string pais
        bool es_anonimo
    }
    DIM_TIPO_TICKET {
        int tipo_key PK
        string tipo
        string descripcion
        bool es_cortesia
    }
```

<div class="salto"></div>
## 4. Diccionario de datos

### 4.1 Modelo transaccional (esquema `oltp`)

**PAIS**: países donde opera la ticketera.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| country_code | char(3) | PK | Código del país (`COL`, `MEX`). Viene del CSV. |
| country_name | varchar(60) | NOT NULL, UNIQUE | Nombre del país. Viene del CSV. |
| descripcion | varchar(200) | | Descripción libre. |
| moneda | char(3) | NOT NULL | Moneda ISO 4217 en la que venden los clubes del país (`COP`, `MXN`). |

**TIPO_CAMBIO** (nueva): cotización mensual de cada moneda.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| moneda | char(3) | PK | Moneda cotizada. Coincide con `PAIS.moneda`. |
| anio | smallint | PK | Año de la cotización. |
| mes | smallint | PK, 1 a 12 | Mes de la cotización. |
| unidades_por_usd | numeric(12,4) | NOT NULL, > 0 | Unidades de moneda local por 1 dólar. Monto en USD = monto local / unidades_por_usd. |

**ORGANIZACION**: entidad deportiva (club) cliente de TicketUP.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| sport_organization_code | varchar(10) | PK | Código del club (`ALZ`, `RCA`, `ATS`, `SAN`). Viene del CSV. |
| nombre | varchar(80) | NOT NULL | Nombre del club. |
| country_code | char(3) | FK → PAIS | País del club. |

**RECINTO**: estadio que administra un club.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| recinto_id | serial | PK | Identificador. |
| nombre | varchar(80) | NOT NULL | Nombre del estadio. |
| ciudad | varchar(60) | NOT NULL | Ciudad. |
| capacidad_total | int | NOT NULL, > 0 | Lugares totales del estadio. |
| organizacion_code | varchar(10) | FK → ORGANIZACION | Club que lo administra. |

**TRIBUNA**: tribuna del estadio.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| tribuna_id | serial | PK | Identificador. |
| grandstand | varchar(60) | NOT NULL, UNIQUE por recinto | Nombre de la tribuna. Viene del CSV. |
| recinto_id | int | FK → RECINTO | Estadio al que pertenece. |

**SECTOR**: sector o localidad dentro de una tribuna.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| sector_id | serial | PK | Identificador. |
| sector | varchar(60) | NOT NULL, UNIQUE por tribuna | Nombre del sector. Viene del CSV. |
| es_numerado | boolean | NOT NULL | Indica si el sector tiene asientos asignados. |
| tribuna_id | int | FK → TRIBUNA | Tribuna a la que pertenece. |

**ASIENTO**: asiento de un sector numerado.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| asiento_id | serial | PK | Identificador. |
| fila | varchar(5) | NOT NULL | Fila. |
| numero | int | NOT NULL | Número de asiento. Es único dentro del sector junto con la fila. |
| sector_id | int | FK → SECTOR | Sector del asiento. |

**EVENTO**: partido.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| event_code | varchar(40) | PK | Código del evento. Viene del CSV. |
| event_type | varchar(20) | NOT NULL | Tipo de evento (`EVENT`). Viene del CSV. |
| nombre | varchar(120) | NOT NULL | Nombre del partido. |
| fecha_hora | timestamp | NOT NULL, indexada | Fecha y hora del partido. Define el año y el mes en P1 a P4. |
| estado | varchar(12) | programado / finalizado / suspendido | Estado del evento. |
| recinto_id | int | FK → RECINTO | Estadio donde se juega. |
| organizacion_code | varchar(10) | FK → ORGANIZACION | Club organizador (local). |

**EVENTO_SECTOR**: sectores que se venden en cada evento.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| event_code | varchar(40) | PK, FK → EVENTO | Evento. |
| sector_id | int | PK, FK → SECTOR | Sector habilitado. |
| precio | numeric(12,2) | NOT NULL, >= 0 | Precio del sector para ese evento, en la moneda del club. Así se refleja que el monto depende de la ubicación. |
| capacidad | int | NOT NULL, > 0 | Lugares a la venta en ese sector. |

**USUARIO**: fan o cliente.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| dim_user | int | PK | Identificador del usuario. Viene del CSV. El valor `0` es el comprador anónimo de boletería. |
| nombre, apellido | varchar(60) | NOT NULL | Nombre de la persona. |
| documento | varchar(20) | | Documento de identidad. |
| email | varchar(120) | | Correo electrónico. |
| fecha_nacimiento | date | | Fecha de nacimiento. |
| country_code | char(3) | FK → PAIS | País de residencia. |

**COMPRA**: operación de compra. Puede incluir varios tickets.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| purchase_reference | uuid | PK | Referencia de compra. Viene del CSV. |
| dim_user | int | FK → USUARIO | Quién compró. |
| fecha_compra | timestamp | NOT NULL | Momento de la compra. Define la cotización que se aplica. |
| monto_total | numeric(12,2) | NOT NULL, >= 0 | Total de la compra en moneda local. |
| canal | varchar(10) | web / app / boleteria | Canal de venta. |

**PAGO**: intentos de pago de una compra.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| pago_id | serial | PK | Identificador. |
| purchase_reference | uuid | FK → COMPRA | Compra que se paga. |
| monto | numeric(12,2) | NOT NULL, > 0 | Monto del pago. |
| medio | varchar(15) | NOT NULL | Medio de pago. |
| estado | varchar(10) | aprobado / rechazado / pendiente | Resultado del pago. |
| fecha_pago | timestamp | NOT NULL | Momento del pago. |

**TIPO_TICKET**: tipo de entrada.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| type | varchar(30) | PK | `TICKET`, `SUBSCRIPTION`, `EVENT_COURTESY`, `SUBSCRIPTION_COURTESY`, `OTHERS`. Viene del CSV. |
| descripcion | varchar(120) | NOT NULL | Descripción. |
| es_cortesia | boolean | NOT NULL | `true`: invitación sin cargo, no cuenta como venta. |

**TICKET**: entrada emitida (código QR).

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| ticket_id | char(24) | PK | Código QR. Viene del CSV. |
| purchase_reference | uuid | FK → COMPRA | Compra que lo generó. |
| type | varchar(30) | FK → TIPO_TICKET | Tipo de entrada. |
| event_code, sector_id | | FK → EVENTO_SECTOR | Evento y sector para el que vale. |
| asiento_id | int | FK → ASIENTO, puede ser NULL | Asiento asignado. Es NULL si el sector no es numerado. |
| mean_price | numeric(12,2) | NOT NULL, >= 0 | Precio pagado. Viene del CSV. Depende del sector: 0 en cortesías y 20 % menos en abonos. |
| estado | varchar(10) | activo / anulado / usado | Los tickets anulados no cuentan para ningún indicador. |
| updated_at | timestamp | NOT NULL | Última modificación. Viene del CSV. |

**TICKET_ESCANEADO**: cada lectura del QR en la puerta.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| escaneo_id | serial | PK | Identificador. |
| ticket_id | char(24) | FK → TICKET | Ticket leído. |
| fila, numero_asiento | varchar(5), int | | Copia del asiento al momento del ingreso. |
| fecha_hora_escaneo | timestamp | NOT NULL | Momento de la lectura. |
| puerta | varchar(10) | NOT NULL | Puerta de ingreso. |
| resultado | varchar(10) | OK / rechazado / duplicado | Solo `OK` cuenta como asistencia. Un índice único admite un solo OK por ticket. |

**RELOCALIZACION**: historial de cambios de asiento.

| Campo | Tipo | Clave / restricción | Descripción |
|---|---|---|---|
| reloc_id | serial | PK | Identificador. |
| ticket_id | char(24) | FK → TICKET | Ticket relocalizado. |
| asiento_anterior, asiento_nuevo | int | FK → ASIENTO | Asiento de origen y de destino. |
| fecha | timestamp | NOT NULL | Momento del cambio. |
| motivo | varchar(200) | | Motivo del cambio. |

### 4.2 Data warehouse (esquema `dw`)

**FACT_TICKET**: un ticket vigente por fila.

| Campo | Tipo | Clave | Descripción | Origen |
|---|---|---|---|---|
| ticket_id | char(24) | PK | Código QR (dimensión degenerada). | `ticket.ticket_id` |
| fecha_evento_key | int | FK → DIM_FECHA | Día del partido. | `evento.fecha_hora` |
| fecha_compra_key | int | FK → DIM_FECHA | Día de la compra. | `compra.fecha_compra` |
| evento_key | int | FK → DIM_EVENTO | Evento. | `ticket.event_code` |
| org_key | int | FK → DIM_ORGANIZACION | Club organizador. | `evento.organizacion_code` |
| ubicacion_key | int | FK → DIM_UBICACION | Sector. | `ticket.sector_id` |
| cliente_key | int | FK → DIM_CLIENTE | Comprador. | `compra.dim_user` |
| tipo_key | int | FK → DIM_TIPO_TICKET | Tipo de entrada. | `ticket.type` |
| cantidad | smallint | medida | Siempre 1. `SUM` = tickets emitidos. | |
| vendido | smallint | medida | 1 si no es cortesía. `SUM` = tickets vendidos. | `tipo_ticket.es_cortesia` |
| asistio | smallint | medida | 1 si tuvo escaneo OK. `SUM` = asistentes. | `ticket_escaneado` |
| monto_local | numeric(12,2) | medida | Lo pagado, en la moneda del club. | `ticket.mean_price` |
| monto_usd | numeric(12,2) | medida | Lo pagado, en dólares. | `mean_price / tipo_cambio` |

**Dimensiones**

| Tabla | Campos | Descripción |
|---|---|---|
| DIM_FECHA | fecha_key (PK, AAAAMMDD), fecha, anio, mes, nombre_mes, anio_mes, trimestre, semestre, dia_semana | Calendario 2024 a 2025. Se genera en la carga. El semestre identifica la temporada I o II. |
| DIM_EVENTO | evento_key (PK), codigo, nombre, recinto, ciudad, fecha_hora, estado | Evento con su estadio ya incluido (EVENTO + RECINTO). |
| DIM_ORGANIZACION | org_key (PK), codigo_org, nombre, pais, moneda | Club con su país y su moneda (ORGANIZACION + PAIS). |
| DIM_UBICACION | ubicacion_key (PK), sector_id, recinto, tribuna, sector, es_numerado | RECINTO > TRIBUNA > SECTOR en una sola fila. |
| DIM_CLIENTE | cliente_key (PK), dim_user, nombre_completo, pais, es_anonimo | Fan. `es_anonimo = true` para las ventas de boletería sin usuario. |
| DIM_TIPO_TICKET | tipo_key (PK), tipo, descripcion, es_cortesia | Tipo de entrada. |

---

## 5. Datos sintéticos

Se generan con `Clase3_Scripts/generar_datos.py`. Usa una semilla fija, así que siempre produce el mismo `02_datos_sinteticos.sql`. Los códigos de club, tribuna, sector y evento se tomaron del CSV `scanned_tickets`. Los estadios se redujeron a 3 sectores y 56 lugares para que los resultados se puedan revisar a mano.

| Tabla | Filas | Detalle |
|---|---|---|
| pais / tipo_cambio | 2 / 28 | COL (COP) y MEX (MXN). Cotización de cada mes de 2024 y del inicio de 2025. |
| organizacion / recinto | 4 / 4 | Alianza FC y Real Cartagena (COL), Atlas FC y Santos Laguna (MEX). |
| tribuna / sector / asiento | 12 / 12 / 104 | Por estadio: un sector popular sin numerar, una platea numerada y un palco. |
| evento / evento_sector | 14 / 42 | 13 partidos en 2024 (4 en agosto) y 1 en febrero de 2025, que queda fuera de las respuestas. |
| usuario | 61 | 15 fans por club + el usuario `0` (anónimo de boletería). |
| compra / pago | 321 / 274 | Las cortesías no generan pago. 4 compras tienen el pago rechazado. |
| ticket | 476 | 393 TICKET, 36 SUBSCRIPTION y 47 EVENT_COURTESY. 4 anulados. |
| ticket_escaneado | 376 | 359 ingresos OK y 17 lecturas duplicadas, que no cuentan. |
| relocalizacion | 1 | Ejemplo de cambio de asiento. |

**Casos que los datos ponen a prueba a propósito**

- **El precio varía según la localidad.** Por ejemplo, en Alianza: popular COP 20.000, platea COP 35.000 y palco COP 250.000. Hay fans que compran pocos tickets de palco y fans que compran muchos de popular.
- **Hay cortesías**, que no son ventas, y **lecturas duplicadas**, que no son asistencia.
- **Hay tickets anulados**, que no cuentan en ningún indicador.
- **Hay un evento de 2025**, que no debe aparecer en las respuestas sobre 2024.
- **Hay fans que viajan a ver a otro club**, así que pueden aparecer en el ranking de más de un equipo.

---
## 6. Respuestas

### P1. ¿Qué eventos vendieron más tickets durante 2024?

Se cuentan los tickets vendidos: los vigentes que no son cortesía. Se toma la fecha del evento, no la de la compra.

**Modelo transaccional**: 4 tablas. Las reglas de "no anulado" y "no cortesía" se escriben en la consulta.

```sql
SELECT e.event_code, e.nombre, o.nombre AS organizacion,
       COUNT(*) FILTER (WHERE NOT tt.es_cortesia) AS tickets_vendidos,
       COUNT(*)                                   AS tickets_emitidos
FROM ticket t
JOIN tipo_ticket  tt ON tt.type = t.type
JOIN evento       e  ON e.event_code = t.event_code
JOIN organizacion o  ON o.sport_organization_code = e.organizacion_code
WHERE t.estado <> 'anulado'
  AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
GROUP BY e.event_code, e.nombre, o.nombre
ORDER BY tickets_vendidos DESC
LIMIT 5;
```

**Data warehouse**: se suma la medida `vendido` y se filtra por `anio`.

```sql
SELECT e.codigo, e.nombre, o.nombre AS organizacion,
       SUM(f.vendido) AS tickets_vendidos, SUM(f.cantidad) AS tickets_emitidos
FROM fact_ticket f
JOIN dim_evento e       ON e.evento_key = f.evento_key
JOIN dim_organizacion o ON o.org_key    = f.org_key
JOIN dim_fecha d        ON d.fecha_key  = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY e.codigo, e.nombre, o.nombre
ORDER BY tickets_vendidos DESC
LIMIT 5;
```

**Resultado** (igual en los dos modelos)

| Evento | Nombre | Organización | Vendidos | Emitidos |
|---|---|---|---|---|
| ATS_2024_PARTIDO_6 | Atlas vs America | Atlas FC | **42** | 45 |
| ATS_2024_PARTIDO_7 | Atlas vs Monterrey | Atlas FC | 37 | 41 |
| SAN_2024_PARTIDO_7 | Santos vs Tigres | Santos Laguna | 36 | 40 |
| ATS_2024_PARTIDO_3 | Atlas vs Chivas | Atlas FC | 36 | 39 |
| RCA_VS_LEO_6_2024II | Real Cartagena vs Leones | Real Cartagena | 34 | 38 |

**Respuesta:** el evento más vendido fue **Atlas vs America**, con 42 tickets. Tres de los cinco primeros son de Atlas FC.

### P2. ¿Qué entidad deportiva convocó a más fans durante todo el año?

"Convocar" se mide por **asistencia real**, es decir, tickets con escaneo OK. Además se informa cuántos fans identificados distintos asistieron.

**Modelo transaccional**: hay que partir de los escaneos y llegar al club recorriendo 5 tablas. También hay que filtrar `OK` y usar `DISTINCT` para no contar dos veces las lecturas duplicadas.

```sql
SELECT o.nombre AS organizacion,
       COUNT(DISTINCT te.ticket_id)                              AS asistentes,
       COUNT(DISTINCT c.dim_user) FILTER (WHERE c.dim_user <> 0) AS fans_identificados
FROM ticket_escaneado te
JOIN ticket       t ON t.ticket_id = te.ticket_id
JOIN compra       c ON c.purchase_reference = t.purchase_reference
JOIN evento       e ON e.event_code = t.event_code
JOIN organizacion o ON o.sport_organization_code = e.organizacion_code
WHERE te.resultado = 'OK'
  AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
GROUP BY o.nombre
ORDER BY asistentes DESC;
```

**Data warehouse**: la asistencia ya está en la medida `asistio`.

```sql
SELECT o.nombre AS organizacion,
       SUM(f.asistio) AS asistentes,
       COUNT(DISTINCT f.cliente_key) FILTER (WHERE f.asistio = 1 AND NOT c.es_anonimo) AS fans_identificados
FROM fact_ticket f
JOIN dim_organizacion o ON o.org_key     = f.org_key
JOIN dim_cliente c      ON c.cliente_key = f.cliente_key
JOIN dim_fecha d        ON d.fecha_key   = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY o.nombre
ORDER BY asistentes DESC;
```

**Resultado**

| Organización | Asistentes | Fans identificados |
|---|---|---|
| **Real Cartagena** | **104** | **19** |
| Atlas FC | 100 | 15 |
| Alianza FC | 87 | 18 |
| Santos Laguna | 68 | 14 |

**Respuesta:** **Real Cartagena** convocó más fans en 2024: 104 asistentes y 19 fans identificados distintos. Atlas vendió el partido más grande (P1), pero Real Cartagena organizó más partidos y por eso suma más gente en el año.

### P3. ¿Qué mes tuvo más eventos? ¿Cuál es la asistencia media mensual y la anual?

Definiciones:

- **Asistencia media mensual**: asistentes por evento dentro de cada mes.
- **Asistencia media anual**: se informa de dos formas:
    - asistentes del año / eventos del año;
    - asistentes del año / meses con eventos.

**Modelo transaccional**: no existe un "mes" como dato. Hay que derivarlo de la fecha con `to_char`. La asistencia de cada evento se obtiene con una subconsulta correlacionada, que recorre los escaneos una vez por evento.

```sql
WITH asistencia AS (
    SELECT e.event_code, e.fecha_hora,
           (SELECT COUNT(*) FROM ticket_escaneado te
            JOIN ticket t ON t.ticket_id = te.ticket_id
            WHERE t.event_code = e.event_code AND te.resultado = 'OK') AS asistentes
    FROM evento e
    WHERE e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
)
SELECT to_char(fecha_hora, 'YYYY-MM') AS mes,
       COUNT(*)                       AS eventos,
       SUM(asistentes)                AS asistentes,
       ROUND(AVG(asistentes), 1)      AS asistencia_media_por_evento
FROM asistencia
GROUP BY to_char(fecha_hora, 'YYYY-MM')
ORDER BY eventos DESC, mes;
```

**Data warehouse**: el mes es un atributo de `DIM_FECHA`. Alcanza con una tabla de hechos y una dimensión.

```sql
SELECT d.anio_mes                    AS mes,
       COUNT(DISTINCT f.evento_key)  AS eventos,
       SUM(f.asistio)                AS asistentes,
       ROUND(SUM(f.asistio) * 1.0 / COUNT(DISTINCT f.evento_key), 1) AS asistencia_media_por_evento
FROM fact_ticket f
JOIN dim_fecha d ON d.fecha_key = f.fecha_evento_key
WHERE d.anio = 2024
GROUP BY d.anio_mes
ORDER BY eventos DESC, mes;

-- Anual
SELECT COUNT(DISTINCT f.evento_key)                                  AS eventos,
       SUM(f.asistio)                                                AS asistentes_anio,
       ROUND(SUM(f.asistio) * 1.0 / COUNT(DISTINCT f.evento_key), 1) AS asistencia_media_por_evento,
       ROUND(SUM(f.asistio) * 1.0 / COUNT(DISTINCT d.mes), 1)        AS asistencia_media_mensual
FROM fact_ticket f
JOIN dim_fecha d ON d.fecha_key = f.fecha_evento_key
WHERE d.anio = 2024;
```

**Resultado mensual (2024)**

| Mes | Eventos | Asistentes | Asistencia media por evento |
|---|---|---|---|
| **2024-08** | **4** | **115** | 28,8 |
| 2024-07 | 2 | 51 | 25,5 |
| 2024-09 | 2 | 64 | 32,0 |
| 2024-03 | 1 | 19 | 19,0 |
| 2024-04 | 1 | 18 | 18,0 |
| 2024-05 | 1 | 24 | 24,0 |
| 2024-06 | 1 | 31 | 31,0 |
| 2024-10 | 1 | 37 | 37,0 |

**Resultado anual (2024)**

| Eventos | Asistentes del año | Media por evento | Media por mes (8 meses con eventos) |
|---|---|---|---|
| 13 | 359 | 27,6 | 44,9 |

**Respuesta:** **agosto de 2024** fue el mes con más eventos (4) y más asistentes (115). La asistencia media anual fue de **27,6 personas por evento** y **44,9 por mes**. El mes con mayor asistencia por evento fue octubre (37), pero tuvo un solo partido.
### P4. ¿Qué fan es el más fiel? Top ten por equipo y top ten de la ticketera

**Criterio:** primero la **cantidad de tickets** comprados en 2024 y, como desempate, el **monto invertido**. Se excluyen los anulados y el comprador anónimo. Como el precio depende de la localidad, el monto no es proporcional a los tickets: un fan con 3 palcos puede invertir más que otro con 6 populares.

- **Por equipo**: el monto va en **moneda local**, porque cada club vende en una sola moneda.
- **Ticketera**: se mezclan COP y MXN, así que el monto se lleva a **USD** con `TIPO_CAMBIO`.

**Modelo transaccional, por equipo**: 5 tablas, una CTE y una función de ventana.

```sql
WITH por_fan AS (
    SELECT o.nombre AS equipo, u.dim_user, u.nombre || ' ' || u.apellido AS fan,
           COUNT(*) AS tickets, SUM(t.mean_price) AS monto_local
    FROM ticket t
    JOIN compra       c ON c.purchase_reference = t.purchase_reference
    JOIN usuario      u ON u.dim_user = c.dim_user
    JOIN evento       e ON e.event_code = t.event_code
    JOIN organizacion o ON o.sport_organization_code = e.organizacion_code
    WHERE t.estado <> 'anulado' AND u.dim_user <> 0
      AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
    GROUP BY o.nombre, u.dim_user, u.nombre, u.apellido
),
ranking AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY equipo
                                 ORDER BY tickets DESC, monto_local DESC) AS puesto
    FROM por_fan
)
SELECT equipo, puesto, fan, tickets, monto_local
FROM ranking WHERE puesto <= 10
ORDER BY equipo, puesto;
```

**Modelo transaccional, ticketera**: 7 tablas. El join con `TIPO_CAMBIO` usa el año y el mes extraídos de la fecha de compra.

```sql
SELECT u.nombre || ' ' || u.apellido                     AS fan,
       COUNT(*)                                          AS tickets,
       SUM(ROUND(t.mean_price / tc.unidades_por_usd, 2)) AS monto_usd
FROM ticket t
JOIN compra       c  ON c.purchase_reference = t.purchase_reference
JOIN usuario      u  ON u.dim_user = c.dim_user
JOIN evento       e  ON e.event_code = t.event_code
JOIN organizacion o  ON o.sport_organization_code = e.organizacion_code
JOIN pais         p  ON p.country_code = o.country_code
JOIN tipo_cambio  tc ON tc.moneda = p.moneda
                    AND tc.anio   = EXTRACT(YEAR  FROM c.fecha_compra)
                    AND tc.mes    = EXTRACT(MONTH FROM c.fecha_compra)
WHERE t.estado <> 'anulado' AND u.dim_user <> 0
  AND e.fecha_hora >= DATE '2024-01-01' AND e.fecha_hora < DATE '2025-01-01'
GROUP BY u.dim_user, u.nombre, u.apellido
ORDER BY tickets DESC, monto_usd DESC
LIMIT 10;
```

**Data warehouse, por equipo**

```sql
SELECT * FROM (
    SELECT o.nombre AS equipo,
           ROW_NUMBER() OVER (PARTITION BY o.nombre
                              ORDER BY SUM(f.cantidad) DESC, SUM(f.monto_local) DESC) AS puesto,
           c.nombre_completo AS fan, SUM(f.cantidad) AS tickets, SUM(f.monto_local) AS monto_local
    FROM fact_ticket f
    JOIN dim_organizacion o ON o.org_key     = f.org_key
    JOIN dim_cliente c      ON c.cliente_key = f.cliente_key
    JOIN dim_fecha d        ON d.fecha_key   = f.fecha_evento_key
    WHERE d.anio = 2024 AND NOT c.es_anonimo
    GROUP BY o.nombre, c.cliente_key, c.nombre_completo
) r
WHERE puesto <= 10
ORDER BY equipo, puesto;
```

**Data warehouse, ticketera**: el monto en USD ya está calculado. Alcanza con 2 dimensiones.

```sql
SELECT c.nombre_completo AS fan, SUM(f.cantidad) AS tickets, SUM(f.monto_usd) AS monto_usd
FROM fact_ticket f
JOIN dim_cliente c ON c.cliente_key = f.cliente_key
JOIN dim_fecha d   ON d.fecha_key   = f.fecha_evento_key
WHERE d.anio = 2024 AND NOT c.es_anonimo
GROUP BY c.cliente_key, c.nombre_completo
ORDER BY tickets DESC, monto_usd DESC
LIMIT 10;
```

**Resultado: top ten por equipo** (tk = tickets; monto en moneda local)

| # | Alianza FC (COP) | Atlas FC (MXN) | Real Cartagena (COP) | Santos Laguna (MXN) |
|---|---|---|---|---|
| 1 | **Laura Torres**: 6 tk, 165.000 | **Diego Cruz**: 6 tk, 1.620 | **Andres Lopez**: 9 tk, 217.600 | **Miguel Castillo**: 4 tk, 2.080 |
| 2 | Andres Gomez: 6 tk, 96.000 | Sofia Castillo: 6 tk, 1.350 | Mateo Martinez: 5 tk, 134.000 | Alejandro Hernandez: 4 tk, 1.430 |
| 3 | Mateo Suarez: 5 tk, 115.000 | Ximena Ruiz: 6 tk, 1.350 | Carlos Vargas: 5 tk, 90.000 | Sofia Gonzalez: 4 tk, 780 |
| 4 | Valentina Lopez: 4 tk, 125.000 | Ricardo Gonzalez: 5 tk, 900 | Sebastian Herrera: 5 tk, 90.000 | Ricardo Flores: 3 tk, 1.560 |
| 5 | Sebastian Castro: 4 tk, 110.000 | Jose Jimenez: 4 tk, 1.260 | Camila Garcia: 4 tk, 960.000 | Luis Ruiz: 3 tk, 988 |
| 6 | Carlos Diaz: 4 tk, 110.000 | Luis Morales: 4 tk, 1.224 | Natalia Rodriguez: 4 tk, 72.000 | Fernanda Mendoza: 2 tk, 4.000 |
| 7 | Daniela Perez: 3 tk, 750.000 | Alejandro Ortiz: 4 tk, 990 | Daniela Ramirez: 3 tk, 900.000 | Diego Jimenez: 2 tk, 1.040 |
| 8 | Camila Rodriguez: 3 tk, 600.000 | Emiliano Navarro: 4 tk, 990 | Santiago Torres: 3 tk, 120.000 | Lucia Reyes: 2 tk, 390 |
| 9 | Santiago Garcia: 3 tk, 105.000 | Santiago Garcia: 4 tk, 720 | Laura Castro: 3 tk, 98.000 | Paula Rojas: 2 tk, 390 |
| 10 | Diego Moreno: 3 tk, 60.000 | Ana Sanchez: 3 tk, 540 | Paula Suarez: 3 tk, 98.000 | Diego Gomez: 2 tk, 390 |

**Resultado: top ten de la ticketera (monto en USD)**

| # | Fan | Tickets | Monto USD |
|---|---|---|---|
| 1 | **Andres Lopez** | **9** | 53,21 |
| 2 | Sofia Castillo | 8 | 79,42 |
| 3 | Alejandro Ortiz | 8 | 71,32 |
| 4 | Santiago Garcia | 7 | 63,08 |
| 5 | Diego Cruz | 6 | 82,64 |
| 6 | Ximena Ruiz | 6 | 68,86 |
| 7 | Sofia Gonzalez | 6 | 50,96 |
| 8 | Laura Torres | 6 | 42,07 |
| 9 | Diego Gomez | 6 | 39,16 |
| 10 | Natalia Rodriguez | 6 | 27,86 |

**Respuesta:** el fan más fiel de la ticketera es **Andres Lopez** (Real Cartagena), con 9 tickets. En cada club lidera quien más tickets compró. En Alianza, Laura Torres y Andres Gomez empatan en 6 tickets y el desempate lo define el monto.

El ranking por monto muestra otro perfil. Daniela Perez (Alianza) y Camila Garcia (Real Cartagena) compran pocos tickets, pero de palco, y son las que más invierten. Por eso conviene mirar las dos medidas. Algunos fans, como Santiago Garcia, aparecen en el ranking de más de un club porque también compraron entradas como visitantes.

### P5. ¿Qué tipo de decisiones pueden apalancar estos datos?

| Pregunta | Tipo de decisión | Plazo | Ejemplo para la temporada I de 2025 |
|---|---|---|---|
| P1. Eventos más vendidos | Táctica | Mediano | Asignar más personal, puertas y stock a los partidos "clásicos" y ajustar precios por demanda. |
| P2. Club que convoca más | Estratégica | Mediano a largo | Priorizar alianzas y renovación de contratos con los clubes de mayor convocatoria. Ofrecer más servicios a los de menor convocatoria. |
| P3. Mes pico y asistencia media | Operativa / táctica | Corto a mediano | Dimensionar soporte, servidores y personal de acceso para el mes pico. Planificar campañas en los meses flojos. |
| P4. Fans más fieles | Táctica / estratégica | Mediano | Programas de fidelización, preventas y beneficios para el top ten. Ofrecer upgrades a palco a fans con mucho volumen y poco monto. |

**Conclusión:** son decisiones **tácticas y estratégicas, de mediano plazo**. Se toman antes de la temporada mirando datos históricos de todo un año, que es justo para lo que sirve el data warehouse.

<div class="salto"></div>

## 7. Consultas sobre el modelo transaccional vs. el data warehouse

| | Modelo transaccional (`oltp`) | Data warehouse (`dw`) |
|---|---|---|
| **Para qué sirve** | Operar: vender, cobrar y validar el QR en la puerta. | Analizar: tendencias, rankings y comparaciones. |
| **Estructura** | 16 tablas normalizadas. El dato está en un solo lugar. | 1 tabla de hechos + 6 dimensiones. Se acepta repetir datos. |
| **Tablas por consulta** | 3 a 7 | 2 a 4, siempre hechos + dimensiones |
| **Reglas de negocio** | Se repiten en cada consulta: "no anulado", "no cortesía", "escaneo OK sin duplicados", conversión de moneda. | Se aplican una sola vez, en la carga. La consulta solo hace `SUM` de una medida. |
| **Tiempo** | Hay que derivar año y mes de un `timestamp`: rangos de fechas, `to_char`, `EXTRACT`. | Atributos listos en `DIM_FECHA`: `anio`, `anio_mes`, `semestre`. |
| **Asistencia** | Subconsulta o join a los escaneos con `DISTINCT`. | `SUM(asistio)` |
| **Moneda** | Join a `PAIS` y a `TIPO_CAMBIO` con año y mes de la compra. | `SUM(monto_usd)` |
| **Riesgo de error** | Alto: si una consulta olvida un filtro, los números no coinciden entre reportes. | Bajo: todos los reportes usan las mismas medidas. |
| **Quién la escribe** | Un desarrollador que conoce el modelo. | Un analista o una herramienta de BI (Superset, Metabase, Power BI) arrastrando campos. |

**Cantidad de tablas por pregunta**

| Pregunta | Tablas en `oltp` | Tablas en `dw` | Qué simplifica el DW |
|---|---|---|---|
| P1 | 4 | 4 | `SUM(vendido)` reemplaza el filtro de cortesías y anulados. `anio = 2024` reemplaza el rango de fechas. |
| P2 | 5 | 4 | `SUM(asistio)` reemplaza el recorrido escaneo → ticket → compra → evento → organización. |
| P3 | 3 (con subconsulta correlacionada) | 2 | `anio_mes` de `DIM_FECHA` reemplaza `to_char` y la subconsulta. |
| P4 por equipo | 5 | 4 | Medidas listas. Solo queda la función de ventana. |
| P4 ticketera | 7 | 3 | `SUM(monto_usd)` reemplaza los joins a `PAIS` y `TIPO_CAMBIO`. |

**En resumen:** el modelo transaccional es complejo porque protege la integridad de cada operación. El modelo estrella mueve esa complejidad a la carga (ETL), que se hace una vez. A partir de ahí, cualquier pregunta de negocio sigue el mismo patrón: `SUM(medida)` de la tabla de hechos, agrupado por atributos de las dimensiones. Las dos versiones de cada consulta se ejecutaron sobre los mismos datos y devolvieron **los mismos resultados**.