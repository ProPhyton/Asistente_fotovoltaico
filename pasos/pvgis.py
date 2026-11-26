# PREPARACIÓN E INTERPRETACIÓN DE PVGIS
# Prepara parámetros solares y extrae los resultados necesarios para la interfaz y el dimensionado.

import calendar
import requests


# ==============================================================
# CONFIGURACIÓN PVGIS
# ==============================================================

URL_PVGIS = (
    "https://photovoltaic-geographic-information-system.ec.europa.eu/"
    "api/v6/performance/broadband"
)

TIMEOUT_PVGIS = 60

HEADERS_PVGIS = {
    "User-Agent": "AutoconsumoFV-TFG/1.0 (desktop application)",
    "Accept": "application/json",
}


# ==============================================================
# INCLINACIÓN RECOMENDADA
# ==============================================================
#
# Criterio adoptado para este TFG:
#
#     inclinación = latitud - 10°
#
# Ejemplo:
#
#     latitud = 43.46°
#
#     inclinación = 33.46°
#
# ==============================================================

def calcular_inclinacion_recomendada(
    latitud,
):
    try:

        latitud = float(
            latitud
        )

        inclinacion = (
            latitud
            - 10.0
        )

        # ------------------------------------------------------
        # LIMITAR ENTRE 0° Y 90°
        # ------------------------------------------------------

        inclinacion = max(
            0.0,
            min(
                inclinacion,
                90.0,
            ),
        )

        return round(
            inclinacion,
            2,
        )

    except (
        TypeError,
        ValueError,
    ):

        # Valor por defecto de seguridad
        return 30.0


# ==============================================================
# CONSULTAR PVGIS
# ==============================================================

def consultar_pvgis(
    latitud,
    longitud,
    potencia_kwp,
    inclinacion,
    perdidas_sistema,
    azimut,
):

    # ==========================================================
    # CONVERTIR A NÚMEROS
    # ==============================================================

    try:

        latitud = float(
            latitud
        )

        longitud = float(
            longitud
        )

        potencia_kwp = float(
            potencia_kwp
        )

        inclinacion = float(
            inclinacion
        )

        perdidas_sistema = float(
            perdidas_sistema
        )

        azimut = float(
            azimut
        )

    except (
        TypeError,
        ValueError,
    ):

        print(
            "PVGIS: parámetros numéricos no válidos."
        )

        return None


    # ==========================================================
    # VALIDAR LATITUD
    # ==============================================================

    if not (
        -90
        <= latitud
        <= 90
    ):

        print(
            "PVGIS: latitud no válida."
        )

        return None


    # ==========================================================
    # VALIDAR LONGITUD
    # ==============================================================

    if not (
        -180
        <= longitud
        <= 180
    ):

        print(
            "PVGIS: longitud no válida."
        )

        return None


    # ==========================================================
    # VALIDAR POTENCIA
    # ==============================================================

    if potencia_kwp <= 0:

        print(
            "PVGIS: la potencia debe ser mayor que 0 kWp."
        )

        return None


    # ==========================================================
    # VALIDAR INCLINACIÓN
    # ==============================================================

    if not (
        0
        <= inclinacion
        <= 90
    ):

        print(
            "PVGIS: la inclinación debe estar "
            "entre 0° y 90°."
        )

        return None


    # ==========================================================
    # VALIDAR AZIMUT
    # ==============================================================

    if not (
        -180
        <= azimut
        <= 180
    ):

        print(
            "PVGIS: el azimut debe estar "
            "entre -180° y 180°."
        )

        return None


    # ==========================================================
    # VALIDAR PÉRDIDAS
    # ==============================================================

    if not (
        0
        <= perdidas_sistema
        < 100
    ):

        print(
            "PVGIS: las pérdidas deben estar "
            "entre 0 y 100 %."
        )

        return None


    # ==========================================================
    # PARÁMETROS DE LA API PVGIS
    # ==============================================================

    # PVGIS v6 usa orientación de brújula: 0° norte, 90° este,
    # 180° sur y 270° oeste. El control de la aplicación conserva
    # la convención v5 (0° sur, +90° oeste).
    orientacion_v6 = (azimut + 180.0) % 360.0
    eficiencia_sistema = (100.0 - perdidas_sistema) / 100.0
    parametros = {
        "latitude": latitud,
        "longitude": longitud,
        "surface_tilt": inclinacion,
        "surface_orientation": orientacion_v6,
        "start_time": "2014-01-01 00:00:00",
        "end_time": "2024-12-31 23:59:59",
        "frequency": "Monthly",
        "timezone": "UTC",
        "irradiance_source": "SARAH-3",
        # Mantiene el mismo modelo predeterminado que PVGIS web: al usar
        # el modelo 2025 la estimación difería aunque los demás parámetros
        # fueran idénticos.
        "photovoltaic_module": "cSi:Free standing",
        "system_efficiency": eficiencia_sistema,
        "power_model": "Huld 2011",
        "peak-power": potencia_kwp,
        "analysis": "Simple",
        "groupby": "Monthly",
        "statistics": "true",
        "metadata": "true",
    }


    # ==========================================================
    # REALIZAR CONSULTA
    # ==============================================================

    try:

        respuesta = requests.get(
            URL_PVGIS,
            params=parametros,
            headers=HEADERS_PVGIS,
            timeout=TIMEOUT_PVGIS,
        )

        # ------------------------------------------------------
        # COMPROBAR ESTADO HTTP
        # ------------------------------------------------------

        respuesta.raise_for_status()


        # ------------------------------------------------------
        # DEVOLVER JSON COMPLETO
        # ------------------------------------------------------

        datos = respuesta.json()
        rendimiento = datos.get("photovoltaic_performance", {})
        estadisticas = datos.get("statistics", {})
        if not rendimiento or not estadisticas:
            raise ValueError("PVGIS v6 no devolvió el análisis mensual esperado.")

        def valor(clave, contenedor=estadisticas):
            entrada = contenedor.get(clave, {})
            if isinstance(entrada, dict):
                return entrada.get("value")
            return entrada

        energia_mensual = valor("monthly_energy_summary")
        irradiacion_mensual = valor(
            "monthly_global_inclined_irradiance_before_reflectivity_summary"
        )
        desviacion_mensual = valor(
            "monthly_energy_standard_deviation_due_to_year_to_year_variability"
        )
        energia_anual = valor("yearly_average_energy")
        irradiacion_anual = valor(
            "yearly_average_global_inclined_irradiance_before_reflectivity"
        )
        if not all(isinstance(lista, list) and len(lista) == 12 for lista in (
            energia_mensual, irradiacion_mensual, desviacion_mensual
        )):
            raise ValueError("PVGIS v6 no devolvió los 12 valores mensuales.")

        meses = []
        periodo_anios = range(2014, 2025)
        dias_periodo_medio = sum(
            366 if calendar.isleap(anio) else 365
            for anio in periodo_anios
        ) / len(periodo_anios)
        for numero_mes in range(1, 13):
            dias_medios = sum(
                calendar.monthrange(anio, numero_mes)[1]
                for anio in periodo_anios
            ) / len(periodo_anios)
            energia_mes = float(energia_mensual[numero_mes - 1])
            irradiacion_mes = float(irradiacion_mensual[numero_mes - 1])
            meses.append({
                "month": numero_mes,
                "E_d": energia_mes / dias_medios,
                "E_m": energia_mes,
                "H(i)_d": irradiacion_mes / dias_medios,
                "H(i)_m": irradiacion_mes,
                "SD_m": float(desviacion_mensual[numero_mes - 1]),
            })

        return {
            "outputs": {
                "totals": {
                    "fixed": {
                        "E_d": float(energia_anual) / dias_periodo_medio,
                        "E_m": float(energia_anual) / 12.0,
                        "E_y": float(energia_anual),
                        "H(i)_d": float(irradiacion_anual) / dias_periodo_medio,
                        "H(i)_m": float(irradiacion_anual) / 12.0,
                        "H(i)_y": float(irradiacion_anual),
                        "SD_y": float(valor("year_to_year_energy_variability") or 0.0),
                        "l_total": perdidas_sistema,
                    }
                },
                "monthly": {"fixed": meses},
            },
            "pvgis_version": 6,
            "pvgis_metadata": datos.get("metadata", {}),
        }


    # ==========================================================
    # TIMEOUT
    # ==============================================================

    except requests.exceptions.Timeout:

        print(
            "PVGIS: tiempo de espera agotado."
        )

        return None


    # ==========================================================
    # ERROR HTTP
    # ==============================================================

    except requests.exceptions.HTTPError as error:

        if getattr(respuesta, "status_code", None) == 403:
            cuerpo = (getattr(respuesta, "text", "") or "").lower()
            if "this url is blocked" in cuerpo:
                print(
                    "PVGIS: HTTP 403. El servidor ha bloqueado esta URL "
                    "para la conexión actual; los parámetros del cálculo "
                    "sí llegaron al servicio."
                )
            else:
                print(
                    "PVGIS: HTTP 403. El servidor ha rechazado la petición."
                )
        else:
            print("PVGIS: error HTTP:", error)

            # Evita imprimir respuestas HTML de mantenimiento completas.
            tipo_contenido = respuesta.headers.get("Content-Type", "")
            if "json" in tipo_contenido.lower():
                print("Respuesta PVGIS:", respuesta.text[:1000])

        return None


    # ==========================================================
    # ERROR DE CONEXIÓN
    # ==============================================================

    except requests.exceptions.ConnectionError as error:

        print(
            "PVGIS: error de conexión:",
            error,
        )

        return None


    # ==========================================================
    # ERROR GENERAL DE REQUESTS
    # ==============================================================

    except requests.exceptions.RequestException as error:

        print(
            "PVGIS: error en la petición:",
            error,
        )

        return None


    # ==========================================================
    # JSON NO VÁLIDO
    # ==============================================================

    except ValueError as error:

        print(
            "PVGIS: la respuesta no contiene "
            "un JSON válido:",
            error,
        )

        return None


# ==============================================================
# CONVERSIÓN SEGURA A NÚMERO
# ==============================================================

def _numero(
    valor,
):

    if valor is None:

        return None


    try:

        return float(
            valor
        )


    except (
        TypeError,
        ValueError,
    ):

        return None


# ==============================================================
# EXTRAER RESULTADOS DE PVGIS
# ==============================================================
#
# Esta función NO calcula:
#
# - producción específica
# - autoconsumo
# - dimensionado FV
# - baterías
#
# Únicamente traduce los campos que devuelve PVGIS.
#
# ==============================================================

def extraer_resultados_pvgis(
    respuesta,
):

    # ==========================================================
    # VALIDAR RESPUESTA
    # ==============================================================

    if not isinstance(
        respuesta,
        dict,
    ):

        return None


    try:

        # ======================================================
        # OUTPUTS
        # ==============================================================

        outputs = respuesta.get(
            "outputs",
            {},
        )


        # ======================================================
        # TOTALES DEL SISTEMA FIJO
        # ==============================================================

        totales = (

            outputs
            .get(
                "totals",
                {},
            )
            .get(
                "fixed"
            )
        )


        # ======================================================
        # RESULTADOS MENSUALES
        # ==============================================================

        meses_pvgis = (

            outputs
            .get(
                "monthly",
                {},
            )
            .get(
                "fixed",
                [],
            )
        )


        # ======================================================
        # COMPROBAR TOTALES
        # ==============================================================

        if not isinstance(
            totales,
            dict,
        ):

            print(
                "PVGIS: no existe "
                "outputs.totals.fixed."
            )

            return None


        # ======================================================
        # COMPROBAR LISTA DE MESES
        # ==============================================================

        if not isinstance(
            meses_pvgis,
            list,
        ):

            meses_pvgis = []


        # ======================================================
        # RESULTADOS MENSUALES
        # ==============================================================

        mensual = []


        for mes in meses_pvgis:

            if not isinstance(
                mes,
                dict,
            ):

                continue


            # --------------------------------------------------
            # NÚMERO DE MES
            # --------------------------------------------------

            try:

                numero_mes = int(
                    mes.get(
                        "month"
                    )
                )

            except (
                TypeError,
                ValueError,
            ):

                continue


            # --------------------------------------------------
            # GUARDAR LOS DATOS QUE DEVUELVE PVGIS
            # --------------------------------------------------

            mensual.append({

                # =================================================
                # MES
                # =================================================

                "mes":
                    numero_mes,


                # =================================================
                # PRODUCCIÓN MEDIA DIARIA
                # =================================================
                #
                # PVGIS:
                #
                #     E_d
                #
                # =================================================

                "produccion_diaria_kwh":

                    _numero(

                        mes.get(
                            "E_d"
                        )
                    ),


                # =================================================
                # PRODUCCIÓN MENSUAL
                # =================================================
                #
                # PVGIS:
                #
                #     E_m
                #
                # =================================================

                "produccion_mensual_kwh":

                    _numero(

                        mes.get(
                            "E_m"
                        )
                    ),


                # =================================================
                # IRRADIACIÓN DIARIA
                # =================================================
                #
                # PVGIS:
                #
                #     H(i)_d
                #
                # =================================================

                "irradiacion_diaria_kwh_m2":

                    _numero(

                        mes.get(
                            "H(i)_d"
                        )
                    ),


                # =================================================
                # IRRADIACIÓN MENSUAL
                # =================================================
                #
                # PVGIS:
                #
                #     H(i)_m
                #
                # =================================================

                "irradiacion_mensual_kwh_m2":

                    _numero(

                        mes.get(
                            "H(i)_m"
                        )
                    ),


                # =================================================
                # VARIABILIDAD MENSUAL
                # =================================================
                #
                # PVGIS:
                #
                #     SD_m
                #
                # =================================================

                "variabilidad_mensual_kwh":

                    _numero(

                        mes.get(
                            "SD_m"
                        )
                    ),
            })


        # ======================================================
        # RESULTADO FINAL
        # ==============================================================

        resultados = {

            # ==================================================
            # PRODUCCIÓN MEDIA DIARIA
            # ==================================================

            "produccion_diaria_kwh":

                _numero(

                    totales.get(
                        "E_d"
                    )
                ),


            # ==================================================
            # PRODUCCIÓN MENSUAL MEDIA
            # ==================================================

            "produccion_mensual_media_kwh":

                _numero(

                    totales.get(
                        "E_m"
                    )
                ),


            # ==================================================
            # PRODUCCIÓN ANUAL
            # ==================================================

            "produccion_anual_kwh":

                _numero(

                    totales.get(
                        "E_y"
                    )
                ),


            # ==================================================
            # IRRADIACIÓN DIARIA
            # ==================================================

            "irradiacion_diaria_kwh_m2":

                _numero(

                    totales.get(
                        "H(i)_d"
                    )
                ),


            # ==================================================
            # IRRADIACIÓN MENSUAL MEDIA
            # ==================================================

            "irradiacion_mensual_media_kwh_m2":

                _numero(

                    totales.get(
                        "H(i)_m"
                    )
                ),


            # ==================================================
            # IRRADIACIÓN ANUAL
            # ==================================================

            "irradiacion_anual_kwh_m2":

                _numero(

                    totales.get(
                        "H(i)_y"
                    )
                ),


            # ==================================================
            # VARIABILIDAD ANUAL
            # ==================================================

            "variabilidad_anual_kwh":

                _numero(

                    totales.get(
                        "SD_y"
                    )
                ),


            # ==================================================
            # PÉRDIDAS TOTALES
            # ==================================================

            "perdidas_totales_pct":

                _numero(

                    totales.get(
                        "l_total"
                    )
                ),


            # ==================================================
            # RESULTADOS MENSUALES
            # ==================================================

            "mensual":
                mensual,


            # ==================================================
            # COMPROBACIÓN
            # ==================================================

            "comprobacion": {

                "numero_meses":
                    len(
                        mensual
                    ),
            },
        }


        return resultados


    # ==========================================================
    # ERROR AL EXTRAER DATOS
    # ==============================================================

    except Exception as error:

        print(
            "PVGIS: error extrayendo resultados:",
            error,
        )

        return None
