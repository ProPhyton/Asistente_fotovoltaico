from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/informe_codigo/Punto_4_programa_actualizado.docx'
OUT.parent.mkdir(parents=True, exist_ok=True)
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.2)
sec.left_margin = sec.right_margin = Cm(2.5)
for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption']:
    s = doc.styles[name]
    s.font.name = 'Times New Roman'
    s.font.color.rgb = RGBColor(0, 0, 0)
normal = doc.styles['Normal']
normal.font.size = Pt(11.5)
normal.paragraph_format.line_spacing = 1.12
normal.paragraph_format.space_after = Pt(7)
normal.paragraph_format.widow_control = True
for name, size in [('Title', 17), ('Heading 1', 14), ('Heading 2', 12)]:
    s = doc.styles[name]
    s.font.size = Pt(size)
    s.font.bold = True
    s.paragraph_format.space_before = Pt(10 if name != 'Title' else 0)
    s.paragraph_format.space_after = Pt(7)
    s.paragraph_format.keep_with_next = True
doc.styles['Caption'].font.size = Pt(9)
doc.styles['Caption'].font.italic = True
doc.styles['Caption'].font.bold = False

def p(t):
    a = doc.add_paragraph(t)
    a.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return a
def h(t): doc.add_paragraph(t, 'Heading 1')
def sub(t): doc.add_paragraph(t, 'Heading 2')
def page(): doc.add_page_break()
def eq(t):
    a = doc.add_paragraph(t)
    a.alignment = WD_ALIGN_PARAGRAPH.CENTER
    a.paragraph_format.space_before = Pt(3)
    a.paragraph_format.space_after = Pt(8)
    for r in a.runs: r.font.size = Pt(11)
def code(t, caption):
    for line in t.splitlines():
        a=doc.add_paragraph()
        a.paragraph_format.left_indent=Cm(.3)
        a.paragraph_format.space_after=Pt(0)
        a.paragraph_format.line_spacing=1.0
        a.paragraph_format.keep_with_next=True
        r=a.add_run(line); r.font.name='Consolas'; r.font.size=Pt(9)
    doc.add_paragraph(caption, 'Caption')
def table(headers, rows, widths):
    t=doc.add_table(rows=1, cols=len(headers)); t.autofit=False
    for c, text in zip(t.rows[0].cells, headers): c.text=text
    for row in rows:
        for c, text in zip(t.add_row().cells, row): c.text=text
    for ri,row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for ci,c in enumerate(row.cells):
            c.width=Cm(widths[ci]); pr=c._tc.get_or_add_tcPr()
            bd=OxmlElement('w:tcBorders')
            for edge in ['top','left','bottom','right']:
                e=OxmlElement('w:'+edge); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:color'),'D9D9D9'); bd.append(e)
            pr.append(bd)
            mar=OxmlElement('w:tcMar')
            for edge in ['top','bottom','left','right']:
                e=OxmlElement('w:'+edge); e.set(qn('w:w'),'85'); e.set(qn('w:type'),'dxa'); mar.append(e)
            pr.append(mar)
            if ri==0:
                sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),'E7E7E7'); pr.append(sh)
            for a in c.paragraphs:
                a.paragraph_format.space_after=Pt(2); a.paragraph_format.line_spacing=1.0
                for r in a.runs: r.font.size=Pt(10); r.bold=ri==0
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))

doc.add_paragraph('4 Metodología y funcionamiento del programa', 'Title')
p('La aplicación desarrollada permite estudiar una instalación fotovoltaica de autoconsumo residencial y comparar su funcionamiento con y sin batería. Para ello relaciona la ubicación, la cubierta disponible, la demanda eléctrica y las características de los equipos con una estimación de producción solar. El resultado es una comparación energética y económica que ayuda a valorar qué parte del consumo puede cubrirse con generación propia y qué efecto tendría incorporar almacenamiento.')
p('Este capítulo explica el recorrido de los datos y las operaciones principales del código. La metodología combina un dimensionamiento inicial basado en energía anual con una simulación horaria. Esta distinción es necesaria: producir durante el año una energía similar al consumo no garantiza disponer de ella cuando la vivienda la necesita. Los casos de estudio posteriores aplican el mismo procedimiento a configuraciones concretas.')
h('4 1 Organización del código y secuencia de cálculo')
p('El programa está escrito en Python y utiliza Flet para construir la interfaz gráfica. El archivo main.py coordina las pantallas y conserva el estado de la sesión en el diccionario datos. Las pantallas recogen las entradas y presentan los resultados, mientras que los módulos de cálculo realizan las operaciones técnicas y económicas. Aunque algunas funciones de coordinación y valoración permanecen en las pantallas, la mayor parte del cálculo se concentra en core.')
table(['Elemento del proyecto','Función principal'], [
('main.py','Inicio, navegación y coordinación de los datos de la sesión.'),
('pasos y ui','Formularios, gráficas, controles y presentación de resultados.'),
('core','Consumo, dimensionamiento, temperatura, almacenamiento y economía.'),
('api y servicios','Consultas externas, geocodificación y servicios de mapas.'),
('datos','Catálogos de equipos, tarifas y referencias para estimar la demanda.')], [4,12])
doc.add_paragraph('Tabla 4.1 Organización funcional del proyecto. Fuente: elaboración propia.', 'Caption')
p('La secuencia comienza con la ubicación y la medición del tejado. Después se define el consumo y se consulta la producción solar. Con esas entradas se seleccionan los módulos y el inversor, se comprueba la configuración eléctrica y se preparan las series horarias. A continuación se calcula el caso sin batería y se simulan los equipos de almacenamiento compatibles. Finalmente se valoran las compras de electricidad, los excedentes y la inversión.')
p('Los bloques ubicacion, solar, consumo, dimensionado, bateria y balance_economico conectan estas etapas. Así, el análisis de batería recibe la instalación confirmada y el cálculo económico utiliza sus flujos energéticos, en lugar de volver a estimarlos mediante una comparación de totales anuales.')

page()
h('4 2 Preparación del consumo eléctrico')
sub('4 2 1 Datos medidos y consumo anual conocido')
p('El consumo puede proceder de un archivo horario, de un total anual introducido por el usuario o de una estimación del hogar. El módulo core/consumo.py interpreta los datos del archivo y core/perfil_consumo.py prepara la serie utilizada en la simulación. Se revisan los valores, las fechas y la numeración de las horas para evitar comparar registros que correspondan a intervalos diferentes.')
p('Cuando existe una curva medida válida, sus valores horarios tienen prioridad. La función preparar_perfil_csv_anual() admite un año completo y también periodos parciales continuos de al menos siete días completos. En este segundo caso calcula medias para cada combinación de día de la semana y hora y las extiende al calendario anual. El resultado extrapolado representa un año estimado; una semana de datos no describe por sí sola la estacionalidad real de la vivienda.')
sub('4 2 2 Perfiles estimados y datos del hogar')
p('Si solo se conoce la energía anual, el programa necesita repartirla entre las horas. Los hábitos diurno, al volver del trabajo, por turnos y teletrabajo utilizan una referencia residencial Barcelona–Datadis agregada y modificadores propios del programa. Son escenarios estimados de uso, no cuatro clases de hogares medidas directamente. El código dispone de referencias de respaldo cuando no puede utilizar la fuente principal y conserva la información de procedencia.')
p('La normalización ajusta los pesos horarios al total anual. Si w(h) es el peso de una hora y C es el consumo anual guardado, el reparto se expresa como:')
eq('C(h) = C × w(h) / Σ w(h)')
p('La función estimar_consumo_hogar(), en core/estimacion_consumo.py, utiliza una base de consumo no térmico por ocupantes identificada en el código como referencia IDAE. A esta base añade hipótesis de aire acondicionado y radiadores mediante potencia por horas de uso y días al año. Los suplementos se multiplican por personas/2. Este factor es una hipótesis de la aplicación y no un coeficiente estadístico del IDAE ni un cálculo térmico detallado del edificio.')
p('El aire acondicionado se distribuye entre junio y septiembre y los radiadores entre enero, febrero, marzo, noviembre y diciembre con pesos predefinidos. Cuando ya existe un consumo anual conocido, las proporciones del hogar se calibran para conservar ese total: no se suma otra vez la climatización al dato guardado. Por ejemplo, si se introducen 4.000 kWh/año, el reparto final sigue sumando 4.000 kWh aunque cambie la proporción atribuida a los equipos.')
p('Esta personalización modifica la coincidencia entre demanda y producción, por lo que puede cambiar el aprovechamiento de la batería sin alterar el consumo anual. Una curva medida válida mantiene sus valores y no se sustituye por estos hábitos sintéticos.')

page()
h('4 3 Ubicación y estimación de la producción solar')
sub('4 3 1 Entradas de la instalación')
p('La ubicación proporciona las coordenadas que utilizan las consultas solares y meteorológicas. La cubierta se define mediante sus puntos y dimensiones, junto con la inclinación y la orientación. Los mapas y la geocodificación permiten identificar el emplazamiento, pero no constituyen una medición de la irradiación ni del consumo. La geometría guardada se utiliza después para estimar cuántos módulos pueden instalarse.')
p('La consulta solar incluye potencia pico, inclinación, azimut y porcentaje de pérdidas de sistema. En api/pvgis_client.py se prepara la petición a PVGIS y se transforma la orientación interna al convenio del servicio. La consulta mensual configurada utiliza SARAH-3 y el modelo de potencia Huld 2011 para el periodo 2014–2024. Los resultados representan una estimación bajo esos parámetros, no la lectura de una instalación existente.')
sub('4 3 2 Producción anual y serie horaria')
p('La producción anual se obtiene a partir de los resultados solares y sirve de referencia para dimensionar. Al dividirla entre la potencia de la consulta se obtiene la producción específica, en kWh por kWp y año. Esta magnitud permite estimar la producción de la potencia finalmente seleccionada sin confundir los kWp iniciales de la consulta con la potencia definitiva de la instalación.')
eq('Producción específica = energía anual de referencia / potencia de referencia')
p('Para analizar el autoconsumo y el almacenamiento se utiliza una segunda información: la distribución horaria de la generación. La función consultar_pvgis_horario(), de core/baterias.py, solicita un año de producción para la ubicación y la instalación. El año meteorológico disponible puede diferir del año utilizado para organizar el consumo; por ello, ambas series no deben presentarse como observaciones simultáneas de una misma vivienda.')
p('La función perfil_pvgis_local() convierte las marcas UTC al calendario horario local, contempla el desplazamiento de Canarias y los cambios estacionales, suma la hora repetida y deja a cero la inexistente. También excluye el 29 de febrero para preparar la referencia anual de 8.760 intervalos. ajustar_perfiles() revisa la compatibilidad de las series antes de compararlas.')
sub('4 3 3 Coherencia con la potencia confirmada')
p('La pantalla de baterías ajusta el reparto horario a la producción anual guardada en el dimensionamiento. Después aplica limitar_produccion(), que recorta cada intervalo según la potencia nominal AC del inversor. Al tratarse de pasos de una hora, ese límite en kW equivale numéricamente a la energía máxima en kWh del intervalo. El recorte puede reducir la suma final respecto a la estimación previa.')
p('El análisis térmico y la información de amanecer y ocaso complementan el estudio. La clasificación entre consumo con luz y sin luz ayuda a interpretar los hábitos, pero no reemplaza la curva de PVGIS ni determina por sí sola cuánto puede cargarse una batería.')

page()
h('4 4 Dimensionamiento físico y eléctrico')
sub('4 4 1 Número de módulos y alternativas de potencia')
p('El módulo core/dimensionado.py combina la superficie disponible con la producción necesaria y las restricciones del inversor. calcular_capacidad_tejado() compara disposiciones verticales y horizontales mediante las dimensiones de la cubierta y del módulo. El número que cabe en cada dirección se obtiene redondeando hacia abajo la relación entre longitud disponible y tamaño del panel, considerando la separación entre elementos:')
eq('n = parte entera de [(L disponible + separación) / (L módulo + separación)]')
p('El código adopta una separación de 0,0065 m entre módulos. Al multiplicar filas por columnas se obtiene una capacidad geométrica aproximada. La representación utiliza dimensiones equivalentes y no comprueba individualmente el encaje de cada panel en un polígono irregular, los obstáculos, los pasillos o los retranqueos. El máximo geométrico es un límite inicial y puede superar el número finalmente instalado.')
p('La estrategia orientada a cubrir el consumo calcula la producción anual de un módulo y redondea al entero superior el cociente entre demanda y producción por panel. La alternativa de mayor potencia busca una configuración que aproveche el espacio y resulte compatible con el catálogo eléctrico. En ambos casos se distingue entre potencia pico DC de los módulos y potencia nominal AC del inversor.')
sub('4 4 2 Cadenas e inversor')
p('La selección del inversor no depende únicamente de su potencia. calcular_limites_string() obtiene el rango de módulos en serie a partir de las tensiones de trabajo y de circuito abierto corregidas por temperatura. Con calor debe mantenerse tensión suficiente para trabajar dentro del rango MPPT; con frío no deben superarse sus límites superiores ni la tensión máxima de entrada.')
code('n_min = math.ceil(mppt_min_diseno / vmpp_caliente)\nn_max_mppt = math.floor(mppt_max_diseno / vmpp_frio)\nn_max_voc = math.floor(max_tension / voc_frio)\nn_max = min(n_max_mppt, n_max_voc)', 'Código 4.1 Síntesis de los límites de una cadena de módulos.')
p('buscar_configuracion_strings() estudia el reparto entre las entradas MPPT y evaluar_inversor() reúne las comprobaciones de tensión, corriente y potencia. Para la corriente de cortocircuito se utiliza un factor de seguridad de 1,25. Los resultados distinguen configuraciones compatibles, advertencias y condiciones no válidas, evitando aceptar una combinación solo porque sus potencias sean próximas.')
sub('4 4 3 Influencia de la temperatura')
p('core/analisis_termico.py aproxima la temperatura de célula mediante la temperatura ambiente, la irradiancia y el parámetro NOCT del módulo: T célula = T ambiente + G × (NOCT − 20) / 800. Después corrige potencia, tensión y corriente con sus coeficientes respecto a 25 °C. El histórico meteorológico permite examinar condiciones exteriores de referencia. Estas comprobaciones ayudan a interpretar el funcionamiento eléctrico; no deben añadirse automáticamente como una segunda pérdida anual sobre una producción que ya ha sido calculada por PVGIS.')

page()
h('4 5 Balance energético sin batería')
p('El escenario fotovoltaico sin almacenamiento es la referencia para medir el efecto de añadir una batería. La función calcular_balance_sin_bateria(), de core/baterias.py, recorre las series de consumo y generación. Cada elemento representa energía en kWh durante una hora, no potencia instantánea. Para cada intervalo se calcula la parte de producción que coincide con la demanda y, por diferencia, las compras y los excedentes.')
code('directo = min(consumo_hora, fv_hora)\nexcedente = max(fv_hora - consumo_hora, 0.0)\ndeficit = max(consumo_hora - fv_hora, 0.0)', 'Código 4.2 Operaciones comunes del balance horario.')
p('Sin batería, el déficit se compra a la red y el excedente se vierte. Si en una hora la vivienda consume 2 kWh y produce 3 kWh, utiliza directamente 2 kWh y entrega 1 kWh a la red. Si más tarde consume 2 kWh sin generación, necesita comprar esos 2 kWh. El excedente anterior puede tener una compensación económica, pero no constituye energía físicamente almacenada en la vivienda.')
p('Las sumas horarias permiten conocer la producción anual, el autoconsumo directo, la energía comprada y el excedente. El balance conserva dos relaciones: el consumo se reparte entre energía directa y compra de red; la producción se reparte entre energía directa y vertido. Estas identidades permiten revisar que los resultados no atribuyen la misma energía a dos destinos.')
sub('4 5 1 Indicadores de aprovechamiento')
p('La autosuficiencia expresa qué porcentaje de la demanda se cubre con energía propia. En el escenario sin batería se obtiene dividiendo la suma del autoconsumo directo entre el consumo anual. El aprovechamiento útil de la producción utiliza otro denominador: la energía solar generada. Por ello, una misma instalación puede tener un aprovechamiento elevado y seguir necesitando una parte importante de electricidad de la red.')
eq('Autosuficiencia sin batería = energía directa / consumo total × 100')
eq('Aprovechamiento útil sin batería = energía directa / producción total × 100')
p('La igualdad entre producción y consumo anual no equivale a autosuficiencia completa. Una vivienda con demanda concentrada por la tarde y por la noche puede verter electricidad al mediodía y comprarla unas horas después. Esta falta de coincidencia temporal explica por qué el perfil horario es tan relevante como el número de paneles.')
p('El resultado sin batería se mantiene disponible durante el análisis de almacenamiento y el balance económico. Al comparar alternativas se conserva la misma demanda y la misma referencia de generación para atribuir las diferencias a los equipos o a la estrategia estudiada. La opción de continuar sin batería mantiene la compra de red necesaria; no presupone que la fotovoltaica cubra toda la vivienda.')

page()
h('4 6 Simulación de los casos con batería')
sub('4 6 1 Equipos compatibles y elección del usuario')
p('obtener_baterias_compatibles() filtra el catálogo según el inversor. analizar_baterias() simula las capacidades configuradas para esa familia y compara su reducción de compras con el caso sin batería. La compatibilidad técnica permite estudiar el equipo, pero no demuestra su conveniencia económica. En la valoración que utiliza la pantalla actual se muestran coste, ahorro adicional y retorno simple sin eliminar capacidades por un umbral fijo de años. La incorporación al proyecto depende de la elección explícita del usuario.')
p('La función actualizar_seleccion_bateria() conserva una selección anterior solo si sigue perteneciendo a los candidatos compatibles y fue elegida expresamente. Una propuesta o una previsualización no equivale a una compra confirmada. Esta separación evita añadir al presupuesto un equipo únicamente por aparecer destacado en una comparación.')
sub('4 6 2 Carga y descarga horarias')
p('simular_bateria() empieza con almacenamiento vacío y utiliza la capacidad útil del equipo como límite superior. Las eficiencias de carga y descarga son del 95 % cada una, lo que supone un rendimiento conjunto del 90,25 % para un ciclo completo. Son constantes del modelo. La potencia efectiva se limita con los datos disponibles de la batería y del inversor.')
p('En cada hora se atiende primero el consumo directo. Si queda generación, se calcula cuánta energía puede entrar en la batería sin superar ni el excedente, ni la potencia de carga, ni el espacio útil restante. Si aparece déficit, se descarga hasta donde permiten la demanda, la potencia de descarga y la energía disponible. La batería se carga con excedentes fotovoltaicos; el algoritmo no programa compras de red para arbitraje horario.')
eq('Entrada = mínimo [excedente, P carga × Δt, (capacidad − SOC) / η carga]')
eq('Entrega = mínimo [déficit, P descarga × Δt, SOC × η descarga]')
p('SOC representa la energía almacenada en kWh y Δt vale una hora. La entrada aumenta el SOC multiplicada por la eficiencia de carga; la energía entregada lo reduce dividida entre la eficiencia de descarga. La diferencia se contabiliza como pérdidas. Después de estas operaciones, el excedente restante se vierte y el déficit no cubierto se compra a la red.')
sub('4 6 3 Interpretación y comprobación de los flujos')
p('Un ejemplo permite comprobar el cálculo: con 4 kWh de excedente, una potencia de carga de 3,5 kW y capacidad libre suficiente, entran 3,5 kWh y se almacenan 3,325 kWh. Si después hay 4 kWh de demanda sin generación y la potencia de descarga es suficiente, se entregan 3,15875 kWh y se compran 0,84125 kWh. El vertido inicial es de 0,5 kWh y las pérdidas del ciclo suman 0,34125 kWh.')
p('La capacidad útil indica cuánta energía puede almacenarse a la vez; la energía anual entregada suma muchas cargas y descargas. Para el caso con batería, la autosuficiencia utiliza energía directa más energía entregada a la vivienda. Esta última ya descuenta las pérdidas. El SOC final se conserva en el balance y no se contabiliza como consumo cubierto ni como ahorro realizado.')

page()
h('4 7 Presupuesto y comparación económica')
sub('4 7 1 Valoración de compras y excedentes')
p('core/economia.py transforma los flujos horarios en importes utilizando los precios de compra y compensación de la tarifa seleccionada. calcular_compra_red() asigna a cada compra el precio de su periodo. El calendario diferencia horas, fines de semana y festivos previstos en el modelo. Los datos de tarifa son valores configurados y no una consulta de precios en tiempo real.')
eq('Coste de compra = Σ [compra de red en la hora h × precio de la hora h]')
p('calcular_escenario() agrupa los resultados por meses para aplicar la compensación. El valor de los excedentes se limita en la compensación directa al coste de la energía comprada del periodo. Cuando la tarifa incluye monedero o Solar Wallet, el resto se trata conforme a las reglas programadas sobre acumulación, uso y límites de saldo. El dinero pendiente en el monedero al cerrar el año no se cuenta como ahorro ya realizado.')
p('Esta liquidación mensual evita compensar libremente un excedente de verano con cualquier compra anual. También permite distinguir la energía vertida, su valoración económica, la compensación aplicada en factura y el saldo utilizado. El modelo no reproduce una factura fiscal completa, por lo que los precios de energía, los importes fijos y la inversión deben utilizar una base fiscal coherente.')
sub('4 7 2 Ahorro de la instalación y ahorro adicional de la batería')
p('analizar_economia() reúne el caso sin instalación, el caso fotovoltaico sin almacenamiento y los casos con batería. El ahorro total de una instalación es la diferencia entre la factura modelada sin fotovoltaica y la del escenario elegido. En cambio, el ahorro adicional de la batería compara dos instalaciones con la misma fotovoltaica: una con almacenamiento y otra sin él.')
eq('Ahorro adicional batería = factura FV sin batería − factura FV con batería')
p('La comparación descuenta la compensación que deja de percibirse al almacenar energía. Por tanto, no basta con multiplicar toda la energía entregada por el precio de compra. El valor económico depende del momento de las compras evitadas, del precio de los excedentes y del monedero realmente utilizado. Una mayor autosuficiencia puede coexistir con un ahorro adicional pequeño.')
sub('4 7 3 Inversión y retorno simple')
p('Las partidas del presupuesto distinguen paneles, inversor, estructura, cableado y protecciones, montaje, legalización y otros gastos. core/precios_mercado.py aporta referencias para estimar costes y core/presupuesto.py mantiene nombres comunes entre la interfaz y el informe. Estas referencias permiten comparar escenarios, pero no constituyen una oferta de instalación.')
eq('Retorno simple = inversión considerada / ahorro anual positivo')
p('La valoración preliminar de batería utiliza el coste estimado del equipo y su ahorro incremental; no incorpora automáticamente instalación ni IVA. El retorno total de una instalación debe usar la inversión completa correspondiente. Si el ahorro no es positivo, el programa no obtiene un plazo de recuperación positivo. El cociente es un retorno simple: no incluye descuento financiero, evolución futura de tarifas, degradación ni sustituciones.')

page()
h('4 8 Gestión de resultados y alcance del modelo')
sub('4 8 1 Guardado y coherencia de los datos')
p('La persistencia se concentra en core/ranura_guardado.py, que escribe y lee una ranura local JSON. La función de guardado general de main.py toma una instantánea de los datos confirmados y evita guardar el proyecto mientras existan ediciones pendientes de confirmar en los apartados. Para que los cálculos permanezcan relacionados con sus entradas, el código utiliza una firma de datos y mecanismos de invalidación.')
p('Cambiar coordenadas, geometría, consumo o parámetros solares puede dejar sin validez la producción, el dimensionamiento y los resultados posteriores. invalidar_instalacion() elimina los cálculos dependientes y conserva las entradas previstas para facilitar el nuevo cálculo. Así se reduce el riesgo de presentar una batería o una factura obtenidas para otra configuración.')
p('En la función de carga actualmente implementada en main.py se recuperan la ubicación y el tejado, se vuelve al primer paso y se reinician los apartados posteriores. Por tanto, escribir una instantánea amplia al guardar no equivale a restaurar automáticamente toda la simulación al cargar. Esta diferencia delimita el comportamiento de la versión descrita.')
p('Una vez completado el balance económico, core/informe_breve.py genera un resumen PDF con los equipos, la tarifa y los resultados disponibles. La exportación presenta cálculos ya realizados; no ejecuta un modelo independiente que sustituya al dimensionamiento o al balance horario.')
sub('4 8 2 Comprobaciones de coherencia')
p('La revisión del modelo puede apoyarse en identidades energéticas que deben cumplirse en cada escenario. Sin batería, consumo = energía directa + compra de red. Con batería, consumo = energía directa + entrega de batería + compra de red. La producción se reparte entre energía directa, entrada a batería y excedentes. Además, entrada a batería − entrega = pérdidas + variación del almacenamiento.')
p('También debe verificarse que el SOC permanece entre cero y la capacidad útil, que las series temporales son compatibles y que los valores de energía no son negativos. El ejemplo del apartado 4 6 permite comprobar de forma independiente los límites de potencia y las eficiencias. Estas revisiones comprueban la coherencia interna del cálculo; una validación experimental requeriría contrastar resultados con mediciones reales de la instalación.')
sub('4 8 3 Hipótesis y límites de interpretación')
p('La resolución horaria no representa los picos de potencia ni los intercambios que ocurren dentro de cada hora. La aproximación geométrica no sustituye un plano de montaje y no estudia todas las sombras locales. Los hábitos estimados, la extrapolación de archivos parciales y la posible diferencia entre año solar y año de consumo introducen incertidumbre en la coincidencia entre producción y demanda.')
p('La batería se representa con capacidad y eficiencias constantes, sin envejecimiento ni una curva térmica de rendimiento. El recorte se aplica antes del almacenamiento y no se modela su recuperación en corriente continua mediante un inversor híbrido. Los resultados económicos dependen de las tarifas y costes introducidos. Bajo estas hipótesis, el programa permite comparar alternativas de forma trazable y preparar los casos de estudio, pero la ejecución de una instalación requiere completar su diseño técnico y presupuesto real.')

doc.core_properties.title = 'Metodología y funcionamiento del programa de autoconsumo fotovoltaico'
doc.core_properties.subject = 'Punto 4 del informe con escenarios con y sin batería'
doc.core_properties.author = ''
doc.core_properties.keywords = 'fotovoltaica, Python, batería, simulación horaria, metodología'
for root in [doc.styles.element, doc.element]:
    for border in list(root.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption']:
    rf = doc.styles[name].element.get_or_add_rPr().find(qn('w:rFonts'))
    if rf is not None:
        for attr in list(rf.attrib):
            if 'Theme' in attr:
                del rf.attrib[attr]
        for attr in ['ascii', 'hAnsi', 'eastAsia', 'cs']:
            rf.set(qn('w:'+attr), 'Times New Roman')
doc.save(OUT)
print(OUT)
print('Palabras aproximadas:', sum(len(p.text.split()) for p in doc.paragraphs))
