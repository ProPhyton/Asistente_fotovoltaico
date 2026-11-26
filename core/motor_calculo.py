# UTILIDADES DE LOCALIZACIÓN
# Valida coordenadas de España y obtiene información de la dirección mediante geocodificación.

import requests

def validar_coordenadas_espana(lat_val, lon_val):
    """
    Comprueba si las coordenadas son números válidos y están dentro de España.
    """
    try:
        lat = float(lat_val)
        lon = float(lon_val)
    except (ValueError, TypeError):
        return False, "Las coordenadas deben ser números válidos."

    # Límites geográficos aproximados de España (Península, Baleares y Canarias)
    if not (27.5 <= lat <= 44.0):
        return False, f"Latitud ({lat}) fuera de rango para España (esperado 27.5 a 44.0)."
    if not (-18.5 <= lon <= 4.5):
        return False, f"Longitud ({lon}) fuera de rango. Recuerda que el Oeste es negativo (-)."

    return True, "Rango geográfico correcto."

def obtener_nombre_ubicacion(lat, lon):
    """
    Obtiene la dirección exacta (municipio y provincia) usando la API gratuita de OpenStreetMap.
    """
    try:
        url = "https://nominatim.openstreetmap.org/reverse"
        params = {"lat": float(lat), "lon": float(lon), "format": "jsonv2", "zoom": 18}
        headers = {"User-Agent": "SolarSmartStudio_TFG_App/1.0"}
        
        r = requests.get(url, params=params, headers=headers, timeout=6)
        if r.status_code == 200:
            datos = r.json()
            address = datos.get("address", {})
            localidad = address.get("city") or address.get("town") or address.get("village") or address.get("municipality") or "Ubicación"
            provincia = address.get("province") or address.get("state") or ""
            
            if provincia:
                return f"{localidad} ({provincia})"
            return localidad
    except Exception:
        pass
        
    return f"Lat: {float(lat):.4f}, Lon: {float(lon):.4f}"
