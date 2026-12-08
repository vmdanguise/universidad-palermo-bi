# TicketUP – TP Final – Parte 3: Guion de presentación (≈ 20 minutos)

| # | Diapositiva | Tiempo | Contenido / qué decir | Material |
|---|---|---:|---|---|
| 1 | Portada | 0:30 | TicketUP SA, integrantes, materia. | – |
| 2 | El problema | 1:30 | Ticketera de fútbol, básquet y tenis en Colombia y México. Vende con QR. Necesita operar sin sobreventa y analizar ventas, asistencia, fidelidad y objetivos. | Informe §1 |
| 3 | Arquitectura de la solución | 1:30 | OLTP `oltp` → ETL SQL → DW `dw` (constelación) → Power BI. Todo sobre PostgreSQL 16 gratuito. | Diagrama: OLTP → ETL → DW → BI |
| 4 | Modelo operacional | 2:30 | ER de 21 tablas. Puntos clave: `evento_sector` (cupo), FK compuesta del ticket, índices únicos parciales (un asiento por evento, un ingreso por QR), `pago` 1:N. | Informe §2.1–2.2 |
| 5 | Demo operativa | 2:30 | Stock del clásico RCA vs BAQ con el palco agotado. `fn_validar_qr`: 7 casos (pago, cortesía, pendiente, rechazado, suspendido, duplicado, inexistente). Asientos libres para relocalizar. | `04_consultas_oltp.sql` en vivo |
| 6 | Preguntas nuevas | 1:30 | No-show (40–57 % en abonos y cortesías), rechazos de crédito (9,7 %), merch (10–20 % de las compras), pico de ingreso 30–45 minutos antes. | Informe §2.4 |
| 7 | Modelo dimensional | 2:30 | 4 hechos y sus granos. Por qué es una **constelación** y no un copo de nieve. `dim_mes` conformada. Rol doble de la fecha (evento y compra). | Informe §3.1–3.3 |
| 8 | Objetivos: ¿físico u on-the-fly? | 1:30 | El objetivo se guarda físicamente (dato de entrada). El % de cumplimiento se calcula *on-the-fly* (ratio no aditivo: Σreal/Σobjetivo). Drill-across. | Informe §3.4 |
| 9 | Respuestas de negocio | 2:00 | Top eventos (ATS vs Águilas, 198), club que más convocó (Racing, 1.176), agosto con 8 eventos, asistencia media de 90 por evento y 432 por mes, top fans por tickets y por USD. | Informe §3.5 |
| 10 | Demo Power BI | 3:00 | Filtros de período, club, evento y tipo de evento. Drill-down año→mes, slice por disciplina, pivot en la matriz, semáforo de cumplimiento. | Tablero .pbix |
| 11 | Investigación: Power BI | 1:30 | Arquitectura (Desktop/Service/Gateway, VertiPaq, Import/DirectQuery/Direct Lake). Costos: Pro USD 14 por usuario/mes, para 30 usuarios USD 5.040/año; F64 conviene recién a partir de ≈357 lectores. Ventajas, desventajas y alternativas (Metabase). | `02_Investigacion_Power_BI.md` |
| 12 | Conclusiones y preguntas | 1:00 | Integridad en el OLTP, simplicidad en el DW, KPIs bien agregados. Próximos pasos: carga incremental, SCD tipo 2 en cliente, datos reales del CSV. | Informe §8 |

**Total ≈ 21 minutos** (el enunciado pide entre 10 y 30).

## Preguntas probables y respuestas cortas

- **¿Por qué no copo de nieve?** Porque normalizar `dim_organizacion` en país y disciplina solo ahorra unas pocas filas y obliga a hacer más joins en cada consulta. En un DW se prioriza la simplicidad de lectura.
- **¿Por qué la fecha de compra para los objetivos?** Porque la meta es comercial: mide cuánto se vendió en el mes, aunque el partido sea el mes siguiente.
- **¿Qué pasa si se anula un ticket después de la carga?** El ETL es re-ejecutable: vacía y recarga el DW, y el cumplimiento se recalcula solo porque no está guardado.
- **¿Cómo escala?** Hay índices sobre las FK y las fechas. Con millones de tickets se puede particionar `fact_ticket` por año y pasar a una carga incremental por `updated_at`.
