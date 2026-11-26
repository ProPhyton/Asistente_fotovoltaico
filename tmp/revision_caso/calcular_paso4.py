"""Reproduce el paso 4 del ejemplo de Santander sin modificar el proyecto."""
import csv
import json
import math
from datetime import datetime, timedelta
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.baterias import analizar_baterias, limitar_produccion, perfil_pvgis_local
from core.dimensionado import seleccionar_inversor
from core.estimacion_consumo import estimar_consumo_hogar
from core.perfil_consumo import obtener_perfil_personalizado
from core.precios_mercado import FECHA_REFERENCIA, VERSION_PRECIOS
from datos.modulos_fv import obtener_modulos
from datos.tarifas import OCTOPUS_SOLAR
from pasos.baterias import aplicar_criterio_economico_baterias, buscar_umbral_consumo_bateria


def scalars(value):
    if isinstance(value, dict):
        return {k: scalars(v) for k, v in value.items()
                if not isinstance(v, list)}
    return value


def main():
    config = dict(personas=3, perfil='nocturno', aire_acondicionado=False,
                  uso_aire='ocasional', calefaccion='radiadores', uso_calefaccion='ocasional')
    hogar = estimar_consumo_hogar(config)
    consumo_datos = dict(origen_dato='manual', consumo_anual_kwh=2650,
                         referencia_hogar=hogar, perfil_horario=None)
    info = obtener_perfil_personalizado(consumo_datos, 'nocturno')
    consumo = info['perfil_horario']
    modulo = next(m for m in obtener_modulos() if m['potencia_w'] == 500)
    inversor = seleccionar_inversor(modulo, 5, 2.5)['seleccion']['inversor']
    consulta = json.loads((ROOT/'tmp/revision_caso/pvgis_santander_consulta.json').read_text())
    anio = consulta['anio']
    raw = json.loads((ROOT/f'tmp/revision_caso/pvgis_santander_{anio}_2_5kwp.json').read_text())
    inicio = datetime(anio, 1, 1)
    respuesta = dict(
        fechas=[(inicio+timedelta(hours=i)).strftime('%Y%m%d:%H%M') for i in range(len(raw['power']))],
        perfil_fv=[max(0., float(v or 0)/1000) for v in raw['power']], anio_pvgis=anio)
    fv_local = perfil_pvgis_local(respuesta, info['anio_referencia'])
    factor = 3048.75 / math.fsum(fv_local)
    fv = limitar_produccion([v*factor for v in fv_local], inversor)
    resultado = analizar_baterias(consumo, fv, inversor)
    propuesta_energetica = (resultado.get('recomendada') or {}).get('modelo')
    motivo_energetico = resultado.get('motivo_recomendacion')
    resultado = aplicar_criterio_economico_baterias(resultado, info['anio_referencia'])
    base = resultado['balance_sin_bateria']
    checks = dict(
        balance_consumo_sin_bateria=math.fsum(consumo)-base['autoconsumo_directo_kwh']-base['compra_red_kwh'],
        balance_fv_sin_bateria=math.fsum(fv)-base['autoconsumo_directo_kwh']-base['excedentes_kwh'])
    for b in resultado['baterias']:
        # Extrae las energías de las series para no depender del nombre del resumen.
        entrada = math.fsum(b['carga_bateria_horaria'])
        salida = math.fsum(b['energia_bateria_horaria'])
        soc_final = b['soc_horario_kwh'][-1]
        checks[b['modelo']] = dict(
            consumo=math.fsum(consumo)-base['autoconsumo_directo_kwh']-salida-b['compra_red_kwh'],
            fv=math.fsum(fv)-base['autoconsumo_directo_kwh']-entrada-b['excedentes_restantes_kwh'],
            almacenamiento=entrada*.95-salida/.95-soc_final)
        b['entrada_bateria_kwh_verificada'] = entrada
        b['salida_bateria_kwh_verificada'] = salida
        b['soc_final_kwh_verificado'] = soc_final
        b['perdidas_ciclo_kwh_verificadas'] = entrada-salida-soc_final
        b['ciclos_equivalentes_salida_util'] = salida/(b['capacidad_util_kwh']*.95)
    umbral = buscar_umbral_consumo_bateria(consumo, fv, inversor, resultado['baterias'], info['anio_referencia'])
    resumen = dict(
        caso='Santander: 5 x 500 W, cubrir consumo, al volver del trabajo',
        consulta_pvgis=consulta, anio_calendario=info['anio_referencia'],
        fuente_perfil=scalars({k:v for k,v in info.items() if k!='perfil_horario'}),
        inversor=inversor, horas_pvgis_sin_dato=sum(v is None for v in raw['power']),
        tratamiento_sin_dato='Cero, como _float_seguro del programa; normalizacion posterior al total del paso 3.',
        hipotesis_bateria=dict(eficiencia_carga=.95, eficiencia_descarga=.95, energia_inicial_kwh=0,
                              paso_horas=1, degradacion_modelada=False, carga_desde_red=False),
        produccion_meteorologica_original_kwh=math.fsum(respuesta['perfil_fv']),
        factor_escalado_paso3=factor, produccion_final_kwh=math.fsum(fv),
        recorte_inversor_kwh=3048.75-math.fsum(fv), consumo_final_kwh=math.fsum(consumo),
        tarifa_referencia=OCTOPUS_SOLAR, fecha_precios=FECHA_REFERENCIA, version_precios=VERSION_PRECIOS,
        propuesta_energetica=propuesta_energetica, motivo_energetico=motivo_energetico,
        resultado=scalars(resultado), baterias=[scalars(b) for b in resultado['baterias']],
        umbral=umbral, verificaciones=checks)
    def comprobar_residuos(value):
        for residual in value.values():
            if isinstance(residual, dict):
                comprobar_residuos(residual)
            else:
                assert abs(residual) < 1e-8, residual
    comprobar_residuos(checks)
    out = ROOT/'output/revision_paso4_santander'
    out.mkdir(parents=True, exist_ok=True)
    (out/'resultados.json').write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding='utf-8')
    (out/'simulacion_completa.json').write_text(json.dumps(resultado, ensure_ascii=False), encoding='utf-8')
    inicio_ref = datetime(info['anio_referencia'],1,1)
    with (out/'balance_horario.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['fecha_local', 'consumo_kwh', 'fv_kwh', 'directo_kwh', 'red_sin_bateria_kwh', 'excedente_sin_bateria_kwh']+
                        [f"{b['modelo']}_{k}" for b in resultado['baterias'] for k in ('soc_kwh','descarga_kwh','red_kwh')])
        for i, (c,g) in enumerate(zip(consumo,fv)):
            writer.writerow([(inicio_ref+timedelta(hours=i)).isoformat(),c,g,min(c,g),max(0,c-g),max(0,g-c)]+
                            [v for b in resultado['baterias'] for v in (b['soc_horario_kwh'][i],b['energia_bateria_horaria'][i],b['compra_red_horaria'][i])])
    print(json.dumps(resumen, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
