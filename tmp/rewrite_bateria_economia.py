from pathlib import Path
import sys
from lxml import etree
from docx import Document

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'output/informe_sin_bateria_fuentes_meteorologicas/Caso_sin_bateria_fuentes_meteorologicas.docx'
OUT=ROOT/'output/informe_sin_bateria_bateria_economia_simple'
WORK=ROOT/'tmp/bateria_economia_simple'
OUT.mkdir(parents=True,exist_ok=True); WORK.mkdir(parents=True,exist_ok=True)
TARGET=OUT/'Caso_sin_bateria_bateria_economia_simple.docx'
doc=Document(SOURCE)
before_math=[etree.tostring(x) for x in doc._element.xpath('//m:oMath')]
before_figs=len(doc.inline_shapes)
before_tables=len(doc.tables)

replacements={
'Aunque la configuración final no incorpora batería':
    'La instalación estudiada se evalúa primero sin batería. Para comprobar si convendría añadir almacenamiento, se comparan hora a hora, durante las 8.760 horas del año, la producción estimada por PVGIS y el perfil de consumo «mayor consumo al volver del trabajo».',
'Para cada intervalo h se identifica Gh':
    'Para cada hora h se comparan la energía generada (Gₕ) y la consumida (Cₕ), en kWh. El autoconsumo directo (Aₕ) es la menor de ambas. El excedente (Xₕ) es la generación que no consume la vivienda; la compra a red (Rₕ) es la demanda que no cubre la generación. Las ecuaciones siguientes representan este reparto horario:',
'Por ejemplo, si durante una hora se generan':
    'Por ejemplo, si en una hora se generan 0,71725 kWh y se consumen 0,16646 kWh, se aprovechan 0,16646 kWh directamente y se vierten 0,55079 kWh. En esa hora no hace falta comprar electricidad.',
'La suma de las 8.760 comparaciones proporciona':
    'Al sumar las horas del año se obtienen 848,88 kWh de autoconsumo directo, 2.199,87 kWh de excedentes y 1.801,12 kWh comprados a la red. Las dos comprobaciones siguientes confirman que el balance anual conserva tanto el consumo como la producción:',
'El autoconsumo directo más las compras reconstruye':
    'El autoconsumo directo sumado a las compras debe coincidir con el consumo anual. Sumado a los excedentes debe coincidir con la producción anual:',
'Aunque la producción anual supera los 2.650 kWh':
    'Aunque se producen más kWh de los que se consumen en el año, parte de la generación ocurre cuando la vivienda demanda poca energía. Por eso se exportan excedentes y se compra electricidad en otras horas. La coincidencia horaria, y no solo la comparación de totales anuales, permite valorar la utilidad de una batería.',
'Para valorar si conviene incorporar almacenamiento':
    'Como alternativa, se simula una batería BYD HVS 5.1 de 5,12 kWh útiles. En cada hora se carga con los excedentes disponibles y se descarga para cubrir parte de la demanda cuando falta generación. Se consideran una eficiencia del 95 % en carga y descarga, sin degradación, y la batería vacía al inicio y al final del año.',
'La diferencia entre entrada y entrega representa':
    'La batería recibiría 872,29 kWh/año de excedentes y entregaría 787,24 kWh/año a la vivienda. La diferencia, 85,05 kWh/año, corresponde a pérdidas del ciclo. Con esta simulación, las compras a red bajarían de 1.801,12 a 1.013,88 kWh/año y los excedentes, de 2.199,87 a 1.327,58 kWh/año.',
'La conveniencia de la batería se determina':
    'La batería también reduce la compensación que se recibe por los excedentes. Al aplicar las tarifas y la liquidación mensual consideradas, el coste anual de energía pasaría de 259,62 € sin batería a 139,70 € con batería. La diferencia es el ahorro anual atribuible al almacenamiento:',
'El coste de referencia del equipo de batería':
    'El equipo de batería se valora en 4.109,27 €, sin IVA ni montaje. Al dividir esta inversión entre el ahorro adicional anual se estima el plazo simple de recuperación:',
'Ibat es la inversión adicional en el equipo':
    'La inversión de 4.109,27 € se recuperaría, según esta estimación, en unos 34,27 años. El programa utiliza ocho años como criterio de decisión. Dado que el plazo calculado lo supera, en este caso no se recomienda instalar la batería y la configuración final se mantiene sin almacenamiento.',
'El balance económico relaciona los flujos horarios':
    'El balance económico estima cuánto cuesta la instalación y cuánto se ahorra en electricidad. Se consideran importes sin IVA, sin costes fijos de factura y sin incluir la batería en la inversión final; por tanto, es una estimación comparativa, no un presupuesto cerrado.',
'Los cinco módulos se valoran a 120 €':
    'La inversión estimada de la instalación sin batería es de 2.980,70 €: incluye cinco módulos valorados en 600 €, un inversor de 1.529,07 € y estimaciones para estructura, material eléctrico, montaje y legalización. Los precios de los módulos y los porcentajes auxiliares son hipótesis del estudio.',
'Se utiliza Octopus Solar como tarifa de referencia':
    'Para valorar la electricidad se emplean como referencia los precios de Octopus Solar consultados el 12/11/2026: 0,254 €/kWh en P1, 0,187 €/kWh en P2 y 0,156 €/kWh en P3, con el selector de impuestos desactivado. En cada hora se multiplica la energía comprada por el precio del periodo correspondiente y se suman los resultados:',
'Por ejemplo, sin instalación fotovoltaica':
    'Con este cálculo, el coste anual estimado sin fotovoltaica es de 508,14 €. Con la instalación, pero antes de compensar excedentes, es de 336,62 €. Se valoran los excedentes a 0,035 €/kWh; su compensación anual estimada es de 77,00 €.',
'En la expresión anterior, Rh es la energía comprada':
    'La compensación se aplica a las compras mensuales de energía y no genera saldo para otros meses. Al descontarla del coste con fotovoltaica, se obtiene el coste anual final y el ahorro respecto al escenario sin instalación:',
'CFV es el coste variable de energía tras la compensación':
    'El coste final de energía con fotovoltaica es de 259,62 €/año. Frente a los 508,14 €/año sin instalación, el ahorro estimado es de 248,51 €/año. Al dividir la inversión inicial entre ese ahorro se obtiene un retorno simple de 11,99 años para la instalación sin batería. El cálculo supone que precios y ahorro permanecen constantes y no incluye mantenimiento, degradación ni descuento financiero; por ello, debe interpretarse como una aproximación.',
}

found=set()
for p in doc.paragraphs:
    for prefix,newtext in replacements.items():
        if p.text.startswith(prefix):
            p.text=newtext
            found.add(prefix)
assert found==set(replacements),(set(replacements)-found)
assert before_math==[etree.tostring(x) for x in doc._element.xpath('//m:oMath')]
assert len(doc.tables)==before_tables==2
assert len(doc.inline_shapes)==before_figs==5
doc.core_properties.subject='Caso sin batería: análisis energético y balance económico simplificados'
doc.save(TARGET)
check=Document(TARGET)
assert len(check.tables)==2 and len(check.inline_shapes)==5
assert len(check._element.xpath('//m:oMath'))==len(before_math)==34

template=(ROOT/'tmp/fuentes_meteorologicas/renderizar_word.ps1').read_text(encoding='utf-8-sig')
template=template.replace('output\\informe_sin_bateria_fuentes_meteorologicas\\Caso_sin_bateria_fuentes_meteorologicas.docx',
    'output\\informe_sin_bateria_bateria_economia_simple\\Caso_sin_bateria_bateria_economia_simple.docx')
template=template.replace('tmp\\fuentes_meteorologicas\\render','tmp\\bateria_economia_simple\\render')
(WORK/'renderizar_word.ps1').write_text(template,encoding='utf-8-sig')
print(TARGET)
print(f'Reescritos {len(found)} párrafos; conservados {len(check.inline_shapes)} figuras, {len(check.tables)} tablas y {len(before_math)} fórmulas.')
