# -*- coding: utf-8 -*-
"""
TicketUP - Clase 3 - Definicion del set de datos sinteticos (determinístico).
Este modulo arma las filas de TODAS las tablas del esquema oltp en memoria
(listas de diccionarios). Lo usan:
  - generar_sql.py         -> escribe sql/03_datos_sinteticos.sql
  - resultados_esperados.py -> calcula con pandas lo que devuelven las consultas
No usa azar: los codigos (QR, uuid) salen de un hash de un contador.
"""
import hashlib
import uuid
from datetime import datetime, timedelta, date

# ---------------------------------------------------------------- referencia
PAIS = [
    dict(country_code="COL", country_name="Colombia", descripcion="Ligas de Colombia. Precios en pesos colombianos.", moneda="COP"),
    dict(country_code="MEX", country_name="Mexico", descripcion="Ligas de Mexico. Precios en pesos mexicanos.", moneda="MXN"),
]

# Simplificacion del set de prueba: cotizacion constante en 2024 (en produccion es mensual)
TC = {"COP": 4000, "MXN": 20}
TIPO_CAMBIO = [dict(moneda=m, anio=2024, mes=mm, unidades_por_usd=v) for m, v in TC.items() for mm in range(1, 13)]

ORGANIZACION = [
    # clientes de TicketUP (codigos reales del CSV, nombres ficticios)
    dict(sport_organization_code="RCA", nombre="Racing Caribe", ciudad="Cartagena", country_code="COL", es_cliente=True),
    dict(sport_organization_code="ALZ", nombre="Alianza del Norte FC", ciudad="Valledupar", country_code="COL", es_cliente=True),
    dict(sport_organization_code="LLA", nombre="Llaneros del Meta", ciudad="Villavicencio", country_code="COL", es_cliente=True),
    dict(sport_organization_code="ATS", nombre="Atletico Sierra", ciudad="Guadalajara", country_code="MEX", es_cliente=True),
    dict(sport_organization_code="SAN", nombre="Santos del Desierto", ciudad="Torreon", country_code="MEX", es_cliente=True),
    # rivales (no venden con TicketUP)
    dict(sport_organization_code="LEO", nombre="Leones del Valle", ciudad="Cali", country_code="COL", es_cliente=False),
    dict(sport_organization_code="BAQ", nombre="Barranquilla Unidos", ciudad="Barranquilla", country_code="COL", es_cliente=False),
    dict(sport_organization_code="ATL", nombre="Atletico Litoral", ciudad="Santa Marta", country_code="COL", es_cliente=False),
    dict(sport_organization_code="ENV", nombre="Envigado Sur", ciudad="Envigado", country_code="COL", es_cliente=False),
    dict(sport_organization_code="BCH", nombre="Bochica FC", ciudad="Tunja", country_code="COL", es_cliente=False),
    dict(sport_organization_code="ONC", nombre="Once Andino", ciudad="Manizales", country_code="COL", es_cliente=False),
    dict(sport_organization_code="QUI", nombre="Quindio Deportivo", ciudad="Armenia", country_code="COL", es_cliente=False),
    dict(sport_organization_code="TOL", nombre="Toluca Valle", ciudad="Toluca", country_code="MEX", es_cliente=False),
    dict(sport_organization_code="MTY", nombre="Monterrey Norte", ciudad="Monterrey", country_code="MEX", es_cliente=False),
    dict(sport_organization_code="PUE", nombre="Puebla Real", ciudad="Puebla", country_code="MEX", es_cliente=False),
]
NOMBRE_ORG = {o["sport_organization_code"]: o["nombre"] for o in ORGANIZACION}
PAIS_ORG = {o["sport_organization_code"]: o["country_code"] for o in ORGANIZACION}
MONEDA_PAIS = {p["country_code"]: p["moneda"] for p in PAIS}

RECINTO = [
    dict(recinto_id=1, nombre="Estadio Caribe", ciudad="Cartagena", capacidad_total=16000, organizacion_code="RCA"),
    dict(recinto_id=2, nombre="Estadio del Norte", ciudad="Valledupar", capacidad_total=12000, organizacion_code="ALZ"),
    dict(recinto_id=3, nombre="Estadio Llanero", ciudad="Villavicencio", capacidad_total=9000, organizacion_code="LLA"),
    dict(recinto_id=4, nombre="Estadio Sierra", ciudad="Guadalajara", capacidad_total=30000, organizacion_code="ATS"),
    dict(recinto_id=5, nombre="Estadio del Desierto", ciudad="Torreon", capacidad_total=28000, organizacion_code="SAN"),
]
RECINTO_ORG = {r["organizacion_code"]: r["recinto_id"] for r in RECINTO}

# (tribuna_id, recinto_id, grandstand) y (sector_id, tribuna_id, sector, capacidad por evento)
TRIBUNA = [
    dict(tribuna_id=1, grandstand="OCCIDENTAL_BAJA_GRANDSTAND", recinto_id=1),
    dict(tribuna_id=2, grandstand="SUR_GRANDSTAND", recinto_id=1),
    dict(tribuna_id=3, grandstand="PALCOS", recinto_id=1),
    dict(tribuna_id=4, grandstand="OCCIDENTAL", recinto_id=2),
    dict(tribuna_id=5, grandstand="ORIENTAL", recinto_id=2),
    dict(tribuna_id=6, grandstand="PALCO_ALCALDIA", recinto_id=2),
    dict(tribuna_id=7, grandstand="ORIENTAL_GRANDSTAND", recinto_id=3),
    dict(tribuna_id=8, grandstand="OCCIDENTAL_GRANDSTAND", recinto_id=3),
    dict(tribuna_id=9, grandstand="VIP", recinto_id=4),
    dict(tribuna_id=10, grandstand="ZONA_A_NORTE", recinto_id=4),
    dict(tribuna_id=11, grandstand="PALCOS", recinto_id=4),
    dict(tribuna_id=12, grandstand="PLATEA", recinto_id=5),
    dict(tribuna_id=13, grandstand="CABECERA_NORTE", recinto_id=5),
    dict(tribuna_id=14, grandstand="SUPER_PALCO", recinto_id=5),
]
SECTOR = [
    dict(sector_id=1, sector="OCCIDENTAL_BAJA_GRANDSTAND", es_numerado=False, tribuna_id=1),
    dict(sector_id=2, sector="SUR_GRANDSTAND", es_numerado=False, tribuna_id=2),
    dict(sector_id=3, sector="PALCO_2", es_numerado=False, tribuna_id=3),
    dict(sector_id=4, sector="SECTOR_5", es_numerado=False, tribuna_id=4),
    dict(sector_id=5, sector="SECTOR_14", es_numerado=False, tribuna_id=5),
    dict(sector_id=6, sector="PALCO_ALCALDIA", es_numerado=False, tribuna_id=6),
    dict(sector_id=7, sector="ORIENTAL_GRANDSTAND", es_numerado=False, tribuna_id=7),
    dict(sector_id=8, sector="OCCIDENTAL_GRANDSTAND", es_numerado=False, tribuna_id=8),
    dict(sector_id=9, sector="SECCION_7", es_numerado=False, tribuna_id=9),
    dict(sector_id=10, sector="SECCION_40", es_numerado=False, tribuna_id=10),
    dict(sector_id=11, sector="PALCOS", es_numerado=False, tribuna_id=11),
    dict(sector_id=12, sector="PLATEA", es_numerado=False, tribuna_id=12),
    dict(sector_id=13, sector="SECCION_15", es_numerado=False, tribuna_id=13),
    dict(sector_id=14, sector="CALIENTE", es_numerado=False, tribuna_id=14),
]
CAPACIDAD_SECTOR = {1: 4000, 2: 6000, 3: 40, 4: 3000, 5: 5000, 6: 30, 7: 4000, 8: 3000,
                    9: 2000, 10: 9000, 11: 60, 12: 6000, 13: 8000, 14: 50}

TEMPORADA = [
    dict(temporada_id=1, codigo="2024-I", anio=2024, semestre=1, fecha_desde="2024-01-15", fecha_hasta="2024-06-30"),
    dict(temporada_id=2, codigo="2024-II", anio=2024, semestre=2, fecha_desde="2024-07-01", fecha_hasta="2024-12-15"),
    dict(temporada_id=3, codigo="2025-I", anio=2025, semestre=1, fecha_desde="2025-01-15", fecha_hasta="2025-06-30"),
]

# event_code, nombre, fecha_hora, estado, rama, temporada, organizador, rival, {sector: precio}
_EV = [
    ("ALZ_VS_ENV_032024", "2024-03-16 17:00", "finalizado", "GENERAL", 1, "ALZ", "ENV", {4: 50000, 5: 20000, 6: 310000}),
    ("ALZ_VS_BCH_042024", "2024-04-20 19:00", "finalizado", "GENERAL", 1, "ALZ", "BCH", {4: 50000, 5: 20000, 6: 310000}),
    ("SAN_2024_PARTIDO_1", "2024-07-20 19:00", "finalizado", "GENERAL", 2, "SAN", "MTY", {12: 900, 13: 250, 14: 5000}),
    ("ALZ_VS_ONC_072024", "2024-07-27 20:00", "finalizado", "GENERAL", 2, "ALZ", "ONC", {4: 80000, 5: 30000, 6: 310000}),
    ("ATS_2024_PARTIDO_3", "2024-08-03 21:00", "finalizado", "GENERAL", 2, "ATS", "TOL", {9: 1200, 10: 180, 11: 6000}),
    ("RCA_VS_LEO_6_2024II", "2024-08-10 20:00", "finalizado", "GENERAL", 2, "RCA", "LEO", {1: 60000, 2: 10000, 3: 360000}),
    ("ATS_2024_FEM_PARTIDO_7", "2024-08-24 17:00", "finalizado", "FEMENINO", 2, "ATS", "PUE", {9: 150, 10: 75, 11: 600}),
    ("ATS_2024_PARTIDO_6", "2024-09-14 19:00", "finalizado", "GENERAL", 2, "ATS", "MTY", {9: 1300, 10: 200, 11: 6000}),
    ("SAN_2024_FEM_PARTIDO_5", "2024-09-21 18:00", "suspendido", "FEMENINO", 2, "SAN", "PUE", {12: 120, 13: 50, 14: 400}),
    ("LLA_VS_QUI_6_2024II", "2024-09-28 16:00", "finalizado", "GENERAL", 2, "LLA", "QUI", {7: 90000, 8: 140000}),
    ("RCA_VS_BAQ_7_2024II", "2024-10-05 18:00", "finalizado", "GENERAL", 2, "RCA", "BAQ", {1: 70000, 2: 12000, 3: 360000}),
    ("SAN_2024_PARTIDO_7", "2024-10-19 20:00", "finalizado", "GENERAL", 2, "SAN", "TOL", {12: 950, 13: 270, 14: 5000}),
    ("RCA_VS_ATL_1_2025I", "2025-02-08 20:00", "programado", "GENERAL", 3, "RCA", "ATL", {1: 75000, 2: 15000, 3: 380000}),
]
EVENTO, EVENTO_SECTOR = [], []
for code, fh, est, rama, temp, org, riv, precios in _EV:
    nombre = f"{NOMBRE_ORG[org]} vs {NOMBRE_ORG[riv]}" + (" (femenino)" if rama == "FEMENINO" else "")
    EVENTO.append(dict(event_code=code, event_type="EVENT", nombre=nombre, fecha_hora=fh, estado=est, rama=rama,
                       temporada_id=temp, recinto_id=RECINTO_ORG[org], organizacion_code=org, rival_code=riv))
    for s, p in precios.items():
        EVENTO_SECTOR.append(dict(event_code=code, sector_id=s, precio=p, capacidad=CAPACIDAD_SECTOR[s]))
EV = {e["event_code"]: e for e in EVENTO}
PRECIO = {(r["event_code"], r["sector_id"]): r["precio"] for r in EVENTO_SECTOR}

TIPO_TICKET = [
    dict(type="TICKET", descripcion="Entrada individual paga", es_cortesia=False, es_abono=False, genera_ingreso=True),
    dict(type="SUBSCRIPTION", descripcion="Entrada emitida por un abono de temporada", es_cortesia=False, es_abono=True, genera_ingreso=True),
    dict(type="EVENT_COURTESY", descripcion="Invitacion para un evento puntual", es_cortesia=True, es_abono=False, genera_ingreso=False),
    dict(type="SUBSCRIPTION_COURTESY", descripcion="Abono de temporada sin cargo", es_cortesia=True, es_abono=True, genera_ingreso=False),
    dict(type="OTHERS", descripcion="Acreditaciones sin costo (prensa, staff, carga por lote)", es_cortesia=False, es_abono=False, genera_ingreso=False),
]
TIPO = {t["type"]: t for t in TIPO_TICKET}

# dim_user, nombre, apellido, pais, nacimiento, alta
_US = [
    (240522, "Valentina", "Gomez", "COL", "1990-05-14", "2022-03-01"),
    (242101, "Santiago", "Rodriguez", "COL", "1985-11-02", "2021-08-15"),
    (243377, "Camila", "Martinez", "COL", "1998-01-23", "2023-02-10"),
    (244815, "Andres", "Lopez", "COL", "1979-07-30", "2020-06-05"),
    (245230, "Daniela", "Herrera", "COL", "2001-09-12", "2023-09-01"),
    (246904, "Julian", "Castro", "COL", "1993-04-18", "2022-11-20"),
    (247118, "Mariana", "Rojas", "COL", "1988-12-05", "2021-01-30"),
    (248562, "Felipe", "Ortiz", "COL", "1970-02-27", "2019-10-10"),
    (249003, "Laura", "Pardo", "COL", "1995-06-09", "2022-05-17"),
    (250417, "Sebastian", "Mejia", "COL", "2003-03-03", "2024-01-08"),
    (251880, "Paula", "Restrepo", "COL", "1991-08-21", "2022-07-07"),
    (252046, "Nicolas", "Vargas", "COL", "1975-10-15", "2020-02-14"),
    (253219, "Isabella", "Cardenas", "COL", "1999-12-30", "2023-04-04"),
    (300101, "Diego", "Hernandez", "MEX", "1987-03-11", "2021-03-03"),
    (300245, "Ximena", "Flores", "MEX", "1996-07-07", "2022-08-08"),
    (300388, "Luis", "Ramirez", "MEX", "1982-09-29", "2020-12-01"),
    (300512, "Fernanda", "Torres", "MEX", "1994-02-16", "2022-02-02"),
    (300679, "Jorge", "Navarro", "MEX", "1968-05-25", "2019-05-05"),
    (300734, "Regina", "Salazar", "MEX", "2000-11-11", "2023-06-06"),
    (300850, "Emiliano", "Cruz", "MEX", "1977-01-19", "2020-09-09"),
    (300967, "Sofia", "Mendoza", "MEX", "1997-04-04", "2023-01-15"),
    (301022, "Carlos", "Aguilar", "MEX", "1980-08-08", "2021-07-07"),
]
USUARIO = [dict(dim_user=0, nombre="ANONIMO", apellido="SIN USUARIO", documento=None, email=None,
                fecha_nacimiento=None, country_code=None, fecha_alta="2019-01-01", es_anonimo=True)]
for i, (u, n, a, p, nac, alta) in enumerate(_US):
    USUARIO.append(dict(dim_user=u, nombre=n, apellido=a, documento=f"{'CC' if p == 'COL' else 'CURP'}-{10000000 + i * 7919}",
                        email=f"{n.lower()}.{a.lower()}@mail.com", fecha_nacimiento=nac, country_code=p,
                        fecha_alta=alta, es_anonimo=False))
US = {u["dim_user"]: u for u in USUARIO}

# ---------------------------------------------------------------- compras
# Compra simple: (usuario, evento, sector, tipo, cantidad, asistieron, canal, dias_antes)
#   dias_antes = 0 -> compra el mismo dia, 2 horas antes del partido
_COMPRAS = [
    # ---- ALZ_VS_ENV_032024 (marzo)
    (244815, "ALZ_VS_ENV_032024", 4, "TICKET", 2, 2, "web", 9),
    (245230, "ALZ_VS_ENV_032024", 5, "TICKET", 2, 2, "app", 6),
    (251880, "ALZ_VS_ENV_032024", 5, "TICKET", 1, 1, "web", 4),
    (248562, "ALZ_VS_ENV_032024", 6, "TICKET", 1, 1, "web", 12),
    (0, "ALZ_VS_ENV_032024", 5, "TICKET", 4, 4, "boleteria", 0),
    (0, "ALZ_VS_ENV_032024", 6, "EVENT_COURTESY", 2, 2, "cortesia", 2),
    # ---- ALZ_VS_BCH_042024 (abril)
    (245230, "ALZ_VS_BCH_042024", 5, "TICKET", 1, 1, "app", 5),
    (243377, "ALZ_VS_BCH_042024", 4, "TICKET", 2, 2, "web", 8),
    (0, "ALZ_VS_BCH_042024", 5, "TICKET", 3, 2, "boleteria", 0),
    # ---- SAN_2024_PARTIDO_1 (julio)
    (300512, "SAN_2024_PARTIDO_1", 13, "TICKET", 3, 3, "app", 7),
    (300967, "SAN_2024_PARTIDO_1", 13, "TICKET", 2, 2, "web", 3),
    (300734, "SAN_2024_PARTIDO_1", 12, "TICKET", 1, 1, "web", 10),
    (0, "SAN_2024_PARTIDO_1", 13, "TICKET", 9, 8, "boleteria", 0),
    (0, "SAN_2024_PARTIDO_1", 13, "OTHERS", 4, 4, "carga_lote", 1),
    (301022, "SAN_2024_PARTIDO_1", 14, "EVENT_COURTESY", 2, 2, "cortesia", 2),
    # ---- ALZ_VS_ONC_072024 (julio)
    (244815, "ALZ_VS_ONC_072024", 4, "TICKET", 3, 3, "web", 11),
    (245230, "ALZ_VS_ONC_072024", 5, "TICKET", 2, 2, "app", 6),
    (251880, "ALZ_VS_ONC_072024", 5, "TICKET", 2, 1, "web", 5),
    (248562, "ALZ_VS_ONC_072024", 6, "TICKET", 2, 2, "web", 14),
    (0, "ALZ_VS_ONC_072024", 5, "TICKET", 8, 7, "boleteria", 0),
    (0, "ALZ_VS_ONC_072024", 4, "EVENT_COURTESY", 3, 3, "cortesia", 2),
    # ---- ATS_2024_PARTIDO_3 (agosto)
    (300388, "ATS_2024_PARTIDO_3", 10, "TICKET", 4, 4, "app", 6),
    (300734, "ATS_2024_PARTIDO_3", 9, "TICKET", 1, 1, "web", 9),
    (300850, "ATS_2024_PARTIDO_3", 11, "TICKET", 2, 2, "web", 15),
    (0, "ATS_2024_PARTIDO_3", 10, "TICKET", 10, 9, "boleteria", 0),
    (0, "ATS_2024_PARTIDO_3", 9, "EVENT_COURTESY", 3, 2, "cortesia", 2),
    # ---- RCA_VS_LEO_6_2024II (agosto)
    (240522, "RCA_VS_LEO_6_2024II", 1, "TICKET", 2, 2, "app", 9),
    (242101, "RCA_VS_LEO_6_2024II", 2, "TICKET", 3, 3, "web", 7),
    (243377, "RCA_VS_LEO_6_2024II", 1, "TICKET", 1, 1, "web", 5),
    (249003, "RCA_VS_LEO_6_2024II", 2, "TICKET", 2, 1, "app", 4),
    (250417, "RCA_VS_LEO_6_2024II", 2, "TICKET", 1, 1, "app", 3),
    (252046, "RCA_VS_LEO_6_2024II", 3, "TICKET", 2, 2, "web", 20),
    (253219, "RCA_VS_LEO_6_2024II", 2, "TICKET", 4, 4, "web", 8),
    (244815, "RCA_VS_LEO_6_2024II", 1, "TICKET", 1, 1, "web", 6),
    (0, "RCA_VS_LEO_6_2024II", 2, "TICKET", 6, 5, "boleteria", 0),
    (0, "RCA_VS_LEO_6_2024II", 1, "EVENT_COURTESY", 4, 3, "cortesia", 2),
    (243377, "RCA_VS_LEO_6_2024II", 3, "EVENT_COURTESY", 1, 1, "cortesia", 2),
    # ---- ATS_2024_FEM_PARTIDO_7 (agosto)
    (300245, "ATS_2024_FEM_PARTIDO_7", 10, "TICKET", 3, 3, "app", 5),
    (300101, "ATS_2024_FEM_PARTIDO_7", 10, "TICKET", 2, 2, "app", 4),
    (300734, "ATS_2024_FEM_PARTIDO_7", 9, "TICKET", 2, 2, "web", 6),
    (0, "ATS_2024_FEM_PARTIDO_7", 10, "TICKET", 6, 6, "boleteria", 0),
    (0, "ATS_2024_FEM_PARTIDO_7", 10, "EVENT_COURTESY", 5, 4, "cortesia", 2),
    # ---- ATS_2024_PARTIDO_6 (septiembre)
    (300388, "ATS_2024_PARTIDO_6", 10, "TICKET", 3, 3, "app", 8),
    (300245, "ATS_2024_PARTIDO_6", 9, "TICKET", 1, 1, "web", 6),
    (300512, "ATS_2024_PARTIDO_6", 10, "TICKET", 1, 1, "web", 4),
    (300850, "ATS_2024_PARTIDO_6", 11, "TICKET", 1, 1, "web", 12),
    (0, "ATS_2024_PARTIDO_6", 10, "TICKET", 12, 11, "boleteria", 0),
    # ---- SAN_2024_FEM_PARTIDO_5 (septiembre, SUSPENDIDO -> tickets anulados)
    (300512, "SAN_2024_FEM_PARTIDO_5", 13, "TICKET", 2, 0, "app", 6),
    (300967, "SAN_2024_FEM_PARTIDO_5", 12, "TICKET", 1, 0, "web", 5),
    # ---- LLA_VS_QUI_6_2024II (septiembre)
    (246904, "LLA_VS_QUI_6_2024II", 8, "TICKET", 2, 2, "web", 10),
    (249003, "LLA_VS_QUI_6_2024II", 7, "TICKET", 1, 1, "app", 3),
    (0, "LLA_VS_QUI_6_2024II", 7, "TICKET", 3, 3, "boleteria", 0),
    (0, "LLA_VS_QUI_6_2024II", 7, "OTHERS", 2, 2, "carga_lote", 1),
    # ---- RCA_VS_BAQ_7_2024II (octubre)
    (242101, "RCA_VS_BAQ_7_2024II", 2, "TICKET", 2, 2, "web", 6),
    (248562, "RCA_VS_BAQ_7_2024II", 3, "TICKET", 1, 1, "web", 18),
    (251880, "RCA_VS_BAQ_7_2024II", 2, "TICKET", 1, 1, "app", 4),
    (249003, "RCA_VS_BAQ_7_2024II", 1, "TICKET", 1, 1, "app", 5),
    (253219, "RCA_VS_BAQ_7_2024II", 2, "TICKET", 2, 2, "web", 7),
    (0, "RCA_VS_BAQ_7_2024II", 2, "TICKET", 5, 5, "boleteria", 0),
    # ---- SAN_2024_PARTIDO_7 (octubre)
    (300512, "SAN_2024_PARTIDO_7", 13, "TICKET", 2, 2, "app", 6),
    (300967, "SAN_2024_PARTIDO_7", 14, "TICKET", 1, 1, "web", 9),
    (300388, "SAN_2024_PARTIDO_7", 13, "TICKET", 1, 1, "web", 4),
    (0, "SAN_2024_PARTIDO_7", 13, "TICKET", 7, 7, "boleteria", 0),
    (301022, "SAN_2024_PARTIDO_7", 14, "EVENT_COURTESY", 1, 1, "cortesia", 2),
    # ---- RCA_VS_ATL_1_2025I (preventa de diciembre 2024 para un partido de 2025)
    (240522, "RCA_VS_ATL_1_2025I", 1, "TICKET", 2, 0, "web", 60),
    (242101, "RCA_VS_ATL_1_2025I", 2, "TICKET", 2, 0, "app", 58),
]

# Abonos: (usuario, tipo, sector, cantidad por partido, fecha_compra, eventos, asistencia por evento)
#   el precio de cada ticket de abono es el 90% del precio del sector en ese partido
_ABONOS = [
    (244815, "SUBSCRIPTION", 4, 1, "2024-02-20 11:00", ["ALZ_VS_ENV_032024", "ALZ_VS_BCH_042024"], [1, 1]),
    (240522, "SUBSCRIPTION", 1, 2, "2024-07-05 10:30", ["RCA_VS_LEO_6_2024II", "RCA_VS_BAQ_7_2024II"], [2, 2]),
    (247118, "SUBSCRIPTION", 2, 1, "2024-07-10 18:15", ["RCA_VS_LEO_6_2024II", "RCA_VS_BAQ_7_2024II"], [1, 0]),
    (300101, "SUBSCRIPTION", 10, 2, "2024-07-01 09:00", ["ATS_2024_PARTIDO_3", "ATS_2024_PARTIDO_6"], [2, 2]),
    (300679, "SUBSCRIPTION", 12, 2, "2024-07-02 12:00", ["SAN_2024_PARTIDO_1", "SAN_2024_PARTIDO_7"], [2, 1]),
    (300245, "SUBSCRIPTION_COURTESY", 10, 1, "2024-07-03 16:00", ["ATS_2024_PARTIDO_3", "ATS_2024_PARTIDO_6"], [1, 1]),
]

PUERTA = {1: "P1", 2: "P3", 3: "P2", 4: "P1", 5: "P2", 6: "P1", 7: "P2", 8: "P1",
          9: "P1", 10: "P4", 11: "P2", 12: "P1", 13: "P3", 14: "P2"}


def _hex(prefix, n, largo):
    return hashlib.md5(f"{prefix}-{n}".encode()).hexdigest()[:largo]


def _ts(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def _fmt(d):
    return d.strftime("%Y-%m-%d %H:%M:%S")


COMPRA, PAGO, TICKET, TICKET_ESCANEADO = [], [], [], []
_cnt = {"compra": 0, "ticket": 0, "pago": 0, "scan": 0}
_MEDIOS = ["credito", "debito", "credito", "transferencia"]


def _nueva_compra(usuario, fecha, canal):
    _cnt["compra"] += 1
    ref = str(uuid.UUID(hex=hashlib.md5(f"cp-{_cnt['compra']}".encode()).hexdigest()))
    c = dict(purchase_reference=ref, dim_user=usuario, fecha_compra=_fmt(fecha), monto_total=0, canal=canal)
    COMPRA.append(c)
    return c


def _nuevo_ticket(compra, ev, sector, tipo, precio, asistio, orden):
    _cnt["ticket"] += 1
    tid = _hex("tk", _cnt["ticket"], 24)
    e = EV[ev]
    inicio = _ts(e["fecha_hora"])
    anulado = e["estado"] == "suspendido"
    estado = "anulado" if anulado else ("usado" if asistio else "activo")
    if asistio:
        hora = inicio - timedelta(minutes=95 - (orden * 7) % 90)
        _cnt["scan"] += 1
        TICKET_ESCANEADO.append(dict(escaneo_id=_cnt["scan"], ticket_id=tid, fila=None, numero_asiento=None,
                                     fecha_hora_escaneo=_fmt(hora), puerta=PUERTA[sector], resultado="OK"))
        upd = _fmt(hora)
    else:
        upd = compra["fecha_compra"]
    TICKET.append(dict(ticket_id=tid, purchase_reference=compra["purchase_reference"], type=tipo, event_code=ev,
                       sector_id=sector, asiento_id=None, mean_price=precio, estado=estado, updated_at=upd))
    compra["monto_total"] += precio
    return tid


for i, (u, ev, s, tipo, q, asis, canal, dias) in enumerate(_COMPRAS):
    inicio = _ts(EV[ev]["fecha_hora"])
    fecha = inicio - timedelta(hours=2) if dias == 0 else (inicio - timedelta(days=dias)).replace(hour=10 + i % 10, minute=(i * 13) % 60)
    c = _nueva_compra(u, fecha, canal)
    precio = PRECIO[(ev, s)] if TIPO[tipo]["genera_ingreso"] else 0
    for k in range(q):
        _nuevo_ticket(c, ev, s, tipo, precio, k < asis, i * 10 + k)

for j, (u, tipo, s, q, fecha, evs, asis) in enumerate(_ABONOS):
    c = _nueva_compra(u, _ts(fecha), "cortesia" if TIPO[tipo]["es_cortesia"] else "web")
    for ev, a in zip(evs, asis):
        precio = round(PRECIO[(ev, s)] * 0.9, 2) if TIPO[tipo]["genera_ingreso"] else 0
        for k in range(q):
            _nuevo_ticket(c, ev, s, tipo, precio, k < a, 500 + j * 10 + k)

# Pagos: uno aprobado por compra con monto > 0. La compra de Daniela para ONC tuvo antes un rechazo.
for c in COMPRA:
    if c["monto_total"] <= 0:
        continue
    medio = "efectivo" if c["canal"] == "boleteria" else _MEDIOS[len(PAGO) % 4]
    f = _ts(c["fecha_compra"][:16])
    if c["dim_user"] == 245230 and any(t["event_code"] == "ALZ_VS_ONC_072024" and t["purchase_reference"] == c["purchase_reference"] for t in TICKET):
        PAGO.append(dict(pago_id=len(PAGO) + 1, purchase_reference=c["purchase_reference"], monto=c["monto_total"],
                         medio="credito", estado="rechazado", fecha_pago=_fmt(f + timedelta(minutes=1))))
        medio = "debito"
    PAGO.append(dict(pago_id=len(PAGO) + 1, purchase_reference=c["purchase_reference"], monto=c["monto_total"],
                     medio=medio, estado="aprobado", fecha_pago=_fmt(f + timedelta(minutes=3))))


# Escaneos que NO son ingresos validos (no cuentan como asistencia)
def _ticket_de(usuario, ev, usado):
    for t in TICKET:
        c = next(c for c in COMPRA if c["purchase_reference"] == t["purchase_reference"])
        if c["dim_user"] == usuario and t["event_code"] == ev and (t["estado"] == "usado") == usado:
            return t


for usuario, ev, usado, resultado, minutos in [
    (300388, "ATS_2024_PARTIDO_6", True, "duplicado", 20),     # el mismo QR leido dos veces
    (0, "ALZ_VS_ONC_072024", True, "duplicado", 15),
    (247118, "RCA_VS_BAQ_7_2024II", False, "rechazado", -30),  # intento en puerta equivocada, no entro
]:
    t = _ticket_de(usuario, ev, usado)
    _cnt["scan"] += 1
    TICKET_ESCANEADO.append(dict(escaneo_id=_cnt["scan"], ticket_id=t["ticket_id"], fila=None, numero_asiento=None,
                                 fecha_hora_escaneo=_fmt(_ts(EV[ev]["fecha_hora"]) - timedelta(minutes=minutos)),
                                 puerta="P9" if resultado == "rechazado" else PUERTA[t["sector_id"]], resultado=resultado))

TABLAS = [
    ("pais", PAIS), ("tipo_cambio", TIPO_CAMBIO), ("organizacion", ORGANIZACION), ("recinto", RECINTO),
    ("tribuna", TRIBUNA), ("sector", SECTOR), ("temporada", TEMPORADA), ("evento", EVENTO),
    ("evento_sector", EVENTO_SECTOR), ("usuario", USUARIO), ("compra", COMPRA), ("pago", PAGO),
    ("tipo_ticket", TIPO_TICKET), ("ticket", TICKET), ("ticket_escaneado", TICKET_ESCANEADO),
]

if __name__ == "__main__":
    for n, filas in TABLAS:
        print(f"{n:18s} {len(filas):5d}")
