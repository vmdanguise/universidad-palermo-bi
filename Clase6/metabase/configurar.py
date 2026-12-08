# -*- coding: utf-8 -*-
"""Configura Metabase por API para el TP TicketUP.

Crea el usuario administrador (primera vez), conecta el esquema dw de
PostgreSQL, y arma la coleccion "TicketUP" con preguntas y un tablero de
4 pestanas con filtros de periodo, club y tipo de evento.
Se puede correr varias veces: archiva la coleccion anterior y la recrea.
Uso:  python configurar.py   (con iniciar.ps1 ya ejecutado)
"""
import json
import time
import urllib.error
import urllib.request

MB = "http://localhost:3000"
ADMIN = {"first_name": "Admin", "last_name": "TicketUP", "email": "admin@ticketup.local",
         "password": "TicketUP-BI-2026!"}
PG = {"host": "127.0.0.1", "port": 55432, "dbname": "postgres", "user": "postgres", "password": "",
      "ssl": False, "schema-filters-type": "inclusion", "schema-filters-patterns": "dw"}
DB_NOMBRE = "TicketUP DW"
SESION = {}


def api(metodo, ruta, cuerpo=None):
    # Si Metabase se corto de golpe, H2 queda con el contador de IDs atrasado:
    # cada INSERT fallido lo adelanta, asi que se reintenta hasta pasar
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
        with urllib.request.urlopen(req, timeout=120) as r:
            texto = r.read().decode()
            return json.loads(texto) if texto else None
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{metodo} {ruta} -> {e.code}: {e.read().decode()[:500]}") from None


# ---------------------------------------------------------------- acceso
def iniciar_sesion():
    token = api("GET", "/api/session/properties").get("setup-token")
    if token and not api("GET", "/api/session/properties").get("has-user-setup"):
        print("Creando usuario administrador...")
        r = api("POST", "/api/setup", {
            "token": token, "user": {**ADMIN, "site_name": "TicketUP BI"},
            "prefs": {"site_name": "TicketUP BI", "site_locale": "es", "allow_tracking": False}})
        SESION["id"] = r["id"]
    else:
        SESION["id"] = api("POST", "/api/session",
                           {"username": ADMIN["email"], "password": ADMIN["password"]})["id"]


def base_de_datos():
    existentes = api("GET", "/api/database")
    existentes = existentes.get("data", existentes) if isinstance(existentes, dict) else existentes
    db = next((d for d in existentes if d["name"] == DB_NOMBRE), None)
    if db is None:
        print("Conectando PostgreSQL (esquema dw)...")
        db = api("POST", "/api/database", {"engine": "postgres", "name": DB_NOMBRE, "details": PG,
                                           "is_full_sync": True, "auto_run_queries": True})
    else:
        api("POST", f"/api/database/{db['id']}/sync_schema")
    necesarias = {"v_bi_ventas", "v_bi_eventos", "v_bi_fans", "v_bi_objetivos"}
    for _ in range(90):
        meta = api("GET", f"/api/database/{db['id']}/metadata")
        tablas = {t["name"]: t for t in meta["tables"] if t.get("schema") == "dw"}
        if necesarias <= tablas.keys() and all(tablas[n]["fields"] for n in necesarias):
            return db["id"], tablas
        time.sleep(2)
    raise RuntimeError("Metabase no termino de sincronizar el esquema dw")


# ---------------------------------------------------------------- consultas
class Modelo:
    def __init__(self, db_id, tablas):
        self.db, self.tablas = db_id, tablas

    def tabla(self, nombre):
        return self.tablas[nombre]["id"]

    def campo(self, tabla, columna, **opciones):
        f = next(f for f in self.tablas[tabla]["fields"] if f["name"] == columna)
        return ["field", f["id"], opciones or None]

    def es_booleano(self, tabla, columna):
        f = next(f for f in self.tablas[tabla]["fields"] if f["name"] == columna)
        return f["base_type"] == "type/Boolean"

    def consulta(self, tabla, **q):
        return {"type": "query", "database": self.db, "query": {"source-table": self.tabla(tabla), **q}}


def nombrada(expresion, nombre, titulo):
    return ["aggregation-options", expresion, {"name": nombre, "display-name": titulo}]


def formato(columna, **opciones):
    return {"column_settings": {json.dumps(["name", columna]): opciones}}


def definir_preguntas(m):
    """Devuelve {clave: (definicion de la pregunta, {filtro: (tabla, columna)})}."""
    V, E, F, O = "v_bi_ventas", "v_bi_eventos", "v_bi_fans", "v_bi_objetivos"
    c = m.campo
    realizado = ["=", c(E, "realizado"), True if m.es_booleano(E, "realizado") else 1]
    filtros_v = {"periodo": (V, "fecha_evento"), "club": (V, "club"), "tipo": (V, "tipo_evento")}
    filtros_e = {"periodo": (E, "fecha"), "club": (E, "club"), "tipo": (E, "tipo_evento")}
    filtros_o = {"periodo": (O, "mes_inicio"), "club": (O, "club"), "tipo": (O, "tipo_evento")}
    pct = {"number_style": "percent", "decimals": 1}
    usd = {"number_style": "currency", "currency": "USD", "currency_style": "symbol", "decimals": 0}

    def p(nombre, display, query, filtros, viz=None, descripcion=None):
        return {"name": nombre, "display": display, "dataset_query": query,
                "visualization_settings": viz or {}, "description": descripcion}, filtros

    return {
        # ---- Resumen
        "kpi_tickets": p("Tickets vendidos", "scalar",
                         m.consulta(V, aggregation=[nombrada(["sum", c(V, "vendido")], "vendidos", "Tickets vendidos")]),
                         filtros_v, descripcion="Tickets pagos (excluye cortesias). Fecha del evento."),
        "kpi_usd": p("Recaudacion USD", "scalar",
                     m.consulta(V, aggregation=[nombrada(["sum", c(V, "monto_usd")], "usd", "Recaudacion USD")]),
                     filtros_v, formato("usd", **usd)),
        "kpi_asistentes": p("Asistentes", "scalar",
                            m.consulta(V, aggregation=[nombrada(["sum", c(V, "asistio")], "asistentes", "Asistentes")]),
                            filtros_v, descripcion="Tickets con ingreso validado (QR escaneado)."),
        "kpi_ocupacion": p("% Ocupacion", "scalar",
                           m.consulta(E, filter=realizado, aggregation=[nombrada(
                               ["/", ["sum", c(E, "asistentes")], ["sum", c(E, "capacidad")]], "ocupacion", "% Ocupacion")]),
                           filtros_e, formato("ocupacion", **pct), "Sum(asistentes) / Sum(capacidad), eventos realizados."),
        "kpi_cumplimiento": p("% Cumplimiento objetivo (monto)", "scalar",
                              m.consulta(O, aggregation=[nombrada(
                                  ["/", ["sum", c(O, "monto_real_usd")], ["sum", c(O, "monto_objetivo_usd")]],
                                  "cumplimiento", "% Cumplimiento")]),
                              filtros_o, formato("cumplimiento", **pct),
                              "Sum(real) / Sum(objetivo): KPI no aditivo, no se promedian los porcentajes."),
        "linea_objetivo": p("Recaudacion real vs. objetivo por mes (USD)", "line",
                            m.consulta(O, aggregation=[
                                nombrada(["sum", c(O, "monto_real_usd")], "real", "Real USD"),
                                nombrada(["sum", c(O, "monto_objetivo_usd")], "objetivo", "Objetivo USD")],
                                breakout=[c(O, "mes_inicio", **{"temporal-unit": "month"})]),
                            filtros_o, {"graph.dimensions": ["mes_inicio"], "graph.metrics": ["real", "objetivo"],
                                        "series_settings": {"objetivo": {"line.style": "dashed"}}}),
        # ---- Ventas y eventos
        "top_eventos": p("Top 10 eventos por tickets vendidos", "row",
                         m.consulta(V, aggregation=[nombrada(["sum", c(V, "vendido")], "vendidos", "Tickets vendidos")],
                                    breakout=[c(V, "evento_codigo")], **{"order-by": [["desc", ["aggregation", 0]]]},
                                    limit=10),
                         filtros_v, descripcion="Agrupa por codigo: el mismo cruce se juega varias veces por temporada."),
        "eventos_mes": p("Eventos realizados por mes", "bar",
                         m.consulta(E, filter=realizado, aggregation=[nombrada(["count"], "eventos", "Eventos")],
                                    breakout=[c(E, "fecha", **{"temporal-unit": "month"})]),
                         filtros_e),
        "canal": p("Tickets vendidos por canal", "pie",
                   m.consulta(V, aggregation=[nombrada(["sum", c(V, "vendido")], "vendidos", "Tickets vendidos")],
                              breakout=[c(V, "canal")]),
                   filtros_v),
        "pivot": p("Cubo: tickets y recaudacion por club x tipo de evento", "pivot",
                   m.consulta(V, aggregation=[
                       nombrada(["sum", c(V, "vendido")], "vendidos", "Tickets vendidos"),
                       nombrada(["sum", c(V, "monto_usd")], "usd", "Recaudacion USD")],
                       breakout=[c(V, "club"), c(V, "tipo_evento")]),
                   filtros_v, {"pivot_table.column_split": {"rows": ["club"], "columns": ["tipo_evento"],
                                                            "values": ["vendidos", "usd"]},
                               **formato("usd", **usd)},
                   "Tabla dinamica (pivot) con subtotales: club en filas, tipo de evento en columnas."),
        # ---- Asistencia y fans
        "asistentes_club": p("Asistentes por club", "bar",
                             m.consulta(E, aggregation=[nombrada(["sum", c(E, "asistentes")], "asistentes", "Asistentes")],
                                        breakout=[c(E, "club")], **{"order-by": [["desc", ["aggregation", 0]]]}),
                             filtros_e),
        "asistencia_media": p("Asistencia media por evento, por mes", "line",
                              m.consulta(E, filter=realizado,
                                         aggregation=[nombrada(["avg", c(E, "asistentes")], "media", "Asistencia media")],
                                         breakout=[c(E, "fecha", **{"temporal-unit": "month"})]),
                              filtros_e),
        "rango_etario": p("Tickets vendidos por rango etario", "bar",
                          m.consulta(V, aggregation=[nombrada(["sum", c(V, "vendido")], "vendidos", "Tickets vendidos")],
                                     breakout=[c(V, "rango_etario")]),
                          filtros_v),
        "top_fans": p("Top 10 fans por tickets comprados", "table",
                      m.consulta(F, fields=[c(F, "fan"), c(F, "club"), c(F, "anio"), c(F, "tickets"),
                                            c(F, "asistencias"), c(F, "monto_usd")],
                                 **{"order-by": [["desc", c(F, "tickets")], ["desc", c(F, "monto_usd")]]}, limit=10),
                      {"club": (F, "club")}, formato("monto_usd", **usd)),
        # ---- Objetivos
        "cumpl_club": p("% Cumplimiento de objetivo por club (monto)", "bar",
                        m.consulta(O, aggregation=[nombrada(
                            ["/", ["sum", c(O, "monto_real_usd")], ["sum", c(O, "monto_objetivo_usd")]],
                            "cumplimiento", "% Cumplimiento")], breakout=[c(O, "club")],
                            **{"order-by": [["desc", ["aggregation", 0]]]}),
                        filtros_o, {"graph.show_goal": True, "graph.goal_value": 1, "graph.goal_label": "Objetivo",
                                    "graph.show_values": True, **formato("cumplimiento", **pct)}),
        "matriz_objetivo": p("Objetivo vs. real por club y mes", "table",
                             m.consulta(O, aggregation=[
                                 nombrada(["sum", c(O, "monto_objetivo_usd")], "objetivo", "Objetivo USD"),
                                 nombrada(["sum", c(O, "monto_real_usd")], "real", "Real USD"),
                                 nombrada(["/", ["sum", c(O, "monto_real_usd")], ["sum", c(O, "monto_objetivo_usd")]],
                                          "cumplimiento", "% Cumplimiento")],
                                 breakout=[c(O, "club"), c(O, "mes_inicio", **{"temporal-unit": "month"})]),
                             filtros_o, {
                                 "column_settings": {json.dumps(["name", "objetivo"]): usd,
                                                     json.dumps(["name", "real"]): usd,
                                                     json.dumps(["name", "cumplimiento"]): pct},
                                 "table.column_formatting": [
                                     {"columns": ["cumplimiento"], "type": "single", "operator": ">=", "value": 1,
                                      "color": "#84BB4C", "highlight_row": False},
                                     {"columns": ["cumplimiento"], "type": "single", "operator": "<", "value": 0.9,
                                      "color": "#ED6E6E", "highlight_row": False},
                                     {"columns": ["cumplimiento"], "type": "single", "operator": "<", "value": 1,
                                      "color": "#F9CF48", "highlight_row": False}]},
                             "Semaforo: verde >= 100 %, amarillo 90-100 %, rojo < 90 %."),
    }


# (pestana, clave, columna, fila, ancho, alto) en una grilla de 24 columnas
DISENO = [
    ("Resumen", "kpi_tickets", 0, 0, 5, 3), ("Resumen", "kpi_usd", 5, 0, 5, 3),
    ("Resumen", "kpi_asistentes", 10, 0, 5, 3), ("Resumen", "kpi_ocupacion", 15, 0, 4, 3),
    ("Resumen", "kpi_cumplimiento", 19, 0, 5, 3), ("Resumen", "linea_objetivo", 0, 3, 24, 7),
    ("Ventas y eventos", "top_eventos", 0, 0, 12, 8), ("Ventas y eventos", "eventos_mes", 12, 0, 12, 8),
    ("Ventas y eventos", "pivot", 0, 8, 16, 8), ("Ventas y eventos", "canal", 16, 8, 8, 8),
    ("Asistencia y fans", "asistentes_club", 0, 0, 12, 7), ("Asistencia y fans", "asistencia_media", 12, 0, 12, 7),
    ("Asistencia y fans", "top_fans", 0, 7, 15, 8), ("Asistencia y fans", "rango_etario", 15, 7, 9, 8),
    ("Objetivos", "cumpl_club", 0, 0, 24, 7), ("Objetivos", "matriz_objetivo", 0, 7, 24, 10),
]
PARAMETROS = [
    {"id": "periodo", "name": "Periodo", "slug": "periodo", "type": "date/all-options", "sectionId": "date"},
    {"id": "club", "name": "Club", "slug": "club", "type": "string/=", "sectionId": "string"},
    {"id": "tipo", "name": "Tipo de evento", "slug": "tipo_evento", "type": "string/=", "sectionId": "string"},
]


def main():
    iniciar_sesion()
    db_id, tablas = base_de_datos()
    m = Modelo(db_id, tablas)

    for col in api("GET", "/api/collection"):
        if col.get("name") == "TicketUP" and not col.get("archived"):
            api("PUT", f"/api/collection/{col['id']}", {"archived": True})
    coleccion = api("POST", "/api/collection", {"name": "TicketUP", "color": "#509EE3",
                                                "description": "TP Final BI - tablero sobre el DW (esquema dw)"})["id"]

    preguntas, ids = definir_preguntas(m), {}
    for clave, (definicion, _) in preguntas.items():
        ids[clave] = api("POST", "/api/card", {**definicion, "collection_id": coleccion})["id"]
        print(f"  pregunta: {definicion['name']}")

    tablero = api("POST", "/api/dashboard", {
        "name": "TicketUP - Tablero de BI", "collection_id": coleccion,
        "description": "Ventas, asistencia, fans y cumplimiento de objetivos. Fuente: esquema dw."})["id"]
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

    # Control: ejecutar cada pregunta y mostrar el primer valor
    print("\nControl de resultados:")
    for clave, cid in ids.items():
        r = api("POST", f"/api/card/{cid}/query")
        if r.get("status") != "completed":
            raise RuntimeError(f"{clave}: {r.get('error')}")
        filas = r["data"]["rows"]
        print(f"  {clave:18} {len(filas):4} filas  primera: {filas[0] if filas else '-'}")
    print(f"\nListo: {MB}/dashboard/{tablero}")
    print(f"Usuario: {ADMIN['email']}  Clave: {ADMIN['password']}")


if __name__ == "__main__":
    main()
