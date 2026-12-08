"""Convierte clase_3_respuestas.md en .html (autocontenido) y .pdf (Edge headless).
Reutiliza CSS + mermaid + highlight.js del HTML de la Pregunta 3."""
import re, html, subprocess, sys, time
from pathlib import Path
import markdown

raiz = Path(__file__).resolve().parent.parent
md_path = raiz / "clase_3_respuestas.md"
html_path = md_path.with_suffix(".html")
pdf_path = md_path.with_suffix(".pdf")
base = (raiz / "TicketUP_Pregunta3_Ingesta_de_Datos.html").read_text(encoding="utf-8")

# CSS y scripts del documento anterior
estilos = "".join(re.findall(r"<style>.*?</style>", base, re.S))
scripts = re.findall(r"<script>.*?</script>", base, re.S)
libs, init = "\n".join(scripts[:-1]), scripts[-1]
estilos = estilos.replace("@media print {", "@media print { .salto { display: block; page-break-after: always; } "
                          "pre, table, .diagrama { page-break-inside: avoid; } "
                          "pre { white-space: pre-wrap; word-break: break-word; overflow: visible; } pre code { font-size: 11px; } ")

texto = md_path.read_text(encoding="utf-8")
diagramas = []
def guardar(m):
    diagramas.append(m.group(1))
    return f"\n\nDIAGRAMA{len(diagramas) - 1}\n\n"
texto = re.sub(r"```mermaid\n(.*?)```", guardar, texto, flags=re.S)

conv = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"],
                         extension_configs={"toc": {"slugify": lambda t, s: re.sub(r"[^a-z0-9]+", "-",
                             t.lower().translate(str.maketrans("áéíóúñü¿?", "aeiounu  "))).strip("-")}})
cuerpo = conv.convert(texto)
for i, d in enumerate(diagramas):
    clase = "diagrama er" if d.lstrip().startswith("erDiagram") else "diagrama"
    fig = (f'<figure class="{clase}" id="diag{i}"><div class="barra">'
           '<button data-accion="menos" title="Alejar">-</button><span class="nivel">100%</span>'
           '<button data-accion="mas" title="Acercar">+</button>'
           '<button data-accion="ajustar" title="Ajustar al ancho">Ajustar</button>'
           '<button data-accion="completa" title="Pantalla completa">Pantalla completa</button></div>'
           f'<div class="lienzo"><pre class="mermaid">{html.escape(d)}</pre></div></figure>')
    cuerpo = cuerpo.replace(f"<p>DIAGRAMA{i}</p>", fig)

doc = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TicketUP - Clase 3 - Respuestas</title>
{estilos}
</head>
<body>
<nav><div class="titulo">Contenido</div>{conv.toc}</nav>
<main>
{cuerpo}
</main>
{libs}
{init}
</body>
</html>"""
html_path.write_text(doc, encoding="utf-8")
print("HTML:", html_path)

edge = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
if "--sin-pdf" not in sys.argv and edge.exists():
    perfil = Path.home() / "AppData/Local/Temp/opencode/edge_pdf_profile"
    subprocess.run([str(edge), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={perfil}", "--virtual-time-budget=20000",
                    f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True, timeout=180)
    print("PDF:", pdf_path, pdf_path.stat().st_size, "bytes")

