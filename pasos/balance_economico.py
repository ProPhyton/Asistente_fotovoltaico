# PASO 5: TARIFA, PRESUPUESTO E INFORME
# Recupera los equipos y la elección de batería, muestra sus importes y calcula el balance automáticamente.
# Los precios auxiliares son estimaciones de core/precios_mercado.py; los enlaces permiten contrastarlos.
# El PDF reúne la información ya obtenida durante el recorrido del usuario.

import asyncio
import inspect
import math
import os
import sys
import subprocess
from dataclasses import dataclass
import flet as ft
from ui.estilos import degradado_icono_translucido, aplicar_vidrio_icono
from core.presupuesto import PARTIDAS_FV
from core.baterias import actualizar_seleccion_bateria
from core.estimacion_consumo import estimar_consumo_hogar, MODELO_HOGAR
from core.precios_mercado import estimar_presupuesto, REFERENCIAS_PARTIDAS, referencia_precio, VERSION_PRECIOS
from datos.fichas_equipos import ficha_modulo, ficha_inversor

from datos.tarifas import (
    OCTOPUS_SOLAR,
    VERSION_TARIFA,
)

from core.economia import (
    analizar_economia,
)

from ui.botones_burbuja import (
    crear_boton_burbuja,
    actualizar_estado_boton_burbuja,
)
from ui.estilos import CapsulaVidrio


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

# Hipótesis editables para poder probar el análisis sin presupuesto.
# No representan una oferta comercial ni sustituyen un presupuesto real.


# ==============================================================
# FORMATO
# ==============================================================

def formato(
    valor,
    decimales=2,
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


# ==============================================================
# PANTALLA
# ==============================================================

@dataclass(frozen=True)
class ImporteCoste:
    label: str
    value: str


# Construye el último paso usando los equipos ya dimensionados y únicamente la batería efectivamente seleccionada.
def mostrar_balance_economico(
    page,
    datos,
    siguiente,
    anterior,
    volver_inicio=None,
):

    bateria = datos.get(
        "bateria",
        {},
    )
    dimensionado = datos.get("dimensionado") or {}

    precios_en_cascada = []
    totales_animados = []

    def preparar_cascada(control):
        control.opacity = 0
        control.offset = ft.Offset(0, -0.12)
        control.animate_opacity = ft.Animation(300, ft.AnimationCurve.EASE_OUT)
        control.animate_offset = ft.Animation(340, ft.AnimationCurve.EASE_OUT)
        precios_en_cascada.append(control)
        return control


    estado = datos.setdefault(
        "balance_economico",
        {},
    )

    modelo_balance = "octopus_solar_wallet_costes_fijos_v14_" + VERSION_PRECIOS + MODELO_HOGAR + VERSION_TARIFA

    # Invalida los resultados guardados con la comparación de varias baterías.
    if estado.get("modelo_balance") != modelo_balance:
        estado["completado"] = False
        estado.pop("resultado", None)


    # El presupuesto incluye exclusivamente la elección expresa del usuario.
    evaluados = bateria.get('candidatos') or []
    viables = {c['id']: c for c in evaluados if c.get('id')}
    bateria_seleccionada = actualizar_seleccion_bateria(bateria)
    candidatos = [bateria_seleccionada] if bateria_seleccionada else []
    modo_inicial = "con" if bateria_seleccionada else "sin"
    if estado.get("modo_coste") != modo_inicial:
        estado['completado'] = False
        estado.pop('resultado', None)
    estado["modo_coste"] = modo_inicial

    def candidatos_activos():
        return candidatos if estado.get("modo_coste") == "con" else []


    # ==========================================================
    # TARJETA
    # ==============================================================

    def tarjeta(
        contenido,
        fondo=BLANCO,
        borde=BORDE,
        grosor_borde=1,
    ):

        return ft.Container(

            padding=18,

            bgcolor=fondo,

            border_radius=20,

            border=ft.Border.all(grosor_borde, borde) if borde else None,

            content=contenido,
        )


    # ==========================================================
    # MINI DATO
    # ==============================================================

    def mini_dato(
        titulo,
        valor,
        color,
        fondo,
        expand=True,
        ancho=None,
    ):

        return ft.Container(

            expand=expand,

            width=ancho,

            padding=12,

            bgcolor=fondo,

            border_radius=14,

            content=ft.Column(

                controls=[

                    ft.Text(
                        titulo,
                        size=9,
                        color=GRIS,
                    ),

                    ft.Text(
                        valor,
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=color,
                    ),
                ],

                spacing=2,
            ),
        )


    def dato_tarifa(titulo, valor, color, expand=True, enlace=None, relieve=True):
        return preparar_cascada(CapsulaVidrio(
            expand=expand,
            padding=12,
            bgcolor="#B8FFFFFF",
            border_radius=24,
            # Conserva el contorno después de cada actualización del vidrio.
            conservar_borde=True,
            border=ft.Border.all(1.5, ft.Colors.with_opacity(.38, color)),
            shadow=ft.BoxShadow(blur_radius=16, offset=ft.Offset(0, 5), color="#180F172A") if relieve else None,
            content=ft.Column(
                controls=[
                    ft.Text(titulo, size=11, color=GRIS),
                    ft.Row(
                        controls=[
                            ft.Text(valor, size=15, weight=ft.FontWeight.BOLD, color=color, expand=True),
                            *([enlace] if enlace else []),
                        ],
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                ],
                spacing=3,
            ),
        ))


    # ==========================================================
    # CAMPO NUMÉRICO
    # ==============================================================

    def importe_coste(
        etiqueta,
        valor="",
    ):
        return ImporteCoste(label=etiqueta, value=str(valor))


    # ==========================================================
    # COSTE FV
    # ==============================================================

    estimacion_inicial = estimar_presupuesto(dimensionado, bateria_seleccionada)
    desglose_guardado = {
        clave: estimacion_inicial.get(clave, 0.0) for clave in PARTIDAS_FV
    }
    if estado.get("desglose_costes_fv") != desglose_guardado:
        estado["completado"] = False
        estado.pop("resultado", None)
    estado["desglose_costes_fv"] = dict(desglose_guardado)
    campos_fv = {
        clave: importe_coste(etiqueta, desglose_guardado.get(clave, "0"))
        for clave, etiqueta in PARTIDAS_FV.items()
    }
    texto_total_fv = ft.Text("", size=13, weight=ft.FontWeight.BOLD, color=MORADO)
    texto_total_equipos = ft.Text("", size=12, weight=ft.FontWeight.BOLD, color=AZUL)
    texto_total_resto = ft.Text("", size=12, weight=ft.FontWeight.BOLD, color=GRIS)
    # Muestra la operación con los mismos subtotales visibles en el presupuesto.
    texto_suma_subtotales = ft.Text("", size=16, weight=ft.FontWeight.BOLD, color="#5B21B6")
    texto_total_instalacion = ft.Text(
        "", size=15, weight=ft.FontWeight.BOLD, color=VERDE_OSCURO
    )

    # ==========================================================
    # COSTES DE BATERÍAS
    # ==============================================================

    campos_baterias = {}


    costes_guardados = estado.get(
        "costes_baterias",
        {},
    )


    for candidato in candidatos:
        coste_guardado = estimacion_inicial.get("bateria", 0.0)
        if costes_guardados.get(candidato["id"]) != coste_guardado:
            estado["completado"] = False
            estado.pop("resultado", None)

        campo = importe_coste(

            (
                f"Batería · {candidato['modelo']}"
            ),

            coste_guardado,

        )


        campos_baterias[
            candidato[
                "id"
            ]
        ] = campo


    # ==========================================================
    # PARSEAR FLOAT
    # ==============================================================

    def obtener_numero(
        campo,
        nombre,
    ):

        texto = (

            campo.value

            or

            ""
        ).strip()


        texto = texto.replace(
            ",",
            ".",
        )


        if not texto:

            raise ValueError(
                f"Falta {nombre}."
            )


        try:

            valor = float(
                texto
            )

        except ValueError:

            raise ValueError(
                (
                    f"{nombre} no contiene "
                    f"un número válido."
                )
            )


        if not math.isfinite(valor) or valor < 0:

            raise ValueError(
                (
                    f"{nombre} no puede "
                    f"ser negativo."
                )
            )


        return valor


    # ==========================================================
    # CABECERA
    # ==============================================================

    cabecera = ft.Row(

        controls=[

            aplicar_vidrio_icono(ft.Container(

                width=54,
                height=54,

                border_radius=27,

                gradient=degradado_icono_translucido(VERDE),

                alignment=ft.Alignment.CENTER,

                content=ft.Icon(

                    ft.Icons.EURO_SYMBOL,

                    size=29,

                    color=ft.Colors.with_opacity(0.9, VERDE),
                ),
            )),

            ft.Column(

                controls=[

                    ft.Text(

                        "Balance económico",

                        size=26,

                        weight=ft.FontWeight.BOLD,

                        color=VERDE,
                    ),

                    ft.Text(

                        (
                            "Compara la situación actual, la instalación FV y la solución con batería"
                        ),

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
    # TARIFA
    # ==============================================================

    def animar_capsula_accion(e, etiqueta):
        encima = str(e.data).lower() == "true"
        e.control.scale = 1.06 if encima else 1
        etiqueta.weight = ft.FontWeight.BOLD if encima else ft.FontWeight.NORMAL
        page.update()

    async def restaurar_capsula_accion(control, etiqueta):
        await asyncio.sleep(0.22)
        control.scale = 1
        etiqueta.weight = ft.FontWeight.NORMAL
        page.update()

    async def completar_accion_capsula(resultado):
        await resultado

    def ejecutar_accion_capsula(e, etiqueta, accion):
        e.control.scale = 1.08
        etiqueta.weight = ft.FontWeight.BOLD
        page.update()
        page.run_task(restaurar_capsula_accion, e.control, etiqueta)
        resultado = accion(e)
        if inspect.isawaitable(resultado):
            page.run_task(completar_accion_capsula, resultado)

    def cabecera_centrada(titulo, icono, color, izquierda, derecha=None):
        # Los laterales reciben el mismo ancho: el título queda realmente
        # centrado y su cápsula se ajusta al texto, en lugar de formar una franja.
        capsula = CapsulaVidrio(
            key='titulo_tarifa' if color == MORADO else 'titulo_presupuesto',
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            border_radius=24, tinte=color,
            # Reflejo blanco marcado y centro transparente sobre el fondo
            # violeta/azul, sin teñir ni desenfocar las letras del título.
            paleta_vidrio=['#F5FFFFFF', '#72FFFFFF', '#40' + color.lstrip('#')[-6:]],
            conservar_borde=True, border=ft.Border.all(1.4, '#DDFFFFFF'),
            content=ft.Row(controls=[
                aplicar_vidrio_icono(ft.Container(
                    width=34, height=34, border_radius=17, alignment=ft.Alignment.CENTER,
                    gradient=degradado_icono_translucido(color),
                    content=ft.Icon(icono, size=21, color=color),
                )),
                ft.Text(titulo, size=18, weight=ft.FontWeight.BOLD, color=TEXTO),
            ], spacing=8, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )
        if float(page.width or 1200) < 1100:
            return ft.Column(controls=[
                ft.Row(controls=[ft.Container(content=izquierda, expand=True), *([derecha] if derecha else [])],
                       spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Row(controls=[capsula], alignment=ft.MainAxisAlignment.CENTER),
            ], spacing=8)
        return ft.Row(controls=[
            ft.Container(content=izquierda, expand=True),
            capsula,
            ft.Container(expand=True, content=derecha, alignment=ft.Alignment.CENTER_RIGHT),
        ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER)

    boton_tarifa = CapsulaVidrio(
        padding=ft.Padding.symmetric(horizontal=10, vertical=7), border_radius=999,
        scale=1, animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT_CUBIC),
        on_click=lambda e: ejecutar_accion_capsula(e, etiqueta_tarifa,
            lambda _e: page.launch_url(OCTOPUS_SOLAR['fuente'])),
        on_hover=lambda e: animar_capsula_accion(e, etiqueta_tarifa),
        content=ft.Row(controls=[
            ft.Icon(ft.Icons.OPEN_IN_NEW_ROUNDED, size=14, color=MORADO),
            (etiqueta_tarifa := ft.Text('Ver tarifa oficial', size=11, color=MORADO)),
        ], spacing=5, tight=True),
    )
    precios_tarifa = tarjeta(ft.Row(controls=[
        dato_tarifa('Compra P1', f"{formato(OCTOPUS_SOLAR['precio_p1_eur_kwh'], 3)} €/kWh", AZUL),
        dato_tarifa('Compra P2', f"{formato(OCTOPUS_SOLAR['precio_p2_eur_kwh'], 3)} €/kWh", AZUL),
        dato_tarifa('Compra P3', f"{formato(OCTOPUS_SOLAR['precio_p3_eur_kwh'], 3)} €/kWh", AZUL),
        dato_tarifa('Compensación de excedentes', f"{formato(OCTOPUS_SOLAR['precio_excedente_eur_kwh'], 3)} €/kWh", VERDE_OSCURO),
    ], spacing=10), fondo='#80FFFFFF', borde=None)
    bloque_tarifa = ft.Column(controls=[
        cabecera_centrada('Tu tarifa de referencia', ft.Icons.PRICE_CHECK_ROUNDED, MORADO,
            ft.Text('Octopus Solar', size=20, weight=ft.FontWeight.BOLD, color=MORADO), boton_tarifa),
        ft.Text(f"Precios de referencia · {OCTOPUS_SOLAR.get('fecha_referencia', 'fecha no indicada')} · sin impuestos",
                size=10, color=GRIS),
        precios_tarifa,
    ], spacing=10)
    panel_tarifa = ft.Container(content=bloque_tarifa, padding=18, border_radius=28,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                   colors=['#F2EAFF', '#E8DCFC']))

    # ==========================================================
    # INVERSIÓN
    # ==============================================================

    modulo_elegido = dimensionado.get("modulo") or {}
    inversor_elegido = dimensionado.get("inversor") or {}

    def nombre_modelo(equipo):
        nombre = " ".join(
            str(equipo.get(clave) or "").strip()
            for clave in ("fabricante", "modelo")
        ).strip()
        return nombre or "Modelo pendiente de seleccionar"

    def enlace_ficha(url, texto="Ficha oficial", ayuda="Abrir la ficha oficial del fabricante", compacto=False):
        if not url:
            return None
        async def abrir_enlace(e):
            e.control.scale = 1.12
            page.update()
            try:
                resultado = page.launch_url(url)
                if inspect.isawaitable(resultado):
                    await resultado
            finally:
                await asyncio.sleep(0.18)
                e.control.scale = 1
                page.update()
        def hover_enlace(e):
            e.control.scale = 1.08 if str(e.data).lower() == 'true' else 1
            page.update()
        # Un único símbolo dentro de vidrio circular mantiene compacto el
        # precio. La ayuda distingue ficha técnica, oferta y referencia.
        return CapsulaVidrio(
            width=34, height=34, padding=0, border_radius=17,
            alignment=ft.Alignment.CENTER, tinte=AZUL,
            bgcolor="#B8FFFFFF",
            scale=1,
            animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT_CUBIC),
            tooltip=texto + ' · ' + ayuda,
            on_click=abrir_enlace, on_hover=hover_enlace,
            content=ft.Icon(ft.Icons.DESCRIPTION_OUTLINED if texto == 'Ficha oficial'
                            else ft.Icons.OPEN_IN_NEW_ROUNDED, size=17, color=AZUL),
        )

    def capsula_precio(campo, clave):
        capsula = dato_tarifa(
            campo.label, f"{formato(obtener_numero(campo, campo.label))} €", AZUL,
            expand=False, relieve=False,
            enlace=enlace_ficha(
                REFERENCIAS_PARTIDAS.get(clave),
                texto="Ver referencia",
                ayuda=("Consultar gastos de envío e impuestos del proveedor" if clave == "otros"
                       else "Consultar precios orientativos de esta partida"),
            ),
        )
        # La instalación usa vidrio aguamarina; los equipos, azul. El marco
        # suave mantiene identificables las partidas sobre el fondo general.
        capsula._paleta_vidrio = ['#F2FFFFFF', '#D9D7F0EC', '#C7AFE0D7']
        capsula._conservar_borde_vidrio = True
        capsula.border = ft.Border.all(1.6, '#A05BA99B')
        capsula._aplicar_tinte()
        return capsula

    def capsula_equipo(campo, equipo, url):
        titulo = nombre_modelo(equipo)
        # La ficha pequeña queda dentro de la cápsula, junto al importe.
        ficha = enlace_ficha(url, compacto=True)
        precio = dato_tarifa(
            titulo, f"{formato(obtener_numero(campo, titulo))} €", AZUL,
            expand=False, relieve=False, enlace=ficha,
        )
        precio.padding = ft.Padding(left=12, right=12, top=6, bottom=6)
        precio._paleta_vidrio = ['#F2FFFFFF', '#D9DFEBFF', '#C7BED5FA']
        precio._conservar_borde_vidrio = True
        precio.border = ft.Border.all(1.6, '#A078A3DF')
        precio._aplicar_tinte()
        referencia = referencia_precio(equipo)
        # La ficha del fabricante acredita el modelo; la oferta del vendedor
        # acredita el importe. Se muestran ambas sin confundir su procedencia.
        pie = ft.Column(controls=[precio], spacing=4, tight=True)
        if referencia:
            pie.controls.append(ft.Row(controls=[
                ft.Text(f"{referencia['proveedor']} · {referencia['fecha']}", size=11, color=GRIS, expand=True),
                enlace_ficha(referencia['fuente'], texto='Ver precio', ayuda='Oferta utilizada, sin montaje', compacto=True),
            ], spacing=4))
        else:
            pie.controls.append(ft.Text('Precio estimado: sin oferta actual del modelo exacto.', size=11, color=GRIS))
        return ft.Container(content=pie)

    # Los subtotales aparecen después de las partidas; el total final recibe
    # mayor contraste y tamaño. La animación solo modifica su presentación.
    def capsula_total(texto, principal=False, etiqueta="Subtotal"):
        # Una superficie azul más definida distingue los subtotales de las
        # partidas blancas. El total final mantiene su jerarquía violeta.
        es_resto = 'resto' in etiqueta.lower()
        color_importe = '#5B21B6' if principal else '#3730A3' if es_resto else '#153E8A'
        paleta = (["#EDFFFFFF", "#B3D8C5FC", "#D9C3A8FA"] if principal else
                  ["#D9E5E7FF", "#CCD0D5FF", "#D9B7C2FA"] if es_resto else
                  ["#D9E0F2FF", "#CCC0DDFF", "#D99FC5FA"])
        texto.size = 21 if principal else 19
        texto.weight = ft.FontWeight.BOLD
        texto.color = color_importe
        capsula = CapsulaVidrio(
            padding=ft.Padding.symmetric(horizontal=14, vertical=10),
            border_radius=24,
            paleta_vidrio=paleta,
            conservar_borde=True,
            border=ft.Border.all(1.5, ft.Colors.with_opacity(.35, color_importe)),
            content=ft.Column(controls=[
                ft.Text(etiqueta, size=14, weight=ft.FontWeight.BOLD,
                        color=color_importe),
                texto,
            ], spacing=4, tight=True),
            opacity=0,
            offset=ft.Offset(0, 0.04),
            scale=0.96,
            animate_opacity=ft.Animation(500, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(420, ft.AnimationCurve.EASE_OUT_CUBIC),
            animate_scale=ft.Animation(420, ft.AnimationCurve.EASE_OUT_CUBIC),
        )
        totales_animados.append(capsula)
        return capsula

    controles_equipos = [
        capsula_equipo(
            campos_fv["paneles"], modulo_elegido, ficha_modulo(modulo_elegido),
        ),
        capsula_equipo(
            campos_fv["inversor"], inversor_elegido, ficha_inversor(inversor_elegido),
        ),
    ]
    # El desglose visible se limita a las cuatro partidas habituales de una
    # instalación; los gastos no presupuestados no se presentan como coste.
    controles_resto_fv = [
        capsula_precio(campos_fv[clave], clave)
        for clave in ("estructura", "electricidad", "montaje", "legalizacion")
    ]
    controles_bateria = [
        capsula_equipo(campos_baterias[candidato["id"]], candidato,
                       candidato.get("url_especificaciones"))
        for candidato in candidatos
    ]
    controles_resto = controles_resto_fv
    aviso_sin_bateria = ft.Text(
        "No hay una batería compatible evaluada. Revisa el paso Baterías para comparar su coste.",
        size=13, color=GRIS, visible=False,
    )
    panel_informe_pdf = ft.Column(spacing=8)
    texto_ayuda_costes = ft.Text("", size=10, color=GRIS)

    def seleccionar_modo_coste(modo, actualizar=True):
        es_sin = modo == "sin"
        cambio = estado.get("modo_coste") != modo
        estado["modo_coste"] = modo
        for control in controles_bateria:
            control.visible = not es_sin
        aviso_sin_bateria.visible = not es_sin and not bateria_seleccionada
        estado["bateria_comparada"] = (
            {clave: bateria_seleccionada.get(clave)
             for clave in ("id", "fabricante", "modelo", "capacidad_util_kwh")}
            if not es_sin and bateria_seleccionada else None
        )
        texto_ayuda_costes.value = (
            f"Estimación para {formato(dimensionado.get('potencia_kwp'), 2)} kWp y "
            f"{int(dimensionado.get('numero_paneles') or 0)} paneles, sin IVA. "
            "Paneles y partidas auxiliares son hipótesis del programa; no un presupuesto contratado. "
            "Los enlaces permiten contrastar precios, pero no actualizan automáticamente estos importes."
            + (" Se añade el precio del equipo de batería; no incluye su montaje ni accesorios."
               if not es_sin and bateria_seleccionada else "")
        )
        if actualizar:
            if cambio:
                invalidar(None)
            else:
                page.update()

    seleccionar_modo_coste(modo_inicial, actualizar=False)

    # Distribución del boceto: cada importe tiene su propia cápsula, sin
    # tarjetas adicionales rodeando los grupos. Los subtotales van a la derecha.
    subtotal_equipos = capsula_total(texto_total_equipos, etiqueta="Subtotal equipos")
    subtotal_resto = capsula_total(texto_total_resto, etiqueta="Subtotal resto de costes")
    total_presupuesto = capsula_total(texto_total_instalacion, principal=True, etiqueta="Total de la instalación")
    total_presupuesto.key = 'total_instalacion'
    # Suma y resultado comparten una sola superficie de vidrio; no hay otra
    # cápsula de escenario «sin batería» que repita el importe.
    texto_suma_subtotales.size = 11
    total_presupuesto.content.controls.append(texto_suma_subtotales)

    def titulo_presupuesto(texto):
        return ft.Text(texto, size=15, weight=ft.FontWeight.BOLD, color='#173B70')

    # Un solo grupo de costes: equipos y partidas auxiliares comparten
    # cuadrícula. Los subtotales se reúnen al final, sin repetir secciones.
    ancho_disponible = max(260, float(page.width or 1200) - (400 if float(page.width or 1200) >= 1100 else 80))
    estrecho = ancho_disponible < 780
    ancho_partida = min(340, ancho_disponible if estrecho else (ancho_disponible - 12) / 2)
    for control in [*controles_equipos, *controles_resto, *controles_bateria]:
        control.width = ancho_partida
        control.expand = False
    # Tres importes con la misma anchura y altura: el total queda a la derecha
    # de ambos subtotales y no centrado en una segunda fila.
    for capsula in (subtotal_equipos, subtotal_resto, total_presupuesto):
        capsula.width = None
        capsula.height = 94
        capsula.col = {'xs': 12, 'md': 4}

    # Los equipos de climatización se declararon como consumo del hogar, no
    # como compra para la instalación FV. Se muestra su gasto anual aparte.
    consumo_hogar = datos.get("consumo") or {}
    estimacion_clima = (
        consumo_hogar.get("estimacion_hogar")
        if consumo_hogar.get("origen_dato") == "estimado"
        else consumo_hogar.get("referencia_hogar")
    ) or {}
    if estimacion_clima.get('configuracion'):
        # Recupera también referencias guardadas con el modelo anterior para
        # que la factura y el perfil usen el mismo ajuste por ocupación.
        estimacion_clima = estimar_consumo_hogar(estimacion_clima['configuracion'])
    if (consumo_hogar.get('origen_dato') == 'manual'
            and float(estimacion_clima.get('consumo_anual_kwh') or 0) > 0):
        # Igual calibración que en el perfil horario: los equipos representan
        # una parte del total conocido, no un consumo añadido a la factura.
        factor_clima = float(consumo_hogar.get('consumo_anual_kwh') or 0) / float(estimacion_clima['consumo_anual_kwh'])
        estimacion_clima = dict(estimacion_clima,
            **{k: float(estimacion_clima.get(k) or 0) * factor_clima
               for k in ('aire_kwh', 'calefaccion_kwh')})
    precio_medio_clima = sum(
        float(OCTOPUS_SOLAR[clave])
        for clave in ("precio_p1_eur_kwh", "precio_p2_eur_kwh", "precio_p3_eur_kwh")
    ) / 3
    costes_clima = [
        ("Aire acondicionado", "aire_kwh", AZUL),
        ("Radiadores eléctricos", "calefaccion_kwh", ROJO),
    ]
    # Gasto de uso del hogar: se integra visualmente en la cuadrícula de
    # Resto de costes, conservando €/año para no sumarlo como inversión inicial.
    energia_clima = sum(float(estimacion_clima.get(clave) or 0)
                        for _, clave, _ in costes_clima)
    detalle_clima = ' · '.join(
        f'{nombre}: {formato(float(estimacion_clima.get(clave) or 0) * precio_medio_clima)} €/año'
        for nombre, clave, _ in costes_clima
        if float(estimacion_clima.get(clave) or 0) > 0)
    panel_climatizacion = CapsulaVidrio(
        key='gasto_anual_climatizacion', width=min(430, ancho_disponible),
        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
        border_radius=22, tinte=AZUL,
        conservar_borde=True, border=ft.Border.all(1.6, '#A078A3DF'),
        content=ft.Column(controls=[
            ft.Text('Gasto eléctrico de climatización', size=12,
                    weight=ft.FontWeight.BOLD, color=TEXTO),
            ft.Text(f'{formato(energia_clima * precio_medio_clima)} €/año',
                    size=17, weight=ft.FontWeight.BOLD, color=AZUL),
            ft.Text(detalle_clima or 'Sin aire acondicionado ni radiadores guardados.',
                    size=12, color=GRIS),
            ft.Text('Media de P1, P2 y P3, antes del ahorro solar. '
                    'Gasto anual incluido en tu consumo; no se suma a la inversión.', size=12, color=GRIS),
        ], spacing=4, tight=True))
    # El resumen describe los equipos efectivamente incluidos en los importes.
    recomendacion = bateria.get('recomendada') or {}
    equipo_estado = bateria_seleccionada or recomendacion
    # El título describe únicamente los equipos que forman parte del presupuesto.
    titulo_estado = 'Batería incluida en la instalación' if bateria_seleccionada else 'Instalación solo con paneles solares'
    estado_almacenamiento = CapsulaVidrio(
        key='estado_bateria_presupuesto', tinte=MORADO,
        padding=14, border_radius=22,
        content=ft.Column(controls=[
            ft.Text(titulo_estado, size=15, weight=ft.FontWeight.BOLD, color=MORADO),
            *([ft.Text('Puedes comparar capacidades, autoconsumo y coste en el análisis de batería.',
                       size=13, color=GRIS)] if evaluados and not bateria_seleccionada else []),
            *([ft.Text(str(equipo_estado.get('modelo') or 'Batería seleccionada'),
                       size=14, color=TEXTO)] if bateria_seleccionada else []),
            *([ft.Text(
                f"{formato(bateria_seleccionada.get('capacidad_util_kwh'), 1)} kWh útiles · "
                f"{formato(estimacion_inicial['bateria'])} € sin IVA · incluido en equipos y total.",
                size=13, color=MORADO)] if bateria_seleccionada else []),
            *([ft.Text(f"Opción recomendada pendiente de elegir: {recomendacion.get('modelo') or 'batería compatible'}.",
                       size=12, color=GRIS)] if recomendacion and not bateria_seleccionada else []),
        ], spacing=4, tight=True))

    def filas_partidas(partidas):
        if estrecho:
            return partidas
        return [ft.Row(controls=partidas[i:i + 2], spacing=12, tight=True,
                       vertical_alignment=ft.CrossAxisAlignment.START)
                for i in range(0, len(partidas), 2)]

    # Los títulos ordenan las partidas dentro de la única sección de costes.
    fila_resumen = ft.ResponsiveRow(
        controls=[subtotal_equipos, subtotal_resto, total_presupuesto],
        spacing=12, run_spacing=12,
    )
    vista_costes = ft.Column(controls=[
        estado_almacenamiento,
        titulo_presupuesto('Equipos · paneles, inversor y batería elegida' if bateria_seleccionada
                           else 'Equipos · paneles e inversor'),
        *filas_partidas([*controles_equipos, *controles_bateria]),
        titulo_presupuesto('Instalación · estructura, conexión y montaje'),
        *filas_partidas(controles_resto),
        titulo_presupuesto('Consumo del hogar · gasto anual estimado'),
        # La fila impide que STRETCH de la columna estire la tarjeta hasta
        # ocupar todo el ancho del presupuesto, ignorando su medida compacta.
        ft.Row(controls=[panel_climatizacion], spacing=0,
               vertical_alignment=ft.CrossAxisAlignment.START),
        aviso_sin_bateria,
        ft.Divider(height=12, color='#99C6D9F3'),
        titulo_presupuesto('Resumen de la inversión inicial'),
        fila_resumen,
        panel_informe_pdf,
    ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    bloque_inversion = ft.Column(controls=[
        cabecera_centrada('Costes de tu instalación', ft.Icons.REQUEST_QUOTE_OUTLINED, AZUL,
            ft.Text('Instalación con batería' if bateria_seleccionada else 'Instalación sin batería',
                    size=18, weight=ft.FontWeight.BOLD, color='#173B70')),
        texto_ayuda_costes,
        vista_costes,
    ], spacing=12)
    panel_inversion = ft.Container(
        content=bloque_inversion,
        padding=18,
        border_radius=28,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#EBF3FF", "#DBEAFF"],
        ),
    )


    # ==========================================================
    # RESULTADOS
    # ==============================================================

    resultados_ui = ft.Container()


    texto_estado = ft.Text(

        "",

        size=11,

        color=GRIS,
    )


    # ==========================================================
    # AMORTIZACIÓN TEXTO
    # ==============================================================

    def texto_amortizacion(
        valor,
    ):

        if valor is None:

            return "—"


        return (
            f"{formato(valor, 1)} años"
        )


    # ==========================================================
    # TARJETA ESCENARIO
    # ==============================================================

    def tarjeta_escenario(
        escenario,
        numero_caso=1,
    ):
        es_referencia = numero_caso == 1
        es_bateria = numero_caso > 2
        color_caso = GRIS if es_referencia else (MORADO if es_bateria else VERDE_OSCURO)
        fondo_caso = "#F8FAFC" if es_referencia else (MORADO_CLARO if es_bateria else VERDE_CLARO)
        borde_caso = BORDE if es_referencia else ("#DDD6FE" if es_bateria else "#86EFAC")

        if es_referencia:
            explicacion = "Punto de partida: la factura estimada sin instalación fotovoltaica."
        elif es_bateria:
            explicacion = "Añade la batería elegida para reducir compras de energía en horas sin sol."
        else:
            explicacion = "La FV cubre consumo cuando produce y los excedentes se compensan según la tarifa."

        ahorro = escenario.get("beneficio_anual_eur", 0.0)
        if es_referencia:
            ahorro_texto = "Referencia"
            amortizacion_texto = "No aplica"
        else:
            ahorro_texto = f"{formato(ahorro, 2)} €/año"
            amortizacion_texto = texto_amortizacion(escenario.get("amortizacion_anios"))
            if escenario.get("amortizacion_anios") is None:
                amortizacion_texto = "No se recupera con este ahorro"

        inversion = escenario.get("inversion_eur", 0.0)
        factura = escenario.get("coste_factura_modelada_eur", 0.0)

        metricas = [
            mini_dato("Producción FV", f"{formato(escenario.get('produccion_anual_kwh'), 0)} kWh/año", NARANJA, "#B3FFF7ED"),
            mini_dato("Factura energética", f"{formato(factura, 2)} €/año", AZUL, "#B3EFF6FF"),
            mini_dato("Ahorro anual vs. referencia", ahorro_texto, color_caso, fondo_caso),
            mini_dato("Inversión inicial", f"{formato(inversion, 2)} €", TEXTO, "#B3F1F5F9"),
            mini_dato("Compensado en factura", f"{formato(escenario.get('compensacion_factura_eur'), 2)} €/año", VERDE_OSCURO, VERDE_CLARO),
            mini_dato("Saldo usado de Solar Wallet", f"{formato(escenario.get('wallet_usado_eur'), 2)} €/año", MORADO, MORADO_CLARO),
            mini_dato("Amortización simple", amortizacion_texto, MORADO, "#B3F5F3FF"),
        ]

        return ft.Container(
            expand=True,
            padding=16,
            bgcolor=("#F8FAFC" if es_referencia else ("#F5F3FF" if es_bateria else "#ECFDF5")),
            border_radius=22,
            border=ft.Border.all(1.5, borde_caso),
            shadow=ft.BoxShadow(
                blur_radius=18,
                spread_radius=1,
                offset=ft.Offset(0, 6),
                color="#180F172A",
            ),
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Container(
                                width=38,
                                height=38,
                                border_radius=19,
                                bgcolor=color_caso,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Text(
                                    str(numero_caso),
                                    color=BLANCO,
                                    weight=ft.FontWeight.BOLD,
                                ),
                            ),
                            ft.Column(
                                controls=[
                                    ft.Text(escenario["nombre"], size=16, weight=ft.FontWeight.BOLD, color=TEXTO),
                                    ft.Text(explicacion, size=11, color=GRIS),
                                ],
                                spacing=3,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Row(controls=metricas[:2], spacing=8),
                    ft.Row(controls=metricas[2:4], spacing=8),
                    ft.Row(controls=metricas[4:6], spacing=8),
                    ft.Row(controls=[metricas[6]], spacing=8),
                ],
                spacing=11,
            ),
        )


    # ==========================================================
    # CONSTRUIR RESULTADOS
    # ==============================================================

    def construir_resultados():

        resultado = estado.get(
            "resultado"
        )


        if not resultado:

            resultados_ui.content = None

            return


        casos = resultado.get("fv_con_baterias", [])
        resultados_ui.content = (
            ft.Row(
                controls=[
                    tarjeta_escenario(escenario, numero_caso=indice)
                    for indice, escenario in enumerate(casos, start=1)
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.START,
            )
            if casos else None
        )


    # ==========================================================
    # ANALIZAR
    # ==============================================================

    version_recalculo = {'actual': 0}

    # Prepara los importes y los datos energéticos para pedir al motor económico una comparación actualizada.
    async def analizar(e=None, version=None):

        try:

            perfil_consumo = bateria.get(
                "perfil_consumo"
            )


            balance = bateria.get(
                "balance_sin_bateria"
            )


            if not perfil_consumo:

                raise ValueError(
                    (
                        "No existe perfil horario de consumo. "
                        "Vuelve al Paso 4 y ejecuta el análisis."
                    )
                )


            if not balance:

                raise ValueError(
                    (
                        "No existe balance energético. "
                        "Vuelve al Paso 4."
                    )
                )

            # ==================================================
            # PRECIOS OCTOPUS
            # ==============================================================
            desglose_costes_fv = {
                clave: obtener_numero(campo, PARTIDAS_FV[clave])
                for clave, campo in campos_fv.items()
            }
            coste_fv = sum(desglose_costes_fv.values())

            costes_baterias = {}


            for candidato in candidatos_activos():

                campo = campos_baterias[
                    candidato[
                        "id"
                    ]
                ]


                costes_baterias[
                    candidato[
                        "id"
                    ]
                ] = obtener_numero(

                    campo,

                    (
                        f"coste de "
                        f"{candidato['modelo']}"
                    ),
                )


            tarifa = dict(
                OCTOPUS_SOLAR
            )

            # Usa la compensación mensual y Solar Wallet de la tarifa de
            # referencia cuando sus condiciones la contemplan.
            tarifa.update(
                solar_wallet=bool(OCTOPUS_SOLAR.get("solar_wallet", False)),
                costes_fijos_eur_mes=0.0,
            )
            considerar_wallet = bool(OCTOPUS_SOLAR.get("solar_wallet", False))


            texto_estado.value = (
                "Calculando escenarios económicos..."
            )

            texto_estado.color = GRIS

            page.update()


            resultado = await asyncio.to_thread(

                analizar_economia,

                perfil_consumo,

                balance,

                candidatos_activos(),

                tarifa,

                coste_fv,

                costes_baterias,

                bateria.get('anio_referencia', 2026),

                considerar_wallet,
            )

            if version is not None and version != version_recalculo['actual']:
                return False


            # ==================================================
            # GUARDAR
            # ==============================================================

            estado.update({

                "modelo_balance":
                    modelo_balance,

                "completado":
                    True,

                "tarifa":
                    tarifa,

                "precio_p1_eur_kwh":
                    tarifa["precio_p1_eur_kwh"],

                "precio_p2_eur_kwh":
                    tarifa["precio_p2_eur_kwh"],

                "precio_p3_eur_kwh":
                    tarifa["precio_p3_eur_kwh"],

                "precio_excedente_eur_kwh":
                    tarifa["precio_excedente_eur_kwh"],

                "coste_fv_eur":
                    coste_fv,

                "desglose_costes_fv": desglose_costes_fv,

                "costes_baterias":
                    {**(estado.get("costes_baterias") or {}), **costes_baterias},

                "considerar_wallet":
                    considerar_wallet,

                "resultado":
                    resultado,
            })


            texto_estado.value = "Balance económico completado."


            texto_estado.color = VERDE_OSCURO


            construir_resultados()


            actualizar_estado_boton_burbuja(

                boton_resultados,

                True,
            )


        except Exception as error:

            texto_estado.value = (
                f"Error: {error}"
            )

            texto_estado.color = ROJO

            page.update()
            return False

        page.update()
        return True


    # ==========================================================
    # RECÁLCULO AUTOMÁTICO Y PDF FINAL
    # ==============================================================

    # Programa el recálculo y controla la versión para evitar que un resultado anterior sustituya a uno más reciente.
    async def recalcular_tras_cambio(version):
        await asyncio.sleep(0.65)
        if version != version_recalculo['actual']:
            return
        try:
            coste_fv = sum(
                obtener_numero(campo, PARTIDAS_FV[clave])
                for clave, campo in campos_fv.items()
            )
            for candidato in candidatos_activos():
                obtener_numero(campos_baterias[candidato['id']], candidato['modelo'])
        except ValueError:
            texto_estado.value = 'Falta un precio de referencia para calcular la comparación.'
            texto_estado.color = GRIS
            page.update()
            return
        if coste_fv <= 0:
            texto_estado.value = 'Revisa los equipos elegidos: falta su coste de referencia.'
            texto_estado.color = GRIS
            page.update()
            return
        if not bateria.get('perfil_consumo') or not bateria.get('balance_sin_bateria'):
            texto_estado.value = 'Completa el análisis del paso Baterías para calcular el balance.'
            texto_estado.color = GRIS
            page.update()
            return
        await analizar(version=version)

    estado_pdf = ft.Text('', size=11, color=GRIS, visible=False)

    # Genera el informe con el estado actual del proyecto y conserva su ubicación para poder abrir la carpeta.
    async def descargar_pdf(e):
        from core.economia import generar_resumen_pdf

        boton_pdf.disabled = True
        estado_pdf.value = 'Preparando el informe…'
        estado_pdf.visible = True
        page.update()
        try:
            if not estado.get('completado'):
                coste_fv = sum(
                    obtener_numero(campo, PARTIDAS_FV[clave])
                    for clave, campo in campos_fv.items()
                )
                if coste_fv <= 0:
                    estado_pdf.value = 'Falta el coste de referencia de los equipos para generar el PDF.'
                    return
                if not await analizar(version=version_recalculo['actual']):
                    estado_pdf.value = 'Completa los costes y el análisis energético antes de generar el PDF.'
                    return
            archivo = await asyncio.to_thread(generar_resumen_pdf, datos)
            destino = await ft.FilePicker().save_file(
                dialog_title='Guardar informe de la instalación',
                file_name='resumen_fotovoltaico.pdf',
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=['pdf'],
                src_bytes=archivo,
            )
            estado_pdf.value = (
                'Descarga enviada al navegador.' if getattr(page, 'web', False) else
                f'Informe guardado en {destino}' if destino else
                'Guardado cancelado.'
            )
            if destino and not getattr(page, 'web', False):
                estado['ruta_pdf'] = str(destino)
                boton_abrir_pdf.tooltip = 'Abrir carpeta del informe'
        except Exception as error:
            estado_pdf.value = f'No se pudo generar el PDF: {error}'
            estado_pdf.color = ROJO
        finally:
            boton_pdf.disabled = False
            page.update()

    # Acciones de archivo acotadas, sin filtro de desenfoque ni Wrap: el
    # bloque del PDF no debe crecer verticalmente dentro del scroll de Flet.
    boton_pdf = ft.Container(
        width=245,
        height=48,
        border_radius=999,
        bgcolor="#B8FFFFFF",
        gradient=degradado_icono_translucido(VERDE_OSCURO),
        scale=1,
        animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT_CUBIC),
        alignment=ft.Alignment.CENTER,
        on_click=lambda e: ejecutar_accion_capsula(e, etiqueta_pdf, descargar_pdf),
        on_hover=lambda e: animar_capsula_accion(e, etiqueta_pdf),
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.PICTURE_AS_PDF, size=18, color=VERDE_OSCURO),
                (etiqueta_pdf := ft.Text('Generar informe en PDF', size=14, color=VERDE_OSCURO)),
            ],
            spacing=7,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    # Abre la carpeta del informe guardado mediante las herramientas disponibles del sistema operativo.
    def abrir_carpeta_pdf(e):
        ruta = estado.get('ruta_pdf')
        if not ruta:
            estado_pdf.value = 'Genera primero el informe para abrir su carpeta.'
            estado_pdf.visible = True
            page.update()
            return
        carpeta = os.path.dirname(ruta)
        if sys.platform == 'win32':
            os.startfile(carpeta)
        elif sys.platform == 'darwin':
            subprocess.Popen(['open', carpeta])
        else:
            subprocess.Popen(['xdg-open', carpeta])

    boton_abrir_pdf = ft.Container(
        width=160, height=48,
        border_radius=999,
        bgcolor='#B8FFFFFF',
        gradient=degradado_icono_translucido(AZUL),
        alignment=ft.Alignment.CENTER,
        scale=1,
        animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT_CUBIC),
        on_click=lambda e: ejecutar_accion_capsula(e, etiqueta_carpeta, abrir_carpeta_pdf),
        on_hover=lambda e: animar_capsula_accion(e, etiqueta_carpeta),
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.FOLDER_OPEN_ROUNDED, size=18, color=AZUL),
                (etiqueta_carpeta := ft.Text('Abrir carpeta', size=14, color=AZUL)),
            ],
            spacing=7, tight=True,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
    boton_abrir_pdf.tooltip = 'Abrir carpeta del informe'

    acciones_pdf = (
        ft.Column(controls=[boton_pdf, boton_abrir_pdf], spacing=10, tight=True)
        if float(page.width or 1200) < 750 else
        ft.Row(controls=[boton_pdf, boton_abrir_pdf], spacing=10, height=56, tight=True)
    )
    panel_informe_pdf.controls = [
        titulo_presupuesto('Informe en PDF'),
        acciones_pdf,
        texto_estado,
        estado_pdf,
    ]


    # ==========================================================
    # RESULTADOS PREVIOS
    # ==============================================================

    construir_resultados()

    if not estado.get('completado'):
        page.run_task(recalcular_tras_cambio, version_recalculo['actual'])


    contenido = ft.Column(

        controls=[

            cabecera,

            panel_tarifa,

            panel_inversion,

            # Espacio para que la última fila no quede tapada por la barra flotante.
            ft.Container(height=220 if float(page.width or 1200) < 750 else 105),
        ],

        spacing=15,

        scroll=ft.ScrollMode.HIDDEN,

        expand=True,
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
    # NAVEGACIÓN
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


    async def ir_a_resultados(e=None):
        await contenido.scroll_to(
            offset=1_000_000,
            duration=520,
            curve=ft.AnimationCurve.EASE_OUT,
        )


    boton_resultados = crear_boton_burbuja(

        texto="Ver resultados",

        icono=ft.Icons.QUERY_STATS_ROUNDED,

        accion=ir_a_resultados,

        ancho=175,

        alto=56,

        color_texto=VERDE_OSCURO,

        resaltado=True,

        feedback_click_suave=True,
        sin_borde=True,


        habilitado=bool(
            estado.get(
                "completado"
            )
        ),
    )

    boton_cerrar = crear_boton_burbuja(
        texto="Salir del programa",
        icono=ft.Icons.CLOSE_ROUNDED,
        accion=lambda e: page.window.close(),
        ancho=190,
        alto=48,
        color_texto="#B91C1C",
        resaltado=True,
        tamano_texto=14,
        feedback_click_suave=True,
        sin_borde=True,
    )


    # Suma las partidas FV y añade el coste de batería solo cuando forma parte de la selección.
    def actualizar_total():
        try:
            total = sum(obtener_numero(campo, PARTIDAS_FV[clave]) for clave, campo in campos_fv.items())
            coste_equipos = sum(
                obtener_numero(campos_fv[clave], PARTIDAS_FV[clave])
                for clave in ('paneles', 'inversor')
            )
            texto_total_equipos.value = f"{formato(coste_equipos)} €"
            coste_resto = sum(
                obtener_numero(campos_fv[clave], PARTIDAS_FV[clave])
                for clave in ("estructura", "electricidad", "montaje", "legalizacion")
            )
            texto_total_resto.value = f"{formato(coste_resto)} €"
            texto_total_fv.value = f"Sin batería: {formato(total)} €"
            total_equipos_mostrado = coste_equipos
            total_mostrado = total
            if estado.get("modo_coste") == "con" and bateria_seleccionada:
                campo_bateria = campos_baterias.get(bateria_seleccionada.get("id"))
                if campo_bateria and campo_bateria.value.strip():
                    coste_bateria = obtener_numero(
                        campo_bateria,
                        f"coste de {bateria_seleccionada.get('modelo', 'la batería elegida')}",
                    )
                    texto_total_equipos.value = f"{formato(coste_equipos + coste_bateria)} €"
                    total_equipos_mostrado += coste_bateria
                    total_mostrado += coste_bateria
                else:
                    texto_total_instalacion.value = (
                        f"Total con {bateria_seleccionada.get('modelo', 'batería')}: "
                        "precio de referencia no disponible."
                    )
                    texto_suma_subtotales.value = 'Falta el precio de referencia de la batería.'
                    return
            texto_total_instalacion.value = f"{formato(total_mostrado)} €"
            texto_suma_subtotales.value = (
                f"{formato(total_equipos_mostrado)} € + {formato(coste_resto)} €"
            )
        except ValueError:
            texto_suma_subtotales.value = "Revisa los importes de los subtotales."
            texto_total_equipos.value = "Revisa los importes."
            texto_total_resto.value = "Revisa los importes."
            texto_total_fv.value = "Completa las partidas con importes válidos."
            texto_total_instalacion.value = "Completa los importes para ver el total con batería."

    # Marca el resultado anterior como desactualizado y programa su recálculo.
    def invalidar(e):
        version_recalculo['actual'] += 1
        actualizar_total()
        try:
            estado['desglose_costes_fv'] = {
                clave: obtener_numero(campo, PARTIDAS_FV[clave])
                for clave, campo in campos_fv.items()
            }
            estado['costes_baterias'] = {
                identificador: obtener_numero(campo, 'coste de batería')
                for identificador, campo in campos_baterias.items()
            }
        except ValueError:
            # Conserva los últimos importes si falta un precio de referencia.
            pass
        estado['completado'] = False
        estado.pop('resultado', None)
        resultados_ui.content = None
        actualizar_estado_boton_burbuja(boton_resultados, False)
        texto_estado.value = 'Actualizando la comparación económica…'
        page.update()
        page.run_task(recalcular_tras_cambio, version_recalculo['actual'])

    actualizar_total()

    # Las tres cápsulas se posicionan directamente en el Stack. Un contenedor
    # de ancho completo encima del balance podía aparecer como un bloque gris.
    if float(page.width or 1200) < 750:
        boton_anterior.left, boton_anterior.bottom = 16, 146
        boton_arriba.left, boton_arriba.bottom = 16, 82
        boton_cerrar.left, boton_cerrar.bottom = 16, 18
    else:
        boton_anterior.left, boton_anterior.bottom = 22, 18
        boton_arriba.right, boton_arriba.bottom = 224, 22
        boton_cerrar.right, boton_cerrar.bottom = 22, 22

    # Cuenta suavemente hasta el importe final de ambos subtotales y del
    # total. Solo se anima el texto; los cálculos y el PDF usan los datos reales.
    async def animar_importe(texto):
        definitivo = texto.value
        version = version_recalculo['actual']
        try:
            importe = float(definitivo.replace('€', '').replace('.', '').replace(',', '.').strip())
        except (ValueError, AttributeError):
            return
        try:
            for paso in range(1, 21):
                if version != version_recalculo['actual']:
                    return
                progreso = 1 - (1 - paso / 20) ** 3
                texto.value = f'{formato(importe * progreso)} €'
                try:
                    texto.update()
                except RuntimeError:
                    return
                await asyncio.sleep(0.025)
        finally:
            if version == version_recalculo['actual']:
                texto.value = definitivo

    async def animar_precios_en_cascada():
        await asyncio.sleep(0.14)
        # Primero aparecen los precios, después los subtotales y finalmente
        # el total de la instalación. Se omite el escenario no seleccionado.
        totales_ordenados = sorted(
            totales_animados,
            key=lambda control: control is total_presupuesto,
        )
        for capsula in [*precios_en_cascada, *totales_ordenados]:
            if not capsula.visible:
                continue
            capsula.opacity = 1
            capsula.offset = ft.Offset(0, 0)
            if any(capsula is total for total in totales_animados):
                capsula.scale = 1
            try:
                capsula.update()
            except RuntimeError:
                # La vista puede estar todavía montándose o haberse cerrado.
                try:
                    page.update()
                except RuntimeError:
                    return
            importe = {
                id(subtotal_equipos): texto_total_equipos,
                id(subtotal_resto): texto_total_resto,
                id(total_presupuesto): texto_total_instalacion,
            }.get(id(capsula))
            if importe is not None:
                page.run_task(animar_importe, importe)
            await asyncio.sleep(0.18 if any(capsula is total for total in totales_animados) else 0.07)

    page.run_task(animar_precios_en_cascada)
    return ft.Stack(
        controls=[contenido, boton_anterior, boton_arriba, boton_cerrar],
        expand=True,
    )
