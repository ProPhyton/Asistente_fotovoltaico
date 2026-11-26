# MOTOR ENERGÉTICO DE ALMACENAMIENTO
# Cruza consumo y producción FV hora a hora y compara el caso sin batería con equipos compatibles.
# Las series contienen energía por intervalo en kWh; los límites de potencia en kW se multiplican por horas.
# La rentabilidad económica se calcula después a partir de estos flujos, no solo de la capacidad nominal.

import calendar
from datetime import datetime, timedelta
from math import isfinite
from core.dimensionado import seleccionar_inversor
from copy import deepcopy

import requests


def actualizar_seleccion_bateria(estado):
    """Conserva únicamente la elección del usuario entre modelos compatibles."""
    viables = {c['id']: c for c in estado.get('candidatos') or []
               if c.get('id')}
    seleccion = viables.get((estado.get('seleccionada') or {}).get('id'))
    if not estado.get('eleccion_bateria_explicita'):
        seleccion = None
    estado['seleccion_automatica'] = False
    estado['seleccionada'] = seleccion
    if seleccion is not None:
        estado['continuar_sin_bateria'] = False
    estado['recomendada'] = None
    return seleccion

from datos.baterias import (
    BATERIAS,
    LIMITES_HUAWEI_MAP0,
    LIMITES_FRONIUS_GEN24,
)

from core.perfil_consumo import (
    normalizar_perfil_horario,
)


# ==============================================================
# PVGIS
# ==============================================================

URL_PVGIS_SERIES = (
    "https://photovoltaic-geographic-information-system.ec.europa.eu/"
    "api/v6/power/broadband"
)

TIMEOUT_PVGIS = 60

HEADERS_PVGIS = {
    "User-Agent": "AutoconsumoFV-TFG/1.0 (desktop application)",
    "Accept": "application/json",
}


# ==============================================================
# HIPÓTESIS DE SIMULACIÓN
# ==============================================================

EFICIENCIA_CARGA = 0.95

EFICIENCIA_DESCARGA = 0.95

SOC_INICIAL_PCT = 0.0

INTERVALO_HORAS = 1.0

UMBRAL_SIN_SOL_KWH = 0.01

UMBRAL_RECOMENDACION = 0.90


# ==============================================================
# FLOAT SEGURO
# ==============================================================

def _float_seguro(
    valor,
    defecto=0.0,
):

    try:

        return float(
            valor
        )

    except (
        TypeError,
        ValueError,
    ):

        return defecto


# ==============================================================
# BUSCAR INVERSOR
# ==============================================================

def _desenvolver_inversor(
    objeto,
):

    if not isinstance(
        objeto,
        dict,
    ):

        return {}


    # ==========================================================
    # POSIBLE INVERSOR ANIDADO
    # ==============================================================

    if isinstance(
        objeto.get(
            "inversor"
        ),
        dict,
    ):

        interno = _desenvolver_inversor(
            objeto[
                "inversor"
            ]
        )

        if interno:

            return interno


    # ==========================================================
    # ESTE DICCIONARIO YA PARECE UN INVERSOR
    # ==============================================================

    if (

        objeto.get(
            "fabricante"
        )

        or

        objeto.get(
            "marca"
        )

        or

        objeto.get(
            "modelo"
        )

        or

        objeto.get(
            "nombre"
        )
    ):

        return objeto


    # ==========================================================
    # OTROS FORMATOS POSIBLES
    # ==============================================================

    for clave in (

        "seleccion",

        "seleccionado",

        "inversor_seleccionado",

        "resultado",
    ):

        if isinstance(
            objeto.get(
                clave
            ),
            dict,
        ):

            encontrado = (
                _desenvolver_inversor(
                    objeto[
                        clave
                    ]
                )
            )


            if encontrado:

                return encontrado


    return {}


def obtener_inversor_dimensionado(
    dimensionado,
):

    for clave in (

        "inversor",

        "inversor_seleccionado",

        "seleccion_inversor",

        "resultado_inversor",
    ):

        if clave in dimensionado:

            resultado = _desenvolver_inversor(

                dimensionado.get(
                    clave
                )
            )


            if resultado:

                return resultado


    return {}


# ==============================================================
# TEXTO INVERSOR
# ==============================================================

def texto_inversor(
    inversor,
):

    if not isinstance(
        inversor,
        dict,
    ):

        return (
            "",
            "",
        )


    fabricante = str(

        inversor.get(
            "fabricante"
        )

        or

        inversor.get(
            "marca"
        )

        or

        ""
    )


    modelo = str(

        inversor.get(
            "modelo"
        )

        or

        inversor.get(
            "nombre"
        )

        or

        inversor.get(
            "id"
        )

        or

        ""
    )


    return (

        fabricante.strip(),

        modelo.strip(),
    )


# ==============================================================
# TIPO DE INVERSOR
# ==============================================================

def obtener_tipo_inversor(
    inversor,
):

    fabricante, modelo = texto_inversor(
        inversor
    )


    texto = (
        f"{fabricante} {modelo}"
    ).lower()


    if (

        "huawei" in texto

        or

        "sun2000" in texto

        or

        "map0" in texto
    ):

        return "huawei_map0"


    if (

        "fronius" in texto

        or

        "gen24" in texto
    ):

        return (
            "fronius_symo_gen24_plus"
        )


    return None


# ==============================================================
# BATERÍAS COMPATIBLES
# ==============================================================

# Filtra el catálogo según el inversor: tener energía sobrante no basta si los equipos no son compatibles.
def obtener_baterias_compatibles(
    inversor,
):

    tipo = obtener_tipo_inversor(
        inversor
    )


    resultado = [

        deepcopy(
            bateria
        )

        for bateria in BATERIAS

        if bateria.get(
            "compatibilidad"
        )
        ==
        tipo
    ]


    resultado.sort(

        key=lambda bateria:

        bateria[
            "capacidad_util_kwh"
        ]
    )


    return resultado


# ==============================================================
# LÍMITE DE POTENCIA DEL INVERSOR
# ==============================================================

def obtener_limite_inversor_kw(
    inversor,
):

    fabricante, modelo = texto_inversor(
        inversor
    )


    texto = (
        f"{fabricante} {modelo}"
    ).upper()


    # ==========================================================
    # HUAWEI
    # ==============================================================

    if "MAP0" in texto:

        for clave, potencia in (
            LIMITES_HUAWEI_MAP0.items()
        ):

            if clave in texto:

                return potencia


    # ==========================================================
    # FRONIUS
    # ==============================================================

    if (

        "FRONIUS" in texto

        or

        "GEN24" in texto
    ):

        for clave in (

            "10.0",
            "8.0",
            "6.0",
            "5.0",
            "4.0",
            "3.0",
        ):

            if clave in texto:

                return (
                    LIMITES_FRONIUS_GEN24[
                        clave
                    ]
                )


    return None


# ==============================================================
# POTENCIA EFECTIVA
# ==============================================================

def obtener_potencia_efectiva(
    bateria,
    inversor,
    tipo,
):

    limite_inversor = (
        obtener_limite_inversor_kw(
            inversor
        )
    )


    if tipo == "carga":

        limite_bateria = bateria.get(
            "potencia_carga_max_kw"
        )

    else:

        limite_bateria = bateria.get(
            "potencia_descarga_max_kw"
        )


    limites = []


    for valor in (

        limite_inversor,

        limite_bateria,
    ):

        if (

            valor is not None

            and

            float(
                valor
            )
            >
            0
        ):

            limites.append(
                float(
                    valor
                )
            )


    if not limites:

        return None


    return min(
        limites
    )


# ==============================================================
# AÑO PARA PVGIS
# ==============================================================

def obtener_anio_pvgis(
    perfil_consumo_info,
):

    anio = perfil_consumo_info.get(
        "anio_referencia"
    )


    if anio is not None:

        try:

            anio = int(
                anio
            )

        except Exception:

            anio = None


    if (

        anio is not None

        and

        2014 <= anio <= 2025
    ):

        return anio


    return 2025


# ==============================================================
# CONSULTAR PRODUCCIÓN HORARIA PVGIS
# ==============================================================

# Obtiene la serie de producción que permite conocer cuándo hay sol; un total anual no permite simular la batería.
def consultar_pvgis_horario(
    datos,
    perfil_consumo_info,
):

    ubicacion = datos.get(
        "ubicacion",
        {},
    )


    solar = datos.get(
        "solar",
        {},
    )


    dimensionado = datos.get(
        "dimensionado",
        {},
    )


    latitud = (

        solar.get(
            "latitud"
        )

        if solar.get(
            "latitud"
        )
        is not None

        else ubicacion.get(
            "latitud"
        )
    )


    longitud = (

        solar.get(
            "longitud"
        )

        if solar.get(
            "longitud"
        )
        is not None

        else ubicacion.get(
            "longitud"
        )
    )


    potencia_kwp = dimensionado.get(
        "potencia_kwp"
    )


    perdidas = solar.get(
        "perdidas_sistema_pct",
        14.0,
    )


    inclinacion = solar.get(
        "inclinacion",
        30.0,
    )


    azimut = solar.get(
        "azimut",
        0.0,
    )


    if latitud is None:

        raise ValueError(
            "No existe latitud."
        )


    if longitud is None:

        raise ValueError(
            "No existe longitud."
        )


    if (

        potencia_kwp is None

        or

        float(
            potencia_kwp
        )
        <=
        0
    ):

        raise ValueError(
            "No existe una potencia FV válida."
        )


    anio_preferido = obtener_anio_pvgis(
        perfil_consumo_info
    )


    anios = []


    for anio in (
        anio_preferido,
        2025,
        2024,
        2023,
        2022,
        2021,
        2020,
        2019,
        2018,
        2017,
        2016,
        2015,
        2014,
    ):

        if anio not in anios:

            anios.append(
                anio
            )


    ultimo_error = None


    for anio in anios:

        parametros = {
            "latitude": float(latitud),
            "longitude": float(longitud),
            "surface_tilt": float(inclinacion),
            "surface_orientation": (float(azimut) + 180.0) % 360.0,
            "start_time": f"{anio}-01-01 00:00:00",
            # PVGIS v6 usa un final exclusivo: para incluir la hora 23 del
            # 31 de diciembre hay que llegar al inicio del año siguiente.
            # Se solicitan así 8.760 horas (8.784 en bisiesto), sin rellenar ceros.
            "end_time": f"{anio + 1}-01-01 00:00:00",
            "frequency": "Hourly",
            "timezone": "UTC",
            "irradiance_source": "SARAH-3",
            "photovoltaic_module": "cSi:Free standing",
            "system_efficiency": (100.0 - float(perdidas)) / 100.0,
            "power_model": "Huld 2011",
            "peak-power": float(potencia_kwp),
        }

        try:

            respuesta = requests.get(

                URL_PVGIS_SERIES,

                params=parametros,

                headers=HEADERS_PVGIS,

                timeout=TIMEOUT_PVGIS,
            )

            respuesta.raise_for_status()


            datos_pvgis = (
                respuesta.json()
            )


            potencias = datos_pvgis.get("power")
            if not isinstance(potencias, list) or not potencias:
                raise ValueError("PVGIS v6 no ha devuelto datos horarios.")

            perfil_fv = []

            fechas = []


            horas_esperadas = 8784 if calendar.isleap(anio) else 8760
            if len(potencias) != horas_esperadas:
                raise ValueError(
                    "PVGIS v6 no devolvió un año horario completo "
                    f"({len(potencias)} de {horas_esperadas} horas)."
                )

            inicio_utc = datetime(anio, 1, 1)
            for indice, potencia in enumerate(potencias):
                potencia_w = _float_seguro(potencia, 0.0)

                # Para una hora:
                #
                # W / 1000 -> kWh

                energia_kwh = max(

                    0.0,

                    potencia_w
                    /
                    1000.0,
                )


                perfil_fv.append(
                    energia_kwh
                )


                fechas.append(
                    (inicio_utc + timedelta(hours=indice)).strftime(
                        "%Y%m%d:%H%M"
                    )
                )

            return {

                "perfil_fv":
                    perfil_fv,

                "fechas":
                    fechas,

                "numero_registros":
                    len(
                        perfil_fv
                    ),

                "produccion_total_kwh":
                    sum(
                        perfil_fv
                    ),

                "anio_pvgis":
                    anio,
            }


        except requests.exceptions.HTTPError as error:
            ultimo_error = error
            if getattr(respuesta, "status_code", None) in (403, 429):
                break

        except Exception as error:

            ultimo_error = error


    raise ValueError(
        (
            "No se ha podido obtener la "
            "producción horaria de PVGIS. "
            f"{ultimo_error}"
        )
    )


# ==============================================================
# QUITAR 29 DE FEBRERO
# ==============================================================

def _quitar_29_febrero(
    perfil,
):

    if len(
        perfil
    ) != 8784:

        return perfil


    inicio = (
        31
        +
        28
    ) * 24


    fin = (
        inicio
        +
        24
    )


    return (

        perfil[
            :inicio
        ]

        +

        perfil[
            fin:
        ]
    )


# ==============================================================
# AJUSTAR PERFILES
# ==============================================================

# Prepara las series para que consumo y producción puedan compararse intervalo a intervalo.
def ajustar_perfiles(
    consumo,
    fv,
):

    consumo = list(
        consumo
    )

    fv = list(
        fv
    )


    if len(
        consumo
    ) == 8784:

        consumo = _quitar_29_febrero(
            consumo
        )


    if len(
        fv
    ) == 8784:

        fv = _quitar_29_febrero(
            fv
        )


    if len(
        consumo
    ) != len(
        fv
    ):

        raise ValueError(
            (
                "El consumo contiene "
                f"{len(consumo)} horas y "
                "PVGIS contiene "
                f"{len(fv)} horas."
            )
        )


    if len(
        consumo
    ) < 24:

        raise ValueError(
            "No existen suficientes datos horarios."
        )


    return (
        consumo,
        fv,
    )


# ==============================================================
# BALANCE SIN BATERÍA
# ==============================================================

# Caso de referencia por hora: FV directa = mínimo(consumo, producción).
# Lo que falta se compra a la red y la producción que sobra se contabiliza como excedente.
def calcular_balance_sin_bateria(
    perfil_consumo,
    perfil_fv,
):

    consumo = normalizar_perfil_horario(
        perfil_consumo
    )


    consumo, fv = ajustar_perfiles(

        consumo,

        perfil_fv,
    )


    autoconsumo_total = 0.0

    excedentes_total = 0.0

    compra_red_total = 0.0

    consumo_con_sol = 0.0

    consumo_sin_sol = 0.0


    compra_red_horaria = []

    excedentes_horarios = []

    autoconsumo_horario = []


    for consumo_hora, fv_hora in zip(

        consumo,

        fv,
    ):

        autoconsumo = min(

            consumo_hora,

            fv_hora,
        )


        excedente = max(

            fv_hora
            -
            consumo_hora,

            0.0,
        )


        compra_red = max(

            consumo_hora
            -
            fv_hora,

            0.0,
        )


        autoconsumo_total += (
            autoconsumo
        )


        excedentes_total += (
            excedente
        )


        compra_red_total += (
            compra_red
        )


        autoconsumo_horario.append(
            autoconsumo
        )


        excedentes_horarios.append(
            excedente
        )


        compra_red_horaria.append(
            compra_red
        )


        if fv_hora <= UMBRAL_SIN_SOL_KWH:

            consumo_sin_sol += (
                consumo_hora
            )

        else:

            consumo_con_sol += (
                consumo_hora
            )


    consumo_total = sum(
        consumo
    )


    produccion_total = sum(
        fv
    )


    autosuficiencia = (

        autoconsumo_total
        /
        consumo_total
        *
        100

        if consumo_total > 0

        else 0.0
    )


    return {

        "consumo_total_kwh":
            consumo_total,

        "produccion_total_kwh":
            produccion_total,

        "autoconsumo_directo_kwh":
            autoconsumo_total,

        "excedentes_kwh":
            excedentes_total,

        "compra_red_kwh":
            compra_red_total,

        "consumo_con_sol_kwh":
            consumo_con_sol,

        "consumo_sin_sol_kwh":
            consumo_sin_sol,

        "autosuficiencia_pct":
            autosuficiencia,


        # ======================================================
        # DATOS HORARIOS PARA EL BALANCE ECONÓMICO
        # ======================================================

        "autoconsumo_horario":
            autoconsumo_horario,

        "excedentes_horarios":
            excedentes_horarios,

        "compra_red_horaria":
            compra_red_horaria,
    }


# ==============================================================
# SIMULAR UNA BATERÍA
# ==============================================================

# Recorre las horas manteniendo «soc», la energía almacenada en kWh.
# Primero cubre el consumo con FV; después carga con excedentes o descarga para cubrir el déficit.
# La capacidad, la potencia efectiva y las pérdidas limitan lo que realmente puede almacenar o entregar.
def maximos_diarios_medios_por_mes(soc_horario_kwh):
    """Media mensual de los máximos diarios de energía almacenada, en kWh."""
    # La simulación recorre un calendario local normalizado desde el 1 de enero.
    # La longitud identifica si contiene el 29 de febrero, incluso en proyectos antiguos.
    dias = len(soc_horario_kwh) // 24
    if dias not in (365, 366) or len(soc_horario_kwh) != dias * 24:
        return []
    calendario = 2024 if dias == 366 else 2025
    medias = []
    inicio = 0
    for mes in range(1, 13):
        dias_mes = calendar.monthrange(calendario, mes)[1]
        fin = inicio + dias_mes * 24
        medias.append(sum(max(soc_horario_kwh[i:i + 24])
                          for i in range(inicio, fin, 24)) / dias_mes)
        inicio = fin
    return medias


def resumir_carga_bateria(soc_horario_kwh, capacidad_util_kwh):
    """Resume el uso de la capacidad útil al final de cada intervalo horario.

    La media diaria se calcula sobre los máximos de cada día, no sobre todas
    las horas (la descarga nocturna no reduce ese indicador). El 100 % se
    refiere a la capacidad útil modelada, no al SOC físico del fabricante.
    """
    capacidad = float(capacidad_util_kwh)
    if not isfinite(capacidad) or capacidad <= 0:
        raise ValueError('La capacidad útil debe ser positiva y finita.')
    porcentajes = []
    for valor in soc_horario_kwh:
        valor = float(valor)
        if not isfinite(valor) or valor < -1e-9 or valor > capacidad + 1e-9:
            raise ValueError('La energía almacenada debe estar entre cero y la capacidad útil.')
        porcentajes.append(min(100.0, max(0.0, valor / capacidad * 100)))
    maximos_diarios = [max(porcentajes[i:i + 24])
                       for i in range(0, len(porcentajes), 24)]
    return {
        'carga_maxima_pct': max(porcentajes, default=0.0),
        'carga_maxima_diaria_media_pct': (
            sum(maximos_diarios) / len(maximos_diarios) if maximos_diarios else 0.0),
        'dias_bateria_llena': sum(valor >= 100 - 1e-7 for valor in maximos_diarios),
        'dias_simulados': len(maximos_diarios),
    }


def simular_bateria(
    perfil_consumo,
    perfil_fv,
    bateria,
    inversor,
):

    consumo = normalizar_perfil_horario(
        perfil_consumo
    )


    consumo, fv = ajustar_perfiles(

        consumo,

        perfil_fv,
    )


    capacidad = float(

        bateria[
            "capacidad_util_kwh"
        ]
    )


    potencia_carga = (
        obtener_potencia_efectiva(

            bateria,

            inversor,

            "carga",
        )
    )


    potencia_descarga = (
        obtener_potencia_efectiva(

            bateria,

            inversor,

            "descarga",
        )
    )


    soc = (

        capacidad

        *

        SOC_INICIAL_PCT
    )


    autoconsumo_directo_total = 0.0

    fv_a_bateria_total = 0.0

    energia_desde_bateria_total = 0.0

    energia_bateria_sin_sol_total = 0.0

    excedentes_red_total = 0.0

    compra_red_total = 0.0


    soc_horario = []

    carga_bateria_horaria = []

    energia_bateria_horaria = []

    compra_red_horaria = []

    excedentes_red_horarios = []


    for consumo_hora, fv_hora in zip(

        consumo,

        fv,
    ):

        # ======================================================
        # 1 · AUTOCONSUMO DIRECTO
        # ==============================================================

        directo = min(

            consumo_hora,

            fv_hora,
        )


        autoconsumo_directo_total += (
            directo
        )


        # ======================================================
        # 2 · EXCEDENTE
        # ==============================================================

        excedente = max(

            fv_hora
            -
            consumo_hora,

            0.0,
        )


        # ======================================================
        # 3 · DÉFICIT
        # ==============================================================

        deficit = max(

            consumo_hora
            -
            fv_hora,

            0.0,
        )


        energia_a_bateria = 0.0

        energia_desde_bateria = 0.0


        # ======================================================
        # 4 · CARGA
        # ==============================================================

        if (

            excedente > 0

            and

            soc < capacidad
        ):

            espacio_disponible = (

                capacidad
                -
                soc
            )


            entrada_para_llenar = (

                espacio_disponible

                /
                EFICIENCIA_CARGA
            )


            limites = [

                excedente,

                entrada_para_llenar,
            ]


            if potencia_carga is not None:

                limites.append(

                    potencia_carga
                    *
                    INTERVALO_HORAS
                )


            energia_a_bateria = min(
                limites
            )


            energia_almacenada = (

                energia_a_bateria

                *
                EFICIENCIA_CARGA
            )


            soc += (
                energia_almacenada
            )


        fv_a_bateria_total += (
            energia_a_bateria
        )


        excedente_restante = max(

            excedente

            -
            energia_a_bateria,

            0.0,
        )


        excedentes_red_total += (
            excedente_restante
        )


        # ======================================================
        # 5 · DESCARGA
        # ==============================================================

        if (

            deficit > 0

            and

            soc > 0
        ):

            energia_entregable_soc = (

                soc

                *
                EFICIENCIA_DESCARGA
            )


            limites = [

                deficit,

                energia_entregable_soc,
            ]


            if potencia_descarga is not None:

                limites.append(

                    potencia_descarga
                    *
                    INTERVALO_HORAS
                )


            energia_desde_bateria = min(
                limites
            )


            energia_extraida = (

                energia_desde_bateria

                /
                EFICIENCIA_DESCARGA
            )


            soc -= (
                energia_extraida
            )


        energia_desde_bateria_total += (
            energia_desde_bateria
        )


        # ======================================================
        # CONSUMO FUERA DE HORAS DE PRODUCCIÓN
        # ==============================================================

        if fv_hora <= UMBRAL_SIN_SOL_KWH:

            energia_bateria_sin_sol_total += (
                energia_desde_bateria
            )


        # ======================================================
        # 6 · RED
        # ==============================================================

        compra_red = max(

            deficit

            -
            energia_desde_bateria,

            0.0,
        )


        compra_red_total += (
            compra_red
        )


        # ======================================================
        # SEGURIDAD NUMÉRICA
        # ==============================================================

        soc = max(

            0.0,

            min(
                capacidad,
                soc,
            ),
        )


        # ======================================================
        # DATOS HORARIOS
        # ==============================================================

        soc_horario.append(
            soc
        )


        carga_bateria_horaria.append(
            energia_a_bateria
        )


        energia_bateria_horaria.append(
            energia_desde_bateria
        )


        compra_red_horaria.append(
            compra_red
        )


        excedentes_red_horarios.append(
            excedente_restante
        )


    consumo_total = sum(
        consumo
    )


    produccion_total = sum(
        fv
    )


    consumo_sin_sol = sum(

        consumo_hora

        for consumo_hora, fv_hora
        in zip(
            consumo,
            fv,
        )

        if fv_hora <= UMBRAL_SIN_SOL_KWH
    )


    energia_local = (

        autoconsumo_directo_total

        +

        energia_desde_bateria_total
    )


    autosuficiencia = (

        energia_local

        /
        consumo_total

        *
        100

        if consumo_total > 0

        else 0.0
    )


    cobertura_sin_sol = (

        energia_bateria_sin_sol_total

        /
        consumo_sin_sol

        *
        100

        if consumo_sin_sol > 0

        else 0.0
    )


    return {

        "capacidad_util_kwh":
            capacidad,

        "potencia_carga_efectiva_kw":
            potencia_carga,

        "potencia_descarga_efectiva_kw":
            potencia_descarga,

        "consumo_total_kwh":
            consumo_total,

        "produccion_total_kwh":
            produccion_total,

        "autoconsumo_directo_kwh":
            autoconsumo_directo_total,

        "excedentes_aprovechados_kwh":
            fv_a_bateria_total,

        "energia_desde_bateria_kwh":
            energia_desde_bateria_total,

        "energia_bateria_sin_sol_kwh":
            energia_bateria_sin_sol_total,

        "excedentes_restantes_kwh":
            excedentes_red_total,

        "compra_red_kwh":
            compra_red_total,

        "autosuficiencia_pct":
            autosuficiencia,

        "cobertura_sin_sol_pct":
            cobertura_sin_sol,

        "soc_final_kwh":
            soc,

        **resumir_carga_bateria(soc_horario, capacidad),


        # ======================================================
        # RESULTADOS HORARIOS
        # ======================================================

        "soc_horario_kwh":
            soc_horario,

        "carga_bateria_horaria":
            carga_bateria_horaria,

        "energia_bateria_horaria":
            energia_bateria_horaria,

        "compra_red_horaria":
            compra_red_horaria,

        "excedentes_red_horarios":
            excedentes_red_horarios,
    }


# ==============================================================
# ANALIZAR LAS DOS BATERÍAS
# ==============================================================

# Calcula el caso base y simula las alternativas compatibles para poder compararlas con los mismos perfiles.
def analizar_baterias(
    perfil_consumo,
    perfil_fv,
    inversor,
):

    consumo, fv = ajustar_perfiles(

        normalizar_perfil_horario(
            perfil_consumo
        ),

        perfil_fv,
    )


    balance_base = (
        calcular_balance_sin_bateria(

            consumo,

            fv,
        )
    )


    baterias = obtener_baterias_compatibles(
        inversor
    )

    if not baterias:
        fabricante, modelo = texto_inversor(inversor)
        return {
            'balance_sin_bateria': balance_base,
            'baterias': [],
            'recomendada': None,
            'motivo_recomendacion': (
                f'No hay baterías compatibles en el catálogo para {fabricante} {modelo}.'
            ),
        }


    if len(
        baterias
    ) != 2:

        fabricante, modelo = texto_inversor(
            inversor
        )


        raise ValueError(
            (
                "No se encuentran las dos "
                "baterías configuradas para "
                f"{fabricante} {modelo}."
            )
        )


    candidatos = []


    for bateria in baterias:

        simulacion = simular_bateria(

            consumo,

            fv,

            bateria,

            inversor,
        )


        reduccion_red = max(

            balance_base[
                "compra_red_kwh"
            ]

            -

            simulacion[
                "compra_red_kwh"
            ],

            0.0,
        )


        candidato = deepcopy(
            bateria
        )


        candidato.update(
            simulacion
        )


        candidato[
            "reduccion_compra_red_kwh"
        ] = reduccion_red


        candidato[
            "recomendada"
        ] = False


        candidatos.append(
            candidato
        )


    candidatos.sort(

        key=lambda item:

        item[
            "capacidad_util_kwh"
        ]
    )


    pequena = candidatos[0]

    grande = candidatos[1]


    maximo = max(

        pequena[
            "reduccion_compra_red_kwh"
        ],

        grande[
            "reduccion_compra_red_kwh"
        ],
    )


    # ==========================================================
    # RECOMENDACIÓN ENERGÉTICA
    # ==============================================================

    if maximo <= 0:
        return {
            'balance_sin_bateria': balance_base,
            'baterias': candidatos,
            'recomendada': None,
            'motivo_recomendacion': 'No se recomienda una batería: no reduce la compra de red en este escenario.',
        }

    if (

        pequena[
            "reduccion_compra_red_kwh"
        ]

        >=

        maximo
        *
        UMBRAL_RECOMENDACION
    ):

        recomendada = pequena


        porcentaje = (

            pequena[
                "reduccion_compra_red_kwh"
            ]

            /
            maximo

            *
            100
        )


        motivo = (
            (
                f"Se propone {pequena['modelo']} porque "
                f"con una capacidad menor consigue "
                f"aproximadamente el {porcentaje:.1f}% "
                f"del máximo aprovechamiento energético "
                f"obtenido con la batería mayor."
            )
        )


    else:

        recomendada = grande


        diferencia = (

            grande[
                "reduccion_compra_red_kwh"
            ]

            -

            pequena[
                "reduccion_compra_red_kwh"
            ]
        )


        motivo = (
            (
                f"Se propone {grande['modelo']} porque "
                f"permite evitar aproximadamente "
                f"{diferencia:.0f} kWh/año adicionales "
                f"de compra de electricidad frente a "
                f"la alternativa de menor capacidad."
            )
        )


    for candidato in candidatos:

        candidato[
            "recomendada"
        ] = (

            candidato[
                "id"
            ]

            ==

            recomendada[
                "id"
            ]
        )


    return {

        "balance_sin_bateria":
            balance_base,

        "baterias":
            candidatos,

        "recomendada":
            deepcopy(
                recomendada
            ),

        "motivo_recomendacion":
            motivo,
    }


def comparar_con_una_bateria(perfil_consumo, perfil_fv, inversor):
    """Compara el sistema FV sin batería y con la unidad compatible menor.

    Devuelve el aumento de energía solar que cubre consumo y de autosuficiencia
    al añadir una sola batería compatible con el inversor seleccionado.
    """
    consumo, fv = ajustar_perfiles(
        normalizar_perfil_horario(perfil_consumo), perfil_fv,
    )
    base = calcular_balance_sin_bateria(consumo, fv)
    compatibles = obtener_baterias_compatibles(inversor)
    if not compatibles:
        fabricante, modelo = texto_inversor(inversor)
        raise ValueError(f"No hay batería configurada para {fabricante} {modelo}.")

    equipo = deepcopy(compatibles[0])
    simulacion = simular_bateria(consumo, fv, equipo, inversor)
    candidato = deepcopy(equipo)
    candidato.update(simulacion)
    candidato["numero_unidades"] = 1
    candidato["numero_baterias"] = 1
    if equipo.get("compatibilidad") == "huawei_map0":
        candidato["numero_modulos_bateria"] = 1
    candidato["reduccion_compra_red_kwh"] = max(
        0.0, base["compra_red_kwh"] - simulacion["compra_red_kwh"]
    )
    candidato["autoconsumo_adicional_kwh"] = candidato["reduccion_compra_red_kwh"]
    candidato["mejora_autosuficiencia_pp"] = max(
        0.0, simulacion["autosuficiencia_pct"] - base["autosuficiencia_pct"]
    )

    return {"balance_sin_bateria": base, "baterias": [candidato]}


"""Preparación de escenarios sobre un calendario civil anual de referencia."""

import calendar
from datetime import datetime, timedelta
from math import isfinite





def perfil_pvgis_local(resultado, anio=2026, canarias=False):
    """
    PVGIS usa UTC. Traslada sus horas al calendario local de referencia.

    Se usan 365 x 24 casillas:
    - La hora repetida se suma.
    - La hora inexistente vale cero.
    - Se excluye el 29 de febrero.

    El año meteorológico puede ser diferente del año de referencia.
    """
    fechas = resultado["fechas"]
    energia = resultado["perfil_fv"]

    if len(fechas) != len(energia):
        raise ValueError("Faltan fechas de producción PVGIS.")

    inicio = datetime(anio, 1, 1)

    dias = 366 if calendar.isleap(anio) else 365
    valores = [0.0] * (dias * 24)

    marzo = datetime(anio, 3, 31, 1)
    marzo -= timedelta(days=(marzo.weekday() + 1) % 7)

    octubre = datetime(anio, 10, 31, 1)
    octubre -= timedelta(days=(octubre.weekday() + 1) % 7)

    for texto, valor in zip(fechas, energia):
        fecha = datetime.strptime(texto, "%Y%m%d:%H%M")

        if (fecha.month, fecha.day) == (2, 29):
            continue

        utc = fecha.replace(year=anio, minute=0)

        verano = marzo <= utc < octubre

        desplazamiento = (
            (0 if canarias else 1)
            + int(verano)
        )

        local = utc + timedelta(hours=desplazamiento)

        indice = (
            int((local - inicio).total_seconds() // 3600)
            % len(valores)
        )

        valor = float(valor)

        if not isfinite(valor) or valor < 0:
            raise ValueError("Producción PVGIS no válida.")

        valores[indice] += valor

    if calendar.isleap(anio):
        inicio_febrero_29 = (31 + 28) * 24
        fin_febrero_29 = (31 + 29) * 24

        del valores[inicio_febrero_29:fin_febrero_29]

    if len(energia) not in (8760, 8784):
        raise ValueError(
            "PVGIS debe proporcionar un año completo."
        )

    return valores


# Aproxima el recorte de producción cuando el inversor no puede entregar toda la potencia FV disponible.
def limitar_produccion(perfil, inversor):
    """
    Aproxima el recorte por la potencia nominal AC del inversor.

    La simulación de batería parte de energía después del inversor.
    No representa recuperación DC del recorte de un inversor híbrido.
    """
    limite = float(inversor["potencia_nominal_kw"])

    if limite <= 0:
        raise ValueError(
            "La potencia del inversor debe ser positiva."
        )

    return [
        min(float(valor), limite)
        for valor in perfil
    ]


def preparar_alternativas(
    datos,
    consumo,
    perfil_fv_sin_recorte,
):
    dimensionado = datos["dimensionado"]

    potencia_base = float(
        dimensionado["potencia_kwp"]
    )

    alternativas = []

    for clave, resultado in dimensionado.get(
        "alternativas",
        {},
    ).items():

        if (
            clave == dimensionado["estrategia"]
            or not resultado.get("viable_tejado", True)
        ):
            continue

        if (
            resultado["numero_paneles"]
            == dimensionado["numero_paneles"]
        ):
            continue

        analisis_inversor = seleccionar_inversor(
            dimensionado["modulo"],
            resultado["numero_paneles"],
            resultado["potencia_kwp"],
        )

        seleccion = analisis_inversor["seleccion"]

        if (
            seleccion is None
            or not seleccion["valido_electrico"]
        ):
            continue

        perfil = [
            valor
            * resultado["potencia_kwp"]
            / potencia_base
            for valor in perfil_fv_sin_recorte
        ]

        perfil = limitar_produccion(
            perfil,
            seleccion["inversor"],
        )

        nombre = (
            "Mayor potencia"
            if clave == "mayor_potencia"
            else "Ajustada al balance anual"
        )

        alternativas.append({
            "id": clave,
            "nombre": nombre,
            "numero_paneles": resultado["numero_paneles"],
            "potencia_kwp": resultado["potencia_kwp"],
            "balance": calcular_balance_sin_bateria(
                consumo,
                perfil,
            ),
            "inversor": seleccion["inversor"],
        })

    return alternativas
