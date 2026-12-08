# -*- coding: utf-8 -*-
"""Recrea todo el TP desde cero y guarda las salidas en ../resultados.
Uso:  python ejecutar_todo.py [uri]
Sin uri levanta un PostgreSQL 16 embebido con pgserver (pip install pgserver psycopg[binary]).
"""
import contextlib
import io
import runpy
import sys
from pathlib import Path

import psycopg

BASE = Path(__file__).resolve().parent.parent
SQL = BASE / "sql"
RES = BASE / "resultados"
SCRIPTS = ["01_ddl_oltp.sql", "02_datos_prueba_oltp.sql", "03_vistas_oltp.sql", "04_consultas_oltp.sql",
           "05_ddl_dw.sql", "06_etl_oltp_a_dw.sql", "07_consultas_dw.sql", "08_vistas_bi.sql"]


def ejecutar(cx, archivo):
    salida = [f"===== {archivo.name}"]
    with cx.cursor() as cur:
        cur.execute(archivo.read_text(encoding="utf-8"))
        while True:
            if cur.description and cur.description[0].name != "setval":
                filas = cur.fetchall()
                salida.append(" | ".join(d.name for d in cur.description))
                salida += [" | ".join("" if v is None else str(v) for v in f) for f in filas[:100]]
                salida.append(f"({len(filas)} filas)\n")
            if not cur.nextset():
                break
    return "\n".join(salida)


def main():
    if len(sys.argv) > 1:
        uri = sys.argv[1]
    else:
        import pgserver
        uri = pgserver.get_server(BASE / ".pgdata", cleanup_mode=None).get_uri()
    with contextlib.redirect_stdout(io.StringIO()):
        runpy.run_path(str(BASE / "python" / "generar_datos_prueba.py"), run_name="__main__")
    RES.mkdir(exist_ok=True)
    with psycopg.connect(uri, autocommit=True) as cx:
        for nombre in SCRIPTS:
            texto = ejecutar(cx, SQL / nombre)
            (RES / nombre.replace(".sql", ".txt")).write_text(texto, encoding="utf-8")
            print(f"OK  {nombre}")
    print("Resultados en", RES)


if __name__ == "__main__":
    main()
