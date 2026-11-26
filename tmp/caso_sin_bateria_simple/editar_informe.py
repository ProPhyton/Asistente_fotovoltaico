from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from docx import Document
from docx.shared import Cm,Pt
from docx.oxml import OxmlElement

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'output/informe_sin_bateria_tablas_y_calculos/Caso_sin_bateria_tablas_y_calculos_explicados.docx'
OUT=ROOT/'output/informe_sin_bateria_redaccion_simple'
OUT.mkdir(parents=True,exist_ok=True)
TARGET=OUT/'Caso_sin_bateria_redaccion_simple.docx'
doc=Document(SOURCE)
tables=list(doc.tables)

def find(prefix):return next(p for p in doc.paragraphs if p.text.startswith(prefix))
def delete(element):element.getparent().remove(element)

# Solo se mantienen los datos de entrada y el resumen final.
for t in tables[1:7]:
    cap=t._tbl.getprevious()
    assert ''.join(cap.itertext()).startswith('Tabla 5.')
    delete(cap);delete(t._tbl)

find('Se obtienen 28 módulos en horizontal').text=(
    'En posición horizontal caben dos módulos a lo ancho y catorce a lo largo, '
    'por lo que se obtienen 2 × 14 = 28 módulos. En vertical caben cinco a lo ancho '
    'y seis a lo largo: 5 × 6 = 30 módulos. Se adopta treinta como máximo geométrico, '
    'sin descontar obstáculos ni accesos. La separación es una hipótesis del programa '
    'y debe contrastarse con las instrucciones de montaje.'
)

find('El límite por MPP permite').text=(
    'El intervalo MPP permite hasta dieciséis módulos en serie y el límite absoluto de Voc '
    'permite diecisiete. Se adopta el menor de ambos para cumplir simultáneamente las dos '
    'condiciones. La cadena seleccionada cumple 4 ≤ 5 ≤ 16. Al multiplicar por cinco las '
    'tensiones de un módulo, se obtienen 193,59 V de Vmp a 70 °C, 249,43 V de Vmp a −10 °C '
    'y 292,93 V de Voc a −10 °C. Estos valores respetan el mínimo de diseño de 125 V, '
    'el máximo MPP de 800 V y la tensión máxima de entrada de 1.000 V, respectivamente.'
)

# Explica la comparación horaria con un ejemplo breve, sin repetir tres fórmulas.
example=find('Por ejemplo, en un intervalo diurno simulado')
for _ in range(3):
    e=example._p.getnext()
    assert e.xpath('.//m:oMath')
    delete(e)
example.text=(
    'Por ejemplo, si durante una hora se generan 0,71725 kWh y se consumen 0,16646 kWh, '
    'se aprovechan directamente 0,16646 kWh. El excedente es la diferencia, '
    '0,71725 − 0,16646 = 0,55079 kWh, y no se necesita comprar electricidad. '
    'Este cálculo se repite para cada una de las horas del año.'
)
find('La misma comparación se repite para las 8.760 horas').text=(
    'La suma de las 8.760 comparaciones proporciona 848,88 kWh/año de autoconsumo directo, '
    '2.199,87 kWh/año de excedentes y 1.801,12 kWh/año de compras a la red. '
    'Estos resultados permiten comprobar tanto el consumo anual de la vivienda como la '
    'producción fotovoltaica:'
)
find('Se verifican las dos identidades de conservación').text=(
    'El autoconsumo directo más las compras reconstruye el consumo anual. El autoconsumo '
    'directo más los excedentes reconstruye la producción anual:'
)
find('La primera reconstruye el consumo; la segunda').text=(
    'Aunque la producción anual supera los 2.650 kWh consumidos, no toda se aprovecha '
    'en la vivienda. Parte se genera cuando la demanda es baja y se exporta, mientras que '
    'en otros momentos es necesario comprar electricidad. Por ello, el autoconsumo se '
    'calcula mediante la coincidencia horaria de generación y demanda, y no restando '
    'únicamente sus totales anuales.'
)
find('La diferencia entre entrada y entrega es una pérdida del ciclo').text=(
    'La diferencia entre entrada y entrega representa las pérdidas de carga y descarga: '
    '872,29 − 787,24 = 85,05 kWh/año. Con la batería simulada, las compras se reducirían '
    'a 1.801,12 − 787,24 = 1.013,88 kWh/año y los excedentes a '
    '2.199,87 − 872,29 = 1.327,58 kWh/año. Estos beneficios solo corresponden a la '
    'alternativa evaluada y no se añaden al resultado final sin batería.'
)
find('El ahorro adicional no equivale al valor de toda la energía descargada').text=(
    'La conveniencia de la batería se determina valorando también el cambio económico. '
    'Además de reducir las compras, el almacenamiento disminuye los excedentes que '
    'recibirían compensación. Al aplicar la tarifa y la liquidación mensual del modelo, '
    'el coste variable anual pasaría de 259,62 € sin batería a 139,70 € con batería. '
    'La diferencia representa su ahorro adicional:'
)
find('El retorno simple adicional se obtiene dividiendo el coste del equipo de batería').text=(
    'El coste de referencia del equipo de batería es de 4.109,27 €, sin IVA ni montaje. '
    'Al dividirlo entre el ahorro adicional se obtiene su retorno simple:'
)
find('Ibat representa la inversión adicional en el equipo').text=(
    'Ibat es la inversión adicional en el equipo y ΔAbat es el ahorro anual añadido '
    'respecto a la instalación sin batería. El retorno de 34,27 años supera el criterio '
    'de ocho años adoptado por el programa, que se utiliza como umbral de decisión. '
    'Por tanto, bajo las hipótesis del caso, no se considera conveniente incorporar '
    'almacenamiento y se mantiene la configuración sin batería.'
)

# Presupuesto y tarifa en texto, con los datos necesarios para seguir las operaciones.
find('El coste de módulos es 5 × 120 = 600').text=(
    'Los cinco módulos se valoran a 120 € por unidad, de modo que su coste es '
    '5 × 120 = 600 €. Al añadir los 1.529,07 € del inversor se obtiene un subtotal '
    'de equipos de 2.129,07 €. Sobre este importe se estiman la estructura y el material '
    'eléctrico, con un 10 % cada uno, equivalentes a 212,91 € por partida. '
    'El montaje se estima en un 15 %, 319,36 €, y la legalización en un 5 %, 106,45 €. '
    'La suma de las partidas, redondeadas a céntimos, proporciona una inversión inicial '
    'de 2.980,70 € sin IVA. El precio del panel y los costes auxiliares son hipótesis '
    'del proyecto; no se incluye ninguna inversión en batería.'
)
find('La tarifa de referencia es Octopus Solar').text=(
    'Se utiliza Octopus Solar como tarifa de referencia, consultada el 12/11/2026 con '
    'el selector de impuestos desactivado: 0,254 €/kWh en P1, 0,187 €/kWh en P2 '
    'y 0,156 €/kWh en P3. El coste se obtiene multiplicando la energía comprada '
    'en cada hora por el precio de su periodo y sumando los resultados.'
)
find('Los consumos por periodo proceden de agrupar las 8.760 horas').text=(
    'Por ejemplo, sin instalación fotovoltaica se consumen en P1 un total de '
    '751,13554 kWh/año. Su valoración es 751,13554 × 0,254 = 190,78843 €. '
    'La misma operación se realiza para P2 y P3. La suma anual del modelo es '
    '508,13551 € sin fotovoltaica y 336,61811 € con fotovoltaica, antes de '
    'compensar excedentes. Los cálculos conservan la precisión interna y los '
    'resultados económicos finales se presentan redondeados a céntimos.'
)
find('Para interpretar los resultados se distinguen los porcentajes').text=(
    'Los resultados se interpretan mediante el aprovechamiento de la energía y el '
    'retorno de la inversión. Se distinguen el porcentaje de autoconsumo, referido '
    'a la producción, y la autosuficiencia, referida al consumo. La tabla 5.2 '
    'recoge al final los valores principales de la instalación sin batería.'
)

# Mantiene las fórmulas esenciales y presenta el retorno de la batería de forma breve.
helpers=(ROOT/'tmp/informe_sin_bateria_7p/crear_informe.py').read_text(encoding='utf-8')
helpers=helpers[helpers.index('def r(text):'):helpers.index('doc=Document()')]
exec(compile(helpers,__file__,'exec'))
def change_eq(p,*parts):
    for node in p._p.xpath('./m:oMath'):p._p.remove(node)
    e=OxmlElement('m:oMath');e.extend(seq(*parts));p._p.append(e)
for p in doc.paragraphs:
    math_text=''.join(p._p.xpath('.//m:t/text()'))
    if math_text.startswith('ΔAbat'):
        change_eq(p,sub('ΔA','bat'),' = 259,62 − 139,70 = 119,92 €/año')
    elif math_text.startswith('Tbat'):
        change_eq(p,sub('T','bat'),' = ',frac(sub('I','bat'),sub('ΔA','bat')),
                  ' = ',frac('4.109,27','119,92'),' ≈ 34,27 años')

# Tabla final compacta, sin repetir la explicación del procedimiento en otra columna.
summary=tables[-1]
while len(summary.columns)>2:
    for tr in summary._tbl.tr_lst:
        tr.remove(tr.tc_lst[-1])
    summary._tbl.tblGrid.remove(summary._tbl.tblGrid.gridCol_lst[-1])
rows=[
 ('Potencia fotovoltaica instalada','2,50 kWp'),
 ('Producción fotovoltaica anual','3.048,75 kWh/año'),
 ('Consumo de la vivienda','2.650,00 kWh/año'),
 ('Autoconsumo directo','848,88 kWh/año'),
 ('Excedentes a la red','2.199,87 kWh/año'),
 ('Compras a la red','1.801,12 kWh/año'),
 ('Porcentaje de autoconsumo','27,84 %'),
 ('Autosuficiencia','32,03 %'),
 ('Inversión sin batería','2.980,70 € sin IVA'),
 ('Ahorro anual estimado','248,51 €/año'),
 ('Retorno simple de la instalación','11,99 años'),
 ('Batería en la configuración final','No se incorpora'),
]
while len(summary.rows)>len(rows)+1:summary._tbl.remove(summary.rows[-1]._tr)
summary.rows[0].cells[0].text='Magnitud'
summary.rows[0].cells[1].text='Resultado'
for row,values in zip(summary.rows[1:],rows):
    for cell,value in zip(row.cells,values):cell.text=value
for j,w in enumerate((10.4,6.79)):
    summary.columns[j].width=Cm(w)
    for row in summary.rows:row.cells[j].width=Cm(w)
for i,row in enumerate(summary.rows):
    for j,cell in enumerate(row.cells):
        for p in cell.paragraphs:
            p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1
            p.paragraph_format.keep_with_next=i<len(summary.rows)-1
            for run in p.runs:
                run.font.name='Times New Roman';run.font.size=Pt(10.5);run.bold=i==0

for p in doc.paragraphs:
    for text_node in p._p.xpath('.//w:t'):
        if text_node.text:
            text_node.text=text_node.text.replace('Tabla 5.8.','Tabla 5.2.').replace(
                'Resultados principales y criterio utilizado para su obtención.',
                'Resumen de los resultados de la instalación sin batería.')
    if p.style.name in ('Title','Heading 1','Heading 2') or p.text.rstrip().endswith(':'):
        p.paragraph_format.keep_with_next=True

# Retira los párrafos vacíos que solo separaban las tablas eliminadas.
for p in list(doc.paragraphs):
    if not p.text.strip() and not p._p.xpath('.//m:oMath|.//w:drawing|.//w:br|.//w:sectPr|.//w:fldChar|.//w:commentRangeStart|.//w:commentRangeEnd'):
        delete(p._p)

doc.core_properties.subject='Caso sin batería con redacción simplificada y dos tablas principales'
doc.save(TARGET)
check=Document(TARGET)
assert len(check.tables)==2
assert len(check.inline_shapes)==2
assert len(check._element.xpath('//m:oMath'))==34
assert len([p for p in check.paragraphs if p.text.startswith('Tabla 5.')])==2
for p in check.paragraphs:
    assert not any(f'tabla 5.{n}' in p.text for n in (3,4,6,7,8)),p.text
with ZipFile(SOURCE) as a,ZipFile(TARGET) as b:
    media=[n for n in a.namelist() if n.startswith('word/media/')]
    assert {sha256(a.read(n)).digest() for n in media}=={sha256(b.read(n)).digest() for n in media}

template=(ROOT/'tmp/caso_sin_bateria_tablas/renderizar_word.ps1').read_text(encoding='utf-8-sig')
template=template.replace('output\\informe_sin_bateria_tablas_y_calculos\\Caso_sin_bateria_tablas_y_calculos_explicados.docx',
    'output\\informe_sin_bateria_redaccion_simple\\Caso_sin_bateria_redaccion_simple.docx')
template=template.replace('tmp\\caso_sin_bateria_tablas\\render','tmp\\caso_sin_bateria_simple\\render')
(Path(__file__).parent/'renderizar_word.ps1').write_text(template,encoding='utf-8-sig')
print(TARGET)
print('Verificado: solo dos tablas, dos capturas originales y cálculos explicados en texto.')
