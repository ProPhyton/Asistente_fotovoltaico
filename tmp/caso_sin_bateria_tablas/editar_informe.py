from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import json, math
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'output/informe_sin_bateria_capturas_programa/Caso_sin_bateria_independiente.docx'
OUT=ROOT/'output/informe_sin_bateria_tablas_y_calculos'
OUT.mkdir(parents=True,exist_ok=True)
TARGET=OUT/'Caso_sin_bateria_tablas_y_calculos_explicados.docx'
doc=Document(SOURCE)
original_tables=list(doc.tables)
data=json.loads((ROOT/'output/revision_paso4_santander/balance_economico_detallado.json').read_text(encoding='utf-8'))
base=data['caso_final_sin_bateria']['sin_fv']
case=data['caso_final_sin_bateria']['fv_sin_bateria']
battery=next(x for x in data['comparacion_baterias'] if x['modelo_bateria']=='HVS 5.1')
assert math.isclose(case['coste_factura_modelada_eur']-battery['coste_factura_modelada_eur'],battery['beneficio_extra_bateria_eur'],abs_tol=1e-8)
assert math.isclose(battery['coste_bateria_eur']/battery['beneficio_extra_bateria_eur'],battery['amortizacion_bateria_anios'],abs_tol=1e-8)

# Conserva el método de ecuaciones nativas ya revisado en el documento.
helpers=(ROOT/'tmp/informe_sin_bateria_7p/crear_informe.py').read_text(encoding='utf-8')
helpers=helpers[helpers.index('def r(text):'):helpers.index('doc=Document()')]
exec(compile(helpers,__file__,'exec'))

def fmt(x,n=2):return f'{x:,.{n}f}'.replace(',','X').replace('.',',').replace('X','.')
def find(prefix):return next(p for p in doc.paragraphs if p.text.startswith(prefix))
def after(anchor,text=None,style=None):
    e=OxmlElement('w:p');anchor._p.addnext(e);p=Paragraph(e,anchor._parent)
    if style:p.style=style
    if text:p.add_run(text)
    if not style:p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    return p
def eq_after(anchor,*parts):
    p=after(anchor);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(2);p.paragraph_format.space_after=Pt(7)
    p.paragraph_format.keep_together=True
    math_=OxmlElement('m:oMath');math_.extend(seq(*parts));p._p.append(math_)
    return p
def format_table(t,widths):
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for col,w in zip(t.columns,widths):col.width=Cm(w)
    for row_index,row in enumerate(t.rows):
        pr=row._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if row_index==0:pr.append(OxmlElement('w:tblHeader'))
        for j,cell in enumerate(row.cells):
            cell.width=Cm(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cp=cell._tc.get_or_add_tcPr()
            for old in cp.xpath('./w:tcBorders|./w:shd|./w:tcMar'):cp.remove(old)
            borders=OxmlElement('w:tcBorders')
            for edge in ('top','left','bottom','right'):
                b=OxmlElement('w:'+edge);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'D9D9D9');borders.append(b)
            cp.append(borders)
            if row_index==0:
                s=OxmlElement('w:shd');s.set(qn('w:fill'),'EEEEEE');cp.append(s)
            pad=OxmlElement('w:tcMar')
            for name,value in [('top',65),('bottom',65),('left',80),('right',80)]:
                a=OxmlElement('w:'+name);a.set(qn('w:w'),str(value));a.set(qn('w:type'),'dxa');pad.append(a)
            cp.append(pad)
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1
                p.paragraph_format.keep_with_next=row_index<len(t.rows)-1
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.CENTER
                for r_ in p.runs:
                    r_.font.name='Times New Roman';r_.font.size=Pt(10.5 if len(widths)<6 else 10)
                    r_.font.color.rgb=RGBColor(0,0,0);r_.bold=row_index==0
def table(headers,rows,widths):
    t=doc.add_table(rows=1,cols=len(headers))
    for c,v in zip(t.rows[0].cells,headers):c.text=v
    for row in rows:
        for c,v in zip(t.add_row().cells,row):c.text=str(v)
    format_table(t,widths);return t
def replace_table(old,headers,rows,widths):
    t=table(headers,rows,widths);old._tbl.addprevious(t._tbl);old._tbl.getparent().remove(old._tbl)
    return t
def caption(t,number,label):
    e=OxmlElement('w:p');t._tbl.addprevious(e);p=Paragraph(e,doc._body)
    p.paragraph_format.space_before=Pt(7);p.paragraph_format.space_after=Pt(4)
    p.paragraph_format.keep_with_next=True
    rr=p.add_run(f'Tabla 5.{number}. ');rr.bold=True;p.add_run(label)
    for rr in p.runs:rr.font.name='Times New Roman';rr.font.size=Pt(10.5)

# 5.1 Datos de partida.
format_table(original_tables[0],[9.2,7.99])
caption(original_tables[0],1,'Datos principales que definen el caso de estudio independiente.')
area=find('La superficie procede de los cuatro vértices')
capture_source=find('Fuente: captura facilitada por el autor del TFG.')
capture_source._p.addnext(area._p)

# 5.2 Aclara la estimación inicial del hogar y la normalización del consumo manual.
find('Los datos del hogar también ajustan').text=(
    'El reparto estacional se ajusta con los datos del hogar. Para tres ocupantes se adopta una '
    'referencia de consumo no térmico de 2.926 kWh/año, procedente de la tabla 5.52 del IDAE. '
    'El uso ocasional de radiadores se representa inicialmente mediante 4 kW de potencia equivalente, '
    '4 horas diarias y 90 días al año. El factor 3/2 compara los tres ocupantes del caso con la '
    'referencia supuesta de dos: 4 × 4 × 90 × (3/2) = 2.160 kWh/año. Este factor, la potencia y '
    'los tiempos son hipótesis del programa; no son coeficientes del IDAE ni un cálculo térmico de la vivienda.'
)
find('Como el consumo manual debe mantenerse').text=(
    'La suma inicial, 2.926 + 2.160 = 5.086 kWh/año, solo permite fijar el peso relativo de la '
    'calefacción. Como el consumo introducido es 2.650 kWh/año, se aplica a ambos componentes '
    'el factor f anterior. Se obtienen 2.926 × f = 1.524,56 kWh de consumo base y '
    '2.160 × f = 1.125,44 kWh de calefacción. Su suma conserva los 2.650 kWh/año: el suplemento '
    'no se añade otra vez al consumo declarado. El componente de calefacción se distribuye en invierno '
    'con los pesos estacionales del modelo.'
)
find('C representa la energía consumida en cada intervalo').text=(
    'Ch representa la energía consumida en la hora h, en kWh; Eanual es el consumo anual de '
    '2.650 kWh y wh es el peso normalizado asignado a esa hora. La suma de los pesos es uno, '
    'por lo que la suma de los 8.760 consumos horarios coincide con el dato anual. La curva '
    'resultante es estimada y se compara con la generación horaria de PVGIS sobre el mismo '
    'calendario para obtener el balance del apartado 5.6.'
)

# 5.3 Encaje y potencia: añade referencias claras a las tablas y al redondeo.
caption(original_tables[1],2,'Comprobación geométrica para las dos orientaciones de los módulos.')
find('Se redondea hacia arriba para alcanzar el consumo anual').text=(
    'El cociente 2.650/609,75 = 4,346 expresa el número teórico de módulos. Se redondea a cinco '
    'porque cuatro producirían aproximadamente 2.439 kWh/año, por debajo del consumo. La cubierta '
    'admite hasta treinta módulos en la aproximación geométrica, por lo que la selección cabe '
    'en el espacio considerado. Con cinco módulos se calculan la potencia pico y la producción final:'
)

# 5.4 Resume los límites y su verificación por cadena.
t=replace_table(original_tables[2],['Comprobación','Cálculo y resultado','Límite utilizado'],[
 ('Número de módulos en serie','5 módulos','Entre 4 y 16'),
 ('Vmp de cadena a 70 °C','5 × 38,7171 = 193,59 V','Mayor que 125 V'),
 ('Vmp de cadena a −10 °C','5 × 49,8867 = 249,43 V','Menor que 800 V'),
 ('Voc de cadena a −10 °C','5 × 58,5867 = 292,93 V','Menor que 1.000 V'),
], [5.5,7.0,4.69])
caption(t,3,'Verificación de la cadena de cinco módulos con las tensiones corregidas.')
find('Se adopta el máximo más restrictivo').text=(
    'El límite por MPP permite hasta dieciséis módulos, mientras que el límite absoluto por Voc '
    'permite diecisiete. Se adopta el menor de ambos para satisfacer simultáneamente las dos '
    'condiciones. La cadena de cinco módulos cumple 4 ≤ 5 ≤ 16. La tabla 5.3 verifica además '
    'sus tensiones reales de cadena, obtenidas multiplicando la tensión de un módulo por cinco.'
)

# 5.6 Balance anual y ejemplo numérico de una hora.
t=replace_table(original_tables[3],['Magnitud anual','Resultado (kWh/año)','Obtención'],[
 ('Producción fotovoltaica','3.048,75','Producción de PVGIS escalada a 2,50 kWp'),
 ('Consumo de la vivienda','2.650,00','Consumo anual introducido'),
 ('Autoconsumo directo','848,88','Suma de los mínimos horarios entre generación y demanda'),
 ('Excedentes a la red','2.199,87','Suma de los sobrantes horarios de generación'),
 ('Compras a la red','1.801,12','Suma de los déficits horarios de energía'),
],[5.3,4.1,7.79])
caption(t,4,'Balance energético anual de la instalación sin batería.')
find('Si Gh es la generación y Ch el consumo del intervalo h').text=(
    'Para cada intervalo h se identifica Gh, energía generada, y Ch, energía consumida, ambas '
    'en kWh. El autoconsumo directo Ah es la menor de las dos energías. El excedente Xh es la '
    'diferencia positiva entre generación y consumo, y Rh es la diferencia positiva entre consumo '
    'y generación que debe comprarse a la red. La función máximo con cero evita resultados negativos:'
)
anchor=find('Se utiliza primero la generación para atender la demanda')
anchor.text=(
    'Por ejemplo, en un intervalo diurno simulado se generan 0,71725 kWh y se consumen '
    '0,16646 kWh. Primero se atiende toda la demanda con la generación disponible; el resto '
    'se vierte a la red y no se necesita comprar electricidad:'
)
anchor=eq_after(anchor,sub('A','h'),' = min(0,71725; 0,16646) = 0,16646 kWh')
anchor=eq_after(anchor,sub('X','h'),' = max(0,71725 − 0,16646; 0) = 0,55079 kWh')
anchor=eq_after(anchor,sub('R','h'),' = max(0,16646 − 0,71725; 0) = 0 kWh')
after(anchor,'La misma comparación se repite para las 8.760 horas. Al sumar cada tipo de flujo se obtienen los valores anuales de la tabla 5.4. Estos valores no se deducen únicamente de la diferencia entre los totales anuales de producción y consumo.')

find('Se simula una BYD HVS 5.1').text=(
    'Para valorar si conviene incorporar almacenamiento se simula una BYD HVS 5.1 de 5,12 kWh '
    'útiles. Esta simulación complementa el análisis del caso sin batería y no modifica su '
    'configuración final. Cada hora se admite carga únicamente si existen excedentes y espacio '
    'disponible; la descarga atiende déficits sin superar la energía almacenada ni los límites '
    'de potencia. Se adoptan eficiencias de carga y descarga del 95 %, sin degradación, con '
    'almacenamiento inicial y final nulos. La suma de cargas admitidas proporciona '
    '872,29 kWh/año de entrada a la batería; la energía entregada se obtiene aplicando ambas eficiencias:'
)
anchor=find('El resultado utiliza también un almacenamiento final nulo')
anchor.text=(
    'La diferencia entre entrada y entrega es una pérdida del ciclo: 872,29 − 787,24 = '
    '85,05 kWh/año. La energía entregada reduce las compras a 1.801,12 − 787,24 = '
    '1.013,88 kWh/año. La energía cargada deja de exportarse, por lo que los excedentes '
    'bajan a 2.199,87 − 872,29 = 1.327,58 kWh/año. La tabla 5.5 recoge la comparación '
    'energética y económica de esta alternativa simulada.'
)
battery_rows=[
 ('Energía enviada a la batería','0 kWh/año','872,29 kWh/año'),
 ('Energía entregada por la batería','0 kWh/año','787,24 kWh/año'),
 ('Compras a la red','1.801,12 kWh/año','1.013,88 kWh/año'),
 ('Excedentes a la red','2.199,87 kWh/año','1.327,58 kWh/año'),
 ('Coste variable anual de energía','259,62261 €/año','139,70304 €/año'),
 ('Inversión adicional en batería','0 €','4.109,27 €'),
 ('Ahorro adicional por batería','No procede','119,92 €/año'),
 ('Retorno adicional del equipo','No procede','34,27 años'),
]
t=table(['Magnitud','Caso sin batería','Alternativa con BYD HVS 5.1'],battery_rows,[6.8,5.195,5.195])
anchor._p.addnext(t._tbl);caption(t,5,'Resultados de la simulación utilizada para valorar el almacenamiento.')
p=doc.add_paragraph();t._tbl.addnext(p._p)
p.text=(
    'El ahorro adicional no equivale al valor de toda la energía descargada: la batería también '
    'reduce los excedentes que recibirían compensación. Se valoran por horas las compras restantes '
    'y se aplican por meses la compensación y el monedero del modelo. El coste anual resulta '
    '139,70304 €, frente a 259,62261 € sin batería. Su diferencia es el ahorro adicional:'
)
p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
p=eq_after(p,sub('ΔA','bat'),' = 259,62261 − 139,70304 = 119,91957 €/año')
p=after(p,'El retorno simple adicional se obtiene dividiendo el coste del equipo de batería entre ese ahorro, conservando los decimales internos:')
p=eq_after(p,sub('T','bat'),' = ',frac(sub('I','bat'),sub('ΔA','bat')),' = ',frac('4.109,27','119,91957'),' = 34,27 años')
after(p,
    'Ibat representa la inversión adicional en el equipo y ΔAbat el ahorro anual añadido '
    'respecto a la instalación sin batería. Los 34,27 años superan el criterio de ocho años '
    'adoptado por el programa. Este criterio es un umbral de decisión, no una afirmación sobre '
    'la vida útil de la batería. Además, el importe no incluye IVA ni montaje. Bajo estas '
    'hipótesis se mantiene la instalación sin almacenamiento; sus resultados finales no '
    'incluyen el beneficio energético ni el ahorro de la alternativa simulada.'
)

# 5.7 Inversión y coste de energía por periodos.
caption(original_tables[4],6,'Presupuesto orientativo de la instalación sin batería, sin IVA.')
find('Se valoran las compras y los excedentes horarios').text=(
    'El balance económico relaciona los flujos horarios con la tarifa de referencia y el '
    'presupuesto de los equipos. Primero se obtiene la inversión inicial; después se calcula '
    'el ahorro anual y, finalmente, el retorno simple. Se mantienen importes sin IVA y costes '
    'fijos mensuales iguales a cero. Se valora el término variable de energía y no una factura '
    'fiscal completa ni un presupuesto contratado.'
)
find('Los porcentajes se aplican a 600 + 1.529,07').text=(
    'El coste de módulos es 5 × 120 = 600 €. Al añadir el inversor de referencia, de '
    '1.529,07 €, se obtiene un subtotal de equipos de 2.129,07 €. Sobre ese subtotal se '
    'aplican los porcentajes de estructura, material eléctrico, montaje y legalización de '
    'la tabla 5.6. Por ejemplo, la estructura se estima como 2.129,07 × 0,10 = 212,91 €. '
    'Tras redondear cada partida a céntimos, su suma es 2.980,70 €. El precio del panel '
    'y los porcentajes auxiliares son hipótesis del proyecto; no se añade inversión en batería.'
)
anchor=find('Se aplica Octopus Solar, consultada el 12/11/2026')
anchor.text=(
    'La tarifa de referencia es Octopus Solar, consultada el 12/11/2026 con el selector de '
    'impuestos desactivado: 0,254 €/kWh en P1, 0,187 €/kWh en P2 y 0,156 €/kWh en P3. '
    'Para cada hora se identifica el periodo tarifario, se multiplica la energía comprada '
    'por su precio y se suman los importes. La tabla 5.7 permite seguir esta valoración '
    'antes de aplicar la compensación de excedentes.'
)
period_rows=[]
for n in (1,2,3):
    period_rows.append((f'P{n}',fmt(data['tarifa'][f'precio_p{n}_eur_kwh'],3),
        fmt(base[f'energia_p{n}_kwh']),fmt(case[f'energia_p{n}_kwh']),
        fmt(base[f'coste_p{n}_eur']),fmt(case[f'coste_p{n}_eur'])))
period_rows.append(('Total','—','2.650,00','1.801,12','508,14','336,62'))
t=table(['Periodo','Precio (€/kWh)','Consumo sin FV (kWh/año)','Compras con FV (kWh/año)',
    'Coste sin FV (€/año)','Coste con FV (€/año)'],period_rows,[1.6,2.0,3.35,3.35,3.4,3.4])
anchor._p.addnext(t._tbl);caption(t,7,'Valoración de las compras de electricidad por periodo tarifario.')
p=doc.add_paragraph();t._tbl.addnext(p._p)
p.text=(
    'Los consumos por periodo proceden de agrupar las 8.760 horas según su calendario. '
    'Por ejemplo, en P1 sin FV se valoran 751,13554 kWh × 0,254 €/kWh = 190,78843 €. '
    'Con FV se compran en ese periodo 444,90789 kWh, cuyo coste es 113,00660 €. '
    'La suma exacta de los tres periodos proporciona 508,13551 €/año sin FV y '
    '336,61811 €/año con FV. La tabla presenta importes redondeados, pero las operaciones '
    'siguientes conservan más decimales para evitar diferencias de un céntimo.'
)
p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
find('Rh es la compra de cada hora y ph su precio').text=(
    'En la expresión anterior, Rh es la energía comprada en la hora h y ph es el precio de '
    'su periodo. A continuación se valora la energía exportada a 0,035 €/kWh, precio adoptado '
    'para una instalación realizada con otra empresa. La compensación se liquida mensualmente; '
    'en este caso se utiliza íntegramente contra las compras de cada mes y no genera saldo '
    'de monedero. Por ello, su suma anual coincide con el siguiente producto:'
)
find('Se presentan 248,51 €/año de ahorro').text=(
    'CFV es el coste variable de energía tras la compensación; Aanual es la diferencia entre '
    'el coste sin instalación y ese coste final, y Tretorno es la inversión inicial dividida '
    'entre el ahorro anual. Se obtienen 248,51 €/año y 11,99 años para la instalación sin '
    'batería. El retorno extrapola un ahorro constante y omite mantenimiento, degradación, '
    'sustituciones y descuento financiero; la oferta comercial fija precios doce meses. '
    'Este plazo se distingue del retorno adicional de 34,27 años de la batería, calculado '
    'en el apartado 5.6.'
)

# 5.8 Tabla principal con la procedencia de cada resultado.
summary_rows=[
 ('Módulos seleccionados','5 de 500 Wp','Consumo anual dividido entre la producción de un módulo; redondeo superior'),
 ('Potencia fotovoltaica','2,50 kWp','Cinco módulos de 0,50 kWp'),
 ('Configuración eléctrica','Una cadena de cinco módulos','Comprobación de tensiones y corrientes del apartado 5.4'),
 ('Inversor propuesto','Fronius Symo GEN24 3.0 Plus','Equipo compatible del catálogo; pendiente de confirmar el suministro trifásico'),
 ('Consumo anual','2.650,00 kWh/año','Dato introducido por el usuario'),
 ('Producción anual','3.048,75 kWh/año','Producción específica de PVGIS multiplicada por 2,50 kWp'),
 ('Autoconsumo directo','848,88 kWh/año','Suma de los mínimos horarios entre generación y consumo'),
 ('Excedentes a la red','2.199,87 kWh/año','Generación menos autoconsumo directo'),
 ('Compras a la red','1.801,12 kWh/año','Consumo menos autoconsumo directo'),
 ('Autoconsumo','27,84 %','Autoconsumo directo dividido entre producción anual'),
 ('Autosuficiencia','32,03 %','Autoconsumo directo dividido entre consumo anual'),
 ('Inversión sin batería','2.980,70 € sin IVA','Suma de las partidas de la tabla 5.6'),
 ('Ahorro anual','248,51 €/año','Coste sin FV menos coste final con FV y compensación'),
 ('Retorno simple de la FV','11,99 años','Inversión sin batería dividida entre ahorro anual'),
 ('Batería en el caso final','No se incorpora','Retorno adicional del equipo: 34,27 años; supera el criterio del programa'),
]
t=replace_table(original_tables[5],['Magnitud','Resultado principal','Procedencia o criterio'],summary_rows,[4.45,4.65,8.09])
caption(t,8,'Resultados principales y criterio utilizado para su obtención.')
find('Se reúnen los resultados técnicos, energéticos y económicos').text=(
    'Para interpretar los resultados se distinguen los porcentajes de autoconsumo y '
    'autosuficiencia y los plazos de retorno de la instalación y del almacenamiento. '
    'La tabla 5.8, al final del apartado, reúne los valores principales y su procedencia. '
    'Los resultados finales corresponden a la instalación sin batería; la simulación de '
    'almacenamiento solo se utiliza para justificar su exclusión.'
)

# Cierra el apartado con la tabla principal, después de explicar los indicadores.
summary_caption=t._tbl.getprevious()
last=doc.paragraphs[-1]
last._p.addnext(summary_caption)
summary_caption.addnext(t._tbl)

for p in doc.paragraphs:
    if p.style.name in ('Title','Heading 1','Heading 2') or p.text.rstrip().endswith(':'):
        p.paragraph_format.keep_with_next=True
    if p._p.xpath('.//m:oMath'):
        s=p._p.getnext()
        if s is not None and s.xpath('.//m:oMath'):p.paragraph_format.keep_with_next=True
    if p.style.name in ('Title','Heading 1'):
        following=p._p.getnext()
        if following is not None and following.tag==qn('w:p'):
            Paragraph(following,p._parent).paragraph_format.keep_together=True
doc.save(TARGET)

check=Document(TARGET)
assert len(check.tables)==8
assert len(check.inline_shapes)==2
assert len(check._element.xpath('//m:oMath'))==37
assert len([p for p in check.paragraphs if p.text.startswith('Tabla 5.')])==8
assert len([p for p in check.paragraphs if p.text.startswith('Figura 5.')])==2
assert math.isclose(sum(base[f'coste_p{n}_eur'] for n in (1,2,3)),base['coste_compra_eur'],abs_tol=1e-8)
assert math.isclose(sum(case[f'coste_p{n}_eur'] for n in (1,2,3)),case['coste_compra_eur'],abs_tol=1e-8)
with ZipFile(SOURCE) as a,ZipFile(TARGET) as b:
    names=[n for n in a.namelist() if n.startswith('word/media/')]
    assert {sha256(a.read(n)).digest() for n in names}=={sha256(b.read(n)).digest() for n in names}

template=(ROOT/'tmp/caso_sin_bateria_independiente/renderizar_word.ps1').read_text(encoding='utf-8-sig')
template=template.replace('output\\informe_sin_bateria_capturas_programa\\Caso_sin_bateria_independiente.docx',
    'output\\informe_sin_bateria_tablas_y_calculos\\Caso_sin_bateria_tablas_y_calculos_explicados.docx')
template=template.replace('tmp\\caso_sin_bateria_independiente\\render','tmp\\caso_sin_bateria_tablas\\render')
(Path(__file__).parent/'renderizar_word.ps1').write_text(template,encoding='utf-8-sig')
print(TARGET)
print('Verificados: ocho tablas, dos capturas originales, 37 ecuaciones editables y resultados económicos coherentes.')
