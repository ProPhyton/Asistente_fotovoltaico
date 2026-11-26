from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from PIL import Image
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'output/informe_sin_bateria_redaccion_simple/Caso_sin_bateria_redaccion_simple.docx'
OUT=ROOT/'output/informe_sin_bateria_capturas_integradas'
OUT.mkdir(parents=True,exist_ok=True)
TARGET=OUT/'Caso_sin_bateria_capturas_integradas.docx'
CAPTURE=Path('C:/Users/gkbm2/AppData/Local/Temp/codex-clipboard-5618226e-0086-40ee-b66e-f505ab7e8b31.png')
doc=Document(SOURCE)

def find(prefix):return next(p for p in doc.paragraphs if p.text.startswith(prefix))
def after(anchor,text=None,style=None):
    element=OxmlElement('w:p');anchor._p.addnext(element)
    p=Paragraph(element,anchor._parent)
    if style:p.style=style
    if text:p.add_run(text)
    return p

# La captura de resultados PVGIS pasa a ser la última de la secuencia de cinco figuras.
for p in doc.paragraphs:
    for node in p._p.xpath('.//w:t'):
        if node.text:
            node.text=node.text.replace('Figura 5.2.','Figura 5.5.').replace('figura 5.2','figura 5.5')

def insert_capture(anchor,number,caption,alt,crop,width):
    # Se conserva la captura original y se encuadra dentro de Word sin editar sus píxeles.
    p=after(anchor);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(4);p.paragraph_format.space_after=Pt(4)
    p.paragraph_format.keep_with_next=True
    run=p.add_run();picture=run.add_picture(str(CAPTURE),width=Cm(width))
    picture._inline.docPr.set('descr',alt)
    l,t,r,b=crop
    with Image.open(CAPTURE) as original:w,h=original.size
    visible_w=w*(1-(l+r)/100000)
    visible_h=h*(1-(t+b)/100000)
    height=Cm(width*visible_h/visible_w)
    fill=picture._inline.xpath('.//pic:blipFill')[0]
    source_rect=OxmlElement('a:srcRect')
    for key,val in zip(('l','t','r','b'),crop):source_rect.set(key,str(val))
    fill.insert(1,source_rect)
    picture._inline.extent.cy=height
    picture._inline.xpath('.//a:xfrm/a:ext')[0].set('cy',str(height))
    cap=after(p,style='Caption');cap.paragraph_format.keep_with_next=True
    cap.paragraph_format.space_after=Pt(2)
    cap.add_run(f'Figura 5.{number}. ').bold=True
    cap.add_run(caption)
    for rr in cap.runs:
        rr.font.name='Times New Roman';rr.font.size=Pt(10);rr.font.color.rgb=RGBColor(0,0,0)
    origin=after(cap,'Fuente: captura del programa facilitada por el autor del TFG.')
    origin.paragraph_format.space_after=Pt(8)
    for rr in origin.runs:rr.font.name='Times New Roman';rr.font.size=Pt(9)
    anchor.paragraph_format.keep_with_next=True
    anchor.paragraph_format.keep_together=True

solar=find('Los 4 kWp corresponden a la consulta inicial de PVGIS')
solar.add_run(' La figura 5.2 muestra los parámetros introducidos para realizar esta consulta de referencia.')
insert_capture(solar,2,
    'Configuración de referencia de la estimación solar: 4 kWp, pérdidas del 14 %, inclinación de 33,47° y azimut de 0°.',
    'Panel Estimación solar con la potencia de referencia y los parámetros usados en la consulta PVGIS.',
    (1874,1764,50609,53616),11.5)

consumption=find('El caso de estudio considera una vivienda con un consumo eléctrico anual')
consumption.text=(
    'El consumo anual de la vivienda, de 2.650 kWh, se introduce mediante el modo Manual de '
    'la aplicación, como se muestra en la figura 5.3. Para adaptar su reparto se consideran '
    'tres ocupantes, radiadores eléctricos de uso ocasional y ausencia de aire acondicionado. '
    'Se selecciona el hábito «mayor consumo al volver del trabajo», que asigna mayor peso '
    'a la demanda al final de la tarde y durante la noche.'
)
insert_capture(consumption,3,
    'Introducción manual del consumo eléctrico anual de la vivienda: 2.650 kWh/año.',
    'Panel Consumo eléctrico en modo Manual con el valor anual de 2650 kWh guardado.',
    (49859,882,656,53616),11.5)

home=find('El reparto estacional se ajusta con los datos del hogar')
home.add_run(' La configuración declarada de ocupación y climatización se muestra en la figura 5.4.')
insert_capture(home,4,
    'Datos del hogar: tres ocupantes, sin aire acondicionado y radiadores eléctricos de uso ocasional. Los 2.160 kWh/año de climatización corresponden a la estimación previa a su ajuste al consumo anual introducido.',
    'Panel Datos del hogar con tres personas, aire acondicionado desactivado, radiadores ocasionales y estimación inicial de climatización de 2160 kWh al año.',
    (1874,46737,187,3880),16.8)

# Ajuste local de espaciado para que las dos fuentes del perfil no queden aisladas.
for prefix in (
    'El consumo anual de la vivienda, de 2.650 kWh',
    'La distribución temporal parte de una referencia residencial',
    'El reparto estacional se ajusta con los datos del hogar',
    'La suma inicial, 2.926',
    'Se trabaja con un año no bisiesto',
    'Ch representa la energía consumida',
):
    find(prefix).paragraph_format.space_after=Pt(3)

doc.core_properties.subject='Caso sin batería con dos tablas y capturas del programa intercaladas en la explicación'
doc.save(TARGET)

check=Document(TARGET)
assert len(check.tables)==2
assert len(check.inline_shapes)==5
assert len(check._element.xpath('//m:oMath'))==34
captions=[p.text for p in check.paragraphs if p.text.startswith('Figura 5.')]
assert len(captions)==5
assert all(c.startswith(f'Figura 5.{i}.') for i,c in enumerate(captions,1)),captions
assert any('Tabla 5.2.' in p.text for p in check.paragraphs)
with ZipFile(SOURCE) as a,ZipFile(TARGET) as b:
    original={sha256(a.read(n)).digest() for n in a.namelist() if n.startswith('word/media/')}
    expected=original|{sha256(CAPTURE.read_bytes()).digest()}
    actual={sha256(b.read(n)).digest() for n in b.namelist() if n.startswith('word/media/')}
    assert actual==expected

template=(ROOT/'tmp/caso_sin_bateria_simple/renderizar_word.ps1').read_text(encoding='utf-8-sig')
template=template.replace('output\\informe_sin_bateria_redaccion_simple\\Caso_sin_bateria_redaccion_simple.docx',
    'output\\informe_sin_bateria_capturas_integradas\\Caso_sin_bateria_capturas_integradas.docx')
template=template.replace('tmp\\caso_sin_bateria_simple\\render','tmp\\capturas_intercaladas\\render')
template=template.replace('[12]','[1-5]')
(Path(__file__).parent/'renderizar_word.ps1').write_text(template,encoding='utf-8-sig')
print(TARGET)
print('Verificadas cinco figuras con capturas originales del programa, dos tablas y 34 ecuaciones conservadas.')
