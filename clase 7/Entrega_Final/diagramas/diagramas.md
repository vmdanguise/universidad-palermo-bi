# Diagramas del modelo de datos — TicketUP SA

Generado automáticamente por `generar_diagramas.py` el 07/12/2026 a partir del catálogo de PostgreSQL
(base `ticketup_tp`, solo lectura). Las versiones editables, con disposición por áreas, colores y notas, son los
archivos `.drawio` (abrirlos con [diagrams.net](https://app.diagrams.net) o con la extensión Draw.io de VS Code).

| Modelo | Esquema | draw.io | Imagen | Tablas | Relaciones |
|---|---|---|---|---|---|
| Entidad-relación operacional | `ticketup` | `01_Modelo_ER_ticketup.drawio` | `01_ER.png` | 20 | 25 FK |
| Constelación de hechos mensuales + capa de consumo 2024 | `ticketup_bi` | `02_Modelo_Dimensional_Constelacion_ticketup_bi.drawio` | `02_Constelacion.png` (solo constelación) | 4 + 8 vistas + 8 tablas fuente de `ticketup` | 4 FK + 27 dependencias de vistas |
| Estrella de detalle + vistas planas | `ticketup_dw` | `03_Modelo_Estrella_ticketup_dw.drawio` | `03_Estrella.png` | 7 + 2 vistas | 9 FK + 11 dependencias de vistas |
| Linaje de las vistas (fuentes → vistas) | `ticketup_bi`, `ticketup_dw` | (en los dos anteriores) | `04_Vistas_consumo.png` | 10 vistas | 38 dependencias |

Las dependencias de las vistas se leen del catálogo (`pg_rewrite` + `pg_depend`), no se escriben a mano.

**Cómo leer la notación Mermaid:** `||` exactamente uno, `|o` cero o uno, `o{` cero o muchos, `o|` cero o uno
del lado hijo (relación 1:1). La línea continua (`--`) es una clave foránea; la punteada (`..`) indica que una vista
lee la tabla. La etiqueta de cada relación es la columna FK. El lado "uno" queda opcional (`|o`) cuando la columna FK
admite NULL.

## 1. Modelo entidad-relación operacional (`ticketup`)

20 tablas y 25 claves foráneas. Para que el diagrama sea legible, en esta versión
Mermaid cada tabla muestra su PK, sus FK y hasta 3 atributos descriptivos; las columnas de linaje
(`origen_dato`, `origen_fecha`, etc.) se omiten. El modelo completo, agrupado por área (catálogo y eventos; venues,
sectores y ubicaciones; compras, tickets y pagos; QR y accesos; usuarios y equipos/fidelidad; staging), está en
`01_Modelo_ER_ticketup.drawio`.

```mermaid
erDiagram
    aforo_sector {
        bigint ubicacion_evento_id PK, FK
        integer capacidad_total
        integer cupos_bloqueados
        integer cupos_reservados
    }
    asignacion_localidad {
        bigint asignacion_id PK
        text ticket_id FK
        bigint localidad_id FK
        text estado
        timestamptz vigente_desde
        timestamptz vigente_hasta
    }
    compra {
        bigint compra_id PK
        text dim_user FK
        timestamptz fecha_compra
        text estado_compra
        char moneda
    }
    credencial_qr {
        bigint qr_id PK
        text ticket_id FK
        text codigo_qr UK
        boolean activo
        timestamptz emitido_en
    }
    detalle_compra {
        text ticket_id PK, FK
        bigint compra_id FK
        numeric precio_lista
        numeric descuento
        numeric importe_pagado
    }
    equipo {
        text equipo_id PK
        text nombre_equipo
    }
    equipo_evento {
        text event_code PK, FK
        text equipo_id PK, FK
        text rol
    }
    evento {
        text event_code PK
        text sport_organization_code FK
        text country_code FK
        text event_type
        date fecha_evento
    }
    historial_relocalizacion {
        bigint relocalizacion_id PK
        text ticket_id FK
        bigint localidad_origen_id FK
        bigint localidad_destino_id FK
        timestamptz fecha_cambio
        text motivo
    }
    localidad {
        bigint localidad_id PK
        bigint ubicacion_evento_id FK
        text fila
        text numero
        text estado_fisico
    }
    organizacion_deportiva {
        text sport_organization_code PK
    }
    pago_ticket {
        text ticket_id PK, FK
        text estado_pago
        numeric importe
        char moneda
    }
    pais {
        text country_code PK
        text country_name
    }
    registro_acceso {
        bigint acceso_id PK
        bigint qr_id FK
        text ticket_id FK
        text event_code FK
        timestamptz fecha_intento
        text resultado
        text motivo
        text asistente_dim_user FK
    }
    stg_scanned_tickets {
        text ticket_id
        text purchase_reference
        text type
    }
    ticket {
        text ticket_id PK
        bigint ubicacion_evento_id FK
        text dim_user FK
        text type FK
        text purchase_reference
        numeric mean_price
        timestamp updated_at
    }
    tipo_ticket {
        text type PK
    }
    ubicacion_evento {
        bigint ubicacion_evento_id PK
        text event_code FK
        text grandstand
        text sector
    }
    usuario {
        text dim_user PK
    }
    usuario_equipo {
        text dim_user PK, FK
        text equipo_id PK, FK
        date fecha_declaracion
    }
    ubicacion_evento ||--o| aforo_sector : "ubicacion_evento_id"
    localidad ||--o{ asignacion_localidad : "localidad_id"
    ticket ||--o{ asignacion_localidad : "ticket_id"
    usuario ||--o{ compra : "dim_user"
    ticket ||--o{ credencial_qr : "ticket_id"
    compra ||--o{ detalle_compra : "compra_id"
    ticket ||--o| detalle_compra : "ticket_id"
    equipo ||--o{ equipo_evento : "equipo_id"
    evento ||--o{ equipo_evento : "event_code"
    pais ||--o{ evento : "country_code"
    organizacion_deportiva ||--o{ evento : "sport_organization_code"
    localidad ||--o{ historial_relocalizacion : "localidad_destino_id"
    localidad ||--o{ historial_relocalizacion : "localidad_origen_id"
    ticket ||--o{ historial_relocalizacion : "ticket_id"
    ubicacion_evento ||--o{ localidad : "ubicacion_evento_id"
    ticket ||--o| pago_ticket : "ticket_id"
    credencial_qr ||--o{ registro_acceso : "qr_id, ticket_id"
    usuario |o--o{ registro_acceso : "asistente_dim_user"
    evento ||--o{ registro_acceso : "event_code"
    usuario |o--o{ ticket : "dim_user"
    tipo_ticket ||--o{ ticket : "type"
    ubicacion_evento ||--o{ ticket : "ubicacion_evento_id"
    evento ||--o{ ubicacion_evento : "event_code"
    usuario ||--o{ usuario_equipo : "dim_user"
    equipo ||--o{ usuario_equipo : "equipo_id"
```

Columnas omitidas en esta vista simplificada: `aforo_sector` (3 de 7), `asignacion_localidad` (1 de 7), `compra` (2 de 7), `credencial_qr` (2 de 7), `detalle_compra` (1 de 6), `equipo` (1 de 3), `evento` (1 de 6), `historial_relocalizacion` (1 de 7), `localidad` (1 de 6), `pago_ticket` (2 de 6), `registro_acceso` (1 de 9), `stg_scanned_tickets` (10 de 13), `usuario_equipo` (1 de 4).
`stg_scanned_tickets` no tiene FK: es la tabla plana del CSV que puebla catálogo, usuarios y tickets
(script 02).

## 2. Constelación de hechos mensuales (`ticketup_bi`)

`fact_objetivo_mensual` y `fact_venta_mensual` comparten las dimensiones conformadas `dim_periodo` y
`dim_entidad_deportiva`, con el mismo grano (un mes por entidad, `UNIQUE (periodo_id, entidad_id)`).
`vw_cumplimiento_objetivos_mensuales` se calcula al vuelo (no se materializa): parte de los objetivos y hace `LEFT JOIN` con las ventas
para obtener cumplimiento real, brechas y diferencia contra la estimación del analista (4 dependencias).

```mermaid
erDiagram
    dim_periodo {
        integer periodo_id PK
        date fecha_inicio UK
        smallint anio
        smallint numero_mes
        text nombre_mes
    }
    dim_entidad_deportiva {
        bigint entidad_id PK
        text codigo_fuente UK
        text nombre_entidad
        text origen_dato
    }
    fact_objetivo_mensual {
        bigint objetivo_id PK
        integer periodo_id FK
        bigint entidad_id FK
        integer objetivo_tickets "medida"
        numeric objetivo_monto_ars "medida"
        numeric porcentaje_cumplimiento_estimado "medida"
        text estimado_por
        timestamptz fecha_estimacion
        text observacion
        text origen_dato
    }
    fact_venta_mensual {
        bigint venta_mensual_id PK
        integer periodo_id FK
        bigint entidad_id FK
        integer tickets_vendidos "medida"
        numeric monto_vendido_ars "medida"
        char moneda
        text regla_atribucion
        text origen_dato
        text referencia_carga
        timestamptz fecha_carga
        text observacion
    }
    vw_cumplimiento_objetivos_mensuales {
        integer periodo_id "vista on-the-fly"
        smallint anio
        smallint numero_mes
        text nombre_mes
        text entidad_deportiva
        integer objetivo_tickets
        numeric objetivo_monto_ars
        numeric cumplimiento_estimado_analista_pct
        integer tickets_vendidos
        numeric monto_vendido_ars
        numeric cumplimiento_real_tickets_pct
        numeric cumplimiento_real_monto_pct
        integer brecha_tickets
        numeric brecha_monto_ars
        numeric diferencia_vs_estimacion_pp
        text estado_datos_ventas
        text origen_objetivo
        text origen_venta
    }
    dim_entidad_deportiva ||--o{ fact_objetivo_mensual : "entidad_id"
    dim_periodo ||--o{ fact_objetivo_mensual : "periodo_id"
    dim_entidad_deportiva ||--o{ fact_venta_mensual : "entidad_id"
    dim_periodo ||--o{ fact_venta_mensual : "periodo_id"
    dim_entidad_deportiva ||..o{ vw_cumplimiento_objetivos_mensuales : "JOIN"
    dim_periodo ||..o{ vw_cumplimiento_objetivos_mensuales : "JOIN"
    fact_objetivo_mensual ||..|| vw_cumplimiento_objetivos_mensuales : "FROM (base)"
    fact_venta_mensual |o..o| vw_cumplimiento_objetivos_mensuales : "LEFT JOIN"
```

**Capa de consumo 2024.** El esquema tiene además 7 vistas de presentación del tablero 2024
(`vw_actividad_mensual_2024`, `vw_asistencia_2024`, `vw_detalle_ventas_2024`, `vw_fidelizacion_detalle_2024`, `vw_fidelizacion_top10_equipo_2024`, `vw_fidelizacion_top10_global_2024`, `vw_ventas_eventos_2024`). No usan la constelación: leen 8 tablas del esquema operacional `ticketup`
(23 dependencias), y 3 de ellas leen otra vista (`vw_actividad_mensual_2024` → `vw_asistencia_2024`, `vw_fidelizacion_top10_equipo_2024` → `vw_fidelizacion_detalle_2024`, `vw_fidelizacion_top10_global_2024` → `vw_fidelizacion_detalle_2024`).
En `02_Modelo_Dimensional_Constelacion_ticketup_bi.drawio` aparecen en una zona separada, con todas sus columnas, y las tablas fuente como cajas grises
compactas para no repetir el ER. Para no recargar este erDiagram, su linaje está en el diagrama 4.

## 3. Estrella de detalle (`ticketup_dw`)

- `fact_venta_ticket`: grano **un ticket incluido en una compra**. Medidas: cantidad, precio_lista, descuento, importe_pagado;
  `compra_id` es dimensión degenerada.
- `fact_acceso`: grano **un intento de acceso por lectura de QR** (PERMITIDO o DENEGADO). Medidas:
  ingreso_permitido, acceso_denegado; `ticket_id` es dimensión degenerada.
- Dimensiones conformadas: `dim_fecha`, `dim_entidad`, `dim_evento`, `dim_cliente` y `dim_ubicacion`
  (`dim_evento` referencia a `dim_entidad` y a `dim_fecha`).
- La **fidelidad** no es un tercer hecho: es una agregación de `fact_venta_ticket` por `dim_cliente`.
- Vistas planas para BI (`vw_accesos_detalle`, `vw_ventas_detalle`): una vista ancha por hecho, que resuelve
  los joins con las dimensiones (11 dependencias). En `03_Modelo_Estrella_ticketup_dw.drawio` están en una franja inferior con todas sus
  columnas; aquí se muestran con sus columnas y relaciones punteadas hacia lo que leen.

```mermaid
erDiagram
    fact_venta_ticket {
        text ticket_id PK
        bigint compra_id "dimension degenerada"
        integer fecha_compra_id FK
        integer evento_key FK
        integer cliente_key FK
        integer ubicacion_key FK
        text estado_compra
        char moneda
        text origen_dato
        smallint cantidad "medida"
        numeric precio_lista "medida"
        numeric descuento "medida"
        numeric importe_pagado "medida"
    }
    fact_acceso {
        bigint acceso_id PK
        text ticket_id "dimension degenerada"
        integer fecha_acceso_id FK
        integer evento_key FK
        integer asistente_key FK
        text resultado
        text origen_dato
        smallint ingreso_permitido "medida"
        smallint acceso_denegado "medida"
    }
    dim_fecha {
        integer fecha_id PK
        date fecha UK
        smallint anio
        smallint trimestre
        smallint numero_mes
        text nombre_mes
        integer periodo_id
        text dia_semana
        boolean es_fin_de_semana
    }
    dim_evento {
        integer evento_key PK
        text event_code UK
        text tipo_evento
        integer entidad_key FK
        text pais
        integer fecha_evento_id FK
        text origen_fecha
        text escenario
    }
    dim_entidad {
        integer entidad_key PK
        text codigo_entidad UK
        text nombre_entidad
        boolean es_escenario_demo
    }
    dim_cliente {
        integer cliente_key PK
        text dim_user UK
        text equipo_afinidad
        text nombre_equipo
        boolean es_escenario_demo
    }
    dim_ubicacion {
        integer ubicacion_key PK
        text grandstand
        text sector
    }
    vw_accesos_detalle {
        bigint acceso_id "vista plana"
        text ticket_id
        date fecha_acceso
        text evento
        text tipo_evento
        text club
        text pais
        date fecha_evento
        smallint anio_evento
        smallint mes_evento
        text nombre_mes_evento
        text escenario
        text asistente
        text resultado
        text origen_dato
        smallint ingreso_permitido
        smallint acceso_denegado
    }
    vw_ventas_detalle {
        text ticket_id "vista plana"
        bigint compra_id
        date fecha_compra
        text evento
        text tipo_evento
        text club
        text pais
        date fecha_evento
        smallint anio_evento
        smallint mes_evento
        text nombre_mes_evento
        smallint trimestre_evento
        text escenario
        text cliente
        text equipo_afinidad
        text nombre_equipo
        text tribuna
        text sector
        text estado_compra
        char moneda
        text origen_dato
        smallint cantidad
        numeric precio_lista
        numeric descuento
        numeric importe_pagado
    }
    dim_entidad ||--o{ dim_evento : "entidad_key"
    dim_fecha |o--o{ dim_evento : "fecha_evento_id"
    dim_cliente |o--o{ fact_acceso : "asistente_key"
    dim_evento ||--o{ fact_acceso : "evento_key"
    dim_fecha ||--o{ fact_acceso : "fecha_acceso_id"
    dim_cliente ||--o{ fact_venta_ticket : "cliente_key"
    dim_evento ||--o{ fact_venta_ticket : "evento_key"
    dim_fecha ||--o{ fact_venta_ticket : "fecha_compra_id"
    dim_ubicacion ||--o{ fact_venta_ticket : "ubicacion_key"
    dim_cliente ||..o{ vw_accesos_detalle : "lee dim"
    dim_entidad ||..o{ vw_accesos_detalle : "lee dim"
    dim_evento ||..o{ vw_accesos_detalle : "lee dim"
    dim_fecha ||..o{ vw_accesos_detalle : "lee dim"
    fact_acceso ||..|| vw_accesos_detalle : "lee hecho"
    dim_cliente ||..o{ vw_ventas_detalle : "lee dim"
    dim_entidad ||..o{ vw_ventas_detalle : "lee dim"
    dim_evento ||..o{ vw_ventas_detalle : "lee dim"
    dim_fecha ||..o{ vw_ventas_detalle : "lee dim"
    dim_ubicacion ||..o{ vw_ventas_detalle : "lee dim"
    fact_venta_ticket ||..|| vw_ventas_detalle : "lee hecho"
```

## 4. Linaje de las vistas (tablas fuente → vistas)

Las 10 vistas del modelo, con su cantidad de columnas y las tablas o vistas que leen.
Gris: tabla operacional · verde: hecho · azul: dimensión · amarillo punteado: vista.

```mermaid
%%{init: {"themeCSS": ".flowchart-link.edge-pattern-dotted { stroke-dasharray: 6 4 !important; }"}}%%
flowchart LR
    classDef fuente fill:#F2F2F2,stroke:#8C8C8C,color:#333333
    classDef hecho fill:#D5E8D4,stroke:#538C68,color:#17334B
    classDef dim fill:#DAE8FC,stroke:#527BA8,color:#17334B
    classDef vista fill:#FFF2CC,stroke:#CE983B,stroke-dasharray:6 3,color:#4A3A10
    subgraph src_ticketup["ticketup · tablas operacionales"]
        direction TB
        ticketup__compra["ticketup.compra"]
        ticketup__detalle_compra["ticketup.detalle_compra"]
        ticketup__equipo["ticketup.equipo"]
        ticketup__evento["ticketup.evento"]
        ticketup__registro_acceso["ticketup.registro_acceso"]
        ticketup__ticket["ticketup.ticket"]
        ticketup__ubicacion_evento["ticketup.ubicacion_evento"]
        ticketup__usuario_equipo["ticketup.usuario_equipo"]
    end
    subgraph src_ticketup_bi["ticketup_bi · constelación"]
        direction TB
        ticketup_bi__dim_entidad_deportiva["ticketup_bi.dim_entidad_deportiva"]
        ticketup_bi__dim_periodo["ticketup_bi.dim_periodo"]
        ticketup_bi__fact_objetivo_mensual["ticketup_bi.fact_objetivo_mensual"]
        ticketup_bi__fact_venta_mensual["ticketup_bi.fact_venta_mensual"]
    end
    subgraph src_ticketup_dw["ticketup_dw · estrella"]
        direction TB
        ticketup_dw__dim_cliente["ticketup_dw.dim_cliente"]
        ticketup_dw__dim_entidad["ticketup_dw.dim_entidad"]
        ticketup_dw__dim_evento["ticketup_dw.dim_evento"]
        ticketup_dw__dim_fecha["ticketup_dw.dim_fecha"]
        ticketup_dw__dim_ubicacion["ticketup_dw.dim_ubicacion"]
        ticketup_dw__fact_acceso["ticketup_dw.fact_acceso"]
        ticketup_dw__fact_venta_ticket["ticketup_dw.fact_venta_ticket"]
    end
    subgraph bi_consumo["ticketup_bi · capa de consumo 2024"]
        direction TB
        ticketup_bi__vw_actividad_mensual_2024["<b>vw_actividad_mensual_2024</b><br/>11 columnas"]
        ticketup_bi__vw_asistencia_2024["<b>vw_asistencia_2024</b><br/>11 columnas"]
        ticketup_bi__vw_detalle_ventas_2024["<b>vw_detalle_ventas_2024</b><br/>12 columnas"]
        ticketup_bi__vw_fidelizacion_detalle_2024["<b>vw_fidelizacion_detalle_2024</b><br/>13 columnas"]
        ticketup_bi__vw_fidelizacion_top10_equipo_2024["<b>vw_fidelizacion_top10_equipo_2024</b><br/>7 columnas"]
        ticketup_bi__vw_fidelizacion_top10_global_2024["<b>vw_fidelizacion_top10_global_2024</b><br/>5 columnas"]
        ticketup_bi__vw_ventas_eventos_2024["<b>vw_ventas_eventos_2024</b><br/>11 columnas"]
    end
    subgraph bi_const["ticketup_bi · constelación mensual"]
        direction TB
        ticketup_bi__vw_cumplimiento_objetivos_mensuales["<b>vw_cumplimiento_objetivos_mensuales</b><br/>18 columnas"]
    end
    subgraph dw_planas["ticketup_dw · vistas planas de la estrella"]
        direction TB
        ticketup_dw__vw_accesos_detalle["<b>vw_accesos_detalle</b><br/>17 columnas"]
        ticketup_dw__vw_ventas_detalle["<b>vw_ventas_detalle</b><br/>25 columnas"]
    end
    ticketup__evento -.-> ticketup_bi__vw_actividad_mensual_2024
    ticketup_bi__vw_asistencia_2024 -.-> ticketup_bi__vw_actividad_mensual_2024
    ticketup__evento -.-> ticketup_bi__vw_asistencia_2024
    ticketup__registro_acceso -.-> ticketup_bi__vw_asistencia_2024
    ticketup__compra -.-> ticketup_bi__vw_detalle_ventas_2024
    ticketup__detalle_compra -.-> ticketup_bi__vw_detalle_ventas_2024
    ticketup__evento -.-> ticketup_bi__vw_detalle_ventas_2024
    ticketup__ticket -.-> ticketup_bi__vw_detalle_ventas_2024
    ticketup__ubicacion_evento -.-> ticketup_bi__vw_detalle_ventas_2024
    ticketup__compra -.-> ticketup_bi__vw_fidelizacion_detalle_2024
    ticketup__detalle_compra -.-> ticketup_bi__vw_fidelizacion_detalle_2024
    ticketup__evento -.-> ticketup_bi__vw_fidelizacion_detalle_2024
    ticketup__ticket -.-> ticketup_bi__vw_fidelizacion_detalle_2024
    ticketup__ubicacion_evento -.-> ticketup_bi__vw_fidelizacion_detalle_2024
    ticketup__equipo -.-> ticketup_bi__vw_fidelizacion_top10_equipo_2024
    ticketup__usuario_equipo -.-> ticketup_bi__vw_fidelizacion_top10_equipo_2024
    ticketup_bi__vw_fidelizacion_detalle_2024 -.-> ticketup_bi__vw_fidelizacion_top10_equipo_2024
    ticketup_bi__vw_fidelizacion_detalle_2024 -.-> ticketup_bi__vw_fidelizacion_top10_global_2024
    ticketup__compra -.-> ticketup_bi__vw_ventas_eventos_2024
    ticketup__detalle_compra -.-> ticketup_bi__vw_ventas_eventos_2024
    ticketup__evento -.-> ticketup_bi__vw_ventas_eventos_2024
    ticketup__ticket -.-> ticketup_bi__vw_ventas_eventos_2024
    ticketup__ubicacion_evento -.-> ticketup_bi__vw_ventas_eventos_2024
    ticketup_bi__dim_entidad_deportiva -.-> ticketup_bi__vw_cumplimiento_objetivos_mensuales
    ticketup_bi__dim_periodo -.-> ticketup_bi__vw_cumplimiento_objetivos_mensuales
    ticketup_bi__fact_objetivo_mensual -.-> ticketup_bi__vw_cumplimiento_objetivos_mensuales
    ticketup_bi__fact_venta_mensual -.-> ticketup_bi__vw_cumplimiento_objetivos_mensuales
    ticketup_dw__dim_cliente -.-> ticketup_dw__vw_accesos_detalle
    ticketup_dw__dim_entidad -.-> ticketup_dw__vw_accesos_detalle
    ticketup_dw__dim_evento -.-> ticketup_dw__vw_accesos_detalle
    ticketup_dw__dim_fecha -.-> ticketup_dw__vw_accesos_detalle
    ticketup_dw__fact_acceso -.-> ticketup_dw__vw_accesos_detalle
    ticketup_dw__dim_cliente -.-> ticketup_dw__vw_ventas_detalle
    ticketup_dw__dim_entidad -.-> ticketup_dw__vw_ventas_detalle
    ticketup_dw__dim_evento -.-> ticketup_dw__vw_ventas_detalle
    ticketup_dw__dim_fecha -.-> ticketup_dw__vw_ventas_detalle
    ticketup_dw__dim_ubicacion -.-> ticketup_dw__vw_ventas_detalle
    ticketup_dw__fact_venta_ticket -.-> ticketup_dw__vw_ventas_detalle
    class ticketup__compra,ticketup__detalle_compra,ticketup__equipo,ticketup__evento,ticketup__registro_acceso,ticketup__ticket,ticketup__ubicacion_evento,ticketup__usuario_equipo fuente
    class ticketup_bi__fact_objetivo_mensual,ticketup_bi__fact_venta_mensual,ticketup_dw__fact_acceso,ticketup_dw__fact_venta_ticket hecho
    class ticketup_bi__dim_entidad_deportiva,ticketup_bi__dim_periodo,ticketup_dw__dim_cliente,ticketup_dw__dim_entidad,ticketup_dw__dim_evento,ticketup_dw__dim_fecha,ticketup_dw__dim_ubicacion dim
    class ticketup_bi__vw_actividad_mensual_2024,ticketup_bi__vw_asistencia_2024,ticketup_bi__vw_detalle_ventas_2024,ticketup_bi__vw_fidelizacion_detalle_2024,ticketup_bi__vw_fidelizacion_top10_equipo_2024,ticketup_bi__vw_fidelizacion_top10_global_2024,ticketup_bi__vw_ventas_eventos_2024,ticketup_bi__vw_cumplimiento_objetivos_mensuales,ticketup_dw__vw_accesos_detalle,ticketup_dw__vw_ventas_detalle vista
    linkStyle default stroke:#B08A2E,stroke-width:1.6px
```

| Vista | Capa | Columnas | Lee |
|---|---|---|---|
| `ticketup_bi.vw_actividad_mensual_2024` | Consumo 2024 | 11 | `ticketup.evento`, `vw_asistencia_2024` |
| `ticketup_bi.vw_asistencia_2024` | Consumo 2024 | 11 | `ticketup.evento`, `ticketup.registro_acceso` |
| `ticketup_bi.vw_cumplimiento_objetivos_mensuales` | Constelación | 18 | `dim_entidad_deportiva`, `dim_periodo`, `fact_objetivo_mensual`, `fact_venta_mensual` |
| `ticketup_bi.vw_detalle_ventas_2024` | Consumo 2024 | 12 | `ticketup.compra`, `ticketup.detalle_compra`, `ticketup.evento`, `ticketup.ticket`, `ticketup.ubicacion_evento` |
| `ticketup_bi.vw_fidelizacion_detalle_2024` | Consumo 2024 | 13 | `ticketup.compra`, `ticketup.detalle_compra`, `ticketup.evento`, `ticketup.ticket`, `ticketup.ubicacion_evento` |
| `ticketup_bi.vw_fidelizacion_top10_equipo_2024` | Consumo 2024 | 7 | `ticketup.equipo`, `ticketup.usuario_equipo`, `vw_fidelizacion_detalle_2024` |
| `ticketup_bi.vw_fidelizacion_top10_global_2024` | Consumo 2024 | 5 | `vw_fidelizacion_detalle_2024` |
| `ticketup_bi.vw_ventas_eventos_2024` | Consumo 2024 | 11 | `ticketup.compra`, `ticketup.detalle_compra`, `ticketup.evento`, `ticketup.ticket`, `ticketup.ubicacion_evento` |
| `ticketup_dw.vw_accesos_detalle` | Planas DW | 17 | `dim_cliente`, `dim_entidad`, `dim_evento`, `dim_fecha`, `fact_acceso` |
| `ticketup_dw.vw_ventas_detalle` | Planas DW | 25 | `dim_cliente`, `dim_entidad`, `dim_evento`, `dim_fecha`, `dim_ubicacion`, `fact_venta_ticket` |
