from pathlib import Path
base = Path(__file__).resolve().parent
exec((base / 'crear_documento.py').read_text(encoding='utf-8').split("doc.add_paragraph('4.2.")[0])
from docx.enum.table import WD_TABLE_ALIGNMENT
normal.font.size = Pt(11)
normal.paragraph_format.line_spacing = 1.08
normal.paragraph_format.space_after = Pt(6)
doc.styles['Heading 1'].font.size = Pt(15)
doc.styles['Heading 1'].font.bold = True
doc.styles['Heading 1'].paragraph_format.space_after = Pt(9)
doc.styles['Heading 2'].paragraph_format.space_before = Pt(8)
doc.styles['Heading 2'].font.size = Pt(12)
doc.styles['Caption'].font.bold = False

def section(text): doc.add_paragraph(text,'Heading 1')
def page(): doc.add_page_break()
def table(headers, rows, widths):
    t = doc.add_table(rows=1, cols=len(headers)); t.autofit=False
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i,a in enumerate(headers): t.rows[0].cells[i].text=a
    for row in rows:
        cells=t.add_row().cells
        for i,a in enumerate(row): cells[i].text=a
    for ri,row in enumerate(t.rows):
        cant=OxmlElement('w:cantSplit'); row._tr.get_or_add_trPr().append(cant)
        for ci,c in enumerate(row.cells):
            c.width=Cm(widths[ci]); pr=c._tc.get_or_add_tcPr()
            borders=OxmlElement('w:tcBorders')
            for edge in ['top','left','bottom','right']:
                e=OxmlElement('w:'+edge); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:color'),'D9D9D9'); borders.append(e)
            pr.append(borders)
            if ri==0:
                sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),'E5E5E5'); pr.append(sh)
            for x in c.paragraphs:
                x.paragraph_format.space_after=Pt(4); x.paragraph_format.space_before=Pt(4)
                x.paragraph_format.line_spacing=1.02
                for r in x.runs: r.font.size=Pt(10); r.bold=ri==0
    repeat=OxmlElement('w:tblHeader'); t.rows[0]._tr.get_or_add_trPr().append(repeat)
    return t

doc.add_paragraph('4. Metodología y herramientas de cálculo','Title')
p('El estudio se apoya en una aplicación desarrollada en Python que integra la preparación del consumo eléctrico, el dimensionamiento de la instalación fotovoltaica y la comparación de escenarios con y sin almacenamiento. Este capítulo describe el procedimiento y las funciones que transforman los datos de entrada en resultados técnicos y económicos. Los valores concretos de la instalación y la interpretación de sus resultados se presentan en el caso de estudio.')
section('4.1. Metodología de cálculo')
p('El procedimiento comienza con la ubicación y la definición del tejado. El usuario introduce o determina sus dimensiones, inclinación y orientación e incorpora la demanda eléctrica de la vivienda. A partir de estas entradas, se obtiene una estimación del recurso solar y de la producción mediante PVGIS.')
p('El dimensionamiento combina tres condiciones: producción esperada, espacio disponible y compatibilidad eléctrica. Se plantea una alternativa orientada a igualar el consumo anual y otra de mayor potencia compatible con el tejado y los equipos del catálogo. La igualdad entre producción y consumo anual se utiliza como referencia inicial y no implica que exista cobertura de la demanda en cada hora.')
p('Tras seleccionar los módulos y el inversor, se comprueban los límites eléctricos y la influencia de la temperatura. La producción y el consumo se comparan después en intervalos horarios para calcular la energía utilizada directamente, los excedentes y las compras a la red. La incorporación de la batería modifica estos flujos según su capacidad, potencia y pérdidas.')
p('La última etapa convierte los flujos en costes y ahorros según la tarifa seleccionada. Los criterios principales de comparación son el aprovechamiento energético, la autosuficiencia, el ahorro anual y el retorno simple. Se conserva la misma demanda de referencia para que las diferencias entre escenarios respondan a la configuración estudiada.')
flow=Image.new('RGB',(1500,390),'white'); dr=ImageDraw.Draw(flow)
ff=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',26)
labels=['Ubicación y\nconsumo','Producción\ncon PVGIS','Módulos e\ninversor','Simulación\ncon y sin batería','Comparación\neconómica']
for i,label in enumerate(labels):
    x=15+i*300
    dr.rounded_rectangle((x,90,x+265,245),radius=12,fill='#F1F1F1',outline='#777777',width=2)
    for j,line in enumerate(label.splitlines()): dr.text((x+132,125+j*36),line,font=ff,fill='black',anchor='mt')
    if i<4:
        dr.line([(x+265,168),(x+295,168)],fill='#555555',width=4)
        dr.polygon([(x+295,168),(x+283,160),(x+283,176)],fill='#555555')
flow.save(OUT/'flujo_capitulo4.png')
doc.add_picture(str(OUT/'flujo_capitulo4.png'),width=Cm(16))
doc.add_paragraph('Figura 4.1. Secuencia general de cálculo. Fuente: elaboración propia.','Caption')
p('La separación entre dimensionamiento anual y simulación horaria permite distinguir la capacidad de generación de la instalación del momento en que esa energía resulta útil para la vivienda.')

page()
section('4.2. Descripción y funcionamiento del programa')
h('4.2.1. Organización del código e intercambio de datos')
p('La aplicación utiliza Flet para construir la interfaz gráfica. El archivo main.py inicia y coordina el recorrido del asistente. Las pantallas se encuentran principalmente en pasos, mientras que las funciones de cálculo se concentran en core. Esta distribución facilita localizar las operaciones y revisar cada bloque sin recorrer el código de la interfaz.')
table(['Elemento','Responsabilidad'],[
('main.py','Coordinación, navegación y conservación de los datos de la sesión.'),
('pasos/ y ui/','Pantallas, controles, navegación visual y estilos.'),
('core/','Tratamiento del consumo, dimensionamiento, análisis térmico, simulación y economía.'),
('api/','Peticiones a PVGIS y servicios meteorológicos.'),
('datos/','Catálogos de equipos, tarifas y referencias de consumo.'),
('servicios/','Generación y servicio de mapas utilizados por la aplicación.'),
('tests/ y scripts/','Pruebas automatizadas y ejemplos reproducibles.')],[3.2,12.8])
doc.add_paragraph('Tabla 4.1. Organización principal del proyecto. Fuente: elaboración propia.','Caption')
p('El diccionario datos conserva la información de la sesión por bloques. El siguiente esquema muestra las claves principales de forma ilustrativa; no reproduce la inicialización completa del programa.')
code('datos = {\n    "ubicacion": {...},\n    "solar": {...},\n    "consumo": {...},\n    "dimensionado": {...},\n    "bateria": {...},\n    "balance_economico": {...}\n}', 'Código 4.1. Esquema de organización de los datos de la sesión.')
p('Por ejemplo, dimensionado contiene la selección de módulos, el número de paneles, la potencia y el inversor. El análisis de baterías recibe esta información para filtrar equipos compatibles y simular el almacenamiento. El bloque económico utiliza después las compras y los excedentes calculados, evitando sustituirlos por una comparación de totales anuales.')
p('Las funciones de generación de resultados presentan información ya calculada. En particular, informe_breve.py prepara un resumen PDF. La persistencia local se gestiona mediante ranura_guardado.py; main.py decide qué información se conserva y reinicia los resultados posteriores al guardar únicamente la ubicación y el tejado.')

page()
h('4.2.2. Preparación de la demanda eléctrica')
p('El módulo consumo.py interpreta las columnas del archivo de consumo, los valores numéricos, las fechas y las horas. A continuación, perfil_consumo.py prepara una serie adecuada para la comparación con la generación. Una curva horaria válida se prioriza frente a los perfiles estimados.')
p('Cuando se utiliza una distribución de referencia, sus coeficientes se escalan para conservar el consumo anual introducido. La operación puede resumirse mediante el siguiente fragmento, aplicable a coeficientes no negativos cuya suma sea positiva.')
code('total = sum(coeficientes)\nif total <= 0:\n    raise ValueError("El perfil de referencia no es válido.")\nfactor = consumo_anual_kwh / total\nperfil = [max(0.0, c * factor) for c in coeficientes]', 'Código 4.2. Síntesis de la normalización de un perfil de consumo.')
p('La aplicación distingue los datos medidos de los estimados. Los perfiles de hábitos disponibles pueden utilizar referencias residenciales Barcelona–Datadis y mecanismos de respaldo identificados. Estas distribuciones representan escenarios de demanda, no medidas de la vivienda estudiada. Su forma horaria condiciona el autoconsumo y el aprovechamiento del almacenamiento.')
h('4.2.3. Capacidad del tejado y número de módulos')
p('La función calcular_capacidad_tejado() compara la disposición vertical y horizontal de los paneles. El número admisible en una dimensión tiene en cuenta la longitud del módulo y la separación entre elementos. Con los datos válidos, la expresión utilizada se resume así:')
code('n = math.floor(\n    (dimension_disponible + separacion)\n    / (dimension_modulo + separacion)\n)', 'Código 4.3. Número de módulos que caben en una dimensión.')
p('El cálculo aplica una separación de 0,0065 m entre módulos. Se multiplican las filas y columnas de cada disposición para determinar la capacidad geométrica. Esta representación se basa en las dimensiones utilizadas por el programa y no describe individualmente obstáculos o sombras sobre la cubierta.')
p('La estimación energética utiliza la producción específica de PVGIS y la potencia de cada módulo. El número necesario para igualar el consumo anual se redondea al entero superior:')
code('produccion_especifica = produccion_pvgis / potencia_pvgis\nproduccion_panel = potencia_panel_kwp * produccion_especifica\nnumero_paneles = math.ceil(consumo_anual / produccion_panel)', 'Código 4.4. Síntesis del dimensionamiento por energía anual.')
p('La alternativa de mayor potencia busca el máximo número de módulos que cabe y admite un inversor disponible. La propuesta por consumo se comprueba frente a la capacidad física y a las restricciones eléctricas; el cálculo no garantiza que toda la energía producida se utilice en la vivienda.')

page()
h('4.2.4. Configuración de cadenas y selección del inversor')
p('El módulo dimensionado.py evalúa cadenas de módulos conectados en serie y su distribución entre seguidores del punto de máxima potencia, MPPT. La función calcular_limites_string() determina el rango admisible de módulos por cadena considerando las tensiones corregidas por temperatura.')
code('n_min = math.ceil(mppt_min_diseno / vmpp_caliente)\nn_max_mppt = math.floor(mppt_max_diseno / vmpp_frio)\nn_max_voc = math.floor(max_tension / voc_frio)\nn_max = min(n_max_mppt, n_max_voc)', 'Código 4.5. Síntesis de los límites de módulos en serie.')
p('El límite inferior asegura una tensión suficiente en condiciones de calor. Los límites superiores controlan tanto el rango MPPT como la tensión máxima de entrada en frío. Para la tensión mínima de diseño, el código utiliza el mayor valor entre el mínimo MPPT y el mínimo nominal registrado en el catálogo.')
p('La función buscar_configuracion_strings() busca una distribución compatible con las entradas del inversor. Además de las tensiones, comprueba las corrientes de funcionamiento y de cortocircuito; para esta última se aplica un factor de seguridad de 1,25. La función evaluar_inversor() reúne estas comprobaciones y distingue los casos no válidos de los compatibles con advertencias.')
p('La adecuación de potencia se valora con un margen de propuesta del ±10 % respecto a la potencia fotovoltaica. Se trata de un criterio del proyecto y no de un límite universal del fabricante. El código también diferencia límites máximos y potencias recomendadas del generador, por lo que una advertencia no equivale necesariamente a incompatibilidad eléctrica. La selección final se limita a los modelos y familias habilitados en el catálogo.')
h('4.2.5. Modelo térmico de los módulos')
p('El módulo analisis_termico.py estima la temperatura de célula mediante la aproximación NOCT y corrige las características eléctricas respecto a 25 °C. Para la potencia máxima, las operaciones principales son:')
code('temperatura_celda = (\n    temperatura_ambiente + irradiancia * (noct - 20) / 800\n)\npmax = pmax_stc * (\n    1 + (coef_pmax / 100) * (temperatura_celda - 25)\n)', 'Código 4.6. Estimación térmica y corrección de potencia.')
p('La irradiancia se expresa en W/m², las temperaturas en °C y el coeficiente de potencia en %/°C. Se aplican correcciones equivalentes a la tensión de circuito abierto y a la corriente de cortocircuito. Este bloque permite estudiar condiciones térmicas y apoyar el dimensionamiento eléctrico; no se presenta como una nueva corrección anual de la energía obtenida mediante PVGIS.')
p('Cuando el catálogo no contiene el coeficiente térmico de la tensión de máxima potencia, _coef_vmpp() lo estima a partir del coeficiente de tensión de circuito abierto y de la relación entre ambas tensiones. Esta aproximación debe considerarse al interpretar las comprobaciones.')

page()
h('4.2.6. Simulación energética con y sin batería')
p('El balance se realiza con series de energía en kWh por intervalo horario. La función ajustar_perfiles() comprueba sus longitudes y adapta los años bisiestos. La producción puede limitarse a la potencia nominal del inversor mediante limitar_produccion(), como aproximación del recorte de salida.')
p('Sin almacenamiento, la función calcular_balance_sin_bateria() utiliza la generación para cubrir primero la demanda simultánea. Lo que sobra se vierte y lo que falta se compra a la red.')
code('for consumo_hora, fv_hora in zip(consumo, fv):\n    directo = min(consumo_hora, fv_hora)\n    excedente = max(fv_hora - consumo_hora, 0.0)\n    deficit = max(consumo_hora - fv_hora, 0.0)', 'Código 4.7. Reparto horario básico de producción y demanda.')
p('Antes de simular el almacenamiento, obtener_baterias_compatibles() filtra el catálogo según el inversor. La función simular_bateria() conserva la energía almacenada, denominada soc y expresada en kWh. La carga queda limitada por el excedente, el espacio libre y la potencia efectiva del conjunto batería–inversor.')
code('energia_a_bateria = min(\n    excedente,\n    (capacidad - soc) / EFICIENCIA_CARGA,\n    potencia_carga * INTERVALO_HORAS\n)\nsoc += energia_a_bateria * EFICIENCIA_CARGA', 'Código 4.8. Síntesis de la carga con límite de potencia conocido.')
p('Para descargar se limita la energía entregada según el déficit, la energía disponible después de pérdidas y la potencia de descarga. La reducción del almacenamiento considera la energía extraída antes de dichas pérdidas.')
code('energia_desde_bateria = min(\n    deficit,\n    soc * EFICIENCIA_DESCARGA,\n    potencia_descarga * INTERVALO_HORAS\n)\nsoc -= energia_desde_bateria / EFICIENCIA_DESCARGA', 'Código 4.9. Síntesis de la descarga con límite de potencia conocido.')
p('Los fragmentos representan los casos en que se cumplen las condiciones de carga o descarga y existen límites de potencia definidos; las funciones originales incorporan las comprobaciones correspondientes. La simulación parte de almacenamiento vacío y utiliza eficiencias de carga y descarga del 95 %. Como protección numérica, soc se mantiene entre cero y la capacidad útil.')
p('La demanda pendiente después de la descarga se compra a la red y el excedente no almacenado se vierte. Las series resultantes se conservan para el análisis económico. La autosuficiencia se calcula como la energía suministrada a la demanda mediante fotovoltaica directa y batería, dividida entre el consumo total.')

page()
h('4.2.7. Evaluación económica y presentación de resultados')
p('El módulo economia.py transforma los flujos horarios en costes. La función calcular_compra_red() asigna cada intervalo a un periodo tarifario y multiplica la energía importada por el precio correspondiente. La operación elemental es:')
code('coste_hora = energia_red_hora * precio_compra_hora', 'Código 4.10. Operación básica de valoración de la energía comprada.')
p('El calendario tarifario implementado diferencia horas, fines de semana y determinados festivos. Pueden incorporarse otros días mediante la configuración de tarifa. La validez del coste calculado depende de que los precios, los festivos aplicables y las condiciones introducidas representen el escenario estudiado.')
p('La función calcular_escenario() agrupa las compras y los excedentes por meses. La compensación se limita según las condiciones del modelo y, cuando la tarifa lo permite, se gestiona el monedero virtual. Se distingue entre saldo generado, saldo aplicado a la factura y saldo pendiente, de modo que el saldo no utilizado no se contabiliza como ahorro realizado.')
p('El coste modelado incluye las partidas configuradas en la tarifa. No constituye una reproducción fiscal completa de una factura, y los precios y costes deben utilizar una base fiscal coherente. El tratamiento mensual es necesario porque una compensación calculada únicamente con valores anuales podría atribuir un aprovechamiento económico que no corresponde a las condiciones simuladas.')
p('La función completar_rentabilidad() calcula el ahorro frente al escenario de referencia sin instalación. Cuando el ahorro y la inversión son positivos, obtiene el periodo de retorno simple.')
code('ahorro = (\n    escenario_base["coste_factura_modelada_eur"]\n    - escenario["coste_factura_modelada_eur"]\n)\ninversion = escenario["inversion_eur"]\namortizacion = (\n    inversion / ahorro if ahorro > 0 and inversion > 0\n    else None\n)', 'Código 4.11. Síntesis del cálculo del ahorro y del retorno simple.')
p('El resultado None indica que no se obtiene un plazo de recuperación mediante esa relación. No debe sustituirse por un retorno nulo, ya que este sugeriría recuperación inmediata. El cálculo del ahorro de la batería respecto al caso fotovoltaico sin almacenamiento utiliza una referencia distinta del ahorro total de la instalación frente a la vivienda sin generación.')
p('La interfaz reúne tablas, gráficos e indicadores para comparar escenarios. La función generar_resumen_pdf(), implementada en informe_breve.py, utiliza los resultados disponibles para preparar un documento breve con los equipos y el balance del proyecto. Esta fase presenta los resultados, sin volver a ejecutar de manera independiente los modelos de dimensionamiento y simulación.')
p('El retorno simple facilita la comparación bajo las hipótesis adoptadas, pero no equivale a un análisis financiero descontado: no incorpora por sí mismo la evolución de precios, la degradación, la sustitución de equipos ni el valor temporal del dinero.')

page()
section('4.3. PVGIS y estimación de la producción fotovoltaica')
h('4.3.1. Construcción y gestión de las consultas')
p('La función consultar_pvgis_api(), situada en api/pvgis_client.py, construye la consulta con la ubicación, la geometría de la instalación y las condiciones del sistema. El programa envía los datos a través de requests y procesa la respuesta en formato JSON. El siguiente fragmento recoge una parte de los parámetros; la petición completa incluye también el periodo y las opciones de cálculo.')
code('params = {\n    "latitude": float(lat),\n    "longitude": float(lon),\n    "surface_tilt": float(angle),\n    "surface_orientation": (float(aspect) + 180.0) % 360.0,\n    "system_efficiency": (100.0 - float(loss)) / 100.0,\n    "peak-power": float(peakpower),\n}', 'Código 4.12. Selección de parámetros enviados a la API.')
p('La conversión de orientación adapta el convenio de la aplicación al utilizado en la petición. Las pérdidas porcentuales se expresan como factor de eficiencia. En la consulta mensual, el código configura el periodo 2014–2024, la fuente SARAH-3, la opción cSi:Free standing y el modelo de potencia Huld 2011. Estas opciones describen la configuración implementada y deben distinguirse de los valores particulares del caso de estudio.')
p('La petición establece un tiempo máximo de espera de 60 segundos. Si recibe una respuesta HTTP 200, devuelve los datos junto con una indicación de éxito; en caso contrario devuelve un mensaje de error. Las excepciones también se capturan para comunicar el fallo al flujo de la aplicación.')
h('4.3.2. Producción específica y serie horaria')
p('Los resultados mensuales permiten caracterizar la producción y obtener la producción específica mediante la relación entre energía anual y potencia consultada. Esta magnitud alimenta las alternativas de dimensionamiento descritas en el apartado 4.2.3.')
p('Para estudiar el autoconsumo y la batería, consultar_pvgis_horario() solicita un año de producción con resolución horaria para la potencia dimensionada. La función intenta utilizar el año de referencia del consumo y, si no obtiene una respuesta válida, prueba otros años previstos en el código. El año finalmente utilizado puede diferir del calendario de simulación.')
h('4.3.3. Adaptación al calendario de consumo')
p('La función perfil_pvgis_local() transforma las fechas UTC a las casillas horarias del calendario local. Distingue el desplazamiento de Canarias, aplica el cambio estacional, suma la energía cuando se repite una hora y mantiene a cero la hora inexistente. También excluye el 29 de febrero para obtener la serie de 365 días utilizada por la simulación.')
p('Esta preparación permite comparar generación y consumo con una referencia temporal común. Sin embargo, reasignar un año meteorológico a otro calendario no reproduce un año observado conjuntamente. Los datos de PVGIS siguen siendo estimaciones y su correspondencia con una vivienda concreta depende de las condiciones representadas por la consulta.')

page()
section('4.4. Verificación y limitaciones del programa')
h('4.4.1. Comprobaciones de coherencia')
p('La verificación combina controles durante la ejecución y pruebas automatizadas. ajustar_perfiles() exige series compatibles; los cálculos eléctricos rechazan datos insuficientes o configuraciones que no respetan los límites evaluados. Estas comprobaciones revisan el funcionamiento del modelo y no equivalen a una validación experimental de toda la aplicación.')
p('Las pruebas de almacenamiento comprueban que el consumo se cubre mediante fotovoltaica directa, batería y red, y que la producción se reparte entre consumo directo, entrada a batería y excedentes. También verifican las pérdidas y la energía almacenada al final de la simulación. Una condición comprobada para todos los intervalos es:')
code('self.assertTrue(all(\n    0 <= s <= b["capacidad_util_kwh"]\n    for s in b["soc_horario_kwh"]\n))', 'Código 4.13. Comprobación automatizada de los límites de almacenamiento.')
p('Como prueba controlada se utilizan 4 kWh de generación en una hora sin consumo, seguidos de una demanda de 4 kWh sin generación. Con un límite de carga de 3,5 kW y eficiencias del 95 %, se obtienen los valores de la tabla 4.2, que se contrastan con simular_bateria().')
table(['Magnitud','Valor esperado'],[
('Energía de entrada a la batería','3,5 kWh'),
('Energía almacenada tras la carga','3,325 kWh'),
('Energía entregada a la demanda','3,15875 kWh'),
('Excedente vertido y compra posterior','0,5 kWh y 0,84125 kWh')],[11,5])
doc.add_paragraph('Tabla 4.2. Valores del ejemplo de verificación de carga y descarga. Fuente: elaboración propia.','Caption')
p('El proyecto incorpora además pruebas sobre conservación del consumo anual en perfiles estimados, coherencia del retorno de la batería y ausencia de recomendación cuando no existen excedentes aprovechables. Estas pruebas cubren escenarios concretos y no garantizan por sí solas todos los posibles datos de entrada.')
h('4.4.2. Hipótesis y alcance de los resultados')
p('La resolución horaria no representa los picos ni los intercambios internos de cada hora. Los perfiles estimados y la posible utilización de un año meteorológico distinto del consumo introducen incertidumbre en la coincidencia temporal de generación y demanda.')
p('La batería se modela con eficiencias y capacidad útil constantes y parte de almacenamiento vacío. No se representa el envejecimiento durante la simulación. La producción se limita mediante la potencia nominal del inversor, sin representar la recuperación en corriente continua del recorte mediante un sistema híbrido.')
p('El cálculo geométrico no identifica individualmente obstáculos ni sombras locales de la cubierta. Los coeficientes térmicos ausentes pueden requerir aproximaciones y la selección se restringe al catálogo habilitado. Las comprobaciones implementadas no sustituyen el diseño técnico completo de una instalación ejecutable.')
p('El resultado económico depende de las tarifas y costes introducidos, de una base fiscal coherente y de las reglas de compensación modeladas. El retorno simple no contempla por sí mismo flujos descontados ni costes futuros de sustitución. Por ello, los resultados deben interpretarse como una comparación de escenarios bajo hipótesis declaradas.')

for root in [doc.styles.element, doc.element]:
    for border in list(root.iter(qn('w:pBdr'))): border.getparent().remove(border)
doc.core_properties.title='Metodología y herramientas de cálculo del programa fotovoltaico'
doc.core_properties.subject='Capítulo 4 ampliado del TFG'
doc.core_properties.author=''
output=OUT/'Capitulo_4_metodologia_y_codigo_ampliado.docx'
doc.save(output)
print(output)
