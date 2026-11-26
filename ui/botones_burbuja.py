# CÁPSULAS Y ANIMACIONES REUTILIZABLES
# Centraliza el aspecto, las acciones y los estados de los botones para mantener una interacción uniforme.
# Las esperas asíncronas coordinan la animación sin introducir pausas bloqueantes en la interfaz.

import asyncio
import inspect

import flet as ft
from ui.estilos import CapsulaVidrio


# ==============================================================
# COLORES
# ==============================================================

VERDE = "#16A34A"
GRIS = "#64748B"
TEXTO = "#1F2937"

FONDO_NORMAL = "#B8FFFFFF"
FONDO_HOVER = "#E8FFFFFF"
FONDO_PULSADO = "#FFFFFFFF"
FONDO_SELECCIONADO = "#4016A34A"

BORDE = "#E8FFFFFF"

SOMBRA_NORMAL = "#1A000000"
SOMBRA_HOVER = "#24000000"
SOMBRA_PULSADA = "#0D000000"


async def _esperar(resultado):
    if inspect.isawaitable(resultado):
        return await resultado
    return resultado


def _actualizar_si_montado(control):
    """Actualiza el control si sigue adjunto a la página de Flet."""
    try:
        control.update()
        return True
    except RuntimeError as error:
        if "Control must be added to the page first" in str(error):
            return False
        raise


def crear_boton_burbuja(
    texto,
    accion=None,
    icono=None,
    ancho=None,
    alto=46,
    color_texto=TEXTO,
    habilitado=True,
    expand=False,
    tamano_icono=18,
    tamano_texto=14,
    padding_horizontal=16,
    opacidad_deshabilitado=0.55,
    resaltado=False,
    feedback_click=True,
    feedback_click_suave=False,
    borde_animado_hover=False,
    sin_hover=False,
    sin_borde=False,
    relieve_neutro=False,
    color_fondo_normal=None,
    color_fondo_hover=None,
    color_fondo_pulsado=None,
    color_resplandor=None,
    escala_hover=None,
):
    estado = {"pulsando": False, "hover": False}

    fondo_normal = (
        "#FFFFFF" if relieve_neutro
        else "#E8FFFFFF" if resaltado
        else FONDO_NORMAL
    )
    fondo_hover = color_fondo_hover or (
        "#F7F9FB" if relieve_neutro
        else "#F7FFFFFF" if resaltado
        else FONDO_HOVER
    )
    fondo_normal = color_fondo_normal or fondo_normal
    es_verde = color_texto in {VERDE, "#15803D"}
    color_glow = color_resplandor or ("#5516A34A" if es_verde else "#554B5563")
    color_contraste = (
        "#166534" if es_verde else "#334155"
    ) if resaltado else color_texto
    borde_normal = (
        "#DCE3EB" if relieve_neutro
        else ("#9964748B" if not es_verde else "#9916A34A")
        if resaltado
        else BORDE
    )
    borde_hover = "#CBD5E1" if relieve_neutro else "#CC16A34A" if es_verde else "#CC64748B"

    def crear_borde(grosor, color):
        return None if sin_borde else ft.Border.all(grosor, color)

    sombra_normal = ft.BoxShadow(
        blur_radius=20 if relieve_neutro else 18 if resaltado else 14,
        spread_radius=0,
        color="#29334455" if relieve_neutro else "#2A000000" if resaltado else SOMBRA_NORMAL,
        offset=ft.Offset(0, 6 if relieve_neutro else 5 if resaltado else 4),
    )

    controles = []
    direccion_flecha = {
        ft.Icons.ARROW_BACK_ROUNDED: (-1, 0),
        ft.Icons.ARROW_FORWARD_ROUNDED: (1, 0),
        ft.Icons.ARROW_UPWARD_ROUNDED: (0, -1),
    }.get(icono)
    es_boton_navegacion = texto in {"Anterior", "Continuar", "Ir arriba", "Arriba"}
    escala_hover_efectiva = (
        escala_hover if escala_hover is not None
        else 1.075 if es_boton_navegacion
        else 1.035 if resaltado
        else 1.018
    )
    icono_animado = None
    texto_animado = None

    if icono is not None:
        icono_animado = ft.Icon(
            icono,
            size=tamano_icono + (2 if resaltado else 0),
            color=color_contraste,
        )
        if direccion_flecha:
            icono_animado.offset = ft.Offset(0, 0)
            icono_animado.animate_offset = ft.Animation(
                260,
                ft.AnimationCurve.EASE_OUT_BACK,
            )
            icono_animado.animate_scale = ft.Animation(
                220,
                ft.AnimationCurve.EASE_OUT_BACK,
            )
        controles.append(icono_animado)

    texto_animado = ft.Text(
        texto,
        size=tamano_texto + (1 if resaltado else 0),
        weight=ft.FontWeight.W_600,
        color=color_contraste,
    )
    controles.append(texto_animado)
    fila_contenido = ft.Row(
        controls=controles,
        # Una cápsula de solo icono no reserva hueco para un texto vacío.
        spacing=8 if texto else 0,
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        offset=ft.Offset(0, 0),
        animate_offset=ft.Animation(300, ft.AnimationCurve.EASE_OUT_CUBIC),
    )

    def hover(e):
        if e.control.disabled:
            return
        activo = e.data is True or e.data == "true"
        estado["hover"] = activo
        if estado["pulsando"] or sin_hover:
            return

        if borde_animado_hover:
            e.control.border = crear_borde(
                2.4 if activo else (1.5 if resaltado else 1.2),
                borde_hover if activo else borde_normal,
            )
            _actualizar_si_montado(e.control)
            return

        if activo:
            if (
                direccion_flecha
                and icono_animado is not None
                and not es_boton_navegacion
            ):
                icono_animado.offset = ft.Offset(
                    direccion_flecha[0] * 0.36,
                    direccion_flecha[1] * 0.36,
                )
                icono_animado.scale = 1.14
            e.control.scale = escala_hover_efectiva
            e.control.offset = ft.Offset(0, -0.008 if resaltado else -0.006)
            e.control.bgcolor = fondo_hover
            e.control.shadow = ft.BoxShadow(
                blur_radius=26 if relieve_neutro else 30 if resaltado else 20,
                spread_radius=3 if resaltado else 0,
                color="#35405260" if relieve_neutro else color_glow if resaltado else SOMBRA_HOVER,
                offset=ft.Offset(0, 8 if relieve_neutro else 7 if resaltado else 6),
            )
        else:
            if direccion_flecha and icono_animado is not None:
                icono_animado.offset = ft.Offset(0, 0)
                icono_animado.scale = 1
            e.control.scale = 1
            e.control.offset = ft.Offset(0, 0)
            e.control.bgcolor = fondo_normal
            e.control.shadow = sombra_normal

        _actualizar_si_montado(e.control)

    async def arrastrar_contenido_navegacion():
        if not (es_boton_navegacion and direccion_flecha):
            return

        # Desliza texto e icono juntos en el sentido de la flecha.
        fila_contenido.animate_offset = ft.Animation(
            205,
            ft.AnimationCurve.EASE_OUT_CUBIC,
        )
        fila_contenido.offset = ft.Offset(
            direccion_flecha[0] * 1.65,
            direccion_flecha[1] * 1.65,
        )
        _actualizar_si_montado(fila_contenido)
        await asyncio.sleep(0.205)
        # Reaparece desde el lado opuesto y vuelve al centro.
        fila_contenido.animate_offset = ft.Animation(0, ft.AnimationCurve.LINEAR)
        fila_contenido.offset = ft.Offset(
            direccion_flecha[0] * -1.65,
            direccion_flecha[1] * -1.65,
        )
        _actualizar_si_montado(fila_contenido)
        await asyncio.sleep(0.01)
        fila_contenido.animate_offset = ft.Animation(
            205,
            ft.AnimationCurve.EASE_OUT_CUBIC,
        )
        fila_contenido.offset = ft.Offset(0, 0)
        _actualizar_si_montado(fila_contenido)
        await asyncio.sleep(0.205)

    async def pulsar(e):
        boton = e.control

        if boton.disabled or estado["pulsando"]:
            return

        if not feedback_click:
            accion_actual = (
                boton.data.get("accion")
                if isinstance(boton.data, dict)
                else None
            )
            if accion_actual is not None:
                await _esperar(accion_actual(e))
            return

        if feedback_click_suave:
            estado["pulsando"] = True
            try:
                boton.scale = 1 if es_boton_navegacion else 0.99
                boton.offset = ft.Offset(0, 0 if es_boton_navegacion else 0.003)
                boton.bgcolor = color_fondo_pulsado or "#F1F5F9"
                boton.shadow = ft.BoxShadow(
                    blur_radius=8,
                    spread_radius=0,
                    color="#1F64748B",
                    offset=ft.Offset(0, 2),
                )
                _actualizar_si_montado(boton)
                tarea_accion = None
                if es_boton_navegacion:
                    # Inicia el cambio de paso en paralelo con el recorrido
                    # del icono y el texto. El menú lateral anima sus 420 ms
                    # antes de reconstruir la vista, por lo que ambos trayectos
                    # permanecen visibles y sincronizados.
                    accion_actual = (
                        boton.data.get("accion")
                        if isinstance(boton.data, dict)
                        else None
                    )
                    if accion_actual is not None:
                        resultado = accion_actual(e)
                        if inspect.isawaitable(resultado):
                            tarea_accion = asyncio.create_task(_esperar(resultado))
                    await arrastrar_contenido_navegacion()
                else:
                    await asyncio.sleep(0.07)

                if estado["hover"]:
                    boton.scale = escala_hover_efectiva
                    boton.offset = ft.Offset(
                        0,
                        0 if es_boton_navegacion
                        else -0.008 if resaltado
                        else -0.006,
                    )
                    boton.bgcolor = fondo_hover
                    boton.shadow = ft.BoxShadow(
                        blur_radius=30 if resaltado else 20,
                        spread_radius=3 if resaltado else 0,
                        color=color_glow if resaltado else SOMBRA_HOVER,
                        offset=ft.Offset(0, 7 if resaltado else 6),
                    )
                else:
                    boton.scale = 1
                    boton.offset = ft.Offset(0, 0)
                    boton.bgcolor = fondo_normal
                    boton.shadow = sombra_normal
                boton.border = crear_borde(
                    1.5 if resaltado else 1.2,
                    borde_normal,
                )
                _actualizar_si_montado(boton)

                if not es_boton_navegacion:
                    accion_actual = (
                        boton.data.get("accion")
                        if isinstance(boton.data, dict)
                        else None
                    )
                    if accion_actual is not None:
                        await _esperar(accion_actual(e))
                elif tarea_accion is not None:
                    await tarea_accion
            finally:
                estado["pulsando"] = False
            return

        estado["pulsando"] = True

        try:
            # Hundimiento claro para confirmar el clic enseguida.
            boton.scale = 1 if es_boton_navegacion else 0.95
            boton.offset = ft.Offset(0, 0 if es_boton_navegacion else 0.012)
            boton.bgcolor = color_fondo_pulsado or (
                "#EEF2F6" if relieve_neutro else "#DDF7E7"
            )
            boton.border = crear_borde(
                1.8,
                borde_normal,
            )
            boton.shadow = ft.BoxShadow(
                blur_radius=7,
                spread_radius=0,
                color="#26334455" if relieve_neutro else "#3316A34A",
                offset=ft.Offset(0, 1),
            )
            _actualizar_si_montado(boton)

            # Inicia la acción tras una pausa táctil mínima y deja que la
            # animación termine mientras una operación lenta sigue activa.
            if es_boton_navegacion:
                accion_actual = (
                    boton.data.get("accion")
                    if isinstance(boton.data, dict)
                    else None
                )
                tarea_accion = None
                if accion_actual is not None:
                    resultado = accion_actual(e)
                    if inspect.isawaitable(resultado):
                        tarea_accion = asyncio.create_task(_esperar(resultado))
                # El cambio de paso y el recorrido del botón comienzan juntos.
                await arrastrar_contenido_navegacion()
            else:
                await asyncio.sleep(0.015)
                accion_actual = None
                if isinstance(boton.data, dict):
                    accion_actual = boton.data.get("accion")

                tarea_accion = None
                if accion_actual is not None:
                    resultado = accion_actual(e)
                    if inspect.isawaitable(resultado):
                        tarea_accion = asyncio.create_task(resultado)

            # Rebote breve con realce verde.
            boton.scale = 1 if es_boton_navegacion else 1.04
            boton.offset = ft.Offset(0, 0 if es_boton_navegacion else -0.004)
            boton.bgcolor = fondo_hover
            boton.shadow = ft.BoxShadow(
                blur_radius=26 if relieve_neutro else 26 if resaltado else 20,
                spread_radius=2 if resaltado else 0,
                color="#35405260" if relieve_neutro else color_glow if resaltado else "#3316A34A",
                offset=ft.Offset(0, 7 if relieve_neutro else 6 if resaltado else 5),
            )
            _actualizar_si_montado(boton)
            await asyncio.sleep(0.045)

            boton.scale = 1
            boton.offset = ft.Offset(0, 0)
            boton.bgcolor = fondo_normal
            boton.border = crear_borde(
                1.5 if resaltado else 1.2,
                borde_normal,
            )
            boton.shadow = sombra_normal
            _actualizar_si_montado(boton)

            if tarea_accion is not None:
                await tarea_accion
        finally:
            estado["pulsando"] = False

    boton = CapsulaVidrio(
        width=ancho,
        height=alto,
        expand=expand,
        border_radius=999,
        bgcolor=fondo_normal,
        border=crear_borde(
            1.5 if resaltado else 1.2,
            borde_normal,
        ),
        shadow=sombra_normal,
        alignment=ft.Alignment.CENTER,
        padding=ft.Padding(
            left=padding_horizontal,
            right=padding_horizontal,
            top=0,
            bottom=0,
        ),
        scale=1,
        offset=ft.Offset(0, 0),
        clip_behavior=(
            ft.ClipBehavior.HARD_EDGE
            if es_boton_navegacion
            else ft.ClipBehavior.NONE
        ),
        animate_scale=ft.Animation(
            120,
            ft.AnimationCurve.EASE_IN_OUT,
        ),
        animate_offset=ft.Animation(
            110,
            ft.AnimationCurve.EASE_IN_OUT,
        ),
        animate=ft.Animation(
            240 if borde_animado_hover else 120,
            ft.AnimationCurve.EASE_OUT,
        ),
        on_hover=hover,
        on_click=pulsar,
        disabled=not habilitado,
        opacity=(
            1
            if habilitado
            else opacidad_deshabilitado
        ),
        data={
            "accion": accion,
            "opacidad_deshabilitado": opacidad_deshabilitado,
        },
        content=fila_contenido,
    )

    return boton


def aplicar_expansion_hover(control, escala=1.08, escala_reposo=1):
    """Expande la cápsula completa sin alterar su color ni su sombra."""
    estado = {"hover": False}
    if isinstance(control.data, dict):
        control.data["_estado_expansion_hover"] = estado
    hover_anterior = control.on_hover
    control.animate_scale = ft.Animation(180, ft.AnimationCurve.EASE_OUT_CUBIC)

    def hover(e):
        if hover_anterior is not None:
            hover_anterior(e)
        estado["hover"] = e.data is True or e.data == "true"
        if control.disabled:
            return
        reposo = escala_reposo() if callable(escala_reposo) else escala_reposo
        control.scale = escala if estado["hover"] else reposo
        _actualizar_si_montado(control)

    control.on_hover = hover
    return estado


def asignar_accion_burbuja(
    boton,
    accion,
):
    if not isinstance(boton.data, dict):
        boton.data = {}

    boton.data["accion"] = accion


def actualizar_estado_boton_burbuja(
    boton,
    habilitado,
):
    boton.disabled = not habilitado

    opacidad = 0.55

    try:
        opacidad = boton.data.get(
            "opacidad_deshabilitado",
            0.55,
        )
    except Exception:
        pass

    boton.opacity = (
        1
        if habilitado
        else opacidad
    )

    try:
        boton.update()
    except Exception:
        pass


def actualizar_texto_boton_burbuja(
    boton,
    texto,
):
    # Guardar confirmado: azul completo y texto blanco. Al editar se restaura
    # el vidrio original; el hook de CapsulaVidrio conserva el azul al actualizar.
    guardado = texto in {"Guardar", "Guardado"}
    conservar_original = getattr(boton, '_guardar_estilo_original', False)
    if (guardado or texto == "Guardar como") and not conservar_original:
        boton._guardado_azul = guardado
        if not hasattr(boton, '_paleta_antes_guardar'):
            boton._paleta_antes_guardar = getattr(boton, '_paleta_vidrio', None)
        boton._paleta_vidrio = ["#2563EB", "#2563EB", "#1D4ED8"] if guardado else boton._paleta_antes_guardar
        for control in boton.content.controls:
            if isinstance(control, (ft.Text, ft.Icon)):
                if not hasattr(control, '_color_antes_guardar'):
                    control._color_antes_guardar = control.color
                control.color = "#FFFFFF" if guardado else control._color_antes_guardar
        if isinstance(boton, CapsulaVidrio):
            boton._aplicar_tinte()
            # Aplica también antes del montaje inicial, sin esperar al hook.
            boton.before_update()
    for control in boton.content.controls:
        if isinstance(control, ft.Text):
            control.value = "Guardar" if guardado and not conservar_original else texto
            break
    try:
        boton.update()
    except RuntimeError:
        # Permite configurar el estado antes de montar el control en la página.
        pass


def aplicar_pulsacion_burbuja(
    control,
    accion,
):
    estado = {
        "pulsando": False,
        "hover": False,
        "fondo_base": None,
        "sombra_base": None,
    }

    control.scale = 1
    control.offset = ft.Offset(0, 0)
    control.animate_scale = ft.Animation(
        200,
        ft.AnimationCurve.EASE_IN_OUT,
    )
    control.animate_offset = ft.Animation(
        190,
        ft.AnimationCurve.EASE_IN_OUT,
    )
    control.animate = ft.Animation(
        180,
        ft.AnimationCurve.EASE_OUT,
    )

    def hover(e):
        if estado["pulsando"]:
            return

        if e.data == "true":
            estado["hover"] = True
            estado["fondo_base"] = control.bgcolor
            estado["sombra_base"] = control.shadow

            control.scale = 1.018
            control.offset = ft.Offset(0, -0.006)
            control.bgcolor = FONDO_HOVER
            control.shadow = ft.BoxShadow(
                blur_radius=18,
                spread_radius=0,
                color=SOMBRA_HOVER,
                offset=ft.Offset(0, 5),
            )
        else:
            estado["hover"] = False
            control.scale = 1
            control.offset = ft.Offset(0, 0)

            if estado["fondo_base"] is not None:
                control.bgcolor = estado["fondo_base"]

            control.shadow = estado["sombra_base"]

        control.update()

    async def pulsar(e):
        if estado["pulsando"]:
            return

        estado["pulsando"] = True

        if (
            estado["hover"]
            and estado["fondo_base"] is not None
        ):
            fondo_original = estado["fondo_base"]
        else:
            fondo_original = control.bgcolor

        sombra_original = control.shadow

        # Hundir
        control.scale = 0.985
        control.offset = ft.Offset(0, 0.008)
        control.bgcolor = FONDO_PULSADO
        control.shadow = ft.BoxShadow(
            blur_radius=5,
            spread_radius=0,
            color=SOMBRA_PULSADA,
            offset=ft.Offset(0, 1),
        )
        control.update()

        await asyncio.sleep(0.075)

        # Rebote
        control.scale = 1.01
        control.offset = ft.Offset(0, 0)
        control.bgcolor = FONDO_HOVER
        control.shadow = ft.BoxShadow(
            blur_radius=18,
            spread_radius=0,
            color=SOMBRA_HOVER,
            offset=ft.Offset(0, 5),
        )
        control.update()

        await asyncio.sleep(0.085)

        # Restaurar antes de ejecutar la acción
        control.scale = 1
        control.bgcolor = fondo_original
        control.shadow = sombra_original
        control.update()

        if accion is not None:
            resultado = accion(e)
            await _esperar(resultado)

        # La acción puede haber cambiado el estilo seleccionado.
        estado["fondo_base"] = control.bgcolor
        estado["sombra_base"] = control.shadow
        estado["pulsando"] = False

    control.on_hover = hover
    control.on_click = pulsar

    return control
