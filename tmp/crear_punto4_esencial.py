from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
base = (ROOT / 'tmp/crear_punto4_actualizado.py').read_text(encoding='utf-8')
exec(base.split("doc.add_paragraph('4 Metodología")[0])
OUT = ROOT / 'output/informe_codigo/Punto_4_version_final.docx'

doc.add_paragraph('4 Metodología y funcionamiento del programa', 'Title')
p('La aplicación permite dimensionar una instalación fotovoltaica residencial y comparar su funcionamiento con y sin batería. A partir de la ubicación, el tejado y el consumo, estima la generación, comprueba los equipos y calcula los balances energético y económico. Este capítulo presenta las tecnologías utilizadas y los algoritmos desarrollados; los resultados concretos se exponen en los casos de estudio.')
h('4 1 Tecnologías utilizadas y algoritmos desarrollados')
p('Python es el lenguaje principal y Flet permite construir la interfaz de escritorio. Requests realiza las peticiones a los servicios externos: PVGIS proporciona las estimaciones de producción solar, Open-Meteo aporta información meteorológica y Nominatim permite la geocodificación. La parte cartográfica utiliza Folium y Leaflet para los mapas interactivos, con HTML y JavaScript para su comportamiento. Los archivos CSV permiten importar el consumo, JSON se utiliza en la persistencia local y ReportLab genera el resumen PDF.')
p('Se han desarrollado algoritmos para preparar y normalizar el consumo horario, calcular el número de módulos, buscar cadenas compatibles con el inversor y simular el intercambio de energía entre vivienda, fotovoltaica, batería y red. La simulación avanza hora a hora y limita la carga y descarga según capacidad, potencia y pérdidas. Finalmente, el algoritmo económico valora compras y excedentes por meses y calcula el ahorro y el retorno simple. Son procedimientos de cálculo basados en reglas y modelos físicos y económicos.')
p('main.py coordina la navegación y los datos. Las carpetas pasos y ui contienen las pantallas; core agrupa los cálculos y datos contiene los catálogos y las tarifas. Esta organización conecta las entradas con el dimensionamiento, la simulación y la comparación final.')
h('4 2 Datos de consumo y producción solar')
p('El consumo procede de un archivo horario, un total anual conocido o una estimación del hogar. Una curva medida válida tiene prioridad. Los archivos parciales admitidos se extrapolan por día de la semana y hora. Si solo existe un total anual, se distribuye mediante hábitos estimados basados en Barcelona–Datadis y modificadores propios, conservando su suma. Los datos del hogar y la climatización permiten ajustar el reparto sin añadir consumos otra vez al total conocido.')
p('PVGIS estima la producción según coordenadas, potencia pico, orientación, inclinación y pérdidas. La energía anual sirve para dimensionar y la serie horaria permite comparar generación y demanda. Antes de simular se adapta el calendario, se ajusta la generación a la configuración confirmada y se aplica el límite del inversor. Los perfiles estimados no son mediciones de la vivienda y el año meteorológico puede diferir del año de consumo.')

page()
h('4 3 Dimensionamiento de módulos e inversor')
p('core/dimensionado.py calcula cuántos módulos caben en la cubierta y qué configuraciones son compatibles con los inversores disponibles. calcular_capacidad_tejado() compara la colocación vertical y horizontal utilizando las dimensiones del tejado y del panel, con una separación de 0,0065 m entre módulos. La capacidad geométrica se obtiene multiplicando filas por columnas.')
p('El cálculo utiliza dimensiones equivalentes de cubierta. Por ello ofrece un encaje aproximado y no sustituye un plano que compruebe cada panel en un tejado irregular, junto con obstáculos, pasillos y retranqueos. El número máximo que cabe puede ser distinto del que finalmente se instala.')
p('La estrategia para cubrir el consumo parte de la producción específica de PVGIS, expresada en kWh por kWp y año. Con ella se estima la energía anual de cada panel y se calcula el número necesario, redondeado al entero superior:')
eq('Número de paneles = redondeo superior [consumo anual / producción anual por panel]')
p('La alternativa de mayor potencia busca aprovechar el espacio disponible respetando los equipos del catálogo. En las dos estrategias se distingue la potencia pico DC del generador de la potencia nominal AC del inversor. Igualar producción y consumo anual es una referencia de dimensionamiento; no garantiza cubrir la demanda en cada hora.')
p('La selección del inversor requiere comprobar las cadenas de módulos y su reparto entre seguidores MPPT. calcular_limites_string() establece el rango admisible de módulos en serie según las tensiones corregidas por temperatura. buscar_configuracion_strings() busca su distribución y evaluar_inversor() reúne las comprobaciones de tensión, corriente y potencia.')
p('En condiciones frías se controla que la tensión no supere la entrada máxima del inversor. En condiciones calientes debe mantenerse dentro de su rango de trabajo. El código aplica además un factor de seguridad de 1,25 a la corriente de cortocircuito. Estas comprobaciones permiten rechazar combinaciones que no serían válidas aunque sus potencias nominales fueran próximas.')
p('core/analisis_termico.py complementa el estudio calculando la temperatura de célula a partir de la temperatura ambiente, la irradiancia y el parámetro NOCT. Después corrige las características eléctricas del módulo mediante sus coeficientes térmicos. Este análisis ayuda a interpretar las condiciones de funcionamiento y no debe sumarse automáticamente como una segunda pérdida sobre la producción ya estimada por PVGIS.')

page()
h('4 4 Balance horario con y sin batería')
p('El motor de core/baterias.py compara la energía consumida por la vivienda con la generada por los paneles en cada intervalo de una hora. Así se identifica cuándo la producción solar puede cubrir directamente la demanda y cuándo sobra o falta energía. La función calcular_balance_sin_bateria() obtiene estos tres valores:')
code('directo = min(consumo_hora, fv_hora)\nexcedente = max(fv_hora - consumo_hora, 0.0)\ndeficit = max(consumo_hora - fv_hora, 0.0)', 'Código 4.1 Operaciones básicas del balance horario.')
p('Sin batería, la producción que supera el consumo se vierte a la red y la demanda que los paneles no cubren se compra. Por ejemplo, si durante una hora los paneles producen 3 kWh y la vivienda consume 2 kWh, se aprovechan 2 kWh directamente y sobra 1 kWh. Si por la noche la vivienda consume 2 kWh y los paneles no producen, esos 2 kWh se compran a la red. La producción anual puede igualar el consumo anual y, aun así, existir compras y excedentes porque ocurren en horas distintas.')
p('Para estudiar el caso con batería, obtener_baterias_compatibles() selecciona del catálogo los equipos que pueden funcionar con el inversor. La función simular_bateria() empieza con la batería vacía y recorre de nuevo el año, hora a hora. Después del consumo directo, el excedente solar puede cargar la batería, respetando su capacidad disponible y la potencia máxima de carga. Cuando la generación no alcanza para cubrir el consumo, la batería puede descargarse para reducir la energía comprada a la red.')
p('La simulación contempla pérdidas: la eficiencia programada es del 95 % al cargar y del 95 % al descargar. Por ejemplo, al cargar con 1 kWh se almacenan 0,95 kWh; al devolver esa energía, llega a la vivienda solo una parte, debido también a las pérdidas de descarga. La potencia de carga y descarga se limita según los valores disponibles del inversor y la batería. Si la batería está llena, el excedente restante se vierte; si está vacía o no puede cubrir todo el déficit, el resto se compra a la red.')
p('La capacidad útil, expresada en kWh, indica cuánta energía puede contener la batería en un momento dado. La energía entregada durante el año suma todos los ciclos de carga y descarga, por lo que puede superar su capacidad. Para comparar los escenarios, el programa calcula qué parte del consumo anual queda cubierta directamente por los paneles o mediante la batería:')
eq('Autosuficiencia = (energía directa + entrega de batería) / consumo total × 100')
p('En el caso sin batería, su entrega vale cero. El aprovechamiento útil utiliza como denominador la producción solar, en lugar del consumo. La aplicación muestra los resultados energéticos y económicos de los equipos compatibles; incorporar uno al proyecto requiere una elección explícita del usuario.')

page()
h('4 5 Comparación económica')
p('core/economia.py convierte las compras y los excedentes horarios en importes según la tarifa seleccionada. La compra se valora con el precio correspondiente a cada periodo. calcular_escenario() agrupa los flujos por meses para aplicar la compensación de excedentes y, cuando procede, las reglas de Solar Wallet sobre acumulación y uso de saldo. El saldo pendiente al terminar el año no se considera ahorro ya realizado.')
p('El presupuesto distingue equipos, estructura, protecciones, montaje, legalización y otros gastos. Los precios configurados permiten estimar y comparar inversiones, pero no son una oferta de instalación ni valores actualizados en tiempo real. Los importes empleados deben mantener una base fiscal coherente.')
p('El ahorro total compara la factura sin instalación con la del escenario fotovoltaico elegido. Para valorar exclusivamente la batería se compara la misma instalación con y sin almacenamiento:')
eq('Ahorro adicional de batería = factura FV sin batería − factura FV con batería')
p('Esta diferencia incluye la compensación de excedentes que deja de percibirse al almacenar. Por ello, una mayor autosuficiencia no asegura un ahorro proporcional: depende de las compras evitadas, de la valoración del vertido y del saldo realmente utilizado. El retorno simple se obtiene dividiendo la inversión considerada entre el ahorro anual positivo.')
p('La comparación preliminar de batería utiliza el coste del equipo y su ahorro adicional, sin incorporar automáticamente instalación ni IVA. Para evaluar el retorno total debe utilizarse la inversión completa. Si el ahorro no es positivo, no se obtiene un plazo de recuperación positivo. La elección actual se apoya en los indicadores mostrados y no se filtra automáticamente por un plazo fijo de años.')
h('4 6 Coherencia y limitaciones')
p('Los resultados deben conservar la energía: el consumo se cubre mediante generación directa, batería y red; la producción se reparte entre consumo directo, carga y vertido. También se comprueba que el almacenamiento permanezca entre cero y la capacidad útil y que las series tengan calendarios compatibles. Cuando cambian las entradas, se invalidan los cálculos dependientes para evitar mezclar configuraciones.')
p('El modelo tiene resolución horaria, por lo que no representa picos ni intercambios dentro de cada hora. Los perfiles estimados y las aproximaciones geométricas introducen incertidumbre. La batería utiliza capacidad y eficiencias constantes, sin envejecimiento; el retorno simple no contempla descuento financiero, evolución de tarifas ni sustituciones. Estas hipótesis permiten comparar los casos de estudio de forma coherente, aunque ejecutar la instalación requiere completar el diseño técnico y el presupuesto real.')

for root in [doc.styles.element, doc.element]:
    for border in list(root.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption']:
    rf=doc.styles[name].element.get_or_add_rPr().find(qn('w:rFonts'))
    if rf is not None:
        for attr in list(rf.attrib):
            if 'Theme' in attr: del rf.attrib[attr]
        for attr in ['ascii','hAnsi','eastAsia','cs']: rf.set(qn('w:'+attr),'Times New Roman')
doc.core_properties.title='Metodología y funcionamiento del programa'
doc.core_properties.subject='Punto 4 del informe'
doc.core_properties.author=''
doc.save(OUT)
print(OUT)
print('Palabras:',sum(len(a.text.split()) for a in doc.paragraphs))

render_script=(ROOT/'tmp/punto4_actualizado/renderizar.ps1').read_text(encoding='utf-8-sig')
render_script=render_script.replace('Punto_4_programa_actualizado.docx','Punto_4_version_esencial_tecnologias.docx').replace('tmp\\punto4_actualizado\\render','tmp\\punto4_tecnologias\\render')
(ROOT/'tmp/renderizar_punto4_esencial.ps1').write_text(render_script,encoding='utf-8-sig')
