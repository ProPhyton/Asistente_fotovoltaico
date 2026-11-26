"""Diálogos compartidos: confirmar borrados y explicar cambios pendientes."""
import asyncio
import inspect
from types import SimpleNamespace
import flet as ft
from ui.estilos import CapsulaVidrio


def avisar_cambios_sin_guardar(page, apartados):
    """Aviso lateral temporal; informa sin bloquear la navegación."""
    mensaje = 'Cambios pendientes: ' + ', '.join(apartados) + '. Se usarán los últimos datos guardados.'
    existente = getattr(page, '_aviso_cambios_sin_guardar', None)
    if isinstance(existente, ft.SnackBar) and existente.open:
        existente.data['mensaje'].value = mensaje
        existente.data['mensaje'].update()
        return existente
    if existente is not None and existente.open:
        existente.open = False
        existente.update()

    def liberar(e):
        if getattr(page, '_aviso_cambios_sin_guardar', None) is aviso:
            page._aviso_cambios_sin_guardar = None

    def vigente():
        return getattr(page, '_aviso_cambios_sin_guardar', None) is aviso and aviso.open

    async def cerrar(e=None):
        if not vigente() or aviso.data.get('cerrando'):
            return
        aviso.data['cerrando'] = True
        vidrio.opacity = 0
        vidrio.offset = ft.Offset(0.08, 0)
        vidrio.scale = 0.98
        vidrio.update()
        await asyncio.sleep(0.24)
        if vigente():
            aviso.open = False
            aviso.update()
            liberar(None)

    async def animar():
        await asyncio.sleep(0.04)
        if not vigente():
            return
        vidrio.opacity = 1
        vidrio.offset = ft.Offset(0, 0)
        vidrio.scale = 1
        vidrio.update()
        await asyncio.sleep(4.1)
        await cerrar()

    def mostrar(e):
        if aviso.data.get('animacion_iniciada'):
            return
        aviso.data['animacion_iniciada'] = True
        page.run_task(animar)

    texto = ft.Text(mensaje, size=13, color='#173B70')
    vidrio = CapsulaVidrio(
        key='vidrio_aviso_lateral', padding=16, border_radius=20,
        conservar_borde=True, border=ft.Border.all(1, '#B8FFFFFF'),
        paleta_vidrio=['#C9FFFFFF', '#A6DCEBFF', '#B8EDE9FE'],
        opacity=0, offset=ft.Offset(0.12, 0), scale=0.96,
        animate_opacity=ft.Animation(240, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(320, ft.AnimationCurve.EASE_OUT_CUBIC),
        animate_scale=ft.Animation(320, ft.AnimationCurve.EASE_OUT_CUBIC),
        content=ft.Row(controls=[
            ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color='#4F46E5', size=23),
            ft.Column(expand=True, spacing=4, tight=True, controls=[
                ft.Text('Cambios sin guardar', size=14, weight=ft.FontWeight.BOLD, color='#173B70'),
                texto,
            ]),
            ft.IconButton(icon=ft.Icons.CLOSE_ROUNDED, icon_size=18, icon_color='#52657A',
                          tooltip='Cerrar aviso', width=30, height=30, padding=0, on_click=cerrar),
        ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.START),
    )

    ancho = float(getattr(page, 'width', None) or 1200)
    aviso = ft.SnackBar(
        key='aviso_lateral_cambios',
        content=vidrio,
        data={'mensaje': texto, 'cerrando': False, 'animacion_iniciada': False},
        behavior=ft.SnackBarBehavior.FLOATING,
        margin=ft.Margin(left=max(16, ancho - 380), right=16, top=0, bottom=90),
        padding=0, bgcolor='#00000000', elevation=0,
        shape=ft.RoundedRectangleBorder(radius=20),
        duration=4500, persist=False, show_close_icon=False,
        on_dismiss=liberar, on_visible=mostrar,
    )
    page._aviso_cambios_sin_guardar = aviso
    try:
        page.show_dialog(aviso)
    except Exception:
        liberar(None)
        raise
    return aviso


async def confirmar_eliminacion(page, detalle="Se eliminarán los datos de este apartado.", boton=None):
    """Espera una elección explícita; cancelar o cerrar nunca ejecuta el borrado."""
    if boton is not None and isinstance(boton.data, dict) and boton.data.pop('_borrado_confirmado', False):
        return True
    respuesta = asyncio.get_running_loop().create_future()
    def elegir(valor):
        def click(e):
            # Resuelve la decisión antes de cerrar: on_dismiss no puede
            # convertir una confirmación explícita en una cancelación.
            if not respuesta.done():
                respuesta.set_result(valor)
            page.pop_dialog()
        return click
    def cerrar(e):
        if not respuesta.done():
            respuesta.set_result(False)
    page.show_dialog(ft.AlertDialog(
        modal=True, title=ft.Text("¿Seguro que quieres eliminar?"),
        content=ft.Text(detalle), on_dismiss=cerrar,
        actions=[
            ft.TextButton(content=ft.Text("Cancelar"), on_click=elegir(False)),
            ft.TextButton(content=ft.Text("Eliminar", color="#DC2626"), on_click=elegir(True)),
        ],
    ))
    return await respuesta


def mini_confirmacion_eliminar(boton, detalle="¿Eliminar estos datos?"):
    """Menú nativo anclado a la cápsula: no oscurece ni bloquea la pantalla.

    El botón original mantiene sus referencias y animaciones. Solo «Eliminar»
    ejecuta su callback; cancelar o pulsar fuera del menú no modifica los datos.
    """
    if hasattr(boton, '_menu_confirmacion'):
        return boton._menu_confirmacion
    accion = boton.on_click
    boton.on_click = None

    async def confirmar(e):
        if boton.disabled:
            return
        if not isinstance(boton.data, dict):
            boton.data = {}
        boton.data['_borrado_confirmado'] = True
        try:
            resultado = accion(SimpleNamespace(control=boton, data=None))
            if inspect.isawaitable(resultado):
                await resultado
        finally:
            boton.data.pop('_borrado_confirmado', None)

    def fila_vidrio(texto, icono, color, accion=None):
        # El menú nativo no dibuja fondo: el desenfoque y los reflejos
        # pertenecen a la propia cápsula, dejando ver lo que hay detrás.
        superficie = CapsulaVidrio(
            width=144, height=36, border_radius=18, padding=10,
            conservar_borde=True, border=ft.Border.all(1, '#DFFFFFFF'),
            paleta_vidrio=['#CFFFFFFF', '#91FFFFFF', '#AFF1F5FF'],
            content=ft.Row([
                ft.Icon(icono, size=17, color=color),
                ft.Text(texto, size=12, weight=ft.FontWeight.W_600, color=color),
            ], spacing=8),
        )
        return ft.PopupMenuItem(content=superficie, height=40, padding=0, on_click=accion)

    menu = ft.PopupMenuButton(
        key='confirmar_' + str(boton.key or id(boton)),
        content=boton, width=boton.width, height=boton.height,
        # La cadena vacía suprime el tooltip automático «Mostrar menú».
        padding=0, menu_padding=4, bgcolor='#00000000', tooltip='',
        size_constraints=ft.BoxConstraints(min_width=152, max_width=152),
        enable_feedback=False,
        style=ft.ButtonStyle(overlay_color='#00000000'),
        elevation=0, shadow_color='#00000000',
        shape=ft.RoundedRectangleBorder(radius=22),
        menu_position=ft.PopupMenuPosition.UNDER,
        items=[
            fila_vidrio('Cancelar', ft.Icons.CLOSE_ROUNDED, '#475569'),
            fila_vidrio('Sí, eliminar', ft.Icons.DELETE_OUTLINE, '#DC2626', confirmar),
        ],
    )
    # Tema local: elimina la capa gris de hover y la tinta de pulsación
    # únicamente en este mini popup, conservando el vidrio de sus opciones.
    contenedor_menu = ft.Container(
        content=menu, width=boton.width, height=boton.height,
        # El envoltorio participa en el reparto de ancho igual que el botón.
        expand=boton.expand,
        theme=ft.Theme(hover_color='#00000000', highlight_color='#00000000',
                       splash_color='#00000000'),
    )
    boton.tooltip = None
    boton._menu_confirmacion = contenedor_menu
    return contenedor_menu


def aplicar_hover_papelera(boton):
    """Aspecto único de todas las papeleras: relleno rojo y expansión suave."""
    if not isinstance(boton.data, dict):
        boton.data = {}
    icono = boton.content.controls[0]
    icono.color = '#DC2626'
    icono.animate_scale = ft.Animation(230, ft.AnimationCurve.EASE_OUT_CUBIC)
    icono.animate_rotation = ft.Animation(220, ft.AnimationCurve.EASE_OUT_CUBIC)
    hover_previo = boton.on_hover
    def hover(e):
        encima = e.data is True or str(e.data).lower() == 'true'
        boton.data['hover_papelera'] = encima
        if boton.data.get('animando_papelera'):
            return
        if hover_previo:
            hover_previo(e)
        icono.icon = ft.Icons.DELETE if encima else ft.Icons.DELETE_OUTLINE
        icono.color = '#DC2626'
        icono.scale = 1.32 if encima else 1
        boton.scale = 1.05 if encima else 1
        boton.border = None
        boton.update()
    boton.on_hover = hover


async def animar_papelera(boton, accion, evento):
    """Pulso de borrado compartido; la confirmación se realiza antes de entrar."""
    if boton.data.get('animando_papelera'):
        return
    boton.data['animando_papelera'] = True
    icono = boton.content.controls[0]
    def refrescar():
        try:
            boton.update()
        except RuntimeError:
            pass
    try:
        icono.icon = ft.Icons.DELETE
        icono.color = '#DC2626'
        icono.rotate = -0.28
        icono.scale = 1.65
        boton.scale = 1.08
        boton.border = None
        refrescar()
        await asyncio.sleep(0.15)
        icono.rotate = 0
        icono.scale = 1.18
        refrescar()
        resultado = accion(evento)
        if inspect.isawaitable(resultado):
            await resultado
        await asyncio.sleep(0.16)
    finally:
        boton.data['animando_papelera'] = False
        encima = boton.data.get('hover_papelera', False)
        icono.icon = ft.Icons.DELETE if encima else ft.Icons.DELETE_OUTLINE
        icono.color = '#DC2626'
        icono.scale = 1.32 if encima else 1
        icono.rotate = 0
        boton.scale = 1.05 if encima else 1
        refrescar()
