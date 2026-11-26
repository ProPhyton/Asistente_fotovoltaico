# PANTALLA DE BIENVENIDA
# Construye la presentación inicial y entrega el control al asistente cuando el usuario comienza.

import asyncio
import math
import flet as ft
from pathlib import Path
from ui.estilos import degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono
from ui.estilos import CapsulaVidrio


# ==============================================================
# COLORES
# ==============================================================

VERDE = "#16A34A"
VERDE_CLARO = "#ECFDF5"

TEXTO = "#1F2937"
SECUNDARIO = "#6B7280"

FONDO = "#F5F7FA"


# ==============================================================
# PANTALLA DE BIENVENIDA
# ==============================================================

def crear_pantalla_bienvenida(
    accion_comenzar,
):

    # ==========================================================
    # ESTADO
    # ==============================================================

    estado = {
        "animando": False,
        "hover_token": 0,
    }


    # ==========================================================
    # ICONO SOLAR
    # ==============================================================

    icono = aplicar_vidrio_icono(ft.Container(
        width=82,
        height=82,

        border_radius=41,

        bgcolor=FONDO_ICONO_TRANSLUCIDO, gradient=degradado_icono_translucido("#FFFFFF"),

        alignment=ft.Alignment.CENTER,

        content=ft.Icon(
            ft.Icons.SOLAR_POWER,
            size=46,
            color=VERDE,
        ),
    ))


    # ==========================================================
    # TÍTULO
    # ==============================================================

    titulo = ft.Text(
        "Bienvenido a tu asistente inteligente",

        size=32,

        weight=ft.FontWeight.BOLD,

        color=TEXTO,

        text_align=ft.TextAlign.CENTER,
    )


    # ==========================================================
    # SUBTÍTULO
    # ==============================================================

    subtitulo = ft.Text(
        (
            "Diseña y analiza tu instalación de autoconsumo "
            "fotovoltaico paso a paso."
        ),

        size=14,

        color="#475569",

        text_align=ft.TextAlign.CENTER,
    )

    # Vidrio blanco con desenfoque: separa el saludo del detalle de las azoteas.
    capsula_bienvenida = ft.Container(
        key="capsula_saludo_bienvenida",
        # Ajuste al título: reduce los márgenes laterales sin cambiar la tipografía.
        width=740,
        blur=ft.Blur(18, 18),
        padding=ft.Padding.symmetric(horizontal=22, vertical=26),
        opacity=0,
        scale=0.97,
        offset=ft.Offset(0, -0.10),
        animate_opacity=ft.Animation(440, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(620, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(560, ft.AnimationCurve.EASE_OUT),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=["#F2FFFFFF", "#DFFFFFFF", "#EBF7FCFA"],
        ),
        border=ft.Border.all(1.5, "#F5FFFFFF"),
        border_radius=40,
        shadow=[
            ft.BoxShadow(
                blur_radius=36,
                spread_radius=1,
                color="#401E293B",
                offset=ft.Offset(0, 10),
            ),
            ft.BoxShadow(
                blur_radius=26,
                spread_radius=0,
                color="#1016A34A",
                offset=ft.Offset(0, 4),
            ),
        ],
        content=ft.Column(
            controls=[
                icono,
                titulo,
                subtitulo,
            ],
            spacing=10,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            tight=True,
        ),
    )


    # ==========================================================
    # TEXTO DEL BOTÓN
    # ==============================================================

    texto_comenzar = ft.Text(
        "COMENZAR",
        size=16,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
        text_align=ft.TextAlign.CENTER,
    )

    letras_comenzar = []
    for caracter in "COMENZAR":
        letras_comenzar.append(
            ft.Container(
                height=30,
                alignment=ft.Alignment.CENTER,
                offset=ft.Offset(-0.08, 0),
                opacity=1,
                scale=1,
                animate_offset=ft.Animation(380, ft.AnimationCurve.EASE_IN_OUT),
                animate_opacity=ft.Animation(380, ft.AnimationCurve.EASE_IN_OUT),
                animate_scale=ft.Animation(380, ft.AnimationCurve.EASE_IN_OUT),
                content=ft.Text(
                    caracter,
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color=TEXTO,
                    text_align=ft.TextAlign.CENTER,
                ),
            )
        )
    fila_letras_comenzar = ft.Row(
        controls=letras_comenzar,
        spacing=0,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        opacity=0,
        animate_opacity=ft.Animation(120, ft.AnimationCurve.EASE_OUT),
    )
    texto_comenzar_superpuesto = ft.Stack(
        width=112,
        height=30,
        alignment=ft.Alignment.CENTER,
        controls=[texto_comenzar, fila_letras_comenzar],
    )


    # ==========================================================
    # FLECHA
    # ==============================================================

    flecha = ft.Icon(
        ft.Icons.ARROW_FORWARD_ROUNDED,

        size=21,

        color=TEXTO,
    )
    flecha_salida = ft.Container(
        width=36,
        height=32,
        alignment=ft.Alignment.CENTER,
        offset=ft.Offset(0, 0),
        opacity=1,
        animate_offset=ft.Animation(220, ft.AnimationCurve.EASE_IN_OUT),
        animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_IN_OUT),
        content=flecha,
    )

    # Barra compacta con un brillo difuso que recorre el relleno.
    ANCHO_BARRA = 380
    INICIO_RELLENO = 12
    ANCHO_RELLENO = ANCHO_BARRA - 24
    relleno_carga = ft.Container(
        left=INICIO_RELLENO,
        top=8,
        width=0,
        height=10,
        border_radius=999,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.CENTER_LEFT,
            end=ft.Alignment.CENTER_RIGHT,
            colors=["#FDE047", "#FBBF24", "#F97316"],
        ),
        shadow=ft.BoxShadow(
            blur_radius=14,
            spread_radius=1,
            color="#99F59E0B",
            offset=ft.Offset(0, 0),
        ),
    )
    brillo_carga = ft.Container(
        left=0,
        top=8,
        width=0,
        height=10,
        opacity=0,
        border_radius=999,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.CENTER_LEFT,
            end=ft.Alignment.CENTER_RIGHT,
            colors=["#00FFFFFF", "#CCFFF7CC", "#FFFFFFFF", "#CCFFF7CC", "#00FFFFFF"],
        ),
        shadow=ft.BoxShadow(
            blur_radius=12,
            spread_radius=1,
            color="#80FFF7CC",
            offset=ft.Offset(0, 0),
        ),
    )
    barra_carga = ft.Stack(
        width=ANCHO_BARRA,
        height=26,
        opacity=0,
        animate_opacity=ft.Animation(380, ft.AnimationCurve.EASE_OUT),
        controls=[
            ft.Container(
                left=INICIO_RELLENO,
                top=8,
                width=ANCHO_RELLENO,
                height=10,
                border_radius=999,
                bgcolor="#E9EEF0",
                border=ft.Border.all(1, "#DCE5E2"),
                shadow=ft.BoxShadow(
                    blur_radius=10,
                    spread_radius=0,
                    color="#1F475569",
                    offset=ft.Offset(0, 2),
                ),
            ),
            relleno_carga,
            brillo_carga,
        ],
    )
    texto_progreso = ft.Text(
        "0 %",
        size=12,
        weight=ft.FontWeight.BOLD,
        color="#166534",
        text_align=ft.TextAlign.CENTER,
    )
    # El ancho fijo evita que la barra se desplace al pasar de 0 a 100 %.
    # Solo aparece la mini cápsula cuando comienza la carga.
    capsula_progreso = CapsulaVidrio(
        key="porcentaje_carga_bienvenida",
        width=64,
        height=32,
        border_radius=16,
        alignment=ft.Alignment.CENTER,
        conservar_borde=True,
        border=ft.Border.all(1, "#E8FFFFFF"),
        paleta_vidrio=["#F5FFFFFF", "#E8FFFFFF", "#E6DCFCE7"],
        opacity=0,
        animate_opacity=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
        content=texto_progreso,
    )

    ANCHO_BOTON = 270
    ALTO_BOTON = 58
    linea_orbital = ft.Container(
        width=54,
        height=9,
        left=15,
        top=15,
        opacity=0,
        rotate=0,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.CENTER_LEFT,
            end=ft.Alignment.CENTER_RIGHT,
            colors=["#22C55E", "#16A34A", "#FFFFFF", "#4ADE80", "#22C55E"],
        ),
        border_radius=3,
        shadow=ft.BoxShadow(
            blur_radius=28,
            spread_radius=5,
            color="#FF16A34A",
            offset=ft.Offset(0, 0),
        ),
    )
    aura_boton = ft.Container(
        left=8,
        top=8,
        width=ANCHO_BOTON + 14,
        height=72,
        opacity=0,
        scale=0.96,
        bgcolor="#00FFFFFF",
        border=ft.Border.all(3, "#16A34A"),
        border_radius=38,
        shadow=[
            ft.BoxShadow(
                blur_radius=24,
                spread_radius=3,
                color="#B316A34A",
                offset=ft.Offset(0, 0),
            ),
            ft.BoxShadow(
                blur_radius=42,
                spread_radius=6,
                color="#6622C55E",
                offset=ft.Offset(0, 0),
            ),
        ],
        animate_opacity=ft.Animation(100, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
    )

    def posicion_linea_borde(progreso_actual):
        """Mueve un destello alrededor del contorno de la cápsula."""
        radio = 25.5
        inicio_x = (ALTO_BOTON / 2)
        centro_x = ANCHO_BOTON - inicio_x
        centro_y = ALTO_BOTON / 2
        tramo_recto = centro_x - inicio_x
        tramo_curvo = math.pi * radio
        perimetro = 2 * tramo_recto + 2 * tramo_curvo
        distancia = (progreso_actual % 1) * perimetro

        if distancia <= tramo_recto:
            x = inicio_x + distancia
            y = centro_y - radio
            angulo = 0
        elif distancia <= tramo_recto + tramo_curvo:
            fraccion_arco = (distancia - tramo_recto) / tramo_curvo
            angulo_arco = -math.pi / 2 + fraccion_arco * math.pi
            x = centro_x + radio * math.cos(angulo_arco)
            y = centro_y + radio * math.sin(angulo_arco)
            angulo = angulo_arco + math.pi / 2
        elif distancia <= 2 * tramo_recto + tramo_curvo:
            avance = distancia - tramo_recto - tramo_curvo
            x = centro_x - avance
            y = centro_y + radio
            angulo = math.pi
        else:
            fraccion_arco = (
                distancia - 2 * tramo_recto - tramo_curvo
            ) / tramo_curvo
            angulo_arco = math.pi / 2 + fraccion_arco * math.pi
            x = inicio_x + radio * math.cos(angulo_arco)
            y = centro_y + radio * math.sin(angulo_arco)
            angulo = angulo_arco + math.pi / 2

        return (
            x - linea_orbital.width / 2 + 15,
            y - linea_orbital.height / 2 + 15,
            angulo,
        )


    # ==========================================================
    # BOTÓN DE VIDRIO
    # ==============================================================

    contenido_boton = ft.Container(
        width=ANCHO_BOTON,
        height=ALTO_BOTON,
        alignment=ft.Alignment.CENTER,
        offset=ft.Offset(0, 0),
        opacity=1,
        content=ft.Row(
            [flecha_salida, texto_comenzar_superpuesto],
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=2,
        ),
    )

    # Mantiene el acabado translúcido de las cápsulas del programa.
    FONDO_BOTON = "#B8FFFFFF"
    FONDO_BOTON_HOVER = "#E8FFFFFF"
    sombra_vidrio_normal = [
        ft.BoxShadow(
            blur_radius=14,
            spread_radius=0,
            color="#1A000000",
            offset=ft.Offset(0, 4),
        ),
    ]

    # Paleta propia para que COMENZAR conserve contraste sobre el mapa,
    # también cuando el componente reaplica el vidrio después de un clic.
    boton_vidrio = CapsulaVidrio(
        key="comenzar_bienvenida",
        conservar_borde=True,
        paleta_vidrio=["#F5FFFFFF", "#EDDCFCE7", "#EBC6EBD6"],

        width=ANCHO_BOTON,
        height=ALTO_BOTON,

        border_radius=ALTO_BOTON / 2,

        bgcolor=FONDO_BOTON,

        border=ft.Border.all(1.5, "#D9FFFFFF"),

        alignment=ft.Alignment.CENTER,

        shadow=sombra_vidrio_normal,

        content=ft.Stack(
            width=ANCHO_BOTON,
            height=ALTO_BOTON,
            alignment=ft.Alignment.CENTER,
            controls=[contenido_boton],
        ),
    )
    boton_vidrio.left = 15
    boton_vidrio.top = 15
    # Capa independiente: el estilo de vidrio del botón conserva sus reflejos
    # y el resplandor permanece visible también cuando no hay hover.
    resplandor_boton = ft.Container(
        left=15, top=15, width=ANCHO_BOTON, height=ALTO_BOTON,
        border_radius=ALTO_BOTON / 2, bgcolor='#00FFFFFF',
        shadow=ft.BoxShadow(blur_radius=22, spread_radius=1,
                            color='#4516A34A', offset=ft.Offset(0, 0)),
        ignore_interactions=True,
    )
    capa_boton = ft.Stack(
        width=ANCHO_BOTON + 30,
        height=ALTO_BOTON + 30,
        controls=[resplandor_boton, aura_boton, boton_vidrio, linea_orbital],
    )


    # ==========================================================
    # CONTENEDOR QUE MUEVE EL BOTÓN
    # ==============================================================

    movimiento_boton = ft.Container(

        content=capa_boton,

        opacity=0,

        scale=1,

        offset=ft.Offset(0, 0.08),

        animate_offset=ft.Animation(
            420,
            ft.AnimationCurve.EASE_OUT,
        ),

        animate_opacity=ft.Animation(
            380,
            ft.AnimationCurve.EASE_OUT,
        ),

        # Crecimiento pequeño y progresivo; sin aceleraciones ni rebote.
        animate_scale=ft.Animation(
            480,
            ft.AnimationCurve.EASE_IN_OUT_SINE,
        ),
    )


    # ==========================================================
    # HOVER
    # ==============================================================

    async def animar_linea_hover(token):
        paso_hover = 0
        pasos_hover = 24
        while token == estado["hover_token"] and not estado["animando"]:
            (
                linea_orbital.left,
                linea_orbital.top,
                linea_orbital.rotate,
            ) = posicion_linea_borde((paso_hover % pasos_hover) / pasos_hover)
            linea_orbital.update()
            paso_hover += 1
            await asyncio.sleep(1 / 60)


    async def hover_boton(e):

        if estado["animando"]:
            return


        if e.data is True or str(e.data).lower() == "true":

            estado["hover_token"] += 1
            token = estado["hover_token"]

            boton_vidrio.bgcolor = FONDO_BOTON_HOVER

            boton_vidrio.border = ft.Border.all(1.5, "#D9FFFFFF")

            boton_vidrio.shadow = [
                ft.BoxShadow(
                    blur_radius=20,
                    spread_radius=0,
                    color="#24000000",
                    offset=ft.Offset(0, 6),
                ),
            ]

            # Expansión perceptible y continua, sin rebote ni cambios de tamaño
            # del texto que provoquen saltos en la distribución.
            movimiento_boton.scale = 1.065

            # El aura rodea la cápsula y el destello recorre su borde en bucle.
            linea_orbital.opacity = 1
            aura_boton.opacity = 1
            aura_boton.scale = 1.045
            aura_boton.update()
            linea_orbital.update()
            boton_vidrio.update()
            movimiento_boton.update()

            asyncio.create_task(animar_linea_hover(token))

        else:

            estado["hover_token"] += 1

            boton_vidrio.bgcolor = FONDO_BOTON

            boton_vidrio.border = ft.Border.all(1.5, "#D9FFFFFF")

            boton_vidrio.shadow = sombra_vidrio_normal

            movimiento_boton.scale = 1

            linea_orbital.opacity = 0
            aura_boton.opacity = 0
            aura_boton.scale = 0.96
            aura_boton.update()
            linea_orbital.update()


        boton_vidrio.update()
        movimiento_boton.update()


    # Efecto burbuja discreto: solo escala el conjunto, sin desplazar letras
    # ni activar el destello orbital. Al salir recupera su tamaño suavemente.
    async def expandir_burbuja(e):
        if estado["animando"]:
            return
        encima = e.data is True or str(e.data).lower() == "true"
        movimiento_boton.scale = 1.018 if encima else 1
        movimiento_boton.update()

    boton_vidrio.on_hover = expandir_burbuja


    # ==========================================================
    # COMENZAR
    # ==============================================================

    async def comenzar(e):

        if estado["animando"]:
            return


        estado["animando"] = True
        estado["hover_token"] += 1

        # Pulso de expansión al pulsar, antes de que la cápsula muestre el progreso.
        movimiento_boton.scale = 1.08
        movimiento_boton.update()
        await asyncio.sleep(0.13)
        movimiento_boton.scale = 1
        movimiento_boton.update()

        boton_vidrio.bgcolor = FONDO_BOTON
        boton_vidrio.shadow = sombra_vidrio_normal
        flecha_salida.offset = ft.Offset(0, 0)
        flecha_salida.opacity = 1
        flecha_salida.update()
        relleno_carga.width = 0
        brillo_carga.left = INICIO_RELLENO
        brillo_carga.width = 0
        brillo_carga.opacity = 1
        texto_progreso.value = "0 %"
        capsula_progreso.opacity = 1
        capsula_progreso.update()
        linea_orbital.opacity = 0
        aura_boton.opacity = 0
        boton_vidrio.update()
        aura_boton.update()
        linea_orbital.update()
        barra_carga.update()
        texto_progreso.update()

        # ------------------------------------------------------
        # CONTENIDO Y PROGRESO AVANZAN EN PARALELO
        # ------------------------------------------------------

        texto_comenzar.opacity = 0
        fila_letras_comenzar.opacity = 1
        texto_comenzar.update()
        fila_letras_comenzar.update()

        pasos = 79
        siguiente_letra = 0
        for paso in range(1, pasos + 1):
            progreso_actual = paso / pasos

            if (
                siguiente_letra < len(letras_comenzar)
                and paso >= 1 + siguiente_letra * 6
            ):
                indice_letra = len(letras_comenzar) - 1 - siguiente_letra
                letra = letras_comenzar[indice_letra]
                # La secuencia empieza por la «r» final y conserva el texto compacto.
                letra.offset = ft.Offset(9, 0)
                letra.opacity = 0
                letra.scale = 0.96
                letra.update()
                siguiente_letra += 1

            # La flecha sale después de todas las letras y termina junto a la barra.
            if paso == 66:
                flecha_salida.offset = ft.Offset(5.5, 0)
                flecha_salida.opacity = 0
                flecha_salida.update()

            relleno_carga.width = ANCHO_RELLENO * progreso_actual
            brillo_carga.width = min(36, relleno_carga.width)
            brillo_carga.left = (
                INICIO_RELLENO
                + ANCHO_RELLENO * progreso_actual
                - brillo_carga.width
            )
            texto_progreso.value = f"{round(progreso_actual * 100)} %"

            barra_carga.update()
            texto_progreso.update()
            await asyncio.sleep(1 / 60)

        movimiento_boton.opacity = 0
        capsula_progreso.opacity = 0
        capsula_progreso.update()
        movimiento_boton.update()
        texto_progreso.update()


        # ------------------------------------------------------
        # ENTRAR EN LA APLICACIÓN
        # ------------------------------------------------------

        accion_comenzar()


    boton_vidrio.on_click = comenzar


    # ==========================================================
    # BLOQUE DE BIENVENIDA
    #
    # NO TIENE DESPLAZAMIENTO VERTICAL.
    # ==============================================================

    contenido_central = ft.Container(

        opacity=0,

        animate_opacity=ft.Animation(
            650,
            ft.AnimationCurve.EASE_OUT,
        ),

        content=ft.Column(
            controls=[
                capsula_bienvenida,
                ft.Container(height=18),
                movimiento_boton,
                ft.Row(
                    # Contrapeso del mismo ancho que el porcentaje: centra la
                    # barra en el botón, en lugar de centrar todo el conjunto.
                    controls=[ft.Container(width=64), barra_carga, capsula_progreso],
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                    tight=True,
                ),
            ],

            spacing=8,

            horizontal_alignment=(
                ft.CrossAxisAlignment.CENTER
            ),

            alignment=(
                ft.MainAxisAlignment.CENTER
            ),

            tight=True,
        ),
    )


    # ==========================================================
    # CENTRADO REAL DE TODA LA PANTALLA
    # ==============================================================

    centro = ft.Container(

        expand=True,

        alignment=ft.Alignment.CENTER,

        content=contenido_central,
    )


    # ==========================================================
    # PANTALLA COMPLETA
    # ==============================================================

    # Ciudad ficticia vista en planta: recurso local incluido con la aplicación.
    # COVER adapta la fotografía al tamaño de ventana sin deformar los edificios.
    fondo_ciudad = Path(__file__).resolve().parent.parent / 'assets' / 'bienvenida_ciudad_solar.png'
    paisaje = ft.Image(
        key='fondo_solar_bienvenida',
        src=str(fondo_ciudad),
        fit=ft.BoxFit.COVER,
        gapless_playback=True,
    )

    # El fondo entra mediante opacidad, sin desplazar el mapa. La curva
    # suave de 2,4 segundos evita una aparición brusca al abrir la bienvenida.
    cielo = ft.Container(
        left=0, right=0, top=0, bottom=0, opacity=0,
        animate_opacity=ft.Animation(1600, ft.AnimationCurve.EASE_IN_OUT),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
            colors=['#D9EDF9', '#F4FAF6', '#FFF1CE'],
        ),
    )
    ciudad = ft.Container(
        key='ciudad_solar_bienvenida',
        left=0, right=0, top=0, bottom=0, opacity=0,
        animate_opacity=ft.Animation(2400, ft.AnimationCurve.EASE_IN_OUT),
        ignore_interactions=True,
        # El velo ligero conserva el detalle del mapa y mejora la lectura del vidrio.
        content=ft.Stack(
            controls=[
                paisaje,
                ft.Container(bgcolor='#26F4F8FC', ignore_interactions=True),
            ],
            fit=ft.StackFit.EXPAND,
        ),
    )

    bienvenida = ft.Stack(
        [
            cielo,
            ciudad,

            # Contenido centrado
            centro,
        ],

        expand=True,
    )


    # ==========================================================
    # ANIMACIÓN DE ENTRADA
    #
    # La cápsula informativa baja suavemente hasta su posición.
    # ==============================================================

    async def animar_bienvenida():

        await asyncio.sleep(
            0.10
        )


        cielo.opacity = 1
        ciudad.opacity = 1
        cielo.update()
        ciudad.update()

        # El saludo comienza después del fondo para escalonar la entrada.
        await asyncio.sleep(0.35)
        contenido_central.opacity = 1
        capsula_bienvenida.opacity = 1
        capsula_bienvenida.offset = ft.Offset(0, 0)
        capsula_bienvenida.scale = 1
        contenido_central.update()
        capsula_bienvenida.update()

        # Primero se muestra el saludo; después aparecen el botón y la barra.
        await asyncio.sleep(0.68)
        movimiento_boton.opacity = 1
        movimiento_boton.offset = ft.Offset(0, 0)
        barra_carga.opacity = 1
        movimiento_boton.update()
        barra_carga.update()


    # ==========================================================
    # DEVOLVER
    # ==============================================================

    return (
        bienvenida,
        animar_bienvenida,
    )
