from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path

out = Path('output/conclusiones_revision')
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.5)
sec.left_margin = sec.right_margin = Cm(2.5)
normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal.font.size = Pt(12)
normal.font.color.rgb = RGBColor(0,0,0)
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(8)
normal.paragraph_format.widow_control = True
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
for name, size in [('Title',18), ('Heading 1',14)]:
    st = doc.styles[name]
    st.font.name = 'Times New Roman'
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = RGBColor(0,0,0)
    st.paragraph_format.space_before = Pt(12)
    st.paragraph_format.space_after = Pt(10)
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
lang = OxmlElement('w:lang'); lang.set(qn('w:val'), 'es-ES')
normal.element.get_or_add_rPr().append(lang)
doc.core_properties.title = 'Conclusiones y trabajo futuro'
doc.core_properties.subject = 'Asistente para el estudio preliminar del autoconsumo fotovoltaico residencial'
doc.core_properties.author = ''

def p(text):
    doc.add_paragraph(text)

doc.add_paragraph('6 Conclusiones y trabajo futuro', 'Title')
doc.add_paragraph('6.1 Conclusiones', 'Heading 1')
p('Este Trabajo de Fin de Grado ha permitido desarrollar una primera versión funcional de un asistente para facilitar el estudio preliminar de una instalación fotovoltaica de autoconsumo en una vivienda. La propuesta se dirige a personas sin conocimientos especializados y busca ayudarles a identificar los datos necesarios, explorar distintas configuraciones e interpretar sus resultados energéticos y económicos.')
p('La aplicación integra las principales etapas del estudio en un recorrido guiado, desde la selección del emplazamiento hasta la comparación de alternativas. Para ello, se han combinado la programación en Python, una interfaz gráfica desarrollada con Flet y la consulta de datos de producción solar mediante la API de PVGIS. Esta integración permite automatizar los cálculos, dimensionar los módulos y realizar comprobaciones de compatibilidad con el inversor a partir de la información introducida.')
p('Una de las aportaciones del trabajo es la posibilidad de analizar alternativas con y sin batería dentro de la misma aplicación. Esta comparación permite estudiar cómo influyen el consumo de la vivienda y el almacenamiento en el aprovechamiento de la producción fotovoltaica y en el ahorro estimado. La valoración de las alternativas depende tanto de la energía generada como del momento en que se consume y del valor económico de la energía aprovechada, almacenada o vertida a la red.')
p('La organización de las pantallas y las explicaciones que acompañan al proceso pretenden facilitar la comprensión de los resultados. El asistente busca que el usuario pueda familiarizarse con los componentes de una instalación y con las decisiones que condicionan su funcionamiento. La claridad del recorrido y su utilidad para personas sin experiencia deberán evaluarse mediante pruebas con usuarios.')
p('El alcance de la herramienta es el de una evaluación preliminar. Las estimaciones dependen de los datos introducidos y de las hipótesis de cálculo adoptadas, por lo que será necesario contrastarlas con registros de instalaciones reales para valorar su precisión. Además, la importación de consumos y la explicación del funcionamiento de las baterías requieren un mayor desarrollo.')
p('Desde el punto de vista del desarrollo, el proyecto ha requerido relacionar conocimientos de energía fotovoltaica, programación y diseño de interfaces. El resultado ofrece una base funcional sobre la que continuar mejorando tanto el análisis técnico como la presentación de la información al usuario.')

doc.add_page_break()
doc.add_paragraph('6.2 Cumplimiento de objetivos', 'Heading 1')
p('El objetivo principal del trabajo era desarrollar un asistente que facilitara una primera aproximación al autoconsumo fotovoltaico a personas sin conocimientos especializados. Este objetivo se ha materializado en una aplicación que organiza las etapas principales del estudio y permite avanzar desde los datos de la vivienda hasta la comparación de alternativas. Su cumplimiento se refiere a la implementación de esta base funcional; la facilidad de uso y la comprensión de los resultados deberán comprobarse con usuarios potenciales.')
p('En cuanto a la obtención de datos de producción, se ha integrado la consulta a PVGIS para incorporar al estudio estimaciones asociadas al emplazamiento seleccionado. Esto permite utilizar una fuente de información común dentro del procedimiento de cálculo y evita que el usuario tenga que realizar esa consulta por separado.')
p('Respecto al análisis de la instalación, se han implementado el dimensionamiento de módulos, las comprobaciones de compatibilidad con el inversor y el análisis del funcionamiento con y sin batería. Estas funciones permiten plantear y comparar configuraciones dentro del mismo entorno.')
p('La evaluación económica implementada complementa el análisis energético y proporciona información para valorar las alternativas según la inversión y el ahorro estimados. Los resultados deben interpretarse de acuerdo con las condiciones y las hipótesis consideradas en el cálculo.')
p('En relación con el acompañamiento del usuario, se ha desarrollado una interfaz que estructura la introducción de datos y la consulta de resultados. No obstante, este aspecto necesita una evaluación específica que permita comprobar si la navegación, el lenguaje y las explicaciones resultan claros para el público al que se dirige la herramienta.')
p('Por tanto, el trabajo ha permitido implementar las funciones principales de la propuesta y establecer una base para su ampliación. Permanecen pendientes la mejora de la importación de consumos, el desarrollo de las explicaciones sobre almacenamiento y la validación de la herramienta con usuarios e instalaciones reales.')

doc.add_page_break()
doc.add_paragraph('6.3 Mejoras futuras', 'Heading 1')
p('Las siguientes líneas de trabajo se centran en completar la introducción de datos, mejorar la comprensión de las propuestas y contrastar los resultados. Las primeras actuaciones deberían abordar las limitaciones detectadas y la evaluación de la herramienta con sus usuarios potenciales.')
items = [
('Mejora de la importación de archivos CSV', 'Ampliar la compatibilidad con los formatos de distintas distribuidoras y reforzar las comprobaciones de los datos cargados. Una vista previa y mensajes que expliquen cómo corregir los errores facilitarían la revisión del consumo antes de continuar con el estudio.'),
('Ampliación de las explicaciones sobre baterías', 'Incorporar ejemplos y gráficos que muestren cuándo se carga y descarga la batería, qué parte del consumo permite cubrir y qué ahorro adicional se estima frente a una instalación sin almacenamiento. Estas explicaciones ayudarían a interpretar las diferencias entre las alternativas.'),
('Mejora de las recomendaciones finales', 'Presentar un resumen que explique los motivos de cada propuesta y sus principales ventajas y limitaciones. La comparación debería mostrar con claridad la inversión inicial, el ahorro estimado y el aprovechamiento energético para facilitar la valoración de las opciones.'),
('Personalización de las recomendaciones', 'Permitir que el usuario indique su prioridad, como reducir la inversión inicial, aumentar el ahorro o disminuir la compra de electricidad a la red. El asistente podría utilizar esta preferencia para ordenar las alternativas y explicar los compromisos que implica cada opción.'),
('Ayuda contextual durante el proceso', 'Añadir explicaciones breves junto a los datos solicitados y los resultados, con ejemplos de dónde obtener la información y cómo proceder cuando no se conoce. Esta ayuda permitiría resolver las dudas en el momento en que aparecen.'),
('Evaluación con usuarios potenciales', 'Realizar pruebas con personas sin conocimientos técnicos para identificar dificultades de navegación y comprensión. Sus observaciones permitirían revisar el lenguaje, la secuencia de las pantallas y la presentación de los resultados.'),
('Validación con instalaciones reales', 'Comparar las estimaciones del programa con registros de producción, consumo e intercambios con la red. Esta comparación permitiría cuantificar las desviaciones y revisar las hipótesis empleadas para mejorar la precisión del análisis.')
]
for title, text in items:
    par = doc.add_paragraph()
    par.add_run(title + '. ').bold = True
    par.add_run(text)
p('Estas mejoras permitirían ampliar las funciones del asistente y evaluar con mayor fundamento su precisión y su utilidad para orientar a usuarios sin conocimientos especializados.')
path = out / 'Conclusiones_y_trabajo_futuro_revisado.docx'
doc.save(path)
print(path.resolve())
print('Palabras:', sum(len(x.text.split()) for x in doc.paragraphs))
