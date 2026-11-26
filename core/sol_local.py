"""Luz diurna y clima de referencia para explicar el almacenamiento.

Open-Meteo aporta amanecer/ocaso y temperatura exterior. PVGIS sigue
calculando la energía: una hora de luz no equivale a una hora de plena potencia.
"""
import calendar
import math
from datetime import date, datetime, timezone, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

import requests

FUENTE_SOL = 'https://open-meteo.com/en/docs/historical-weather-api'


def _consultar_sol_open_meteo(latitud, longitud, anio):
    """Consulta un año completo, sin pedir temperaturas de fechas futuras.

    Unix + ZoneInfo conserva los cambios de horario de verano. La caché
    evita repetir la descarga al cambiar únicamente el perfil de consumo.
    """
    latitud, longitud, anio = float(latitud), float(longitud), int(anio)
    if not (math.isfinite(latitud) and math.isfinite(longitud)
            and -90 <= latitud <= 90 and -180 <= longitud <= 180):
        raise ValueError('Coordenadas no válidas para Open-Meteo.')
    if anio >= date.today().year:
        raise ValueError('Utiliza un año meteorológico completo.')
    respuesta = requests.get('https://archive-api.open-meteo.com/v1/archive', params={
        'latitude': latitud, 'longitude': longitud,
        'start_date': f'{anio}-01-01', 'end_date': f'{anio}-12-31',
        'daily': 'sunrise,sunset,temperature_2m_min,temperature_2m_max',
        'timezone': 'auto', 'timeformat': 'unixtime', 'models': 'era5_land',
    }, timeout=20)
    respuesta.raise_for_status()
    cuerpo = respuesta.json()
    zona = ZoneInfo(cuerpo['timezone'])
    diario = cuerpo.get('daily') or {}
    columnas = [diario.get(k) or [] for k in
                ('time', 'sunrise', 'sunset', 'temperature_2m_min', 'temperature_2m_max')]
    if any(len(c) != (366 if calendar.isleap(anio) else 365) for c in columnas):
        raise ValueError('Open-Meteo no devolvió el año diario completo.')
    dias = []
    for marca, salida, puesta, minima, maxima in zip(*columnas):
        fecha = datetime.fromtimestamp(marca, timezone.utc).astimezone(zona).date()
        # No se inventa amanecer en días polares ni se aceptan temperaturas nulas.
        if salida is None or puesta is None or minima is None or maxima is None:
            continue
        amanecer = datetime.fromtimestamp(salida, timezone.utc).astimezone(zona)
        ocaso = datetime.fromtimestamp(puesta, timezone.utc).astimezone(zona)
        if not all(math.isfinite(float(v)) for v in (minima, maxima)):
            continue
        dias.append({'fecha': fecha.isoformat(),
                     'salida_min': amanecer.hour * 60 + amanecer.minute,
                     'puesta_min': ocaso.hour * 60 + ocaso.minute,
                     'horas_luz': max(0., (puesta - salida) / 3600),
                     'min_c': float(minima), 'max_c': float(maxima)})
    if len(dias) != (366 if calendar.isleap(anio) else 365):
        raise ValueError('Faltan días con amanecer, ocaso o temperatura válidos para esta ubicación.')
    return {'fuente': FUENTE_SOL, 'nombre_fuente': 'Open-Meteo', 'anio': anio, 'zona': str(zona),
            'latitud': latitud, 'longitud': longitud, 'dias': dias,
            'min_c': min(d['min_c'] for d in dias),
            'max_c': max(d['max_c'] for d in dias)}


def _consultar_sol_respaldo(latitud, longitud, anio):
    """Respaldo astronómico anual. No suministra ni inventa temperaturas."""
    respuesta = requests.get('https://api.sunrise-sunset.org/v2', params={
        'lat': latitud, 'lng': longitud,
        'date_start': f'{anio}-01-01', 'date_end': f'{anio}-12-31',
    }, timeout=20)
    respuesta.raise_for_status()
    cuerpo = respuesta.json()
    dias = []
    for d in cuerpo.get('days') or []:
        if not d.get('sunrise') or not d.get('sunset'):
            continue
        salida = datetime.fromisoformat(d['sunrise'])
        puesta = datetime.fromisoformat(d['sunset'])
        dias.append({'fecha': d['date'], 'salida_min': salida.hour * 60 + salida.minute,
                     'puesta_min': puesta.hour * 60 + puesta.minute,
                     'horas_luz': (puesta.astimezone(timezone.utc) - salida.astimezone(timezone.utc)).total_seconds() / 3600})
    if len(dias) != (366 if calendar.isleap(anio) else 365):
        raise ValueError('La API de respaldo no devolvió el calendario solar completo.')
    return {'fuente': 'https://sunrise-sunset.org', 'nombre_fuente': 'Sunrise-Sunset.org',
            'anio': anio, 'zona': cuerpo['tzid'], 'latitud': float(latitud),
            'longitud': float(longitud), 'dias': dias, 'min_c': None, 'max_c': None}


@lru_cache(maxsize=32)
def consultar_sol_local(latitud, longitud, anio):
    """La segunda fuente mantiene la luz diurna disponible si falla el tiempo."""
    latitud, longitud, anio = float(latitud), float(longitud), int(anio)
    if not (-90 <= latitud <= 90 and -180 <= longitud <= 180):
        raise ValueError('Coordenadas fuera de rango.')
    if anio >= date.today().year:
        raise ValueError('Utiliza un año completo anterior al actual.')
    try:
        return _consultar_sol_open_meteo(latitud, longitud, anio)
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return _consultar_sol_respaldo(latitud, longitud, anio)


def resumir_luz_consumo(contexto, perfil, anio_perfil):
    """Clasifica consumo por luz/oscuridad sin alterar el balance de PVGIS.

    Mapea mes/día del año climático al calendario del perfil. Dentro de una
    hora se supone consumo uniforme para prorratear amanecer y atardecer.
    """
    dias = contexto['dias']
    mapa = {d['fecha'][5:]: d for d in dias}
    n = len(perfil)
    fechas = [date(int(anio_perfil), 1, 1) + timedelta(days=i)
              for i in range(366 if calendar.isleap(int(anio_perfil)) else 365)]
    if n == 8760:
        fechas = [d for d in fechas if (d.month, d.day) != (2, 29)]
    if n != len(fechas) * 24:
        raise ValueError('El perfil no tiene un calendario horario anual válido.')
    de_dia = 0.
    sin_dato = 0.
    for i, fecha in enumerate(fechas):
        solar = mapa.get(fecha.strftime('%m-%d'))
        if solar is None and fecha.month == 2 and fecha.day == 29:
            solar = mapa.get('02-28')
        for h, consumo in enumerate(perfil[i * 24:(i + 1) * 24]):
            if solar is None:
                sin_dato += consumo
                continue
            minutos = max(0, min((h + 1) * 60, solar['puesta_min'])
                          - max(h * 60, solar['salida_min']))
            de_dia += float(consumo) * minutos / 60

    def hora_media(clave):
        minutos = round(sum(d[clave] for d in dias) / len(dias))
        return f'{minutos // 60:02d}:{minutos % 60:02d}'

    return {'amanecer_medio': hora_media('salida_min'),
            'ocaso_medio': hora_media('puesta_min'),
            'horas_luz_media': sum(d['horas_luz'] for d in dias) / len(dias),
            'consumo_con_luz_kwh': de_dia,
            'consumo_sin_luz_kwh': max(0., sum(perfil) - de_dia - sin_dato),
            'consumo_sin_dato_kwh': sin_dato}
