# EXTREMOS METEOROLÓGICOS PARA EL DISEÑO
# Consulta las temperaturas históricas utilizadas como referencia para las comprobaciones térmicas.

"""Consulta extremos térmicos históricos para dimensionar strings FV."""

from datetime import date

import requests


URL_ARCHIVE_OPEN_METEO = "https://archive-api.open-meteo.com/v1/archive"


def consultar_extremos_temperatura(latitud, longitud, fecha_hasta=None):
    """Devuelve extremos diarios de aire de los últimos 30 años completos.

    ERA5-Land ofrece una serie de reanálisis homogénea. La respuesta conserva
    las fechas de los extremos y las coordenadas/elevación de la celda usada.
    """
    try:
        latitud = float(latitud)
        longitud = float(longitud)
    except (TypeError, ValueError) as error:
        raise ValueError("Faltan coordenadas válidas para consultar temperaturas.") from error

    if not (-90 <= latitud <= 90 and -180 <= longitud <= 180):
        raise ValueError("Las coordenadas están fuera de rango.")

    if fecha_hasta is None:
        # Se usan años naturales completos para que el periodo sea reproducible.
        anio_final = date.today().year - 1
    else:
        anio_final = int(str(fecha_hasta)[:4])

    anio_inicial = anio_final - 29
    fecha_inicio = f"{anio_inicial}-01-01"
    fecha_fin = f"{anio_final}-12-31"

    parametros = {
        "latitude": latitud,
        "longitude": longitud,
        "start_date": fecha_inicio,
        "end_date": fecha_fin,
        "daily": "temperature_2m_min,temperature_2m_max",
        "timezone": "auto",
        "temperature_unit": "celsius",
        "models": "era5_land",
    }

    try:
        respuesta = requests.get(
            URL_ARCHIVE_OPEN_METEO,
            params=parametros,
            timeout=45,
        )
        respuesta.raise_for_status()
        datos = respuesta.json()
    except requests.RequestException as error:
        raise RuntimeError(f"No se pudo consultar Open-Meteo: {error}") from error
    except ValueError as error:
        raise RuntimeError("Open-Meteo devolvió una respuesta que no es JSON válido.") from error

    diario = datos.get("daily") or {}
    fechas = diario.get("time") or []
    minimas = diario.get("temperature_2m_min") or []
    maximas = diario.get("temperature_2m_max") or []

    registros_min = [
        (float(valor), fechas[indice])
        for indice, valor in enumerate(minimas)
        if valor is not None and indice < len(fechas)
    ]
    registros_max = [
        (float(valor), fechas[indice])
        for indice, valor in enumerate(maximas)
        if valor is not None and indice < len(fechas)
    ]

    if not registros_min or not registros_max:
        motivo = datos.get("reason") or "No hay datos diarios completos para ese periodo."
        raise RuntimeError(f"Open-Meteo no devolvió temperaturas utilizables: {motivo}")

    minimo, fecha_minimo = min(registros_min, key=lambda registro: registro[0])
    maximo, fecha_maximo = max(registros_max, key=lambda registro: registro[0])

    return {
        "fuente": "Open-Meteo · ERA5-Land",
        "anio_inicio": anio_inicial,
        "anio_fin": anio_final,
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
        "temperatura_min_aire_c": minimo,
        "fecha_min_aire": fecha_minimo,
        "temperatura_max_aire_c": maximo,
        "fecha_max_aire": fecha_maximo,
        "latitud_celda": datos.get("latitude"),
        "longitud_celda": datos.get("longitude"),
        "elevacion_celda_m": datos.get("elevation"),
        "zona_horaria": datos.get("timezone"),
        "dias_validos_min": len(registros_min),
        "dias_validos_max": len(registros_max),
    }
