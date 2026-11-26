# Inventario de datos activos y límites de verificación
Inventario inicial: 2 de noviembre de 2026. Referencia de perfiles contrastada de nuevo el 8 de noviembre de 2026.

No hay un servidor SQL: la aplicación usa catálogos Python, referencias JSON/CSV, una caché Excel y servicios externos. La ranura es un JSON independiente en LOCALAPPDATA/AsistenteAutoconsumo/ranura_proyecto.json.

| Datos | Uso y estado |
|---|---|
| Barcelona–Datadis 2019–2022 | Fuente activa de los cuatro hábitos. datos/perfiles_barcelona.json contiene 12 meses × 2 tipos de día × 4 franjas de seis horas. No son cuatro viviendas ni hábitos medidos: el código desagrega a horas y aplica modificadores estimados. |
| CSV del usuario | Prioridad para el consumo medido; un periodo parcial requiere extrapolación. |
| REE 2026 | Respaldo cuando no puede leerse Barcelona; se conserva la procedencia real. La caché datos/cache/perfil_ree_2026.xlsx es necesaria para funcionamiento sin descarga. |
| IDAE 2025, tabla 5.52 | Verificados en el PDF oficial los cinco valores medios 1.944, 2.655, 2.926, 3.187 y 3.473 kWh/año. Los suplementos de aire/radiadores son hipótesis del programa. |
| PVGIS | Producción mensual del paso solar y horaria de batería; parámetros de ubicación e instalación. No son mediciones de la vivienda. |
| Open-Meteo | Histórico meteorológico y extremos térmicos para comprobaciones del diseño; es reanálisis, no un sensor del tejado. |
| Catálogos de paneles/inversores/baterías | datos/modulos_fv.py, inversores.py y baterias.py. Se conservan sus fichas. No se han recertificado aquí todos los números de cada ficha. |
| Octopus | Valores fijados en datos/tarifas.py, fecha de referencia 27/10/2026. La web devolvió 403 en esta revisión: no se certifica vigencia a 02/11/2026. No se han cambiado los importes sin evidencia. |
| Precios de equipos y auxiliares | core/precios_mercado.py; mezcla referencias concretas e hipótesis. Consultar REVISION_PRECIOS_Y_BATERIAS.md. No son precios en tiempo real. |
| Nominatim/OpenStreetMap | Geocodificación y mapa, no base de consumo. |
| PVGIS demo Madrid | datos/cache/pvgis_demo_madrid_10kwp.json: solo demostración/pruebas, no respaldo automático para otra ubicación. |

## Qué se comprobó

Sintaxis del código, lectura de la referencia local, años 2019–2022 declarados, matriz válida, series no negativas, conservación del consumo anual y calendarios normal/bisiesto. Pasan cinco pruebas de perfiles y seis de estimación del hogar. El IDAE se contrastó con el documento oficial.

El 8 de noviembre se han descargado y reagregado los cuatro CSV originales de
Barcelona–Datadis de la copia del Laboratorio de Datos de datos.gob.es, mediante
`scripts/preparar_perfiles_barcelona.py`. La referencia local regenerada conserva
los hashes SHA-256 y comprueba años completos, 42 códigos postales, franjas,
duplicados y valores válidos. Se han superado siete pruebas de perfiles y vista
anual. La fuente mide agregados residenciales: los cuatro hábitos siguen siendo
escenarios estimados, no categorías medidas de esa fuente. La nueva línea anual
y sus porcentajes horarios usan la misma serie que la simulación de batería.
Detalles y fuentes adicionales revisadas en `datos/REFERENCIA_PERFILES_BARCELONA.md`.

## Limpieza

Retirados 28 archivos sin uso operativo: implementación y datos históricos de GoiEner, script y documentación asociados, vistas previas, extracciones temporales y fuente raster del icono. Copia recuperable: mantenimiento/retirados_2026-11-02.zip, no incluida en el ejecutable.

Se actualizaron las pruebas existentes para comprobar Barcelona, se retiró GoiEner de los recursos del EXE y se eliminó del spec una referencia a un archivo de versión temporal del equipo. Se preservan CSV/resumen de Barcelona y su script para la trazabilidad del TFG, la caché REE, iconos finales, catálogos, demo y pruebas. La ranura y los documentos personales no se modifican.

## Referencias

- IDAE: https://www.idae.es/sites/default/files/estudios_informes_y_estadisticas/20250911_Estudio_CONSUMO_y_GASTO_ENERGETICO_HOGARES_espanoles.pdf
- Barcelona y metodología del editor: https://datos.gob.es/es/conocimiento/analisis-predictivo-del-consumo-electrico-en-la-ciudad-de-barcelona
- Origen CSV y metodología concreta: datos/REFERENCIA_PERFILES_BARCELONA.md
- Estimación del hogar: datos/REFERENCIA_ESTIMACION_HOGAR.md

## Luz diurna y entorno de batería (6 de noviembre de 2026)

`core/sol_local.py` consulta Open-Meteo Archive: amanecer, atardecer y temperaturas
diarias mínimas/máximas de ERA5-Land. Se utiliza el último año natural completo
disponible anterior al actual (2025 en esta revisión), o el año del perfil si es
anterior. Se solicitan marcas Unix y se convierten con la zona horaria devuelta
para respetar el horario de verano. Fuente: https://open-meteo.com/en/docs/historical-weather-api

El consumo con y sin luz se obtiene cruzando cada mes/día del perfil con el
calendario solar de referencia; se supone consumo uniforme dentro de cada hora
para repartir los minutos parciales de amanecer/ocaso. Esta clasificación es
explicativa. No sustituye la producción horaria de PVGIS ni altera su balance:
autoconsumo directo = mínimo entre producción y consumo de cada hora;
excedente = producción restante después de atender la casa.

El catálogo ya usa ion litio LiFePO4. Huawei S1 publica −20 a 55 °C (IP66);
BYD HVS publica −10 a 50 °C (IP55) y reducción de carga entre −10 y 5 °C.
Los enlaces de manual se guardan en `datos/baterias.py`. Se recomienda estudiar
un emplazamiento técnico ventilado y protegido del sol directo conforme al
manual. Los extremos exteriores del año no representan la temperatura interior.
No se ha añadido una curva térmica inventada al ahorro, degradación o retorno;
siguen pendientes los datos del emplazamiento real y curvas del fabricante.

Verificación: consulta real con 365 días de 2025 en 43.45968, −3.83160;
conservación del consumo al dividir luz/oscuridad, minutos parciales y año
bisiesto; siete pruebas existentes del análisis y presupuesto superadas.

Respaldo del calendario: si falla Open-Meteo se consulta Sunrise-Sunset.org v2
en una petición anual. Se verificó en vivo la respuesta de 365 días de 2025.
Su enlace aparece junto a los datos cuando se utiliza. Fuente:
https://sunrise-sunset.org/api. Esta API es astronómica y no aporta temperatura;
el programa deja ese dato vacío. La consulta meteorológica se realiza después
de presentar el balance energético y no impide consultar ninguno de los pasos.
Las opciones funcionan como pestañas: pulsar la activa ya no cierra el análisis.

El resumen de baterías usa el consumo guardado en el paso 2 y la estrategia
confirmada en el paso 3. Si está guardada `produccion_anual_kwh`, se escala el
reparto horario PVGIS a ese total y después se aplica el límite AC del inversor.
Por tanto, un recorte puede reducir el total realmente aprovechable respecto
a la estimación anual del dimensionado. El primer paso muestra entradas,
cobertura directa y conclusión. El segundo solo ofrece equipos que cumplen
el criterio económico; si ninguno lo cumple, no presenta modelos ni añade
una batería al presupuesto. Continuar sin batería no significa que los paneles
cubran toda la demanda: se mantiene visible la compra restante a la red.

## Consumo anual conocido y hogar (6 de noviembre de 2026)

Al guardar el hogar junto a un consumo manual, el total anual conocido se
conserva. Se calcula la estimación por personas y climatización, y se multiplican
sus componentes por `consumo anual guardado / estimación anual del hogar`.
La base sigue el perfil elegido; el aire y los radiadores se reparten con los
pesos estacionales ya documentados. No se hace una media ni se suman dos
consumos. La estimación original se conserva para comparar; solo su distribución
calibrada alimenta las gráficas, las baterías y la factura modelada.

Ejemplo actualizado: 4.000 kWh/año conocidos y una estimación del hogar de
5.896 kWh/año (3 personas, aire habitual y radiadores ocasionales) dan un factor
4.000/5.896. Las proporciones de hogar, aire y radiadores cambian
el calendario de consumo, pero su suma sigue siendo exactamente 4.000 kWh/año.
El gasto de climatización del presupuesto aplica la misma proporción al consumo
manual y se presenta como parte del gasto anual, no como otra inversión.
Un perfil CSV medido conserva sus valores horarios; esta redistribución solo
se aplica al elegir un perfil estimado. Guardar o borrar el hogar invalida batería
y balance, conservando el dimensionado si el total anual no ha cambiado.

Esta calibración personaliza el reparto, pero no certifica una mejora de precisión:
el uso ocasional/habitual y la estacionalidad siguen siendo hipótesis del programa.

Desde el 7 de noviembre de 2026, la referencia de climatización para dos
ocupantes se multiplica por `personas / 2`. Es un escenario orientativo de
ocupación propio del programa, no un coeficiente IDAE. El total visible solo
incluye los equipos activados. Los cálculos de perfiles y gasto de climatización
usan el mismo modelo, y se invalidan resultados de versiones anteriores.

## Propuesta compacta de almacenamiento (8 de noviembre de 2026)

«¿Necesitas batería?» muestra una sola propuesta entre las capacidades
compatibles ya simuladas. La tarjeta distingue capacidad útil (kWh disponibles
a la vez) de energía entregada durante el año (kWh/año), con el modelo exacto,
un motivo breve y enlace a su ficha oficial. Se ha retirado de este primer paso
la comparación de compra a red; el motor sigue calculándola para la economía.

La referencia destacada coincide con la recomendación económica cuando existe.
En caso contrario se usa la menor relación coste de equipo / energía anual
entregada, con preferencia por menor capacidad en empate. Es una comparación
entre las opciones discretas del catálogo, no una capacidad óptima universal
ni una recomendación de compra si el filtro económico no se cumple. La propuesta
no cambia por sí sola el presupuesto. Sin una elección del usuario, el segundo
paso evalúa el mismo equipo que la tarjeta, y conserva la explicación económica
y las opciones que superan el criterio existente. Si no hay equipo compatible
o energía aprovechable, se informa sin inventar una batería recomendada.

La presentación del segundo paso se ha simplificado después: una sola tarjeta
con el modelo evaluado, capacidad útil y años de amortización simple. Se han
retirado de esa vista el reparto del excedente, las compras a red, los máximos
diarios de carga y el umbral de aumento del consumo. El motor conserva sus
balances horarios y el cálculo del ahorro. Si no hay ahorro positivo se indica
que no hay recuperación estimada; el importe considerado sigue siendo solo el
equipo, sin montaje ni IVA. La ficha oficial y la elección del equipo cuando
supera el criterio económico permanecen disponibles.
