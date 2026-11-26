# Referencia activa: Barcelona–Datadis 2019–2022

Los cuatro perfiles estimados usan el consumo **residencial agregado** de Barcelona de 2019 a 2022. Los CSV se pueden consultar y descargar en la [copia del Laboratorio de Datos de datos.gob.es](https://github.com/datosgobes/Laboratorio-de-Datos/tree/main/Visualizaciones/An%C3%A1lisis_predictivo_consumo_BCN/Datos_origen). El [artículo de datos.gob.es](https://datos.gob.es/es/conocimiento/analisis-predictivo-del-consumo-electrico-en-la-ciudad-de-barcelona) explica el origen y el análisis. La fuente original es el Ayuntamiento de Barcelona, con datos de Datadis.

El programa incorpora `perfiles_barcelona.json` y `perfiles_barcelona_resumen_2019_2022.csv`. Estos archivos guardan **pesos normalizados**, no los CSV originales ni el consumo de una vivienda concreta. Permiten abrir la aplicación y ver las gráficas sin conexión. El script `scripts/preparar_perfiles_barcelona.py` reproduce el tratamiento desde los cuatro CSV públicos.

## Preparación de la referencia

Se filtra el sector «Residencial» y se suman los códigos postales de cada fecha y franja. Los cuatro años contienen 365, 366, 365 y 365 días respectivamente. Se descarta «No consta», que representa menos del 0,1 % anual. Cada año se normaliza por su consumo total; después se promedian con **igual peso** los años por mes, tipo de día y franja de seis horas. La referencia incluye el periodo de pandemia de 2020 y 2021.

## Cómo se forman las gráficas

La fuente publica franjas de **seis horas**, no lecturas horarias por vivienda. El programa reparte cada franja entre seis horas y aplica un ajuste distinto para actividad diurna, consumo al volver del trabajo, turnos y teletrabajo. Esos cuatro hábitos son **escenarios estimados del programa**; Datadis no etiqueta esos perfiles. La curva se ajusta al consumo anual facilitado por el usuario.

«Día medio» muestra el promedio horario del mes elegido. «12 meses» muestra la suma de cada mes de la misma curva anual. La simulación de batería usa esa curva. Si el usuario carga un CSV propio, se usan sus lecturas y estos escenarios no intervienen. El año de la gráfica es el calendario de simulación; los años de procedencia de la referencia son 2019–2022.

## Contraste y presentación anual — 8 de noviembre de 2026

Se han vuelto a descargar los **cuatro CSV originales** desde la copia del
Laboratorio de Datos de datos.gob.es y se ha regenerado la referencia local.
Se comprobó la cobertura de 365/366 días, 42 códigos postales, cuatro franjas,
ausencia de duplicados y valores válidos. El JSON conserva el SHA-256 de cada
CSV para identificar exactamente los archivos procesados.

No se han encontrado en las fuentes revisadas cuatro series medidas que
correspondan a los cuatro nombres de la interfaz. Barcelona–Datadis publica
agregados residenciales. El [IDAE, SPAHOUSEC III, publicado en enero de 2026](https://www.idae.es/sites/default/files/documentos/publicaciones_idae/20260123_SPAHOUSEC_III.pdf)
describe mediciones de octubre de 2021 a septiembre de 2022 por usos, tipo de
vivienda y zona climática; no proporciona en ese documento estas cuatro curvas
de ocupación. Por ello no se atribuyen al IDAE los modificadores del programa.
Se mantiene la referencia plurianual española existente, y la etiqueta visible
«Datos + estimación» diferencia mediciones de hipótesis.

La vista anual utiliza ahora una **línea con doce puntos**, valores en kWh/mes,
relleno suave y una media mensual discontinua. Resume el consumo anual,
la media mensual y el mes de mayor consumo. Los porcentajes de madrugada
(00–07), día (08–17) y tarde-noche (18–23) se suman de las horas del perfil
activo, no son porcentajes asignados en el dibujo. Son franjas fijas, no horas
astronómicas de luz solar. Cambiar el formato no modifica la simulación.

Los totales mensuales pueden parecerse con el mismo consumo anual porque los
hábitos cambian principalmente **cuándo** se consume. No se añaden oscilaciones
mensuales artificiales para diferenciar curvas. La climatización seleccionada
mantiene su ajuste estacional, identificado como hipótesis del programa.
