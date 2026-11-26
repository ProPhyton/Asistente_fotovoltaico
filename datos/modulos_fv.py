# CATÁLOGO DE MÓDULOS FOTOVOLTAICOS
# Agrupa dimensiones, potencia y parámetros eléctricos/térmicos de cada modelo.
# Las funciones de consulta entregan esos datos a las pantallas y al motor de dimensionado.

# ==============================================================
# BASE DE DATOS DE MÓDULOS FOTOVOLTAICOS
#
# Datos obtenidos de fichas técnicas oficiales de Canadian Solar.
#
# Los datos eléctricos se indican en condiciones STC:
# - Irradiancia: 1000 W/m²
# - Temperatura de célula: 25 °C
# - Espectro: AM 1.5
#
# Los coeficientes de temperatura están expresados en % / °C.
# ==============================================================


MODULOS_FV = [

    # ==========================================================
    # 1. CANADIAN SOLAR KUPOWER - 300 W
    # ==========================================================

    {
        "id": "CS3K-300P",

        "fabricante": "Canadian Solar",

        "familia": "KuPower",

        "modelo": "CS3K-300P",

        "potencia_w": 300,

        "tecnologia": "Policristalino",

        "bifacial": False,


        # ------------------------------------------------------
        # DATOS ELÉCTRICOS STC
        # ------------------------------------------------------

        "vmpp_v": 32.7,

        "impp_a": 9.18,

        "voc_v": 39.3,

        "isc_a": 9.65,

        "eficiencia_pct": 18.1,


        # ------------------------------------------------------
        # COEFICIENTES DE TEMPERATURA
        # % / °C
        # ------------------------------------------------------

        "coef_temp_pmax": -0.36,

        "coef_temp_voc": -0.28,

        "coef_temp_isc": 0.05,


        # ------------------------------------------------------
        # NMOT
        # ------------------------------------------------------

        "nmot_c": 42,

        "nmot_tolerancia_c": 3,


        # ------------------------------------------------------
        # COMPATIBILIDAD CON EL ANÁLISIS TÉRMICO ACTUAL
        #
        # Más adelante podemos modificar el análisis térmico
        # para utilizar directamente "nmot_c".
        # ------------------------------------------------------

        "noct_c": 42,


        # ------------------------------------------------------
        # DIMENSIONES
        # ------------------------------------------------------

        "alto_m": 1.675,

        "ancho_m": 0.992,

        "espesor_m": 0.035,

        "peso_kg": 18.5,
    },


    # ==========================================================
    # 2. CANADIAN SOLAR HiDM - 400 W
    # ==========================================================

    {
        "id": "CS1U-400MS",

        "fabricante": "Canadian Solar",

        "familia": "HiDM",

        "modelo": "CS1U-400MS",

        "potencia_w": 400,

        "tecnologia": "Mono PERC",

        "bifacial": False,


        # ------------------------------------------------------
        # DATOS ELÉCTRICOS STC
        # ------------------------------------------------------

        "vmpp_v": 44.1,

        "impp_a": 9.08,

        "voc_v": 53.4,

        "isc_a": 9.60,

        "eficiencia_pct": 19.4,


        # ------------------------------------------------------
        # COEFICIENTES DE TEMPERATURA
        # % / °C
        # ------------------------------------------------------

        "coef_temp_pmax": -0.37,

        "coef_temp_voc": -0.29,

        "coef_temp_isc": 0.05,


        # ------------------------------------------------------
        # NMOT
        # ------------------------------------------------------

        "nmot_c": 43,

        "nmot_tolerancia_c": 3,


        # ------------------------------------------------------
        # COMPATIBILIDAD
        # ------------------------------------------------------

        "noct_c": 43,


        # ------------------------------------------------------
        # DIMENSIONES
        # ------------------------------------------------------

        "alto_m": 2.078,

        "ancho_m": 0.992,

        "espesor_m": 0.035,

        "peso_kg": 23.4,
    },


    # ==========================================================
    # 3. CANADIAN SOLAR HiKu5 MONO PERC - 500 W
    # ==========================================================

    {
        "id": "CS3Y-500MS",

        "fabricante": "Canadian Solar",

        "familia": "HiKu5",

        "modelo": "CS3Y-500MS",

        "potencia_w": 500,

        "tecnologia": "Mono PERC",

        "bifacial": False,


        # ------------------------------------------------------
        # DATOS ELÉCTRICOS STC
        # ------------------------------------------------------

        "vmpp_v": 45.0,

        "impp_a": 11.12,

        "voc_v": 53.7,

        "isc_a": 11.77,

        "eficiencia_pct": 21.2,


        # ------------------------------------------------------
        # COEFICIENTES DE TEMPERATURA
        # % / °C
        # ------------------------------------------------------

        "coef_temp_pmax": -0.34,

        "coef_temp_voc": -0.26,

        "coef_temp_isc": 0.05,


        # ------------------------------------------------------
        # NMOT
        # ------------------------------------------------------

        "nmot_c": 42,

        "nmot_tolerancia_c": 3,


        # ------------------------------------------------------
        # COMPATIBILIDAD
        # ------------------------------------------------------

        "noct_c": 42,


        # ------------------------------------------------------
        # DIMENSIONES
        # ------------------------------------------------------

        "alto_m": 2.252,

        "ancho_m": 1.048,

        "espesor_m": 0.035,

        "peso_kg": 25.7,
    },


    # ==========================================================
    # 4. CANADIAN SOLAR TOPHiKu6 - 600 W
    # ==========================================================

    {
        "id": "CS6W-600T",

        "fabricante": "Canadian Solar",

        "familia": "TOPHiKu6",

        "modelo": "CS6W-600T",

        "potencia_w": 600,

        "tecnologia": "N-Type TOPCon",

        "bifacial": False,


        # ------------------------------------------------------
        # DATOS ELÉCTRICOS STC
        # ------------------------------------------------------

        "vmpp_v": 43.9,

        "impp_a": 13.68,

        "voc_v": 53.0,

        "isc_a": 14.18,

        "eficiencia_pct": 23.2,


        # ------------------------------------------------------
        # COEFICIENTES DE TEMPERATURA
        # % / °C
        # ------------------------------------------------------

        "coef_temp_pmax": -0.29,

        "coef_temp_voc": -0.25,

        "coef_temp_isc": 0.05,


        # ------------------------------------------------------
        # NMOT
        # ------------------------------------------------------

        "nmot_c": 41,

        "nmot_tolerancia_c": 3,


        # ------------------------------------------------------
        # COMPATIBILIDAD
        # ------------------------------------------------------

        "noct_c": 41,


        # ------------------------------------------------------
        # DIMENSIONES
        # ------------------------------------------------------

        "alto_m": 2.278,

        "ancho_m": 1.134,

        "espesor_m": 0.030,

        "peso_kg": 27.6,
    },
]


# ==============================================================
# OBTENER TODOS LOS MÓDULOS
# ==============================================================

def obtener_modulos():
    """
    Devuelve una copia superficial de la lista de módulos
    fotovoltaicos disponibles.
    """

    return MODULOS_FV.copy()


# ==============================================================
# OBTENER MÓDULO POR ID
# ==============================================================

def obtener_modulo_por_id(
    id_modulo,
):
    """
    Busca un módulo fotovoltaico por su identificador.

    Devuelve:
        dict: módulo encontrado.

    Si no existe:
        None
    """

    for modulo in MODULOS_FV:

        if modulo["id"] == id_modulo:

            return modulo

    return None


# ==============================================================
# CALCULAR ÁREA DE UN MÓDULO
# ==============================================================

def calcular_area_modulo(
    modulo,
):
    """
    Calcula el área frontal del módulo en metros cuadrados.
    """

    return (
        modulo["alto_m"]
        * modulo["ancho_m"]
    )


# ==============================================================
# CALCULAR POTENCIA TOTAL DE UNA INSTALACIÓN
# ==============================================================

def calcular_potencia_instalacion_kwp(
    modulo,
    numero_paneles,
):
    """
    Calcula la potencia pico total de una instalación.

    Ejemplo:

        módulo = 400 W
        paneles = 10

        potencia = 4 kWp
    """

    return (
        modulo["potencia_w"]
        * numero_paneles
        / 1000
    )


# ==============================================================
# CALCULAR ÁREA TOTAL DE LOS PANELES
# ==============================================================

def calcular_area_total_modulos(
    modulo,
    numero_paneles,
):
    """
    Calcula el área frontal total ocupada por los paneles.

    No incluye:
    - separación entre módulos
    - obstáculos
    - márgenes
    - pasillos
    """

    return (
        calcular_area_modulo(
            modulo
        )
        * numero_paneles
    )


# ==============================================================
# CALCULAR PESO TOTAL
# ==============================================================

def calcular_peso_total(
    modulo,
    numero_paneles,
):
    """
    Calcula el peso total de los módulos instalados.

    No incluye estructura, inversor, cableado ni otros equipos.
    """

    return (
        modulo["peso_kg"]
        * numero_paneles
    )


# ==============================================================
# CALCULAR PRODUCCIÓN TEÓRICA ANUAL
# ==============================================================

def calcular_produccion_anual(
    modulo,
    numero_paneles,
    produccion_especifica_kwh_kwp,
):
    """
    Calcula la producción anual utilizando el rendimiento
    específico obtenido previamente mediante PVGIS.

    produccion_anual =
        potencia_instalada_kwp
        ×
        produccion_especifica_kwh_kwp
    """

    potencia_kwp = (
        calcular_potencia_instalacion_kwp(
            modulo,
            numero_paneles,
        )
    )


    return (
        potencia_kwp
        * produccion_especifica_kwh_kwp
    )


# ==============================================================
# DATOS TÉRMICOS DEL MÓDULO
# ==============================================================

def obtener_datos_termicos(
    modulo,
):
    """
    Devuelve los parámetros necesarios para el análisis térmico.
    """

    return {

        "nmot_c":
            modulo.get(
                "nmot_c"
            ),

        "nmot_tolerancia_c":
            modulo.get(
                "nmot_tolerancia_c"
            ),

        "coef_temp_pmax":
            modulo.get(
                "coef_temp_pmax"
            ),

        "coef_temp_voc":
            modulo.get(
                "coef_temp_voc"
            ),

        "coef_temp_isc":
            modulo.get(
                "coef_temp_isc"
            ),
    }


# ==============================================================
# DATOS ELÉCTRICOS DEL MÓDULO
# ==============================================================

def obtener_datos_electricos(
    modulo,
):
    """
    Devuelve los principales parámetros eléctricos STC.
    """

    return {

        "potencia_w":
            modulo.get(
                "potencia_w"
            ),

        "vmpp_v":
            modulo.get(
                "vmpp_v"
            ),

        "impp_a":
            modulo.get(
                "impp_a"
            ),

        "voc_v":
            modulo.get(
                "voc_v"
            ),

        "isc_a":
            modulo.get(
                "isc_a"
            ),

        "eficiencia_pct":
            modulo.get(
                "eficiencia_pct"
            ),
    }


# ==============================================================
# DATOS FÍSICOS DEL MÓDULO
# ==============================================================

def obtener_datos_fisicos(
    modulo,
):
    """
    Devuelve dimensiones, área y peso del módulo.
    """

    return {

        "alto_m":
            modulo.get(
                "alto_m"
            ),

        "ancho_m":
            modulo.get(
                "ancho_m"
            ),

        "espesor_m":
            modulo.get(
                "espesor_m"
            ),

        "area_m2":
            calcular_area_modulo(
                modulo
            ),

        "peso_kg":
            modulo.get(
                "peso_kg"
            ),
    }
