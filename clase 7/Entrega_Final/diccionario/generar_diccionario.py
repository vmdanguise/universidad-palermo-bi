# -*- coding: utf-8 -*-
"""TicketUP SA | TP Final BI | Diccionario de datos V6 Final.

Lee la estructura REAL de PostgreSQL (solo lectura: columnas, tipos, PK/FK/UK, NOT NULL,
CHECK, defaults, identidades y vistas) y la combina con las descripciones y reglas
curadas en diccionario_curado.py. Genera:
  * TicketUP_Diccionario_Final.xlsx  (Portada, Diccionario, Vistas, Reglas, Resumen)
  * TicketUP_Diccionario_Final.md
Uso:  $env:PYTHONIOENCODING='utf-8'; python generar_diccionario.py
"""
import os
import re
import sys
from collections import OrderedDict, defaultdict

import psycopg
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diccionario_curado import (CHECKS_LEGIBLES, COLUMNAS, OBJETOS, REGLAS,  # noqa: E402
                                VISTAS)

CONN = os.environ.get("TICKETUP_DSN", "postgresql://postgres@127.0.0.1:55432/ticketup_tp")
ESQUEMAS = ["ticketup", "ticketup_bi", "ticketup_dw"]
SALIDA = os.path.dirname(os.path.abspath(__file__))
XLSX = os.path.join(SALIDA, "TicketUP_Diccionario_Final.xlsx")
MD = os.path.join(SALIDA, "TicketUP_Diccionario_Final.md")
FECHA = "06/12/2026"
VERSION = "V6 Final"
DOCENTE = "Ing. Rocío Vargas"
INTEGRANTES = "Carlos Alfredo Absueta Escalona · Vicente Matías Danguise · Carlos Emanuel Delgado Garay · Juan Andrés Mercado"

ESQUEMA_DESC = {
    "ticketup": "Modelo operacional (OLTP) normalizado: staging del CSV scanned_tickets.csv, catálogos, "
                "tickets, inventario de localidades, pagos, QR, accesos, compras y afinidad con equipos.",
    "ticketup_bi": "Capa analítica de clase 4 y vistas del tablero: constelación mensual (objetivos vs. ventas) "
                   "y 8 vistas SQL convencionales para el dashboard 2024/2025.",
    "ticketup_dw": "Esquema estrella de detalle (script 53): dimensiones conformadas, hechos de venta por ticket y "
                   "de acceso, y 2 vistas planas para Cube y Metabase.",
}


# --------------------------------------------------------------------------- lectura del catálogo
def leer_catalogo():
    with psycopg.connect(CONN) as cn:
        cn.read_only = True
        cur = cn.cursor()
        cur.execute("""
            SELECT n.nspname, c.relname, c.relkind, a.attnum, a.attname,
                   format_type(a.atttypid, a.atttypmod), a.attnotnull,
                   pg_get_expr(d.adbin, d.adrelid), a.attidentity
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            LEFT JOIN pg_attrdef d ON d.adrelid = c.oid AND d.adnum = a.attnum
            WHERE a.attnum > 0 AND NOT a.attisdropped AND c.relkind IN ('r', 'p', 'v')
              AND n.nspname = ANY(%s)
            ORDER BY n.nspname, c.relkind, c.relname, a.attnum""", (ESQUEMAS,))
        columnas = cur.fetchall()

        cur.execute("""
            SELECT n.nspname, c.relname, con.conname, con.contype,
                   pg_get_constraintdef(con.oid),
                   ARRAY(SELECT att.attname FROM unnest(con.conkey) WITH ORDINALITY k(num, ord)
                         JOIN pg_attribute att ON att.attrelid = con.conrelid AND att.attnum = k.num
                         ORDER BY k.ord),
                   fn.nspname, fc.relname,
                   ARRAY(SELECT att.attname FROM unnest(con.confkey) WITH ORDINALITY k(num, ord)
                         JOIN pg_attribute att ON att.attrelid = con.confrelid AND att.attnum = k.num
                         ORDER BY k.ord)
            FROM pg_constraint con
            JOIN pg_class c ON c.oid = con.conrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            LEFT JOIN pg_class fc ON fc.oid = con.confrelid
            LEFT JOIN pg_namespace fn ON fn.oid = fc.relnamespace
            WHERE n.nspname = ANY(%s) AND con.contype IN ('p', 'f', 'u', 'c')
            ORDER BY n.nspname, c.relname, con.conname""", (ESQUEMAS,))
        restricciones = cur.fetchall()

        conteos = {}
        for esq, tab, kind, *_ in columnas:
            if kind in ("r", "p") and (esq, tab) not in conteos:
                cur.execute(f'SELECT COUNT(*) FROM "{esq}"."{tab}"')
                conteos[(esq, tab)] = cur.fetchone()[0]
        cur.execute("SELECT current_database(), version()")
        base, version = cur.fetchone()
    return columnas, restricciones, conteos, base, version


# --------------------------------------------------------------------------- utilidades de formato
def tipo_pg(t):
    # Tipo tal como lo informa PostgreSQL (format_type), sin abreviar.
    return t


def default_legible(expr):
    if expr is None:
        return None
    return re.sub(r"::(text|bpchar|numeric|integer|smallint|bigint|character varying)", "", expr)


def check_legible(nombre, definicion, cols):
    if nombre in CHECKS_LEGIBLES:
        return CHECKS_LEGIBLES[nombre]
    s = definicion
    s = re.sub(r"^CHECK\s*", "", s)
    s = re.sub(r"::(text|numeric|bpchar|integer|smallint)", "", s)
    s = re.sub(r"\((-?\d+)\)", r"\1", s)
    s = re.sub(r"(\w+) = ANY \(ARRAY\[(.*?)\]\)", r"\1 IN (\2)", s)
    while s.startswith("(") and s.endswith(")") and _balanceado(s[1:-1]):
        s = s[1:-1]
    if len(cols) == 1 and s.startswith(cols[0] + " "):
        s = s[len(cols[0]) + 1:]
    return s


def _balanceado(s):
    nivel = 0
    for ch in s:
        nivel += ch == "("
        nivel -= ch == ")"
        if nivel < 0:
            return False
    return nivel == 0


# Doble referencia V6 / V4 para las reglas del modelo de objetivos (decisión B7): R19 -> "R19 / V4-01".
ALIAS_V4 = {r["codigo"]: r["origen"] for r in REGLAS if re.fullmatch(r"V4-\d{2}", r["origen"])}
CONVENCION_DOBLE = ("Las reglas del modelo de objetivos se citan con doble referencia: código V6 / código V4 "
                    "(p. ej. R23 / V4-05)")


def citar(texto):
    if not texto:
        return texto
    return re.sub(r"\bR\d{2}\b(?! / V4-)",
                  lambda m: f"{m.group(0)} / {ALIAS_V4[m.group(0)]}" if m.group(0) in ALIAS_V4 else m.group(0),
                  texto)


def citas_simples(texto):
    """Códigos con antecedente V4-xx que quedaron sin doble referencia (para validar)."""
    return [m.group(0) for m in re.finditer(r"\bR\d{2}\b(?! / V4-)", texto or "") if m.group(0) in ALIAS_V4]


REGLAS_V6 = [dict(r, **{k: citar(r[k]) for k in ("codigo", "regla", "criterio", "implementacion", "objetos")})
             for r in REGLAS]


def unir(partes):
    vistos, salida = set(), []
    for p in partes:
        if p and p not in vistos:
            vistos.add(p)
            salida.append(p)
    return "; ".join(salida)


# --------------------------------------------------------------------------- armado del diccionario
def armar(columnas, restricciones):
    pk, fk, uk, chk = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for esq, tab, nombre, tipo, defin, cols, fesq, ftab, fcols in restricciones:
        for col in cols:
            clave = (esq, tab, col)
            if tipo == "p":
                pk[clave].append(cols)
            elif tipo == "u":
                uk[clave].append(cols)
            elif tipo == "f":
                destino = ftab if fesq == esq else f"{fesq}.{ftab}"
                ref = (f"{destino}.{fcols[0]}" if len(fcols) == 1
                       else f"{destino}.({', '.join(fcols)})")
                fk[clave].append((ref, destino, len(cols) > 1))
            elif tipo == "c":
                chk[clave].append(check_legible(nombre, defin, cols))

    tablas, vistas = OrderedDict(), OrderedDict()
    faltantes = []
    for esq, tab, kind, num, col, tipo, notnull, defexpr, ident in columnas:
        k = (esq, tab, col)
        if kind == "v":
            cur = VISTAS.get(f"{esq}.{tab}", {}).get(col)
            desc, origen = (cur if cur else ("", ""))
            if not desc or not origen or "TODO" in desc + origen:
                faltantes.append(f"VISTA {esq}.{tab}.{col}")
            vistas.setdefault((esq, tab), []).append(
                {"esquema": esq, "vista": tab, "campo": col, "descripcion": desc,
                 "tipo": tipo_pg(tipo), "origen": citar(origen)})
            continue

        cur = COLUMNAS.get(f"{esq}.{tab}", {}).get(col)
        desc, regla_cur = (cur if cur else ("", ""))
        if not desc or "TODO" in desc + regla_cur:
            faltantes.append(f"TABLA {esq}.{tab}.{col}")

        # Clave
        es_pk, fks, es_uk = bool(pk.get(k)), fk.get(k, []), bool(uk.get(k))
        refs = ", ".join(r for r, _, _ in fks)
        if es_pk and fks:
            clave = f"PK/FK→{refs}"
        elif es_pk:
            clave = "PK"
        elif fks:
            clave = f"FK→{refs}"
        else:
            clave = ""
        if es_uk:
            clave = f"{clave}, UK" if clave else "UK"
        clave = clave or "-"

        # Regla: unicidad, relación, CHECK, regla curada, default/identidad, nulabilidad
        partes = []
        for cols in pk.get(k, []):
            partes.append("Único" if len(cols) == 1 else f"Único en combinación ({', '.join(cols)})")
        for cols in uk.get(k, []):
            partes.append("Único" if len(cols) == 1 else f"Único en combinación ({', '.join(cols)})")
        for _, destino, compuesta in fks:
            partes.append(f"Relación con {destino}" + (" (FK compuesta)" if compuesta else ""))
        partes.extend(chk.get(k, []))
        partes.append(regla_cur)
        if ident == "a":
            partes.append("IDENTITY ALWAYS (autonumérico)")
        elif ident == "d":
            partes.append("IDENTITY BY DEFAULT (autonumérico)")
        dflt = default_legible(defexpr)
        if dflt is not None:
            partes.append(f"Default {dflt}")
        if not es_pk:
            partes.append("Obligatorio" if notnull else "Admite NULL")
        tablas.setdefault((esq, tab), []).append(
            {"esquema": esq, "tabla": tab, "campo": col, "descripcion": desc, "tipo": tipo_pg(tipo),
             "clave": clave, "regla": citar(unir(partes))})

    sobrantes = []
    for obj, cols in COLUMNAS.items():
        e, t = obj.split(".")
        reales = {f["campo"] for f in tablas.get((e, t), [])}
        sobrantes += [f"TABLA {obj}.{c}" for c in cols if c not in reales]
    for obj, cols in VISTAS.items():
        e, t = obj.split(".")
        reales = {f["campo"] for f in vistas.get((e, t), [])}
        sobrantes += [f"VISTA {obj}.{c}" for c in cols if c != "_desc" and c not in reales]
    return tablas, vistas, faltantes, sobrantes


# --------------------------------------------------------------------------- Excel
AZUL_TITULO = "153A64"
AZUL_ENC = "1F6AA6"
BANDA = "EEF4FA"
borde = Border(*(Side(style="thin", color="B7C9DB"),) * 4)


def titulo(ws, texto, sub, ancho_cols):
    ws.cell(row=1, column=1, value=texto).font = Font(bold=True, size=14, color="FFFFFF")
    for c in range(1, ancho_cols + 1):
        ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor=AZUL_TITULO)
    ws.cell(row=2, column=1, value=sub).font = Font(italic=True, color="234258")
    ws.row_dimensions[1].height = 24


def tabla_excel(ws, fila_enc, encabezados, filas, anchos, banda=True):
    for i, h in enumerate(encabezados, 1):
        c = ws.cell(row=fila_enc, column=i, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=AZUL_ENC)
        c.alignment = Alignment(vertical="center", wrap_text=True)
        c.border = borde
    for r, fila in enumerate(filas, fila_enc + 1):
        for i, v in enumerate(fila, 1):
            c = ws.cell(row=r, column=i, value=v)
            c.alignment = Alignment(vertical="top", wrap_text=True)
            c.border = borde
            if banda and (r - fila_enc) % 2 == 0:
                c.fill = PatternFill("solid", fgColor=BANDA)
    for i, w in enumerate(anchos, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ultima = fila_enc + max(len(filas), 1)
    return f"A{fila_enc}:{get_column_letter(len(encabezados))}{ultima}"


def escribir_xlsx(tablas, vistas, conteos, resumen, base, version_pg):
    wb = Workbook()

    # Portada
    ws = wb.active
    ws.title = "Portada"
    titulo(ws, "TICKETUP SA | DICCIONARIO DE DATOS FINAL", "Trabajo Práctico Final · Business Intelligence & Analytics · Maestría en IA (UP)", 2)
    datos = [
        ("Documento", "Diccionario de datos final del modelo TicketUP SA"),
        ("Docente", DOCENTE),
        ("Integrantes", INTEGRANTES),
        ("Versión", VERSION),
        ("Fecha", FECHA),
        ("Base de datos", f"PostgreSQL local '{base}' (127.0.0.1:55432) · {version_pg.split(',')[0]}"),
        ("Fuente de verdad", "Catálogo real de PostgreSQL (pg_catalog / information_schema): tablas, columnas, tipos, PK, FK, UK, "
                             "NOT NULL, CHECK, defaults, identidades y vistas. Descripciones y reglas curadas desde los scripts "
                             "SQL 01–54 y el diccionario V4/V5."),
        ("Alcance", f"Esquemas ticketup ({resumen['ticketup']['tablas']} tablas), ticketup_bi "
                    f"({resumen['ticketup_bi']['tablas']} tablas + {resumen['ticketup_bi']['vistas']} vistas) y ticketup_dw "
                    f"({resumen['ticketup_dw']['tablas']} tablas + {resumen['ticketup_dw']['vistas']} vistas). "
                    "Incluye la tabla de staging stg_scanned_tickets (parte del modelo: recepción del CSV, script 01)."),
        ("Fuera de alcance", "Esquema ticketup_cube_preagg (tablas técnicas de pre-agregación generadas por Cube), roles, "
                             "funciones y objetos de sistema."),
        ("Datos simulados", "Las cifras de 2024 (ventas, asistencia y fidelización; scripts 21, 24, 30) y de 2025 (objetivos y "
                            "ventas mensuales; scripts 37 y 40), así como el escenario de stock 2026 (script 07), son SIMULADAS "
                            "(origen_dato = 'SIMULADO'). No representan operaciones reales de TicketUP SA. El CSV original "
                            "(100.000 tickets) no contiene ventas, pagos ni fechas de evento confirmadas."),
        ("Moneda", "ARS. Tras el script 34 los importes ficticios cargados originalmente en COP se reinterpretaron como pesos "
                   "argentinos SIN conversión de tipo de cambio (regla R03). mean_price del CSV no tiene moneda acreditada."),
        ("Citas de reglas", CONVENCION_DOBLE + ". R01–R18 conservan su código V4; R29–R41 son nuevas V6 (hoja Reglas)."),
        ("Generación", "Script generar_diccionario.py (este mismo directorio); regenerable en cualquier momento."),
    ]
    tabla_excel(ws, 4, ["Tema", "Detalle"], datos, [24, 120], banda=False)
    f = 4 + len(datos) + 2
    ws.cell(row=f, column=1, value="Convenciones de la columna Clave").font = Font(bold=True, size=12, color=AZUL_TITULO)
    conv = [
        ("PK", "Clave primaria (simple o parte de una PK compuesta; en ese caso la Regla indica la combinación)."),
        ("FK→tabla.campo", "Clave foránea hacia la tabla y campo indicados (mismo esquema). FK compuesta: FK→tabla.(campo1, campo2)."),
        ("UK", "Restricción UNIQUE (simple o compuesta; la Regla indica la combinación)."),
        ("PK/FK→tabla.campo", "Campo que es a la vez clave primaria y clave foránea (relación 1:1 o tabla puente)."),
        ("-", "Sin participación en claves."),
    ]
    tabla_excel(ws, f + 1, ["Clave", "Significado"], conv, [24, 120], banda=False)
    f = f + 1 + len(conv) + 2
    ws.cell(row=f, column=1, value="Convenciones de la columna Regla").font = Font(bold=True, size=12, color=AZUL_TITULO)
    conv2 = [
        ("Único / Relación con", "Derivadas de PK, UK y FK reales."),
        ("Expresiones (>= 0, IN (...))", "Restricciones CHECK reales de PostgreSQL, expresadas en forma legible."),
        ("Rnn", "Referencia al catálogo de reglas de negocio (hoja Reglas). R01–R18 conservan el código V4; "
                "R29–R41 son nuevas V6."),
        ("Rnn / V4-xx", CONVENCION_DOBLE + ". Aplica a R19–R28."),
        ("Default / IDENTITY", "Valor por defecto o autonumérico definido en la tabla."),
        ("Obligatorio / Admite NULL", "Restricción NOT NULL real (las PK son siempre obligatorias)."),
    ]
    tabla_excel(ws, f + 1, ["Convención", "Significado"], conv2, [24, 120], banda=False)
    f = f + 1 + len(conv2) + 2
    ws.cell(row=f, column=1, value="Hojas del libro").font = Font(bold=True, size=12, color=AZUL_TITULO)
    hojas = [("Diccionario", "Todas las columnas de las tablas de los 3 esquemas."),
             ("Vistas", "Columnas de todas las vistas con su origen o cálculo."),
             ("Reglas", "Catálogo de reglas de negocio R01–R%02d y su implementación." % len(REGLAS)),
             ("Resumen", "Conteos por esquema e inventario de objetos con filas al " + FECHA + ".")]
    tabla_excel(ws, f + 1, ["Hoja", "Contenido"], hojas, [24, 120], banda=False)

    # Diccionario
    ws = wb.create_sheet("Diccionario")
    titulo(ws, "DICCIONARIO | COLUMNAS DE TABLAS", f"{VERSION} · {FECHA} · Formato: Tabla | Campo | Descripción | Tipo | Clave | Regla", 7)
    filas = [[c["esquema"], c["tabla"], c["campo"], c["descripcion"], c["tipo"], c["clave"], c["regla"]]
             for cols in tablas.values() for c in cols]
    rango = tabla_excel(ws, 4, ["Esquema", "Tabla", "Campo", "Descripción", "Tipo", "Clave", "Regla"],
                        filas, [13, 26, 28, 70, 16, 36, 70])
    ws.auto_filter.ref = rango
    ws.freeze_panes = "D5"

    # Vistas
    ws = wb.create_sheet("Vistas")
    titulo(ws, "VISTAS | COLUMNAS DE SALIDA", f"{VERSION} · {FECHA} · Vistas SQL convencionales (no materializadas)", 6)
    filas = [[c["esquema"], c["vista"], c["campo"], c["descripcion"], c["tipo"], c["origen"]]
             for cols in vistas.values() for c in cols]
    rango = tabla_excel(ws, 4, ["Esquema", "Vista", "Campo", "Descripción", "Tipo", "Origen/Cálculo"],
                        filas, [13, 36, 34, 62, 16, 70])
    ws.auto_filter.ref = rango
    ws.freeze_panes = "D5"

    # Reglas
    ws = wb.create_sheet("Reglas")
    titulo(ws, "REGLAS DE NEGOCIO | CATÁLOGO", "R01–R18 conservan el código V4; V4-01..V4-10 se renumeraron R19–R28 "
           "(doble referencia Rnn / V4-xx); R29–R41 son nuevas V6.", 7)
    filas = [[r["codigo"], r["regla"], r["criterio"], r["implementacion"], r["objetos"], r["script"], r["origen"]]
             for r in REGLAS_V6]
    rango = tabla_excel(ws, 4, ["Código", "Regla", "Criterio / detalle", "Implementación", "Objetos", "Script", "Antecedente"],
                        filas, [15, 32, 70, 22, 46, 16, 14])
    ws.auto_filter.ref = rango
    ws.freeze_panes = "C5"

    # Resumen
    ws = wb.create_sheet("Resumen")
    titulo(ws, "RESUMEN | CONTEOS POR ESQUEMA", f"Conteo obtenido del catálogo de PostgreSQL al {FECHA}", 6)
    filas = [[e, ESQUEMA_DESC[e], resumen[e]["tablas"], resumen[e]["columnas"], resumen[e]["vistas"], resumen[e]["col_vistas"]]
             for e in ESQUEMAS]
    filas.append(["TOTAL", "", sum(resumen[e]["tablas"] for e in ESQUEMAS), sum(resumen[e]["columnas"] for e in ESQUEMAS),
                  sum(resumen[e]["vistas"] for e in ESQUEMAS), sum(resumen[e]["col_vistas"] for e in ESQUEMAS)])
    tabla_excel(ws, 4, ["Esquema", "Descripción", "Tablas", "Columnas de tablas", "Vistas", "Columnas de vistas"],
                filas, [16, 60, 10, 18, 10, 18], banda=False)
    for c in range(1, 7):
        ws.cell(row=4 + len(filas), column=c).font = Font(bold=True)
    f = 4 + len(filas) + 3
    ws.cell(row=f - 1, column=1, value="Inventario de objetos").font = Font(bold=True, size=12, color=AZUL_TITULO)
    inv = []
    for (e, t), cols in tablas.items():
        inv.append([e, t, "Tabla", OBJETOS.get(f"{e}.{t}", ""), len(cols), conteos.get((e, t))])
    for (e, v), cols in vistas.items():
        inv.append([e, v, "Vista", VISTAS.get(f"{e}.{v}", {}).get("_desc", ("", ""))[0], len(cols), None])
    rango = tabla_excel(ws, f, ["Esquema", "Objeto", "Tipo", "Descripción", "Columnas", "Filas"], inv,
                        [16, 60, 10, 18, 10, 18])
    ws.column_dimensions["B"].width = 36
    ws.column_dimensions["D"].width = 80
    wb.save(XLSX)


# --------------------------------------------------------------------------- Markdown
def md_esc(v):
    return "" if v is None else str(v).replace("|", "\\|").replace("\n", " ")


def escribir_md(tablas, vistas, conteos, resumen):
    L = [f"# TicketUP SA — Diccionario de Datos Final ({VERSION})", "",
         f"**Docente:** {DOCENTE}  ", f"**Integrantes:** {INTEGRANTES}  ", "",
         f"**Fecha:** {FECHA} · **Fuente de verdad:** catálogo real de PostgreSQL `ticketup_tp` "
         "(tablas, columnas, tipos, PK/FK/UK, NOT NULL, CHECK, defaults y vistas) + descripciones curadas de los scripts SQL 01–54 "
         "y del diccionario V4/V5.", "",
         "> **Datos simulados:** las cifras de 2024 (ventas, asistencia, fidelización) y 2025 (objetivos y ventas mensuales) son "
         "SIMULADAS (`origen_dato = 'SIMULADO'`); no representan operaciones reales.  ",
         "> **Moneda:** ARS. Tras el script 34 los importes ficticios cargados en COP se reinterpretaron como ARS, sin conversión (R03).  ",
         "> **Fuera de alcance:** esquema `ticketup_cube_preagg` (técnico de Cube).", "",
         "**Convenciones de Clave:** `PK` clave primaria · `FK→tabla.campo` clave foránea · `UK` UNIQUE · "
         "`PK/FK→tabla.campo` clave primaria y foránea · `-` sin clave.  ",
         "**Convenciones de Regla:** Único/Relación (PK, UK, FK reales) · expresiones CHECK reales · `Rnn` regla de negocio · "
         "Default/IDENTITY · Obligatorio/Admite NULL (NOT NULL real).  ",
         f"**Convención de citas de reglas:** {CONVENCION_DOBLE}. R01–R18 conservan su código V4; R29–R41 son nuevas V6.", "",
         "## Resumen", "",
         "| Esquema | Tablas | Columnas de tablas | Vistas | Columnas de vistas |", "|---|---:|---:|---:|---:|"]
    for e in ESQUEMAS:
        r = resumen[e]
        L.append(f"| {e} | {r['tablas']} | {r['columnas']} | {r['vistas']} | {r['col_vistas']} |")
    L.append(f"| **TOTAL** | {sum(resumen[e]['tablas'] for e in ESQUEMAS)} | {sum(resumen[e]['columnas'] for e in ESQUEMAS)} | "
             f"{sum(resumen[e]['vistas'] for e in ESQUEMAS)} | {sum(resumen[e]['col_vistas'] for e in ESQUEMAS)} |")
    L.append("")

    for e in ESQUEMAS:
        L += [f"## Esquema `{e}`", "", ESQUEMA_DESC[e], ""]
        for (esq, t), cols in tablas.items():
            if esq != e:
                continue
            L += [f"### {esq}.{t}", "", f"{OBJETOS.get(f'{esq}.{t}', '')} *(Filas al {FECHA}: {conteos.get((esq, t)):,})*".replace(",", "."), "",
                  "| Tabla | Campo | Descripción | Tipo | Clave | Regla |", "|---|---|---|---|---|---|"]
            for c in cols:
                L.append("| " + " | ".join(md_esc(x) for x in (t, c["campo"], c["descripcion"], c["tipo"], c["clave"], c["regla"])) + " |")
            L.append("")
        vs = [(k, v) for k, v in vistas.items() if k[0] == e]
        if vs:
            L += [f"### Vistas del esquema `{e}`", ""]
            for (esq, v), cols in vs:
                L += [f"#### {esq}.{v}", "", VISTAS.get(f"{esq}.{v}", {}).get("_desc", ("", ""))[0], "",
                      "| Vista | Campo | Descripción | Tipo | Origen/Cálculo |", "|---|---|---|---|---|"]
                for c in cols:
                    L.append("| " + " | ".join(md_esc(x) for x in (v, c["campo"], c["descripcion"], c["tipo"], c["origen"])) + " |")
                L.append("")

    L += ["## Catálogo de reglas de negocio", "",
          "| Código | Regla | Criterio / detalle | Implementación | Objetos | Script | Antecedente |", "|---|---|---|---|---|---|---|"]
    for r in REGLAS_V6:
        L.append("| " + " | ".join(md_esc(r[k]) for k in ("codigo", "regla", "criterio", "implementacion", "objetos", "script", "origen")) + " |")
    L.append("")
    with open(MD, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L))


# --------------------------------------------------------------------------- main
def main():
    columnas, restricciones, conteos, base, version_pg = leer_catalogo()
    tablas, vistas, faltantes, sobrantes = armar(columnas, restricciones)

    resumen = {e: {"tablas": 0, "columnas": 0, "vistas": 0, "col_vistas": 0} for e in ESQUEMAS}
    for (e, _), cols in tablas.items():
        resumen[e]["tablas"] += 1
        resumen[e]["columnas"] += len(cols)
    for (e, _), cols in vistas.items():
        resumen[e]["vistas"] += 1
        resumen[e]["col_vistas"] += len(cols)
    sin_desc_obj = [f"{e}.{t}" for (e, t) in tablas if not OBJETOS.get(f"{e}.{t}")]
    sin_desc_obj += [f"{e}.{v}" for (e, v) in vistas if not VISTAS.get(f"{e}.{v}", {}).get("_desc")]
    textos = [c["regla"] for cols in tablas.values() for c in cols]
    textos += [c["origen"] for cols in vistas.values() for c in cols]
    textos += [r[k] for r in REGLAS_V6 for k in ("codigo", "regla", "criterio", "implementacion", "objetos")]
    citas_pendientes = sorted({c for t in textos for c in citas_simples(t)})

    escribir_xlsx(tablas, vistas, conteos, resumen, base, version_pg)
    escribir_md(tablas, vistas, conteos, resumen)

    print(f"Base: {base} | {version_pg.split(',')[0]}")
    print(f"{'Esquema':<14}{'Tablas':>8}{'Columnas':>10}{'Vistas':>8}{'Col.vistas':>12}")
    for e in ESQUEMAS:
        r = resumen[e]
        print(f"{e:<14}{r['tablas']:>8}{r['columnas']:>10}{r['vistas']:>8}{r['col_vistas']:>12}")
    print(f"{'TOTAL':<14}{sum(r['tablas'] for r in resumen.values()):>8}{sum(r['columnas'] for r in resumen.values()):>10}"
          f"{sum(r['vistas'] for r in resumen.values()):>8}{sum(r['col_vistas'] for r in resumen.values()):>12}")
    print(f"Reglas de negocio: {len(REGLAS)}")
    print(f"Archivos: {XLSX}\n          {MD}")
    ok = True
    if faltantes:
        ok = False
        print(f"ATENCIÓN: {len(faltantes)} columnas sin descripción/origen:")
        for f in faltantes:
            print("   -", f)
    if sin_desc_obj:
        ok = False
        print("ATENCIÓN: objetos sin descripción:", ", ".join(sin_desc_obj))
    if citas_pendientes:
        ok = False
        print("ATENCIÓN: reglas citadas sin doble referencia V6 / V4:", ", ".join(citas_pendientes))
    print(f"Doble referencia V6 / V4: {len(ALIAS_V4)} reglas ("
          + ", ".join(f"{k} / {v}" for k, v in ALIAS_V4.items()) + ")")
    if sobrantes:
        print(f"Aviso: {len(sobrantes)} entradas curadas que no existen en la base (revisar nombres):")
        for s in sobrantes:
            print("   -", s)
    print("OK: todas las columnas reales tienen descripción." if ok else "REVISAR: hay columnas sin descripción.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
