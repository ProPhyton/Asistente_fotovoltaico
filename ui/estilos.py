# ESTILO VISUAL COMPARTIDO
# Agrupa colores y sombras reutilizables para conservar la coherencia entre apartados.

import flet as ft


# Cristal blanco con un matiz muy suave del símbolo que contiene.
FONDO_ICONO_TRANSLUCIDO = "#30FFFFFF"


def degradado_icono_translucido(color):
    """Reflejos blancos y un toque de color al 10 %, sin fondo sólido."""
    matiz = '#20FFFFFF'
    if color:
        rgb = str(color).lstrip('#')[-6:]
        try:
            canales = [int(rgb[i:i + 2], 16) for i in (0, 2, 4)]
            # Los iconos grises/deshabilitados mantienen el cristal neutro.
            if max(canales) - min(canales) > 12:
                matiz = '#1A' + rgb
        except ValueError:
            pass
    return ft.LinearGradient(
        begin=ft.Alignment.TOP_LEFT,
        end=ft.Alignment.BOTTOM_RIGHT,
        colors=["#CCFFFFFF", "#40FFFFFF", matiz, "#90FFFFFF"],
        stops=[0.0, 0.32, 0.70, 1.0],
    )


def sombra_vidrio_icono():
    """Relieve neutro y reflejos interiores; no proyecta el color del símbolo."""
    return [
        ft.BoxShadow(blur_radius=10, color="#0F000000", offset=ft.Offset(0, 2)),
        ft.BoxShadow(blur_radius=2, color="#E0FFFFFF", offset=ft.Offset(-1, -1),
                     blur_style=ft.BlurStyle.INNER),
        ft.BoxShadow(blur_radius=2, color="#06000000", offset=ft.Offset(1, 1),
                     blur_style=ft.BlurStyle.INNER),
    ]


def aplicar_vidrio_icono(control):
    """Vidrio real sobre lo que hay detrás, sin desenfocar el símbolo.

    Una capa blanca por sí sola parecía un relleno mate. Se combina baja
    opacidad con desenfoque del fondo y reflejos; el recorte sigue el radio
    del círculo para evitar que el filtro se vea como un rectángulo.
    """
    control.bgcolor = FONDO_ICONO_TRANSLUCIDO
    # Respeta el acento explícito de los títulos, incluso si el símbolo está
    # en otra capa. Los círculos sin acento lo toman del icono interior.
    gradiente = control.gradient
    neutro = degradado_icono_translucido(None)
    if gradiente is None or getattr(gradiente, 'colors', None) == neutro.colors:
        color = control.content.color if isinstance(control.content, ft.Icon) else None
        gradiente = degradado_icono_translucido(color)
    control.gradient = gradiente
    control.blur = ft.Blur(7, 7)
    control.clip_behavior = ft.ClipBehavior.ANTI_ALIAS
    control.border = None
    control.shadow = sombra_vidrio_icono()
    return control

# Este estilo se aplica expresamente a las cápsulas; los paneles, campos
# y selectores conservan su presentación original.
def _borde_de_seleccion(borde):
    """Conserva acentos de selección/error; elimina solo los contornos neutros."""
    if borde is None:
        return False
    for lado in ('left', 'right', 'top', 'bottom', 'start', 'end'):
        color = getattr(getattr(borde, lado, None), 'color', None)
        if not color:
            continue
        texto = str(color).lstrip('#')[-6:]
        try:
            canales = [int(texto[i:i + 2], 16) for i in (0, 2, 4)]
        except ValueError:
            # Los colores semánticos con nombre también se conservan.
            return str(color).lower() not in ('white', 'black', 'grey', 'gray', 'transparent')
        if max(canales) - min(canales) > 70:
            return True
    return False


def _pintar_superficie_vidrio(control):
    """Solo presentación: no cambia acciones, medidas, textos ni valores."""
    control.bgcolor = FONDO_ICONO_TRANSLUCIDO
    control.gradient = degradado_icono_translucido(None)
    # El filtro desenfoca el fondo, no el contenido de la tarjeta.
    control.blur = ft.Blur(6, 6)
    control.clip_behavior = ft.ClipBehavior.ANTI_ALIAS
    if not getattr(control, '_conservar_borde_vidrio', False) and not _borde_de_seleccion(control.border):
        control.border = None
    control.shadow = [
        ft.BoxShadow(blur_radius=2, color='#C8FFFFFF', offset=ft.Offset(-1, -1),
                     blur_style=ft.BlurStyle.INNER),
        ft.BoxShadow(blur_radius=2, color='#03000000', offset=ft.Offset(1, 1),
                     blur_style=ft.BlurStyle.INNER),
    ]



class CapsulaVidrio(ft.Container):
    """Cápsulas de acción con vidrio también después de cambiar de estado.

    Usa el hook público de Flet para que los callbacks existentes puedan seguir
    animando el control sin devolverlo a un fondo opaco. No solicita updates ni
    reconstruye el árbol; conserva los manejadores y los datos del contenedor.
    """
    def __init__(self, *args, conservar_borde=False, tinte=None, paleta_vidrio=None, **kwargs):
        self._conservar_borde_vidrio = conservar_borde
        self._tinte_vidrio = tinte
        # Una paleta opcional permite destacar una acción sin cambiar las demás cápsulas.
        self._paleta_vidrio = paleta_vidrio
        super().__init__(*args, **kwargs)
        _pintar_superficie_vidrio(self)
        self._aplicar_tinte()

    def _aplicar_tinte(self):
        if self._tinte_vidrio:
            # Tinte ligado al acento de esta cápsula; el reflejo blanco evita
            # el relleno marfil uniforme del menú.
            color = str(self._tinte_vidrio).lstrip('#')[-6:]
            self.bgcolor = FONDO_ICONO_TRANSLUCIDO
            self.gradient = ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                colors=['#E8FFFFFF', '#42' + color, '#5C' + color],
                stops=[0.0, 0.55, 1.0],
            )

        if self._paleta_vidrio:
            # Se reaplica tras cada actualización para conservar el color al pulsar o cargar.
            self.gradient = ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                colors=self._paleta_vidrio,
                stops=[0.0, 0.55, 1.0],
            )

    def before_update(self):
        _pintar_superficie_vidrio(self)
        self._aplicar_tinte()
        if getattr(self, '_guardado_azul', False):
            # Un relleno opaco evita que el vidrio aclare el azul confirmado.
            self.gradient = None
            self.bgcolor = '#FF2563EB'
            self.blur = None
            self.shadow = None
        # Las cápsulas que optan por este efecto conservan el contorno correcto
        # incluso si el cursor sale mientras termina la animación de un clic.
        if hasattr(self, '_borde_segun_cursor'):
            self.border = self._borde_segun_cursor()

    def activar_contorno_hover(self, color):
        encima = False
        hover_previo = self.on_hover
        self._conservar_borde_vidrio = True
        self._borde_segun_cursor = lambda: ft.Border.all(
            1.6, color if encima and not self.disabled else '#00000000')
        self.border = self._borde_segun_cursor()

        def al_pasar(e):
            nonlocal encima
            encima = str(e.data).lower() == 'true'
            self.border = self._borde_segun_cursor()
            if hover_previo:
                hover_previo(e)
            else:
                self.update()

        self.on_hover = al_pasar


def aplicar_borde_hover(control, color='#80A3B8CC', seleccionado=None, color_seleccionado=None,
                        color_reposo='#00000000'):
    """Aparece solo el contorno: no escala, mueve ni vuelve a maquetar el texto.

    El grosor se reserva incluso cuando el borde es transparente. Cambiar solo
    su color evita los saltos de contenido al entrar o salir con el cursor.
    Devuelve el refresco para actualizar también la selección de un perfil.
    """
    if isinstance(control, CapsulaVidrio):
        control._conservar_borde_vidrio = True
    estado = {'hover': False}
    control.animate = ft.Animation(220, ft.AnimationCurve.EASE_OUT)

    def actualizar():
        activo = seleccionado() if seleccionado else False
        tono = (color_seleccionado or color) if activo else color_reposo
        if estado['hover'] and not control.disabled:
            tono = color
        control.border = ft.Border.all(1.5, tono)

    def hover(e):
        estado['hover'] = e.data is True or e.data == 'true'
        actualizar()
        try:
            control.update()
        except RuntimeError as error:
            if 'Control must be added to the page first' not in str(error):
                raise

    control.on_hover = hover
    actualizar()
    return actualizar


# Paleta de Colores
COLOR_FONDO_APP = "#F3F4F6"
COLOR_FONDO_PANEL = ft.Colors.WHITE
COLOR_TITULO = "#1E3A8A"
COLOR_SUBTITULO = "#6B7280"
COLOR_TEXTO_ESTADO = "#6B7280"
COLOR_EXITO = "#059669"
COLOR_ERROR = "#DC2626"
COLOR_FONDO_INPUT = "#F3F4F6"
COLOR_FONDO_RESULTADO = "#ECFDF5"
COLOR_BORDE_RESULTADO = "#10B981"
COLOR_TEXTO_RESULTADO = "#065F46"

# Botones
COLOR_BTN_MAPA = "#2563EB"
COLOR_BTN_CAPTURAR = "#0284C7"
COLOR_BTN_SIMULAR = "#F59E0B"

def obtener_sombra_panel():
    return ft.BoxShadow(
        blur_radius=15, 
        spread_radius=1, 
        color="#D1D5DB", 
        offset=ft.Offset(0, 4)
    )
