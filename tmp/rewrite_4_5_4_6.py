from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement

root = Path(__file__).resolve().parents[1]
path = root / 'output/informe_codigo/Punto_4_version_final.docx'
doc = Document(path)
paras = doc.paragraphs
def index(text):
    return next(i for i, p in enumerate(paras) if p.text == text)

i5 = index('4 5 Comparaci\u00f3n econ\u00f3mica')
i6 = index('4 6 Comprobaciones y l\u00edmites del programa')
paras[i5].text = '4 5 Coste y ahorro de la instalaci\u00f3n'
paras[i5+1].text = ('El programa convierte las compras de electricidad y los excedentes solares en euros. '
    'Cada compra se calcula con el precio correspondiente a la hora en que se realiza. '
    'Despu\u00e9s, los resultados se agrupan por meses para aplicar la compensaci\u00f3n de excedentes y, '
    'si corresponde, las reglas de saldo de Solar Wallet. Un saldo que no se haya utilizado no se cuenta como dinero ahorrado.')
paras[i5+2].text = ('El presupuesto re\u00fane los costes de los equipos y de los trabajos necesarios para la instalaci\u00f3n. '
    'Los precios del programa son orientativos: sirven para comparar opciones, pero no sustituyen un presupuesto de un instalador.')
paras[i5+3].text = ('Para calcular el ahorro de los paneles, se compara el coste anual estimado de la factura sin instalaci\u00f3n '
    'con el de la factura despu\u00e9s de instalar el sistema fotovoltaico. Para saber cu\u00e1nto ahorro a\u00f1ade la bater\u00eda, '
    'se comparan dos casos con los mismos paneles: uno sin bater\u00eda y otro con ella.')
paras[i5+4].text = 'Ahorro anual adicional de la bater\u00eda = factura con paneles, sin bater\u00eda - factura con paneles y bater\u00eda'
paras[i5+5].text = ('La bater\u00eda puede reducir las compras a la red, pero tambi\u00e9n hace que parte de la energ\u00eda solar deje de '
    'compensarse como excedente. El programa tiene en cuenta ambos efectos. Por eso, aumentar la energ\u00eda que se cubre '
    'con la bater\u00eda no siempre produce un ahorro econ\u00f3mico igual de grande.')
paras[i5+6].text = ('El plazo de recuperaci\u00f3n simple se calcula dividiendo el coste considerado entre el ahorro anual. '
    'En la comparaci\u00f3n de la bater\u00eda se utiliza el coste estimado del equipo; el montaje y el IVA no siempre est\u00e1n incluidos. '
    'El c\u00e1lculo supone que el ahorro anual se mantiene y no incorpora cambios futuros en las tarifas, desgaste de la bater\u00eda '
    'ni su posible sustituci\u00f3n.')
paras[i6].text = '4 6 Comprobaciones y l\u00edmites del programa'
paras[i6+1].text = ('El programa revisa que la energ\u00eda se distribuya de forma coherente. Por ejemplo, si la vivienda consume 5 kWh '
    'en una hora, recibe 2 kWh directamente de los paneles y 1 kWh de la bater\u00eda, los 2 kWh restantes deben proceder de la red. '
    'Tambi\u00e9n comprueba que la bater\u00eda no supere su capacidad \u00fatil y que los datos de consumo y producci\u00f3n correspondan a las mismas horas.')
paras[i6+2].text = ('Los resultados son aproximados porque el programa calcula la energ\u00eda por horas. No muestra cambios de consumo '
    'que duren solo unos minutos. Si faltan datos medidos, utiliza perfiles estimados; y el c\u00e1lculo de los paneles que caben '
    'en la cubierta es orientativo, pues no comprueba en detalle cada obst\u00e1culo o zona de paso.')
el = OxmlElement('w:p')
paras[i6+2]._p.addnext(el)
last = Paragraph(el, paras[i6+2]._parent)
last.style = paras[i6+2].style
last.text = ('En la simulaci\u00f3n, la bater\u00eda conserva la misma capacidad y eficiencia durante todo el a\u00f1o. '
    'El plazo de recuperaci\u00f3n tampoco predice c\u00f3mo cambiar\u00e1n el ahorro o las tarifas en el futuro. '
    'Por tanto, el programa permite comparar alternativas, mientras que una instalaci\u00f3n real requiere '
    'una revisi\u00f3n t\u00e9cnica de la cubierta y un presupuesto definitivo.')
doc.save(path)
print(path)
