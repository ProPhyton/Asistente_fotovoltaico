# CONTROLES DE NAVEGACIÓN REUTILIZABLES
# Agrupa botones de avance/retroceso y contenedores con desplazamiento para las pantallas.

import asyncio
import inspect

import flet as ft
from ui.estilos import CapsulaVidrio


# ==============================================================
# COLORES
# ==============================================================

VERDE = "#16A34A"
GRIS = "#64748B"

# Botones translúcidos normales
FONDO_VIDRIO = "#55FFFFFF"
FONDO_HOVER = "#88FFFFFF"
FONDO_PULSADO = "#A0FFFFFF"

# Botón blanco sólido
# Se utilizará en el Paso 1.
FONDO_OPACO = "#FFFFFF"
FONDO_OPACO_HOVER = "#F8FAFC"
FONDO_OPACO_PULSADO = "#F1F5F9"

BORDE_VIDRIO = "#DDFFFFFF"
BORDE_OPACO = "#E5E7EB"

SOMBRA_NORMAL = "#18000000"
SOMBRA_HOVER = "#20000000"
SOMBRA_PULSADA = "#0A000000"


# ==============================================================
# EJECUTAR FUNCIÓN NORMAL O ASYNC
# ==============================================================

async def _esperar(resultado):

    if inspect.isawaitable(resultado):
        return await resultado

    return resultado


# ==============================================================
# BOTÓN TIPO NUBE
# ==============================================================

def crear_boton_nube(
    texto,
    icono,
    accion,
    color=VERDE,
    ancho=180,
    alto=54,
    habilitado=True,
    opaco=False,
):

    # ==========================================================
    # ELEGIR TIPO DE BOTÓN
    # ==============================================================

    if opaco:

        fondo_normal = FONDO_OPACO

        fondo_hover = FONDO_OPACO_HOVER

        fondo_pulsado = FONDO_OPACO_PULSADO

        borde = BORDE_OPACO

    else:

        fondo_normal = FONDO_VIDRIO

        fondo_hover = FONDO_HOVER

        fondo_pulsado = FONDO_PULSADO

        borde = BORDE_VIDRIO


    estado = {
        "pulsando": False,
    }

    direccion_flecha = (
        1 if icono == ft.Icons.ARROW_FORWARD_ROUNDED else -1
    )
    icono_control = ft.Icon(
        icono,
        size=22,
        color=color,
        offset=ft.Offset(0, 0),
        animate_offset=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
    )


    # ==========================================================
    # HOVER
    # ==============================================================

    def hover(e):

        if e.control.disabled:
            return

        if estado["pulsando"]:
            return


        if e.data == "true":

            icono_control.offset = ft.Offset(direccion_flecha * 0.2, 0)
            icono_control.scale = 1.08

            e.control.scale = 1.035

            e.control.bgcolor = fondo_hover

            e.control.shadow = ft.BoxShadow(
                blur_radius=22,
                spread_radius=0,
                color=SOMBRA_HOVER,
                offset=ft.Offset(
                    0,
                    7,
                ),
            )

        else:

            icono_control.offset = ft.Offset(0, 0)
            icono_control.scale = 1

            e.control.scale = 1

            e.control.bgcolor = fondo_normal

            e.control.shadow = ft.BoxShadow(
                blur_radius=18,
                spread_radius=0,
                color=SOMBRA_NORMAL,
                offset=ft.Offset(
                    0,
                    6,
                ),
            )


        icono_control.update()
        e.control.update()


    # ==========================================================
    # CLICK
    # ==============================================================

    async def pulsar(e):

        boton = e.control


        if boton.disabled:
            return


        if estado["pulsando"]:
            return


        estado["pulsando"] = True


        # ------------------------------------------------------
        # 1. HUNDIR
        # ------------------------------------------------------

        boton.scale = 0.94

        boton.offset = ft.Offset(
            0,
            0.04,
        )

        icono_control.offset = ft.Offset(direccion_flecha * 0.36, 0)
        icono_control.scale = 0.92

        boton.bgcolor = fondo_pulsado

        boton.shadow = ft.BoxShadow(
            blur_radius=6,
            spread_radius=0,
            color=SOMBRA_PULSADA,
            offset=ft.Offset(
                0,
                2,
            ),
        )


        boton.update()
        icono_control.update()


        await asyncio.sleep(
            0.09
        )


        # ------------------------------------------------------
        # 2. REBOTE
        # ------------------------------------------------------

        boton.scale = 1.025

        boton.offset = ft.Offset(
            0,
            0,
        )

        icono_control.offset = ft.Offset(0, 0)
        icono_control.scale = 1.12

        boton.bgcolor = fondo_hover

        boton.shadow = ft.BoxShadow(
            blur_radius=21,
            spread_radius=0,
            color=SOMBRA_NORMAL,
            offset=ft.Offset(
                0,
                6,
            ),
        )


        boton.update()
        icono_control.update()


        await asyncio.sleep(
            0.07
        )


        # ------------------------------------------------------
        # 3. NORMAL
        # ------------------------------------------------------

        boton.scale = 1

        boton.bgcolor = fondo_normal

        icono_control.scale = 1


        boton.update()
        icono_control.update()


        # ------------------------------------------------------
        # 4. ACCIÓN
        # ------------------------------------------------------

        if accion is not None:

            resultado = accion(e)

            await _esperar(
                resultado
            )


        estado["pulsando"] = False


    # ==========================================================
    # CONTROL VISUAL
    # ==============================================================

    return CapsulaVidrio(

        width=ancho,

        height=alto,

        border_radius=999,

        bgcolor=fondo_normal,

        border=ft.Border.all(
            1.2,
            borde,
        ),

        shadow=ft.BoxShadow(
            blur_radius=18,
            spread_radius=0,
            color=SOMBRA_NORMAL,
            offset=ft.Offset(
                0,
                6,
            ),
        ),

        alignment=ft.Alignment.CENTER,

        padding=ft.Padding(
            left=22,
            right=22,
            top=0,
            bottom=0,
        ),

        scale=1,

        offset=ft.Offset(
            0,
            0,
        ),

        animate_scale=ft.Animation(
            180,
            ft.AnimationCurve.EASE_OUT,
        ),

        animate_offset=ft.Animation(
            160,
            ft.AnimationCurve.EASE_OUT,
        ),

        on_hover=hover,

        on_click=pulsar,

        disabled=not habilitado,

        opacity=(
            1
            if habilitado
            else 0.55
        ),

        content=ft.Row(
            [
                icono_control,

                ft.Text(
                    texto,
                    size=15,
                    weight=ft.FontWeight.W_600,
                    color=color,
                ),
            ],

            alignment=ft.MainAxisAlignment.CENTER,

            vertical_alignment=ft.CrossAxisAlignment.CENTER,

            spacing=10,
        ),
    )


# ==============================================================
# ACTIVAR / DESACTIVAR BOTÓN
# ==============================================================

def actualizar_estado_boton_nube(
    boton,
    habilitado,
):

    boton.disabled = not habilitado

    boton.opacity = (
        1
        if habilitado
        else 0.55
    )


    # Si el botón ya está montado,
    # intentamos actualizarlo.
    try:
        boton.update()

    except Exception:
        pass


# ==============================================================
# BOTÓN ANTERIOR
# ==============================================================

def crear_boton_anterior(
    accion,
    habilitado=True,
    opaco=False,
):

    return crear_boton_nube(

        texto="Anterior",

        icono=ft.Icons.ARROW_BACK_ROUNDED,

        accion=accion,

        color=GRIS,

        ancho=165,

        alto=52,

        habilitado=habilitado,

        opaco=opaco,
    )


# ==============================================================
# BOTÓN CONTINUAR
# ==============================================================

def crear_boton_continuar(
    accion,
    habilitado=True,
    opaco=False,
):

    return crear_boton_nube(

        texto="Continuar",

        icono=ft.Icons.ARROW_FORWARD_ROUNDED,

        accion=accion,

        color=VERDE,

        ancho=175,

        alto=52,

        habilitado=habilitado,

        opaco=opaco,
    )


# ==============================================================
# BARRA ANTERIOR / CONTINUAR
# ==============================================================

def crear_barra_navegacion(
    accion_anterior=None,
    accion_continuar=None,
    mostrar_anterior=True,
    mostrar_continuar=True,
):

    controles = []


    if mostrar_anterior:

        controles.append(
            crear_boton_anterior(
                accion_anterior
            )
        )


    controles.append(
        ft.Container(
            expand=True
        )
    )


    if mostrar_continuar:

        controles.append(
            crear_boton_continuar(
                accion_continuar
            )
        )


    return ft.Row(

        controls=controles,

        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,

        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


# ==============================================================
# PÁGINA CON SCROLL NORMAL
# ==============================================================
#
# Ya NO existen las flechas ↑ ↓.
#
# ==============================================================

def crear_pagina_con_scroll(
    controles,
    accion_anterior=None,
    accion_continuar=None,
    mostrar_anterior=True,
    mostrar_continuar=True,
    spacing=15,
):

    barra = crear_barra_navegacion(

        accion_anterior=accion_anterior,

        accion_continuar=accion_continuar,

        mostrar_anterior=mostrar_anterior,

        mostrar_continuar=mostrar_continuar,
    )


    return ft.Column(

        controls=[
            *controles,

            ft.Container(
                height=16,
            ),

            barra,

            ft.Container(
                height=20,
            ),
        ],

        spacing=spacing,

        scroll=ft.ScrollMode.HIDDEN,

        auto_scroll=False,

        expand=True,
    )
