# TicketUP – Actividad inicial – Pregunta 3

> **Consigna:** "Con base en estos datos y la estructura armada pensar la ingesta de datos en algún motor de base de datos."
>
> **Criterio:** usar solo herramientas gratuitas y open source.

---

## 1. DER

Cada fila de `escaneo` es un ticket escaneado, o sea una fila del CSV `scanned_tickets`.

```mermaid
erDiagram
    PAIS ||--o{ ORGANIZACION : "tiene"
    ORGANIZACION ||--o{ EVENTO : "organiza"
    ORGANIZACION ||--o{ UBICACION : "tiene en su estadio"
    EVENTO ||--o{ ESCANEO : "registra"
    UBICACION ||--o{ ESCANEO : "se usa en"
    TIPO_ENTRADA ||--o{ ESCANEO : "clasifica"
    USUARIO ||--o{ ESCANEO : "realiza"

    PAIS {
        TEXT codigo_pais PK "COL, MEX"
        TEXT nombre_pais
        TEXT descripcion "nuevo"
    }
    ORGANIZACION {
        TEXT codigo_org PK "ALZ, ATS, RCA..."
        TEXT codigo_pais FK
    }
    EVENTO {
        TEXT codigo_evento PK "ATS_2024_PARTIDO_7"
        TEXT tipo_evento "EVENT"
        INTEGER capacidad_total "nuevo"
        INTEGER asientos_disponibles "nuevo, calculado"
        TEXT codigo_org FK
    }
    UBICACION {
        INTEGER id_ubicacion PK
        TEXT codigo_org FK
        TEXT tribuna "grandstand"
        TEXT sector
    }
    TIPO_ENTRADA {
        TEXT codigo_tipo PK "TICKET, SUBSCRIPTION..."
        INTEGER es_cortesia "0 / 1"
    }
    USUARIO {
        INTEGER id_usuario PK "dim_user (0 = sin usuario)"
        TEXT nombre "nuevo"
        TEXT apellido "nuevo"
    }
    ESCANEO {
        TEXT ticket_id PK
        TEXT referencia_compra "purchase_reference"
        TEXT codigo_evento FK
        INTEGER id_ubicacion FK
        TEXT codigo_tipo FK
        INTEGER id_usuario FK
        REAL precio "mean_price"
        TEXT fecha_hora "updated_at"
        TEXT fila "nuevo"
        INTEGER numero_asiento "nuevo"
    }
```

**Qué columna del CSV va a qué tabla**

| Columna del CSV | Tabla.columna |
|---|---|
| `ticket_id` | `ESCANEO.ticket_id` |
| `purchase_reference` | `ESCANEO.referencia_compra` |
| `type` | `TIPO_ENTRADA.codigo_tipo` |
| `grandstand`, `sector` | `UBICACION.tribuna`, `UBICACION.sector` |
| `event_code`, `event_type` | `EVENTO.codigo_evento`, `EVENTO.tipo_evento` |
| `mean_price` | `ESCANEO.precio` |
| `country_name`, `country_code` | `PAIS` |
| `sport_organization_code` | `ORGANIZACION.codigo_org` |
| `dim_user` | `USUARIO.id_usuario` |
| `updated_at` | `ESCANEO.fecha_hora` |

**Datos nuevos que no vienen en el CSV**

| Tabla | Columna nueva | Para qué |
|---|---|---|
| `USUARIO` | `nombre`, `apellido` | Identificar a la persona. En el CSV `dim_user` es solo un número. |
| `ESCANEO` | `fila`, `numero_asiento` | Saber en qué asiento estaba la persona al momento del escaneo. |
| `EVENTO` | `capacidad_total`, `asientos_disponibles` | Conocer el stock de localidades. `asientos_disponibles` se calcula como capacidad menos tickets vigentes. |
| `PAIS` | `descripcion` | Describir el país. |

**Decisiones del modelo**

- La ubicación queda ligada al club porque hay nombres de tribuna que se repiten en clubes distintos.
- `referencia_compra` queda dentro de `ESCANEO`, porque el CSV no trae más datos de la compra.
- Los tipos son los de SQLite (`TEXT`, `INTEGER`, `REAL`). SQLite no tiene booleanos ni fechas, así que se usan `0/1` y texto con formato ISO.

---

## 2. Propuesta (a nivel de idea)

```mermaid
flowchart LR
    A[CSV scanned_tickets] --> B[Apache NiFi<br>ingesta]
    B --> C[(SQLite<br>ticketup.db)]
    C --> D[Apache Superset<br>tableros]
```

### Base de datos: SQLite
- Toda la base es **un único archivo** (`ticketup.db`). No hay que instalar un servidor y alcanza con compartir el archivo.
- Es gratuita, de dominio público, y alcanza de sobra para las 100.000 filas del CSV.
- **Limitaciones:** escribe un proceso a la vez y no maneja usuarios. Si TicketUP pasara a producción, el mismo modelo se puede llevar a PostgreSQL.

### Ingesta: Apache NiFi
Flujo visual, sin programar:

1. **GetFile**: toma el CSV de una carpeta.
2. **ValidateRecord**: separa las filas inválidas, por ejemplo precio negativo, fecha mal formada o `ticket_id` vacío.
3. **PutDatabaseRecord**: inserta las filas en SQLite usando el driver JDBC de SQLite. Primero se cargan las tablas de referencia (país, organización, evento, ubicación, tipo, usuario) y después `ESCANEO`.

### Tableros: Apache Superset
- Gratuito y open source. Se conecta a SQLite.
- Por seguridad, Superset viene con SQLite bloqueado. Hay que habilitarlo en la configuración.
- Ejemplos de tableros:
    - asistencia por evento,
    - recaudación por club y por país,
    - entradas pagas contra cortesías,
    - ocupación por tribuna y sector.
- Alternativa más simple: **Metabase**, que también es gratuito.

<div class="salto"></div>

# TicketUP – Actividad grupal integral

> **Consigna:**
>
> - Diseñar un modelo de base de datos que permita responder: ¿cuál es el stock de localidades disponibles para un evento dado? Dado un código QR, ¿está pago? ¿Puede ingresar a un evento determinado? En una relocalización o cambio de asiento numerado, ¿la posición elegida está disponible?
> - Escribir las consultas SQL que responden esas preguntas, y formular y resolver en SQL 3 o 4 preguntas nuevas.
> - ¿Estas preguntas apalancan decisiones estratégicas u operativas? ¿Son de corto, mediano o largo plazo?

---

## 3. Modelo transaccional (DER)

El CSV `scanned_tickets` solo registra **entradas escaneadas**. No trae la capacidad de los sectores, los pagos ni los asientos, que son los datos que piden las preguntas. Por eso el modelo amplía el de la sección 1 con las entidades que faltan. El diagrama completo está al final de esta sección.

**Datos agregados respecto del CSV**

| Tabla | Datos nuevos | Para qué |
|---|---|---|
| `USUARIO` | nombre, apellido, documento, email, fecha de nacimiento | En el CSV `dim_user` es solo un número. Con estos datos se identifica a la persona y se la valida en la puerta. |
| `TICKET_ESCANEADO` | fila, número de asiento, puerta, resultado | Guarda una copia del asiento al momento del escaneo. Si después hubo relocalización, queda registrado dónde estaba al entrar. |
| `EVENTO` | capacidad total, asientos disponibles | Stock de localidades del evento. Se calculan en la vista `v_stock_evento` (ver decisiones). |
| `PAIS` | descripción, moneda | Los precios del CSV están en pesos colombianos. |
| `EVENTO_SECTOR` | precio y capacidad por sector | Es la base para calcular el stock disponible. |
| `COMPRA` y `PAGO` | montos, medio y estado del pago | Responden "¿está pago?". |
| `ASIENTO` y `RELOCALIZACION` | fila, número e historial de cambios | Responden "¿la posición está disponible?". |
| `TIPO_TICKET` | descripción, `es_cortesia` | Separa las cortesías, que tienen precio 0, de las entradas pagas. |

**Decisiones del modelo**

- **`capacidad_total` y `asientos_disponibles` de `EVENTO` se calculan en la vista `v_stock_evento`**, como capacidad menos tickets vigentes, en lugar de guardarse a mano. Así el dato siempre está al día y no hace falta un trigger que lo mantenga.
- Un ticket ocupa lugar si está `activo` o `usado`. Los tickets `anulado` liberan el lugar.
- **Un índice único** sobre evento y asiento impide vender dos veces el mismo asiento, aunque dos personas lo elijan al mismo tiempo.
- El pago está separado de la compra para admitir varios intentos o pagos parciales. La compra está paga cuando la suma de los pagos aprobados cubre el total.

<div class="salto"></div>

**DER del modelo transaccional**

```mermaid
erDiagram
    PAIS ||--o{ ORGANIZACION : tiene
    PAIS ||--o{ USUARIO : "reside en"
    ORGANIZACION ||--o{ RECINTO : administra
    ORGANIZACION ||--o{ EVENTO : organiza
    RECINTO ||--o{ TRIBUNA : tiene
    TRIBUNA ||--o{ SECTOR : contiene
    SECTOR ||--o{ ASIENTO : contiene
    RECINTO ||--o{ EVENTO : aloja
    EVENTO ||--o{ EVENTO_SECTOR : habilita
    SECTOR ||--o{ EVENTO_SECTOR : "se vende en"
    USUARIO ||--o{ COMPRA : realiza
    COMPRA ||--o{ PAGO : "se paga con"
    COMPRA ||--|{ TICKET : genera
    TIPO_TICKET ||--o{ TICKET : clasifica
    EVENTO ||--o{ TICKET : "es para"
    SECTOR ||--o{ TICKET : ubica
    ASIENTO |o--o{ TICKET : asigna
    TICKET ||--o{ TICKET_ESCANEADO : registra
    TICKET ||--o{ RELOCALIZACION : historial

    PAIS {
        char country_code PK
        string country_name
        string descripcion
        string moneda
    }
    ORGANIZACION {
        string sport_organization_code PK
        string nombre
        char country_code FK
    }
    RECINTO {
        int recinto_id PK
        string nombre
        string ciudad
        int capacidad_total
        string organizacion_code FK
    }
    TRIBUNA {
        int tribuna_id PK
        string grandstand
        int recinto_id FK
    }
    SECTOR {
        int sector_id PK
        string sector
        bool es_numerado
        int tribuna_id FK
    }
    ASIENTO {
        int asiento_id PK
        string fila
        int numero
        int sector_id FK
    }
    EVENTO {
        string event_code PK
        string event_type
        string nombre
        datetime fecha_hora
        int capacidad_total "calculado en vista"
        int asientos_disponibles "calculado en vista"
        string estado "programado, finalizado, suspendido"
        int recinto_id FK
        string organizacion_code FK
    }
    EVENTO_SECTOR {
        string event_code PK
        int sector_id PK
        decimal precio
        int capacidad
    }
    USUARIO {
        int dim_user PK
        string nombre
        string apellido
        string documento
        string email
        date fecha_nacimiento
        char country_code FK
    }
    COMPRA {
        uuid purchase_reference PK
        int dim_user FK
        datetime fecha_compra
        decimal monto_total
        string canal "web, app, boleteria"
    }
    PAGO {
        int pago_id PK
        uuid purchase_reference FK
        decimal monto
        string medio
        string estado "aprobado, rechazado, pendiente"
        datetime fecha_pago
    }
    TIPO_TICKET {
        string type PK
        string descripcion
        bool es_cortesia
    }
    TICKET {
        string ticket_id PK "codigo QR"
        uuid purchase_reference FK
        string type FK
        string event_code FK
        int sector_id FK
        int asiento_id FK "NULL si no es numerado"
        decimal mean_price
        string estado "activo, anulado, usado"
        datetime updated_at
    }
    TICKET_ESCANEADO {
        int escaneo_id PK
        string ticket_id FK
        string fila
        int numero_asiento
        datetime fecha_hora_escaneo
        string puerta
        string resultado "OK, rechazado, duplicado"
    }
    RELOCALIZACION {
        int reloc_id PK
        string ticket_id FK
        int asiento_anterior FK
        int asiento_nuevo FK
        datetime fecha
        string motivo
    }
```

---

## 4. Consultas SQL de las preguntas planteadas

Las consultas están escritas para **PostgreSQL 16**. Los valores de ejemplo (evento, QR, asiento) son parámetros y salen del CSV.

**Vistas de stock** (base de la pregunta 1)

```sql
CREATE VIEW v_stock_sector AS
SELECT es.event_code,
       tr.grandstand,
       s.sector,
       es.capacidad,
       COUNT(tk.ticket_id)                AS vendidas,
       es.capacidad - COUNT(tk.ticket_id) AS disponibles
FROM evento_sector es
JOIN sector  s  ON s.sector_id   = es.sector_id
JOIN tribuna tr ON tr.tribuna_id = s.tribuna_id
LEFT JOIN ticket tk
       ON tk.event_code = es.event_code
      AND tk.sector_id  = es.sector_id
      AND tk.estado IN ('activo', 'usado')
GROUP BY es.event_code, es.sector_id, tr.grandstand, s.sector, es.capacidad;

CREATE VIEW v_stock_evento AS
SELECT event_code,
       SUM(capacidad)   AS capacidad_total,
       SUM(vendidas)    AS vendidas,
       SUM(disponibles) AS asientos_disponibles
FROM v_stock_sector
GROUP BY event_code;
```

### Pregunta 1: ¿Cuál es el stock de localidades disponibles para un evento dado?

```sql
-- Total del evento
SELECT * FROM v_stock_evento
WHERE event_code = 'ALZ_VS_ONC_072024';

-- Detalle por tribuna y sector
SELECT grandstand, sector, capacidad, vendidas, disponibles
FROM v_stock_sector
WHERE event_code = 'ALZ_VS_ONC_072024'
ORDER BY disponibles DESC;
```

### Pregunta 2: Dado un código QR, ¿está pago? ¿Puede ingresar a un evento determinado?

Las cortesías tienen precio 0 y no generan pago, así que se consideran pagas. La consulta siempre devuelve una fila, aunque el QR no exista, junto con el motivo del rechazo.

```sql
WITH param AS (
    SELECT '670003c1815f617f61b192f5'::text AS qr,
           'ALZ_VS_ONC_072024'::text        AS evento_puerta
),
t AS (
    SELECT tk.ticket_id,
           tk.event_code,
           tk.estado,
           e.estado AS estado_evento,
           (tt.es_cortesia
             OR COALESCE((SELECT SUM(pg.monto)
                          FROM pago pg
                          WHERE pg.purchase_reference = tk.purchase_reference
                            AND pg.estado = 'aprobado'), 0) >= c.monto_total
           ) AS esta_pago,
           EXISTS (SELECT 1
                   FROM ticket_escaneado te
                   WHERE te.ticket_id = tk.ticket_id
                     AND te.resultado = 'OK') AS ya_ingreso
    FROM ticket tk
    JOIN compra      c   ON c.purchase_reference = tk.purchase_reference
    JOIN tipo_ticket tt  ON tt.type = tk.type
    JOIN evento      e   ON e.event_code = tk.event_code
    JOIN param       prm ON tk.ticket_id = prm.qr
)
SELECT prm.qr,
       t.esta_pago,
       CASE
           WHEN t.ticket_id IS NULL               THEN 'RECHAZADO: QR inexistente'
           WHEN NOT t.esta_pago                   THEN 'RECHAZADO: no está pago'
           WHEN t.estado = 'anulado'              THEN 'RECHAZADO: ticket anulado'
           WHEN t.event_code <> prm.evento_puerta THEN 'RECHAZADO: ticket de otro evento'
           WHEN t.estado_evento <> 'programado'   THEN 'RECHAZADO: evento no habilitado'
           WHEN t.ya_ingreso                      THEN 'RECHAZADO: ya ingresó'
           ELSE 'PUEDE INGRESAR'
       END AS resultado
FROM param prm
LEFT JOIN t ON t.ticket_id = prm.qr;
```

### Pregunta 3: En una relocalización o cambio de asiento, ¿la posición elegida está disponible?

**a) Consultar una posición puntual**

```sql
SELECT a.asiento_id, tr.grandstand, s.sector, a.fila, a.numero,
       CASE
           WHEN NOT s.es_numerado     THEN 'NO: el sector no es numerado'
           WHEN es.event_code IS NULL THEN 'NO: el sector no se vende en este evento'
           WHEN EXISTS (SELECT 1 FROM ticket tk
                        WHERE tk.event_code = es.event_code
                          AND tk.asiento_id = a.asiento_id
                          AND tk.estado IN ('activo', 'usado'))
                                      THEN 'NO: ocupado'
           ELSE 'SI: disponible'
       END AS disponibilidad
FROM asiento a
JOIN sector  s  ON s.sector_id   = a.sector_id
JOIN tribuna tr ON tr.tribuna_id = s.tribuna_id
LEFT JOIN evento_sector es
       ON es.sector_id  = a.sector_id
      AND es.event_code = 'ALZ_VS_ONC_072024'
WHERE tr.grandstand = 'OCCIDENTAL'
  AND s.sector      = 'SECTOR_5'
  AND a.fila        = 'F'
  AND a.numero      = 12;
```

**b) Listar los asientos libres del sector** para ofrecer alternativas

```sql
SELECT a.fila, a.numero
FROM asiento a
JOIN evento_sector es ON es.sector_id = a.sector_id
WHERE es.event_code = 'ALZ_VS_ONC_072024'
  AND a.sector_id   = 5
  AND NOT EXISTS (SELECT 1 FROM ticket tk
                  WHERE tk.event_code = es.event_code
                    AND tk.asiento_id = a.asiento_id
                    AND tk.estado IN ('activo', 'usado'))
ORDER BY a.fila, a.numero;
```

**c) Hacer el cambio sin que dos personas se queden con el mismo asiento**

```sql
-- Un asiento solo puede tener un ticket vigente por evento
CREATE UNIQUE INDEX ux_asiento_evento
    ON ticket (event_code, asiento_id)
    WHERE asiento_id IS NOT NULL AND estado IN ('activo', 'usado');

BEGIN;
SELECT asiento_id FROM ticket
WHERE ticket_id = '670003c1815f617f61b192f5'
FOR UPDATE;

INSERT INTO relocalizacion (ticket_id, asiento_anterior, asiento_nuevo, fecha, motivo)
SELECT ticket_id, asiento_id, 1234, now(), 'Cambio solicitado por el cliente'
FROM ticket
WHERE ticket_id = '670003c1815f617f61b192f5';

UPDATE ticket
SET asiento_id = 1234, updated_at = now()
WHERE ticket_id = '670003c1815f617f61b192f5';
COMMIT;
```

Si otra persona tomó el asiento un instante antes, el índice único hace fallar el `UPDATE` y toda la transacción se deshace.

---

## 5. Preguntas nuevas

### N1. ¿Qué ocupación y qué tasa de no-show tiene cada sector?

```sql
WITH ingresos AS (
    SELECT DISTINCT ticket_id FROM ticket_escaneado WHERE resultado = 'OK'
)
SELECT tk.event_code, s.sector, es.capacidad,
       COUNT(*)           AS vendidas,
       COUNT(i.ticket_id) AS ingresaron,
       ROUND(100.0 * COUNT(*) / NULLIF(es.capacidad, 0), 1)         AS pct_ocupacion,
       ROUND(100.0 * (COUNT(*) - COUNT(i.ticket_id)) / COUNT(*), 1) AS pct_no_show
FROM ticket tk
JOIN evento_sector es ON es.event_code = tk.event_code
                     AND es.sector_id  = tk.sector_id
JOIN sector s         ON s.sector_id = tk.sector_id
LEFT JOIN ingresos i  ON i.ticket_id = tk.ticket_id
WHERE tk.estado <> 'anulado'
GROUP BY tk.event_code, s.sector_id, s.sector, es.capacidad
ORDER BY pct_no_show DESC;
```

### N2. ¿Cuánto pesan las cortesías y cuánta recaudación se resigna por ellas?

```sql
SELECT tk.event_code,
       COUNT(*)                                     AS tickets,
       COUNT(*) FILTER (WHERE tt.es_cortesia)       AS cortesias,
       ROUND(100.0 * COUNT(*) FILTER (WHERE tt.es_cortesia) / COUNT(*), 1) AS pct_cortesia,
       SUM(tk.mean_price)                           AS recaudado,
       SUM(es.precio) FILTER (WHERE tt.es_cortesia) AS valor_resignado
FROM ticket tk
JOIN tipo_ticket   tt ON tt.type = tk.type
JOIN evento_sector es ON es.event_code = tk.event_code
                     AND es.sector_id  = tk.sector_id
WHERE tk.estado <> 'anulado'
GROUP BY tk.event_code
ORDER BY pct_cortesia DESC;
```

### N3. ¿Con cuánta anticipación se venden las entradas? (curva de venta)

```sql
WITH ventas AS (
    SELECT tk.event_code,
           e.fecha_hora::date - c.fecha_compra::date AS dias_antes,
           COUNT(*) AS tickets
    FROM ticket tk
    JOIN compra c ON c.purchase_reference = tk.purchase_reference
    JOIN evento e ON e.event_code = tk.event_code
    WHERE tk.estado <> 'anulado'
    GROUP BY tk.event_code, dias_antes
)
SELECT v.event_code, v.dias_antes, v.tickets,
       ROUND(100.0 * SUM(v.tickets) OVER (PARTITION BY v.event_code
                                          ORDER BY v.dias_antes DESC)
             / se.capacidad_total, 1) AS pct_vendido_acumulado
FROM ventas v
JOIN v_stock_evento se ON se.event_code = v.event_code
ORDER BY v.event_code, v.dias_antes DESC;
```

### N4. ¿Cuál es el pico de ingreso por puerta? (franjas de 15 minutos)

```sql
SELECT te.puerta,
       date_bin('15 minutes', te.fecha_hora_escaneo, e.fecha_hora) AS franja,
       COUNT(*) AS ingresos
FROM ticket_escaneado te
JOIN ticket tk ON tk.ticket_id = te.ticket_id
JOIN evento e  ON e.event_code = tk.event_code
WHERE tk.event_code = 'ALZ_VS_ONC_072024'
  AND te.resultado  = 'OK'
GROUP BY te.puerta, franja
ORDER BY ingresos DESC;
```

---

## 6. ¿Decisiones estratégicas u operativas? ¿De qué plazo?

| Pregunta | Tipo de decisión | Plazo | Quién la usa y para qué |
|---|---|---|---|
| P1. Stock disponible | Operativa | Corto (tiempo real) | Web, app y ventas: mostrar lugares, cerrar un sector agotado o abrir otro. |
| P2. Validar QR | Operativa | Corto (segundos) | Control de acceso: dejar pasar o no en la puerta. |
| P3. Asiento disponible | Operativa | Corto | Atención al cliente: resolver un cambio en el momento. |
| N4. Pico por puerta | Operativa / táctica | Corto a mediano | Seguridad y logística: cuánto personal y cuántas puertas abrir en el próximo partido. |
| N1. Ocupación y no-show | Táctica | Mediano | Comercial: sobreventa controlada, precios por sector, reasignación de capacidad. |
| N2. Cortesías | Táctica / estratégica | Mediano | Dirección y clubes: política de invitaciones y costo de oportunidad. |
| N3. Curva de venta | Estratégica | Mediano a largo | Marketing: cuándo lanzar preventas, descuentos o precios dinámicos. |

**Conclusión**

Las tres preguntas de la consigna son **operativas y de corto plazo**. Resuelven el día a día del evento y necesitan datos exactos al instante, por eso el modelo es transaccional, con restricciones y vistas. Las preguntas nuevas usan **los mismos datos acumulados en el tiempo** y apoyan decisiones **tácticas y estratégicas** de mediano y largo plazo. El mismo modelo sirve para los dos niveles: primero opera y después alimenta el análisis en el data warehouse.
