# TicketUP SA — Diccionario de Datos Final (V6 Final)

**Docente:** Ing. Rocío Vargas  
**Integrantes:** Carlos Alfredo Absueta Escalona · Vicente Matías Danguise · Carlos Emanuel Delgado Garay · Juan Andrés Mercado  

**Fecha:** 06/12/2026 · **Fuente de verdad:** catálogo real de PostgreSQL `ticketup_tp` (tablas, columnas, tipos, PK/FK/UK, NOT NULL, CHECK, defaults y vistas) + descripciones curadas de los scripts SQL 01–54 y del diccionario V4/V5.

> **Datos simulados:** las cifras de 2024 (ventas, asistencia, fidelización) y 2025 (objetivos y ventas mensuales) son SIMULADAS (`origen_dato = 'SIMULADO'`); no representan operaciones reales.  
> **Moneda:** ARS. Tras el script 34 los importes ficticios cargados en COP se reinterpretaron como ARS, sin conversión (R03).  
> **Fuera de alcance:** esquema `ticketup_cube_preagg` (técnico de Cube).

**Convenciones de Clave:** `PK` clave primaria · `FK→tabla.campo` clave foránea · `UK` UNIQUE · `PK/FK→tabla.campo` clave primaria y foránea · `-` sin clave.  
**Convenciones de Regla:** Único/Relación (PK, UK, FK reales) · expresiones CHECK reales · `Rnn` regla de negocio · Default/IDENTITY · Obligatorio/Admite NULL (NOT NULL real).  
**Convención de citas de reglas:** Las reglas del modelo de objetivos se citan con doble referencia: código V6 / código V4 (p. ej. R23 / V4-05). R01–R18 conservan su código V4; R29–R41 son nuevas V6.

## Resumen

| Esquema | Tablas | Columnas de tablas | Vistas | Columnas de vistas |
|---|---:|---:|---:|---:|
| ticketup | 20 | 107 | 0 | 0 |
| ticketup_bi | 4 | 30 | 8 | 88 |
| ticketup_dw | 7 | 51 | 2 | 42 |
| **TOTAL** | 31 | 188 | 10 | 130 |

## Esquema `ticketup`

Modelo operacional (OLTP) normalizado: staging del CSV scanned_tickets.csv, catálogos, tickets, inventario de localidades, pagos, QR, accesos, compras y afinidad con equipos.

### ticketup.aforo_sector

Cupos totales. bloqueados. reservados y confirmados de sectores no numerados. *(Filas al 06/12/2026: 1)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| aforo_sector | ubicacion_evento_id | Sector no numerado al que corresponde el aforo. | bigint | PK/FK→ubicacion_evento.ubicacion_evento_id | Único; Relación con ubicacion_evento; Relación 1:1 con ubicacion_evento |
| aforo_sector | capacidad_total | Total de lugares habilitados del sector. | integer | - | >= 0; cupos_bloqueados + cupos_reservados + cupos_confirmados <= capacidad_total; R10; Obligatorio |
| aforo_sector | cupos_bloqueados | Cupos retirados de la venta. | integer | - | >= 0; cupos_bloqueados + cupos_reservados + cupos_confirmados <= capacidad_total; R10; Default 0; Obligatorio |
| aforo_sector | cupos_reservados | Cupos reservados temporalmente. | integer | - | >= 0; cupos_bloqueados + cupos_reservados + cupos_confirmados <= capacidad_total; R10; Default 0; Obligatorio |
| aforo_sector | cupos_confirmados | Cupos con asignación confirmada. | integer | - | >= 0; cupos_bloqueados + cupos_reservados + cupos_confirmados <= capacidad_total; R10; Default 0; Obligatorio |
| aforo_sector | origen_dato | Procedencia del registro de aforo. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |
| aforo_sector | actualizado_en | Instante de la última actualización del aforo. | timestamp with time zone | - | Default now(); Obligatorio |

### ticketup.asignacion_localidad

Asignación (reserva/confirmación) de un asiento a un ticket. con vigencia histórica. *(Filas al 06/12/2026: 4)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| asignacion_localidad | asignacion_id | Identificador de la asignación de un asiento a un ticket. | bigint | PK | Único; IDENTITY ALWAYS (autonumérico) |
| asignacion_localidad | ticket_id | Ticket beneficiario de la asignación. | text | FK→ticket.ticket_id | Relación con ticket; Una asignación vigente por ticket (R12); mismo evento que el asiento (R13, trigger); Obligatorio |
| asignacion_localidad | localidad_id | Asiento asignado. | bigint | FK→localidad.localidad_id | Relación con localidad; Una asignación vigente por asiento (R12); R13; Obligatorio |
| asignacion_localidad | estado | Reserva o confirmación de la asignación. | text | - | IN ('RESERVADA', 'CONFIRMADA'); Default 'CONFIRMADA'; Obligatorio |
| asignacion_localidad | vigente_desde | Fecha/hora desde la que rige la asignación. | timestamp with time zone | - | vigente_hasta NULL o > vigente_desde; Default now(); Obligatorio |
| asignacion_localidad | vigente_hasta | Fecha/hora de fin; NULL indica asignación vigente. | timestamp with time zone | - | vigente_hasta NULL o > vigente_desde; R12; Admite NULL |
| asignacion_localidad | origen_dato | Procedencia de la asignación. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.compra

Operación comercial de compra (cabecera): comprador. fecha. estado y moneda. *(Filas al 06/12/2026: 43)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| compra | compra_id | Identificador interno de la transacción de compra. | bigint | PK | Único; IDENTITY ALWAYS (autonumérico) |
| compra | dim_user | Comprador de la operación. | text | FK→usuario.dim_user | Relación con usuario; Obligatorio |
| compra | fecha_compra | Fecha/hora de la compra (simulada); base del filtro anual de ventas. | timestamp with time zone | - | Escenario 2024 SIMULADO; R01; Obligatorio |
| compra | estado_compra | Estado comercial de la compra; solo APROBADA cuenta como venta. | text | - | IN ('APROBADA', 'PENDIENTE', 'CANCELADA', 'REEMBOLSADA'); R01; Obligatorio |
| compra | moneda | Moneda ISO de la compra. | character(3) | - | ARS tras script 34, sin conversión (R03); Obligatorio |
| compra | referencia_externa | Referencia del sistema fuente o del escenario de prueba. | text | - | No reutiliza purchase_reference; Admite NULL |
| compra | origen_dato | Marca de fuente verificada o escenario de prueba. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.credencial_qr

Credencial QR de acceso de un ticket. con vigencia y habilitación. *(Filas al 06/12/2026: 25)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| credencial_qr | qr_id | Identificador técnico de la credencial QR. | bigint | PK, UK | Único; Único en combinación (qr_id, ticket_id); Con ticket_id forma la UK referida por registro_acceso; IDENTITY ALWAYS (autonumérico) |
| credencial_qr | ticket_id | Ticket al que pertenece la credencial. | text | FK→ticket.ticket_id, UK | Único en combinación (qr_id, ticket_id); Relación con ticket; Una credencial activa por ticket (R14); Obligatorio |
| credencial_qr | codigo_qr | Código textual de la credencial (de demostración). | text | UK | Único; R14; Obligatorio |
| credencial_qr | activo | Indica si el QR está habilitado. | boolean | - | R14; Default true; Obligatorio |
| credencial_qr | emitido_en | Fecha/hora de emisión. | timestamp with time zone | - | Default now(); Obligatorio |
| credencial_qr | expira_en | Fecha/hora límite de validez, si corresponde. | timestamp with time zone | - | Admite NULL |
| credencial_qr | origen_dato | Procedencia de la credencial. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.detalle_compra

Detalle de la compra: un renglón por ticket con precio. descuento e importe pagado. *(Filas al 06/12/2026: 252)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| detalle_compra | ticket_id | Ticket incluido en la compra; vendido una sola vez (sin reventa). | text | PK/FK→ticket.ticket_id | Único; Relación con ticket |
| detalle_compra | compra_id | Compra a la que pertenece el ticket. | bigint | FK→compra.compra_id | Relación con compra; Obligatorio |
| detalle_compra | precio_lista | Precio nominal de la localidad, en la moneda de la compra (ARS). | numeric(14,2) | - | descuento <= precio_lista; importe_pagado <= precio_lista - descuento; >= 0; R02; Obligatorio |
| detalle_compra | descuento | Descuento monetario aplicado al ticket. | numeric(14,2) | - | descuento <= precio_lista; importe_pagado <= precio_lista - descuento; >= 0; R02; Default 0; Obligatorio |
| detalle_compra | importe_pagado | Importe pagado atribuido al ticket (ARS ficticios); no equivale a mean_price. | numeric(14,2) | - | importe_pagado <= precio_lista - descuento; >= 0; Medida de ventas y fidelización (R02); Default 0; Obligatorio |
| detalle_compra | origen_dato | Procedencia del detalle comercial. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.equipo

Catálogo de equipos deportivos (distinto de organización deportiva). *(Filas al 06/12/2026: 3)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| equipo | equipo_id | Identificador del equipo; independiente de la organización deportiva. | text | PK | Único |
| equipo | nombre_equipo | Nombre visible del equipo. | text | - | Obligatorio |
| equipo | origen_dato | Procedencia del equipo. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.equipo_evento

Participación de equipos en eventos y su rol. *(Filas al 06/12/2026: 6)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| equipo_evento | event_code | Evento en el que participa el equipo. | text | PK/FK→evento.event_code | Único en combinación (event_code, equipo_id); Relación con evento |
| equipo_evento | equipo_id | Equipo participante. | text | PK/FK→equipo.equipo_id | Único en combinación (event_code, equipo_id); Relación con equipo |
| equipo_evento | rol | Rol del equipo en el evento; no indica afición. | text | - | IN ('LOCAL', 'VISITANTE', 'PARTICIPANTE'); Default 'PARTICIPANTE'; Obligatorio |

### ticketup.evento

Evento deportivo con su país. organización. tipo y fecha de celebración. *(Filas al 06/12/2026: 53)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| evento | event_code | Código único del evento. | text | PK | Único; Prefijo DEMO_BI_ = escenario simulado |
| evento | sport_organization_code | Organización deportiva responsable del evento. | text | FK→organizacion_deportiva.sport_organization_code | Relación con organizacion_deportiva; Obligatorio |
| evento | country_code | País de realización del evento. | text | FK→pais.country_code | Relación con pais; País no implica moneda de operación; Obligatorio |
| evento | event_type | Tipo de evento informado. | text | - | Obligatorio |
| evento | fecha_evento | Fecha de celebración del evento (no confundir con fecha de compra ni updated_at). | date | - | NULL en eventos del CSV; R17; Admite NULL |
| evento | origen_fecha | Procedencia de la fecha del evento. | text | - | Valores PENDIENTE / SIMULADO; sin CHECK en DDL (R17); Default 'PENDIENTE'; Obligatorio |

### ticketup.historial_relocalizacion

Trazabilidad de los cambios de asiento de un ticket. *(Filas al 06/12/2026: 1)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| historial_relocalizacion | relocalizacion_id | Identificador del movimiento de asiento. | bigint | PK | Único; IDENTITY ALWAYS (autonumérico) |
| historial_relocalizacion | ticket_id | Ticket relocalizado. | text | FK→ticket.ticket_id | Relación con ticket; R12; Obligatorio |
| historial_relocalizacion | localidad_origen_id | Asiento anterior. | bigint | FK→localidad.localidad_id | Relación con localidad; localidad_origen_id <> localidad_destino_id; Obligatorio |
| historial_relocalizacion | localidad_destino_id | Asiento nuevo. | bigint | FK→localidad.localidad_id | Relación con localidad; localidad_origen_id <> localidad_destino_id; Obligatorio |
| historial_relocalizacion | fecha_cambio | Fecha/hora del movimiento. | timestamp with time zone | - | Default now(); Obligatorio |
| historial_relocalizacion | motivo | Motivo de la relocalización. | text | - | Admite NULL |
| historial_relocalizacion | origen_dato | Procedencia del movimiento. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.localidad

Asiento numerado individual y su estado físico. *(Filas al 06/12/2026: 10)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| localidad | localidad_id | Identificador técnico de un asiento numerado. | bigint | PK | Único; IDENTITY ALWAYS (autonumérico) |
| localidad | ubicacion_evento_id | Evento y sector al que pertenece el asiento. | bigint | FK→ubicacion_evento.ubicacion_evento_id, UK | Único en combinación (ubicacion_evento_id, fila, numero); Relación con ubicacion_evento; R11; Obligatorio |
| localidad | fila | Fila del asiento (p. ej. A). | text | UK | Único en combinación (ubicacion_evento_id, fila, numero); R11; Obligatorio |
| localidad | numero | Número del asiento dentro de la fila. | text | UK | Único en combinación (ubicacion_evento_id, fila, numero); R11; Obligatorio |
| localidad | estado_fisico | Habilitación física del asiento. | text | - | IN ('HABILITADA', 'BLOQUEADA', 'MANTENIMIENTO'); Default 'HABILITADA'; Obligatorio |
| localidad | origen_dato | Procedencia del asiento. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.organizacion_deportiva

Catálogo de organizaciones deportivas (entidades/clubes) asociadas a eventos. *(Filas al 06/12/2026: 9)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| organizacion_deportiva | sport_organization_code | Código de la organización deportiva (p. ej. ATS, RCA, SAN). | text | PK | Único; No equivale necesariamente a un equipo (R08) |

### ticketup.pago_ticket

Estado consolidado de pago por ticket (no es historial de transacciones). *(Filas al 06/12/2026: 25)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| pago_ticket | ticket_id | Ticket cuyo estado de pago se informa. | text | PK/FK→ticket.ticket_id | Único; Relación con ticket; Un estado por ticket |
| pago_ticket | estado_pago | Estado consolidado del pago. | text | - | IN ('PENDIENTE', 'APROBADO', 'RECHAZADO', 'REEMBOLSADO'); R16; Obligatorio |
| pago_ticket | importe | Importe del pago, si se conoce; no derivado de mean_price. | numeric(14,6) | - | NULL o >= 0; Admite NULL |
| pago_ticket | moneda | Código ISO de moneda del pago. | character(3) | - | ARS en escenarios simulados (R03, script 34); Admite NULL |
| pago_ticket | fecha_estado | Fecha/hora en que se registró el estado. | timestamp with time zone | - | Default now(); Obligatorio |
| pago_ticket | origen_dato | Procedencia del estado de pago. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup.pais

Catálogo de países de realización del evento. *(Filas al 06/12/2026: 2)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| pais | country_code | Código identificador del país (COL, MEX). | text | PK | Único |
| pais | country_name | Nombre legible del país. | text | - | Obligatorio |

### ticketup.registro_acceso

Intentos de acceso (PERMITIDO/DENEGADO) por lectura de QR. *(Filas al 06/12/2026: 23)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| registro_acceso | acceso_id | Identificador del intento de ingreso. | bigint | PK | Único; IDENTITY ALWAYS (autonumérico) |
| registro_acceso | qr_id | QR presentado; con ticket_id integra la FK compuesta. | bigint | FK→credencial_qr.(qr_id, ticket_id) | Relación con credencial_qr (FK compuesta); El QR debe pertenecer al ticket (R15); Obligatorio |
| registro_acceso | ticket_id | Ticket usado en el intento; con qr_id integra la FK compuesta. | text | FK→credencial_qr.(qr_id, ticket_id) | Relación con credencial_qr (FK compuesta); Un solo PERMITIDO por ticket (R15); Obligatorio |
| registro_acceso | event_code | Evento en el que se solicita el ingreso. | text | FK→evento.event_code | Relación con evento; Debe coincidir con el evento del ticket (R15, trigger); Obligatorio |
| registro_acceso | fecha_intento | Fecha/hora del intento. | timestamp with time zone | - | Default now(); Obligatorio |
| registro_acceso | resultado | Resultado del intento. | text | - | IN ('PERMITIDO', 'DENEGADO'); R15; Obligatorio |
| registro_acceso | motivo | Explicación opcional del resultado. | text | - | Admite NULL |
| registro_acceso | origen_dato | Procedencia del intento. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |
| registro_acceso | asistente_dim_user | Usuario que ingresó o intentó ingresar; puede diferir del comprador. | text | FK→usuario.dim_user | Relación con usuario; Base de fans únicos (R04); Admite NULL |

### ticketup.stg_scanned_tickets

Staging: recepción íntegra de las 13 columnas del CSV scanned_tickets.csv como TEXT. antes de convertir o validar tipos. Forma parte del modelo (script 01. carga COPY). *(Filas al 06/12/2026: 100.000)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| stg_scanned_tickets | ticket_id | Identificador del ticket, preservado como texto. | text | - | Sin validación en staging; R18; Admite NULL |
| stg_scanned_tickets | purchase_reference | Referencia de compra informada; no se interpreta como clave de transacción. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | type | Categoría textual del ticket, sin validar contra catálogo. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | grandstand | Nombre original de la tribuna. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | sector | Nombre original del sector. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | event_code | Código original del evento. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | event_type | Tipo de evento informado en origen. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | mean_price | Precio medio tal como llegó en el CSV, sin conversión numérica. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | country_name | Nombre original del país. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | country_code | Código original del país. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | sport_organization_code | Código original de la organización deportiva. | text | - | Sin validación en staging; Admite NULL |
| stg_scanned_tickets | dim_user | Identificador de usuario de origen (incluye el valor especial 0). | text | - | 0 = no atribuible (R38); Admite NULL |
| stg_scanned_tickets | updated_at | Fecha/hora de actualización tal como llegó; no es fecha de escaneo ni de compra. | text | - | Sin validación en staging; Admite NULL |

### ticketup.ticket

Entrada individual: 100.000 del CSV original más los tickets de los escenarios simulados. *(Filas al 06/12/2026: 100.277)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| ticket | ticket_id | Identificador único de la entrada. | text | PK | Único |
| ticket | ubicacion_evento_id | Ubicación evento–tribuna–sector del ticket. | bigint | FK→ubicacion_evento.ubicacion_evento_id | Relación con ubicacion_evento; Obligatorio |
| ticket | dim_user | Usuario asociado, si se pudo identificar. | text | FK→usuario.dim_user | Relación con usuario; NULL cuando el CSV trae 0 (R38); Admite NULL |
| ticket | type | Tipo de entrada. | text | FK→tipo_ticket.type | Relación con tipo_ticket; Obligatorio |
| ticket | purchase_reference | Referencia de compra reportada en el CSV; admite repeticiones. | text | - | No es FK a compra; Admite NULL |
| ticket | mean_price | Precio medio informado en la fuente; no acredita pago efectivo ni moneda. | numeric(14,6) | - | >= 0; No equivale a importe cobrado (R02); Obligatorio |
| ticket | updated_at | Fecha/hora de actualización reportada en el CSV. | timestamp(6) without time zone | - | No usar como fecha de compra, evento ni ingreso (R17); Obligatorio |

### ticketup.tipo_ticket

Catálogo de tipos de entrada. *(Filas al 06/12/2026: 5)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| tipo_ticket | type | Código del tipo de entrada. | text | PK | Único; TICKET / SUBSCRIPTION / SUBSCRIPTION_COURTESY / EVENT_COURTESY / OTHERS |

### ticketup.ubicacion_evento

Combinación única evento–tribuna–sector. *(Filas al 06/12/2026: 547)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| ubicacion_evento | ubicacion_evento_id | Identificador técnico de la combinación evento–tribuna–sector. | bigint | PK | Único; IDENTITY ALWAYS (autonumérico) |
| ubicacion_evento | event_code | Evento al que pertenece la ubicación. | text | FK→evento.event_code, UK | Único en combinación (event_code, grandstand, sector); Relación con evento; R09; Obligatorio |
| ubicacion_evento | grandstand | Tribuna dentro del evento. | text | UK | Único en combinación (event_code, grandstand, sector); R09; Obligatorio |
| ubicacion_evento | sector | Sector dentro de la tribuna. | text | UK | Único en combinación (event_code, grandstand, sector); R09; Obligatorio |

### ticketup.usuario

Usuario seudónimo (sin datos personales). *(Filas al 06/12/2026: 21.946)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| usuario | dim_user | Identificador seudónimo del usuario; excluye el valor 0 del CSV. | text | PK | Único; R38 |

### ticketup.usuario_equipo

Afinidad declarada o simulada de usuarios con equipos. *(Filas al 06/12/2026: 36)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| usuario_equipo | dim_user | Usuario con afinidad declarada o simulada. | text | PK/FK→usuario.dim_user | Único en combinación (dim_user, equipo_id); Relación con usuario; R08 |
| usuario_equipo | equipo_id | Equipo de afinidad; no se infiere por comprar entradas. | text | PK/FK→equipo.equipo_id | Único en combinación (dim_user, equipo_id); Relación con equipo; R08 |
| usuario_equipo | fecha_declaracion | Fecha de declaración de la afinidad, si se conoce. | date | - | Admite NULL |
| usuario_equipo | origen_afinidad | Origen de la afinidad: DECLARADA requiere evidencia; SIMULADA es de ejemplo. | text | - | IN ('DECLARADA', 'SIMULADA'); R08; Default 'SIMULADA'; Obligatorio |

## Esquema `ticketup_bi`

Capa analítica de clase 4 y vistas del tablero: constelación mensual (objetivos vs. ventas) y 8 vistas SQL convencionales para el dashboard 2024/2025.

### ticketup_bi.dim_entidad_deportiva

Dimensión conformada de entidad deportiva (club) analizada. *(Filas al 06/12/2026: 3)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| dim_entidad_deportiva | entidad_id | Clave sustituta de la entidad deportiva. | bigint | PK | Único; IDENTITY BY DEFAULT (autonumérico) |
| dim_entidad_deportiva | codigo_fuente | Código de la entidad en el modelo operacional (ATS, RCA, SAN). | text | UK | Único; = organizacion_deportiva.sport_organization_code; Obligatorio |
| dim_entidad_deportiva | nombre_entidad | Denominación descriptiva de demostración (no nombre oficial). | text | - | Obligatorio |
| dim_entidad_deportiva | origen_dato | Procedencia del registro. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup_bi.dim_periodo

Dimensión conformada de mes calendario (AAAAMM) de la constelación mensual. *(Filas al 06/12/2026: 3)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| dim_periodo | periodo_id | Identificador del mes en formato AAAAMM (p. ej. 202501). | integer | PK | Único; Coherencia: anio = año(fecha_inicio), numero_mes = mes(fecha_inicio), periodo_id = anio*100 + numero_mes; R33 |
| dim_periodo | fecha_inicio | Primer día del mes de referencia. | date | UK | Único; Coherencia: anio = año(fecha_inicio), numero_mes = mes(fecha_inicio), periodo_id = anio*100 + numero_mes; fecha_inicio = día 1 del mes; Obligatorio |
| dim_periodo | anio | Año calendario del período. | smallint | - | Coherencia: anio = año(fecha_inicio), numero_mes = mes(fecha_inicio), periodo_id = anio*100 + numero_mes; Entre 2000 y 2100; Obligatorio |
| dim_periodo | numero_mes | Número del mes dentro del año. | smallint | - | Coherencia: anio = año(fecha_inicio), numero_mes = mes(fecha_inicio), periodo_id = anio*100 + numero_mes; Entre 1 y 12; Obligatorio |
| dim_periodo | nombre_mes | Nombre del mes en español para reportes. | text | - | Obligatorio |

### ticketup_bi.fact_objetivo_mensual

Hecho de planificación: metas mensuales de tickets y ARS por entidad (SIMULADAS. ene–mar 2025). *(Filas al 06/12/2026: 9)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| fact_objetivo_mensual | objetivo_id | Clave técnica del objetivo mensual. | bigint | PK | Único; IDENTITY BY DEFAULT (autonumérico) |
| fact_objetivo_mensual | periodo_id | Mes para el cual se fija la meta. | integer | FK→dim_periodo.periodo_id, UK | Único en combinación (periodo_id, entidad_id); Relación con dim_periodo; R19 / V4-01; Obligatorio |
| fact_objetivo_mensual | entidad_id | Entidad deportiva a la que corresponde la meta. | bigint | FK→dim_entidad_deportiva.entidad_id, UK | Único en combinación (periodo_id, entidad_id); Relación con dim_entidad_deportiva; R19 / V4-01; Obligatorio |
| fact_objetivo_mensual | objetivo_tickets | Cantidad de entradas objetivo del mes. | integer | - | > 0; Escenario 2025 SIMULADO; R21 / V4-03; Obligatorio |
| fact_objetivo_mensual | objetivo_monto_ars | Meta monetaria mensual en ARS. | numeric(18,2) | - | > 0; Escenario 2025 SIMULADO; Obligatorio |
| fact_objetivo_mensual | porcentaje_cumplimiento_estimado | Estimación subjetiva del analista (%), no calculada sobre ventas. | numeric(7,2) | - | >= 0; Sin máximo 100; R22 / V4-04; Obligatorio |
| fact_objetivo_mensual | estimado_por | Analista que realizó la estimación (ANALISTA_DEMO). | text | - | Obligatorio |
| fact_objetivo_mensual | fecha_estimacion | Fecha/hora de registro de la estimación. | timestamp with time zone | - | Default now(); Obligatorio |
| fact_objetivo_mensual | observacion | Comentario o contexto de la meta. | text | - | Admite NULL |
| fact_objetivo_mensual | origen_dato | Procedencia del objetivo. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |

### ticketup_bi.fact_venta_mensual

Hecho agregado de ventas mensuales por entidad responsable única (SIMULADAS. ene–mar 2025). *(Filas al 06/12/2026: 9)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| fact_venta_mensual | venta_mensual_id | Clave técnica del resumen mensual de ventas. | bigint | PK | Único; IDENTITY BY DEFAULT (autonumérico) |
| fact_venta_mensual | periodo_id | Mes en el que se imputa la venta agregada. | integer | FK→dim_periodo.periodo_id, UK | Único en combinación (periodo_id, entidad_id); Relación con dim_periodo; R20 / V4-02; Obligatorio |
| fact_venta_mensual | entidad_id | Entidad responsable única a la que se imputan las ventas. | bigint | FK→dim_entidad_deportiva.entidad_id, UK | Único en combinación (periodo_id, entidad_id); Relación con dim_entidad_deportiva; R20 / V4-02; R27 / V4-09; Obligatorio |
| fact_venta_mensual | tickets_vendidos | Tickets vendidos acumulados en el mes y entidad. | integer | - | >= 0; Escenario 2025 SIMULADO; Obligatorio |
| fact_venta_mensual | monto_vendido_ars | Monto vendido del mes, en ARS. | numeric(18,2) | - | >= 0; Escenario 2025 SIMULADO; Obligatorio |
| fact_venta_mensual | moneda | Moneda de los importes. | character(3) | - | = 'ARS'; Solo ARS; Default 'ARS'; Obligatorio |
| fact_venta_mensual | regla_atribucion | Regla por la que cada venta se atribuye a una sola entidad. | text | - | = 'ENTIDAD_RESPONSABLE_UNICA'; Evita doble conteo (R27 / V4-09); Default 'ENTIDAD_RESPONSABLE_UNICA'; Obligatorio |
| fact_venta_mensual | origen_dato | Procedencia del resumen. | text | - | IN ('SIMULADO', 'VERIFICADO'); R37; Default 'SIMULADO'; Obligatorio |
| fact_venta_mensual | referencia_carga | Identificador del lote de carga (DEMO_C4_VENTAS_2025). | text | - | Obligatorio |
| fact_venta_mensual | fecha_carga | Fecha/hora de creación del resumen. | timestamp with time zone | - | Default now(); Obligatorio |
| fact_venta_mensual | observacion | Nota sobre origen y propósito de la carga. | text | - | Admite NULL |

### Vistas del esquema `ticketup_bi`

#### ticketup_bi.vw_actividad_mensual_2024

1

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_actividad_mensual_2024 | periodo_id | Mes en formato AAAAMM. | integer | generate_series 2024-01..2024-12; año*100 + mes |
| vw_actividad_mensual_2024 | anio_evento | Año del calendario (2024). | integer | EXTRACT(YEAR FROM mes) |
| vw_actividad_mensual_2024 | numero_mes | Número de mes. | integer | EXTRACT(MONTH FROM mes) |
| vw_actividad_mensual_2024 | nombre_mes | Nombre del mes en español. | text | CASE sobre el número de mes |
| vw_actividad_mensual_2024 | eventos_organizados | Eventos celebrados en el mes (fecha simulada). | bigint | COUNT(DISTINCT event_code) de evento con fecha_evento 2024 y origen_fecha = 'SIMULADO'; 0 si no hay |
| vw_actividad_mensual_2024 | eventos_con_accesos | Eventos del mes con al menos un intento de acceso. | bigint | COUNT(DISTINCT evento) de vw_asistencia_2024; 0 si no hay |
| vw_actividad_mensual_2024 | intentos_acceso | Total de intentos de acceso del mes. | bigint | COUNT(*) de vw_asistencia_2024 |
| vw_actividad_mensual_2024 | ingresos_permitidos | Ingresos permitidos del mes. | bigint | SUM(ingreso_permitido) |
| vw_actividad_mensual_2024 | accesos_denegados | Accesos denegados del mes. | bigint | SUM(acceso_denegado) |
| vw_actividad_mensual_2024 | asistentes_unicos_mes | Fans únicos que ingresaron en el mes. | bigint | COUNT(DISTINCT asistente_dim_user) FILTER (ingreso_permitido = 1); R04 |
| vw_actividad_mensual_2024 | promedio_ingresos_por_evento_con_accesos | Promedio de ingresos por evento con accesos. | numeric | ROUND(ingresos_permitidos / NULLIF(eventos_con_accesos, 0), 2); NULL sin accesos (R40) |

#### ticketup_bi.vw_asistencia_2024

G

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_asistencia_2024 | evento | Código del evento. | text | evento.event_code |
| vw_asistencia_2024 | entidad_deportiva | Organización deportiva del evento. | text | evento.sport_organization_code |
| vw_asistencia_2024 | fecha_evento | Fecha de celebración del evento. | date | evento.fecha_evento (filtro: año 2024) |
| vw_asistencia_2024 | anio_evento | Año de celebración. | integer | EXTRACT(YEAR FROM fecha_evento) |
| vw_asistencia_2024 | numero_mes | Mes de celebración. | integer | EXTRACT(MONTH FROM fecha_evento) |
| vw_asistencia_2024 | nombre_mes | Nombre del mes en español. | text | CASE sobre EXTRACT(MONTH FROM e.fecha_evento): 'Enero'..'Diciembre' |
| vw_asistencia_2024 | asistente_dim_user | Usuario que ingresó o intentó ingresar. | text | registro_acceso.asistente_dim_user |
| vw_asistencia_2024 | resultado | Resultado del intento. | text | registro_acceso.resultado |
| vw_asistencia_2024 | origen_dato | Procedencia del intento. | text | registro_acceso.origen_dato |
| vw_asistencia_2024 | ingreso_permitido | Indicador 1/0 de ingreso permitido. | integer | CASE WHEN resultado = 'PERMITIDO' THEN 1 ELSE 0 |
| vw_asistencia_2024 | acceso_denegado | Indicador 1/0 de acceso denegado. | integer | CASE WHEN resultado = 'DENEGADO' THEN 1 ELSE 0 |

#### ticketup_bi.vw_cumplimiento_objetivos_mensuales

C

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_cumplimiento_objetivos_mensuales | periodo_id | Período AAAAMM. | integer | dim_periodo.periodo_id |
| vw_cumplimiento_objetivos_mensuales | anio | Año calendario. | smallint | dim_periodo.anio |
| vw_cumplimiento_objetivos_mensuales | numero_mes | Mes numérico. | smallint | dim_periodo.numero_mes |
| vw_cumplimiento_objetivos_mensuales | nombre_mes | Nombre del mes. | text | dim_periodo.nombre_mes |
| vw_cumplimiento_objetivos_mensuales | entidad_deportiva | Código de la entidad responsable. | text | dim_entidad_deportiva.codigo_fuente |
| vw_cumplimiento_objetivos_mensuales | objetivo_tickets | Meta de tickets del mes. | integer | fact_objetivo_mensual.objetivo_tickets |
| vw_cumplimiento_objetivos_mensuales | objetivo_monto_ars | Meta monetaria del mes, en ARS. | numeric(18,2) | fact_objetivo_mensual.objetivo_monto_ars |
| vw_cumplimiento_objetivos_mensuales | cumplimiento_estimado_analista_pct | Estimación subjetiva del analista (%). | numeric(7,2) | fact_objetivo_mensual.porcentaje_cumplimiento_estimado; R22 / V4-04 |
| vw_cumplimiento_objetivos_mensuales | tickets_vendidos | Tickets vendidos del mes. | integer | fact_venta_mensual.tickets_vendidos; NULL sin ventas (R26 / V4-08) |
| vw_cumplimiento_objetivos_mensuales | monto_vendido_ars | Monto vendido del mes, en ARS. | numeric(18,2) | fact_venta_mensual.monto_vendido_ars; NULL sin ventas |
| vw_cumplimiento_objetivos_mensuales | cumplimiento_real_tickets_pct | Cumplimiento calculado de tickets (%). 'Real' es el nombre técnico: ventas SIMULADAS. | numeric | ROUND(100 * tickets_vendidos / NULLIF(objetivo_tickets, 0), 2); R23 / V4-05 |
| vw_cumplimiento_objetivos_mensuales | cumplimiento_real_monto_pct | Cumplimiento calculado del monto (%). | numeric | ROUND(100 * monto_vendido_ars / NULLIF(objetivo_monto_ars, 0), 2); R24 / V4-06 |
| vw_cumplimiento_objetivos_mensuales | brecha_tickets | Diferencia de tickets frente a la meta (negativo = por debajo). | integer | tickets_vendidos - objetivo_tickets; R25 / V4-07 |
| vw_cumplimiento_objetivos_mensuales | brecha_monto_ars | Diferencia monetaria frente a la meta, en ARS. | numeric | monto_vendido_ars - objetivo_monto_ars; R25 / V4-07 |
| vw_cumplimiento_objetivos_mensuales | diferencia_vs_estimacion_pp | Distancia entre cumplimiento calculado y estimado, en puntos porcentuales. | numeric | cumplimiento_real_tickets_pct - porcentaje_cumplimiento_estimado; R25 / V4-07 |
| vw_cumplimiento_objetivos_mensuales | estado_datos_ventas | Disponibilidad de datos de ventas para el mes y entidad. | text | CASE WHEN venta_mensual_id IS NULL THEN 'VENTAS_NO_DISPONIBLES' ELSE 'VENTAS_DISPONIBLES'; R26 / V4-08 |
| vw_cumplimiento_objetivos_mensuales | origen_objetivo | Procedencia del objetivo. | text | fact_objetivo_mensual.origen_dato |
| vw_cumplimiento_objetivos_mensuales | origen_venta | Procedencia del resumen de ventas. | text | fact_venta_mensual.origen_dato; NULL sin ventas |

#### ticketup_bi.vw_detalle_ventas_2024

G

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_detalle_ventas_2024 | compra_id | Compra de origen. | bigint | compra.compra_id; Universo R35 |
| vw_detalle_ventas_2024 | fecha_compra | Fecha/hora de la compra. | timestamp with time zone | compra.fecha_compra |
| vw_detalle_ventas_2024 | moneda | Moneda de la compra (ARS). | character(3) | compra.moneda |
| vw_detalle_ventas_2024 | ticket_id | Ticket vendido. | text | detalle_compra.ticket_id |
| vw_detalle_ventas_2024 | monto_vendido_ars | Importe pagado del ticket, en ARS. | numeric(18,2) | detalle_compra.importe_pagado::numeric(18,2) |
| vw_detalle_ventas_2024 | evento | Código del evento. | text | evento.event_code (vía ticket → ubicacion_evento) |
| vw_detalle_ventas_2024 | tipo_evento | Tipo de evento. | text | evento.event_type |
| vw_detalle_ventas_2024 | entidad_deportiva | Organización deportiva del evento. | text | evento.sport_organization_code |
| vw_detalle_ventas_2024 | fecha_evento | Fecha de celebración del evento. | date | evento.fecha_evento |
| vw_detalle_ventas_2024 | periodo_id | Mes de celebración del evento (AAAAMM). | integer | año*100 + mes de fecha_evento |
| vw_detalle_ventas_2024 | numero_mes | Mes de celebración. | integer | EXTRACT(MONTH FROM fecha_evento) |
| vw_detalle_ventas_2024 | nombre_mes | Nombre del mes en español. | text | CASE sobre EXTRACT(MONTH FROM e.fecha_evento): 'Enero'..'Diciembre' |

#### ticketup_bi.vw_fidelizacion_detalle_2024

B

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_fidelizacion_detalle_2024 | compra_id | Compra de origen. | bigint | compra.compra_id; Universo R35 |
| vw_fidelizacion_detalle_2024 | comprador_dim_user | Usuario comprador. | text | compra.dim_user |
| vw_fidelizacion_detalle_2024 | ticket_id | Ticket comprado. | text | detalle_compra.ticket_id |
| vw_fidelizacion_detalle_2024 | evento | Código del evento. | text | evento.event_code |
| vw_fidelizacion_detalle_2024 | entidad_deportiva | Organización deportiva del evento. | text | evento.sport_organization_code |
| vw_fidelizacion_detalle_2024 | fecha_compra | Fecha/hora de la compra. | timestamp with time zone | compra.fecha_compra |
| vw_fidelizacion_detalle_2024 | fecha_evento | Fecha de celebración del evento. | date | evento.fecha_evento |
| vw_fidelizacion_detalle_2024 | numero_mes | Mes de celebración. | integer | EXTRACT(MONTH FROM fecha_evento) |
| vw_fidelizacion_detalle_2024 | nombre_mes | Nombre del mes en español. | text | CASE sobre EXTRACT(MONTH FROM e.fecha_evento): 'Enero'..'Diciembre' |
| vw_fidelizacion_detalle_2024 | moneda | Moneda de la compra (ARS). | character(3) | compra.moneda |
| vw_fidelizacion_detalle_2024 | monto_invertido_ars | Importe pagado del ticket, en ARS. | numeric(18,2) | detalle_compra.importe_pagado::numeric(18,2) |
| vw_fidelizacion_detalle_2024 | origen_compra | Procedencia de la compra. | text | compra.origen_dato |
| vw_fidelizacion_detalle_2024 | origen_detalle | Procedencia del detalle. | text | detalle_compra.origen_dato |

#### ticketup_bi.vw_fidelizacion_top10_equipo_2024

T

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_fidelizacion_top10_equipo_2024 | posicion_equipo | Posición del comprador dentro de su equipo (1 a 10). | bigint | ROW_NUMBER() OVER (PARTITION BY equipo_id ORDER BY tickets DESC, monto DESC, dim_user); R36 |
| vw_fidelizacion_top10_equipo_2024 | equipo_id | Equipo de afinidad. | text | equipo.equipo_id vía usuario_equipo |
| vw_fidelizacion_top10_equipo_2024 | nombre_equipo | Nombre del equipo. | text | equipo.nombre_equipo |
| vw_fidelizacion_top10_equipo_2024 | comprador_dim_user | Usuario comprador. | text | usuario_equipo.dim_user |
| vw_fidelizacion_top10_equipo_2024 | compras_aprobadas | Compras aprobadas del comprador. | bigint | COUNT(DISTINCT compra_id) de vw_fidelizacion_detalle_2024 |
| vw_fidelizacion_top10_equipo_2024 | tickets_comprados | Tickets adquiridos por el comprador. | bigint | COUNT(DISTINCT ticket_id) |
| vw_fidelizacion_top10_equipo_2024 | monto_invertido_ars | Monto invertido en ARS. | numeric(18,2) | SUM(monto_invertido_ars)::numeric(18,2) |

#### ticketup_bi.vw_fidelizacion_top10_global_2024

T

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_fidelizacion_top10_global_2024 | posicion | Posición en el ranking general (1 a 10). | bigint | ROW_NUMBER() OVER (ORDER BY tickets DESC, monto DESC, dim_user); R36 |
| vw_fidelizacion_top10_global_2024 | comprador_dim_user | Usuario comprador. | text | vw_fidelizacion_detalle_2024.comprador_dim_user |
| vw_fidelizacion_top10_global_2024 | compras_aprobadas | Compras aprobadas del comprador. | bigint | COUNT(DISTINCT compra_id) |
| vw_fidelizacion_top10_global_2024 | tickets_comprados | Tickets adquiridos por el comprador. | bigint | COUNT(DISTINCT ticket_id) |
| vw_fidelizacion_top10_global_2024 | monto_invertido_ars | Monto invertido en ARS. | numeric(18,2) | SUM(monto_invertido_ars)::numeric(18,2) |

#### ticketup_bi.vw_ventas_eventos_2024

G

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_ventas_eventos_2024 | evento | Código del evento. | text | evento.event_code; Universo R35 |
| vw_ventas_eventos_2024 | tipo_evento | Tipo de evento. | text | evento.event_type |
| vw_ventas_eventos_2024 | entidad_deportiva | Organización deportiva del evento. | text | evento.sport_organization_code |
| vw_ventas_eventos_2024 | fecha_evento | Fecha de celebración del evento. | date | evento.fecha_evento |
| vw_ventas_eventos_2024 | anio_evento | Año de celebración. | integer | EXTRACT(YEAR FROM fecha_evento) |
| vw_ventas_eventos_2024 | numero_mes | Mes de celebración. | integer | EXTRACT(MONTH FROM fecha_evento) |
| vw_ventas_eventos_2024 | nombre_mes | Nombre del mes en español. | text | CASE sobre EXTRACT(MONTH FROM e.fecha_evento): 'Enero'..'Diciembre' |
| vw_ventas_eventos_2024 | origen_fecha | Procedencia de la fecha del evento. | text | evento.origen_fecha |
| vw_ventas_eventos_2024 | compras_con_tickets_en_evento | Compras con al menos un ticket del evento; no sumar entre eventos. | bigint | COUNT(DISTINCT compra_id) |
| vw_ventas_eventos_2024 | tickets_vendidos | Tickets vendidos del evento. | bigint | COUNT(DISTINCT detalle_compra.ticket_id) |
| vw_ventas_eventos_2024 | monto_vendido_ars | Monto vendido del evento, en ARS. | numeric(18,2) | SUM(importe_pagado)::numeric(18,2) |

## Esquema `ticketup_dw`

Esquema estrella de detalle (script 53): dimensiones conformadas, hechos de venta por ticket y de acceso, y 2 vistas planas para Cube y Metabase.

### ticketup_dw.dim_cliente

Dimensión cliente (comprador/asistente) con su equipo de afinidad. *(Filas al 06/12/2026: 21.946)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| dim_cliente | cliente_key | Clave sustituta del cliente. | integer | PK | Único; IDENTITY BY DEFAULT (autonumérico) |
| dim_cliente | dim_user | Identificador seudónimo del usuario de origen. | text | UK | Único; Obligatorio |
| dim_cliente | equipo_afinidad | Equipo de afinidad declarado o simulado. | text | - | NULL: sin afinidad (R08); Admite NULL |
| dim_cliente | nombre_equipo | Nombre del equipo de afinidad. | text | - | NULL: sin afinidad; Admite NULL |
| dim_cliente | es_escenario_demo | TRUE si el usuario pertenece a un escenario simulado (DEMO_BI_%). | boolean | - | Obligatorio |

### ticketup_dw.dim_entidad

Dimensión entidad deportiva (club) del esquema estrella. *(Filas al 06/12/2026: 9)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| dim_entidad | entidad_key | Clave sustituta de la entidad deportiva. | integer | PK | Único; IDENTITY BY DEFAULT (autonumérico) |
| dim_entidad | codigo_entidad | Código de la organización deportiva de origen. | text | UK | Único; = evento.sport_organization_code; Obligatorio |
| dim_entidad | nombre_entidad | Nombre de demostración (de dim_entidad_deportiva) o 'Entidad <código>'. | text | - | Obligatorio |
| dim_entidad | es_escenario_demo | TRUE si la entidad solo aparece en eventos simulados (DEMO_BI_%). | boolean | - | Obligatorio |

### ticketup_dw.dim_evento

Dimensión evento con su entidad. país. fecha y escenario de origen. *(Filas al 06/12/2026: 53)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| dim_evento | evento_key | Clave sustituta del evento. | integer | PK | Único; IDENTITY BY DEFAULT (autonumérico) |
| dim_evento | event_code | Código del evento de origen. | text | UK | Único; Obligatorio |
| dim_evento | tipo_evento | Tipo de evento. | text | - | Obligatorio |
| dim_evento | entidad_key | Entidad deportiva responsable del evento. | integer | FK→dim_entidad.entidad_key | Relación con dim_entidad; Obligatorio |
| dim_evento | pais | Código del país del evento. | text | - | Obligatorio |
| dim_evento | fecha_evento_id | Fecha de celebración del evento. | integer | FK→dim_fecha.fecha_id | Relación con dim_fecha; NULL: fecha no informada en el CSV; Admite NULL |
| dim_evento | origen_fecha | Procedencia de la fecha del evento (PENDIENTE / SIMULADO). | text | - | R17; Obligatorio |
| dim_evento | escenario | Escenario de origen del evento. | text | - | CSV / VENTAS / ASISTENCIA / FIDELIDAD / STOCK (R34); Obligatorio |

### ticketup_dw.dim_fecha

Dimensión calendario diaria 2023-01-01 a 2026-12-31; conforma con ticketup_bi.dim_periodo por periodo_id. *(Filas al 06/12/2026: 1.461)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| dim_fecha | fecha_id | Clave de fecha en formato AAAAMMDD. | integer | PK | Único; R33 |
| dim_fecha | fecha | Fecha calendario. | date | UK | Único; Rango 2023-01-01 a 2026-12-31; Obligatorio |
| dim_fecha | anio | Año calendario. | smallint | - | Obligatorio |
| dim_fecha | trimestre | Trimestre del año. | smallint | - | Entre 1 y 4; Obligatorio |
| dim_fecha | numero_mes | Número del mes. | smallint | - | Entre 1 y 12; Obligatorio |
| dim_fecha | nombre_mes | Nombre del mes en español. | text | - | Obligatorio |
| dim_fecha | periodo_id | Mes en formato AAAAMM; conforma con ticketup_bi.dim_periodo. | integer | - | R33; Obligatorio |
| dim_fecha | dia_semana | Nombre del día de la semana en español. | text | - | Obligatorio |
| dim_fecha | es_fin_de_semana | Indica si la fecha cae sábado o domingo. | boolean | - | ISODOW >= 6; Obligatorio |

### ticketup_dw.dim_ubicacion

Dimensión tribuna–sector (independiente del evento). *(Filas al 06/12/2026: 185)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| dim_ubicacion | ubicacion_key | Clave sustituta de la ubicación. | integer | PK | Único; IDENTITY BY DEFAULT (autonumérico) |
| dim_ubicacion | grandstand | Tribuna. | text | UK | Único en combinación (grandstand, sector); Obligatorio |
| dim_ubicacion | sector | Sector dentro de la tribuna. | text | UK | Único en combinación (grandstand, sector); Obligatorio |

### ticketup_dw.fact_acceso

Hecho de acceso: 1 fila por intento de acceso registrado (PERMITIDO o DENEGADO). *(Filas al 06/12/2026: 23)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| fact_acceso | acceso_id | Intento de acceso de origen (grano del hecho). | bigint | PK | Único; R30 |
| fact_acceso | ticket_id | Ticket presentado (dimensión degenerada). | text | - | Obligatorio |
| fact_acceso | fecha_acceso_id | Fecha del intento de acceso (UTC). | integer | FK→dim_fecha.fecha_id | Relación con dim_fecha; R41; Obligatorio |
| fact_acceso | evento_key | Evento al que se intentó ingresar. | integer | FK→dim_evento.evento_key | Relación con dim_evento; Obligatorio |
| fact_acceso | asistente_key | Usuario que ingresó o intentó ingresar. | integer | FK→dim_cliente.cliente_key | Relación con dim_cliente; NULL: asistente no identificado; Admite NULL |
| fact_acceso | resultado | Resultado del intento (PERMITIDO / DENEGADO). | text | - | R15; Obligatorio |
| fact_acceso | origen_dato | Procedencia del intento. | text | - | R37; Obligatorio |
| fact_acceso | ingreso_permitido | Indicador 1 si el resultado fue PERMITIDO. | smallint | - | IN (0, 1); Medida aditiva (R30); Obligatorio |
| fact_acceso | acceso_denegado | Indicador 1 si el resultado fue DENEGADO. | smallint | - | IN (0, 1); Medida aditiva (R30); Obligatorio |

### ticketup_dw.fact_venta_ticket

Hecho de venta: 1 fila por ticket incluido en una compra (cualquier estado. año y moneda). *(Filas al 06/12/2026: 252)*

| Tabla | Campo | Descripción | Tipo | Clave | Regla |
|---|---|---|---|---|---|
| fact_venta_ticket | ticket_id | Ticket vendido (grano del hecho). | text | PK | Único; R29 |
| fact_venta_ticket | compra_id | Compra de origen (dimensión degenerada; contar con COUNT DISTINCT). | bigint | - | Obligatorio |
| fact_venta_ticket | fecha_compra_id | Fecha de la compra (UTC). | integer | FK→dim_fecha.fecha_id | Relación con dim_fecha; R41; Obligatorio |
| fact_venta_ticket | evento_key | Evento del ticket. | integer | FK→dim_evento.evento_key | Relación con dim_evento; Obligatorio |
| fact_venta_ticket | cliente_key | Cliente comprador. | integer | FK→dim_cliente.cliente_key | Relación con dim_cliente; Obligatorio |
| fact_venta_ticket | ubicacion_key | Tribuna y sector del ticket. | integer | FK→dim_ubicacion.ubicacion_key | Relación con dim_ubicacion; Obligatorio |
| fact_venta_ticket | estado_compra | Estado de la compra de origen. | text | - | Filtrar APROBADA para ventas (R01); Obligatorio |
| fact_venta_ticket | moneda | Moneda de la compra. | character(3) | - | ARS (R03); Obligatorio |
| fact_venta_ticket | origen_dato | Procedencia del detalle (SIMULADO / VERIFICADO). | text | - | R37; Obligatorio |
| fact_venta_ticket | cantidad | Cantidad de tickets de la fila (siempre 1). | smallint | - | = 1; R29; Default 1; Obligatorio |
| fact_venta_ticket | precio_lista | Precio de lista del ticket, en ARS. | numeric(18,2) | - | Escenario 2024 SIMULADO; Obligatorio |
| fact_venta_ticket | descuento | Descuento aplicado, en ARS. | numeric(18,2) | - | Obligatorio |
| fact_venta_ticket | importe_pagado | Importe pagado del ticket, en ARS. | numeric(18,2) | - | Escenario 2024 SIMULADO; R02; Obligatorio |

### Vistas del esquema `ticketup_dw`

#### ticketup_dw.vw_accesos_detalle

V

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_accesos_detalle | acceso_id | Intento de acceso. | bigint | fact_acceso.acceso_id |
| vw_accesos_detalle | ticket_id | Ticket presentado. | text | fact_acceso.ticket_id |
| vw_accesos_detalle | fecha_acceso | Fecha del intento. | date | dim_fecha.fecha (fecha_acceso_id) |
| vw_accesos_detalle | evento | Código del evento. | text | dim_evento.event_code |
| vw_accesos_detalle | tipo_evento | Tipo de evento. | text | dim_evento.tipo_evento |
| vw_accesos_detalle | club | Código de la entidad deportiva. | text | dim_entidad.codigo_entidad |
| vw_accesos_detalle | pais | País del evento. | text | dim_evento.pais |
| vw_accesos_detalle | fecha_evento | Fecha de celebración del evento. | date | dim_fecha.fecha (fecha_evento_id, LEFT JOIN) |
| vw_accesos_detalle | anio_evento | Año de celebración. | smallint | dim_fecha.anio del evento |
| vw_accesos_detalle | mes_evento | Mes de celebración. | smallint | dim_fecha.numero_mes del evento |
| vw_accesos_detalle | nombre_mes_evento | Nombre del mes de celebración. | text | dim_fecha.nombre_mes del evento |
| vw_accesos_detalle | escenario | Escenario de origen del evento. | text | dim_evento.escenario; R34 |
| vw_accesos_detalle | asistente | Usuario que ingresó o intentó ingresar. | text | dim_cliente.dim_user (LEFT JOIN); NULL si no identificado |
| vw_accesos_detalle | resultado | Resultado del intento. | text | fact_acceso.resultado |
| vw_accesos_detalle | origen_dato | Procedencia del dato. | text | fact_acceso.origen_dato |
| vw_accesos_detalle | ingreso_permitido | Indicador 1/0 de ingreso permitido. | smallint | fact_acceso.ingreso_permitido |
| vw_accesos_detalle | acceso_denegado | Indicador 1/0 de acceso denegado. | smallint | fact_acceso.acceso_denegado |

#### ticketup_dw.vw_ventas_detalle

V

| Vista | Campo | Descripción | Tipo | Origen/Cálculo |
|---|---|---|---|---|
| vw_ventas_detalle | ticket_id | Ticket vendido. | text | fact_venta_ticket.ticket_id |
| vw_ventas_detalle | compra_id | Compra de origen (contar con COUNT DISTINCT). | bigint | fact_venta_ticket.compra_id |
| vw_ventas_detalle | fecha_compra | Fecha de la compra. | date | dim_fecha.fecha (fecha_compra_id) |
| vw_ventas_detalle | evento | Código del evento. | text | dim_evento.event_code |
| vw_ventas_detalle | tipo_evento | Tipo de evento. | text | dim_evento.tipo_evento |
| vw_ventas_detalle | club | Código de la entidad deportiva. | text | dim_entidad.codigo_entidad |
| vw_ventas_detalle | pais | País del evento. | text | dim_evento.pais |
| vw_ventas_detalle | fecha_evento | Fecha de celebración del evento. | date | dim_fecha.fecha (fecha_evento_id, LEFT JOIN); NULL en eventos del CSV |
| vw_ventas_detalle | anio_evento | Año de celebración. | smallint | dim_fecha.anio del evento |
| vw_ventas_detalle | mes_evento | Mes de celebración. | smallint | dim_fecha.numero_mes del evento |
| vw_ventas_detalle | nombre_mes_evento | Nombre del mes de celebración. | text | dim_fecha.nombre_mes del evento |
| vw_ventas_detalle | trimestre_evento | Trimestre de celebración. | smallint | dim_fecha.trimestre del evento |
| vw_ventas_detalle | escenario | Escenario de origen del evento. | text | dim_evento.escenario; R34 |
| vw_ventas_detalle | cliente | Usuario comprador. | text | dim_cliente.dim_user |
| vw_ventas_detalle | equipo_afinidad | Equipo de afinidad del comprador. | text | dim_cliente.equipo_afinidad |
| vw_ventas_detalle | nombre_equipo | Nombre del equipo de afinidad. | text | dim_cliente.nombre_equipo |
| vw_ventas_detalle | tribuna | Tribuna del ticket. | text | dim_ubicacion.grandstand |
| vw_ventas_detalle | sector | Sector del ticket. | text | dim_ubicacion.sector |
| vw_ventas_detalle | estado_compra | Estado de la compra. | text | fact_venta_ticket.estado_compra |
| vw_ventas_detalle | moneda | Moneda (ARS). | character(3) | fact_venta_ticket.moneda |
| vw_ventas_detalle | origen_dato | Procedencia del dato. | text | fact_venta_ticket.origen_dato |
| vw_ventas_detalle | cantidad | Cantidad de tickets (1). | smallint | fact_venta_ticket.cantidad |
| vw_ventas_detalle | precio_lista | Precio de lista, en ARS. | numeric(18,2) | fact_venta_ticket.precio_lista |
| vw_ventas_detalle | descuento | Descuento, en ARS. | numeric(18,2) | fact_venta_ticket.descuento |
| vw_ventas_detalle | importe_pagado | Importe pagado, en ARS. | numeric(18,2) | fact_venta_ticket.importe_pagado |

## Catálogo de reglas de negocio

| Código | Regla | Criterio / detalle | Implementación | Objetos | Script | Antecedente |
|---|---|---|---|---|---|---|
| R01 | Ventas confirmadas | Solo cuenta como venta la compra con estado_compra = 'APROBADA' y fecha_compra dentro del año analizado. No inferir ventas del CSV escaneado. | Vista / consulta | compra; vw_ventas_eventos_2024; vw_detalle_ventas_2024; fact_venta_ticket | 20, 22, 47, 48 | V4 R01 |
| R02 | Cálculo de importe | El importe vendido es detalle_compra.importe_pagado; descuento <= precio_lista e importe_pagado <= precio_lista - descuento. mean_price no acredita pago real. | CHECK | detalle_compra | 20 | V4 R02 |
| R03 | Moneda única ARS | Los importes simulados se comparan en ARS. El script 34 reinterpretó los importes ficticios cargados en COP como ARS, SIN conversión de tipo de cambio. fact_venta_mensual solo admite ARS. | Script + CHECK | compra.moneda; pago_ticket.moneda; fact_venta_mensual.moneda | 34, 39 | V4 R03 |
| R04 | Fans únicos | COUNT(DISTINCT registro_acceso.asistente_dim_user) con resultado PERMITIDO. Asistente ≠ comprador; una persona puede asistir a varios eventos. | Vista / consulta | registro_acceso; vw_asistencia_2024; vw_actividad_mensual_2024 | 24, 25, 50_B3 | V4 R04 |
| R05 | Filtro anual por fecha de evento | Convocatoria y asistencia se filtran por evento.fecha_evento dentro del año (2024), no por updated_at. | Vista | vw_asistencia_2024; vw_actividad_mensual_2024 | 25, 27, 49_B2 | V4 R05 |
| R06 | Asistencia mensual | Agrupar por mes de celebración y contar PERMITIDOS. La media por evento difiere de la media sobre 12 meses. | Vista | vw_actividad_mensual_2024 | 27, 28, 50_B3 | V4 R06 |
| R07 | Fidelidad simulada | Ranking por cantidad de tickets aprobados; gasto ARS como desempate. No demuestra fidelidad emocional ni recurrencia multi-temporada. | Vista | vw_fidelizacion_top10_*_2024 | 30–33, 51_B3 | V4 R07 |
| R08 | Afinidad declarada | usuario_equipo registra afinidad DECLARADA o SIMULADA; no se deduce de comprar o asistir. Equipo ≠ organización deportiva. | CHECK + diseño | usuario_equipo; equipo; dim_cliente | 29 | V4 R08 |
| R09 | Ubicación única | UNIQUE(event_code, grandstand, sector): el sector solo no identifica la ubicación. | UNIQUE | ubicacion_evento | 01 | V4 R09 |
| R10 | Aforo | cupos_bloqueados + cupos_reservados + cupos_confirmados <= capacidad_total; todos >= 0. | CHECK | aforo_sector | 05 | V4 R10 |
| R11 | Localidad numerada única | UNIQUE(ubicacion_evento_id, fila, numero). No inventar asientos desde el CSV. | UNIQUE | localidad | 05 | V4 R11 |
| R12 | Vigencia de asignación | Una sola asignación vigente (vigente_hasta IS NULL) por ticket y por asiento; se conserva el historial, no se borra. | Índices únicos parciales + CHECK | asignacion_localidad (ux_asignacion_ticket_vigente, ux_asignacion_localidad_vigente); historial_relocalizacion | 05, 14 | V4 R12 |
| R13 | Validación cruzada de evento (asiento) | El asiento asignado debe pertenecer al mismo evento que el ticket. | Trigger | asignacion_localidad (tr_validar_evento_asignacion → fn_validar_evento_asignacion) | 05 | V4 R13 |
| R14 | QR único y activo | codigo_qr único; una sola credencial activa por ticket. No inferir el QR desde el ID del ticket. | UNIQUE + índice parcial | credencial_qr (uq_credencial_codigo, ux_credencial_activa_ticket) | 05 | V4 R14 |
| R15 | Control de ingreso | Se registran todos los intentos; un solo PERMITIDO por ticket; el QR debe pertenecer al ticket (FK compuesta) y el evento debe coincidir con el del ticket. | Índice parcial + FK compuesta + trigger | registro_acceso (ux_acceso_permitido_ticket, fk_acceso_qr_ticket, tr_validar_evento_acceso) | 05 | V4 R15 |
| R16 | Pago vs. compra | pago_ticket y compra son procesos separados; no hay conciliación automática entre ambos. | Diseño (límite) | pago_ticket; compra | 05, 20 | V4 R16 |
| R17 | Fecha de evento | evento.fecha_evento es distinta de ticket.updated_at. origen_fecha tiene DEFAULT 'PENDIENTE' y no tiene CHECK; los eventos del CSV no tienen fecha. | Diseño | evento; dim_evento | 20 | V4 R17 |
| R18 | Ingesta preservada | stg_scanned_tickets conserva las 13 columnas originales como TEXT; 100.000 registros verificados. | Script (COPY) + control | stg_scanned_tickets | 01, 03, 42, 52 | V4 R18 |
| R19 / V4-01 | Grano de objetivos | Una fila por periodo_id + entidad_id. | UNIQUE | fact_objetivo_mensual (uq_objetivo_periodo_entidad) | 36 | V4-01 |
| R20 / V4-02 | Grano de ventas mensuales | Una fila por periodo_id + entidad_id. | UNIQUE | fact_venta_mensual (uq_venta_periodo_entidad) | 39 | V4-02 |
| R21 / V4-03 | Meta variable en el tiempo | Los objetivos pueden variar entre meses; no sobrescribir el objetivo de otro período. objetivo_tickets y objetivo_monto_ars > 0. | CHECK + diseño | fact_objetivo_mensual | 36, 37 | V4-03 |
| R22 / V4-04 | Estimación del analista | porcentaje_cumplimiento_estimado es juicio del analista, no ratio de ventas; >= 0 sin máximo. | CHECK + diseño | fact_objetivo_mensual; vw_cumplimiento_objetivos_mensuales | 36, 37 | V4-04 |
| R23 / V4-05 | Cumplimiento por tickets | 100 * tickets_vendidos / objetivo_tickets, con NULLIF ante denominador cero. | Vista | vw_cumplimiento_objetivos_mensuales | 41 | V4-05 |
| R24 / V4-06 | Cumplimiento por importe | 100 * monto_vendido_ars / objetivo_monto_ars (ARS). | Vista | vw_cumplimiento_objetivos_mensuales | 41 | V4-06 |
| R25 / V4-07 | Brechas y diferencia | Brecha = venta - objetivo; diferencia vs. estimación = cumplimiento calculado - estimado, en puntos porcentuales. | Vista | vw_cumplimiento_objetivos_mensuales | 41 | V4-07 |
| R26 / V4-08 | Ventas ausentes | LEFT JOIN de ventas: sin fila de venta el estado es VENTAS_NO_DISPONIBLES y los KPI quedan NULL (no 0%). | Vista | vw_cumplimiento_objetivos_mensuales | 41 | V4-08 |
| R27 / V4-09 | Atribución única a club | Cada venta se imputa a una sola entidad (ENTIDAD_RESPONSABLE_UNICA) para evitar doble conteo en partidos con dos equipos. | CHECK | fact_venta_mensual.regla_atribucion | 39, 40 | V4-09 |
| R28 / V4-10 | Vistas no materializadas | Los KPI se calculan al consultar; no se guardan porcentajes derivados. | Vista | Todas las vistas de ticketup_bi y ticketup_dw | 41, 47–51, 53 | V4-10 |
| R29 | Grano de venta por ticket | fact_venta_ticket: una fila por ticket vendido (PK ticket_id) y cantidad = 1. compra_id es dimensión degenerada: contar compras con COUNT DISTINCT. | PK + CHECK | fact_venta_ticket | 53 | Nueva V6 |
| R30 | Grano de acceso | fact_acceso: una fila por intento; ingreso_permitido y acceso_denegado son indicadores 0/1 aditivos. | PK + CHECK | fact_acceso | 53 | Nueva V6 |
| R31 | DW reconstruible | ticketup_dw se recarga completo (TRUNCATE + INSERT ... SELECT desde ticketup); no se edita a mano. Conciliado por el script 54 (fact_venta_ticket = detalle_compra; fact_acceso = registro_acceso; dim_evento = evento). | Script | Esquema ticketup_dw | 53, 54 | Nueva V6 |
| R32 | Fidelidad como agregación | La fidelidad no es un hecho aparte: se obtiene agregando fact_venta_ticket por dim_cliente, para no duplicar medidas. | Diseño | fact_venta_ticket; dim_cliente | 53 | Nueva V6 |
| R33 | Calendario conformado | dim_fecha.fecha_id = AAAAMMDD y dim_fecha.periodo_id = AAAAMM, conformando con ticketup_bi.dim_periodo (periodo_id = anio*100 + numero_mes). | Script + CHECK | dim_fecha; dim_periodo | 36, 53 | Nueva V6 |
| R34 | Escenario del evento | dim_evento.escenario se deriva del prefijo de event_code: DEMO_BI_C3_FID_ → FIDELIDAD; DEMO_BI_C3_ASI_ → ASISTENCIA; DEMO_BI_C3_EVT_ → VENTAS; DEMO_BI_STOCK_ → STOCK; resto → CSV. | Script | dim_evento; vw_ventas_detalle; vw_accesos_detalle | 53 | Nueva V6 |
| R35 | Universo de ventas 2024 | Vistas de ventas y fidelización 2024: compra APROBADA, fecha_compra en 2024, moneda 'ARS' y evento celebrado en 2024. | Vista (WHERE) | vw_ventas_eventos_2024; vw_detalle_ventas_2024; vw_fidelizacion_detalle_2024 | 46_B2, 47, 48, 51_B3 | Nueva V6 |
| R36 | Ranking Top 10 | ROW_NUMBER por tickets DESC, monto ARS DESC y dim_user (desempate determinístico); se conservan las posiciones <= 10, global y por equipo de afinidad. | Vista | vw_fidelizacion_top10_global_2024; vw_fidelizacion_top10_equipo_2024 | 51_B3 | Nueva V6 |
| R37 | Procedencia del dato | Toda tabla con datos fuera del CSV marca origen_dato ∈ {SIMULADO, VERIFICADO}. Los escenarios 2024 (ventas, asistencia, fidelización), 2025 (objetivos y ventas mensuales) y el stock 2026 son SIMULADOS. | CHECK | Tablas con origen_dato / origen_afinidad | 05, 20, 29, 36, 39 | Nueva V6 |
| R38 | Usuario no atribuible | dim_user = '0' o vacío en el CSV no entra al catálogo usuario; ticket.dim_user queda NULL. | Script | stg_scanned_tickets; usuario; ticket | 02 | V4 Mapa CSV |
| R39 | Acceso de solo lectura para BI | Las herramientas BI (Metabase, Looker Studio y Cube en Docker) se conectan con el rol ticketup_dashboard_ro, con SELECT sobre los esquemas analíticos y sin acceso al esquema operacional. Cube sin Docker usa ticketup_cube (lectura y escritura solo en ticketup_cube_preagg). | GRANT | ticketup_bi; ticketup_dw | 44, 49_B4, 51_B5, 53; cube/preparar_rol_cube_local.sql | Nueva V6 |
| R40 | Promedio sin observación | En vw_actividad_mensual_2024 un mes sin accesos tiene promedio NULL (sin observación), no 0; los conteos sin datos se muestran como 0. | Vista | vw_actividad_mensual_2024 | 50_B3 | Nueva V6 |
| R41 | Fecha en UTC en el DW | fecha_compra_id y fecha_acceso_id se derivan del timestamptz convertido a UTC (AT TIME ZONE 'UTC'). | Script | fact_venta_ticket; fact_acceso | 53 | Nueva V6 |
