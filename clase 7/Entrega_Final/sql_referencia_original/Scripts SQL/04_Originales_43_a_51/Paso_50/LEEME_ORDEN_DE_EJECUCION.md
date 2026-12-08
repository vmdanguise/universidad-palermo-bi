# TicketUP SA — Script 50: análisis mensual de eventos y asistencia (2024)

**Objetivo académico:** responder qué mes concentró más eventos organizados y documentar la asistencia media mensual/anual, manteniendo separado el universo de eventos de los registros de acceso.

## Orden de ejecución en Supabase → SQL Editor

1. **50_B1_validar_eventos_por_mes_2024.sql**: consulta mensual de eventos organizados. Solo lectura. Revisar que la suma sea **15** (referencia de auditoría previa); no asumir de antemano qué mes tuvo más eventos.
2. **50_B2_validar_asistencia_por_mes_2024.sql**: asistencia por mes, por evento con acceso registrado. Solo lectura. Revisar contra los totales anuales ya confirmados.
3. **50_B3_crear_vista_actividad_mensual_2024.sql**: `CREATE OR REPLACE VIEW ticketup_bi.vw_actividad_mensual_2024`. Ejecutar **solo si B1 y B2 coinciden con los datos esperados**; no modifica registros fuente.
4. **50_B4_validar_vista_y_promedios_2024.sql**: ejecutar **B4.1 y B4.2 como consultas separadas** para ver resultados independientes. Validar vista y promedios.
5. **50_B5_permisos_lectura_dashboard_2024.sql**: autoriza lectura al rol `ticketup_dashboard_ro` y comprueba privilegios. Ejecutar al final.

**No ejecutar todos los archivos a la vez.** El paso B3 crea/reemplaza una vista y B5 concede permisos; los demás pasos son solo lectura.

## Referencias previas para conciliar

- Eventos de 2024 con fecha de origen `SIMULADO`: **15**.
- Eventos con ventas: **9** (otro universo; no sumarlos ni confundirlos).
- Eventos con registros de acceso: **6**.
- Intentos de acceso: **20**; permitidos: **19**; denegados: **1**.
- Asistentes únicos permitidos a nivel anual: **11**.
- Promedio de ingresos permitidos por evento **con registros de acceso** (19 / 6): **3,17**.
- Promedio mensual de ingresos permitidos distribuido en **12 meses calendario** (19 / 12): **1,58**.

### Interpretación importante

- **Evento organizado**: evento con fecha 2024 y `origen_fecha = 'SIMULADO'`.
- **Evento con accesos**: al menos un registro de acceso simulado asociado a un evento organizado de 2024.
- **Asistentes únicos mensuales**: `COUNT(DISTINCT asistente_dim_user)` entre los accesos permitidos del mes. **No sumarlos** para hallar los 11 asistentes únicos anuales.
- **Mes sin accesos registrados**: el indicador de asistencia queda **NULL** (sin observación); no se presenta engañosamente como cero asistentes.
- **Dos promedios distintos**: la media por evento con registro (3,17) y el promedio de ingresos por mes calendario (1,58) contestan preguntas diferentes. Evitar presentarlos con el mismo título.
- Los datos son **simulados con fines académicos**, no inferencias de asistentes reales a partir del CSV original.

## Vista para Data Studio

Una vez validado B4 y ejecutado B5, podrá conectarse mediante consulta personalizada:

```sql
SELECT * FROM ticketup_bi.vw_actividad_mensual_2024
```

La vista entrega 12 filas (enero a diciembre), `nombre_mes`, `numero_mes`, `eventos_organizados`, `eventos_con_accesos`, `ingresos_permitidos`, `asistentes_unicos_mes` y `promedio_ingresos_por_evento_con_accesos`, entre otros. En un gráfico mensual ordene por `numero_mes`; use **eventos_organizados** para la pregunta de organización y los campos de asistencia solo cuando haya datos registrados.

## Precauciones

- Las consultas se construyeron con los nombres de columnas confirmados en los scripts anteriores (`ticketup.evento`, `ticketup.registro_acceso`, `ticketup_bi.vw_asistencia_2024`). Si B1 o B2 produce una diferencia o un error de esquema, **detenerse y revisar antes de B3**.
- El `CREATE OR REPLACE VIEW` modificará una vista con ese nombre si ya existe. Revisar antes de ejecutarlo si hubiera una versión anterior con dependencias.
- Para proteger la capacidad de conexiones de Supabase, agregar nuevas visualizaciones en Data Studio una por vez; no se necesita extraer fuentes que están funcionando correctamente.
