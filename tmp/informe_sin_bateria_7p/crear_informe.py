from pathlib import Path
import json
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output' / 'informe_sin_bateria'
OUT.mkdir(parents=True, exist_ok=True)
DOCX = OUT / 'Caso_sin_bateria_una_pagina_por_apartado.docx'

def r(text):
    e=OxmlElement('m:r'); t=OxmlElement('m:t'); t.text=str(text); e.append(t); return e

def seq(*items):
    result=[]
    for item in items:
        if isinstance(item,list): result.extend(item)
        else: result.append(r(item) if isinstance(item,(str,int,float)) else item)
    return result

def sub(base,label):
    e=OxmlElement('m:sSub')
    a=OxmlElement('m:e'); a.extend(seq(base)); b=OxmlElement('m:sub'); b.extend(seq(label))
    e.extend([a,b]); return e

def frac(top,bottom):
    e=OxmlElement('m:f'); a=OxmlElement('m:num'); a.extend(seq(top)); b=OxmlElement('m:den'); b.extend(seq(bottom));e.extend([a,b]);return e

def delim(begin,end,content):
    d=OxmlElement('m:d'); props=OxmlElement('m:dPr')
    for tag,value in [('begChr',begin),('endChr',end)]:
        v=OxmlElement('m:'+tag); v.set(qn('m:val'),value);props.append(v)
    a=OxmlElement('m:e');a.extend(seq(content));d.extend([props,a]);return d

def summation(content):
    n=OxmlElement('m:nary');pr=OxmlElement('m:naryPr');chr_=OxmlElement('m:chr');chr_.set(qn('m:val'),'∑');pr.append(chr_)
    loc=OxmlElement('m:limLoc');loc.set(qn('m:val'),'undOvr');pr.append(loc);n.append(pr)
    for tag,value in [('sub','h = 1'),('sup','8.760')]:
        v=OxmlElement('m:'+tag);v.extend(seq(value));n.append(v)
    a=OxmlElement('m:e');a.extend(seq(content));n.append(a);return n

doc=Document()
sec=doc.sections[0]
# Tamaño Carta predeterminado del flujo documental; editable en Word.
sec.page_width=Cm(21.59);sec.page_height=Cm(27.94)
sec.top_margin=Cm(1.9);sec.bottom_margin=Cm(1.9)
sec.left_margin=Cm(2.2);sec.right_margin=Cm(2.2)
sec.header_distance=Cm(.8);sec.footer_distance=Cm(.8)
normal=doc.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(12)
normal.font.color.rgb=RGBColor(0,0,0)
normal.paragraph_format.line_spacing=1.07
normal.paragraph_format.space_after=Pt(6)
normal.paragraph_format.widow_control=True
for name in ('Title','Heading 1','Heading 2'):
    st=doc.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
    st.font.bold=True;st.font.underline=False
    st.paragraph_format.space_before=Pt(6 if name=='Heading 2' else 0)
    st.paragraph_format.space_after=Pt(7)
    st.paragraph_format.keep_with_next=True
    st.font.size=Pt(12 if name=='Heading 2' else 14)
doc.core_properties.title='Caso de estudio de una instalación fotovoltaica sin batería'
doc.core_properties.subject='Apartados 5.3 a 5.9 del informe del TFG'
doc.core_properties.author=''
doc.core_properties.keywords='fotovoltaica, autoconsumo, caso sin batería'

def title(text,first=False):
    heading=doc.add_paragraph(text, 'Title' if first else 'Heading 1')
    if not first: heading.paragraph_format.page_break_before=True

def p(text):
    v=doc.add_paragraph(text);v.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY;return v

def h(text): doc.add_paragraph(text,'Heading 2')

def eq(*parts):
    v=doc.add_paragraph();v.alignment=WD_ALIGN_PARAGRAPH.CENTER
    v.paragraph_format.space_before=Pt(2);v.paragraph_format.space_after=Pt(7)
    v.paragraph_format.keep_together=True
    m=OxmlElement('m:oMath');m.extend(seq(*parts));v._p.append(m)
    return v

def table(headers,rows,widths):
    t=doc.add_table(rows=1, cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for col,width in zip(t.columns,widths):col.width=Cm(width)
    for i,txt in enumerate(headers):t.rows[0].cells[i].text=txt
    for row in rows:
        for cell,txt in zip(t.add_row().cells,row):cell.text=str(txt)
    for row_index,row in enumerate(t.rows):
        pr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');pr.append(cant)
        if row_index==0:
            rep=OxmlElement('w:tblHeader');pr.append(rep)
        for i,cell in enumerate(row.cells):
            cell.width=Cm(widths[i]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cp=cell._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
            for edge in ('top','left','bottom','right'):
                edge_el=OxmlElement('w:'+edge);edge_el.set(qn('w:val'),'single');edge_el.set(qn('w:sz'),'4');edge_el.set(qn('w:color'),'D9D9D9');borders.append(edge_el)
            cp.append(borders)
            if row_index==0:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EEEEEE');cp.append(sh)
            margins=OxmlElement('w:tcMar')
            for tag,val in [('top',55),('bottom',55),('left',85),('right',85)]:
                el=OxmlElement('w:'+tag);el.set(qn('w:w'),str(val));el.set(qn('w:type'),'dxa');margins.append(el)
            cp.append(margins)
            for para in cell.paragraphs:
                para.paragraph_format.space_after=Pt(0);para.paragraph_format.line_spacing=1.0
                para.alignment=WD_ALIGN_PARAGRAPH.LEFT if i==0 else WD_ALIGN_PARAGRAPH.RIGHT
                for run in para.runs:
                    run.font.name='Times New Roman';run.font.size=Pt(10.5);run.bold=row_index==0
    doc.add_paragraph().paragraph_format.space_after=Pt(0)

def source(label,url):
    v=doc.add_paragraph();v.paragraph_format.space_before=Pt(3);v.paragraph_format.space_after=Pt(0)
    rr=v.add_run('Referencia: ');rr.font.size=Pt(9.5)
    link=OxmlElement('w:hyperlink');link.set(qn('r:id'),v.part.relate_to(url,RT.HYPERLINK,is_external=True))
    run=OxmlElement('w:r');props=OxmlElement('w:rPr')
    color=OxmlElement('w:color');color.set(qn('w:val'),'333333');props.append(color)
    sz=OxmlElement('w:sz');sz.set(qn('w:val'),'19');props.append(sz);run.append(props)
    txt=OxmlElement('w:t');txt.text=label;run.append(txt);link.append(run);v._p.append(link)


title('5.3 Introducción y tratamiento de los datos de consumo',True)
p('El caso de estudio considera una vivienda con un consumo eléctrico anual de 2.650 kWh, introducido manualmente. Se mantienen tres ocupantes, radiadores eléctricos de uso ocasional y ausencia de aire acondicionado. Se selecciona el hábito «mayor consumo al volver del trabajo», con el que se pretende representar una demanda de mayor peso al final de la tarde y durante la noche.')
h('Origen y adaptación del perfil')
p('La distribución temporal parte de una referencia residencial agregada de Barcelona–Datadis correspondiente a 2019–2022. Los registros originales se agrupan en franjas de seis horas. La aplicación utiliza pesos según el mes, el tipo de día y la franja, realiza una desagregación horaria y aplica modificadores propios para representar el hábito seleccionado. Por tanto, la fuente estadística y la personalización del usuario cumplen funciones diferentes.')
p('Los datos del hogar también ajustan el reparto estacional. La referencia no térmica para tres ocupantes es de 2.926 kWh/año, tomada de la tabla 5.52 del IDAE. El suplemento inicial de radiadores se obtiene mediante 4 kW × 4 h/día × 90 días/año × (3/2) = 2.160 kWh/año. Los tiempos, la potencia equivalente y el factor de ocupación son hipótesis del programa, no coeficientes del IDAE.')
eq('f = ',frac('2.650','2.926 + 2.160'),' = 0,521038')
p('Como el consumo manual debe mantenerse, se aplica este factor a ambos componentes. El consumo base queda en 1.524,56 kWh y la calefacción en 1.125,44 kWh; su suma conserva los 2.650 kWh. La calefacción se reparte entre los meses de invierno conforme a los pesos estacionales del modelo. La estimación de radiadores no se añade al total introducido.')
h('Resolución del análisis')
eq(sub('N','horas'),' = 365 × 24 = 8.760')
p('Se trabaja con un año no bisiesto y con intervalos de una hora. Si w representa el peso final normalizado de cada intervalo, el consumo horario se expresa mediante:')
eq(sub('C','h'),' = ',sub('E','anual'),' · ',sub('w','h'),' ;   ',summation(sub('w','h')),' = 1')
p('C representa la energía consumida en cada intervalo, en kWh, y E el consumo anual. La curva resultante es estimada y no equivale a una medición del contador. Se utiliza para compararla con la generación de PVGIS sobre el mismo calendario y obtener el balance energético del apartado 5.7.')
source('datos.gob.es, Análisis predictivo del consumo eléctrico en Barcelona','https://datos.gob.es/es/conocimiento/analisis-predictivo-del-consumo-electrico-en-la-ciudad-de-barcelona')
source('IDAE (2025), Estudio de consumo y gasto energético, tabla 5.52','https://www.idae.es/sites/default/files/estudios_informes_y_estadisticas/20250911_Estudio_CONSUMO_y_GASTO_ENERGETICO_HOGARES_espanoles.pdf')

title('5.4 Selección de módulos y dimensionamiento')
p('Se selecciona el módulo Canadian Solar CS3Y-500MS, de 500 Wp y dimensiones de 1,048 × 2,252 m, según los datos incorporados al catálogo de la aplicación. La comprobación combina dos criterios: que la configuración quepa en el tejado y que su producción anual se aproxime al consumo de la vivienda.')
h('Comprobación geométrica')
p('Se emplean las dimensiones aproximadas de 5,80 × 15,13 m obtenidas del mapa y una separación de 0,0065 m entre módulos. Para una fila, se añade la separación al numerador y al denominador porque entre n módulos existen n − 1 huecos. El símbolo de suelo indica redondeo al entero inferior.')
eq(sub('N','columnas'),' = ',delim('⌊','⌋',frac('5,80 + 0,0065','1,048 + 0,0065')),' = 5')
eq(sub('N','filas'),' = ',delim('⌊','⌋',frac('15,13 + 0,0065','2,252 + 0,0065')),' = 6')
p('La disposición vertical admite 5 × 6 = 30 módulos. Al intercambiar sus dimensiones se obtienen dos columnas y catorce filas, equivalentes a 28 módulos en horizontal. Se adopta como capacidad geométrica máxima la primera alternativa. Este valor procede de una aproximación rectangular que no descuenta obstáculos ni márgenes perimetrales; tampoco convierte la medición horizontal del mapa en una medición exacta de la cubierta inclinada.')
h('Adecuación al consumo anual')
p('La consulta de referencia de PVGIS proporciona 4.878 kWh/año para 4 kWp. Se calcula la producción específica Y, es decir, la energía anual estimada por cada kWp:')
eq('Y = ',frac('4.878','4'),' = 1.219,50 kWh/(kWp·año)')
p('Cada módulo equivale a 0,50 kWp, por lo que su producción estimada es 0,50 × 1.219,50 = 609,75 kWh/año. El número de módulos se obtiene dividiendo el consumo entre esa producción y redondeando hacia arriba para alcanzar la demanda anual.')
eq('n = ',delim('⌈','⌉',frac('2.650','609,75')),' = ',delim('⌈','⌉','4,346'),' = 5')
p('Los cinco módulos son inferiores al máximo geométrico de treinta. La potencia y la producción finales se obtienen multiplicando el número seleccionado por los valores unitarios:')
eq(sub('P','FV'),' = ',frac('5 × 500','1.000'),' = 2,50 kWp ;   ',sub('E','FV'),' = 5 × 609,75 = 3.048,75 kWh/año')
p('La estrategia aproxima generación y consumo anuales. No demuestra que la vivienda pueda utilizar toda la producción ni que sea la solución económica óptima. La coincidencia temporal se verifica mediante el perfil horario y la rentabilidad se estudia después, manteniendo esta misma configuración.')
source('Catálogo de módulos del proyecto y ficha Canadian Solar HiKu5 CS3Y-MS','https://static.csisolar.com/wp-content/uploads/2020/06/18133454/Canadian_Solar-Datasheet-HiKu5_CS3Y-MS_EN.pdf')

title('5.5 Selección de inversor y comprobaciones eléctricas')
p('Para los cinco módulos se utiliza como referencia el Fronius Symo GEN24 3.0 Plus propuesto por el motor. Su potencia nominal AC es de 3 kW. Se plantea una única cadena de cinco módulos en serie conectada al MPPT1; las tensiones se suman, mientras que la corriente de cadena coincide con la del módulo.')
h('Corrección de tensiones por temperatura')
p('Se adoptan temperaturas de módulo de −10 y 70 °C. El catálogo indica Voc = 53,70 V y Vmp = 45,00 V a 25 °C, con un coeficiente de Voc de −0,26 %/°C. Se convierte el coeficiente a voltios por grado:')
eq(sub('β','abs'),' = ',frac('−0,26','100'),' × 53,70 = −0,13962 V/°C')
p('Se aplica V(T) = V(25) + βabs(T − 25). Para Vmp se aproxima la misma variación absoluta, al no disponer de un coeficiente específico. Se obtienen Voc en frío de 58,5867 V, Vmp en frío de 49,8867 V y Vmp en caliente de 38,7171 V. Esta aproximación debe distinguirse de un coeficiente medido del fabricante.')
h('Número de módulos y límites de la cadena')
p('El diseño utiliza el intervalo MPP de 125–800 V y la tensión máxima de entrada de 1.000 V. El mínimo se redondea hacia arriba y los máximos hacia abajo:')
eq(sub('N','s mín'),' = ',delim('⌈','⌉',frac('125','38,7171')),' = 4')
eq(sub('N','s máx'),' = min(',delim('⌊','⌋',frac('800','49,8867')),', ',delim('⌊','⌋',frac('1.000','58,5867')),') = min(16, 17) = 16')
p('Se cumple 4 ≤ 5 ≤ 16. Las comprobaciones finales son:')
table(['Comprobación','Resultado y condición'],[
('Vmp de cadena a 70 °C','5 × 38,7171 = 193,59 V > 125 V'),
('Vmp de cadena a −10 °C','5 × 49,8867 = 249,43 V < 800 V'),
('Voc de cadena a −10 °C','5 × 58,5867 = 292,93 V < 1.000 V'),
('Corriente MPP corregida','11,37 A < 12,50 A por MPPT'),
('Cortocircuito con margen 1,25','1,25 × 12,0348 = 15,04 A < 20 A')],[8.0,9.19])
p('La relación DC/AC es 2,50/3,00 = 0,83. El inversor supera en un 20 % la potencia del generador, fuera del margen preferente del ±10 %; el motor admite el equipo compatible más próximo de su catálogo. Las comprobaciones anteriores corresponden al lado DC y no completan un proyecto de ejecución. Debe confirmarse el suministro trifásico requerido por este inversor antes de adoptar el presupuesto y el diseño como definitivos.')
source('Fronius Symo GEN24 3.0 Plus, datos técnicos oficiales','https://www.fronius.com/en-gb/uk/solar-energy/installers-partners/technical-data/all-products/inverters/fronius-symo-gen24-plus/fronius-symo-gen24-3-0-plus')

title('5.6 Análisis térmico')
p('Se estudia la influencia de la temperatura sobre el comportamiento eléctrico del módulo seleccionado. Las condiciones estándar de ensayo se refieren a una temperatura de célula de 25 °C y una irradiancia de 1.000 W/m². La temperatura de la célula puede superar a la del aire debido al calentamiento producido por la radiación; ambos valores deben diferenciarse al interpretar los resultados.')
h('Temperatura de célula y condiciones adoptadas')
p('La aplicación dispone de una aproximación que relaciona temperatura ambiente, irradiancia y el parámetro nominal de operación del catálogo. Esta relación se expresa de forma simplificada mediante:')
eq(sub('T','c'),' = ',sub('T','a'),' + ',frac('Tnom − 20','800'),' · G')
p('Tc es la temperatura de célula, Ta la del aire, ambas en °C, y G la irradiancia en W/m². Tnom es el parámetro nominal adoptado, de 42 °C para este módulo. La relación aproxima el efecto térmico y no sustituye una medida. La opción de temperaturas históricas consulta Open-Meteo mediante ERA5-Land. En este caso se conservan los extremos fijos de −10 y 70 °C de célula; no se presentan como temperaturas medidas ni derivadas del historial del tejado.')
h('Corrección de la potencia')
p('El coeficiente de potencia incorporado al catálogo es γP = −0,34 %/°C. El signo negativo indica que, manteniendo las demás condiciones de referencia, un aumento de temperatura reduce la potencia. Se aplica:')
eq('P(T) = ',sub('P','STC'),'[1 + ',frac(sub('γ','P'),'100'),'(T − 25)]')
p('PSTC es la potencia nominal de 500 W y T la temperatura de célula. Para el extremo caliente:')
eq('P(70) = 500[1 − 0,0034(70 − 25)] = 423,50 W')
p('La reducción respecto a la referencia es de 76,50 W por módulo, equivalente al 15,30 %. Para cinco módulos a la misma temperatura y bajo las demás condiciones de referencia, la potencia corregida sería 5 × 423,50 = 2.117,50 W. En el extremo frío se obtiene P(−10) = 559,50 W por módulo; este resultado es una comprobación de sensibilidad, no una garantía de potencia real durante el invierno.')
p('La disminución de Vmp con la temperatura explica la comprobación del límite inferior MPPT en caliente. El aumento de Voc en frío justifica verificar la tensión máxima del inversor. Los efectos térmicos se relacionan así con el diseño de las cadenas descrito en el apartado anterior.')
p('Estos cálculos representan condiciones puntuales y no valores medios anuales. Las pérdidas térmicas no se vuelven a descontar de los 3.048,75 kWh estimados con PVGIS, cuyo modelo de producción ya contempla efectos ambientales. Tampoco se aplica de nuevo el 14 % de pérdidas utilizado en la consulta solar.')
source('Datos del módulo del proyecto y ficha Canadian Solar HiKu5 CS3Y-MS','https://static.csisolar.com/wp-content/uploads/2020/06/18133454/Canadian_Solar-Datasheet-HiKu5_CS3Y-MS_EN.pdf')

title('5.7 Análisis de baterías')
p('El almacenamiento se evalúa comparando la generación y la demanda durante las 8.760 horas. Se emplea el perfil de consumo del apartado 5.3 y una serie horaria de PVGIS para las coordenadas del emplazamiento, la inclinación, la orientación y las pérdidas seleccionadas. La fuente de radiación es SARAH-3. La meteorología histórica y el perfil estimado permiten realizar una simulación, no una predicción exacta del consumo y del tiempo futuros.')
h('Balance de referencia sin almacenamiento')
p('Si Gh es la generación y Ch el consumo de una hora, en kWh, se utiliza primero la energía disponible para atender la demanda. El sobrante es un excedente y la energía que falta se compra a la red:')
eq(sub('A','h'),' = min(',sub('G','h'),', ',sub('C','h'),');   ',sub('X','h'),' = max(',sub('G','h'),' − ',sub('C','h'),', 0)')
eq(sub('R','h'),' = max(',sub('C','h'),' − ',sub('G','h'),', 0)')
table(['Suma de los intervalos horarios','Resultado anual'],[
('Autoconsumo directo, suma de Ah','848,88 kWh'),
('Excedentes, suma de Xh','2.199,87 kWh'),
('Compras, suma de Rh','1.801,12 kWh')],[11.3,5.89])
p('Se verifican los balances 848,88 + 1.801,12 = 2.650,00 kWh de consumo y 848,88 + 2.199,87 = 3.048,75 kWh de producción. La diferencia anual entre generación y demanda no permite calcular por sí sola los excedentes, porque ambas energías no coinciden en el tiempo.')
h('Alternativa simulada con batería')
p('Se evalúa una BYD HVS 5.1 de 5,12 kWh útiles, compatible según el catálogo con la familia del inversor. Se carga únicamente con excedentes y se descarga para atender déficits. Cada hora se respetan el espacio disponible, la energía almacenada y los límites de potencia. Se suponen eficiencias de carga y descarga del 95 %, sin modelar envejecimiento ni consumo auxiliar.')
p('La suma de las cargas admitidas es de 872,29 kWh/año. Como el almacenamiento inicial y final son cero, se obtiene:')
eq(sub('E','entregada'),' = 872,29 × 0,95 × 0,95 = 787,24 kWh/año')
p('Las pérdidas son 872,29 − 787,24 = 85,05 kWh/año. Si quedara energía almacenada al final, se descontaría también su variación para no contabilizarla como pérdida. Las compras bajarían a 1.801,12 − 787,24 = 1.013,88 kWh/año y los excedentes a 2.199,87 − 872,29 = 1.327,58 kWh/año.')
p('Los indicadores de carga y entrega se muestran como una alternativa simulada cuando no se elige batería. La decisión incorpora la comparación económica del apartado 5.8, que aconseja conservar la configuración sin almacenamiento. Por tanto, el balance final mantiene 848,88 kWh de autoconsumo directo y 1.801,12 kWh de compras; no se añaden los beneficios de la batería a ese caso.')
source('PVGIS v6, servicio de consulta de producción fotovoltaica','https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/redoc')

title('5.8 Balance económico')
p('Se valora la instalación sin batería utilizando el balance horario del apartado anterior. Los importes se expresan sin IVA y los costes fijos mensuales se fijan en cero en el modelo. Se estima el coste energético, no una factura fiscal completa ni un presupuesto contratado.')
table(['Partida y criterio de cálculo','Importe sin IVA'],[
('Cinco módulos a 120 €/unidad','600,00 €'),
('Inversor, referencia registrada','1.529,07 €'),
('Estructura, 10 % del subtotal de equipos','212,91 €'),
('Material eléctrico, 10 % del subtotal','212,91 €'),
('Montaje, 15 % del subtotal','319,36 €'),
('Legalización, 5 % del subtotal','106,45 €'),
('Inversión total sin batería','2.980,70 €')],[11.3,5.89])
p('El precio del módulo es una hipótesis del proyecto. El inversor utiliza una referencia de Senetic. Los porcentajes auxiliares se aplican al subtotal de módulos e inversor, de 2.129,07 €, y cada partida se redondea a céntimos. La batería no se incorpora a la inversión seleccionada.')
h('Coste energético y ahorro anual')
p('Se aplica Octopus Solar, consultada el 12 de noviembre de 2026 con el selector de impuestos desactivado: 0,254 €/kWh en P1, 0,187 en P2 y 0,156 en P3. Las compras horarias multiplicadas por su precio suman 508,13551 €/año sin FV y 336,61811 €/año con FV antes de compensar excedentes.')
eq(sub('V','excedentes'),' = 2.199,87139 × 0,035 = 76,99550 €/año')
p('Se adopta la compensación de 0,035 €/kWh para una instalación realizada con otra empresa. Se liquida mensualmente y, en este caso, se aplica íntegramente contra las compras sin generar saldo de monedero. El coste final es 336,61811 − 76,99550 = 259,62261 €/año.')
eq(sub('A','anual'),' = 508,13551 − 259,62261 = 248,51290 €/año')
eq(sub('T','FV'),' = ',frac('2.980,70','248,51290'),' = 11,99 años')
p('A es el ahorro anual y T el retorno simple: inversión dividida entre ahorro. Se conservan los decimales internos. La oferta fija precios doce meses; el retorno extrapola ahorro constante y omite mantenimiento, degradación, sustituciones y actualización monetaria.')
h('Comprobación económica del almacenamiento')
p('Con la batería simulada, la liquidación mensual y el monedero del modelo dan un coste energético de 139,70304 €/año. El ahorro adicional es 259,62261 − 139,70304 = 119,91957 €/año. Para un equipo de referencia de 4.109,27 €, sin IVA ni montaje, el retorno adicional es 4.109,27/119,91957 = 34,27 años. Supera los ocho años adoptados como criterio del proyecto, por lo que se conserva el caso sin batería. Este plazo adicional se distingue de los 11,99 años del conjunto FV sin almacenamiento.')
source('Octopus Energy, tarifa Solar, consulta del 12/11/2026','https://octopusenergy.es/precios/tarifa-solar')
source('Senetic, referencia del inversor Fronius de 3 kW','https://www.senetic.es/category/fronius-25451/')
source('AutoconsumoSolar, referencia del equipo BYD HVS 5.1','https://www.autoconsumosolar.es/es/shop/byd-byd-b-box-premium-hvs-5-1-512-kwh-hvs5-1-21094')

title('5.9 Presentación de resultados')
p('Se reúnen los resultados de la configuración seleccionada para facilitar su interpretación. La tabla distingue la potencia del generador, la energía anual, el aprovechamiento directo y los indicadores económicos. Los valores corresponden al perfil estimado de mayor consumo al volver del trabajo y a las hipótesis descritas en los apartados anteriores.')
table(['Indicador','Configuración sin batería'],[
('Número de módulos','5 de 500 W'),
('Potencia fotovoltaica','2,50 kWp'),
('Configuración eléctrica','Una cadena de cinco módulos'),
('Inversor propuesto','Fronius Symo GEN24 3.0 Plus'),
('Consumo anual','2.650,00 kWh'),
('Producción anual estimada','3.048,75 kWh'),
('Autoconsumo directo','848,88 kWh/año'),
('Excedentes','2.199,87 kWh/año'),
('Compras a la red','1.801,12 kWh/año'),
('Inversión estimada sin IVA','2.980,70 €'),
('Ahorro económico modelado','248,51 €/año'),
('Retorno simple','11,99 años')],[9.8,7.39])
h('Interpretación de los indicadores')
p('El autoconsumo expresa qué parte de la generación se aprovecha directamente. Se obtiene dividiendo la energía solar utilizada entre la producción total:')
eq('Autoconsumo = ',frac('848,88','3.048,75'),' × 100 = 27,84 %')
p('La autosuficiencia expresa qué parte de la demanda se cubre con la instalación. Su denominador es el consumo, por lo que ambos porcentajes tienen significados diferentes:')
eq('Autosuficiencia = ',frac('848,88','2.650'),' × 100 = 32,03 %')
p('El 67,97 % restante del consumo se compra a la red. La producción anual equivale al 115,05 % de la demanda, pero parte se genera en horas de poco consumo y se exporta. La mayor demanda al final del día explica la dependencia del suministro en otros intervalos.')
p('El aporte simulado de la batería no se suma a los resultados seleccionados, al no superar el criterio económico. La tabla puede acompañarse de gráficas mensuales de producción y consumo y del reparto anual entre energía directa, excedentes y compras.')
p('La interpretación depende del perfil estimado, la serie histórica de PVGIS, la geometría aproximada y las referencias económicas. Debe confirmarse la compatibilidad del suministro trifásico. Los valores permiten una comparación preliminar y no garantizan producción, ahorro ni recuperación de la inversión.')

# Elimina la línea decorativa heredada del estilo Title de la plantilla base.
for root_element in (doc.styles.element,doc._element):
    for border in root_element.xpath('.//w:pBdr'):
        border.getparent().remove(border)
doc.save(DOCX)
print(DOCX)
print('Palabras en párrafos:',sum(len(p.text.split()) for p in doc.paragraphs))
print('Ecuaciones nativas:',len(doc._element.xpath('//m:oMath')))
