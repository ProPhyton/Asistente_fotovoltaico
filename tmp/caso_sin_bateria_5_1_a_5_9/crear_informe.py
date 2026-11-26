from pathlib import Path

root = Path(__file__).resolve().parents[2]
old = (root/'tmp/informe_sin_bateria_7p/crear_informe.py').read_text(encoding='utf-8')
prefix = old.split("title('5.3 Introducción", 1)[0]
prefix = prefix.replace("'informe_sin_bateria'", "'informe_sin_bateria_5_1_a_5_9'")
prefix = prefix.replace('Caso_sin_bateria_una_pagina_por_apartado.docx', 'Caso_sin_bateria_apartados_5_1_a_5_9.docx')
prefix = prefix.replace('Apartados 5.3 a 5.9 del informe del TFG', 'Caso de uso sin batería apartados 5.1 a 5.9')
exec(compile(prefix, __file__, 'exec'))

title('5.1 Definición del caso de estudio', True)
p('Se define un caso de estudio residencial en Santander para analizar el dimensionamiento fotovoltaico y su aprovechamiento energético. Se mantienen los datos del emplazamiento, la cubierta y la demanda como referencia para comparar configuraciones con y sin almacenamiento. En este desarrollo se estudia la instalación sin batería.')
table(['Dato de partida', 'Valor adoptado'], [
    ('Coordenadas aproximadas', '43,467034°; −3,798927°'),
    ('Superficie medida de la cubierta', '87,61 m²'),
    ('Ancho y longitud para el encaje', '5,80 m y 15,13 m'),
    ('Consumo anual de la vivienda', '2.650 kWh/año'),
    ('Ocupantes y climatización', '3; radiadores ocasionales; sin aire acondicionado'),
    ('Perfil de utilización', 'Mayor consumo al volver del trabajo'),
    ('Potencia de referencia de PVGIS', '4,00 kWp'),
    ('Producción anual de referencia', '4.878 kWh/año'),
    ('Inclinación, azimut y pérdidas', '33,47°; 0° sur; 14 %'),
    ('Estrategia de dimensionamiento', 'Adecuar al consumo anual'),
    ('Módulo seleccionado', 'Canadian Solar CS3Y-500MS; 500 Wp')
], [9.2, 7.99])
p('La superficie procede de los cuatro vértices marcados en el mapa. El ancho y la longitud son dimensiones aproximadas utilizadas para el encaje; su producto no tiene por qué reproducir exactamente el área del polígono. La cubierta real debe comprobarse antes de ejecutar la instalación.')
p('Los 4 kWp corresponden a la consulta inicial de PVGIS. La potencia final se obtiene después del dimensionamiento: cinco módulos de 500 Wp, equivalentes a 2,50 kWp. Esta distinción permite adaptar la producción de referencia sin confundirla con la configuración finalmente seleccionada.')

v=doc.add_paragraph('5.2 Instalación sin batería','Heading 1')
v.paragraph_format.space_before=Pt(12)
p('Se estudia una instalación conectada a la red en la que la generación fotovoltaica atiende primero el consumo de la vivienda. La energía sobrante se vierte a la red y la demanda no cubierta se satisface mediante compras de electricidad. No se almacena energía en la configuración seleccionada.')
p('El desarrollo comprende la preparación del perfil horario, la selección de módulos, la propuesta de inversor, las comprobaciones térmicas y eléctricas y el balance económico. El análisis de baterías se conserva para justificar la decisión de prescindir del almacenamiento; sus beneficios simulados no se incorporan a los resultados finales sin batería.')

# Recupera la explicación detallada del consumo, con la numeración solicitada.
section3=old[old.index("title('5.3 Introducción"):old.index("title('5.4 Selección")]
section3=section3.replace("title('5.3 Introducción y tratamiento de los datos de consumo',True)", "title('5.3 Introducción y tratamiento')")
exec(compile(section3,__file__,'exec'))

source_text=(root/'tmp/restructurar_caso_5_2/crear_informe.py').read_text(encoding='utf-8')
constants=source_text[source_text.index('MODULO = '):source_text.index("title('5.2.1")]
exec(compile(constants,__file__,'exec'))
body=source_text[source_text.index("title('5.2.2"):source_text.index('for root_element in ')]
for previous,current in [('5.2.2','5.4'),('5.2.3','5.5'),('5.2.4','5.6'),('5.2.5','5.7'),('5.2.6','5.8'),('5.2.7','5.9')]:
    body=body.replace(previous,current)
body=body.replace('5.9 Presentación e interpretación de resultados','5.9 Presentación de resultados')
exec(compile(body,__file__,'exec'))

for e in (doc.styles.element,doc._element):
    for b in e.xpath('.//w:pBdr'):
        b.getparent().remove(b)
doc.save(DOCX)
print(DOCX)
print('Apartados:',[p.text for p in doc.paragraphs if p.text.startswith('5.')])
