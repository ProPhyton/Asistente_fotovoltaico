"""Variante ficticia sin radiadores, con perfil estimado: no modifica la ranura.

La forma horaria procede del PVGIS guardado en el proyecto; su total se
normaliza a la producción inicial de 16.135 kWh que muestran las capturas.
Una nueva consulta horaria en la aplicación puede producir otras cifras.
"""
import json
import sys
from pathlib import Path
from math import fsum

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0,str(RAIZ))

from scripts.comprobar_ejemplo_bateria import preparar_ejemplo
from core.estimacion_consumo import estimar_consumo_hogar
from core.perfil_consumo import obtener_perfil_personalizado
from core.dimensionado import seleccionar_inversor
from core.baterias import analizar_baterias, perfil_pvgis_local, limitar_produccion
from pasos.baterias import aplicar_criterio_economico_baterias


def comprobar_variante():
    datos, _, _, _, pvgis = preparar_ejemplo()
    inversor = seleccionar_inversor(datos['dimensionado']['modulo'],15,7.5)['seleccion']['inversor']
    base = perfil_pvgis_local(pvgis,2026)
    fv = limitar_produccion([v * (16135 * .75) / fsum(base) for v in base],inversor)
    casos = []
    for calefaccion in ('radiadores','ninguna'):
        hogar = estimar_consumo_hogar(dict(personas=4,perfil='nocturno',
            aire_acondicionado=True,uso_aire='habitual',calefaccion=calefaccion,
            uso_calefaccion='habitual'))
        consumo = dict(origen_dato='manual',consumo_anual_kwh=11947,referencia_hogar=hogar)
        perfil = obtener_perfil_personalizado(consumo,'nocturno')['perfil_horario']
        resultado = aplicar_criterio_economico_baterias(analizar_baterias(perfil,fv,inversor),2026)
        bateria = next(b for b in resultado['baterias'] if b['modelo']=='LUNA2000-7-S1')
        casos.append(dict(calefaccion=calefaccion,consumo_anual_kwh=fsum(perfil),
            inversor=inversor['modelo'],produccion_fv_kwh=fsum(fv),
            bateria={k:bateria.get(k) for k in ('modelo','capacidad_util_kwh',
                'coste_estimado_equipo_eur','ahorro_anual_bateria_eur',
                'retorno_simple_equipo_anios','recomendada')}))
    return casos


if __name__ == '__main__':
    print(json.dumps(comprobar_variante(),indent=2,ensure_ascii=True))
