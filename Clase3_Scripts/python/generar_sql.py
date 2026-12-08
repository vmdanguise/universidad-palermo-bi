# -*- coding: utf-8 -*-
"""Escribe sql/03_datos_sinteticos.sql a partir de datos_sinteticos.py (sin base de datos)."""
from pathlib import Path
import datos_sinteticos as d

ORDEN = ["pais", "tipo_cambio", "organizacion", "recinto", "tribuna", "sector", "temporada", "evento",
         "evento_sector", "usuario", "tipo_ticket", "compra", "pago", "ticket", "ticket_escaneado"]
SERIALES = {"recinto": "recinto_id", "tribuna": "tribuna_id", "sector": "sector_id", "temporada": "temporada_id",
            "pago": "pago_id", "ticket_escaneado": "escaneo_id"}
COMENTARIO = {
    "pais": "Paises del CSV (country_code, country_name) + moneda",
    "tipo_cambio": "Cotizacion 2024 (simplificada: constante en el anio)",
    "organizacion": "5 clubes clientes (codigos del CSV) + 10 rivales. Nombres ficticios",
    "recinto": "Un estadio por club cliente",
    "tribuna": "Tribunas con nombres tomados del CSV (grandstand)",
    "sector": "Sectores con nombres tomados del CSV (sector)",
    "temporada": "Temporadas 2024-I, 2024-II y 2025-I",
    "evento": "13 eventos: 12 de 2024 (uno suspendido) y 1 de 2025 en preventa",
    "evento_sector": "Precio y cupo de cada localidad por evento (el precio varia segun la localidad y el evento)",
    "usuario": "dim_user = 0 es el comprador anonimo; 22 fans identificados (13 COL, 9 MEX)",
    "tipo_ticket": "Valores de type del CSV",
    "compra": "Compras individuales, de boleteria (anonimas), cortesias, cargas por lote y abonos",
    "pago": "Un pago aprobado por compra con monto > 0 (y un rechazo previo)",
    "ticket": "1 fila = 1 entrada (QR)",
    "ticket_escaneado": "Lecturas del QR: OK = ingreso valido; duplicado / rechazado no son asistencia",
}
TABLAS = dict(d.TABLAS)


def lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
    return "'" + str(v).replace("'", "''") + "'"


out = ["-- =====================================================================",
       "-- TicketUP - Clase 3 - Script 03: datos sinteticos de prueba (esquema oltp)",
       "-- Generado por Clase3_Scripts/python/generar_sql.py (determinístico, sin azar).",
       "-- Los codigos de evento, club, tribuna y sector se toman del CSV scanned_tickets;",
       "-- nombres, fechas de evento, clientes, pagos y capacidades son inventados.",
       "-- =====================================================================",
       "SET search_path = oltp;", "BEGIN;", ""]
for t in ORDEN:
    filas = TABLAS[t]
    cols = list(filas[0].keys())
    out.append(f"-- {t}: {COMENTARIO[t]} ({len(filas)} filas)")
    out.append(f"INSERT INTO {t} ({', '.join(cols)}) VALUES")
    out.append(",\n".join("    (" + ", ".join(lit(f[c]) for c in cols) + ")" for f in filas) + ";")
    out.append("")
out.append("-- Los seriales se cargaron con valores explicitos: se ajustan las secuencias")
for t, c in SERIALES.items():
    out.append(f"SELECT setval(pg_get_serial_sequence('oltp.{t}', '{c}'), (SELECT max({c}) FROM oltp.{t}));")
out += ["", "COMMIT;", ""]
Path(__file__).resolve().parent.parent.joinpath("sql", "03_datos_sinteticos.sql").write_text("\n".join(out), encoding="utf-8")
print("ok", sum(len(TABLAS[t]) for t in ORDEN), "filas")
