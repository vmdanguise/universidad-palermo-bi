# -*- coding: utf-8 -*-
"""Consulta la API SQL de Cube (protocolo PostgreSQL) y guarda resultados/cube_api_sql.txt.

Uso:  python probar_cube_sql.py [puerto]     # 15432 sin Docker (por defecto), 15433 en Docker
"""
import sys
import time
from pathlib import Path

import psycopg

PUERTO = sys.argv[1] if len(sys.argv) > 1 else "15432"
SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "cube_api_sql.txt"
CONSULTAS = [
    ("Tickets 2024 por club (roll-up evento -> club)",
     "SELECT eventos.club, MEASURE(ventas.tickets) AS tickets, MEASURE(ventas.monto) AS monto "
     "FROM ventas CROSS JOIN eventos WHERE ventas.universo_2024 GROUP BY 1 ORDER BY 1"),
    ("Asistencia 2024 por club (slice)",
     "SELECT eventos.club, MEASURE(accesos.ingresos) AS ingresos, MEASURE(accesos.fans_unicos) AS fans_unicos "
     "FROM accesos CROSS JOIN eventos WHERE accesos.fecha_evento >= '2024-01-01' "
     "AND accesos.fecha_evento < '2025-01-01' GROUP BY 1 ORDER BY 1"),
    ("Cumplimiento de objetivos ene-mar 2025 por club (drill-down)",
     "SELECT objetivos.club, MEASURE(objetivos.cumplimiento_tickets_pct) AS tickets_pct, "
     "MEASURE(objetivos.cumplimiento_monto_pct) AS monto_pct FROM objetivos GROUP BY 1 ORDER BY 1"),
]

lineas = [f"# API SQL de Cube en 127.0.0.1:{PUERTO} (usuario cube, db db) - {time.strftime('%d/%m/%Y %H:%M')}", ""]
with psycopg.connect(host="127.0.0.1", port=int(PUERTO), user="cube", password="cube", dbname="db",
                     autocommit=True, connect_timeout=15) as cx:
    for titulo, sql in CONSULTAS:
        lineas += [f"-- {titulo}", sql + ";"]
        try:
            cur = cx.execute(sql)
            lineas.append(" | ".join(d.name for d in cur.description))
            lineas += [" | ".join(str(v) for v in f) for f in cur.fetchall()]
        except Exception as e:  # noqa: BLE001
            lineas.append(f"ERROR: {e}")
        lineas.append("")
SALIDA.write_text("\n".join(lineas), encoding="utf-8")
print("\n".join(lineas))
