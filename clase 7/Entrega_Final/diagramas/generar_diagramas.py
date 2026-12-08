"""TicketUP SA | TP Final BI | Generador de diagramas del modelo de datos.

Lee el catálogo de PostgreSQL (solo lectura) y genera:
  01_Modelo_ER_ticketup.drawio                         -> esquema operacional ticketup
  02_Modelo_Dimensional_Constelacion_ticketup_bi.drawio -> constelación de hechos mensuales
  03_Modelo_Estrella_ticketup_dw.drawio                 -> estrella de detalle
  diagramas.md + mermaid/*.mmd                          -> los mismos modelos en Mermaid erDiagram
  validacion_diagramas.txt                              -> controles de XML y cobertura de tablas

Uso:  python generar_diagramas.py      (DSN configurable con la variable TICKETUP_DSN)
"""

from __future__ import annotations

import datetime as dt
import os
import random
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import psycopg
from psycopg import sql

DSN = os.environ.get("TICKETUP_DSN", "postgresql://postgres@127.0.0.1:55432/ticketup_tp")
SALIDA = Path(__file__).resolve().parent
HOY = dt.date.today()

ARCH_ER = "01_Modelo_ER_ticketup.drawio"
ARCH_BI = "02_Modelo_Dimensional_Constelacion_ticketup_bi.drawio"
ARCH_DW = "03_Modelo_Estrella_ticketup_dw.drawio"


# --------------------------------------------------------------------------- catálogo
@dataclass
class Columna:
    nombre: str
    tipo: str
    not_null: bool


@dataclass
class FK:
    nombre: str
    columnas: list[str]
    tabla_ref: str
    columnas_ref: list[str]


@dataclass
class Tabla:
    esquema: str
    nombre: str
    tipo: str  # r = tabla, v = vista
    columnas: list[Columna] = field(default_factory=list)
    pk: list[str] = field(default_factory=list)
    unicos: list[list[str]] = field(default_factory=list)
    fks: list[FK] = field(default_factory=list)
    filas: int | None = None

    @property
    def es_vista(self) -> bool:
        return self.tipo in ("v", "m")

    def col(self, nombre: str) -> Columna:
        return next(c for c in self.columnas if c.nombre == nombre)

    def es_fk(self, col: str) -> bool:
        return any(col in f.columnas for f in self.fks)

    def es_unico_simple(self, col: str) -> bool:
        return [col] in self.unicos

    def fk_opcional(self, fk: FK) -> bool:
        return any(not self.col(c).not_null for c in fk.columnas)

    def fk_uno_a_uno(self, fk: FK) -> bool:
        cols = set(fk.columnas)
        return cols == set(self.pk) or any(cols == set(u) for u in self.unicos)


@dataclass
class Esquema:
    nombre: str
    tablas: dict[str, Tabla]
    dependencias: dict[str, list[str]]  # vista -> tablas/vistas del mismo esquema que lee
    fuentes: dict[str, list[tuple[str, str]]] = field(default_factory=dict)  # vista -> (esquema, relación), todas

    def total_dependencias(self) -> int:
        return sum(len(v) for v in self.fuentes.values())

    @property
    def tablas_base(self) -> list[Tabla]:
        return [t for t in self.tablas.values() if not t.es_vista]

    @property
    def vistas(self) -> list[Tabla]:
        return [t for t in self.tablas.values() if t.es_vista]

    def total_fks(self) -> int:
        return sum(len(t.fks) for t in self.tablas_base)


def cargar_esquema(conn: psycopg.Connection, esquema: str, contar_filas: bool = False) -> Esquema:
    cur = conn.cursor()
    cur.execute(
        """SELECT c.relname, c.relkind
             FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = %s AND c.relkind IN ('r', 'p', 'v', 'm')
            ORDER BY c.relname""",
        (esquema,),
    )
    tablas = {nombre: Tabla(esquema, nombre, "r" if k == "p" else k) for nombre, k in cur.fetchall()}

    cur.execute(
        """SELECT c.relname, a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull
             FROM pg_attribute a
             JOIN pg_class c ON c.oid = a.attrelid
             JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = %s AND a.attnum > 0 AND NOT a.attisdropped
            ORDER BY c.relname, a.attnum""",
        (esquema,),
    )
    for rel, col, tipo, nn in cur.fetchall():
        if rel in tablas:
            tablas[rel].columnas.append(Columna(col, tipo, nn))

    cur.execute(
        """SELECT con.conname, con.contype, cl.relname,
                  ARRAY(SELECT a.attname FROM unnest(con.conkey) WITH ORDINALITY k(n, o)
                          JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = k.n
                         ORDER BY k.o)::text[],
                  rcl.relname, rns.nspname,
                  ARRAY(SELECT a.attname FROM unnest(con.confkey) WITH ORDINALITY k(n, o)
                          JOIN pg_attribute a ON a.attrelid = con.confrelid AND a.attnum = k.n
                         ORDER BY k.o)::text[]
             FROM pg_constraint con
             JOIN pg_class cl ON cl.oid = con.conrelid
             JOIN pg_namespace ns ON ns.oid = cl.relnamespace
             LEFT JOIN pg_class rcl ON rcl.oid = con.confrelid
             LEFT JOIN pg_namespace rns ON rns.oid = rcl.relnamespace
            WHERE ns.nspname = %s AND con.contype IN ('p', 'u', 'f')
            ORDER BY cl.relname, con.conname""",
        (esquema,),
    )
    for conname, tipo, rel, cols, ref_rel, ref_esq, ref_cols in cur.fetchall():
        t = tablas[rel]
        if tipo == "p":
            t.pk = list(cols)
        elif tipo == "u":
            t.unicos.append(list(cols))
        elif ref_esq == esquema:
            t.fks.append(FK(conname, list(cols), ref_rel, list(ref_cols)))
        else:
            print(f"  AVISO: {esquema}.{rel}.{conname} referencia otro esquema ({ref_esq}); se omite")

    # Dependencias reales de cada vista: reglas de reescritura (pg_rewrite) y sus referencias en pg_depend.
    cur.execute(
        """SELECT DISTINCT v.relname, rn.nspname, r.relname
             FROM pg_rewrite rw
             JOIN pg_class v ON v.oid = rw.ev_class
             JOIN pg_namespace vn ON vn.oid = v.relnamespace
             JOIN pg_depend d ON d.classid = 'pg_rewrite'::regclass AND d.objid = rw.oid
                             AND d.refclassid = 'pg_class'::regclass
             JOIN pg_class r ON r.oid = d.refobjid
             JOIN pg_namespace rn ON rn.oid = r.relnamespace
            WHERE vn.nspname = %s AND r.oid <> v.oid AND r.relkind IN ('r', 'p', 'v', 'm', 'f')
            ORDER BY 1, 2, 3""",
        (esquema,),
    )
    dependencias: dict[str, list[str]] = {}
    fuentes: dict[str, list[tuple[str, str]]] = {}
    for vista, esq_ref, tabla in cur.fetchall():
        fuentes.setdefault(vista, []).append((esq_ref, tabla))
        if esq_ref == esquema:
            dependencias.setdefault(vista, []).append(tabla)

    if contar_filas:
        for t in tablas.values():
            if not t.es_vista:
                cur.execute(sql.SQL("SELECT count(*) FROM {}.{}").format(sql.Identifier(esquema), sql.Identifier(t.nombre)))
                t.filas = cur.fetchone()[0]
    return Esquema(esquema, tablas, dependencias, fuentes)


def tipo_corto(tipo: str) -> str:
    t = tipo.replace("timestamp with time zone", "timestamptz")
    t = t.replace("timestamp without time zone", "timestamp")
    t = re.sub(r"timestamp\((\d)\) with time zone", r"timestamptz(\1)", t)
    t = re.sub(r"timestamp\((\d)\) without time zone", r"timestamp(\1)", t)
    t = t.replace("character varying", "varchar").replace("character(", "char(")
    return t


def tipo_mermaid(tipo: str) -> str:
    return re.sub(r"\(.*?\)", "", tipo_corto(tipo)).replace(" ", "_")


def sid(*partes: str) -> str:
    return "__".join(re.sub(r"[^A-Za-z0-9_]", "_", p) for p in partes)


# --------------------------------------------------------------------------- draw.io
class Drawio:
    def __init__(self, id_diagrama: str, nombre: str):
        self.id_diagrama = id_diagrama
        self.nombre = nombre
        self.celdas: list[ET.Element] = []
        self.cajas: dict[str, tuple[float, float, float, float]] = {}  # id -> caja absoluta (x, y, w, h)
        self.resumen_consumo: dict[str, int] = {}
        self.max_x = 0.0
        self.max_y = 0.0

    @staticmethod
    def _n(v: float) -> str:
        return str(int(round(v)))

    def vertice(self, id_: str, valor: str, estilo: str, x: float, y: float, w: float, h: float,
                parent: str = "1", alternativo: bool = False, absoluto: tuple[float, float] | None = None) -> str:
        c = ET.Element("mxCell", id=id_, value=valor, style=estilo, vertex="1", parent=parent)
        g = ET.SubElement(c, "mxGeometry", {"x": self._n(x), "y": self._n(y), "width": self._n(w),
                                            "height": self._n(h), "as": "geometry"})
        if alternativo:
            ET.SubElement(g, "mxRectangle", {"width": self._n(w), "height": self._n(h), "as": "alternateBounds"})
        self.celdas.append(c)
        ax, ay = absoluto if absoluto else (x, y)
        if parent == "1" or absoluto:
            self.cajas[id_] = (ax, ay, w, h)
            self.max_x = max(self.max_x, ax + w)
            self.max_y = max(self.max_y, ay + h)
        return id_

    def arista(self, id_: str, valor: str, estilo: str, origen: str, destino: str,
               puntos: list[tuple[float, float]] | None = None) -> str:
        c = ET.Element("mxCell", id=id_, value=valor, style=estilo, edge="1", parent="1",
                       source=origen, target=destino)
        g = ET.SubElement(c, "mxGeometry", {"relative": "1", "as": "geometry"})
        if puntos:
            arr = ET.SubElement(g, "Array", {"as": "points"})
            for px, py in puntos:
                ET.SubElement(arr, "mxPoint", {"x": self._n(px), "y": self._n(py)})
        self.celdas.append(c)
        return id_

    def fondo(self, id_: str, titulo: str, x: float, y: float, w: float, h: float, relleno: str, borde: str,
              titulo_abajo: bool = False) -> str:
        """Zona de fondo con título; se dibuja antes que su contenido para quedar detrás."""
        estilo = (f"rounded=1;arcSize=2;whiteSpace=wrap;html=1;fillColor={relleno};strokeColor={borde};"
                  f"strokeWidth=2;dashed=1;dashPattern=12 6;align=left;"
                  f"verticalAlign={'bottom' if titulo_abajo else 'top'};spacingLeft=20;spacingTop=12;"
                  "spacingBottom=12;fontFamily=Arial;fontSize=20;fontStyle=1;fontColor=#7A5A12;")
        return self.vertice(id_, titulo, estilo, x, y, w, h)

    def texto(self, id_: str, html: str, x: float, y: float, w: float, h: float, tam: int = 14,
              color: str = "#264255", negrita: bool = False, alinear: str = "left") -> str:
        estilo = (f"text;html=1;whiteSpace=wrap;align={alinear};verticalAlign=middle;strokeColor=none;"
                  f"fillColor=none;fontFamily=Arial;fontSize={tam};fontColor={color};"
                  f"fontStyle={1 if negrita else 0};")
        return self.vertice(id_, html, estilo, x, y, w, h)

    def nota(self, id_: str, html: str, x: float, y: float, w: float, h: float,
             relleno: str = "#FFFBEA", borde: str = "#C9A53A") -> str:
        estilo = (f"shape=note;size=18;whiteSpace=wrap;html=1;fillColor={relleno};strokeColor={borde};"
                  "strokeWidth=1.5;align=left;verticalAlign=top;spacingLeft=12;spacingTop=8;spacingRight=12;"
                  "fontFamily=Arial;fontSize=13;fontColor=#263238;")
        return self.vertice(id_, html, estilo, x, y, w, h)

    def guardar(self, ruta: Path) -> None:
        mxfile = ET.Element("mxfile", host="app.diagrams.net", agent="generar_diagramas.py (TicketUP SA)",
                            modified=dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                            version="24.7.17", type="device")
        diagrama = ET.SubElement(mxfile, "diagram", id=self.id_diagrama, name=self.nombre)
        modelo = ET.SubElement(diagrama, "mxGraphModel", dx="1600", dy="1000", grid="1", gridSize="10",
                               guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1",
                               pageScale="1", pageWidth=self._n(self.max_x + 80),
                               pageHeight=self._n(self.max_y + 80), math="0", shadow="0")
        raiz = ET.SubElement(modelo, "root")
        ET.SubElement(raiz, "mxCell", id="0")
        ET.SubElement(raiz, "mxCell", id="1", parent="0")
        raiz.extend(self.celdas)
        ET.indent(mxfile, space="  ")
        xml = "<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(mxfile, encoding="unicode") + "\n"
        ruta.write_text(xml, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------- tablas en draw.io
ALTO_ENC = 30
ALTO_FILA = 24


@dataclass
class Colores:
    encabezado: str
    borde: str
    fondo_area: str = "#FFFFFF"


def titulo_tabla(t: Tabla) -> str:
    return f"«vista» {t.nombre}" if t.es_vista else t.nombre


def etiqueta_clave(t: Tabla, col: str, marcas: dict[str, str]) -> str:
    partes = []
    if col in t.pk:
        partes.append("PK")
    if t.es_fk(col):
        partes.append("FK")
    if col not in t.pk and t.es_unico_simple(col):
        partes.append("UQ")
    if col in marcas:
        partes.append(marcas[col])
    return " ".join(partes)


def medir_tabla(t: Tabla, marcas: dict[str, str] | None = None) -> tuple[float, float, float, float]:
    """Devuelve (ancho total, alto, ancho columna clave, ancho columna tipo)."""
    marcas = marcas or {}
    ancho_clave = max([40] + [len(etiqueta_clave(t, c.nombre, marcas)) * 7.5 + 14 for c in t.columnas])
    ancho_nombre = max(len(c.nombre) for c in t.columnas) * 7.3 + 18
    ancho_tipo = max(len(tipo_corto(c.tipo)) for c in t.columnas) * 6.6 + 16
    ancho = max(ancho_clave + ancho_nombre + ancho_tipo, len(titulo_tabla(t)) * 8.4 + 30, 250)
    return ancho, ALTO_ENC + ALTO_FILA * len(t.columnas), ancho_clave, ancho_tipo


def dibujar_tabla(dz: Drawio, t: Tabla, x: float, y: float, colores: Colores, parent: str = "1",
                  marcas: dict[str, str] | None = None, ancho: float | None = None,
                  origen_abs: tuple[float, float] = (0, 0)) -> tuple[str, dict[str, str]]:
    marcas = marcas or {}
    w, h, ancho_clave, ancho_tipo = medir_tabla(t, marcas)
    w = max(w, ancho or 0)
    ancho_nombre = w - ancho_clave - ancho_tipo
    id_t = sid("tbl", t.esquema, t.nombre)
    estilo = ("shape=table;startSize=30;container=1;collapsible=1;childLayout=tableLayout;fixedRows=1;"
              "rowLines=0;fontStyle=1;align=center;resizeLast=1;html=1;fontFamily=Arial;fontSize=13;"
              f"fillColor={colores.encabezado};swimlaneFillColor=#FFFFFF;strokeColor={colores.borde};"
              f"strokeWidth={'2' if not t.es_vista else '2;dashed=1;dashPattern=8 4'};fontColor=#17334B;")
    dz.vertice(id_t, titulo_tabla(t), estilo, x, y, w, h, parent=parent,
               absoluto=(origen_abs[0] + x, origen_abs[1] + y))
    filas: dict[str, str] = {}
    base_celda = ("shape=partialRectangle;connectable=0;fillColor=none;top=0;left=0;bottom=0;right=0;"
                  "overflow=hidden;html=1;whiteSpace=wrap;fontFamily=Arial;")
    for i, c in enumerate(t.columnas):
        id_f = sid("col", t.esquema, t.nombre, c.nombre)
        filas[c.nombre] = id_f
        es_pk, es_fk = c.nombre in t.pk, t.es_fk(c.nombre)
        dz.vertice(id_f, "", "shape=tableRow;horizontal=0;startSize=0;swimlaneHead=0;swimlaneBody=0;"
                   "fillColor=none;collapsible=0;dropTarget=0;points=[[0,0.5],[1,0.5]];portConstraint=eastwest;"
                   f"top=0;left=0;right=0;bottom={1 if (es_pk and i + 1 < len(t.columnas) and t.columnas[i + 1].nombre not in t.pk) else 0};"
                   "html=1;fontFamily=Arial;fontSize=12;",
                   0, ALTO_ENC + i * ALTO_FILA, w, ALTO_FILA, parent=id_t)
        dz.vertice(id_f + "__k", etiqueta_clave(t, c.nombre, marcas),
                   base_celda + "fontStyle=1;fontSize=11;fontColor=#8A4B08;align=center;",
                   0, 0, ancho_clave, ALTO_FILA, parent=id_f, alternativo=True)
        estilo_nombre = (1 if es_pk else 0) + (4 if es_pk else 0) + (2 if es_fk else 0)
        dz.vertice(id_f + "__n", c.nombre,
                   base_celda + f"align=left;spacingLeft=6;fontSize=12;fontColor=#1F2D3A;fontStyle={estilo_nombre};",
                   ancho_clave, 0, ancho_nombre, ALTO_FILA, parent=id_f, alternativo=True)
        dz.vertice(id_f + "__t", tipo_corto(c.tipo) + ("" if c.not_null or es_pk else " ?"),
                   base_celda + "align=left;spacingLeft=4;fontSize=11;fontColor=#6B7B8C;",
                   ancho_clave + ancho_nombre, 0, ancho_tipo, ALTO_FILA, parent=id_f, alternativo=True)
    return id_t, filas


def flechas_er(t: Tabla, fk: FK) -> tuple[str, str]:
    """(flecha del lado hijo, flecha del lado padre) en notación pata de gallo de draw.io."""
    hijo = "ERzeroToOne" if t.fk_uno_a_uno(fk) else "ERzeroToMany"
    padre = "ERzeroToOne" if t.fk_opcional(fk) else "ERmandOne"
    return hijo, padre


# --------------------------------------------------------------------------- 1. ER operacional
AREAS_ER = [
    # (clave, título, colores, columnas internas de tablas)
    ("catalogo", "Catálogo y eventos", Colores("#DAE8FC", "#6C8EBF", "#F3F7FD"),
     [["pais", "organizacion_deportiva", "tipo_ticket"], ["evento"]]),
    ("venues", "Venues, sectores y ubicaciones", Colores("#FFF2CC", "#D6B656", "#FFFBEF"),
     [["ubicacion_evento", "aforo_sector"], ["localidad"], ["asignacion_localidad", "historial_relocalizacion"]]),
    ("usuarios", "Usuarios y equipos / fidelidad", Colores("#E1D5E7", "#9673A6", "#F8F4FA"),
     [["usuario", "usuario_equipo"], ["equipo", "equipo_evento"]]),
    ("staging", "Staging (carga del CSV)", Colores("#EEEEEE", "#7A7A7A", "#FAFAFA"),
     [["stg_scanned_tickets"]]),
    ("compras", "Compras, tickets y pagos", Colores("#D5E8D4", "#82B366", "#F4FAF3"),
     [["compra", "detalle_compra"], ["ticket", "pago_ticket"]]),
    ("qr", "QR y accesos", Colores("#F8CECC", "#B85450", "#FDF5F4"),
     [["credencial_qr"], ["registro_acceso"]]),
]
GRILLA_ER = [["catalogo", "venues", "usuarios"], ["staging", "compras", "qr"]]


def generar_er(esq: Esquema) -> Drawio:
    dz = Drawio("er_ticketup_final", "ER operacional - esquema ticketup")
    areas = {clave: (titulo, col, [[n for n in c if n in esq.tablas] for c in cols])
             for clave, titulo, col, cols in AREAS_ER}
    ubicadas = {n for _, _, cols in areas.values() for c in cols for n in c}
    faltantes = sorted(t.nombre for t in esq.tablas_base if t.nombre not in ubicadas)
    grilla = [fila[:] for fila in GRILLA_ER]
    if faltantes:
        print(f"  AVISO: tablas sin área asignada -> 'Otras tablas': {faltantes}")
        areas["otras"] = ("Otras tablas", Colores("#F5F5F5", "#999999", "#FFFFFF"),
                          [faltantes[i::3] for i in range(min(3, len(faltantes)))])
        grilla.append(["otras"])
    configuradas = {n for _, _, _, cols in AREAS_ER for c in cols for n in c}
    for n in sorted(configuradas - set(esq.tablas)):
        print(f"  AVISO: la tabla configurada {n} no existe en la base")

    PAD, GAP_X, GAP_Y, ENC_AREA = 22, 46, 34, 38
    medidas = {t.nombre: medir_tabla(t) for t in esq.tablas_base}
    tam_area: dict[str, tuple[float, float, list[float]]] = {}
    for clave, (_, _, cols) in areas.items():
        anchos = [max(medidas[n][0] for n in c) for c in cols if c]
        altos = [sum(medidas[n][1] for n in c) + GAP_Y * (len(c) - 1) for c in cols if c]
        tam_area[clave] = (2 * PAD + sum(anchos) + GAP_X * (len(anchos) - 1),
                           ENC_AREA + 2 * PAD + max(altos), anchos)

    ancho_col = [max(tam_area[f[i]][0] for f in grilla if i < len(f)) for i in range(max(map(len, grilla)))]
    alto_fila = [max(tam_area[c][1] for c in f) for f in grilla]
    X0, Y0, SEP = 60, 250, 70

    total_rel = esq.total_fks()
    dz.texto("titulo", "MODELO ENTIDAD-RELACIÓN | TICKETUP SA | ESQUEMA OPERACIONAL <i>ticketup</i>",
             X0, 30, 2400, 50, tam=32, color="#183B57", negrita=True)
    dz.texto("subtitulo", f"Generado desde el catálogo de PostgreSQL (base ticketup_tp) el {HOY:%d/%m/%Y} · "
             f"{len(esq.tablas_base)} tablas · {total_rel} claves foráneas · agrupado por área funcional",
             X0, 88, 2400, 36, tam=19, color="#557189")
    dz.texto("leyenda", "<b>PK</b> clave primaria (subrayada) · <b>FK</b> clave foránea (cursiva) · "
             "<b>UQ</b> única · tipo con <b>?</b> = admite NULL · pata de gallo = muchos, barra = uno, "
             "círculo = opcional · las relaciones salen de la columna FK y llegan a la PK referenciada",
             X0, 132, 2400, 34, tam=16, color="#264255")
    dz.texto("leyenda2", "Áreas: azul catálogo y eventos · amarillo venues y ubicaciones · violeta usuarios, "
             "equipos y fidelidad · verde compras, tickets y pagos · rojo QR y accesos · gris staging (sin FK, "
             "es la fuente plana que puebla catálogo, usuarios y tickets)",
             X0, 168, 2400, 34, tam=16, color="#264255")

    filas_por_tabla: dict[str, dict[str, str]] = {}
    y = Y0
    for i_f, fila in enumerate(grilla):
        x = X0
        for i_c, clave in enumerate(fila):
            titulo, colores, cols = areas[clave]
            w_a, h_a = ancho_col[i_c], alto_fila[i_f]
            id_a = sid("area", clave)
            dz.vertice(id_a, titulo,
                       f"swimlane;startSize={ENC_AREA};html=1;whiteSpace=wrap;fontFamily=Arial;fontSize=17;"
                       f"fontStyle=1;fontColor=#183B57;align=left;spacingLeft=14;rounded=1;arcSize=1;"
                       f"fillColor={colores.encabezado};swimlaneFillColor={colores.fondo_area};"
                       f"strokeColor={colores.borde};strokeWidth=2;container=1;collapsible=0;",
                       x, y, w_a, h_a)
            anchos = tam_area[clave][2]
            cx = PAD + (w_a - tam_area[clave][0]) / 2
            for c, ancho in zip([c for c in cols if c], anchos):
                cy = ENC_AREA + PAD
                for n in c:
                    t = esq.tablas[n]
                    _, filas = dibujar_tabla(dz, t, cx, cy, colores, parent=id_a, ancho=ancho,
                                             origen_abs=(x, y))
                    filas_por_tabla[n] = filas
                    cy += medidas[n][1] + GAP_Y
                cx += ancho + GAP_X
            x += w_a + SEP
        y += alto_fila[i_f] + SEP

    for t in esq.tablas_base:
        for fk in t.fks:
            hijo, padre = flechas_er(t, fk)
            dz.arista(sid("fk", t.esquema, fk.nombre), "",
                      "edgeStyle=entityRelationEdgeStyle;html=1;rounded=0;fontSize=11;strokeColor=#4F5F6F;"
                      f"strokeWidth=1.5;startArrow={hijo};startFill=0;startSize=10;endArrow={padre};"
                      "endFill=0;endSize=10;",
                      filas_por_tabla[t.nombre][fk.columnas[0]],
                      filas_por_tabla[fk.tabla_ref][fk.columnas_ref[0]])
    return dz


# --------------------------------------------------------------------------- estilos dimensionales
COL_DIM = Colores("#DAE8FC", "#527BA8")
COL_HECHO = Colores("#D5E8D4", "#538C68")
COL_VISTA = Colores("#FFF2CC", "#CE983B")


def estilo_arista_dim(salida: tuple[float, float] | None, entrada: tuple[float, float] | None,
                      hijo: str, padre: str, punteada: bool = False) -> str:
    e = ("edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontFamily=Arial;fontSize=12;fontColor=#34495E;"
         "labelBackgroundColor=#FFFFFF;strokeWidth=2;"
         f"strokeColor={'#B08A2E' if punteada else '#586D86'};startArrow={hijo};startFill=0;startSize=11;"
         f"endArrow={padre};endFill={1 if padre == 'block' else 0};endSize=11;")
    if punteada:
        e += "dashed=1;dashPattern=8 4;"
    if salida:
        e += f"exitX={salida[0]};exitY={salida[1]};exitDx=0;exitDy=0;"
    if entrada:
        e += f"entryX={entrada[0]};entryY={entrada[1]};entryDx=0;entryDy=0;"
    return e


def aristas_fk_dim(dz: Drawio, esq: Esquema, anclas: dict[tuple[str, str], tuple]) -> int:
    n = 0
    for t in esq.tablas_base:
        for fk in t.fks:
            hijo, padre = flechas_er(t, fk)
            salida, entrada = anclas.get((t.nombre, fk.tabla_ref + ":" + ",".join(fk.columnas)),
                                         anclas.get((t.nombre, fk.tabla_ref), (None, None)))
            dz.arista(sid("fk", t.esquema, fk.nombre), ", ".join(fk.columnas),
                      estilo_arista_dim(salida, entrada, hijo, padre),
                      sid("tbl", t.esquema, t.nombre), sid("tbl", t.esquema, fk.tabla_ref))
            n += 1
    return n


# --------------------------------------------------------------------------- rutas de dependencias de vistas
COL_FUENTE = Colores("#F2F2F2", "#8C8C8C")


@dataclass
class Ruta:
    """Arista punteada 'la vista lee la tabla' con anclas en un lado de cada caja y puntos de paso ortogonales."""
    id: str
    origen: str
    destino: str
    lado_o: str  # L, R, T, B
    lado_d: str
    fo: float = 0.5
    fd: float = 0.5
    clave_o: float | None = None
    clave_d: float | None = None
    puntos: list[tuple[float, float]] = field(default_factory=list)


def punto_ancla(dz: Drawio, celda: str, lado: str, f: float) -> tuple[float, float]:
    x, y, w, h = dz.cajas[celda]
    return {"L": (x, y + f * h), "R": (x + w, y + f * h), "T": (x + f * w, y), "B": (x + f * w, y + h)}[lado]


def restriccion(lado: str, f: float) -> tuple[float, float]:
    return {"L": (0, f), "R": (1, f), "T": (f, 0), "B": (f, 1)}[lado]


def repartir_anclas(dz: Drawio, rutas: list[Ruta]) -> None:
    """Distribuye las anclas de cada lado de cada caja, ordenadas según la posición del otro extremo."""
    grupos: dict[tuple[str, str], list[tuple[Ruta, str]]] = {}
    for r in rutas:
        grupos.setdefault((r.origen, r.lado_o), []).append((r, "o"))
        grupos.setdefault((r.destino, r.lado_d), []).append((r, "d"))
    for (_, lado), extremos in grupos.items():
        def clave(e: tuple[Ruta, str]) -> tuple[float, str]:
            r, cual = e
            k = r.clave_o if cual == "o" else r.clave_d
            if k is None:
                x, y, w, h = dz.cajas[r.destino if cual == "o" else r.origen]
                k = y + h / 2 if lado in "LR" else x + w / 2
            return k, r.id
        extremos.sort(key=clave)
        for i, (r, cual) in enumerate(extremos):
            setattr(r, "f" + cual, round((i + 1) / (len(extremos) + 1), 3))


def _cruces(tramos: list[tuple[float, float]], orden: list[int]) -> int:
    c = 0
    for a in range(len(orden)):
        i = orden[a]
        lo_i, hi_i = sorted(tramos[i])
        for b in range(a + 1, len(orden)):
            j = orden[b]
            lo_j, hi_j = sorted(tramos[j])
            if lo_i < tramos[j][0] < hi_i:
                c += 1
            if lo_j < tramos[i][1] < hi_j:
                c += 1
    return c


def ordenar_canales(tramos: list[tuple[float, float]]) -> tuple[list[int], int]:
    """Orden de canales verticales (de izquierda a derecha) que minimiza cruces; búsqueda local determinística."""
    n = len(tramos)
    if n <= 1:
        return list(range(n)), 0
    rnd = random.Random(20261207)
    inicios = [sorted(range(n), key=lambda i: (tramos[i][1], tramos[i][0])),
               sorted(range(n), key=lambda i: (tramos[i][0], tramos[i][1])),
               sorted(range(n), key=lambda i: (-tramos[i][1], tramos[i][0]))]
    for _ in range(25):
        inicios.append(rnd.sample(range(n), n))
    mejor: tuple[int, list[int]] | None = None
    for inicio in inicios:
        orden = list(inicio)
        c = _cruces(tramos, orden)
        mejora = True
        while mejora and c > 0:
            mejora = False
            for a in range(n):
                for b in range(a + 1, n):
                    orden[a], orden[b] = orden[b], orden[a]
                    c2 = _cruces(tramos, orden)
                    if c2 < c:
                        c, mejora = c2, True
                    else:
                        orden[a], orden[b] = orden[b], orden[a]
        if mejor is None or c < mejor[0]:
            mejor = (c, orden[:])
    return mejor[1], mejor[0]


PASO_CANAL = 18


def ancho_hueco(n_canales: int) -> float:
    return 90 + max(0, n_canales - 1) * PASO_CANAL


def canales(tramos: dict[str, tuple[float, float]], x_ini: float, x_fin: float) -> tuple[dict[str, float], int]:
    """Asigna una x de canal vertical a cada tramo (y donde entra por la izquierda, y donde sale por la derecha)."""
    claves = sorted(tramos)
    orden, n_cruces = ordenar_canales([tramos[k] for k in claves])
    paso = min(PASO_CANAL, (x_fin - x_ini - 40) / max(1, len(orden) - 1))
    x0 = (x_ini + x_fin) / 2 - paso * (len(orden) - 1) / 2
    return {claves[i]: x0 + pos * paso for pos, i in enumerate(orden)}, n_cruces


def estilo_dependencia(salida: tuple[float, float], entrada: tuple[float, float]) -> str:
    return ("edgeStyle=none;rounded=1;html=1;strokeWidth=1.6;strokeColor=#B08A2E;dashed=1;dashPattern=7 4;"
            "startArrow=none;endArrow=block;endFill=1;endSize=9;jumpStyle=arc;jumpSize=10;"
            f"exitX={salida[0]};exitY={salida[1]};exitDx=0;exitDy=0;"
            f"entryX={entrada[0]};entryY={entrada[1]};entryDx=0;entryDy=0;")


def dibujar_rutas(dz: Drawio, rutas: list[Ruta]) -> None:
    for r in rutas:
        dz.arista(r.id, "", estilo_dependencia(restriccion(r.lado_o, r.fo), restriccion(r.lado_d, r.fd)),
                  r.origen, r.destino, r.puntos)


def id_relacion(esq_vista: str, esquema: str, nombre: str, vistas_dibujadas: set[str]) -> str:
    """Celda que representa una relación: tabla/vista dibujada con columnas o caja compacta de fuente."""
    if esquema == esq_vista and nombre in vistas_dibujadas:
        return sid("tbl", esquema, nombre)
    return sid("src", esquema, nombre)


def dibujar_fuente(dz: Drawio, esquema: str, nombre: str, x: float, y: float, w: float, h: float) -> str:
    valor = (f'<span style="font-size:11px;color:#6B6B6B;">{esquema}.</span><br>'
             f'<b style="font-size:14px;">{nombre}</b>')
    estilo = ("rounded=1;arcSize=14;whiteSpace=wrap;html=1;fillColor=#F2F2F2;strokeColor=#8C8C8C;strokeWidth=1.5;"
              "fontFamily=Arial;fontSize=14;fontColor=#3A3A3A;align=center;verticalAlign=middle;")
    return dz.vertice(sid("src", esquema, nombre), valor, estilo, x, y, w, h)


def apilar(items: list[tuple[str, float, float]], gap: float) -> dict[str, float]:
    """Ubica cajas en una columna cerca de su centro deseado sin superponerlas. items: (clave, centro, alto)."""
    bloques: list[tuple[list[tuple[str, float, float]], float]] = []
    for it in sorted(items, key=lambda t: (t[1], t[0])):
        bloques.append(([it], it[1] - it[2] / 2))
        while len(bloques) > 1:
            (a, ya), (b, yb) = bloques[-2], bloques[-1]
            if ya + sum(i[2] for i in a) + gap * len(a) <= yb:
                break
            juntos = a + b
            alto = sum(i[2] for i in juntos) + gap * (len(juntos) - 1)
            bloques[-2:] = [(juntos, sum(i[1] for i in juntos) / len(juntos) - alto / 2)]
    tops: dict[str, float] = {}
    for its, y in bloques:
        for it in its:
            tops[it[0]] = y
            y += it[2] + gap
    return tops


def niveles_vistas(esq: Esquema, vistas: set[str]) -> dict[str, int]:
    nivel: dict[str, int] = {}

    def calc(v: str) -> int:
        if v not in nivel:
            nivel[v] = 1
            nivel[v] = 1 + max((calc(p) for p in esq.dependencias.get(v, []) if p in vistas), default=0)
        return nivel[v]

    for v in vistas:
        calc(v)
    return nivel


W_FUENTE, H_FUENTE, GAP_PILA = 230, 52, 46
# Orden vertical de las vistas de nivel 1 (las de nivel 2 se ubican junto a la vista que leen).
ORDEN_CONSUMO = ["vw_asistencia_2024", "vw_fidelizacion_detalle_2024", "vw_detalle_ventas_2024",
                 "vw_ventas_eventos_2024"]


def zona_consumo(dz: Drawio, esq: Esquema, vistas: list[str], titulo: str, subtitulo: str,
                 x0: float, y0: float, ancho_min: float) -> dict[str, int]:
    """Zona con vistas en columnas por nivel (nivel 1 lee solo tablas; nivel 2 lee otra vista) y cajas compactas
    para las tablas fuente que no pertenecen a la zona. Aristas punteadas ruteadas por canales sin pisar cajas."""
    vset = set(vistas)
    nivel = niveles_vistas(esq, vset)
    nodos: dict[str, dict] = {}
    for v in vistas:
        w, h, _, _ = medir_tabla(esq.tablas[v])
        orden = ORDEN_CONSUMO.index(v) if v in ORDEN_CONSUMO else len(ORDEN_CONSUMO) + vistas.index(v)
        nodos[sid("tbl", esq.nombre, v)] = {"col": nivel[v], "w": w, "h": h, "vista": esq.tablas[v], "orden": orden}
    deps: list[tuple[str, str, str, str, str]] = []  # (celda origen, celda vista, vista, esquema fuente, fuente)
    for v in vistas:
        for e, n in esq.fuentes.get(v, []):
            c = id_relacion(esq.nombre, e, n, vset)
            deps.append((c, sid("tbl", esq.nombre, v), v, e, n))
            if c not in nodos:
                nodos[c] = {"col": None, "w": W_FUENTE, "h": H_FUENTE, "fuente": (e, n), "consumidores": []}
            if "fuente" in nodos[c]:
                nodos[c]["consumidores"].append(sid("tbl", esq.nombre, v))
    for nd in nodos.values():
        if "fuente" in nd:
            nd["col"] = 0
    ncol = max(nd["col"] for nd in nodos.values()) + 1

    # ---- posiciones horizontales: ancho de columna + hueco con un canal por arista que lo atraviesa
    cruces_hueco = [0] * max(1, ncol - 1)
    for c_o, c_d, *_ in deps:
        for g in range(nodos[c_o]["col"], nodos[c_d]["col"]):
            cruces_hueco[g] += 1
    ancho_col = [max(nd["w"] for nd in nodos.values() if nd["col"] == k) for k in range(ncol)]
    xs = [x0]
    for k in range(1, ncol):
        xs.append(xs[-1] + ancho_col[k - 1] + ancho_hueco(cruces_hueco[k - 1]))
    x_fin = xs[-1] + ancho_col[-1]
    if x_fin - x0 < ancho_min:  # repartir el sobrante en los huecos para ocupar el ancho del diagrama
        extra = (ancho_min - (x_fin - x0)) / max(1, ncol - 1)
        xs = [x + i * extra for i, x in enumerate(xs)]
        x_fin = xs[-1] + ancho_col[-1]

    # ---- posiciones verticales
    y_cont = y0 + 120
    top: dict[str, float] = {}

    def centro(c: str) -> float:
        return top[c] + nodos[c]["h"] / 2

    for k in range(1, ncol):
        vk = sorted((c for c, nd in nodos.items() if nd["col"] == k and "vista" in nd), key=lambda c: nodos[c]["orden"])
        if k == 1:
            y = y_cont
            for c in vk:
                top[c] = y
                y += nodos[c]["h"] + GAP_PILA
        else:
            items = []
            for c in vk:
                padres = [o for o, d, *_ in deps if d == c and o in top]
                deseado = sum(centro(p) for p in padres) / len(padres) if padres else y_cont
                items.append((c, deseado, nodos[c]["h"]))
            top.update(apilar(items, GAP_PILA))
    items = []
    for c, nd in nodos.items():
        if nd["col"] == 0:
            cons = [d for o, d, *_ in deps if o == c]
            items.append((c, sum(centro(d) for d in cons) / len(cons), nd["h"]))
    top.update(apilar(items, 30))
    for k in range(ncol):
        en_col = [c for c in top if nodos[c]["col"] == k]
        desfase = y_cont - min(top[c] for c in en_col)
        if desfase > 0:
            for c in en_col:
                top[c] += desfase
    y_max = max(top[c] + nodos[c]["h"] for c in top)

    # ---- dibujo: fondo, títulos, cajas
    dz.fondo(sid("zona", esq.nombre, "consumo"), titulo, x0 - 30, y0, max(x_fin, x0 + ancho_min) - x0 + 60,
             y_max - y0 + 50, relleno="#FFFDF5", borde="#CE983B")
    dz.texto(sid("zona", esq.nombre, "consumo_sub"), subtitulo, x0 - 10, y0 + 46, x_fin - x0, 40, tam=14,
             color="#6B5520")
    for k in range(ncol):
        etiqueta = "Tablas fuente" if k == 0 else f"Vistas de nivel {k}" + (
            " (leen tablas)" if k == 1 else " (leen otra vista)")
        dz.texto(sid("zona", esq.nombre, f"col{k}"), f"<i>{etiqueta}</i>", xs[k], y_cont - 34, ancho_col[k], 24,
                 tam=13, color="#8A6D1F", negrita=True)
    for c in sorted(top, key=lambda c: (nodos[c]["col"], top[c])):
        nd = nodos[c]
        if "vista" in nd:
            dibujar_tabla(dz, nd["vista"], xs[nd["col"]], top[c], COL_VISTA)
        else:
            dibujar_fuente(dz, nd["fuente"][0], nd["fuente"][1], xs[nd["col"]], top[c], nd["w"], nd["h"])

    # ---- carriles horizontales para aristas que saltan una columna
    rutas: list[Ruta] = []
    carril: dict[str, float] = {}
    usados: dict[float, int] = {}
    for c_o, c_d, v, e, n in deps:
        r = Ruta(sid("dep", v, e, n), c_o, c_d, "R", "L")
        co, cd = nodos[c_o]["col"], nodos[c_d]["col"]
        if cd - co > 1:
            k = co + 1
            cajas = sorted((top[c], top[c] + nodos[c]["h"]) for c in top if nodos[c]["col"] == k)
            cand = [cajas[0][0] - 28] + [(a[1] + b[0]) / 2 for a, b in zip(cajas, cajas[1:])] + [cajas[-1][1] + 28]
            if cd - co > 2:
                print(f"  AVISO: {r.id} salta {cd - co - 1} columnas; se usa un único carril")
            base = min(cand, key=lambda y: abs(y - centro(c_d)))
            i = usados.get(base, 0)
            usados[base] = i + 1
            carril[r.id] = base + (i - (i > 0)) * 12 * (1 if i % 2 else -1)
            r.clave_o = r.clave_d = carril[r.id]
        rutas.append(r)
    repartir_anclas(dz, rutas)

    tramos: list[dict[str, tuple[float, float]]] = [dict() for _ in range(max(1, ncol - 1))]
    ys_ruta: dict[str, list[float]] = {}
    for r in rutas:
        co, cd = nodos[r.origen]["col"], nodos[r.destino]["col"]
        ys = ([punto_ancla(dz, r.origen, r.lado_o, r.fo)[1]] + [carril.get(r.id, 0.0)] * (cd - co - 1)
              + [punto_ancla(dz, r.destino, r.lado_d, r.fd)[1]])
        ys_ruta[r.id] = ys
        for i, g in enumerate(range(co, cd)):
            tramos[g][r.id] = (ys[i], ys[i + 1])
    total_cruces = 0
    x_canal: list[dict[str, float]] = []
    for g in range(ncol - 1):
        xc, nc = canales(tramos[g], xs[g] + ancho_col[g], xs[g + 1])
        x_canal.append(xc)
        total_cruces += nc
    for r in rutas:
        co, cd = nodos[r.origen]["col"], nodos[r.destino]["col"]
        ys = ys_ruta[r.id]
        r.puntos = []
        for i, g in enumerate(range(co, cd)):
            r.puntos += [(x_canal[g][r.id], ys[i]), (x_canal[g][r.id], ys[i + 1])]
    dibujar_rutas(dz, rutas)
    return {"vistas": len(vistas), "fuentes": sum(1 for nd in nodos.values() if "fuente" in nd),
            "aristas": len(rutas), "cruces": total_cruces, "y_fin": y_max + 50}


def lista_medidas(t: Tabla, cols: list[str]) -> str:
    faltan = [c for c in cols if c not in {x.nombre for x in t.columnas}]
    if faltan:
        print(f"  AVISO: medidas configuradas que no existen en {t.nombre}: {faltan}")
    return ", ".join(c for c in cols if c not in faltan)


def unicos_texto(t: Tabla) -> str:
    return "; ".join("UNIQUE (" + ", ".join(u) + ")" for u in t.unicos if len(u) > 1)


# --------------------------------------------------------------------------- 2. constelación ticketup_bi
VISTA_BI = "vw_cumplimiento_objetivos_mensuales"
MEDIDAS_BI = {
    "fact_objetivo_mensual": ["objetivo_tickets", "objetivo_monto_ars", "porcentaje_cumplimiento_estimado"],
    "fact_venta_mensual": ["tickets_vendidos", "monto_vendido_ars"],
}
ETIQUETA_DEP_VISTA = {"fact_objetivo_mensual": "FROM (base)", "fact_venta_mensual": "LEFT JOIN",
                      "dim_periodo": "JOIN", "dim_entidad_deportiva": "JOIN"}


def generar_constelacion(esq: Esquema) -> Drawio:
    dz = Drawio("constelacion_ticketup_bi", "Constelación de hechos mensuales - ticketup_bi")
    T = esq.tablas
    fo, fv = T["fact_objetivo_mensual"], T["fact_venta_mensual"]
    dp, de = T["dim_periodo"], T["dim_entidad_deportiva"]
    vw = T[VISTA_BI]
    marcas = {n: {c: "Σ" for c in cols} for n, cols in MEDIDAS_BI.items()}
    m = {t.nombre: medir_tabla(t, marcas.get(t.nombre)) for t in (fo, fv, dp, de, vw)}
    GAP_X, GAP_Y = 170, 110

    x_fo = 60
    cw = max(m[n][0] for n in (dp.nombre, de.nombre, vw.nombre))
    x_c = x_fo + m[fo.nombre][0] + GAP_X
    x_fv = x_c + cw + GAP_X
    y_p = 230
    y_mid = y_p + m[dp.nombre][1] + GAP_Y
    h_mid = max(m[n][1] for n in (fo.nombre, fv.nombre, vw.nombre))
    y_e = y_mid + h_mid + GAP_Y
    ancho_total = x_fv + m[fv.nombre][0] - x_fo

    dz.texto("titulo", "TICKETUP SA | MODELO DIMENSIONAL | CONSTELACIÓN DE HECHOS MENSUALES (<i>ticketup_bi</i>)",
             x_fo, 30, ancho_total, 48, tam=26, color="#194C80", negrita=True)
    dz.texto("subtitulo", f"Dos tablas de hechos comparten las dimensiones conformadas dim_periodo y "
             f"dim_entidad_deportiva · la vista de cumplimiento se calcula on-the-fly · generado desde el "
             f"catálogo el {HOY:%d/%m/%Y}", x_fo, 84, ancho_total, 34, tam=16, color="#557189")
    dz.texto("leyenda", "<b>Verde</b>: tabla de hechos · <b>Azul</b>: dimensión conformada · "
             "<b>Amarillo punteado</b>: vista calculada (no materializada) · <b>Σ</b> medida · "
             "<b>PK</b>/<b>FK</b>/<b>UQ</b> claves · línea sólida = FK (N:1) · línea punteada = la vista lee la tabla",
             x_fo, 124, ancho_total, 52, tam=15, color="#264255")

    dibujar_tabla(dz, dp, x_c + (cw - m[dp.nombre][0]) / 2, y_p, COL_DIM)
    dibujar_tabla(dz, de, x_c + (cw - m[de.nombre][0]) / 2, y_e, COL_DIM)
    dibujar_tabla(dz, fo, x_fo, y_mid + (h_mid - m[fo.nombre][1]) / 2, COL_HECHO, marcas=marcas[fo.nombre])
    dibujar_tabla(dz, fv, x_fv, y_mid + (h_mid - m[fv.nombre][1]) / 2, COL_HECHO, marcas=marcas[fv.nombre])
    dibujar_tabla(dz, vw, x_c + (cw - m[vw.nombre][0]) / 2, y_mid + (h_mid - m[vw.nombre][1]) / 2, COL_VISTA)

    anclas = {
        (fo.nombre, dp.nombre): ((0.5, 0), (0, 0.5)), (fo.nombre, de.nombre): ((0.5, 1), (0, 0.5)),
        (fv.nombre, dp.nombre): ((0.5, 0), (1, 0.5)), (fv.nombre, de.nombre): ((0.5, 1), (1, 0.5)),
    }
    aristas_fk_dim(dz, esq, anclas)
    anclas_vista = {fo.nombre: ((1, 0.5), (0, 0.5)), fv.nombre: ((0, 0.5), (1, 0.5)),
                    dp.nombre: ((0.5, 1), (0.5, 0)), de.nombre: ((0.5, 0), (0.5, 1))}
    for e, origen in esq.fuentes.get(VISTA_BI, []):
        salida, entrada = anclas_vista.get(origen, (None, None))
        dz.arista(sid("dep", VISTA_BI, e, origen), ETIQUETA_DEP_VISTA.get(origen, "lee"),
                  estilo_arista_dim(salida, entrada, "none", "block", punteada=True),
                  id_relacion(esq.nombre, e, origen, {VISTA_BI} | {t.nombre for t in esq.tablas_base}),
                  sid("tbl", esq.nombre, VISTA_BI))

    y_n = y_e + m[de.nombre][1] + 70
    w_n = (ancho_total - 30) / 2
    dz.nota("nota_grano",
            "<b>Grano y medidas</b><br>"
            f"• <b>fact_objetivo_mensual</b> ({fo.filas} filas): 1 objetivo por mes y entidad deportiva "
            f"[{unicos_texto(fo)}]. Medidas Σ: {lista_medidas(fo, MEDIDAS_BI[fo.nombre])}.<br>"
            f"• <b>fact_venta_mensual</b> ({fv.filas} filas): ventas reales atribuidas por mes y entidad "
            f"[{unicos_texto(fv)}]. Medidas Σ: {lista_medidas(fv, MEDIDAS_BI[fv.nombre])}.<br>"
            f"• Dimensiones conformadas: <b>dim_periodo</b> ({dp.filas} meses, periodo_id = AAAAMM) y "
            f"<b>dim_entidad_deportiva</b> ({de.filas} entidades). Compartirlas permite comparar objetivo vs. "
            "venta en el mismo grano (drill-across).",
            x_fo, y_n, w_n, 170)
    otras = [v.nombre for v in esq.vistas if v.nombre != VISTA_BI]
    dz.nota("nota_vista",
            f"<b>{VISTA_BI}</b> (vista on-the-fly)<br>"
            "No se materializa: parte de fact_objetivo_mensual, hace JOIN con las dos dimensiones y LEFT JOIN con "
            "fact_venta_mensual por (periodo_id, entidad_id). Calcula cumplimiento real % (tickets y monto), "
            "brechas y diferencia vs. la estimación del analista; marca VENTAS_NO_DISPONIBLES si falta la venta.<br>"
            f"<i>Las otras {len(otras)} vistas del esquema forman la capa de consumo 2024 (zona inferior).</i>",
            x_fo + w_n + 30, y_n, w_n, 170, relleno="#FFF8E1", borde="#CE983B")

    dz.resumen_consumo = zona_consumo(
        dz, esq, otras, "Capa de consumo 2024 (vistas sobre el esquema operacional ticketup)",
        "Vistas de presentación del tablero 2024 (ventas, asistencia y fidelización). No usan la constelación: "
        "leen directamente las tablas operacionales, dibujadas en gris como cajas compactas (columnas en el ER). "
        "Línea punteada = la vista lee esa tabla o vista (dependencias reales de pg_depend / pg_rewrite).",
        x_fo + 30, y_n + 170 + 90, ancho_total - 60)
    return dz


# --------------------------------------------------------------------------- 3. estrella ticketup_dw
MEDIDAS_DW = {
    "fact_venta_ticket": ["cantidad", "precio_lista", "descuento", "importe_pagado"],
    "fact_acceso": ["ingreso_permitido", "acceso_denegado"],
}
DEGENERADAS_DW = {"fact_venta_ticket": ["compra_id"], "fact_acceso": ["ticket_id"]}


# Vista plana -> hecho bajo el cual se dibuja.
POS_VISTA_DW = {"vw_ventas_detalle": "fact_venta_ticket", "vw_accesos_detalle": "fact_acceso"}


def consumo_estrella(dz: Drawio, esq: Esquema, columna_central: set[str], x_c: float, cw: float) -> dict[str, int]:
    """Franja inferior con las vistas planas del DW. Cada arista sale de su fuente (por abajo si nada la tapa, o
    por el costado hacia un canal vertical junto a la columna central) y baja a un carril horizontal propio.
    Orden de carriles y anclas: el canal más cercano a la vista usa el carril más alto y el ancla más cercana,
    lo que evita cruces entre aristas de una misma vista."""
    T = esq.tablas
    vistas = [v.nombre for v in esq.vistas]
    if not vistas:
        return {"vistas": 0, "aristas": 0}
    abajo_central = max(columna_central, key=lambda n: dz.cajas[sid("tbl", esq.nombre, n)][1])
    y_lane0 = dz.max_y + 70
    n_carriles = max(len(esq.fuentes.get(v, [])) for v in vistas)
    PASO_LANE = 16
    y_vistas = y_lane0 + PASO_LANE * n_carriles + 50

    medidas = {v: medir_tabla(T[v]) for v in vistas}
    xs_v: dict[str, float] = {}
    x_libre = dz.max_x + 120
    for v in vistas:
        hecho = POS_VISTA_DW.get(v)
        if hecho and sid("tbl", esq.nombre, hecho) in dz.cajas:
            hx, _, hw, _ = dz.cajas[sid("tbl", esq.nombre, hecho)]
            xs_v[v] = hx + hw / 2 - medidas[v][0] / 2
        else:
            print(f"  AVISO: vista {v} sin posición configurada; se ubica a la derecha")
            xs_v[v] = x_libre
            x_libre += medidas[v][0] + 80
    x_min = min(min(xs_v.values()), min(c[0] for c in dz.cajas.values())) - 30
    x_max = max(xs_v[v] + medidas[v][0] for v in vistas) + 30
    alto = max(medidas[v][1] for v in vistas)
    dz.fondo(sid("zona", esq.nombre, "consumo"), "Capa de consumo BI: vistas planas sobre la estrella "
             "(una vista ancha por hecho para Metabase y Cube)", x_min, y_lane0 - 40, x_max - x_min,
             y_vistas - y_lane0 + alto + 80, relleno="#FFFDF5", borde="#CE983B", titulo_abajo=True)
    for v in vistas:
        dibujar_tabla(dz, T[v], xs_v[v], y_vistas, COL_VISTA)

    # canales laterales para fuentes de la columna central (salvo la de más abajo, que sale por abajo)
    laterales = sorted((n for n in columna_central if n != abajo_central),
                       key=lambda n: -dz.cajas[sid("tbl", esq.nombre, n)][1])
    rutas_total = 0
    for v in vistas:
        celda_v = sid("tbl", esq.nombre, v)
        vx, _, vw, _ = dz.cajas[celda_v]
        centro_v = vx + vw / 2
        lado = "L" if centro_v < x_c else "R"
        aristas = []
        for e, n in esq.fuentes.get(v, []):
            celda = sid("tbl", e, n)
            if celda not in dz.cajas:
                raise RuntimeError(f"{v} lee {e}.{n}, que no está dibujada en la estrella")
            sx, sy, sw, sh = dz.cajas[celda]
            if n in laterales:
                rango = laterales.index(n)
                cx = x_c - 22 - 18 * rango if lado == "L" else x_c + cw + 22 + 18 * rango
                salida, pto = (lado, 0.8), (sx if lado == "L" else sx + sw, sy + 0.8 * sh)
            else:
                f = 0.5
                if n == abajo_central or n == POS_VISTA_DW.get(v) or n in POS_VISTA_DW.values():
                    f = 0.3 if lado == "L" else 0.7
                cx = sx + f * sw
                salida, pto = ("B", f), (cx, sy + sh)
            aristas.append({"id": sid("dep", v, e, n), "celda": celda, "salida": salida, "pto": pto, "cx": cx})
        der = sorted((a for a in aristas if a["cx"] >= centro_v), key=lambda a: a["cx"])
        izq = sorted((a for a in aristas if a["cx"] < centro_v), key=lambda a: -a["cx"])
        for grupo, signo in ((der, 1), (izq, -1)):
            for i, a in enumerate(grupo):
                frac = 0.5 + signo * (i + 1) / (2 * (len(grupo) + 1))
                a["ancla"] = round(frac, 3)
                a["lane"] = y_lane0 + PASO_LANE * i
        for a in aristas:
            ax = vx + a["ancla"] * vw
            puntos = [(a["cx"], a["pto"][1])] if a["salida"][0] in "LR" else []
            puntos += [(a["cx"], a["lane"]), (ax, a["lane"])]
            dz.arista(a["id"], "", estilo_dependencia(restriccion(*a["salida"]), (a["ancla"], 0)),
                      a["celda"], celda_v, puntos)
            rutas_total += 1
    return {"vistas": len(vistas), "aristas": rutas_total}


def marcas_dw(nombre: str) -> dict[str, str]:
    m = {c: "Σ" for c in MEDIDAS_DW.get(nombre, [])}
    m.update({c: "DD" for c in DEGENERADAS_DW.get(nombre, [])})
    return m


def generar_estrella(esq: Esquema) -> Drawio:
    dz = Drawio("estrella_ticketup_dw", "Estrella de detalle - ticketup_dw")
    T = esq.tablas
    fv, fa = T["fact_venta_ticket"], T["fact_acceso"]
    df, dv, dn, dc, du = T["dim_fecha"], T["dim_evento"], T["dim_entidad"], T["dim_cliente"], T["dim_ubicacion"]
    m = {t.nombre: medir_tabla(t, marcas_dw(t.nombre)) for t in (fv, fa, df, dv, dn, dc, du)}
    GAP_X = 170

    x_u = 60
    x_v = x_u + m[du.nombre][0] + GAP_X
    cw = max(m[t.nombre][0] for t in (df, dv, dn, dc))
    x_c = x_v + m[fv.nombre][0] + GAP_X
    x_a = x_c + cw + GAP_X
    x_n = x_a + m[fa.nombre][0] + 130
    W_NOTA = 520

    y_f = 240
    y_e = y_f + m[df.nombre][1] + 100
    y_ent = y_e + m[dv.nombre][1] + 70
    y_cli = y_ent + m[dn.nombre][1] + 100
    centro_e = y_e + m[dv.nombre][1] / 2
    y_v = centro_e - m[fv.nombre][1] / 2
    y_a = centro_e - m[fa.nombre][1] / 2
    y_u = centro_e - m[du.nombre][1] / 2
    ancho_total = x_n + W_NOTA - x_u

    dz.texto("titulo", "TICKETUP SA | MODELO DIMENSIONAL DE DETALLE | ESTRELLA (<i>ticketup_dw</i>)",
             x_u, 30, ancho_total, 48, tam=26, color="#194C80", negrita=True)
    dz.texto("subtitulo", "Dos hechos atómicos (venta por ticket y acceso por intento de lectura QR) con "
             f"dimensiones conformadas · base del cubo OLAP (Cube) y de Metabase · generado desde el catálogo "
             f"el {HOY:%d/%m/%Y}", x_u, 84, ancho_total, 34, tam=16, color="#557189")
    dz.texto("leyenda", "<b>Verde (centro)</b>: tablas de hechos · <b>Azul</b>: dimensiones conformadas · "
             "<b>Σ</b> medida aditiva · <b>DD</b> dimensión degenerada · <b>PK</b>/<b>FK</b>/<b>UQ</b> claves "
             "(UQ = clave natural) · tipo con <b>?</b> = admite NULL · etiqueta de la línea = columna FK",
             x_u, 124, ancho_total, 52, tam=15, color="#264255")

    dibujar_tabla(dz, df, x_c + (cw - m[df.nombre][0]) / 2, y_f, COL_DIM)
    dibujar_tabla(dz, dv, x_c + (cw - m[dv.nombre][0]) / 2, y_e, COL_DIM)
    dibujar_tabla(dz, dn, x_c + (cw - m[dn.nombre][0]) / 2, y_ent, COL_DIM)
    dibujar_tabla(dz, dc, x_c + (cw - m[dc.nombre][0]) / 2, y_cli, COL_DIM)
    dibujar_tabla(dz, du, x_u, y_u, COL_DIM)
    dibujar_tabla(dz, fv, x_v, y_v, COL_HECHO, marcas=marcas_dw(fv.nombre))
    dibujar_tabla(dz, fa, x_a, y_a, COL_HECHO, marcas=marcas_dw(fa.nombre))

    anclas = {
        (fv.nombre, df.nombre): ((0.5, 0), (0, 0.5)), (fa.nombre, df.nombre): ((0.5, 0), (1, 0.5)),
        (fv.nombre, dv.nombre): ((1, 0.5), (0, 0.5)), (fa.nombre, dv.nombre): ((0, 0.5), (1, 0.5)),
        (fv.nombre, dc.nombre): ((0.5, 1), (0, 0.5)), (fa.nombre, dc.nombre): ((0.5, 1), (1, 0.5)),
        (fv.nombre, du.nombre): ((0, 0.5), (1, 0.5)),
        (dv.nombre, df.nombre): ((0.5, 0), (0.5, 1)), (dv.nombre, dn.nombre): ((0.5, 1), (0.5, 0)),
    }
    aristas_fk_dim(dz, esq, anclas)

    planas = [v.nombre for v in esq.vistas]
    dz.nota("nota_venta",
            f"<b>fact_venta_ticket</b> ({fv.filas} filas)<br>"
            "<b>Grano:</b> 1 fila por ticket incluido en una compra (PK ticket_id; un ticket se vende una sola vez), "
            "de cualquier estado, año y moneda.<br>"
            f"<b>Medidas Σ:</b> {lista_medidas(fv, MEDIDAS_DW[fv.nombre])}.<br>"
            "<b>Dimensión degenerada:</b> compra_id (COUNT DISTINCT = cantidad de compras). "
            "Atributos de contexto: estado_compra, moneda, origen_dato.",
            x_n, y_f, W_NOTA, 175)
    dz.nota("nota_acceso",
            f"<b>fact_acceso</b> ({fa.filas} filas)<br>"
            "<b>Grano:</b> 1 fila por intento de acceso con lectura de QR (PERMITIDO o DENEGADO).<br>"
            f"<b>Medidas Σ:</b> {lista_medidas(fa, MEDIDAS_DW[fa.nombre])} (indicadores 0/1 que se suman).<br>"
            "<b>Dimensión degenerada:</b> ticket_id. asistente_key admite NULL (asistente no identificado).",
            x_n, y_f + 195, W_NOTA, 150)
    dz.nota("nota_fidelidad",
            "<b>Fidelidad = agregación, no un tercer hecho</b><br>"
            "Se obtiene sumando fact_venta_ticket por dim_cliente (mismo grano y medidas): duplicarla en otra "
            "tabla generaría riesgo de inconsistencias.<br>"
            "<b>Conformidad:</b> dim_fecha usa fecha_id AAAAMMDD y su periodo_id (AAAAMM) conforma con "
            "ticketup_bi.dim_periodo. dim_evento referencia a dim_entidad y a dim_fecha (fecha del evento): "
            "pequeño copo de nieve para no repetir el club ni el calendario.<br>"
            f"<i>Vistas planas para BI (franja inferior): {', '.join(planas)}.</i>",
            x_n, y_f + 365, W_NOTA, 235, relleno="#EEF5FF", borde="#527BA8")
    dz.resumen_consumo = consumo_estrella(dz, esq, {df.nombre, dv.nombre, dn.nombre, dc.nombre}, x_c, cw)
    return dz


# --------------------------------------------------------------------------- Mermaid
def card_mermaid(t: Tabla, fk: FK) -> str:
    padre = "|o" if t.fk_opcional(fk) else "||"
    hijo = "o|" if t.fk_uno_a_uno(fk) else "o{"
    return f"{padre}--{hijo}"


def claves_mermaid(t: Tabla, c: str) -> str:
    k = []
    if c in t.pk:
        k.append("PK")
    if t.es_fk(c):
        k.append("FK")
    if c not in t.pk and t.es_unico_simple(c):
        k.append("UK")
    return ", ".join(k)


def entidad_mermaid(t: Tabla, columnas: list[str], comentarios: dict[str, str] | None = None) -> list[str]:
    comentarios = comentarios or {}
    lineas = [f"    {t.nombre} {{"]
    for c in t.columnas:
        if c.nombre not in columnas:
            continue
        partes = [tipo_mermaid(c.tipo), c.nombre]
        k = claves_mermaid(t, c.nombre)
        if k:
            partes.append(k)
        if c.nombre in comentarios:
            partes.append(f'"{comentarios[c.nombre]}"')
        lineas.append("        " + " ".join(partes))
    lineas.append("    }")
    return lineas


def relaciones_mermaid(esq: Esquema) -> list[str]:
    lineas = []
    for t in esq.tablas_base:
        for fk in t.fks:
            lineas.append(f'    {fk.tabla_ref} {card_mermaid(t, fk)} {t.nombre} : "{", ".join(fk.columnas)}"')
    return lineas


ATRIBUTOS_ER_MAX = 3
EXCLUIR_ATRIBUTOS_ER = {"origen_dato", "origen_fecha", "origen_afinidad", "actualizado_en"}


def mermaid_er(esq: Esquema) -> tuple[str, list[str]]:
    lineas, omitidas = ["erDiagram"], []
    for t in esq.tablas_base:
        claves = [c.nombre for c in t.columnas if c.nombre in t.pk or t.es_fk(c.nombre)]
        resto = [c.nombre for c in t.columnas if c.nombre not in claves and c.nombre not in EXCLUIR_ATRIBUTOS_ER]
        cols = claves + resto[:ATRIBUTOS_ER_MAX]
        n_omit = len(t.columnas) - len(cols)
        if n_omit:
            omitidas.append(f"`{t.nombre}` ({n_omit} de {len(t.columnas)})")
        lineas += entidad_mermaid(t, cols)
    lineas += relaciones_mermaid(esq)
    return "\n".join(lineas), omitidas


def mermaid_constelacion(esq: Esquema) -> str:
    lineas = ["erDiagram"]
    for nombre in ("dim_periodo", "dim_entidad_deportiva", "fact_objetivo_mensual", "fact_venta_mensual"):
        t = esq.tablas[nombre]
        com = {c: "medida" for c in MEDIDAS_BI.get(nombre, [])}
        lineas += entidad_mermaid(t, [c.nombre for c in t.columnas], com)
    vw = esq.tablas[VISTA_BI]
    lineas += entidad_mermaid(vw, [c.nombre for c in vw.columnas], {"periodo_id": "vista on-the-fly"})
    for nombre, t in esq.tablas.items():
        if not t.es_vista and nombre not in ("dim_periodo", "dim_entidad_deportiva", "fact_objetivo_mensual",
                                             "fact_venta_mensual"):
            lineas += entidad_mermaid(t, [c.nombre for c in t.columnas])
    lineas += relaciones_mermaid(esq)
    card_vista = {"fact_objetivo_mensual": "||..||", "fact_venta_mensual": "|o..o|",
                  "dim_periodo": "||..o{", "dim_entidad_deportiva": "||..o{"}
    for _, origen in esq.fuentes.get(VISTA_BI, []):
        lineas.append(f'    {origen} {card_vista.get(origen, "||..o{")} {VISTA_BI} : '
                      f'"{ETIQUETA_DEP_VISTA.get(origen, "lee")}"')
    return "\n".join(lineas)


def mermaid_estrella(esq: Esquema) -> str:
    lineas = ["erDiagram"]
    orden = ["fact_venta_ticket", "fact_acceso", "dim_fecha", "dim_evento", "dim_entidad", "dim_cliente",
             "dim_ubicacion"]
    orden += [t.nombre for t in esq.tablas_base if t.nombre not in orden]
    for nombre in orden:
        t = esq.tablas[nombre]
        com = {c: "medida" for c in MEDIDAS_DW.get(nombre, [])}
        com.update({c: "dimension degenerada" for c in DEGENERADAS_DW.get(nombre, [])})
        lineas += entidad_mermaid(t, [c.nombre for c in t.columnas], com)
    for v in esq.vistas:
        lineas += entidad_mermaid(v, [c.nombre for c in v.columnas], {v.columnas[0].nombre: "vista plana"})
    lineas += relaciones_mermaid(esq)
    for v in esq.vistas:
        for e, n in esq.fuentes.get(v.nombre, []):
            rol = "lee hecho" if n.startswith("fact_") else "lee dim"
            lineas.append(f'    {n} {"||..||" if n.startswith("fact_") else "||..o{"} {v.nombre} : "{rol}"')
    return "\n".join(lineas)


def nodo_mmd(esquema: str, nombre: str) -> str:
    return sid(esquema, nombre)


def mermaid_vistas(bi: Esquema, dw: Esquema) -> str:
    """Flowchart LR: tablas fuente -> vistas (nombre + cantidad de columnas), agrupado por capa."""
    consumo = [v.nombre for v in bi.vistas if v.nombre != VISTA_BI]
    grupos = [
        ("bi_consumo", "ticketup_bi · capa de consumo 2024", bi, consumo),
        ("bi_const", "ticketup_bi · constelación mensual", bi, [VISTA_BI]),
        ("dw_planas", "ticketup_dw · vistas planas de la estrella", dw, [v.nombre for v in dw.vistas]),
    ]
    vistas = {(g[2].nombre, v) for g in grupos for v in g[3]}
    fuentes: dict[str, list[str]] = {}
    for _, _, esq, vs in grupos:
        for v in vs:
            for e, n in esq.fuentes.get(v, []):
                if (e, n) not in vistas and n not in fuentes.setdefault(e, []):
                    fuentes[e].append(n)
    titulos_fuente = {"ticketup": "ticketup · tablas operacionales", "ticketup_bi": "ticketup_bi · constelación",
                      "ticketup_dw": "ticketup_dw · estrella"}
    lineas = ["flowchart LR",
              "    classDef fuente fill:#F2F2F2,stroke:#8C8C8C,color:#333333",
              "    classDef hecho fill:#D5E8D4,stroke:#538C68,color:#17334B",
              "    classDef dim fill:#DAE8FC,stroke:#527BA8,color:#17334B",
              "    classDef vista fill:#FFF2CC,stroke:#CE983B,stroke-dasharray:6 3,color:#4A3A10"]
    clases: dict[str, list[str]] = {"fuente": [], "hecho": [], "dim": [], "vista": []}
    for e in ("ticketup", "ticketup_bi", "ticketup_dw"):
        if e not in fuentes:
            continue
        lineas.append(f'    subgraph src_{e}["{titulos_fuente[e]}"]')
        lineas.append("        direction TB")
        for n in sorted(fuentes[e]):
            lineas.append(f'        {nodo_mmd(e, n)}["{e}.{n}"]')
            clase = "hecho" if n.startswith("fact_") else "dim" if n.startswith("dim_") else "fuente"
            clases[clase].append(nodo_mmd(e, n))
        lineas.append("    end")
    for clave, titulo, esq, vs in grupos:
        lineas.append(f'    subgraph {clave}["{titulo}"]')
        lineas.append("        direction TB")
        for v in vs:
            t = esq.tablas[v]
            lineas.append(f'        {nodo_mmd(esq.nombre, v)}["<b>{v}</b><br/>{len(t.columnas)} columnas"]')
            clases["vista"].append(nodo_mmd(esq.nombre, v))
        lineas.append("    end")
    for _, _, esq, vs in grupos:
        for v in vs:
            for e, n in esq.fuentes.get(v, []):
                lineas.append(f"    {nodo_mmd(e, n)} -.-> {nodo_mmd(esq.nombre, v)}")
    for clase, nodos in clases.items():
        if nodos:
            lineas.append(f"    class {','.join(nodos)} {clase}")
    lineas.append("    linkStyle default stroke:#B08A2E,stroke-width:1.6px")
    # mermaid 11+ escribe un stroke-dasharray en línea que deja sólidas las aristas largas; se fuerza por CSS.
    config = ('%%{init: {"themeCSS": ".flowchart-link.edge-pattern-dotted '
              '{ stroke-dasharray: 6 4 !important; }"}}%%')
    return "\n".join([config] + lineas)


def escribir_markdown(er: Esquema, bi: Esquema, dw: Esquema, mmd: dict[str, str], omitidas: list[str]) -> None:
    n_dep = len(bi.fuentes.get(VISTA_BI, []))
    otras = [v for v in bi.vistas if v.nombre != VISTA_BI]
    otras_bi = ", ".join(f"`{v.nombre}`" for v in otras)
    dep_otras = sum(len(bi.fuentes.get(v.nombre, [])) for v in otras)
    fuentes_otras = {f for v in otras for f in bi.fuentes.get(v.nombre, []) if f[0] != bi.nombre}
    vista_vista = [(v.nombre, n) for v in otras for e, n in bi.fuentes.get(v.nombre, []) if e == bi.nombre]
    filas_vistas = []
    for esq in (bi, dw):
        for v in esq.vistas:
            lee = ", ".join(f"`{n}`" if e == esq.nombre else f"`{e}.{n}`" for e, n in esq.fuentes.get(v.nombre, []))
            capa = ("Constelación" if v.nombre == VISTA_BI else "Consumo 2024") if esq is bi else "Planas DW"
            filas_vistas.append(f"| `{esq.nombre}.{v.nombre}` | {capa} | {len(v.columnas)} | {lee} |")
    n_dep_dw = dw.total_dependencias()
    md = f"""# Diagramas del modelo de datos — TicketUP SA

Generado automáticamente por `generar_diagramas.py` el {HOY:%d/%m/%Y} a partir del catálogo de PostgreSQL
(base `ticketup_tp`, solo lectura). Las versiones editables, con disposición por áreas, colores y notas, son los
archivos `.drawio` (abrirlos con [diagrams.net](https://app.diagrams.net) o con la extensión Draw.io de VS Code).

| Modelo | Esquema | draw.io | Imagen | Tablas | Relaciones |
|---|---|---|---|---|---|
| Entidad-relación operacional | `ticketup` | `{ARCH_ER}` | `01_ER.png` | {len(er.tablas_base)} | {er.total_fks()} FK |
| Constelación de hechos mensuales + capa de consumo 2024 | `ticketup_bi` | `{ARCH_BI}` | `02_Constelacion.png` (solo constelación) | {len(bi.tablas_base)} + {len(bi.vistas)} vistas + {len(fuentes_otras)} tablas fuente de `ticketup` | {bi.total_fks()} FK + {bi.total_dependencias()} dependencias de vistas |
| Estrella de detalle + vistas planas | `ticketup_dw` | `{ARCH_DW}` | `03_Estrella.png` | {len(dw.tablas_base)} + {len(dw.vistas)} vistas | {dw.total_fks()} FK + {n_dep_dw} dependencias de vistas |
| Linaje de las vistas (fuentes → vistas) | `ticketup_bi`, `ticketup_dw` | (en los dos anteriores) | `04_Vistas_consumo.png` | {len(bi.vistas) + len(dw.vistas)} vistas | {bi.total_dependencias() + n_dep_dw} dependencias |

Las dependencias de las vistas se leen del catálogo (`pg_rewrite` + `pg_depend`), no se escriben a mano.

**Cómo leer la notación Mermaid:** `||` exactamente uno, `|o` cero o uno, `o{{` cero o muchos, `o|` cero o uno
del lado hijo (relación 1:1). La línea continua (`--`) es una clave foránea; la punteada (`..`) indica que una vista
lee la tabla. La etiqueta de cada relación es la columna FK. El lado "uno" queda opcional (`|o`) cuando la columna FK
admite NULL.

## 1. Modelo entidad-relación operacional (`ticketup`)

{len(er.tablas_base)} tablas y {er.total_fks()} claves foráneas. Para que el diagrama sea legible, en esta versión
Mermaid cada tabla muestra su PK, sus FK y hasta {ATRIBUTOS_ER_MAX} atributos descriptivos; las columnas de linaje
(`origen_dato`, `origen_fecha`, etc.) se omiten. El modelo completo, agrupado por área (catálogo y eventos; venues,
sectores y ubicaciones; compras, tickets y pagos; QR y accesos; usuarios y equipos/fidelidad; staging), está en
`{ARCH_ER}`.

```mermaid
{mmd["er"]}
```

Columnas omitidas en esta vista simplificada: {", ".join(omitidas) if omitidas else "ninguna"}.
`stg_scanned_tickets` no tiene FK: es la tabla plana del CSV que puebla catálogo, usuarios y tickets
(script 02).

## 2. Constelación de hechos mensuales (`ticketup_bi`)

`fact_objetivo_mensual` y `fact_venta_mensual` comparten las dimensiones conformadas `dim_periodo` y
`dim_entidad_deportiva`, con el mismo grano (un mes por entidad, `UNIQUE (periodo_id, entidad_id)`).
`{VISTA_BI}` se calcula al vuelo (no se materializa): parte de los objetivos y hace `LEFT JOIN` con las ventas
para obtener cumplimiento real, brechas y diferencia contra la estimación del analista ({n_dep} dependencias).

```mermaid
{mmd["bi"]}
```

**Capa de consumo 2024.** El esquema tiene además {len(otras)} vistas de presentación del tablero 2024
({otras_bi}). No usan la constelación: leen {len(fuentes_otras)} tablas del esquema operacional `ticketup`
({dep_otras} dependencias){", y " + str(len(vista_vista)) + " de ellas leen otra vista (" + ", ".join(f"`{a}` → `{b}`" for a, b in vista_vista) + ")" if vista_vista else ""}.
En `{ARCH_BI}` aparecen en una zona separada, con todas sus columnas, y las tablas fuente como cajas grises
compactas para no repetir el ER. Para no recargar este erDiagram, su linaje está en el diagrama 4.

## 3. Estrella de detalle (`ticketup_dw`)

- `fact_venta_ticket`: grano **un ticket incluido en una compra**. Medidas: {", ".join(MEDIDAS_DW["fact_venta_ticket"])};
  `compra_id` es dimensión degenerada.
- `fact_acceso`: grano **un intento de acceso por lectura de QR** (PERMITIDO o DENEGADO). Medidas:
  {", ".join(MEDIDAS_DW["fact_acceso"])}; `ticket_id` es dimensión degenerada.
- Dimensiones conformadas: `dim_fecha`, `dim_entidad`, `dim_evento`, `dim_cliente` y `dim_ubicacion`
  (`dim_evento` referencia a `dim_entidad` y a `dim_fecha`).
- La **fidelidad** no es un tercer hecho: es una agregación de `fact_venta_ticket` por `dim_cliente`.
- Vistas planas para BI ({", ".join(f"`{v.nombre}`" for v in dw.vistas)}): una vista ancha por hecho, que resuelve
  los joins con las dimensiones ({n_dep_dw} dependencias). En `{ARCH_DW}` están en una franja inferior con todas sus
  columnas; aquí se muestran con sus columnas y relaciones punteadas hacia lo que leen.

```mermaid
{mmd["dw"]}
```

## 4. Linaje de las vistas (tablas fuente → vistas)

Las {len(bi.vistas) + len(dw.vistas)} vistas del modelo, con su cantidad de columnas y las tablas o vistas que leen.
Gris: tabla operacional · verde: hecho · azul: dimensión · amarillo punteado: vista.

```mermaid
{mmd["vistas"]}
```

| Vista | Capa | Columnas | Lee |
|---|---|---|---|
{chr(10).join(filas_vistas)}
"""
    (SALIDA / "diagramas.md").write_text(md, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------- validación
def validar(esquemas: dict[str, tuple[str, Esquema]], mmd: dict[str, str]) -> list[str]:
    informe, errores = [], 0

    def control(ok: bool, texto: str, detalle: list[str] | None = None) -> None:
        nonlocal errores
        errores += 0 if ok else 1
        informe.append(f"[{'OK' if ok else 'ERROR'}] {texto}")
        informe.extend(f"        {d}" for d in (detalle or []))

    for clave, (archivo, esq) in esquemas.items():
        informe.append("")
        informe.append(f"== {archivo} (esquema {esq.nombre})")
        try:
            raiz = ET.parse(SALIDA / archivo).getroot()
        except ET.ParseError as e:
            control(False, f"XML inválido: {e}")
            continue
        celdas = list(raiz.iter("mxCell"))
        ids = {c.get("id") for c in celdas}
        dibujadas = {c.get("id").split("__", 2)[2] for c in celdas if c.get("id", "").startswith(f"tbl__{esq.nombre}__")}
        fuentes_src = {c.get("id") for c in celdas if c.get("id", "").startswith("src__")}
        aristas = [c for c in celdas if c.get("edge") == "1"]
        rotas = [a.get("id") for a in aristas if a.get("source") not in ids or a.get("target") not in ids]
        control(len(ids) == len(celdas) and not rotas,
                f"XML válido (xml.etree) · {len(celdas)} celdas con id único · referencias rotas: {len(rotas)}", rotas)

        tablas = {t.nombre for t in esq.tablas_base}
        control(tablas <= dibujadas, f"tablas: {len(tablas & dibujadas)} de {len(tablas)} dibujadas con columnas",
                [f"faltan: {sorted(tablas - dibujadas)}"] if tablas - dibujadas else None)
        vistas = {v.nombre for v in esq.vistas}
        if vistas:
            control(vistas <= dibujadas, f"vistas: {len(vistas & dibujadas)} de {len(vistas)} dibujadas con columnas",
                    [f"faltan: {sorted(vistas - dibujadas)}"] if vistas - dibujadas else None)
        sobran = dibujadas - tablas - vistas
        if sobran:
            control(False, f"objetos que no existen en la base: {sorted(sobran)}")

        # columnas de cada objeto dibujado = columnas del catálogo
        mal_cols = []
        for n in sorted(dibujadas & (tablas | vistas)):
            filas = {c.get("id").split("__")[-1] for c in celdas
                     if c.get("parent") == sid("tbl", esq.nombre, n) and c.get("id", "").startswith("col__")}
            if filas != {c.nombre for c in esq.tablas[n].columnas}:
                mal_cols.append(n)
        control(not mal_cols, "columnas dibujadas = columnas del catálogo en todos los objetos", mal_cols)

        fks_cat = {sid("fk", esq.nombre, fk.nombre) for t in esq.tablas_base for fk in t.fks}
        fks_dib = {a.get("id") for a in aristas if a.get("id", "").startswith("fk__")}
        control(fks_cat == fks_dib, f"aristas FK: {len(fks_dib)} (catálogo: {len(fks_cat)})",
                [f"faltan: {sorted(fks_cat - fks_dib)}", f"sobran: {sorted(fks_dib - fks_cat)}"]
                if fks_cat != fks_dib else None)

        if esq.fuentes:
            dibujables = tablas | vistas
            dep_cat = {(sid("dep", v, e, n), id_relacion(esq.nombre, e, n, dibujables), sid("tbl", esq.nombre, v))
                       for v, fs in esq.fuentes.items() for e, n in fs}
            dep_dib = {(a.get("id"), a.get("source"), a.get("target")) for a in aristas
                       if a.get("id", "").startswith("dep__")}
            vista_vista = sum(1 for v, fs in esq.fuentes.items() for e, n in fs if e == esq.nombre and n in vistas)
            control(dep_cat == dep_dib,
                    f"aristas de dependencia de vistas: {len(dep_dib)} (pg_depend/pg_rewrite: {len(dep_cat)}; "
                    f"vista→vista: {vista_vista}) · mismo origen y destino que el catálogo",
                    [f"faltan: {sorted(dep_cat - dep_dib)}", f"sobran: {sorted(dep_dib - dep_cat)}"]
                    if dep_cat != dep_dib else None)
            src_cat = {sid("src", e, n) for fs in esq.fuentes.values() for e, n in fs if e != esq.nombre}
            if src_cat or fuentes_src:
                control(src_cat == fuentes_src,
                        f"cajas compactas de tablas fuente de otro esquema: {len(fuentes_src)} (esperadas {len(src_cat)})")
        if esq.nombre == "ticketup_bi":
            control(len(vistas) == 8, f"ticketup_bi tiene 8 vistas según AGENTS.md: encontradas {len(vistas)}")
        if esq.nombre == "ticketup_dw":
            control(len(vistas) == 2, f"ticketup_dw tiene 2 vistas según AGENTS.md: encontradas {len(vistas)}")

        texto = mmd[clave]
        esperadas = tablas | ({VISTA_BI} if clave == "bi" else vistas if clave == "dw" else set())
        faltan_mmd = sorted(n for n in esperadas if not re.search(rf"^\s+{re.escape(n)} \{{", texto, re.M))
        rel_mmd = sum(1 for l in texto.splitlines() if re.search(r"(--|\.\.)", l) and " : " in l)
        control(not faltan_mmd, f"Mermaid {clave}: {len(esperadas) - len(faltan_mmd)} entidades de {len(esperadas)} · "
                f"{rel_mmd} relaciones", [f"faltan: {faltan_mmd}"] if faltan_mmd else None)

    informe.append("")
    informe.append("== mermaid/04_Vistas_consumo.mmd")
    texto = mmd["vistas"]
    _, bi = esquemas["bi"]
    _, dw = esquemas["dw"]
    esperadas_fl = {(sid(e, n), sid(esq.nombre, v)) for esq in (bi, dw) for v, fs in esq.fuentes.items() for e, n in fs}
    fl = set(re.findall(r"^\s+(\S+) -\.-> (\S+)$", texto, re.M))
    nodos_v = {sid(esq.nombre, v.nombre) for esq in (bi, dw) for v in esq.vistas}
    faltan_v = sorted(n for n in nodos_v if not re.search(rf'^\s+{n}\["', texto, re.M))
    control(fl == esperadas_fl and not faltan_v,
            f"flowchart: {len(nodos_v) - len(faltan_v)} de {len(nodos_v)} vistas · {len(fl)} aristas "
            f"(catálogo: {len(esperadas_fl)})",
            ([f"faltan vistas: {faltan_v}"] if faltan_v else [])
            + ([f"diferencia: {sorted(fl ^ esperadas_fl)}"] if fl != esperadas_fl else []))

    informe.append("")
    informe.append(f"Resultado: {'TODO OK' if errores == 0 else f'{errores} control(es) con error'}")
    return informe


# --------------------------------------------------------------------------- main
def main() -> int:
    print(f"Leyendo catálogo de {DSN} ...")
    with psycopg.connect(DSN) as conn:
        conn.read_only = True
        er = cargar_esquema(conn, "ticketup")
        bi = cargar_esquema(conn, "ticketup_bi", contar_filas=True)
        dw = cargar_esquema(conn, "ticketup_dw", contar_filas=True)
    for e in (er, bi, dw):
        print(f"  {e.nombre}: {len(e.tablas_base)} tablas, {len(e.vistas)} vistas, {e.total_fks()} FK")

    generar_er(er).guardar(SALIDA / ARCH_ER)
    dz_bi = generar_constelacion(bi)
    dz_bi.guardar(SALIDA / ARCH_BI)
    dz_dw = generar_estrella(dw)
    dz_dw.guardar(SALIDA / ARCH_DW)
    print(f"  capa de consumo ticketup_bi: {dz_bi.resumen_consumo}")
    print(f"  vistas planas ticketup_dw: {dz_dw.resumen_consumo}")

    mmd_er, omitidas = mermaid_er(er)
    mmd = {"er": mmd_er, "bi": mermaid_constelacion(bi), "dw": mermaid_estrella(dw), "vistas": mermaid_vistas(bi, dw)}
    carpeta_mmd = SALIDA / "mermaid"
    carpeta_mmd.mkdir(exist_ok=True)
    for clave, nombre in (("er", "01_ER"), ("bi", "02_Constelacion"), ("dw", "03_Estrella"),
                          ("vistas", "04_Vistas_consumo")):
        (carpeta_mmd / f"{nombre}.mmd").write_text(mmd[clave] + "\n", encoding="utf-8", newline="\n")
    escribir_markdown(er, bi, dw, mmd, omitidas)

    informe = validar({"er": (ARCH_ER, er), "bi": (ARCH_BI, bi), "dw": (ARCH_DW, dw)}, mmd)
    cabecera = [f"Validación de diagramas TicketUP SA - {dt.datetime.now():%d/%m/%Y %H:%M}", f"Fuente: {DSN}", ""]
    (SALIDA / "validacion_diagramas.txt").write_text("\n".join(cabecera + informe) + "\n", encoding="utf-8",
                                                     newline="\n")
    print("\n".join(informe))
    return 0 if informe[-1].endswith("TODO OK") else 1


if __name__ == "__main__":
    sys.exit(main())
