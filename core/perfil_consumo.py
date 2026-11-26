# PREPARACIÓN DE LAS CURVAS DE CONSUMO
# Prioriza el CSV cuando hay una curva utilizable; para consumo anual genera una distribución horaria.
# Los cuatro hábitos usan la referencia residencial Barcelona–Datadis 2019–2022.
# Son referencias estimadas de parecido horario; REE queda como respaldo identificado.

import calendar
from datetime import datetime, timedelta
from math import exp, isfinite
import io
import os
import re
import unicodedata
import warnings

import requests
from core.perfiles_barcelona import generar_perfil_barcelona, TIPOS_ESTIMADOS


try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None


# ==============================================================
# PERFIL OFICIAL REE 2026
# ==============================================================

URL_REE_2026 = (
    "https://www.ree.es/sites/default/files/"
    "12_CLIENTES/Documentos/Documentacion-Simel/"
    "propuesta-de-perfiles-iniciales-de-consumo-"
    "y-demanda-de-referencia-2026.xlsx"
)

TIMEOUT_REE = 30

NUM_HORAS_ANIO = 8760


# ==============================================================
# PERFIL DE RESPALDO
# ==============================================================
#
# Solo se utiliza si no se puede descargar/leer el XLSX de REE.
#
# NO se presenta como perfil oficial.
# Es únicamente un perfil residencial estimado.
# ==============================================================

PESOS_HORARIOS_RESPALDO = [
    2.8,  # 00
    2.5,  # 01
    2.3,  # 02
    2.2,  # 03
    2.2,  # 04
    2.4,  # 05
    3.0,  # 06
    4.1,  # 07
    4.8,  # 08
    4.6,  # 09
    4.2,  # 10
    4.1,  # 11
    4.3,  # 12
    4.6,  # 13
    4.5,  # 14
    4.3,  # 15
    4.7,  # 16
    5.4,  # 17
    6.3,  # 18
    7.0,  # 19
    7.5,  # 20
    6.8,  # 21
    5.3,  # 22
    3.9,  # 23
]


FACTORES_MENSUALES_RESPALDO = [
    1.12,  # Enero
    1.08,  # Febrero
    1.00,  # Marzo
    0.93,  # Abril
    0.88,  # Mayo
    0.84,  # Junio
    0.82,  # Julio
    0.84,  # Agosto
    0.90,  # Septiembre
    0.98,  # Octubre
    1.05,  # Noviembre
    1.16,  # Diciembre
]

# Perfil ficticio para demostraciones: picos suaves por la mañana y por la
# tarde-noche. No procede de una vivienda medida ni de los coeficientes REE.
PESOS_PERFIL_EJEMPLO_24H = [
    0.45, 0.35, 0.30, 0.30, 0.35, 0.50,
    0.90, 1.30, 1.20, 0.90, 0.80, 0.80,
    0.90, 0.90, 0.85, 0.85, 1.00, 1.40,
    1.80, 2.00, 2.00, 1.70, 1.30, 0.80,
]


# ==============================================================
# FLOAT SEGURO
# ==============================================================

def _float_seguro(
    valor,
    defecto=None,
):

    if valor is None:
        return defecto

    try:

        if isinstance(
            valor,
            str,
        ):

            valor = (
                valor
                .strip()
                .replace(
                    ".",
                    ".",
                )
                .replace(
                    ",",
                    ".",
                )
            )

        return float(
            valor
        )

    except (
        TypeError,
        ValueError,
    ):

        return defecto


# ==============================================================
# NORMALIZAR TEXTO
# ==============================================================

def _normalizar_texto(
    texto,
):

    if texto is None:
        return ""


    texto = str(
        texto
    ).strip().lower()


    texto = "".join(

        caracter

        for caracter in unicodedata.normalize(
            "NFD",
            texto,
        )

        if unicodedata.category(
            caracter
        )
        !=
        "Mn"
    )


    return texto


# ==============================================================
# NORMALIZAR PERFIL DEL USUARIO
# ==============================================================

def normalizar_perfil_horario(
    perfil,
):

    if perfil is None:

        raise ValueError(
            "No existe perfil horario."
        )


    if hasattr(
        perfil,
        "tolist",
    ):

        perfil = perfil.tolist()


    if not isinstance(
        perfil,
        (
            list,
            tuple,
        ),
    ):

        raise ValueError(
            "El perfil horario debe ser una lista."
        )


    claves_posibles = (

        "consumo_kwh",
        "consumo",
        "energia_kwh",
        "energia",
        "kwh",
        "valor",
        "value",
    )


    resultado = []


    for indice, item in enumerate(
        perfil
    ):

        # ======================================================
        # VALOR DIRECTO
        # ==============================================================

        if isinstance(
            item,
            (
                int,
                float,
            ),
        ):

            valor = float(
                item
            )


        # ======================================================
        # DICCIONARIO
        # ==============================================================

        elif isinstance(
            item,
            dict,
        ):

            valor = None


            for clave in claves_posibles:

                if clave in item:

                    valor = _float_seguro(
                        item.get(
                            clave
                        )
                    )


                    if valor is not None:
                        break


            if valor is None:

                raise ValueError(
                    (
                        "No se encuentra el consumo "
                        f"del registro {indice + 1}."
                    )
                )


        else:

            raise ValueError(
                (
                    "Formato de consumo no reconocido "
                    f"en el registro {indice + 1}."
                )
            )


        if not isfinite(valor) or valor < 0:
            raise ValueError(f'Consumo no válido en el registro {indice + 1}.')
        resultado.append(

            max(
                0.0,
                valor,
            )
        )


    if not resultado:

        raise ValueError(
            "El perfil horario está vacío."
        )


    return resultado


# ==============================================================
# EXTRAER AÑO
# ==============================================================

def extraer_anio_fecha(
    fecha,
):

    if fecha is None:
        return None


    if hasattr(
        fecha,
        "year",
    ):

        try:

            return int(
                fecha.year
            )

        except Exception:

            pass


    coincidencia = re.search(

        r"(19\d{2}|20\d{2})",

        str(
            fecha
        ),
    )


    if coincidencia:

        return int(
            coincidencia.group(1)
        )


    return None


# ==============================================================
# EXTRAER COEFICIENTES P2.0TD DEL XLSX
# ==============================================================

def _extraer_coeficientes_p20td(
    contenido_xlsx,
):

    if load_workbook is None:

        raise RuntimeError(
            (
                "No está instalado openpyxl. "
                "Ejecuta: python -m pip install openpyxl"
            )
        )


    # El XLSX oficial define un área de impresión con columnas completas.
    # openpyxl avisa al leerla, pero aquí solo se consultan las celdas de datos.
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message=r"Print area cannot be set to Defined name:.*",
            category=UserWarning,
        )
        libro = load_workbook(
            io.BytesIO(contenido_xlsx),
            read_only=True,
            data_only=True,
        )


    # ==========================================================
    # BUSCAR LA COLUMNA P2.0TD
    # ==============================================================

    for hoja in libro.worksheets:

        columna_p20td = None
        fila_inicio = None


        limite_busqueda = min(
            hoja.max_row,
            100,
        )


        for numero_fila, fila in enumerate(

            hoja.iter_rows(
                min_row=1,
                max_row=limite_busqueda,
                values_only=True,
            ),

            start=1,
        ):

            for numero_columna, celda in enumerate(

                fila,

                start=1,
            ):

                texto = _normalizar_texto(
                    celda
                )


                if "p2.0td" in texto:

                    columna_p20td = (
                        numero_columna
                    )

                    fila_inicio = (
                        numero_fila
                    )

                    break


            if columna_p20td is not None:
                break


        if columna_p20td is None:
            continue


        # ======================================================
        # LEER LOS 8760 COEFICIENTES
        # ==============================================================

        coeficientes = []


        for fila in hoja.iter_rows(

            min_row=(
                fila_inicio
                +
                1
            ),

            min_col=columna_p20td,

            max_col=columna_p20td,

            values_only=True,
        ):

            valor = _float_seguro(
                fila[0]
            )


            if valor is None:
                continue


            if valor < 0:
                continue


            coeficientes.append(
                valor
            )


            if (
                len(
                    coeficientes
                )
                ==
                NUM_HORAS_ANIO
            ):

                break


        if (
            len(
                coeficientes
            )
            ==
            NUM_HORAS_ANIO
        ):

            return coeficientes


    raise ValueError(
        (
            "No se han encontrado los 8760 "
            "coeficientes P2.0TD en el fichero REE."
        )
    )


# ==============================================================
# DESCARGAR PERFIL REE
# ==============================================================

def obtener_coeficientes_ree_2026():

    ruta_cache = os.path.join(

        "datos",

        "cache",

        "perfil_ree_2026.xlsx",
    )


    os.makedirs(

        os.path.dirname(
            ruta_cache
        ),

        exist_ok=True,
    )


    contenido = None


    # ==========================================================
    # USAR CACHE SI EXISTE
    # ==============================================================

    if os.path.exists(
        ruta_cache
    ):

        with open(
            ruta_cache,
            "rb",
        ) as archivo:

            contenido = archivo.read()


        try:

            return (
                _extraer_coeficientes_p20td(
                    contenido
                )
            )

        except Exception:

            contenido = None


    # ==========================================================
    # DESCARGAR DE REE
    # ==============================================================

    respuesta = requests.get(

        URL_REE_2026,

        timeout=TIMEOUT_REE,
    )


    respuesta.raise_for_status()


    contenido = respuesta.content


    # ==========================================================
    # GUARDAR CACHE
    # ==============================================================

    with open(
        ruta_cache,
        "wb",
    ) as archivo:

        archivo.write(
            contenido
        )


    return (
        _extraer_coeficientes_p20td(
            contenido
        )
    )


# ==============================================================
# ESCALAR COEFICIENTES A CONSUMO ANUAL
# ==============================================================

# Convierte pesos relativos en kWh: se normaliza su suma y se multiplica por el consumo anual declarado.
def _escalar_coeficientes(
    coeficientes,
    consumo_anual_kwh,
):

    total = sum(
        coeficientes
    )


    if total <= 0:

        raise ValueError(
            "El perfil de referencia no es válido."
        )


    factor = (

        float(
            consumo_anual_kwh
        )

        /

        total
    )


    return [

        max(
            0.0,
            coeficiente
            *
            factor,
        )

        for coeficiente
        in coeficientes
    ]


# ==============================================================
# PERFIL DE RESPALDO
# ==============================================================

def generar_perfil_respaldo(
    consumo_anual_kwh,
):

    pesos = []


    for mes in range(
        1,
        13,
    ):

        dias = calendar.monthrange(
            2026,
            mes,
        )[1]


        factor_mes = (
            FACTORES_MENSUALES_RESPALDO[
                mes - 1
            ]
        )


        for _ in range(
            dias
        ):

            for peso_hora in (
                PESOS_HORARIOS_RESPALDO
            ):

                pesos.append(

                    peso_hora
                    *
                    factor_mes
                )


    return _escalar_coeficientes(

        pesos,

        consumo_anual_kwh,
    )


# ==============================================================
# PERFIL RESIDENCIAL ESTIMADO
# ==============================================================

# Intenta usar la referencia horaria REE; si la consulta falla, devuelve una curva de respaldo identificada como estimada.
def generar_perfil_residencial_estimado(
    consumo_anual_kwh,
):

    consumo_anual_kwh = float(
        consumo_anual_kwh
    )


    if consumo_anual_kwh <= 0:

        raise ValueError(
            "El consumo anual debe ser mayor que 0."
        )


    # ==========================================================
    # INTENTAR PERFIL OFICIAL REE
    # ==============================================================

    try:

        coeficientes = (
            obtener_coeficientes_ree_2026()
        )


        perfil = _escalar_coeficientes(

            coeficientes,

            consumo_anual_kwh,
        )


        return {

            "perfil_horario":
                perfil,

            "origen":
                "REE_P2.0TD_2026",

            "descripcion":
                (
                    "Perfil residencial de referencia "
                    "P2.0TD 2026 escalado al consumo anual."
                ),

            "estimado":
                True,

            "anio_referencia":
                2026,

            "fuente":
                URL_REE_2026,

            "numero_registros":
                len(
                    perfil
                ),
        }


    except Exception as error:

        # ======================================================
        # RESPALDO PARA QUE LA APP SIGA FUNCIONANDO
        # ==============================================================

        perfil = generar_perfil_respaldo(
            consumo_anual_kwh
        )


        return {

            "perfil_horario":
                perfil,

            "origen":
                "PERFIL_RESIDENCIAL_RESPALDO",

            "descripcion":
                (
                    "Perfil residencial estimado de respaldo. "
                    "No se ha podido cargar el perfil REE."
                ),

            "estimado":
                True,

            "anio_referencia":
                2026,

            "fuente":
                None,

            "error_ree":
                str(
                    error
                ),

            "numero_registros":
                len(
                    perfil
                ),
        }


# ==============================================================
# RESOLVER PERFIL PARA EL PASO DE BATERÍAS
# ==============================================================

def obtener_perfil_consumo(
    consumo,
):

    perfil_real = consumo.get(
        "perfil_horario"
    )


    # ==========================================================
    # PERFIL REAL DEL CSV
    # ==============================================================

    if perfil_real is not None:

        perfil = preparar_perfil_csv_anual(
            perfil_real
        )

        es_periodo_anual = consumo.get('es_periodo_anual', True)
        dias_periodo = consumo.get('dias_periodo')
        descripcion = (
            'Perfil horario medido del usuario.'
            if es_periodo_anual
            else (
                f'Perfil horario extrapolado desde {dias_periodo} días medidos; '
                'la estimación anual no incluye variaciones estacionales.'
            )
        )


        return {

            "perfil_horario":
                perfil,

            "origen":
                "CSV_REAL",

            "descripcion": descripcion,

            "estimado":
                not es_periodo_anual,

            "anio_referencia":
                extraer_anio_fecha(
                    consumo.get(
                        "fecha_inicial"
                    )
                ),

            "numero_registros":
                len(
                    perfil
                ),
        }


    # ==========================================================
    # PERFIL ESTIMADO
    # ==============================================================

    consumo_anual = consumo.get(
        "consumo_anual_kwh"
    )


    if (
        consumo_anual is None

        or

        float(
            consumo_anual
        )
        <=
        0
    ):

        raise ValueError(
            (
                "No existe un perfil horario ni "
                "un consumo anual válido."
            )
        )


    return generar_perfil_residencial_estimado(
        consumo_anual
    )


# ==============================================================
# PERFIL MEDIO DE 24 HORAS
# ==============================================================

# Prepara el calendario anual a partir del periodo disponible; conviene distinguir un CSV completo de uno parcial al explicarlo.
def preparar_perfil_csv_anual(registros):
    """Prepara un perfil anual desde un CSV completo o un periodo parcial.

    Para periodos parciales de al menos siete días completos, extrapola un
    año representativo promediando cada hora por día de la semana.
    """
    valores = normalizar_perfil_horario(registros)
    if not all(isinstance(r, dict) and r.get('fecha') for r in registros):
        if len(valores) not in (8760, 8784):
            raise ValueError('Se necesita un año completo desde el 1 de enero.')
        return valores
    from core.consumo import convertir_fecha
    fechas = [convertir_fecha(r['fecha']) for r in registros]
    if any(f is None for f in fechas) or len({f.year for f in fechas}) != 1:
        raise ValueError('Las fechas deben pertenecer a un único año.')
    anio = fechas[0].year
    try:
        horas = [int(r['hora']) for r in registros]
    except (TypeError, ValueError, KeyError):
        raise ValueError('El CSV debe incluir horas numéricas (0..23 o 1..24).')
    base = 0 if 0 in horas else 1
    marzo, octubre = datetime(anio, 3, 31), datetime(anio, 10, 31)
    marzo -= timedelta(days=(marzo.weekday() + 1) % 7)
    octubre -= timedelta(days=(octubre.weekday() + 1) % 7)
    if base == 0 and any(h < 0 or h > 23 for h in horas):
        if 24 in horas:
            raise ValueError('horas 0 y 24 mezcladas; usa 0–23 o 1–24.')
        raise ValueError('horas fuera de rango; usa 0–23 o 1–24.')
    if base == 1 and any(h < 1 or h > 25 for h in horas):
        raise ValueError('horas fuera de rango; usa 0–23 o 1–24.')

    # Algunas distribuidoras numeran 1..25 el último domingo de octubre:
    # los bloques 3 y 4 corresponden a la misma hora local repetida.
    usa_hora_25 = 25 in horas
    if usa_hora_25:
        horas_cambio = [h for fecha, h in zip(fechas, horas) if fecha == octubre.date()]
        if (any(fecha != octubre.date() for fecha, h in zip(fechas, horas) if h == 25)
                or len(horas_cambio) != 25
                or set(horas_cambio) != set(range(1, 26))):
            raise ValueError('la hora 25 solo es válida en el cambio horario de octubre.')

    casillas, repetidas = {}, []
    horas_locales = []
    for fecha, hora, valor in zip(fechas, horas, valores):
        hora_local = hora - 2 if usa_hora_25 and fecha == octubre.date() and hora >= 4 else hora - base
        horas_locales.append(hora_local)
        clave = datetime(fecha.year, fecha.month, fecha.day, hora_local)
        if clave in casillas:
            repetidas.append(clave)
        casillas[clave] = casillas.get(clave, 0.0) + valor
    inicio = datetime(anio, 1, 1)
    esperadas = [inicio + timedelta(hours=i) for i in range((366 if calendar.isleap(anio) else 365) * 24)]
    huecos = [f for f in esperadas if f not in casillas]
    if not huecos and not repetidas:
        return [casillas[f] for f in esperadas]

    fechas_muestra = sorted({fecha for fecha in fechas})
    dias_muestra = (fechas_muestra[-1] - fechas_muestra[0]).days + 1
    es_anual = 330 <= dias_muestra <= 370

    if not es_anual:
        if dias_muestra < 7:
            raise ValueError('Para estimar el perfil anual se necesitan al menos 7 días horarios completos.')
        if len(fechas_muestra) != dias_muestra:
            raise ValueError('El CSV parcial tiene días ausentes; carga un periodo continuo y completo.')
        for fecha in fechas_muestra:
            horas_dia = [clave.hour for clave in casillas if clave.date() == fecha]
            if len(horas_dia) != 24 or set(horas_dia) != set(range(24)):
                raise ValueError('El CSV parcial debe incluir las 24 horas de cada día.')

        muestras_por_dia_hora = {}
        for fecha, hora_local, valor in zip(fechas, horas_locales, valores):
            clave = (fecha.weekday(), hora_local)
            muestras_por_dia_hora.setdefault(clave, []).append(valor)
        medias = {
            clave: sum(muestras) / len(muestras)
            for clave, muestras in muestras_por_dia_hora.items()
        }
        if len(medias) != 7 * 24:
            raise ValueError('El periodo no contiene suficientes datos para representar todos los días de la semana.')

        total_horas = (366 if calendar.isleap(anio) else 365) * 24
        return [
            medias[(hora.weekday(), hora.hour)]
            for hora in (inicio + timedelta(hours=i) for i in range(total_horas))
        ]

    if (len(huecos) > 1 or any(f.date() != marzo.date() or f.hour not in (1, 2) for f in huecos)
            or len(repetidas) > 1 or any(f.date() != octubre.date() or f.hour not in (1, 2) for f in repetidas)):
        raise ValueError('El CSV anual contiene horas ausentes o duplicadas fuera del cambio horario.')
    return [casillas.get(f, 0.0) for f in esperadas]


# Redistribuye el consumo según el hábito elegido y vuelve a ajustar la suma al consumo anual.
# Si la curva procede de un CSV real válido, se devuelve sin aplicar los hábitos sintéticos.
def obtener_perfil_personalizado(consumo, tipo='referencia'):
    origen = consumo.get('origen_dato')
    hogar = (consumo.get('estimacion_hogar') if origen == 'estimado'
             else consumo.get('referencia_hogar') if origen in ('manual', 'archivo') else None)
    if (tipo in TIPOS_ESTIMADOS and hogar and consumo.get('perfil_horario') is None):
        from core.estimacion_consumo import estimar_consumo_hogar, distribuir_estimacion_hogar
        estimacion = estimar_consumo_hogar(hogar['configuracion'])
        factor_hogar = 1.0
        if origen in ('manual', 'archivo'):
            # El dato anual guardado manda. Se calibran las proporciones del
            # hogar y climatización, sin promediar ni sumar dos consumos.
            anual = float(consumo.get('consumo_anual_kwh') or 0)
            if not isfinite(anual) or anual <= 0:
                raise ValueError('Guarda un consumo anual positivo para ajustar el hogar.')
            factor_hogar = anual / estimacion['consumo_anual_kwh']
            estimacion = dict(estimacion, consumo_anual_kwh=anual,
                **{clave: estimacion[clave] * factor_hogar
                   for clave in ('base_kwh', 'aire_kwh', 'calefaccion_kwh')})
        # Genera la base una sola vez y distribuye los equipos en sus meses.
        base = dict(consumo, origen_dato='base_estimada', consumo_anual_kwh=estimacion['base_kwh'])
        info = obtener_perfil_personalizado(base, tipo)
        info['perfil_horario'] = distribuir_estimacion_hogar(
            info['perfil_horario'], estimacion, info.get('anio_referencia') or 2026)
        info['consumo_anual_kwh'] = estimacion['consumo_anual_kwh']
        info['estimacion_hogar'] = estimacion
        info['ajuste_hogar'] = {'modelo': 'reparto_hogar_calibrado_v1',
                               'factor_calibracion': factor_hogar, 'total_guardado': origen != 'estimado'}
        info['descripcion'] += (' Reparto del hogar ajustado al consumo anual guardado; sin sumar consumos.'
                                if origen != 'estimado' else ' Consumo estimado por hogar.')
        info['descripcion'] += ' Climatización con reparto estacional supuesto, no medido.'
        return info
    # La misma referencia alimenta tanto las gráficas como la simulación.
    # Se respeta la prioridad del CSV real; en los cuatro hábitos se usa la
    # media histórica local, sin depender de una descarga al abrir la pantalla.
    error_referencia = None
    if tipo in TIPOS_ESTIMADOS and consumo.get('perfil_horario') is None:
        try:
            return generar_perfil_barcelona(consumo.get('consumo_anual_kwh'), tipo)
        except (OSError, ValueError, KeyError, TypeError) as error:
            error_referencia = str(error)
    try:
        info = obtener_perfil_consumo(consumo)
    except ValueError as error:
        if consumo.get('perfil_horario') is None:
            raise

        consumo_anual = consumo.get('consumo_anual_kwh')
        if consumo_anual is None or float(consumo_anual) <= 0:
            raise

        info = generar_perfil_residencial_estimado(consumo_anual)
        info = dict(info)
        info['error_perfil_csv'] = str(error)
        info['descripcion'] = (
            'El CSV horario no se pudo interpretar. Se usa un perfil '
            'estimado y se conserva el consumo anual indicado.'
        )

    if info['origen'] == 'CSV_REAL' or tipo == 'referencia':
        return info
    if tipo == 'ejemplo':
        anio = info.get('anio_referencia') or 2026
        pesos = PESOS_PERFIL_EJEMPLO_24H * (366 if calendar.isleap(anio) else 365)
        perfil = _escalar_coeficientes(pesos, sum(info['perfil_horario']))
        info = dict(info)
        info.update(
            perfil_horario=perfil,
            origen='PERFIL_EJEMPLO_INVENTADO',
            descripcion=(
                'Perfil ficticio de demostración, con picos por la mañana y la tarde-noche. '
                'No procede de una vivienda medida ni de REE; conserva el consumo anual indicado.'
            ),
            estimado=True,
            fuente=None,
            tipo_perfil=tipo,
            numero_registros=len(perfil),
        )
        if info.get('error_perfil_csv'):
            info['descripcion'] = (
                'El CSV horario no se pudo interpretar. Se usa un perfil ficticio de demostración '
                'con picos por la mañana y la tarde-noche; se conserva el consumo anual indicado.'
            )
        return info

    # Escenarios orientativos sobre la curva residencial REE. Los horarios
    # describen hábitos plausibles, no son segmentos medidos por REE. Se usan
    # curvas suaves para evitar escalones horarios artificiales y luego se
    # conserva exactamente el consumo anual declarado.
    perfil = info['perfil_horario']
    def campana(hora, centro, amplitud, anchura):
        distancia = min((hora - centro) % 24, (centro - hora) % 24)
        return amplitud * exp(-0.5 * (distancia / anchura) ** 2)

    modificadores_por_perfil = {
        # Más actividad diurna, con el máximo alrededor de las horas centrales.
        'diurno': lambda h: 1.0 + campana(h, 14, 0.34, 3.0) - campana(h, 3, 0.10, 3.5),
        # Más uso al llegar a casa; la actividad diurna baja ligeramente.
        'nocturno': lambda h: 1.0 + campana(h, 20, 0.40, 2.5) - campana(h, 13, 0.16, 3.5),
        # Dos aumentos moderados alrededor de los horarios de entrada/salida.
        'turnos': lambda h: 1.0 + campana(h, 7.5, 0.23, 1.8) + campana(h, 19, 0.27, 2.0) - campana(h, 13, 0.12, 2.5),
        # Consumo doméstico más constante durante la jornada en casa.
        'teletrabajo': lambda h: 1.0 + campana(h, 13, 0.24, 4.2) + campana(h, 9, 0.08, 1.8),
    }

    descripciones = {
        'nocturno': 'una demanda concentrada entre las 18:00 y la medianoche',
        'diurno': 'una demanda concentrada entre las 09:00 y las 17:00',
        'turnos': 'dos picos de demanda, por la mañana y al final de la tarde',
        'teletrabajo': 'una demanda repartida durante la jornada y algo al anochecer',
    }
    if tipo not in modificadores_por_perfil:
        raise ValueError('Tipo de perfil desconocido.')
    modificador = modificadores_por_perfil[tipo]
    pesos = [valor * modificador(i % 24) for i, valor in enumerate(perfil)]
    info = dict(info)
    nombre_base = (
        'la referencia residencial P2.0TD de REE'
        if info.get('origen') == 'REE_P2.0TD_2026'
        else 'el perfil residencial estimado de respaldo'
    )
    info.update(perfil_horario=_escalar_coeficientes(pesos, sum(perfil)),
                origen='PERFIL_ESCENARIO_ESTIMADO',
                descripcion=(
                    f'Escenario orientativo con {descripciones[tipo]}, basado en {nombre_base}. '
                    'La distribución horaria es una simulación plausible, no una medición de ese hábito; '
                    'conserva el consumo anual y no sustituye a una curva medida del hogar.'
                ),
                tipo_perfil=tipo, estimado=True)
    if error_referencia:
        info['error_referencia'] = error_referencia
        info['descripcion'] += ' No se pudo cargar Barcelona–Datadis; se utiliza el respaldo indicado.'
    if info.get('error_perfil_csv'):
        info['descripcion'] = (
            'El CSV horario no se pudo interpretar. Se usa un perfil sintético '
            f'con {descripciones[tipo]}; se conserva el consumo anual indicado.'
        )
    return info


# Agrupa todos los registros por hora del día y divide cada suma por su número de registros.
# El resultado es una media de 24 horas, no la curva de un día concreto.
def calcular_perfil_medio_24h(
    perfil,
):

    perfil = normalizar_perfil_horario(
        perfil
    )


    acumulado = [
        0.0
        for _ in range(
            24
        )
    ]


    contador = [
        0
        for _ in range(
            24
        )
    ]


    for indice, valor in enumerate(
        perfil
    ):

        hora = (
            indice
            %
            24
        )


        acumulado[
            hora
        ] += valor


        contador[
            hora
        ] += 1


    return [

        (
            acumulado[
                hora
            ]

            /

            contador[
                hora
            ]

            if contador[
                hora
            ]
            >
            0

            else 0.0
        )

        for hora in range(
            24
        )
    ]
