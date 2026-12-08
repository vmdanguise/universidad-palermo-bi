# -*- coding: utf-8 -*-
"""Prueba el cubo de TicketUP por la API REST de Cube y concilia con las cifras del tablero.

Uso:  python probar_cube.py [http://localhost:4000]
Sale con código 1 si alguna cifra no coincide.
"""
import base64
import hashlib
import hmac
import json
import sys
import time
import urllib.error
import urllib.request

CUBE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:4000"
SECRETO = b"ticketup-demo-local-no-usar-en-produccion"
UNIVERSO = ["ventas.universo_2024"]


def jwt():
    b64 = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=")  # noqa: E731
    cuerpo = b64({"alg": "HS256", "typ": "JWT"}) + b"." + b64({"iat": int(time.time()), "rol": "demo"})
    firma = base64.urlsafe_b64encode(hmac.new(SECRETO, cuerpo, hashlib.sha256).digest()).rstrip(b"=")
    return (cuerpo + b"." + firma).decode()


def cargar(consulta):
    url = f"{CUBE}/cubejs-api/v1/load"
    datos = json.dumps({"query": consulta}).encode()
    for _ in range(60):
        req = urllib.request.Request(url, data=datos, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", jwt())
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                resp = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{e.code}: {e.read().decode()[:600]}") from None
        if resp.get("error") == "Continue wait":
            time.sleep(1)
            continue
        if "error" in resp:
            raise RuntimeError(resp["error"])
        return resp["data"]
    raise RuntimeError("Cube no respondió a tiempo")


def num(v):
    return round(float(v), 2) if v is not None else None


PRUEBAS = [
    ("Ventas 2024: compras / tickets / monto",
     {"measures": ["ventas.compras", "ventas.tickets", "ventas.monto"], "segments": UNIVERSO},
     lambda d: [(num(d[0]["ventas.compras"]), num(d[0]["ventas.tickets"]), num(d[0]["ventas.monto"]))],
     [(39, 244, 9900000)]),
    ("Ventas 2024: eventos con ventas",
     {"measures": ["eventos.cantidad"], "segments": UNIVERSO, "dimensions": [],
      "filters": [{"member": "ventas.tickets", "operator": "gt", "values": ["0"]}]},
     None, None),
    ("Ventas 2024 por club (roll-up de evento a club)",
     {"measures": ["ventas.tickets", "ventas.monto"], "dimensions": ["eventos.club"], "segments": UNIVERSO,
      "order": {"eventos.club": "asc"}},
     lambda d: [(r["eventos.club"], num(r["ventas.tickets"])) for r in d], None),
    ("Ventas por mes del evento y club (pre-agregación mensual_por_club)",
     {"measures": ["ventas.tickets", "ventas.monto"], "dimensions": ["eventos.club"],
      "timeDimensions": [{"dimension": "ventas.fecha_evento", "granularity": "month",
                          "dateRange": ["2024-01-01", "2024-12-31"]}],
      "filters": [{"member": "ventas.estado_compra", "operator": "equals", "values": ["APROBADA"]},
                  {"member": "ventas.moneda", "operator": "equals", "values": ["ARS"]}],
      "order": {"ventas.fecha_evento": "asc"}},
     lambda d: [len(d)], None),
    ("Asistencia 2024: intentos / ingresos / denegados / fans únicos / eventos",
     {"measures": ["accesos.intentos", "accesos.ingresos", "accesos.denegados", "accesos.fans_unicos",
                   "accesos.eventos_con_accesos", "accesos.media_ingresos_por_evento"],
      "timeDimensions": [{"dimension": "accesos.fecha_evento", "dateRange": ["2024-01-01", "2024-12-31"]}]},
     lambda d: [tuple(num(d[0][k]) for k in ["accesos.intentos", "accesos.ingresos", "accesos.denegados",
                                              "accesos.fans_unicos", "accesos.eventos_con_accesos",
                                              "accesos.media_ingresos_por_evento"])],
     [(20, 19, 1, 11, 6, 3.17)]),
    ("Asistencia 2024 por club: ingresos y fans únicos (slice por club)",
     {"measures": ["accesos.ingresos", "accesos.fans_unicos"], "dimensions": ["eventos.club"],
      "timeDimensions": [{"dimension": "accesos.fecha_evento", "dateRange": ["2024-01-01", "2024-12-31"]}],
      "order": {"eventos.club": "asc"}},
     lambda d: [(r["eventos.club"], num(r["accesos.ingresos"]), num(r["accesos.fans_unicos"])) for r in d],
     [("ATS", 7, 5), ("RCA", 6, 4), ("SAN", 6, 3)]),
    ("Objetivos ene-mar 2025: cumplimiento global (cociente de sumas)",
     {"measures": ["objetivos.objetivo_tickets", "objetivos.tickets_vendidos", "objetivos.objetivo_monto",
                   "objetivos.monto_vendido", "objetivos.cumplimiento_tickets_pct",
                   "objetivos.cumplimiento_monto_pct"]},
     lambda d: [tuple(num(d[0][k]) for k in ["objetivos.objetivo_tickets", "objetivos.tickets_vendidos",
                                              "objetivos.objetivo_monto", "objetivos.monto_vendido",
                                              "objetivos.cumplimiento_tickets_pct",
                                              "objetivos.cumplimiento_monto_pct"])],
     [(11050, 10185, 132500000, 123350000, 92.17, 93.09)]),
    ("Objetivos por club (drill-down del total a club)",
     {"measures": ["objetivos.cumplimiento_tickets_pct", "objetivos.cumplimiento_monto_pct"],
      "dimensions": ["objetivos.club"], "order": {"objetivos.club": "asc"}},
     lambda d: [(r["objetivos.club"], num(r["objetivos.cumplimiento_tickets_pct"]),
                 num(r["objetivos.cumplimiento_monto_pct"])) for r in d], None),
]


def main():
    errores = 0
    for titulo, consulta, extraer, esperado in PRUEBAS:
        try:
            datos = cargar(consulta)
        except RuntimeError as e:
            errores += 1
            print(f"ERROR  {titulo}\n       {e}")
            continue
        obtenido = extraer(datos) if extraer else datos
        if esperado is None:
            print(f"INFO   {titulo}\n       {obtenido}")
        elif obtenido == esperado:
            print(f"OK     {titulo}\n       {obtenido}")
        else:
            errores += 1
            print(f"DIFIERE {titulo}\n       obtenido {obtenido}\n       esperado {esperado}")
    print(f"\n{len(PRUEBAS) - errores}/{len(PRUEBAS)} pruebas sin error")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
