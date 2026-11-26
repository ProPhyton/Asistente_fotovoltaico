from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import re
from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'output/informe_sin_bateria_con_figuras/Caso_sin_bateria_con_figuras_explicativas.docx'
OUT=ROOT/'output/informe_sin_bateria_capturas_programa'
OUT.mkdir(parents=True,exist_ok=True)
TARGET=OUT/'Caso_sin_bateria_solo_capturas_programa.docx'
doc=Document(SOURCE)

def delete(p):
    p._p.getparent().remove(p._p)

# Retira las siete figuras elaboradas fuera de la aplicación, con sus textos asociados.
kept={'Figura 5.1.','Figura 5.4.'}
removed=[]
for p in list(doc.paragraphs):
    if p.style.name!='Caption' or not p.text.startswith('Figura 5.'):
        continue
    if any(p.text.startswith(s) for s in kept):
        continue
    number=re.match(r'Figura (5\.\d+)\.',p.text).group(1)
    picture=p._p.getprevious()
    intro=picture.getprevious()
    source=p._p.getnext()
    assert picture.xpath('.//w:drawing'),number
    assert ''.join(source.itertext()).startswith('Fuente:'),number
    assert 'figura '+number in ''.join(intro.itertext()).lower(),number
    for element in (intro,picture,p._p,source):
        element.getparent().remove(element)
    removed.append(number)

assert len(removed)==7

# El primer apartado reúne la definición y el funcionamiento del caso sin batería.
intro=next(p for p in doc.paragraphs if p.text.startswith('Se define un caso de estudio residencial'))
intro.text=(
    'Se define un caso de estudio residencial en Santander para analizar el dimensionamiento '
    'fotovoltaico y su aprovechamiento energético. Se mantienen los datos del emplazamiento, '
    'la cubierta y la demanda como referencia para comparar configuraciones con y sin almacenamiento. '
    'En este caso se estudia una instalación conectada a la red sin batería: la generación atiende '
    'primero el consumo de la vivienda, los excedentes se vierten a la red y la demanda no cubierta '
    'se satisface mediante compras de electricidad. El desarrollo comprende el tratamiento de los '
    'datos, el dimensionamiento y las comprobaciones técnicas y económicas que justifican la '
    'configuración seleccionada.'
)
for p in list(doc.paragraphs):
    if p.text=='5.2 Instalación sin batería' or p.text.startswith((
        'Se estudia una instalación conectada a la red en la que',
        'El desarrollo comprende la preparación del perfil horario',
    )):
        delete(p)
    elif p.text.startswith('La figura 5.9 completa los resultados'):
        p.text=(
            'La interpretación depende del perfil estimado, la meteorología y los precios adoptados. '
            'Antes de instalar el equipo debe confirmarse el suministro trifásico y completarse '
            'el diseño de ejecución.'
        )

# Renumera los apartados y sus referencias, sin alterar las ecuaciones ni los hipervínculos.
for p in doc.paragraphs:
    if p.style.name in ('Title','Heading 1'):
        match=re.match(r'^5\.([3-9]) (.*)$',p.text)
        if match:
            p.text=f'5.{int(match.group(1))-1} '+match.group(2)
    for node in p._p.xpath('.//w:t'):
        if node.text:
            node.text=re.sub(r'(apartado\s+)5\.([3-9])(?!\d)',
                lambda m:m.group(1)+f'5.{int(m.group(2))-1}',node.text)
            node.text=node.text.replace('figura 5.4','figura 5.2').replace('Figura 5.4','Figura 5.2')

# Elimina de la copia las relaciones a los gráficos retirados.
used={b.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
      for b in doc._element.xpath('.//a:blip')}
for rid,rel in list(doc.part.rels.items()):
    if rel.reltype==RT.IMAGE and rid not in used:
        doc.part.drop_rel(rid)

doc.core_properties.subject='Caso sin batería apartados 5.1 a 5.8 con capturas reales del programa'
doc.save(TARGET)

check=Document(TARGET)
expected=[
 '5.1 Definición del caso de estudio','5.2 Introducción y tratamiento',
 '5.3 Selección de módulos y dimensionamiento',
 '5.4 Selección de inversor y comprobaciones eléctricas','5.5 Análisis térmico',
 '5.6 Análisis de baterías','5.7 Balance económico','5.8 Presentación de resultados',
]
heads=[p.text for p in check.paragraphs if p.style.name in ('Title','Heading 1')]
assert heads==expected,heads
assert len(check.inline_shapes)==2
assert len(check._element.xpath('//m:oMath'))==32
captions=[p.text for p in check.paragraphs if p.style.name=='Caption']
assert len(captions)==2
assert captions[0].startswith('Figura 5.1.') and captions[1].startswith('Figura 5.2.')
assert not any('elaboración propia' in p.text for p in check.paragraphs)
assert not any(re.search(r'(?:figura|Figura) 5\.[3-9]',p.text) for p in check.paragraphs)
assert not any('apartado 5.9' in p.text for p in check.paragraphs)

actual_sources=[
 Path('C:/Users/gkbm2/AppData/Local/Temp/codex-clipboard-5c6e8bab-ab1d-4dc8-864d-fb6a11e02599.png'),
 Path('C:/Users/gkbm2/AppData/Local/Temp/codex-clipboard-e24d678d-3341-4d34-a52f-b97ef44f10b9.png')]
with ZipFile(TARGET) as z:
    media=[n for n in z.namelist() if n.startswith('word/media/')]
    assert len(media)==2,media
    assert {sha256(z.read(n)).hexdigest() for n in media}=={sha256(p.read_bytes()).hexdigest() for p in actual_sources}
print(TARGET)
print('Verificado: 5.2 fusionado con 5.1; numeración 5.1 a 5.8; solo dos capturas originales; 32 ecuaciones conservadas.')
