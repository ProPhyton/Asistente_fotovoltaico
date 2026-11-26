"""Referencia residencial agregada de Barcelona–Datadis y escenarios horarios.

La fuente mide franjas de seis horas. Su desagregación horaria y los hábitos son
hipótesis del programa, no mediciones horarias de viviendas individuales.
"""
import calendar
from datetime import datetime, timedelta
from functools import lru_cache
import json
from math import exp, fsum, isfinite
from pathlib import Path

# Los cuatro CSV accesibles de 2019 a 2022 están publicados en esta copia del
# laboratorio de datos estatal. El portal municipal queda como procedencia histórica.
FUENTE_BARCELONA_ORIGINAL = 'https://opendata-ajuntament.barcelona.cat/data/es/dataset/consum-electricitat-bcn'
FUENTE_BARCELONA_CATALOGO = 'https://datos.gob.es/es/catalogo/l01080193-consumo-de-electricidad-mwh-por-codigo-postal-sector-economico-y-tramo-horario'
FUENTE_BARCELONA = 'https://github.com/datosgobes/Laboratorio-de-Datos/tree/main/Visualizaciones/An%C3%A1lisis_predictivo_consumo_BCN/Datos_origen'
# El usuario abre la explicación oficial, con enlaces a las descargas, en vez
# de una ruta de GitHub con caracteres codificados. La procedencia del JSON
# y los CSV originales se conservan para reproducir los cálculos.
FUENTE_BARCELONA_INFORMACION = 'https://datos.gob.es/es/conocimiento/analisis-predictivo-del-consumo-electrico-en-la-ciudad-de-barcelona'
MODELO_PERFIL = 'barcelona_datadis_2019_2022_v1'
TIPOS_ESTIMADOS = ('diurno','nocturno','turnos','teletrabajo')


def enlace_informacion_perfil(fuente):
    """Actualiza también enlaces antiguos de proyectos guardados, sin tocar datos."""
    if fuente in (FUENTE_BARCELONA, FUENTE_BARCELONA_ORIGINAL,
                  FUENTE_BARCELONA_CATALOGO, FUENTE_BARCELONA_INFORMACION):
        return FUENTE_BARCELONA_INFORMACION
    return fuente


@lru_cache(maxsize=1)
def cargar_referencia_barcelona():
    datos=json.loads((Path(__file__).resolve().parents[1]/'datos'/'perfiles_barcelona.json').read_text(encoding='utf-8'))
    if datos.get('model') != MODELO_PERFIL or datos.get('years') != list(range(2019,2023)):
        raise ValueError('Referencia Barcelona–Datadis no reconocida.')
    matriz=datos['weights_month_weekend_band']
    if len(matriz)!=12 or any(len(m)!=2 or any(len(d)!=4 for d in m) for m in matriz):
        raise ValueError('Se necesitan 12 meses, dos tipos de día y cuatro franjas.')
    valores=[v for m in matriz for d in m for v in d]
    if any(not isfinite(v) or v<0 for v in valores) or fsum(valores)<=0:
        raise ValueError('Pesos de referencia inválidos.')
    return datos


def generar_perfil_barcelona(consumo_anual_kwh,tipo,anio=2026):
    anual=float(consumo_anual_kwh)
    if not isfinite(anual) or anual<=0:
        raise ValueError('El consumo anual debe ser positivo y finito.')
    if tipo not in TIPOS_ESTIMADOS:
        raise ValueError('Perfil desconocido.')
    datos=cargar_referencia_barcelona()
    def campana(h,centro,amplitud,anchura):
        distancia=min((h-centro)%24,(centro-h)%24)
        return amplitud*exp(-.5*(distancia/anchura)**2)
    # Hipótesis explícitas de reparto, manteniendo siempre el consumo anual.
    modificadores={
        'diurno':lambda h:1+campana(h,14,.34,3)-campana(h,3,.10,3.5),
        'nocturno':lambda h:1+campana(h,20,.40,2.5)-campana(h,13,.16,3.5),
        'turnos':lambda h:1+campana(h,7.5,.23,1.8)+campana(h,19,.27,2)-campana(h,13,.12,2.5),
        'teletrabajo':lambda h:1+campana(h,13,.24,4.2)+campana(h,9,.08,1.8),
    }
    inicio=datetime(anio,1,1)
    pesos=[]
    for i in range(8784 if calendar.isleap(anio) else 8760):
        fecha=inicio+timedelta(hours=i)
        # Reparto uniforme dentro de la franja original; el modificador crea
        # el escenario horario. La fuente no permite deducir sus 6 horas reales.
        base=datos['weights_month_weekend_band'][fecha.month-1][int(fecha.weekday()>=5)][fecha.hour//6]/6
        pesos.append(base*modificadores[tipo](fecha.hour))
    factor=anual/fsum(pesos)
    return {'perfil_horario':[v*factor for v in pesos], 'origen':'BARCELONA_DATADIS_ESTIMADO',
            'modelo_perfil':MODELO_PERFIL,'fuente':FUENTE_BARCELONA,'fuente_etiqueta':'Barcelona–Datadis · 2019–2022',
            'anio_referencia':anio,'anios_fuente':datos['years'],'resolucion_fuente_horas':6,
            # La procedencia real y la hipótesis de ocupación son diferentes:
            # la fuente no publica categorías «diurno», «turnos», etc.
            'habito_medido':False,
            'metodo_habito':'Modificadores horarios del programa; normalización al consumo anual del usuario.',
            'tipo_perfil':tipo,'estimado':True,'numero_registros':len(pesos),
            'descripcion':'Perfil orientativo basado en el consumo residencial agregado de Barcelona–Datadis (2019–2022). Fuente en franjas de seis horas; reparto horario y hábito estimados, ajustados al consumo anual. Incluye años de pandemia y no representa mediciones de esta vivienda.'}
