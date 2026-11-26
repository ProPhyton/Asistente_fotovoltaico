"""Abre las pantallas reales con el ejemplo, sin escribir la ranura del usuario."""
import copy
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import flet as ft
import main as app
from core.dimensionado import calcular_estrategias_modulo, seleccionar_inversor
from core.estimacion_consumo import estimar_consumo_hogar, MODELO_HOGAR
from core.perfil_consumo import obtener_perfil_personalizado
from core.perfiles_barcelona import MODELO_PERFIL
from core.precios_mercado import VERSION_PRECIOS
from datos.modulos_fv import MODULOS_FV
from datos.tarifas import VERSION_TARIFA
from pasos.baterias import aplicar_criterio_economico_baterias

def preparar():
    out=ROOT/'output/revision_paso4_santander'
    simulation=json.loads((out/'simulacion_completa.json').read_text(encoding='utf-8'))
    simulation=aplicar_criterio_economico_baterias(simulation,2026)
    economics=json.loads((out/'balance_economico_detallado.json').read_text(encoding='utf-8'))
    config=dict(personas=3,perfil='nocturno',aire_acondicionado=False,uso_aire='ocasional',calefaccion='radiadores',uso_calefaccion='ocasional')
    household=estimar_consumo_hogar(config)
    consumption=dict(origen_dato='manual',consumo_anual_kwh=2650.,referencia_hogar=household,perfil_horario=None)
    profile=obtener_perfil_personalizado(consumption,'nocturno')
    module=copy.deepcopy(next(x for x in MODULOS_FV if x['potencia_w']==500))
    strategies=calcular_estrategias_modulo(5.80,15.13,87.61,2650,1219.5,module,4878,4)
    choice=strategies['estrategia_adecuar_consumo']
    inverter=seleccionar_inversor(module,5,2.5)
    with (out/'balance_horario.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    fv=[float(r['fv_kwh']) for r in rows]
    state=dict(
        paso=2,progreso=dict(max_paso_desbloqueado=5,paso_recien_desbloqueado=None),
        ubicacion=dict(direccion='Calle de Francisco Palazuelos, 21',latitud=43.46703407143816,longitud=-3.798927427330295,
                       puntos_tejado=[],area_tejado=87.61,ancho_tejado=5.80,alto_tejado=15.13,inclinacion_tejado=33.47,azimut_tejado=0),
        solar=dict(latitud=43.46703407143816,longitud=-3.798927427330295,potencia_kwp=4.,inclinacion=33.47,azimut=0.,perdidas_sistema_pct=14.,
                   resultados=dict(produccion_anual_kwh=4878.,produccion_diaria_media_kwh=4878/365,irradiacion_anual_kwh_m2=1533.,perdidas_totales_pct=14.)),
        consumo=consumption,
        dimensionado=dict(module=module,modulo=module,estrategia='adecuar_consumo',numero_paneles=5,potencia_kwp=2.5,
                          produccion_anual_kwh=3048.75,produccion_especifica_kwh_kwp=1219.5,produccion_por_panel_kwh=609.75,
                          max_paneles_tejado=30,paneles_consumo=5,orientacion_panel=choice['orientacion'],filas_paneles=choice['filas'],
                          columnas_paneles=choice['columnas'],area_ocupada_m2=choice['area_ocupada_m2'],ocupacion_tejado_pct=choice['ocupacion_tejado_pct'],
                          calculo_adecuar_consumo=choice,inversor=inverter['seleccion']['inversor'],inversor_seleccionado=inverter['seleccion']['inversor'],
                          seleccion_inversor=inverter['seleccion'],completado=True,confirmado=True),
        bateria=dict(tipo_perfil='nocturno',analisis_completado=True,completado=True,perfil_consumo=profile['perfil_horario'],
                     perfil_consumo_info=profile,perfil_fv=fv,balance_sin_bateria=simulation['balance_sin_bateria'],
                     candidatos=simulation['baterias'],seleccionada=None,recomendada=None,motivo_recomendacion=simulation.get('motivo_recomendacion'),
                     anio_referencia=2026,estrategia_almacenamiento='adecuar_consumo',
                     modelo_almacenamiento='una_bateria_v2_'+MODELO_PERFIL+VERSION_PRECIOS+'_carga_umbral_v1'+MODELO_HOGAR+VERSION_TARIFA),
        balance_economico=dict(completado=True,modo_coste='sin',resultado=economics['caso_final_sin_bateria'],tarifa=economics['tarifa'],
                              desglose_costes_fv={k:economics['presupuesto'][k] for k in ('paneles','inversor','estructura','electricidad','montaje','legalizacion','otros')},
                              modelo_balance='octopus_solar_wallet_costes_fijos_v14_'+VERSION_PRECIOS+MODELO_HOGAR+VERSION_TARIFA)
    )
    state['bateria']['_firma_entrada_analisis']=repr((state['ubicacion'],state['solar'],state['dimensionado'],state['consumo']))
    return state

original=app.registrar_datos_iniciales
def cargar_caso(datos):
    original(datos)
    datos.update(preparar())
app.registrar_datos_iniciales=cargar_caso

if __name__=='__main__':
    ft.run(app.main,host='127.0.0.1',port=8791,view=None,assets_dir=str(ROOT/'assets'),no_cdn=True)
