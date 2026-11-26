from pathlib import Path
import csv, json, math, calendar
from datetime import datetime
from statistics import mean
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color, white
import pypdfium2 as pdfium
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT=Path(__file__).resolve().parents[2]
WORK=Path(__file__).resolve().parent
ASSETS=WORK/'figuras'
ASSETS.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'output/informe_sin_bateria_con_figuras'
OUT.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('ArialTFG','C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('ArialTFG-Bold','C:/Windows/Fonts/arialbd.ttf'))
INK='#25343d'; BLUE='#17699b'; GREEN='#17876f'; GOLD='#d5a339'; RUST='#bf593b'; PURPLE='#7559a3'; GRAY='#c9d1d6'

def text(c,x,y,s,size=10,bold=False,color=INK,align='left'):
    c.setFillColor(HexColor(color)); c.setFont('ArialTFG-Bold' if bold else 'ArialTFG',size)
    getattr(c,{'left':'drawString','center':'drawCentredString','right':'drawRightString'}[align])(x,y,str(s))

def fmt(v,n=0):
    return f'{v:,.{n}f}'.replace(',','X').replace('.',',').replace('X','.')

def path(c,points,color=BLUE,width=2,dash=None):
    c.setStrokeColor(HexColor(color));c.setLineWidth(width);c.setDash(dash or [])
    p=c.beginPath();p.moveTo(*points[0])
    for xy in points[1:]: p.lineTo(*xy)
    c.drawPath(p);c.setDash([])

def arrow(c,x1,y1,x2,y2,color=INK,width=1.4):
    path(c,[(x1,y1),(x2,y2)],color,width)
    a=math.atan2(y2-y1,x2-x1);s=5
    path(c,[(x2-s*math.cos(a-.5),y2-s*math.sin(a-.5)),(x2,y2),(x2-s*math.cos(a+.5),y2-s*math.sin(a+.5))],color,width)

def block(c,x,y,w,h,lines,color=BLUE):
    c.setFillColor(white);c.setStrokeColor(HexColor(color));c.setLineWidth(1.1);c.roundRect(x,y,w,h,4,fill=1,stroke=1)
    for i,s in enumerate(lines):text(c,x+w/2,y+h/2+(len(lines)-1)*7-i*14,s,9.7,i==0,color,align='center')

def figure(name,height,draw):
    p=ASSETS/(name+'.pdf');c=canvas.Canvas(str(p),pagesize=(520,height))
    c.setFillColor(white);c.rect(0,0,520,height,fill=1,stroke=0)
    draw(c);c.showPage();c.save()
    pdf=pdfium.PdfDocument(str(p));pdf[0].render(scale=3).to_pil().save(str(ASSETS/(name+'.png')))
    pdf.close()
    return ASSETS/(name+'.png')

rows=list(csv.DictReader((ROOT/'output/revision_paso4_santander/balance_horario.csv').open(encoding='utf-8-sig')))
assert len(rows)==8760
cons=[float(r['consumo_kwh']) for r in rows]
fv=[float(r['fv_kwh']) for r in rows]
direct=[float(r['directo_kwh']) for r in rows]
red=[float(r['red_sin_bateria_kwh']) for r in rows]
ex=[float(r['excedente_sin_bateria_kwh']) for r in rows]
assert math.isclose(math.fsum(cons),2650,abs_tol=1e-7)
assert math.isclose(math.fsum(fv),3048.75,abs_tol=1e-7)
econ=json.loads((ROOT/'output/revision_paso4_santander/balance_economico_detallado.json').read_text(encoding='utf-8'))
base=econ['caso_final_sin_bateria']['sin_fv']
case=econ['caso_final_sin_bateria']['fv_sin_bateria']
inversion=econ['inversion_fv_sin_iva_eur'];ahorro=case['ahorro_factura_eur'];retorno=inversion/ahorro

def axes(c,box,xlim,ylim,xticks,yticks):
    x,y,w,h=box
    def xy(a,b):return x+(a-xlim[0])/(xlim[1]-xlim[0])*w,y+(b-ylim[0])/(ylim[1]-ylim[0])*h
    for v,label in yticks:
        px,py=xy(xlim[0],v);path(c,[(x,py),(x+w,py)],'#e4e8eb',.6);text(c,x-7,py-3,label,8.8,align='right')
    path(c,[(x,y+h),(x,y),(x+w,y)],INK,.8)
    for v,label in xticks:
        px,py=xy(v,ylim[0]);path(c,[(px,y),(px,y-3)],INK,.7);text(c,px,y-15,label,8.7,align='center')
    return xy

def daily(c):
    text(c,45,211,'Producción y consumo medios por hora del día',12,True)
    text(c,45,194,'Promedio de los 365 días; no representa un día concreto',9.5)
    pc=[mean(cons[h::24]) for h in range(24)];pg=[mean(fv[h::24]) for h in range(24)]
    ymax=math.ceil(max(pc+pg)*10)/10
    xy=axes(c,(45,47,455,128),(0,23),(0,ymax),[(h,f'{h:02}') for h in (0,4,8,12,16,20,23)],[(v/5*ymax,fmt(v/5*ymax,2)) for v in range(6)])
    path(c,[xy(h,v) for h,v in enumerate(pg)],GREEN,2.5)
    path(c,[xy(h,v) for h,v in enumerate(pc)],PURPLE,2.5)
    text(c,45,178,'kWh por intervalo de una hora',8.5)
    text(c,500,16,'Hora local',9,align='right')
    path(c,[(70,19),(87,19)],GREEN,2.5);text(c,93,15,'Producción FV',9)
    path(c,[(245,19),(262,19)],PURPLE,2.5);text(c,268,15,'Consumo',9)

daily_path=figure('02_perfiles_horarios',229,daily)

def roof(c):
    text(c,260,331,'Encaje geométrico en la aproximación rectangular',12,True,align='center')
    scale=17;wy=15.13*scale;wx=5.8*scale
    for j,(x,nx,ny,mw,mh,label,total) in enumerate([(112,2,14,2.252,1.048,'Horizontal',28),(337,5,6,1.048,2.252,'Vertical',30)]):
        y=45
        c.setStrokeColor(HexColor(INK));c.setLineWidth(1);c.rect(x,y,wx,wy,stroke=1,fill=0)
        for row in range(ny):
            for col in range(nx):
                selected=j==1 and row==ny-1
                c.setFillColor(HexColor(BLUE if selected else '#eaf0f4'));c.setStrokeColor(HexColor('#7f9ba9'))
                c.rect(x+col*(mw+.0065)*scale,y+row*(mh+.0065)*scale,mw*scale,mh*scale,fill=1,stroke=1)
        text(c,x+wx/2,310,label,11,True,align='center')
        text(c,x+wx/2,26,f'{nx} × {ny} = {total} módulos',10,True,align='center')
        text(c,x+wx/2,9,'5,80 m',9,align='center')
        c.saveState();c.translate(x-15,y+wy/2);c.rotate(90);text(c,0,0,'15,13 m',9,align='center');c.restoreState()
    text(c,260,52,'',9)
    text(c,260,1,'',8)
    c.setFillColor(HexColor(BLUE));c.rect(24,21,9,9,fill=1,stroke=0)
    text(c,24,8,'5 elegidos',8.5)

roof_path=figure('03_encaje_modulos',350,roof)

def string(c):
    text(c,260,225,'Cinco módulos en serie y un inversor',12,True,align='center')
    for i in range(5):
        x=18+i*61
        block(c,x,135,49,49,[f'M{i+1}','500 Wp'],BLUE)
        if i<4:path(c,[(x+49,159),(x+61,159)],BLUE,1.5)
    arrow(c,311,159,352,159,BLUE)
    text(c,329,174,'DC',9,True,BLUE,align='center')
    block(c,355,132,145,55,['Fronius Symo GEN24','3.0 Plus · 3 kW'],GREEN)
    text(c,160,113,'Una cadena de 5 módulos · 2,50 kWp',10,True,BLUE,align='center')
    text(c,160,94,'Vmp caliente = 193,59 V',9.5,align='center')
    text(c,160,79,'Vmp frío = 249,43 V · Voc frío = 292,93 V',9.5,align='center')
    arrow(c,427,132,427,86,GREEN)
    text(c,443,109,'AC',9,True,GREEN)
    block(c,350,35,155,49,['Vivienda y red','Conexión trifásica'],GREEN)
    text(c,18,43,'No se conecta batería',10,True)
    text(c,18,23,'Esquema funcional: se omiten conductores y protecciones.',8.6)

string_path=figure('05_cadena_inversor',243,string)

def thermal(c):
    text(c,260,227,'Sensibilidad del módulo a la temperatura de célula',12,True,align='center')
    temps=list(range(-10,71,2));beta=-.13962
    xy=axes(c,(45,53,205,145),(-10,70),(35,62),[(t,str(t)) for t in (-10,25,70)],[(v,str(v)) for v in (35,40,45,50,55,60)])
    path(c,[xy(t,53.7+beta*(t-25)) for t in temps],BLUE,2)
    path(c,[xy(t,45+beta*(t-25)) for t in temps],GOLD,2)
    text(c,45,202,'Tensión por módulo (V)',9)
    text(c,147,25,'Temperatura de célula (°C)',8.8,align='center')
    path(c,[(55,13),(70,13)],BLUE,2);text(c,76,9,'Voc',9)
    path(c,[(133,13),(148,13)],GOLD,2);text(c,154,9,'Vmp aproximada',9)
    xp=axes(c,(305,53,195,145),(-10,70),(400,580),[(t,str(t)) for t in (-10,25,70)],[(v,str(v)) for v in (400,450,500,550)])
    path(c,[xp(t,500*(1-.0034*(t-25))) for t in temps],GREEN,2.2)
    for t in (-10,25,70):
        val=500*(1-.0034*(t-25));xx,yy=xp(t,val);c.setFillColor(HexColor(GREEN));c.circle(xx,yy,2.5,fill=1,stroke=0)
        text(c,xx+(-5 if t==70 else 5),yy+(8 if t==70 else -13),fmt(val,1),8.7,color=GREEN,align='right' if t==70 else 'left')
    text(c,305,202,'Potencia por módulo (W)',9)
    text(c,403,25,'Temperatura de célula (°C)',8.8,align='center')
    text(c,403,9,'Irradiancia mantenida en 1.000 W/m²',8.3,align='center')

thermal_path=figure('06_efecto_termico',245,thermal)

def balance(c):
    text(c,260,200,'Reparto anual de energía sin almacenamiento',12,True,align='center')
    scale=390/3300;x=105
    for y,label,a,b,color,total in [(128,'Producción FV',math.fsum(direct),math.fsum(ex),GOLD,math.fsum(fv)),(67,'Consumo',math.fsum(direct),math.fsum(red),RUST,math.fsum(cons))]:
        text(c,12,y+12,label,10,True)
        c.setFillColor(HexColor(BLUE));c.rect(x,y,a*scale,31,fill=1,stroke=0)
        c.setFillColor(HexColor(color));c.rect(x+a*scale,y,b*scale,31,fill=1,stroke=0)
        text(c,x+a*scale/2,y+11,fmt(a,2),10,True,'#ffffff',align='center')
        text(c,x+a*scale+b*scale/2,y+11,fmt(b,2),10,True,align='center')
        text(c,x+(a+b)*scale,y+38,fmt(total,2)+' kWh/año',10,True,align='right')
    for x,y,col,label in [(22,27,BLUE,'Autoconsumo directo'),(210,27,GOLD,'Excedentes'),(360,27,RUST,'Compras a la red')]:
        c.setFillColor(HexColor(col));c.rect(x,y,10,10,fill=1,stroke=0);text(c,x+16,y+1,label,9.2)

balance_path=figure('07_balance_anual',220,balance)

def economic(c):
    text(c,260,230,'Coste variable de energía y retorno simple',12,True,align='center')
    vals=[base['coste_factura_modelada_eur'],case['coste_factura_modelada_eur']]
    xy=axes(c,(45,50,182,145),(0,3),(0,600),[],[(v,str(v)) for v in (0,200,400,600)])
    for i,(v,col,lab) in enumerate(zip(vals,[GRAY,GREEN],['Sin FV','FV sin batería']),1):
        xx,yy=xy(i,v);bottom=xy(i,0)[1];c.setFillColor(HexColor(col));c.rect(xx-23,bottom,46,yy-bottom,fill=1,stroke=0)
        text(c,xx,yy+8,fmt(v,2),10,True,align='center');text(c,xx,34,lab,9,align='center')
    text(c,45,201,'Coste de energía (€/año)',9)
    xp=axes(c,(294,50,206,145),(0,16),(0,4200),[(v,str(v)) for v in (0,4,8,12,16)],[(v,fmt(v)) for v in (0,1000,2000,3000,4000)])
    path(c,[xp(0,0),xp(16,16*ahorro)],GREEN,2.2)
    path(c,[xp(0,inversion),xp(16,inversion)],RUST,1.2,[4,3])
    xx,yy=xp(retorno,inversion);c.setFillColor(HexColor(INK));c.circle(xx,yy,3,fill=1,stroke=0)
    text(c,xx-7,yy-17,fmt(retorno,2)+' años',9,True,align='right')
    text(c,294,201,'Importe acumulado (€)',9)
    text(c,397,25,'Años desde la inversión',8,align='center')
    text(c,260,12,'Ahorro anual constante: '+fmt(ahorro,2)+' € · Inversión: '+fmt(inversion,2)+' €',9.3,True,align='center')

economic_path=figure('08_balance_economico',248,economic)

months_c=[0.]*12;months_g=[0.]*12
for r in rows:
    m=datetime.fromisoformat(r['fecha_local']).month-1
    months_c[m]+=float(r['consumo_kwh']);months_g[m]+=float(r['fv_kwh'])
def monthly(c):
    text(c,260,225,'Producción fotovoltaica y demanda por meses',12,True,align='center')
    ymax=math.ceil(max(months_c+months_g)/100)*100
    xy=axes(c,(44,48,456,149),(-.6,11.6),(0,ymax),[(i,x) for i,x in enumerate(['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'])],[(v*ymax/5,fmt(v*ymax/5)) for v in range(6)])
    for i in range(12):
        for dx,v,col in [(-.17,months_g[i],GREEN),(.17,months_c[i],PURPLE)]:
            xx,yy=xy(i+dx,v);c.setFillColor(HexColor(col));c.rect(xx-5,48,10,yy-48,fill=1,stroke=0)
    text(c,44,202,'Energía (kWh/mes)',9)
    for x,col,label in [(130,GREEN,'Producción FV'),(300,PURPLE,'Consumo')]:
        c.setFillColor(HexColor(col));c.rect(x,14,11,9,fill=1,stroke=0);text(c,x+18,14,label,9.5)

monthly_path=figure('09_produccion_consumo_mensual',242,monthly)

# Edita una copia del Word y conserva su texto, tablas y ecuaciones nativas.
doc=Document(ROOT/'output/informe_sin_bateria_5_1_a_5_9/Caso_sin_bateria_apartados_5_1_a_5_9.docx')
for p in doc.paragraphs:
    if p.style.name=='Heading 1':p.paragraph_format.page_break_before=False
    if p.text.startswith('Los datos del hogar también ajustan'):
        p.add_run(' El factor 3/2 compara tres ocupantes con la referencia supuesta de dos; no procede del IDAE ni de un cálculo térmico de la vivienda.')
    if p.text.startswith('La tabla puede acompañarse de gráficas mensuales'):
        p.text='La figura 5.9 completa los resultados con la distribución mensual de producción y consumo. Los resultados dependen del perfil estimado, la meteorología y los precios adoptados. Antes de instalar el equipo debe confirmarse el suministro trifásico y completarse el diseño de ejecución.'

def find(prefix):
    return next(p for p in doc.paragraphs if p.text.startswith(prefix))

def after(anchor,text=None,style=None):
    e=OxmlElement('w:p');anchor._p.addnext(e);p=Paragraph(e,anchor._parent)
    if style:p.style=style
    if text:p.add_run(text)
    return p

def insert(anchor,number,path,caption,source,explanation,width=16.8,comment=None,crop_top=0):
    intro=after(anchor,explanation)
    intro.paragraph_format.space_before=Pt(6);intro.paragraph_format.space_after=Pt(5)
    intro.paragraph_format.keep_with_next=True
    p=after(intro);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after=Pt(4);p.paragraph_format.keep_with_next=True
    run=p.add_run();pic=run.add_picture(str(path),width=Cm(width))
    pic._inline.docPr.set('descr',caption)
    if crop_top:
        # Encuadre nativo de Word: los bytes de la captura original no se modifican.
        fill=pic._inline.xpath('.//pic:blipFill')[0]
        crop=OxmlElement('a:srcRect');crop.set('t',str(crop_top));fill.insert(1,crop)
        height=int(pic._inline.extent.cy*(1-crop_top/100000))
        pic._inline.extent.cy=height
        pic._inline.xpath('.//a:xfrm/a:ext')[0].set('cy',str(height))
    cap=after(p,style='Caption');cap.alignment=WD_ALIGN_PARAGRAPH.LEFT
    cap.paragraph_format.keep_with_next=True;cap.paragraph_format.space_after=Pt(2)
    r=cap.add_run(f'Figura 5.{number}. ');r.bold=True
    cap.add_run(caption)
    for r in cap.runs:r.font.name='Times New Roman';r.font.size=Pt(10);r.font.color.rgb=RGBColor(0,0,0)
    src=after(cap,'Fuente: '+source);src.paragraph_format.space_after=Pt(9)
    src.paragraph_format.keep_together=True
    for r in src.runs:r.font.name='Times New Roman';r.font.size=Pt(9)
    if comment:doc.add_comment(run,comment,author='Revisión del informe',initials='RI')

insert(find('La superficie procede de los cuatro vértices'),1,
    Path('C:/Users/gkbm2/AppData/Local/Temp/codex-clipboard-5c6e8bab-ab1d-4dc8-864d-fb6a11e02599.png'),
    'Localización y dimensiones de la cubierta introducidas en la aplicación.',
    'captura facilitada por el autor del TFG.',
    'La figura 5.1 permite identificar los datos de localización y la medición utilizados como punto de partida.',
    comment='Ubicación recomendada para la captura del emplazamiento. Se ha encuadrado la imagen dentro de Word para omitir el encabezado del borrador. Si se dispone de una captura del mapa con el contorno del tejado, puede sustituirse esta imagen aquí o añadirse a continuación, conservando la numeración de figuras.',crop_top=9000)

insert(find('C representa la energía consumida en cada intervalo'),2,daily_path,
    'Perfiles medios anuales de generación y consumo por hora del día. El balance se calcula con cada intervalo original, no con el mínimo entre las curvas medias.',
    'elaboración propia a partir de las 8.760 horas simuladas del caso de estudio.',
    'En la figura 5.2 se aprecia la diferencia temporal entre la generación solar y el hábito seleccionado. La representación media facilita la lectura, aunque oculta la variación entre días y estaciones.')

insert(find('Se obtienen 28 módulos en horizontal'),3,roof_path,
    'Comparación del encaje horizontal y vertical. Los cinco módulos resaltados ilustran la cantidad seleccionada; no constituyen un plano de montaje definitivo.',
    'elaboración propia con las dimensiones del caso y del módulo.',
    'La figura 5.3 muestra por qué el encaje vertical admite treinta módulos, aunque la estrategia de adecuación al consumo seleccione únicamente cinco.')

ref=find('Referencia: Canadian Solar (2021), ficha técnica HiKu5')
before=Paragraph(ref._p.getprevious(),ref._parent)
insert(before,4,Path('C:/Users/gkbm2/AppData/Local/Temp/codex-clipboard-e24d678d-3341-4d34-a52f-b97ef44f10b9.png'),
    'Resultado de la consulta de referencia de PVGIS para 4 kWp: 4.878 kWh/año. La configuración final de 2,50 kWp se obtiene mediante el escalado explicado en el texto.',
    'captura facilitada por el autor del TFG.',
    'La figura 5.4 documenta el resultado solar de partida. Los 4.878 kWh/año de la captura corresponden a la consulta inicial, no a la producción final de los cinco módulos.',width=13.4)

insert(find('La relación DC/AC es 2,50/3,00'),5,string_path,
    'Cadena de cinco módulos conectada a un MPPT del inversor. Se representa el funcionamiento general; se omiten las protecciones y el dimensionamiento de los conductores.',
    'elaboración propia a partir de la configuración del programa.',
    'La figura 5.5 resume la configuración eléctrica seleccionada y las tensiones extremas que se han comprobado.')

insert(find('La reducción es de 500 − 423,50'),6,thermal_path,
    'Variación calculada de las tensiones y de la potencia del módulo entre −10 y 70 °C. Vmp utiliza la aproximación del programa; la curva de potencia mantiene la irradiancia de ensayo.',
    'elaboración propia con los coeficientes del catálogo del proyecto.',
    'La figura 5.6 permite relacionar el aumento de Voc en frío y la disminución de Vmp y de potencia en caliente con las comprobaciones anteriores.')

balance_intro=find('Se verifican las dos identidades de conservación')
balance_anchor=Paragraph(balance_intro._p.getprevious(),balance_intro._parent)
insert(balance_anchor,7,balance_path,
    'Balance anual sin batería: reparto de la generación entre autoconsumo directo y excedentes, y reparto de la demanda entre generación propia y compras a la red.',
    'elaboración propia a partir de los resultados horarios del caso.',
    'La figura 5.7 muestra los dos balances de conservación de energía sin incluir el aporte de la batería simulada.')

insert(find('Se presentan 248,51 €/año de ahorro'),8,economic_path,
    'Comparación del coste variable anual de energía y evolución del ahorro acumulado bajo la hipótesis de ahorro constante. El cruce con la inversión se alcanza a los 11,99 años.',
    'elaboración propia con el presupuesto del caso y la tarifa Octopus de referencia del 12/11/2026; importes sin IVA.',
    'La figura 5.8 representa el ahorro de energía valorado en euros y el retorno simple. La línea horizontal marca la inversión inicial y la línea creciente, el ahorro acumulado. La extrapolación no garantiza que la tarifa se mantenga durante todo el periodo.')

insert(find('La figura 5.9 completa los resultados'),9,monthly_path,
    'Producción fotovoltaica y consumo estimados por meses para el caso sin batería. La comparación de totales mensuales no determina por sí sola el autoconsumo horario.',
    'elaboración propia mediante la agregación mensual de las 8.760 horas simuladas.',
    'En la figura 5.9 se observa la distribución estacional de los resultados anuales de la tabla. Cada mes suma la generación y el consumo de sus intervalos horarios.')

for p in doc.paragraphs:
    if p.style.name in ('Title','Heading 1','Heading 2'):
        p.paragraph_format.keep_with_next=True
    if p.text.rstrip().endswith(':'):
        p.paragraph_format.keep_with_next=True
    if p._p.xpath('.//m:oMath'):
        sibling=p._p.getnext()
        if sibling is not None and sibling.xpath('.//m:oMath'):
            p.paragraph_format.keep_with_next=True
# Son tablas breves: se conservan completas para que no quede una cabecera aislada.
for t in doc.tables:
    for i,row in enumerate(t.rows):
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next=i < len(t.rows)-1
for root_element in (doc.styles.element,doc._element):
    for b in root_element.xpath('.//w:pBdr'):b.getparent().remove(b)

target=OUT/'Caso_sin_bateria_con_figuras_explicativas.docx'
doc.save(target)
assert len(doc.inline_shapes)==9
assert len(doc._element.xpath('//m:oMath'))==32
assert [p.text for p in doc.paragraphs if p.text.startswith('5.')] == [
    '5.1 Definición del caso de estudio','5.2 Instalación sin batería','5.3 Introducción y tratamiento',
    '5.4 Selección de módulos y dimensionamiento','5.5 Selección de inversor y comprobaciones eléctricas',
    '5.6 Análisis térmico','5.7 Análisis de baterías','5.8 Balance económico','5.9 Presentación de resultados']
(WORK/'datos_figuras.json').write_text(json.dumps(dict(horas=len(rows),consumo_anual=math.fsum(cons),produccion_anual=math.fsum(fv),
    autoconsumo=math.fsum(direct),excedentes=math.fsum(ex),compras=math.fsum(red),consumo_mensual=months_c,produccion_mensual=months_g,
    ahorro_anual=ahorro,inversion=inversion,retorno=retorno),indent=2),encoding='utf-8')
print(target)
print('Insertadas 9 figuras y conservadas 32 ecuaciones editables.')
