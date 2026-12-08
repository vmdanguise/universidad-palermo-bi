# TicketUP – TP Final – P5: Integración con Power BI

Paso a paso para conectar Power BI Desktop al data warehouse `dw` (PostgreSQL 16) y armar el tablero con medidas, filtros y técnicas OLAP.

## 1. Conexión

1. Ejecutar `python python\ejecutar_todo.py` (o los scripts 01 a 08 en un PostgreSQL propio).
2. Si se usa el PostgreSQL embebido, la URI se ve con:
   `python -c "import pgserver; print(pgserver.get_server(r'Clase6\.pgdata', cleanup_mode=None).get_uri())"`
   Devuelve algo como `postgresql://postgres:@127.0.0.1:<puerto>/postgres`.
3. En Power BI Desktop: **Obtener datos → Base de datos PostgreSQL**. Servidor `127.0.0.1:<puerto>`, base `postgres`, modo **Importar**.
4. Seleccionar las tablas del esquema `dw`: las 9 `dim_*` y los 4 `fact_*`. No hace falta importar las vistas `v_bi_*`, que están pensadas para Metabase o Excel.
5. En Power Query, quitar el prefijo `dw ` del nombre de las tablas y verificar los tipos: claves como entero, montos como decimal fijo.

> **¿Por qué Import y no DirectQuery?** El DW es chico (miles de filas, como mucho millones), se actualiza una vez por día después del ETL, y en modo Import funcionan todas las funciones DAX con el mejor rendimiento. DirectQuery tendría sentido si se necesitara ver la venta en tiempo real el día del partido.

## 2. Modelo (vista de modelo)

| Desde (1) | Hacia (*) | Columna | Activa | Filtro |
|---|---|---|:-:|---|
| dim_mes | dim_fecha | mes_key | Sí | Único |
| dim_mes | fact_objetivo_venta | mes_key | Sí | Único |
| dim_fecha | fact_ticket | fecha_key → fecha_evento_key | **Sí** | Único |
| dim_fecha | fact_ticket | fecha_key → fecha_compra_key | **No** (se activa con `USERELATIONSHIP`) | Único |
| dim_fecha | fact_evento | fecha_key → fecha_evento_key | Sí | Único |
| dim_fecha | fact_venta_producto | fecha_key → fecha_compra_key | Sí | Único |
| dim_organizacion | fact_ticket, fact_evento, fact_venta_producto, fact_objetivo_venta | org_key | Sí | Único |
| dim_evento | fact_ticket, fact_evento | evento_key | Sí | Único |
| dim_ubicacion | fact_ticket | ubicacion_key | Sí | Único |
| dim_cliente | fact_ticket, fact_venta_producto | cliente_key | Sí | Único |
| dim_tipo_ticket | fact_ticket | tipo_key | Sí | Único |
| dim_canal | fact_ticket, fact_venta_producto | canal_key | Sí | Único |
| dim_producto | fact_venta_producto | producto_key | Sí | Único |

- **Jerarquía de tiempo** en `dim_fecha`: Año → Semestre → Mes (`nombre_mes`, ordenado por `mes`) → Día. Marcar `dim_fecha` como **tabla de fechas**, con la columna `fecha`.
- Los segmentadores de período se arman con **`dim_mes`** (año, semestre, mes). Como `dim_mes` filtra a `dim_fecha`, un único segmentador actúa sobre los cuatro hechos.
- Ocultar las claves técnicas (`*_key`) y las tablas de hechos de la vista de informe. Agrupar las medidas en una tabla vacía `_Medidas`.
- **Seguridad por filas (RLS)**, opcional: rol `Club` con filtro `dim_organizacion[codigo_org] = LOOKUPVALUE(...)` o `USERPRINCIPALNAME()`, para que cada club vea solo sus datos.

## 3. Medidas DAX

```DAX
-- Ventas (por fecha del evento, relacion activa)
Tickets emitidos   = SUM ( fact_ticket[cantidad] )
Tickets vendidos   = SUM ( fact_ticket[vendido] )
Cortesias          = SUM ( fact_ticket[cortesia] )
Recaudacion USD    = SUM ( fact_ticket[monto_usd] )
Recaudacion local  = SUM ( fact_ticket[monto_local] )   -- usar solo con un club o un pais filtrado
Ticket medio USD   = DIVIDE ( [Recaudacion USD], [Tickets vendidos] )
% Venta digital    =
    DIVIDE ( CALCULATE ( [Tickets vendidos], dim_canal[grupo] = "DIGITAL" ), [Tickets vendidos] )

-- Asistencia
Asistentes         = SUM ( fact_ticket[asistio] )
% No-show          = DIVIDE ( [Tickets emitidos] - [Asistentes], [Tickets emitidos] )
Eventos realizados = SUM ( fact_evento[realizado] )
Capacidad          = CALCULATE ( SUM ( fact_evento[capacidad] ), fact_evento[realizado] = 1 )
% Ocupacion        = DIVIDE ( CALCULATE ( SUM ( fact_evento[asistentes] ) ), [Capacidad] )
Asistencia media por evento = DIVIDE ( SUM ( fact_evento[asistentes] ), [Eventos realizados] )
Asistencia media mensual =
    AVERAGEX ( FILTER ( VALUES ( dim_mes[mes_key] ), [Eventos realizados] > 0 ),
               CALCULATE ( SUM ( fact_evento[asistentes] ) ) )
Fans distintos     =
    CALCULATE ( DISTINCTCOUNT ( fact_ticket[cliente_key] ),
                fact_ticket[asistio] = 1, dim_cliente[es_anonimo] = FALSE () )

-- Objetivos y cumplimiento (la venta real se mide por fecha de COMPRA)
Tickets vendidos (compra) =
    CALCULATE ( [Tickets vendidos], USERELATIONSHIP ( dim_fecha[fecha_key], fact_ticket[fecha_compra_key] ) )
Monto real local (compra) =
    CALCULATE ( [Recaudacion local], USERELATIONSHIP ( dim_fecha[fecha_key], fact_ticket[fecha_compra_key] ) )
Monto real USD (compra) =
    CALCULATE ( [Recaudacion USD], USERELATIONSHIP ( dim_fecha[fecha_key], fact_ticket[fecha_compra_key] ) )
Objetivo tickets    = SUM ( fact_objetivo_venta[tickets_objetivo] )
Objetivo monto USD  = SUM ( fact_objetivo_venta[monto_objetivo_usd] )
Objetivo monto local = SUM ( fact_objetivo_venta[monto_objetivo_local] )
% Cumplimiento tickets = DIVIDE ( [Tickets vendidos (compra)], [Objetivo tickets] )
% Cumplimiento monto   = DIVIDE ( [Monto real USD (compra)], [Objetivo monto USD] )
Brecha monto USD       = [Monto real USD (compra)] - [Objetivo monto USD]
% Estimado analista    = AVERAGE ( fact_objetivo_venta[pct_cumplimiento_estimado] ) / 100
Semaforo cumplimiento =
    SWITCH ( TRUE (),
             ISBLANK ( [Objetivo monto USD] ), BLANK (),
             [% Cumplimiento monto] >= 1,   "Cumplido",
             [% Cumplimiento monto] >= 0.8, "En riesgo",
             "No cumplido" )
Color semaforo =
    SWITCH ( [Semaforo cumplimiento], "Cumplido", "#2E7D32", "En riesgo", "#F9A825", "No cumplido", "#C62828" )

-- Fidelidad
Ranking fan en club =
    IF ( HASONEVALUE ( dim_cliente[cliente_key] ),
         RANKX ( ALLSELECTED ( dim_cliente[nombre_completo] ), [Tickets emitidos], , DESC, DENSE ) )

-- Merchandising
Merch USD              = SUM ( fact_venta_producto[monto_usd] )
Merch USD por asistente = DIVIDE ( [Merch USD], [Asistentes] )
```

Los porcentajes de cumplimiento siempre son **Σreal / Σobjetivo** en el contexto de filtro: al subir de mes a trimestre o año (*roll-up*), DAX recalcula el cociente y no promedia porcentajes. Por eso el KPI no se guarda en la base (ver informe, sección 3.4).

## 4. Páginas del tablero

| Página | Objetos visuales | Pregunta que responde |
|---|---|---|
| **1. Resumen ejecutivo** | Tarjetas: Tickets vendidos, Recaudación USD, Asistentes, % Ocupación, % Cumplimiento monto. Gráfico de líneas mensual de recaudación con la línea del objetivo. Mapa o barras por país. | Panorama general del período |
| **2. Ventas y eventos** | Barras top 10 eventos por Tickets vendidos (filtro Top N). Columnas: eventos realizados por mes. Matriz club × tipo de evento. Anillo por tipo de ticket. | Eventos con más ventas; mes con más eventos |
| **3. Asistencia y acceso** | Barras de asistentes por club, con asistencia media por evento como línea. Gráfico de ingresos por franja horaria (desde `v_bi_eventos` o una medida). Tarjeta de % No-show. Dispersión de ocupación vs. precio medio por evento. | Club que convocó más fans; asistencia media mensual y anual |
| **4. Fans** | Tabla de top 10 de la ticketera (filtro Top N por Tickets emitidos, con alternativa por Recaudación USD). Tabla de top 10 por club (`Ranking fan en club <= 10`, con segmentador de club). | Fans más fieles por equipo y en toda la ticketera |
| **5. Objetivos y cumplimiento** | Matriz club × mes con % Cumplimiento y formato condicional por `Color semaforo`. Medidor (gauge) de real vs. objetivo. Columnas agrupadas de real vs. objetivo por mes. Línea de % estimado vs. % real. | Objetivo mensual, estimación y % de cumplimiento |

**Filtros (panel lateral, sincronizados en todas las páginas):**

| Filtro | Campo |
|---|---|
| Período | `dim_mes[anio]`, `dim_mes[semestre]`, `dim_mes[nombre_mes]` (segmentador jerárquico) |
| Club | `dim_organizacion[nombre]` (solo `es_cliente = TRUE`) |
| Evento | `dim_evento[nombre]` (lista con búsqueda) |
| Tipo de evento | `dim_evento[disciplina]` (Fútbol / Básquet / Tenis) |
| País (adicional) | `dim_organizacion[pais]` |

Para que el filtro de evento no deje vacía la página 5 (los objetivos no tienen evento), se desactiva su interacción con esa página en **Formato → Editar interacciones**.

## 5. Técnicas OLAP en el tablero

| Técnica | Dónde | Cómo |
|---|---|---|
| **Drill-down / drill-up** | Página 1, línea de recaudación | Jerarquía Año → Semestre → Mes → Día. Con las flechas ⬇ / ⬆ se baja o se sube de nivel. |
| **Roll-up** | Página 5, matriz club × mes | Se colapsa el mes a trimestre o año y el % de cumplimiento se recalcula como Σreal/Σobjetivo. |
| **Slice** | Todas las páginas | Segmentador de tipo de evento = "Fútbol": se fija un valor de una dimensión. |
| **Dice** | Página 2 | País = México, temporada 2024-II y categoría ∈ {Platea, Palco}: subcubo con varias dimensiones. |
| **Pivoting** | Página 3, matriz | Se intercambian filas (disciplina) y columnas (trimestre), o se cambia "club" por "canal" en las filas. |
| **Drill-across** | Página 5 | La misma matriz muestra medidas de `fact_ticket` y de `fact_objetivo_venta` cruzadas por las dimensiones conformadas `dim_organizacion` y `dim_mes`. |
| **Drill-through** | De página 4 a una página oculta "Detalle de fan" | Clic derecho sobre un fan → *Obtener detalles*: muestra sus tickets, eventos y asistencia. |

Las mismas operaciones se muestran en SQL al final de `sql/07_consultas_dw.sql`. Con los datos de prueba se pueden comparar los resultados.

## 6. Valores de control

Con el filtro año 2024, el tablero debe mostrar los mismos números que las consultas SQL:

| Medida | Valor esperado |
|---|---:|
| Eventos realizados | 48 |
| Asistentes | 4.320 |
| Asistencia media por evento | 90,0 |
| Asistencia media mensual | 432,0 |
| Recaudación USD (por fecha de evento) | 107.566,61 |
| Club con más asistentes | Racing Caribe (1.176) |
| Mes con más eventos | Agosto (8) |
| % Cumplimiento monto Santos del Desierto (moneda local) | 105,1 % |

## 7. Alternativa open source: Metabase

Si no hay Windows o licencias de Power BI:

1. `docker run -d -p 3000:3000 --name metabase metabase/metabase`. Requiere Docker en modo contenedores Linux; también se puede usar el `.jar` con Java 21.
2. **Admin → Bases de datos → PostgreSQL**, apuntando al mismo servidor.
3. Hacer las preguntas sobre las vistas planas `dw.v_bi_ventas`, `dw.v_bi_eventos`, `dw.v_bi_fans` y `dw.v_cumplimiento_objetivo`. Metabase no tiene un modelo semántico como Power BI, así que las vistas reemplazan las relaciones.
4. En el dashboard se agregan filtros de período, club, evento y tipo de evento, conectados a las columnas homónimas de cada vista. El drill-down sale de la jerarquía de fechas automática ("ver por mes / semana / día") y del clic sobre una barra (*zoom in*).
