# -*- coding: utf-8 -*-
"""Genera capturas PNG de las 4 pestañas del tablero (evidencias) con Edge headless.

Activa el enlace público del tablero (solo entorno local de demostración) para no
depender del login, y guarda las imágenes en evidencias/metabase/.
Uso:  python capturas_metabase.py [id_tablero]
"""
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

MB = "http://localhost:3000"
AQUI = Path(__file__).resolve().parent
SALIDA = AQUI.parent / "evidencias" / "metabase"
EDGE = next((p for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                         r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"] if Path(p).exists()), None)


def api(metodo, ruta, cuerpo=None, sesion=None):
    req = urllib.request.Request(MB + ruta, method=metodo,
                                 data=json.dumps(cuerpo).encode() if cuerpo is not None else None)
    req.add_header("Content-Type", "application/json")
    if sesion:
        req.add_header("X-Metabase-Session", sesion)
    with urllib.request.urlopen(req, timeout=60) as r:
        texto = r.read().decode()
        return json.loads(texto) if texto else None


def main():
    tablero = sys.argv[1] if len(sys.argv) > 1 else (AQUI / "tablero_url.txt").read_text().strip().rsplit("/", 1)[1]
    s = api("POST", "/api/session", {"username": "admin@ticketup.local", "password": "TicketUP-BI-2026!"})["id"]
    api("PUT", "/api/setting/enable-public-sharing", {"value": True}, s)
    uuid = api("POST", f"/api/dashboard/{tablero}/public_link", {}, s)["uuid"]
    tabs = api("GET", f"/api/dashboard/{tablero}", sesion=s)["tabs"]
    SALIDA.mkdir(parents=True, exist_ok=True)
    perfil = AQUI / ".edge_perfil"
    for i, tab in enumerate(sorted(tabs, key=lambda t: t["position"]), 1):
        nombre = f"{i:02d}_{tab['name'].replace(' ', '_').replace('ó', 'o')}.png"
        url = f"{MB}/public/dashboard/{uuid}?tab={tab['id']}"
        destino = SALIDA / nombre
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={perfil}", "--window-size=1600,1500",
                        "--virtual-time-budget=25000", f"--screenshot={destino}", url],
                       check=True, capture_output=True, timeout=180)
        print(f"  {destino.name}  ({destino.stat().st_size // 1024} KB)  {url}")
        time.sleep(1)
    shutil.rmtree(perfil, ignore_errors=True)
    (AQUI / "tablero_publico_url.txt").write_text(f"{MB}/public/dashboard/{uuid}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
