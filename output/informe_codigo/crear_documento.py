from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin = sec.bottom_margin = Cm(2.2)
sec.left_margin = sec.right_margin = Cm(2.5)
for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption']:
    st = doc.styles[name]
    st.font.name = 'Times New Roman'
    st.font.color.rgb = RGBColor(0, 0, 0)
normal = doc.styles['Normal']
normal.font.size = Pt(11.5)
normal.paragraph_format.line_spacing = 1.12
normal.paragraph_format.space_after = Pt(7)
normal.paragraph_format.widow_control = True
doc.styles['Title'].font.size = Pt(17)
doc.styles['Title'].font.bold = True
doc.styles['Title'].paragraph_format.space_after = Pt(12)
doc.styles['Heading 2'].font.size = Pt(12)
doc.styles['Heading 2'].font.bold = True
doc.styles['Heading 2'].paragraph_format.space_before = Pt(9)
doc.styles['Heading 2'].paragraph_format.space_after = Pt(5)
doc.styles['Caption'].font.size = Pt(9)
doc.styles['Caption'].font.italic = True
doc.styles['Caption'].font.bold = False
doc.styles['Caption'].paragraph_format.space_after = Pt(8)

def p(text):
    x = doc.add_paragraph(text)
    x.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return x

def h(text):
    doc.add_paragraph(text, 'Heading 2')

def code(text, caption):
    lines = text.splitlines()
    for i, line in enumerate(lines):
        x = doc.add_paragraph()
        x.paragraph_format.space_after = Pt(0)
        x.paragraph_format.line_spacing = 1
        x.paragraph_format.keep_with_next = True
        x.paragraph_format.left_indent = Cm(.25)
        r = x.add_run(line)
        r.font.name, r.font.size = 'Consolas', Pt(9)
        sh = OxmlElement('w:shd'); sh.set(qn('w:fill'), 'F3F3F3')
        x._p.get_or_add_pPr().append(sh)
    x = doc.add_paragraph(caption, 'Caption')

doc.add_paragraph('4.2. Descripción y funcionamiento del programa', 'Title')
p('La herramienta se ha desarrollado en Python y utiliza Flet para construir la interfaz gráfica. El código se organiza en módulos que separan la interacción con el usuario, el acceso a los datos y los cálculos técnicos y económicos. Esta estructura permite seguir el proceso desde la definición de la vivienda hasta la comparación de los resultados con y sin almacenamiento.')
h('Organización del código')
p('El archivo main.py constituye el punto de entrada de la aplicación. Coordina la navegación entre pantallas y conserva la información de la sesión. Las pantallas se encuentran principalmente en pasos, mientras que las operaciones numéricas se concentran en core. La tabla 4.1 resume las responsabilidades de los principales elementos del proyecto.')
rows = [
('main.py', 'Inicio de la aplicación, navegación y coordinación de los datos de la sesión.'),
('pasos/', 'Pantallas de ubicación, datos solares, dimensionamiento, baterías y balance económico.'),
('core/', 'Preparación del consumo, dimensionamiento, análisis térmico, simulación energética y evaluación económica.'),
('api/', 'Consultas a PVGIS y a servicios meteorológicos externos.'),
('datos/', 'Catálogos de módulos, inversores y baterías, tarifas y referencias de consumo.'),
('ui/ y servicios/', 'Componentes visuales y estilos; generación y servicio de mapas.'),
('tests/ y scripts/', 'Pruebas automatizadas y utilidades para comprobaciones reproducibles.')]
t = doc.add_table(rows=1, cols=2)
t.autofit = False
t.columns[0].width, t.columns[1].width = Cm(3.2), Cm(12.8)
t.rows[0].cells[0].text = 'Elemento'
t.rows[0].cells[1].text = 'Responsabilidad principal'
for a,b in rows:
    c = t.add_row().cells; c[0].text, c[1].text = a,b
for i,row in enumerate(t.rows):
    for j,c in enumerate(row.cells):
        c.width = Cm(3.2 if j == 0 else 12.8)
        pr = c._tc.get_or_add_tcPr()
        borders = OxmlElement('w:tcBorders')
        for edge in ['top','left','bottom','right']:
            e = OxmlElement('w:'+edge); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:color'),'D9D9D9'); borders.append(e)
        pr.append(borders)
        margins = OxmlElement('w:tcMar')
        for edge in ['top','left','bottom','right']:
            e=OxmlElement('w:'+edge); e.set(qn('w:w'),'90'); e.set(qn('w:type'),'dxa'); margins.append(e)
        pr.append(margins)
        if i == 0:
            sh = OxmlElement('w:shd'); sh.set(qn('w:fill'),'E5E5E5'); pr.append(sh)
        for x in c.paragraphs:
            x.paragraph_format.space_after=Pt(2)
            x.paragraph_format.line_spacing=1.03
            for r in x.runs:
                r.font.size=Pt(10)
                r.bold = i == 0
        np = OxmlElement('w:cantSplit'); row._tr.get_or_add_trPr().append(np)
doc.add_paragraph('Tabla 4.1. Organización principal del código. Fuente: elaboración propia.', 'Caption')
p('La separación entre pantallas y funciones de cálculo facilita la revisión del programa: la interfaz recoge las entradas y presenta los resultados, mientras que los módulos de cálculo aplican los modelos y las comprobaciones correspondientes.')

doc.add_page_break()
h('Coordinación e intercambio de información')
p('La información se conserva durante la ejecución en un diccionario denominado datos. Sus bloques agrupan la ubicación, las condiciones solares, el consumo, el dimensionamiento, el análisis de baterías y el balance económico. De esta forma, los resultados de una etapa pueden utilizarse como entrada en las siguientes sin volver a introducir la información.')
p('Por ejemplo, el dimensionamiento almacena el módulo elegido, el número de paneles, la potencia instalada y el inversor. El análisis de baterías utiliza esta selección para identificar equipos compatibles y calcular los flujos de energía. Posteriormente, el bloque económico recibe las series de compras y excedentes para valorar cada escenario.')

im = Image.new('RGB',(1500,750),'white'); d=ImageDraw.Draw(im)
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf',28)
bold = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',30)
def box(rect, title, body):
    d.rounded_rectangle(rect, radius=12, fill='#F3F3F3', outline='#777777', width=2)
    x1,y1,x2,y2=rect
    d.text(((x1+x2)/2,y1+24),title,font=bold,fill='black',anchor='mt')
    for n,line in enumerate(body.splitlines()):
        d.text(((x1+x2)/2,y1+76+n*40),line,font=font,fill='black',anchor='mt')
def arrow(a,b):
    d.line([a,b],fill='#555555',width=4)
    x,y=b
    if a[1]==b[1]:
        s=1 if b[0]>a[0] else -1
        d.polygon([(x,y),(x-s*16,y-8),(x-s*16,y+8)],fill='#555555')
    else:
        d.polygon([(x,y),(x-8,y-16),(x+8,y-16)],fill='#555555')
box((470,20,1030,155),'main.py','Coordinación y diccionario datos')
box((470,210,1030,355),'pasos y ui','Entradas del usuario y presentación')
box((470,410,1030,575),'core','Dimensionamiento y simulación\nEvaluación económica')
box((30,410,390,575),'api','Producción solar\ny meteorología')
box((1110,410,1470,575),'datos','Equipos, tarifas\ny perfiles')
box((470,630,1030,745),'Resultados','Tablas, gráficos y resumen PDF')
arrow((750,155),(750,210)); arrow((750,355),(750,410)); arrow((390,492),(470,492)); arrow((1110,492),(1030,492)); arrow((750,575),(750,630))
im.save(OUT/'estructura_codigo.png')
doc.add_picture(str(OUT/'estructura_codigo.png'),width=Cm(16))
doc.add_paragraph('Figura 4.2. Esquema funcional simplificado de la organización del programa. Las flechas representan el recorrido principal de la información, no todas las dependencias entre archivos. Fuente: elaboración propia.', 'Caption')
h('Preparación de entradas y generación de resultados')
p('Los módulos consumo.py y perfil_consumo.py preparan la demanda horaria. Si existe un archivo con una curva válida, se prioriza su utilización; en caso contrario, el programa puede construir un perfil estimado que conserve el consumo anual. La procedencia del perfil es relevante, ya que influye en la coincidencia entre demanda y producción.')
p('El acceso a PVGIS se realiza mediante funciones de consulta que preparan los parámetros y procesan las respuestas. Los resultados se incorporan al flujo de cálculo. Finalmente, informe_breve.py genera un resumen PDF a partir de los resultados ya calculados, sin sustituir los motores de simulación.')

doc.add_page_break()
h('Funciones esenciales de cálculo')
p('Los siguientes fragmentos sintetizan tres operaciones principales del programa. Se han omitido validaciones y operaciones auxiliares para facilitar la lectura; las expresiones mantienen la lógica de las funciones originales.')
h('Dimensionamiento de los módulos')
p('En dimensionado.py se calcula la producción específica a partir de PVGIS. Esta permite estimar la producción de un módulo y obtener el número de paneles necesario para alcanzar una producción equivalente al consumo anual.')
code('produccion_especifica = produccion_pvgis / potencia_pvgis\nproduccion_panel = potencia_panel_kwp * produccion_especifica\nnumero_paneles = math.ceil(consumo_anual / produccion_panel)', 'Código 4.1. Síntesis del cálculo del número de módulos. Fuente: elaboración propia.')
p('El redondeo superior proporciona un número entero de paneles. Después se comprueba el espacio disponible y la compatibilidad del inversor mediante funciones como calcular_capacidad_tejado(), evaluar_inversor() y seleccionar_inversor(). El análisis térmico estudia la variación de las características eléctricas con la temperatura. La equivalencia de energías anuales no implica cubrir la demanda en todas las horas.')
h('Balance horario sin almacenamiento')
p('La función calcular_balance_sin_bateria(), ubicada en baterias.py, compara las series de consumo y producción. Cada valor representa energía en kWh durante el intervalo horario.')
code('for consumo_hora, fv_hora in zip(consumo, fv):\n    autoconsumo = min(consumo_hora, fv_hora)\n    excedente = max(fv_hora - consumo_hora, 0.0)\n    compra_red = max(consumo_hora - fv_hora, 0.0)', 'Código 4.2. Síntesis del balance energético sin batería. Fuente: elaboración propia.')
p('La producción cubre primero la demanda simultánea. La energía sobrante se contabiliza como excedente y el consumo pendiente se obtiene de la red. Los valores horarios se acumulan para obtener el balance anual.')
h('Actualización de la batería y valoración económica')
p('La función simular_bateria() conserva la energía almacenada entre horas. El siguiente fragmento representa la carga cuando existe excedente y se dispone de un límite de potencia efectivo.')
code('energia_a_bateria = min(\n    excedente,\n    (capacidad - soc) / EFICIENCIA_CARGA,\n    potencia_carga * INTERVALO_HORAS\n)\nsoc += energia_a_bateria * EFICIENCIA_CARGA', 'Código 4.3. Síntesis de la carga de la batería. Fuente: elaboración propia.')
p('La variable soc expresa energía almacenada en kWh. La carga queda limitada por el excedente, el espacio libre y la potencia del equipo; la descarga sigue un criterio equivalente. El módulo economia.py valora las compras y los excedentes según la tarifa, aplica las condiciones mensuales y calcula el ahorro y el retorno simple de la inversión.')

doc.core_properties.title = 'Estructura y funcionamiento del programa fotovoltaico'
doc.core_properties.subject = 'Apartado 4.2 del informe de TFG'
doc.core_properties.author = ''
for root in [doc.styles.element, doc.element]:
    for border in list(root.iter(qn('w:pBdr'))):
        border.getparent().remove(border)
doc.save(OUT/'Apartado_4_2_estructura_del_codigo.docx')
print(OUT/'Apartado_4_2_estructura_del_codigo.docx')
