# MENÚ PRINCIPAL Y PROGRESO
# Construye los accesos a los pasos y refleja cuál está activo, completado o bloqueado.
# Las acciones de navegación se reciben desde main.py.

import asyncio
import flet as ft
from ui.estilos import degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono
from ui.estilos import CapsulaVidrio


# ==============================================================
# COLORES
# ==============================================================

VERDE = "#16A34A"
VERDE_OSCURO = "#14532D"
VERDE_CLARO = "#ECFDF5"

TEXTO = "#0F172A"

GRIS = "#64748B"
GRIS_CLARO = "#9CA3AF"

BORDE = "#E2E8F0"

# El símbolo conserva el acento del apartado sobre un cristal neutro.
ACENTOS_MENU = {
    1: "#2563EB",
    2: "#C65D08",
    3: "#0D9488",
    4: "#7C3AED",
    5: "#16A34A",
}
# Tonos oscuros y discretos del símbolo: mantienen legible cada nombre.
COLORES_NOMBRES_MENU = {
    1: "#233F76",
    2: "#65432C",
    3: "#245653",
    4: "#4F3D70",
    5: "#2A583C",
}
FONDOS_ICONOS_MENU = {numero: FONDO_ICONO_TRANSLUCIDO for numero in ACENTOS_MENU}


# ==============================================================
# MENÚ LATERAL
# ==============================================================

def crear_menu_lateral(
    accion_ubicacion,
    accion_solar,
    accion_dimensionado,
    accion_baterias,
    accion_balance,
    paso_actual,
    max_paso_desbloqueado=1,
    paso_recien_desbloqueado=None,
    animacion_entrada=False,
    paso_origen_deslizamiento=None,
    mostrar_cabecera=True,
    compacto=False,
):

    pasos = [

        (
            1,
            "Ubicación",
            ft.Icons.LOCATION_ON_OUTLINED,
            accion_ubicacion,
        ),

        (
            2,
            "Datos solares y consumo",
            ft.Icons.WB_SUNNY_OUTLINED,
            accion_solar,
        ),

        (
            3,
            "Dimensionado FV",
            ft.Icons.SOLAR_POWER_OUTLINED,
            accion_dimensionado,
        ),

        (
            4,
            "Baterías",
            ft.Icons.BATTERY_CHARGING_FULL,
            accion_baterias,
        ),

        (
            5,
            "Balance económico",
            ft.Icons.EURO_SYMBOL,
            accion_balance,
        ),

    ]


    elementos_menu = []

    info_desbloqueo = None


    # ==========================================================
    # CABECERA
    # ==============================================================

    cabecera = ft.Row(

        controls=[

            aplicar_vidrio_icono(ft.Container(
                gradient=degradado_icono_translucido("#FFFFFF"),

                width=50,
                height=50,

                border_radius=25,

                bgcolor=FONDO_ICONO_TRANSLUCIDO,

                alignment=ft.Alignment.CENTER,

                content=ft.Icon(

                    ft.Icons.SOLAR_POWER,

                    size=27,

                    color=VERDE,
                ),
            )),

            ft.Column(

                controls=[

                    ft.Text(

                        "Autoconsumo FV",

                        size=18,

                        weight=ft.FontWeight.BOLD,

                        color=TEXTO,
                    ),

                    ft.Text(

                        "Asistente inteligente",

                        size=11,

                        color=GRIS,
                    ),
                ],

                spacing=1,
            ),
        ],

        spacing=10,
    )


    # ==========================================================
    # PROGRESO HORIZONTAL
    # ============================================================== 

    controles_progreso = []
    indicadores_progreso = []
    iconos_capsulas = []


    for numero, _, icono_paso, _ in pasos:

        acento_icono = ACENTOS_MENU[numero]
        fondo_acento = FONDOS_ICONOS_MENU[numero]

        bloqueado = (
            numero
            >
            max_paso_desbloqueado
        )


        activo = (
            numero
            ==
            paso_actual
        )


        completado = (
            numero
            <
            max_paso_desbloqueado
        )


        if activo:

            fondo = "#FFFFFF"

            color_numero = VERDE_OSCURO



        elif completado:

            fondo = VERDE_CLARO

            color_numero = VERDE_OSCURO



        elif bloqueado:

            fondo = "#F8FAFC"

            color_numero = GRIS_CLARO



        else:

            fondo = "#FFFFFF"

            color_numero = TEXTO



        circulo = ft.Container(

            width=(30 if compacto else 32)
            if activo
            else (26 if compacto else 28),

            height=(30 if compacto else 32)
            if activo
            else (26 if compacto else 28),

            border_radius=18,

            bgcolor=fondo,

            border=ft.Border.all(2, VERDE if activo else "#86D9A6" if completado else "#E2E8F0"),
            shadow=ft.BoxShadow(
                blur_radius=16,
                spread_radius=0,
                color="#2516A34A" if activo else "#1416A34A" if completado else "#100F172A",
                offset=ft.Offset(0, 0),
            ),

            scale=1.0 if activo else 0.94,

            animate=ft.Animation(
                240,
                ft.AnimationCurve.EASE_OUT,
            ),

            animate_scale=ft.Animation(
                240,
                ft.AnimationCurve.EASE_OUT,
            ),

            alignment=ft.Alignment.CENTER,

            content=ft.Text(

                str(
                    numero
                ),

                size=11,

                weight=ft.FontWeight.BOLD,

                color=color_numero,
            ),
        )


        if numero == 1:

            accion = accion_ubicacion

        elif numero == 2:

            accion = accion_solar

        elif numero == 3:

            accion = accion_dimensionado

        elif numero == 4:

            accion = accion_baterias

        else:

            accion = accion_balance


        if not bloqueado:

            circulo.on_click = accion


        animar_entrada_icono = (
            paso_origen_deslizamiento is not None
            and paso_origen_deslizamiento != paso_actual
            and numero == paso_actual
            and not bloqueado
        )
        color_icono = (
            GRIS_CLARO
            if bloqueado
            else GRIS
            if animar_entrada_icono
            else acento_icono
            if activo or completado
            else GRIS
        )
        fondo_icono = (
            "#F1F5F9"
            if bloqueado
            else "#F8FAFC"
            if animar_entrada_icono
            else fondo_acento
            if activo or completado
            else "#F8FAFC"
        )
        icono_superior = aplicar_vidrio_icono(ft.Container(
            width=20 if compacto else 22,
            height=20 if compacto else 22,
            border_radius=11,
            bgcolor=FONDO_ICONO_TRANSLUCIDO,
            gradient=degradado_icono_translucido(GRIS if bloqueado else acento_icono),
            shadow=ft.BoxShadow(
                blur_radius=14,
                spread_radius=0,
                color="#100F172A",
                offset=ft.Offset(0, 0),
            ),
            alignment=ft.Alignment.CENTER,
            scale=1.0 if activo else 0.88,
            opacity=0.48 if bloqueado else 1.0,
            animate=ft.Animation(
                240,
                ft.AnimationCurve.EASE_OUT,
            ),
            animate_scale=ft.Animation(
                240,
                ft.AnimationCurve.EASE_OUT,
            ),
            animate_opacity=ft.Animation(
                200,
                ft.AnimationCurve.EASE_IN_OUT,
            ),
            content=ft.Icon(
                icono_paso,
                size=15,
                color=color_icono,
                shadows=None,
            ),
        ))
        indicador = ft.Column(
            controls=[icono_superior, circulo],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            tight=True,
        )
        indicadores_progreso.append((icono_superior, circulo))

        controles_progreso.append(
            ft.Container(
                width=32,
                alignment=ft.Alignment.CENTER,
                content=indicador,
            )
        )


        if numero < 5:

            linea = ft.Container(

                expand=True,

                height=2,

                bgcolor=(

                    VERDE

                    if numero
                    <
                    max_paso_desbloqueado

                    else "#CBD5E1"
                ),
            )


            controles_progreso.append(
                linea
            )


    progreso = ft.Container(

        padding=ft.Padding(
            left=5,
            right=5,
            top=6 if compacto else 9,
            bottom=6 if compacto else 9,
        ),

        content=ft.Row(

            controls=
                controles_progreso,

            spacing=3,

            vertical_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),
        ),
    )


    # ==========================================================
    # CREAR OPCIÓN
    # ==============================================================

    def crear_opcion(
        numero,
        texto,
        icono,
        accion,
    ):

        nonlocal info_desbloqueo

        acento_icono = ACENTOS_MENU[numero]
        fondo_acento = FONDOS_ICONOS_MENU[numero]


        bloqueado = (
            numero
            >
            max_paso_desbloqueado
        )


        activo = (
            numero
            ==
            paso_actual
        )


        completado = (

            numero
            <
            max_paso_desbloqueado
        )


        recien = (

            numero
            ==
            paso_recien_desbloqueado
        )


        animar_icono_capsula = (
            paso_origen_deslizamiento is not None
            and paso_origen_deslizamiento != paso_actual
            and numero == paso_actual
            and not bloqueado
        )
        color_icono_principal = (
            GRIS_CLARO if bloqueado else
            GRIS if animar_icono_capsula else
            acento_icono if activo or completado else
            GRIS
        )
        icono_principal = ft.Icon(
            icono,
            size=19 if compacto else 21,
            scale=1,
            opacity=1,
            animate_scale=ft.Animation(260, ft.AnimationCurve.EASE_OUT_BACK),
            animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            color=color_icono_principal,
            shadows=None,
        )
        fondo_icono_principal = (
            "#F1F5F9" if bloqueado else
            "#F8FAFC" if animar_icono_capsula else
            fondo_acento if activo or completado else
            "#F8FAFC"
        )
        fondo_capsula_icono = aplicar_vidrio_icono(ft.Container(
            width=34 if compacto else 36,
            height=34 if compacto else 36,
            border_radius=999,
            bgcolor=FONDO_ICONO_TRANSLUCIDO,
            gradient=degradado_icono_translucido(GRIS if bloqueado else acento_icono),
            border=None,
            shadow=ft.BoxShadow(
                blur_radius=17,
                spread_radius=0,
                color="#100F172A",
                offset=ft.Offset(0, 0),
            ),
            alignment=ft.Alignment.CENTER,
            scale=1,
            animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(260, ft.AnimationCurve.EASE_OUT_BACK),
            content=icono_principal,
        ))


        texto_control = ft.Text(

            texto,

            size=14 if compacto else 15,

            color=(

                "#374151"

                if bloqueado

                else COLORES_NOMBRES_MENU[numero]
            ),

            weight=(

                ft.FontWeight.BOLD

                if activo

                else ft.FontWeight.W_600
            ),
            scale=1,
            animate_scale=ft.Animation(260, ft.AnimationCurve.EASE_OUT_BACK),
            animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        )

        if numero == 2:
            texto_control.value = 'Datos solares y'
        subrayado = ft.Container(
            width=((105 if compacto else 113) if numero == 2 else min(140, len(texto_control.value) * (8 if compacto else 8.5))) if activo else 0,
            height=2, border_radius=2,
            bgcolor=ACENTOS_MENU[numero],
            animate=ft.Animation(350, ft.AnimationCurve.EASE_OUT_CUBIC),
        )
        nombre_con_subrayado = ft.Column(
            controls=[texto_control, subrayado], expand=True, spacing=2,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.START,
        )
        subrayado_consumo = None
        if numero == 2:
            subrayado_consumo = ft.Container(
                width=67 if activo else 0, height=2, border_radius=2,
                bgcolor=ACENTOS_MENU[numero],
                animate=ft.Animation(350, ft.AnimationCurve.EASE_OUT_CUBIC),
            )
            nombre_con_subrayado.controls.extend([
                ft.Text('consumo', size=14 if compacto else 15,
                        color=texto_control.color, weight=texto_control.weight),
                subrayado_consumo,
            ])
            nombre_con_subrayado.spacing = 0


        if bloqueado:

            icono_estado = ft.Icon(

                ft.Icons.LOCK_OUTLINE,

                size=17,

                color=GRIS_CLARO,
            )


        elif recien:

            icono_estado = ft.Icon(

                ft.Icons.LOCK_OUTLINE,

                size=17,

                color=GRIS_CLARO,
            )


        elif activo:

            icono_estado = ft.Icon(

                ft.Icons.RADIO_BUTTON_CHECKED,

                size=17,

                color=VERDE,
            )


        elif completado:

            icono_estado = ft.Icon(

                ft.Icons.CHECK_CIRCLE_OUTLINE,

                size=17,

                color=VERDE,
            )


        else:

            icono_estado = ft.Icon(

                ft.Icons.LOCK_OPEN_OUTLINED,

                size=17,

                color=VERDE,
            )

        if activo or completado:
            icono_estado.shadows = None


        def degradado_opcion(elevada=False):
            # El realce activo lo dibuja opcion_deslizante, sin una segunda
            # cápsula por fila.
            return None

        def sombra_capsula_menu(elevada=False):
            return ft.BoxShadow(
                blur_radius=22 if elevada else 17,
                spread_radius=0,
                color="#30334455" if elevada else "#24334455",
                offset=ft.Offset(0, 7 if elevada else 5),
            )


        estado = aplicar_vidrio_icono(ft.Container(
                     gradient=degradado_icono_translucido("#FFFFFF"),

            width=32 if compacto else 36,
            height=32 if compacto else 36,

            border_radius=18,

            alignment=ft.Alignment.CENTER,

            bgcolor=(

                FONDO_ICONO_TRANSLUCIDO
            ),

            border=None,
            shadow=ft.BoxShadow(
                blur_radius=15,
                spread_radius=0,
                color="#100F172A",
                offset=ft.Offset(0, 0),
            ),

            rotate=0,

            animate=ft.Animation(
                180,
                ft.AnimationCurve.EASE_OUT,
            ),

            content=icono_estado,

            animate_scale=ft.Animation(

                130,

                ft.AnimationCurve.EASE_IN_OUT,
            ),
        ))
        iconos_capsulas.append(
            (fondo_capsula_icono, icono_principal, texto_control, estado, icono_estado, subrayado, subrayado_consumo)
        )


        capsula = CapsulaVidrio(
            conservar_borde=True,
            tinte=GRIS_CLARO if bloqueado else acento_icono,

            width=250,
            height=52 if compacto else 58,

            padding=ft.Padding(
                left=15,
                right=9,
                top=0,
                bottom=0,
            ),

            # La selección la dibuja un único contorno móvil por encima del
            # vidrio. Las filas conservan su geometría durante el recorrido.
            bgcolor="transparent" if activo else "#F8FAFC",

            gradient=None,

            blur=None,

            border=ft.Border.all(1.5, "#00000000"),

            border_radius=26 if compacto else 29,

            shadow=None if activo else sombra_capsula_menu(),

            opacity=(

                0

                if animacion_entrada

                else 1
            ),

            scale=(

                0.96

                if animacion_entrada

                else 1
            ),

            offset=(

                ft.Offset(
                    0,
                    -0.05,
                )

                if animacion_entrada

                else ft.Offset(
                    0,
                    0,
                )
            ),

            animate=ft.Animation(
                180,
                ft.AnimationCurve.EASE_OUT,
            ),

            animate_scale=ft.Animation(
                135,
                ft.AnimationCurve.EASE_IN_OUT,
            ),

            animate_offset=ft.Animation(
                135,
                ft.AnimationCurve.EASE_IN_OUT,
            ),

            animate_opacity=ft.Animation(
                210,
                ft.AnimationCurve.EASE_OUT,
            ),

            content=ft.Row(

                controls=[

                    fondo_capsula_icono,

                    nombre_con_subrayado,

                    estado,
                ],

                spacing=10,

                vertical_alignment=(
                    ft.CrossAxisAlignment.CENTER
                ),
            ),
        )


        # ======================================================
        # HOVER
        # ==============================================================

        def hover(e):
            expandida = e.data is True or e.data == "true"
            capsula.scale = 1.055 if expandida else 1
            # El contorno del paso activo está en otra capa del Stack.
            if activo:
                opcion_deslizante.scale = 1.055 if expandida else 1
                opcion_deslizante.update()
            capsula.update()


        capsula.on_hover = hover


        # ======================================================
        # CLICK
        # ============================================================== 

        click_en_curso = False

        def actualizar_si_montado(*controles):
            for control in controles:
                try:
                    control.update()
                except RuntimeError as error:
                    if "Control must be added to the page first" in str(error):
                        return False
                    raise
            return True

        async def click(e):
            nonlocal click_en_curso

            if bloqueado or click_en_curso:
                return

            if activo:
                if accion:
                    accion(e)
                return

            click_en_curso = True
            try:
                # Hundimiento corto al pulsar.
                capsula.scale = 0.94
                capsula.offset = ft.Offset(0, 0.006)
                capsula.bgcolor = "#F1F4F7"
                capsula.shadow = sombra_capsula_menu()
                estado.scale = 0.94
                if not actualizar_si_montado(capsula, estado):
                    return

                await asyncio.sleep(0.055)

                # Rebote suave con un pequeño realce verde.
                capsula.scale = 1.055
                capsula.offset = ft.Offset(0, -0.004)
                capsula.bgcolor = "#FFFFFF"
                capsula.shadow = sombra_capsula_menu(elevada=True)
                estado.scale = 1.06
                if not actualizar_si_montado(capsula, estado):
                    return

                await asyncio.sleep(0.075)

                capsula.scale = 1
                capsula.offset = ft.Offset(0, 0)
                capsula.bgcolor = "transparent" if activo else "#F8FAFC"
                capsula.shadow = None if activo else sombra_capsula_menu()
                estado.scale = 1
                if not actualizar_si_montado(capsula, estado):
                    return

                if accion:
                    accion(e)
            finally:
                click_en_curso = False


        capsula.on_click = click


        if recien:

            info_desbloqueo = {

                "capsula":
                    capsula,

                "estado":
                    estado,

                "icono":
                    icono_estado,

                "activo":
                    activo,

                "capsula_bgcolor":
                    capsula.bgcolor,

                "capsula_border":
                    capsula.border,

                "capsula_shadow":
                    capsula.shadow,
            }


        elementos_menu.append(
            capsula
        )


        return capsula


    # ==========================================================
    # OPCIONES
    # ==============================================================

    opciones = [

        crear_opcion(

            numero,

            texto,

            icono,

            accion,
        )

        for (
            numero,
            texto,
            icono,
            accion,
        )
        in pasos
    ]

    # Solo se desplaza el contorno. Debe quedar sobre las cápsulas: por debajo,
    # el vidrio lo oculta y la selección parece saltar al reconstruir el menú.
    alto_opcion = 52 if compacto else 58
    separacion_opciones = 7 if compacto else 10
    distancia_opciones = alto_opcion + separacion_opciones
    posiciones_opciones = [
        ft.Container(
            content=opcion,
            width=250,
            height=alto_opcion,
            top=indice * distancia_opciones,
        )
        for indice, opcion in enumerate(opciones)
    ]
    top_seleccion = (paso_actual - 1) * distancia_opciones
    grosor_deslizador = alto_opcion
    ajuste_centrado_deslizador = (grosor_deslizador - alto_opcion) / 2
    opcion_deslizante = ft.Container(
        width=250,
        height=grosor_deslizador,
        top=top_seleccion - ajuste_centrado_deslizador,
        border_radius=26 if compacto else 29,
        bgcolor="#00000000",
        gradient=None,
        blur=None,
        border=ft.Border.all(1.5, "#AFC0D3"),
        # Sin halo ni sombra alrededor del selector: mantiene el contraste
        # mediante el fondo y el borde, sin velar el texto de la cápsula.
        shadow=None,
        ignore_interactions=True,
        # Deja el tween configurado desde que el control se monta; añadirlo
        # justo al cambiar `top` puede hacer que el primer movimiento sea
        # instantáneo en algunos renders de Flet.
        animate_position=ft.Animation(
            420,
            ft.AnimationCurve.EASE_IN_OUT,
        ),
        opacity=0 if animacion_entrada else 1,
        scale=0.96 if animacion_entrada else 1,
        offset=ft.Offset(0, -0.05 if animacion_entrada else 0),
        animate_opacity=ft.Animation(210, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
    )
    if paso_origen_deslizamiento in range(1, len(opciones) + 1):
        if paso_origen_deslizamiento != paso_actual:
            opcion_deslizante.top = (
                paso_origen_deslizamiento - 1
            ) * distancia_opciones - ajuste_centrado_deslizador
            opcion_deslizante.animate_position = ft.Animation(
                420,
                ft.AnimationCurve.EASE_IN_OUT,
            )


    # ==========================================================
    # PANEL
    # ==============================================================

    panel = ft.Container(

        width=270,

        padding=ft.Padding(
            left=10,
            right=10,
            top=12 if compacto else 18,
            bottom=12 if compacto else 18,
        ),

        border_radius=28,

        bgcolor="#FFFFFF",

        border=None,

        shadow=ft.BoxShadow(
            blur_radius=20,
            spread_radius=0,
            color="#140F172A",
            offset=ft.Offset(0, 6),
        ),

        content=ft.Column(

            controls=[
                *(
                    [cabecera, ft.Container(height=6)]
                    if mostrar_cabecera
                    else []
                ),
                progreso,
                ft.Stack(
                    controls=[*posiciones_opciones, opcion_deslizante],
                    width=250,
                    height=len(opciones) * alto_opcion + (len(opciones) - 1) * separacion_opciones,
                    clip_behavior=ft.ClipBehavior.NONE,
                ),
            ],

            spacing=0,
        ),
    )

    elementos_menu.append(opcion_deslizante)

    return (

            panel,

            elementos_menu,

            info_desbloqueo,

            indicadores_progreso,

            opcion_deslizante,

            {
                "distancia": distancia_opciones,
                "ajuste_centrado": ajuste_centrado_deslizador,
            },

            iconos_capsulas,
    )
