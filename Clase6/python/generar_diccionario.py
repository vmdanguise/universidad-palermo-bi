# -*- coding: utf-8 -*-
"""
TicketUP - TP Final - Genera el diccionario de datos en HTML (Clase5/diccionario_datos.html).
Tipo, clave y relaciones se leen del catalogo de PostgreSQL (siempre coinciden con el DDL);
descripcion y regla de negocio salen del diccionario DOC de este archivo.
Uso:  python generar_diccionario.py [uri]   (sin uri usa el PostgreSQL embebido de Clase6/.pgdata)
"""
import html
import sys
from datetime import date
from pathlib import Path

import psycopg

BASE = Path(__file__).resolve().parent.parent
DESTINO = BASE.parent / "Clase5" / "diccionario_datos.html"

# ---------------------------------------------------------------- tablas
TABLAS = {
    # ---- OLTP
    "oltp.pais": "Países donde opera TicketUP y su moneda.",
    "oltp.tipo_cambio": "Cotización mensual de cada moneda contra el dólar, para convertir montos a USD.",
    "oltp.disciplina": "Tipo de evento deportivo (fútbol, básquet, tenis).",
    "oltp.organizacion": "Clubes y torneos: clientes de TicketUP y rivales que solo aparecen como visitantes.",
    "oltp.recinto": "Estadio, arena o complejo donde se juega un evento.",
    "oltp.tribuna": "Tribuna dentro de un recinto (grandstand del CSV).",
    "oltp.sector": "Localidad dentro de una tribuna; puede ser numerada o de ubicación libre.",
    "oltp.asiento": "Butaca física de un sector numerado.",
    "oltp.temporada": "Temporada o semestre deportivo que agrupa eventos.",
    "oltp.evento": "Partido, jornada o final que se vende con TicketUP.",
    "oltp.evento_sector": "Localidad habilitada para un evento: precio y cupo (stock inicial).",
    "oltp.usuario": "Comprador registrado en la plataforma (0 = venta anónima de boletería).",
    "oltp.compra": "Transacción de compra: agrupa tickets y productos de un mismo pago.",
    "oltp.pago": "Intento de cobro de una compra (puede haber rechazos y reintentos).",
    "oltp.tipo_ticket": "Catálogo de tipos de entrada del CSV (type).",
    "oltp.ticket": "Entrada electrónica individual identificada por su código QR.",
    "oltp.ticket_escaneado": "Lectura del QR en la puerta del recinto.",
    "oltp.relocalizacion": "Historial de cambios de asiento de un ticket.",
    "oltp.producto": "Merchandising y tours de estadio que vende cada club.",
    "oltp.compra_producto": "Línea de producto dentro de una compra.",
    "oltp.objetivo_venta": "Meta mensual de tickets y monto por club, cargada por los analistas.",
    # ---- DW
    "dw.dim_fecha": "Dimensión calendario diaria (rol fecha de evento y fecha de compra).",
    "dw.dim_mes": "Dimensión reducida de dim_fecha a nivel mes; conformada por mes_key.",
    "dw.dim_organizacion": "Club / torneo con país, moneda y disciplina desnormalizados.",
    "dw.dim_evento": "Evento con organizador, rival, temporada y recinto desnormalizados.",
    "dw.dim_ubicacion": "Sector del recinto con tribuna y categoría de precio.",
    "dw.dim_cliente": "Comprador con atributos de segmentación.",
    "dw.dim_tipo_ticket": "Tipo de entrada y sus banderas de negocio.",
    "dw.dim_canal": "Canal de venta y su agrupación.",
    "dw.dim_producto": "Producto de merchandising o tour.",
    "dw.fact_ticket": "Hecho transaccional. Grano: 1 ticket vigente (venta + asistencia).",
    "dw.fact_evento": "Snapshot por evento. Grano: 1 evento (capacidad, ocupación, recaudación).",
    "dw.fact_venta_producto": "Hecho transaccional. Grano: 1 producto dentro de una compra pagada.",
    "dw.fact_objetivo_venta": "Hecho de metas. Grano: 1 club × 1 mes.",
}

# ---------------------------------------------------------------- columnas: (descripcion, regla)
DOC = {
    # pais
    "oltp.pais.country_code": ("Código ISO-3 del país (CSV country_code)", "COL, MEX"),
    "oltp.pais.country_name": ("Nombre del país (CSV)", "Único"),
    "oltp.pais.descripcion": ("Descripción de la operación en el país", "Opcional"),
    "oltp.pais.moneda": ("Moneda local ISO 4217", "COP, MXN"),
    # tipo_cambio
    "oltp.tipo_cambio.moneda": ("Moneda cotizada", "ISO 4217"),
    "oltp.tipo_cambio.anio": ("Año de la cotización", "Obligatorio"),
    "oltp.tipo_cambio.mes": ("Mes de la cotización", "Entre 1 y 12"),
    "oltp.tipo_cambio.unidades_por_usd": ("Unidades de moneda local por 1 USD", "> 0"),
    # disciplina
    "oltp.disciplina.disciplina_code": ("Código de la disciplina", "FUTBOL, BASQUET, TENIS"),
    "oltp.disciplina.nombre": ("Nombre visible de la disciplina", "Único"),
    "oltp.disciplina.es_por_equipos": ("Indica si hay club rival", "Tenis = false"),
    # organizacion
    "oltp.organizacion.sport_organization_code": ("Código del club o torneo (CSV)", "Único; RCA, ATS, SAN..."),
    "oltp.organizacion.nombre": ("Nombre del club o torneo", "Obligatorio"),
    "oltp.organizacion.ciudad": ("Ciudad sede", "Obligatorio"),
    "oltp.organizacion.country_code": ("País de la organización", "Define la moneda de sus precios"),
    "oltp.organizacion.disciplina_code": ("Disciplina que practica", "Obligatorio"),
    "oltp.organizacion.es_cliente": ("true si vende con TicketUP; false si solo es rival", "Obligatorio"),
    # recinto
    "oltp.recinto.recinto_id": ("Identificador del recinto", "Autonumérico"),
    "oltp.recinto.nombre": ("Nombre del recinto", "Único por organización"),
    "oltp.recinto.ciudad": ("Ciudad del recinto", "Obligatorio"),
    "oltp.recinto.capacidad_total": ("Aforo total del recinto", "> 0"),
    "oltp.recinto.organizacion_code": ("Organización que administra el recinto", "Obligatorio"),
    # tribuna
    "oltp.tribuna.tribuna_id": ("Identificador de la tribuna", "Autonumérico"),
    "oltp.tribuna.grandstand": ("Nombre de la tribuna (CSV grandstand)", "Único por recinto"),
    "oltp.tribuna.recinto_id": ("Recinto al que pertenece", "Obligatorio"),
    # sector
    "oltp.sector.sector_id": ("Identificador del sector", "Autonumérico"),
    "oltp.sector.sector": ("Nombre del sector (CSV sector)", "Único por tribuna"),
    "oltp.sector.es_numerado": ("true si tiene asientos asignados", "Si es true, el ticket debe tener asiento"),
    "oltp.sector.tribuna_id": ("Tribuna a la que pertenece", "Obligatorio"),
    # asiento
    "oltp.asiento.asiento_id": ("Identificador del asiento", "Autonumérico"),
    "oltp.asiento.fila": ("Fila de la butaca", "Obligatorio"),
    "oltp.asiento.numero": ("Número de butaca en la fila", "> 0; (sector, fila, número) único"),
    "oltp.asiento.sector_id": ("Sector numerado que contiene el asiento", "Obligatorio"),
    # temporada
    "oltp.temporada.temporada_id": ("Identificador de la temporada", "Autonumérico"),
    "oltp.temporada.codigo": ("Código de la temporada", "Único; ej. 2024-II"),
    "oltp.temporada.anio": ("Año de la temporada", "Obligatorio"),
    "oltp.temporada.semestre": ("Semestre", "1 o 2"),
    "oltp.temporada.fecha_desde": ("Inicio de la temporada", "Obligatorio"),
    "oltp.temporada.fecha_hasta": ("Fin de la temporada", ">= fecha_desde"),
    # evento
    "oltp.evento.event_code": ("Código del evento (CSV event_code)", "Único"),
    "oltp.evento.event_type": ("Tipo de evento del CSV", "Default 'EVENT'"),
    "oltp.evento.disciplina_code": ("Tipo de evento deportivo", "Filtro 'tipo de evento' del tablero"),
    "oltp.evento.nombre": ("Nombre comercial del evento", "Obligatorio"),
    "oltp.evento.fecha_hora": ("Fecha y hora de inicio", "Define la ventana de ingreso del QR"),
    "oltp.evento.estado": ("Estado del evento", "programado, finalizado, suspendido"),
    "oltp.evento.rama": ("Rama del torneo", "GENERAL, FEMENINO"),
    "oltp.evento.es_clasico": ("Clásico o final con precio diferencial", "Default false"),
    "oltp.evento.temporada_id": ("Temporada a la que pertenece", "Obligatorio"),
    "oltp.evento.recinto_id": ("Recinto donde se juega", "Obligatorio"),
    "oltp.evento.organizacion_code": ("Club o torneo organizador (local)", "Obligatorio"),
    "oltp.evento.rival_code": ("Club visitante", "NULL en tenis; distinto del organizador"),
    # evento_sector
    "oltp.evento_sector.event_code": ("Evento", "PK compuesta (evento, sector)"),
    "oltp.evento_sector.sector_id": ("Localidad habilitada", "PK compuesta (evento, sector)"),
    "oltp.evento_sector.precio": ("Precio de lista de la localidad", ">= 0; moneda del país del organizador"),
    "oltp.evento_sector.capacidad": ("Cupo vendible de la localidad", "> 0; disponibles = capacidad - tickets no anulados"),
    # usuario
    "oltp.usuario.dim_user": ("Identificador del usuario (CSV dim_user)", "Único; 0 = anónimo"),
    "oltp.usuario.nombre": ("Nombre", "Obligatorio"),
    "oltp.usuario.apellido": ("Apellido", "Obligatorio"),
    "oltp.usuario.documento": ("Documento de identidad", "Único; obligatorio si no es anónimo"),
    "oltp.usuario.email": ("Correo electrónico", "Único; obligatorio si no es anónimo"),
    "oltp.usuario.fecha_nacimiento": ("Fecha de nacimiento", "Opcional; base del rango etario"),
    "oltp.usuario.country_code": ("País de residencia", "Opcional"),
    "oltp.usuario.fecha_alta": ("Fecha de registro en la plataforma", "Obligatorio"),
    "oltp.usuario.es_anonimo": ("true para la venta sin usuario", "Default false"),
    # compra
    "oltp.compra.purchase_reference": ("Referencia de la compra (CSV purchase_reference)", "Único"),
    "oltp.compra.dim_user": ("Usuario que compra", "Obligatorio (0 si es boletería)"),
    "oltp.compra.fecha_compra": ("Fecha y hora de la compra", "Mes de referencia para objetivos y tipo de cambio"),
    "oltp.compra.monto_total": ("Importe total de tickets + productos", ">= 0; 0 = sin cargo"),
    "oltp.compra.canal": ("Canal de venta", "web, app, boleteria, cortesia, carga_lote"),
    # pago
    "oltp.pago.pago_id": ("Identificador del intento de pago", "Autonumérico"),
    "oltp.pago.purchase_reference": ("Compra que se cobra", "Una compra puede tener varios intentos"),
    "oltp.pago.monto": ("Importe del intento", "> 0"),
    "oltp.pago.medio": ("Medio de pago", "credito, debito, efectivo, transferencia"),
    "oltp.pago.estado": ("Resultado del cobro", "aprobado, rechazado, pendiente; compra PAGADA si Σaprobado >= monto_total"),
    "oltp.pago.fecha_pago": ("Fecha y hora del intento", "Obligatorio"),
    # tipo_ticket
    "oltp.tipo_ticket.type": ("Tipo de entrada (CSV type)", "TICKET, SUBSCRIPTION, EVENT_COURTESY, SUBSCRIPTION_COURTESY, OTHERS"),
    "oltp.tipo_ticket.descripcion": ("Descripción del tipo", "Obligatorio"),
    "oltp.tipo_ticket.es_cortesia": ("Entrada sin cargo por invitación", "Obligatorio"),
    "oltp.tipo_ticket.es_abono": ("Entrada emitida por abono de temporada", "Obligatorio"),
    "oltp.tipo_ticket.genera_ingreso": ("Cuenta como ticket vendido", "true solo TICKET y SUBSCRIPTION"),
    # ticket
    "oltp.ticket.ticket_id": ("Código QR del ticket (CSV)", "Único; 24 caracteres"),
    "oltp.ticket.purchase_reference": ("Compra que lo emitió", "Obligatorio"),
    "oltp.ticket.type": ("Tipo de entrada", "Obligatorio"),
    "oltp.ticket.event_code": ("Evento al que da acceso", "FK compuesta (evento, sector) → evento_sector"),
    "oltp.ticket.sector_id": ("Localidad del ticket", "Debe estar habilitada para el evento"),
    "oltp.ticket.asiento_id": ("Asiento vigente (después de relocalizaciones)", "NULL en sectores no numerados; un ticket vigente por (evento, asiento)"),
    "oltp.ticket.mean_price": ("Precio pagado (CSV mean_price)", ">= 0; moneda local; 0 en cortesías"),
    "oltp.ticket.estado": ("Estado del ticket", "activo, usado, anulado; anulado libera stock"),
    "oltp.ticket.updated_at": ("Última modificación (CSV updated_at)", "Obligatorio; base de la carga incremental"),
    # ticket_escaneado
    "oltp.ticket_escaneado.escaneo_id": ("Identificador de la lectura", "Autonumérico"),
    "oltp.ticket_escaneado.ticket_id": ("QR leído", "Obligatorio"),
    "oltp.ticket_escaneado.fila": ("Fila informada en la lectura", "Opcional"),
    "oltp.ticket_escaneado.numero_asiento": ("Número de asiento informado en la lectura", "Opcional"),
    "oltp.ticket_escaneado.fecha_hora_escaneo": ("Momento de la lectura", "Obligatorio"),
    "oltp.ticket_escaneado.puerta": ("Puerta de acceso", "Obligatorio"),
    "oltp.ticket_escaneado.resultado": ("Resultado de la validación", "OK, rechazado, duplicado; un solo OK por ticket = asistencia"),
    # relocalizacion
    "oltp.relocalizacion.reloc_id": ("Identificador de la relocalización", "Autonumérico"),
    "oltp.relocalizacion.ticket_id": ("Ticket reubicado", "Obligatorio"),
    "oltp.relocalizacion.asiento_anterior": ("Asiento original", "Distinto de asiento_nuevo"),
    "oltp.relocalizacion.asiento_nuevo": ("Asiento asignado", "Debe estar libre en el evento"),
    "oltp.relocalizacion.fecha": ("Fecha del cambio", "Obligatorio"),
    "oltp.relocalizacion.motivo": ("Motivo del cambio", "Opcional"),
    # producto
    "oltp.producto.producto_id": ("Identificador del producto", "Autonumérico"),
    "oltp.producto.organizacion_code": ("Club que vende el producto", "Obligatorio"),
    "oltp.producto.tipo": ("Tipo de producto", "MERCHANDISING, TOUR"),
    "oltp.producto.nombre": ("Nombre del producto", "Único por club"),
    "oltp.producto.precio_lista": ("Precio de lista", ">= 0; moneda del club"),
    "oltp.producto.activo": ("Disponible para la venta", "Default true"),
    # compra_producto
    "oltp.compra_producto.purchase_reference": ("Compra", "PK compuesta (compra, producto)"),
    "oltp.compra_producto.producto_id": ("Producto comprado", "PK compuesta (compra, producto)"),
    "oltp.compra_producto.cantidad": ("Unidades (o personas en un tour)", "> 0"),
    "oltp.compra_producto.precio_unitario": ("Precio cobrado por unidad", ">= 0"),
    # objetivo_venta
    "oltp.objetivo_venta.organizacion_code": ("Club al que se fija la meta", "PK compuesta (club, año, mes)"),
    "oltp.objetivo_venta.anio": ("Año del objetivo", "PK compuesta"),
    "oltp.objetivo_venta.mes": ("Mes del objetivo", "Entre 1 y 12"),
    "oltp.objetivo_venta.tickets_objetivo": ("Tickets a vender en el mes", ">= 0"),
    "oltp.objetivo_venta.monto_objetivo": ("Monto a vender en el mes", ">= 0; moneda del club"),
    "oltp.objetivo_venta.pct_cumplimiento_estimado": ("% de cumplimiento estimado por el analista", ">= 0; opcional"),
    "oltp.objetivo_venta.registrado_por": ("Analista que cargó la meta", "Obligatorio"),
    "oltp.objetivo_venta.fecha_registro": ("Fecha de carga", "Obligatorio"),
    "oltp.objetivo_venta.observaciones": ("Comentarios del analista", "Opcional"),

    # ================= DW
    "dw.dim_fecha.fecha_key": ("Clave de fecha", "Formato AAAAMMDD"),
    "dw.dim_fecha.fecha": ("Fecha calendario", "Único"),
    "dw.dim_fecha.anio": ("Año", "Jerarquía año > semestre > trimestre > mes > día"),
    "dw.dim_fecha.semestre": ("Semestre", "1 o 2"),
    "dw.dim_fecha.trimestre": ("Trimestre", "Entre 1 y 4"),
    "dw.dim_fecha.mes": ("Número de mes", "Entre 1 y 12"),
    "dw.dim_fecha.nombre_mes": ("Nombre del mes en español", "Ordenar por mes"),
    "dw.dim_fecha.anio_mes": ("Año-mes (AAAA-MM)", "Atributo conformado con dim_mes"),
    "dw.dim_fecha.mes_key": ("Clave del mes (AAAAMM)", "Une dim_fecha con dim_mes"),
    "dw.dim_fecha.dia": ("Día del mes", "Entre 1 y 31"),
    "dw.dim_fecha.dia_semana": ("Día de la semana ISO", "1 = lunes ... 7 = domingo"),
    "dw.dim_fecha.nombre_dia": ("Nombre del día", "Obligatorio"),
    "dw.dim_fecha.es_fin_semana": ("Sábado o domingo", "Obligatorio"),
    "dw.dim_mes.mes_key": ("Clave del mes", "Formato AAAAMM"),
    "dw.dim_mes.anio": ("Año", "Obligatorio"),
    "dw.dim_mes.semestre": ("Semestre", "1 o 2"),
    "dw.dim_mes.trimestre": ("Trimestre", "Entre 1 y 4"),
    "dw.dim_mes.mes": ("Número de mes", "Entre 1 y 12"),
    "dw.dim_mes.nombre_mes": ("Nombre del mes", "Obligatorio"),
    "dw.dim_mes.anio_mes": ("Año-mes (AAAA-MM)", "Único"),
    "dw.dim_organizacion.org_key": ("Clave subrogada de la organización", "Autonumérico"),
    "dw.dim_organizacion.codigo_org": ("Clave natural (sport_organization_code)", "Único"),
    "dw.dim_organizacion.nombre": ("Nombre del club o torneo", "Filtro 'club' del tablero"),
    "dw.dim_organizacion.ciudad": ("Ciudad sede", "Obligatorio"),
    "dw.dim_organizacion.pais": ("País (desnormalizado de pais)", "Obligatorio"),
    "dw.dim_organizacion.moneda": ("Moneda local", "COP, MXN"),
    "dw.dim_organizacion.disciplina": ("Disciplina (desnormalizada)", "Futbol, Basquet, Tenis"),
    "dw.dim_organizacion.es_cliente": ("Vende con TicketUP", "Obligatorio"),
    "dw.dim_evento.evento_key": ("Clave subrogada del evento", "Autonumérico"),
    "dw.dim_evento.codigo": ("Clave natural (event_code)", "Único"),
    "dw.dim_evento.nombre": ("Nombre del evento", "Filtro 'evento' del tablero"),
    "dw.dim_evento.disciplina": ("Tipo de evento", "Filtro 'tipo de evento' del tablero"),
    "dw.dim_evento.rama": ("Rama", "GENERAL, FEMENINO"),
    "dw.dim_evento.temporada": ("Código de temporada", "Obligatorio"),
    "dw.dim_evento.organizador": ("Nombre del organizador", "Obligatorio"),
    "dw.dim_evento.rival": ("Nombre del rival", "'No aplica' en tenis"),
    "dw.dim_evento.es_clasico": ("Clásico o final", "Obligatorio"),
    "dw.dim_evento.recinto": ("Nombre del recinto", "Obligatorio"),
    "dw.dim_evento.ciudad": ("Ciudad del recinto", "Obligatorio"),
    "dw.dim_evento.fecha_hora": ("Fecha y hora de inicio", "Obligatorio"),
    "dw.dim_evento.estado": ("Estado del evento", "programado, finalizado, suspendido"),
    "dw.dim_ubicacion.ubicacion_key": ("Clave subrogada de la ubicación", "Autonumérico"),
    "dw.dim_ubicacion.sector_id": ("Clave natural (sector_id)", "Único"),
    "dw.dim_ubicacion.recinto": ("Recinto", "Jerarquía recinto > tribuna > sector"),
    "dw.dim_ubicacion.tribuna": ("Tribuna", "Obligatorio"),
    "dw.dim_ubicacion.sector": ("Sector", "Obligatorio"),
    "dw.dim_ubicacion.categoria": ("Categoría por precio dentro del recinto", "POPULAR, PLATEA, PALCO"),
    "dw.dim_ubicacion.es_numerado": ("Sector con asiento asignado", "Obligatorio"),
    "dw.dim_cliente.cliente_key": ("Clave subrogada del cliente", "Autonumérico"),
    "dw.dim_cliente.dim_user": ("Clave natural (dim_user)", "Único; 0 = anónimo"),
    "dw.dim_cliente.nombre_completo": ("Nombre y apellido", "Obligatorio"),
    "dw.dim_cliente.pais": ("País de residencia", "'Sin dato' si falta"),
    "dw.dim_cliente.rango_etario": ("Rango de edad al 31/12/2024", "18-25, 26-35, 36-50, 51+, Sin dato"),
    "dw.dim_cliente.anio_alta": ("Año de registro", "Obligatorio"),
    "dw.dim_cliente.es_anonimo": ("Venta sin usuario", "Excluido de rankings de fans"),
    "dw.dim_tipo_ticket.tipo_key": ("Clave subrogada del tipo", "Autonumérico"),
    "dw.dim_tipo_ticket.tipo": ("Tipo de entrada", "Único"),
    "dw.dim_tipo_ticket.descripcion": ("Descripción", "Obligatorio"),
    "dw.dim_tipo_ticket.es_cortesia": ("Entrada sin cargo", "Obligatorio"),
    "dw.dim_tipo_ticket.es_abono": ("Entrada de abono", "Obligatorio"),
    "dw.dim_tipo_ticket.genera_ingreso": ("Cuenta como vendido", "Obligatorio"),
    "dw.dim_canal.canal_key": ("Clave subrogada del canal", "Autonumérico"),
    "dw.dim_canal.canal": ("Canal de venta", "Web / App / Boletería / Cortesía / Carga lote"),
    "dw.dim_canal.grupo": ("Agrupación del canal", "DIGITAL, PRESENCIAL, SIN_CARGO"),
    "dw.dim_producto.producto_key": ("Clave subrogada del producto", "Autonumérico"),
    "dw.dim_producto.producto_id": ("Clave natural (producto_id)", "Único"),
    "dw.dim_producto.nombre": ("Nombre del producto", "Obligatorio"),
    "dw.dim_producto.tipo": ("Tipo de producto", "MERCHANDISING, TOUR"),
    "dw.fact_ticket.ticket_id": ("QR del ticket (dimensión degenerada)", "Único; solo tickets no anulados"),
    "dw.fact_ticket.purchase_reference": ("Compra (dimensión degenerada)", "Obligatorio"),
    "dw.fact_ticket.fecha_evento_key": ("Fecha del evento (rol 1)", "Relación activa en Power BI"),
    "dw.fact_ticket.fecha_compra_key": ("Fecha de la compra (rol 2)", "Usada para objetivos (USERELATIONSHIP)"),
    "dw.fact_ticket.evento_key": ("Evento", "Obligatorio"),
    "dw.fact_ticket.org_key": ("Organización del evento", "Obligatorio"),
    "dw.fact_ticket.ubicacion_key": ("Sector del ticket", "Obligatorio"),
    "dw.fact_ticket.cliente_key": ("Cliente comprador", "Obligatorio"),
    "dw.fact_ticket.tipo_key": ("Tipo de entrada", "Obligatorio"),
    "dw.fact_ticket.canal_key": ("Canal de venta", "Obligatorio"),
    "dw.fact_ticket.cantidad": ("Tickets emitidos", "Siempre 1; aditiva"),
    "dw.fact_ticket.vendido": ("1 si el tipo genera ingreso", "0 o 1; aditiva"),
    "dw.fact_ticket.cortesia": ("1 si es cortesía", "0 o 1; aditiva"),
    "dw.fact_ticket.asistio": ("1 si tuvo escaneo OK", "0 o 1; aditiva"),
    "dw.fact_ticket.monto_local": ("Precio pagado en moneda local", ">= 0; sumar solo dentro de una moneda"),
    "dw.fact_ticket.monto_usd": ("Precio pagado en USD", ">= 0; TC del mes de la compra"),
    "dw.fact_evento.evento_key": ("Evento", "Único (un registro por evento)"),
    "dw.fact_evento.org_key": ("Organizador", "Obligatorio"),
    "dw.fact_evento.fecha_evento_key": ("Fecha del evento", "Obligatorio"),
    "dw.fact_evento.realizado": ("1 si el evento finalizó", "0 o 1; Σ = cantidad de eventos"),
    "dw.fact_evento.capacidad": ("Capacidad habilitada (Σ localidades)", "Aditiva"),
    "dw.fact_evento.tickets_emitidos": ("Tickets vigentes emitidos", "Aditiva"),
    "dw.fact_evento.tickets_vendidos": ("Tickets que generan ingreso", "Aditiva"),
    "dw.fact_evento.cortesias": ("Tickets de cortesía", "Aditiva"),
    "dw.fact_evento.asistentes": ("Ingresos con escaneo OK", "Aditiva"),
    "dw.fact_evento.fans_distintos": ("Clientes identificados distintos que asistieron", "NO aditiva (no sumar entre eventos)"),
    "dw.fact_evento.recaudacion_local": ("Recaudación en moneda local", "Aditiva dentro de una moneda"),
    "dw.fact_evento.recaudacion_usd": ("Recaudación en USD", "Aditiva"),
    "dw.fact_venta_producto.purchase_reference": ("Compra (dimensión degenerada)", "PK compuesta (compra, producto)"),
    "dw.fact_venta_producto.producto_key": ("Producto", "PK compuesta (compra, producto)"),
    "dw.fact_venta_producto.fecha_compra_key": ("Fecha de la compra", "Obligatorio"),
    "dw.fact_venta_producto.org_key": ("Club que vende", "Obligatorio"),
    "dw.fact_venta_producto.cliente_key": ("Cliente comprador", "Obligatorio"),
    "dw.fact_venta_producto.canal_key": ("Canal de venta", "Obligatorio"),
    "dw.fact_venta_producto.cantidad": ("Unidades vendidas", "> 0; aditiva"),
    "dw.fact_venta_producto.monto_local": ("Importe en moneda local", ">= 0; solo compras pagadas"),
    "dw.fact_venta_producto.monto_usd": ("Importe en USD", ">= 0"),
    "dw.fact_objetivo_venta.org_key": ("Club", "PK compuesta (club, mes)"),
    "dw.fact_objetivo_venta.mes_key": ("Mes del objetivo", "PK compuesta (club, mes)"),
    "dw.fact_objetivo_venta.tickets_objetivo": ("Meta de tickets", ">= 0; aditiva"),
    "dw.fact_objetivo_venta.monto_objetivo_local": ("Meta de monto en moneda local", ">= 0; aditiva dentro de una moneda"),
    "dw.fact_objetivo_venta.monto_objetivo_usd": ("Meta de monto en USD", ">= 0; TC del mes objetivo"),
    "dw.fact_objetivo_venta.pct_cumplimiento_estimado": ("Estimación del analista", "NO aditiva (promediar)"),
}

REGLAS = [
    ("Stock", "Disponibles por localidad = evento_sector.capacidad − tickets no anulados (vista v_stock_evento_sector)."),
    ("Asiento único", "Índice único parcial ux_asiento_evento (event_code, asiento_id) WHERE estado IN ('activo','usado'): un asiento no puede venderse dos veces para el mismo evento."),
    ("Localidad habilitada", "FK compuesta ticket(event_code, sector_id) → evento_sector: no se emiten tickets en sectores no habilitados para el evento."),
    ("Un ingreso por QR", "Índice único parcial ux_escaneo_ok (ticket_id) WHERE resultado = 'OK'. Asistencia = escaneos OK."),
    ("Estado de pago", "Compra PAGADA si Σ pagos aprobados ≥ monto_total; SIN_CARGO si monto_total = 0; PENDIENTE si hay pagos pendientes; si no, IMPAGA (vista v_estado_pago_compra)."),
    ("Habilitación de ingreso", "fn_validar_qr: el QR existe, el ticket no está anulado, la compra está PAGADA o SIN_CARGO, el evento no está suspendido, no tiene un ingreso OK previo y la lectura cae entre 4 h antes y 2 h después del inicio."),
    ("Relocalización", "asiento_nuevo debe estar libre en el evento (fn_asientos_libres) y ser distinto del anterior; ticket.asiento_id guarda siempre el asiento vigente."),
    ("Usuario identificado", "CHECK: si es_anonimo = false, documento y email son obligatorios."),
    ("Rival", "CHECK: rival_code distinto de organizacion_code; NULL permitido (tenis)."),
    ("Borrado", "Todas las FK son ON DELETE NO ACTION: no se puede borrar un registro padre con hijos."),
    ("Ticket vendido", "Vendido = tipo con genera_ingreso (TICKET, SUBSCRIPTION) y no anulado. Las cortesías ocupan stock pero no son ventas."),
    ("Moneda", "Montos operativos en moneda local del club; conversión a USD con tipo_cambio del mes de la compra (en objetivos, del mes objetivo)."),
    ("Carga al DW", "Los tickets anulados no entran al DW; los productos solo de compras PAGADAS. El ETL es re-ejecutable y reconcilia conteos y montos OLTP vs DW."),
    ("Cumplimiento", "% cumplimiento = Σ real / Σ objetivo en el nivel de agregación pedido (club × mes, trimestre, año). Real por fecha de compra. No se almacena: se calcula on-the-fly (v_cumplimiento_objetivo, medidas DAX)."),
    ("Medidas no aditivas", "fact_evento.fans_distintos y fact_objetivo_venta.pct_cumplimiento_estimado no se suman; montos locales solo se suman dentro de una misma moneda."),
]

VISTAS = [
    ("oltp.v_stock_evento_sector", "Vista", "Capacidad, ocupados, vendidos, sin cargo y disponibles por evento y localidad."),
    ("oltp.v_stock_evento", "Vista", "Stock total por evento."),
    ("oltp.v_estado_pago_compra", "Vista", "Estado de pago de cada compra (PAGADA / PENDIENTE / IMPAGA / SIN_CARGO)."),
    ("oltp.fn_validar_qr(qr, momento)", "Función", "¿Está pago? ¿Habilita el ingreso? Devuelve el motivo del rechazo."),
    ("oltp.fn_asientos_libres(evento, sector)", "Función", "Asientos numerados libres para venta o relocalización."),
    ("dw.v_cumplimiento_objetivo", "Vista", "Drill-across objetivo vs. real por club y mes, con % de cumplimiento."),
    ("dw.v_bi_ventas", "Vista", "Ventas a nivel ticket con todos los atributos de filtro (Metabase / Excel)."),
    ("dw.v_bi_eventos", "Vista", "Un registro por evento con asistencia, ocupación y recaudación."),
    ("dw.v_bi_fans", "Vista", "Ranking de fidelidad por club y año."),
]

SQL_COLUMNAS = """
SELECT n.nspname, c.relname, a.attname, a.attnum,
       format_type(a.atttypid, a.atttypmod) AS tipo,
       a.attnotnull, pg_get_expr(d.adbin, d.adrelid) AS defecto
FROM pg_attribute a
JOIN pg_class c ON c.oid = a.attrelid AND c.relkind = 'r'
JOIN pg_namespace n ON n.oid = c.relnamespace AND n.nspname IN ('oltp', 'dw')
LEFT JOIN pg_attrdef d ON d.adrelid = a.attrelid AND d.adnum = a.attnum
WHERE a.attnum > 0 AND NOT a.attisdropped
ORDER BY n.nspname DESC, c.oid, a.attnum
"""
SQL_RESTRICCIONES = """
SELECT n.nspname, c.relname, k.contype, k.conname,
       ARRAY(SELECT a.attname FROM unnest(k.conkey) WITH ORDINALITY u(n, o)
             JOIN pg_attribute a ON a.attrelid = k.conrelid AND a.attnum = u.n ORDER BY u.o) AS cols,
       nf.nspname || '.' || cf.relname AS ref_tabla,
       ARRAY(SELECT a.attname FROM unnest(k.confkey) WITH ORDINALITY u(n, o)
             JOIN pg_attribute a ON a.attrelid = k.confrelid AND a.attnum = u.n ORDER BY u.o) AS ref_cols
FROM pg_constraint k
JOIN pg_class c ON c.oid = k.conrelid
JOIN pg_namespace n ON n.oid = c.relnamespace AND n.nspname IN ('oltp', 'dw')
LEFT JOIN pg_class cf ON cf.oid = k.confrelid
LEFT JOIN pg_namespace nf ON nf.oid = cf.relnamespace
WHERE k.contype IN ('p', 'f', 'u')
ORDER BY n.nspname DESC, c.oid, k.contype, k.conname
"""


def tipo_legible(tipo, defecto):
    t = tipo.upper()
    if defecto and "nextval" in defecto:
        return {"INTEGER": "SERIAL", "BIGINT": "BIGSERIAL", "SMALLINT": "SMALLSERIAL"}.get(t, t)
    for a, b in [("CHARACTER VARYING", "VARCHAR"), ("CHARACTER", "CHAR"), ("TIMESTAMP WITHOUT TIME ZONE", "TIMESTAMP"),
                 ("INTEGER", "INT")]:
        t = t.replace(a, b)
    return t


def main():
    if len(sys.argv) > 1:
        uri = sys.argv[1]
    else:
        import pgserver
        uri = pgserver.get_server(BASE / ".pgdata", cleanup_mode=None).get_uri()
    with psycopg.connect(uri) as cx:
        columnas = cx.execute(SQL_COLUMNAS).fetchall()
        restr = cx.execute(SQL_RESTRICCIONES).fetchall()

    pk, uk, fk, relaciones = {}, set(), {}, []
    for esq, tab, tipo, nombre, cols, ref, ref_cols in restr:
        t = f"{esq}.{tab}"
        if tipo == "p":
            for c in cols:
                pk[(t, c)] = len(cols) > 1
        elif tipo == "u" and len(cols) == 1:
            uk.add((t, cols[0]))
        elif tipo == "f":
            for c, rc in zip(cols, ref_cols):
                fk[(t, c)] = f"{ref}.{rc}".split(".", 1)[1]
            relaciones.append((t, ", ".join(cols), ref, ", ".join(ref_cols), nombre))

    faltan = [f"{e}.{t}.{c}" for e, t, c, *_ in columnas if f"{e}.{t}.{c}" not in DOC]
    sobran = set(DOC) - {f"{e}.{t}.{c}" for e, t, c, *_ in columnas}
    if faltan or sobran:
        raise SystemExit(f"Diccionario desalineado con el DDL.\nFaltan: {faltan}\nSobran: {sorted(sobran)}")

    filas = {"oltp": [], "dw": []}
    for esq, tab, col, _, tipo, notnull, defecto in columnas:
        t = f"{esq}.{tab}"
        desc, regla = DOC[f"{t}.{col}"]
        claves = []
        if (t, col) in pk:
            claves.append("PK")
        if (t, col) in fk:
            claves.append("FK")
        if (t, col) in uk:
            claves.append("UK")
        partes = []
        if (t, col) in fk:
            partes.append(f"Relación con {fk[(t, col)].replace('.', '(', 1)})")
        if regla:
            partes.append(regla)
        if not notnull and "Opcional" not in regla and "NULL" not in regla:
            partes.append("Admite NULL")
        filas[esq].append((tab, col, desc, tipo_legible(tipo, defecto), "/".join(claves) or "-", "; ".join(partes)))

    e = html.escape

    def tabla_campos(esq):
        out, previa = [], None
        for tab, col, desc, tipo, clave, regla in filas[esq]:
            sep = ' class="nueva"' if tab != previa else ""
            previa = tab
            cls = "pk" if "PK" in clave else ("fk" if "FK" in clave else ("uk" if clave == "UK" else ""))
            out.append(f'<tr{sep} data-tabla="{tab}"><td class="tabla">{e(tab)}</td><td class="campo">{e(col)}</td>'
                       f'<td>{e(desc)}</td><td class="tipo">{e(tipo)}</td>'
                       f'<td><span class="clave {cls}">{e(clave)}</span></td><td>{e(regla)}</td></tr>')
        return "\n".join(out)

    def resumen(esq):
        out = []
        for t, d in TABLAS.items():
            if t.startswith(esq + "."):
                nombre = t.split(".", 1)[1]
                n = sum(1 for f in filas[esq] if f[0] == nombre)
                out.append(f'<tr><td class="tabla"><a href="#" data-filtro="{nombre}">{e(nombre)}</a></td>'
                           f'<td>{e(d)}</td><td class="num">{n}</td></tr>')
        return "\n".join(out)

    rel_html = "\n".join(
        f'<tr><td class="tabla">{e(o)}</td><td class="campo">{e(c)}</td><td class="card">N : 1</td>'
        f'<td class="tabla">{e(d)}</td><td class="campo">{e(rc)}</td><td class="tipo">{e(n)}</td></tr>'
        for o, c, d, rc, n in relaciones)
    reglas_html = "\n".join(f"<tr><td class='tabla'>{e(a)}</td><td>{e(b)}</td></tr>" for a, b in REGLAS)
    vistas_html = "\n".join(f"<tr><td class='campo'>{e(a)}</td><td>{e(b)}</td><td>{e(c)}</td></tr>" for a, b, c in VISTAS)
    n_oltp, n_dw = len(filas["oltp"]), len(filas["dw"])

    doc = PLANTILLA.format(
        fecha=date.today().strftime("%d/%m/%Y"), n_oltp=n_oltp, n_dw=n_dw, n_rel=len(relaciones),
        resumen_oltp=resumen("oltp"), resumen_dw=resumen("dw"),
        campos_oltp=tabla_campos("oltp"), campos_dw=tabla_campos("dw"),
        relaciones=rel_html, reglas=reglas_html, vistas=vistas_html)
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(doc, encoding="utf-8")
    print(f"OK: {n_oltp} campos OLTP, {n_dw} campos DW, {len(relaciones)} relaciones -> {DESTINO}")


ENCABEZADO = "<thead><tr><th>Tabla</th><th>Campo</th><th>Descripción</th><th>Tipo</th><th>Clave</th><th>Regla</th></tr></thead>"

PLANTILLA = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>TicketUP – Diccionario de datos</title>
<style>
  :root {{ --azul: #1F4E79; --azul2: #2E75B6; --gris: #f4f6f9; --borde: #d6dce5; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Segoe UI", Arial, sans-serif; font-size: 13px; color: #222; margin: 0; background: #fff; }}
  header {{ background: var(--azul); color: #fff; padding: 22px 32px; }}
  header h1 {{ margin: 0 0 4px; font-size: 24px; }}
  header p {{ margin: 0; opacity: .85; }}
  main {{ padding: 20px 32px 40px; max-width: 1500px; }}
  h2 {{ color: var(--azul); border-bottom: 2px solid var(--azul2); padding-bottom: 4px; margin-top: 34px; }}
  h3 {{ color: var(--azul2); margin-bottom: 6px; }}
  nav a {{ margin-right: 14px; color: var(--azul2); text-decoration: none; font-weight: 600; }}
  table {{ border-collapse: collapse; width: 100%; margin: 8px 0 18px; }}
  th {{ background: var(--azul); color: #fff; text-align: left; padding: 7px 9px; position: sticky; top: 0; z-index: 1; }}
  td {{ border-bottom: 1px solid var(--borde); padding: 5px 9px; vertical-align: top; }}
  tbody tr:nth-child(even) {{ background: var(--gris); }}
  tr.nueva td {{ border-top: 2px solid var(--azul2); }}
  td.tabla {{ font-weight: 600; color: var(--azul); white-space: nowrap; }}
  td.campo {{ font-family: Consolas, monospace; white-space: nowrap; }}
  td.tipo {{ font-family: Consolas, monospace; color: #555; white-space: nowrap; }}
  td.num, td.card {{ text-align: center; }}
  .clave {{ display: inline-block; min-width: 34px; text-align: center; border-radius: 3px; padding: 1px 5px; font-weight: 700; font-size: 11px; }}
  .pk {{ background: #fde9a9; color: #7a5b00; }}
  .fk {{ background: #d6e9fb; color: #1F4E79; }}
  .uk {{ background: #e2f0d9; color: #375623; }}
  .barra {{ position: sticky; top: 0; background: #fff; padding: 10px 0; z-index: 2; display: flex; gap: 10px; align-items: center; }}
  .barra input {{ padding: 6px 10px; width: 340px; border: 1px solid var(--borde); border-radius: 4px; }}
  .barra button {{ padding: 6px 12px; border: 1px solid var(--azul2); background: #fff; color: var(--azul2); border-radius: 4px; cursor: pointer; }}
  .nota {{ background: #eef5fc; border-left: 4px solid var(--azul2); padding: 8px 12px; margin: 10px 0; }}
  .leyenda span {{ margin-right: 12px; }}
  @media print {{ .barra, nav {{ display: none; }} th {{ position: static; }} }}
</style>
</head>
<body>
<header>
  <h1>TicketUP SA – Diccionario de datos</h1>
  <p>TP Final · Business Intelligence &amp; Analytics · PostgreSQL 16 · Modelo operacional (esquema <b>oltp</b>) y analítico (esquema <b>dw</b>) · Generado el {fecha}</p>
</header>
<main>
<nav>
  <a href="#resumen">Resumen</a><a href="#oltp">Modelo operacional</a><a href="#dw">Modelo analítico</a>
  <a href="#relaciones">Relaciones</a><a href="#reglas">Reglas de integridad</a><a href="#vistas">Vistas y funciones</a>
</nav>

<div class="nota">
  Columnas del diccionario: <b>Tabla | Campo | Descripción | Tipo | Clave | Regla</b>.
  Tipo y clave se extraen del catálogo de PostgreSQL después de ejecutar los scripts de <code>Clase6/sql</code>, por lo que coinciden con el DDL.
  <span class="leyenda"><br><span><span class="clave pk">PK</span> clave primaria</span>
  <span><span class="clave fk">FK</span> clave foránea</span><span><span class="clave uk">UK</span> clave única / natural</span>
  <span><b>-</b> atributo o medida</span></span>
</div>

<h2 id="resumen">1. Resumen de tablas</h2>
<h3>Modelo operacional – esquema oltp ({n_oltp} campos)</h3>
<table><thead><tr><th>Tabla</th><th>Significado de negocio</th><th>Campos</th></tr></thead><tbody>
{resumen_oltp}
</tbody></table>
<h3>Modelo analítico – esquema dw, constelación ({n_dw} campos)</h3>
<table><thead><tr><th>Tabla</th><th>Significado de negocio / grano</th><th>Campos</th></tr></thead><tbody>
{resumen_dw}
</tbody></table>

<div class="barra">
  <input id="buscar" type="search" placeholder="Filtrar por tabla, campo, descripción o regla...">
  <button id="limpiar">Mostrar todo</button>
</div>

<h2 id="oltp">2. Modelo operacional (OLTP)</h2>
<table class="dic">{encabezado}<tbody>
{campos_oltp}
</tbody></table>

<h2 id="dw">3. Modelo analítico (DW – constelación)</h2>
<table class="dic">{encabezado}<tbody>
{campos_dw}
</tbody></table>

<h2 id="relaciones">4. Relaciones ({n_rel} claves foráneas)</h2>
<table><thead><tr><th>Tabla hija</th><th>Campo(s)</th><th>Cardinalidad</th><th>Tabla padre</th><th>Campo(s)</th><th>Restricción</th></tr></thead><tbody>
{relaciones}
</tbody></table>

<h2 id="reglas">5. Reglas de integridad y de negocio</h2>
<table><thead><tr><th>Regla</th><th>Definición</th></tr></thead><tbody>
{reglas}
</tbody></table>

<h2 id="vistas">6. Vistas y funciones</h2>
<table><thead><tr><th>Objeto</th><th>Tipo</th><th>Propósito</th></tr></thead><tbody>
{vistas}
</tbody></table>
</main>
<script>
  const input = document.getElementById('buscar');
  const filas = document.querySelectorAll('table.dic tbody tr');
  function filtrar(txt) {{
    const q = txt.trim().toLowerCase();
    filas.forEach(tr => {{ tr.style.display = !q || tr.textContent.toLowerCase().includes(q) ? '' : 'none'; }});
  }}
  input.addEventListener('input', () => filtrar(input.value));
  document.getElementById('limpiar').addEventListener('click', () => {{ input.value = ''; filtrar(''); }});
  document.querySelectorAll('a[data-filtro]').forEach(a => a.addEventListener('click', ev => {{
    ev.preventDefault();
    const t = a.dataset.filtro;
    input.value = t;
    filas.forEach(tr => {{ tr.style.display = tr.dataset.tabla === t ? '' : 'none'; }});
    const destino = document.querySelector('tr[data-tabla="' + t + '"]');
    if (destino) destino.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  }}));
</script>
</body>
</html>
""".replace("{encabezado}", ENCABEZADO)

if __name__ == "__main__":
    main()
