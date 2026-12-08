# TicketUP – Clase 4 – Caso de uso It 2: de estrella a constelación

> **Consigna (00-caso-de-uso-it-2.pdf), punto 3:** ¿La estructura creada es estrella, copo de nieve o constelación? ¿Por qué se eligió ese tipo de modelo para este caso?
>
> **Contexto:** TicketUP SA define, para cada club y cada mes, una **cantidad de tickets** y un **monto** a vender. Por ahora el **porcentaje de cumplimiento** lo estima cada analista a partir de su conocimiento del negocio.

**Modelo de partida:** la estrella de la Clase 3 (`Clase3_Scripts/sql/03_dw_estrella.sql`), con la tabla de hechos `FACT_TICKET` y seis dimensiones: `DIM_FECHA`, `DIM_EVENTO`, `DIM_ORGANIZACION` (el club), `DIM_UBICACION`, `DIM_CLIENTE` y `DIM_TIPO_TICKET`.

---

## 1. Por qué pasamos de estrella a constelación

El cambio se explica por el **grano**, es decir, por lo que representa una fila de cada tabla de hechos.

| | Venta (`FACT_TICKET`) | Objetivo (nuevo) |
|---|---|---|
| Qué registra | Un ticket vigente emitido | Una meta y una estimación de cumplimiento |
| Grano | **1 ticket** | **1 club × 1 mes** |
| Origen | Sistema transaccional (`oltp`), automático | Carga manual de los analistas |
| Medidas | `cantidad`, `vendido`, `asistio`, `monto_local`, `monto_usd` | tickets objetivo, monto objetivo, % de cumplimiento estimado |

Son dos procesos de negocio distintos: **vender** y **planificar**. Cada uno tiene su propio grano y sus propias medidas. En modelado dimensional, cada proceso con un grano propio se representa con **una tabla de hechos propia**. Por eso se agrega un segundo hecho, `FACT_OBJETIVO_VENTA`, que se conecta con las mismas dimensiones que ya usa la venta: el club (`DIM_ORGANIZACION`) y el tiempo. Un modelo con **varias tablas de hechos que comparten dimensiones conformadas** es una **constelación** (también se la llama *galaxia* o *fact constellation*).

### ¿Por qué no guardar el objetivo como atributo de `DIM_ORGANIZACION`?

- **Cambia mes a mes.** Un club tiene un único nombre y un único país, pero tiene un objetivo distinto cada mes. Guardarlo en la dimensión obligaría a usar doce columnas por año (`objetivo_ene`, `objetivo_feb`, ...) o a versionar la fila del club cada mes con un SCD tipo 2. Las dos opciones son rígidas y además mezclan el *qué es* el club con el *cuánto se espera vender*.
- **Es una medida, no un atributo.** El objetivo es un número que se suma: el objetivo del trimestre es la suma de los tres meses y el de un país es la suma de sus clubes. Lo que se agrega va en un hecho. Las dimensiones guardan atributos descriptivos para filtrar y agrupar.
- **Con SCD 2 se rompe la estrella.** Cada nueva versión del club cambia el `org_key`, y los tickets históricos quedarían repartidos entre varias versiones del mismo club solo porque cambió su meta.

### ¿Por qué no guardarlo en `FACT_TICKET`?

- **Doble conteo.** Si el objetivo mensual se copia en cada ticket, al hacer `SUM` por club y mes se suma una vez por ticket. Un club con 1.000 tickets en agosto tendría un objetivo mil veces más grande que el real.
- **Meses sin ventas.** Si un club no vendió nada en un mes, no tiene filas en `FACT_TICKET` y su objetivo no tiene dónde guardarse. Ese caso es justamente el de peor cumplimiento.
- **Se cargan en momentos distintos y desde orígenes distintos.** El objetivo se define antes de que empiece el mes y lo carga un analista. La venta se produce durante el mes y llega del sistema transaccional. Si están en la misma tabla, cada carga de una puede pisar a la otra.



---

## 2. Cómo queda el modelo

Se agrega un hecho y una dimensión de tiempo a nivel mes:

- **`FACT_OBJETIVO_VENTA`**. Grano: 1 fila por club y mes. Clave: (`org_key`, `mes_key`). Medidas: tickets objetivo, monto objetivo y % de cumplimiento estimado por el analista.
- **`DIM_MES`**. Es una dimensión *reducida* (*shrunken / rollup dimension*) que se obtiene de `DIM_FECHA`. Tiene una fila por mes (`mes_key` = AAAAMM) y repite los mismos atributos con los mismos valores: `anio`, `mes`, `nombre_mes`, `anio_mes`, `trimestre` y `semestre`. Hace falta porque el objetivo no tiene día. Colgarlo de `DIM_FECHA` obligaría a usar un día ficticio, por ejemplo el día 1, y atributos como `dia_semana` no tendrían sentido. Como `DIM_MES` y `DIM_FECHA` comparten `anio_mes`, quedan **conformadas**: los dos hechos se pueden cruzar por mes.

```mermaid
erDiagram
    DIM_FECHA        ||--o{ FACT_TICKET : "fecha del evento"
    DIM_FECHA        ||--o{ FACT_TICKET : "fecha de compra"
    DIM_EVENTO       ||--o{ FACT_TICKET : ""
    DIM_UBICACION    ||--o{ FACT_TICKET : ""
    DIM_CLIENTE      ||--o{ FACT_TICKET : ""
    DIM_TIPO_TICKET  ||--o{ FACT_TICKET : ""
    DIM_ORGANIZACION ||--o{ FACT_TICKET : "club (compartida)"
    DIM_ORGANIZACION ||--o{ FACT_OBJETIVO_VENTA : "club (compartida)"
    DIM_MES          ||--o{ FACT_OBJETIVO_VENTA : "mes del objetivo"

    FACT_TICKET {
        string ticket_id PK
        int fecha_evento_key FK
        int fecha_compra_key FK
        int evento_key FK
        int org_key FK
        int ubicacion_key FK
        int cliente_key FK
        int tipo_key FK
    }
    FACT_OBJETIVO_VENTA {
        int org_key PK, FK
        int mes_key PK, FK
    }
    DIM_ORGANIZACION {
        int org_key PK
    }
    DIM_FECHA {
        int fecha_key PK "AAAAMMDD, incluye anio_mes"
    }
    DIM_MES {
        int mes_key PK "AAAAMM, incluye anio_mes"
    }
    DIM_EVENTO {
        int evento_key PK
    }
    DIM_UBICACION {
        int ubicacion_key PK
    }
    DIM_CLIENTE {
        int cliente_key PK
    }
    DIM_TIPO_TICKET {
        int tipo_key PK
    }
```

**Lectura del diagrama:** son **dos estrellas** que comparten el club y el calendario. `DIM_ORGANIZACION` es la misma tabla para los dos hechos. El tiempo se comparte a nivel mes: `DIM_FECHA` llega al mes con su atributo `anio_mes` y `DIM_MES` ya está a ese nivel. `DIM_MES` **no** cuelga de `DIM_FECHA` con una clave foránea; si colgara, eso sería un copo de nieve. Es otra dimensión conformada que comparte atributos con `DIM_FECHA`. Las demás dimensiones solo tienen sentido para el ticket y no se tocan.

Dos aclaraciones para los pasos siguientes:
- El **monto objetivo** se expresa en la moneda local del club (`DIM_ORGANIZACION.moneda`). Así se compara directamente con `monto_local` y no depende de la cotización.
- Para medir el cumplimiento, el mes de la venta debería ser el de **`fecha_compra_key`**, porque el objetivo es comercial. No debería ser el de la fecha del evento.

---

## 3. Ventajas de la constelación en este caso

1. **Cada hecho tiene su grano correcto.** No hay doble conteo, y los meses sin ventas quedan registrados con su objetivo.
2. **Reutiliza lo que ya existe.** `FACT_TICKET`, sus dimensiones, el ETL de Clase 3 y las consultas P1 a P4 siguen funcionando sin cambios. El modelo crece agregando tablas, sin modificar las que ya están.
3. **Permite cruzar ventas contra objetivo de forma consistente** (*drill-across*). Como club y mes significan lo mismo en los dos hechos, se resume cada hecho por club y mes y después se unen los resultados. De ese cruce sale el índice de completitud real.
4. **Cargas independientes.** Los analistas cargan o corrigen objetivos sin tocar la venta, y el ETL de ventas no pisa las estimaciones.
5. **Escala a nuevos procesos.** Si más adelante aparecen presupuesto de gastos, objetivos por canal o asistencia planificada, se agregan como nuevos hechos sobre las mismas dimensiones.
6. **Mantiene la simplicidad de la estrella.** Las dimensiones siguen desnormalizadas, así que cada consulta sobre un solo hecho sigue siendo una estrella con un join por dimensión.

---

## 4. Diferencias con estrella y copo de nieve

| Criterio | Estrella | Copo de nieve | Constelación |
|---|---|---|---|
| **Estructura** | 1 hecho rodeado de dimensiones | 1 hecho; las dimensiones se dividen en subdimensiones (p. ej., club → país) | Varios hechos que comparten dimensiones conformadas |
| **Normalización de dimensiones** | Desnormalizadas (planas) | Normalizadas (3FN o cercana) | No la define: en general se usan dimensiones en estrella, aunque también podrían estar en copo |
| **Cantidad de hechos** | 1 | 1 | 2 o más |
| **Complejidad de consultas** | Baja: 1 join por dimensión | Media: más joins para llegar a cada atributo | Baja dentro de cada hecho. Para cruzar hechos hay que resumir cada uno por separado y después unirlos |
| **Performance** | Muy buena para agregaciones | Algo menor por la cantidad de joins | Igual a la estrella dentro de cada hecho. El cruce entre hechos puede costar más y se puede materializar |
| **Mantenimiento** | Simple, aunque los datos de las dimensiones se repiten | Las dimensiones se actualizan fácil y ocupan menos espacio, pero el ETL y las consultas son más complejos | Hay que gobernar las dimensiones conformadas: una sola definición de club y de mes para todos los hechos |
| **Cuándo conviene** | Un único proceso de negocio | Dimensiones muy grandes o jerarquías que cambian seguido | **Varios procesos con distinto grano que se analizan juntos** (venta vs. objetivo) |

La diferencia clave es que **estrella y copo de nieve describen cómo se organizan las dimensiones** (planas o normalizadas). **La constelación describe cuántos hechos hay y cómo comparten dimensiones.** No es una alternativa contrapuesta a la estrella: es un conjunto de estrellas que comparten dimensiones conformadas.

**El copo de nieve no resuelve este problema.** Normalizar `DIM_ORGANIZACION` en club → país, por ejemplo, no cambia que el objetivo tenga otro grano. Seguiría haciendo falta otro hecho.

### Desventajas y costos de la constelación

- **Más tablas y más diseño:** hay que definir y documentar el grano de cada hecho.
- **Disciplina con las dimensiones conformadas:** si cada hecho usara su propia versión de "club" o de "mes", el cruce dejaría de ser confiable.
- **Consultas entre hechos más delicadas:** un join directo de `FACT_TICKET` con `FACT_OBJETIVO_VENTA` multiplica las filas. Primero hay que agregar cada hecho al grano común (club × mes) y recién después unirlos.
- **Más procesos de carga:** se agrega el de objetivos, que es manual y necesita validaciones propias (por ejemplo, un solo objetivo por club y mes).

---

## 5. Conclusión

**El modelo resultante es una constelación.** El objetivo de venta mensual es un **hecho nuevo con otro grano** (club × mes), distinto del grano de la venta (ticket). No puede ser un atributo del club, porque cambia cada mes y se suma. Tampoco puede ir dentro de `FACT_TICKET`, porque se contaría varias veces y se perderían los meses sin ventas. Por eso se modela como `FACT_OBJETIVO_VENTA`, que comparte con `FACT_TICKET` las dimensiones conformadas de club (`DIM_ORGANIZACION`) y de tiempo (`DIM_FECHA` / `DIM_MES` a nivel mes). Las dimensiones siguen siendo planas, como en una estrella, y no hay copo de nieve. Esto conserva todo lo construido en la Clase 3 y permite comparar ventas reales contra objetivos de forma consistente.
