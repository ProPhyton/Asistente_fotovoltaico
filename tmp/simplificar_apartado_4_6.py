from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement

root=Path(__file__).resolve().parents[1]
source=root/'output/informe_codigo/Punto_4_version_esencial_tecnologias.docx'
target=root/'output/informe_codigo/Punto_4_version_final.docx'
doc=Document(source)
heading=next(p for p in doc.paragraphs if p.text=='4 6 Coherencia y limitaciones')
heading.text='4 6 Comprobaciones y límites del programa'
paragraphs=doc.paragraphs
idx=next(i for i,p in enumerate(paragraphs) if p.text==heading.text)
first, second=paragraphs[idx+1:idx+3]
first.text='El balance permite comprobar que toda la energía tenga un origen y un destino. Por ejemplo, si la vivienda consume 5 kWh y recibe 2 kWh de los paneles y 1 kWh de la batería, deberá comprar los 2 kWh restantes a la red. La batería tampoco puede almacenar más energía que su capacidad útil. Si cambian los datos de la instalación, se descartan los resultados afectados para volver a calcularlos.'
second.text='Los resultados son aproximados porque el programa simplifica algunas condiciones reales. Calcula la energía de cada hora y no representa los aumentos de consumo que duran pocos minutos. Además, cuando no hay datos medidos, utiliza hábitos estimados. El número de paneles que cabe en el tejado también es una aproximación que debe comprobarse con un plano detallado.'
element=OxmlElement('w:p')
second._p.addnext(element)
third=Paragraph(element,second._parent)
third.style=second.style
third.alignment=second.alignment
third.text='La batería mantiene la misma capacidad y rendimiento durante la simulación, sin representar su envejecimiento. El plazo de recuperación supone un ahorro anual constante, sin prever cambios de tarifas ni sustituciones. Por ello, el programa permite comparar alternativas, pero una instalación real necesita completar el diseño técnico y el presupuesto.'
doc.save(target)
script=(root/'tmp/punto4_actualizado/renderizar.ps1').read_text(encoding='utf-8-sig')
script=script.replace('Punto_4_programa_actualizado.docx','Punto_4_version_final.docx').replace('tmp\\punto4_actualizado\\render','tmp\\punto4_final\\render')
(root/'tmp/renderizar_punto4_final.ps1').write_text(script,encoding='utf-8-sig')
print(target)
