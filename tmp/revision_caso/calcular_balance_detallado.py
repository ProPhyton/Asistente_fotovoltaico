"""Traza el balance económico del ejemplo sin cambiar el estado de la aplicación."""
import json
import math
from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.economia import analizar_economia, crear_calendario, obtener_periodo
from core.estimacion_consumo import estimar_consumo_hogar
from core.perfil_consumo import obtener_perfil_personalizado
from core.precios_mercado import estimar_presupuesto, precio_bateria
from datos.modulos_fv import obtener_modulos
from datos.tarifas import OCTOPUS_SOLAR


out = ROOT/'output/revision_paso4_santander'
anterior = json.loads((out/'resultados.json').read_text(encoding='utf-8'))
simulacion = json.loads((out/'simulacion_completa.json').read_text(encoding='utf-8'))
config = dict(personas=3, perfil='nocturno', aire_acondicionado=False, uso_aire='ocasional',
              calefaccion='radiadores', uso_calefaccion='ocasional')
hogar = estimar_consumo_hogar(config)
info = obtener_perfil_personalizado(dict(origen_dato='manual', consumo_anual_kwh=2650,
                                        referencia_hogar=hogar, perfil_horario=None),'nocturno')
consumo = info['perfil_horario']
modulo = next(m for m in obtener_modulos() if m['potencia_w']==500)
dimensionado = dict(modulo=modulo, numero_paneles=5, potencia_kwp=2.5, inversor=anterior['inversor'])
presupuesto = estimar_presupuesto(dimensionado,None)
partidas = ('paneles','inversor','estructura','electricidad','montaje','legalizacion','otros')
inversion = math.fsum(presupuesto[k] for k in partidas)
tarifa = dict(OCTOPUS_SOLAR, costes_fijos_eur_mes=0.)
costes_baterias = {b['id']:precio_bateria(b) for b in simulacion['baterias']}
# El caso final del paso 5 no incluye baterías. Su evaluación se conserva aparte.
sin_bateria = analizar_economia(consumo,simulacion['balance_sin_bateria'],[],tarifa,inversion,{},2026,True)
comparacion = analizar_economia(consumo,simulacion['balance_sin_bateria'],simulacion['baterias'],
                               tarifa,inversion,costes_baterias,2026,True)
base=simulacion['balance_sin_bateria']
fechas=crear_calendario(len(consumo),2026)
ejemplos=[]
for fecha in (datetime(2026,6,15,15),datetime(2026,12,15,20)):
    i=fechas.index(fecha)
    directo=base['autoconsumo_horario'][i]
    red=base['compra_red_horaria'][i]
    excedente=base['excedentes_horarios'][i]
    periodo=obtener_periodo(fecha)
    precio=tarifa[f'precio_{periodo.lower()}_eur_kwh']
    ejemplos.append(dict(fecha=fecha.isoformat(),consumo_kwh=consumo[i],fv_kwh=directo+excedente,
                         directo_kwh=directo,red_kwh=red,excedente_kwh=excedente,
                         periodo=periodo,precio_eur_kwh=precio,coste_red_eur=red*precio,
                         valor_excedente_eur=excedente*tarifa['precio_excedente_eur_kwh']))
resultado=dict(presupuesto=presupuesto,inversion_fv_sin_iva_eur=inversion,
               tarifa=tarifa,ejemplos_horarios=ejemplos,
               caso_final_sin_bateria=sin_bateria,comparacion_baterias=comparacion['fv_con_baterias'])
(out/'balance_economico_detallado.json').write_text(json.dumps(resultado,ensure_ascii=False,indent=2),encoding='utf-8')
for k in ('sin_fv','fv_sin_compensacion','fv_sin_bateria'):
    s=sin_bateria[k]
    print(k,{key:val for key,val in s.items() if key!='mensual'})
print('PRESUPUESTO', {k:presupuesto[k] for k in partidas},'TOTAL',inversion)
print('EJEMPLOS',ejemplos)
print('MENSUAL')
for m in sin_bateria['fv_sin_bateria']['mensual']:
    print(m)
print('BATERIAS')
for b in comparacion['fv_con_baterias']:
    print({k:v for k,v in b.items() if k!='mensual'})
# Valida los importes con las series sin redondear.
for s in (sin_bateria['sin_fv'],sin_bateria['fv_sin_compensacion'],sin_bateria['fv_sin_bateria']):
    assert abs(sum(s[f'energia_p{n}_kwh'] for n in (1,2,3))-s['energia_red_kwh'])<1e-8
    assert abs(sum(s[f'coste_p{n}_eur'] for n in (1,2,3))-s['coste_compra_eur'])<1e-8
    assert abs(math.fsum(m['coste_factura_modelada_eur'] for m in s['mensual'])-s['coste_factura_modelada_eur'])<1e-8
print('VALIDADO: periodos, meses, ahorro e inversion trazables')
