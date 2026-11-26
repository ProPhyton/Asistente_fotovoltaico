# ACCESO A DATOS METEOROLÓGICOS
# Solicita el histórico meteorológico que después se utiliza en el análisis térmico.

import requests


# ==============================================================
# CONFIGURACIÓN DE OPEN-METEO
# ==============================================================

URL_HISTORICO = (
    "https://archive-api.open-meteo.com/v1/archive"
)


# ==============================================================
# CONSULTAR DATOS HISTÓRICOS
# ==============================================================

def obtener_historico_meteorologico(
    latitud,
    longitud,
    fecha_inicio,
    fecha_fin,
    inclinacion=30,
    azimut=0,
):

    parametros = {

        "latitude": latitud,

        "longitude": longitud,

        "start_date": fecha_inicio,

        "end_date": fecha_fin,

        # ------------------------------------------------------
        # VARIABLES HORARIAS
        # ------------------------------------------------------

        "hourly": (
            "temperature_2m,"
            "global_tilted_irradiance"
        ),

        # ------------------------------------------------------
        # ORIENTACIÓN DEL PANEL
        # ------------------------------------------------------

        "tilt": inclinacion,

        # Open-Meteo:
        #
        # 0   = Sur
        # -90 = Este
        # 90  = Oeste
        # 180 = Norte
        "azimuth": azimut,

        # ------------------------------------------------------
        # HORA LOCAL
        # ------------------------------------------------------

        "timezone": "auto",
    }

    try:

        respuesta = requests.get(
            URL_HISTORICO,
            params=parametros,
            timeout=60,
        )

        # ------------------------------------------------------
        # ERROR HTTP
        # ------------------------------------------------------

        if respuesta.status_code != 200:

            print(
                "Error Open-Meteo:",
                respuesta.status_code,
            )

            print(
                respuesta.text
            )

            return None

        # ------------------------------------------------------
        # RESPUESTA CORRECTA
        # ------------------------------------------------------

        return respuesta.json()

    except requests.exceptions.RequestException as error:

        print(
            "Error conectando con Open-Meteo:",
            error,
        )

        return None
