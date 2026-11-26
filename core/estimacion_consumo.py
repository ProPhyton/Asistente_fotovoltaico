"""Estimación breve del hogar: referencia estadística y climatización supuesta.

La base procede del IDAE (2025), tabla 5.52, consumo eléctrico no térmico.
Los suplementos NO son coeficientes del IDAE: son hipótesis explícitas de un
equipo equivalente. No se modelan superficie, clima, ACS ni vehículo eléctrico.
"""
import calendar
from datetime import datetime, timedelta
from math import fsum

FUENTE_IDAE = (
    'https://www.idae.es/sites/default/files/estudios_informes_y_estadisticas/'
    '20250911_Estudio_CONSUMO_y_GASTO_ENERGETICO_HOGARES_espanoles.pdf'
)
BASE_PERSONAS = {1: 1944, 2: 2655, 3: 2926, 4: 3187, 5: 3473}
# Percentiles 25 y 75 de la tabla 5.52 del IDAE. Sirven para orientar la
# comparación del consumo no térmico; no son límites oficiales de eficiencia.
REFERENCIA_BAJO_ALTO = {
    1: (1137, 2436), 2: (1574, 3286), 3: (1784, 3612),
    4: (1985, 3932), 5: (1947, 4312),
}
PERFILES = {
    'diurno': 'Durante el día', 'nocturno': 'Al volver del trabajo',
    'turnos': 'Por turnos', 'teletrabajo': 'Teletrabajo',
}
USOS = {'ocasional', 'habitual'}
MODELO_HOGAR = 'hogar_idae_climatizacion_ocupacion_v2'


def estimar_consumo_hogar(config):
    """E = P × horas/día × días/año para los equipos equivalentes declarados."""
    personas = int(config.get('personas', 2))
    if personas not in BASE_PERSONAS:
        raise ValueError('Elige entre una y cinco o más personas.')
    perfil = config.get('perfil', 'diurno')
    if perfil not in PERFILES:
        raise ValueError('Perfil de hogar no válido.')
    uso_aire = config.get('uso_aire', 'ocasional')
    uso_calor = config.get('uso_calefaccion', 'ocasional')
    if uso_aire not in USOS or uso_calor not in USOS:
        raise ValueError('Elige uso ocasional o habitual.')
    calefaccion = config.get('calefaccion', 'ninguna')
    if calefaccion not in ('ninguna', 'radiadores'):
        raise ValueError('Tipo de calefacción no válido.')
    aire = bool(config.get('aire_acondicionado', False))
    extra_aire = (1 * 3 * 60 if uso_aire == 'ocasional' else 1 * 6 * 90) if aire else 0
    calor_termico = 4 * 4 * 90 if uso_calor == 'ocasional' else 4 * 8 * 120
    extra_calor = calor_termico if calefaccion == 'radiadores' else 0
    # Escenario simplificado solicitado: las referencias de equipo son para
    # dos ocupantes y varían proporcionalmente con personas/2. Este factor
    # NO procede del IDAE ni describe un cálculo térmico de la vivienda.
    factor_ocupacion = personas / 2
    extra_aire = round(extra_aire * factor_ocupacion, 2)
    extra_calor = round(extra_calor * factor_ocupacion, 2)
    ajustes = dict(personas=personas, perfil=perfil, aire_acondicionado=aire,
                   uso_aire=uso_aire, calefaccion=calefaccion, uso_calefaccion=uso_calor)
    return {
        'modelo': MODELO_HOGAR, 'configuracion': ajustes,
        'factor_ocupacion_climatizacion': factor_ocupacion,
        'base_kwh': BASE_PERSONAS[personas], 'aire_kwh': extra_aire,
        'calefaccion_kwh': extra_calor,
        'consumo_anual_kwh': round(BASE_PERSONAS[personas] + extra_aire + extra_calor, 2),
        'fuente': FUENTE_IDAE,
        'supuestos': 'Base IDAE, tabla 5.52. Climatización: hipótesis de equipos para dos ocupantes, escalada por personas/2; no es un coeficiente IDAE. Sin ACS eléctrica ni coche eléctrico.',
    }


def distribuir_estimacion_hogar(serie_base, estimacion, anio=2026):
    """Añade frío en junio-septiembre y calor en invierno, sin duplicar la base.

    Conserva dentro de cada mes el hábito horario del perfil seleccionado. El
    reparto estacional es una hipótesis simplificada para España, no un estudio
    térmico de la vivienda ni una curva medida de sus equipos.
    """
    esperadas = (366 if calendar.isleap(anio) else 365) * 24
    if len(serie_base) != esperadas or fsum(serie_base) <= 0:
        raise ValueError('La estimación requiere un año horario completo.')
    escala = estimacion['base_kwh'] / fsum(serie_base)
    serie = [float(v) * escala for v in serie_base]
    inicio = datetime(anio, 1, 1)
    indices = {mes: [] for mes in range(1, 13)}
    for indice in range(esperadas):
        indices[(inicio + timedelta(hours=indice)).month].append(indice)
    for energia, pesos in [
        (estimacion['aire_kwh'], {6: .2, 7: .3, 8: .3, 9: .2}),
        (estimacion['calefaccion_kwh'], {1: .28, 2: .22, 3: .12, 11: .12, 12: .26}),
    ]:
        for mes, peso in pesos.items():
            total_mes = fsum(serie_base[i] for i in indices[mes])
            for i in indices[mes]:
                serie[i] += energia * peso * serie_base[i] / total_mes
    # Redondeo de céntimas del total anual, sin perder energía al distribuir.
    correccion = estimacion['consumo_anual_kwh'] / fsum(serie)
    return [v * correccion for v in serie]


def guardar_estimacion_hogar(datos, estimacion):
    """Aplica el total del hogar al pulsar Guardar e invalida lo que depende de él."""
    consumo = datos.setdefault('consumo', {})
    consumo.update({
        'consumo_anual_kwh': estimacion['consumo_anual_kwh'],
        'consumo_diario_medio_kwh': estimacion['consumo_anual_kwh'] / 365,
        'origen_dato': 'estimado', 'estimacion_hogar': estimacion,
        'perfil_horario': None,
    })
    for clave in ('nombre_factura', 'ruta_factura', 'numero_registros', 'fecha_inicial',
                  'fecha_final', 'dias_periodo', 'es_periodo_anual'):
        consumo[clave] = None
    datos.setdefault('dimensionado', {}).update(completado=False, confirmado=False)
    datos['bateria'] = {'tipo_perfil': estimacion['configuracion']['perfil'], 'completado': False}
    datos['balance_economico'] = {}
