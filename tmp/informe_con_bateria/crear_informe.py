from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/informe_con_bateria'
TEMP = Path('C:/Users/gkbm2/AppData/Local/Temp')
DEST = OUT / 'Caso_con_bateria_Calle_de_Arganda_TFG.docx'
OUT.mkdir(parents=True, exist_ok=True)
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(1.8), Cm(1.8)
sec.left_margin, sec.right_margin = Cm(2), Cm(2)
sec.footer_distance = Cm(.8)
for name in ('Normal', 'Title', 'Heading 1', 'Heading 2', 'Caption'):
    st = doc.styles[name]
    st.font.name = 'Times New Roman'
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.font.size = Pt(11 if name == 'Normal' else 10 if name == 'Caption' else 14 if name == 'Title' else 12)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.08
    st.paragraph_format.widow_control = True
    if name in ('Title', 'Heading 1', 'Heading 2'):
        st.font.bold = True
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.space_before = Pt(7)
doc.core_properties.title = 'Caso de estudio de una instalación fotovoltaica con batería en Madrid'
doc.core_properties.subject = 'Caso con almacenamiento para el informe del TFG'
doc.core_properties.author = ''
for st in doc.styles:
    for borde in st.element.xpath('.//w:pBdr'):
        borde.getparent().remove(borde)
    for fuentes in st.element.xpath('.//w:rFonts'):
        for atributo in ('asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme'):
            fuentes.attrib.pop(qn('w:' + atributo), None)
doc.styles['Caption'].font.bold = False
doc.styles['Caption'].font.italic = True

def p(text):
    v = doc.add_paragraph(text)
    v.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return v

def h(text):
    doc.add_paragraph(text, 'Heading 1')

def sub(text):
    doc.add_paragraph(text, 'Heading 2')

def page():
    doc.add_page_break()

def eq(text):
    v = doc.add_paragraph()
    v.alignment = WD_ALIGN_PARAGRAPH.CENTER
    v.paragraph_format.keep_together = True
    m = OxmlElement('m:oMath')
    r = OxmlElement('m:r')
    t = OxmlElement('m:t')
    t.text = text
    r.append(t)
    m.append(r)
    v._p.append(m)

def table(headers, rows, widths):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for col, width in zip(t.columns, widths):
        col.width = Cm(width)
    for c, txt in zip(t.rows[0].cells, headers):
        c.text = txt
        shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), 'E9EDF2'); c._tc.get_or_add_tcPr().append(shd)
        for run in c.paragraphs[0].runs: run.bold = True
    rep = OxmlElement('w:tblHeader'); t.rows[0]._tr.get_or_add_trPr().append(rep)
    for values in rows:
        for c, txt in zip(t.add_row().cells, values): c.text = str(txt)
    for row in t.rows:
        cant = OxmlElement('w:cantSplit'); row._tr.get_or_add_trPr().append(cant)
        for c, width in zip(row.cells, widths):
            c.width = Cm(width)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for par in c.paragraphs:
                par.paragraph_format.space_after = Pt(4)
                par.paragraph_format.space_before = Pt(3)
                par.paragraph_format.line_spacing = 1
                for run in par.runs: run.font.size = Pt(10)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t

FIGURES = []
def fig(ident, caption, width=17, max_h=10):
    path = TEMP / f'codex-clipboard-{ident}.png'
    assert path.is_file(), path
    with Image.open(path) as im:
        w, ht = im.size
    ancho = min(width, max_h * w / ht)
    v = doc.add_paragraph()
    v.alignment = WD_ALIGN_PARAGRAPH.CENTER
    v.paragraph_format.keep_with_next = True
    v.paragraph_format.space_after = Pt(3)
    v.add_run().add_picture(str(path), width=Cm(ancho))
    # Accessible description of the original application screenshot.
    for el in v._p.iter(qn('wp:docPr')): el.set('descr', caption)
    c = doc.add_paragraph(f'Figura {len(FIGURES)+1}. {caption} Fuente: captura del programa.', 'Caption')
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    FIGURES.append((str(path), caption))

doc.add_paragraph('5.3 Caso de estudio de una instalación fotovoltaica con batería', 'Title')
h('5.3.1 Descripción y objetivos del caso de estudio')
p('Se plantea una vivienda en Madrid con un consumo eléctrico elevado, de 11.947 kWh al año, y mayor demanda por la tarde y la noche. Este escenario permite estudiar cómo una batería puede almacenar los excedentes solares del día para utilizarlos más tarde. Se compara la instalación sin batería con dos capacidades de almacenamiento para valorar la mejora del autoconsumo y el ahorro frente a la inversión necesaria. Los datos de consumo son supuestos para este ejemplo.')
p('La batería de 6,9 kWh se mantiene como solución del ejemplo por su menor inversión inicial. El emplazamiento se actualiza a la calle de Arganda, 11, en Madrid. Las cifras de producción, cobertura y ahorro desarrolladas en este apartado corresponden al cálculo de referencia anterior a esta actualización; deben confirmarse mediante un nuevo cálculo solar y energético para las coordenadas y la cubierta definitivas. El cambio de dirección no sustituye por sí solo la batería elegida ni garantiza la conservación de sus resultados económicos.')
h('5.3.2 Ubicación y caracterización de la cubierta')
p('El emplazamiento definitivo se sitúa en la calle de Arganda, 11, Madrid, con latitud 40,400717° y longitud −3,705804°. La cubierta se delimita mediante cuatro vértices sobre el mapa. La captura actualizada muestra una superficie de 87,36 m², que sustituye a la medición anterior. Las dimensiones longitudinales deben obtenerse de los vértices definitivos y no se trasladan desde otra cubierta.')
fig('e39b5748-eeef-4636-afb9-d3683dd35fdf', 'Localización actualizada en la calle de Arganda y superficie de la cubierta.', width=7, max_h=9.2)
p('El área se calcula a partir del polígono y el encaje de paneles se comprueba con las dimensiones obtenidas de sus vértices. Se conserva como propuesta el generador de 15 módulos y la batería de 6,9 kWh, sujetos a la comprobación del nuevo dimensionado. La ejecución real requeriría verificar retranqueos, pasillos, sombras y geometría útil.')

page()
h('5.3.3 Consumo eléctrico y perfil horario de la vivienda')
p('Se fija una demanda de 11.947 kWh/año para un hogar de cuatro personas, con aire acondicionado de uso habitual y sin radiadores eléctricos. Se trata de un supuesto de consumo elevado definido para analizar almacenamiento. El total anual no se deduce del número de residentes ni debe confundirse con una estimación automática del hogar.')
table(['Parámetro del consumo', 'Valor utilizado'], [
    ('Método de entrada', 'Manual sin CSV'), ('Consumo anual', '11.947 kWh/año'),
    ('Media diaria equivalente', '32,73 kWh/día'), ('Ocupantes', '4 personas'),
    ('Aire acondicionado', 'Sí con uso habitual'), ('Radiadores eléctricos', 'No'),
    ('Perfil horario', 'Más consumo al volver del trabajo')], [7.3, 9.7])
p('El perfil seleccionado concentra más actividad por la tarde y la noche, cuando la generación fotovoltaica disminuye. Su distribución parte de la referencia residencial Barcelona–Datadis 2019–2022 y de las hipótesis horarias del programa. La configuración del hogar modifica el reparto estacional, pero conserva exactamente el total manual: no se vuelve a sumar la climatización al consumo anual.')
h('5.3.4 Estimación de la producción fotovoltaica')
p('La consulta inicial se realiza para 10 kWp, con inclinación de 30°, azimut de 0° —orientación sur en la aplicación— y pérdidas de sistema del 14 %. PVGIS devuelve una producción de referencia de aproximadamente 16.135 kWh/año, una media diaria de 44,2 kWh y una irradiación anual de 2.085 kWh/m².')
fig('6d5e1be5-1fec-463d-8d4c-7277b998d682', 'Resultado de la consulta solar para la potencia de referencia de 10 kWp.', width=13.5, max_h=7.2)
p('Esta consulta caracteriza el recurso solar y sirve de base al dimensionamiento. Los 10 kWp no son la potencia que finalmente se instala. El 14 % introducido corresponde a pérdidas de sistema y no debe interpretarse como la suma de todos los mecanismos físicos de pérdida. La producción es una estimación meteorológica, no una medida real de la vivienda.')

page()
h('5.3.5 Dimensionado del generador fotovoltaico y selección del inversor')
p('Se mantiene el módulo Canadian Solar CS3Y-500MS de 500 Wp y la estrategia «Cubrir consumo». La propuesta de referencia utiliza 15 módulos. La figura siguiente conserva el dimensionado previo al cambio de emplazamiento: su superficie y su máximo geométrico no representan la cubierta actual de 87,36 m². El número definitivo de módulos y su encaje deben verificarse tras recalcular la nueva ubicación.')
fig('c2ea4c65-8254-451e-9f5c-e65851013383', 'Dimensionado de referencia previo a la actualización de ubicación y cubierta.', max_h=9.3)
table(['Elemento de la configuración final', 'Resultado'], [
    ('Módulo fotovoltaico', 'Canadian Solar CS3Y-500MS'), ('Potencia por módulo', '500 Wp'),
    ('Número de módulos instalados', '15'), ('Potencia pico final', '7,50 kWp'),
    ('Producción anual final estimada', 'Aproximadamente 12.102 kWh/año'),
    ('Inversor seleccionado', 'Huawei SUN2000-8K-MAP0 de 8 kW')], [8.4, 8.6])
eq('Potencia instalada = 15 × 500 / 1.000 = 7,50 kWp')
eq('Producción específica ≈ 16.135 / 10 = 1.613,5 kWh por kWp y año')
p('Quince módulos producirían, usando la cifra de referencia redondeada, 16.135 × 7,5 / 10 = 12.101,25 kWh/año. La pantalla muestra 12.102 kWh porque conserva mayor precisión interna antes de redondear. La diferencia inferior a 1 kWh no modifica la interpretación del caso.')
p('El inversor de 8 kW se corresponde con el generador propuesto de 7,5 kWp y permite evaluar las baterías Huawei del catálogo. El programa incorpora comprobaciones eléctricas de tensión, corriente y conexión de strings. El máximo de paneles de la figura pertenece a la cubierta anterior y no debe utilizarse como capacidad de la cubierta actual.')

page()
h('5.3.6 Evaluación y selección del sistema de almacenamiento')
p('El análisis simula la carga con los excedentes solares y la descarga cuando la producción no cubre la demanda. Se evalúan los modelos Huawei LUNA2000-7-S1 y LUNA2000-14-S1, con 6,9 y 13,8 kWh útiles. Sus límites de carga y descarga son, respectivamente, 3,5 y 7 kW, sujetos a las restricciones del inversor.')
p('La simulación parte de una batería vacía y aplica eficiencias constantes del 95 % en carga y del 95 % en descarga. El rendimiento de un ciclo completo es 0,95 × 0,95 = 90,25 %. La energía que entra para cargar no es igual a la que finalmente recibe la vivienda, y una batería no necesariamente completa un ciclo cada día.')
fig('34fe97f7-eacc-49d3-9264-c11852be9c6e', 'Comparación de las dos capacidades compatibles y de sus efectos energéticos y económicos.', max_h=10)
table(['Indicador', 'LUNA2000 7 S1', 'LUNA2000 14 S1'], [
    ('Capacidad útil', '6,9 kWh', '13,8 kWh'), ('Energía entregada al hogar', '2.259 kWh/año', '4.110 kWh/año'),
    ('Precio adicional del equipo sin IVA', '2.981,40 €', '6.390,27 €'),
    ('Ahorro adicional anual', '400,35 €', '656,04 €'), ('Retorno simple del equipo', '7,45 años', '9,74 años')], [7.6, 4.7, 4.7])
p('La elección de la batería de 6,9 kWh se entiende comparando cuánto cuesta y cuánto permite ahorrar. En el cálculo de referencia, entrega 2.259 kWh al año al hogar, que equivalen a unos 6,2 kWh diarios de media. Esta energía permite aumentar el consumo cubierto con energía solar del 39,6 % al 58,5 %. Su retorno simple se obtiene dividiendo el precio del equipo entre el ahorro anual: 2.981,40 € / 400,35 € al año = 7,45 años. Es el tiempo necesario para recuperar ese desembolso si el ahorro se mantiene constante, con las exclusiones económicas indicadas en el apartado 5.3.8.')
p('La batería de 13,8 kWh permite aprovechar más energía, pero cuesta 3.408,87 € más y solo añade 255,69 € de ahorro al año respecto a la pequeña. Recuperar esa ampliación exigiría unos 13,33 años. Por ello se escoge la de 6,9 kWh para este ejemplo: requiere menos inversión y recupera antes el coste del equipo. La mayor sigue siendo una alternativa si se prioriza comprar menos electricidad de la red. Estos valores deben confirmarse tras recalcular la nueva ubicación.')

page()
h('5.3.7 Comparación del balance energético con y sin batería')
p('Sin almacenamiento, el uso solar directo en cada hora es el menor valor entre el consumo y la producción. La diferencia se compra a la red si falta energía, o se vierte como excedente si sobra. La batería permite trasladar parte de ese excedente a otras horas, con los límites de capacidad, potencia y eficiencia establecidos en la simulación.')
eq('Uso solar directo horario = mínimo entre consumo y generación')
eq('Consumo cubierto = (solar directa + aporte de batería) / consumo anual × 100')
fig('ef2cedb2-b954-4f7f-8954-db362a627a36', 'Análisis energético de referencia anterior al cambio de dirección.', max_h=8.2)
table(['Indicador mostrado', 'Sin batería', '6,9 kWh', '13,8 kWh'], [
    ('Consumo anual de la vivienda', '11.947 kWh', '11.947 kWh', '11.947 kWh'),
    ('Consumo cubierto con energía solar', '39,6 %', '58,5 %', '74,0 %'),
    ('Aporte anual de la batería', '0 kWh', '2.259 kWh', '4.110 kWh')], [7.1, 3.3, 3.3, 3.3])
p('La batería de 6,9 kWh aumenta la cobertura del consumo en aproximadamente 18,9 puntos porcentuales; la de 13,8 kWh la aumenta en 34,4 puntos. Estos valores son coherentes con dividir sus aportes anuales entre los 11.947 kWh de demanda. Los porcentajes se han redondeado en la interfaz.')
p('Deben distinguirse dos indicadores. La cobertura del consumo usa como denominador la demanda de la vivienda; el aprovechamiento útil de la producción solar usa la generación fotovoltaica. En este último se cuenta la energía que llega al hogar, descontando las pérdidas de almacenamiento. Por tanto, 58,5 % y 57,7 % describen magnitudes diferentes y no son resultados contradictorios.')
p('Aunque la producción anual de unos 12.102 kWh sea ligeramente superior al consumo de 11.947 kWh, siguen existiendo compras a la red. La generación y la demanda no coinciden en todas las horas ni en todas las estaciones. La batería reduce ese desfase, pero no equivale a independencia completa de la red.')

page()
h('5.3.8 Presupuesto y evaluación de la viabilidad económica')
sub('Presupuesto de la instalación')
p('El presupuesto separa los equipos de las partidas auxiliares. Los paneles y el inversor suman 3.025,62 €. Las partidas de estructura, electricidad, montaje y legalización suman 1.210,24 €. El conjunto fotovoltaico sin almacenamiento asciende, por tanto, a 4.235,86 € sin IVA.')
fig('eee346a1-32b2-47d6-b0d9-e1541c6ff661', 'Desglose de paneles, inversor y partidas auxiliares antes de añadir almacenamiento.', max_h=10.3)
p('La figura desglosa las partidas comunes a la instalación fotovoltaica antes de incorporar almacenamiento. Para la solución desarrollada se selecciona expresamente la LUNA2000-7-S1, cuyo importe se añade al subtotal de equipos y al total final. Así se identifica la inversión que corresponde exclusivamente a la batería.')
table(['Partida', 'Importe sin IVA'], [
    ('15 paneles Canadian Solar de 500 Wp', '1.800,00 €'), ('Inversor Huawei de 8 kW', '1.225,62 €'),
    ('Estructura y fijaciones', '302,56 €'), ('Cableado y protecciones', '302,56 €'),
    ('Mano de obra y montaje fotovoltaico', '453,84 €'), ('Proyecto permisos y legalización', '151,28 €'),
    ('Batería de 6,9 kWh con módulo de control', '2.981,40 €'), ('Total de la solución elegida', '7.217,26 €')], [11, 6])
p('El gasto anual de climatización que figura en el panel de consumo no es una inversión en equipos solares y no se añade al presupuesto. Los importes de paneles y partidas auxiliares son hipótesis del programa; las referencias comerciales no constituyen una oferta cerrada de instalador.')

page()
sub('Inversión adicional y ahorro del almacenamiento')
fig('ad2baece-4e0f-455b-b33e-f9d0e9f46456', 'Resumen de inversión una vez incorporada la batería de 6,9 kWh.', max_h=4)
p('Con la batería elegida, el subtotal de equipos pasa a 6.007,02 €. Al mantener las partidas auxiliares en 1.210,24 €, el total asciende a 7.217,26 €. El incremento frente al caso sin almacenamiento es exactamente el precio de la batería considerado por el programa.')
eq('Inversión adicional = 7.217,26 − 4.235,86 = 2.981,40 €')
p('El ahorro anual de la batería se obtiene como diferencia entre el coste energético de la instalación sin almacenamiento y el del mismo sistema con batería. El cálculo utiliza los precios horarios por periodo de la tarifa de referencia y las reglas de compensación mensual y monedero solar modeladas. Al cargar la batería se dejan de exportar excedentes; su compensación perdida ya está descontada del ahorro adicional.')
table(['Parámetro económico del programa', 'Valor'], [
    ('Compra de energía en P1', '0,254 €/kWh'), ('Compra de energía en P2', '0,187 €/kWh'),
    ('Compra de energía en P3', '0,156 €/kWh'), ('Compensación de excedentes', '0,035 €/kWh'),
    ('Monedero solar', 'Activado en la tarifa de referencia')], [10, 7])
sub('Retorno simple y comparación de capacidades')
eq('Retorno de batería = inversión adicional / ahorro anual adicional')
eq('LUNA2000 7 S1 = 2.981,40 / 400,35 = 7,45 años')
eq('LUNA2000 14 S1 = 6.390,27 / 656,04 = 9,74 años')
p('Duplicar la capacidad de 6,9 a 13,8 kWh exige 3.408,87 € adicionales y aporta 255,69 €/año más de ahorro. El retorno simple de esa ampliación, considerado por separado, sería de unos 13,33 años. Esto muestra que aumentar la capacidad no aumenta el ahorro en la misma proporción: parte de la energía adicional almacenada encuentra menos oportunidades de uso económico.')
table(['Configuración', 'Inversión total', 'Ahorro extra de batería'], [
    ('Solo fotovoltaica', '4.235,86 €', 'No aplica'), ('Fotovoltaica y 6,9 kWh', '7.217,26 €', '400,35 €/año'),
    ('Fotovoltaica y 13,8 kWh', '10.626,13 €', '656,04 €/año')], [7.3, 4.7, 5])
p('Los 7,45 años corresponden al retorno adicional de la batería, no al de toda la instalación. El retorno global se obtiene dividiendo la inversión total entre el ahorro total frente a no disponer de fotovoltaica. Ambos indicadores deben utilizar el balance de la misma configuración, manteniendo idénticas condiciones meteorológicas y tarifarias.')
p('El análisis es simple y mantiene constantes los ahorros. No incluye IVA, montaje específico de batería, transporte, financiación, degradación, sustituciones ni variaciones futuras de tarifa. Por ello, no debe presentarse como un plazo garantizado ni como la amortización definitiva de una oferta ejecutable.')

page()
h('5.3.9 Análisis de resultados y conclusiones del caso de estudio')
p('La incorporación de almacenamiento permite utilizar por la tarde y la noche energía solar que, sin batería, se vertería a la red. En la solución elegida, la LUNA2000-7-S1 aporta unos 2.259 kWh/año y eleva la cobertura solar del consumo desde el 39,6 % hasta el 58,5 %. El presupuesto alcanza 7.217,26 € sin IVA y el ahorro adicional del almacenamiento es de 400,35 €/año.')
p('La batería de 13,8 kWh permite una cobertura superior, del 74,0 %, y entrega unos 4.110 kWh/año. Sin embargo, su coste de equipo aumenta a 6.390,27 € y su retorno adicional se sitúa en 9,74 años. La batería menor requiere menos capital y obtiene un retorno más corto; la mayor responde a una preferencia por aprovechar más producción solar y comprar menos energía a la red.')
p('De forma sencilla, se elige la batería de 6,9 kWh porque permite utilizar por la tarde y la noche parte de la energía solar sobrante del día con una inversión menor. En el cálculo de referencia ahorra unos 400 € al año y recupera el precio del equipo en unos 7,45 años, frente a los 9,74 años de la batería de 13,8 kWh. La mayor cubre más consumo, pero el ahorro adicional no aumenta al mismo ritmo que su coste. Esta elección queda pendiente de confirmar con los resultados de la nueva ubicación.')
p('El caso pone de manifiesto que igualar la producción y el consumo anuales no garantiza un elevado aprovechamiento directo. Es necesario estudiar las series horarias y considerar las pérdidas y las oportunidades de carga y descarga. También demuestra que el ahorro solar total y el ahorro adicional de una batería deben analizarse por separado para interpretar correctamente sus retornos.')
sub('Alcance y reproducibilidad')
p('Para actualizar el ejemplo se utiliza la calle de Arganda, 11, Madrid, en las coordenadas 40,400717° y −3,705804°, y la cubierta de 87,36 m². Se mantienen el consumo manual de 11.947 kWh/año, el perfil al volver del trabajo y la batería propuesta de 6,9 kWh. Deben recalcularse PVGIS, el dimensionado y el análisis energético; si se confirman 15 paneles y el inversor de 8 kW, se conserva la configuración de 7,5 kWp aquí estudiada.')
p('Las magnitudes energéticas y económicas desarrolladas son resultados de referencia del cálculo anterior al cambio de ubicación. Una vez recalculado el nuevo emplazamiento, deben sustituirse por sus resultados y capturas definitivos antes de considerar cerrado el caso. Los porcentajes y energías de las capturas están redondeados y no permiten reconstruir con exactitud cada flujo horario o cada coste anual de red.')
sub('Referencias del caso')
p('Programa del TFG. Capturas de localización, consulta solar, dimensionado, análisis de baterías y presupuesto del caso de Madrid. Elaboración propia.')
p('Comisión Europea, Joint Research Centre. PVGIS. Herramienta de estimación de la producción fotovoltaica. https://photovoltaic-geographic-information-system.ec.europa.eu/')
p('Huawei. Ficha técnica LUNA2000 7 14 21 S1. Capacidad útil, potencia y familias de inversores compatibles. https://solar.huawei.com/admin/asset/v1/pro/view/8da96b44831242eea1ddc3f4bf94a518.pdf')
p('Tarifa y precios de equipo configurados en el programa. Tarifa de referencia de 12 de noviembre de 2026 y precio de LUNA2000-7-S1 revisado el 14 de noviembre de 2026. Se utilizan como entradas del modelo, no como garantía de precio vigente.')

footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = footer.add_run(); fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE'); r._r.append(fld)
doc.save(DEST)
assert len(FIGURES) == 7
print(DEST)
print('Figuras originales del programa:', len(FIGURES))
