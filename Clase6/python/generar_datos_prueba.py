# -*- coding: utf-8 -*-
"""
TicketUP - TP Final - Generador del set de datos de prueba (esquema oltp).
Escribe ../sql/02_datos_prueba_oltp.sql con INSERTs para todas las tablas.
Es determinístico: usa una semilla fija, siempre produce el mismo archivo.
Los codigos de club, tribuna y sector imitan los del CSV scanned_tickets;
nombres, fechas, clientes, pagos y capacidades son ficticios.
"""
import hashlib
import random
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

R = random.Random(20241)


def ts(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def fmt(d):
    return d.strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ referencia
PAIS = [
    dict(country_code="COL", country_name="Colombia", descripcion="Operacion Colombia. Precios en pesos colombianos.", moneda="COP"),
    dict(country_code="MEX", country_name="Mexico", descripcion="Operacion Mexico. Precios en pesos mexicanos.", moneda="MXN"),
]
MONEDA = {"COL": "COP", "MEX": "MXN"}

# Cotizacion mensual 2024-01 .. 2025-06 (unidades por USD, valores aproximados)
_TC = {
    "COP": [3910, 3935, 3905, 3870, 3880, 3990, 4060, 4045, 4170, 4250, 4390, 4370, 4290, 4180, 4110, 4170, 4160, 4100],
    "MXN": [17.1, 17.0, 16.8, 16.9, 17.0, 18.2, 18.0, 19.2, 19.6, 19.9, 20.4, 20.3, 20.6, 20.5, 20.1, 19.9, 19.6, 19.2],
}
TIPO_CAMBIO = []
for mon, valores in _TC.items():
    for i, v in enumerate(valores):
        TIPO_CAMBIO.append(dict(moneda=mon, anio=2024 + i // 12, mes=i % 12 + 1, unidades_por_usd=float(v)))

DISCIPLINA = [
    dict(disciplina_code="FUTBOL", nombre="Futbol", es_por_equipos=True),
    dict(disciplina_code="BASQUET", nombre="Basquet", es_por_equipos=True),
    dict(disciplina_code="TENIS", nombre="Tenis", es_por_equipos=False),
]

# codigo, nombre, ciudad, pais, disciplina, es_cliente
_ORG = [
    ("RCA", "Racing Caribe", "Cartagena", "COL", "FUTBOL", True),
    ("ALZ", "Alianza del Norte FC", "Valledupar", "COL", "FUTBOL", True),
    ("LLA", "Llaneros del Meta", "Villavicencio", "COL", "FUTBOL", True),
    ("TIT", "Titanes de Barranquilla", "Barranquilla", "COL", "BASQUET", True),
    ("OPB", "Open de Bogota", "Bogota", "COL", "TENIS", True),
    ("ATS", "Atletico Sierra", "Guadalajara", "MEX", "FUTBOL", True),
    ("SAN", "Santos del Desierto", "Torreon", "MEX", "FUTBOL", True),
    ("HAL", "Halcones de Jalisco", "Zapopan", "MEX", "BASQUET", True),
    ("AMX", "Abierto de Monterrey", "Monterrey", "MEX", "TENIS", True),
    # rivales (no venden con TicketUP)
    ("LEO", "Leones del Valle", "Cali", "COL", "FUTBOL", False),
    ("BAQ", "Barranquilla Unidos", "Barranquilla", "COL", "FUTBOL", False),
    ("ATL", "Atletico Litoral", "Santa Marta", "COL", "FUTBOL", False),
    ("ENV", "Envigado Sur", "Envigado", "COL", "FUTBOL", False),
    ("BCH", "Bochica FC", "Tunja", "COL", "FUTBOL", False),
    ("ONC", "Once Andino", "Manizales", "COL", "FUTBOL", False),
    ("QUI", "Quindio Deportivo", "Armenia", "COL", "FUTBOL", False),
    ("TOL", "Toluca Valle", "Toluca", "MEX", "FUTBOL", False),
    ("MTY", "Monterrey Norte", "Monterrey", "MEX", "FUTBOL", False),
    ("PUE", "Puebla Real", "Puebla", "MEX", "FUTBOL", False),
    ("AME", "Aguilas Metropolitanas", "Ciudad de Mexico", "MEX", "FUTBOL", False),
    ("CAI", "Caimanes de Cali", "Cali", "COL", "BASQUET", False),
    ("PIR", "Piratas de Bogota", "Bogota", "COL", "BASQUET", False),
    ("SOL", "Soles de Mexicali", "Mexicali", "MEX", "BASQUET", False),
    ("ABE", "Abejas de Leon", "Leon", "MEX", "BASQUET", False),
]
ORGANIZACION = [dict(sport_organization_code=c, nombre=n, ciudad=ci, country_code=p, disciplina_code=d, es_cliente=e)
                for c, n, ci, p, d, e in _ORG]
ORG = {o["sport_organization_code"]: o for o in ORGANIZACION}
CLIENTES = [o["sport_organization_code"] for o in ORGANIZACION if o["es_cliente"]]

_REC = {
    "RCA": ("Estadio Caribe", 16000), "ALZ": ("Estadio del Norte", 12000), "LLA": ("Estadio Llanero", 9000),
    "TIT": ("Coliseo Titan", 4000), "OPB": ("Centro de Tenis El Campin", 3500),
    "ATS": ("Estadio Sierra", 30000), "SAN": ("Estadio del Desierto", 28000), "HAL": ("Arena Halcon", 5000),
    "AMX": ("Club Sonoma Tenis", 4500),
}
RECINTO = []
for i, c in enumerate(CLIENTES, start=1):
    RECINTO.append(dict(recinto_id=i, nombre=_REC[c][0], ciudad=ORG[c]["ciudad"], capacidad_total=_REC[c][1],
                        organizacion_code=c))
RECINTO_ORG = {r["organizacion_code"]: r["recinto_id"] for r in RECINTO}

# Por club: (tribuna, sector) para los roles 0 = popular (no numerado), 1 = platea (numerada), 2 = palco (numerado)
_TRIB = {
    "RCA": [("SUR_GRANDSTAND", "SUR_GRANDSTAND"), ("OCCIDENTAL_BAJA_GRANDSTAND", "OCCIDENTAL_BAJA"), ("BOX_RCA", "PALCO_2")],
    "ALZ": [("ORIENTAL", "SECTOR_14"), ("OCCIDENTAL", "SECTOR_2"), ("PALCO_ALCALDIA", "PALCO_ALCALDIA")],
    "LLA": [("ORIENTAL_GRANDSTAND", "ORIENTAL_GRANDSTAND"), ("OCCIDENTAL_GRANDSTAND", "OCCIDENTAL_GRANDSTAND"),
            ("PALCO_PRESIDENCIA_GRANDSTAND", "PALCO_PRESIDENCIA")],
    "TIT": [("GENERAL", "GENERAL"), ("PREFERENCIAL", "PREFERENCIAL"), ("COURTSIDE", "COURTSIDE")],
    "OPB": [("GENERAL", "GENERAL"), ("PREFERENCIAL", "PREFERENCIAL"), ("PALCO", "PALCO")],
    "ATS": [("ZONA_A_NORTE", "SECCION_40"), ("ZONA_PREF_PONIENTE", "SECCION_7"), ("VIP", "PALCOS")],
    "SAN": [("CABECERA_NORTE", "SECCION_15"), ("PLATEA", "PLATEA"), ("SUPER_PALCO", "CALIENTE")],
    "HAL": [("GENERAL", "GENERAL"), ("PREFERENCIAL", "PREFERENCIAL"), ("COURTSIDE", "COURTSIDE")],
    "AMX": [("GENERAL", "GENERAL"), ("PREFERENCIAL", "PREFERENCIAL"), ("PALCO", "PALCO")],
}
# Capacidad del popular y grilla de asientos (filas, asientos por fila) de platea y palco
_LAYOUT = {
    "FUTBOL": (400, ("ABCDE", 12), ("AB", 6)),
    "BASQUET": (250, ("ABCD", 10), ("A", 8)),
    "TENIS": (200, ("ABCD", 10), ("A", 6)),
}
# Precio base por rol (moneda local)
_PRECIO = {
    "RCA": (12000, 60000, 360000), "ALZ": (20000, 50000, 310000), "LLA": (15000, 45000, 250000),
    "TIT": (15000, 40000, 150000), "OPB": (60000, 150000, 400000),
    "ATS": (200, 900, 6000), "SAN": (250, 900, 5000), "HAL": (120, 350, 2000), "AMX": (400, 1000, 3500),
}

TRIBUNA, SECTOR, ASIENTO = [], [], []
SECTOR_ROL = {}          # (club, rol) -> sector_id
CAPACIDAD = {}           # sector_id -> capacidad por evento
ASIENTOS_SECTOR = defaultdict(list)
for c in CLIENTES:
    pop, platea, palco = _LAYOUT[ORG[c]["disciplina_code"]]
    for rol, (trib, sec) in enumerate(_TRIB[c]):
        tid = len(TRIBUNA) + 1
        TRIBUNA.append(dict(tribuna_id=tid, grandstand=trib, recinto_id=RECINTO_ORG[c]))
        sid = len(SECTOR) + 1
        SECTOR.append(dict(sector_id=sid, sector=sec, es_numerado=rol > 0, tribuna_id=tid))
        SECTOR_ROL[(c, rol)] = sid
        if rol == 0:
            CAPACIDAD[sid] = pop
        else:
            filas, por_fila = platea if rol == 1 else palco
            for f in filas:
                for n in range(1, por_fila + 1):
                    aid = len(ASIENTO) + 1
                    ASIENTO.append(dict(asiento_id=aid, fila=f, numero=n, sector_id=sid))
                    ASIENTOS_SECTOR[sid].append(aid)
            CAPACIDAD[sid] = len(ASIENTOS_SECTOR[sid])
ASI = {a["asiento_id"]: a for a in ASIENTO}

TEMPORADA = [
    dict(temporada_id=1, codigo="2024-I", anio=2024, semestre=1, fecha_desde="2024-01-15", fecha_hasta="2024-06-30"),
    dict(temporada_id=2, codigo="2024-II", anio=2024, semestre=2, fecha_desde="2024-07-01", fecha_hasta="2024-12-15"),
    dict(temporada_id=3, codigo="2025-I", anio=2025, semestre=1, fecha_desde="2025-01-15", fecha_hasta="2025-06-30"),
]

# ------------------------------------------------------------------ eventos
# club: [(fecha_hora, rival, clasico, rama, estado)]
_CAL = {
    "RCA": [("2024-02-10 20:00", "LEO", 0), ("2024-03-09 18:00", "ENV", 0), ("2024-04-13 20:00", "BAQ", 1),
            ("2024-05-18 19:00", "QUI", 0), ("2024-07-20 20:00", "ATL", 0), ("2024-08-10 20:00", "LEO", 0),
            ("2024-08-31 18:00", "ONC", 0), ("2024-10-05 18:00", "BAQ", 1), ("2024-11-09 19:00", "BCH", 0),
            ("2025-02-08 20:00", "BAQ", 1)],
    "ALZ": [("2024-03-16 17:00", "ENV", 0), ("2024-04-20 19:00", "BCH", 0), ("2024-07-27 20:00", "ONC", 0),
            ("2024-08-17 19:00", "QUI", 0), ("2024-09-21 18:00", "ATL", 0), ("2024-10-26 19:00", "LEO", 0),
            ("2025-02-15 19:00", "ENV", 0)],
    "LLA": [("2024-04-06 16:00", "QUI", 0), ("2024-08-24 16:00", "BAQ", 0), ("2024-09-28 16:00", "QUI", 0),
            ("2024-11-02 16:00", "ATL", 0), ("2025-02-22 16:00", "LEO", 0)],
    "ATS": [("2024-02-24 21:00", "TOL", 0), ("2024-03-23 21:00", "MTY", 1), ("2024-05-04 19:00", "PUE", 0),
            ("2024-08-03 21:00", "TOL", 0), ("2024-08-24 17:00", "PUE", 0, "FEMENINO"), ("2024-09-14 19:00", "MTY", 1),
            ("2024-10-12 21:00", "AME", 1), ("2024-11-16 17:00", "PUE", 0, "FEMENINO"), ("2025-03-01 21:00", "AME", 1)],
    "SAN": [("2024-02-17 19:00", "PUE", 0), ("2024-04-27 19:00", "TOL", 0), ("2024-07-20 19:00", "MTY", 0),
            ("2024-09-21 18:00", "PUE", 0, "FEMENINO", "suspendido"), ("2024-10-19 20:00", "TOL", 0),
            ("2024-11-23 20:00", "AME", 1), ("2025-03-08 20:00", "MTY", 0)],
    "TIT": [("2024-03-02 19:00", "CAI", 0), ("2024-04-14 19:00", "PIR", 0), ("2024-06-08 19:00", "CAI", 0),
            ("2024-08-11 19:00", "PIR", 1), ("2024-09-07 19:00", "CAI", 0), ("2024-10-20 19:00", "PIR", 1),
            ("2025-02-23 19:00", "CAI", 0)],
    "HAL": [("2024-03-30 20:00", "SOL", 0), ("2024-05-11 20:00", "ABE", 0), ("2024-06-22 20:00", "SOL", 0),
            ("2024-08-18 20:00", "ABE", 0), ("2024-09-29 20:00", "SOL", 0)],
    "OPB": [("2024-06-14 15:00", None, 0), ("2024-06-15 15:00", None, 0), ("2024-06-16 14:00", None, 1)],
    "AMX": [("2024-10-05 16:00", None, 0), ("2024-10-06 13:00", None, 1)],
}
_DEMANDA = {"RCA": 120, "ATS": 130, "SAN": 90, "ALZ": 80, "LLA": 45, "TIT": 60, "HAL": 40, "OPB": 70, "AMX": 65}

EVENTO, EVENTO_SECTOR = [], []
PRECIO = {}
_nro = defaultdict(int)
for c in CLIENTES:
    for item in _CAL[c]:
        fh, riv, clasico = item[0], item[1], item[2]
        rama = item[3] if len(item) > 3 else "GENERAL"
        anio = int(fh[:4])
        mes = int(fh[5:7])
        temp = 3 if anio == 2025 else (1 if mes <= 6 else 2)
        estado = item[4] if len(item) > 4 else ("programado" if anio == 2025 else "finalizado")
        disc = ORG[c]["disciplina_code"]
        _nro[(c, temp, rama)] += 1
        n = _nro[(c, temp, rama)]
        tcod = {1: "2024I", 2: "2024II", 3: "2025I"}[temp]
        if disc == "TENIS":
            code = f"{c}_{anio}_JORNADA_{n}"
            nombre = f"{ORG[c]['nombre']} {anio} - " + ("Final" if clasico else f"Jornada {n}")
        elif c in ("ATS", "SAN"):
            code = f"{c}_{anio}_{'FEM_' if rama == 'FEMENINO' else ''}PARTIDO_{n}" + ("" if temp != 2 else "_II")
            nombre = f"{ORG[c]['nombre']} vs {ORG[riv]['nombre']}" + (" (femenino)" if rama == "FEMENINO" else "")
        else:
            code = f"{c}_VS_{riv}_{n}_{tcod}"
            nombre = f"{ORG[c]['nombre']} vs {ORG[riv]['nombre']}"
        EVENTO.append(dict(event_code=code, event_type="EVENT", disciplina_code=disc, nombre=nombre, fecha_hora=fh + ":00",
                           estado=estado, rama=rama, es_clasico=bool(clasico), temporada_id=temp, recinto_id=RECINTO_ORG[c],
                           organizacion_code=c, rival_code=riv))
        factor = (1.3 if clasico else 1.0) * (0.5 if rama == "FEMENINO" else 1.0) * (1.08 if temp == 2 else 1.0)
        for rol in range(3):
            sid = SECTOR_ROL[(c, rol)]
            base = _PRECIO[c][rol] * factor
            paso = 1000 if MONEDA[ORG[c]["country_code"]] == "COP" else 10
            precio = round(base / paso) * paso
            EVENTO_SECTOR.append(dict(event_code=code, sector_id=sid, precio=float(precio), capacidad=CAPACIDAD[sid]))
            PRECIO[(code, sid)] = float(precio)
EV = {e["event_code"]: e for e in EVENTO}
EV_CLASICO = {}
for c in CLIENTES:
    for item, e in zip(_CAL[c], [e for e in EVENTO if e["organizacion_code"] == c]):
        EV_CLASICO[e["event_code"]] = item[2]

TIPO_TICKET = [
    dict(type="TICKET", descripcion="Entrada individual paga", es_cortesia=False, es_abono=False, genera_ingreso=True),
    dict(type="SUBSCRIPTION", descripcion="Entrada emitida por un abono de temporada", es_cortesia=False, es_abono=True, genera_ingreso=True),
    dict(type="EVENT_COURTESY", descripcion="Invitacion para un evento puntual", es_cortesia=True, es_abono=False, genera_ingreso=False),
    dict(type="SUBSCRIPTION_COURTESY", descripcion="Abono de temporada sin cargo", es_cortesia=True, es_abono=True, genera_ingreso=False),
    dict(type="OTHERS", descripcion="Acreditaciones sin costo (prensa, staff, carga por lote)", es_cortesia=False, es_abono=False, genera_ingreso=False),
]
TIPO = {t["type"]: t for t in TIPO_TICKET}

# ------------------------------------------------------------------ usuarios
_NOMBRES = ["Valentina", "Santiago", "Camila", "Andres", "Daniela", "Julian", "Mariana", "Felipe", "Laura", "Sebastian",
            "Paula", "Nicolas", "Isabella", "Diego", "Ximena", "Luis", "Fernanda", "Jorge", "Regina", "Emiliano",
            "Sofia", "Carlos", "Lucia", "Mateo", "Gabriela", "Alejandro", "Natalia", "Ricardo", "Juliana", "Tomas"]
_APELLIDOS = ["Gomez", "Rodriguez", "Martinez", "Lopez", "Herrera", "Castro", "Rojas", "Ortiz", "Pardo", "Mejia",
              "Restrepo", "Vargas", "Cardenas", "Hernandez", "Flores", "Ramirez", "Torres", "Navarro", "Salazar", "Cruz",
              "Mendoza", "Aguilar", "Suarez", "Jimenez", "Morales", "Reyes", "Castillo", "Ruiz", "Perez", "Diaz"]
# hinchas por club + compradores sin club favorito (casuales)
_FANS = {"RCA": 30, "ALZ": 22, "LLA": 14, "TIT": 16, "ATS": 30, "SAN": 24, "HAL": 14}
_CASUALES = {"COL": 20, "MEX": 20}

USUARIO = [dict(dim_user=0, nombre="ANONIMO", apellido="SIN USUARIO", documento=None, email=None,
                fecha_nacimiento=None, country_code=None, fecha_alta="2019-01-01", es_anonimo=True)]
FANS_CLUB = defaultdict(list)          # club -> [dim_user] en orden de fidelidad
USUARIOS_PAIS = defaultdict(list)
_usados = set()
_ids = {"COL": 240000, "MEX": 300000}


def _nuevo_usuario(pais):
    while True:
        n, a = R.choice(_NOMBRES), R.choice(_APELLIDOS)
        if (n, a) not in _usados:
            _usados.add((n, a))
            break
    _ids[pais] += R.randint(37, 911)
    uid = _ids[pais]
    nac = f"{R.randint(1962, 2005)}-{R.randint(1, 12):02d}-{R.randint(1, 28):02d}"
    alta = f"{R.randint(2019, 2023)}-{R.randint(1, 12):02d}-{R.randint(1, 28):02d}"
    USUARIO.append(dict(dim_user=uid, nombre=n, apellido=a,
                        documento=f"{'CC' if pais == 'COL' else 'CURP'}-{R.randint(10000000, 99999999)}",
                        email=f"{n.lower()}.{a.lower()}@mail.com", fecha_nacimiento=nac, country_code=pais,
                        fecha_alta=alta, es_anonimo=False))
    USUARIOS_PAIS[pais].append(uid)
    return uid


for club, k in _FANS.items():
    for _ in range(k):
        FANS_CLUB[club].append(_nuevo_usuario(ORG[club]["country_code"]))
for pais, k in _CASUALES.items():
    for _ in range(k):
        _nuevo_usuario(pais)
US = {u["dim_user"]: u for u in USUARIO}

# ------------------------------------------------------------------ productos
_PROD = {
    "FUTBOL": [("MERCHANDISING", "Camiseta oficial", 180000, 1500), ("MERCHANDISING", "Bufanda", 35000, 300),
               ("MERCHANDISING", "Gorra", 45000, 350), ("TOUR", "Tour del estadio", 40000, 250)],
    "BASQUET": [("MERCHANDISING", "Camiseta oficial", 120000, 1000), ("MERCHANDISING", "Gorra", 40000, 300),
                ("TOUR", "Tour de la arena", 25000, 150)],
    "TENIS": [("MERCHANDISING", "Gorra del torneo", 50000, 400), ("MERCHANDISING", "Toalla oficial", 60000, 450)],
}
PRODUCTO = []
for c in CLIENTES:
    for tipo, nombre, cop, mxn in _PROD[ORG[c]["disciplina_code"]]:
        PRODUCTO.append(dict(producto_id=len(PRODUCTO) + 1, organizacion_code=c, tipo=tipo, nombre=nombre,
                             precio_lista=float(cop if ORG[c]["country_code"] == "COL" else mxn), activo=True))
PROD_CLUB = defaultdict(list)
for p in PRODUCTO:
    PROD_CLUB[p["organizacion_code"]].append(p)

# ------------------------------------------------------------------ ventas
COMPRA, PAGO, TICKET, TICKET_ESCANEADO, RELOCALIZACION, COMPRA_PRODUCTO = [], [], [], [], [], []
CMP = {}
_cnt = defaultdict(int)
libres = {}                      # (evento, sector) -> asientos libres (lista) o cupo restante (int)
for es in EVENTO_SECTOR:
    sid = es["sector_id"]
    libres[(es["event_code"], sid)] = list(ASIENTOS_SECTOR[sid]) if ASIENTOS_SECTOR[sid] else es["capacidad"]


def nueva_compra(usuario, fecha, canal):
    _cnt["compra"] += 1
    ref = str(uuid.UUID(hex=hashlib.md5(f"tp-cp-{_cnt['compra']}".encode()).hexdigest()))
    c = dict(purchase_reference=ref, dim_user=usuario, fecha_compra=fmt(fecha), monto_total=0.0, canal=canal)
    COMPRA.append(c)
    CMP[ref] = c
    return c


def reservar(ev, sid, q, contiguos=True):
    """Devuelve una lista de q asientos (o q Nones si no es numerado). None si no hay lugar."""
    disp = libres[(ev, sid)]
    if isinstance(disp, int):
        if disp < q:
            return None
        libres[(ev, sid)] = disp - q
        return [None] * q
    if len(disp) < q:
        return None
    ini = R.randint(0, len(disp) - q) if contiguos else 0
    elegidos = disp[ini:ini + q]
    del disp[ini:ini + q]
    return elegidos


def nuevo_ticket(compra, ev, sid, tipo, precio, asiento):
    _cnt["ticket"] += 1
    tid = hashlib.md5(f"tp-tk-{_cnt['ticket']}".encode()).hexdigest()[:24]
    estado = "anulado" if EV[ev]["estado"] == "suspendido" else "activo"
    TICKET.append(dict(ticket_id=tid, purchase_reference=compra["purchase_reference"], type=tipo, event_code=ev,
                       sector_id=sid, asiento_id=asiento, mean_price=float(precio), estado=estado,
                       updated_at=compra["fecha_compra"]))
    compra["monto_total"] += precio
    return TICKET[-1]


def emitir(compra, ev, rol, tipo, q, precio_factor=1.0):
    """Emite q tickets en el sector del rol; si no hay lugar baja al popular."""
    club = EV[ev]["organizacion_code"]
    for r in (rol, 0):
        sid = SECTOR_ROL[(club, r)]
        asientos = reservar(ev, sid, q)
        if asientos is not None:
            precio = round(PRECIO[(ev, sid)] * precio_factor, 2) if TIPO[tipo]["genera_ingreso"] else 0.0
            return [nuevo_ticket(compra, ev, sid, tipo, precio, a) for a in asientos]
    return []


def zipf(lista):
    pesos = [1 / (i + 1) ** 0.9 for i in range(len(lista))]
    return R.choices(lista, weights=pesos)[0]


def agregar_merch(compra, club, excluir_tour=True):
    prods = [p for p in PROD_CLUB[club] if not (excluir_tour and p["tipo"] == "TOUR")]
    for p in R.sample(prods, k=min(len(prods), R.choice([1, 1, 2]))):
        q = R.choice([1, 1, 2])
        COMPRA_PRODUCTO.append(dict(purchase_reference=compra["purchase_reference"], producto_id=p["producto_id"],
                                    cantidad=q, precio_unitario=p["precio_lista"]))
        compra["monto_total"] += q * p["precio_lista"]


# 1) Abonos de temporada (se venden antes del primer partido de cada temporada)
_ABONADOS = {"RCA": 6, "ATS": 6, "SAN": 4, "ALZ": 4, "LLA": 3, "TIT": 3}
for club, k in _ABONADOS.items():
    for temp in (1, 2):
        evs = [e["event_code"] for e in EVENTO if e["organizacion_code"] == club and e["temporada_id"] == temp]
        if not evs:
            continue
        primero = min(ts(EV[e]["fecha_hora"][:16]) for e in evs)
        for j, uid in enumerate(FANS_CLUB[club][:k]):
            fecha = (primero - timedelta(days=R.randint(8, 25))).replace(hour=R.randint(9, 21), minute=R.randint(0, 59))
            cmp_ = nueva_compra(uid, fecha, R.choice(["web", "app"]))
            rol = 1 if j % 2 == 0 else 0
            q = 2 if j in (0, 3) else 1
            asientos_fijos = None
            for ev in sorted(evs, key=lambda e: EV[e]["fecha_hora"]):
                sid = SECTOR_ROL[(club, rol)]
                disp = libres[(ev, sid)]
                if rol == 1 and asientos_fijos is None:
                    asientos_fijos = disp[:q]
                if rol == 1 and all(a in disp for a in asientos_fijos):
                    for a in asientos_fijos:
                        disp.remove(a)
                    for a in asientos_fijos:
                        nuevo_ticket(cmp_, ev, sid, "SUBSCRIPTION", round(PRECIO[(ev, sid)] * 0.8, 2), a)
                else:
                    emitir(cmp_, ev, rol, "SUBSCRIPTION", q, 0.8)
        # un abono de cortesia por temporada
        uid = R.choice(FANS_CLUB[club][k:])
        fecha = (primero - timedelta(days=10)).replace(hour=11, minute=0)
        cmp_ = nueva_compra(uid, fecha, "cortesia")
        for ev in evs:
            emitir(cmp_, ev, 0, "SUBSCRIPTION_COURTESY", 1)

# 2) Ventas por evento
for e in sorted(EVENTO, key=lambda x: x["fecha_hora"]):
    ev, club = e["event_code"], e["organizacion_code"]
    pais = ORG[club]["country_code"]
    inicio = ts(e["fecha_hora"][:16])
    preventa = e["estado"] == "programado"
    factor = (1.35 if EV_CLASICO[ev] else 1.0) * (0.45 if e["rama"] == "FEMENINO" else 1.0) * (0.55 if preventa else 1.0)
    objetivo = int(_DEMANDA[club] * factor * R.uniform(0.85, 1.15))
    hinchas = FANS_CLUB.get(club) or USUARIOS_PAIS[pais]
    otros = [u for u in USUARIOS_PAIS[pais] if u not in hinchas] or USUARIOS_PAIS["MEX" if pais == "COL" else "COL"]
    emitidos = 0
    # 2a) compradores identificados (web / app)
    while emitidos < objetivo * 0.78:
        uid = zipf(hinchas) if R.random() < 0.85 else R.choice(otros)
        dias = R.randint(10, 60) if preventa else R.randint(1, 25)
        fecha = (inicio - timedelta(days=dias)).replace(hour=R.randint(8, 23), minute=R.randint(0, 59))
        cmp_ = nueva_compra(uid, fecha, R.choice(["web", "app"]))
        rol = R.choices([0, 1, 2], weights=[62, 30, 8])[0]
        q = R.choice([1, 1, 2, 2, 2, 3, 4]) if rol < 2 else R.choice([1, 2])
        emitidos += len(emitir(cmp_, ev, rol, "TICKET", q))
        if R.random() < 0.18:
            agregar_merch(cmp_, club)
    # 2b) boleteria (anonimo), solo el dia del evento
    if not preventa:
        while emitidos < objetivo:
            fecha = inicio - timedelta(minutes=R.randint(30, 240))
            cmp_ = nueva_compra(0, fecha, "boleteria")
            emitidos += len(emitir(cmp_, ev, 0 if R.random() < 0.85 else 1, "TICKET", R.choice([1, 2, 2, 3, 4])))
    # 2c) cortesias y acreditaciones
    for _ in range(R.choice([1, 1, 2])):
        uid = 0 if R.random() < 0.5 else R.choice(hinchas)
        cmp_ = nueva_compra(uid, inicio - timedelta(days=2, hours=R.randint(0, 8)), "cortesia")
        emitir(cmp_, ev, R.choice([1, 2]), "EVENT_COURTESY", R.randint(2, 4))
    if R.random() < 0.3:
        cmp_ = nueva_compra(0, inicio - timedelta(days=1, hours=3), "carga_lote")
        emitir(cmp_, ev, 0, "OTHERS", R.randint(2, 5))

# 2d) Clasico 2025 en preventa: se agota el palco (caso de prueba de stock y disponibilidad)
ev_agotado = "RCA_VS_BAQ_1_2025I"
sid_palco = SECTOR_ROL[("RCA", 2)]
while libres[(ev_agotado, sid_palco)]:
    q = min(2, len(libres[(ev_agotado, sid_palco)]))
    uid = zipf(FANS_CLUB["RCA"])
    fecha = ts("2025-01-20 10:00") + timedelta(hours=R.randint(0, 200))
    emitir(nueva_compra(uid, fecha, "web"), ev_agotado, 2, "TICKET", q)

# 3) Compras sin tickets: tours de estadio y merchandising online
for club in CLIENTES:
    tours = [p for p in PROD_CLUB[club] if p["tipo"] == "TOUR"]
    hinchas = FANS_CLUB.get(club) or USUARIOS_PAIS[ORG[club]["country_code"]]
    for _ in range(R.randint(6, 12)):
        fecha = ts(f"2024-{R.randint(1, 12):02d}-{R.randint(1, 28):02d} {R.randint(9, 20):02d}:{R.randint(0, 59):02d}")
        cmp_ = nueva_compra(zipf(hinchas), fecha, R.choice(["web", "app"]))
        if tours and R.random() < 0.6:
            q = R.randint(1, 4)
            COMPRA_PRODUCTO.append(dict(purchase_reference=cmp_["purchase_reference"], producto_id=tours[0]["producto_id"],
                                        cantidad=q, precio_unitario=tours[0]["precio_lista"]))
            cmp_["monto_total"] += q * tours[0]["precio_lista"]
        else:
            agregar_merch(cmp_, club)

# 4) Pagos
_MEDIOS = ["credito", "credito", "debito", "transferencia"]
TICKETS_COMPRA = defaultdict(list)
for t in TICKET:
    TICKETS_COMPRA[t["purchase_reference"]].append(t)
ref_rechazadas = []
for c in COMPRA:
    if c["monto_total"] <= 0:
        continue
    f = ts(c["fecha_compra"][:16])
    medio = "efectivo" if c["canal"] == "boleteria" else R.choice(_MEDIOS)
    es_preventa = any(EV[t["event_code"]]["estado"] == "programado" for t in TICKETS_COMPRA[c["purchase_reference"]])
    if es_preventa and c["canal"] != "boleteria":
        r = R.random()
        if r < 0.04:        # pago rechazado y no reintentado: los tickets se anulan
            PAGO.append(dict(pago_id=len(PAGO) + 1, purchase_reference=c["purchase_reference"], monto=c["monto_total"],
                             medio=medio, estado="rechazado", fecha_pago=fmt(f + timedelta(minutes=2))))
            ref_rechazadas.append(c["purchase_reference"])
            continue
        if r < 0.18:        # pago pendiente (transferencia sin acreditar)
            PAGO.append(dict(pago_id=len(PAGO) + 1, purchase_reference=c["purchase_reference"], monto=c["monto_total"],
                             medio="transferencia", estado="pendiente", fecha_pago=fmt(f + timedelta(minutes=5))))
            continue
    if c["canal"] in ("web", "app") and R.random() < 0.04:   # rechazo previo y reintento aprobado
        PAGO.append(dict(pago_id=len(PAGO) + 1, purchase_reference=c["purchase_reference"], monto=c["monto_total"],
                         medio="credito", estado="rechazado", fecha_pago=fmt(f + timedelta(minutes=1))))
        medio = "debito"
    PAGO.append(dict(pago_id=len(PAGO) + 1, purchase_reference=c["purchase_reference"], monto=c["monto_total"],
                     medio=medio, estado="aprobado", fecha_pago=fmt(f + timedelta(minutes=3))))
for ref in ref_rechazadas:
    for t in TICKETS_COMPRA[ref]:
        t["estado"] = "anulado"
        if t["asiento_id"] is not None:
            libres[(t["event_code"], t["sector_id"])].append(t["asiento_id"])

# 5) Relocalizaciones (cambio de asiento dentro del mismo sector)
_MOTIVOS = ["Pedido del cliente: ubicarse junto a sus acompanantes", "Butaca en reparacion",
            "Visibilidad reducida por estructura de TV", "Upgrade de cortesia por reclamo"]
candidatos = [t for t in TICKET if t["asiento_id"] is not None and t["estado"] == "activo"]
R.shuffle(candidatos)
hechos = 0
for t in candidatos:
    if hechos >= 10:
        break
    disp = libres[(t["event_code"], t["sector_id"])]
    if not disp:
        continue
    nuevo = disp.pop(R.randrange(len(disp)))
    disp.append(t["asiento_id"])
    f_compra = ts(CMP[t["purchase_reference"]]["fecha_compra"][:16])
    f_evento = ts(EV[t["event_code"]]["fecha_hora"][:16])
    fecha = f_compra + (f_evento - f_compra) * R.uniform(0.3, 0.8)
    RELOCALIZACION.append(dict(reloc_id=len(RELOCALIZACION) + 1, ticket_id=t["ticket_id"], asiento_anterior=t["asiento_id"],
                               asiento_nuevo=nuevo, fecha=fmt(fecha), motivo=R.choice(_MOTIVOS)))
    t["asiento_id"] = nuevo
    t["updated_at"] = fmt(fecha)
    hechos += 1

# 6) Escaneos de acceso (solo eventos finalizados)
_PUERTA = {0: "P1", 1: "P2", 2: "P3"}
ROL_SECTOR = {sid: rol for (club, rol), sid in SECTOR_ROL.items()}
for t in TICKET:
    e = EV[t["event_code"]]
    if e["estado"] != "finalizado" or t["estado"] == "anulado":
        continue
    tipo = TIPO[t["type"]]
    comprador = CMP[t["purchase_reference"]]["dim_user"]
    p = 0.72 if tipo["es_cortesia"] else (0.8 if tipo["es_abono"] else (0.93 if comprador == 0 else 0.88))
    if R.random() > p:
        continue
    inicio = ts(e["fecha_hora"][:16])
    hora = inicio - timedelta(minutes=int(R.triangular(2, 150, 35)))
    asi = ASI.get(t["asiento_id"]) if t["asiento_id"] else None
    puerta = _PUERTA[ROL_SECTOR[t["sector_id"]]]
    TICKET_ESCANEADO.append(dict(escaneo_id=len(TICKET_ESCANEADO) + 1, ticket_id=t["ticket_id"],
                                 fila=asi["fila"] if asi else None, numero_asiento=asi["numero"] if asi else None,
                                 fecha_hora_escaneo=fmt(hora), puerta=puerta, resultado="OK"))
    t["estado"] = "usado"
    t["updated_at"] = fmt(hora)
    if R.random() < 0.03:     # el mismo QR presentado otra vez (captura de pantalla compartida)
        TICKET_ESCANEADO.append(dict(escaneo_id=len(TICKET_ESCANEADO) + 1, ticket_id=t["ticket_id"],
                                     fila=asi["fila"] if asi else None, numero_asiento=asi["numero"] if asi else None,
                                     fecha_hora_escaneo=fmt(hora + timedelta(minutes=R.randint(3, 40))),
                                     puerta=R.choice(["P1", "P2", "P3"]), resultado="duplicado"))
# intentos rechazados: QR de un evento suspendido o anulado presentados en puerta
for t in [t for t in TICKET if t["estado"] == "anulado"][:6]:
    e = EV[t["event_code"]]
    TICKET_ESCANEADO.append(dict(escaneo_id=len(TICKET_ESCANEADO) + 1, ticket_id=t["ticket_id"], fila=None,
                                 numero_asiento=None,
                                 fecha_hora_escaneo=fmt(ts(e["fecha_hora"][:16]) - timedelta(minutes=R.randint(10, 60))),
                                 puerta="P1", resultado="rechazado"))

# 7) Objetivos mensuales por club (2024), cargados por los analistas
real = defaultdict(lambda: [0, 0.0])
for t in TICKET:
    if t["estado"] == "anulado" or not TIPO[t["type"]]["genera_ingreso"]:
        continue
    f = CMP[t["purchase_reference"]]["fecha_compra"]
    if not f.startswith("2024"):
        continue
    k = (EV[t["event_code"]]["organizacion_code"], int(f[5:7]))
    real[k][0] += 1
    real[k][1] += t["mean_price"]
_MESES_OBJ = {"FUTBOL": range(1, 12), "BASQUET": range(2, 11), "TENIS": None}
OBJETIVO_VENTA = []
for club in CLIENTES:
    disc = ORG[club]["disciplina_code"]
    meses_venta = sorted(m for (c, m) in real if c == club)
    meses = list(_MESES_OBJ[disc]) if _MESES_OBJ[disc] else meses_venta
    activos = [real[(club, m)] for m in meses_venta]
    tk_tipico = sum(a[0] for a in activos) / len(activos)
    pr_medio = sum(a[1] for a in activos) / max(1, sum(a[0] for a in activos))
    paso = 1000 if ORG[club]["country_code"] == "COL" else 10
    for m in meses:
        tk_real = real[(club, m)][0] if (club, m) in real else 0
        base = tk_real if tk_real > 0 else tk_tipico * 0.25
        tk_obj = max(5, int(round(base * R.uniform(0.8, 1.3) / 5)) * 5)
        monto_obj = round(tk_obj * pr_medio * R.uniform(0.9, 1.15) / (paso * 10)) * paso * 10
        pct_real = 100.0 * tk_real / tk_obj
        estimado = round(max(0.0, pct_real + R.gauss(0, 12)), 1)
        mes_ant = (m - 2) % 12 + 1
        anio_ant = 2024 if m > 1 else 2023
        OBJETIVO_VENTA.append(dict(organizacion_code=club, anio=2024, mes=m, tickets_objetivo=tk_obj,
                                   monto_objetivo=float(monto_obj), pct_cumplimiento_estimado=estimado,
                                   registrado_por="analista_" + ORG[club]["country_code"].lower(),
                                   fecha_registro=f"{anio_ant}-{mes_ant:02d}-25 09:00:00",
                                   observaciones=None if tk_real else "Mes sin partidos de local previstos al cierre"))

TABLAS = [
    ("pais", PAIS), ("tipo_cambio", TIPO_CAMBIO), ("disciplina", DISCIPLINA), ("organizacion", ORGANIZACION),
    ("recinto", RECINTO), ("tribuna", TRIBUNA), ("sector", SECTOR), ("asiento", ASIENTO), ("temporada", TEMPORADA),
    ("evento", EVENTO), ("evento_sector", EVENTO_SECTOR), ("usuario", USUARIO), ("tipo_ticket", TIPO_TICKET),
    ("compra", COMPRA), ("pago", PAGO), ("ticket", TICKET), ("ticket_escaneado", TICKET_ESCANEADO),
    ("relocalizacion", RELOCALIZACION), ("producto", PRODUCTO), ("compra_producto", COMPRA_PRODUCTO),
    ("objetivo_venta", OBJETIVO_VENTA),
]
SERIALES = {"recinto": "recinto_id", "tribuna": "tribuna_id", "sector": "sector_id", "asiento": "asiento_id",
            "temporada": "temporada_id", "pago": "pago_id", "ticket_escaneado": "escaneo_id",
            "relocalizacion": "reloc_id", "producto": "producto_id"}
COMENTARIO = {
    "pais": "Paises del CSV + moneda", "tipo_cambio": "Cotizacion mensual 2024-01 a 2025-06",
    "disciplina": "Tipos de evento deportivo", "organizacion": "9 clientes (futbol, basquet, tenis) + rivales",
    "recinto": "Un recinto por cliente", "tribuna": "3 tribunas por recinto (nombres del CSV)",
    "sector": "Popular sin numerar, platea y palco numerados", "asiento": "Asientos de los sectores numerados",
    "temporada": "2024-I, 2024-II, 2025-I", "evento": "49 eventos de 2024 (1 suspendido) y 6 de 2025 en preventa",
    "evento_sector": "Precio y cupo por localidad y evento", "usuario": "0 = anonimo; hinchas por club y casuales",
    "tipo_ticket": "Valores de type del CSV", "compra": "Compras web/app, boleteria, cortesias, lotes, abonos y merch",
    "pago": "Aprobados, rechazados y pendientes", "ticket": "1 fila = 1 entrada (QR)",
    "ticket_escaneado": "OK = ingreso valido; duplicado / rechazado no son asistencia",
    "relocalizacion": "Cambios de asiento (el ticket guarda el asiento vigente)",
    "producto": "Merchandising y tours por club", "compra_producto": "Lineas de merchandising / tours",
    "objetivo_venta": "Objetivo mensual de tickets y monto por club (carga manual)",
}


def lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.4f}".rstrip("0").rstrip(".")
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


if __name__ == "__main__":
    out = ["-- =====================================================================",
           "-- TicketUP - TP Final - Script 02: datos de prueba (esquema oltp)",
           "-- Generado por Clase6/python/generar_datos_prueba.py (semilla fija).",
           "-- Ejecutar despues de 01_ddl_oltp.sql",
           "-- =====================================================================",
           "SET search_path = oltp;", "BEGIN;", ""]
    for nombre, filas in TABLAS:
        cols = list(filas[0].keys())
        out.append(f"-- {nombre}: {COMENTARIO[nombre]} ({len(filas)} filas)")
        for i in range(0, len(filas), 500):
            bloque = filas[i:i + 500]
            out.append(f"INSERT INTO {nombre} ({', '.join(cols)}) VALUES")
            out.append(",\n".join("    (" + ", ".join(lit(f[c]) for c in cols) + ")" for f in bloque) + ";")
        out.append("")
    out.append("-- Los seriales se cargaron con valores explicitos: se ajustan las secuencias")
    for t, c in SERIALES.items():
        out.append(f"SELECT setval(pg_get_serial_sequence('oltp.{t}', '{c}'), (SELECT max({c}) FROM oltp.{t}));")
    out += ["", "COMMIT;", ""]
    destino = Path(__file__).resolve().parent.parent / "sql" / "02_datos_prueba_oltp.sql"
    destino.write_text("\n".join(out), encoding="utf-8")
    for nombre, filas in TABLAS:
        print(f"{nombre:18s} {len(filas):6d}")
    print("->", destino)
