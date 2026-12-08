"""Genera Clase3_Scripts/sql/02_datos_sinteticos.sql (INSERTs) con semilla fija.
Uso: python generar_datos.py"""
import random, uuid, datetime as dt
from pathlib import Path

rng = random.Random(2024)
out = []
def ins(tabla, cols, filas):
    def lit(v):
        if v is None: return "NULL"
        if isinstance(v, bool): return "true" if v else "false"
        if isinstance(v, (int, float)): return str(v)
        return "'" + str(v).replace("'", "''") + "'"
    out.append(f"INSERT INTO {tabla} ({', '.join(cols)}) VALUES")
    out.append(",\n".join("  (" + ", ".join(lit(x) for x in f) + ")" for f in filas) + ";\n")

# ---------------- Referencias ----------------
ins("pais", ["country_code", "country_name", "descripcion", "moneda"], [
    ("COL", "Colombia", "Liga colombiana", "COP"),
    ("MEX", "Mexico", "Liga mexicana", "MXN")])

cop = [3900, 3930, 3910, 3870, 3880, 4050, 4040, 4050, 4150, 4250, 4400, 4380]
mxn = [17.1, 17.1, 16.8, 16.9, 17.0, 18.2, 18.0, 19.6, 19.6, 19.6, 20.3, 20.3]
tc = [("COP", 2024, m + 1, cop[m]) for m in range(12)] + [("MXN", 2024, m + 1, mxn[m]) for m in range(12)]
tc += [("COP", 2025, 1, 4300), ("COP", 2025, 2, 4150), ("MXN", 2025, 1, 20.5), ("MXN", 2025, 2, 20.4)]
ins("tipo_cambio", ["moneda", "anio", "mes", "unidades_por_usd"], tc)

orgs = [("ALZ", "Alianza FC", "COL"), ("RCA", "Real Cartagena", "COL"),
        ("ATS", "Atlas FC", "MEX"), ("SAN", "Santos Laguna", "MEX")]
ins("organizacion", ["sport_organization_code", "nombre", "country_code"], orgs)

# recinto, tribunas y sectores (nombres tomados del CSV). precio en moneda local
estadios = {
    "ALZ": ("Estadio Armando Maestre", "Valledupar", [
        ("OCCIDENTAL", "SECTOR_2", True, 20, 35000), ("ORIENTAL", "SECTOR_17", False, 30, 20000),
        ("PALCO_GOBERNACION", "PALCO_GOBERNACION", True, 6, 250000)]),
    "RCA": ("Estadio Jaime Moron", "Cartagena", [
        ("OCCIDENTAL_BAJA_GRANDSTAND", "OCCIDENTAL_BAJA_GRANDSTAND", True, 20, 40000),
        ("NORTE_GRANDSTAND", "NORTE_GRANDSTAND", False, 30, 18000), ("BOX_RCA", "BOX_RCA", True, 6, 300000)]),
    "ATS": ("Estadio Jalisco", "Guadalajara", [
        ("ZONA_PREF_PONIENTE", "SECCION_21", True, 20, 450), ("ZONA_A_NORTE", "SECCION_37", False, 30, 180),
        ("PALCOS", "PALCOS", True, 6, 2280)]),
    "SAN": ("Estadio Corona", "Torreon", [
        ("PLATEA", "PLATEA", True, 20, 520), ("CABECERA_NORTE", "SECCION_15", False, 30, 195),
        ("SUPER_PALCO", "CALIENTE", True, 6, 2500)]),
}
recintos, tribunas, sectores, asientos = [], [], [], []
sector_info = {}   # sector_id -> dict
asientos_de = {}   # sector_id -> [(asiento_id, fila, numero)]
rid = tid = sid = aid = 0
for org, (nom, ciudad, secs) in estadios.items():
    rid += 1
    recintos.append((rid, nom, ciudad, sum(s[3] for s in secs), org))
    for trib, sec, num, cap, precio in secs:
        tid += 1; sid += 1
        tribunas.append((tid, trib, rid))
        sectores.append((sid, sec, num, tid))
        sector_info[sid] = dict(org=org, num=num, cap=cap, precio=precio, palco=cap == 6)
        asientos_de[sid] = []
        if num:
            for i in range(cap):
                aid += 1
                fila, numero = "AB"[i // 10], i % 10 + 1
                asientos.append((aid, fila, numero, sid))
                asientos_de[sid].append((aid, fila, numero))
ins("recinto", ["recinto_id", "nombre", "ciudad", "capacidad_total", "organizacion_code"], recintos)
ins("tribuna", ["tribuna_id", "grandstand", "recinto_id"], tribunas)
ins("sector", ["sector_id", "sector", "es_numerado", "tribuna_id"], sectores)
ins("asiento", ["asiento_id", "fila", "numero", "sector_id"], asientos)

# eventos (codigos del CSV). Agosto 2024 queda como el mes con mas eventos
eventos = [
    ("ALZ_VS_ENV_032024", "Alianza vs Envigado", "2024-03-16 18:00", "ALZ", 0.55),
    ("ALZ_VS_BCH_042024", "Alianza vs Boyaca Chico", "2024-04-20 18:00", "ALZ", 0.50),
    ("ALZ_VS_FOR_052024", "Alianza vs Fortaleza", "2024-05-18 20:00", "ALZ", 0.60),
    ("SAN_2024_PARTIDO_1", "Santos vs Pumas", "2024-06-29 19:00", "SAN", 0.75),
    ("ALZ_VS_ONC_072024", "Alianza vs Once Caldas", "2024-07-27 20:00", "ALZ", 0.70),
    ("RCA_VS_HUI_1_2024II", "Real Cartagena vs Huila", "2024-07-20 15:30", "RCA", 0.55),
    ("RCA_VS_LLA_2_2024II", "Real Cartagena vs Llaneros", "2024-08-03 15:30", "RCA", 0.50),
    ("ATS_2024_PARTIDO_3", "Atlas vs Chivas", "2024-08-10 21:00", "ATS", 0.95),
    ("RCA_VS_QUI_4_2024II", "Real Cartagena vs Quindio", "2024-08-24 15:30", "RCA", 0.60),
    ("ATS_2024_PARTIDO_6", "Atlas vs America", "2024-08-31 21:00", "ATS", 0.90),
    ("RCA_VS_LEO_6_2024II", "Real Cartagena vs Leones", "2024-09-14 15:30", "RCA", 0.65),
    ("ATS_2024_PARTIDO_7", "Atlas vs Monterrey", "2024-09-28 19:00", "ATS", 0.85),
    ("SAN_2024_PARTIDO_7", "Santos vs Tigres", "2024-10-19 19:00", "SAN", 0.80),
    ("RCA_VS_ATL_1_2025I", "Real Cartagena vs Atletico", "2025-02-08 15:30", "RCA", 0.60),
]
rec_de = {r[4]: r[0] for r in recintos}
ins("evento", ["event_code", "event_type", "nombre", "fecha_hora", "estado", "recinto_id", "organizacion_code"],
    [(c, "EVENT", n, f, "programado" if f.startswith("2025") else "finalizado", rec_de[o], o)
     for c, n, f, o, _ in eventos])
ev_sec = [(c, s, sector_info[s]["precio"], sector_info[s]["cap"])
          for c, _, _, o, _ in eventos for s in sector_info if sector_info[s]["org"] == o]
ins("evento_sector", ["event_code", "sector_id", "precio", "capacidad"], ev_sec)

ins("tipo_ticket", ["type", "descripcion", "es_cortesia"], [
    ("TICKET", "Entrada individual", False), ("SUBSCRIPTION", "Entrada de abono de temporada", False),
    ("EVENT_COURTESY", "Cortesia para un evento", True), ("SUBSCRIPTION_COURTESY", "Abono de cortesia", True),
    ("OTHERS", "Otros (prensa, staff)", True)])

# ---------------- Usuarios (fans) ----------------
nom_co = ["Andres", "Camila", "Juan", "Valentina", "Santiago", "Daniela", "Carlos", "Laura", "Felipe", "Mariana",
          "Sebastian", "Paula", "Diego", "Natalia", "Mateo"]
ape_co = ["Gomez", "Rodriguez", "Martinez", "Lopez", "Garcia", "Perez", "Diaz", "Torres", "Ramirez", "Vargas",
          "Castro", "Rojas", "Moreno", "Herrera", "Suarez"]
nom_mx = ["Luis", "Fernanda", "Jose", "Ximena", "Miguel", "Regina", "Alejandro", "Sofia", "Emiliano", "Renata",
          "Ricardo", "Ana", "Jorge", "Lucia", "Diego"]
ape_mx = ["Hernandez", "Gonzalez", "Sanchez", "Ramirez", "Flores", "Cruz", "Morales", "Reyes", "Jimenez", "Ruiz",
          "Mendoza", "Aguilar", "Ortiz", "Castillo", "Navarro"]
usuarios = [(0, "ANONIMO", "BOLETERIA", None, None, None, None)]
fans = {}  # org -> [(dim_user, fidelidad, prefiere_palco)]
uid = 0
for k, (org, _, pais) in enumerate(orgs):
    noms, apes = (nom_co, ape_co) if pais == "COL" else (nom_mx, ape_mx)
    fans[org] = []
    for i in range(15):
        uid += 1
        dim_user = 40000 + uid * 137
        usuarios.append((dim_user, noms[i], apes[(i + 3 * k) % 15], str(10000000 + dim_user * 7),
                         f"{noms[i].lower()}.{apes[(i + 3 * k) % 15].lower()}{uid}@mail.com",
                         f"{1970 + (uid * 7) % 35}-{1 + uid % 12:02d}-{1 + uid % 27:02d}", pais))
        fidelidad = 1.0 if i < 2 else round(rng.uniform(0.3, 0.9), 2)
        fans[org].append((dim_user, fidelidad, i in (1, 5)))   # 2 fans por club compran palco
ins("usuario", ["dim_user", "nombre", "apellido", "documento", "email", "fecha_nacimiento", "country_code"], usuarios)

# ---------------- Compras, pagos, tickets, escaneos ----------------
compras, pagos, tickets, escaneos = [], [], [], []
ocupado = {}   # (evento, sector) -> cantidad ; asientos libres por (evento, sector)
libres = {}
def hexid(): return "6" + "".join(rng.choice("0123456789abcdef") for _ in range(23))
def nuevo_uuid(): return str(uuid.UUID(int=rng.getrandbits(128), version=4))

def emitir(ev, fecha_ev, org, dim_user, tipo, sector, cant, canal, pagada=True):
    precio = sector_info[sector]["precio"]
    if tipo in ("EVENT_COURTESY", "OTHERS"): precio = 0
    if tipo == "SUBSCRIPTION": precio = round(precio * 0.8)
    cant = min(cant, sector_info[sector]["cap"] - ocupado.get((ev, sector), 0))
    if cant <= 0: return
    f_compra = fecha_ev - dt.timedelta(days=rng.randint(1, 30), hours=rng.randint(0, 12))
    ref = nuevo_uuid()
    compras.append((ref, dim_user, f_compra.isoformat(" "), precio * cant, canal))
    if precio > 0:
        pagos.append((ref, precio * cant, rng.choice(["tarjeta credito", "tarjeta debito", "PSE", "efectivo"]),
                      "aprobado" if pagada else "rechazado", (f_compra + dt.timedelta(minutes=3)).isoformat(" ")))
    for _ in range(cant):
        asiento = libres[(ev, sector)].pop(0) if sector_info[sector]["num"] else None
        if pagada: ocupado[(ev, sector)] = ocupado.get((ev, sector), 0) + 1
        tid_ = hexid()
        estado = "activo" if pagada else "anulado"
        tickets.append([tid_, ref, tipo, ev, sector, asiento[0] if asiento else None, precio, estado,
                        f_compra.isoformat(" ")])
        if not pagada and asiento: libres[(ev, sector)].insert(0, asiento)
        if pagada and fecha_ev.year == 2024 and rng.random() < 0.85:
            f_esc = fecha_ev - dt.timedelta(minutes=rng.randint(5, 90))
            puerta = f"P{rng.randint(1, 4)}"
            fila, numero = (asiento[1], asiento[2]) if asiento else (None, None)
            escaneos.append((tid_, fila, numero, f_esc.isoformat(" "), puerta, "OK"))
            if rng.random() < 0.05:
                escaneos.append((tid_, fila, numero, (f_esc + dt.timedelta(minutes=2)).isoformat(" "), puerta, "duplicado"))
            tickets[-1][7] = "usado"
            tickets[-1][8] = f_esc.isoformat(" ")

for ev, _, f, org, demanda in eventos:
    fecha_ev = dt.datetime.fromisoformat(f)
    secs = [s for s in sector_info if sector_info[s]["org"] == org]
    popular = next(s for s in secs if not sector_info[s]["num"])
    platea = next(s for s in secs if sector_info[s]["num"] and not sector_info[s]["palco"])
    palco = next(s for s in secs if sector_info[s]["palco"])
    for s in secs:
        libres[(ev, s)] = list(asientos_de[s])
    for dim_user, fidelidad, prefiere_palco in fans[org]:          # hinchas del club
        if rng.random() < fidelidad * (0.6 + demanda / 2):
            tipo = "SUBSCRIPTION" if fidelidad == 1.0 else "TICKET"
            sector = palco if prefiere_palco else rng.choice([popular, popular, platea])
            cant = 1 if prefiere_palco else rng.choice([1, 1, 2, 2, 3])
            emitir(ev, fecha_ev, org, dim_user, tipo, sector, cant, rng.choice(["web", "app"]),
                   pagada=rng.random() > 0.04)
    otro = rng.choice([o for o in fans if o != org])                # algun visitante
    emitir(ev, fecha_ev, org, fans[otro][rng.randint(2, 14)][0], "TICKET", popular, 2, "web")
    for _ in range(int(14 * demanda)):                              # boleteria anonima
        emitir(ev, fecha_ev, org, 0, "TICKET", rng.choice([popular, platea]), rng.choice([1, 2]), "boleteria")
    for _ in range(rng.randint(2, 4)):                              # cortesias
        emitir(ev, fecha_ev, org, 0, "EVENT_COURTESY", rng.choice([palco, platea]), 1, "boleteria")

ins("compra", ["purchase_reference", "dim_user", "fecha_compra", "monto_total", "canal"], compras)
ins("pago", ["purchase_reference", "monto", "medio", "estado", "fecha_pago"], pagos)
ins("ticket", ["ticket_id", "purchase_reference", "type", "event_code", "sector_id", "asiento_id", "mean_price",
               "estado", "updated_at"], tickets)
ins("ticket_escaneado", ["ticket_id", "fila", "numero_asiento", "fecha_hora_escaneo", "puerta", "resultado"], escaneos)

# una relocalizacion de ejemplo: primer ticket numerado activo del evento 2025 pasa al ultimo asiento libre
t = next(t for t in tickets if t[3] == "RCA_VS_ATL_1_2025I" and t[5] and t[7] == "activo")
nuevo = libres[(t[3], t[4])][-1][0]
ins("relocalizacion", ["ticket_id", "asiento_anterior", "asiento_nuevo", "fecha", "motivo"],
    [(t[0], t[5], nuevo, "2025-02-01 10:00:00", "Cambio solicitado por el cliente")])
out.append(f"UPDATE ticket SET asiento_id = {nuevo} WHERE ticket_id = '{t[0]}';\n")

head = ("-- =====================================================================\n"
        "-- TicketUP - Clase 3 - Script 02: datos sinteticos (generado por generar_datos.py)\n"
        f"-- {len(eventos)} eventos, {len(usuarios)} usuarios, {len(compras)} compras, {len(tickets)} tickets, "
        f"{len(escaneos)} escaneos\n"
        "-- =====================================================================\nSET search_path = oltp;\n\n")
Path(__file__).with_name("sql").joinpath("02_datos_sinteticos.sql").write_text(head + "\n".join(out), encoding="utf-8")
print(head)
