from pathlib import Path
import json, math
from zipfile import ZipFile
from docx import Document

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'output/informe_sin_bateria_capturas_programa/Caso_sin_bateria_solo_capturas_programa.docx'
TARGET=SOURCE.parent/'Caso_sin_bateria_independiente.docx'
doc=Document(SOURCE)
data=json.loads((ROOT/'output/revision_paso4_santander/balance_economico_detallado.json').read_text(encoding='utf-8'))
battery=next(b for b in data['comparacion_baterias'] if b['modelo_bateria']=='HVS 5.1')
assert math.isclose(battery['coste_bateria_eur']/battery['beneficio_extra_bateria_eur'],battery['amortizacion_bateria_anios'],abs_tol=1e-10)
assert round(battery['coste_bateria_eur'],2)==4109.27
assert round(battery['beneficio_extra_bateria_eur'],2)==119.92
assert round(battery['amortizacion_bateria_anios'],2)==34.27

p=next(p for p in doc.paragraphs if p.text.startswith('Se define un caso de estudio residencial'))
p.text=(
    'Cada instalación se analiza como un caso de estudio independiente, definido por sus propios '
    'datos de ubicación, cubierta, consumo eléctrico y equipos. En este caso se estudia una '
    'instalación fotovoltaica conectada a la red sin batería, situada en Santander. La decisión '
    'se apoya en la evaluación económica del almacenamiento: para una batería BYD HVS 5.1 '
    'se estima un coste de equipo de 4.109,27 €, sin IVA ni instalación, y un ahorro adicional '
    'de 119,92 €/año. El retorno simple adicional calculado es de 34,27 años, superior al '
    'criterio de ocho años del programa. Por ello, bajo las hipótesis adoptadas, no se '
    'considera económicamente conveniente incorporar la batería.'
)

doc.save(TARGET)
check=Document(TARGET)
assert len(check.inline_shapes)==2
assert len(check._element.xpath('//m:oMath'))==32
before=[x.text for x in Document(SOURCE).paragraphs]
after=[x.text for x in check.paragraphs]
assert len(before)==len(after)
assert sum(a!=b for a,b in zip(before,after))==1
with ZipFile(SOURCE) as a,ZipFile(TARGET) as b:
    names=[n for n in a.namelist() if n.startswith('word/media/')]
    assert {n:a.read(n) for n in names}=={n:b.read(n) for n in names}

template=(ROOT/'tmp/caso_sin_bateria_solo_capturas/renderizar_word.ps1').read_text(encoding='utf-8')
template=template.replace('Caso_sin_bateria_solo_capturas_programa.docx','Caso_sin_bateria_independiente.docx')
template=template.replace('tmp\\caso_sin_bateria_solo_capturas\\render','tmp\\caso_sin_bateria_independiente\\render')
(Path(__file__).parent/'renderizar_word.ps1').write_text(template,encoding='utf-8-sig')
print(TARGET)
print('Modificado un solo párrafo; capturas y ecuaciones conservadas; retorno adicional verificado.')
print(p.text)
