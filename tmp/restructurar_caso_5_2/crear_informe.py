from pathlib import Path

# Se conserva el estilo y la representación de ecuaciones ya comprobados en Word.
base = Path(__file__).resolve().parents[1] / 'informe_sin_bateria_7p/crear_informe.py'
prefix = base.read_text(encoding='utf-8').split("title('5.3 Introducción", 1)[0]
prefix = prefix.replace("'informe_sin_bateria'", "'informe_caso_sin_bateria_5_2'")
prefix = prefix.replace("Caso_sin_bateria_una_pagina_por_apartado.docx", "Instalacion_sin_bateria_apartados_5_2_1_a_5_2_7.docx")
prefix = prefix.replace('Apartados 5.3 a 5.9 del informe del TFG', 'Caso sin batería del TFG apartados 5.2.1 a 5.2.7')
exec(compile(prefix, str(base), 'exec'))

MODULO = 'https://static.csisolar.com/wp-content/uploads/2020/06/18133454/Canadian_Solar-Datasheet-HiKu5_CS3Y-MS_EN.pdf'
INVERSOR = 'https://www.fronius.com/en-gb/uk/solar-energy/installers-partners/technical-data/all-products/inverters/fronius-symo-gen24-plus/fronius-symo-gen24-3-0-plus'
PVGIS = 'https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/redoc'

title('5.2.1 Definición del caso y tratamiento de los datos', True)
p('Se estudia una instalación fotovoltaica conectada a la red para una vivienda situada en Santander, con coordenadas aproximadas 43,467034° de latitud y −3,798927° de longitud. Se adopta la estrategia de adecuación al consumo anual y se evalúa la alternativa de almacenamiento antes de mantener la configuración final sin batería.')
table(['Dato de partida', 'Valor adoptado'], [
    ('Superficie medida de la cubierta', '87,61 m²'),
    ('Ancho y longitud para el encaje', '5,80 m y 15,13 m'),
    ('Consumo eléctrico anual', '2.650 kWh/año'),
    ('Potencia de la consulta inicial de PVGIS', '4,00 kWp'),
    ('Producción de referencia de PVGIS', '4.878 kWh/año'),
    ('Inclinación, azimut y pérdidas del sistema', '33,47°; 0° sur; 14 %'),
    ('Perfil de utilización de la vivienda', 'Mayor consumo al volver del trabajo')
], [10.4, 6.79])
p('La superficie se obtiene a partir de los cuatro vértices marcados en el mapa. El ancho y la longitud son dimensiones aproximadas para el encaje de módulos; su producto no tiene por qué reproducir exactamente el área del polígono. La medición sirve para una primera estimación y debe comprobarse sobre la cubierta real.')
h('Obtención del perfil horario')
p('El consumo anual se introduce manualmente. Se consideran tres ocupantes, radiadores eléctricos de uso ocasional y ausencia de aire acondicionado. Estos datos y el hábito seleccionado modifican el reparto temporal, conservando los 2.650 kWh/año; el consumo estimado de calefacción no se vuelve a añadir al total declarado.')
p('La distribución parte de una referencia residencial agregada de Barcelona–Datadis de 2019–2022, organizada originalmente en franjas de seis horas. Se aplican los pesos del mes y del tipo de día, una desagregación horaria y los modificadores del programa. Se obtiene así un perfil estimado, distinto de una curva medida por el contador de la vivienda.')
eq(sub('N','horas'), ' = 365 × 24 = 8.760 ;   ', sub('C','h'), ' = 2.650 · ', sub('w','h'))
p('El análisis utiliza un año no bisiesto con intervalos de una hora. Ch representa la energía consumida en el intervalo h, en kWh; wh es su peso normalizado, y la suma de los 8.760 pesos es uno. Por tanto, la suma de los consumos horarios conserva el consumo anual.')
p('La generación horaria se obtiene de PVGIS, con la fuente de radiación SARAH-3 y los parámetros del emplazamiento, y se ajusta a la producción anual seleccionada. Open-Meteo aporta información meteorológica complementaria; la estimación de energía fotovoltaica procede de PVGIS. Ambas curvas se comparan sobre el mismo calendario.')
source('datos.gob.es (s. f.), Análisis predictivo del consumo eléctrico en Barcelona', 'https://datos.gob.es/es/conocimiento/analisis-predictivo-del-consumo-electrico-en-la-ciudad-de-barcelona')
source('Comisión Europea, JRC (s. f.), servicio API de PVGIS v6', PVGIS)

title('5.2.2 Selección de módulos y dimensionamiento')
p('Se selecciona el módulo Canadian Solar CS3Y-500MS, de 500 Wp y dimensiones de 2,252 × 1,048 m. Primero se comprueba su encaje en la cubierta y después se calcula el número necesario para aproximar la generación al consumo anual.')
h('Capacidad geométrica del tejado')
p('Para una dimensión disponible D, una dimensión de módulo d y una separación s = 0,0065 m, se utiliza la expresión siguiente. El redondeo se realiza siempre hacia abajo, ya que solo pueden instalarse módulos completos:')
eq('N = ', delim('⌊','⌋',frac('D + s', 'd + s')))
p('La expresión procede de N·d + (N − 1)·s ≤ D: entre N módulos existen N − 1 separaciones. En posición horizontal se utiliza el largo del módulo para el ancho del tejado; en posición vertical se intercambian las dimensiones.')
table(['Disposición y dirección', 'Cociente y número entero'], [
    ('Horizontal, a lo ancho', '(5,80 + 0,0065)/(2,252 + 0,0065) = 2,571 → 2'),
    ('Horizontal, a lo largo', '(15,13 + 0,0065)/(1,048 + 0,0065) = 14,354 → 14'),
    ('Vertical, a lo ancho', '(5,80 + 0,0065)/(1,048 + 0,0065) = 5,506 → 5'),
    ('Vertical, a lo largo', '(15,13 + 0,0065)/(2,252 + 0,0065) = 6,702 → 6')
], [6.1, 11.09])
p('Se obtienen 28 módulos en horizontal y 30 en vertical. Se adopta treinta como máximo geométrico, sin descontar obstáculos, retranqueos ni accesos. La separación es una hipótesis del programa y debe contrastarse con las instrucciones de montaje.')
h('Número necesario para cubrir el consumo anual')
p('La producción específica Y se obtiene dividiendo la producción de referencia entre la potencia utilizada en la consulta de PVGIS. Cada módulo aporta 0,50 kWp:')
eq('Y = ',frac('4.878','4'),' = 1.219,50 kWh/(kWp·año)')
eq(sub('E','módulo'),' = 1.219,50 × 0,50 = 609,75 kWh/año')
eq(sub('N','necesario'),' = ',delim('⌈','⌉',frac('2.650','609,75')),' = ',delim('⌈','⌉','4,346'),' = 5 módulos')
p('Se redondea hacia arriba para alcanzar el consumo anual y se verifica que 5 ≤ 30. La potencia instalada y la producción final son:')
eq(sub('P','FV'),' = ',frac('5 × 500','1.000'),' = 2,50 kWp')
eq(sub('E','FV'),' = ',frac('4.878','4'),' × 2,50 = 3.048,75 kWh/año')
source('Canadian Solar (2021), ficha técnica HiKu5 CS3Y-MS', MODULO)

title('5.2.3 Selección de inversor y comprobaciones eléctricas')
p('Para el generador de cinco módulos se adopta como propuesta del programa el Fronius Symo GEN24 3.0 Plus, de 3 kW de potencia nominal en corriente alterna. Se plantea una cadena de cinco módulos en serie conectada al MPPT1. Al no conectarse cadenas en paralelo, las tensiones se suman y la corriente de entrada coincide con la corriente de un módulo.')
p('La ficha del inversor indica un intervalo MPP de 125–800 V, un intervalo MPP utilizable de 80–800 V y una tensión máxima de entrada de 1.000 V. El programa utiliza 125 V como mínimo de diseño. Los límites por MPPT son 12,5 A de funcionamiento y 20 A de cortocircuito.')
h('Número mínimo y máximo de módulos en serie')
p('Se emplean las tensiones corregidas del apartado 5.2.4: Vmp(70 °C) = 38,7171 V, Vmp(−10 °C) = 49,8867 V y Voc(−10 °C) = 58,5867 V. El mínimo se redondea hacia arriba; ambos máximos, hacia abajo:')
eq(sub('N','s mín'),' = ',delim('⌈','⌉',frac('125','38,7171')),' = ',delim('⌈','⌉','3,229'),' = 4')
eq(sub('N','s máx MPP'),' = ',delim('⌊','⌋',frac('800','49,8867')),' = ',delim('⌊','⌋','16,036'),' = 16')
eq(sub('N','s máx Voc'),' = ',delim('⌊','⌋',frac('1.000','58,5867')),' = ',delim('⌊','⌋','17,069'),' = 17')
p('Se adopta el máximo más restrictivo: mín(16, 17) = 16. Se cumple 4 ≤ 5 ≤ 16. La cadena seleccionada también satisface las comprobaciones directas:')
table(['Magnitud de la cadena', 'Resultado'], [
    ('Vmp a 70 °C', '5 × 38,7171 = 193,59 V > 125 V'),
    ('Vmp a −10 °C', '5 × 49,8867 = 249,43 V < 800 V'),
    ('Voc a −10 °C', '5 × 58,5867 = 292,93 V < 1.000 V')
], [7.3, 9.89])
h('Comprobación de corrientes y potencia')
p('Con Isc = 11,77 A y un coeficiente de +0,05 %/°C, la corrección a 70 °C es:')
eq(sub('I','sc 70'),' = 11,77[1 + 0,0005(70 − 25)] = 12,0348 A')
p('El margen conservador de 1,25 utilizado por el programa da 15,04 A < 20 A. Para Imp se aproxima el mismo coeficiente: 11,12 × 1,0225 = 11,37 A < 12,5 A. La ficha no proporciona un coeficiente específico de Imp; esta corrección es una hipótesis del modelo.')
p('La relación DC/AC es 2,50/3,00 = 0,83. El equipo supera un 20 % la potencia pico FV y se acepta como alternativa compatible del catálogo. Su conexión a red es trifásica, por lo que debe comprobarse el suministro de la vivienda. Estas verificaciones del lado DC no sustituyen el cálculo de conductores, protecciones y puesta a tierra de un proyecto de ejecución.')
source('Fronius (s. f.), datos técnicos Symo GEN24 3.0 Plus', INVERSOR)

title('5.2.4 Análisis térmico')
p('Se analiza el efecto de la temperatura sobre las tensiones y la potencia del módulo, siguiendo el procedimiento de los ejercicios de clase. Los valores de catálogo se refieren a condiciones estándar de ensayo: temperatura de célula de 25 °C e irradiancia de 1.000 W/m². Para el cálculo se adoptan los extremos de −10 y 70 °C de célula, sin presentarlos como temperaturas medidas del emplazamiento.')
h('Corrección de las tensiones del módulo')
p('El módulo presenta Voc = 53,70 V y Vmp = 45,00 V a 25 °C. Su coeficiente de temperatura de Voc es −0,26 %/°C. Para trabajar con variaciones absolutas se convierte a voltios por grado:')
eq(sub('β','Voc abs'),' = ',frac('−0,26','100'),' × 53,70 = −0,13962 V/°C')
p('La tensión corregida se expresa mediante V(T) = V25 + βabs(T − 25), donde T es la temperatura de célula. Se obtienen los siguientes valores de circuito abierto:')
eq(sub('V','oc −10'),' = 53,70 + (−0,13962)(−10 − 25) = 58,5867 V')
eq(sub('V','oc 70'),' = 53,70 + (−0,13962)(70 − 25) = 47,4171 V')
p('Al no disponerse de un coeficiente específico de Vmp, el programa aproxima para esta tensión la misma variación absoluta que para Voc. Esta hipótesis reproduce el procedimiento simplificado y no constituye un dato medido del fabricante:')
eq(sub('V','mp −10'),' = 45,00 + (−0,13962)(−10 − 25) = 49,8867 V')
eq(sub('V','mp 70'),' = 45,00 + (−0,13962)(70 − 25) = 38,7171 V')
p('El aumento de Voc en frío determina la comprobación de tensión máxima del inversor. La disminución de Vmp en caliente determina el número mínimo de módulos en serie. Por ello, verificar únicamente las tensiones a 25 °C resultaría insuficiente.')
h('Variación de la potencia')
p('Se utiliza el coeficiente de potencia del catálogo, γP = −0,34 %/°C, y PSTC = 500 W. Manteniendo las demás condiciones de ensayo, se aplica:')
eq('P(T) = ',sub('P','STC'),'[1 + ',frac(sub('γ','P'),'100'),'(T − 25)]')
eq('P(70) = 500[1 − 0,0034(70 − 25)] = 423,50 W')
p('La reducción es de 500 − 423,50 = 76,50 W por módulo, equivalente al 15,30 %. Para cinco módulos se obtendrían 2.117,50 W. A −10 °C, la misma corrección proporciona 559,50 W por módulo; se trata de una comparación a irradiancia constante y no de una previsión de potencia real durante el invierno.')
p('La temperatura de célula se distingue de la temperatura ambiente. La opción histórica del programa consulta Open-Meteo, pero en este ejemplo se mantienen los extremos fijos. Estas correcciones puntuales no se descuentan de nuevo de los 3.048,75 kWh/año de PVGIS, cuyo modelo ya incorpora el efecto térmico. Tampoco se aplica por segunda vez el 14 % de pérdidas.')
source('Canadian Solar (2021), características eléctricas y térmicas HiKu5', MODULO)

title('5.2.5 Análisis de baterías')
p('Aunque la configuración final no incorpora batería, se evalúa una alternativa de almacenamiento para comprobar su conveniencia. Se comparan durante las 8.760 horas la generación de PVGIS y el perfil de mayor consumo al volver del trabajo. La generación anual supera la demanda, pero parte se produce durante horas de menor consumo y, por tanto, no se utiliza directamente.')
h('Balance energético sin almacenamiento')
p('Si Gh es la generación y Ch el consumo del intervalo h, en kWh, se calculan el autoconsumo directo Ah, el excedente Xh y la compra a la red Rh:')
eq(sub('A','h'),' = min(',sub('G','h'),', ',sub('C','h'),')')
eq(sub('X','h'),' = max(',sub('G','h'),' − ',sub('C','h'),', 0) ;   ',sub('R','h'),' = max(',sub('C','h'),' − ',sub('G','h'),', 0)')
p('Se utiliza primero la generación para atender la demanda. Solo se vierte el sobrante y solo se compra la energía que falta. La suma de los intervalos horarios proporciona:')
table(['Magnitud anual', 'Resultado sin batería'], [
    ('Autoconsumo directo', '848,88 kWh'),
    ('Excedentes vertidos a la red', '2.199,87 kWh'),
    ('Electricidad comprada a la red', '1.801,12 kWh')
], [11.0, 6.19])
p('Se verifican las dos identidades de conservación de la energía:')
eq('848,88 + 1.801,12 = 2.650,00 kWh')
eq('848,88 + 2.199,87 = 3.048,75 kWh')
p('La primera reconstruye el consumo; la segunda, la producción. Los excedentes no se obtienen restando únicamente los totales anuales, porque la generación y la demanda deben coincidir en el tiempo para producir autoconsumo directo.')
h('Alternativa simulada y decisión final')
p('Se simula una BYD HVS 5.1 de 5,12 kWh útiles. Solo se carga con excedentes y se descarga para atender déficits, respetando la capacidad, el estado de carga y los límites de potencia. Se adoptan eficiencias de carga y descarga del 95 %, energía inicial nula y ausencia de degradación. La suma horaria de la energía enviada desde los paneles a la batería es 872,29 kWh/año; no se deduce directamente de los excedentes anuales.')
eq(sub('E','entregada'),' = 872,29 × 0,95 × 0,95 = 787,24 kWh/año')
p('El resultado utiliza también un almacenamiento final nulo. Las pérdidas serían 872,29 − 787,24 = 85,05 kWh/año, las compras bajarían a 1.013,88 kWh/año y los excedentes a 1.327,58 kWh/año. Sin embargo, el retorno adicional del equipo es de 34,27 años, superior al criterio de ocho años del programa. Se conserva la instalación sin batería: sus resultados finales no incorporan estas reducciones simuladas.')
source('Comisión Europea, JRC (s. f.), producción horaria de PVGIS v6', PVGIS)

title('5.2.6 Balance económico')
p('Se valoran las compras y los excedentes horarios de la instalación sin batería. Los importes se expresan sin IVA y los costes fijos se mantienen en cero. Se estima el término variable de energía y un presupuesto orientativo, sin reproducir una factura fiscal completa.')
table(['Partida y criterio', 'Importe sin IVA'], [
    ('Cinco módulos, 5 × 120 €', '600,00 €'),
    ('Inversor Fronius Symo GEN24 3.0 Plus', '1.529,07 €'),
    ('Estructura, 10 % del subtotal de equipos', '212,91 €'),
    ('Material eléctrico, 10 % del subtotal', '212,91 €'),
    ('Montaje, 15 % del subtotal', '319,36 €'),
    ('Legalización, 5 % del subtotal', '106,45 €'),
    ('Inversión total sin batería', '2.980,70 €')
], [11.0, 6.19])
p('Los porcentajes se aplican a 600 + 1.529,07 = 2.129,07 €, redondeando cada partida a céntimos. Los 120 €/módulo y los costes auxiliares son hipótesis del proyecto; el inversor utiliza una referencia de Senetic. No se presupuesta batería.')
h('Coste de la energía y ahorro anual')
p('Se aplica Octopus Solar, consultada el 12/11/2026 con el selector de impuestos desactivado: P1 = 0,254 €/kWh, P2 = 0,187 €/kWh y P3 = 0,156 €/kWh. La suma de compras horarias multiplicadas por su precio proporciona 508,13551 €/año sin FV y 336,61811 €/año con FV, antes de compensar excedentes.')
eq(sub('C','compra'),' = ',summation(seq(sub('R','h'),' · ',sub('p','h'))))
p('Rh es la compra de cada hora y ph su precio. Los excedentes de una instalación realizada con otra empresa se compensan a 0,035 €/kWh. La liquidación es mensual y, en este caso, se aprovecha íntegramente sin generar saldo de monedero:')
eq(sub('V','excedentes'),' = 2.199,87139 × 0,035 = 76,99550 €/año')
eq(sub('C','FV'),' = 336,61811 − 76,99550 = 259,62261 €/año')
eq(sub('A','anual'),' = 508,13551 − 259,62261 = 248,51290 €/año')
eq(sub('T','retorno'),' = ',frac('Inversión inicial','Ahorro anual'),' = ',frac('2.980,70','248,51290'),' = 11,99 años')
p('Se presentan 248,51 €/año de ahorro y se conservan los decimales internos. El retorno supone ahorro constante y omite mantenimiento, degradación, sustituciones y descuento financiero. La oferta fija precios doce meses. La batería añadiría 119,92 €/año de ahorro frente a 4.109,27 € de equipo: 34,27 años adicionales, sin IVA ni montaje.')
source('Octopus Energy (s. f.), tarifa Solar, consulta del 12/11/2026', 'https://octopusenergy.es/precios/tarifa-solar')
source('Senetic (s. f.), referencia comercial del inversor', 'https://www.senetic.es/category/fronius-25451/')
source('AutoconsumoSolar (s. f.), referencia BYD HVS 5.1', 'https://www.autoconsumosolar.es/es/shop/byd-byd-b-box-premium-hvs-5-1-512-kwh-hvs5-1-21094')

title('5.2.7 Presentación e interpretación de resultados')
p('Se reúnen los resultados técnicos, energéticos y económicos para el perfil de mayor consumo al volver del trabajo. La alternativa con almacenamiento se utiliza para justificar la decisión; los valores finales corresponden a la instalación sin batería.')
table(['Indicador', 'Resultado del caso sin batería'], [
    ('Número de módulos y potencia unitaria', '5 módulos de 500 Wp'),
    ('Potencia fotovoltaica instalada', '2,50 kWp'),
    ('Configuración eléctrica', 'Una cadena de cinco módulos'),
    ('Inversor propuesto', 'Fronius Symo GEN24 3.0 Plus'),
    ('Consumo anual de la vivienda', '2.650,00 kWh'),
    ('Producción fotovoltaica estimada', '3.048,75 kWh/año'),
    ('Autoconsumo directo', '848,88 kWh/año'),
    ('Excedentes vertidos a la red', '2.199,87 kWh/año'),
    ('Compras de electricidad a la red', '1.801,12 kWh/año'),
    ('Inversión estimada sin IVA', '2.980,70 €'),
    ('Ahorro económico anual del modelo', '248,51 €/año'),
    ('Periodo de retorno simple', '11,99 años')
], [9.5, 7.69])
h('Autoconsumo y autosuficiencia')
p('El porcentaje de autoconsumo indica qué parte de la generación se utiliza directamente en la vivienda. Se divide el autoconsumo directo entre la producción fotovoltaica:')
eq('Autoconsumo = ',frac('848,88','3.048,75'),' × 100 = 27,84 %')
p('La autosuficiencia indica qué parte del consumo de la vivienda se cubre con la generación propia. Su denominador es la demanda anual, por lo que no debe confundirse con el indicador anterior:')
eq('Autosuficiencia = ',frac('848,88','2.650'),' × 100 = 32,03 %')
p('El 67,97 % restante de la demanda se compra a la red. La producción anual equivale al 115,05 % del consumo, pero esa cantidad no garantiza autonomía: existe generación durante horas de poca demanda y consumo cuando la producción es reducida o nula. El perfil de mayor consumo al final del día explica esta diferencia.')
p('El retorno de 11,99 años corresponde a la instalación FV seleccionada; los 34,27 años representan el retorno adicional de la batería. Esta última alternativa no cumple el criterio económico del programa y sus beneficios simulados no se añaden a los resultados sin almacenamiento.')
p('La tabla puede acompañarse de gráficas mensuales de producción y consumo y del reparto de energía. Los resultados dependen del perfil estimado, la meteorología y los precios adoptados. Antes de instalar el equipo debe confirmarse el suministro trifásico y completarse el diseño de ejecución.')

for root_element in (doc.styles.element, doc._element):
    for border in root_element.xpath('.//w:pBdr'):
        border.getparent().remove(border)
doc.save(DOCX)
print(DOCX)
print('Palabras en párrafos:', sum(len(x.text.split()) for x in doc.paragraphs))
print('Ecuaciones nativas:', len(doc._element.xpath('//m:oMath')))
