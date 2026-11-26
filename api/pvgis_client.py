# ACCESO A PVGIS
# Realiza la petición externa de recurso solar y producción fotovoltaica.
# Los resultados son estimaciones para los parámetros enviados, no lecturas de una instalación real.

# api/pvgis_client.py
import requests
from config import PVGIS_API_URL

HEADERS_PVGIS = {
    "User-Agent": "AutoconsumoFV-TFG/1.0 (desktop application)",
    "Accept": "application/json",
}

def consultar_pvgis_api(lat, lon, peakpower=1.0, loss=14.0, angle=35.0, aspect=0.0):
    """
    Consulta los datos oficiales de irradiancia y producción de PVGIS.
    """
    params = {
        "latitude": float(lat),
        "longitude": float(lon),
        "surface_tilt": float(angle),
        "surface_orientation": (float(aspect) + 180.0) % 360.0,
        "start_time": "2014-01-01 00:00:00",
        "end_time": "2024-12-31 23:59:59",
        "frequency": "Monthly",
        "timezone": "UTC",
        "irradiance_source": "SARAH-3",
        "photovoltaic_module": "cSi:Free standing",
        "system_efficiency": (100.0 - float(loss)) / 100.0,
        "power_model": "Huld 2011",
        "peak-power": float(peakpower),
        "analysis": "Simple",
        "groupby": "Monthly",
        "statistics": "true",
        "metadata": "true",
    }
    try:
        response = requests.get(
            PVGIS_API_URL,
            params=params,
            headers=HEADERS_PVGIS,
            timeout=60,
        )
        if response.status_code == 200:
            return {"exito": True, "datos": response.json()}
        else:
            return {"exito": False, "error": f"Error API PVGIS: HTTP {response.status_code}"}
    except Exception as e:
        return {"exito": False, "error": str(e)}
