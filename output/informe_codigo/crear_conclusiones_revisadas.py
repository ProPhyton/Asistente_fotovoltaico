from pathlib import Path
base=Path(__file__).resolve().parent
src=(base/'crear_conclusiones.py').read_text(encoding='utf-8')
src=src[:src.index("doc.add_paragraph('6.3.")]
src=src.replace(
'El trabajo también pone de manifiesto la necesidad de diferenciar la compatibilidad técnica de la conveniencia económica. Que un equipo admita una configuración o que una batería permita aprovechar más energía no determina, por sí solo, que esa alternativa sea preferible. La decisión requiere considerar conjuntamente la demanda, los límites de funcionamiento, la inversión y el valor de los intercambios con la red. Esta separación ayuda a interpretar las recomendaciones del programa y a reconocer cuándo una selección depende de un criterio del proyecto o de una restricción del fabricante.',
'El desarrollo también ha permitido identificar funciones que requieren mayor elaboración. La carga de archivos CSV del perfil de consumo está incorporada, pero su adaptación a distintos formatos, la comunicación de errores y la revisión de los datos importados presentan margen de mejora. Asimismo, las explicaciones y la interacción del usuario con el análisis de baterías pueden ampliarse para facilitar la comprensión de sus hipótesis y resultados. Estas partes deben considerarse aspectos pendientes de perfeccionamiento de la aplicación, y no funcionalidades completamente cerradas.')
src=src.replace(
'La organización del código en módulos facilita la revisión y la ampliación del trabajo. Las pruebas automatizadas aportan comprobaciones de conservación de energía, límites de almacenamiento y coherencia de determinados indicadores económicos. No obstante, el alcance alcanzado corresponde a una herramienta de análisis bajo hipótesis definidas. La verificación de sus operaciones no equivale a certificar un proyecto ejecutable ni a demostrar su precisión para cualquier instalación. La interpretación de los resultados debe acompañarse de las limitaciones expuestas en la metodología.',
'La organización modular y las pruebas automatizadas aportan una base para revisar y ampliar el programa. Se dispone de comprobaciones de conservación de energía, límites de almacenamiento y coherencia de determinados indicadores económicos. El objetivo de integrar el procedimiento de cálculo se ha materializado, aunque la importación de consumos y la presentación del análisis de baterías requieren desarrollo adicional. Por tanto, el resultado debe valorarse como una herramienta funcional de análisis con aspectos pendientes de mejora, cuya verificación no equivale a una validación completa para cualquier instalación.')
exec(src)

doc.add_paragraph('6.3. Líneas futuras','Heading 1')
p('Las futuras ampliaciones deberían atender tanto a las funciones que todavía requieren perfeccionamiento como a la mejora de los modelos de cálculo. Se proponen las siguientes líneas de trabajo:')

numbering=doc.part.numbering_part.element
abstract_id=max([int(e.get(qn('w:abstractNumId'))) for e in numbering.findall(qn('w:abstractNum'))]+[0])+1
num_id=max([int(e.get(qn('w:numId'))) for e in numbering.findall(qn('w:num'))]+[0])+1
abstract=OxmlElement('w:abstractNum'); abstract.set(qn('w:abstractNumId'),str(abstract_id))
level=OxmlElement('w:lvl'); level.set(qn('w:ilvl'),'0')
for tag,val in [('start','1'),('numFmt','bullet'),('lvlText','-'),('lvlJc','left')]:
    e=OxmlElement('w:'+tag); e.set(qn('w:val'),val); level.append(e)
pr=OxmlElement('w:pPr'); ind=OxmlElement('w:ind'); ind.set(qn('w:left'),'300'); ind.set(qn('w:hanging'),'220'); pr.append(ind); level.append(pr)
abstract.append(level); numbering.append(abstract)
num=OxmlElement('w:num'); num.set(qn('w:numId'),str(num_id))
ref=OxmlElement('w:abstractNumId'); ref.set(qn('w:val'),str(abstract_id)); num.append(ref); numbering.append(num)

items=[
('Completar y reforzar la carga de archivos CSV. ', 'Ampliar la compatibilidad con archivos de distintas distribuidoras, incluyendo separadores, nombres de columnas y formatos de fecha. Incorporar una vista previa, mensajes de error más claros y controles de registros duplicados o ausentes. Debería indicarse expresamente si la simulación utiliza la curva importada o un perfil estimado de respaldo.'),
('Mejorar las explicaciones y el uso de las baterías. ', 'Desarrollar una presentación más guiada de la selección de equipos, la capacidad útil y los límites de carga y descarga. Añadir ejemplos y gráficos que permitan distinguir energía almacenada, energía entregada, pérdidas y ahorro adicional, de manera que el usuario comprenda por qué una batería resulta adecuada o no para su consumo.'),
('Ampliar el modelo de almacenamiento. ', 'Incorporar eficiencias variables, degradación y estrategias de gestión alternativas. También podría representarse el acoplamiento en corriente continua para estudiar la recuperación de energía que actualmente se considera recortada por el inversor.'),
('Contrastar el programa con instalaciones reales. ', 'Comparar las estimaciones con medidas de producción, consumo, intercambios con la red y estado de la batería. Esta validación permitiría cuantificar las desviaciones y, si existen datos suficientes, evaluar una resolución temporal inferior a una hora.'),
('Mejorar la representación de la cubierta. ', 'Incorporar obstáculos, zonas no utilizables y sombras locales para representar mejor las condiciones de instalación. Esta ampliación complementaría el cálculo geométrico actual y permitiría estudiar distribuciones de módulos más próximas a las condiciones reales.'),
('Profundizar en la evaluación económica. ', 'Complementar el retorno simple con flujos descontados, mantenimiento, degradación y sustitución de equipos. Analizar la sensibilidad a precios, inversión y perfiles de demanda permitiría valorar si la elección se mantiene al modificar las hipótesis.'),
('Ampliar los catálogos y la comparación de alternativas. ', 'Actualizar equipos, tarifas y fichas técnicas, conservando la procedencia de los datos. Una búsqueda de combinaciones permitiría comparar inversión, ahorro y autosuficiencia. Las nuevas funciones deberían acompañarse de pruebas que comprueben su integración con los cálculos existentes.')
]
for label,text in items:
    x=doc.add_paragraph()
    x.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    x.paragraph_format.space_after=Pt(8)
    x.paragraph_format.keep_together=True
    props=x._p.get_or_add_pPr(); np=OxmlElement('w:numPr')
    il=OxmlElement('w:ilvl'); il.set(qn('w:val'),'0'); np.append(il)
    ni=OxmlElement('w:numId'); ni.set(qn('w:val'),str(num_id)); np.append(ni); props.append(np)
    x.add_run(label).bold=True
    x.add_run(text)
for root in [doc.styles.element,doc.element]:
    for border in list(root.iter(qn('w:pBdr'))):border.getparent().remove(border)
doc.core_properties.title='Conclusiones y líneas futuras del TFG sobre autoconsumo fotovoltaico'
doc.core_properties.author=''
out=OUT/'Capitulo_6_conclusiones_revisadas.docx'
doc.save(out)
print('Palabras:',sum(len(x.text.split()) for x in doc.paragraphs))
print(out)
