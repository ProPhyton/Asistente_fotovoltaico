from pathlib import Path
import re, sys
from docx import Document
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/informe_sin_bateria_bateria_economia_simple/Caso_sin_bateria_bateria_economia_simple.docx'
OUT=ROOT/'output/informe_sin_bateria_tejado_actualizado'
WORK=ROOT/'tmp/tejado_actualizado'
OUT.mkdir(parents=True,exist_ok=True); WORK.mkdir(parents=True,exist_ok=True)
TARGET=OUT/'Caso_sin_bateria_tejado_actualizado.docx'
doc=Document(SOURCE)
math_before=[etree.tostring(x) for x in doc._element.xpath('//m:oMath')]

# Actualiza los datos medidos del caso en la primera tabla.
table=doc.tables[0]
updates={
    'Coordenadas aproximadas':'43,467034°; −3,798927°',
    'Superficie medida de la cubierta':'88,63 m²',
    'Ancho y longitud para el encaje':'5,81 m y 15,28 m',
}
for row in table.rows:
    label=row.cells[0].text.strip()
    if label in updates:
        para=row.cells[1].paragraphs[0]
        if para.runs:
            para.runs[0].text=updates[label]
            for extra in para.runs[1:]: extra._element.getparent().remove(extra._element)
        else:
            para.add_run(updates[label])

# Elimina la figura de ubicación anterior porque contiene la medición antigua.
stale_para=None
for shape in list(doc.inline_shapes):
    descr=shape._inline.docPr.get('descr','')
    if descr.startswith('Localización y dimensiones de la cubierta'):
        p_el=shape._inline.getparent().getparent().getparent()
        stale_para=p_el
        p_el.getparent().remove(p_el)
        rid=shape._inline.xpath('.//a:blip')[0].get(qn('r:embed'))
        doc.part.drop_rel(rid)
        break
assert stale_para is not None

def remove_para(p): p._p.getparent().remove(p._p)
for p in list(doc.paragraphs):
    if p.text.startswith('La figura 5.1 permite identificar los datos de localización'):
        remove_para(p)
    elif p.text.startswith('Figura 5.1. Localización y dimensiones de la cubierta'):
        remove_para(p)
    elif p.text.startswith('Fuente: captura facilitada por el autor del TFG.'):
        remove_para(p)

# Los pies restantes se desplazan una posición al retirar la imagen obsoleta.
for p in doc.paragraphs:
    if 'figura 5.' in p.text.lower():
        p.text=re.sub(r'(?i)(figura\s+5\.)([2-5])',lambda m:m.group(1)+str(int(m.group(2))-1),p.text)
        if p.text.startswith('Figura 5.'):
            for run in p.runs:
                run.font.name='Times New Roman'; run.font.size=Pt(10); run.font.color.rgb=RGBColor(0,0,0)
            if p.runs: p.runs[0].bold=True

# Actualiza la explicación de la geometría del tejado y la capacidad de montaje.
for p in doc.paragraphs:
    if p.text.startswith('La superficie procede de los cuatro vértices marcados'):
        p.text=(
            'La cubierta presenta un área medida de 88,63 m². Para estimar el encaje se '
            'utilizan unas dimensiones aproximadas de 5,81 m de ancho y 15,28 m de largo, '
            'obtenidas a partir de sus lados. Al tratarse de un polígono, el producto de '
            'estas dimensiones no tiene por qué coincidir exactamente con el área medida. '
            'La producción de referencia de PVGIS no cambia, ya que las coordenadas '
            'introducidas coinciden con las del caso anterior a la precisión utilizada.'
        )
    elif p.text.startswith('En posición horizontal caben dos módulos a lo ancho'):
        p.text=(
            'Con las dimensiones actualizadas, en posición horizontal caben dos módulos '
            'a lo ancho y catorce a lo largo: 2 × 14 = 28 módulos. En posición vertical '
            'caben cinco a lo ancho y seis a lo largo: 5 × 6 = 30 módulos. El máximo '
            'geométrico estimado es, por tanto, de 30 módulos, sin descontar obstáculos '
            'ni accesos. La separación mínima de 6,5 mm se toma del manual de instalación '
            'de Canadian Solar para permitir la dilatación térmica de los marcos. La '
            'propuesta de cinco módulos queda dentro de esta capacidad.'
        )

assert len(doc.tables)==2
assert len(doc.inline_shapes)==4
assert math_before==[etree.tostring(x) for x in doc._element.xpath('//m:oMath')]
doc.save(TARGET)

check=Document(TARGET)
assert len(check.tables)==2 and len(check.inline_shapes)==4
assert len(check._element.xpath('//m:oMath'))==34
assert check.tables[0].cell(2,1).text=='88,63 m²'
assert check.tables[0].cell(3,1).text=='5,81 m y 15,28 m'
figures=[p.text for p in check.paragraphs if p.text.startswith('Figura 5.')]
assert len(figures)==4,figures
assert [re.match(r'Figura 5\.(\d+)\.',x).group(1) for x in figures]==['1','2','3','4']

template=(ROOT/'tmp/bateria_economia_simple/renderizar_word.ps1').read_text(encoding='utf-8-sig')
template=template.replace('output\\informe_sin_bateria_bateria_economia_simple\\Caso_sin_bateria_bateria_economia_simple.docx',
    'output\\informe_sin_bateria_tejado_actualizado\\Caso_sin_bateria_tejado_actualizado.docx')
template=template.replace('tmp\\bateria_economia_simple\\render','tmp\\tejado_actualizado\\render')
(WORK/'renderizar_word.ps1').write_text(template,encoding='utf-8-sig')
print(TARGET)
print('Actualizados area/coordenadas/dimensiones y capacidad 28 horizontal / 30 vertical; cinco modulos siguen cabiendo.')
print('Produccion, balances energeticos y economicos conservados porque las coordenadas coinciden a seis decimales.')
print('Retirada la figura antigua de ubicacion; conservadas cuatro capturas vigentes, dos tablas y 34 ecuaciones.')
