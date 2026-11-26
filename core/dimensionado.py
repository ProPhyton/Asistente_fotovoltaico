# DIMENSIONADO FÍSICO Y ELÉCTRICO
# Estudia cuántos módulos caben y qué estrategias pueden realizarse con el catálogo de inversores.
# Además de comparar potencia, comprueba tensiones, corrientes y posibles conexiones por MPPT.

import math
from itertools import product

from datos.inversores import (
    obtener_inversores,
)


# ==============================================================
# CRITERIOS GENERALES
# ==============================================================

TEMPERATURA_MIN_MODULO_C = -10.0
TEMPERATURA_MAX_MODULO_C = 70.0

# Separación mínima entre módulos indicada por el manual de instalación
# Canadian Solar: 6,5 mm para permitir la dilatación térmica del marco.
SEPARACION_ENTRE_MODULOS_M = 0.0065

# Criterio de propuesta del proyecto para aproximar la potencia nominal AC
# a la potencia pico DC del generador. No es un límite del fabricante.
MARGEN_POTENCIA_INVERSOR_PCT = 10.0
FACTOR_SEGURIDAD_ISC = 1.25


# ==============================================================
# UTILIDAD
# ==============================================================

def _numero(
    valor,
    defecto=0.0,
):

    try:

        return float(
            valor
        )

    except Exception:

        return defecto


# ==============================================================
# PRODUCCIÓN DE REFERENCIA
# ==============================================================

# Rendimiento de referencia = producción anual PVGIS (kWh) / potencia consultada (kWp).
def calcular_produccion_especifica(
    produccion_anual_pvgis,
    potencia_pvgis_kwp,
):

    produccion = _numero(
        produccion_anual_pvgis
    )

    potencia = _numero(
        potencia_pvgis_kwp
    )


    if (
        produccion <= 0
        or
        potencia <= 0
    ):

        return 0.0


    return (
        produccion
        /
        potencia
    )


# ==============================================================
# PRODUCCIÓN DE UNA CONFIGURACIÓN
# ==============================================================

# Escala la producción PVGIS por la relación entre potencia elegida y potencia de referencia.
def calcular_produccion_configuracion(
    produccion_anual_pvgis,
    potencia_pvgis_kwp,
    potencia_configuracion_kwp,
):

    produccion = _numero(
        produccion_anual_pvgis
    )

    potencia_referencia = _numero(
        potencia_pvgis_kwp
    )

    potencia_configuracion = _numero(
        potencia_configuracion_kwp
    )


    if (
        produccion <= 0
        or
        potencia_referencia <= 0
        or
        potencia_configuracion <= 0
    ):

        return 0.0


    return (
        produccion
        *
        potencia_configuracion
        /
        potencia_referencia
    )


# ==============================================================
# PANELES QUE CABEN EN UNA DIMENSIÓN
# ==============================================================

def _modulos_en_dimension(
    disponible_m,
    modulo_m,
    separacion_m=SEPARACION_ENTRE_MODULOS_M,
):

    disponible = _numero(
        disponible_m
    )

    modulo = _numero(
        modulo_m
    )

    separacion = max(
        0.0,
        _numero(
            separacion_m
        ),
    )


    if (
        disponible <= 0
        or
        modulo <= 0
    ):

        return 0


    # n módulos:
    #
    # n * longitud_panel
    # +
    # (n - 1) * separación

    numero = math.floor(

        (
            disponible
            +
            separacion
        )

        /

        (
            modulo
            +
            separacion
        )
    )


    return max(
        0,
        numero,
    )


# ==============================================================
# A · CAPACIDAD FÍSICA DEL TEJADO
# ==============================================================

# Calcula la capacidad física en distintas orientaciones usando las medidas de tejado y módulo.
def calcular_capacidad_tejado(
    ancho_tejado,
    alto_tejado,
    area_tejado,
    modulo,
    separacion_m=SEPARACION_ENTRE_MODULOS_M,
):

    ancho_tejado = _numero(
        ancho_tejado
    )

    alto_tejado = _numero(
        alto_tejado
    )

    area_tejado = _numero(
        area_tejado
    )


    ancho_panel = _numero(
        modulo.get(
            "ancho_m"
        )
    )

    alto_panel = _numero(
        modulo.get(
            "alto_m"
        )
    )


    if (
        ancho_tejado <= 0
        or
        alto_tejado <= 0
        or
        ancho_panel <= 0
        or
        alto_panel <= 0
    ):

        return {

            "error":
                (
                    "No hay dimensiones válidas "
                    "del tejado o del panel."
                )
        }


    # ==========================================================
    # PANEL VERTICAL
    # ==============================================================

    vertical_columnas = (
        _modulos_en_dimension(

            ancho_tejado,

            ancho_panel,

            separacion_m,
        )
    )


    vertical_filas = (
        _modulos_en_dimension(

            alto_tejado,

            alto_panel,

            separacion_m,
        )
    )


    vertical_total = (
        vertical_columnas
        *
        vertical_filas
    )


    # ==========================================================
    # PANEL HORIZONTAL
    # ==============================================================

    horizontal_columnas = (
        _modulos_en_dimension(

            ancho_tejado,

            alto_panel,

            separacion_m,
        )
    )


    horizontal_filas = (
        _modulos_en_dimension(

            alto_tejado,

            ancho_panel,

            separacion_m,
        )
    )


    horizontal_total = (
        horizontal_columnas
        *
        horizontal_filas
    )


    # ==========================================================
    # MEJOR DISPOSICIÓN
    # ==============================================================

    if (
        vertical_total
        >=
        horizontal_total
    ):

        mejor = {

            "orientacion":
                "Vertical",

            "columnas":
                vertical_columnas,

            "filas":
                vertical_filas,

            "numero_paneles":
                vertical_total,
        }

    else:

        mejor = {

            "orientacion":
                "Horizontal",

            "columnas":
                horizontal_columnas,

            "filas":
                horizontal_filas,

            "numero_paneles":
                horizontal_total,
        }


    return {

        "error":
            None,


        "tejado": {

            "ancho_m":
                ancho_tejado,

            "alto_m":
                alto_tejado,

            "area_m2":
                area_tejado,
        },


        "separacion_m":
            separacion_m,


        "vertical": {

            "columnas":
                vertical_columnas,

            "filas":
                vertical_filas,

            "numero_paneles":
                vertical_total,
        },


        "horizontal": {

            "columnas":
                horizontal_columnas,

            "filas":
                horizontal_filas,

            "numero_paneles":
                horizontal_total,
        },


        "mejor":
            mejor,
    }


# ==============================================================
# RESULTADO DE UNA ESTRATEGIA
# ==============================================================

def _resultado_estrategia(
    numero_paneles,
    potencia_kwp,
    produccion_anual_kwh,
    consumo_anual,
    capacidad,
    modulo,
    area_tejado,
    viable_tejado,
):

    consumo = _numero(
        consumo_anual
    )

    produccion = _numero(
        produccion_anual_kwh
    )


    area_panel = (

        _numero(
            modulo.get(
                "alto_m"
            )
        )

        *

        _numero(
            modulo.get(
                "ancho_m"
            )
        )
    )


    area_ocupada = (
        numero_paneles
        *
        area_panel
    )


    if area_tejado > 0:

        ocupacion = (

            area_ocupada

            /

            area_tejado

            *

            100.0
        )

    else:

        ocupacion = 0.0


    if consumo > 0:

        cobertura = (

            produccion

            /

            consumo

            *

            100.0
        )

    else:

        cobertura = 0.0


    return {

        "numero_paneles":
            int(
                numero_paneles
            ),

        "potencia_kwp":
            float(
                potencia_kwp
            ),

        "produccion_anual_kwh":
            produccion,

        "equivalencia_anual_pct":
            cobertura,

        "excedente_kwh":
            max(
                0.0,
                produccion - consumo,
            ),

        "deficit_kwh":
            max(
                0.0,
                consumo - produccion,
            ),

        "orientacion":
            capacidad.get(
                "orientacion"
            ),

        "filas":
            capacidad.get(
                "filas"
            ),

        "columnas":
            capacidad.get(
                "columnas"
            ),

        "area_ocupada_m2":
            area_ocupada,

        "ocupacion_tejado_pct":
            ocupacion,

        "viable_tejado":
            bool(
                viable_tejado
            ),
    }


# ==============================================================
# ESTRATEGIAS
# ==============================================================

# Prepara alternativas para aprovechar el espacio o aproximarse a la demanda anual.
def calcular_estrategias_modulo(
    ancho_tejado,
    alto_tejado,
    area_tejado,
    consumo_anual,
    produccion_especifica,
    modulo,
    produccion_pvgis=None,
    potencia_pvgis=None,
    temperatura_min_c=TEMPERATURA_MIN_MODULO_C,
    temperatura_max_c=TEMPERATURA_MAX_MODULO_C,
):

    consumo_anual = _numero(
        consumo_anual
    )


    potencia_panel_kwp = (

        _numero(
            modulo.get(
                "potencia_w"
            )
        )

        /

        1000.0
    )


    if potencia_panel_kwp <= 0:

        return {

            "error":
                "La potencia del panel no es válida."
        }


    # ==========================================================
    # CAPACIDAD DEL TEJADO
    # ==============================================================

    capacidad = (
        calcular_capacidad_tejado(

            ancho_tejado=
                ancho_tejado,

            alto_tejado=
                alto_tejado,

            area_tejado=
                area_tejado,

            modulo=
                modulo,
        )
    )


    if capacidad.get(
        "error"
    ):

        return capacidad


    max_paneles = int(

        capacidad[
            "mejor"
        ][
            "numero_paneles"
        ]
    )


    if max_paneles <= 0:

        return {

            "error":
                "El panel seleccionado no cabe en el tejado."
        }


    # ==========================================================
    # PRODUCCIÓN DEL PANEL SEGÚN PVGIS
    # ==============================================================

    if (
        _numero(
            produccion_pvgis
        )
        > 0

        and

        _numero(
            potencia_pvgis
        )
        > 0
    ):

        factor_pvgis = (

            _numero(
                produccion_pvgis
            )

            /

            _numero(
                potencia_pvgis
            )
        )

    else:

        factor_pvgis = _numero(
            produccion_especifica
        )


    produccion_panel = (

        potencia_panel_kwp

        *

        factor_pvgis
    )


    if produccion_panel <= 0:

        return {

            "error":
                "No existen datos válidos de producción PVGIS."
        }


    # ==========================================================
    # MAYOR POTENCIA
    # ==============================================================

    numero_mayor, inversor_maximo_compatible = (
        buscar_maximo_paneles_compatible(
            modulo,
            max_paneles,
            temperatura_min_c=temperatura_min_c,
            temperatura_max_c=temperatura_max_c,
        )
    )

    if numero_mayor is None:
        numero_mayor = 0


    potencia_mayor = (

        numero_mayor

        *

        potencia_panel_kwp
    )


    produccion_mayor = (

        numero_mayor

        *

        produccion_panel
    )


    resultado_mayor = (
        _resultado_estrategia(

            numero_paneles=
                numero_mayor,

            potencia_kwp=
                potencia_mayor,

            produccion_anual_kwh=
                produccion_mayor,

            consumo_anual=
                consumo_anual,

            capacidad=
                capacidad[
                    "mejor"
                ],

            modulo=
                modulo,

            area_tejado=
                area_tejado,

            viable_tejado=
                True,
        )
    )

    resultado_mayor["max_paneles_tejado"] = max_paneles
    resultado_mayor["inversor_maximo_compatible"] = (
        inversor_maximo_compatible["inversor"]
        if inversor_maximo_compatible
        else None
    )
    resultado_mayor["viable_inversor"] = (
        inversor_maximo_compatible is not None
    )


    # ==========================================================
    # CUBRIR CONSUMO
    # ==============================================================

    if consumo_anual > 0:

        division_paneles = (

            consumo_anual

            /

            produccion_panel
        )


        numero_consumo = max(

            1,

            math.ceil(
                division_paneles
            ),
        )

    else:

        division_paneles = 0.0

        numero_consumo = 1


    potencia_consumo = (

        numero_consumo

        *

        potencia_panel_kwp
    )


    produccion_consumo = (

        numero_consumo

        *

        produccion_panel
    )


    viable_consumo = (

        numero_consumo

        <=

        max_paneles
    )


    resultado_consumo = (
        _resultado_estrategia(

            numero_paneles=
                numero_consumo,

            potencia_kwp=
                potencia_consumo,

            produccion_anual_kwh=
                produccion_consumo,

            consumo_anual=
                consumo_anual,

            capacidad=
                capacidad[
                    "mejor"
                ],

            modulo=
                modulo,

            area_tejado=
                area_tejado,

            viable_tejado=
                viable_consumo,
        )
    )


    return {

        "error":
            None,

        "potencia_panel_kwp":
            potencia_panel_kwp,

        "produccion_panel_kwh":
            produccion_panel,

        "division_paneles":
            division_paneles,

        "max_paneles_tejado":
            max_paneles,

        "capacidad_tejado":
            capacidad,

        "estrategia_mayor_potencia":
            resultado_mayor,

        # Se conserva el nombre para compatibilidad con main.py
        "estrategia_adecuar_consumo":
            resultado_consumo,
    }


# ==============================================================
# TEMPERATURA
# ==============================================================

def _corregir_temperatura(
    valor_stc,
    coef_pct_c,
    temperatura_c,
):

    valor = _numero(
        valor_stc
    )

    coeficiente = _numero(
        coef_pct_c
    )


    delta_t = (

        _numero(
            temperatura_c
        )

        -

        25.0
    )


    return (

        valor

        *

        (
            1.0

            +

            coeficiente
            /
            100.0
            *
            delta_t
        )
    )


# ==============================================================
# COEFICIENTE Vmpp
# ==============================================================

def _coef_vmpp(
    modulo,
):

    if (
        modulo.get(
            "coef_temp_vmpp"
        )
        is not None
    ):

        return _numero(
            modulo[
                "coef_temp_vmpp"
            ]
        )


    # Los ejercicios de clase convierten βVoc a V/°C y aplican ese mismo
    # cambio absoluto a Vmpp. Aquí los coeficientes se guardan en %/°C,
    # así que se convierte a un porcentaje equivalente referido a Vmpp.
    vmpp = _numero(modulo.get("vmpp_v"))
    voc = _numero(modulo.get("voc_v"))
    if vmpp <= 0 or voc <= 0:
        return _numero(modulo.get("coef_temp_voc"))
    return _numero(modulo.get("coef_temp_voc")) * voc / vmpp


# ==============================================================
# LÍMITES DEL STRING
# ==============================================================

# Comprueba cuántos módulos pueden conectarse en serie respetando los límites eléctricos y las temperaturas de diseño.
def calcular_limites_string(
    modulo,
    inversor,
    temperatura_min_c=TEMPERATURA_MIN_MODULO_C,
    temperatura_max_c=TEMPERATURA_MAX_MODULO_C,
):

    voc = _numero(
        modulo.get(
            "voc_v"
        )
    )

    vmpp = _numero(
        modulo.get(
            "vmpp_v"
        )
    )

    impp = _numero(
        modulo.get(
            "impp_a"
        )
    )

    isc = _numero(
        modulo.get(
            "isc_a"
        )
    )


    if (
        voc <= 0
        or
        vmpp <= 0
        or
        impp <= 0
        or
        isc <= 0
    ):

        return {

            "error":
                "Faltan datos eléctricos del panel."
        }


    coef_voc = _numero(
        modulo.get(
            "coef_temp_voc"
        )
    )

    coef_isc = _numero(
        modulo.get(
            "coef_temp_isc"
        )
    )

    coef_vmpp = _coef_vmpp(
        modulo
    )


    # ==========================================================
    # FRÍO
    # ==============================================================

    voc_frio = _corregir_temperatura(

        voc,

        coef_voc,

        temperatura_min_c,
    )


    vmpp_frio = _corregir_temperatura(

        vmpp,

        coef_vmpp,

        temperatura_min_c,
    )


    # ==========================================================
    # CALOR
    # ==============================================================

    vmpp_caliente = _corregir_temperatura(

        vmpp,

        coef_vmpp,

        temperatura_max_c,
    )


    impp_caliente = _corregir_temperatura(

        impp,

        coef_isc,

        temperatura_max_c,
    )


    isc_caliente = _corregir_temperatura(

        isc,

        coef_isc,

        temperatura_max_c,
    )


    # ==========================================================
    # RANGO MPPT
    # ==============================================================

    mppt_min = _numero(
        inversor.get(
            "mppt_min_v"
        )
    )


    mppt_nominal_min = _numero(
        inversor.get(
            "mppt_nominal_min_v",
            mppt_min,
        )
    )


    mppt_min_diseno = max(

        mppt_min,

        mppt_nominal_min,
    )


    mppt_max_diseno = _numero(
        inversor.get(
            "mppt_max_v"
        )
    )


    max_tension = _numero(
        inversor.get(
            "max_tension_entrada_v"
        )
    )


    if (
        mppt_min_diseno <= 0
        or
        mppt_max_diseno <= 0
        or
        max_tension <= 0
    ):

        return {

            "error":
                "Faltan datos de tensión del inversor."
        }


    # ==========================================================
    # MÍNIMO DE PANELES EN SERIE
    # ==============================================================

    n_min = math.ceil(

        mppt_min_diseno

        /

        vmpp_caliente
    )


    # ==========================================================
    # MÁXIMO POR MPPT
    # ==============================================================

    n_max_mppt = math.floor(

        mppt_max_diseno

        /

        vmpp_frio
    )


    # ==========================================================
    # MÁXIMO POR Voc
    # ==============================================================

    n_max_voc = math.floor(

        max_tension

        /

        voc_frio
    )


    n_max = min(

        n_max_mppt,

        n_max_voc,
    )


    return {

        "error":
            None,

        "voc_frio_v":
            voc_frio,

        "voc_stc_v":
            voc,

        "coef_temp_voc_pct_c":
            coef_voc,

        "vmpp_stc_v":
            vmpp,

        "coef_temp_vmpp_pct_c":
            coef_vmpp,

        "coef_temp_vmpp_estimado":
            modulo.get("coef_temp_vmpp") is None,

        "coef_temp_pmax_pct_c":
            _numero(modulo.get("coef_temp_pmax")),

        "coef_temp_isc_pct_c":
            _numero(modulo.get("coef_temp_isc")),

        "vmpp_frio_v":
            vmpp_frio,

        "vmpp_caliente_v":
            vmpp_caliente,

        "impp_caliente_a":
            impp_caliente,

        "isc_caliente_a":
            isc_caliente,

        "temperatura_min_modulo_c":
            float(temperatura_min_c),

        "temperatura_max_modulo_c":
            float(temperatura_max_c),

        "max_tension_entrada_v":
            max_tension,

        "n_min_serie":
            max(
                1,
                n_min,
            ),

        "n_max_serie":
            max(
                0,
                n_max,
            ),

        "mppt_min_diseno_v":
            mppt_min_diseno,

        "mppt_max_diseno_v":
            mppt_max_diseno,

        "n_max_por_mppt":
            max(0, n_max_mppt),

        "n_max_por_voc":
            max(0, n_max_voc),
    }


# ==============================================================
# OPCIONES DE CADA MPPT
# ==============================================================

def _opciones_mppt(
    mppt,
    limites,
):

    opciones = [

        {
            "activo":
                False,

            "mppt":
                mppt[
                    "id"
                ],

            "numero_strings":
                0,

            "paneles_por_string":
                0,

            "paneles_totales":
                0,
        }
    ]


    n_min = int(
        limites[
            "n_min_serie"
        ]
    )

    n_max = int(
        limites[
            "n_max_serie"
        ]
    )


    if (
        n_min <= 0
        or
        n_max <= 0
        or
        n_min > n_max
    ):

        return opciones


    impp = _numero(
        limites[
            "impp_caliente_a"
        ]
    )

    isc = _numero(
        limites[
            "isc_caliente_a"
        ]
    )


    entradas = int(
        mppt.get(
            "entradas",
            1,
        )
        or 1
    )


    corriente_max = _numero(
        mppt.get(
            "corriente_max_a"
        )
    )

    isc_max = _numero(
        mppt.get(
            "isc_max_a"
        )
    )


    # ==========================================================
    # PROBAR STRINGS
    # ==============================================================

    for numero_strings in range(
        1,
        entradas + 1,
    ):

        corriente_total = (

            numero_strings

            *

            impp
        )


        # Se contrasta la corriente de cortocircuito de diseño con el límite
        # del MPPT aplicando el factor de seguridad 1,25.
        isc_total = (
            numero_strings
            * isc
            * FACTOR_SEGURIDAD_ISC
        )


        if (
            corriente_total
            >
            corriente_max
        ):

            continue


        if (
            isc_total
            >
            isc_max
        ):

            continue


        for paneles_string in range(
            n_min,
            n_max + 1,
        ):

            opciones.append(

                {
                    "activo":
                        True,

                    "mppt":
                        mppt[
                            "id"
                        ],

                    "numero_strings":
                        numero_strings,

                    "paneles_por_string":
                        paneles_string,

                    "paneles_totales":
                        (
                            numero_strings
                            *
                            paneles_string
                        ),

                    "corriente_mpp_total_a":
                        corriente_total,

                    "corriente_isc_total_a":
                        isc_total,
                }
            )


    return opciones


# ==============================================================
# CONFIGURACIÓN DE STRINGS
# ==============================================================

# Busca una distribución de paneles por strings y MPPT que cumpla las restricciones del equipo.
def buscar_configuracion_strings(
    numero_paneles,
    inversor,
    limites,
):

    numero_paneles = int(
        numero_paneles
    )


    if numero_paneles <= 0:

        return None


    mppts = inversor.get(
        "mppts",
        [],
    )


    if not mppts:

        return None


    opciones = [

        _opciones_mppt(
            mppt,
            limites,
        )

        for mppt
        in mppts
    ]


    mejor = None
    mejor_score = None


    for combinacion in product(
        *opciones
    ):

        activos = [

            opcion

            for opcion
            in combinacion

            if opcion[
                "activo"
            ]
        ]


        if not activos:

            continue


        total_paneles = sum(

            opcion[
                "paneles_totales"
            ]

            for opcion
            in activos
        )


        if total_paneles != numero_paneles:

            continue


        total_strings = sum(

            opcion[
                "numero_strings"
            ]

            for opcion
            in activos
        )


        longitudes = [

            opcion[
                "paneles_por_string"
            ]

            for opcion
            in activos
        ]


        if len(
            longitudes
        ) > 1:

            desequilibrio = (

                max(
                    longitudes
                )

                -

                min(
                    longitudes
                )
            )

        else:

            desequilibrio = 0


        # Preferimos:
        #
        # 1. menos strings
        # 2. strings más equilibrados
        # 3. MPPT1 antes que MPPT2 cuando solo se usa uno

        penalizacion_mppt = sum(

            0
            if opcion[
                "mppt"
            ]
            ==
            "MPPT1"

            else 1

            for opcion
            in activos
        )


        score = (

            total_strings,

            desequilibrio,

            penalizacion_mppt,
        )


        if (
            mejor is None
            or
            score < mejor_score
        ):

            mejor = {

                "numero_strings":
                    total_strings,

                "numero_mppt_usados":
                    len(
                        activos
                    ),

                "paneles_totales":
                    numero_paneles,

                "mppts":
                    activos,
            }


            mejor_score = score


    return mejor


# ==============================================================
# EVALUAR UN INVERSOR
# ==============================================================

def evaluar_inversor(
    inversor,
    modulo,
    numero_paneles,
    potencia_fv_kwp,
    temperatura_min_c=TEMPERATURA_MIN_MODULO_C,
    temperatura_max_c=TEMPERATURA_MAX_MODULO_C,
):

    limites = calcular_limites_string(

        modulo,

        inversor,

        temperatura_min_c=temperatura_min_c,

        temperatura_max_c=temperatura_max_c,
    )


    if limites.get(
        "error"
    ):

        return {

            "inversor":
                inversor.copy(),

            "estado":
                "no_valido",

            "valido_electrico":
                False,

            "motivo_corto":
                limites[
                    "error"
                ],
        }


    configuracion = buscar_configuracion_strings(

        numero_paneles=
            numero_paneles,

        inversor=
            inversor,

        limites=
            limites,
    )


    potencia_fv = _numero(
        potencia_fv_kwp
    )


    potencia_inversor = _numero(
        inversor.get(
            "potencia_nominal_kw"
        )
    )


    # ==========================================================
    # DIFERENCIA DE POTENCIA
    # ==============================================================

    if potencia_fv > 0:

        diferencia_pct = (

            abs(

                potencia_inversor

                -

                potencia_fv
            )

            /

            potencia_fv

            *

            100.0
        )

    else:

        diferencia_pct = 999.0


    relacion_dc_ac = (
        potencia_fv / potencia_inversor
        if potencia_fv > 0 and potencia_inversor > 0
        else 0.0
    )
    sobredimensionamiento_dc_ac_pct = max(
        0.0,
        (relacion_dc_ac - 1.0) * 100.0,
    )
    dentro_margen_potencia = (
        diferencia_pct <= MARGEN_POTENCIA_INVERSOR_PCT
    )


    # ==========================================================
    # POTENCIA FV MÁXIMA / RECOMENDADA
    # ==============================================================

    potencia_fv_max = _numero(
        inversor.get(
            "potencia_fv_max_wp"
        )
    )


    if potencia_fv_max > 0:

        potencia_generador_ok = (

            potencia_fv

            *

            1000.0

            <=

            potencia_fv_max
        )

    else:

        potencia_generador_ok = True


    # ==========================================================
    # VALIDEZ ELÉCTRICA
    # ==============================================================

    valido_electrico = (

        configuracion

        is not None
    )


    # Para Fronius se considera un máximo del generador FV.

    if (
        inversor.get(
            "limite_pv_tipo"
        )
        ==
        "maximo"

        and

        not potencia_generador_ok
    ):

        valido_electrico = False


    # ==========================================================
    # ESTADO
    # ==============================================================

    if not valido_electrico:

        estado = (
            "no_valido"
        )

        motivo_corto = (
            "No existe una configuración eléctrica válida."
        )


    elif not potencia_generador_ok:

        estado = "valido_aviso"
        motivo_corto = (
            "Compatible eléctricamente, pero supera la potencia FV "
            "recomendada por el fabricante."
        )

    elif not dentro_margen_potencia:
        estado = "valido_aviso"
        motivo_corto = (
            f"Compatible eléctricamente, pero la diferencia entre la potencia "
            f"FV y la nominal AC es {diferencia_pct:.1f} %, fuera del margen "
            f"de propuesta de ±{MARGEN_POTENCIA_INVERSOR_PCT:.0f} %."
        )

    else:

        estado = "recomendado"
        motivo_corto = (
            f"Cumple los límites eléctricos y de potencia FV; diferencia de "
            f"potencia del {diferencia_pct:.1f} %, dentro del margen de "
            f"propuesta de ±{MARGEN_POTENCIA_INVERSOR_PCT:.0f} %."
        )


    return {

        "inversor":
            inversor.copy(),

        "estado":
            estado,

        "valido_electrico":
            valido_electrico,

        "diferencia_potencia_pct":
            diferencia_pct,

        "potencia_fv_kwp":
            potencia_fv,

        "dentro_margen_potencia":
            dentro_margen_potencia,

        "relacion_dc_ac":
            relacion_dc_ac,

        "sobredimensionamiento_dc_ac_pct":
            sobredimensionamiento_dc_ac_pct,

        "potencia_generador_ok":
            potencia_generador_ok,

        "limites_string":
            limites,

        "configuracion_strings":
            configuracion,

        "motivo_corto":
            motivo_corto,
    }


# ==============================================================
# PUNTUACIÓN PARA ELEGIR INVERSOR
# ==============================================================

def _puntuacion_inversor(
    evaluacion,
):

    if not evaluacion.get(
        "valido_electrico"
    ):

        return (
            9,
            9,
            9999,
            9999,
            9999,
            9999,
            9999,
        )


    # Primero se prioriza no superar la potencia FV máxima/recomendada de
    # ficha y, después, cumplir el criterio de propuesta de ±10 %.

    potencia_ok = (

        0

        if evaluacion.get(
            "potencia_generador_ok",
            True,
        )

        else 1
    )


    margen_ok = (
        0
        if evaluacion.get("dentro_margen_potencia", False)
        else 1
    )

    potencia_nominal = _numero(
        (evaluacion.get("inversor") or {}).get("potencia_nominal_kw"),
        9999,
    )
    potencia_fv_kwp = _numero(evaluacion.get("potencia_fv_kwp"))
    preferir_potencia_superior = (
        0
        if (
            margen_ok == 1
            and potencia_nominal >= potencia_fv_kwp
        )
        else 1
    )
    eficiencia_europea = _numero(
        (evaluacion.get("inversor") or {}).get("eficiencia_europea_pct"),
    )


    configuracion = (
        evaluacion.get(
            "configuracion_strings"
        )
        or {}
    )


    strings = configuracion.get(
        "numero_strings",
        99,
    )


    return (

        potencia_ok,

        margen_ok,

        round(_numero(evaluacion.get("diferencia_potencia_pct", 9999)), 6),

        # Fuera del margen, ante un empate se prefiere el modelo superior
        # para no quedarse corto de potencia AC. Dentro del margen se ordena
        # después por tamaño, evitando sobredimensionar sin necesidad.
        preferir_potencia_superior,

        potencia_nominal,

        -eficiencia_europea,

        strings,
    )


# ==============================================================
# MEJOR INVERSOR DE UNA MARCA
# ==============================================================

def _mejor_de_fabricante(
    evaluaciones,
    fabricante,
):

    candidatos = [

        evaluacion

        for evaluacion
        in evaluaciones

        if (
            evaluacion.get(
                "valido_electrico"
            )

            and

            evaluacion.get(
                "inversor",
                {},
            ).get(
                "fabricante"
            )
            ==
            fabricante
        )
    ]


    if not candidatos:

        return None


    candidatos.sort(
        key=_puntuacion_inversor
    )


    return candidatos[0]


# ==============================================================
# MOTIVO DE ELECCIÓN ENTRE HUAWEI Y FRONIUS
# ==============================================================

def _crear_motivo_eleccion(
    seleccionado,
    candidato_huawei,
    candidato_fronius,
    potencia_fv_kwp,
    evaluaciones=None,
):

    if seleccionado is None:

        return (
            "No se ha encontrado ningún inversor "
            "compatible con esta configuración."
        )


    inversor_elegido = seleccionado[
        "inversor"
    ]


    fabricante = inversor_elegido[
        "fabricante"
    ]


    ratio_elegido = seleccionado.get("relacion_dc_ac", 0.0)
    potencia_elegida_kw = _numero(inversor_elegido.get("potencia_nominal_kw"))
    eficiencia_elegida_pct = _numero(
        inversor_elegido.get("eficiencia_europea_pct")
    )
    diferencia_pct = seleccionado.get("diferencia_potencia_pct", 999.0)
    max_pv_kwp = _numero(inversor_elegido.get("potencia_fv_max_wp")) / 1000.0
    etiqueta_potencia_fv = (
        "máxima"
        if inversor_elegido.get("limite_pv_tipo") == "maximo"
        else "máxima recomendada"
    )

    def decimal_es(valor, decimales=2):
        return f"{_numero(valor):.{decimales}f}".replace(".", ",")

    configuracion = seleccionado.get("configuracion_strings") or {}
    tramos = [
        f"{tramo['numero_strings']} string(s) × "
        f"{tramo['paneles_por_string']} módulos en {tramo['mppt']}"
        for tramo in configuracion.get("mppts", [])
        if tramo.get("activo")
    ]
    descripcion_strings = "; ".join(tramos) or "strings compatibles"
    dentro_margen = seleccionado.get("dentro_margen_potencia", False)

    motivo = (
        f"Propuesta: {fabricante} {inversor_elegido['modelo']}. "
        f"Para {decimal_es(potencia_fv_kwp)} kWp FV, su potencia AC es "
        f"{decimal_es(potencia_elegida_kw, 1)} kW (DC/AC {decimal_es(ratio_elegido)}); "
        f"la ficha declara una potencia FV {etiqueta_potencia_fv} de "
        f"{decimal_es(max_pv_kwp, 1)} kWp y rendimiento europeo "
        f"{decimal_es(eficiencia_elegida_pct, 1)} %. La configuración calculada es "
        f"{descripcion_strings}. "
    )
    if dentro_margen:
        motivo += (
            f"La diferencia de potencia es {decimal_es(diferencia_pct, 1)} %, "
            f"dentro del criterio de propuesta ±{MARGEN_POTENCIA_INVERSOR_PCT:.0f} %. "
        )
    else:
        motivo += (
            f"La diferencia de potencia es {decimal_es(diferencia_pct, 1)} %, "
            f"fuera del criterio de propuesta ±{MARGEN_POTENCIA_INVERSOR_PCT:.0f} %. "
        )
    motivo += (
        "La selección usa Fronius Symo GEN24 Plus de 3 y 4 kW y Huawei "
        "SUN2000-MAP0 de 5, 6, 8, 10 y 12 kW. "
        "La propuesta prioriza no superar el límite FV de la ficha y acercar "
        "la potencia nominal AC a la potencia pico DC dentro del criterio del "
        "proyecto de ±10 %. Si ningún modelo queda dentro del margen, se propone "
        "el más cercano que sea eléctricamente válido y se indica la diferencia. "
        "También se comprueban tensiones, corrientes y configuración de strings."
    )

    alternativas_menores = [
        evaluacion
        for evaluacion in (evaluaciones or [])
        if (
            evaluacion.get("valido_electrico")
            and evaluacion.get("potencia_generador_ok", True)
            and evaluacion.get("inversor", {}).get("fabricante") == fabricante
            and _numero(evaluacion.get("inversor", {}).get("potencia_nominal_kw"))
            < potencia_elegida_kw
        )
    ]
    alternativas_menores.sort(
        key=lambda evaluacion: _numero(
            evaluacion.get("inversor", {}).get("potencia_nominal_kw")
        ),
        reverse=True,
    )
    if alternativas_menores:
        alternativa = alternativas_menores[0]
        inversor_alternativo = alternativa["inversor"]
        motivo += (
            f" El {inversor_alternativo['modelo']} también pasa las "
            f"comprobaciones de ficha para esta potencia FV, pero queda fuera "
            f"del ±10 % ({decimal_es(alternativa['diferencia_potencia_pct'], 1)} %; "
            f"DC/AC {decimal_es(alternativa['relacion_dc_ac']):s})."
        )

    return motivo


# ==============================================================
# SELECCIONAR INVERSOR
# ==============================================================

# Compara los candidatos técnicamente viables y genera el motivo de elección.
def seleccionar_inversor(
    modulo,
    numero_paneles,
    potencia_fv_kwp,
    temperatura_min_c=TEMPERATURA_MIN_MODULO_C,
    temperatura_max_c=TEMPERATURA_MAX_MODULO_C,
):

    evaluaciones = []


    # Limita la gama utilizada a la decisión del proyecto: Fronius de 3/4 kW
    # para potencias pequeñas y Huawei de 5-12 kW para el resto.

    inversores_disponibles = [
        inversor
        for inversor in obtener_inversores()
        if (
            (
                inversor.get("fabricante") == "Huawei"
                and inversor.get("familia") == "SUN2000-MAP0"
                and _numero(inversor.get("potencia_nominal_kw")) >= 5.0
            )
            or (
                inversor.get("fabricante") == "Fronius"
                and inversor.get("familia") == "Symo GEN24 Plus"
                and 3.0 <= _numero(inversor.get("potencia_nominal_kw")) <= 4.0
            )
        )
    ]

    for inversor in inversores_disponibles:

        evaluacion = evaluar_inversor(

            inversor=
                inversor,

            modulo=
                modulo,

            numero_paneles=
                numero_paneles,

            potencia_fv_kwp=
                potencia_fv_kwp,

            temperatura_min_c=
                temperatura_min_c,

            temperatura_max_c=
                temperatura_max_c,
        )


        evaluaciones.append(
            evaluacion
        )


    candidato_huawei = _mejor_de_fabricante(

        evaluaciones,

        "Huawei",
    )

    candidato_fronius = _mejor_de_fabricante(

        evaluaciones,

        "Fronius",
    )

    candidatos = [
        candidato
        for candidato in (candidato_huawei, candidato_fronius)
        if candidato is not None
    ]

    if not candidatos:

        return {

            "seleccion":
                None,

            "candidato_huawei":
                None,

            "candidato_fronius":
                None,

            "motivo_eleccion":
                (
                    "Ningún modelo Huawei o Fronius tiene una configuración "
                    "eléctrica válida para estos paneles y temperaturas."
                ),

            "potencia_fv_kwp":
                _numero(potencia_fv_kwp),

            "numero_paneles":
                int(numero_paneles),

            "margen_ampliado":
                False,

            "margen_aplicado_pct":
                None,

            "evaluaciones":
                evaluaciones,
        }


    candidatos.sort(key=_puntuacion_inversor)
    seleccionado = candidatos[0]

    hay_candidato_en_margen = any(
        evaluacion.get("valido_electrico")
        and evaluacion.get("potencia_generador_ok", True)
        and evaluacion.get("dentro_margen_potencia", False)
        for evaluacion in evaluaciones
    )
    margen_ampliado = (
        not seleccionado.get("dentro_margen_potencia", False)
        and not hay_candidato_en_margen
    )
    margen_aplicado_pct = (
        _numero(seleccionado.get("diferencia_potencia_pct"))
        if margen_ampliado
        else MARGEN_POTENCIA_INVERSOR_PCT
    )


    motivo = _crear_motivo_eleccion(

        seleccionado=
            seleccionado,

        candidato_huawei=
            candidato_huawei,

        candidato_fronius=
            candidato_fronius,

        potencia_fv_kwp=
            potencia_fv_kwp,

        evaluaciones=
            evaluaciones,
    )


    return {

        "seleccion":
            seleccionado,

        "candidato_huawei":
            candidato_huawei,

        "candidato_fronius":
            candidato_fronius,

        "motivo_eleccion":
            motivo,

        "potencia_fv_kwp":
            _numero(potencia_fv_kwp),

        "numero_paneles":
            int(numero_paneles),

        "margen_ampliado":
            margen_ampliado,

        "margen_aplicado_pct":
            margen_aplicado_pct,

        "evaluaciones":
            evaluaciones,
    }


def buscar_maximo_paneles_compatible(
    modulo,
    max_paneles_tejado,
    temperatura_min_c=TEMPERATURA_MIN_MODULO_C,
    temperatura_max_c=TEMPERATURA_MAX_MODULO_C,
):
    """Busca la mayor cantidad que cabe y admite un único inversor disponible."""
    potencia_panel_kwp = _numero(modulo.get("potencia_w")) / 1000
    if potencia_panel_kwp <= 0:
        return None, None

    for numero_paneles in range(int(max_paneles_tejado), 0, -1):
        potencia_fv_kwp = numero_paneles * potencia_panel_kwp
        analisis = seleccionar_inversor(
            modulo,
            numero_paneles,
            potencia_fv_kwp,
            temperatura_min_c=temperatura_min_c,
            temperatura_max_c=temperatura_max_c,
        )
        if analisis.get("seleccion") is not None:
            return numero_paneles, analisis["seleccion"]

    return None, None
