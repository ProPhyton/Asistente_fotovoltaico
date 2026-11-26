# CÁLCULO TÉRMICO DEL MÓDULO
# Estima la temperatura de célula y corrige los valores eléctricos respecto a las condiciones STC.
# Los coeficientes del catálogo permiten estudiar cómo cambian potencia, tensión y corriente.

# ==============================================================
# ANÁLISIS TÉRMICO DE MÓDULOS FOTOVOLTAICOS
# ==============================================================


# ==============================================================
# TEMPERATURA DE CÉLULA
#
# Fórmula:
#
# Tcell = Tair + G * (NOCT - 20) / 800
#
# ==============================================================

# Aproximación NOCT: T_célula = T_ambiente + irradiancia × (NOCT − 20) / 800.
def calcular_temperatura_celda(
    temperatura_ambiente,
    irradiancia,
    noct,
):

    temperatura_celda = (
        temperatura_ambiente
        + irradiancia
        * (
            noct - 20
        )
        / 800
    )

    return temperatura_celda


# ==============================================================
# PMAX CORREGIDA POR TEMPERATURA
# ==============================================================

# Corrige la potencia STC con el coeficiente porcentual del módulo y la diferencia respecto a 25 °C.
def calcular_pmax_temperatura(
    pmax_stc,
    coef_pmax,
    temperatura_celda,
):

    pmax = (
        pmax_stc
        * (
            1
            + (
                coef_pmax
                / 100
            )
            * (
                temperatura_celda
                - 25
            )
        )
    )

    return pmax


# ==============================================================
# VOC CORREGIDA POR TEMPERATURA
# ==============================================================

# Corrige la tensión en circuito abierto; es relevante para comprobar los límites de tensión en frío.
def calcular_voc_temperatura(
    voc_stc,
    coef_voc,
    temperatura_celda,
):

    voc = (
        voc_stc
        * (
            1
            + (
                coef_voc
                / 100
            )
            * (
                temperatura_celda
                - 25
            )
        )
    )

    return voc


# ==============================================================
# ISC CORREGIDA POR TEMPERATURA
# ==============================================================

# Corrige la corriente de cortocircuito con el coeficiente térmico del módulo.
def calcular_isc_temperatura(
    isc_stc,
    coef_isc,
    temperatura_celda,
):

    isc = (
        isc_stc
        * (
            1
            + (
                coef_isc
                / 100
            )
            * (
                temperatura_celda
                - 25
            )
        )
    )

    return isc


# ==============================================================
# RESULTADOS ENTRE DOS TEMPERATURAS
# ==============================================================

def calcular_resultados_termicos(
    modulo,
    temperatura_minima,
    temperatura_maxima,
):

    # ----------------------------------------------------------
    # DATOS DEL PANEL
    # ----------------------------------------------------------

    pmax_stc = modulo[
        "potencia_w"
    ]

    voc_stc = modulo[
        "voc_v"
    ]

    isc_stc = modulo[
        "isc_a"
    ]

    coef_pmax = modulo[
        "coef_temp_pmax"
    ]

    coef_voc = modulo[
        "coef_temp_voc"
    ]

    coef_isc = modulo[
        "coef_temp_isc"
    ]


    # ==========================================================
    # CONDICIÓN FRÍA
    # ==============================================================

    pmax_frio = (
        calcular_pmax_temperatura(
            pmax_stc,
            coef_pmax,
            temperatura_minima,
        )
    )

    voc_frio = (
        calcular_voc_temperatura(
            voc_stc,
            coef_voc,
            temperatura_minima,
        )
    )

    isc_frio = (
        calcular_isc_temperatura(
            isc_stc,
            coef_isc,
            temperatura_minima,
        )
    )


    # ==========================================================
    # CONDICIÓN CALIENTE
    # ==============================================================

    pmax_calor = (
        calcular_pmax_temperatura(
            pmax_stc,
            coef_pmax,
            temperatura_maxima,
        )
    )

    voc_calor = (
        calcular_voc_temperatura(
            voc_stc,
            coef_voc,
            temperatura_maxima,
        )
    )

    isc_calor = (
        calcular_isc_temperatura(
            isc_stc,
            coef_isc,
            temperatura_maxima,
        )
    )


    # ==========================================================
    # DEVOLVER RESULTADOS
    # ==============================================================

    return {

        "temperatura_minima_c":
            temperatura_minima,

        "temperatura_maxima_c":
            temperatura_maxima,

        "pmax_frio_w":
            pmax_frio,

        "pmax_calor_w":
            pmax_calor,

        "voc_frio_v":
            voc_frio,

        "voc_calor_v":
            voc_calor,

        "isc_frio_a":
            isc_frio,

        "isc_calor_a":
            isc_calor,
    }


# ==============================================================
# MODO ESTÁNDAR FIJO
# ==============================================================

def analizar_modo_fijo(
    modulo,
):

    # ----------------------------------------------------------
    # ENVOLVENTE DEL EJERCICIO
    # ----------------------------------------------------------

    temperatura_minima = -10

    temperatura_maxima = 70

    # ----------------------------------------------------------
    # CALCULAR
    # ----------------------------------------------------------

    return calcular_resultados_termicos(
        modulo,
        temperatura_minima,
        temperatura_maxima,
    )


# ==============================================================
# ANALIZAR HISTÓRICO METEOROLÓGICO
# ==============================================================

def analizar_historico(
    datos_meteo,
    modulo,
):

    # ----------------------------------------------------------
    # COMPROBAR RESPUESTA
    # ----------------------------------------------------------

    if datos_meteo is None:

        return None


    # ----------------------------------------------------------
    # BLOQUE HORARIO
    # ----------------------------------------------------------

    hourly = datos_meteo.get(
        "hourly",
        {},
    )


    # ----------------------------------------------------------
    # TEMPERATURAS
    # ----------------------------------------------------------

    temperaturas = hourly.get(
        "temperature_2m",
        [],
    )


    # ----------------------------------------------------------
    # IRRADIANCIA SOBRE EL PANEL
    # ----------------------------------------------------------

    irradiancias = hourly.get(
        "global_tilted_irradiance",
        [],
    )


    # ----------------------------------------------------------
    # COMPROBAR DATOS
    # ----------------------------------------------------------

    if (
        not temperaturas
        or not irradiancias
    ):

        return None


    # ==========================================================
    # NOCT / NMOT DEL PANEL
    # ==============================================================

    noct = modulo.get(
        "noct_c",
        45,
    )


    # ==========================================================
    # TEMPERATURAS DE CÉLULA
    # ==============================================================

    temperaturas_celda = []


    # ==========================================================
    # RECORRER HORA A HORA
    # ==============================================================

    for temperatura, irradiancia in zip(
        temperaturas,
        irradiancias,
    ):

        # ------------------------------------------------------
        # IGNORAR DATOS VACÍOS
        # ------------------------------------------------------

        if (
            temperatura is None
            or irradiancia is None
        ):

            continue


        # ------------------------------------------------------
        # EVITAR IRRADIANCIA NEGATIVA
        # ------------------------------------------------------

        irradiancia = max(
            0,
            irradiancia,
        )


        # ------------------------------------------------------
        # CALCULAR TEMPERATURA DE CÉLULA
        # ------------------------------------------------------

        temperatura_celda = (
            calcular_temperatura_celda(
                temperatura_ambiente=
                    temperatura,

                irradiancia=
                    irradiancia,

                noct=
                    noct,
            )
        )


        temperaturas_celda.append(
            temperatura_celda
        )


    # ==========================================================
    # COMPROBAR RESULTADOS
    # ==============================================================

    if not temperaturas_celda:

        return None


    # ==========================================================
    # TEMPERATURA DE CÉLULA MÍNIMA Y MÁXIMA
    # ==============================================================

    temperatura_minima_celda = min(
        temperaturas_celda
    )

    temperatura_maxima_celda = max(
        temperaturas_celda
    )


    # ==========================================================
    # TEMPERATURA AMBIENTE
    # ==============================================================

    temperaturas_validas = [

        temperatura

        for temperatura in temperaturas

        if temperatura is not None
    ]


    temperatura_ambiente_minima = min(
        temperaturas_validas
    )

    temperatura_ambiente_maxima = max(
        temperaturas_validas
    )


    # ==========================================================
    # RESULTADOS ELÉCTRICOS
    # ==============================================================

    resultado = (
        calcular_resultados_termicos(

            modulo,

            temperatura_minima_celda,

            temperatura_maxima_celda,
        )
    )


    # ==========================================================
    # AÑADIR DATOS METEOROLÓGICOS
    # ==============================================================

    resultado[
        "temperatura_ambiente_minima_c"
    ] = temperatura_ambiente_minima

    resultado[
        "temperatura_ambiente_maxima_c"
    ] = temperatura_ambiente_maxima


    resultado[
        "noct_c"
    ] = noct


    # ==========================================================
    # DEVOLVER
    # ==============================================================

    return resultado
