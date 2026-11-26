from pathlib import Path
base=Path(__file__).resolve().parent
exec((base/'crear_documento.py').read_text(encoding='utf-8').split("doc.add_paragraph('4.2.")[0])
normal.font.size=Pt(12)
normal.paragraph_format.line_spacing=1.15
normal.paragraph_format.space_after=Pt(8)
sec.top_margin=sec.bottom_margin=Cm(2.5)
doc.styles['Heading 1'].font.size=Pt(13)
doc.styles['Heading 1'].font.bold=True
doc.styles['Heading 1'].paragraph_format.space_before=Pt(10)
doc.styles['Heading 1'].paragraph_format.space_after=Pt(7)

doc.add_paragraph('6. Conclusiones y trabajo futuro','Title')
doc.add_paragraph('6.1. Conclusiones principales','Heading 1')
for text in [
'En este trabajo se ha desarrollado una herramienta para analizar una instalación fotovoltaica de autoconsumo. El programa permite introducir o estimar el consumo eléctrico, consultar la producción mediante PVGIS, calcular el número de módulos y comprobar su compatibilidad con los inversores del catálogo. También incorpora un análisis del efecto de la temperatura y una simulación del funcionamiento con y sin batería. A partir de los flujos energéticos calculados, estima los costes, el ahorro y el periodo de retorno simple según las condiciones económicas introducidas.',
'El balance horario permite tener en cuenta que producir durante el año una cantidad de energía equivalente al consumo no implica cubrir la demanda en todo momento. En cada intervalo, el programa calcula la energía fotovoltaica utilizada directamente, los excedentes y la electricidad que debe obtenerse de la red. Cuando se incluye una batería, simula la carga con los excedentes y la descarga para cubrir la demanda pendiente. Así, el estudio incorpora el momento en que se produce y se consume la energía, además de sus cantidades anuales.',
'El dimensionamiento combina la estimación de producción con las restricciones del tejado y de los equipos. La aplicación compara la colocación vertical y horizontal de los módulos y evalúa las posibilidades de conexión al inversor. Las comprobaciones de tensión, corriente y potencia consideran las condiciones de temperatura adoptadas. Estas operaciones permiten justificar una configuración dentro del catálogo disponible, aunque no sustituyen el estudio completo de todos los condicionantes de una instalación real.',
'El análisis del almacenamiento considera la capacidad útil de la batería, sus límites de potencia y las pérdidas de carga y descarga. Por tanto, su valoración no se basa únicamente en la capacidad nominal, sino en la energía que puede almacenar y entregar bajo el perfil de consumo simulado. El programa permite comparar este funcionamiento con el caso sin batería. La conveniencia de incorporarla debe valorarse mediante su aprovechamiento y su ahorro adicional, sin asumir que una batería mayor sea siempre la alternativa más adecuada.',
'La evaluación económica utiliza las compras y los excedentes obtenidos en la simulación. Su resultado depende de los precios de electricidad, las condiciones de compensación y el coste de los equipos. Cuando se contempla un monedero virtual, se diferencia el saldo generado del utilizado, evitando contar el saldo pendiente como ahorro realizado. El retorno simple facilita la comparación, pero no constituye un análisis financiero completo ni garantiza que la inversión vaya a recuperarse en ese plazo si cambian las condiciones utilizadas.',
'Las comprobaciones automatizadas revisan operaciones concretas, como la conservación de energía, los límites de almacenamiento y la coherencia de determinados indicadores económicos. Sin embargo, una prueba superada no demuestra por sí sola la precisión del programa para cualquier vivienda. Los resultados dependen de las entradas, de las estimaciones de PVGIS y de las simplificaciones del modelo. Para evaluar su precisión en condiciones reales sería necesario contrastarlos con registros de una instalación en funcionamiento.',
'La revisión del desarrollo también identifica aspectos pendientes de perfeccionamiento. La lectura de archivos CSV está implementada, pero requiere ampliar y comprobar su funcionamiento con distintos formatos, así como mejorar la revisión de los datos importados y los mensajes al usuario. En el análisis de baterías existe margen para explicar mejor la selección, las hipótesis y los resultados. Estas mejoras afectan a la solidez y a la facilidad de uso de la aplicación y deben considerarse parte de su evolución futura.'
]:p(text)

doc.add_paragraph('6.2. Cumplimiento de objetivos','Heading 1')
for text in [
'En relación con la finalidad de reunir el procedimiento de estudio en una aplicación, se han implementado las etapas de entrada de datos, estimación solar, dimensionamiento, comprobación eléctrica y comparación energética y económica. La información obtenida en cada fase se utiliza en las siguientes, lo que permite seguir la relación entre los datos introducidos, la selección de equipos y los resultados presentados.',
'También se dispone de una comparación entre la instalación sin almacenamiento y las alternativas de batería compatibles. El cálculo distingue el consumo directo, la energía suministrada por la batería y las compras a la red. La evaluación económica permite diferenciar el ahorro total frente a la vivienda sin generación del ahorro adicional atribuible al almacenamiento. Esta distinción resulta necesaria para interpretar el papel de la batería en la inversión.',
'El resultado es una herramienta de análisis con funciones implementadas y aspectos que requieren consolidación. La organización modular facilita su revisión y ampliación, mientras que las pruebas aportan comprobaciones sobre casos definidos. Por ello, puede considerarse materializada la integración del procedimiento, manteniendo como tareas pendientes la mejora de la importación de consumos, la presentación del almacenamiento y la validación con datos reales. El alcance del trabajo debe interpretarse bajo las hipótesis y limitaciones expuestas, sin atribuirle una validación general que no se ha realizado.'
]:p(text)

doc.add_paragraph('6.3. Líneas futuras','Heading 1')
p('A partir de las funciones desarrolladas y de las limitaciones identificadas, se proponen las siguientes mejoras:')
numbering=doc.part.numbering_part.element
aid=max([int(e.get(qn('w:abstractNumId'))) for e in numbering.findall(qn('w:abstractNum'))]+[0])+1
nid=max([int(e.get(qn('w:numId'))) for e in numbering.findall(qn('w:num'))]+[0])+1
abstract=OxmlElement('w:abstractNum'); abstract.set(qn('w:abstractNumId'),str(aid))
level=OxmlElement('w:lvl'); level.set(qn('w:ilvl'),'0')
for tag,val in [('start','1'),('numFmt','bullet'),('lvlText','-'),('lvlJc','left')]:
    e=OxmlElement('w:'+tag);e.set(qn('w:val'),val);level.append(e)
pr=OxmlElement('w:pPr');ind=OxmlElement('w:ind');ind.set(qn('w:left'),'300');ind.set(qn('w:hanging'),'220');pr.append(ind);level.append(pr)
abstract.append(level);numbering.append(abstract)
num=OxmlElement('w:num');num.set(qn('w:numId'),str(nid));ref=OxmlElement('w:abstractNumId');ref.set(qn('w:val'),str(aid));num.append(ref);numbering.append(num)
for title,text in [
('Reforzar la importación de archivos CSV. ', 'Ampliar la compatibilidad con distintas distribuidoras y formatos de columnas, fechas y separadores. Incorporar una vista previa y controles más completos de registros duplicados o ausentes. Indicar con claridad si se utiliza el consumo importado o un perfil estimado de respaldo, especialmente cuando el archivo no puede interpretarse correctamente.'),
('Mejorar las explicaciones y el uso de las baterías. ', 'Guiar al usuario en la interpretación de la capacidad útil, la potencia y los resultados. Añadir ejemplos y gráficos que distingan energía almacenada, energía entregada, pérdidas y ahorro adicional. Aclarar las razones de la selección y las condiciones bajo las que el almacenamiento resulta aprovechable.'),
('Ampliar la simulación del almacenamiento. ', 'Representar eficiencias variables, degradación y otras estrategias de gestión. Incorporar el acoplamiento en corriente continua para estudiar el aprovechamiento de energía que el modelo actual considera recortada por la potencia del inversor.'),
('Validar con datos reales. ', 'Contrastar la producción, el consumo, las compras, los excedentes y el estado de la batería con medidas de una instalación. Cuantificar las desviaciones y revisar las hipótesis. Si existen datos suficientes, estudiar intervalos inferiores a una hora.'),
('Detallar la representación del tejado. ', 'Incluir obstáculos, zonas no utilizables y sombras locales. Esta ampliación permitiría complementar el cálculo geométrico y representar mejor las condiciones que afectan a la disposición y a la producción de los módulos.'),
('Completar el análisis económico. ', 'Incorporar flujos descontados, mantenimiento y sustitución de equipos. Evaluar la sensibilidad a precios, inversión y perfiles de consumo para comprobar cómo cambia la elección al modificar las hipótesis.'),
('Ampliar y mantener las alternativas disponibles. ', 'Actualizar equipos, tarifas y fichas técnicas, conservando su procedencia. Extender la comparación de configuraciones según inversión, ahorro y autosuficiencia. Acompañar las nuevas funciones de pruebas que comprueben su integración con el resto del programa.')
]:
    x=doc.add_paragraph();x.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    x.paragraph_format.keep_together=True
    x.paragraph_format.space_after=Pt(8)
    np=OxmlElement('w:numPr');il=OxmlElement('w:ilvl');il.set(qn('w:val'),'0');np.append(il)
    ni=OxmlElement('w:numId');ni.set(qn('w:val'),str(nid));np.append(ni);x._p.get_or_add_pPr().append(np)
    x.add_run(title).bold=True;x.add_run(text)

for root in [doc.styles.element,doc.element]:
    for border in list(root.iter(qn('w:pBdr'))):border.getparent().remove(border)
doc.core_properties.title='Conclusiones y líneas futuras del TFG sobre autoconsumo fotovoltaico'
doc.core_properties.author=''
out=OUT/'Capitulo_6_conclusiones_verificadas.docx'
doc.save(out)
print('Palabras:',sum(len(x.text.split()) for x in doc.paragraphs))
print(out)
