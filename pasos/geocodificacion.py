# BÚSQUEDA DE DIRECCIONES Y COORDENADAS
# Consulta Nominatim y adapta la respuesta a los campos de ubicación del asistente.

import requests


# ==============================================================
# GEOCODIFICACIÓN CON NOMINATIM
# ==============================================================

CABECERAS = {
    "User-Agent": "TFG-Asistente-Fotovoltaico/1.0"
}


# ==============================================================
# CAMPOS DE CALLE
# ==============================================================

_CAMPOS_CALLE = [
    "road",
    "pedestrian",
    "footway",
    "cycleway",
    "path",
    "residential",
    "square",
    "neighbourhood",
    "suburb",
    "village",
    "town",
    "city_district",
    "city",
]


def _construir_calle(direccion):
    """
    Construye una dirección corta a partir de los datos
    proporcionados por Nominatim.

    Ejemplo:
        Calle Los Acebedos, 17
    """

    if not direccion:
        return None

    calle = None

    for campo in _CAMPOS_CALLE:

        valor = direccion.get(campo)

        if valor:
            calle = valor
            break

    if not calle:
        return None

    numero = direccion.get("house_number")

    if numero:
        return f"{calle}, {numero}"

    return calle


# ==============================================================
# COMPROBAR QUE EL RESULTADO PERTENECE A ESPAÑA
# ==============================================================

def _es_espana(direccion):
    """
    Comprueba si el resultado de Nominatim pertenece a España.

    Nominatim devuelve normalmente:
        country = España
        country_code = es
    """

    if not direccion:
        return False

    codigo_pais = (
        direccion.get("country_code") or ""
    ).lower()

    nombre_pais = (
        direccion.get("country") or ""
    ).lower()

    return (
        codigo_pais == "es"
        or nombre_pais == "españa"
        or nombre_pais == "spain"
    )


# ==============================================================
# BUSCAR COORDENADAS
# ==============================================================

def buscar_coordenadas(texto):
    """
    Busca una ubicación en España utilizando Nominatim.

    El usuario puede introducir:

        Madrid
        Santander
        Cáceres
        Barcelona
        Calle Mayor 10, Madrid
        Plaza del Ayuntamiento, Valencia

    Devuelve:

        (latitud, longitud, direccion)

    o None si no encuentra una ubicación válida en España.
    """

    texto = (texto or "").strip()

    if not texto:
        return None

    # ----------------------------------------------------------
    # Parámetros de búsqueda
    # ----------------------------------------------------------

    parametros = {
        "q": texto,
        "format": "json",
        "limit": 5,
        "addressdetails": 1,

        # Limitar la búsqueda a España
        "countrycodes": "es",
    }

    try:

        respuesta = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params=parametros,
            headers=CABECERAS,
            timeout=10,
        )

        if respuesta.status_code != 200:
            print(
                "Nominatim devolvió el código:",
                respuesta.status_code
            )
            return None

        resultados = respuesta.json()

        if not resultados:
            return None

        # ------------------------------------------------------
        # Buscar el primer resultado que realmente sea España
        # ------------------------------------------------------

        for resultado in resultados:

            direccion_datos = resultado.get("address", {})

            if not _es_espana(direccion_datos):
                continue

            try:

                latitud = float(resultado["lat"])
                longitud = float(resultado["lon"])

            except (KeyError, ValueError):
                continue

            calle = _construir_calle(direccion_datos)

            direccion = (
                calle
                or resultado.get("display_name")
                or texto
            )

            return (
                latitud,
                longitud,
                direccion,
            )

        # Ningún resultado válido de España
        return None

    except requests.exceptions.RequestException as error:

        print(
            "Error buscando dirección:",
            error
        )

        return None

    except ValueError as error:

        print(
            "Respuesta inesperada de Nominatim:",
            error
        )

        return None


# ==============================================================
# OBTENER DIRECCIÓN A PARTIR DE COORDENADAS
# ==============================================================

def obtener_direccion(latitud, longitud):
    """
    Geocodificación inversa.

    Recibe:

        latitud
        longitud

    y devuelve la calle situada en ese punto.
    """

    parametros = {
        "lat": latitud,
        "lon": longitud,
        "format": "json",
        "addressdetails": 1,
        "zoom": 18,
    }

    try:

        respuesta = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params=parametros,
            headers=CABECERAS,
            timeout=10,
        )

        if respuesta.status_code != 200:
            print(
                "Nominatim devolvió el código:",
                respuesta.status_code
            )
            return None

        resultado = respuesta.json()

        direccion_datos = resultado.get(
            "address",
            {}
        )

        calle = _construir_calle(
            direccion_datos
        )

        return (
            calle
            or resultado.get("display_name")
            or None
        )

    except requests.exceptions.RequestException as error:

        print(
            "Error obteniendo dirección:",
            error
        )

        return None

    except ValueError as error:

        print(
            "Respuesta inesperada de Nominatim:",
            error
        )

        return None
