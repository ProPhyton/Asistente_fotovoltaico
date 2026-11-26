# PASO 3: ELECCIÓN DE PANELES E INVERSOR
# Presenta el catálogo y las estrategias, y muestra las comprobaciones del motor de dimensionado.
# Conserva en datos['dimensionado'] la configuración elegida para estudiar producción y almacenamiento.

import asyncio
import math
import flet as ft
from ui.estilos import degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono

from datos.modulos_fv import (
    obtener_modulos,
)

from core.dimensionado import (
    calcular_estrategias_modulo,
    seleccionar_inversor,
    TEMPERATURA_MIN_MODULO_C,
    TEMPERATURA_MAX_MODULO_C,
)

from core.temperaturas_historicas import consultar_extremos_temperatura

from ui.botones_burbuja import (
    crear_boton_burbuja,
    aplicar_pulsacion_burbuja,
    FONDO_NORMAL,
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

ROJO = "#DC2626"

AMARILLO = "#D97706"
AMARILLO_CLARO = "#FFFBEB"

TEXTO = "#1F2937"
GRIS = "#6B7280"

BORDE = "#E5E7EB"
BLANCO = "#FFFFFF"


# ==============================================================
# PASO 3 · DIMENSIONADO
# ==============================================================

def mostrar_dimensionado(
    page,
    datos,
    siguiente,
    anterior,
):

    # ==========================================================
    # DATOS DEL TEJADO
    # ==============================================================

    ubicacion = datos.get(
        "ubicacion",
        {},
    )

    latitud = ubicacion.get("latitud")
    longitud = ubicacion.get("longitud")


    ancho_tejado = float(

        ubicacion.get(
            "ancho_tejado",
            0,
        )

        or 0
    )


    alto_tejado = float(

        ubicacion.get(
            "alto_tejado",
            0,
        )

        or 0
    )


    area_tejado = float(

        ubicacion.get(
            "area_tejado",
            0,
        )

        or 0
    )


    # ==========================================================
    # CONSUMO
    # ==============================================================

    consumo_anual = float(

        datos.get(
            "consumo",
            {},
        ).get(
            "consumo_anual_kwh",
            0,
        )

        or 0
    )


    # ==========================================================
    # PVGIS
    # ==============================================================

    solar = datos.get(
        "solar",
        {},
    )


    resultados_pvgis = (

        solar.get(
            "resultados"
        )

        or {}
    )


    produccion_pvgis = float(

        resultados_pvgis.get(
            "produccion_anual_kwh",
            0,
        )

        or 0
    )


    potencia_pvgis = float(

        solar.get(
            "potencia_kwp",
            0,
        )

        or 0
    )


    if (
        produccion_pvgis > 0

        and

        potencia_pvgis > 0
    ):

        factor_pvgis = (

            produccion_pvgis

            /

            potencia_pvgis
        )

    else:

        factor_pvgis = 0.0


    # ==========================================================
    # ESTADO
    # ==============================================================

    dimensionado = datos.setdefault(
        "dimensionado",
        {},
    )


    preferencias_temperatura = datos.setdefault(
        "preferencias_temperatura_dimensionado",
        {},
    )

    modo_temperaturas_guardado = preferencias_temperatura.get(
        "modo",
        "estandar",
    )
    historial_temperaturas_guardado = preferencias_temperatura.get(
        "historico"
    )
    try:
        coordenadas_historico_validas = (
            isinstance(historial_temperaturas_guardado, dict)
            and all(
                clave in historial_temperaturas_guardado
                for clave in (
                    "temperatura_min_aire_c",
                    "temperatura_max_aire_c",
                    "anio_inicio",
                    "anio_fin",
                    "fecha_min_aire",
                    "fecha_max_aire",
                )
            )
            and abs(float(historial_temperaturas_guardado.get("latitud_consulta")) - float(latitud)) < 0.00001
            and abs(float(historial_temperaturas_guardado.get("longitud_consulta")) - float(longitud)) < 0.00001
        )
    except (TypeError, ValueError):
        coordenadas_historico_validas = False

    if modo_temperaturas_guardado == "historico" and not coordenadas_historico_validas:
        modo_temperaturas_guardado = "estandar"
        historial_temperaturas_guardado = None


    modulos = obtener_modulos()


    modulo_guardado = (
        dimensionado.get(
            "modulo"
        )
    )


    modulo_guardado_id = None


    if isinstance(
        modulo_guardado,
        dict,
    ):

        modulo_guardado_id = (
            modulo_guardado.get(
                "id"
            )
        )


    estrategia_guardada = (
        dimensionado.get(
            "estrategia"
        )
    )


    # ==========================================================
    # COMPATIBILIDAD CON VERSIONES ANTERIORES
    # ==============================================================

    if estrategia_guardada in (
        "maximo",
        "maximo_tejado",
    ):

        estrategia_guardada = (
            "mayor_potencia"
        )


    if estrategia_guardada in (
        "ajustado_consumo",
        "optimo_consumo",
        "cubrir_consumo",
    ):

        estrategia_guardada = (
            "adecuar_consumo"
        )


    estado = {

        "modulo_id":
            modulo_guardado_id,

        "modulo":
            None,

        "calculos":
            None,

        "estrategia":
            estrategia_guardada,

        "resultado":
            None,

        "inversor":
            None,

        "analisis_inversor":
            None,

        "modo_temperaturas":
            modo_temperaturas_guardado,

        "historico_temperaturas":
            historial_temperaturas_guardado,

    }


    # ==========================================================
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

            valor = 0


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


    # ==========================================================
    # TARJETA GENERAL
    # ==============================================================

    def tarjeta(
        contenido,
        padding=18,
    ):

        return ft.Container(

            padding=padding,

            bgcolor=BLANCO,

            border_radius=20,

            border=ft.Border.all(
                1,
                BORDE,
            ),

            content=contenido,
        )


    # ==========================================================
    # DATO DE PARTIDA
    # ==============================================================

    def dato_inicio(
        titulo,
        valor,
        icono,
        color,
        fondo,
        detalle="",
        expand=True,
        ancho=None,
        animar_entrada=False,
    ):

        valor_control = (
            valor
            if isinstance(valor, ft.Text)
            else ft.Text(
                valor,
                size=14,
                weight=ft.FontWeight.BOLD,
                color=TEXTO,
            )
        )
        detalle_control = (
            detalle
            if isinstance(detalle, ft.Text)
            else ft.Text(detalle, size=10, color="#475569")
            if detalle
            else None
        )

        return ft.Container(

            expand=expand,

            width=ancho,

            padding=11,

            border_radius=30,

            opacity=0 if animar_entrada else 1,

            offset=(
                ft.Offset(0, 0.035)
                if animar_entrada
                else ft.Offset(0, 0)
            ),

            animate_opacity=ft.Animation(
                420,
                ft.AnimationCurve.EASE_OUT,
            ),

            animate_offset=ft.Animation(
                420,
                ft.AnimationCurve.EASE_OUT,
            ),

            # Acabado blanco metalizado sin contorno: reflejo superior claro,
            # transición plateada y relieve para destacar sobre el fondo.
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#FFFFFFFF", "#FAFCFF", "#EAF0F6", "#FFFFFFFF"],
            ),

            border=None,

            shadow=[
                ft.BoxShadow(
                    blur_radius=16,
                    spread_radius=0,
                    offset=ft.Offset(0, 5),
                    color="#301E293B",
                ),
                ft.BoxShadow(
                    blur_radius=6,
                    spread_radius=0,
                    offset=ft.Offset(0, -2),
                    color="#E6FFFFFF",
                    blur_style=ft.BlurStyle.INNER,
                ),
            ],

            content=ft.Row(

                controls=[

                    aplicar_vidrio_icono(ft.Container(
                        gradient=degradado_icono_translucido("#FFFFFF"),

                        width=40,
                        height=40,

                        border_radius=20,

                        bgcolor=FONDO_ICONO_TRANSLUCIDO,

                        alignment=ft.Alignment.CENTER,

                        content=ft.Icon(

                            icono,

                            color=color,

                            size=20,
                        ),
                    )),


                    ft.Column(

                        controls=[

                            ft.Text(

                                titulo,

                                size=10,

                                color="#475569",
                            ),


                            valor_control,

                            *([detalle_control] if detalle_control else []),
                        ],

                        spacing=2,

                        expand=True,
                    ),
                ],

                spacing=9,
            ),
        )


    # ==========================================================
    # DATOS DE PARTIDA
    # ==============================================================

    texto_resumen_potencia_fv = ft.Text(
        "Mayor potencia: pendiente\nCubrir consumo: pendiente",
        size=14,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
    )
    texto_resumen_produccion_fv = ft.Text(
        "Mayor potencia: pendiente\nCubrir consumo: pendiente",
        size=14,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
    )
    texto_detalle_resumen_fv = ft.Text(
        "Se calculará con el panel elegido y el tejado medido.",
        size=9,
        color=GRIS,
    )
    texto_detalle_produccion_fv = ft.Text(
        "Estimación escalada con la producción PVGIS de referencia.",
        size=9,
        color=GRIS,
    )

    def restablecer_resumen_fv():
        texto_resumen_potencia_fv.value = (
            "Mayor potencia: pendiente\nCubrir consumo: pendiente"
        )
        texto_resumen_produccion_fv.value = (
            "Mayor potencia: pendiente\nCubrir consumo: pendiente"
        )
        texto_detalle_resumen_fv.value = (
            "Se calculará con el panel elegido y el tejado medido."
        )
        texto_detalle_produccion_fv.value = (
            "Estimación escalada con la producción PVGIS de referencia."
        )

    capsula_consumo = dato_inicio(
        "Consumo anual",
        f"{formato(consumo_anual, 0)} kWh/año",
        ft.Icons.BOLT,
        AZUL,
        AZUL_CLARO,
        animar_entrada=True,
    )
    capsula_tejado = dato_inicio(
        "Tejado · ancho × alto",
        (
            f"{formato(ancho_tejado, 2)} × "
            f"{formato(alto_tejado, 2)} m"
        ),
        ft.Icons.HOME_OUTLINED,
        VERDE,
        VERDE_CLARO,
        f"Área: {formato(area_tejado, 2)} m²",
        animar_entrada=True,
    )
    capsula_referencia = dato_inicio(
        (
            f"Producción de referencia · "
            f"{formato(potencia_pvgis, 2)} kWp"
        ),
        f"{formato(produccion_pvgis, 0)} kWh/año",
        ft.Icons.WB_SUNNY_OUTLINED,
        NARANJA,
        NARANJA_CLARO,
        "Estimación inicial PVGIS; no es la producción final.",
        animar_entrada=True,
    )

    bloque_inicio = ft.Column(

        controls=[

            ft.Text(

                "Resumen de partida",

                size=17,

                weight=ft.FontWeight.BOLD,

                color=TEXTO,
            ),


            ft.Container(
                # Reserva margen para que el relieve y los extremos curvos
                # no queden pegados ni recortados por los límites de la fila.
                padding=ft.Padding(left=8, right=8, top=5, bottom=6),
                content=ft.Row(
                    controls=[
                        capsula_consumo,
                        capsula_tejado,
                        capsula_referencia,
                    ],
                    spacing=12,
                ),
            ),


        ],

        spacing=10,
    )


    # ==========================================================
    # LISTA DE PANELES
    # ==============================================================

    lista_paneles = ft.Column(

        controls=[],

        spacing=7,
    )


    # ==========================================================
    # PANEL SELECCIONADO
    # ==============================================================

    texto_panel = ft.Text(

        "Ningún panel seleccionado",

        size=15,

        weight=ft.FontWeight.BOLD,

        color=TEXTO,
    )


    texto_panel_datos = ft.Text(

        "Selecciona un panel.",

        size=10,

        color=GRIS,
    )


    bloque_panel = ft.Container(

        padding=14,

        border_radius=16,

        bgcolor="#F8FAFC",

        border=ft.Border.all(
            1,
            BORDE,
        ),

        content=ft.Row(

            controls=[

                aplicar_vidrio_icono(ft.Container(
                    gradient=degradado_icono_translucido("#FFFFFF"),

                    width=44,
                    height=44,

                    border_radius=22,

                    bgcolor=FONDO_ICONO_TRANSLUCIDO,

                    alignment=ft.Alignment.CENTER,

                    content=ft.Icon(

                        ft.Icons.SOLAR_POWER,

                        color=VERDE,

                        size=22,
                    ),
                )),


                ft.Column(

                    controls=[

                        ft.Text(

                            "Panel seleccionado",

                            size=9,

                            color=GRIS,
                        ),

                        texto_panel,

                        texto_panel_datos,
                    ],

                    spacing=2,

                    expand=True,
                ),
            ],

            spacing=10,
        ),
    )


    # ==========================================================
    # A · CAPACIDAD DEL TEJADO
    # ==============================================================

    texto_vertical = ft.Text(

        "--",

        size=17,

        weight=ft.FontWeight.BOLD,

        color=AZUL,
    )


    texto_horizontal = ft.Text(

        "--",

        size=17,

        weight=ft.FontWeight.BOLD,

        color=VERDE,
    )


    texto_maximo = ft.Text(

        "--",

        size=24,

        weight=ft.FontWeight.BOLD,

        color=VERDE,
    )


    texto_orientacion = ft.Text(

        "",

        size=11,

        weight=ft.FontWeight.BOLD,

        color=VERDE_OSCURO,
    )


    bloque_capacidad = ft.Container(

        # Se muestra desde el inicio para que la secuencia del dimensionado
        # sea visible aunque todavía no haya un panel seleccionado.
        visible=True,

        expand=2,

        padding=16,

        bgcolor=BLANCO,

        border_radius=20,

        border=ft.Border.all(
            1,
            BORDE,
        ),

        content=ft.Column(

            controls=[

                ft.Text(
                    "2 · Capacidad física del tejado",
                    size=17,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO,
                ),


                ft.Row(

                    controls=[

                        ft.Container(

                            expand=True,

                            opacity=1,
                            offset=ft.Offset(0, 0),
                            scale=1,
                            animate_opacity=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                            animate_offset=ft.Animation(320, ft.AnimationCurve.EASE_OUT),
                            animate_scale=ft.Animation(320, ft.AnimationCurve.EASE_OUT),

                            padding=12,

                            bgcolor="#EEF5FF",

                            border_radius=18,

                            border=ft.Border.all(1, "#93C5FD"),

                            shadow=ft.BoxShadow(
                                blur_radius=9,
                                spread_radius=0,
                                offset=ft.Offset(0, 3),
                                color="#263B82F6",
                            ),

                            content=ft.Column(

                                controls=[

                                    ft.Text(

                                        "Vertical",

                                        size=11,

                                        weight=ft.FontWeight.BOLD,

                                        color="#1D4ED8",
                                    ),

                                    texto_vertical,
                                ],

                                spacing=3,
                            ),
                        ),


                        ft.Container(

                            expand=True,

                            opacity=1,
                            offset=ft.Offset(0, 0),
                            scale=1,
                            animate_opacity=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                            animate_offset=ft.Animation(320, ft.AnimationCurve.EASE_OUT),
                            animate_scale=ft.Animation(320, ft.AnimationCurve.EASE_OUT),

                            padding=12,

                            bgcolor="#EBF9F1",

                            border_radius=18,

                            border=ft.Border.all(1, "#86D5A4"),

                            shadow=ft.BoxShadow(
                                blur_radius=9,
                                spread_radius=0,
                                offset=ft.Offset(0, 3),
                                color="#2616A34A",
                            ),

                            content=ft.Column(

                                controls=[

                                    ft.Text(

                                        "Horizontal",

                                        size=11,

                                        weight=ft.FontWeight.BOLD,

                                        color="#15803D",
                                    ),

                                    texto_horizontal,
                                ],

                                spacing=3,
                            ),
                        ),


                        ft.Container(

                            expand=True,

                            opacity=1,
                            offset=ft.Offset(0, 0),
                            scale=1,
                            animate_opacity=ft.Animation(280, ft.AnimationCurve.EASE_OUT),
                            animate_offset=ft.Animation(320, ft.AnimationCurve.EASE_OUT),
                            animate_scale=ft.Animation(320, ft.AnimationCurve.EASE_OUT),

                            padding=12,

                            bgcolor="#E8F7EE",

                            border_radius=18,

                            border=ft.Border.all(1.5, "#4DBB74"),

                            shadow=ft.BoxShadow(
                                blur_radius=12,
                                spread_radius=0,
                                offset=ft.Offset(0, 4),
                                color="#3016A34A",
                            ),

                            content=ft.Column(

                                controls=[

                                    ft.Text(

                                        "Mejor orientación",

                                        size=11,

                                        weight=ft.FontWeight.BOLD,

                                        color=VERDE_OSCURO,
                                    ),


                                    ft.Row(

                                        controls=[

                                            texto_maximo,

                                            ft.Text(

                                                "paneles",

                                                size=11,

                                                color=VERDE_OSCURO,
                                            ),
                                        ],

                                        spacing=5,
                                    ),


                                    texto_orientacion,
                                ],

                                spacing=2,
                            ),
                        ),
                    ],

                    spacing=10,
                ),
            ],

            spacing=10,
        ),
    )

    (
        tarjeta_capacidad_vertical,
        tarjeta_capacidad_horizontal,
        tarjeta_capacidad_mejor,
    ) = bloque_capacidad.content.controls[1].controls

    estado_animacion_capacidad = {"version": 0}

    def preparar_animacion_capacidad():
        estado_animacion_capacidad["version"] += 1
        for tarjeta_capacidad in (
            tarjeta_capacidad_vertical,
            tarjeta_capacidad_horizontal,
            tarjeta_capacidad_mejor,
        ):
            tarjeta_capacidad.opacity = 0
            tarjeta_capacidad.offset = ft.Offset(0, 0.045)
            tarjeta_capacidad.scale = 0.97
        return estado_animacion_capacidad["version"]

    async def mostrar_animacion_capacidad(version):
        await asyncio.sleep(0.035)
        for tarjeta_capacidad in (
            tarjeta_capacidad_vertical,
            tarjeta_capacidad_horizontal,
            tarjeta_capacidad_mejor,
        ):
            if version != estado_animacion_capacidad["version"]:
                return
            tarjeta_capacidad.opacity = 1
            tarjeta_capacidad.offset = ft.Offset(0, 0)
            tarjeta_capacidad.scale = 1
            try:
                tarjeta_capacidad.update()
            except RuntimeError:
                return
            await asyncio.sleep(0.075)


    # ==========================================================
    # 2 · ESTRATEGIAS COMPACTAS
    # ==============================================================

    mayor_paneles = ft.Text(
        "--", size=23, weight=ft.FontWeight.BOLD, color=VERDE,
    )
    consumo_paneles = ft.Text(
        "--", size=23, weight=ft.FontWeight.BOLD, color=AZUL,
    )
    icono_estado_mayor = ft.Icon(
        ft.Icons.CHECK, size=18, color=VERDE, visible=False,
    )
    icono_estado_consumo = ft.Icon(
        ft.Icons.CHECK, size=18, color=VERDE, visible=False,
    )
    indicador_mayor = aplicar_vidrio_icono(ft.Container(
                          gradient=degradado_icono_translucido("#FFFFFF"),
        width=30, height=30, border_radius=15,
        bgcolor=FONDO_ICONO_TRANSLUCIDO, alignment=ft.Alignment.CENTER,
        border=ft.Border.all(1, "#CBD5E1"),
        tooltip="Seleccionar Mayor potencia",
        ink=True, ink_color="#3316A34A",
        rotate=0,
        animate_rotation=ft.Animation(520, ft.AnimationCurve.EASE_OUT_BACK),
        content=icono_estado_mayor,
    ))
    indicador_consumo = aplicar_vidrio_icono(ft.Container(
                            gradient=degradado_icono_translucido("#FFFFFF"),
        width=30, height=30, border_radius=15,
        bgcolor=FONDO_ICONO_TRANSLUCIDO, alignment=ft.Alignment.CENTER,
        border=ft.Border.all(1, "#CBD5E1"),
        tooltip="Seleccionar Cubrir consumo",
        ink=True, ink_color="#3316A34A",
        rotate=0,
        animate_rotation=ft.Animation(520, ft.AnimationCurve.EASE_OUT_BACK),
        content=icono_estado_consumo,
    ))

    # Reserva un ancho realista para las dos opciones a la derecha del título.
    # El menú lateral ocupa parte del ancho total de la ventana, por eso se
    # descuenta antes de calcular el tamaño de cada cápsula.
    ancho_vista = float(page.width or 1200)
    ancho_contenido_estimado = max(360, ancho_vista - 320)
    estrategia_en_fila = ancho_contenido_estimado >= 1000
    ancho_opcion_estrategia = max(
        225,
        min(270, (ancho_contenido_estimado - 500) / 2),
    )

    def estilo_estrategia(seleccionada=False):
        # Los estados se animan en el cliente: el borde se ensancha durante
        # la pulsación y recupera el contorno de selección al soltar.
        return ft.ButtonStyle(
            bgcolor="#D9FFFFFF", overlay_color=ft.Colors.TRANSPARENT,
            padding=ft.Padding(left=13, right=9, top=6, bottom=6),
            shape=ft.RoundedRectangleBorder(radius=28), animation_duration=200,
            side={
                ft.ControlState.PRESSED: ft.BorderSide(4, "#087637"),
                ft.ControlState.HOVERED: ft.BorderSide(3, "#279753"),
                ft.ControlState.DEFAULT: ft.BorderSide(2 if seleccionada else 1, VERDE if seleccionada else BORDE),
            },
        )

    tarjeta_mayor = ft.OutlinedButton(
        width=ancho_opcion_estrategia,
        # Altura explícita para que el tamaño compacto de Material no aplaste
        # el contenido ni el contorno animado de la cápsula.
        height=60,
        style=estilo_estrategia(),
        content=ft.Row(
            controls=[
                ft.Text(
                    "Mayor potencia", size=14,
                    weight=ft.FontWeight.BOLD, color=TEXTO, expand=True,
                ),
                mayor_paneles,
                ft.Text("paneles", size=11, color=GRIS),
                indicador_mayor,
            ],
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    tarjeta_consumo = ft.OutlinedButton(
        width=ancho_opcion_estrategia,
        height=60,
        style=estilo_estrategia(),
        content=ft.Row(
            controls=[
                ft.Text(
                    "Cubrir consumo", size=14,
                    weight=ft.FontWeight.BOLD, color=TEXTO, expand=True,
                ),
                consumo_paneles,
                ft.Text("paneles", size=11, color=GRIS),
                indicador_consumo,
            ],
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )


    condiciones_termicas = [
        {
            "id": "estandar",
            "titulo": "Diseño fijo",
            "detalle": "Célula: −10 °C / 70 °C",
            "icono": ft.Icons.THERMOSTAT_ROUNDED,
            "color": AZUL,
            "fondo": AZUL_CLARO,
        },
        {
            "id": "historico",
            "titulo": "Historial del emplazamiento",
            "detalle": "Historial local · 30 años",
            "icono": ft.Icons.HISTORY_ROUNDED,
            "color": VERDE,
            "fondo": VERDE_CLARO,
        },
    ]
    carrusel_temperaturas = {
        "indice": next(
            (
                indice
                for indice, opcion in enumerate(condiciones_termicas)
                if opcion["id"] == modo_temperaturas_guardado
            ),
            0,
        ),
        "ocupado": False,
    }
    titulo_condicion_activa = ft.Text(
        "", size=15, weight=ft.FontWeight.BOLD, color=TEXTO,
    )
    detalle_condicion_activa = ft.Text(
        "", size=11, weight=ft.FontWeight.W_500, color="#475569",
    )
    titulo_condicion_previa = ft.Text(
        "", size=10, weight=ft.FontWeight.W_600, color=GRIS,
    )
    posicion_condicion = ft.Text(
        "", size=11, color=AZUL, weight=ft.FontWeight.BOLD,
    )
    capsula_posicion_condicion = CapsulaVidrio(
        padding=ft.Padding.symmetric(horizontal=10, vertical=7),
        border_radius=18,
        content=posicion_condicion,
        scale=1,
        opacity=1,
        animate_scale=ft.Animation(280, ft.AnimationCurve.EASE_OUT_CUBIC),
        animate_opacity=ft.Animation(180, ft.AnimationCurve.EASE_IN_OUT),
    )
    tarjeta_condicion_previa = ft.Container(
        height=89,
        left=8,
        right=12,
        top=9,
        padding=ft.Padding(left=12, right=8, top=6, bottom=4),
        border_radius=22,
        bgcolor="#DCE5ED",
        opacity=0.72,
        animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_IN_OUT),
        animate_offset=ft.Animation(260, ft.AnimationCurve.EASE_IN_OUT),
        offset=ft.Offset(0, 0),
        content=titulo_condicion_previa,
    )
    tarjeta_condicion_activa = ft.Container(
        height=90,
        left=0,
        right=8,
        padding=ft.Padding(left=13, right=12, top=10, bottom=9),
        border_radius=24,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#FFFFFFFF", "#F1F5F9", "#FAFCFE"],
        ),
        shadow=[
            ft.BoxShadow(
                blur_radius=12,
                spread_radius=0,
                offset=ft.Offset(0, 4),
                color="#241E293B",
            ),
            ft.BoxShadow(
                blur_radius=4,
                spread_radius=0,
                offset=ft.Offset(0, -1),
                color="#BFFFFFFF",
                blur_style=ft.BlurStyle.INNER,
            ),
        ],
        animate_opacity=ft.Animation(180, ft.AnimationCurve.EASE_IN_OUT),
        animate_offset=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
        animate_scale=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
        offset=ft.Offset(0, 0),
        scale=1,
        content=ft.Row(
            controls=[
                aplicar_vidrio_icono(ft.Container(
                    gradient=degradado_icono_translucido("#FFFFFF"),
                    width=32,
                    height=32,
                    border_radius=16,
                    bgcolor=FONDO_ICONO_TRANSLUCIDO,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(
                        ft.Icons.THERMOSTAT_ROUNDED,
                        size=18,
                        color=AZUL,
                    ),
                )),
                ft.Column(
                    controls=[titulo_condicion_activa, detalle_condicion_activa],
                    spacing=2,
                    expand=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                capsula_posicion_condicion,
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    def actualizar_vista_carrusel():
        indice = carrusel_temperaturas["indice"]
        opcion = condiciones_termicas[indice]
        opcion_previa = condiciones_termicas[(indice + 1) % len(condiciones_termicas)]
        titulo_condicion_activa.value = opcion["titulo"]
        historico = estado.get("historico_temperaturas")
        if opcion["id"] == "historico":
            fuente_coordenadas = historico if isinstance(historico, dict) else {}
            latitud_consulta = fuente_coordenadas.get("latitud_consulta", latitud)
            longitud_consulta = fuente_coordenadas.get("longitud_consulta", longitud)
            try:
                coordenadas_texto = (
                    f"Coord. {float(latitud_consulta):.5f}, "
                    f"{float(longitud_consulta):.5f}"
                )
            except (TypeError, ValueError):
                coordenadas_texto = "Coordenadas no disponibles"

            temperatura_min_aire = (
                historico.get("temperatura_min_aire_c")
                if isinstance(historico, dict)
                else None
            )
            temperatura_max_aire = (
                historico.get("temperatura_max_aire_c")
                if isinstance(historico, dict)
                else None
            )
            if temperatura_min_aire is not None and temperatura_max_aire is not None:
                detalle_condicion_activa.value = (
                    "Aire mín./máx.: "
                    f"{formato(temperatura_min_aire, 1)} / "
                    f"{formato(temperatura_max_aire, 1)} °C\n"
                    f"{coordenadas_texto}"
                )
            else:
                detalle_condicion_activa.value = (
                    f"{opcion['detalle']}\n{coordenadas_texto}"
                )
        else:
            detalle_condicion_activa.value = opcion["detalle"]
        titulo_condicion_previa.value = opcion_previa["titulo"]
        posicion_condicion.value = f"Opción {indice + 1} de {len(condiciones_termicas)}"
        icono_condicion = tarjeta_condicion_activa.content.controls[0].content
        icono_condicion.icon = opcion["icono"]
        icono_condicion.color = opcion["color"]
        tarjeta_condicion_activa.content.controls[0].bgcolor = FONDO_ICONO_TRANSLUCIDO
        for boton in (boton_condicion_arriba, boton_condicion_abajo):
            boton.disabled = carrusel_temperaturas["ocupado"]


    async def mover_condicion_temperatura(delta):
        if carrusel_temperaturas["ocupado"]:
            return
        indice_anterior = carrusel_temperaturas["indice"]
        indice_nuevo = (indice_anterior + delta) % len(condiciones_termicas)
        modo_anterior = estado.get("modo_temperaturas", "estandar")
        modo_nuevo = condiciones_termicas[indice_nuevo]["id"]
        if modo_nuevo == modo_anterior:
            return

        carrusel_temperaturas["ocupado"] = True
        capsula_posicion_condicion.scale = 0.9
        capsula_posicion_condicion.opacity = 0.4
        boton_condicion_arriba.disabled = True
        boton_condicion_abajo.disabled = True
        # Transición vertical de carrusel: sale la tarjeta activa y la de detrás
        # avanza ligeramente, sin girar ni inclinarse.
        tarjeta_condicion_activa.offset = ft.Offset(0, -0.20 * delta)
        tarjeta_condicion_activa.scale = 0.97
        tarjeta_condicion_activa.opacity = 0.18
        tarjeta_condicion_previa.offset = ft.Offset(0, -0.06 * delta)
        tarjeta_condicion_previa.opacity = 0.92
        selector_temperaturas.update()
        await asyncio.sleep(0.17)
        carrusel_temperaturas["indice"] = indice_nuevo
        actualizar_vista_carrusel()
        # Reubica la tarjeta ya transparente al lado de entrada y la anima
        # hacia el centro para que parezca que la siguiente sale de la pila.
        tarjeta_condicion_activa.animate_offset = None
        tarjeta_condicion_activa.offset = ft.Offset(0, 0.20 * delta)
        tarjeta_condicion_activa.opacity = 0.18
        selector_temperaturas.update()
        await asyncio.sleep(0.02)
        tarjeta_condicion_activa.animate_offset = ft.Animation(
            300, ft.AnimationCurve.EASE_IN_OUT
        )
        tarjeta_condicion_activa.offset = ft.Offset(0, 0)
        tarjeta_condicion_activa.scale = 1
        capsula_posicion_condicion.scale = 1
        capsula_posicion_condicion.opacity = 1
        tarjeta_condicion_activa.opacity = 1
        tarjeta_condicion_previa.offset = ft.Offset(0, 0)
        tarjeta_condicion_previa.opacity = 0.72
        selector_temperaturas.update()

        if modo_nuevo == "historico":
            if latitud is None or longitud is None:
                texto_estado.value = (
                    "No hay latitud y longitud válidas para consultar el historial."
                )
                texto_estado.color = ROJO
                carrusel_temperaturas["indice"] = indice_anterior
                carrusel_temperaturas["ocupado"] = False
                tarjeta_condicion_activa.opacity = 1
                actualizar_vista_carrusel()
                page.update()
                return

            detalle_condicion_activa.value = (
                "Consultando 30 años completos de temperaturas históricas…"
            )
            selector_temperaturas.update()

            try:
                historico = estado.get("historico_temperaturas")
                cache_valida = (
                    isinstance(historico, dict)
                    and all(
                        clave in historico
                        for clave in (
                            "temperatura_min_aire_c",
                            "temperatura_max_aire_c",
                            "anio_inicio",
                            "anio_fin",
                            "fecha_min_aire",
                            "fecha_max_aire",
                        )
                    )
                    and abs(float(historico.get("latitud_consulta")) - float(latitud)) < 0.00001
                    and abs(float(historico.get("longitud_consulta")) - float(longitud)) < 0.00001
                )
                if not cache_valida:
                    historico = await asyncio.to_thread(
                        consultar_extremos_temperatura,
                        latitud,
                        longitud,
                    )
                    historico["latitud_consulta"] = float(latitud)
                    historico["longitud_consulta"] = float(longitud)
                estado["historico_temperaturas"] = historico
                preferencias_temperatura["historico"] = historico
            except Exception as error:
                carrusel_temperaturas["indice"] = indice_anterior
                texto_estado.value = (
                    f"No se pudo cargar el historial. Se conserva el criterio anterior. {error}"
                )
                texto_estado.color = ROJO
                carrusel_temperaturas["ocupado"] = False
                tarjeta_condicion_activa.opacity = 1
                actualizar_vista_carrusel()
                page.update()
                return

        estado["modo_temperaturas"] = modo_nuevo
        preferencias_temperatura["modo"] = modo_nuevo
        tarjeta_condicion_activa.opacity = 1

        modulo_id_actual = estado.get("modulo_id")
        estrategia_actual = estado.get("estrategia")
        if modulo_id_actual:
            seleccionar_panel(
                modulo_id_actual,
                restaurando=True,
                refrescar=False,
            )
            if estrategia_actual:
                seleccionar_estrategia(
                    estrategia_actual,
                    refrescar=False,
                )

        carrusel_temperaturas["ocupado"] = False
        actualizar_vista_carrusel()
        page.update()


    async def subir_condicion(e):
        await mover_condicion_temperatura(-1)


    async def bajar_condicion(e):
        await mover_condicion_temperatura(1)


    def crear_flecha_carrusel(icono, accion, tooltip):
        return aplicar_vidrio_icono(ft.Container(
                   gradient=degradado_icono_translucido("#FFFFFF"),
            width=32,
            height=32,
            border_radius=16,
            alignment=ft.Alignment.CENTER,
            bgcolor=FONDO_ICONO_TRANSLUCIDO,
            shadow=ft.BoxShadow(
                blur_radius=10,
                spread_radius=1,
                offset=ft.Offset(0, 1),
                color="#100F172A",
            ),
            tooltip=tooltip,
            ink=True,
            ink_color="#332563EB",
            on_click=accion,
            content=ft.Icon(icono, size=21, color="#111827"),
        ))

    boton_condicion_arriba = crear_flecha_carrusel(
        ft.Icons.KEYBOARD_ARROW_UP_ROUNDED,
        subir_condicion,
        "Condición anterior",
    )
    boton_condicion_abajo = crear_flecha_carrusel(
        ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED,
        bajar_condicion,
        "Condición siguiente",
    )
    selector_temperaturas = ft.Row(
        expand=True,
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Stack(
                expand=True,
                height=102,
                controls=[
                    tarjeta_condicion_previa,
                    tarjeta_condicion_activa,
                ],
            ),
            ft.Column(
                controls=[boton_condicion_arriba, boton_condicion_abajo],
                spacing=5,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ],
    )


    def temperaturas_diseno_modulo(modulo):
        if (
            estado.get("modo_temperaturas") == "historico"
            and estado.get("historico_temperaturas")
        ):
            historico = estado["historico_temperaturas"]
            temperatura_min_c = float(historico["temperatura_min_aire_c"])
            temperatura_max_aire_c = float(historico["temperatura_max_aire_c"])
            nmot_c = float(modulo.get("nmot_c") or modulo.get("noct_c") or 45.0)
            # NMOT se define con T_amb=20 °C y G=800 W/m². Se conserva
            # esa irradiancia de referencia para estimar la temperatura de célula.
            subida_celda_c = (nmot_c - 20.0) * (800.0 / 800.0)
            temperatura_max_c = temperatura_max_aire_c + subida_celda_c
            return temperatura_min_c, temperatura_max_c

        return TEMPERATURA_MIN_MODULO_C, TEMPERATURA_MAX_MODULO_C


    bloque_opciones_temperatura = ft.Container(
        visible=True,
        expand=1,
        # Acabado blanco del resto de tarjetas y cabecera más compacta.
        padding=ft.Padding(left=12, right=12, top=10, bottom=12),
        border_radius=26,
        bgcolor=BLANCO,
        border=ft.Border.all(1, BORDE),
        content=ft.Column(
            controls=[
                ft.Text(
                    "Condición térmica de diseño",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO,
                    no_wrap=True,
                ),
                selector_temperaturas,
            ],
            spacing=5,
            tight=True,
        ),
    )

    actualizar_vista_carrusel()

    bloque_tejado_y_temperatura = ft.Row(
        visible=True,
        controls=[
            bloque_capacidad,
            bloque_opciones_temperatura,
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


    titulo_estrategia = ft.Text(
        "3 · Elige la estrategia",
        size=20,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
        no_wrap=True,
    )
    ayuda_estrategia = ft.Text(
        "Selecciona una opción.",
        size=13,
        color=GRIS,
        no_wrap=True,
    )
    opciones_estrategia = ft.Row(
        controls=[
            tarjeta_mayor,
            tarjeta_consumo,
        ],
        spacing=8,
        # En pantallas amplias se mantienen las dos cápsulas en la misma fila;
        # en una ventana estrecha el Row permite que bajen sin estirar el bloque.
        wrap=ancho_contenido_estimado < 760,
        alignment=ft.MainAxisAlignment.END,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    if estrategia_en_fila:
        contenido_estrategia = ft.Row(
            controls=[
                titulo_estrategia,
                ft.Container(width=160, content=ayuda_estrategia),
                ft.Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER_RIGHT,
                    content=opciones_estrategia,
                ),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
    else:
        contenido_estrategia = ft.Column(
            controls=[
                ft.Row(
                    controls=[titulo_estrategia, ayuda_estrategia],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    wrap=True,
                ),
                ft.Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER_RIGHT,
                    content=opciones_estrategia,
                ),
            ],
            spacing=10,
        )

    bloque_estrategias = ft.Container(
        # Una sola cápsula reúne el título, la indicación y las dos estrategias.
        visible=True,
        padding=ft.Padding(left=16, right=16, top=14, bottom=14),
        border_radius=24,
        bgcolor="#FFFFFF",
        border=ft.Border.all(1, "#E1E8F0"),
        content=contenido_estrategia,
    )


    # ==========================================================
    # 4 · INVERSOR EXACTO
    # ==============================================================

    # Dos alternativas en la misma fila, cada una con la mitad del ancho.
    # El paso 5 permanece debajo como bloque independiente.
    fila_inversores = ft.Row(
        key='inversores_en_fila', controls=[], spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )


    texto_rango_strings = ft.Text(
        "",
        size=16,
        weight=ft.FontWeight.BOLD,
        color=VERDE_OSCURO,
        selectable=True,
    )

    texto_configuracion_strings = ft.Text(
        "",
        size=12,
        color=VERDE_OSCURO,
        weight=ft.FontWeight.BOLD,
        selectable=True,
    )

    texto_corrientes_strings = ft.Text(
        "",
        size=12,
        color=TEXTO,
        selectable=True,
    )

    texto_tensiones_strings = ft.Text(
        '', key='tensiones_calculo_strings', size=12, color=TEXTO, selectable=True,
    )

    tarjeta_comprobacion_strings = ft.Container(
        visible=False,
        padding=16,
        border_radius=18,
        bgcolor="#DDF7FCF8",
        blur=ft.Blur(12, 12),
        border=ft.Border.all(1, "#BFFFFFFF"),
        content=ft.Column(
            controls=[
                ft.Text(
                    "Módulos por string compatibles",
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO,
                ),
                texto_rango_strings,
                texto_configuracion_strings,
                texto_corrientes_strings,
                # Valores reales devueltos por el motor de dimensionado;
                # no se repiten explicaciones generales dentro de la tarjeta.
                texto_tensiones_strings,
            ],
            spacing=8,
        ),
    )

    bloque_strings = ft.Container(
        key="paso5_strings",
        visible=False,
        padding=16,
        border_radius=22,
        bgcolor="#FFFFFF",
        border=ft.Border.all(1, "#E1E8F0"),
        content=ft.Column(
            spacing=8,
            controls=[
                ft.Text(
                    "5 · Comprueba los módulos conectados en serie",
                    size=19,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO,
                ),
                tarjeta_comprobacion_strings,
            ],
        ),
    )

    bloque_inversores = ft.Container(
        key="paso4_inversores",
        visible=False,
        padding=16,
        border_radius=22,
        bgcolor="#FFFFFF",
        border=ft.Border.all(1, "#E1E8F0"),

        content=ft.Column(

            controls=[

                ft.Text(
                    "4 · Elige el modelo exacto de inversor",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO,
                ),


                ft.Text(

                    (
                        "Potencia del generador y límites del inversor."
                    ),

                    size=12,

                    color=GRIS,
                ),


                fila_inversores,

            ],

            spacing=12,
        ),
    )

    # Los pasos 4 y 5 siguen el recorrido vertical del dimensionamiento.
    # Cada cápsula ocupa todo el ancho y su altura natural; sin expandir
    # verticalmente dentro del scroll ni igualar alturas con espacio vacío.
    fila_inversor_y_strings = ft.Column(
        key='pasos4_y5_en_filas',
        controls=[bloque_inversores, bloque_strings],
        spacing=14,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        tight=True,
    )


    # ==========================================================
    # TARJETA DE CANDIDATO DE INVERSOR
    # ==============================================================

    def crear_tarjeta_candidato(
        fabricante,
        evaluacion,
        elegido=False,
        potencia_fv_kwp=None,
        numero_paneles=0,
        margen_ampliado=False,
    ):

        if fabricante == "Huawei":

            color = AZUL

            fondo_icono = AZUL_CLARO

        else:

            color = NARANJA

            fondo_icono = NARANJA_CLARO


        if evaluacion is None:
            rango_gama = "3–4 kW" if fabricante == "Fronius" else "5–12 kW"
            return ft.Container(
                expand=True, padding=10, border_radius=20,
                bgcolor="#F8FAFC", border=ft.Border.all(1, BORDE),
                content=ft.Column([
                    ft.Text(fabricante, size=14, weight=ft.FontWeight.BOLD, color=TEXTO),
                    ft.Text(f"Sin configuración compatible en la gama {rango_gama}.",
                            size=12, color=ROJO),
                ], spacing=3, tight=True),
            )

        inversor = evaluacion[
            "inversor"
        ]


        relacion_dc_ac = evaluacion.get("relacion_dc_ac", 0.0)
        potencia_fv_kwp = evaluacion.get("potencia_fv_kwp", potencia_fv_kwp)
        numero_paneles = numero_paneles or (
            (evaluacion.get("configuracion_strings") or {}).get("paneles_totales", 0)
        )
        diferencia_pct = float(evaluacion.get("diferencia_potencia_pct") or 0.0)
        potencia_fv_max_kwp = (
            float(inversor.get("potencia_fv_max_wp") or 0.0) / 1000.0
        )
        etiqueta_potencia_fv = (
            "máximo FV de ficha"
            if inversor.get("limite_pv_tipo") == "maximo"
            else "FV recomendada máx. de ficha"
        )

        if evaluacion.get("estado") == "recomendado":
            estado_texto = (
                f"✓ Dentro del ±10 % · diferencia {formato(diferencia_pct, 1)} %"
            )
            estado_color = VERDE
        elif not evaluacion.get("potencia_generador_ok", True):
            estado_texto = (
                "⚠ Supera la potencia FV recomendada · "
                f"diferencia {formato(diferencia_pct, 1)} %"
            )
            estado_color = ROJO
        elif elegido and margen_ampliado:
            estado_texto = (
                f"✓ Margen ampliado al {formato(diferencia_pct, 1)} % · "
                "configuración compatible"
            )
            estado_color = VERDE
        elif relacion_dc_ac > 1.5:
            estado_texto = (
                f"Compatible · diferencia {formato(diferencia_pct, 1)} %; "
                "posible recorte en puntas"
            )
            estado_color = AMARILLO
        else:
            estado_texto = (
                f"Compatible · fuera del ±10 % "
                f"(diferencia {formato(diferencia_pct, 1)} %)"
            )
            estado_color = AMARILLO

        # Fila compacta: modelo y potencias primero; límites y motivo debajo.
        # Se conservan la evaluación técnica y la recomendación originales.
        def dato_inversor(etiqueta, valor):
            return ft.Column([
                ft.Text(etiqueta, size=11, color=GRIS),
                ft.Text(valor, size=14, weight=ft.FontWeight.BOLD, color=TEXTO),
            ], spacing=2, tight=True)

        return ft.Container(
            key=f"inversor_compacto_{fabricante.lower()}",
            expand=True, padding=10, border_radius=20,
            bgcolor="#F3FAF6" if elegido else BLANCO,
            border=ft.Border.all(2.4 if elegido else 1, VERDE_OSCURO if elegido else BORDE),
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.RADIO_BUTTON_CHECKED if elegido else ft.Icons.RADIO_BUTTON_UNCHECKED,
                            size=22, color=VERDE_OSCURO if elegido else GRIS),
                    ft.Column([
                        ft.Text(fabricante, size=11, color=GRIS),
                        ft.Text(inversor["modelo"], size=14, weight=ft.FontWeight.BOLD, color=TEXTO),
                    ], spacing=2, expand=True),
                    ft.Text("Recomendado" if elegido else "Alternativa", size=11,
                            weight=ft.FontWeight.BOLD, color=VERDE_OSCURO if elegido else GRIS),
                ], spacing=8),
                ft.Row([
                    dato_inversor("Potencia FV", f"{formato(potencia_fv_kwp, 2)} kWp"),
                    dato_inversor("Potencia AC", f"{formato(inversor['potencia_nominal_kw'], 1)} kW"),
                    dato_inversor("Relación FV/AC", f"{relacion_dc_ac:.2f}"),
                ], spacing=14, wrap=True),
                ft.Text(estado_texto, size=12, color=estado_color, weight=ft.FontWeight.BOLD),
                ft.Text(
                    f"{etiqueta_potencia_fv}: {formato(potencia_fv_max_kwp, 1)} kWp",
                    size=11, color=GRIS),
            ], spacing=6, tight=True),
        )


    # ==========================================================
    # ACTUALIZAR COMPARACIÓN DE INVERSORES
    # ==============================================================

    estado_animacion_inversor = {"version": 0}

    async def animar_cambio_inversor(version):
        await asyncio.sleep(0.035)
        for tarjeta in fila_inversores.controls:
            if version != estado_animacion_inversor["version"]:
                return
            tarjeta.opacity = 1
            tarjeta.offset = ft.Offset(0, 0)
            tarjeta.scale = 1
            try:
                tarjeta.update()
            except RuntimeError:
                return
            await asyncio.sleep(0.075)

    # Presenta las alternativas de inversor obtenidas para la configuración de paneles vigente.
    def actualizar_inversores(
        analisis,
        animar_entrada=False,
    ):

        candidato_huawei = analisis.get(
            "candidato_huawei"
        )

        candidato_fronius = analisis.get(
            "candidato_fronius"
        )

        potencia_fv_kwp = analisis.get("potencia_fv_kwp")
        numero_paneles = analisis.get("numero_paneles", 0)
        margen_ampliado = analisis.get("margen_ampliado", False)


        seleccionado = analisis.get(
            "seleccion"
        )


        fabricante_elegido = None


        if seleccionado:

            fabricante_elegido = (
                seleccionado[
                    "inversor"
                ][
                    "fabricante"
                ]
            )


        candidatos_visibles = [
            crear_tarjeta_candidato(
                "Huawei",
                candidato_huawei,
                elegido=fabricante_elegido == "Huawei",
                potencia_fv_kwp=potencia_fv_kwp,
                numero_paneles=numero_paneles,
                margen_ampliado=margen_ampliado,
            ),
            crear_tarjeta_candidato(
                "Fronius",
                candidato_fronius,
                elegido=fabricante_elegido == "Fronius",
                potencia_fv_kwp=potencia_fv_kwp,
                numero_paneles=numero_paneles,
                margen_ampliado=margen_ampliado,
            )
        ]
        if animar_entrada:
            for tarjeta in candidatos_visibles:
                tarjeta.opacity = 0
                tarjeta.offset = ft.Offset(0, 0.045)
                tarjeta.scale = 0.98
                tarjeta.animate_opacity = ft.Animation(
                    300, ft.AnimationCurve.EASE_OUT
                )
                tarjeta.animate_offset = ft.Animation(
                    360, ft.AnimationCurve.EASE_OUT_CUBIC
                )
                tarjeta.animate_scale = ft.Animation(
                    360, ft.AnimationCurve.EASE_OUT_BACK
                )
        fila_inversores.controls = candidatos_visibles


        if seleccionado:
            limites = seleccionado.get("limites_string") or {}
            configuracion = seleccionado.get("configuracion_strings") or {}
            if limites and configuracion:
                minimo_serie = int(limites["n_min_serie"])
                maximo_serie = int(limites["n_max_serie"])
                if minimo_serie <= maximo_serie:
                    texto_rango_strings.value = (
                        f"Entre {minimo_serie} y {maximo_serie} módulos en serie."
                    )
                else:
                    texto_rango_strings.value = (
                        "Con estas temperaturas no existe un intervalo de serie válido "
                        "para el rango MPPT y la tensión máxima del inversor."
                    )

                # Los límites de tensión ya incluyen la corrección por la
                # condición térmica elegida. Solo se presentan esos resultados.
                texto_tensiones_strings.value = (
                    f"Temperatura de célula: {formato(limites['temperatura_min_modulo_c'], 0)} / "
                    f"{formato(limites['temperatura_max_modulo_c'], 0)} °C\n"
                    f"Módulo · Voc en frío: {formato(limites['voc_frio_v'], 2)} V · "
                    f"Vmp frío / calor: {formato(limites['vmpp_frio_v'], 2)} / "
                    f"{formato(limites['vmpp_caliente_v'], 2)} V\n"
                    f"Inversor · rango MPPT de diseño: {formato(limites['mppt_min_diseno_v'], 0)}–"
                    f"{formato(limites['mppt_max_diseno_v'], 0)} V · "
                    f"Tensión máxima: {formato(limites['max_tension_entrada_v'], 0)} V"
                )

                tramos = [
                    f"{tramo['mppt']}: {tramo['numero_strings']} string(s) × "
                    f"{tramo['paneles_por_string']} módulos en serie"
                    for tramo in configuracion.get("mppts", [])
                    if tramo.get("activo")
                ]
                texto_configuracion_strings.value = (
                    "Configuración comprobada: " + "; ".join(tramos)
                    if tramos
                    else "No se ha encontrado una distribución de strings para este generador."
                )

                mppts_inversor = {
                    mppt.get("id"): mppt
                    for mppt in seleccionado["inversor"].get("mppts", [])
                }
                comprobaciones_corriente = []
                for tramo in configuracion.get("mppts", []):
                    if not tramo.get("activo"):
                        continue
                    mppt = mppts_inversor.get(tramo.get("mppt"), {})
                    corriente_mpp = float(tramo.get("corriente_mpp_total_a", 0) or 0)
                    corriente_isc = float(tramo.get("corriente_isc_total_a", 0) or 0)
                    max_corriente = float(mppt.get("corriente_max_a", 0) or 0)
                    max_isc = float(mppt.get("isc_max_a", 0) or 0)
                    comprobaciones_corriente.append(
                        f"{tramo.get('mppt')}: Imp {formato(corriente_mpp)} / "
                        f"{formato(max_corriente, 1)} A · 1,25 × Isc "
                        f"{formato(corriente_isc)} / {formato(max_isc, 1)} A"
                    )
                texto_corrientes_strings.value = (
                    "Corriente por MPPT (estimada / límite): "
                    + "; ".join(comprobaciones_corriente)
                    if comprobaciones_corriente
                    else "No hay strings activos para comprobar la corriente."
                )
                tarjeta_comprobacion_strings.visible = True
                bloque_strings.visible = True
            else:
                tarjeta_comprobacion_strings.visible = False
                bloque_strings.visible = False
                texto_corrientes_strings.value = ""


        else:
            tarjeta_comprobacion_strings.visible = False
            bloque_strings.visible = False
            texto_corrientes_strings.value = ""


        bloque_inversores.visible = True


    # ==========================================================
    # 4 · EXPLICACIÓN BREVE
    # ==============================================================

    titulo_explicacion = ft.Text(

        "",

        size=21,

        weight=ft.FontWeight.BOLD,

        color=TEXTO,
    )


    pasos_explicacion = ft.Column(
        controls=[],
        spacing=10,
    )


    resumen_explicacion = ft.Container()


    nota_explicacion = ft.Text(
        "",
        size=11,
        color=GRIS,
        selectable=True,
    )


    bloque_explicacion = ft.Container(

        visible=False,

        padding=22,

        bgcolor="#DDF7FCF8",

        blur=ft.Blur(14, 14),

        border_radius=22,

        border=ft.Border.all(
            1,
            "#BFFFFFFF",
        ),

        shadow=ft.BoxShadow(
            blur_radius=22,
            spread_radius=0,
            offset=ft.Offset(0, 7),
            color="#160F172A",
        ),

        content=ft.Column(

            controls=[

                ft.Text(

                    "6 · Potencia y producción de tu instalación",

                    size=12,

                    color=GRIS,
                ),


                titulo_explicacion,


                ft.Text(
                    "Con el panel elegido, el espacio disponible y la estrategia, se calcula cuántos módulos "
                    "se instalan, la potencia FV final y su producción anual. La producción PVGIS de referencia "
                    "para 4 kWp no es el resultado final de esta instalación.",
                    size=12,
                    color=GRIS,
                ),


                pasos_explicacion,


                resumen_explicacion,


                nota_explicacion,
            ],

            spacing=11,
        ),
    )


    # ==========================================================
    # MENSAJE DE ESTADO
    # ==============================================================

    texto_estado = ft.Text(

        "",

        size=10,

        color=GRIS,
    )


    # ==========================================================
    # ESTILO DE ESTRATEGIAS
    # ==============================================================

    def actualizar_estilos():

        estrategia = estado.get(
            "estrategia"
        )


        tarjeta_mayor.style = estilo_estrategia(estrategia == "mayor_potencia")

        mayor_seleccionada = estrategia == "mayor_potencia"
        tarjeta_mayor.rotate = 0
        tarjeta_mayor.offset = ft.Offset(0, 0)
        tarjeta_mayor.scale = 1
        icono_estado_mayor.visible = mayor_seleccionada
        icono_estado_mayor.color = VERDE
        indicador_mayor.bgcolor = "#FFFFFF"
        indicador_mayor.border = ft.Border.all(
            1.5 if mayor_seleccionada else 1,
            VERDE if mayor_seleccionada else "#CBD5E1",
        )


        tarjeta_consumo.style = estilo_estrategia(estrategia == "adecuar_consumo")

        consumo_seleccionado = estrategia == "adecuar_consumo"
        tarjeta_consumo.rotate = 0
        tarjeta_consumo.offset = ft.Offset(0, 0)
        tarjeta_consumo.scale = 1
        icono_estado_consumo.visible = consumo_seleccionado
        icono_estado_consumo.color = VERDE
        indicador_consumo.bgcolor = "#FFFFFF"
        indicador_consumo.border = ft.Border.all(
            1.5 if consumo_seleccionado else 1,
            VERDE if consumo_seleccionado else "#CBD5E1",
        )


    # ==========================================================
    # ACTUALIZAR CAPACIDAD
    # ==============================================================

    def actualizar_capacidad(
        calculos,
    ):

        capacidad = calculos[
            "capacidad_tejado"
        ]


        vertical = capacidad[
            "vertical"
        ]


        horizontal = capacidad[
            "horizontal"
        ]


        mejor = capacidad[
            "mejor"
        ]


        texto_vertical.value = (

            f"{vertical['columnas']} × "
            f"{vertical['filas']} = "
            f"{vertical['numero_paneles']}"
        )


        texto_horizontal.value = (

            f"{horizontal['columnas']} × "
            f"{horizontal['filas']} = "
            f"{horizontal['numero_paneles']}"
        )


        texto_maximo.value = str(

            mejor[
                "numero_paneles"
            ]
        )


        texto_orientacion.value = mejor["orientacion"]


        bloque_capacidad.visible = True


    def actualizar_resumen_fv(calculos, resultado=None):
        """Muestra la potencia y energía final de ambas estrategias."""
        if not calculos or calculos.get("error"):
            restablecer_resumen_fv()
            return

        modulo = estado.get("modulo") or {}
        potencia_modulo_w = float(modulo.get("potencia_w") or 0)
        produccion_panel = float(calculos.get("produccion_panel_kwh") or 0)
        if potencia_modulo_w <= 0 or produccion_panel <= 0:
            restablecer_resumen_fv()
            return

        estrategias = (
            (
                "Mayor potencia",
                calculos.get("estrategia_mayor_potencia") or {},
                "mayor_potencia",
            ),
            (
                "Cubrir consumo",
                calculos.get("estrategia_adecuar_consumo") or {},
                "adecuar_consumo",
            ),
        )
        lineas_potencia = []
        lineas_energia = []

        for nombre, estrategia_resultado, tipo in estrategias:
            numero_paneles = int(estrategia_resultado.get("numero_paneles") or 0)
            potencia_final_kwp = float(estrategia_resultado.get("potencia_kwp") or 0)
            produccion_final_kwh = float(
                estrategia_resultado.get("produccion_anual_kwh") or 0
            )

            if numero_paneles <= 0 or potencia_final_kwp <= 0:
                lineas_potencia.append(f"{nombre}: sin configuración compatible")
                lineas_energia.append(f"{nombre}: sin producción final")
                continue

            viable_tejado = bool(estrategia_resultado.get("viable_tejado", True))
            if tipo == "mayor_potencia":
                viable_electrica = bool(
                    estrategia_resultado.get("viable_inversor", True)
                )
            else:
                limites_temperatura = temperaturas_diseno_modulo(modulo)
                analisis_consumo = seleccionar_inversor(
                    modulo,
                    numero_paneles,
                    potencia_final_kwp,
                    temperatura_min_c=limites_temperatura[0],
                    temperatura_max_c=limites_temperatura[1],
                )
                viable_electrica = bool(analisis_consumo.get("seleccion"))

            avisos = []
            if not viable_tejado:
                avisos.append("no cabe en el tejado")
            if not viable_electrica:
                avisos.append("sin inversor compatible")
            aviso = f" · {', '.join(avisos)}" if avisos else ""

            lineas_potencia.append(
                f"{nombre}: {numero_paneles} × "
                f"{formato(potencia_modulo_w, 0)} Wp = "
                f"{formato(potencia_final_kwp, 2)} kWp{aviso}"
            )
            lineas_energia.append(
                f"{nombre}: {formato(produccion_final_kwh, 0)} kWh/año{aviso}"
            )

        texto_resumen_potencia_fv.value = "\n".join(lineas_potencia)
        texto_detalle_resumen_fv.value = (
            "Potencia instalada final = número de paneles × Wp del módulo ÷ 1.000."
        )
        texto_resumen_produccion_fv.value = "\n".join(lineas_energia)

        potencia_referencia = float(potencia_pvgis or 0)
        produccion_referencia = float(produccion_pvgis or 0)
        if potencia_referencia > 0 and produccion_referencia > 0:
            rendimiento_referencia = produccion_referencia / potencia_referencia
            texto_detalle_produccion_fv.value = (
                f"Base PVGIS: {formato(produccion_referencia, 0)} kWh/año ÷ "
                f"{formato(potencia_referencia, 2)} kWp = "
                f"{formato(rendimiento_referencia, 0)} kWh/kWp·año; "
                "se escala a la potencia final de cada estrategia."
            )
        else:
            texto_detalle_produccion_fv.value = (
                "Energía anual estimada por estrategia a partir del rendimiento "
                "PVGIS disponible."
            )


    # ==========================================================
    # EXPLICACIÓN DE LA ESTRATEGIA
    # ============================================================== 

    def crear_paso_interactivo(numero, titulo, resumen, detalle, icono):
        forma = ft.RoundedRectangleBorder(radius=16)
        return ft.Container(
            margin=ft.Margin.only(bottom=2),
            border_radius=16,
            bgcolor="#BFFFFFFF",
            blur=ft.Blur(12, 12),
            border=ft.Border.all(1, "#D9FFFFFF"),
            shadow=ft.BoxShadow(
                blur_radius=14,
                spread_radius=0,
                offset=ft.Offset(0, 4),
                color="#100F172A",
            ),
            content=ft.ExpansionTile(
                title=ft.Text(
                    f"Paso {numero} · {titulo}",
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO,
                ),
                subtitle=ft.Text(
                    resumen,
                    size=11,
                    color=GRIS,
                ),
                leading=aplicar_vidrio_icono(ft.Container(
                            gradient=degradado_icono_translucido("#FFFFFF"),
                    width=36,
                    height=36,
                    border_radius=18,
                    bgcolor=FONDO_ICONO_TRANSLUCIDO,
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(icono, size=18, color=VERDE),
                )),
                expanded=(numero == 1),
                maintain_state=True,
                dense=False,
                min_tile_height=68,
                tile_padding=ft.Padding.symmetric(horizontal=16, vertical=8),
                controls_padding=ft.Padding.only(
                    left=18,
                    right=18,
                    top=0,
                    bottom=14,
                ),
                expanded_cross_axis_alignment=ft.CrossAxisAlignment.STRETCH,
                collapsed_bgcolor="#BFFFFFFF",
                bgcolor="#DDF8FFFA",
                shape=forma,
                collapsed_shape=forma,
                controls=[
                    ft.Container(
                        padding=ft.Padding.all(16),
                        bgcolor="#BFFFFFFF",
                        blur=ft.Blur(8, 8),
                        border_radius=14,
                        border=ft.Border.all(1, "#CCFFFFFF"),
                        content=ft.Column(
                            spacing=9,
                            controls=[
                                ft.Text(
                                    "Fórmula aplicada",
                                    size=10,
                                    weight=ft.FontWeight.BOLD,
                                    color=VERDE,
                                ),
                                ft.Container(
                                    padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                                    border_radius=12,
                                    bgcolor="#2A16A34A",
                                    border=ft.Border.all(1, "#5516A34A"),
                                    content=ft.Text(
                                        resumen,
                                        size=12,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXTO,
                                        selectable=True,
                                    ),
                                ),
                                ft.Text(
                                    "Cómo se obtiene",
                                    size=10,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXTO,
                                ),
                                ft.Text(
                                    detalle,
                                    size=12,
                                    color=TEXTO,
                                    selectable=True,
                                ),
                            ],
                        ),
                    ),
                ],
            ),
        )

    def generar_explicacion(
        estrategia,
        resultado,
    ):

        calculos = estado[
            "calculos"
        ]


        modulo = estado[
            "modulo"
        ]

        potencia_panel_kwp = modulo["potencia_w"] / 1000
        rendimiento_pvgis = (
            produccion_pvgis / potencia_pvgis
            if potencia_pvgis > 0
            else 0
        )
        produccion_panel = calculos["produccion_panel_kwh"]
        max_paneles_tejado = calculos["max_paneles_tejado"]
        numero_paneles = resultado["numero_paneles"]
        potencia_final_kwp = resultado["potencia_kwp"]
        produccion_final = resultado["produccion_anual_kwh"]

        paso_pvgis = crear_paso_interactivo(
            1,
            "Rendimiento solar de referencia",
            (
                f"{formato(produccion_pvgis, 2)} kWh/año ÷ "
                f"{formato(potencia_pvgis, 2)} kWp = "
                f"{formato(rendimiento_pvgis, 4)} kWh/kWp·año"
            ),
            (
                f"En el paso 2, PVGIS calculó {formato(produccion_pvgis, 2)} "
                f"kWh/año para una potencia de referencia de "
                f"{formato(potencia_pvgis, 2)} kWp. Se divide la producción "
                f"entre esa potencia para obtener el rendimiento específico "
                f"del emplazamiento: {formato(rendimiento_pvgis, 4)} "
                "kWh por cada kWp instalado y año."
            ),
            ft.Icons.WB_SUNNY_OUTLINED,
        )

        paso_panel = crear_paso_interactivo(
            2,
            f"Módulo utilizado: {modulo['modelo']} · {formato(modulo['potencia_w'], 0)} Wp",
            (
                f"{formato(modulo['potencia_w'], 0)} Wp = "
                f"{formato(potencia_panel_kwp, 3)} kWp · "
                f"{formato(produccion_panel, 3)} kWh/año"
            ),
            (
                f"El módulo usado en este cálculo es "
                f"{modulo['fabricante']} {modulo.get('familia', '')} "
                f"{modulo['modelo']}, variante de "
                f"{formato(modulo['potencia_w'], 0)} Wp. Esa potencia se "
                f"divide entre 1.000 y equivale a "
                f"{formato(potencia_panel_kwp, 3)} kWp. La producción "
                f"estimada por módulo se obtiene multiplicando el "
                f"rendimiento PVGIS por la potencia del panel: "
                f"{formato(rendimiento_pvgis, 4)} × "
                f"{formato(potencia_panel_kwp, 3)} = "
                f"{formato(produccion_panel, 3)} kWh/año por panel."
            ),
            ft.Icons.SOLAR_POWER_OUTLINED,
        )

        if estrategia == "mayor_potencia":
            capacidad = calculos[
                "capacidad_tejado"
            ]
            mejor = capacidad[
                "mejor"
            ]
            inversor_compatible = resultado.get("inversor_maximo_compatible") or {}
            texto_inversor = (
                f" Inversor compatible: {inversor_compatible.get('fabricante', '')} "
                f"{inversor_compatible.get('modelo', '')}."
                if inversor_compatible
                else " No se encontró un inversor compatible con esta configuración."
            )

            tarjeta_comprobacion_strings.visible = False
            paso_dimensionado = crear_paso_interactivo(
                3,
                "Comprobar tejado e inversor",
                (
                    f"Caben {max_paneles_tejado} paneles; "
                    f"{numero_paneles} son compatibles con un inversor"
                ),
                (
                    f"La disposición {mejor['columnas']} × {mejor['filas']} "
                    f"permite colocar {max_paneles_tejado} paneles en el tejado. "
                    f"Al comprobar la compatibilidad eléctrica con un solo "
                    f"inversor, la configuración final de esta estrategia usa "
                    f"{numero_paneles} paneles.{texto_inversor}"
                ),
                ft.Icons.HOME_OUTLINED,
            )
        else:
            division = calculos[
                "division_paneles"
            ]
            cabe_en_tejado = bool(resultado.get("viable_tejado"))
            paso_dimensionado = crear_paso_interactivo(
                3,
                "Calcular paneles para el consumo",
                (
                    f"{formato(consumo_anual, 2)} ÷ "
                    f"{formato(produccion_panel, 3)} = "
                    f"{formato(division, 2)} → {numero_paneles} paneles"
                ),
                (
                    f"Se divide el consumo anual de {formato(consumo_anual, 2)} "
                    f"kWh entre los {formato(produccion_panel, 3)} kWh/año "
                    f"estimados por panel: {formato(division, 2)} paneles. "
                    f"Como no se pueden instalar fracciones, se redondea hacia "
                    f"arriba a {numero_paneles} paneles. El tejado admite "
                    f"{max_paneles_tejado}; "
                    f"{'la cantidad calculada cabe en la capacidad física' if cabe_en_tejado else 'la cantidad calculada supera la capacidad física'} "
                    "disponible. La comprobación eléctrica del inversor se realiza "
                    "antes de continuar. Esta estrategia iguala energías anuales; "
                    "no garantiza cubrir el consumo en cada hora."
                ),
                ft.Icons.CALCULATE_OUTLINED,
            )

        paso_potencia = crear_paso_interactivo(
            4,
            "Obtener la potencia final",
            (
                f"{numero_paneles} × "
                f"{formato(modulo['potencia_w'], 0)} Wp = "
                f"{formato(potencia_final_kwp, 2)} kWp"
            ),
            (
                f"Se multiplica el número de paneles de la estrategia "
                f"({numero_paneles}) por la potencia de cada módulo "
                f"({formato(modulo['potencia_w'], 0)} Wp) y se divide entre "
                f"1.000: {numero_paneles} × "
                f"{formato(modulo['potencia_w'], 0)} ÷ 1.000 = "
                f"{formato(potencia_final_kwp, 2)} kWp de potencia FV instalada."
            ),
            ft.Icons.BOLT,
        )

        paso_produccion = crear_paso_interactivo(
            5,
            "Estimar la producción de toda la instalación",
            (
                f"{numero_paneles} × {formato(produccion_panel, 3)} = "
                f"{formato(produccion_final, 3)} kWh/año"
            ),
            (
                f"Se multiplica la producción estimada por panel por el número "
                f"de módulos: {numero_paneles} × "
                f"{formato(produccion_panel, 3)} kWh/año = "
                f"{formato(produccion_final, 3)} kWh/año. Esta es la energía "
                "anual estimada para el conjunto de paneles."
            ),
            ft.Icons.SOLAR_POWER_OUTLINED,
        )

        titulo_explicacion.value = (
            "Estrategia de mayor potencia"
            if estrategia == "mayor_potencia"
            else "Estrategia para cubrir el consumo anual"
        )
        pasos_explicacion.controls = [
            paso_pvgis,
            paso_panel,
            paso_dimensionado,
            paso_potencia,
            paso_produccion,
        ]

        resumen_explicacion.content = ft.Row(
            controls=[
                dato_inicio(
                    "Paneles instalados",
                    str(numero_paneles),
                    ft.Icons.VIEW_LIST_OUTLINED,
                    VERDE,
                    VERDE_CLARO,
                ),
                dato_inicio(
                    "Potencia final",
                    f"{formato(potencia_final_kwp, 2)} kWp",
                    ft.Icons.BOLT,
                    AZUL,
                    AZUL_CLARO,
                ),
                dato_inicio(
                    "Producción estimada",
                    f"{formato(produccion_final, 0)} kWh/año",
                    ft.Icons.WB_SUNNY_OUTLINED,
                    NARANJA,
                    NARANJA_CLARO,
                ),
            ],
            spacing=8,
        )
        nota_explicacion.value = (
            "Estimación anual escalada desde el rendimiento PVGIS del paso 2. "
            "En el análisis horario de baterías se consulta PVGIS con la potencia "
            "final y se considera el límite del inversor."
        )

        bloque_explicacion.visible = True


    # ==========================================================
    # SELECCIONAR ESTRATEGIA
    # ==============================================================

    # Aplica la alternativa de dimensionado elegida y actualiza el resumen de la instalación.
    def seleccionar_estrategia(
        estrategia,
        refrescar=True,
    ):

        estrategia_anterior = estado.get("estrategia")
        inversor_anterior = estado.get("inversor")

        calculos = estado.get(
            "calculos"
        )


        if calculos is None:

            return

        # Una selección guardada puede dejar de caber al cambiar el módulo
        # o medir de nuevo el tejado. Valídala antes de guardar los resultados.
        if estrategia == "adecuar_consumo" and not calculos["estrategia_adecuar_consumo"]["viable_tejado"]:
            mayor = calculos["estrategia_mayor_potencia"]
            if mayor["viable_tejado"] and mayor.get("viable_inversor"):
                estrategia = "mayor_potencia"

        if estrategia == "mayor_potencia":

            resultado = calculos[
                "estrategia_mayor_potencia"
            ]

        else:

            resultado = calculos[
                "estrategia_adecuar_consumo"
            ]


        estado[
            "estrategia"
        ] = estrategia


        estado[
            "resultado"
        ] = resultado


        actualizar_resumen_fv(
            calculos,
            resultado,
        )


        actualizar_estilos()


        generar_explicacion(

            estrategia,

            resultado,
        )


        # ======================================================
        # GUARDAR ESTRATEGIA
        # ==============================================================

        anterior_configuracion = (dimensionado.get('estrategia'), dimensionado.get('numero_paneles'),
                                  dimensionado.get('modulo', {}).get('id'))
        dimensionado.update({

            "metodo_temperaturas_strings":
                estado.get("modo_temperaturas", "estandar"),

            "temperatura_min_modulo_c":
                temperaturas_diseno_modulo(estado["modulo"])[0],

            "temperatura_max_modulo_c":
                temperaturas_diseno_modulo(estado["modulo"])[1],

            "historico_temperaturas":
                estado.get("historico_temperaturas")
                if estado.get("modo_temperaturas") == "historico"
                else None,

            "modulo":
                estado[
                    "modulo"
                ].copy(),

            "estrategia":
                estrategia,

            "numero_paneles":
                resultado[
                    "numero_paneles"
                ],

            "potencia_kwp":
                resultado[
                    "potencia_kwp"
                ],

            "produccion_anual_kwh":
                resultado[
                    "produccion_anual_kwh"
                ],

            "cobertura_pct":
                resultado.get(
                    "equivalencia_anual_pct"
                ),

            "excedente_kwh":
                resultado.get(
                    "excedente_kwh"
                ),

            "deficit_kwh":
                resultado.get(
                    "deficit_kwh"
                ),

            "orientacion_panel":
                resultado.get(
                    "orientacion"
                ),

            "filas_paneles":
                resultado.get(
                    "filas"
                ),

            "columnas_paneles":
                resultado.get(
                    "columnas"
                ),

            "max_paneles_tejado":
                calculos[
                    "max_paneles_tejado"
                ],

            "produccion_por_panel_kwh":
                calculos[
                    "produccion_panel_kwh"
                ],
        })


        # ======================================================
        # COMPROBAR TEJADO
        # ==============================================================

        dimensionado['alternativas'] = {
            'mayor_potencia': calculos['estrategia_mayor_potencia'].copy(),
            'adecuar_consumo': calculos['estrategia_adecuar_consumo'].copy(),
        }
        nueva_configuracion = (dimensionado.get('estrategia'), dimensionado.get('numero_paneles'),
                               dimensionado.get('modulo', {}).get('id'))
        if nueva_configuracion != anterior_configuracion:
            datos.setdefault('bateria', {}).clear()
            datos.setdefault('balance_economico', {}).clear()

        if not resultado.get(
            "viable_tejado",
            True,
        ):

            bloque_inversores.visible = False
            bloque_strings.visible = False


            texto_estado.value = (

                f"Se necesitan "
                f"{resultado['numero_paneles']} paneles, "
                f"pero en el tejado solo caben "
                f"{calculos['max_paneles_tejado']}."
            )


            texto_estado.color = ROJO


            if refrescar:

                page.update()


            return


        # ======================================================
        # COMPARAR INVERSORES
        # ==============================================================

        analisis = seleccionar_inversor(

            modulo=
                estado[
                    "modulo"
                ],

            numero_paneles=
                resultado[
                    "numero_paneles"
                ],

            potencia_fv_kwp=
                resultado[
                    "potencia_kwp"
                ],

            temperatura_min_c=
                temperaturas_diseno_modulo(estado["modulo"])[0],

            temperatura_max_c=
                temperaturas_diseno_modulo(estado["modulo"])[1],
        )


        estado[
            "analisis_inversor"
        ] = analisis


        seleccionado = analisis.get(
            "seleccion"
        )


        def clave_modelo_inversor(seleccion):
            if not seleccion:
                return None
            inversor = seleccion.get("inversor", seleccion)
            return (
                inversor.get("fabricante"),
                inversor.get("modelo"),
                inversor.get("potencia_nominal_kw"),
            )

        clave_anterior = clave_modelo_inversor(inversor_anterior)
        clave_nueva = clave_modelo_inversor(seleccionado)
        animar_cambio = (
            refrescar
            and estrategia_anterior != estrategia
            and seleccionado is not None
            and clave_anterior != clave_nueva
        )


        actualizar_inversores(
            analisis,
            animar_entrada=animar_cambio,
        )


        # ======================================================
        # NO HAY INVERSOR
        # ==============================================================

        if seleccionado is None:

            texto_estado.visible = True

            estado[
                "inversor"
            ] = None


            dimensionado[
                "inversor"
            ] = None


            dimensionado[
                "inversor_valido"
            ] = False


            texto_estado.value = (

                "No se ha encontrado un modelo Huawei o Fronius compatible con "
                "los paneles, las temperaturas y la configuración eléctrica seleccionados."
            )


            texto_estado.color = ROJO


            if refrescar:

                page.update()


            return


        # ======================================================
        # GUARDAR INVERSOR
        # ==============================================================

        estado[
            "inversor"
        ] = seleccionado


        dimensionado[
            "inversor"
        ] = seleccionado[
            "inversor"
        ].copy()


        dimensionado[
            "inversor_valido"
        ] = seleccionado[
            "valido_electrico"
        ]


        dimensionado[
            "inversor_estado"
        ] = seleccionado[
            "estado"
        ]


        dimensionado[
            "strings"
        ] = seleccionado[
            "configuracion_strings"
        ]


        dimensionado[
            "limites_string"
        ] = seleccionado[
            "limites_string"
        ]


        dimensionado[
            "candidato_huawei"
        ] = (

            analisis[
                "candidato_huawei"
            ][
                "inversor"
            ].copy()

            if analisis.get(
                "candidato_huawei"
            )

            else None
        )


        dimensionado[
            "candidato_fronius"
        ] = (

            analisis[
                "candidato_fronius"
            ][
                "inversor"
            ].copy()

            if analisis.get(
                "candidato_fronius"
            )

            else None
        )


        # ======================================================
        # MENSAJE
        # ==============================================================

        # La cápsula ya comunica si la propuesta es compatible y qué margen
        # aplica; se oculta el mensaje duplicado que aparecía debajo.
        texto_estado.value = ""
        texto_estado.visible = False


        if refrescar:

            page.update()
            if animar_cambio:
                estado_animacion_inversor["version"] += 1
                page.run_task(
                    animar_cambio_inversor,
                    estado_animacion_inversor["version"],
                )


    # Toda la cápsula es pulsable. El indicador gira tanto si se pulsa el
    # círculo como cualquier otra zona de la opción.
    rotaciones_indicadores = {"mayor": 0.0, "consumo": 0.0}

    def seleccionar_estrategia_desde_capsula(e, clave, estrategia):
        rotaciones_indicadores[clave] += math.tau
        indicador = indicador_mayor if clave == "mayor" else indicador_consumo
        indicador.rotate = rotaciones_indicadores[clave]
        seleccionar_estrategia(estrategia)

    tarjeta_mayor.on_click = lambda e: seleccionar_estrategia_desde_capsula(
        e, "mayor", "mayor_potencia"
    )
    tarjeta_consumo.on_click = lambda e: seleccionar_estrategia_desde_capsula(
        e, "consumo", "adecuar_consumo"
    )


    # ==========================================================
    # FILA DE PANEL
    # ============================================================== 

    def crear_fila_panel(
        modulo,
    ):

        def dato_panel(etiqueta, valor, ancho, tamano=13):
            return ft.Column(
                controls=[
                    ft.Text(etiqueta, size=10, color=GRIS, max_lines=1),
                    ft.Text(
                        valor,
                        size=tamano,
                        weight=ft.FontWeight.BOLD,
                        color=TEXTO,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
                width=ancho,
                spacing=3,
                alignment=ft.MainAxisAlignment.CENTER,
            )

        seleccionado = (

            estado[
                "modulo_id"
            ]

            ==

            modulo[
                "id"
            ]
        )


        # La selección permanece visible en el marco y el anillo. En hover
        # solo cambia el tono del marco, para mantener quietas las columnas.
        grosor = 3 if seleccionado else 1.5
        color_base = VERDE if seleccionado else BORDE

        # Flet resuelve el hover en el cliente, incluso mientras el cambio
        # de módulo reconstruye la lista y congela las filas anteriores.
        fila = ft.OutlinedButton(
            key=f"panel_fv_{modulo['id']}",
            style=ft.ButtonStyle(
                bgcolor=FONDO_NORMAL, overlay_color=ft.Colors.TRANSPARENT,
                padding=ft.Padding.symmetric(horizontal=15, vertical=13),
                shape=ft.RoundedRectangleBorder(radius=18),
                animation_duration=180,
                side={
                    ft.ControlState.HOVERED: ft.BorderSide(grosor, "#087637" if seleccionado else "#69AA83"),
                    ft.ControlState.DEFAULT: ft.BorderSide(grosor, color_base),
                },
            ),
            on_click=lambda e: seleccionar_panel(modulo["id"]),

            content=ft.Row(

                controls=[

                    ft.Container(
                        width=20, height=20, border_radius=10,
                        border=ft.Border.all(4 if seleccionado else 1.6,
                                             VERDE if seleccionado else GRIS),
                    ),

                    ft.Column(

                        controls=[

                            ft.Text(

                                f"{modulo['fabricante']} · {modulo.get('familia', '')}",

                                size=10,

                                color=GRIS,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),


                            ft.Text(

                                modulo[
                                    "modelo"
                                ],

                                size=14,

                                weight=ft.FontWeight.BOLD,

                                color=TEXTO,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],

                        expand=True,

                        spacing=3,
                    ),


                    dato_panel("Potencia por panel", f"{modulo['potencia_w']} Wp", 110, 14),
                    dato_panel(
                        "Dimensiones · alto × ancho",
                        f"{formato(modulo['alto_m'], 3)} × {formato(modulo['ancho_m'], 3)} m",
                        180,
                    ),


                ],

                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )


        return fila


    # ==========================================================
    # RECONSTRUIR LISTA
    # ==============================================================

    def reconstruir_lista():

        lista_paneles.controls = [

            crear_fila_panel(
                modulo
            )

            for modulo
            in modulos
        ]


    # ==========================================================
    # SELECCIONAR PANEL
    # ==============================================================

    # Actualiza el módulo elegido y las opciones que dependen de sus dimensiones y características eléctricas.
    def seleccionar_panel(
        modulo_id,
        restaurando=False,
        refrescar=True,
    ):

        version_cascada = None
        version_animacion_capacidad = None

        modulo = next(

            (

                m

                for m
                in modulos

                if m[
                    "id"
                ]
                ==
                modulo_id
            ),

            None,
        )


        if modulo is None:

            return


        if factor_pvgis <= 0:

            restablecer_resumen_fv()

            texto_estado.value = (

                "No existen resultados válidos de PVGIS."
            )

            texto_estado.color = ROJO


            if refrescar:

                page.update()


            return


        if consumo_anual <= 0:

            restablecer_resumen_fv()

            texto_estado.value = (

                "No existe un consumo anual válido."
            )

            texto_estado.color = ROJO


            if refrescar:

                page.update()


            return


        estado[
            "modulo_id"
        ] = modulo_id


        estado[
            "modulo"
        ] = modulo


        # ======================================================
        # CAMBIO DE PANEL
        # ==============================================================

        if not restaurando:

            estado[
                "estrategia"
            ] = None

            estado[
                "resultado"
            ] = None

            estado[
                "inversor"
            ] = None

            estado[
                "analisis_inversor"
            ] = None


            bloque_inversores.visible = False

            bloque_strings.visible = False
            tarjeta_comprobacion_strings.visible = False

            bloque_explicacion.visible = False


            dimensionado.clear()


        # ======================================================
        # CALCULAR
        # ==============================================================

        calculos = calcular_estrategias_modulo(

            ancho_tejado=
                ancho_tejado,

            alto_tejado=
                alto_tejado,

            area_tejado=
                area_tejado,

            consumo_anual=
                consumo_anual,

            produccion_especifica=
                factor_pvgis,

            modulo=
                modulo,

            produccion_pvgis=
                produccion_pvgis,

            potencia_pvgis=
                potencia_pvgis,

            temperatura_min_c=
                temperaturas_diseno_modulo(modulo)[0],

            temperatura_max_c=
                temperaturas_diseno_modulo(modulo)[1],
        )


        estado[
            "calculos"
        ] = calculos


        if calculos.get(
            "error"
        ):

            restablecer_resumen_fv()

            texto_estado.value = (
                calculos[
                    "error"
                ]
            )

            texto_estado.color = ROJO


            if refrescar:

                page.update()


            return


        # ======================================================
        # PANEL SELECCIONADO
        # ==============================================================

        texto_panel.value = (

            f"{modulo['fabricante']} · "
            f"{modulo.get('familia', '')} · "
            f"{modulo['modelo']}"
        )


        texto_panel_datos.value = (

            f"Modelo exacto de ficha técnica · "
            f"{modulo['potencia_w']} Wp · "
            f"{modulo['alto_m']:.3f} × "
            f"{modulo['ancho_m']:.3f} m"
        )


        # ======================================================
        # A · CAPACIDAD
        # ==============================================================

        actualizar_capacidad(
            calculos
        )
        if not restaurando and refrescar:
            version_animacion_capacidad = preparar_animacion_capacidad()

        # Antes de escoger estrategia, se muestra el máximo físico que cabe
        # en el tejado para el módulo seleccionado. Al elegir estrategia,
        # seleccionar_estrategia reemplaza este valor por la propuesta real.
        actualizar_resumen_fv(calculos)

        bloque_tejado_y_temperatura.visible = True
        bloque_opciones_temperatura.visible = True


        # ======================================================
        # MAYOR POTENCIA
        # ==============================================================

        resultado_mayor = calculos[
            "estrategia_mayor_potencia"
        ]


        mayor_paneles.value = str(

            resultado_mayor[
                "numero_paneles"
            ]
        )


        # ======================================================
        # CUBRIR CONSUMO
        # ==============================================================

        resultado_consumo = calculos[
            "estrategia_adecuar_consumo"
        ]


        consumo_paneles.value = str(

            resultado_consumo[
                "numero_paneles"
            ]
        )


        # ======================================================
        # MOSTRAR ESTRATEGIAS
        # ==============================================================

        tarjeta_mayor.opacity = 1

        tarjeta_consumo.disabled = not resultado_consumo["viable_tejado"]
        tarjeta_consumo.opacity = 0.55 if tarjeta_consumo.disabled else 1

        bloque_estrategias.visible = True


        reconstruir_lista()


        actualizar_estilos()


        if not restaurando:

            texto_estado.value = (

                f"Panel {modulo['modelo']} seleccionado. "
                f"Ahora elige una estrategia."
            )

            texto_estado.color = VERDE

        # Si solo cabe la opción de mayor potencia, aplica su dimensionado
        # real (incluido el inversor), igual que al pulsar esa cápsula.
        if tarjeta_consumo.disabled and resultado_mayor["viable_tejado"] and resultado_mayor.get("viable_inversor"):
            seleccionar_estrategia("mayor_potencia", refrescar=False)
            ayuda_estrategia.value = (
                "Cubrir consumo no cabe."
            )
        else:
            ayuda_estrategia.value = "Selecciona una opción."

        if refrescar:

            if not restaurando:
                version_cascada = preparar_cascada_resumen()

            page.update()

            if version_cascada is not None:
                page.run_task(
                    mostrar_cascada_resumen,
                    version_cascada,
                )
            if version_animacion_capacidad is not None:
                page.run_task(
                    mostrar_animacion_capacidad,
                    version_animacion_capacidad,
                )


    # ==========================================================
    # LISTA INICIAL
    # ==============================================================

    reconstruir_lista()


    # ==========================================================
    # RESTAURAR ESTADO
    # ==============================================================

    if modulo_guardado_id:

        seleccionar_panel(

            modulo_guardado_id,

            restaurando=True,

            refrescar=False,
        )

        # La selección restaurada debe desplegar sus siguientes apartados
        # desde la primera renderización, igual que si el usuario la acabara
        # de seleccionar en esta sesión.
        if estado.get("calculos") is not None:
            bloque_capacidad.visible = True
            bloque_opciones_temperatura.visible = True
            bloque_tejado_y_temperatura.visible = True
            bloque_estrategias.visible = True


        if estrategia_guardada in (

            "mayor_potencia",

            "adecuar_consumo",
        ):

            seleccionar_estrategia(

                estrategia_guardada,

                refrescar=False,
            )


    # ==========================================================
    # CONTINUAR
    # ==============================================================

    # Entrega al siguiente paso la configuración elegida tras comprobar que puede utilizarse.
    def continuar(e):

        if estado.get(
            "modulo"
        ) is None:

            texto_estado.value = (

                "Selecciona primero un panel."
            )

            texto_estado.color = ROJO

            page.update()

            return


        if estado.get(
            "estrategia"
        ) is None:

            texto_estado.value = (

                "Selecciona una estrategia."
            )

            texto_estado.color = ROJO

            page.update()

            return


        resultado = estado.get(
            "resultado"
        )


        if (
            resultado is None

            or

            not resultado.get(
                "viable_tejado",
                True,
            )
        ):

            texto_estado.value = (

                "La configuración no es viable en el tejado."
            )

            texto_estado.color = ROJO

            page.update()

            return


        inversor = estado.get(
            "inversor"
        )


        if (
            inversor is None

            or

            not inversor.get(
                "valido_electrico"
            )
        ):

            texto_estado.value = (

                "No existe un inversor compatible."
            )

            texto_estado.color = ROJO

            page.update()

            return


        siguiente()


    # ==========================================================
    # BLOQUE DE SELECCIÓN DE PANEL
    # ==============================================================

    tarjeta_resumen_potencia = dato_inicio(
        "Potencia FV final por estrategia",
        texto_resumen_potencia_fv,
        ft.Icons.BOLT,
        VERDE,
        VERDE_CLARO,
        texto_detalle_resumen_fv,
        expand=False,
    )
    tarjeta_resumen_produccion = dato_inicio(
        "Energía generada final · estimación",
        texto_resumen_produccion_fv,
        ft.Icons.WB_SUNNY_OUTLINED,
        NARANJA,
        NARANJA_CLARO,
        texto_detalle_produccion_fv,
        expand=False,
    )
    estado_cascada_resumen = {"version": 0}

    def preparar_cascada_resumen():
        estado_cascada_resumen["version"] += 1
        for tarjeta_resumen in (
            tarjeta_resumen_potencia,
            tarjeta_resumen_produccion,
        ):
            tarjeta_resumen.opacity = 0
            tarjeta_resumen.offset = ft.Offset(0, 0.025)
        return estado_cascada_resumen["version"]

    async def mostrar_cascada_resumen(version):
        await asyncio.sleep(0.035)
        for tarjeta_resumen in (
            tarjeta_resumen_potencia,
            tarjeta_resumen_produccion,
        ):
            if version != estado_cascada_resumen["version"]:
                return
            tarjeta_resumen.opacity = 1
            tarjeta_resumen.offset = ft.Offset(0, 0)
            try:
                tarjeta_resumen.update()
            except RuntimeError:
                return
            await asyncio.sleep(0.13)

    bloque_lista_paneles = tarjeta(

        ft.Column(

            controls=[

                ft.Row(

                    controls=[

                        aplicar_vidrio_icono(ft.Container(
                            gradient=degradado_icono_translucido("#FFFFFF"),

                            width=40,
                            height=40,

                            border_radius=20,

                            bgcolor=FONDO_ICONO_TRANSLUCIDO,

                            alignment=ft.Alignment.CENTER,

                            content=ft.Icon(

                                ft.Icons.VIEW_LIST_OUTLINED,

                                color=VERDE,

                                size=21,
                            ),
                        )),


                        ft.Column(

                            controls=[

                                ft.Text(

                                    "1 · Selecciona el panel fotovoltaico",

                                    size=18,

                                    weight=ft.FontWeight.BOLD,

                                    color=TEXTO,
                                ),


                                ft.Text(

                                    (
                                        "El programa calculará cuántos "
                                        "paneles caben en el tejado."
                                    ),

                                    size=9,

                                    color=GRIS,
                                ),
                            ],

                            spacing=1,

                            expand=True,
                        ),
                    ],

                    spacing=9,
                ),


                ft.Row(
                    controls=[
                        ft.Container(
                            content=lista_paneles,
                            width=650,
                        ),
                        ft.Column(
                            controls=[
                                tarjeta_resumen_potencia,
                                tarjeta_resumen_produccion,
                            ],
                            expand=True,
                            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                            spacing=20,
                        ),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
            ],

            spacing=10,
        )
    )


    # ==========================================================
    # CONTENIDO CON SCROLL
    # ==============================================================

    contenido_scroll = ft.Column(

        controls=[

            ft.Row(
                controls=[
                    aplicar_vidrio_icono(ft.Container(
                        width=54, height=54, border_radius=27,
                        gradient=degradado_icono_translucido("#0D9488"), alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.SOLAR_POWER_OUTLINED, size=29, color="#E60D9488"),
                    )),
                    ft.Text("Dimensionado FV", size=25,
                            weight=ft.FontWeight.BOLD, color="#0D9488"),
                ],
                spacing=11,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),


            ft.Text(

                (
                    "Selecciona el panel, elige la estrategia "
                    "y el programa comparará inversores Huawei SUN2000-MAP0 y "
                    "Fronius Symo GEN24 Plus compatibles."
                ),

                size=11,

                color=GRIS,
            ),


            bloque_inicio,


            bloque_lista_paneles,


            bloque_tejado_y_temperatura,


            bloque_estrategias,


            fila_inversor_y_strings,


            texto_estado,


            # Espacio para que la barra inferior
            # no tape el contenido.

            ft.Container(
                height=115
            ),
        ],

        spacing=15,

        scroll=ft.ScrollMode.HIDDEN,

        expand=True,
    )


    # ==========================================================
    # IR ARRIBA
    # ==============================================================

    async def ir_arriba(e):

        await contenido_scroll.scroll_to(

            offset=0,

            duration=500,

            curve=ft.AnimationCurve.EASE_OUT,
        )


    # ==========================================================
    # BOTONES
    # ==============================================================

    boton_anterior = crear_boton_burbuja(

        texto="Anterior",

        icono=ft.Icons.ARROW_BACK_ROUNDED,

        accion=lambda e:
            anterior(),

        ancho=180,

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

        ancho=150,

        alto=50,

        color_texto=TEXTO,

        feedback_click_suave=True,

        sin_borde=True,

    )


    boton_continuar = crear_boton_burbuja(

        texto="Continuar",

        icono=ft.Icons.ARROW_FORWARD_ROUNDED,

        accion=continuar,

        ancho=190,

        alto=56,

        color_texto=VERDE,

        resaltado=True,

        feedback_click_suave=True,

        sin_borde=True,

    )


    # ==========================================================
    # BARRA FLOTANTE
    # ==============================================================

    barra_flotante = ft.Container(

        left=22,

        right=22,

        bottom=18,

        height=76,

        padding=ft.Padding(

            left=14,

            right=14,

            top=8,

            bottom=8,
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
                    expand=True
                ),


                boton_arriba,


                ft.Container(
                    width=10
                ),


                boton_continuar,
            ],

            vertical_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),
        ),
    )


    # ==========================================================
    # VISTA FINAL
    # ==============================================================

    async def animar_entrada_capsulas():
        # Espera a que Flet monte la vista y revela las tres cápsulas
        # superiores una detrás de otra.
        await asyncio.sleep(0.12)
        for capsula in (
            capsula_consumo,
            capsula_tejado,
            capsula_referencia,
        ):
            capsula.opacity = 1
            capsula.offset = ft.Offset(0, 0)
            try:
                capsula.update()
            except RuntimeError:
                return
            await asyncio.sleep(0.11)

    page.run_task(animar_entrada_capsulas)

    return ft.Container(
        expand=True,
        bgcolor="#F5F7FA",
        content=ft.Stack(
            controls=[
                ft.Container(
                    expand=True,
                    bgcolor="#F5F7FA",
                    content=contenido_scroll,
                ),
                barra_flotante,
            ],
            fit=ft.StackFit.EXPAND,
            expand=True,
        ),
    )
