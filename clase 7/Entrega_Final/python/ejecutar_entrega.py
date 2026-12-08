# -*- coding: utf-8 -*-
"""Recrea la base TicketUP completa desde cero y guarda la salida de cada script.

Uso:
    python ejecutar_entrega.py [uri_servidor] [--base ticketup_tp]

uri_servidor apunta a la base de administración (por defecto el PostgreSQL local
embebido: postgresql://postgres@127.0.0.1:55432/postgres; en Docker:
postgresql://postgres:postgres@127.0.0.1:5432/postgres).
La base destino se BORRA y se vuelve a crear.
Requisitos: pip install "psycopg[binary]"
"""
import argparse
import sys
import time
from pathlib import Path

import psycopg

BASE = Path(__file__).resolve().parent.parent
SQL = BASE / "sql"
RES = BASE / "resultados"
MARCA_CARGA = "TicketUP carga completa OK"
CSV_CANDIDATOS = [BASE / "datos" / "scanned_tickets.csv", BASE.parent.parent / "scanned_tickets.csv"]

# Orden de ejecución. "COPY_CSV" es el paso de importación del CSV a staging.
ORDEN = [
    "01_crear_modelo_postgresql.sql", "COPY_CSV",
    "02_poblar_modelo_desde_staging.sql", "03_verificar_carga_inicial.sql", "04_conciliacion_datos.sql",
    "05_ampliar_modelo_ticketup_v2.sql", "06_verificar_estructura_v2.sql",
    "07_cargar_escenario_stock_2026.sql", "08_consultar_stock_evento.sql",
    "09_cargar_pagos_y_qr_demo.sql", "10_registrar_intento_acceso_demo.sql", "11_consultar_qr_ingreso.sql",
    "12_probar_reglas_integridad.sql", "14_relocalizar_ticket_demo.sql", "15_verificar_relocalizacion.sql",
    "16_eventos_con_mas_tickets.sql", "17_tickets_por_tipo_y_pais.sql", "18_tickets_por_organizacion.sql",
    "19_precio_medio_por_evento.sql",
    "20_crear_tablas_compras_v3.sql", "21_cargar_ventas_simuladas_2024.sql", "22_ranking_eventos_ventas_2024.sql",
    "23_validar_ventas_2024.sql",
    "24_cargar_asistencia_simulada_2024_CORREGIDO.sql", "25_convocatoria_por_entidad_2024.sql",
    "26_validar_convocatoria_2024.sql", "27_eventos_y_asistencia_mensual_2024.sql",
    "28_resumen_anual_y_validacion_2024.sql",
    "29_crear_modelo_fidelidad_v3.sql", "30_cargar_fidelidad_simulada_2024.sql",
    "31_top10_clientes_por_equipo_2024.sql", "32_top10_clientes_ticketera_2024.sql", "33_validar_fidelidad_2024.sql",
    "34_ajustar_escenarios_simulados_a_ARS.sql", "35_control_integral_lectura.sql",
    "36_crear_modelo_dimensional_objetivos.sql", "37_cargar_objetivos_mensuales_2025.sql",
    "38_validar_objetivos_mensuales.sql", "39_crear_hecho_ventas_mensuales.sql", "40_cargar_ventas_mensuales_2025.sql",
    "41_crear_vista_cumplimiento_objetivos.sql", "42_control_integral_clase4.sql",
    "43_validar_fuente_dashboard_2025.sql", "44_crear_rol_dashboard_solo_lectura.sql",
    "45_auditar_fuentes_dashboard_2024.sql", "46_B2_validar_ventas_por_evento_2024.sql",
    "47_crear_vista_ventas_eventos_2024.sql", "48_crear_vista_detalle_ventas_2024.sql",
    "49_B2_crear_vista_asistencia_2024.sql", "49_B3_validar_vista_asistencia_2024.sql",
    "49_B4_permisos_vista_asistencia_2024.sql",
    "50_B1_validar_eventos_por_mes_2024.sql", "50_B3_crear_vista_actividad_mensual_2024.sql",
    "50_B4_validar_vista_y_promedios_2024.sql",
    "51_B2_rankings_fidelizacion_2024.sql", "51_B3_crear_vistas_fidelizacion_2024.sql",
    "51_B5_permisos_dashboard_vistas_2024.sql", "52_control_integral_final.sql",
]
# Scripts opcionales: se ejecutan si existen (modelo dimensional de detalle).
OPCIONALES = ["53_crear_hechos_detalle_dw.sql", "54_validar_hechos_detalle_dw.sql"]


def formatear(cur, salida):
    while True:
        if cur.description:
            filas = cur.fetchall()
            salida.append(" | ".join(d.name for d in cur.description))
            salida += [" | ".join("" if v is None else str(v) for v in f) for f in filas[:200]]
            salida.append(f"({len(filas)} filas)\n")
        if not cur.nextset():
            break


def ejecutar_sql(cx, archivo):
    salida = [f"===== {archivo.name}"]
    avisos = []

    def capturar(diag):
        avisos.append(f"NOTICE: {diag.message_primary}")

    cx.add_notice_handler(capturar)
    try:
        with cx.cursor() as cur:
            cur.execute(archivo.read_text(encoding="utf-8-sig"))
            formatear(cur, salida)
    finally:
        cx.remove_notice_handler(capturar)
    return "\n".join(salida + avisos)


def copiar_csv(cx):
    csv = next((p for p in CSV_CANDIDATOS if p.exists()), None)
    if csv is None:
        raise FileNotFoundError("No se encontró scanned_tickets.csv en: " + ", ".join(map(str, CSV_CANDIDATOS)))
    with cx.cursor() as cur:
        with cur.copy("COPY ticketup.stg_scanned_tickets FROM STDIN WITH (FORMAT csv, HEADER true)") as cp:
            with open(csv, "rb") as f:
                while bloque := f.read(1 << 20):
                    cp.write(bloque)
        cur.execute("SELECT COUNT(*) FROM ticketup.stg_scanned_tickets")
        n = cur.fetchone()[0]
    return f"===== COPY_CSV\nArchivo: {csv.name}\nFilas importadas en staging: {n}\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("uri", nargs="?", default="postgresql://postgres@127.0.0.1:55432/postgres")
    ap.add_argument("--base", default="ticketup_tp")
    ap.add_argument("--si-no-existe", action="store_true",
                    help="no recrear si la base ya terminó una carga completa (uso en docker compose)")
    args = ap.parse_args()

    with psycopg.connect(args.uri, autocommit=True) as adm:
        if args.si_no_existe:
            marca = adm.execute("SELECT shobj_description(oid, 'pg_database') FROM pg_database WHERE datname = %s",
                                (args.base,)).fetchone()
            if marca and (marca[0] or "").startswith(MARCA_CARGA):
                print(f"La base {args.base} ya está cargada ({marca[0]}). No se recrea.")
                print("Para recrearla: docker compose run --rm cargador python python/ejecutar_entrega.py "
                      "postgresql://postgres:postgres@postgres:5432/postgres")
                sys.exit(0)
        adm.execute(f'DROP DATABASE IF EXISTS "{args.base}" WITH (FORCE)')
        adm.execute(f'CREATE DATABASE "{args.base}" ENCODING \'UTF8\'')
    destino = psycopg.conninfo.make_conninfo(args.uri, dbname=args.base)

    RES.mkdir(exist_ok=True)
    pasos = ORDEN + [o for o in OPCIONALES if (SQL / o).exists()]
    # Solo se borran las salidas propias: resultados/ también guarda evidencias de Cube y Docker.
    for viejo in RES.glob("[0-9][0-9]*.txt"):
        viejo.unlink()
    with psycopg.connect(destino, autocommit=True) as cx:
        for i, paso in enumerate(pasos, 1):
            t0 = time.perf_counter()
            try:
                texto = copiar_csv(cx) if paso == "COPY_CSV" else ejecutar_sql(cx, SQL / paso)
            except Exception as e:  # noqa: BLE001
                print(f"ERROR en {paso}: {e}")
                sys.exit(1)
            nombre = "01b_copy_csv.txt" if paso == "COPY_CSV" else paso.replace(".sql", ".txt")
            (RES / nombre).write_text(texto, encoding="utf-8")
            print(f"OK {i:02d}/{len(pasos)}  {paso}  ({time.perf_counter() - t0:.1f} s)")

        filas = []
        controles = ["52_control_integral_final.sql"] + [o for o in OPCIONALES[1:] if (SQL / o).exists()]
        with cx.cursor() as cur:
            for control in controles:
                cur.execute((SQL / control).read_text(encoding="utf-8-sig"))
                filas += cur.fetchall()
    revisar = [f for f in filas if f[3] != "OK"]
    print(f"\nControl integral: {len(filas) - len(revisar)}/{len(filas)} OK")
    for f in revisar:
        print("  REVISAR:", f[0], "esperado", f[1], "obtenido", f[2])
    print("Resultados en", RES)
    if not revisar:
        with psycopg.connect(args.uri, autocommit=True) as adm:
            adm.execute(f"COMMENT ON DATABASE \"{args.base}\" IS '{MARCA_CARGA} {time.strftime('%Y-%m-%d %H:%M')}"
                        f" - {len(filas)}/{len(filas)} controles'")
    sys.exit(1 if revisar else 0)


if __name__ == "__main__":
    main()
