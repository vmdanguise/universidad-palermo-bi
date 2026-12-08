# -*- coding: utf-8 -*-
"""Genera la guía paso a paso del Cube Playground con capturas reales.

Recorre 8 operaciones (de la pantalla vacía al resultado completo) haciendo clic en el
Playground, marca en rojo el control que hay que tocar en cada paso y escribe:
  - evidencias/cube/guia/NN_*.png
  - docs/06_Guia_Cube_Playground.md   (se pasa a PDF con python docs/generar_pdfs.py)

Uso:  python guia_playground.py [url_cube]     # http://localhost:4010 (Docker, por defecto)
"""
import json
import sys
import urllib.parse
from pathlib import Path

from playwright.sync_api import sync_playwright

CUBE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:4010").rstrip("/")
BASE = Path(__file__).resolve().parent.parent
CAPS = BASE / "evidencias" / "cube" / "guia"
DOC = BASE / "docs" / "06_Guia_Cube_Playground.md"

U2024 = ["ventas.universo_2024"]
MES = [{"dimension": "ventas.fecha_evento", "granularity": "month", "dateRange": ["2024-01-01", "2024-12-31"]}]

pasos = []          # (seccion, numero, archivo, instruccion, que_ver)
n = 0


def url(q=None, pivot=None):
    u = f"{CUBE}/#/build"
    if q:
        u += "?query=" + urllib.parse.quote(json.dumps(q))
        if pivot:
            u += "&pivotConfig=" + urllib.parse.quote(json.dumps(pivot))
    return u


def abrir(pg, q=None, pivot=None):
    # El Playground guarda pestañas y el modo "Used only" en localStorage: se limpia
    # para que cada paso arranque como una pestaña nueva y respete el pivotConfig.
    pg.goto(f"{CUBE}/#/")
    pg.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
    pg.goto("about:blank")
    pg.goto(url(q, pivot))
    pg.get_by_text("Run Query").first.wait_for(timeout=60000)
    pg.wait_for_timeout(2500)


def marcar(loc):
    """Recuadro rojo sobre el control a tocar (solo para la captura)."""
    loc.evaluate("e => { e.dataset.guia = '1'; e.style.outline = '4px solid #e53935';"
                 " e.style.outlineOffset = '2px'; e.style.boxShadow = '0 0 0 8px rgba(229,57,53,.25)'; }")


def desmarcar(pg):
    pg.evaluate("() => document.querySelectorAll('[data-guia]').forEach(e => {"
                " e.style.outline = ''; e.style.boxShadow = ''; delete e.dataset.guia; })")


def foto(pg, seccion, nombre, instruccion, que_ver, *marcas):
    global n
    n += 1
    for m in marcas:
        try:
            m.wait_for(state="visible", timeout=4000)
            marcar(m)
        except Exception:
            print("   (sin marca: control no visible)")
    archivo = f"{n:02d}_{nombre}.png"
    pg.screenshot(path=str(CAPS / archivo))
    desmarcar(pg)
    pasos.append((seccion, n, archivo, instruccion, que_ver))
    print("OK ", archivo)


def miembro(pg, texto):
    return pg.locator("button").filter(has_text=texto).filter(
        has_not_text="Show").get_by_text(texto, exact=True).first


def embudo(pg, texto):
    fila = pg.locator("button").filter(has_text=texto).first
    return fila.locator("svg").last


def correr(pg):
    pg.get_by_role("button", name="Run Query").click()
    pg.get_by_text("results").first.wait_for(timeout=120000)
    pg.wait_for_timeout(2000)


def chart(pg, tipo):
    if pg.locator("[data-qa=TableChartType]").count() == 0:
        pg.get_by_text("Chart", exact=True).first.click()
        pg.wait_for_timeout(800)
    pg.locator(f"[data-qa={tipo}ChartType]").check(force=True)
    pg.wait_for_timeout(2000)


def boton_tipo(pg, tipo):
    return pg.locator(f"[data-qa={tipo}ChartType]").locator("xpath=..")


def run_btn(pg):
    return pg.get_by_role("button", name="Run Query")


def main():
    CAPS.mkdir(parents=True, exist_ok=True)
    for viejo in CAPS.glob("*.png"):
        viejo.unlink()
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": 1600, "height": 1000}, device_scale_factor=1.5)

        # ---------------- 0. La pantalla ----------------
        S = "0. Abrir el Playground y conocer la pantalla"
        abrir(pg)
        foto(pg, S, "pantalla_vacia",
             "Abrir **http://localhost:4010** (Docker) o http://localhost:4000 (sin Docker). Se abre la pestaña **Playground**.",
             "A la izquierda, los **6 cubos**: `accesos`, `clientes`, `eventos`, `objetivos`, `ubicaciones` y `ventas`. A la derecha, "
             "las secciones **Filters**, **Chart** y las pestañas de resultado. Todavía no hay consulta: *No results available*.",
             pg.get_by_text("Cubes", exact=False).first)
        pg.get_by_text("ventas", exact=True).first.click()
        pg.wait_for_timeout(900)
        foto(pg, S, "miembros_del_cubo",
             "Clic en el cubo **ventas** para desplegar sus miembros.",
             "Cada icono indica el tipo de miembro: **#** medida (lo que se suma: `tickets`, `monto`, `compras`), **Aa** dimensión de texto, "
             "**reloj** dimensión de tiempo (`fecha_evento`) y **embudo** segmento (`universo_2024` = ventas aprobadas 2024 en ARS).",
             pg.get_by_text("ventas", exact=True).first)

        # ---------------- 1. Roll-up ----------------
        S = "1. Primera consulta y ROLL-UP: tickets por club"
        foto(pg, S, "elegir_medida",
             "Clic en la medida **# tickets**.", "La medida queda resaltada en color arena y se agrega a la consulta.",
             miembro(pg, "tickets"))
        miembro(pg, "tickets").click()
        pg.wait_for_timeout(600)
        foto(pg, S, "elegir_segmento",
             "Clic en el segmento **universo_2024**.",
             "Aparece como filtro en **Filters**: limita al mismo universo que usan las vistas del tablero de Metabase.",
             miembro(pg, "universo_2024"))
        miembro(pg, "universo_2024").click()
        pg.wait_for_timeout(600)
        pg.get_by_text("eventos", exact=True).first.click()
        pg.wait_for_timeout(800)
        foto(pg, S, "elegir_dimension",
             "Desplegar el cubo **eventos** y hacer clic en la dimensión **Aa club**.",
             "`eventos` es una dimensión conformada: la comparten los cubos de ventas y de accesos.",
             miembro(pg, "club"))
        miembro(pg, "club").click()
        pg.wait_for_timeout(800)
        foto(pg, S, "run_query",
             "Clic en **Run Query**.", "El botón se habilita en cuanto la consulta tiene al menos una medida o dimensión.",
             run_btn(pg))
        correr(pg)
        chart(pg, "Bar")
        foto(pg, S, "resultado_rollup",
             "Abrir **Chart** y elegir **Bar**.",
             "**Resultado:** ATS 78 · RCA 88 · SAN 78 = **244 tickets**. Es un *roll-up*: los tickets de cada evento se suben al nivel club. "
             "Arriba a la derecha, el **rayo** indica que respondió la pre-agregación `mensual_por_club_2024`.",
             boton_tipo(pg, "Bar"), pg.get_by_text("Query was accelerated").first)

        # ---------------- 2. Drill-down club -> evento ----------------
        S = "2. DRILL-DOWN: de club (ATS) a sus eventos"
        q2a = {"measures": ["ventas.tickets"], "dimensions": ["eventos.club"], "segments": U2024}
        abrir(pg, q2a)
        foto(pg, S, "filtro_embudo",
             "Pasar el mouse sobre **club** y hacer clic en su **embudo** para filtrarlo.",
             "Se agrega un filtro `eventos.club` en **Filters**.", embudo(pg, "club"))
        abrir(pg, {**q2a, "filters": [{"member": "eventos.club", "operator": "equals", "values": ["ATS"]}]})
        foto(pg, S, "filtro_ats",
             "En el filtro elegir el operador **equals** y escribir **ATS**.",
             "El filtro queda `eventos.club equals ATS`.", pg.get_by_text("ATS", exact=True).first)
        foto(pg, S, "cambiar_nivel",
             "Bajar un nivel: clic en **club** para quitarlo de las dimensiones (el filtro queda) y clic en **Aa evento** "
             "(con *Show all members* si no se ve).",
             "Se reemplaza el nivel club por el nivel evento de la misma jerarquía.", miembro(pg, "club"))
        q2 = {"measures": ["ventas.tickets", "ventas.monto"], "dimensions": ["eventos.evento"],
              "filters": [{"member": "eventos.club", "operator": "equals", "values": ["ATS"]}],
              "segments": U2024, "order": {"ventas.tickets": "desc"}}
        abrir(pg, q2, {"x": ["eventos.evento"], "y": ["measures"]})
        correr(pg)
        chart(pg, "Bar")
        foto(pg, S, "resultado_drilldown",
             "Agregar también **# monto** y hacer clic en **Run Query**.",
             "**Resultado:** `DEMO_BI_C3_FID_EVT_ATS_2` con 57 tickets y ARS 2.675.000, y `..._ATS_1` con 21 tickets y ARS 935.000 (suman los 78 de ATS).",
             pg.locator("table").first)

        # ---------------- 3. Drill-down temporal ----------------
        S = "3. DRILL-DOWN en el tiempo: año > mes"
        abrir(pg, {"measures": ["ventas.tickets"], "dimensions": ["eventos.club"], "segments": U2024})
        pg.get_by_text("ventas", exact=True).first.click()
        pg.wait_for_timeout(600)
        pg.get_by_text("fecha_evento", exact=True).first.click()
        pg.wait_for_timeout(900)
        foto(pg, S, "granularidad",
             "Volver a la consulta por club. En **ventas** desplegar el reloj **fecha_evento** y elegir **month**.",
             "La jerarquía de tiempo es year > quarter > month > week > day. Elegir *month* es bajar dos niveles desde el año.",
             pg.get_by_text("month", exact=True).first)
        q3 = {"measures": ["ventas.tickets"], "dimensions": ["eventos.club"], "timeDimensions": MES,
              "segments": U2024, "order": {"ventas.fecha_evento": "asc"}}
        abrir(pg, q3, {"x": ["ventas.fecha_evento.month"], "y": ["eventos.club", "measures"], "fillMissingDates": True})
        foto(pg, S, "rango_fechas",
             "En **Filters**, en la fila de `ventas.fecha_evento`, elegir **Custom** y el rango **2024-01-01 — 2024-12-31**.",
             "El filtro de fecha es el *slice* temporal (año 2024).", pg.get_by_text("Custom", exact=True).first)
        correr(pg)
        chart(pg, "Bar")
        foto(pg, S, "resultado_mensual",
             "**Run Query** y elegir **Bar**.",
             "**Resultado:** tickets por mes del evento y club. Picos de 57 en agosto (SAN), septiembre (ATS) y diciembre (RCA). "
             "La consulta usa la pre-agregación mensual (rayo).",
             pg.get_by_text("Query was accelerated").first)

        # ---------------- 4. Pivot ----------------
        S = "4. PIVOT: rotar meses y clubes"
        chart(pg, "Table")
        foto(pg, S, "tabla_cruzada",
             "Con la misma consulta, en **Chart** elegir **Table**.",
             "La tabla cruzada muestra los **meses en filas** y los **clubes en columnas**.", boton_tipo(pg, "Table"))
        pv = pg.get_by_role("button", name="Pivot")
        pv.click()
        pg.wait_for_timeout(1200)
        club_y = pg.get_by_text("eventos.club", exact=False).last
        mes_x = pg.locator("text=ventas.fecha_evento").last
        foto(pg, S, "configurar_pivot",
             "Abrir **Pivot**: arrastrar `eventos.club` de **Y axis** (columnas) a **X axis** (filas) y "
             "`ventas.fecha_evento` de **X axis** a **Y axis**.",
             "Rotar los ejes no cambia los datos, solo la presentación: eso es *pivoting*.", pv, club_y, mes_x)
        # Arrastre real con el mouse (react-beautiful-dnd necesita movimiento gradual)
        def arrastrar(origen, destino):
            a = origen.bounding_box()
            d = destino.bounding_box()
            pg.mouse.move(a["x"] + 15, a["y"] + a["height"] / 2)
            pg.mouse.down()
            pg.wait_for_timeout(200)
            for i in range(1, 21):
                pg.mouse.move(a["x"] + 15 + (d["x"] - a["x"]) * i / 20,
                              a["y"] + a["height"] / 2 + (d["y"] - a["y"]) * i / 20, steps=2)
                pg.wait_for_timeout(30)
            pg.wait_for_timeout(300)
            pg.mouse.up()
            pg.wait_for_timeout(1200)
        try:
            arrastrar(club_y, mes_x)
            arrastrar(pg.locator("text=ventas.fecha_evento").last,
                      pg.get_by_text("measures", exact=True).last)
        except Exception as e:
            print("   (arrastre fallido:", e, ")")
        foto(pg, S, "pivot_rotado",
             "Ejes después de arrastrar.",
             "Club queda en **X axis** (filas); mes y medidas en **Y axis** (columnas).",
             pg.get_by_text("X axis", exact=True).first)
        pg.keyboard.press("Escape")
        pg.mouse.click(700, 150)
        pg.wait_for_timeout(1000)
        foto(pg, S, "resultado_pivot",
             "Cerrar el panel **Pivot**.",
             "**Resultado:** ahora los **clubes están en filas** y los **meses en columnas**. Los datos son los mismos (244 tickets).",
             pg.get_by_text("Chart", exact=True).first)

        # ---------------- 5. Slice asistencia ----------------
        S = "5. SLICE: asistencia del año 2024"
        abrir(pg)
        pg.get_by_text("accesos", exact=True).first.click()
        pg.wait_for_timeout(900)
        foto(pg, S, "cubo_accesos",
             "**Reset** (arriba a la izquierda) y desplegar el cubo **accesos**. Elegir **# ingresos**, **# fans_unicos** y **# denegados**.",
             "Es otro hecho (intentos de lectura de QR) que comparte la dimensión `eventos`.",
             pg.get_by_text("accesos", exact=True).first)
        q5 = {"measures": ["accesos.ingresos", "accesos.fans_unicos", "accesos.denegados"], "dimensions": ["eventos.club"],
              "timeDimensions": [{"dimension": "accesos.fecha_evento", "dateRange": ["2024-01-01", "2024-12-31"]}],
              "order": {"eventos.club": "asc"}}
        abrir(pg, q5, {"x": ["eventos.club"], "y": ["measures"]})
        correr(pg)
        chart(pg, "Bar")
        foto(pg, S, "resultado_slice",
             "Agregar **eventos › club**, filtrar `accesos.fecha_evento` en 2024 (Custom) y **Run Query**.",
             "**Resultado:** ingresos / fans únicos: ATS 7/5 · RCA 6/4 · SAN 6/3. **ATS es el club que más convocó.** "
             "5 + 4 + 3 = 12, pero el total es **11 únicos**: el conteo distinto no es aditivo.",
             pg.locator("table").first)

        # ---------------- 6. Dice ----------------
        S = "6. DICE: sub-cubo de dos clubes por sector"
        q6 = {"measures": ["ventas.tickets"], "dimensions": ["eventos.club", "ubicaciones.sector"],
              "filters": [{"member": "eventos.club", "operator": "equals", "values": ["ATS", "RCA"]}],
              "segments": U2024, "order": {"eventos.club": "asc"}}
        abrir(pg, q6, {"x": ["eventos.club"], "y": ["ubicaciones.sector", "measures"]})
        foto(pg, S, "dos_dimensiones",
             "Medida **tickets** + segmento **universo_2024**; dimensiones **eventos › club** y **ubicaciones › sector**; "
             "filtro `eventos.club equals` **ATS** y **RCA** (dos valores).",
             "Restringir dos o más dimensiones a la vez es un *dice*.", pg.get_by_text("RCA", exact=True).first)
        correr(pg)
        chart(pg, "Bar")
        foto(pg, S, "resultado_dice",
             "**Run Query** y **Bar**.", "**Resultado:** ATS GENERAL 56 · VIP 22 (= 78) y RCA GENERAL 62 · VIP 26 (= 88). SAN queda afuera del sub-cubo.",
             pg.locator("table").first)

        # ---------------- 7. KPI no aditivo ----------------
        S = "7. KPI no aditivo: cumplimiento de objetivos 2025"
        q7 = {"measures": ["objetivos.objetivo_tickets", "objetivos.tickets_vendidos",
                           "objetivos.cumplimiento_tickets_pct", "objetivos.cumplimiento_monto_pct"],
              "dimensions": ["objetivos.club"], "order": {"objetivos.club": "asc"}}
        abrir(pg, q7, {"x": ["objetivos.club"], "y": ["measures"]})
        correr(pg)
        foto(pg, S, "kpi_por_club",
             "Cubo **objetivos**: medidas objetivo_tickets, tickets_vendidos, cumplimiento_tickets_pct y cumplimiento_monto_pct, por **club**.",
             "**Resultado:** ATS 98,29 % · RCA 84,17 % · SAN 98,36 % (tickets).", pg.locator("table").first)
        q7b = {k: v for k, v in q7.items() if k not in ("dimensions", "order")}
        abrir(pg, q7b, {"x": [], "y": ["measures"]})
        correr(pg)
        foto(pg, S, "kpi_total",
             "*Roll-up* al total: quitar la dimensión **club** y volver a ejecutar.",
             "**Resultado:** 11.050 / 10.185 → **92,17 %** en tickets y **93,09 %** en monto. El promedio de los tres % daría 93,61 %: "
             "Cube recalcula Σ vendido / Σ objetivo en cada nivel, por eso el total es correcto.",
             pg.locator("table").first)

        # ---------------- 8. SQL generado y APIs ----------------
        S = "8. La capa semántica: SQL generado y APIs"
        q8 = {"measures": ["ventas.tickets", "ventas.monto"], "dimensions": ["eventos.club"], "segments": U2024,
              "order": {"eventos.club": "asc"}}
        abrir(pg, q8)
        correr(pg)
        pg.get_by_text("Generated SQL", exact=True).first.click()
        pg.wait_for_timeout(2500)
        foto(pg, S, "generated_sql",
             "Con cualquier consulta ejecutada, abrir la pestaña **Generated SQL**.",
             "Es el SQL que Cube arma a partir del modelo YAML (en este caso, contra la pre-agregación).",
             pg.get_by_text("Generated SQL", exact=True).first)
        pg.get_by_text("SQL API", exact=True).first.click()
        pg.wait_for_timeout(2500)
        foto(pg, S, "sql_api",
             "Pestaña **SQL API**.",
             "La misma consulta en SQL con `MEASURE(...)`, para usarla desde Metabase, psql o cualquier cliente PostgreSQL "
             "(puerto 15433 en Docker, usuario `cube` / `cube`).",
             pg.get_by_text("SQL API", exact=True).first)
        pg.get_by_text("REST API", exact=True).first.click()
        pg.wait_for_timeout(2500)
        foto(pg, S, "rest_api",
             "Pestaña **REST API**.", "La misma consulta como JSON para `/cubejs-api/v1/load`: una métrica definida una vez, servida a todas las herramientas.",
             pg.get_by_text("REST API", exact=True).first)
        nav.close()
    escribir_md()


def escribir_md():
    L = [
        "# TicketUP SA – Guía paso a paso del Cube Playground",
        "",
        "**Docente:** Ing. Rocío Vargas  ",
        "**Integrantes:** Carlos Alfredo Absueta Escalona · Vicente Matías Danguise · Carlos Emanuel Delgado Garay · Juan Andrés Mercado  ",
        "**Herramienta:** Cube Core v1.8 (cubo OLAP / capa semántica), sobre la estrella `ticketup_dw` y la constelación `ticketup_bi`.  ",
        "**Datos:** escenarios **simulados** `DEMO_BI_*` (2024 y 2025).",
        "",
        "Esta guía muestra, desde la pantalla vacía hasta el resultado, cómo hacer en el Playground cada operación OLAP. "
        "En cada captura, el **recuadro rojo** marca el control que hay que tocar. Las capturas se generan solas con "
        "`python cube/guia_playground.py`, así que reflejan la versión real del cubo.",
        "",
        "| # | Operación | Resultado esperado |",
        "|---|---|---|",
        "| 1 | Roll-up evento → club | ATS 78 · RCA 88 · SAN 78 = 244 tickets |",
        "| 2 | Drill-down club → evento | EVT_ATS_2: 57 tickets / ARS 2.675.000 |",
        "| 3 | Drill-down año → mes | tickets por mes y club (pre-agregación) |",
        "| 4 | Pivot | meses × clubes, rotable |",
        "| 5 | Slice asistencia 2024 | ATS 7/5 · RCA 6/4 · SAN 6/3 · 11 únicos |",
        "| 6 | Dice club × sector | ATS 56/22 · RCA 62/26 (GENERAL/VIP) |",
        "| 7 | KPI no aditivo | 92,17 % tickets · 93,09 % monto |",
        "| 8 | SQL generado y APIs | SQL, SQL API y REST de la misma consulta |",
        "",
        "**Antes de empezar:** el entorno tiene que estar levantado (`levantar.ps1` en la raíz del repo). "
        "Cube en http://localhost:4010 (Docker) o http://localhost:4000 (sin Docker). No pide usuario.",
        "",
    ]
    seccion = None
    for sec, num, archivo, instr, ver in pasos:
        if sec != seccion:
            seccion = sec
            L += ["", f"## {sec}", ""]
        L += [f"**Paso {num}.** {instr}", "", f"![Paso {num}](../evidencias/cube/guia/{archivo})", "", f"> {ver}", ""]
    L += [
        "",
        "## Atajos y problemas frecuentes",
        "",
        "| Situación | Qué hacer |",
        "|---|---|",
        "| No aparece un miembro | Usar **Show all members** o el buscador *Search cubes and members*. |",
        "| *Run Query* está gris | La consulta no tiene medidas ni dimensiones todavía. |",
        "| El rayo dice *not accelerated* | La consulta no encaja con una pre-agregación; igual responde, leyendo la tabla de hechos. |",
        "| Empezar de cero | Botón **Reset** o pestaña nueva con **+**. |",
        "| Volver a una consulta | La URL del navegador guarda la consulta completa: se puede copiar y compartir. |",
        "| RCA da 78 en vez de 88 | Pasa al cruzar por **equipo de afinidad**: 10 tickets no tienen equipo (regla R08). Por club son 88. |",
        "",
    ]
    DOC.write_text("\n".join(L), encoding="utf-8")
    print("Guía:", DOC)


if __name__ == "__main__":
    main()
