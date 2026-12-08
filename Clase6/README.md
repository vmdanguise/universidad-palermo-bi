# TicketUP – TP Final (Clase 6)

```
Clase6/
├─ docs/
│  ├─ 01_Informe_TP_Final.md        Informe final (Partes 1 y 4): modelos, justificaciones, respuestas
│  ├─ 02_Investigacion_Power_BI.md  Parte 2: investigación tecnológica
│  ├─ 03_Guia_Power_BI.md           P5: conexión, modelo, medidas DAX, dashboards, OLAP
│  └─ 04_Guion_Presentacion.md      Parte 3: guion de la presentación
├─ sql/
│  ├─ 01_ddl_oltp.sql               Modelo operacional (21 tablas)
│  ├─ 02_datos_prueba_oltp.sql      INSERTs de prueba (generado)
│  ├─ 03_vistas_oltp.sql            Stock, estado de pago, validar QR, asientos libres
│  ├─ 04_consultas_oltp.sql         Consultas operativas + 4 preguntas nuevas
│  ├─ 05_ddl_dw.sql                 Data warehouse (constelación: 9 dims, 4 hechos)
│  ├─ 06_etl_oltp_a_dw.sql          ETL + reconciliación
│  ├─ 07_consultas_dw.sql           Preguntas analíticas, KPIs de objetivos, OLAP
│  └─ 08_vistas_bi.sql              Vistas planas para la herramienta BI
├─ python/
│  ├─ generar_datos_prueba.py       Genera 02_datos_prueba_oltp.sql (semilla fija)
│  ├─ ejecutar_todo.py              Recrea todo y guarda resultados/
│  ├─ generar_diccionario.py        Genera ../Clase5/diccionario_datos.html desde el catálogo de PG
│  └─ ejecutar_sql.py               Ejecuta scripts sueltos
└─ resultados/                      Salidas reales de cada script
```

El diccionario de datos está en `../Clase5/diccionario_datos.html`.

Para ejecutar todo:

```powershell
pip install psycopg[binary] pgserver
python python\ejecutar_todo.py            # o:  python python\ejecutar_todo.py "<uri postgres>"
```
