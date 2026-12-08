# TicketUP SA — Script 51: fidelización de clientes 2024

## Objetivo académico

Responder al requisito del TP final: **Top 10 de compradores por equipo y Top 10 a nivel ticketera**, considerando **cantidad de tickets comprados y monto invertido en ARS**.

**No son ventas históricas reales.** Se usan los escenarios de prueba y los registros comerciales aprobados de 2024. Los compradores se identifican con `compra.dim_user` (identificadores seudónimos). No se usa `registro_acceso.asistente_dim_user`, que representa al asistente y puede ser distinto del comprador.

## Modelo y reglas

- Compras aprobadas (`compra.estado_compra = 'APROBADA'`) realizadas en 2024, moneda `ARS`, correspondientes a eventos celebrados en 2024. Se mantiene el mismo universo de transacciones de los scripts 46–48.
- **Cantidad de tickets:** recuento de `detalle_compra.ticket_id` por comprador. **Gasto:** suma de `detalle_compra.importe_pagado` por ticket. No usar `ticket.mean_price` ni multiplicar totales de la compra.
- **Top 10 general:** compradores ordenados por cantidad de tickets descendente; desempate por monto invertido, luego identificador.
- **Top 10 por equipo:** compradores con afiliación declarada o simulada (`usuario_equipo`) y sus compras durante 2024. **No significa que esos tickets correspondan necesariamente a partidos de ese equipo.** Un comprador con dos afinidades puede aparecer en dos rankings; los totales por equipo **no se suman** entre sí.
- Si lo solicitado por la cátedra fuera exclusivamente *entradas a eventos en los que participa cada equipo*, deberíamos crear una variante que cruce `equipo_evento`, tras auditar la cobertura de sus relaciones. No atribuir compras sin evidencia.
- Este ranking es un indicador **proxy de fidelización comercial**, no una demostración de lealtad emocional o recurrencia de varios años.

## Orden de ejecución en Supabase SQL Editor

| Bloque | Archivo | Tipo | Qué comprobar |
|---|---|---|---|
| **B1** | `51_B1_auditar_fuentes_fidelizacion_2024.sql` | Solo lectura | Esquema; universo 2024; afinidades; ausencia de tickets duplicados |
| **B2** | `51_B2_rankings_fidelizacion_2024.sql` | Solo lectura | Top 10 general y por equipo; discutir su sentido de negocio |
| **B3** | `51_B3_crear_vistas_fidelizacion_2024.sql` | DDL | Crear tres vistas analíticas, sin modificar tablas de origen |
| **B4** | `51_B4_validar_vistas_fidelizacion_2024.sql` | Solo lectura | Conciliar vistas, rankings y duplicados |
| **B5** | `51_B5_permisos_dashboard_fidelizacion_2024.sql` | GRANT + lectura | Permisos `SELECT` y prohibición de escritura en las tres vistas |

### Instrucciones prácticas

1. Empezar por **B1.1**, en una pestaña SQL llamada `51_B1_auditar_fuentes_fidelizacion_2024`.
2. **Ejecutar B1.1–B1.5 como consultas independientes**, seleccionando un solo `SELECT` a la vez: Supabase normalmente muestra solo el último conjunto de resultados si se ejecuta todo junto.
3. **Detenerse después de B1.2** y comparar con el universo de ventas aprobado previamente. Valores de referencia del estado anterior: **39 compras, 244 tickets, ARS 9.900.000 y 9 eventos**. Si difieren, investigar antes de crear vistas.
4. B1.3 y B1.4 muestran si los compradores de las transacciones tienen equipo de afinidad registrado. **No hay un Top 10 correcto predefinido hasta validar los datos**.
5. B1.5 debería devolver **cero filas**; si hay filas, revisar antes de seguir.
6. Ejecutar B2.1 y B2.2 por separado y validar que los rankings tienen sentido; los dos responden preguntas diferentes.
7. Solo entonces ejecutar B3 completo. Mensaje normal: `Success. No rows returned`.
8. Ejecutar B4.1–B4.5 individualmente, verificar 39/244/9.900.000/9 y consistencia.
9. Ejecutar B5 completo y verificar que cada una de las 3 filas de permisos sea `true, true, false, false, false`.
10. Después de B5, se pueden usar `ticketup_bi.vw_fidelizacion_top10_global_2024` y `ticketup_bi.vw_fidelizacion_top10_equipo_2024` en Data Studio mediante consultas personalizadas, **sin crear extractos por defecto**.

## Conexión futura a Data Studio (no realizar antes de B5)

**Top 10 global:**

```sql
SELECT *
FROM ticketup_bi.vw_fidelizacion_top10_global_2024
```

**Top 10 por equipo:**

```sql
SELECT *
FROM ticketup_bi.vw_fidelizacion_top10_equipo_2024
```

Se recomienda presentar estos rankings como tablas con `posicion`, `comprador_dim_user`, `tickets_comprados` y `monto_invertido_ars`, y agregar el filtro `equipo_id` o `nombre_equipo` solo al ranking por equipo. **No confundir equipo de afinidad con `entidad_deportiva`.**

## Advertencias para el informe final

- Los totales de ventas de 2024 se basan en compra aprobada y evento con fecha en 2024; no equivalen a los hechos mensuales de **objetivos comerciales simulados de enero–marzo de 2025**.
- No sumar los montos del Top 10 por equipo para obtener la facturación total. Las afinidades pueden superponerse y el Top 10 omite compradores fuera del ranking.
- El usuario de consulta `ticketup_dashboard_ro` recibe permisos solo de lectura sobre las nuevas vistas, respetando el esquema de seguridad ya utilizado.

**Estado del paquete:** consultas redactadas a partir del diccionario V4 y las relaciones validadas en la conversación. Deben ejecutarse y conciliarse en Supabase; el paquete no presupone acceso directo a la base ni inventa resultados de fidelización.
