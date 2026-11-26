# PANTALLA DE ANÁLISIS TÉRMICO
# Presenta las condiciones de temperatura y los resultados de corrección del módulo elegido.

import flet as ft
from ui.estilos import degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono

from api.open_meteo_client import (
    obtener_historico_meteorologico,
)

from core.analisis_termico import (
    analizar_modo_fijo,
    analizar_historico,
)


# ==============================================================
# COLORES
# ==============================================================

VERDE = "#16A34A"

VERDE_CLARO = "#ECFDF5"

AZUL = "#2563EB"

TEXTO = "#1F2937"

GRIS = "#6B7280"

ROJO = "#DC2626"

BLANCO = "#FFFFFF"


# ==============================================================
# PASO 4 - ANÁLISIS TÉRMICO
# ==============================================================

def mostrar_analisis_termico(
    page,
    datos,
    siguiente,
    anterior,
):

    # ==========================================================
    # UBICACIÓN
    # ==============================================================

    ubicacion = datos.get(
        "ubicacion",
        {},
    )

    latitud = ubicacion.get(
        "latitud"
    )

    longitud = ubicacion.get(
        "longitud"
    )


    # ==========================================================
    # PANEL SELECCIONADO EN PASO 3
    # ==============================================================

    dimensionado = datos.get(
        "dimensionado",
        {},
    )

    modulo = dimensionado.get(
        "modulo"
    )


    # ==========================================================
    # DATOS SOLARES
    # ==============================================================

    solar = datos.get(
        "solar",
        {},
    )

    inclinacion = solar.get(
        "inclinacion",
        30,
    )

    if inclinacion is None:

        inclinacion = 30


    # ==========================================================
    # AZIMUT
    # ==============================================================

    azimut = ubicacion.get(
        "azimut_tejado",
        0,
    )

    if azimut is None:

        azimut = 0


    # ==========================================================
    # TÍTULO
    # ==============================================================

    titulo = ft.Text(
        "Análisis térmico",
        size=30,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
    )


    subtitulo = ft.Text(
        (
            "Analiza cómo afecta la temperatura "
            "al comportamiento eléctrico del módulo."
        ),
        size=15,
        color=GRIS,
    )


    # ==========================================================
    # RESULTADO
    # ==============================================================

    titulo_resultado = ft.Text(
        "Selecciona un método",
        size=20,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
    )


    texto_resultado = ft.Text(
        (
            "Puedes utilizar una envolvente térmica "
            "estándar o analizar las condiciones "
            "meteorológicas históricas de la ubicación."
        ),
        size=14,
        color=GRIS,
        selectable=True,
    )


    # ==========================================================
    # TARJETA DE RESULTADOS
    # ==============================================================

    tarjeta_resultado = ft.Container(

        opacity=0,

        offset=ft.Offset(
            0,
            0.10,
        ),

        animate_opacity=ft.Animation(
            350,
            ft.AnimationCurve.EASE_OUT,
        ),

        animate_offset=ft.Animation(
            350,
            ft.AnimationCurve.EASE_OUT,
        ),

        padding=22,

        bgcolor=BLANCO,

        border_radius=18,

        border=ft.Border.all(
            1,
            "#D1FAE5",
        ),

        shadow=ft.BoxShadow(
            blur_radius=16,
            spread_radius=0,
            color="#12000000",
            offset=ft.Offset(
                0,
                3,
            ),
        ),

        content=ft.Column(
            [
                titulo_resultado,

                texto_resultado,
            ],

            spacing=12,
        ),
    )


    # ==========================================================
    # MOSTRAR TARJETA
    # ==============================================================

    def mostrar_tarjeta_resultado():

        tarjeta_resultado.opacity = 1

        tarjeta_resultado.offset = ft.Offset(
            0,
            0,
        )

        page.update()


    # ==========================================================
    # MOSTRAR ERROR
    # ==============================================================

    def mostrar_error(
        titulo_error,
        mensaje,
    ):

        titulo_resultado.value = (
            titulo_error
        )

        texto_resultado.value = (
            mensaje
        )

        texto_resultado.color = ROJO

        mostrar_tarjeta_resultado()


    # ==========================================================
    # MOSTRAR RESULTADOS
    # ==============================================================

    def mostrar_resultados(
        metodo,
        resultado,
    ):

        if resultado is None:

            mostrar_error(
                "No se pudieron obtener resultados",

                (
                    "Comprueba los datos de entrada "
                    "y la conexión con la API."
                ),
            )

            return


        # ======================================================
        # GUARDAR
        # ======================================================

        datos["analisis_termico"] = {

            "metodo":
                metodo,

            **resultado,
        }


        # ======================================================
        # DATOS AMBIENTALES
        # ======================================================

        if metodo == "dinamico":

            texto_ambiente = (

                "Temperatura ambiente histórica\n"

                f"Mínima: "
                f"{resultado['temperatura_ambiente_minima_c']:.1f} °C\n"

                f"Máxima: "
                f"{resultado['temperatura_ambiente_maxima_c']:.1f} °C\n\n"

            )

        else:

            texto_ambiente = ""


        # ======================================================
        # TÍTULO
        # ======================================================

        titulo_resultado.value = (
            "Resultados del análisis térmico"
        )


        # ======================================================
        # TEXTO
        # ======================================================

        texto_resultado.value = (

            texto_ambiente

            + "Temperatura de célula\n"

            f"Mínima: "
            f"{resultado['temperatura_minima_c']:.1f} °C\n"

            f"Máxima: "
            f"{resultado['temperatura_maxima_c']:.1f} °C\n\n"

            "Potencia máxima del módulo\n"

            f"Condición fría: "
            f"{resultado['pmax_frio_w']:.1f} W\n"

            f"Condición caliente: "
            f"{resultado['pmax_calor_w']:.1f} W\n\n"

            "Tensión de circuito abierto\n"

            f"Condición fría: "
            f"{resultado['voc_frio_v']:.2f} V\n"

            f"Condición caliente: "
            f"{resultado['voc_calor_v']:.2f} V\n\n"

            "Corriente de cortocircuito\n"

            f"Condición fría: "
            f"{resultado['isc_frio_a']:.2f} A\n"

            f"Condición caliente: "
            f"{resultado['isc_calor_a']:.2f} A"
        )


        texto_resultado.color = TEXTO

        mostrar_tarjeta_resultado()


    # ==========================================================
    # OPCIÓN ESTÁNDAR FIJO
    # ==============================================================

    def seleccionar_fijo(e):

        # ------------------------------------------------------
        # NECESITAMOS PANEL DEL PASO 3
        # ------------------------------------------------------

        if modulo is None:

            mostrar_error(
                "Panel no seleccionado",

                (
                    "Selecciona primero una configuración "
                    "fotovoltaica en el Paso 3."
                ),
            )

            return


        # ------------------------------------------------------
        # CALCULAR
        # ------------------------------------------------------

        resultado = analizar_modo_fijo(
            modulo
        )


        # ------------------------------------------------------
        # MOSTRAR
        # ------------------------------------------------------

        mostrar_resultados(
            "fijo",
            resultado,
        )


    # ==========================================================
    # OPCIÓN DINÁMICA
    # ==============================================================

    def seleccionar_dinamico(e):

        # ------------------------------------------------------
        # PANEL
        # ------------------------------------------------------

        if modulo is None:

            mostrar_error(
                "Panel no seleccionado",

                (
                    "Selecciona primero una configuración "
                    "fotovoltaica en el Paso 3."
                ),
            )

            return


        # ------------------------------------------------------
        # UBICACIÓN
        # ------------------------------------------------------

        if (
            latitud is None
            or longitud is None
        ):

            mostrar_error(
                "Ubicación no disponible",

                (
                    "Selecciona primero una ubicación "
                    "en el Paso 1."
                ),
            )

            return


        # ------------------------------------------------------
        # MENSAJE DE CARGA
        # ------------------------------------------------------

        titulo_resultado.value = (
            "Consultando histórico meteorológico..."
        )

        texto_resultado.value = (
            "Obteniendo temperatura ambiente "
            "e irradiancia histórica mediante Open-Meteo."
        )

        texto_resultado.color = GRIS

        mostrar_tarjeta_resultado()


        # ======================================================
        # HISTÓRICO DE 5 AÑOS
        # ======================================================

        historico = (
            obtener_historico_meteorologico(

                latitud=
                    latitud,

                longitud=
                    longitud,

                fecha_inicio=
                    "2021-01-01",

                fecha_fin=
                    "2025-12-31",

                inclinacion=
                    inclinacion,

                azimut=
                    azimut,
            )
        )


        # ======================================================
        # ANALIZAR
        # ======================================================

        resultado = analizar_historico(
            historico,
            modulo,
        )


        # ======================================================
        # MOSTRAR
        # ======================================================

        mostrar_resultados(
            "dinamico",
            resultado,
        )


    # ==========================================================
    # CREAR TARJETA DE OPCIÓN
    # ==============================================================

    def crear_opcion(
        icono,
        nombre,
        descripcion,
        detalle,
        accion,
    ):

        icono_control = ft.Icon(
            icono,
            size=30,
            color=VERDE,
        )


        tarjeta = ft.Container(

            expand=True,

            height=230,

            padding=22,

            bgcolor=BLANCO,

            border_radius=20,

            border=ft.Border.all(
                1,
                "#E5E7EB",
            ),

            shadow=ft.BoxShadow(
                blur_radius=15,
                spread_radius=0,
                color="#10000000",
                offset=ft.Offset(
                    0,
                    4,
                ),
            ),

            scale=1,

            animate=ft.Animation(
                180,
                ft.AnimationCurve.EASE_OUT,
            ),

            animate_scale=ft.Animation(
                180,
                ft.AnimationCurve.EASE_OUT,
            ),

            on_click=accion,

            content=ft.Column(
                [
                    # ------------------------------------------
                    # ICONO
                    # ------------------------------------------

                    aplicar_vidrio_icono(ft.Container(
                        gradient=degradado_icono_translucido("#FFFFFF"),

                        width=60,

                        height=60,

                        border_radius=30,

                        bgcolor=FONDO_ICONO_TRANSLUCIDO,

                        alignment=ft.Alignment.CENTER,

                        content=icono_control,
                    )),


                    # ------------------------------------------
                    # TÍTULO
                    # ------------------------------------------

                    ft.Text(
                        nombre,
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=TEXTO,
                    ),


                    # ------------------------------------------
                    # DESCRIPCIÓN
                    # ------------------------------------------

                    ft.Text(
                        descripcion,
                        size=13,
                        color=GRIS,
                    ),


                    ft.Container(
                        expand=True,
                    ),


                    # ------------------------------------------
                    # DETALLE
                    # ------------------------------------------

                    ft.Text(
                        detalle,
                        size=12,
                        weight=ft.FontWeight.W_600,
                        color=VERDE,
                    ),
                ],

                spacing=10,
            ),
        )


        # ======================================================
        # HOVER
        # ==============================================================

        def hover(e):

            if e.data == "true":

                tarjeta.scale = 1.02

                tarjeta.border = (
                    ft.Border.all(
                        1,
                        "#86EFAC",
                    )
                )

                tarjeta.shadow = (
                    ft.BoxShadow(
                        blur_radius=22,
                        spread_radius=1,
                        color="#2016A34A",
                        offset=ft.Offset(
                            0,
                            4,
                        ),
                    )
                )


            else:

                tarjeta.scale = 1

                tarjeta.border = (
                    ft.Border.all(
                        1,
                        "#E5E7EB",
                    )
                )

                tarjeta.shadow = (
                    ft.BoxShadow(
                        blur_radius=15,
                        spread_radius=0,
                        color="#10000000",
                        offset=ft.Offset(
                            0,
                            4,
                        ),
                    )
                )


            tarjeta.update()


        tarjeta.on_hover = hover

        return tarjeta


    # ==========================================================
    # OPCIÓN FIJA
    # ==============================================================

    opcion_fija = crear_opcion(

        ft.Icons.THERMOSTAT,

        "Estándar fijo",

        (
            "Utiliza una envolvente térmica fija "
            "para analizar el comportamiento "
            "del módulo."
        ),

        "-10 °C → 70 °C",

        seleccionar_fijo,
    )


    # ==========================================================
    # OPCIÓN DINÁMICA
    # ==============================================================

    opcion_dinamica = crear_opcion(

        ft.Icons.CLOUD_OUTLINED,

        "Dinámico local",

        (
            "Utiliza el histórico meteorológico "
            "de la ubicación elegida en el Paso 1."
        ),

        "Open-Meteo + NOCT",

        seleccionar_dinamico,
    )


    # ==========================================================
    # BOTONES
    # ==============================================================

    boton_anterior = ft.Button(

        "Anterior",

        icon=ft.Icons.ARROW_BACK,

        on_click=lambda e: anterior(),
    )


    boton_continuar = ft.Button(

        "Continuar",

        icon=ft.Icons.ARROW_FORWARD,

        on_click=lambda e: siguiente(),
    )


    # ==========================================================
    # VISTA FINAL
    # ==============================================================

    return ft.Column(
        [
            titulo,

            subtitulo,

            ft.Container(
                height=5,
            ),

            ft.Text(
                "Configuración de envolvente térmica",
                size=18,
                weight=ft.FontWeight.BOLD,
                color=TEXTO,
            ),

            ft.Row(
                [
                    opcion_fija,

                    opcion_dinamica,
                ],

                spacing=20,

                vertical_alignment=(
                    ft.CrossAxisAlignment.START
                ),
            ),

            tarjeta_resultado,

            ft.Row(
                [
                    boton_anterior,

                    boton_continuar,
                ],

                alignment=(
                    ft.MainAxisAlignment.SPACE_BETWEEN
                ),
            ),
        ],

        spacing=18,

        scroll=ft.ScrollMode.HIDDEN,

        expand=True,
    )
