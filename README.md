# Business Intelligence & Analytics – TP Final TicketUP SA

Maestría en IA, Universidad de Palermo, 2026.
**Grupo:** Carlos Alfredo Absueta Escalona · Vicente Matías Danguise · Carlos Emanuel Delgado Garay · Juan Andrés Mercado

Solución de BI completa para **TicketUP SA**, una ticketera de eventos deportivos con control de acceso por QR. Incluye modelo operacional, constelación y estrella en **PostgreSQL 16**, tablero en **Metabase** y cubo OLAP en **Cube**. Todo es libre y corre local con **Docker**.

> 👉 **La entrega definitiva está en [`clase 7/Entrega_Final/`](clase%207/Entrega_Final/README.md).** El resto del repo es el recorrido de las clases.

---

## Levantar el proyecto (un comando)

**Requisitos:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) encendido en modo **contenedores Linux**, unos 5 GB libres en disco y unos 4 GB de RAM para Docker. **No hace falta** instalar Python, Java ni Node.

```powershell
git clone https://github.com/vmdanguise/universidad-palermo-bi.git
cd universidad-palermo-bi
powershell -ExecutionPolicy Bypass -File levantar.ps1      # Windows
# ./levantar.sh                                            # Linux / macOS / Git Bash
```

La primera vez tarda entre 3 y 5 minutos: descarga unos 4 GB de imágenes, carga la base y arma el tablero. Al terminar, el script muestra:

| Servicio | URL | Usuario / clave |
|---|---|---|
| **Metabase** (tablero de 4 pestañas) | http://localhost:3001 | `admin@ticketup.local` / `TicketUP-BI-2026!` |
| **Cube Playground** (cubo OLAP) | http://localhost:4010 | (modo desarrollo, sin login) |
| Cube API SQL | `127.0.0.1:15433`, db `db` | `cube` / `cube` |
| PostgreSQL (`ticketup_tp`) | `127.0.0.1:5432` | `postgres` / `postgres` |

| Acción | Windows | Linux / macOS |
|---|---|---|
| Detener | `levantar.ps1 -Bajar` | `./levantar.sh bajar` |
| Borrar datos y recrear desde cero | `levantar.ps1 -Reset` | `./levantar.sh reset` |
| Ver logs | `cd "clase 7/Entrega_Final/docker"; docker compose logs -f` | igual |

Si un puerto está ocupado, se cambia en [`clase 7/Entrega_Final/docker/.env`](clase%207/Entrega_Final/docker/.env).

**¿Funcionó?** Las cifras de control tienen que coincidir: ventas 2024 = **39 compras · 244 tickets · ARS 9.900.000**; asistencia = **19 ingresos · 11 únicos**; objetivos 2025 = **92,17 % / 93,09 %**. El cargador informa `Control integral: 38/38 OK` y Cube, `8/8 pruebas sin error`.

---

## Analizar el repo con IA

El repo trae [`AGENTS.md`](AGENTS.md), una guía para asistentes como Claude Code, Codex, Cursor, Copilot u OpenCode, con la estructura, los comandos, las convenciones y las cifras que no hay que romper. [`CLAUDE.md`](CLAUDE.md) remite a esa guía. Para arrancar, abrí el repo con tu asistente y pedile, por ejemplo:

- *"Leé AGENTS.md y explicame la arquitectura de la entrega final."*
- *"Levantá el proyecto con Docker y verificá las cifras de control."*
- *"¿Qué regla de negocio implementa el script 24 y dónde está documentada?"*
- *"Preparame para defender el modelo dimensional: preguntas probables y respuestas."*

---

## Mapa del repositorio

| Carpeta / archivo | Contenido |
|---|---|
| **`clase 7/Entrega_Final/`** | **Entrega definitiva:** informe, diagramas, diccionario, 59 scripts SQL, Metabase, Cube, Docker, investigación, guion y guía de Cube. **Los PDF para entregar están en `docs/pdf/`** |
| `clase 7/extraido/` | Entregables originales de Carlos (informe docx, diccionario V5, drawio, capturas de Looker y SQL recuperados). Sirven de antecedente |
| `Clase6/` | Versión de la clase 6: modelo, DW, guía de Power BI y Metabase portable (`Clase6/metabase/instalar.ps1`) |
| `Clase5/` | Diccionario de datos en HTML (clase 5) |
| `Clase4/` | De estrella a constelación (caso de uso iteración 2) |
| `Clase3_Scripts/`, `clase_3_respuestas.*` | Clase 3: OLTP, DW y datos sintéticos |
| `TicketUP_Pregunta3_*` | Primera actividad: DER e ingesta del CSV |
| `scanned_tickets.csv` | **Único dato real:** 100.000 tickets escaneados, provisto por la cátedra. Lo usa el cargador |
| `Enunciado_TP_Final_BI_TicketUP.pdf`, `0X-*.pdf` | Enunciado y material de clase |
| `levantar.ps1` / `levantar.sh` | Arranque con un comando |

> Los datos de 2024 y 2025 (ventas, asistencia, fidelidad y objetivos) son **escenarios SIMULADOS** (`DEMO_BI_*`), cargados por SQL para demostrar los KPI.

## Sin Docker

También corre sin Docker: PostgreSQL embebido con `pgserver`, el JAR portable de Metabase y Cube sobre Node.js. Es la variante que se usa en la defensa. Ver la [sección 4 del README de la entrega](clase%207/Entrega_Final/README.md#4-ejecución-sin-docker-la-que-se-usa-en-la-demo).
