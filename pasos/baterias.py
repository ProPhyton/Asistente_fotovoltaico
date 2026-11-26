# PASO 4: PERFIL DE CONSUMO Y ANÁLISIS DE BATERÍA
# Presenta las curvas y coordina la simulación con la producción local y el equipo dimensionado.
# Distingue compatibilidad técnica, beneficio energético y rentabilidad económica.
# La batería seleccionada en este paso determina si se incluye su coste en el balance final.

import asyncio
import calendar
import math
import os
import tempfile
import uuid
import copy
from core.ranura_guardado import firma_entrada_analisis
from core.baterias import actualizar_seleccion_bateria
from pathlib import Path
from datetime import datetime, timedelta
from core.sol_local import consultar_sol_local
from core.estimacion_consumo import MODELO_HOGAR
import flet as ft
from ui.estilos import degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono
from core.baterias import perfil_pvgis_local, limitar_produccion, preparar_alternativas
from core.perfil_consumo import obtener_perfil_personalizado
from core.perfiles_barcelona import MODELO_PERFIL, FUENTE_BARCELONA, FUENTE_BARCELONA_ORIGINAL, FUENTE_BARCELONA_CATALOGO, enlace_informacion_perfil
from core.perfil_consumo import preparar_perfil_csv_anual, normalizar_perfil_horario
from core.consumo import leer_consumo_csv, convertir_fecha

from core.perfil_consumo import (
    obtener_perfil_consumo,
    extraer_anio_fecha,
    calcular_perfil_medio_24h,
)

from core.baterias import (
    obtener_inversor_dimensionado,
    consultar_pvgis_horario,
    ajustar_perfiles,
    analizar_baterias,
    calcular_balance_sin_bateria,
    simular_bateria,
    EFICIENCIA_CARGA,
    EFICIENCIA_DESCARGA,
    SOC_INICIAL_PCT,
)
from core.precios_mercado import precio_bateria, estimar_presupuesto, VERSION_PRECIOS, referencia_precio
from core.economia import calcular_escenario
from datos.tarifas import OCTOPUS_SOLAR, VERSION_TARIFA

from ui.botones_burbuja import (
    crear_boton_burbuja,
    actualizar_estado_boton_burbuja,
)
from ui.estilos import CapsulaVidrio
from ui.grafica_consumo_anual import crear_vista_consumo_anual


# ==============================================================
# COLORES
# ==============================================================

VERDE = "#16A34A"
VERDE_OSCURO = "#15803D"
VERDE_CLARO = "#ECFDF5"

AZUL = "#2563EB"
AZUL_CLARO = "#EFF6FF"

NARANJA = "#EA580C"
NARANJA_CLARO = "#FFF7ED"

MORADO = "#7C3AED"
MORADO_CLARO = "#F5F3FF"

ROJO = "#DC2626"

TEXTO = "#111827"
GRIS = "#64748B"

BORDE = "#E5E7EB"
BLANCO = "#FFFFFF"


# ==============================================================
# FORMATO
# ==============================================================

def formato(
    valor,
    decimales=1,
):

    try:

        valor = float(
            valor
        )

    except Exception:

        valor = 0.0


    return (

        f"{valor:,.{decimales}f}"

        .replace(
            ",",
            "X",
        )

        .replace(
            ".",
            ",",
        )

        .replace(
            "X",
            ".",
        )
    )


def resumir_amortizacion_bateria(candidato):
    """Explica el retorno simple con el mismo ahorro neto de la simulación.

    El plazo es informativo y no limita la elección del usuario.
    El ahorro ya descuenta la compensación solar que se deja de cobrar.
    """
    coste = float(candidato.get('coste_estimado_equipo_eur') or precio_bateria(candidato) or 0)
    ahorro = float(candidato.get('ahorro_anual_bateria_eur') or 0)
    horizonte = float(candidato.get('horizonte_analisis_anios') or 8)
    retorno = coste / ahorro if coste > 0 and ahorro > 0 else None
    if coste <= 0:
        texto = 'Falta un precio válido del equipo para calcular su recuperación.'
    elif ahorro <= 0:
        texto = ('Con la tarifa y tu perfil actuales, la batería no genera ahorro adicional positivo. '
                 'Por eso no hay un plazo de recuperación calculable para su coste.')
    else:
        texto = (f'Con {formato(ahorro, 2)} € de ahorro adicional al año, recuperar '
                 f'{formato(coste, 2)} € del equipo requeriría unos {formato(retorno, 1)} años. '
                 'El usuario decide si esa inversión le interesa.')
    return {'coste': coste, 'ahorro': ahorro, 'retorno': retorno,
            'horizonte': horizonte, 'texto': texto}


def elegir_referencia_almacenamiento(candidatos, recomendada=None):
    """Elige entre capacidades ya simuladas; nunca altera la elección del usuario.

    Muestra la menor capacidad como ejemplo de los flujos antes de elegir.
    Todos los modelos se comparan en el apartado de elección del usuario.
    No calcula un óptimo continuo ni convierte esta referencia en una compra.
    """
    validas = [c for c in candidatos
               if math.isfinite(float(c.get('energia_desde_bateria_kwh') or 0))
               and float(c.get('energia_desde_bateria_kwh') or 0) > 0.01
               and float(c.get('capacidad_util_kwh') or 0) > 0]
    if not validas:
        return None
    return min(validas, key=lambda c: float(c.get('capacidad_util_kwh') or 0))


def crear_resumen_bateria_compatible(candidatos, recomendada=None, nombre_inversor='',
                                     abrir_ficha=None):
    """Presenta una sola propuesta entre los modelos compatibles simulados.

    Reutiliza el criterio de selección existente: primero la recomendación
    económica; si no la hay, mejor coste por energía realmente aprovechada.
    No añade una batería al presupuesto ni sustituye la decisión económica.
    """
    referencia = elegir_referencia_almacenamiento(candidatos, recomendada)
    if not referencia:
        mensaje = ('No hay una batería compatible en el catálogo para tu inversor.'
                   if not candidatos else
                   'La simulación no encuentra energía solar aprovechable para una batería.')
        return CapsulaVidrio(
            key='bateria_compatible_sugerida', padding=14, border_radius=20, tinte=MORADO,
            content=ft.Column([
                ft.Text('Sin batería propuesta', size=16, weight=ft.FontWeight.BOLD, color=MORADO),
                ft.Text(mensaje, size=14, color=TEXTO),
            ], spacing=6, tight=True), data={'referencia_id': None},
        )
    nombre = ' '.join(str(referencia.get(k) or '').strip()
                      for k in ('fabricante', 'modelo')).strip()
    rentable = bool(referencia.get('rentable_con_coste_equipo') or referencia.get('recomendada'))
    motivo = ('Consulta los modelos y elige según tu inversión y uso.' if rentable else
              'Es una referencia para explicar los flujos; puedes elegir cualquiera de los modelos compatibles.')
    if nombre_inversor:
        motivo = f'Compatible con {nombre_inversor}. ' + motivo
    controles = [
        ft.Text('Ejemplo de menor capacidad', size=15, weight=ft.FontWeight.BOLD, color=MORADO),
        ft.Row([
            ft.Text(nombre, size=17, weight=ft.FontWeight.BOLD, color=TEXTO, expand=True),
            *([CapsulaVidrio(
                width=116, height=30, border_radius=15, alignment=ft.Alignment.CENTER,
                tinte=MORADO, on_click=abrir_ficha,
                content=ft.Row([
                    ft.Icon(ft.Icons.OPEN_IN_NEW_ROUNDED, size=14, color=MORADO),
                    ft.Text('Ficha oficial', size=12, color=MORADO),
                ], spacing=5, tight=True),
            )] if abrir_ficha and referencia.get('url_especificaciones') else []),
        ], spacing=8),
        ft.Text(f"{formato(referencia.get('capacidad_util_kwh'), 1)} kWh útiles de capacidad · "
                f"{formato(referencia.get('energia_desde_bateria_kwh'), 0)} kWh/año de aporte estimado",
                size=14, color='#5B21B6', weight=ft.FontWeight.BOLD),
        ft.Text(motivo, size=14, color=TEXTO),
        ft.Text('Consulta su ahorro y amortización en el paso 2.', size=13, color=GRIS),
    ]
    return CapsulaVidrio(
        key='bateria_compatible_sugerida', padding=14, border_radius=20, tinte=MORADO,
        content=ft.Column(controles, spacing=7, tight=True),
        data={'referencia_id': referencia.get('id')},
    )


def crear_resumen_flujos_bateria(bateria, elegida=False, balance_sin_bateria=None):
    """Expone los flujos simulados sin seleccionar equipo ni cambiar balances."""
    def energia(clave):
        try:
            valor = float(bateria[clave])
        except (KeyError, TypeError, ValueError):
            return None
        return valor if math.isfinite(valor) and valor >= 0 else None

    entrada = energia('excedentes_aprovechados_kwh')
    entregada = energia('energia_desde_bateria_kwh')
    capacidad = energia('capacidad_util_kwh')
    final = energia('soc_final_kwh')
    inicial = capacidad * SOC_INICIAL_PCT if capacidad is not None else None
    perdidas = None
    if None not in (entrada, entregada, inicial, final):
        # Entrada = entrega + pérdidas + variación del almacenamiento.
        diferencia = entrada - entregada - (final - inicial)
        if diferencia >= -1e-7:
            perdidas = max(0.0, diferencia)

    def indicador(titulo, valor):
        return ft.Container(col={'xs': 12, 'md': 4}, content=CapsulaVidrio(
            padding=12, border_radius=18, tinte=MORADO,
            content=ft.Column([
                ft.Text(titulo, size=12, color=GRIS),
                ft.Text(f'{formato(valor, 2)} kWh/año' if valor is not None else 'Sin dato',
                        size=17, weight=ft.FontWeight.BOLD, color='#5B21B6'),
            ], spacing=5, tight=True),
        ))

    nombre = ' '.join(str(bateria.get(k) or '').strip()
                      for k in ('fabricante', 'modelo')).strip() or 'la batería evaluada'
    descripcion = 'Simulación con ' + nombre
    if capacidad is not None:
        descripcion += f' · {formato(capacidad, 2)} kWh útiles'
    contexto = (
        'Configuración actual: con esta batería. Los flujos corresponden a su simulación.'
        if elegida else
        'Configuración actual: sin batería. Estos valores muestran una alternativa simulada '
        'y no se añaden al balance sin almacenamiento.'
    )
    controles = [
        ft.Text('Energía de carga y descarga', size=16, weight=ft.FontWeight.BOLD, color=MORADO),
        ft.Text(descripcion, size=14, color=TEXTO),
        ft.ResponsiveRow([
            indicador('Excedentes solares enviados a la batería', entrada),
            indicador('Energía entregada al consumo', entregada),
            indicador('Pérdidas de almacenamiento', perdidas),
        ], spacing=10, run_spacing=10),
        ft.Text('La entrada es la energía solar destinada a cargarla; el aporte al consumo '
                'es la energía que entrega después de las pérdidas de carga y descarga.',
                size=13, color=GRIS),
    ]
    try:
        red_sin = float((balance_sin_bateria or {})['compra_red_kwh'])
    except (KeyError, TypeError, ValueError):
        red_sin = None
    red_con = energia('compra_red_kwh')
    if (red_sin is not None and math.isfinite(red_sin) and red_sin >= 0
            and red_con is not None and entregada is not None
            and math.isclose(red_sin - entregada, red_con, abs_tol=1e-6)):
        controles.append(ft.Text(
            f'Compras a la red con esta batería: {formato(red_con, 2)} kWh/año.',
            size=14, weight=ft.FontWeight.BOLD, color=MORADO,
            key='compras_con_bateria'))
    if final is not None and final > 0.005:
        controles.append(ft.Text(
            f'Al finalizar la simulación quedarían {formato(final, 2)} kWh almacenados; '
            'esa energía no se cuenta como pérdida.', size=13, color=GRIS))
    controles.append(ft.Text(contexto, size=13, color=TEXTO))
    return CapsulaVidrio(
        key='flujos_energia_bateria', padding=16, border_radius=20, tinte=MORADO,
        content=ft.Column(controles, spacing=10, tight=True),
        data={'referencia_id': bateria.get('id'), 'bateria_elegida': bool(elegida),
              'entrada_kwh': entrada, 'entregada_kwh': entregada, 'perdidas_kwh': perdidas},
    )


def crear_barra_excedentes(excedentes_kwh, bateria=None, elegida=False):
    """Reparte el excedente anual entre entrada a batería y vertido a red.

    Usa la energía de carga de la simulación, no la capacidad de la batería
    ni la energía entregada después de las pérdidas. No es un estado de carga.
    """
    total = max(0.0, float(excedentes_kwh or 0))
    referencia = bateria or {}
    entrada = referencia.get('excedentes_aprovechados_kwh')
    if entrada is None:
        restante = referencia.get('excedentes_restantes_kwh')
        entrada = max(0.0, total - float(restante)) if restante is not None else 0.0
    entrada = min(total, max(0.0, float(entrada)))
    vertido = total - entrada
    proporcion = entrada / total if total > 0 else 0.0
    # Ambos segmentos comparten ancho disponible; se omiten los vacíos y se
    # mantiene una altura fija para que no crezca dentro del scroll de Flet.
    segmentos = [
        ft.Container(expand=max(1, round(fraccion * 10000)), height=20, bgcolor=color)
        for fraccion, color in ((proporcion, MORADO), (1 - proporcion, '#D8C9F5'))
        if total > 0 and fraccion > 0
    ]

    def leyenda(etiqueta, valor, porcentaje, color):
        return ft.Container(col={'xs': 12, 'md': 6}, content=ft.Column(controls=[
            ft.Row(controls=[
                ft.Container(width=10, height=10, border_radius=5, bgcolor=color),
                ft.Text(etiqueta, size=13, color=TEXTO),
            ], spacing=6, tight=True),
            ft.Text(f'{formato(valor, 0)} kWh/año · {formato(porcentaje, 1)} %',
                    size=16, weight=ft.FontWeight.BOLD, color='#5B21B6'),
        ], spacing=4, tight=True))

    if total <= 0:
        explicacion = 'No hay excedente solar para cargar una batería.'
    elif bateria:
        entregada = max(0.0, float(referencia.get('energia_desde_bateria_kwh') or 0))
        explicacion = (
            f'De lo que entra, la batería entrega {formato(entregada, 0)} kWh/año al hogar. '
            'La diferencia corresponde a pérdidas y energía que quede almacenada al final del año.'
        )
    else:
        explicacion = 'Sin una batería compatible evaluada, este excedente se vierte a la red.'
    return CapsulaVidrio(
        key='resumen_visual_excedentes',
        padding=16, border_radius=20, tinte=MORADO,
        content=ft.Column(controls=[
            ft.Text('¿Dónde va tu excedente solar?', size=16, weight=ft.FontWeight.BOLD, color='#5B21B6'),
            ft.Text(
                ('Batería elegida: ' if elegida else 'Simulación con: ') + referencia.get('modelo', '')
                if bateria else 'Sin batería', size=13, color=GRIS,
            ),
            ft.Text(f'Excedente disponible: {formato(total, 0)} kWh/año', size=14, color=TEXTO),
            ft.Container(
                key='barra_excedentes_solares', height=20, border_radius=10,
                bgcolor='#E7E1EF', clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                content=ft.Row(controls=segmentos, spacing=0),
            ),
            ft.ResponsiveRow(controls=[
                leyenda('Va a la batería', entrada, proporcion * 100, MORADO),
                leyenda('Sigue sobrando para la red', vertido, (1 - proporcion) * 100 if total > 0 else 0, '#D8C9F5'),
            ], spacing=10, run_spacing=8),
            ft.Text(explicacion, size=14, color=TEXTO),
        ], spacing=10, tight=True),
    )


def resumen_mensual_autoconsumo(
    balance_sin_bateria,
    candidato,
    anio=2026,
):
    """Desglosa el consumo mensual cubierto por FV, batería y red."""
    directo = balance_sin_bateria.get('autoconsumo_horario') or []
    desde_bateria = candidato.get('energia_bateria_horaria') or []
    desde_red = candidato.get('compra_red_horaria') or []
    longitud = min(len(directo), len(desde_bateria), len(desde_red))
    if not longitud:
        return []

    # Los perfiles anuales del programa son horarios; si incluyen 366 días,
    # se usa un calendario bisiesto para que los cortes mensuales coincidan.
    if longitud == 366 * 24:
        while not calendar.isleap(anio):
            anio += 1
    elif longitud == 365 * 24:
        while calendar.isleap(anio):
            anio += 1

    meses = []
    inicio = 0
    etiquetas = ('Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
                 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic')
    for numero, etiqueta in enumerate(etiquetas, start=1):
        fin = min(inicio + calendar.monthrange(anio, numero)[1] * 24, longitud)
        if fin <= inicio:
            break
        fv_directa = sum(directo[inicio:fin])
        bateria = sum(desde_bateria[inicio:fin])
        red = sum(desde_red[inicio:fin])
        meses.append({
            'mes': etiqueta,
            'fv_directa_kwh': fv_directa,
            'bateria_kwh': bateria,
            'red_kwh': red,
            'consumo_kwh': fv_directa + bateria + red,
        })
        inicio = fin
    return meses


# Aplica la comparación económica a los resultados energéticos; compatibilidad técnica no implica rentabilidad.
def aplicar_criterio_economico_baterias(resultado, anio=2026):
    """Valora la batería con el perfil horario y el balance energético de la instalación.

    Se muestran coste, ahorro adicional y retorno simple sin filtrar capacidades. No se presenta como amortización final porque todavía
    no incorpora instalación, IVA ni una oferta de tarifa personalizada.
    """
    balance_base = resultado.get('balance_sin_bateria') or {}
    candidatos = resultado.get('baterias') or []
    if not candidatos:
        resultado['recomendada'] = None
        resultado.setdefault(
            'motivo_recomendacion',
            'No se han encontrado baterías compatibles en el catálogo.',
        )
        return resultado
    compras_base = balance_base.get('compra_red_horaria') or []
    excedentes_base = (
        balance_base.get('excedentes_horarios')
        or balance_base.get('excedentes_red_horarios')
        or []
    )
    tarifa = dict(OCTOPUS_SOLAR)
    # Usa la misma compensación y Solar Wallet que el Balance económico,
    # para que ambos apartados comparen la batería con las mismas reglas.
    considerar_wallet = bool(OCTOPUS_SOLAR.get('solar_wallet', False))
    tarifa.update(
        solar_wallet=considerar_wallet,
        costes_fijos_eur_mes=0.0,
    )
    escenario_base = calcular_escenario(
        'FV sin batería', compras_base, excedentes_base,
        tarifa, 0.0, anio, considerar_wallet,
    )

    for candidato in candidatos:
        compra = candidato.get('compra_red_horaria') or []
        excedentes = (
            candidato.get('excedentes_red_horarios')
            or candidato.get('excedentes_restantes_horarios')
            or []
        )
        escenario = calcular_escenario(
            'FV con batería', compra, excedentes,
            tarifa, 0.0, anio, considerar_wallet,
        )
        ahorro_anual = (
            escenario_base['coste_factura_modelada_eur']
            - escenario['coste_factura_modelada_eur']
        )
        inversion_equipo = precio_bateria(candidato)
        retorno = (
            inversion_equipo / ahorro_anual
            if ahorro_anual > 0 and inversion_equipo > 0
            else None
        )
        candidato.update({
            'ahorro_anual_bateria_eur': ahorro_anual,
            'coste_estimado_equipo_eur': inversion_equipo,
            'coste_energia_sin_bateria_eur': escenario_base['coste_factura_modelada_eur'],
            'coste_energia_con_bateria_eur': escenario['coste_factura_modelada_eur'],
            'retorno_simple_equipo_anios': retorno,
            'recomendada': False,
        })
        candidato.pop('rentable_con_coste_equipo', None)
        candidato.pop('horizonte_analisis_anios', None)
    resultado['recomendada'] = None
    resultado['motivo_recomendacion'] = 'Compara almacenamiento, autoconsumo, coste y ahorro. Tú decides si incorporar batería.'
    return resultado


def buscar_umbral_consumo_bateria(perfil_consumo, perfil_fv, inversor, candidatos, anio=2026):
    """Busca un consumo orientativo rentable sin cambiar el horario ni la FV.

    El ahorro no crece necesariamente con el consumo: al usar más energía de día
    pueden desaparecer los excedentes que cargarían la batería. Por eso se
    simulan distintos niveles, sin extrapolar el ahorro actual en línea recta.
    """
    perfil_consumo, perfil_fv = ajustar_perfiles(
        normalizar_perfil_horario(perfil_consumo), perfil_fv)
    consumo_actual = math.fsum(perfil_consumo)
    if consumo_actual <= 0 or not candidatos:
        return None
    # Al aumentar el consumo con el mismo horario nunca aparecen excedentes
    # nuevos. Sin excedentes actuales no hay energía solar que almacenar.
    if not any(
        float(fv_hora) > float(consumo_hora)
        for consumo_hora, fv_hora in zip(perfil_consumo, perfil_fv)
    ):
        return {'alcanzado': False, 'motivo': 'sin_excedentes'}

    tarifa = dict(OCTOPUS_SOLAR)
    considerar_wallet = bool(tarifa.get('solar_wallet', False))
    tarifa.update(solar_wallet=considerar_wallet, costes_fijos_eur_mes=0.0)
    # También se prueba el consumo actual: los resultados económicos recibidos
    # pueden pertenecer a otro perfil y no deben determinar este escenario.
    factores = [1.0] + [round(1 + paso * 0.1, 2) for paso in range(1, 21)]
    factores.extend(round(3 + paso * 0.25, 2) for paso in range(1, 9))

    for factor in factores:
        consumo_aumentado = [float(valor) * factor for valor in perfil_consumo]
        base = calcular_balance_sin_bateria(consumo_aumentado, perfil_fv)
        escenario_base = calcular_escenario(
            'FV sin batería', base['compra_red_horaria'],
            base['excedentes_horarios'], tarifa, 0.0, anio, considerar_wallet,
        )
        favorables = []
        for candidato in candidatos:
            precio = precio_bateria(candidato)
            if precio <= 0:
                continue
            simulacion = simular_bateria(consumo_aumentado, perfil_fv, candidato, inversor)
            escenario_bateria = calcular_escenario(
                'FV con batería', simulacion['compra_red_horaria'],
                simulacion['excedentes_red_horarios'], tarifa, 0.0, anio,
                considerar_wallet,
            )
            ahorro = (
                escenario_base['coste_factura_modelada_eur']
                - escenario_bateria['coste_factura_modelada_eur']
            )
            if ahorro > 0 and precio / ahorro <= 8:
                favorables.append({
                    'alcanzado': True,
                    'ya_rentable': factor == 1.0,
                    'consumo_objetivo_kwh': consumo_actual * factor,
                    'aumento_kwh': consumo_actual * (factor - 1),
                    'aumento_pct': (factor - 1) * 100,
                    'factor': factor,
                    'modelo': candidato.get('modelo', 'batería compatible'),
                    'ahorro_anual_eur': ahorro,
                    'retorno_simple_equipo_anios': precio / ahorro,
                    'capacidad_util_kwh': candidato.get('capacidad_util_kwh', 0),
                })
        if favorables:
            return min(favorables, key=lambda c: (
                c['retorno_simple_equipo_anios'], c['capacidad_util_kwh']))
    return {'alcanzado': False, 'factor_max': factores[-1]}


# ==============================================================
# PASO 4
# ==============================================================

def mostrar_baterias(
    page,
    datos,
    siguiente,
    anterior,
):


    dimensionado = datos.get(
        "dimensionado",
        {},
    )


    consumo = datos.get(
        "consumo",
        {},
    )


    estado = datos.setdefault(
        "bateria",
        {},
    )
    # Cada entrada a la pantalla sustituye la consulta de la vista anterior.
    # Un trabajo antiguo no puede bloquear ni sobrescribir la nueva ubicación.
    referencias_eleccion = {}
    revision_eleccion = {'valor': 0}
    version_vista_analisis = uuid.uuid4().hex
    estado['_version_vista_analisis'] = version_vista_analisis
    estado['analisis_en_curso'] = False
    # Entrar a Baterías prepara los cálculos, pero no abre información sin
    # un clic. Los refrescos internos sí conservan el paso elegido en la vista.
    estado['secciones_analisis_abiertas'] = {'baterias': False, 'decision': False, 'comparacion': False}
    # La identidad evita que una tarea antigua actualice controles desmontados
    # al volver atrás, incluso cuando se haya vaciado el estado de la batería.
    def vista_analisis_vigente():
        return (datos.get('bateria') is estado
                and estado.get('_version_vista_analisis') == version_vista_analisis)

    # Invalida los resultados si cambian la ubicación, el consumo o los equipos.
    # Se excluye el propio análisis para no invalidarlo con sus resultados.
    firma_entrada = firma_entrada_analisis(datos)
    if estado.get('_firma_entrada_analisis') != firma_entrada:
        estado['analisis_completado'] = False
        estado['completado'] = False
        estado['seleccionada'] = None
        estado.pop('eleccion_bateria_explicita', None)
        estado.pop('continuar_sin_bateria', None)
    estado['_firma_entrada_analisis'] = firma_entrada
    # Estos controles pertenecían a una versión anterior del menú. No forman
    # parte de los datos de la instalación y no deben quedar en el estado del
    # análisis entre reconstrucciones de la pantalla.
    estado.pop('_paneles_detalle_bateria', None)
    estado.pop('_panel_vacio_detalle_bateria', None)
    estado.pop('_capsula_detalle_analisis', None)
    estado.pop('_actualizar_detalle_bateria', None)
    # La recomendación orienta, pero no sustituye una elección explícita.
    # Una nueva entrada energética sí invalida la selección mediante la firma.

    if (
        estado.get("modelo_almacenamiento") != "eleccion_usuario_v3_" + MODELO_PERFIL + VERSION_PRECIOS + '_carga_umbral_v1' + MODELO_HOGAR + VERSION_TARIFA
        or estado.get("estrategia_almacenamiento") != dimensionado.get("estrategia")
        or estado.get('error_umbral_consumo')
    ):
        estado["analisis_completado"] = False
        estado["completado"] = False
        if estado.get('estrategia_almacenamiento') != dimensionado.get('estrategia'):
            estado['seleccionada'] = None
        estado["candidatos"] = []


    inversor = obtener_inversor_dimensionado(
        dimensionado
    )


    # ==========================================================
    # TARJETA
    # ==============================================================

    def tarjeta(
        contenido,
        fondo=BLANCO,
        borde=BORDE,
    ):

        return ft.Container(

            padding=18,

            bgcolor=fondo,

            border_radius=20,

            border=ft.Border.all(
                1,
                borde,
            ),

            content=contenido,
        )


    # ==========================================================
    # CABECERA
    # ==============================================================

    cabecera = ft.Row(

        controls=[

            aplicar_vidrio_icono(ft.Container(

                width=54,
                height=54,

                border_radius=27,

                gradient=degradado_icono_translucido(MORADO),

                alignment=ft.Alignment.CENTER,

                content=ft.Icon(

                    ft.Icons.BATTERY_CHARGING_FULL,

                    size=29,

                    color=ft.Colors.with_opacity(0.9, MORADO),
                ),
            )),

            ft.Column(

                controls=[

                    ft.Text(

                        "Baterías",

                        size=26,

                        weight=ft.FontWeight.BOLD,

                        color=MORADO,
                    ),

                    ft.Text(
                        "Selecciona un perfil o carga tu CSV horario para comparar el almacenamiento",

                        size=11,

                        color=GRIS,
                    ),
                ],

                spacing=2,
            ),
        ],

        spacing=12,
    )


    # ==========================================================
    # CONTENIDO
    # ==============================================================

    contenido = ft.Column(

        controls=[],

        spacing=15,

        scroll=ft.ScrollMode.HIDDEN,

        expand=True,
    )


    texto_estado = ft.Text(

        "",

        size=11,

        color=GRIS,
    )


    resultados_ui = ft.Container()


    # ==========================================================
    # CURVA DE CONSUMO MEDIA
    # ==============================================================

    perfil_csv = consumo.get('perfil_horario')
    # La validación completa del CSV se hace en segundo plano al mostrar su
    # gráfica; recorrer las 8.760 horas aquí bloquearía el cambio de pantalla.
    perfil_csv_valido = perfil_csv is not None

    opciones_perfil = ('diurno', 'nocturno', 'turnos', 'teletrabajo', 'csv')
    nombres_perfil = {
        'diurno': 'Más consumo en horas de luz',
        'nocturno': 'Más consumo al volver del trabajo',
        'turnos': 'Turno de mañana y tarde',
        'teletrabajo': 'Teletrabajo en casa',
        'csv': 'Mi perfil CSV',
    }
    tipo_guardado = estado.get('tipo_perfil', 'diurno')
    if tipo_guardado not in opciones_perfil:
        tipo_guardado = 'diurno'
    estado['tipo_perfil'] = tipo_guardado

    perfil_usado_anteriormente = estado.get('perfil_consumo_info') or {}
    if (
        estado.get('analisis_completado')
        and perfil_usado_anteriormente.get('tipo_perfil') != tipo_guardado
    ):
        estado['analisis_completado'] = False
        estado['completado'] = False
        datos.setdefault('balance_economico', {}).clear()

    if estado.get('analisis_completado'):
        actualizar_seleccion_bateria(estado)

    selector_perfil = ft.Dropdown(
        label='Perfil de consumo', value=tipo_guardado,
        options=[
            ft.dropdown.Option('diurno', 'Más consumo en horas de luz · estimación'),
            ft.dropdown.Option('nocturno', 'Más consumo al volver del trabajo · estimación'),
            ft.dropdown.Option('turnos', 'Turno de mañana y tarde · estimación'),
            ft.dropdown.Option('teletrabajo', 'Teletrabajo en casa · estimación'),
            ft.dropdown.Option('csv', 'Elegir mi propio CSV'),
        ],
        width=max(280, min(490, float(page.width or 1200) - 60)),
    )

    selector_archivo_baterias = next(
        (
            servicio
            for servicio in page.services
            if isinstance(servicio, ft.FilePicker)
        ),
        None,
    )
    if selector_archivo_baterias is None:
        selector_archivo_baterias = ft.FilePicker()
        page.services.append(selector_archivo_baterias)
    texto_archivo_baterias = ft.Text(
        (
            f"Archivo cargado: {consumo.get('nombre_factura')}"
            if perfil_csv_valido and consumo.get('nombre_factura')
            else 'Elige un archivo CSV con datos horarios de consumo.'
        ), size=10, color=VERDE_OSCURO if perfil_csv_valido else GRIS,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    def leer_csv_seleccionado(archivo):
        if archivo.path:
            return leer_consumo_csv(archivo.path)

        contenido = archivo.bytes
        if not contenido:
            raise ValueError(
                'No se pudo acceder al archivo. Inténtalo de nuevo.'
            )

        temporal = tempfile.NamedTemporaryFile(
            suffix='.csv',
            prefix='perfil_consumo_baterias_',
            delete=False,
        )
        ruta_temporal = Path(temporal.name)
        try:
            temporal.write(contenido)
            temporal.close()
            return leer_consumo_csv(str(ruta_temporal))
        finally:
            temporal.close()
            ruta_temporal.unlink(missing_ok=True)

    async def cargar_csv_para_baterias(e):
        archivos = await selector_archivo_baterias.pick_files(
            dialog_title='Selecciona tu perfil horario de consumo',
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=['csv'],
            with_data=True,
        )
        if not archivos:
            return
        archivo = archivos[0]
        texto_archivo_baterias.value = 'Leyendo y validando el perfil horario…'
        texto_archivo_baterias.color = GRIS
        page.update()
        try:
            resultado_csv = await asyncio.to_thread(
                leer_csv_seleccionado,
                archivo,
            )
            perfil_anual = await asyncio.to_thread(
                preparar_perfil_csv_anual, resultado_csv['perfil_horario'],
            )
            consumo_anual_estimado = sum(perfil_anual)
            periodo_anual = resultado_csv.get('es_periodo_anual', True)
            consumo.update({
                'consumo_anual_kwh': consumo_anual_estimado,
                'consumo_diario_medio_kwh': consumo_anual_estimado / 365,
                'origen_dato': 'archivo',
                'perfil_horario': resultado_csv['perfil_horario'],
                'nombre_factura': archivo.name,
                'ruta_factura': archivo.path,
                'numero_registros': resultado_csv['numero_registros'],
                'fecha_inicial': resultado_csv['fecha_inicial'],
                'fecha_final': resultado_csv['fecha_final'],
                'dias_periodo': resultado_csv.get('dias_periodo'),
                'es_periodo_anual': periodo_anual,
            })
            texto_archivo_baterias.value = (
                f"{archivo.name} · "
                f"{formato(resultado_csv['numero_registros'], 0)} registros"
            )
            texto_archivo_baterias.color = VERDE_OSCURO
            actualizar_ayuda_perfil()
            estado['analisis_completado'] = False
            estado['completado'] = False
            resultados_ui.content = None
            datos.setdefault('balance_economico', {}).clear()
            actualizar_estado_boton_burbuja(boton_balance, False)
            texto_estado.value = (
                'CSV cargado. El periodo parcial se ha extrapolado a un año; '
                'vuelve a calcular para actualizar la comparación.'
                if not periodo_anual
                else 'CSV cargado. Vuelve a calcular para actualizar la comparación.'
            )
            texto_estado.color = VERDE_OSCURO
            if selector_perfil.value == 'csv':
                version = estado_previsualizacion['version'] + 1
                estado_previsualizacion['version'] = version
                await cargar_previsualizacion_perfil('csv', version)
        except (OSError, TypeError, ValueError, KeyError) as error:
            texto_archivo_baterias.value = f'No se pudo usar ese CSV: {error}'
            texto_archivo_baterias.color = ROJO
        page.update()

    texto_ayuda_perfil = ft.Text('', size=10, color=AZUL)
    resumen_csv = ft.Column(
        controls=[texto_archivo_baterias],
        spacing=2,
        visible=selector_perfil.value == 'csv',
    )
    panel_csv = ft.Container(
        padding=ft.Padding(left=0, right=12, top=0, bottom=0),
        content=crear_boton_burbuja(
            texto='Cargar CSV',
            icono=ft.Icons.UPLOAD_FILE_OUTLINED,
            accion=cargar_csv_para_baterias,
            ancho=150,
            alto=40,
            color_texto=AZUL,
        ),
    )

    etiqueta_perfil_carrusel = ft.Text(
        nombres_perfil[selector_perfil.value],
        size=24,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
        expand=True,
        opacity=1,
        animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_IN_OUT),
    )
    contador_indice_perfil = ft.Text(
        '',
        size=12,
        weight=ft.FontWeight.BOLD,
        color=AZUL,
        rotate=0,
        scale=1,
        animate_scale=ft.Animation(320, ft.AnimationCurve.EASE_OUT_BACK),
    )
    contador_perfil_carrusel = ft.Row(
        controls=[
            ft.Text(
                'Perfil seleccionado',
                size=11,
                weight=ft.FontWeight.BOLD,
                color=AZUL,
            ),
            contador_indice_perfil,
        ],
        spacing=4,
        tight=True,
    )
    estado_previsualizacion = {
        'version': 0, 'ocupado': False, 'cargando_tipo': None,
        'mes': datetime.now().month, 'vista': 'dia',
    }
    vista_previa_perfil = ft.Container(
        alignment=ft.Alignment.CENTER,
        content=ft.Row(
            controls=[
                ft.ProgressRing(width=20, height=20, stroke_width=2, color=VERDE),
                ft.Text('Preparando la gráfica del perfil…', size=11, color=GRIS),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        ),
        opacity=1,
        animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
    )

    iconos_perfil = {
        'diurno': ft.Icons.WB_SUNNY_OUTLINED,
        'nocturno': ft.Icons.NIGHTLIGHT_ROUNDED,
        'turnos': ft.Icons.SWAP_HORIZ,
        'teletrabajo': ft.Icons.HOME_WORK_OUTLINED,
        'csv': ft.Icons.UPLOAD_FILE_OUTLINED,
    }
    descripciones_perfil = {
        'diurno': 'Actividad durante las horas de sol',
        'nocturno': 'Consumo al volver a casa',
        'turnos': 'Dos franjas: mañana y tarde',
        'teletrabajo': 'Actividad repartida durante el día',
        'csv': 'Tu curva horaria real',
    }
    estilos_perfil = {
        'diurno': {'color': '#B45309', 'fondo': '#FEF3C7', 'fondo_activo': '#FDE68A'},
        'nocturno': {'color': '#4F46E5', 'fondo': '#EDE9FE', 'fondo_activo': '#DDD6FE'},
        'turnos': {'color': '#7C3AED', 'fondo': '#F3E8FF', 'fondo_activo': '#E9D5FF'},
        'teletrabajo': {'color': '#0F766E', 'fondo': '#CCFBF1', 'fondo_activo': '#99F6E4'},
        'csv': {'color': '#DB2777', 'fondo': '#FCE7F3', 'fondo_activo': '#FBCFE8'},
    }
    icono_perfil_cabecera = aplicar_vidrio_icono(ft.Container(
        width=50,
        height=50,
        border_radius=25,
        gradient=degradado_icono_translucido(estilos_perfil[selector_perfil.value]['color']),
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(
            iconos_perfil[selector_perfil.value],
            size=30,
            color=ft.Colors.with_opacity(0.9, estilos_perfil[selector_perfil.value]['color']),
        ),
        opacity=1,
        animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_IN_OUT),
    ))
    perfiles_menu = {}
    refrescos_perfil = {}

    def numero_perfil(tipo):
        return opciones_perfil.index(tipo) + 1

    def contenido_marca_perfil(tipo):
        seleccionado = tipo == selector_perfil.value
        cargando = estado_previsualizacion.get('cargando_tipo') == tipo
        sello_numero = aplicar_vidrio_icono(ft.Container(
            width=22,
            height=22,
            border_radius=11,
            alignment=ft.Alignment.CENTER,
            bgcolor=FONDO_ICONO_TRANSLUCIDO,
            gradient=degradado_icono_translucido(
                estilos_perfil[tipo]['color'] if seleccionado else None
            ),
            opacity=0 if cargando else 1,
            scale=0.2 if cargando else 1,
            animate_opacity=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(380, ft.AnimationCurve.EASE_OUT_BACK),
            content=ft.Text(
                str(numero_perfil(tipo)),
                size=10,
                weight=ft.FontWeight.BOLD,
                color=estilos_perfil[tipo]['color'] if seleccionado else '#64748B',
                text_align=ft.TextAlign.CENTER,
                rotate=0,
                animate_rotation=ft.Animation(380, ft.AnimationCurve.EASE_OUT_BACK),
            ),
        ))
        return ft.Stack(
            width=24,
            height=24,
            alignment=ft.Alignment.CENTER,
            controls=[
                ft.ProgressRing(
                    width=24,
                    height=24,
                    stroke_width=2,
                    color=estilos_perfil[tipo]['color'],
                    visible=cargando,
                    opacity=1 if cargando else 0,
                    animate_opacity=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
                ),
                sello_numero,
            ],
        )

    def actualizar_marcas_perfil():
        for tipo, elementos in perfiles_menu.items():
            marca = elementos[2]
            seleccionado = tipo == selector_perfil.value
            cargando = estado_previsualizacion.get('cargando_tipo') == tipo
            if not isinstance(marca.content, ft.Stack):
                marca.content = contenido_marca_perfil(tipo)
            stack = marca.content
            anillo, sello = stack.controls
            anillo.visible = cargando
            anillo.opacity = 1 if cargando else 0
            sello.bgcolor = FONDO_ICONO_TRANSLUCIDO
            sello.gradient = degradado_icono_translucido(
                estilos_perfil[tipo]['color'] if seleccionado else None
            )
            sello.opacity = 0 if cargando else 1
            sello.scale = 0.2 if cargando else 1
            sello.content.value = str(numero_perfil(tipo))
            sello.content.color = estilos_perfil[tipo]['color'] if seleccionado else '#64748B'
            refrescos_perfil[tipo]()

    def sombra_opcion_perfil(seleccionado):
        return None

    def degradado_opcion_perfil(seleccionado):
        return None

    def fondo_opcion_perfil(tipo, seleccionado):
        # Solo el fondo es translúcido; textos e iconos conservan su contraste.
        return '#B8' + estilos_perfil[tipo]['fondo'].lstrip('#') if seleccionado else '#98FFFFFF'

    def crear_opcion_perfil(tipo):
        seleccionado = tipo == selector_perfil.value
        marca = ft.Container(
            width=22,
            height=22,
            border_radius=11,
            alignment=ft.Alignment.CENTER,
            bgcolor='#00FFFFFF',
            content=contenido_marca_perfil(tipo),
            scale=1,
            animate_scale=ft.Animation(260, ft.AnimationCurve.EASE_OUT_BACK),
        )
        icono = ft.Icon(
            iconos_perfil[tipo],
            size=22,
            color=estilos_perfil[tipo]['color'],
        )
        # El vidrio desenfoca únicamente el fondo; el símbolo permanece nítido.
        icono_circulo = aplicar_vidrio_icono(ft.Container(
            width=32,
            height=32,
            border_radius=16,
            alignment=ft.Alignment.CENTER,
            content=icono,
        ))
        etiqueta = ft.Text(
            nombres_perfil[tipo],
            size=12,
            weight=ft.FontWeight.BOLD,
            color='#0F172A' if seleccionado else '#1E293B',
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        descripcion = ft.Text(
            descripciones_perfil[tipo],
            size=9,
            color='#64748B',
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        opcion = CapsulaVidrio(
            height=64,
            padding=ft.Padding(left=10, right=11, top=6, bottom=6),
            border_radius=22,
            bgcolor=fondo_opcion_perfil(tipo, seleccionado),
            gradient=degradado_opcion_perfil(seleccionado),
            shadow=sombra_opcion_perfil(seleccionado),
            scale=1.04 if seleccionado else 1,
            animate_scale=ft.Animation(240, ft.AnimationCurve.EASE_OUT_CUBIC),
            ink=False,
            on_click=lambda e, tipo=tipo: page.run_task(seleccionar_perfil, tipo),
            content=ft.Row(
                controls=[
                    icono_circulo,
                    ft.Column(
                        controls=[etiqueta, descripcion],
                        spacing=1,
                        expand=True,
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    marca,
                ],
                spacing=10,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        )
        # Toda la cápsula mantiene una ampliación suave mientras esté elegida.
        # La escala visual no cambia el espacio de las filas ni hace vibrar texto.
        estado_hover = {'activo': False}
        opcion.border = None
        icono_circulo.border_radius = 16
        # La expansión afecta solo al símbolo y su vidrio, sin mover las letras.
        icono_circulo.animate = ft.Animation(320, ft.AnimationCurve.EASE_OUT_CUBIC)
        icono_circulo.animate_scale = ft.Animation(320, ft.AnimationCurve.EASE_OUT_CUBIC)
        icono.animate_scale = ft.Animation(320, ft.AnimationCurve.EASE_OUT_CUBIC)
        # Solo se amplía el icono y su vidrio, sin giro ni desplazamiento del texto.
        icono.rotate = 0

        def refrescar_acento():
            seleccionado = tipo == selector_perfil.value
            hover = estado_hover['activo']
            activo = seleccionado or hover
            color = estilos_perfil[tipo]['color']
            opcion.scale = 1.04 if seleccionado else (1.02 if hover else 1)
            opcion._tinte_vidrio = color if seleccionado else None
            opcion._aplicar_tinte()
            # Reflejo blanco y tinte transparente: el estado activo gana color
            # sin convertir los círculos en un relleno plano u opaco.
            reflejo = ft.LinearGradient(
                colors=[
                    '#BFFFFFFF',
                    ft.Colors.with_opacity(0.68 if hover else (0.52 if seleccionado else 0.12), color),
                    '#70FFFFFF',
                ],
                stops=[0.0, 0.65, 1.0],
                begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
            )
            icono_circulo.bgcolor = FONDO_ICONO_TRANSLUCIDO
            icono_circulo.gradient = reflejo
            # El cursor produce una expansión más visible; al salir, el perfil
            # elegido conserva una ampliación menor y su color permanente.
            # Se reduce a la mitad la expansión anterior del icono y su fondo;
            # el número crece un poco más para equilibrar el énfasis visual.
            icono_circulo.scale = 1.20 if hover else (1.09 if seleccionado else 1)
            icono.scale = 1.10 if hover else (1.04 if seleccionado else 1)
            icono.rotate = 0
            sello = marca.content.controls[1]
            sello.gradient = reflejo
            sello.content.color = color if activo else '#64748B'
            marca.scale = 1.16 if hover else (1.10 if seleccionado else 1)

        def hover_perfil(e):
            estado_hover['activo'] = e.data is True or e.data == 'true'
            refrescar_acento()
            page.update()

        opcion.on_hover = hover_perfil
        perfiles_menu[tipo] = (opcion, etiqueta, marca, icono, icono_circulo)
        refrescos_perfil[tipo] = refrescar_acento
        refrescar_acento()
        return opcion

    lista_opciones_perfil = ft.Column(
        controls=[
            crear_opcion_perfil(tipo)
            for tipo in opciones_perfil
        ],
        spacing=6,
    )
    # El selector de vista se mostrará junto a la cabecera de la gráfica.
    selector_vistas_perfil = ft.Container()
    menu_lateral_perfiles = ft.Container(
        width=220 if float(page.width or 1200) < 1450 else 250,
        height=490,
        padding=16,
        border_radius=28,
        # Velo lavanda translúcido: separa el menú del fondo claro sin teñir
        # los textos ni los colores propios de cada perfil.
        bgcolor='#D2EEE6FF',
        shadow=ft.BoxShadow(
            blur_radius=14,
            spread_radius=0,
            offset=ft.Offset(0, 4),
            color='#18334128',
        ),
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        aplicar_vidrio_icono(ft.Container(
                            width=28,
                            height=28,
                            border_radius=14,
                            alignment=ft.Alignment.CENTER,
                            gradient=degradado_icono_translucido(MORADO),
                            content=ft.Icon(
                                ft.Icons.QUERY_STATS_ROUNDED,
                                size=17,
                                color=MORADO,
                            ),
                        )),
                        ft.Text(
                            # El título gana contraste y puede ocupar dos líneas
                            # en ventanas estrechas sin recortarse junto al icono.
                            'Perfiles de consumo',
                            size=17,
                            weight=ft.FontWeight.BOLD,
                            color='#3B2066',
                            max_lines=2,
                            expand=True,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                ),
                ft.Text(
                    'Elige el perfil más parecido a tu hogar.',
                    size=11,
                    color='#475569',
                    weight=ft.FontWeight.W_500,
                ),
                lista_opciones_perfil,
                # Conserva las opciones de vista bajo la lista de perfiles,
                # como en el diseño original del panel lateral.
                selector_vistas_perfil,
            ],
            spacing=9,
            tight=True,
        ),
    )

    panel_csv.visible = selector_perfil.value == 'csv'
    panel_resumen_instalacion = ft.Container(
        padding=0,
        offset=ft.Offset(0, 0),
        content=ft.Column(spacing=7),
    )
    # La fuente de la gráfica se muestra junto al perfil; el resumen de impacto
    # ya no ocupa una fila adicional debajo de las dos cápsulas principales.
    fuente_perfil_cabecera = ft.Container()
    # La fuente y el indicador comparten dimensiones para mantener la cabecera alineada.
    ancho_insignia_perfil = 174
    alto_insignia_perfil = 34
    texto_consumo_csv_grafica = ft.Text(size=11, weight=ft.FontWeight.BOLD, color='#075985')
    # El valor del archivo se coloca justo encima del indicador del perfil;
    # un CSV parcial muestra únicamente lo medido, no su extrapolación anual.
    indicador_consumo_csv = ft.Container(
        width=ancho_insignia_perfil,
        height=alto_insignia_perfil,
        alignment=ft.Alignment.CENTER,
        border_radius=14,
        bgcolor='#E0F2FE',
        content=texto_consumo_csv_grafica,
        visible=False,
    )
    indicador_perfil_seleccionado = ft.Container(
        key='abrir_analisis_perfil_seleccionado',
        on_click=lambda e: page.run_task(abrir_analisis_del_perfil),
        tooltip='Ver el análisis de este perfil',
        width=ancho_insignia_perfil,
        height=alto_insignia_perfil,
        alignment=ft.Alignment.CENTER,
        border_radius=14,
        bgcolor='#EAF2F9',
        content=contador_perfil_carrusel,
    )
    grafica_perfil = ft.Container(
        padding=ft.Padding(left=8, right=8, top=0, bottom=8),
        content=vista_previa_perfil,
        opacity=1,
        scale=ft.Scale(scale=1, alignment=ft.Alignment.CENTER),
        offset=ft.Offset(0, 0),
        animate_opacity=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(620, ft.AnimationCurve.EASE_IN_OUT_CUBIC),
        animate_offset=ft.Animation(620, ft.AnimationCurve.EASE_IN_OUT_CUBIC),
    )
    capsula_visualizacion = ft.Container(
        padding=0,
        content=grafica_perfil,
    )

    cabecera_perfil_seleccionado = ft.Row(
        controls=[
            icono_perfil_cabecera,
            ft.Column(
                controls=[etiqueta_perfil_carrusel, resumen_csv],
                spacing=0,
                expand=True,
            ),
            panel_csv,
            fuente_perfil_cabecera,
            ft.Column(
                controls=[indicador_consumo_csv, indicador_perfil_seleccionado],
                spacing=5,
                horizontal_alignment=ft.CrossAxisAlignment.END,
            ),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
    )
    columna_grafica_perfil = ft.Column(
        controls=[capsula_visualizacion],
        expand=True,
    )
    distribucion_perfiles = ft.Row(
        controls=[menu_lateral_perfiles, columna_grafica_perfil],
        spacing=15,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )
    capsula_perfiles_y_grafica = ft.Container(
        padding=10,
        border_radius=30,
        bgcolor='#F8FAFC',
        content=ft.Column(
            controls=[distribucion_perfiles],
            spacing=12,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    # Construye la representación visual del perfil; la simulación utiliza la serie horaria completa.
    def crear_curva(
        perfil,
        registros_csv=None,
        tipo_perfil=None,
        animar=False,
        anio_perfil=2026,
        fuente_mensual=None,
        fuente_url=None,
    ):
        # La cifra visible procede de las lecturas originales del CSV. La
        # curva anual puede completar un periodo parcial para la simulación.
        if tipo_perfil == 'csv' and registros_csv:
            total_csv_medido = math.fsum(normalizar_perfil_horario(registros_csv))
            periodo = 'CSV anual' if consumo.get('es_periodo_anual', True) else 'CSV cargado'
            texto_consumo_csv_grafica.value = f'{periodo}: {formato(total_csv_medido, 1)} kWh'
            indicador_consumo_csv.visible = True
        else:
            indicador_consumo_csv.visible = False
        # Las sesiones guardadas pueden conservar el enlace municipal antiguo.
        # También se actualizan al mostrar la gráfica, sin alterar sus datos horarios.
        if fuente_url in (FUENTE_BARCELONA_ORIGINAL, FUENTE_BARCELONA_CATALOGO):
            fuente_url = FUENTE_BARCELONA
        anio_perfil = int(anio_perfil or 2026)
        energia_mes = [0.0] * 12
        # La suma mensual puede ser casi igual entre hábitos con el mismo
        # consumo anual. Conservamos también cuándo se usa esa energía para
        # que la vista de 12 meses muestre la diferencia relevante para la batería.
        energia_franja_mes = [[0.0, 0.0, 0.0] for _ in range(12)]
        fecha_inicio = datetime(anio_perfil, 1, 1)
        for indice, energia_hora in enumerate(perfil):
            fecha_hora = fecha_inicio + timedelta(hours=indice)
            mes_indice = fecha_hora.month - 1
            energia = float(energia_hora)
            energia_mes[mes_indice] += energia
            franja = 0 if fecha_hora.hour < 8 else (1 if fecha_hora.hour < 18 else 2)
            energia_franja_mes[mes_indice][franja] += energia

        # La gráfica suma el perfil horario activo por mes, para que cada perfil
        # tenga su propio reparto. Las lecturas mensuales CSV prevalecen abajo.

        # Si el CSV aporta meses completos, sus lecturas sustituyen la
        # distribución estimada de esos meses. El resto conserva la
        # estacionalidad del perfil horario usado para completar el año.
        meses_csv_reales = {}
        dias_csv_por_mes = {}
        if registros_csv:
            for registro in registros_csv:
                if not isinstance(registro, dict):
                    continue
                fecha = convertir_fecha(registro.get('fecha'))
                try:
                    consumo_hora = float(
                        str(registro.get('consumo_kwh', '')).replace(',', '.')
                    )
                except (TypeError, ValueError):
                    continue
                if fecha is None or fecha.year != anio_perfil:
                    continue
                meses_csv_reales[fecha.month] = (
                    meses_csv_reales.get(fecha.month, 0.0) + consumo_hora
                )
                dias_csv_por_mes.setdefault(fecha.month, set()).add(fecha.day)

            if not consumo.get('es_periodo_anual', True):
                meses_csv_reales = {
                    mes: total
                    for mes, total in meses_csv_reales.items()
                    if len(dias_csv_por_mes.get(mes, ()))
                    >= calendar.monthrange(anio_perfil, mes)[1]
                }

            if meses_csv_reales:
                objetivo_anual = max(sum(energia_mes), sum(meses_csv_reales.values()))
                resto_anual = max(
                    0.0,
                    objetivo_anual - sum(meses_csv_reales.values()),
                )
                meses_estimados = [
                    mes for mes in range(1, 13) if mes not in meses_csv_reales
                ]
                peso_estimado = sum(
                    energia_mes[mes - 1] for mes in meses_estimados
                )
                for mes in range(1, 13):
                    if mes in meses_csv_reales:
                        energia_mes[mes - 1] = meses_csv_reales[mes]
                    elif peso_estimado > 0:
                        energia_mes[mes - 1] = (
                            energia_mes[mes - 1] * resto_anual / peso_estimado
                        )

        perfil_activo = tipo_perfil or selector_perfil.value
        modo_inicial = estado_previsualizacion['vista']
        # El título describe la curva mostrada; los años de la referencia van
        # únicamente en el enlace para no presentarlos como años simulados.
        es_perfil_estimado = perfil_activo in ('diurno', 'nocturno', 'turnos', 'teletrabajo')
        prefijo_titulo = 'Perfil estimado' if es_perfil_estimado else 'Perfil de consumo'

        def titulo_grafica(vista, nombre_mes=None):
            if vista == 'dia':
                return f'{prefijo_titulo} · día medio de {nombre_mes}'
            return f'{prefijo_titulo} · evolución del consumo anual'
        color_grafica = estilos_perfil.get(
            tipo_perfil or selector_perfil.value,
            estilos_perfil['diurno'],
        )['color']
        # Describe hábitos, sin convertirlos en conclusiones anticipadas sobre
        # la batería: esa decisión corresponde a la simulación hora a hora.
        descripcion_habito = {
            'diurno': 'Más actividad durante el día.',
            'nocturno': 'Más actividad al volver a casa, por la tarde y noche.',
            'turnos': 'Actividad repartida entre mañana y tarde.',
            'teletrabajo': 'Actividad más sostenida durante la jornada diurna.',
        }.get(perfil_activo, '')
        # La referencia tiene datos residenciales, no cuatro categorías de
        # ocupación medidas. Se explicita esa diferencia en la propia gráfica.
        if es_perfil_estimado and fuente_url == FUENTE_BARCELONA:
            resumen_media_mensual = (
                'Base residencial Barcelona–Datadis 2019–2022; hábito estimado. '
                + descripcion_habito + ' Los meses conservan tu consumo anual; '
                'el reparto horario de abajo distingue los perfiles.'
            )
        else:
            resumen_media_mensual = (
                'Cada punto muestra los kWh de un mes; la línea discontinua es la media mensual. '
                + ('CSV parcial: los meses no cubiertos se estiman.'
                   if tipo_perfil == 'csv' and not consumo.get('es_periodo_anual', True)
                   else 'Se utiliza la misma curva horaria que en el análisis de batería.')
            )
        estado_previsualizacion['barras'] = []
        estado_previsualizacion['columnas_animadas'] = []

        nombres_meses_completos = (
            'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
            'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
        )
        mes_horario_seleccionado = {'numero': estado_previsualizacion['mes']}

        # Para el mes elegido, agrupa los kWh por hora y divide por los registros disponibles de esa hora.
        def calcular_media_horaria_mes(perfil_anual, anio, mes):
            acumulado_horario = [0.0] * 24
            dias_por_hora = [0] * 24
            inicio_anio = datetime(anio, 1, 1)
            for indice, consumo_hora in enumerate(perfil_anual):
                fecha_hora = inicio_anio + timedelta(hours=indice)
                if fecha_hora.month != mes:
                    continue
                acumulado_horario[fecha_hora.hour] += float(consumo_hora)
                dias_por_hora[fecha_hora.hour] += 1
            return [
                acumulado_horario[hora] / dias_por_hora[hora]
                if dias_por_hora[hora] else 0.0
                for hora in range(24)
            ], max(dias_por_hora, default=0)

        consumo_medio_horario, dias_mes_horario = calcular_media_horaria_mes(
            perfil,
            anio_perfil,
            mes_horario_seleccionado['numero'],
        )
        # Deja margen por encima de la barra máxima para que quepan sus cifras.
        maximo_horario = (max(consumo_medio_horario, default=0) or 1) * 1.12
        paso_horario = maximo_horario / 4
        marcas_horarias = [maximo_horario - paso_horario * i for i in range(5)]
        barras_hora = []
        controles_barras_horarias = []
        controles_valores_horarios = []
        controles_posicion_valor_horario = []
        for hora, valor_hora in enumerate(consumo_medio_horario):
            alto_hora = max(3, 150 * valor_hora / maximo_horario)
            barra_grafica = ft.Container(
                width=14,
                height=0 if animar and modo_inicial == 'dia' else alto_hora,
                left=5,
                bottom=0,
                bgcolor=color_grafica,
                border_radius=4,
                animate=ft.Animation(460, ft.AnimationCurve.EASE_OUT_CUBIC),
            )
            barra_hora = ft.Container(
                width=24,
                content=ft.Column(
                    controls=[
                        ft.Stack(
                            width=24,
                            height=182,
                            controls=[
                                barra_grafica,
                                ft.Container(
                                    width=24,
                                    height=13,
                                    left=0,
                                    bottom=alto_hora + 3,
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Text(
                                        formato(valor_hora, 2),
                                        size=8,
                                        weight=ft.FontWeight.BOLD,
                                        color=color_grafica,
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                ),
                            ],
                        ),
                        ft.Text(
                            f'{hora:02d}' if hora % 2 == 0 else '',
                            size=8,
                            color=GRIS,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                    width=24,
                    spacing=4,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                opacity=0 if animar and modo_inicial == 'dia' else 1,
                animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            )
            barras_hora.append(barra_hora)
            stack_hora = barra_hora.content.controls[0]
            controles_barras_horarias.append(stack_hora.controls[0])
            controles_posicion_valor_horario.append(stack_hora.controls[1])
            controles_valores_horarios.append(stack_hora.controls[1].content)
            if animar and modo_inicial == 'dia':
                estado_previsualizacion['barras'].append(barra_hora)
                estado_previsualizacion['columnas_animadas'].append(
                    (barra_grafica, alto_hora)
                )

        controles_eje_horario = [
            # Dos decimales evitan que consumos horarios pequeños aparezcan
            # todos como "0" en el eje vertical.
            ft.Text(formato(marca, 2), size=9, color=GRIS)
            for marca in marcas_horarias
        ]
        texto_unidad_horaria = ft.Text(
            f"kWh en cada hora · día medio de {nombres_meses_completos[mes_horario_seleccionado['numero'] - 1]}",
            size=10,
            color=GRIS,
        )

        def actualizar_media_horaria_mes(mes):
            mes_horario_seleccionado['numero'] = mes
            valores_horarios, dias_incluidos = calcular_media_horaria_mes(
                perfil,
                anio_perfil,
                mes,
            )
            # Mantiene el mismo margen visual que al cargar la gráfica y deja
            # espacio para la etiqueta de valor encima de la barra más alta.
            maximo = (max(valores_horarios, default=0.0) or 1.0) * 1.12
            nombre_mes = nombres_meses_completos[mes - 1]
            for hora, valor in enumerate(valores_horarios):
                alto = max(3, 150 * valor / maximo)
                controles_barras_horarias[hora].height = alto
                controles_posicion_valor_horario[hora].bottom = alto + 3
                controles_valores_horarios[hora].value = formato(valor, 2)
            for indice, etiqueta in enumerate(controles_eje_horario):
                etiqueta.value = formato(maximo * (1 - indice / 4), 2)
            titulo_vista.value = titulo_grafica('dia', nombre_mes)
            texto_unidad_horaria.value = f'kWh en cada hora · día medio de {nombre_mes}'
            texto_lectura_grafica.value = (
                f'Cada barra es el consumo medio en esa hora entre los {dias_incluidos} días de {nombre_mes}. '
                f'La suma de las 24 barras da aproximadamente {formato(sum(valores_horarios), 1)} kWh/día.'
            )
            texto_ayuda_grafica.value = (
                f'Cada barra representa una hora de un día medio de {nombre_mes}. '
                f'Abajo aparece la hora; cuanto más alta la barra, más consumes. '
                f'Las 24 barras suman {formato(sum(valores_horarios), 1)} kWh en ese día medio.'
            )

        etiqueta_mes = ft.Text(
            nombres_meses_completos[mes_horario_seleccionado['numero'] - 1].capitalize(),
            size=12, weight=ft.FontWeight.W_700, color=AZUL,
        )

        def seleccionar_mes_horario(mes_elegido):
            estado_previsualizacion['mes'] = mes_elegido
            actualizar_media_horaria_mes(mes_elegido)
            etiqueta_mes.value = nombres_meses_completos[mes_elegido - 1].capitalize()
            page.update()

        selector_mes_horario = CapsulaVidrio(
            tinte=AZUL,
            opacity=1 if modo_inicial == 'dia' else 0,
            ignore_interactions=modo_inicial != 'dia',
            animate_opacity=ft.Animation(350, ft.AnimationCurve.EASE_IN_OUT),
            padding=ft.Padding(left=10, right=8, top=2, bottom=2),
            border_radius=22,
            theme=ft.Theme(slider_theme=ft.SliderTheme(
                track_height=2,
                thumb_size=ft.Size(12, 12),
                active_track_color='#802563EB',
                inactive_track_color='#409CB4D8',
                thumb_color='#C02563EB',
                overlay_color='#002563EB',
            )),
            content=ft.Row(
                controls=[
                    ft.Text('Mes:', size=11, color=GRIS),
                    ft.Container(width=72, content=etiqueta_mes),
                    ft.Slider(
                        min=1, max=12, divisions=11,
                        value=mes_horario_seleccionado['numero'],
                        width=176, height=30, padding=0,
                        on_change=lambda e: seleccionar_mes_horario(round(e.control.value)),
                    ),
                ],
                spacing=4,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        # Evolución anual con lectura directa y un resumen del horario de uso.
        # Solo cambia el dibujo: los meses se suman del mismo perfil simulado.
        vista_meses = crear_vista_consumo_anual(
            energia_mes, energia_franja_mes, color_grafica,
            ancho_inicial=max(350, float(page.width or 1280) - 440),
        )
        vista_meses.visible = modo_inicial == 'meses'
        vista_dia = ft.Column(
            visible=modo_inicial == 'dia',
            controls=[
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                ft.Container(height=32),
                                ft.Column(
                                    controls=controles_eje_horario,
                                    height=150,
                                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                    horizontal_alignment=ft.CrossAxisAlignment.END,
                                ),
                            ],
                            height=182,
                            spacing=0,
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                        ),
                        ft.Container(width=1, height=182, bgcolor='#CBD5E1'),
                        ft.Stack(
                            expand=True,
                            height=203,
                            controls=[
                                *[
                                    ft.Container(
                                        left=0,
                                        right=0,
                                        top=32 + 150 * indice / 4,
                                        height=1,
                                        bgcolor='#E8EDF3',
                                    )
                                    for indice in range(5)
                                ],
                                ft.Container(
                                    expand=True,
                                    height=203,
                                    content=ft.Row(
                                        controls=barras_hora,
                                        spacing=1,
                                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                        expand=True,
                                    ),
                                ),
                            ],
                        ),
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                    height=203,
                ),
                ft.Row(
                    controls=[
                        texto_unidad_horaria,
                        ft.Text('Hora del día', size=10, color=GRIS),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            spacing=8,
            expand=True,
        )
        titulo_vista = ft.Text(
            titulo_grafica(
                modo_inicial,
                nombres_meses_completos[mes_horario_seleccionado['numero'] - 1],
            ),
            size=17,
            weight=ft.FontWeight.W_700,
            color=TEXTO,
        )
        texto_ayuda_grafica = ft.Text(
            (
                f'Cada barra representa una hora de un día medio de '
                f'{nombres_meses_completos[mes_horario_seleccionado["numero"] - 1]}. '
                f'Abajo aparece la hora; cuanto más alta la barra, más consumes. '
                f'Las 24 barras suman {formato(sum(consumo_medio_horario), 1)} kWh en ese día medio.'
                if modo_inicial == 'dia' else
                resumen_media_mensual
            ),
            size=12, color='#334155', expand=True,
        )
        def estilo_pestana(activa):
            return fondo_opcion_perfil(perfil_activo, activa)

        hover_pestanas = {'dia': False, 'meses': False}

        def expandir_pestana(e, modo):
            hover_pestanas[modo] = e.data is True or e.data == 'true'
            control = pestana_dia if modo == 'dia' else pestana_meses
            control.scale = 1.06 if hover_pestanas[modo] else (
                1.025 if estado_previsualizacion['vista'] == modo else 1
            )
            page.update()

        async def restaurar_pestana(control, modo):
            await asyncio.sleep(0.2)
            control.scale = 1.06 if hover_pestanas[modo] else (
                1.025 if estado_previsualizacion['vista'] == modo else 1
            )
            try:
                control.update()
            except RuntimeError:
                pass

        def pulsar_pestana(modo):
            cambiar_vista_grafica(modo)
            control = pestana_dia if modo == 'dia' else pestana_meses
            control.scale = 1.09
            page.update()
            page.run_task(restaurar_pestana, control, modo)

        texto_pestana_dia = ft.Text(
            'Día medio', size=13,
            weight=ft.FontWeight.BOLD if modo_inicial == 'dia' else ft.FontWeight.W_500,
            color=AZUL if modo_inicial == 'dia' else '#334155',
        )
        texto_pestana_meses = ft.Text(
            '12 meses', size=13,
            weight=ft.FontWeight.BOLD if modo_inicial == 'meses' else ft.FontWeight.W_500,
            color=AZUL if modo_inicial == 'meses' else '#334155',
        )

        pestana_dia = CapsulaVidrio(
            expand=True, height=38, alignment=ft.Alignment.CENTER,
            border_radius=999,
            bgcolor=estilo_pestana(modo_inicial == 'dia'),
            shadow=sombra_opcion_perfil(modo_inicial == 'dia'),
            border=None,
            scale=1.025 if modo_inicial == 'dia' else 1,
            animate_scale=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e: pulsar_pestana('dia'),
            on_hover=lambda e: expandir_pestana(e, 'dia'),
            tooltip='Consumo medio de cada hora durante el mes elegido',
            content=texto_pestana_dia,
        )
        pestana_meses = CapsulaVidrio(
            expand=True, height=38, alignment=ft.Alignment.CENTER,
            border_radius=999,
            bgcolor=estilo_pestana(modo_inicial == 'meses'),
            shadow=sombra_opcion_perfil(modo_inicial == 'meses'),
            border=None,
            scale=1.025 if modo_inicial == 'meses' else 1,
            animate_scale=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            on_click=lambda e: pulsar_pestana('meses'),
            on_hover=lambda e: expandir_pestana(e, 'meses'),
            tooltip='Consumo mensual y promedio del año',
            content=texto_pestana_meses,
        )

        # Alterna la presentación entre día medio y 12 meses y actualiza sus etiquetas y unidades.
        def cambiar_vista_grafica(modo):
            estado_previsualizacion['vista'] = modo
            vista_dia.visible = modo == 'dia'
            vista_meses.visible = modo == 'meses'
            # Conserva el espacio en la cabecera durante el desvanecimiento.
            # El selector transparente no debe recibir clics ni arrastres.
            selector_mes_horario.opacity = 1 if modo == 'dia' else 0
            selector_mes_horario.ignore_interactions = modo != 'dia'
            if modo == 'dia':
                actualizar_media_horaria_mes(mes_horario_seleccionado['numero'])
                for barra in barras_hora:
                    barra.opacity = 1
            else:
                # La curva anual ya está construida para el perfil activo;
                # cambiar de pestaña no descarga ni inventa otra serie.
                titulo_vista.value = titulo_grafica('meses')
                texto_ayuda_grafica.value = (
                    resumen_media_mensual
                )
                texto_lectura_grafica.value = (
                    'Los perfiles conservan tu consumo anual; lo que más cambia es a qué horas consumes. '
                )
            pestana_dia.bgcolor = estilo_pestana(modo == 'dia')
            pestana_meses.bgcolor = estilo_pestana(modo == 'meses')
            pestana_dia.shadow = sombra_opcion_perfil(modo == 'dia')
            pestana_meses.shadow = sombra_opcion_perfil(modo == 'meses')
            pestana_dia.scale = 1.025 if modo == 'dia' else 1
            pestana_meses.scale = 1.025 if modo == 'meses' else 1
            texto_pestana_dia.weight = ft.FontWeight.BOLD if modo == 'dia' else ft.FontWeight.W_500
            texto_pestana_meses.weight = ft.FontWeight.BOLD if modo == 'meses' else ft.FontWeight.W_500
            texto_pestana_dia.color = AZUL if modo == 'dia' else '#334155'
            texto_pestana_meses.color = AZUL if modo == 'meses' else '#334155'
            page.update()

        selector_vistas_perfil.content = ft.Row(
            controls=[
                pestana_dia,
                ft.Container(width=1, height=22, bgcolor='#CBD5E1'),
                pestana_meses,
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        url_informacion_fuente = enlace_informacion_perfil(fuente_url)

        async def abrir_fuente_grafica(e):
            # En el ejecutable de Windows, el sistema abre la URL con el
            # navegador predeterminado. Evita depender de un servicio de Flet
            # recién creado en un callback; en web u otras plataformas se usa Flet.
            if os.name == 'nt' and not getattr(page, 'web', False):
                try:
                    await asyncio.to_thread(os.startfile, url_informacion_fuente)
                    return
                except OSError:
                    pass  # Si Windows no puede abrirla, se intenta el lanzador de Flet.
            # Page.launch_url ya está disponible al pulsar. Crear y registrar
            # un servicio dentro del clic podía intentar usarlo antes de montar.
            await page.launch_url(url_informacion_fuente)

        # El enlace queda entre el nombre del perfil y su indicador, con la
        # misma altura, anchura y tipografía que la cápsula del indicador.
        texto_enlace_fuente = ft.Text(
            'Datos + estimación' if es_perfil_estimado else 'Fuente de datos',
            size=11, weight=ft.FontWeight.BOLD,
            color='#6D28D9' if fuente_url else '#475569',
        )
        def resaltar_enlace_fuente(e):
            # El texto y su cápsula crecen sin desplazar el resto de la cabecera.
            activo = e.data is True or e.data == 'true'
            enlace_fuente.scale = 1.09 if activo else 1
            texto_enlace_fuente.size = 12 if activo else 11
            enlace_fuente.update()

        enlace_fuente = ft.Container(
            key='enlace_fuente_perfil',
            width=ancho_insignia_perfil,
            height=alto_insignia_perfil,
            alignment=ft.Alignment.CENTER,
            border_radius=14,
            # Morado translúcido: distingue la nueva fuente sin perder contraste.
            bgcolor='#F0E8FF',
            on_click=abrir_fuente_grafica if fuente_url else None,
            on_hover=resaltar_enlace_fuente if fuente_url else None,
            scale=1,
            animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT_CUBIC),
            # El enlace se identifica en la cápsula; no muestra un cuadro al pasar el ratón.
            content=ft.Row(
                controls=[
                    texto_enlace_fuente,
                    *([ft.Icon(ft.Icons.OPEN_IN_NEW_ROUNDED, size=12, color='#6D28D9')]
                      if fuente_url else []),
                ],
                spacing=5, tight=True,
            ),
        )
        fuente_perfil_cabecera.content = enlace_fuente
        fuente_perfil_cabecera.visible = bool(fuente_url)
        cabecera_grafica = ft.Row(
            controls=[
                ft.Container(content=titulo_vista, expand=True),
                selector_mes_horario,
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
        )

        texto_lectura_grafica = ft.Text(
            (
                f"Cada barra es el consumo medio en esa hora entre los {dias_mes_horario} días de "
                f"{nombres_meses_completos[mes_horario_seleccionado['numero'] - 1]}. "
                f"La suma de las 24 barras da aproximadamente {formato(sum(consumo_medio_horario), 1)} kWh/día."
                if modo_inicial == 'dia'
                else (
                    'Los perfiles conservan tu consumo anual; lo que más cambia es a qué horas consumes.'
                )
            ),
            size=10,
            color='#475569',
        )
        return ft.Container(
            height=470,
            padding=ft.Padding(left=12, right=16, top=12, bottom=12),
            border_radius=26,
            bgcolor='#FFFFFF',
            shadow=ft.BoxShadow(
                blur_radius=14,
                spread_radius=0,
                offset=ft.Offset(0, 4),
                color='#18334128',
            ),
            content=ft.Column(
                expand=True,
                controls=[
                    cabecera_grafica,
                    cabecera_perfil_seleccionado,
                    ft.Container(
                        padding=ft.Padding(left=12, right=12, top=8, bottom=8),
                        border_radius=16,
                        bgcolor='#88E7F1FC',
                        content=ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.INFO_OUTLINE, size=17, color=AZUL),
                                texto_ayuda_grafica,
                            ],
                            spacing=9,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ),
                    vista_dia,
                    vista_meses,
                ],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )
    def crear_estado_previsualizacion(mensaje):
        return ft.Row(
            controls=[
                ft.ProgressRing(width=20, height=20, stroke_width=2, color=AZUL),
                ft.Text(mensaje, size=11, color=GRIS),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
        )

    async def animar_grafica_desde_opcion(tipo, version):
        # El offset de Flet se expresa como fracción del tamaño de la gráfica.
        # Estas coordenadas la colocan inicialmente sobre la cápsula elegida;
        # después la gráfica completa cae y se expande hasta su posición final.
        ancho_grafica = max(360, float(page.width or 1280) - 720)
        alto_grafica = 380
        indice = opciones_perfil.index(tipo)
        centro_opcion_y = 71 + indice * 70
        centro_grafica_y = 248
        origen_x = -0.5 - (165 / ancho_grafica)
        origen_y = (centro_opcion_y - centro_grafica_y) / alto_grafica

        grafica_perfil.offset = ft.Offset(origen_x, origen_y)
        grafica_perfil.scale = ft.Scale(
            # Mantiene una miniatura con proporciones cercanas a la cápsula
            # elegida, en vez de colapsar la gráfica en una línea estrecha.
            scale_x=0.30,
            scale_y=0.17,
            alignment=ft.Alignment.CENTER,
        )
        grafica_perfil.opacity = 1
        page.update()
        await asyncio.sleep(0.02)
        if version != estado_previsualizacion['version']:
            return

        grafica_perfil.offset = ft.Offset(0, 0)
        grafica_perfil.scale = ft.Scale(
            scale=1,
            alignment=ft.Alignment.CENTER,
        )
        grafica_perfil.opacity = 1
        page.update()
        await asyncio.sleep(0.63)


    def generar_perfil_previsualizacion(tipo):
        if tipo == 'csv':
            registros = consumo.get('perfil_horario')
            if registros is None:
                raise ValueError('Carga un CSV horario válido para ver su gráfica.')
            anio = extraer_anio_fecha(consumo.get('fecha_inicial'))
            if anio is None and registros and isinstance(registros[0], dict):
                anio = extraer_anio_fecha(registros[0].get('fecha'))
            metadatos = {
                'csv': True,
                'anual': bool(consumo.get('es_periodo_anual', True)),
            }
            return preparar_perfil_csv_anual(registros), anio or 2026, metadatos

        consumo_para_perfil = dict(consumo)
        # Un CSV previamente cargado no debe imponerse al perfil que se está
        # viendo en el carrusel.
        consumo_para_perfil['perfil_horario'] = None
        info = obtener_perfil_personalizado(consumo_para_perfil, tipo)
        return info['perfil_horario'], info.get('anio_referencia') or 2026, {
            'csv': False,
            'fuente_ree': 'REE' in info.get('origen', '') or (
                bool(info.get('fuente')) and 'ree.es' in info['fuente']
            ),
            'fuente_barcelona': info.get('origen') == 'BARCELONA_DATADIS_ESTIMADO',
            'fuente_url': info.get('fuente'),
            'tipo': tipo,
        }


    async def cargar_previsualizacion_perfil(tipo, version, animar_barras=True):
        estado_previsualizacion['cargando_tipo'] = tipo
        actualizar_marcas_perfil()
        vista_previa_perfil.content = crear_estado_previsualizacion(
            'Cargando la gráfica del perfil…'
        )
        page.update()
        try:
            perfil, anio_perfil, metadatos = await asyncio.to_thread(
                generar_perfil_previsualizacion, tipo,
            )
            if version != estado_previsualizacion['version']:
                return
            registros_csv = (
                consumo.get('perfil_horario')
                if tipo == 'csv'
                else None
            )
            if metadatos.get('csv') and metadatos.get('anual'):
                fuente_mensual = (
                    'CSV anual: suma del consumo registrado en cada mes (kWh/mes). '
                    'El cambio de estación queda reflejado en tus datos.'
                )
            elif metadatos.get('csv'):
                fuente_mensual = (
                    'CSV parcial: los meses completos incluidos muestran lecturas reales; '
                    'los meses no cubiertos son estimaciones.'
                )
            elif tipo == 'ejemplo':
                fuente_mensual = (
                    'Perfil horario sintético de demostración; el consumo mensual se obtiene '
                    'sumando sus horas y no representa lecturas de una vivienda real.'
                )
            elif metadatos.get('fuente_barcelona'):
                fuente_mensual = (
                    'Barcelona–Datadis: consumo residencial agregado 2019–2022. '
                    'La fuente mide franjas de seis horas; el reparto por hora y los hábitos son estimados. '
                    'Ajustado al consumo anual del usuario; no son mediciones de su vivienda.'
                )
            elif metadatos.get('fuente_ree'):
                fuente_mensual = (
                    'Estimación mensual al sumar el perfil horario residencial P2.0TD 2026 '
                    'de REE, adaptado al perfil elegido; no son lecturas de esta vivienda.'
                )
            else:
                fuente_mensual = (
                    'Estimación mensual al sumar el perfil horario de respaldo adaptado al '
                    'perfil elegido; no son lecturas de esta vivienda.'
                )
            vista_previa_perfil.content = crear_curva(
                perfil,
                registros_csv=registros_csv,
                tipo_perfil=tipo,
                animar=animar_barras,
                anio_perfil=anio_perfil,
                fuente_mensual=fuente_mensual,
                fuente_url=metadatos.get('fuente_url'),
            )
            page.update()
            if animar_barras:
                await animar_grafica_desde_opcion(tipo, version)
                if version != estado_previsualizacion['version']:
                    return
            # Las barras crecen desde la base, en secuencia de izquierda a derecha.
            controles_animados = estado_previsualizacion.get('barras', [])
            columnas_animadas = estado_previsualizacion.get(
                'columnas_animadas', [],
            )
            for indice_barra, barra in enumerate(controles_animados):
                if version != estado_previsualizacion['version']:
                    return
                barra.opacity = 1
                if indice_barra < len(columnas_animadas):
                    columna, altura_final = columnas_animadas[indice_barra]
                    columna.height = altura_final
                page.update()
                await asyncio.sleep(0.035)
            actualizar_ayuda_perfil()
        except (OSError, TypeError, ValueError, KeyError) as error:
            if version != estado_previsualizacion['version']:
                return
            vista_previa_perfil.content = ft.Container(
                height=120,
                alignment=ft.Alignment.CENTER,
                content=ft.Text(str(error), size=11, color=GRIS, text_align=ft.TextAlign.CENTER),
            )
        except Exception as error:
            if version != estado_previsualizacion['version']:
                return
            vista_previa_perfil.content = ft.Container(
                height=120,
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    f'No se pudo cargar la gráfica: {error}',
                    size=11, color=ROJO, text_align=ft.TextAlign.CENTER,
                ),
            )
        if version == estado_previsualizacion['version']:
            marca = perfiles_menu.get(tipo, (None, None, None))[2]
            if animar_barras and marca and isinstance(marca.content, ft.Stack):
                anillo, sello = marca.content.controls
                # El número reaparece sin girar para evitar vibraciones visuales;
                # el fondo coloreado identifica el perfil que queda seleccionado.
                anillo.opacity = 0
                sello.opacity = 1
                sello.scale = 1.28
                sello.content.rotate = 0
                page.update()
                await asyncio.sleep(0.04)
                sello.scale = 1
                sello.content.rotate = 0
                page.update()
                await asyncio.sleep(0.32)
                anillo.visible = False
            estado_previsualizacion['cargando_tipo'] = None
            actualizar_marcas_perfil()
        page.update()


    async def abrir_analisis_del_perfil():
        estado['secciones_analisis_abiertas'] = {'baterias': True, 'decision': False, 'comparacion': False}
        actualizar_etapa_baterias()
        if not estado.get('analisis_completado') and not estado.get('analisis_en_curso'):
            page.run_task(analizar, None)
        await contenido.scroll_to(scroll_key='panel_analisis_bateria', duration=450, curve=ft.AnimationCurve.EASE_OUT_CUBIC)

    async def seleccionar_perfil(tipo_nuevo):
        if tipo_nuevo == selector_perfil.value:
            await abrir_analisis_del_perfil()
            return
        if estado_previsualizacion['ocupado']:
            return
        estado_previsualizacion['ocupado'] = True
        estado_previsualizacion['version'] += 1
        version = estado_previsualizacion['version']

        selector_perfil.value = tipo_nuevo
        estado['tipo_perfil'] = tipo_nuevo
        estado['seleccionada'] = None
        estado.pop('eleccion_bateria_explicita', None)
        estado.pop('continuar_sin_bateria', None)
        estado_previsualizacion['cargando_tipo'] = tipo_nuevo
        icono_perfil_cabecera.content = ft.Icon(
            iconos_perfil[tipo_nuevo],
            size=30,
            color=ft.Colors.with_opacity(0.9, estilos_perfil[tipo_nuevo]['color']),
        )
        icono_perfil_cabecera.gradient = degradado_icono_translucido(estilos_perfil[tipo_nuevo]['color'])
        etiqueta_perfil_carrusel.value = nombres_perfil[tipo_nuevo]
        etiqueta_perfil_carrusel.color = '#14532D'
        etiqueta_perfil_carrusel.size = 24
        contador_indice_perfil.value = (
            f'{opciones_perfil.index(tipo_nuevo) + 1}/{len(opciones_perfil)}'
        )
        contador_indice_perfil.rotate = 0
        contador_indice_perfil.scale = 1
        for perfil, (
            opcion, etiqueta, marca, icono, icono_circulo,
        ) in perfiles_menu.items():
            activo = perfil == tipo_nuevo
            opcion.bgcolor = fondo_opcion_perfil(perfil, activo)
            opcion.gradient = degradado_opcion_perfil(activo)
            opcion.border = None
            opcion.shadow = sombra_opcion_perfil(activo)
            etiqueta.weight = ft.FontWeight.BOLD
            etiqueta.color = '#0F172A' if activo else '#1E293B'
            estilo = estilos_perfil[perfil]
            icono.color = estilo['color']
            marca.bgcolor = '#00FFFFFF'
            marca.border = None
            marca.content = contenido_marca_perfil(perfil)
            refrescos_perfil[perfil]()

        panel_csv.visible = tipo_nuevo == 'csv'
        resumen_csv.visible = panel_csv.visible
        actualizar_ayuda_perfil()
        estado['analisis_completado'] = False
        estado['completado'] = False
        estado['etapa_baterias'] = 1
        resultados_ui.content = None
        datos.setdefault('balance_economico', {}).clear()
        actualizar_estado_boton_burbuja(boton_balance, False)
        texto_estado.value = 'Actualizando el análisis con el perfil elegido.'
        texto_estado.color = GRIS
        estado['error_analisis'] = None
        actualizar_etapa_baterias()

        vista_previa_perfil.content = crear_estado_previsualizacion(
            'Cargando la gráfica del perfil…'
        )
        vista_previa_perfil.opacity = 1
        icono_perfil_cabecera.opacity = 1
        etiqueta_perfil_carrusel.opacity = 1
        page.update()
        try:
            await cargar_previsualizacion_perfil(
                tipo_nuevo, version, animar_barras=True,
            )
        finally:
            estado_previsualizacion['ocupado'] = False
            page.update()
        if tipo_nuevo == selector_perfil.value:
            await abrir_analisis_del_perfil()


    # ==========================================================
    # SELECCIONAR BATERÍA
    # ==============================================================

    async def resaltar_eleccion(clave):
        # La selección reconstruye el resumen; anima los controles nuevos ya montados.
        await asyncio.sleep(0.03)
        controles = [referencias_eleccion.get(clave), referencias_eleccion.get('tarjeta_' + clave)]
        controles = [c for c in controles if c is not None]
        for c in controles:
            if not vista_analisis_vigente():
                return
            c.scale = 1.06 if c is controles[0] else 1.012
            c.opacity = 0.82
            try:
                c.update()
            except RuntimeError:
                return
        await asyncio.sleep(0.18)
        for c in controles:
            if not vista_analisis_vigente() or referencias_eleccion.get(clave) is not controles[0]:
                return
            c.opacity = 1
            c.scale = 1.02 if c is controles[0] else 1
            try:
                c.update()
            except RuntimeError:
                return

    # Registra la elección efectiva del usuario e invalida el balance económico que dependía de la elección anterior.
    def seleccionar_bateria(
        candidato,
    ):
        estado['eleccion_bateria_explicita'] = True
        estado['continuar_sin_bateria'] = candidato is None

        estado[
            "seleccionada"
        ] = candidato


        estado[
            "seleccion_automatica"
        ] = False

        # Cambiar la elección modifica los escenarios económicos.
        datos.setdefault("balance_economico", {}).clear()
        actualizar_estado_boton_burbuja(
            boton_balance,
            True,
        )


        texto_estado.value = (
            f"Has seleccionado {candidato['modelo']}."
            if candidato else "Has elegido continuar sin batería."
        )


        texto_estado.color = VERDE_OSCURO


        page.update()
        actualizar_etapa_baterias()
        page.run_task(resaltar_eleccion, 'elegir_' + str(candidato.get('id')) if candidato else 'elegir_sin_bateria')


    def construir_resultados():
        if not estado.get('analisis_completado'):
            resultados_ui.content = None
            return

        balance = estado.get('balance_sin_bateria') or {}
        candidatos = estado.get('candidatos') or []
        seleccion = estado.get('seleccionada') or {}
        autosuficiencia_base = float(balance.get('autosuficiencia_pct') or 0)

        def texto_economico_candidato(candidato):
            ahorro = float(candidato.get('ahorro_anual_bateria_eur') or 0)
            retorno = candidato.get('retorno_simple_equipo_anios')
            horizonte = int(candidato.get('horizonte_analisis_anios') or 8)
            if ahorro <= 0 or retorno is None:
                return (
                    'Con la tarifa de referencia, no compensa el valor de la energía '
                    'que dejarías de exportar.'
                )
            veredicto = (
                'retorno dentro del horizonte orientativo'
                if candidato.get('rentable_con_coste_equipo')
                else 'retorno fuera del horizonte orientativo'
            )
            return (
                f"Ahorro adicional estimado: {formato(ahorro, 0)} €/año · "
                f"retorno simple: {formato(retorno, 1)} años ({veredicto}, {horizonte} años). "
                'Solo incluye el coste estimado del equipo.'
            )

        def crear_grafica_consumo_y_fv_horaria():
            perfil_consumo_actual = estado.get('perfil_consumo') or []
            perfil_fv_actual = estado.get('perfil_fv') or []
            if not perfil_consumo_actual or not perfil_fv_actual:
                return ft.Container()
            ubicacion_actual = datos.get('ubicacion') or {}
            nombre_ubicacion = str(ubicacion_actual.get('direccion') or '').strip()
            if not nombre_ubicacion:
                lat = ubicacion_actual.get('latitud')
                lon = ubicacion_actual.get('longitud')
                nombre_ubicacion = (
                    f'{formato(lat, 3)}, {formato(lon, 3)}'
                    if lat is not None and lon is not None
                    else 'ubicación seleccionada'
                )
            consumo_horas = calcular_perfil_medio_24h(perfil_consumo_actual)
            fv_horas = calcular_perfil_medio_24h(perfil_fv_actual)
            maximo = max([*consumo_horas, *fv_horas], default=0.0) or 1.0
            columnas = []
            for hora, (consumo_hora, fv_hora) in enumerate(zip(consumo_horas, fv_horas)):
                columnas.append(
                    ft.Column(
                        controls=[
                            ft.Container(
                                height=max(2, 76 * consumo_hora / maximo),
                                width=7,
                                border_radius=4,
                                bgcolor=NARANJA,
                                tooltip=f'Demanda {hora:02d}:00 · {formato(consumo_hora, 2)} kWh/h',
                            ),
                            ft.Container(
                                height=max(2, 76 * fv_hora / maximo),
                                width=7,
                                border_radius=4,
                                bgcolor=VERDE,
                                tooltip=f'FV {hora:02d}:00 · {formato(fv_hora, 2)} kWh/h',
                            ),
                        ],
                        height=100,
                        spacing=2,
                        alignment=ft.MainAxisAlignment.END,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            return ft.Container(
                height=215,
                padding=12,
                border_radius=16,
                bgcolor='#F8FAFC',
                content=ft.Column(
                    controls=[
                        ft.Text(
                            f'Consumo y producción solar por hora · {nombre_ubicacion}',
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=TEXTO,
                        ),
                        ft.Row(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Container(width=9, height=9, border_radius=5, bgcolor=color),
                                        ft.Text(nombre, size=9, color=GRIS),
                                    ],
                                    spacing=4,
                                )
                                for nombre, color in (('Consumo', NARANJA), ('Producción FV', VERDE))
                            ],
                            spacing=12,
                        ),
                        ft.Row(
                            controls=columnas,
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.END,
                        ),
                        ft.Row(
                            controls=[
                                ft.Text(f'{hora:02d}' if hora % 2 == 0 else '', size=8, color=GRIS)
                                for hora in range(24)
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                        ft.Text(
                            'Media anual de cada hora; la recomendación usa la serie horaria completa de PVGIS y del perfil seleccionado.',
                            size=9,
                            color=GRIS,
                        ),
                    ],
                    spacing=5,
                ),
            )

        comparacion_visual = None
        if candidatos:
            # La vista compara el caso base con una batería compatible.
            # Antes de elegir, se previsualiza la batería recomendada por el
            # análisis horario; se puede comparar y seleccionar la otra opción.
            con_bateria = next(
                (c for c in candidatos if c.get('id') == seleccion.get('id')),
                next(
                    (c for c in candidatos if c.get('recomendada')),
                    candidatos[0],
                ),
            )
            es_previsualizacion = not bool(seleccion)
            autosuficiencia_con = float(con_bateria.get('autosuficiencia_pct') or 0)
            compra_base = float(balance.get('compra_red_kwh') or 0)
            compra_con = float(con_bateria.get('compra_red_kwh') or 0)
            produccion_fv = float(balance.get('produccion_total_kwh') or 0)
            fv_aprovechada_base = (
                float(balance.get('autoconsumo_directo_kwh') or 0)
                / produccion_fv * 100
                if produccion_fv > 0 else 0.0
            )
            fv_aprovechada_con = (
                (
                    float(con_bateria.get('autoconsumo_directo_kwh') or 0)
                    + float(con_bateria.get('energia_desde_bateria_kwh') or 0)
                )
                / produccion_fv * 100
                if produccion_fv > 0 else 0.0
            )
            reduccion_red = max(0.0, compra_base - compra_con)
            aumento_autosuficiencia = max(
                0.0,
                autosuficiencia_con - autosuficiencia_base,
            )
            meses = resumen_mensual_autoconsumo(
                balance,
                con_bateria,
                estado.get('anio_referencia') or 2026,
            )

            def crear_desglose_mensual():
                if not meses:
                    return ft.Container()
                maximo_mes = max(
                    (mes['consumo_kwh'] for mes in meses),
                    default=0.0,
                ) or 1.0
                tarjetas_meses = []
                for mes in meses:
                    escala = 64 / maximo_mes
                    segmentos = (
                        ('red_kwh', '#94A3B8', 'Red'),
                        ('bateria_kwh', AZUL, 'Batería'),
                        ('fv_directa_kwh', VERDE, 'FV directa'),
                    )
                    barra = ft.Column(
                        controls=[
                            ft.Container(
                                width=22,
                                height=max(0.0, mes[clave] * escala),
                                bgcolor=color,
                                border_radius=4,
                                tooltip=f'{nombre}: {formato(mes[clave], 1)} kWh',
                                visible=mes[clave] > 0.01,
                            )
                            for clave, color, nombre in segmentos
                        ],
                        spacing=1,
                        alignment=ft.MainAxisAlignment.END,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                    tarjetas_meses.append(
                        ft.Container(
                            width=64,
                            padding=6,
                            border_radius=14,
                            bgcolor='#FFFFFF',
                            border=ft.Border.all(1, '#E2E8F0'),
                            content=ft.Column(
                                controls=[
                                    ft.Text(
                                        f"{formato(mes['consumo_kwh'], 0)} kWh",
                                        size=8,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXTO,
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                    ft.Container(
                                        height=66,
                                        alignment=ft.Alignment.BOTTOM_CENTER,
                                        content=barra,
                                    ),
                                    ft.Text(
                                        mes['mes'], size=9, color=GRIS,
                                        text_align=ft.TextAlign.CENTER,
                                    ),
                                ],
                                spacing=1,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        )
                    )
                return ft.Column(
                    controls=[
                        ft.Text(
                            'Cómo se cubre el consumo durante el año',
                            size=15,
                            weight=ft.FontWeight.BOLD,
                            color=TEXTO,
                        ),
                        ft.Text(
                            'Cada columna muestra el consumo del mes: placas directamente, batería y red.',
                            size=10,
                            color=GRIS,
                        ),
                        ft.Row(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Container(width=9, height=9, border_radius=5, bgcolor=color),
                                        ft.Text(nombre, size=9, color=GRIS),
                                    ],
                                    spacing=4,
                                )
                                for nombre, color in (
                                    ('FV directa', VERDE),
                                    ('Batería', AZUL),
                                    ('Red', '#94A3B8'),
                                )
                            ],
                            spacing=12,
                            wrap=True,
                        ),
                        ft.Row(
                            controls=tarjetas_meses,
                            spacing=5,
                            run_spacing=6,
                            wrap=True,
                        ),
                    ],
                    spacing=7,
                )

            def indicador_autonomia(valor, color, fondo_barra):
                return ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text('Consumo cubierto con solar', size=12, color=GRIS, expand=True),
                                ft.Text(
                                    f'{formato(valor, 1)} %', size=16,
                                    weight=ft.FontWeight.BOLD, color=color,
                                ),
                            ],
                        ),
                        ft.ProgressBar(
                            value=max(0.0, min(100.0, valor)) / 100,
                            color=color,
                            bgcolor=fondo_barra,
                            bar_height=9,
                        ),
                    ],
                    spacing=5,
                )

            tarjeta_sin = ft.Container(
                width=380,
                padding=20,
                border_radius=26,
                bgcolor='#F1F4F8',
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.POWER_OUTLINED, color='#64748B', size=21),
                                ft.Text(
                                    'SIN BATERÍA', size=13,
                                    weight=ft.FontWeight.BOLD, color='#475569',
                                ),
                            ],
                            spacing=9,
                        ),
                        indicador_autonomia(autosuficiencia_base, '#64748B', '#DCE3EB'),
                        ft.Text(
                            f"Aprovechas el {formato(fv_aprovechada_base, 1)} % de la producción FV.",
                            size=10, color=GRIS,
                        ),
                        ft.Container(height=1, bgcolor='#DCE3EB'),
                        ft.Text('Electricidad que aún compras a la red', size=11, color=GRIS),
                        ft.Text(
                            f'{formato(compra_base, 0)} kWh/año', size=22,
                            weight=ft.FontWeight.BOLD, color=TEXTO,
                        ),
                        ft.Text(
                            'La energía que los paneles no cubren se toma de la red.',
                            size=11, color=GRIS,
                        ),
                        crear_boton_burbuja(
                            texto='Seguir sin batería' if not seleccion else 'Elegir sin batería',
                            icono=ft.Icons.CHECK_ROUNDED if not seleccion else ft.Icons.ARROW_FORWARD_ROUNDED,
                            accion=lambda e: seleccionar_bateria(None),
                            ancho=190, alto=40, color_texto=GRIS,
                        ),
                    ],
                    spacing=9,
                ),
            )
            capacidad_con = float(con_bateria.get('capacidad_util_kwh') or 0)
            tarjeta_con = ft.Container(
                width=380,
                padding=20,
                border_radius=26,
                bgcolor='#EAF7EF',
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Icon(ft.Icons.BATTERY_CHARGING_FULL, color=VERDE, size=22),
                                ft.Text(
                                    f'CON UNA BATERÍA · {formato(capacidad_con, 1)} kWh',
                                    size=13, weight=ft.FontWeight.BOLD, color=VERDE_OSCURO,
                                    expand=True,
                                ),
                                ft.Container(
                                    padding=ft.Padding(left=9, right=9, top=5, bottom=5),
                                    border_radius=12,
                                    bgcolor='#D3F1DE' if es_previsualizacion else '#C1EBD0',
                                    content=ft.Text(
                                        'Ejemplo' if es_previsualizacion else 'Elegida',
                                        size=10, weight=ft.FontWeight.BOLD, color=VERDE_OSCURO,
                                    ),
                                ),
                            ],
                            spacing=8,
                        ),
                        ft.Text(
                            f"{con_bateria.get('fabricante', '')} {con_bateria.get('modelo', '')}".strip()
                            + f" · {formato(precio_bateria(con_bateria), 0)} € de equipo",
                            size=11, color=GRIS,
                        ),
                        indicador_autonomia(autosuficiencia_con, VERDE, '#CDE8D7'),
                        ft.Text(
                            f"Aprovechas el {formato(fv_aprovechada_con, 1)} % de la producción FV.",
                            size=10, color=VERDE_OSCURO,
                        ),
                        ft.Container(height=1, bgcolor='#CDE8D7'),
                        ft.Row(
                            controls=[
                                ft.Text('Autoconsumo adicional', size=12, color=VERDE_OSCURO, expand=True),
                                ft.Text(
                                    f'+{formato(reduccion_red, 0)} kWh/año', size=20,
                                    weight=ft.FontWeight.BOLD, color=VERDE_OSCURO,
                                ),
                            ],
                        ),
                        ft.Text(
                            f'+{formato(aumento_autosuficiencia, 1)} puntos de consumo cubierto',
                            size=11, weight=ft.FontWeight.W_600, color=VERDE_OSCURO,
                        ),
                        ft.Text(
                            f"La batería entrega {formato(con_bateria.get('energia_bateria_sin_sol_kwh', 0), 0)} "
                            f"kWh/año en horas sin producción solar "
                            f"({formato(con_bateria.get('cobertura_sin_sol_pct', 0), 0)} % "
                            'del consumo de esas horas).',
                            size=11, color='#276749',
                        ),
                        crear_boton_burbuja(
                            texto='Batería elegida' if seleccion.get('id') == con_bateria.get('id') else 'Elegir una batería',
                            icono=ft.Icons.CHECK_ROUNDED if seleccion.get('id') == con_bateria.get('id') else ft.Icons.BATTERY_CHARGING_FULL,
                            accion=lambda e, b=con_bateria: seleccionar_bateria(b),
                            ancho=200, alto=40, color_texto=VERDE_OSCURO,
                        ),
                    ],
                    spacing=9,
                ),
            )
            comparacion_visual = ft.Column(
                controls=[
                    ft.Text(
                        'Qué cambia al añadir batería', size=16,
                        weight=ft.FontWeight.BOLD, color=TEXTO,
                    ),
                    ft.Text(
                        'Compara la demanda horaria del perfil con la producción PVGIS de la ubicación y el coste orientativo de cada equipo.',
                        size=11, color=GRIS,
                    ),
                    crear_grafica_consumo_y_fv_horaria(),
                    ft.Row(
                        controls=[
                            ft.Container(
                                width=330,
                                padding=12,
                                border_radius=18,
                                bgcolor=(
                                    '#EAF7EF'
                                    if candidato.get('id') == con_bateria.get('id')
                                    else '#F8FAFC'
                                ),
                                border=ft.Border.all(
                                    1.5 if candidato.get('id') == con_bateria.get('id') else 1,
                                    VERDE if candidato.get('id') == con_bateria.get('id') else '#DCE5EF',
                                ),
                                on_click=lambda e, b=candidato: seleccionar_bateria(b),
                                content=ft.Column(
                                    controls=[
                                        ft.Text(
                                            f"{candidato.get('fabricante', '')} {candidato.get('modelo', '')}".strip(),
                                            size=12, weight=ft.FontWeight.BOLD, color=TEXTO,
                                        ),
                                        ft.Text(
                                            f"{formato(candidato.get('capacidad_util_kwh'), 1)} kWh · "
                                            f"{formato(precio_bateria(candidato), 0)} €",
                                            size=13, weight=ft.FontWeight.BOLD,
                                            color=VERDE_OSCURO if candidato.get('recomendada') else AZUL,
                                        ),
                                        ft.Text(
                                            f"+{formato(candidato.get('reduccion_compra_red_kwh'), 0)} kWh/año de autoconsumo"
                                            + (' · Recomendada' if candidato.get('recomendada') else ''),
                                            size=10, color=GRIS,
                                        ),
                                        ft.Text(
                                            texto_economico_candidato(candidato),
                                            size=9,
                                            color=(
                                                VERDE_OSCURO
                                                if candidato.get('rentable_con_coste_equipo')
                                                else GRIS
                                            ),
                                        ),
                                    ],
                                    spacing=4,
                                ),
                            )
                            for candidato in candidatos
                        ],
                        spacing=10,
                        run_spacing=10,
                        wrap=True,
                    ),
                    ft.Text(
                        estado.get('motivo_recomendacion') or '',
                        size=11, color=VERDE_OSCURO,
                    ),
                    ft.Text(
                        'Solo se recomienda una capacidad si su retorno simple estimado cabe dentro '
                        'de un filtro prudente de 8 años sobre el coste del equipo. La comparación descuenta la '
                        'compensación de excedentes que se deja de percibir.',
                        size=10, color=GRIS,
                    ),
                    ft.Row(
                        controls=[tarjeta_sin, tarjeta_con],
                        spacing=12,
                        run_spacing=12,
                        wrap=True,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Text(
                        f"La autonomía solar aumenta {formato(aumento_autosuficiencia, 1)} puntos "
                        'respecto al escenario sin batería. '
                        'La vista usa el perfil horario y la producción estimada de PVGIS.',
                        size=11, color=GRIS,
                    ),
                    crear_desglose_mensual(),
                ],
                spacing=10,
            )

        resumen_almacenamiento = (
            f"{formato(dimensionado.get('potencia_kwp'), 2)} kWp · "
            f"{formato(balance.get('consumo_total_kwh'), 0)} kWh/año"
        )
        recomendada = estado.get('recomendada')
        if recomendada:
            resumen_plegado = (
                f"{resumen_almacenamiento} · Propuesta: {recomendada.get('modelo', 'batería compatible')}"
            )
        else:
            resumen_plegado = (
                f"{resumen_almacenamiento} · Se recomienda seguir sin batería"
            )

        controles = [
            ft.Text(
                'Primero eliges el perfil horario. Después se compara, hora a hora, el consumo con la '
                'producción PVGIS para estimar excedentes, autoconsumo adicional y capacidad recomendada. '
                'La simulación comprueba si una batería aporta beneficio con la estrategia FV elegida.',
                size=11, color=GRIS),
        ]
        if comparacion_visual is not None:
            controles.append(comparacion_visual)
        if candidatos:
            controles.append(ft.Text(
                'Elige si quieres instalar una batería. Coste orientativo del equipo, sin IVA ni instalación.',
                size=10, color=GRIS))
        controles.append(ft.Text(
            'Tu CSV usa consumos medidos; los perfiles predeterminados son estimaciones.',
            size=10, color=GRIS))
        controles.append(ft.Text(
            f"Supuestos de simulación: {formato(EFICIENCIA_CARGA * 100, 0)} % de eficiencia de carga, "
            f"{formato(EFICIENCIA_DESCARGA * 100, 0)} % de descarga y estado inicial al "
            f"{formato(SOC_INICIAL_PCT * 100, 0)} %. El coste mostrado es del equipo, sin instalación.",
            size=10, color=GRIS))
        def cambiar_despliegue_almacenamiento(e):
            estado['almacenamiento_expandido'] = str(e.data).lower() == 'true'

        desplegable_almacenamiento = ft.ExpansionTile(
            title=ft.Text(
                'Almacenamiento para tu instalación',
                size=16,
                weight=ft.FontWeight.BOLD,
                color=TEXTO,
            ),
            subtitle=ft.Text(
                resumen_plegado,
                size=10,
                color=GRIS,
                max_lines=2,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
            leading=aplicar_vidrio_icono(ft.Container(
                        gradient=degradado_icono_translucido("#FFFFFF"),
                width=38,
                height=38,
                border_radius=19,
                alignment=ft.Alignment.CENTER,
                bgcolor=FONDO_ICONO_TRANSLUCIDO,
                content=ft.Icon(
                    ft.Icons.BATTERY_CHARGING_FULL,
                    size=21,
                    color=MORADO,
                ),
            )),
            controls=[ft.Column(controls=controles, spacing=12)],
            expanded=bool(estado.get('almacenamiento_expandido', False)),
            on_change=cambiar_despliegue_almacenamiento,
            tile_padding=ft.Padding(left=10, right=12, top=7, bottom=7),
            controls_padding=ft.Padding(left=12, right=12, top=4, bottom=12),
            expanded_alignment=ft.Alignment.TOP_LEFT,
            expanded_cross_axis_alignment=ft.CrossAxisAlignment.STRETCH,
            bgcolor=BLANCO,
            collapsed_bgcolor=BLANCO,
            icon_color=VERDE_OSCURO,
            collapsed_icon_color=GRIS,
            shape=ft.RoundedRectangleBorder(radius=18),
            collapsed_shape=ft.RoundedRectangleBorder(radius=18),
            animation_style=ft.AnimationStyle(
                duration=280,
                curve=ft.AnimationCurve.EASE_IN_OUT,
            ),
            maintain_state=True,
            dense=True,
        )
        resultados_ui.content = tarjeta(
            desplegable_almacenamiento,
            fondo=BLANCO,
            borde='#E4EAF0',
        )

    # ==========================================================
    # ANALIZAR
    # ==============================================================

    # Coordina perfiles horarios, producción local e inversor para ejecutar el análisis y guardar sus resultados.
    async def analizar(e):
        if not vista_analisis_vigente():
            return
        if estado.get('analisis_en_curso'):
            return
        # Una tarea automática y un clic pueden quedar en cola a la vez.
        # Un resultado ya vigente no debe borrarse al ejecutar la segunda.
        if estado.get('analisis_completado') and estado.get('tipo_perfil') == selector_perfil.value:
            return
        estado['analisis_en_curso'] = True
        tipo_al_iniciar = selector_perfil.value
        # Una consulta utiliza una instantánea: navegar no cambia sus entradas.
        datos_consulta = copy.deepcopy(datos)
        estado['error_analisis'] = None
        try:
            # Cede el turno para que la vista quede montada antes de actualizar.
            await asyncio.sleep(0.05)
            # Sincroniza la zona de carga y la explicación con la opción visible,
            # incluso si el control perdió su evento al restaurar la pantalla.
            panel_csv.visible = selector_perfil.value == 'csv'
            resumen_csv.visible = panel_csv.visible
            actualizar_ayuda_perfil()
            estado['analisis_completado'] = False
            estado['completado'] = False
            datos.setdefault('balance_economico', {}).clear()
            resultados_ui.content = None
            actualizar_estado_boton_burbuja(boton_balance, False)

            texto_estado.value = (
                "Preparando perfil horario de consumo..."
            )

            texto_estado.color = GRIS

            page.update()


            tipo_seleccionado = selector_perfil.value
            consumo_para_perfil = dict(consumo)
            if tipo_seleccionado == 'csv':
                try:
                    await asyncio.to_thread(
                        preparar_perfil_csv_anual,
                        consumo_para_perfil.get('perfil_horario'),
                    )
                except (TypeError, ValueError):
                    panel_csv.visible = True
                    texto_ayuda_perfil.value = (
                        'Para usar esta opción, carga primero un CSV horario válido en el panel de la derecha.'
                    )
                    texto_archivo_baterias.value = 'Elige un archivo CSV con datos horarios de consumo.'
                    texto_archivo_baterias.color = GRIS
                    texto_estado.value = 'Falta cargar un CSV horario válido.'
                    texto_estado.color = ROJO
                    estado['error_analisis'] = texto_estado.value
                    page.update()
                    return
                tipo_para_calculo = 'referencia'
            else:
                # Si hay un CSV guardado pero el usuario escoge un perfil estimado,
                # no dejamos que obtener_perfil_personalizado priorice el CSV.
                consumo_para_perfil['perfil_horario'] = None
                tipo_para_calculo = tipo_seleccionado

            if tipo_para_calculo is not None:
                perfil_info = await asyncio.to_thread(
                    obtener_perfil_personalizado,
                    consumo_para_perfil,
                    tipo_para_calculo,
                )

            perfil_info['tipo_perfil'] = tipo_seleccionado

            perfil_consumo = perfil_info[
                "perfil_horario"
            ]


            texto_estado.value = (
                "Consultando producción horaria en PVGIS..."
            )

            page.update()


            resultado_pvgis = await asyncio.to_thread(

                consultar_pvgis_horario,

                datos_consulta,

                perfil_info,
            )


            anio_referencia = perfil_info.get('anio_referencia') or 2026
            perfil_fv_sin_recorte = perfil_pvgis_local(
                resultado_pvgis, anio_referencia,
                canarias=float(datos.get('ubicacion', {}).get('latitud') or datos.get('solar', {}).get('latitud') or 40) < 30,
            )
            if not inversor:
                raise ValueError('No existe un inversor compatible seleccionado.')
            # La estrategia confirmada del paso 3 fija la energía anual. PVGIS
            # aporta su reparto horario local; después se conserva el límite
            # físico del inversor, aunque implique reducir ese total estimado.
            produccion_paso3 = float(dimensionado.get('produccion_anual_kwh') or 0)
            suma_horaria = math.fsum(perfil_fv_sin_recorte)
            if produccion_paso3 > 0 and suma_horaria > 0:
                factor_final = produccion_paso3 / suma_horaria
                perfil_fv_sin_recorte = [v * factor_final for v in perfil_fv_sin_recorte]
            perfil_fv = limitar_produccion(perfil_fv_sin_recorte, inversor)


            perfil_consumo, perfil_fv = ajustar_perfiles(

                perfil_consumo,

                perfil_fv,
            )

            # El tiempo complementa la explicación, pero no debe retrasar
            # el resultado energético ni obligar a abrir otra pestaña.
            contexto_sol = None
            error_sol = None


            texto_estado.value = 'Comparando el perfil horario con PVGIS y las baterías compatibles...'
            page.update()
            resultado = await asyncio.to_thread(
                analizar_baterias, perfil_consumo, perfil_fv, inversor)
            resultado = await asyncio.to_thread(
                aplicar_criterio_economico_baterias,
                resultado,
                anio_referencia,
            )
            umbral_consumo = None
            calcular_umbral = False
            alternativas_fv = await asyncio.to_thread(
                preparar_alternativas, datos, perfil_consumo, perfil_fv_sin_recorte,
            )
            # Si el usuario cambia de perfil durante la consulta, descarta
            # estos resultados; el nuevo perfil se analizará a continuación.
            if (tipo_al_iniciar != selector_perfil.value
                    or not vista_analisis_vigente()):
                return
            estado['candidatos'] = resultado['baterias']
            estado['contexto_sol_local'] = contexto_sol
            estado['error_sol_local'] = error_sol
            estado['consultando_sol_local'] = True
            estado['recomendada'] = resultado.get('recomendada')
            estado['motivo_recomendacion'] = resultado.get('motivo_recomendacion')
            estado['umbral_consumo_bateria'] = umbral_consumo
            estado['calculando_umbral_consumo'] = calcular_umbral
            estado.pop('error_umbral_consumo', None)
            balance = resultado['balance_sin_bateria']

            # Al añadir datos meteorológicos se conserva una elección que
            # siga perteneciendo al catálogo compatible recalculado.
            actualizar_seleccion_bateria(estado)
            estado['modelo_almacenamiento'] = 'eleccion_usuario_v3_' + MODELO_PERFIL + VERSION_PRECIOS + '_carga_umbral_v1' + MODELO_HOGAR + VERSION_TARIFA
            estado['estrategia_almacenamiento'] = dimensionado.get('estrategia')


            # ==================================================
            # GUARDAR
            # ==============================================================

            estado['alternativas_fv'] = alternativas_fv
            estado['anio_referencia'] = anio_referencia
            estado['tipo_perfil'] = selector_perfil.value
            datos.setdefault('balance_economico', {}).clear()
            estado[
                "perfil_consumo"
            ] = perfil_consumo


            estado[
                "perfil_consumo_info"
            ] = perfil_info


            estado[
                "perfil_fv"
            ] = perfil_fv


            estado[
                "anio_pvgis"
            ] = resultado_pvgis.get(
                "anio_pvgis"
            )


            estado[
                "balance_sin_bateria"
            ] = balance


            estado[
                "analisis_completado"
            ] = True


            estado[
                "completado"
            ] = True


            texto_estado.value = (
                (
                    "Análisis energético completado. "
                    "Ya puedes continuar al balance económico."
                )
            )


            texto_estado.color = VERDE_OSCURO


            estado['etapa_baterias'] = 2


            actualizar_estado_boton_burbuja(

                boton_balance,

                True,
            )

            # Publica ambos pasos antes de esperar a las API meteorológicas.
            # La pestaña que haya elegido el usuario se conserva al refrescar.
            actualizar_etapa_baterias()
            page.update()
            # El caso actual se muestra antes de explorar más consumo. Cada
            # escenario conserva el perfil, la producción y el equipo elegidos.
            if calcular_umbral:
                error_umbral = None
                try:
                    umbral_consumo = await asyncio.to_thread(
                        buscar_umbral_consumo_bateria, perfil_consumo, perfil_fv,
                        inversor, resultado['baterias'], anio_referencia,
                    )
                except Exception as error:
                    error_umbral = str(error)
                if not vista_analisis_vigente() or tipo_al_iniciar != selector_perfil.value:
                    return
                estado['umbral_consumo_bateria'] = umbral_consumo
                estado['calculando_umbral_consumo'] = False
                estado['error_umbral_consumo'] = error_umbral
                actualizar_etapa_baterias()
                page.update()
            try:
                lugar_sol = datos_consulta.get('ubicacion') or {}
                solar_sol = datos_consulta.get('solar') or {}
                contexto_sol = await asyncio.to_thread(
                    consultar_sol_local,
                    lugar_sol.get('latitud') if lugar_sol.get('latitud') is not None else solar_sol.get('latitud'),
                    lugar_sol.get('longitud') if lugar_sol.get('longitud') is not None else solar_sol.get('longitud'),
                    min(int(anio_referencia), datetime.now().year - 1))
            except Exception as error:
                error_sol = str(error)
            if vista_analisis_vigente() and tipo_al_iniciar == selector_perfil.value:
                estado['contexto_sol_local'] = contexto_sol
                estado['error_sol_local'] = error_sol
                estado['consultando_sol_local'] = False


        except Exception as error:

            if not vista_analisis_vigente():
                return

            estado['analisis_completado'] = False
            estado['completado'] = False
            estado['error_analisis'] = str(error)
            texto_estado.value = (
                f"Error: {error}"
            )

            texto_estado.color = ROJO


        finally:
            # No se retorna desde finally: conservar errores y dejar que la
            # vista nueva gestione sus propias tareas evita cargas bloqueadas.
            if vista_analisis_vigente():
                estado['analisis_en_curso'] = False
                actualizar_etapa_baterias()
                if tipo_al_iniciar != selector_perfil.value:
                    page.run_task(analizar, None)


    # El análisis se prepara automáticamente para el perfil visible. Abrir un
    # paso muestra su información sin transformar la flecha en un cargador.
    def actualizar_ayuda_perfil():
        tipo_actual = selector_perfil.value
        if tipo_actual == 'csv':
            if consumo.get('perfil_horario') is not None:
                periodo_anual = consumo.get('es_periodo_anual', True)
                dias_periodo = consumo.get('dias_periodo')
                texto_ayuda_perfil.value = (
                    'Se usará el perfil horario medido del año cargado.'
                    if periodo_anual
                    else (
                        f'Se extrapola el horario de {dias_periodo} días a un año estimado; '
                        'no contempla cambios estacionales.'
                    )
                )
                texto_archivo_baterias.value = (
                    f"{consumo.get('nombre_factura') or 'CSV horario'} · "
                    f"{formato(consumo.get('numero_registros'), 0)} registros"
                )
                texto_archivo_baterias.color = VERDE_OSCURO
            else:
                texto_ayuda_perfil.value = 'Carga un CSV horario válido para continuar con esta opción.'
        elif tipo_actual == 'nocturno':
            texto_ayuda_perfil.value = (
                'Referencia orientativa con más consumo por la tarde-noche, ajustada a tu consumo anual. '
                'Consulta la procedencia en «Fuente»; no son lecturas de tu vivienda.'
            )
        elif tipo_actual == 'diurno':
            texto_ayuda_perfil.value = (
                'Referencia orientativa con más demanda durante el día, ajustada a tu consumo anual. '
                'Consulta la procedencia en «Fuente»; no son lecturas de tu vivienda.'
            )
        elif tipo_actual == 'turnos':
            texto_ayuda_perfil.value = (
                'Referencia orientativa con dos franjas de consumo, por la mañana y la tarde-noche, '
                'ajustada a tu consumo anual. El patrón no acredita una jornada laboral por turnos.'
            )
        elif tipo_actual == 'teletrabajo':
            texto_ayuda_perfil.value = (
                'Referencia orientativa con demanda diurna más repartida, ajustada a tu consumo anual. '
                'Es un ejemplo de uso en casa; el patrón no demuestra que los habitantes teletrabajen.'
            )
        else:
            texto_ayuda_perfil.value = (
                'Perfil horario procedente de tu CSV. La gráfica suma los kWh registrados en cada mes; '
                'si el archivo no cubre el año completo, los meses extrapolados son estimaciones.'
            )

    actualizar_ayuda_perfil()

    # ==========================================================
    # ANÁLISIS EN DOS PASOS: INSTALACIÓN Y OPCIONES; DECISIÓN Y COMPARACIÓN
    # ============================================================== 

    estado['etapa_baterias'] = min(
        max(int(estado.get('etapa_baterias') or 1), 1),
        3,
    ) if estado.get('analisis_completado') else 1
    ancho_menu_etapas = 200 if float(page.width or 1200) < 1100 else 250
    ancho_control_etapa = ancho_menu_etapas - 24
    ancho_vista_baterias = float(page.width or 1200)
    margen_contenido_baterias = (
        340 if ancho_vista_baterias >= 1100
        else 20 if ancho_vista_baterias < 650
        else 32
    )
    menu_etapas = ft.Column(spacing=8, tight=True)
    panel_etapa = ft.Container(
        key='panel_analisis_bateria',
        # Este panel vive dentro de `contenido`, una columna con scroll
        # vertical. No debe usar flex vertical (expand), porque el scroll no
        # proporciona una altura acotada y Flet puede dejar su contenido vacío.
        # Fijar el ancho disponible evita que la fila del menú y su panel de
        # detalle colapsen al medir sus hijos flexibles dentro del scroll.
        width=max(280, ancho_vista_baterias - margen_contenido_baterias),
        padding=18,
    )

    titulo_resumen_izquierda = ft.Container(
        offset=ft.Offset(-1.25, 0),
        animate_offset=ft.Animation(1350, ft.AnimationCurve.EASE_OUT_BACK),
        opacity=0,
        animate_opacity=ft.Animation(850, ft.AnimationCurve.EASE_OUT),
        content=ft.Text('Tu instalación personalizada', size=17, weight=ft.FontWeight.BOLD, color=TEXTO),
    )
    titulo_resumen_derecha = ft.Container(
        offset=ft.Offset(1.25, 0),
        animate_offset=ft.Animation(1350, ft.AnimationCurve.EASE_OUT_BACK),
        opacity=0,
        animate_opacity=ft.Animation(850, ft.AnimationCurve.EASE_OUT),
        content=ft.Text('de un vistazo', size=17, weight=ft.FontWeight.BOLD, color=AZUL),
    )

    def crear_resumen_punto_partida():
        ubicacion_resumen = datos.get('ubicacion') or {}
        modulo = dimensionado.get('modulo') or {}
        latitud = ubicacion_resumen.get('latitud')
        longitud = ubicacion_resumen.get('longitud')
        area = ubicacion_resumen.get('area_tejado')
        ancho = ubicacion_resumen.get('ancho_tejado')
        alto = ubicacion_resumen.get('alto_tejado')
        max_paneles = dimensionado.get('max_paneles_tejado')
        consumo_anual = consumo.get('consumo_anual_kwh')

        coordenadas = (
            f'{formato(latitud, 5)} / {formato(longitud, 5)}'
            if latitud is not None and longitud is not None else 'No disponibles'
        )
        resumen_tejado = ' · '.join([
            f'{formato(area, 1)} m²' if area else 'Área no disponible',
            f'{formato(ancho, 1)} × {formato(alto, 1)} m' if ancho and alto else 'Medidas no disponibles',
            f'{formato(max_paneles, 0)} paneles máx.' if max_paneles is not None else 'Máximo no disponible',
        ])
        
        nombre_modulo = ' '.join(
            str(parte).strip()
            for parte in (
                modulo.get('fabricante'),
                modulo.get('modelo') or modulo.get('familia'),
            )
            if parte
        )
        nombre_modulo = nombre_modulo or 'No seleccionado'
        potencia_modulo = modulo.get('potencia_w')
        detalle_modulo = (
            f'{nombre_modulo} · {formato(potencia_modulo, 0)} Wp'
            if potencia_modulo else nombre_modulo
        )
        nombre_inversor = ' '.join(
            str(parte).strip()
            for parte in (inversor.get('fabricante'), inversor.get('modelo') or inversor.get('nombre'))
            if parte
        ) if isinstance(inversor, dict) else ''
        nombre_inversor = nombre_inversor or 'No seleccionado'
        potencia_inversor = inversor.get('potencia_nominal_kw') if isinstance(inversor, dict) else None
        detalle_inversor = (
            f'{nombre_inversor} · {formato(potencia_inversor, 1)} kW'
            if potencia_inversor else nombre_inversor
        )

        resumen = [
            ('Coordenadas', coordenadas, '#2563EB', '#EFF6FF', 150),
            ('Tejado · área, medidas y máximo', resumen_tejado, '#0891B2', '#ECFEFF', 315),
            ('Consumo eléctrico', f'{formato(consumo_anual, 0)} kWh/año' if consumo_anual else 'No disponible', '#EA580C', '#FFF7ED', 145),
            ('Módulo fotovoltaico', detalle_modulo, '#B45309', '#FFFBEB', 265),
            ('Inversor', detalle_inversor, '#7C3AED', '#F5F3FF', 270),
        ]

        def dato_resumen(etiqueta, valor, acento, fondo, ancho_capsula):
            bordes_por_acento = {
                '#2563EB': '#93B8F5',
                '#0891B2': '#63C9D8',
                '#EA580C': '#F49A65',
                '#B45309': '#D99A48',
                '#7C3AED': '#AE91F1',
            }
            return ft.Container(
                width=ancho_capsula,
                padding=ft.Padding(left=9, right=9, top=8, bottom=8),
                border_radius=22,
                gradient=ft.LinearGradient(
                    begin=ft.Alignment.TOP_LEFT,
                    end=ft.Alignment.BOTTOM_RIGHT,
                    colors=['#FFFFFFFF', fondo, '#FAFCFF'],
                ),
                border=ft.Border.all(1.8, bordes_por_acento.get(acento, '#A8B9CD')),
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Container(width=6, height=6, border_radius=3, bgcolor=acento),
                                ft.Text(etiqueta, size=10, weight=ft.FontWeight.BOLD, color=acento,
                                        max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                            ],
                            spacing=5,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Text(
                            valor, size=13, weight=ft.FontWeight.BOLD, color=TEXTO,
                            max_lines=2, overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    spacing=4,
                    tight=True,
                ),
            )

        capsulas = [dato_resumen(*dato) for dato in resumen]
        return ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Column(
                            controls=[
                                titulo_resumen_izquierda,
                                ft.Container(width=170, height=2, border_radius=1, bgcolor='#94A3B8'),
                            ],
                            spacing=7,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Column(
                            controls=[
                                titulo_resumen_derecha,
                                ft.Container(width=112, height=2, border_radius=1, bgcolor=AZUL),
                            ],
                            spacing=7,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ],
                    spacing=12,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=capsulas,
                    spacing=6,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            spacing=16,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    panel_resumen_instalacion.content = crear_resumen_punto_partida()

    async def animar_resumen_instalacion():
        await asyncio.sleep(0.22)
        titulo_resumen_izquierda.offset = ft.Offset(0, 0)
        titulo_resumen_derecha.offset = ft.Offset(0, 0)
        titulo_resumen_izquierda.opacity = 1
        titulo_resumen_derecha.opacity = 1
        try:
            titulo_resumen_izquierda.update()
            titulo_resumen_derecha.update()
            panel_resumen_instalacion.update()
        except RuntimeError:
            return

    def crear_resumen_perfil_seleccionado():
        nombre = nombres_perfil.get(selector_perfil.value, 'Perfil de consumo')
        consumo_anual = consumo.get('consumo_anual_kwh') or 0
        balance_perfil = estado.get('balance_sin_bateria') or {}
        dimensionado_actual = datos.get('dimensionado') or {}
        potencia_fv = float(dimensionado_actual.get('potencia_kwp') or 0)
        produccion_fv = float(balance_perfil.get('produccion_total_kwh') or 0)
        if not estado.get('analisis_completado'):
            produccion_fv = 0.0  # No mostrar producción de una ubicación anterior.
        autoconsumo = float(balance_perfil.get('autoconsumo_directo_kwh') or 0)
        excedentes = float(balance_perfil.get('excedentes_kwh') or 0)
        perfil_medicion = 'Perfil horario medido · CSV' if selector_perfil.value == 'csv' else 'Perfil horario estimado'

        def dato_perfil(etiqueta, valor, color=TEXTO):
            return ft.Container(
                width=190,
                padding=ft.Padding(left=10, right=10, top=8, bottom=8),
                border_radius=13,
                bgcolor='#FFFFFF',
                border=ft.Border.all(1, '#E8EDF3'),
                content=ft.Column(
                    controls=[
                        ft.Text(etiqueta, size=9, color=GRIS),
                        ft.Text(valor, size=12, weight=ft.FontWeight.BOLD, color=color,
                                max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                    ],
                    spacing=2,
                    tight=True,
                ),
            )

        detalles = [
            dato_perfil('Consumo anual', f'{formato(consumo_anual, 0)} kWh' if consumo_anual else 'Pendiente'),
            dato_perfil('Potencia FV', f'{formato(potencia_fv, 2)} kWp' if potencia_fv else 'Pendiente'),
            dato_perfil('Producción PVGIS', f'{formato(produccion_fv, 0)} kWh/año' if produccion_fv else 'Se calcula al analizar', VERDE_OSCURO),
        ]
        if estado.get('analisis_completado'):
            detalles.extend([
                dato_perfil('Autoconsumo directo', f'{formato(autoconsumo, 0)} kWh/año', VERDE_OSCURO),
                dato_perfil('Excedentes FV', f'{formato(excedentes, 0)} kWh/año', AZUL),
            ])

        return ft.Container(
            padding=14,
            border_radius=18,
            bgcolor='#F8FAFC',
            border=ft.Border.all(1, '#E8EDF3'),
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.HOME_ROUNDED, color=VERDE, size=21),
                            ft.Column(
                                controls=[
                                    ft.Text('Perfil seleccionado', size=9, color=GRIS),
                                    ft.Text(nombre, size=13, weight=ft.FontWeight.BOLD, color=TEXTO),
                                    ft.Text(perfil_medicion, size=10, color=GRIS),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                        ],
                        spacing=9,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Row(controls=detalles, spacing=7, run_spacing=7, wrap=True),
                    texto_estado,
                ],
                spacing=8,
            ),
        )

    def detalle_etapa_baterias(numero):
        analizado = bool(estado.get('analisis_completado'))
        if numero == 1:
            nombre = nombres_perfil.get(selector_perfil.value, 'Perfil')
            consumo_anual = consumo.get('consumo_anual_kwh') or 0
            return f"{nombre} · {formato(consumo_anual, 0)} kWh/año" if consumo_anual else nombre
        if not analizado:
            return 'Pendiente de calcular el perfil horario'

        balance_actual = estado.get('balance_sin_bateria') or {}
        candidatos_actuales = estado.get('candidatos') or []
        if numero == 2:
            return f'{len(candidatos_actuales)} modelos compatibles · tú eliges'
        elegida = estado.get('seleccionada')
        return ('Con ' + str(elegida.get('modelo')) if elegida else 'Sin batería seleccionada')

    def crear_estado_etapa(numero, titulo, detalle, activa, completada, habilitada):
        color_numero = VERDE if activa or completada else GRIS
        fondo_numero = '#DCFCE7' if activa or completada else '#F1F5F9'
        borde = VERDE if activa else '#DCE5EF'
        return ft.Container(
            width=ancho_control_etapa,
            padding=ft.Padding(left=10, right=10, top=10, bottom=10),
            border_radius=17,
            bgcolor='#F0FDF4' if activa else '#FFFFFF',
            border=ft.Border.all(1.5 if activa else 1, borde),
            opacity=1 if habilitada else 0.62,
            on_click=(lambda e, n=numero: seleccionar_etapa_baterias(n)) if habilitada else None,
            ink=habilitada,
            content=ft.Row(
                controls=[
                    ft.Container(
                        width=28,
                        height=28,
                        border_radius=14,
                        alignment=ft.Alignment.CENTER,
                        bgcolor=fondo_numero,
                        content=ft.Text(
                            '✓' if completada else str(numero),
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color=color_numero,
                        ),
                    ),
                    ft.Column(
                        controls=[
                            ft.Text(titulo, size=11, weight=ft.FontWeight.BOLD, color=TEXTO),
                            ft.Text(detalle, size=9, color=GRIS, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                ],
                spacing=9,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

    def seleccionar_etapa_baterias(numero):
        if numero > 1 and not estado.get('analisis_completado'):
            texto_estado.value = 'Primero calcula el autoconsumo para ver la recomendación.'
            texto_estado.color = GRIS
            page.update()
            return
        estado['etapa_baterias'] = numero
        actualizar_etapa_baterias()

    # Construye la información del apartado abierto del análisis: equipo, rentabilidad o comparación.
    def crear_contenido_etapa(numero):
        if numero == 1:
            return ft.Column(
                controls=[
                    crear_resumen_perfil_seleccionado(),
                ],
                spacing=10,
            )

        secciones_abiertas = estado.setdefault(
            'secciones_analisis_abiertas',
            {'baterias': False, 'decision': False, 'comparacion': False},
        )
        # La comparación tiene su propio paso y conserva la selección al
        # refrescar los resultados; no se fusiona con la valoración económica.
        secciones_abiertas.setdefault('comparacion', False)
        contenidos_secciones = {}
        referencias_secciones = {}
        paneles_detalle_ref = {}
        panel_vacio_ref = {'control': None}
        progresos_por_seccion = {}
        errores_por_seccion = {}
        # Tres pasos con el mismo formato; en ventanas estrechas pueden
        # saltar de fila sin comprimir el título ni sacar la flecha de su cápsula.
        ancho_analisis = max(280, ancho_vista_baterias - margen_contenido_baterias - 36)
        # Reserva exactamente tres anchos más dos separaciones. Se reduce
        # espacio interior antes de enviar un paso a la siguiente fila.
        ancho_capsula_menu = (min(330, (ancho_analisis - 20) / 3) if ancho_analisis >= 720 else
                              (ancho_analisis - 10) / 2 if ancho_analisis >= 540 else ancho_analisis)
        color_flecha_normal = '#475569'
        numero_paso_seccion = {'baterias': 1, 'decision': 2, 'comparacion': 3}

        def crear_menu_desplegable(titulo, resumen, icono, clave, contenido, color=MORADO):
            contenidos_secciones[clave] = (titulo, contenido)
            activa = bool(secciones_abiertas.get(clave, False))
            simbolo = ft.Icon(icono, size=19, color=MORADO if activa else GRIS)
            etiqueta = ft.Text(f'Paso {numero_paso_seccion[clave]} · ' +
                               {'baterias': 'Tu instalación', 'decision': 'Compara y elige',
                                'comparacion': 'Comparación'}[clave], size=13,
                               weight=ft.FontWeight.BOLD if activa else ft.FontWeight.W_500,
                               color=MORADO if activa else GRIS)
            linea = ft.Container(height=3, border_radius=2,
                                 bgcolor=MORADO if activa else '#00000000',
                                 animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT))
            revision_pulsacion = {'valor': 0}

            async def terminar_expansion(revision):
                await asyncio.sleep(0.2)
                if (revision != revision_pulsacion['valor']
                        or not secciones_abiertas.get(clave)
                        or not vista_analisis_vigente()):
                    return
                tab.scale = 1.07 if tab.data.get('hover') else 1.04
                try:
                    tab.update()
                except RuntimeError:
                    pass

            def seleccionar_menu(e, nombre=clave):
                revision_pulsacion['valor'] += 1
                for seccion in secciones_abiertas:
                    secciones_abiertas[seccion] = seccion == nombre
                for seccion, (tab, icono_tab, texto_tab, subrayado) in referencias_secciones.items():
                    elegida = seccion == nombre
                    tab.bgcolor = '#80FFFFFF' if elegida else '#00000000'
                    tab.blur = ft.Blur(8, 8) if elegida else None
                    tab.border = ft.Border.all(1.4, '#DDFFFFFF' if elegida else '#00000000')
                    tab.scale = 1.07 if elegida else 1
                    tab.shadow = None
                    icono_tab.color = texto_tab.color = MORADO if elegida else GRIS
                    texto_tab.weight = ft.FontWeight.BOLD if elegida else ft.FontWeight.W_500
                    subrayado.bgcolor = MORADO if elegida else '#00000000'
                for seccion, panel in paneles_detalle_ref.items():
                    panel.visible = seccion == nombre
                    panel.opacity = 1
                vacio = panel_vacio_ref.get('control')
                if vacio is not None:
                    vacio.visible = False
                contenedor = panel_vacio_ref.get('contenedor')
                if contenedor is not None:
                    contenedor.visible = bool(estado.get('analisis_completado'))
                progreso = progresos_por_seccion.get(nombre)
                if progreso is not None and not estado.get('analisis_completado'):
                    progreso.visible = True
                page.update()
                page.run_task(terminar_expansion, revision_pulsacion['valor'])
                if not estado.get('analisis_completado') and not estado.get('analisis_en_curso'):
                    estado['error_analisis'] = None
                    page.run_task(analizar, None)

            tab = ft.Container(
                key='pestana_analisis_' + clave, data={'hover': False},
                width=min(240, ancho_capsula_menu), height=48,
                padding=ft.Padding(left=10, right=10, top=8, bottom=0),
                border_radius=12, bgcolor='#80FFFFFF' if activa else '#00000000',
                blur=ft.Blur(8, 8) if activa else None,
                border=ft.Border.all(1.4, '#DDFFFFFF' if activa else '#00000000'),
                shadow=None, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                scale=1.04 if activa else 1,
                animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT_CUBIC),
                animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                on_click=seleccionar_menu, ink=False,
                content=ft.Column(controls=[
                    ft.Row(controls=[simbolo, etiqueta], spacing=8,
                           alignment=ft.MainAxisAlignment.CENTER),
                    linea,
                ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            )
            def hover(e):
                tab.data['hover'] = str(e.data).lower() == 'true'
                tab.scale = (1.07 if tab.data['hover'] else 1.04) if secciones_abiertas.get(clave) else (1.04 if tab.data['hover'] else 1)
                tab.bgcolor = '#80FFFFFF' if secciones_abiertas.get(clave) else '#00000000'
                tab.shadow = None
                tab.update()
            tab.on_hover = hover
            referencias_secciones[clave] = (tab, simbolo, etiqueta, linea)
            return tab

        def presentar_pasos_analisis(controles_menu, nota=None):
            clave_activa = next(
                (
                    clave
                    for clave, abierto in secciones_abiertas.items()
                    if abierto and clave in contenidos_secciones
                ),
                None,
            )
            menu_izquierda = ft.Column(
                controls=controles_menu,
                spacing=8,
                width=ancho_analisis,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
            paneles_detalle = {}
            colores_seccion = {
                'baterias': MORADO,
                'decision': '#9333EA',
                'comparacion': MORADO,
            }
            for clave, (titulo, contenido) in contenidos_secciones.items():
                activo = clave == clave_activa
                color_seccion = colores_seccion.get(clave, VERDE_OSCURO)
                icono_panel = aplicar_vidrio_icono(ft.Container(
                                  gradient=degradado_icono_translucido("#FFFFFF"),
                    width=38,
                    height=38,
                    border_radius=19,
                    bgcolor=FONDO_ICONO_TRANSLUCIDO,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(
                        ft.Icons.ARROW_FORWARD_ROUNDED,
                        size=19,
                        color=color_seccion if activo else GRIS,
                    ),
                ))
                paneles_detalle[clave] = ft.Container(
                    visible=activo,
                    opacity=1,
                    border_radius=18,
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    icono_panel,
                                    ft.Text(
                                        titulo,
                                        size=15,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXTO,
                                        expand=True,
                                    ),
                                ],
                                spacing=12,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            contenido,
                        ],
                        spacing=12,
                        horizontal_alignment=ft.CrossAxisAlignment.START,
                    ),
                    animate_opacity=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                )
            panel_vacio = ft.Column(
                visible=clave_activa is None,
                controls=[
                    ft.Row(
                        controls=[
                            aplicar_vidrio_icono(ft.Container(
                                gradient=degradado_icono_translucido("#FFFFFF"),
                                width=38,
                                height=38,
                                border_radius=19,
                                bgcolor=FONDO_ICONO_TRANSLUCIDO,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(
                                    ft.Icons.ARROW_FORWARD_ROUNDED,
                                    size=19,
                                    color=GRIS,
                                ),
                            )),
                            ft.Text(
                                'Análisis de la batería',
                                size=15,
                                weight=ft.FontWeight.BOLD,
                                color=TEXTO,
                            ),
                        ],
                        spacing=12,
                    ),
                    ft.Text(
                        'Selecciona uno de los apartados para ver su información.',
                        size=11,
                        color=GRIS,
                    ),
                ],
                spacing=12,
            )
            capsula_detalle = ft.Container(
                key='detalle_analisis_bateria',
                visible=clave_activa is not None and bool(estado.get('analisis_completado')),
                # Esta fila está dentro de una columna con scroll. Evitar
                # `expand=True` aquí: Flet puede medir el hijo flexible con
                # ancho cero al sustituir el contenido desde un on_click.
                # El ancho explícito mantiene visible el panel al abrir cada
                # apartado, también después de actualizar el árbol de controles.
                width=ancho_analisis,
                padding=20,
                border_radius=24,
                bgcolor='#FFFFFF',
                border=ft.Border.all(1, '#DCE5EF'),
                content=ft.Column(
                    controls=[
                        panel_vacio,
                        *paneles_detalle.values(),
                        *([nota] if nota is not None else []),
                    ],
                    spacing=12,
                    horizontal_alignment=ft.CrossAxisAlignment.START,
                ),
            )
            paneles_detalle_ref.clear()
            paneles_detalle_ref.update(paneles_detalle)
            panel_vacio_ref['control'] = panel_vacio
            panel_vacio_ref['contenedor'] = capsula_detalle

            # Los paneles permanecen montados al cambiar de paso: únicamente
            # cambia su visibilidad, evitando que desaparezca el análisis.
            selector_pasos = (ft.Row(
                key='opciones_analisis_bateria', width=ancho_analisis,
                controls=controles_menu, spacing=10, run_spacing=10, wrap=True,
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ) if ancho_analisis >= 540 else menu_izquierda)
            return ft.Column(
                width=ancho_analisis,
                controls=[selector_pasos,
                          ft.Text(str(estado.get('error_analisis') or ''), size=13, color=ROJO,
                                  visible=clave_activa is not None and bool(estado.get('error_analisis'))),
                          capsula_detalle],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )

        if not estado.get('analisis_completado'):
            def contenido_pendiente(mensaje, clave):
                error_guardado = estado.get('error_analisis')
                aviso_error = ft.Text(
                    f"No se pudo calcular: {error_guardado}. "
                    'Vuelve a abrir este apartado para reintentar.' if error_guardado else '',
                    visible=bool(error_guardado),
                    size=14,
                    color=ROJO,
                )
                errores_por_seccion[clave] = aviso_error
                progreso = ft.Row(
                    visible=bool(estado.get('analisis_en_curso')),
                    controls=[
                        ft.Text('Preparando los datos de tu instalación…', size=14, color=GRIS),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
                progresos_por_seccion[clave] = progreso
                return ft.Column(
                    controls=[
                        ft.Text(mensaje, size=14, color=GRIS),
                        aviso_error,
                        progreso,
                    ],
                    spacing=8,
                )

            controles_menu = [
                    crear_menu_desplegable(
                        'Tu instalación y baterías', 'Consumo, instalación y conclusión', ft.Icons.BATTERY_CHARGING_FULL,
                        'baterias', ft.Column(controls=[
                            crear_resumen_perfil_seleccionado(),
                            contenido_pendiente('La producción local y las opciones compatibles se actualizan automáticamente.', 'baterias'),
                        ], spacing=12),
                    ),
                    crear_menu_desplegable(
                        'Compara y elige tu batería', 'Capacidad, autoconsumo y coste', ft.Icons.QUERY_STATS,
                        'decision', contenido_pendiente('El resultado combina excedentes, consumo fuera de las horas solares y precio del equipo.', 'decision'),
                    ),
                ]
            controles_menu.append(crear_menu_desplegable(
                'Paneles frente a paneles con batería', 'Resumen general de tu instalación',
                ft.Icons.COMPARE_ARROWS_ROUNDED, 'comparacion',
                contenido_pendiente('La comparación se mostrará con los mismos datos de consumo y producción.', 'comparacion'),
            ))
            return presentar_pasos_analisis(controles_menu)

        candidatos = estado.get('candidatos') or []
        seleccion = estado.get('seleccionada') or {}
        balance = estado.get('balance_sin_bateria') or {}
        recomendada = estado.get('recomendada') or next(
            (c for c in candidatos if c.get('recomendada')),
            None,
        )

        # Los dos pasos reutilizan los balances horarios ya calculados. No
        # se infiere la necesidad de batería solo de la producción anual.
        perfil_elegido = nombres_perfil.get(selector_perfil.value, 'Perfil seleccionado')
        consumo_anual = float(balance.get('consumo_total_kwh') or sum(estado.get('perfil_consumo') or []))
        produccion = float(balance.get('produccion_total_kwh') or 0)
        excedentes = float(balance.get('excedentes_kwh') or 0)
        compra_red = float(balance.get('compra_red_kwh') or 0)
        directa = float(balance.get('autoconsumo_directo_kwh') or 0)
        ubicacion = datos.get('ubicacion') or {}
        lugar = ubicacion.get('direccion') or ubicacion.get('direccion_completa')
        if not lugar:
            lat, lon = ubicacion.get('latitud'), ubicacion.get('longitud')
            lugar = (f"{formato(lat, 5)}, {formato(lon, 5)}" if lat is not None and lon is not None
                     else 'Ubicación seleccionada en el paso 1')

        def cifra(titulo, valor, color=MORADO):
            return CapsulaVidrio(
                padding=12, border_radius=18, tinte=color,
                content=ft.Column(controls=[
                    ft.Text(titulo, size=12, color=GRIS),
                    ft.Text(valor, size=17, weight=ft.FontWeight.BOLD, color=color),
                ], spacing=4, tight=True),
            )

        def cifras(datos_cifras):
            return ft.ResponsiveRow(controls=[
                ft.Container(col={'xs': 12, 'md': 4}, content=cifra(*dato))
                for dato in datos_cifras
            ], spacing=10, run_spacing=10)

        contexto_local = estado.get('contexto_sol_local') or {}
        resumen = ft.Column(controls=[
            ft.Text(perfil_elegido, size=18, weight=ft.FontWeight.BOLD, color=MORADO),
            cifras([
                ('Consumo del hogar', f'{formato(consumo_anual, 0)} kWh/año'),
                ('Potencia FV final', f"{formato(dimensionado.get('potencia_kwp'), 2)} kWp"),
                ('Energía solar generada', f'{formato(produccion, 0)} kWh/año'),
            ]),
            ft.Text(f'Ubicación: {lugar}', size=14, color=TEXTO),
            ft.Text('Se usa tu consumo guardado y la opción confirmada en el paso 3. '
                    'La producción se reparte por horas con PVGIS y se limita a la potencia del inversor.',
                    size=14, color=GRIS),
        ], spacing=10)
        if (estado.get('perfil_consumo_info') or {}).get('ajuste_hogar', {}).get('total_guardado'):
            resumen.controls.append(ft.Text(
                'Tu total anual se conserva; la climatización guardada ajusta su reparto estacional estimado.',
                size=13, color=GRIS))

        nombre_inversor = ' '.join(str(inversor.get(k) or '').strip()
                                  for k in ('fabricante', 'modelo')).strip() or 'el inversor seleccionado'
        # El resumen usa la cobertura horaria, no la equivalencia entre los
        # totales anuales: producir más en verano no cubre automáticamente
        # una compra nocturna o de invierno.
        cobertura_directa = min(1.0, max(0.0, directa / consumo_anual)) if consumo_anual > 0 else 0.0
        async def abrir_ficha_propuesta(e):
            # La ficha corresponde al único modelo presentado en el primer paso.
            propuesta = elegir_referencia_almacenamiento(candidatos, recomendada)
            url = (propuesta or {}).get('url_especificaciones')
            if url:
                await page.launch_url(url)

        paso_instalacion = ft.Column(controls=[
            resumen,
            ft.Text(f'Los paneles cubren directamente el {formato(cobertura_directa * 100, 1)} % de tu consumo.',
                    size=15, weight=ft.FontWeight.BOLD, color=MORADO),
            ft.ProgressBar(value=cobertura_directa, color=MORADO, bgcolor='#E9DDFB', height=12),
            ft.Text(f'{len(candidatos)} modelos compatibles con {nombre_inversor}. '
                    'Compara almacenamiento, autoconsumo y coste en el paso 2.', size=14, color=TEXTO),
        ], spacing=12)

        # A falta de elección, la amortización corresponde al mismo equipo
        # propuesto en el paso 1; no se añade automáticamente al presupuesto.
        referencia = seleccion or elegir_referencia_almacenamiento(candidatos, recomendada) or min(
            candidatos, key=lambda c: float(c.get('capacidad_util_kwh') or 0), default=None,
        )
        if referencia:
            paso_instalacion.controls.append(crear_resumen_flujos_bateria(
                referencia, elegida=bool(seleccion), balance_sin_bateria=balance,
            ))
        # La conclusión sigue siendo breve; la inversión y el retorno se
        # explican en el paso 2, junto a la valoración económica.
        if recomendada:
            motivo_breve = 'Hay excedentes que la batería propuesta puede guardar para otras horas. Revisa el ahorro en el paso 2.'
        elif not candidatos:
            motivo_breve = 'No hay un modelo compatible en el catálogo para el inversor elegido.'
        elif excedentes <= 1:
            motivo_breve = 'Apenas sobra energía solar para cargar una batería; puedes continuar sin ella.'
        elif compra_red <= 1:
            motivo_breve = 'Los paneles ya cubren prácticamente todo tu consumo. La batería tendría muy poco uso.'
        else:
            motivo_breve = 'La batería guarda parte del excedente para otras horas. Una mayor capacidad puede aprovechar más energía, pero también aumenta la inversión. Tú decides si incorporarla.'
        paso_instalacion.controls.append(ft.Text(
            motivo_breve, size=14, color=TEXTO, key='conclusion_bateria_resumida',
        ))
        # La inversión y el retorno se refieren al equipo evaluado y al ahorro de la simulación.
        def accion_vidrio(texto, icono, accion, clave, elegida=False, ancho=210):
            hover = {'activo': False, 'pulsando': False}
            acento = '#166534' if elegida else '#1D4ED8'
            es_respuesta = clave in ('elegir_sin_bateria', 'elegir_con_bateria')
            if es_respuesta:
                icono = ft.Icons.RADIO_BUTTON_CHECKED if elegida else ft.Icons.RADIO_BUTTON_UNCHECKED
            boton = CapsulaVidrio(
                key=clave, data={'seleccionada': elegida}, width=ancho, height=44, padding=ft.Padding.symmetric(horizontal=14),
                border_radius=18, conservar_borde=True,
                border=ft.Border.all(2.2 if elegida else 1.2, '#166534' if elegida else '#804B83D0'),
                paleta_vidrio=['#E8FFFFFF', '#B8BBF7D0', '#8015803D'] if elegida else
                              ['#E8FFFFFF', '#A6DBEAFE', '#602563EB'],
                scale=1.02 if elegida else 1,
                animate_scale=ft.Animation(280, ft.AnimationCurve.EASE_OUT_CUBIC),
                animate_opacity=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                animate=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                content=ft.Row(controls=[
                    ft.Icon(icono, size=19, color=acento),
                    ft.Text(texto, size=13, weight=ft.FontWeight.BOLD, color=acento),
                ], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
            )
            def al_pasar(e):
                hover['activo'] = str(e.data).lower() == 'true'
                if not hover['pulsando']:
                    boton.scale = 1.05 if hover['activo'] else 1.02 if elegida else 1
                    boton.update()
            async def al_pulsar(e):
                if hover['pulsando']:
                    return
                hover['pulsando'] = True
                revision_eleccion['valor'] += 1
                revision_actual = revision_eleccion['valor']
                boton.scale = 1.08
                boton.update()
                try:
                    await asyncio.sleep(0.12)
                    if revision_actual == revision_eleccion['valor'] and vista_analisis_vigente():
                        accion(e)
                finally:
                    hover['pulsando'] = False
                    boton.scale = 1.05 if hover['activo'] else 1.02 if elegida else 1
                    try:
                        boton.update()
                    except RuntimeError:
                        pass
            if clave == 'elegir_sin_bateria' and not elegida:
                boton._paleta_vidrio = ['#E8FFFFFF', '#80FFFFFF', '#38E2E8F0']
                boton.border = ft.Border.all(1.2, '#A0CBD5E1')
                boton.content.controls[0].color = '#64748B'
                boton.content.controls[1].color = '#475569'
                boton._aplicar_tinte()
            boton.on_hover = al_pasar
            boton.on_click = al_pulsar
            referencias_eleccion[clave] = boton
            return boton

        sin_bateria_elegida = not seleccion and estado.get('continuar_sin_bateria') is True
        controles_decision = [
            ft.Text('Almacenamiento, autoconsumo y coste', size=18, weight=ft.FontWeight.BOLD, color='#173B70'),
            ft.Text('La capacidad indica cuánta energía puede guardar la batería. Su aporte anual depende '
                    'de los excedentes y del consumo de cada hora. Compara ahorro e inversión y elige tú.', size=14, color=TEXTO),
            ft.Text('¿Cómo quieres continuar?', size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
            ft.Row(wrap=True, spacing=12, run_spacing=8, controls=[
                accion_vidrio('Continuar sin batería', ft.Icons.CHECK_ROUNDED, lambda e: seleccionar_bateria(None),
                              'elegir_sin_bateria', sin_bateria_elegida, ancho=220),
            ]),
            ft.Text(
                'Sin batería: continuarás solo con paneles solares.' if sin_bateria_elegida else
                f"Con batería: {seleccion.get('modelo')}." if seleccion else
                'Elige continuar sin batería o selecciona uno de los modelos.',
                key='confirmacion_sin_bateria', size=14, weight=ft.FontWeight.BOLD,
                color='#166534' if estado.get('continuar_sin_bateria') is True else '#173B70'),
        ]
        for candidato in sorted(candidatos, key=lambda c: float(c.get('capacidad_util_kwh') or 0)):
            entrega_candidato = float(candidato.get('energia_desde_bateria_kwh') or 0)
            cobertura_candidato = min(100, (directa + entrega_candidato) / consumo_anual * 100) if consumo_anual else 0
            auto_fv = min(100, (directa + entrega_candidato) / produccion * 100) if produccion else 0
            cuenta = resumir_amortizacion_bateria(candidato)
            nombre_candidato = ' '.join(str(candidato.get(k) or '') for k in ('fabricante', 'modelo')).strip()
            es_elegida = seleccion.get('id') == candidato.get('id')
            tarjeta_eleccion = CapsulaVidrio(
                animate_scale=ft.Animation(320, ft.AnimationCurve.EASE_OUT_CUBIC),
                animate_opacity=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                animate=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                key='opcion_bateria_' + str(candidato.get('id')), padding=12, border_radius=18,
                conservar_borde=True, border=ft.Border.all(1.4, '#8015803D' if es_elegida else '#5080A8D8'),
                paleta_vidrio=['#EBFFFFFF', '#C2F0FDF4', '#80D1FAE5'] if es_elegida else
                              ['#EBFFFFFF', '#D9F3F7FC', '#A6DBEAFE'],
                content=ft.Column([
                    ft.Text(nombre_candidato, size=17, weight=ft.FontWeight.BOLD, color='#166534' if es_elegida else '#173B70'),
                    cifras([
                        ('Capacidad útil', f"{formato(candidato.get('capacidad_util_kwh'), 1)} kWh", '#1D4ED8'),
                        ('Energía entregada al hogar', f'{formato(entrega_candidato, 0)} kWh/año', '#166534'),
                        ('Coste adicional del equipo', f"{formato(cuenta['coste'], 2)} €", '#92400E'),
                    ]),
                    ft.Text(f'Consumo cubierto con energía solar: {formato(cobertura_directa * 100, 1)} % '
                            f'→ {formato(cobertura_candidato, 1)} %. '
                            f'Producción solar aprovechada en el hogar: {formato(auto_fv, 1)} %. '
                            'El aporte de la batería ya descuenta las pérdidas de carga y descarga.', size=14, color=TEXTO),
                    ft.Text(f"Ahorro adicional: {formato(cuenta['ahorro'], 2)} €/año. "
                            + (f"Retorno simple del equipo: {formato(cuenta['retorno'], 2)} años."
                               if cuenta['retorno'] is not None else 'Sin recuperación estimada con este ahorro.'),
                            size=14, color=TEXTO),
                    ft.Row(wrap=True, spacing=8, run_spacing=6, controls=[
                        accion_vidrio('Batería elegida' if es_elegida else 'Elegir esta batería',
                            ft.Icons.CHECK_CIRCLE_ROUNDED if es_elegida else ft.Icons.ADD_ROUNDED,
                            lambda e, c=candidato: seleccionar_bateria(c),
                            'elegir_' + str(candidato.get('id')), es_elegida),
                        ft.TextButton(content='Ficha técnica', icon=ft.Icons.DESCRIPTION_OUTLINED,
                            url=candidato.get('url_especificaciones'),
                            key='ficha_' + str(candidato.get('id'))),
                        ft.TextButton(content='Ver precio', icon=ft.Icons.OPEN_IN_NEW_ROUNDED,
                            url=(referencia_precio(candidato) or {}).get('fuente') or candidato.get('url_precio'),
                            key='precio_' + str(candidato.get('id'))),
                    ]),
                ], spacing=7),
            )
            referencias_eleccion['tarjeta_elegir_' + str(candidato.get('id'))] = tarjeta_eleccion
            controles_decision.append(tarjeta_eleccion)
        if not candidatos:
            controles_decision.append(ft.Text('No hay baterías compatibles en el catálogo para este inversor.', size=14))
        controles_decision.append(ft.Text(
            'Precio del equipo sin IVA, montaje ni transporte. Ahorro estimado con la tarifa de referencia; '
            'sin degradación ni sustituciones. Ya se descuenta la compensación de excedentes que se deja de cobrar.', size=12, color=GRIS))
        if referencia:
            amortizacion = resumir_amortizacion_bateria(referencia)
            plazo = f"{formato(amortizacion['retorno'], 2)} años" if amortizacion['retorno'] is not None else 'Sin recuperación estimada'
            coste_sin = referencia.get('coste_energia_sin_bateria_eur')
            coste_con = referencia.get('coste_energia_con_bateria_eur')
        # Comparación resumida: reutiliza exactamente la simulación horaria
        # del equipo elegido o evaluado. No calcula escenarios nuevos ni añade
        # una batería al presupuesto por consultar esta pestaña.
        controles_comparacion = [
            ft.Text(perfil_elegido, size=16, weight=ft.FontWeight.BOLD, color=MORADO),
            ft.Text('Mismo consumo e instalación solar en los dos casos.', size=13, color=GRIS),
        ]

        def tarjeta_comparacion(titulo, cobertura, coste, inversion):
            return CapsulaVidrio(
                padding=16, border_radius=22, tinte=MORADO,
                content=ft.Column([
                    ft.Text(titulo, size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
                    ft.Text(f'{formato(cobertura * 100, 1)} % del consumo cubierto',
                            size=18, weight=ft.FontWeight.BOLD, color=MORADO),
                    ft.ProgressBar(value=cobertura, color=MORADO, bgcolor='#E9DDFB', height=10),
                    ft.Text('Coste energético estimado', size=12, color=GRIS),
                    ft.Text(f'{formato(coste, 2)} €/año' if coste is not None else 'No disponible',
                            size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
                    ft.Text('Inversión adicional en batería', size=12, color=GRIS),
                    ft.Text(f'{formato(inversion, 2)} €', size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
                ], spacing=8, tight=True),
            )

        if referencia:
            entrega = max(0.0, float(referencia.get('energia_desde_bateria_kwh') or 0))
            cobertura_con = min(1.0, max(0.0, (directa + entrega) / consumo_anual)) if consumo_anual else 0.0
            nombre_comparado = ' '.join(str(referencia.get(k) or '').strip() for k in ('fabricante', 'modelo')).strip()
            controles_comparacion.extend([
                ft.Text(('Batería elegida: ' if seleccion else 'Batería evaluada: ') + nombre_comparado,
                        size=14, weight=ft.FontWeight.BOLD, color=TEXTO),
                ft.ResponsiveRow([
                    ft.Container(col={'xs': 12, 'md': 6}, content=tarjeta_comparacion(
                        'Solo paneles solares', cobertura_directa, coste_sin, 0)),
                    ft.Container(col={'xs': 12, 'md': 6}, content=tarjeta_comparacion(
                        'Paneles solares + batería', cobertura_con, coste_con, amortizacion['coste'])),
                ], spacing=12, run_spacing=12),
                cifra('Ahorro adicional de la batería', f"{formato(amortizacion['ahorro'], 2)} €/año"),
                ft.Text(f'La batería aportaría {formato(entrega, 0)} kWh/año al hogar. '
                        f'Amortización estimada: {plazo.lower()}.', size=14, color=TEXTO),
                ft.Text('La inversión adicional es solo el equipo, sin montaje ni IVA. '
                        'El coste energético utiliza la misma tarifa de referencia de los otros pasos.', size=12, color=GRIS),
            ])
            if not seleccion:
                controles_comparacion.append(ft.Text(
                    'Esta comparación es informativa: tu instalación continúa sin batería mientras no la elijas.',
                    size=13, color=MORADO))
        else:
            controles_comparacion.extend([
                ft.Text(f'Los paneles cubren directamente el {formato(cobertura_directa * 100, 1)} % de tu consumo.',
                        size=16, weight=ft.FontWeight.BOLD, color=MORADO),
                ft.Text('No hay una batería compatible para comparar. Puedes continuar solo con los paneles solares.',
                        size=14, color=TEXTO),
            ])

        controles_menu = [
            crear_menu_desplegable('Tu instalación y baterías', 'Consumo, instalación y conclusión',
                ft.Icons.BATTERY_CHARGING_FULL, 'baterias', paso_instalacion),
            crear_menu_desplegable('Compara y elige tu batería', 'Capacidad, autoconsumo y coste',
                ft.Icons.QUERY_STATS, 'decision', ft.Column(controls=controles_decision, spacing=12)),
            crear_menu_desplegable('Paneles frente a paneles con batería', 'Resumen general de tu instalación',
                ft.Icons.COMPARE_ARROWS_ROUNDED, 'comparacion', ft.Column(controls=controles_comparacion, spacing=12)),
        ]
        return presentar_pasos_analisis(controles_menu)

    def actualizar_etapa_baterias():
        panel_etapa.content = crear_panel_analisis()
        page.update()

    def crear_panel_analisis():
        ancho_cabecera = max(280, ancho_vista_baterias - margen_contenido_baterias - 36)
        return ft.Column(
            width=ancho_cabecera,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(width=ancho_cabecera, alignment=ft.MainAxisAlignment.CENTER, controls=[
                    CapsulaVidrio(
                        key='titulo_analisis_bateria',
                        padding=ft.Padding.symmetric(horizontal=22, vertical=14),
                        border_radius=28, tinte=MORADO,
                        paleta_vidrio=['#FAFFFFFF', '#60FFFFFF', '#687C3AED'],
                        conservar_borde=True, border=ft.Border.all(1.8, '#F5FFFFFF'),
                        content=ft.Row(controls=[
                            aplicar_vidrio_icono(ft.Container(
                                width=34, height=34, border_radius=17,
                                alignment=ft.Alignment.CENTER,
                                gradient=degradado_icono_translucido(MORADO),
                                content=ft.Icon(ft.Icons.BATTERY_CHARGING_FULL, size=21, color=MORADO))),
                            ft.Text('Análisis de la batería', size=24, weight=ft.FontWeight.W_800, color='#3B1764'),
                        ], spacing=8, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ),
                ]),
                crear_contenido_etapa(2),
            ],
            spacing=12,
        )

    panel_etapa.content = crear_panel_analisis()

    contenido.controls = [
        cabecera,
        panel_resumen_instalacion,
        capsula_perfiles_y_grafica,
        panel_etapa,
        ft.Container(height=110),
    ]

    contador_indice_perfil.value = (
        f'{opciones_perfil.index(selector_perfil.value) + 1}/{len(opciones_perfil)}'
    )
    estado_previsualizacion['version'] += 1
    page.run_task(animar_resumen_instalacion)
    page.run_task(
        cargar_previsualizacion_perfil,
        selector_perfil.value,
        estado_previsualizacion['version'],
    )


    # ==========================================================
    # IR ARRIBA
    # ==============================================================

    async def ir_arriba(e):

        await contenido.scroll_to(

            offset=0,

            duration=500,

            curve=ft.AnimationCurve.EASE_OUT,
        )


    # ==========================================================
    # BARRA INFERIOR
    # ==============================================================

    boton_anterior = crear_boton_burbuja(

        texto="Anterior",

        icono=ft.Icons.ARROW_BACK_ROUNDED,

        accion=lambda e:
            anterior(),

        ancho=165,

        alto=56,

        color_texto=GRIS,

        resaltado=True,

        feedback_click_suave=True,
        sin_borde=True,

    )


    boton_arriba = crear_boton_burbuja(

        texto="Ir arriba",

        icono=ft.Icons.ARROW_UPWARD_ROUNDED,

        accion=ir_arriba,

        ancho=140,

        alto=48,

        color_texto=TEXTO,

        feedback_click_suave=True,
        sin_borde=True,

    )


    boton_balance = crear_boton_burbuja(

        texto="Balance económico",

        icono=ft.Icons.EURO_SYMBOL,

        accion=lambda e:
            siguiente(),

        ancho=220,

        alto=56,

        color_texto=VERDE_OSCURO,

        resaltado=True,

        feedback_click_suave=True,
        sin_borde=True,


        habilitado=bool(
            estado.get("analisis_completado")
        ),
    )


    barra = ft.Container(

        left=22,
        right=22,
        bottom=18,

        padding=ft.Padding(
            left=14,
            right=14,
            top=10,
            bottom=10,
        ),

        bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.WHITE),

        border=ft.Border.all(
            1,
            ft.Colors.with_opacity(0.18, ft.Colors.WHITE),
        ),

        border_radius=32,

        shadow=ft.BoxShadow(

            blur_radius=24,

            spread_radius=2,

            offset=ft.Offset(
                0,
                7,
            ),

            color=ft.Colors.with_opacity(0.07, ft.Colors.BLACK),
        ),

        content=ft.Row(

            controls=[

                boton_anterior,

                ft.Container(
                    expand=True,
                ),

                boton_arriba,

                ft.Container(
                    width=10,
                ),

                boton_balance,
            ],
        ),
    )


    # Se agenda después de construir todos los controles que actualiza el
    # cálculo; la consulta real puede tardar, pero la flecha permanece quieta.
    if not estado.get('analisis_completado'):
        page.run_task(analizar, None)
    return ft.Stack(controls=[contenido, barra], expand=True)
