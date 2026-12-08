# -*- coding: utf-8 -*-
"""Configura Metabase por API para la ENTREGA FINAL de TicketUP.

- Usa (o crea) el administrador local admin@ticketup.local.
- Conecta la base ticketup_tp con el rol de SOLO LECTURA ticketup_dashboard_ro
  (esquemas ticketup_bi y ticketup_dw; el operacional ticketup no queda expuesto).
- Crea la colección "TicketUP - Entrega final" con un tablero de 4 pestañas
  (Ventas 2024, Asistencia 2024, Fidelización 2024, Objetivos 2025) y filtros
  Período, Club, Evento, Tipo de evento y Equipo de afinidad.
- Técnicas OLAP: tabla dinámica (pivoting + roll-up con subtotales), slice/dice con
  filtros y drill-down nativo de Metabase (clic en mes -> eventos -> tickets).
Se puede correr varias veces: archiva la colección anterior y la vuelve a crear.

Uso:
    python configurar_metabase.py                 # Metabase portable / PostgreSQL embebido
    python configurar_metabase.py --docker        # docker compose (host 'postgres', puerto 5432)
    python configurar_metabase.py --docker --url http://localhost:3001   # Docker junto a la demo local
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request

MB = "http://localhost:3000"
ADMIN = {"first_name": "Admin", "last_name": "TicketUP", "email": "admin@ticketup.local",
         "password": "TicketUP-BI-2026!"}
DB_NOMBRE = "TicketUP - Entrega final (ticketup_tp)"
COLECCION = "TicketUP - Entrega final"
TABLERO = "TicketUP - Tablero BI (entrega final)"
ESQUEMAS = "ticketup_bi,ticketup_dw"
SESION = {}

ARS = {"number_style": "currency", "currency": "ARS", "currency_style": "symbol", "decimals": 0}
PCT = {"number_style": "percent", "decimals": 2}


# ---------------------------------------------------------------- API
def api(metodo, ruta, cuerpo=None):
    # Tras un corte brusco, H2 deja atrasado el contador de IDs: se reintenta.
    for _ in range(100):
        try:
            return _api(metodo, ruta, cuerpo)
        except RuntimeError as e:
            if metodo != "POST" or "PRIMARY KEY" not in str(e):
                raise
    raise RuntimeError(f"{metodo} {ruta}: contador de IDs de H2 sin recuperar")


def _api(metodo, ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(MB + ruta, data=datos, method=metodo)
    req.add_header("Content-Type", "application/json")
    if "id" in SESION:
        req.add_header("X-Metabase-Session", SESION["id"])
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            texto = r.read().decode()
            return json.loads(texto) if texto else None
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{metodo} {ruta} -> {e.code}: {e.read().decode()[:500]}") from None


def esperar_metabase(segundos=600):
    limite = time.time() + segundos
    while True:
        try:
            with urllib.request.urlopen(MB + "/api/health", timeout=5) as r:
                if b"ok" in r.read():
                    return
        except OSError:
            pass
        if time.time() > limite:
            raise RuntimeError(f"Metabase no respondió en {MB}/api/health")
        time.sleep(5)


def iniciar_sesion():
    props = api("GET", "/api/session/properties")
    if props.get("setup-token") and not props.get("has-user-setup"):
        print("Creando usuario administrador...")
        r = api("POST", "/api/setup", {
            "token": props["setup-token"], "user": {**ADMIN, "site_name": "TicketUP BI"},
            "prefs": {"site_name": "TicketUP BI", "site_locale": "es", "allow_tracking": False}})
        SESION["id"] = r["id"]
    else:
        SESION["id"] = api("POST", "/api/session",
                           {"username": ADMIN["email"], "password": ADMIN["password"]})["id"]


def base_de_datos(docker):
    detalles = {
        "host": "postgres" if docker else "127.0.0.1", "port": 5432 if docker else 55432,
        "dbname": "ticketup_tp", "user": "ticketup_dashboard_ro", "password": "TicketUP-RO-Demo-2026",
        "ssl": False, "schema-filters-type": "inclusion", "schema-filters-patterns": ESQUEMAS}
    existentes = api("GET", "/api/database")
    existentes = existentes.get("data", existentes) if isinstance(existentes, dict) else existentes
    db = next((d for d in existentes if d["name"] == DB_NOMBRE), None)
    if db is None:
        print("Conectando PostgreSQL (ticketup_tp, rol de solo lectura)...")
        db = api("POST", "/api/database", {"engine": "postgres", "name": DB_NOMBRE, "details": detalles,
                                           "is_full_sync": True, "auto_run_queries": True})
    else:
        api("PUT", f"/api/database/{db['id']}", {"details": detalles})
        api("POST", f"/api/database/{db['id']}/sync_schema")
    necesarias = {"vw_ventas_eventos_2024", "vw_detalle_ventas_2024", "vw_asistencia_2024",
                  "vw_actividad_mensual_2024", "vw_fidelizacion_top10_global_2024",
                  "vw_fidelizacion_top10_equipo_2024", "vw_cumplimiento_objetivos_mensuales",
                  "vw_ventas_detalle"}
    for _ in range(120):
        meta = api("GET", f"/api/database/{db['id']}/metadata")
        tablas = {t["name"]: t for t in meta["tables"]}
        if necesarias <= tablas.keys() and all(tablas[n]["fields"] for n in necesarias):
            return db["id"], tablas
        time.sleep(2)
    raise RuntimeError("Metabase no terminó de sincronizar las vistas")


# ---------------------------------------------------------------- consultas
class Modelo:
    def __init__(self, db_id, tablas):
        self.db, self.tablas = db_id, tablas

    def campo(self, tabla, columna, **opciones):
        f = next((f for f in self.tablas[tabla]["fields"] if f["name"] == columna), None)
        if f is None:
            raise KeyError(f"{tabla}.{columna} no existe en Metabase")
        return ["field", f["id"], opciones or None]

    def consulta(self, tabla, **q):
        return {"type": "query", "database": self.db,
                "query": {"source-table": self.tablas[tabla]["id"], **q}}


def agg(expresion, nombre, titulo):
    return ["aggregation-options", expresion, {"name": nombre, "display-name": titulo}]


def fmt(**columnas):
    return {"column_settings": {json.dumps(["name", c]): o for c, o in columnas.items()}}


def definir_preguntas(m):
    """{clave: (definición de la pregunta, {parámetro: (tabla, columna)})}."""
    c = m.campo
    DV, EV, AS, AM = ("vw_detalle_ventas_2024", "vw_ventas_eventos_2024", "vw_asistencia_2024",
                      "vw_actividad_mensual_2024")
    TG, TE, CO = ("vw_fidelizacion_top10_global_2024", "vw_fidelizacion_top10_equipo_2024",
                  "vw_cumplimiento_objetivos_mensuales")
    f_dv = {"periodo": (DV, "fecha_evento"), "club": (DV, "entidad_deportiva"),
            "evento": (DV, "evento"), "tipo": (DV, "tipo_evento")}
    f_ev = {"periodo": (EV, "fecha_evento"), "club": (EV, "entidad_deportiva"),
            "evento": (EV, "evento"), "tipo": (EV, "tipo_evento")}
    f_as = {"periodo": (AS, "fecha_evento"), "club": (AS, "entidad_deportiva"), "evento": (AS, "evento")}
    permitido = ["=", c(AS, "ingreso_permitido"), 1]
    mes_ev = lambda t: c(t, "fecha_evento", **{"temporal-unit": "month"})  # noqa: E731

    def p(nombre, display, query, filtros, viz=None, descripcion=None):
        return {"name": nombre, "display": display, "dataset_query": query,
                "visualization_settings": viz or {}, "description": descripcion}, filtros

    return {
        # ------------------------------------------------ Ventas 2024 (pregunta 1)
        "v_compras": p("Compras aprobadas 2024", "scalar",
                       m.consulta(DV, aggregation=[agg(["distinct", c(DV, "compra_id")], "compras", "Compras")]),
                       f_dv, descripcion="COUNT DISTINCT compra_id: una compra puede abarcar varios tickets."),
        "v_tickets": p("Tickets vendidos 2024", "scalar",
                       m.consulta(DV, aggregation=[agg(["count"], "tickets", "Tickets")]), f_dv),
        "v_monto": p("Monto vendido 2024 (ARS)", "scalar",
                     m.consulta(DV, aggregation=[agg(["sum", c(DV, "monto_vendido_ars")], "monto", "Monto ARS")]),
                     f_dv, fmt(monto=ARS)),
        "v_eventos": p("Eventos con ventas 2024", "scalar",
                       m.consulta(DV, aggregation=[agg(["distinct", c(DV, "evento")], "eventos", "Eventos")]), f_dv),
        "v_ranking": p("¿Qué eventos vendieron más tickets en 2024?", "row",
                       m.consulta(EV, aggregation=[agg(["sum", c(EV, "tickets_vendidos")], "tickets", "Tickets")],
                                  breakout=[c(EV, "evento")], **{"order-by": [["desc", ["aggregation", 0]]]},
                                  limit=10),
                       f_ev, {"graph.show_values": True},
                       "Grano evento (vw_ventas_eventos_2024). Universo: compra APROBADA 2024, ARS, evento 2024."),
        "v_mes_club": p("Monto vendido por mes del evento y club (clic para drill-down)", "bar",
                        m.consulta(DV, aggregation=[agg(["sum", c(DV, "monto_vendido_ars")], "monto", "Monto ARS")],
                                   breakout=[mes_ev(DV), c(DV, "entidad_deportiva")]),
                        f_dv, {"stackable.stack_type": "stacked", **fmt(monto=ARS)},
                        "Drill-down: clic en una barra -> 'Ver estos registros' o desglosar por evento."),
        "v_pivot": p("Cubo: mes del evento × club (pivot con subtotales)", "pivot",
                     m.consulta(DV, aggregation=[agg(["count"], "tickets", "Tickets"),
                                                 agg(["sum", c(DV, "monto_vendido_ars")], "monto", "Monto ARS")],
                                breakout=[mes_ev(DV), c(DV, "entidad_deportiva")]),
                     f_dv, {"pivot_table.column_split": {"rows": ["fecha_evento"], "columns": ["entidad_deportiva"],
                                                         "values": ["tickets", "monto"]}, **fmt(monto=ARS)},
                     "Pivoting: el club se rota a columnas. Roll-up: totales por mes, por club y total general."),
        # ------------------------------------------------ Asistencia 2024 (preguntas 2 y 3)
        "a_ingresos": p("Ingresos permitidos 2024", "scalar",
                        m.consulta(AS, aggregation=[agg(["sum", c(AS, "ingreso_permitido")], "ingresos", "Ingresos")]),
                        f_as),
        "a_denegados": p("Accesos denegados 2024", "scalar",
                         m.consulta(AS, aggregation=[agg(["sum", c(AS, "acceso_denegado")], "denegados", "Denegados")]),
                         f_as),
        "a_unicos": p("Fans únicos con ingreso 2024", "scalar",
                      m.consulta(AS, filter=permitido,
                                 aggregation=[agg(["distinct", c(AS, "asistente_dim_user")], "fans", "Fans únicos")]),
                      f_as, descripcion="COUNT DISTINCT asistente con ingreso PERMITIDO. No se suma entre clubes."),
        "a_club": p("¿Qué club convocó más fans en 2024?", "bar",
                    m.consulta(AS, filter=permitido,
                               aggregation=[agg(["distinct", c(AS, "asistente_dim_user")], "fans", "Fans únicos"),
                                            agg(["sum", c(AS, "ingreso_permitido")], "ingresos", "Ingresos")],
                               breakout=[c(AS, "entidad_deportiva")],
                               **{"order-by": [["desc", ["aggregation", 1]]]}),
                    f_as, {"graph.show_values": True}),
        "a_media": p("Asistencia media por evento, por mes", "line",
                     m.consulta(AS, filter=permitido, aggregation=[
                         agg(["/", ["sum", c(AS, "ingreso_permitido")], ["distinct", c(AS, "evento")]],
                             "media", "Ingresos por evento")],
                         breakout=[mes_ev(AS)]),
                     f_as, {"graph.show_values": True},
                     "Ingresos permitidos / eventos con accesos en el mes. Media anual: 19 / 6 = 3,17."),
        "a_eventos_mes": p("Eventos organizados por mes 2024 (escenarios simulados)", "bar",
                           m.consulta(AM, fields=[c(AM, "periodo_id"), c(AM, "nombre_mes"),
                                                  c(AM, "eventos_organizados"), c(AM, "eventos_con_accesos"),
                                                  c(AM, "promedio_ingresos_por_evento_con_accesos")],
                                      **{"order-by": [["asc", c(AM, "periodo_id")]]}),
                           {}, {"graph.dimensions": ["nombre_mes"],
                                "graph.metrics": ["eventos_organizados", "eventos_con_accesos"],
                                "graph.show_values": True},
                           "vw_actividad_mensual_2024: 12 meses; los meses sin accesos tienen promedio NULL."),
        # ------------------------------------------------ Fidelización 2024 (pregunta 4)
        "f_global": p("Top 10 compradores de la ticketera 2024", "table",
                      m.consulta(TG, **{"order-by": [["asc", c(TG, "posicion")]]}),
                      {}, fmt(monto_invertido_ars=ARS),
                      "Orden: tickets DESC, monto DESC, comprador ASC (ROW_NUMBER)."),
        "f_equipo": p("Top 10 compradores por equipo de afinidad 2024", "table",
                      m.consulta(TE, **{"order-by": [["asc", c(TE, "nombre_equipo")],
                                                     ["asc", c(TE, "posicion_equipo")]]}),
                      {"equipo": (TE, "nombre_equipo")}, fmt(monto_invertido_ars=ARS),
                      "Slice: el filtro 'Equipo de afinidad' recorta el cubo a un solo equipo."),
        "f_monto_equipo": p("Monto invertido por el Top 10 de cada equipo", "bar",
                            m.consulta(TE, aggregation=[agg(["sum", c(TE, "monto_invertido_ars")], "monto", "Monto ARS"),
                                                        agg(["sum", c(TE, "tickets_comprados")], "tickets", "Tickets")],
                                       breakout=[c(TE, "nombre_equipo")]),
                            {"equipo": (TE, "nombre_equipo")}, {"graph.show_values": True, **fmt(monto=ARS)}),
        # ------------------------------------------------ Objetivos 2025 (clase 4)
        "o_tickets": p("% Cumplimiento tickets (ene-mar 2025)", "scalar",
                       m.consulta(CO, aggregation=[agg(["/", ["sum", c(CO, "tickets_vendidos")],
                                                        ["sum", c(CO, "objetivo_tickets")]], "cumpl", "% Cumplimiento")]),
                       {"club": (CO, "entidad_deportiva")}, fmt(cumpl=PCT),
                       "Suma de ventas / suma de objetivos. No se promedian porcentajes (KPI no aditivo)."),
        "o_monto": p("% Cumplimiento monto (ene-mar 2025)", "scalar",
                     m.consulta(CO, aggregation=[agg(["/", ["sum", c(CO, "monto_vendido_ars")],
                                                      ["sum", c(CO, "objetivo_monto_ars")]], "cumpl", "% Cumplimiento")]),
                     {"club": (CO, "entidad_deportiva")}, fmt(cumpl=PCT)),
        "o_club_mes": p("Objetivo vs. venta de tickets por período (filtrar por club)", "bar",
                        m.consulta(CO, aggregation=[agg(["sum", c(CO, "objetivo_tickets")], "objetivo", "Objetivo"),
                                                    agg(["sum", c(CO, "tickets_vendidos")], "ventas", "Vendidos")],
                                   breakout=[c(CO, "nombre_mes"), c(CO, "periodo_id")],
                                   **{"order-by": [["asc", c(CO, "periodo_id")]]}),
                        {"club": (CO, "entidad_deportiva")},
                        {"graph.dimensions": ["nombre_mes"], "graph.metrics": ["objetivo", "ventas"],
                         "graph.x_axis.axis_enabled": True, "graph.show_values": True},
                        "Slice: con el filtro Club se compara el objetivo y la venta de un solo club."),
        "o_matriz": p("Matriz de cumplimiento por período y club (semáforo)", "table",
                      m.consulta(CO, fields=[c(CO, "nombre_mes"), c(CO, "entidad_deportiva"),
                                             c(CO, "objetivo_tickets"), c(CO, "tickets_vendidos"),
                                             c(CO, "cumplimiento_real_tickets_pct"), c(CO, "objetivo_monto_ars"),
                                             c(CO, "monto_vendido_ars"), c(CO, "cumplimiento_real_monto_pct"),
                                             c(CO, "cumplimiento_estimado_analista_pct"),
                                             c(CO, "diferencia_vs_estimacion_pp")],
                                 **{"order-by": [["asc", c(CO, "periodo_id")], ["asc", c(CO, "entidad_deportiva")]]}),
                      {"club": (CO, "entidad_deportiva")},
                      {**fmt(objetivo_monto_ars=ARS, monto_vendido_ars=ARS),
                       "table.column_formatting": [
                           {"columns": ["cumplimiento_real_tickets_pct", "cumplimiento_real_monto_pct"],
                            "type": "single", "operator": ">=", "value": 100, "color": "#84BB4C", "highlight_row": False},
                           {"columns": ["cumplimiento_real_tickets_pct", "cumplimiento_real_monto_pct"],
                            "type": "single", "operator": "<", "value": 90, "color": "#ED6E6E", "highlight_row": False},
                           {"columns": ["cumplimiento_real_tickets_pct", "cumplimiento_real_monto_pct"],
                            "type": "single", "operator": "<", "value": 100, "color": "#F9CF48", "highlight_row": False}]},
                      "Semáforo: verde >= 100 %, amarillo 90-100 %, rojo < 90 %. Vista on-the-fly (no materializada)."),
    }


# (pestaña, clave, columna, fila, ancho, alto) en grilla de 24 columnas
DISENO = [
    ("Ventas 2024", "v_compras", 0, 0, 6, 3), ("Ventas 2024", "v_tickets", 6, 0, 6, 3),
    ("Ventas 2024", "v_monto", 12, 0, 6, 3), ("Ventas 2024", "v_eventos", 18, 0, 6, 3),
    ("Ventas 2024", "v_ranking", 0, 3, 12, 8), ("Ventas 2024", "v_mes_club", 12, 3, 12, 8),
    ("Ventas 2024", "v_pivot", 0, 11, 24, 8),
    ("Asistencia 2024", "a_ingresos", 0, 0, 8, 3), ("Asistencia 2024", "a_denegados", 8, 0, 8, 3),
    ("Asistencia 2024", "a_unicos", 16, 0, 8, 3), ("Asistencia 2024", "a_club", 0, 3, 12, 7),
    ("Asistencia 2024", "a_media", 12, 3, 12, 7), ("Asistencia 2024", "a_eventos_mes", 0, 10, 24, 7),
    ("Fidelización 2024", "f_global", 0, 0, 12, 9), ("Fidelización 2024", "f_monto_equipo", 12, 0, 12, 9),
    ("Fidelización 2024", "f_equipo", 0, 9, 24, 12),
    ("Objetivos 2025", "o_tickets", 0, 0, 12, 3), ("Objetivos 2025", "o_monto", 12, 0, 12, 3),
    ("Objetivos 2025", "o_club_mes", 0, 3, 24, 7), ("Objetivos 2025", "o_matriz", 0, 10, 24, 8),
]
PARAMETROS = [
    {"id": "periodo", "name": "Período (fecha del evento)", "slug": "periodo", "type": "date/all-options",
     "sectionId": "date"},
    {"id": "club", "name": "Club", "slug": "club", "type": "string/=", "sectionId": "string"},
    {"id": "evento", "name": "Evento", "slug": "evento", "type": "string/=", "sectionId": "string"},
    {"id": "tipo", "name": "Tipo de evento", "slug": "tipo_evento", "type": "string/=", "sectionId": "string"},
    {"id": "equipo", "name": "Equipo de afinidad", "slug": "equipo", "type": "string/=", "sectionId": "string"},
]


def main():
    global MB
    ap = argparse.ArgumentParser()
    ap.add_argument("--docker", action="store_true", help="Metabase y PostgreSQL en docker compose")
    ap.add_argument("--url", default=MB, help="URL de Metabase (p. ej. http://localhost:3001)")
    ap.add_argument("--url-publica", help="URL para el navegador, si difiere de --url (p. ej. dentro de compose)")
    ap.add_argument("--si-no-existe", action="store_true", help="no rehacer el tablero si ya existe")
    args = ap.parse_args()
    MB = args.url.rstrip("/")
    publica = (args.url_publica or MB).rstrip("/")
    esperar_metabase()

    iniciar_sesion()
    if args.si_no_existe:
        existente = next((d for d in api("GET", "/api/dashboard")
                          if d.get("name") == TABLERO and not d.get("archived")), None)
        if existente:
            print(f"El tablero ya existe: {publica}/dashboard/{existente['id']}  (no se rehace)")
            print(f"Usuario: {ADMIN['email']}  Clave: {ADMIN['password']}")
            guardar_url(args.docker, f"{publica}/dashboard/{existente['id']}")
            return
    db_id, tablas = base_de_datos(args.docker)
    m = Modelo(db_id, tablas)

    for col in api("GET", "/api/collection"):
        if col.get("name") == COLECCION and not col.get("archived"):
            api("PUT", f"/api/collection/{col['id']}", {"archived": True})
    coleccion = api("POST", "/api/collection", {
        "name": COLECCION, "color": "#509EE3",
        "description": "TP Final BI - vistas ticketup_bi y estrella ticketup_dw (datos 2024 SIMULADOS)"})["id"]

    preguntas, ids = definir_preguntas(m), {}
    for clave, (definicion, _) in preguntas.items():
        ids[clave] = api("POST", "/api/card", {**definicion, "collection_id": coleccion})["id"]
        print(f"  pregunta: {definicion['name']}")

    tablero = api("POST", "/api/dashboard", {
        "name": TABLERO, "collection_id": coleccion,
        "description": "Ventas, asistencia y fidelización 2024 (escenarios SIMULADOS) y cumplimiento de "
                       "objetivos ene-mar 2025. Fuente: PostgreSQL ticketup_tp, rol ticketup_dashboard_ro."})["id"]
    pestanas = list(dict.fromkeys(d[0] for d in DISENO))
    id_pestana = {nombre: -(i + 1) for i, nombre in enumerate(pestanas)}
    tarjetas = []
    for i, (pestana, clave, col, fila, ancho, alto) in enumerate(DISENO):
        _, filtros = preguntas[clave]
        tarjetas.append({
            "id": -(i + 1), "card_id": ids[clave], "dashboard_tab_id": id_pestana[pestana],
            "col": col, "row": fila, "size_x": ancho, "size_y": alto, "visualization_settings": {},
            "parameter_mappings": [{"parameter_id": par, "card_id": ids[clave],
                                    "target": ["dimension", m.campo(t, columna)]}
                                   for par, (t, columna) in filtros.items()]})
    api("PUT", f"/api/dashboard/{tablero}", {
        "parameters": PARAMETROS, "dashcards": tarjetas, "width": "full",
        "tabs": [{"id": id_pestana[n], "name": n} for n in pestanas]})

    print("\nControl de resultados:")
    errores = 0
    for clave, cid in ids.items():
        r = api("POST", f"/api/card/{cid}/query")
        if r.get("status") != "completed":
            errores += 1
            print(f"  ERROR {clave}: {r.get('error')}")
            continue
        filas = r["data"]["rows"]
        print(f"  {clave:15} {len(filas):4} filas  primera: {filas[0] if filas else '-'}")
    print(f"\nListo: {publica}/dashboard/{tablero}")
    print(f"Usuario: {ADMIN['email']}  Clave: {ADMIN['password']}")
    guardar_url(args.docker, f"{publica}/dashboard/{tablero}")
    sys.exit(1 if errores else 0)


def guardar_url(docker, url):
    nombre = "tablero_url_docker.txt" if docker else "tablero_url.txt"
    with open(__file__.replace("configurar_metabase.py", nombre), "w", encoding="utf-8") as f:
        f.write(url + "\n")


if __name__ == "__main__":
    main()
