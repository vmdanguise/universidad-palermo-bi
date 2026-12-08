# TicketUP SA – Entrega final del TP de Business Intelligence & Analytics

Solución de BI completa que corre en una notebook, con herramientas libres:

- **PostgreSQL 16:** modelo operacional, constelación y estrella.
- **Metabase OSS:** tablero de 4 pestañas con filtros y técnicas OLAP.
- **Cube Core:** cubo semántico con APIs REST y SQL y pre-agregaciones.

Hay dos formas de ejecutarla: **sin Docker** (probada el 06/12/2026) o con **Docker Compose** (probada el 07/12/2026). Las dos dan las mismas cifras.

> Los datos de 2024 y 2025 son **escenarios SIMULADOS** (`DEMO_BI_*`). El único dato real es `scanned_tickets.csv` (100.000 tickets).

## 1. Qué entregar y dónde está

| Pedido del enunciado | Archivo |
|---|---|
| **PDF para entregar** | `docs/pdf/`: informe, investigación, guion, validación del prototipo y guía de Cube (`python docs\generar_pdfs.py`) |
| Informe final | `docs/01_Informe_Final_TicketUP.md` |
| Modelo ER y dimensional | `diagramas/`: `.drawio`, PNG (01 ER, 02 constelación, 03 estrella, 04 vistas de consumo), `diagramas.md` en Mermaid y `validacion_diagramas.txt` |
| Diccionario de datos | `diccionario/TicketUP_Diccionario_Final.xlsx` y `.md` |
| DDL, inserts, consultas y vistas | `sql/01…54` (59 scripts) y su salida en `resultados/*.txt` |
| Herramienta BI con filtros y OLAP | `demo_local/configurar_metabase.py`, con capturas en `evidencias/metabase/` |
| Cubo OLAP | `cube/model/cubes/*.yml`, con pruebas en `resultados/cube_*.txt`; capturas de cada movimiento OLAP en `evidencias/cube/02…09` |
| Guía paso a paso del Cube Playground | `docs/06_Guia_Cube_Playground.md`: 27 capturas, de la pantalla vacía al resultado (`evidencias/cube/guia/`) |
| Investigación tecnológica | `docs/03_Investigacion_Metabase.md` |
| Presentación (guion para una defensa de 30 min) | `docs/04_Guion_Presentacion.md` |
| Supuestos y preguntas abiertas | `PREGUNTAS_PENDIENTES.md` |

## 2. Estructura

```
Entrega_Final/
├─ sql/                      59 scripts en orden de ejecución
├─ sql_referencia_original/  scripts originales recuperados (referencia)
├─ python/ejecutar_entrega.py  recrea la base ticketup_tp desde cero (60 pasos)
├─ resultados/               salida de cada script y de las pruebas de Cube
├─ demo_local/               inicio y parada sin Docker, configurador de Metabase y capturas
├─ cube/                     modelo del cubo, .env, iniciar_cube.ps1, pruebas y capturas (capturas_cube.py, guia_playground.py)
├─ docker/                   docker-compose.yml, .env, init/ y Dockerfiles (postgres/, cube/, herramientas/)
├─ diccionario/              generador y diccionario final
├─ diagramas/                generador y modelos ER, constelación y estrella
├─ evidencias/               capturas de Metabase, Cube y las 4 páginas de Looker Studio (antecedente)
└─ docs/                     informe, investigación, guion, validación, guía de Cube, generar_pdfs.py y pdf/
```

## 3. Requisitos

- Windows 10/11 con PowerShell, Python 3.11 o superior y `pip install "psycopg[binary]" pgserver requests`.
- **Modo sin Docker:**
  - Java 21 portable y el JAR de Metabase. `iniciar_demo.ps1` los busca en `Clase6\metabase\herramientas`.
  - Node.js 20 o superior, para Cube (se probó con v24).
- **Modo Docker:** Docker Desktop con **contenedores Linux**.
- **CSV:** `scanned_tickets.csv` en la raíz del curso, o en `Entrega_Final/datos/`.

## 4. Ejecución sin Docker (la que se usa en la demo)

Todos los comandos se corren desde `clase 7\Entrega_Final`. La ruta contiene `&`, así que conviene usar siempre comillas.

```powershell
$env:PYTHONIOENCODING = 'utf-8'

# 1. PostgreSQL embebido (:55432) y Metabase (:3000). Si la base no existe, la crea.
powershell -ExecutionPolicy Bypass -File demo_local\iniciar_demo.ps1

# (opcional) Recrear la base desde cero y regenerar resultados/ (~30 s, 38 controles OK)
python python\ejecutar_entrega.py

# 2. Tablero de Metabase: conexión, 20 preguntas y tablero de 4 pestañas
python demo_local\configurar_metabase.py
python demo_local\capturas_metabase.py      # opcional: regenera evidencias/metabase

# 3. Cube (:4000 Playground/REST, :15432 API SQL) y prueba de conciliación (8/8)
#    La primera vez, instalar las dependencias desde cube\ con:  node "C:\Program Files\nodejs\node_modules\npm\bin\npm-cli.js" ci
powershell -ExecutionPolicy Bypass -File cube\iniciar_cube.ps1
python cube\probar_cube.py
python cube\probar_cube_sql.py              # API SQL -> resultados/cube_api_sql.txt

# (opcional) Capturas de Cube y PDF. Necesitan: pip install playwright pypandoc_binary pymupdf
#            y python -m playwright install chromium. Sin argumento usan Cube en :4010 (Docker).
python cube\capturas_cube.py http://localhost:4000     # evidencias/cube/02…09 (un movimiento OLAP por captura)
python cube\guia_playground.py http://localhost:4000   # evidencias/cube/guia + docs/06_Guia_Cube_Playground.md
python docs\generar_pdfs.py                            # docs/pdf/*.pdf

# Al terminar
powershell -ExecutionPolicy Bypass -File demo_local\detener_demo.ps1
```

Para detener Cube, cerrá el proceso `node` que lanzó `iniciar_cube.ps1`. No filtres procesos por `*cubejs-backend*`, porque ese patrón también encuentra la propia consola.

## 5. Ejecución con Docker (probada el 07/12/2026)

Un solo comando, desde la raíz del repo: `powershell -ExecutionPolicy Bypass -File levantar.ps1` (o `./levantar.sh`). Hace lo mismo que esto:

```powershell
cd docker
docker compose up -d --build              # postgres -> cargador -> metabase + cube -> configurador
docker compose logs -f cargador configurador
# Al terminar:  docker compose down      (agregar -v para borrar también los datos)
```

| Servicio | Imagen | Qué hace |
|---|---|---|
| `postgres` | `docker/postgres/Dockerfile` (postgres:16) | Base, más `metabase_app` para Metabase |
| `cargador` | `docker/herramientas/Dockerfile` (python:3.12-slim) | One-shot. Ejecuta los 59 scripts y deja **38/38 OK**. Si la base ya está cargada, no la recrea |
| `metabase` | `metabase/metabase:v0.65.x` | Herramienta BI |
| `cube` | `docker/cube/Dockerfile` (cubejs/cube:v1.8) | Cubo, con el modelo copiado en la imagen |
| `configurador` | `docker/herramientas/Dockerfile` | One-shot. Crea el tablero si no existe y concilia el cubo (**8/8**) |

- Recrear la base: `docker compose run --rm cargador python python/ejecutar_entrega.py postgresql://postgres:postgres@postgres:5432/postgres`.
- Si se cambian `sql/` o `cube/model/`, volver a correr `docker compose up -d --build`. Las imágenes copian esos archivos y el contexto de build es `Entrega_Final/`, filtrado por `.dockerignore`.
- Resultado de la prueba: `resultados/docker_prueba_integral.txt`. Da las mismas cifras que la demo sin Docker.
- Los puertos están en `docker/.env`: PostgreSQL **5432**, Metabase **3001**, Cube **4010** y Cube SQL **15433**. Se eligieron distintos a los de la demo sin Docker (55432 / 3000 / 4000 / 15432) para que las dos puedan correr a la vez. Si se prefieren los puertos estándar, basta con cambiar `.env`.
- En Docker, PostgreSQL usa `postgres` / `postgres` y Cube guarda las pre-agregaciones en Cube Store.
- `docker/.env` define `TICKETUP_CSV_DIR=../../..`, que apunta a la raíz del curso, donde está el CSV.
- **Advertencia:** si Docker Desktop está en modo *contenedores Windows* (por ejemplo, para .NET), hay que cambiarlo a Linux antes de correr esto, y volver al modo anterior al terminar.

## 6. Accesos de la demo (solo locales; no usar en producción)

| Servicio | URL / host | Usuario | Clave |
|---|---|---|---|
| PostgreSQL sin Docker | `127.0.0.1:55432` / `ticketup_tp` | `postgres` | (sin clave) |
| PostgreSQL con Docker | `127.0.0.1:5432` / `ticketup_tp` | `postgres` | `postgres` |
| Rol de lectura del BI | esquemas `ticketup_bi` y `ticketup_dw` | `ticketup_dashboard_ro` | `TicketUP-RO-Demo-2026` |
| Rol de Cube (sin Docker) | lectura, más escritura en `ticketup_cube_preagg` | `ticketup_cube` | `TicketUP-Cube-Demo-2026` |
| Metabase | sin Docker http://localhost:3000 (`demo_local/tablero_url.txt`) · Docker http://localhost:3001 (`demo_local/tablero_url_docker.txt`) | `admin@ticketup.local` | `TicketUP-BI-2026!` |
| Cube Playground / REST | sin Docker http://localhost:4000 · Docker http://localhost:4010 | JWT HS256 | secreto en `cube/.env` (Docker: `docker-compose.yml`) |
| Cube API SQL | sin Docker `127.0.0.1:15432` · Docker `127.0.0.1:15433` / db `db` | `cube` | `cube` |

## 7. Cifras de control (deben coincidir en SQL, Metabase y Cube)

| Indicador | Valor |
|---|---|
| Ventas 2024 | 39 compras · 244 tickets · 9 eventos · ARS 9.900.000 |
| Asistencia 2024 | 20 intentos · 19 permitidos · 1 denegado · 11 asistentes únicos · 3,17 ingresos por evento |
| Convocatoria por club (ingresos / únicos) | ATS 7/5 · RCA 6/4 · SAN 6/3 |
| Fan más fiel | `DEMO_BI_C3_FID_ATS_U12`: 12 tickets, ARS 580.000 |
| Objetivos ene–mar 2025 | 92,17 % en tickets · 93,09 % en monto |
| Controles SQL | 52: 28/28 OK · 54: 10/10 OK |

## 8. Problemas conocidos

- **Cube Store en Windows:** no funciona. En el modo sin Docker, `cube/.env` materializa las pre-agregaciones en PostgreSQL (`CUBEJS_EXTERNAL_DEFAULT=false`).
- **`npx` y `npm` fallan por el `&` de la ruta.** Los scripts invocan `node` directamente.
- **Caracteres raros en los `.txt` de `resultados/`:** la salida está en UTF-8. Hay que abrirlos con esa codificación.
