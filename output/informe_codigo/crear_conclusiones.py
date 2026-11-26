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
texts=[
'El desarrollo de este trabajo ha permitido integrar en una misma herramienta las etapas principales del estudio de una instalación fotovoltaica de autoconsumo: caracterización de la demanda, estimación de la producción, dimensionamiento de módulos, selección del inversor, análisis térmico, simulación del almacenamiento y evaluación económica. La aplicación conecta estos procesos mediante un flujo común de datos y facilita la comparación de configuraciones con y sin batería. Su aportación consiste en relacionar las decisiones de diseño con los intercambios energéticos y sus consecuencias económicas bajo unas hipótesis identificadas.',
'Una de las conclusiones metodológicas principales es que el consumo y la producción anuales no bastan para describir el funcionamiento del autoconsumo. Una instalación puede generar una energía anual equivalente a la demanda y seguir necesitando electricidad de la red durante numerosos intervalos. Por ello, la simulación horaria constituye un elemento central del programa: permite distinguir la energía utilizada directamente, los excedentes y los déficits, y estudiar cuándo el almacenamiento puede aprovechar parte de la generación que no coincide con el consumo.',
'El dimensionamiento también exige combinar criterios geométricos y eléctricos. El número de módulos no depende únicamente de la energía que se desea producir, sino del espacio disponible, de su disposición y de la posibilidad de establecer una configuración compatible con el inversor. Las comprobaciones de tensión, corriente y potencia, junto con la consideración de la temperatura, permiten fundamentar la selección de equipos dentro del catálogo incorporado. De este modo, la herramienta ofrece una propuesta condicionada por restricciones explícitas, en lugar de basarse exclusivamente en la potencia nominal.',
'En relación con las baterías, el modelo muestra por qué su capacidad nominal no es suficiente para valorar su utilidad. La energía que puede almacenarse y utilizarse depende de los excedentes disponibles, de la demanda posterior, de los límites de potencia y de las pérdidas de carga y descarga. Una mayor capacidad no garantiza un aprovechamiento proporcionalmente mayor. La comparación debe atender a la energía que la batería entrega a la vivienda y al ahorro adicional que produce respecto a la instalación fotovoltaica sin almacenamiento.',
'Desde el punto de vista económico, reducir las compras de electricidad no se traduce automáticamente en una inversión más conveniente. La valoración depende del precio de compra, de la compensación de excedentes, de las condiciones del monedero virtual cuando resulta aplicable y del coste de los equipos. El tratamiento mensual evita interpretar todo el valor de los excedentes como ahorro inmediatamente realizado. El retorno simple proporciona una referencia comprensible para comparar alternativas, aunque sus resultados deben mantenerse vinculados a las condiciones tarifarias y a las hipótesis utilizadas.',
'La fiabilidad de las conclusiones queda condicionada por la calidad de las entradas. Una curva medida representa mejor la demanda particular de la vivienda que un perfil estimado, mientras que la producción obtenida mediante PVGIS constituye una estimación y no una medida del funcionamiento futuro. En consecuencia, la herramienta permite comparar escenarios de forma coherente, pero sus resultados no deben interpretarse como una garantía de producción o rentabilidad. Las pruebas de balance y de almacenamiento respaldan operaciones concretas del modelo, sin sustituir una validación con datos reales.',
'El trabajo también pone de manifiesto la necesidad de diferenciar la compatibilidad técnica de la conveniencia económica. Que un equipo admita una configuración o que una batería permita aprovechar más energía no determina, por sí solo, que esa alternativa sea preferible. La decisión requiere considerar conjuntamente la demanda, los límites de funcionamiento, la inversión y el valor de los intercambios con la red. Esta separación ayuda a interpretar las recomendaciones del programa y a reconocer cuándo una selección depende de un criterio del proyecto o de una restricción del fabricante.'
]
for text in texts:p(text)
doc.add_paragraph('6.2. Cumplimiento de objetivos','Heading 1')
texts=[
'En relación con la finalidad de desarrollar una herramienta de apoyo al estudio del autoconsumo, se ha implementado un procedimiento que reúne las entradas, los cálculos y los resultados en una aplicación. El programa admite información de ubicación y tejado, incorpora datos de consumo y utiliza PVGIS para estimar la generación. A partir de estas entradas, plantea alternativas de dimensionamiento y evalúa su compatibilidad con los equipos disponibles.',
'También se ha incorporado la comparación energética entre funcionamiento sin batería y con almacenamiento. Esta comparación se realiza utilizando series horarias y permite identificar el papel del autoconsumo directo, de la batería y de la red en la cobertura de la demanda. La evaluación económica utiliza esos flujos y conserva la distinción entre el ahorro total de la instalación y el ahorro adicional atribuible al almacenamiento. Así se establece una relación trazable entre las hipótesis de entrada y los indicadores presentados.',
'La organización del código en módulos facilita la revisión y la ampliación del trabajo. Las pruebas automatizadas aportan comprobaciones de conservación de energía, límites de almacenamiento y coherencia de determinados indicadores económicos. No obstante, el alcance alcanzado corresponde a una herramienta de análisis bajo hipótesis definidas. La verificación de sus operaciones no equivale a certificar un proyecto ejecutable ni a demostrar su precisión para cualquier instalación. La interpretación de los resultados debe acompañarse de las limitaciones expuestas en la metodología.'
]
for text in texts:p(text)
doc.add_paragraph('6.3. Mejoras futuras','Heading 1')
texts=[
'La primera línea de mejora consiste en contrastar las estimaciones con registros de una instalación real. La comparación de producción, consumo, intercambios con la red y estado de la batería permitiría cuantificar las desviaciones y revisar las hipótesis que más influyen en los resultados. Una resolución temporal inferior a una hora también permitiría representar mejor los cambios rápidos de demanda y generación, siempre que se dispusiera de datos adecuados.',
'Otra ampliación relevante sería incorporar obstáculos y sombras locales de la cubierta, junto con modelos más detallados del inversor y del almacenamiento. En particular, podrían representarse eficiencias variables, degradación de la batería y estrategias de gestión distintas de la carga con excedentes. La modelización del acoplamiento en corriente continua permitiría estudiar la recuperación de energía que el modelo actual considera recortada por el inversor.',
'En el ámbito económico, sería conveniente complementar el retorno simple con flujos de caja a lo largo de la vida útil, incorporando descuento financiero, degradación, mantenimiento y sustitución de equipos. Un análisis de sensibilidad de precios, inversión y perfiles de consumo ayudaría a determinar la estabilidad de la elección ante cambios de las hipótesis. Finalmente, ampliar los catálogos y mejorar la actualización de tarifas y fichas técnicas aumentaría el alcance de la herramienta, manteniendo identificados el origen y la versión de los datos empleados.',
'También podría incorporarse una búsqueda sistemática de combinaciones de módulos, inversores y baterías, utilizando como objetivos el ahorro, la inversión inicial o la autosuficiencia. Esta ampliación permitiría comparar varias soluciones de compromiso con unas mismas entradas, en lugar de interpretar un único indicador como criterio suficiente. Su desarrollo debería acompañarse de nuevos casos de prueba y de una presentación clara de las hipótesis, para que la mayor complejidad del cálculo no dificulte comprender el motivo de cada propuesta.'
]
for text in texts:p(text)
for root in [doc.styles.element,doc.element]:
    for border in list(root.iter(qn('w:pBdr'))):border.getparent().remove(border)
doc.core_properties.title='Conclusiones y trabajo futuro del TFG sobre autoconsumo fotovoltaico'
doc.core_properties.author=''
out=OUT/'Capitulo_6_conclusiones_y_trabajo_futuro.docx'
doc.save(out)
print('Palabras:',sum(len(x.text.split()) for x in doc.paragraphs))
print(out)
