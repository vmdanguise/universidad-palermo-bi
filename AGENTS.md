# AGENTS.md – Guía para asistentes de IA

Contexto para que cualquier asistente de IA (Claude Code, Codex, Cursor, Copilot, OpenCode…) entienda, ejecute y modifique este repo sin romper nada. **Todo el contenido y las respuestas van en español (Argentina).**

## 1. Qué es

Es el TP Final de *Business Intelligence & Analytics* (Maestría en IA, UP, 2026). El caso es **TicketUP SA**, una ticketera de eventos deportivos con control de acceso por QR.

- **Grupo:** Carlos Alfredo Absueta Escalona, Vicente Matías Danguise, Carlos Emanuel Delgado Garay y Juan Andrés Mercado.
- **Entrega definitiva:** `clase 7/Entrega_Final/`. El resto del repo es historia de las clases y **no se modifica**, salvo que se pida explícitamente.
- **Enunciado:** `Enunciado_TP_Final_BI_TicketUP.pdf`. Pide: ER, dimensional, diccionario, DDL e inserts, consultas, BI con filtros (período, club, evento y tipo) y al menos una técnica OLAP, una investigación tecnológica, una presentación de 10 a 30 minutos y un informe.

## 2. Arquitectura (entrega final)

```
scanned_tickets.csv (100.000 tickets, ÚNICO dato real)
  -> PostgreSQL 16, base ticketup_tp
       ticketup     operacional, 20 tablas (incluye stg_scanned_tickets)
       ticketup_bi  constelación mensual: dim_periodo, dim_entidad_deportiva,
                    fact_objetivo_mensual, fact_venta_mensual + 8 vistas (88 columnas)
       ticketup_dw  estrella de detalle: fact_venta_ticket, fact_acceso
                    + 5 dimensiones conformadas + 2 vistas
  -> Metabase v0.65 (rol ticketup_dashboard_ro, solo lectura): tablero de 4 pestañas
  -> Cube v1.8 (cube/model/cubes/*.yml): cubos ventas, accesos y objetivos; REST + API SQL
```

## 3. Cómo ejecutar

| Modo | Comando (desde la raíz del repo) | Puertos |
|---|---|---|
| **Docker (recomendado)** | `powershell -ExecutionPolicy Bypass -File levantar.ps1` o `./levantar.sh` | PG 5432 · Metabase 3001 · Cube 4010 · Cube SQL 15433 |
| Sin Docker (defensa) | ver `clase 7/Entrega_Final/README.md`, sección 4 | PG 55432 · Metabase 3000 · Cube 4000 · Cube SQL 15432 |

Servicios de `clase 7/Entrega_Final/docker/docker-compose.yml`:

- `postgres`: imagen propia.
- `cargador`: one-shot. Corre `python/ejecutar_entrega.py --si-no-existe`, con 59 scripts y 60 pasos.
- `metabase`.
- `cube`: imagen propia con el modelo copiado.
- `configurador`: one-shot. Arma el tablero y corre `probar_cube.py`.

Detalles útiles:

- El **contexto de build** es `Entrega_Final/`, y `.dockerignore` funciona como lista blanca. Si un Dockerfile necesita otro archivo, hay que agregarlo ahí.
- **Recrear la base:** `docker compose run --rm cargador python python/ejecutar_entrega.py postgresql://postgres:postgres@postgres:5432/postgres`.
- **Cambios en `sql/` o `cube/model/`:** reconstruir con `docker compose up -d --build`. Si se tocó el SQL, recrear también la base, con el comando anterior o con `levantar.ps1 -Reset`.

## 4. Cifras de control (NO deben cambiar)

Cualquier cambio en SQL, vistas o el cubo tiene que seguir dando estos valores:

| Indicador | Valor |
|---|---|
| Controles SQL | `Control integral: 38/38 OK` (script 52: 28 · script 54: 10) |
| Ventas 2024 | 39 compras · 244 tickets · 9 eventos · ARS 9.900.000 · líder `DEMO_BI_C3_FID_EVT_ATS_2`: 57 tickets, ARS 2.675.000 |
| Asistencia 2024 | 20 intentos · 19 permitidos · 1 denegado · 11 únicos · 6 eventos con accesos · 3,17 ingresos por evento |
| Por club (ingresos / únicos) | ATS 7/5 · RCA 6/4 · SAN 6/3 · tickets por club ATS 78 · RCA 88 · SAN 78 |
| Fidelidad | #1 `DEMO_BI_C3_FID_ATS_U12`: 12 tickets, ARS 580.000 |
| Objetivos ene–mar 2025 | 11.050 / 10.185 tickets · ARS 132,5 M / 123,35 M → **92,17 % / 93,09 %** (Σ/Σ, nunca promedio de %) |
| Cube | `8/8 pruebas sin error` (`cube/probar_cube.py`) |

**Trampas conocidas** (no son errores):

- Por equipo de afinidad hay 10 tickets (ARS 570.000) sin equipo, de los eventos `DEMO_BI_C3_EVT_A/B/C`. Por eso RCA suma 78 por equipo y 88 por club (regla R08).
- 5 + 4 + 3 = 12 hinchas, pero hay 11 únicos: el conteo distinto no es aditivo.
- La asistencia de 2024 se filtra por fecha. Sin filtro aparece un evento de RCA de marzo de 2025.

## 5. Convenciones

- **SQL** (`clase 7/Entrega_Final/sql/`):
  - El orden de ejecución está en `ORDEN` de `python/ejecutar_entrega.py`.
  - El encabezado marca el origen: `-- [RECONSTRUIDO 06/12/2026]` (29 scripts reconstruidos porque los originales de Supabase no se recuperaron) o `-- [NUEVO 06/12/2026]` (52, 53 y 54).
  - **No existe el script 13** (renumeración documentada en `PREGUNTAS_PENDIENTES.md`, A1).
- **Reglas de negocio:** R01–R41.
  - R19–R28 se citan **siempre** con doble referencia: `R23 / V4-05`.
  - El catálogo está en `diccionario/TicketUP_Diccionario_Final.md`, hoja *Reglas*.
- **Diccionario:** se **genera** desde el catálogo de PostgreSQL. No editar el xlsx ni el md a mano.
  - Las descripciones van en `diccionario/diccionario_curado.py`. Para regenerar: `python diccionario/generar_diccionario.py`, con la variable `TICKETUP_DSN` si no es la base local.
  - Formato de columnas: Tabla | Campo | Descripción | Tipo | Clave | Regla.
- **Diagramas:** se generan con `diagramas/generar_diagramas.py` (drawio + PNG + Mermaid).
- **Datos simulados:** todo lo de 2024 y 2025 lleva el prefijo `DEMO_BI_*`. Al mostrar cifras, aclarar siempre que son **simuladas**.
- **Moneda:** ARS. El monto de 2024 es 9.900.000; el "99.000.000" de un comentario viejo es una errata.
- **Windows:**
  - La ruta del repo contiene `&` y espacios: siempre entre comillas.
  - `npx` y `npm` fallan por el `&`, así que se invoca `node` directo.
  - Usar `$env:PYTHONIOENCODING='utf-8'`.
  - Los `.txt` de `resultados/` están en UTF-8.

## 6. Dónde está cada cosa (entrega final)

| Necesito… | Archivo |
|---|---|
| Informe final (13 secciones) | `clase 7/Entrega_Final/docs/01_Informe_Final_TicketUP.md` |
| Investigación tecnológica (Metabase, con Cube en el anexo) | `docs/03_Investigacion_Metabase.md` |
| Guion de la presentación y preguntas del jurado | `docs/04_Guion_Presentacion.md` |
| Validación del trabajo de Carlos | `docs/05_Validacion_Aportes_Carlos.md` |
| Supuestos y preguntas abiertas | `PREGUNTAS_PENDIENTES.md` |
| Salida real de cada script | `resultados/*.txt` |
| Tablero de Metabase (definido como código) | `demo_local/configurar_metabase.py` |
| Modelo del cubo | `cube/model/cubes/*.yml` |
| Capturas | `evidencias/` (Metabase, Cube y Looker Studio de antecedente) |
| Capturas de los movimientos OLAP en Cube | `cube/capturas_cube.py [url]` → `evidencias/cube/01…09` (las consultas están en `MOVIMIENTOS`) |
| Guía paso a paso del Playground | `cube/guia_playground.py [url]` → `evidencias/cube/guia/` + `docs/06_Guia_Cube_Playground.md` |
| PDF de la entrega | `python docs/generar_pdfs.py` → `docs/pdf/` (pandoc → HTML → Chromium; Mermaid dibujado en el navegador) |

## 7. Qué NO hacer

- No subir binarios: el JAR de Metabase, el JRE, `node_modules` ni `pgdata` (ver `.gitignore`). Se reinstalan con `Clase6/metabase/instalar.ps1` y con `npm ci` en `cube/`.
- No cambiar cifras de control ni reglas sin actualizar el informe, el diccionario y el guion.
- No usar las credenciales de la demo fuera de un entorno local: son públicas a propósito.
- No modificar `clase 7/extraido/`, que es el material original de Carlos y se conserva como evidencia.
