from pathlib import Path
import sys
from lxml import etree
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.text.paragraph import Paragraph
from docx.shared import Pt, RGBColor

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/informe_sin_bateria_figuras_corregidas/Caso_sin_bateria_figuras_corregidas.docx'
OUT=ROOT/'output/informe_sin_bateria_fuentes_meteorologicas'
WORK=ROOT/'tmp/fuentes_meteorologicas'
OUT.mkdir(parents=True,exist_ok=True)
WORK.mkdir(parents=True,exist_ok=True)
TARGET=OUT/'Caso_sin_bateria_fuentes_meteorologicas.docx'
doc=Document(SOURCE)
original_math=[etree.tostring(e) for e in doc._element.xpath('//m:oMath')]

def after(anchor):
    node=OxmlElement('w:p')
    anchor._p.addnext(node)
    return Paragraph(node, anchor._parent)

heading=next(p for p in doc.paragraphs if p.text.startswith('5.3 Selección de módulos'))
p=after(heading)
p.style=doc.styles['Normal']
p.paragraph_format.keep_together=True
p.add_run(
    'La producción fotovoltaica se estima mediante PVGIS v6 para las coordenadas '
    'del emplazamiento. Se selecciona SARAH-3 como fuente de radiación solar, '
    'obtenida mediante observaciones satelitales. PVGIS utiliza también datos '
    'meteorológicos de ERA5/ERA5-Land, como la temperatura ambiente y la velocidad '
    'del viento, para modelizar el comportamiento de los módulos. Son datos '
    'históricos de referencia, no mediciones de la vivienda. La producción '
    'horaria estimada se compara posteriormente con el perfil de consumo '
    'para calcular el autoconsumo, los excedentes y las compras a la red '
    '(Falangas et al., 2026).'
)

anchor=next(p for p in doc.paragraphs if p.text=='Referencia: Canadian Solar (2021), ficha técnica HiKu5 CS3Y-MS')
ref=after(anchor)
ref.style=doc.styles['Normal']
ref.paragraph_format.keep_together=True
ref.paragraph_format.space_after=Pt(5)
ref.add_run('Falangas, A., Gounari, O., Martinez, A., & Taylor, N. (2026). ')
ref.add_run('Photovoltaic Geographic Information System 6: Dataset report & comparison with PVGIS 5.3').italic=True
ref.add_run('. Publications Office of the European Union. ')
for run in ref.runs:
    run.font.size=Pt(9)
    run.font.color.rgb=RGBColor(0,0,0)
url='https://doi.org/10.2760/6046202'
link=OxmlElement('w:hyperlink')
link.set(qn('r:id'),doc.part.relate_to(url,RT.HYPERLINK,is_external=True))
run=OxmlElement('w:r')
props=OxmlElement('w:rPr')
sz=OxmlElement('w:sz');sz.set(qn('w:val'),'18');props.append(sz)
run.append(props)
txt=OxmlElement('w:t');txt.text=url;run.append(txt)
link.append(run);ref._p.append(link)

assert len(doc.tables)==2 and len(doc.inline_shapes)==5
assert not doc._element.xpath('//wp:anchor')
assert not doc._element.xpath('//a:srcRect')
assert original_math==[etree.tostring(e) for e in doc._element.xpath('//m:oMath')]
doc.save(TARGET)

template=(ROOT/'tmp/figuras_corregidas/renderizar_word.ps1').read_text(encoding='utf-8-sig')
template=template.replace('output\\informe_sin_bateria_figuras_corregidas\\Caso_sin_bateria_figuras_corregidas.docx',
    'output\\informe_sin_bateria_fuentes_meteorologicas\\Caso_sin_bateria_fuentes_meteorologicas.docx')
template=template.replace('tmp\\figuras_corregidas\\render','tmp\\fuentes_meteorologicas\\render')
(WORK/'renderizar_word.ps1').write_text(template,encoding='utf-8-sig')
print(TARGET)
print('Añadidos un párrafo y su referencia oficial. Conservadas cinco imágenes en línea, dos tablas y todas las ecuaciones.')
