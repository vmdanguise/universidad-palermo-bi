# -*- coding: utf-8 -*-
"""Convierte los documentos de docs/*.md a PDF (A4) en docs/pdf/.

Camino: Markdown -> HTML autocontenido (pandoc, con imágenes embebidas) -> Chromium (Playwright) -> PDF.
Los bloques ```mermaid se dibujan en el navegador con mermaid.min.js si está disponible
(variable MERMAID_JS o caché de npx de @mermaid-js/mermaid-cli); si no, quedan como código.

Requisitos: pip install pypandoc_binary playwright && python -m playwright install chromium
Uso:        python docs/generar_pdfs.py [archivo.md ...]
"""
import glob
import os
import re
import sys
from pathlib import Path

import pypandoc
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent
SALIDA = DOCS / "pdf"
DOCUMENTOS = [
    ("01_Informe_Final_TicketUP.md", "Informe final"),
    ("03_Investigacion_Metabase.md", "Investigación tecnológica"),
    ("04_Guion_Presentacion.md", "Guion de presentación"),
    ("05_Validacion_Aportes_Carlos.md", "Validación del prototipo"),
    ("06_Guia_Cube_Playground.md", "Guía del Cube Playground"),
]

CSS = """
@page { size: A4; margin: 16mm 14mm 18mm 14mm; }
body { font-family: 'Segoe UI', Calibri, Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1f2430; }
h1 { font-size: 20pt; color: #3b2f7a; border-bottom: 3px solid #6c5ce7; padding-bottom: 4px; margin-top: 0; }
h2 { font-size: 15pt; color: #3b2f7a; border-bottom: 1px solid #d0cbe9; padding-bottom: 2px; margin-top: 22px;
     break-after: avoid; }
h3 { font-size: 12.5pt; color: #4b3fa0; break-after: avoid; }
h4 { font-size: 11pt; color: #4b3fa0; break-after: avoid; }
p, li { orphans: 3; widows: 3; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 8.8pt; break-inside: auto; }
tr { break-inside: avoid; }
th { background: #ece9fb; color: #2d2560; text-align: left; }
th, td { border: 1px solid #cfcbe6; padding: 3px 6px; vertical-align: top; }
tbody tr:nth-child(even) td { background: #faf9ff; }
code { font-family: Consolas, 'Cascadia Mono', monospace; font-size: 8.8pt; background: #f3f1fb; padding: 0 3px;
       border-radius: 3px; word-break: break-word; }
pre { background: #f6f5fc; border: 1px solid #e0dcf3; border-radius: 4px; padding: 8px; white-space: pre-wrap;
      font-size: 8.3pt; break-inside: avoid; }
pre code { background: none; padding: 0; }
blockquote { margin: 8px 0; padding: 6px 12px; border-left: 4px solid #6c5ce7; background: #f6f4ff; color: #2d2a3e; }
blockquote p { margin: 3px 0; }
img { max-width: 100%; height: auto; display: block; margin: 6px auto; border: 1px solid #ddd; break-inside: avoid; }
figure { margin: 10px 0; break-inside: avoid; }
figcaption { text-align: center; font-size: 9pt; color: #555; font-style: italic; }
pre.mermaid { background: white; border: none; text-align: center; }
a { color: #4b3fa0; text-decoration: none; }
hr { border: none; border-top: 1px solid #ddd; margin: 14px 0; }
"""

PIE = """<div style="font-size:7.5pt; width:100%; color:#777; padding:0 14mm; display:flex; justify-content:space-between;">
<span>TicketUP SA · TP Final BI &amp; Analytics · {titulo}</span>
<span>Página <span class="pageNumber"></span> de <span class="totalPages"></span></span></div>"""


def mermaid_js():
    if os.environ.get("MERMAID_JS") and Path(os.environ["MERMAID_JS"]).exists():
        return Path(os.environ["MERMAID_JS"])
    cache = Path(os.environ.get("LOCALAPPDATA", "")) / "npm-cache" / "_npx"
    hallados = glob.glob(str(cache / "*" / "node_modules" / "mermaid" / "dist" / "mermaid.min.js"))
    return Path(hallados[0]) if hallados else None


def a_html(md: Path, titulo: str) -> str:
    texto = md.read_text(encoding="utf-8")
    # El título del documento lo pone el H1; se quita el metadato para que pandoc no lo duplique.
    html = pypandoc.convert_text(
        texto, "html5", format="gfm+pipe_tables+implicit_figures",
        extra_args=["--standalone", "--embed-resources", f"--resource-path={md.parent}",
                    f"--metadata=pagetitle:{titulo}", "--wrap=none"],
    )
    html = html.replace("</head>", f"<style>{CSS}</style></head>", 1)
    # Bloques mermaid: pandoc los deja como <pre class="mermaid"><code>...</code></pre>
    html = re.sub(r'<pre class="mermaid"><code>(.*?)</code></pre>', r'<pre class="mermaid">\1</pre>', html, flags=re.S)
    return html


def main():
    pedidos = sys.argv[1:]
    SALIDA.mkdir(exist_ok=True)
    mjs = mermaid_js()
    print("mermaid.min.js:", mjs or "no encontrado (los diagramas Mermaid quedan como código)")
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pg = nav.new_page()
        for archivo, titulo in DOCUMENTOS:
            if pedidos and archivo not in pedidos:
                continue
            md = DOCS / archivo
            html = a_html(md, titulo)
            tmp = DOCS / f"_{md.stem}.html"
            tmp.write_text(html, encoding="utf-8")
            pg.goto(tmp.as_uri())
            pg.wait_for_load_state("load")
            if mjs and pg.locator("pre.mermaid").count():
                pg.add_script_tag(path=str(mjs))
                pg.evaluate("""async () => {
                    mermaid.initialize({ startOnLoad: false, theme: 'neutral', er: { useMaxWidth: true } });
                    await mermaid.run({ querySelector: 'pre.mermaid' });
                }""")
            pg.wait_for_timeout(500)
            pdf = SALIDA / f"{md.stem}.pdf"
            pg.pdf(path=str(pdf), format="A4", print_background=True, prefer_css_page_size=True,
                   display_header_footer=True, header_template="<div></div>",
                   footer_template=PIE.format(titulo=titulo))
            tmp.unlink()
            print(f"OK  {pdf.relative_to(DOCS.parent)}  ({pdf.stat().st_size // 1024} KB)")
        nav.close()


if __name__ == "__main__":
    main()
