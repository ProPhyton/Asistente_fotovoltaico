# Estimación breve del consumo del hogar

La cápsula independiente de estimación del paso 2 se aplica solo mediante **Guardar**. No
sustituye automáticamente un consumo manual ni un CSV. No modifica el tejado.
El botón **Eliminar** reinicia el formulario y borra el consumo aplicado solo si
procede del estimador; conserva un consumo manual o CSV que esté activo.
El número de personas corresponde al conjunto de habitantes de la vivienda.
Los ajustes de aire en verano y radiadores en invierno parten de una referencia
para dos ocupantes. El escenario de ocupación multiplica esos consumos por
`personas / 2`: al aumentar el contador aumenta la climatización estimada.
Es una hipótesis explícita del programa solicitada para este escenario, no un
coeficiente publicado por IDAE ni un cálculo basado en superficie o aislamiento.

Referencia: [IDAE, Estudio de consumo y gasto energético de los hogares españoles,
septiembre de 2025](https://www.idae.es/sites/default/files/estudios_informes_y_estadisticas/20250911_Estudio_CONSUMO_y_GASTO_ENERGETICO_HOGARES_espanoles.pdf),
tabla 5.52, página impresa 103. Se utilizan sus medias por número de ocupantes:
1: 1.944; 2: 2.655; 3: 2.926; 4: 3.187; 5 o más: 3.473 kWh/año.

La muestra excluye hogares que declaran calefacción o ACS eléctricas. No es una
predicción individual ni una base garantizada sin aire acondicionado; ese uso
puede estar incluido en la media. Los ajustes siguientes son hipótesis adicionales
del programa, no cifras ni coeficientes publicados por el IDAE.

## Hipótesis de climatización

Valores de referencia para **dos personas**, antes de aplicar `personas / 2`:

- Aire ocasional: equipo equivalente de 1 kW × 3 h/día × 60 días = 180 kWh/año.
- Aire habitual: 1 kW × 6 h/día × 90 días = 540 kWh/año.
- Calefacción ocasional: 4 kW térmicos × 4 h/día × 90 días = 1.440 kWh/año.
- Calefacción habitual: 4 kW térmicos × 8 h/día × 120 días = 3.840 kWh/año.
- Radiadores: conversión térmica/eléctrica de 1.

Son equipos equivalentes para una aproximación breve: no se deducen necesidades
térmicas a partir de superficie, aislamiento, clima ni una ficha de aparato.
No se añaden ACS eléctrica ni vehículo eléctrico. Cuando existen estos usos o se
necesita precisión, se recomienda consumo de facturas o CSV.

Ejemplo con ambos equipos habituales: dos personas = 540 + 3.840 = 4.380
kWh/año de climatización; tres personas = 810 + 5.760 = 6.570 kWh/año. Esta
cápsula no incluye la base IDAE de otros usos del hogar. Si hay un consumo
anual manual guardado, sigue conservándose y las proporciones estimadas se
calibran a ese total; no se añade otra vez la climatización.

El ajuste de frío se distribuye en junio-septiembre (20/30/30/20 %) y el de calor
en enero, febrero, marzo, noviembre y diciembre (28/22/12/12/26 %). Dentro de cada
mes se mantiene el hábito elegido. El reparto es supuesto para España; no es una
curva horaria medida de un aire acondicionado o una calefacción. Las gráficas y el
análisis de batería utilizan la misma serie y conservan el total anual estimado.

