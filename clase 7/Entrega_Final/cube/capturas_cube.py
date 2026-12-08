# -*- coding: utf-8 -*-
"""Capturas de los movimientos OLAP en el Cube Playground (evidencia para la presentación).

Abre el Playground con cada consulta precargada por URL, la ejecuta, elige el tipo de
gráfico y guarda un PNG en alta resolución con una franja de título y explicación.

Uso:  python capturas_cube.py [url_cube]     # http://localhost:4010 (Docker, por defecto)
                                              # http://localhost:4000 (sin Docker)
Requisitos:  pip install playwright pillow  &&  python -m playwright install chromium
"""
import json
import sys
import urllib.parse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

CUBE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:4010").rstrip("/")
SALIDA = Path(__file__).resolve().parent.parent / "evidencias" / "cube"
ANCHO, ALTO, ESCALA = 1600, 1180, 2

U2024 = ["ventas.universo_2024"]
ANIO = [{"dimension": "ventas.fecha_evento", "dateRange": ["2024-01-01", "2024-12-31"]}]
MES = [{"dimension": "ventas.fecha_evento", "granularity": "month", "dateRange": ["2024-01-01", "2024-12-31"]}]

# (archivo, título, explicación, consulta, pivotConfig, tipo de gráfico, pestaña inferior)
MOVIMIENTOS = [
    ("02_rollup_evento_a_club.png",
     "ROLL-UP: de evento a club",
     "Se sube un nivel en la jerarquía evento > club. Total 244 tickets "
     "(ATS 78 · RCA 88 · SAN 78), igual que Metabase y el SQL.",
     {"measures": ["ventas.tickets"], "dimensions": ["eventos.club"],
      "segments": U2024, "order": {"eventos.club": "asc"}},
     {"x": ["eventos.club"], "y": ["measures"]}, "Bar", "Results"),
    ("03_drilldown_club_a_evento_ATS.png",
     "DRILL-DOWN: de club (ATS) a evento",
     "Se baja de ATS a sus eventos. El líder DEMO_BI_C3_FID_EVT_ATS_2 vende 57 tickets "
     "(ARS 2.675.000).",
     {"measures": ["ventas.tickets"], "dimensions": ["eventos.evento"],
      "filters": [{"member": "eventos.club", "operator": "equals", "values": ["ATS"]}],
      "segments": U2024, "order": {"ventas.tickets": "desc"}},
     {"x": ["eventos.evento"], "y": ["measures"]}, "Bar", "Results"),
    ("04_drilldown_tiempo_mes_por_club.png",
     "DRILL-DOWN en el tiempo: año > mes, por club",
     "Tickets por mes del evento y club en 2024. Se resuelve con la pre-agregación "
     "mensual_por_club_2024 (ver el rayo de 'accelerated').",
     {"measures": ["ventas.tickets"], "dimensions": ["eventos.club"], "timeDimensions": MES,
      "segments": U2024, "order": {"ventas.fecha_evento": "asc"}},
     {"x": ["ventas.fecha_evento.month"], "y": ["eventos.club", "measures"], "fillMissingDates": True},
     "Bar", "Results"),
    ("05_pivot_mes_por_club.png",
     "PIVOT: meses en filas, clubes en columnas",
     "Misma consulta que el drill-down mensual, rotada como tabla cruzada (equivale a la "
     "tarjeta 'Cubo: mes del evento × club' de Metabase).",
     {"measures": ["ventas.tickets"], "dimensions": ["eventos.club"], "timeDimensions": MES,
      "segments": U2024, "order": {"ventas.fecha_evento": "asc"}},
     {"x": ["ventas.fecha_evento.month"], "y": ["eventos.club", "measures"], "fillMissingDates": False},
     "Table", "Results"),
    ("06_slice_asistencia_2024.png",
     "SLICE: asistencia, rebanada año 2024",
     "Se fija el año 2024 en el cubo de accesos. Ingresos / fans únicos: ATS 7/5 · RCA 6/4 · "
     "SAN 6/3 (11 únicos en total: el conteo distinto no es aditivo).",
     {"measures": ["accesos.ingresos", "accesos.fans_unicos", "accesos.denegados"],
      "dimensions": ["eventos.club"],
      "timeDimensions": [{"dimension": "accesos.fecha_evento", "dateRange": ["2024-01-01", "2024-12-31"]}],
      "order": {"eventos.club": "asc"}},
     {"x": ["eventos.club"], "y": ["measures"]}, "Bar", "Results"),
    ("07_dice_ATS_RCA_por_sector.png",
     "DICE: sub-cubo club ∈ {ATS, RCA} × sector",
     "Se recorta el cubo en dos dimensiones a la vez (club y sector de la ubicación) "
     "dentro del universo 2024.",
     {"measures": ["ventas.tickets"], "dimensions": ["eventos.club", "ubicaciones.sector"],
      "filters": [{"member": "eventos.club", "operator": "equals", "values": ["ATS", "RCA"]}],
      "segments": U2024, "order": {"eventos.club": "asc"}},
     {"x": ["eventos.club"], "y": ["ubicaciones.sector", "measures"]}, "Bar", "Results"),
    ("08_kpi_cumplimiento_objetivos_2025.png",
     "KPI no aditivo: cumplimiento de objetivos ene–mar 2025",
     "El % se recalcula como Σ vendido / Σ objetivo en cada nivel (nunca promedio de %). "
     "Total 92,17 % en tickets y 93,09 % en monto.",
     {"measures": ["objetivos.objetivo_tickets", "objetivos.tickets_vendidos",
                   "objetivos.cumplimiento_tickets_pct", "objetivos.cumplimiento_monto_pct"],
      "dimensions": ["objetivos.club"], "order": {"objetivos.club": "asc"}},
     {"x": ["objetivos.club"], "y": ["measures"]}, "Table", "Results"),
    ("09_sql_generado_preagregacion.png",
     "Capa semántica: SQL generado por Cube",
     "La métrica se define una vez en YAML; Cube arma el SQL (aquí, contra la "
     "pre-agregación en Cube Store) para cualquier herramienta.",
     {"measures": ["ventas.tickets", "ventas.monto"], "dimensions": ["eventos.club"], "timeDimensions": MES,
      "segments": U2024, "order": {"ventas.fecha_evento": "asc"}},
     {"x": ["ventas.fecha_evento.month"], "y": ["eventos.club", "measures"]}, "Line", "Generated SQL"),
]


def fuente(tam, negrita=False):
    for nombre in (["segoeuib.ttf", "arialbd.ttf"] if negrita else ["segoeui.ttf", "arial.ttf"]):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def con_franja(png, titulo, texto):
    """Agrega arriba una franja con el movimiento OLAP y su explicación."""
    img = Image.open(png).convert("RGB")
    alto_franja = 64 * ESCALA
    lienzo = Image.new("RGB", (img.width, img.height + alto_franja), (255, 255, 255))
    d = ImageDraw.Draw(lienzo)
    d.rectangle([0, 0, img.width, alto_franja], fill=(122, 119, 255))
    d.text((24 * ESCALA, 8 * ESCALA), titulo, font=fuente(24 * ESCALA, True), fill="white")
    d.text((24 * ESCALA, 38 * ESCALA), texto + "  [datos simulados DEMO_BI]",
           font=fuente(14 * ESCALA), fill=(240, 240, 255))
    lienzo.paste(img, (0, alto_franja))
    lienzo.save(png, optimize=True)


def capturar(pg, archivo, titulo, texto, consulta, pivot, grafico, pestania):
    url = (f"{CUBE}/#/build?query={urllib.parse.quote(json.dumps(consulta))}"
           f"&pivotConfig={urllib.parse.quote(json.dumps(pivot))}")
    pg.goto("about:blank")
    pg.goto(url)
    pg.get_by_role("button", name="Run Query").click(timeout=60000)
    pg.get_by_text("results").first.wait_for(timeout=120000)
    pg.wait_for_timeout(1500)
    if pg.locator("[data-qa=TableChartType]").count() == 0:  # panel Chart colapsado
        pg.get_by_text("Chart", exact=True).first.click()
    pg.locator(f"[data-qa={grafico}ChartType]").check(force=True)
    if pestania != "Results":
        pg.get_by_text(pestania, exact=True).first.click()
    pg.wait_for_timeout(2500)
    destino = SALIDA / archivo
    pg.screenshot(path=str(destino))
    con_franja(destino, titulo, texto)
    acelerada = pg.locator("text=Query was accelerated").count() > 0
    print(f"OK  {archivo}{'  (pre-agregación)' if acelerada else ''}")


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page(viewport={"width": ANCHO, "height": ALTO}, device_scale_factor=ESCALA)
        # Modelo de datos: cubos, medidas y dimensiones
        pg.goto(f"{CUBE}/#/schema")
        pg.get_by_text("cubes/ventas.yml", exact=True).click(timeout=60000)
        pg.wait_for_timeout(4000)
        destino = SALIDA / "01_cube_modelo_de_datos.png"
        pg.screenshot(path=str(destino))
        con_franja(destino, "El cubo: modelo de datos en Cube (ventas.yml)",
                   "Medidas, dimensiones, segmento universo_2024 y pre-agregaciones. Cubos ventas, accesos y objetivos sobre ticketup_dw / ticketup_bi; dimensiones "
                   "conformadas eventos, clientes y ubicaciones.")
        print("OK  01_cube_modelo_de_datos.png")
        for m in MOVIMIENTOS:
            capturar(pg, *m)
        nav.close()
    print(f"Capturas en {SALIDA}")


if __name__ == "__main__":
    main()
