# -*- coding: utf-8 -*-
"""Ejecuta scripts SQL contra un PostgreSQL 16.
Uso:  python ejecutar_sql.py <uri> archivo1.sql [archivo2.sql ...]
Si el script devuelve filas, las imprime (sirve para las consultas)."""
import sys
from pathlib import Path

import psycopg

uri, archivos = sys.argv[1], sys.argv[2:]
with psycopg.connect(uri, autocommit=True) as cx:
    for a in archivos:
        texto = Path(a).read_text(encoding="utf-8")
        print(f"===== {Path(a).name}")
        with cx.cursor() as cur:
            cur.execute(texto)
            while True:
                if cur.description:
                    cols = [d.name for d in cur.description]
                    filas = cur.fetchall()
                    print(" | ".join(cols))
                    for f in filas[:60]:
                        print(" | ".join("" if v is None else str(v) for v in f))
                    print(f"({len(filas)} filas)\n")
                if not cur.nextset():
                    break
