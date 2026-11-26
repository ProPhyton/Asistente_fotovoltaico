from ui.acciones_datos import confirmar_eliminacion, mini_confirmacion_eliminar, aplicar_hover_papelera, animar_papelera
# PASO 1: UBICACIÓN Y MEDICIÓN DEL TEJADO
# Conecta el mapa con los campos de dirección y coordenadas, y permite marcar o mover cuatro vértices.
# Guarda la geometría obtenida en datos['ubicacion'] para los pasos posteriores.

import asyncio
import math
import copy
from core.ranura_guardado import invalidar_instalacion

import flet as ft
from ui.estilos import CapsulaVidrio, degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono
import flet_map as ftm


from pasos.tejado import (
    calcular_area,
    calcular_dimensiones,
    ordenar_puntos_perimetro,
)


from pasos.geocodificacion import (
    buscar_coordenadas,
    obtener_direccion,
)


from ui.botones_burbuja import (
    crear_boton_burbuja,
    actualizar_estado_boton_burbuja,
    actualizar_texto_boton_burbuja,
)


# ==============================================================
# CONFIGURACIÓN
# ==============================================================

SATELITE = (
    "https://server.arcgisonline.com/"
    "ArcGIS/rest/services/"
    "World_Imagery/MapServer/tile/{z}/{y}/{x}"
)


VERDE = "#16A34A"
VERDE_OSCURO = "#166534"
VERDE_CLARO = "#F0FDF4"

ROJO = "#DC2626"

TEXTO = "#1F2937"
GRIS = "#6B7280"

BORDE = "#E5E7EB"
BLANCO = "#FFFFFF"


# ==============================================================
# POSICIÓN INICIAL
# ==============================================================

LAT_INICIAL = 43.4623
LON_INICIAL = -3.8099


# ==============================================================
# TEJADO
# ==============================================================

NUM_PUNTOS = 4


# ==============================================================
# ALTURA DEL PASO 1
# ==============================================================
#
# Panel y mapa tienen la misma altura.
#
# ==============================================================

ALTO_ZONA = 760


# ==============================================================
# FUNCIONES SYNC / ASYNC
# ==============================================================

# ==============================================================
# PASO 1 · UBICACIÓN Y TEJADO
# ==============================================================

def mostrar_ubicacion(
    page,
    datos,
    siguiente,
    anterior,
):

    # Adapta el panel y el mapa al área visible de la ventana.
    ancho_ventana = float(getattr(page, "width", None) or 1280)
    alto_ventana = float(getattr(page, "height", None) or (ALTO_ZONA + 100))
    ancho_panel = min(
        430,
        max(340, 340 + max(0, ancho_ventana - 1280) * 0.12),
    )
    alto_zona = min(1000, max(640, alto_ventana - 60))

    # ==========================================================
    # DATOS GUARDADOS
    # ==============================================================

    ubicacion = datos.setdefault(
        "ubicacion",
        {},
    )


    lat_guardada = ubicacion.get(
        "latitud"
    )


    lon_guardada = ubicacion.get(
        "longitud"
    )


    lat_mapa = (

        lat_guardada

        if lat_guardada is not None

        else LAT_INICIAL
    )


    lon_mapa = (

        lon_guardada

        if lon_guardada is not None

        else LON_INICIAL
    )


    puntos = list(

        ubicacion.get(
            "puntos_tejado"
        )

        or []
    )
    animar_mapa_cargado = bool(
        datos.pop("_animar_mapa_al_cargar", False)
    ) and len(puntos) == NUM_PUNTOS


    # ==========================================================
    # ESTADO INTERNO
    # ==============================================================

    estado = {

        "bloqueada": (

            lat_guardada is not None

            and

            lon_guardada is not None
        ),


        "midiendo":
            False,

        "ajustando_vertices": False,

        "vertice_en_arrastre": None,

        "posicion_inicial_arrastre": None,

        "revision_ubicacion":
            0,

        "info_tejado":
            None,

        "zoom_mapa":
            18.0,
    }


    # ==========================================================
    # CAMPOS
    # ==============================================================

    estilo_campo_ubicacion = {
        "label_style": ft.TextStyle(
            size=15,
            weight=ft.FontWeight.W_700,
            color="#1F2937",
        ),
        "border_width": 2.4,
        "border_color": "#52657A",
        "focused_border_width": 3.0,
        "focused_border_color": VERDE,
    }

    direccion = ft.TextField(

        label="Buscar dirección",


        value=ubicacion.get(
            "direccion",
            "",
        ),

        expand=True,

        border_radius=12,
        **estilo_campo_ubicacion,
    )


    campo_lat = ft.TextField(

        label="Latitud",


        value=(
            f"{lat_mapa:.6f}"
        ),


        expand=True,


        border_radius=12,
        **estilo_campo_ubicacion,
    )


    campo_lon = ft.TextField(

        label="Longitud",


        value=(
            f"{lon_mapa:.6f}"
        ),


        expand=True,


        border_radius=12,
        **estilo_campo_ubicacion,
    )


    # ==========================================================
    # TEXTOS DE ESTADO
    # ==============================================================

    texto_estado = ft.Text(

        (
            "Ubicación seleccionada correctamente."

            if estado["bloqueada"]

            else

            ""
        ),


        size=11,


        color=(

            VERDE

            if estado["bloqueada"]

            else GRIS
        ),
    )


    # ----------------------------------------------------------
    # Hemos hecho estos textos más pequeños.
    # ----------------------------------------------------------

    texto_puntos = ft.Text(
        "",
        size=10,
        color=GRIS,
    )


    texto_area = ft.Text(

        "",

        size=14,

        weight=(
            ft.FontWeight.BOLD
        ),

        color=VERDE_OSCURO,
    )


    texto_dimensiones = ft.Column(
        controls=[
            ft.Text("", size=11, color=GRIS),
            ft.Text("", size=11, color=GRIS),
        ],
        spacing=2,
        tight=True,
    )


    # ==========================================================
    # AVISO DE MEDICIÓN SOBRE EL MAPA
    # ==============================================================

    texto_aviso = ft.Text(

        "",

        size=13,

        weight=(
            ft.FontWeight.W_600
        ),

        color=VERDE_OSCURO,

        text_align=(
            ft.TextAlign.CENTER
        ),
    )


    aviso = ft.Container(

        visible=False,


        opacity=0,


        scale=0.92,


        padding=ft.Padding(
            left=18,
            right=18,
            top=10,
            bottom=10,
        ),


        bgcolor=VERDE_CLARO,


        border=ft.Border.all(
            1,
            "#86EFAC",
        ),


        border_radius=22,


        shadow=ft.BoxShadow(

            blur_radius=14,

            spread_radius=0,

            color="#1816A34A",

            offset=ft.Offset(
                0,
                3,
            ),
        ),


        animate_opacity=ft.Animation(
            180,
            ft.AnimationCurve.EASE_OUT,
        ),


        animate_scale=ft.Animation(
            180,
            ft.AnimationCurve.EASE_OUT,
        ),


        content=ft.Row(

            controls=[

                ft.Icon(
                    ft.Icons.TOUCH_APP_OUTLINED,
                    color=VERDE,
                    size=18,
                ),


                texto_aviso,
            ],


            spacing=7,


            alignment=(
                ft.MainAxisAlignment.CENTER
            ),
        ),
    )


    # ==========================================================
    # CAPAS DEL MAPA
    # ==============================================================

    capa_poligono = (
        ftm.PolygonLayer(
            polygons=[],
        )
    )


    capa_linea = (
        ftm.PolylineLayer(
            polylines=[],
        )
    )


    capa_marcadores = (
        ftm.MarkerLayer(
            markers=[],
        )
    )


    capa_info = (
        ftm.MarkerLayer(
            markers=[],
        )
    )


    # ==========================================================
    # MAPA
    # ==============================================================

    mapa = ftm.Map(

        expand=True,


        initial_center=(

            ftm.MapLatitudeLongitude(

                latitude=lat_mapa,

                longitude=lon_mapa,
            )
        ),


        initial_zoom=18,


        min_zoom=3,


        max_zoom=23,


        interaction_configuration=(

            ftm.InteractionConfiguration(

                flags=(

                    ftm.InteractionFlag.DRAG

                    |

                    ftm.InteractionFlag.PINCH_ZOOM

                    |

                    ftm.InteractionFlag.DOUBLE_TAP_ZOOM

                    |

                    ftm.InteractionFlag.SCROLL_WHEEL_ZOOM
                ),


                scroll_wheel_velocity=0.01,
            )
        ),


        layers=[

            ftm.TileLayer(
                url_template=SATELITE,
            ),

            capa_poligono,

            capa_linea,

            capa_marcadores,

            capa_info,
        ],
    )

    interaccion_mapa_normal = mapa.interaction_configuration


    # ==========================================================
    # CONTENEDOR DEL MAPA
    # ==============================================================

    contenedor_mapa = ft.Container(

        height=alto_zona,


        border_radius=20,


        border=ft.Border.all(
            2,
            BORDE,
        ),


        clip_behavior=(
            ft.ClipBehavior.ANTI_ALIAS
        ),


        animate=ft.Animation(
            180,
            ft.AnimationCurve.EASE_OUT,
        ),
    )


    # ==========================================================
    # MARCADOR DE UBICACIÓN
    # ==============================================================

    def crear_marcador_ubicacion():

        if not estado[
            "bloqueada"
        ]:

            return None


        return ftm.Marker(

            coordinates=(

                ftm.MapLatitudeLongitude(

                    latitude=float(
                        campo_lat.value
                    ),

                    longitude=float(
                        campo_lon.value
                    ),
                )
            ),


            width=40,


            height=40,


            content=ft.Icon(

                ft.Icons.LOCATION_ON,

                color=ROJO,

                size=38,
            ),
        )


    # ==========================================================
    # MARCADOR DE VÉRTICE
    # ==============================================================

    def crear_marcador_punto(numero, latitud, longitud):
        modo_ajuste = estado["ajustando_vertices"]
        tamano_marcador = 42 if modo_ajuste else 34
        contenido_punto = ft.GestureDetector(
            mouse_cursor=(
                ft.MouseCursor.GRAB
                if modo_ajuste
                else ft.MouseCursor.BASIC
            ),
            on_pan_start=(
                lambda e, indice=numero - 1: iniciar_arrastre_vertice(indice)
                if estado["ajustando_vertices"]
                else None
            ),
            on_pan_update=(
                lambda e, indice=numero - 1: mover_arrastre_vertice(indice, e)
                if estado["ajustando_vertices"]
                else None
            ),
            on_pan_end=(
                lambda e, indice=numero - 1: terminar_arrastre_vertice(indice)
                if estado["ajustando_vertices"]
                else None
            ),
            content=ft.Container(
                width=34 if modo_ajuste else 29,
                height=34 if modo_ajuste else 29,
                bgcolor=VERDE_OSCURO if modo_ajuste else VERDE,
                border_radius=20,
                border=ft.Border.all(2, BLANCO),
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    str(numero),
                    size=12 if modo_ajuste else 11,
                    color=BLANCO,
                    weight=ft.FontWeight.BOLD,
                ),
            ),
        )
        return ftm.Marker(

            coordinates=(

                ftm.MapLatitudeLongitude(
                    latitude=latitud,
                    longitude=longitud,
                )
            ),


            width=tamano_marcador,


            height=tamano_marcador,


            content=contenido_punto,
        )


    # ==========================================================
    # CENTRO DEL TEJADO
    # ==============================================================

    def centro_tejado():

        if not puntos:
            return None


        latitud = (

            sum(
                punto[0]
                for punto in puntos
            )

            /

            len(puntos)
        )


        longitud = (

            sum(
                punto[1]
                for punto in puntos
            )

            /

            len(puntos)
        )


        return (
            latitud,
            longitud,
        )


    async def animar_hacia_tejado_cargado():
        """Encuadra y acerca suavemente el mapa al tejado restaurado."""
        if not puntos:
            return

        latitudes = [float(punto[0]) for punto in puntos]
        longitudes = [float(punto[1]) for punto in puntos]
        lat_min, lat_max = min(latitudes), max(latitudes)
        lon_min, lon_max = min(longitudes), max(longitudes)

        # Calcula el zoom que permite mostrar todos los vértices con un margen
        # pequeño. La proyección coincide con la usada por los mapas web.
        def y_mercator(latitud):
            latitud = max(-85.05112878, min(85.05112878, latitud))
            radianes = math.radians(latitud)
            return (1.0 - math.asinh(math.tan(radianes)) / math.pi) / 2.0

        x_min = (lon_min + 180.0) / 360.0
        x_max = (lon_max + 180.0) / 360.0
        y_min = y_mercator(lat_max)
        y_max = y_mercator(lat_min)
        rango_x = max(x_max - x_min, 1e-9)
        rango_y = max(y_max - y_min, 1e-9)

        ancho_mapa_estimado = max(
            360.0,
            ancho_ventana - (290 + 1 + 50 + ancho_panel + 18),
        )
        alto_mapa_estimado = max(360.0, alto_zona - 100.0)
        ancho_util = ancho_mapa_estimado * 0.84
        alto_util = alto_mapa_estimado * 0.84
        zoom_x = math.log2(ancho_util / (256.0 * rango_x))
        zoom_y = math.log2(alto_util / (256.0 * rango_y))
        # Esta distancia se aproxima al encuadre de referencia: el tejado queda
        # claramente visible con algo de contexto alrededor, sin llenar todo el mapa.
        zoom_encuadre = max(3.0, min(21.7, zoom_x, zoom_y))

        centro_x = (x_min + x_max) / 2.0
        centro_y = (y_min + y_max) / 2.0
        centro_lat = math.degrees(
            math.atan(math.sinh(math.pi * (1.0 - 2.0 * centro_y)))
        )
        centro_lon = centro_x * 360.0 - 180.0

        # Espera a que la pantalla del paso 1 esté montada antes de mover la cámara.
        await asyncio.sleep(0.35)
        try:
            await mapa.move_to(
                destination=ftm.MapLatitudeLongitude(
                    latitude=centro_lat,
                    longitude=centro_lon,
                ),
                zoom=zoom_encuadre,
                animation_curve=ft.AnimationCurve.EASE_IN_OUT_SINE,
                animation_duration=ft.Duration(milliseconds=1800),
                cancel_ongoing_animations=True,
            )
        except RuntimeError:
            # El usuario pudo cambiar de pantalla mientras comenzaba la animación.
            return


    # ==========================================================
    # INFORMACIÓN DENTRO DEL TEJADO
    # ==============================================================

    def crear_info_tejado():

        if len(
            puntos
        ) != NUM_PUNTOS:

            return None


        centro = (
            centro_tejado()
        )


        if centro is None:
            return None


        area = (
            ubicacion.get(
                "area_tejado",
                0,
            )
            or 0
        )


        ancho = (
            ubicacion.get(
                "ancho_tejado",
                0,
            )
            or 0
        )


        alto = (
            ubicacion.get(
                "alto_tejado",
                0,
            )
            or 0
        )

        info_existente = estado.get("info_tejado")
        if info_existente is not None:
            info_existente["area"].value = f"Área: {area:.2f} m²"
            info_existente["ancho"].value = (
                f"Ancho (lado corto): {ancho:.2f} m"
            )
            info_existente["alto"].value = (
                f"Alto (lado largo): {alto:.2f} m"
            )
            info_existente["marcador"].coordinates = (
                ftm.MapLatitudeLongitude(
                    latitude=centro[0],
                    longitude=centro[1],
                )
            )
            return info_existente["marcador"]


        # ------------------------------------------------------
        # También hacemos esta burbuja ligeramente más compacta.
        # ------------------------------------------------------

        texto_info_area = ft.Text(
            f"Área: {area:.2f} m²",
            size=11,
            weight=ft.FontWeight.BOLD,
            color=TEXTO,
            text_align=ft.TextAlign.CENTER,
        )
        texto_info_ancho = ft.Text(
            f"Ancho (lado corto): {ancho:.2f} m",
            size=9,
            color=GRIS,
            text_align=ft.TextAlign.CENTER,
        )
        texto_info_alto = ft.Text(
            f"Alto (lado largo): {alto:.2f} m",
            size=9,
            color=GRIS,
            text_align=ft.TextAlign.CENTER,
        )

        contenido_info = ft.Container(

            width=205,


            padding=ft.Padding(
                left=12,
                right=12,
                top=8,
                bottom=8,
            ),


            bgcolor="#EEFFFFFF",


            border_radius=14,


            border=ft.Border.all(
                1.5,
                VERDE,
            ),


            shadow=ft.BoxShadow(

                blur_radius=10,

                spread_radius=0,

                color="#28000000",

                offset=ft.Offset(
                    0,
                    2,
                ),
            ),


            content=ft.Column(

                controls=[

                    ft.Row(

                        controls=[

                            ft.Icon(
                                ft.Icons.CHECK_CIRCLE,
                                color=VERDE,
                                size=15,
                            ),


                            ft.Text(

                                "Tejado medido",

                                size=11,

                                weight=(
                                    ft.FontWeight.BOLD
                                ),

                                color=VERDE_OSCURO,
                            ),
                        ],


                        spacing=5,


                        alignment=(
                            ft.MainAxisAlignment.CENTER
                        ),
                    ),


                    texto_info_area,
                    texto_info_ancho,
                    texto_info_alto,


                ],


                spacing=2,


                horizontal_alignment=(
                    ft.CrossAxisAlignment.CENTER
                ),
            ),
        )


        marcador_info = ftm.Marker(

            coordinates=(

                ftm.MapLatitudeLongitude(

                    latitude=centro[0],

                    longitude=centro[1],
                )
            ),


            width=215,


            height=85,


            alignment=(
                ft.Alignment.CENTER
            ),


            content=contenido_info,
        )

        estado["info_tejado"] = {
            "marcador": marcador_info,
            "area": texto_info_area,
            "ancho": texto_info_ancho,
            "alto": texto_info_alto,
        }
        return marcador_info


    # ==========================================================
    # CONTINUAR
    # ==============================================================

    def continuar(e):

        if len(
            puntos
        ) != NUM_PUNTOS:

            texto_estado.value = (
                "Debes medir primero el tejado."
            )


            texto_estado.color = (
                ROJO
            )


            page.update()

            return


        siguiente()


    # ==========================================================
    # BOTÓN CONTINUAR
    # ==============================================================
    #
    # IMPORTANTE:
    #
    # Incluso desactivado tendrá 78 % de opacidad.
    #
    # Por tanto SIEMPRE será claramente visible.
    #
    # ==============================================================

    boton_continuar = (
        crear_boton_burbuja(

            texto="Continuar",


            icono=(
                ft.Icons.ARROW_FORWARD_ROUNDED
            ),


            accion=continuar,


            ancho=190,


            alto=58,


            color_texto=VERDE,

            feedback_click_suave=True,



            habilitado=(

                len(puntos)

                ==

                NUM_PUNTOS
            ),


            tamano_icono=20,


            tamano_texto=14,


            # Aunque esté bloqueado,
            # sigue siendo muy visible.
            opacidad_deshabilitado=0.78,
        )
    )


    # ==========================================================
    # ACTUALIZAR DATOS
    # ==============================================================

    # Sincroniza las medidas y coordenadas de trabajo con los datos compartidos del proyecto.
    ultima_ubicacion = copy.deepcopy(ubicacion)

    def actualizar_datos(actualizar_boton=True):
        nonlocal ultima_ubicacion

        numero_puntos = len(
            puntos
        )


        texto_puntos.value = (
            f"{numero_puntos}/4 vértices"
        )


        if numero_puntos == NUM_PUNTOS:

            ancho, alto = (
                calcular_dimensiones(
                    puntos
                )
            )


            # Usa el polígono real marcado sobre el mapa. Ancho × alto
            # sobredimensiona o reduce el área cuando el tejado está girado
            # o sus lados no forman un rectángulo perfecto.
            area = calcular_area(puntos)


            ubicacion.update({

                "puntos_tejado":
                    puntos.copy(),


                "area_tejado":
                    area,


                "ancho_tejado":
                    ancho,


                "alto_tejado":
                    alto,
            })


            texto_area.value = (
                f"Área: {area:.2f} m²"
            )


            texto_dimensiones.controls[0].value = (
                f"Ancho (lado corto): {ancho:.2f} m"
            )
            texto_dimensiones.controls[1].value = (
                f"Alto (lado largo): {alto:.2f} m"
            )

            tarjeta_medicion_mapa.visible = True
            tarjeta_medicion_mapa.opacity = 1
            tarjeta_medicion_mapa.scale = 1
            tarjeta_ajuste_mapa.visible = True
            texto_area_mapa.value = f"{area:.2f} m²"
            texto_ancho_mapa.value = f"Ancho corto: {ancho:.2f} m"
            texto_alto_mapa.value = f"Largo: {alto:.2f} m"


            if actualizar_boton:
                actualizar_estado_boton_burbuja(
                    boton_continuar,
                    True,
                )


        else:

            tarjeta_medicion_mapa.visible = False
            tarjeta_medicion_mapa.opacity = 0
            tarjeta_medicion_mapa.scale = 0.96
            tarjeta_ajuste_mapa.visible = False

            ubicacion.update({

                "puntos_tejado":
                    puntos.copy(),


                "area_tejado":
                    0.0,


                "ancho_tejado":
                    0.0,


                "alto_tejado":
                    0.0,
            })


            texto_area.value = (
                "Área: -- m²"
            )


            texto_dimensiones.controls[0].value = "Ancho (lado corto): -- m"
            texto_dimensiones.controls[1].value = "Alto (lado largo): -- m"


            if actualizar_boton:
                actualizar_estado_boton_burbuja(
                    boton_continuar,
                    False,
                )


        coordenadas = ('latitud', 'longitud')
        geometria = ('puntos_tejado', 'ancho_tejado', 'alto_tejado', 'area_tejado')
        cambio_ubicacion = any(ultima_ubicacion.get(k) != ubicacion.get(k) for k in coordenadas)
        if cambio_ubicacion or any(ultima_ubicacion.get(k) != ubicacion.get(k) for k in geometria):
            invalidar_instalacion(datos, solar=cambio_ubicacion)
        ultima_ubicacion = copy.deepcopy(ubicacion)

    # ==========================================================
    # REDIBUJAR MAPA
    # ==============================================================

    # Refresca los elementos gráficos del mapa para representar el estado actual de la medición.
    def redibujar():

        marcadores = []


        marcador_ubicacion = (
            crear_marcador_ubicacion()
        )


        if marcador_ubicacion:

            marcadores.append(
                marcador_ubicacion
            )


        marcadores_vertices = [
            crear_marcador_punto(numero, punto[0], punto[1])
            for numero, punto in enumerate(puntos, start=1)
        ]
        marcadores.extend(marcadores_vertices)


        capa_marcadores.markers = (
            marcadores
        )


        # ======================================================
        # COORDENADAS
        # ==============================================================

        puntos_contorno = (
            ordenar_puntos_perimetro(puntos)
            if len(puntos) == NUM_PUNTOS
            else puntos
        )

        coordenadas = [

            ftm.MapLatitudeLongitude(

                latitude=punto[0],

                longitude=punto[1],
            )

            for punto in puntos_contorno
        ]


        # ======================================================
        # POLÍGONO
        # ==============================================================

        capa_poligono.polygons = []


        if len(
            coordenadas
        ) >= 3:

            capa_poligono.polygons = [

                ftm.PolygonMarker(

                    coordinates=coordenadas,

                    color="#3316A34A",

                    border_color=VERDE,

                    border_stroke_width=4,
                )
            ]


        # ======================================================
        # LÍNEAS
        # ==============================================================

        capa_linea.polylines = []


        if len(
            coordenadas
        ) >= 2:

            coordenadas_linea = (

                coordenadas
                + [
                    coordenadas[0]
                ]

                if len(
                    coordenadas
                ) == NUM_PUNTOS

                else

                coordenadas
            )


            capa_linea.polylines = [

                ftm.PolylineMarker(

                    coordinates=(
                        coordenadas_linea
                    ),

                    color=VERDE,

                    stroke_width=4,

                    border_color=BLANCO,

                    border_stroke_width=1,
                )
            ]


        if len(puntos) == NUM_PUNTOS:
            # Las dimensiones se muestran en una tarjeta fija al lateral
            # del mapa para no cubrir el tejado medido.
            capa_info.markers = []
        else:
            capa_info.markers = []
            estado["info_tejado"] = None


    def iniciar_arrastre_vertice(indice):
        if not estado["ajustando_vertices"] or indice >= len(puntos):
            return
        estado["vertice_en_arrastre"] = indice
        estado["posicion_inicial_arrastre"] = tuple(puntos[indice])


    def mover_arrastre_vertice(indice, evento):
        if (
            not estado["ajustando_vertices"]
            or estado["vertice_en_arrastre"] != indice
            or not (0 <= indice < len(puntos))
        ):
            return

        desplazamiento = getattr(evento, "global_delta", None)
        if desplazamiento is None:
            desplazamiento = getattr(evento, "local_delta", None)
        if desplazamiento is None:
            return

        posicion_inicial = estado.get("posicion_inicial_arrastre")
        if posicion_inicial is None:
            return
        # Flet envía global_delta acumulado desde el inicio del gesto;
        # siempre proyectamos desde la posición inicial para evitar sumar
        # el desplazamiento varias veces en cada actualización.
        latitud, longitud = posicion_inicial
        zoom = float(estado.get("zoom_mapa", 18.0))
        metros_por_pixel = (
            2 * math.pi * 6378137.0 * max(0.01, math.cos(math.radians(latitud)))
            / (256 * (2 ** zoom))
        )
        delta_latitud = -(float(desplazamiento.y) * metros_por_pixel) / 111320.0
        cos_latitud = max(0.01, math.cos(math.radians(latitud)))
        delta_longitud = (
            float(desplazamiento.x) * metros_por_pixel
            / (111320.0 * cos_latitud)
        )
        nueva_latitud = max(-85.0, min(85.0, latitud + delta_latitud))
        nueva_longitud = max(-180.0, min(180.0, longitud + delta_longitud))
        puntos[indice] = (nueva_latitud, nueva_longitud)

        # Actualiza las capas sin recrear los marcadores durante el gesto,
        # para que el propio arrastre no pierda el control táctil.
        marcadores_actuales = list(capa_marcadores.markers or [])
        indice_marcador = indice + (1 if estado["bloqueada"] else 0)
        if indice_marcador < len(marcadores_actuales):
            marcadores_actuales[indice_marcador].coordinates = (
                ftm.MapLatitudeLongitude(
                    latitude=nueva_latitud,
                    longitude=nueva_longitud,
                )
            )
            capa_marcadores.markers = marcadores_actuales

        puntos_contorno = ordenar_puntos_perimetro(puntos)
        coordenadas = [
            ftm.MapLatitudeLongitude(latitude=p[0], longitude=p[1])
            for p in puntos_contorno
        ]
        if len(coordenadas) >= 3:
            capa_poligono.polygons = [
                ftm.PolygonMarker(
                    coordinates=coordenadas,
                    color="#3316A34A",
                    border_color=VERDE,
                    border_stroke_width=4,
                )
            ]
        if len(coordenadas) >= 2:
            capa_linea.polylines = [
                ftm.PolylineMarker(
                    coordinates=coordenadas + [coordenadas[0]],
                    color=VERDE,
                    stroke_width=4,
                    border_color=BLANCO,
                    border_stroke_width=1,
                )
            ]
        page.update(capa_marcadores, capa_poligono, capa_linea)


    def terminar_arrastre_vertice(indice):
        if estado["vertice_en_arrastre"] != indice:
            return

        area = calcular_area(puntos) if len(puntos) == NUM_PUNTOS else 0.0
        lados_validos = len(ordenar_puntos_perimetro(puntos)) == NUM_PUNTOS
        if not lados_validos or area < 0.5:
            posicion_inicial = estado.get("posicion_inicial_arrastre")
            if posicion_inicial is not None and 0 <= indice < len(puntos):
                puntos[indice] = posicion_inicial
                texto_estado.value = "Ese movimiento dejaría el tejado sin forma válida."
                texto_estado.color = ROJO

        estado["vertice_en_arrastre"] = None
        estado["posicion_inicial_arrastre"] = None
        actualizar_datos()
        redibujar()
        page.update()


    def alternar_ajuste_vertices(e):
        if len(puntos) != NUM_PUNTOS:
            texto_estado.value = "Mide primero las cuatro esquinas del tejado."
            texto_estado.color = ROJO
            page.update(texto_estado)
            return

        estado["ajustando_vertices"] = not estado["ajustando_vertices"]
        estado["vertice_en_arrastre"] = None
        mapa.interaction_configuration = (
            ftm.InteractionConfiguration(flags=ftm.InteractionFlag.NONE)
            if estado["ajustando_vertices"]
            else interaccion_mapa_normal
        )
        actualizar_texto_boton_burbuja(
            boton_ajustar_vertices,
            "Terminar ajuste" if estado["ajustando_vertices"] else "Ajustar vértices",
        )
        icono_boton_ajuste = boton_ajustar_vertices.content.controls[0]
        icono_boton_ajuste.icon = (
            ft.Icons.CHECK_CIRCLE_OUTLINE
            if estado["ajustando_vertices"]
            else ft.Icons.PAN_TOOL_OUTLINED
        )
        texto_estado.value = (
            "Arrastra una esquina numerada para ajustar el tejado."
            if estado["ajustando_vertices"]
            else "Ajuste del tejado guardado."
        )
        texto_estado.color = VERDE
        tarjeta_ajuste_mapa.bgcolor = (
            "#E8F5EC" if estado["ajustando_vertices"] else "#F7FFFFFF"
        )
        redibujar()
        page.update()


    def desactivar_ajuste_vertices():
        if not estado["ajustando_vertices"]:
            return
        estado["ajustando_vertices"] = False
        estado["vertice_en_arrastre"] = None
        mapa.interaction_configuration = interaccion_mapa_normal
        actualizar_texto_boton_burbuja(
            boton_ajustar_vertices,
            "Ajustar vértices",
        )
        boton_ajustar_vertices.content.controls[0].icon = ft.Icons.PAN_TOOL_OUTLINED


    # ==========================================================
    # AVISO DE MEDICIÓN
    # ==============================================================

    def actualizar_aviso():

        numero_puntos = len(
            puntos
        )


        mensajes = {

            0:
                "Medición activada · "
                "haz clic en la primera esquina.",


            1:
                "1/4 · Selecciona "
                "la segunda esquina.",


            2:
                "2/4 · Selecciona "
                "la tercera esquina.",


            3:
                "3/4 · Selecciona "
                "la última esquina.",
        }


        if numero_puntos < NUM_PUNTOS:

            texto_aviso.value = (
                mensajes[
                    numero_puntos
                ]
            )


            aviso.visible = True


        else:

            aviso.visible = False


    # ==========================================================
    # ANIMACIÓN AVISO
    # ==============================================================

    async def animar_aviso():

        aviso.visible = True

        aviso.opacity = 0

        aviso.scale = 0.92


        contenedor_mapa.border = (
            ft.Border.all(
                2,
                VERDE,
            )
        )


        page.update()


        await asyncio.sleep(
            0.05
        )


        aviso.opacity = 1

        aviso.scale = 1.05


        aviso.update()


        await asyncio.sleep(
            0.14
        )


        aviso.scale = 1


        aviso.update()


    # ==========================================================
    # ACTIVAR MEDICIÓN
    # ==============================================================

    def activar_medicion(e):

        if not estado[
            "bloqueada"
        ]:

            texto_estado.value = (
                "Selecciona primero la ubicación."
            )


            texto_estado.color = (
                ROJO
            )


            page.update()

            return

        desactivar_ajuste_vertices()


        puntos.clear()


        estado[
            "midiendo"
        ] = True


        actualizar_texto_boton_burbuja(

            boton_medir,

            "Midiendo...",
        )


        capa_info.markers = []


        actualizar_datos()

        actualizar_aviso()

        redibujar()


        page.update()


        page.run_task(
            animar_aviso
        )


    # ==========================================================
    # BORRAR TEJADO
    # ==============================================================

    def borrar(e):

        estado["ajustando_vertices"] = False
        estado["vertice_en_arrastre"] = None
        mapa.interaction_configuration = interaccion_mapa_normal
        actualizar_texto_boton_burbuja(
            boton_ajustar_vertices,
            "Ajustar vértices",
        )

        puntos.clear()


        estado[
            "midiendo"
        ] = False


        actualizar_texto_boton_burbuja(

            boton_medir,

            "Medir tejado",
        )


        aviso.visible = False


        contenedor_mapa.border = (
            ft.Border.all(
                2,
                BORDE,
            )
        )


        actualizar_datos()

        redibujar()


        page.update()


    # ==========================================================
    # GUARDAR UBICACIÓN
    # ==============================================================

    async def actualizar_direccion_en_segundo_plano(
        latitud,
        longitud,
        revision,
    ):

        direccion_encontrada = await asyncio.to_thread(
            obtener_direccion,
            latitud,
            longitud,
        )

        # Si mientras tanto se eligió otra ubicación, descarta esta respuesta.
        if revision != estado["revision_ubicacion"]:
            return

        direccion.value = direccion_encontrada or ""
        ubicacion["direccion"] = direccion_encontrada or ""
        texto_estado.value = (
            "Ubicación seleccionada correctamente."
            if direccion_encontrada
            else "Ubicación guardada; no se pudo obtener la dirección."
        )
        texto_estado.color = VERDE if direccion_encontrada else GRIS
        page.update(direccion, texto_estado)


    async def guardar_ubicacion(
        latitud,
        longitud,
    ):
        # Primero refleja el clic de inmediato; la búsqueda inversa de
        # dirección puede tardar varios segundos y no debe retrasar el mapa.
        estado["revision_ubicacion"] += 1
        revision = estado["revision_ubicacion"]

        direccion.value = "Buscando dirección…"


        campo_lat.value = (
            f"{latitud:.6f}"
        )


        campo_lon.value = (
            f"{longitud:.6f}"
        )


        ubicacion.update({

            "direccion":
                "",


            "latitud":
                latitud,


            "longitud":
                longitud,
        })


        estado[
            "bloqueada"
        ] = True


        texto_estado.value = "Ubicación seleccionada · buscando dirección…"


        texto_estado.color = (
            VERDE
        )


        redibujar()


        page.update(
            direccion,
            campo_lat,
            campo_lon,
            texto_estado,
            capa_marcadores,
        )

        page.run_task(
            actualizar_direccion_en_segundo_plano,
            latitud,
            longitud,
            revision,
        )


    # ==========================================================
    # CLICK SOBRE MAPA
    # ==============================================================

    # Procesa la interacción sobre el mapa y recoge las coordenadas necesarias para ubicación o vértices.
    async def click_mapa(e):

        coordenada = (
            e.coordinates
        )


        if coordenada is None:
            return


        latitud = float(
            coordenada.latitude
        )


        longitud = float(
            coordenada.longitude
        )


        # ======================================================
        # MODO MEDICIÓN
        # ==============================================================

        if estado[
            "midiendo"
        ]:

            if len(
                puntos
            ) >= NUM_PUNTOS:

                return


            puntos.append(
                (
                    latitud,
                    longitud,
                )
            )


            actualizar_datos()

            actualizar_aviso()

            redibujar()


            # ==================================================
            # CUATRO VÉRTICES
            # ==================================================

            if len(
                puntos
            ) == NUM_PUNTOS:

                estado[
                    "midiendo"
                ] = False


                actualizar_texto_boton_burbuja(

                    boton_medir,

                    "Medir de nuevo",
                )


                aviso.visible = False


                contenedor_mapa.border = (
                    ft.Border.all(
                        2,
                        VERDE,
                    )
                )


            # Cada clic modifica progresivamente las capas: el primer punto
            # solo necesita el marcador; las líneas, el área y la etiqueta
            # se envían cuando ya existen suficientes vértices.
            controles_actualizados = [
                texto_puntos,
                texto_area,
                texto_dimensiones,
                texto_aviso,
                aviso,
                contenedor_mapa,
                capa_marcadores,
            ]
            if len(puntos) >= 2:
                controles_actualizados.append(capa_linea)
            if len(puntos) >= 3:
                controles_actualizados.append(capa_poligono)
            if len(puntos) == NUM_PUNTOS:
                controles_actualizados.append(capa_info)

            page.update(*controles_actualizados)

            return


        # ======================================================
        # SELECCIONAR UBICACIÓN
        # ==============================================================

        if not estado[
            "bloqueada"
        ]:

            await guardar_ubicacion(
                latitud,
                longitud,
            )


    mapa.on_tap = (
        click_mapa
    )
    mapa.on_position_change = lambda e: estado.update(
        {"zoom_mapa": float(e.camera.zoom)}
    )


    # ==========================================================
    # BUSCAR
    # ==============================================================

    # Convierte el texto de dirección en una ubicación mediante el servicio de geocodificación.
    async def buscar(e):

        texto = (
            direccion.value
            or ""
        ).strip()


        if not texto:

            texto_estado.value = (
                "Introduce una dirección."
            )


            texto_estado.color = (
                ROJO
            )


            page.update()

            return


        texto_estado.value = (
            "Buscando..."
        )


        texto_estado.color = (
            GRIS
        )


        page.update()


        resultado = await asyncio.to_thread(
            buscar_coordenadas,
            texto,
        )


        if not resultado:

            texto_estado.value = (
                "Dirección no encontrada."
            )


            texto_estado.color = (
                ROJO
            )


            page.update()

            return


        latitud = float(
            resultado[0]
        )


        longitud = float(
            resultado[1]
        )


        direccion_encontrada = (

            resultado[2]

            if len(
                resultado
            ) > 2

            else texto
        )


        direccion.value = (
            direccion_encontrada
        )


        campo_lat.value = (
            f"{latitud:.6f}"
        )


        campo_lon.value = (
            f"{longitud:.6f}"
        )


        ubicacion.update({

            "direccion":
                direccion_encontrada,


            "latitud":
                latitud,


            "longitud":
                longitud,
        })


        estado[
            "bloqueada"
        ] = True


        texto_estado.value = (
            "Ubicación seleccionada correctamente."
        )


        texto_estado.color = (
            VERDE
        )


        desactivar_ajuste_vertices()

        # Nueva vivienda:
        # eliminamos medición anterior.

        puntos.clear()


        actualizar_datos()

        redibujar()


        page.update()


        await mapa.move_to(

            destination=(

                ftm.MapLatitudeLongitude(
                    latitude=latitud,
                    longitude=longitud,
                )
            ),


            zoom=19,
        )


    # ==========================================================
    # IR A COORDENADAS
    # ==============================================================

    async def ir_coordenadas(e):

        try:

            latitud = float(

                campo_lat.value.replace(
                    ",",
                    ".",
                )
            )


            longitud = float(

                campo_lon.value.replace(
                    ",",
                    ".",
                )
            )


            if not (

                -90 <= latitud <= 90

                and

                -180 <= longitud <= 180
            ):

                raise ValueError


        except Exception:

            texto_estado.value = (
                "Coordenadas no válidas."
            )


            texto_estado.color = (
                ROJO
            )


            page.update()

            return


        desactivar_ajuste_vertices()
        await guardar_ubicacion(
            latitud,
            longitud,
        )


        puntos.clear()


        actualizar_datos()

        redibujar()


        page.update()


        await mapa.move_to(

            destination=(

                ftm.MapLatitudeLongitude(
                    latitude=latitud,
                    longitude=longitud,
                )
            ),


            zoom=19,
        )


    # ==========================================================
    # CAMBIAR UBICACIÓN
    # ==============================================================

    def cambiar(e):

        desactivar_ajuste_vertices()

        estado[
            "bloqueada"
        ] = False


        estado[
            "midiendo"
        ] = False


        puntos.clear()


        ubicacion.update({

            "direccion": "",

            "latitud": None,

            "longitud": None,

            "puntos_tejado": [],

            "area_tejado": 0.0,

            "ancho_tejado": 0.0,

            "alto_tejado": 0.0,
        })


        direccion.value = ""


        aviso.visible = False


        actualizar_texto_boton_burbuja(

            boton_medir,

            "Medir tejado",
        )


        texto_estado.value = (
            "Haz clic en el mapa, "
            "busca una dirección "
            "o introduce coordenadas."
        )


        texto_estado.color = (
            GRIS
        )


        contenedor_mapa.border = (
            ft.Border.all(
                2,
                BORDE,
            )
        )


        actualizar_datos()

        redibujar()


        page.update()


    def eliminar_ubicacion(e):
        # Reutiliza el reinicio de ubicación y anula cualquier geocodificación
        # pendiente para que una respuesta antigua no reponga la dirección.
        estado['revision_ubicacion'] += 1
        cambiar(e)
        campo_lat.value = ''
        campo_lon.value = ''
        page.update()

    # ==========================================================
    # BOTONES DE LOCALIZACIÓN
    # ==============================================================

    boton_buscar = crear_boton_burbuja(
        texto="",
        icono=ft.Icons.SEARCH,
        accion=buscar,
        ancho=46,
        alto=46,
        tamano_icono=19,
        padding_horizontal=0,
        resaltado=True,
        sin_borde=True,
        escala_hover=1.12,
    )
    boton_buscar.content = ft.Container(
        expand=True,
        alignment=ft.Alignment.CENTER,
        content=ft.Icon(ft.Icons.SEARCH, size=19, color="#334155"),
    )


    boton_ir_coordenadas = (
        crear_boton_burbuja(

            texto="Ir a coordenadas",

            icono=(
                ft.Icons.MY_LOCATION
            ),

            accion=ir_coordenadas,

            expand=True,

            alto=42,

            tamano_texto=12,

            padding_horizontal=7,
            escala_hover=1.09,
        )
    )


    boton_cambiar = (
        crear_boton_burbuja(

            texto="Cambiar ubi",

            icono=(
                ft.Icons
                .EDIT_LOCATION_ALT_OUTLINED
            ),

            accion=cambiar,

            expand=True,

            alto=42,

            tamano_texto=12,

            padding_horizontal=7,
            escala_hover=1.09,
        )
    )


    # ==========================================================
    # BOTONES DE MEDICIÓN MÁS PEQUEÑOS
    # ==============================================================
    #
    # Ahora aparecen juntos en una sola fila.
    #
    # ==============================================================

    boton_medir = (
        crear_boton_burbuja(

            texto=(

                "Medir de nuevo"

                if len(
                    puntos
                ) == NUM_PUNTOS

                else

                "Medir tejado"
            ),

            icono=(
                ft.Icons.STRAIGHTEN_OUTLINED
            ),

            accion=activar_medicion,

            alto=38,

            expand=True,

            # Icono más pequeño.
            tamano_icono=14,

            # Texto más pequeño.
            tamano_texto=12,

            padding_horizontal=10,
            escala_hover=1.09,
        )
    )


    boton_borrar = (
        crear_boton_burbuja(

            texto="Borrar tejado",

            icono=(
                ft.Icons.DELETE_OUTLINE
            ),

            accion=borrar,

            alto=38,

            expand=True,

            tamano_icono=14,

            tamano_texto=12,

            padding_horizontal=10,
            escala_hover=1.09,
        )
    )

    boton_eliminar_ubicacion = crear_boton_burbuja(
        texto='', icono=ft.Icons.DELETE_OUTLINE, accion=eliminar_ubicacion,
        ancho=40, alto=42, padding_horizontal=0, tamano_icono=18,
        color_texto=ROJO, sin_borde=True, escala_hover=1.05,
    )
    boton_eliminar_ubicacion.key = 'eliminar_ubicacion'
    boton_medir.key = 'medir_tejado'
    boton_borrar.key = 'borrar_tejado'
    # Mismas proporciones para medir y borrar; el menú ocupa la misma
    # fracción de la fila que el botón de medición.
    for boton in (boton_medir, boton_borrar):
        boton.height = 42
        boton.padding = ft.Padding.symmetric(horizontal=8)
        boton.content.controls[0].size = 18
    boton_borrar.content.controls[0].color = ROJO

    # Anima el símbolo dentro del botón además del feedback general de la
    # burbuja. La búsqueda conserva su icono personalizado dentro del Container.
    async def animar_icono_y_ejecutar(e, boton, accion, tipo):
        if tipo == "buscar":
            icono = boton.content.content
        else:
            icono = boton.content.controls[0]

        icono.animate_scale = ft.Animation(
            220,
            ft.AnimationCurve.EASE_OUT_BACK,
        )
        icono.animate_rotation = ft.Animation(
            220,
            ft.AnimationCurve.EASE_OUT_BACK,
        )
        escala_boton_original = boton.scale
        borde_boton_original = boton.border
        sombra_boton_original = boton.shadow
        color_icono_original = icono.color
        fondo_boton_original = boton.bgcolor

        if tipo == "papelera":
            if not await confirmar_eliminacion(page, boton=boton):
                return
            await animar_papelera(boton, accion, e)
            return

        icono.scale = 1.38
        if tipo == "buscar":
            icono.rotate = 0.12
            boton.scale = 1.12
            boton.border = ft.Border.all(2.2, "#94A3B8")
            boton.shadow = ft.BoxShadow(
                blur_radius=24,
                spread_radius=1,
                color="#334B5563",
                offset=ft.Offset(0, 6),
            )
        boton.update()
        await asyncio.sleep(0.11)
        icono.scale = 1
        icono.rotate = 0
        if tipo == "buscar":
            boton.scale = escala_boton_original
            boton.border = borde_boton_original
            boton.shadow = sombra_boton_original
        boton.update()
        resultado = accion(e)
        if hasattr(resultado, "__await__"):
            await resultado

    for boton, accion, tipo in (
        (boton_buscar, buscar, "buscar"),
        (boton_ir_coordenadas, ir_coordenadas, "expandir"),
        (boton_cambiar, cambiar, "expandir"),
        (boton_borrar, borrar, "papelera"),
        (boton_eliminar_ubicacion, eliminar_ubicacion, "papelera"),
    ):
        boton.data["accion"] = (
            lambda e, boton=boton, accion=accion, tipo=tipo:
                animar_icono_y_ejecutar(e, boton, accion, tipo)
        )

    boton_ajustar_vertices = crear_boton_burbuja(
        texto="Ajustar vértices",
        icono=ft.Icons.PAN_TOOL_OUTLINED,
        accion=alternar_ajuste_vertices,
        alto=42,
        tamano_icono=17,
        tamano_texto=12,
        padding_horizontal=12,
        resaltado=True,
    )
    # Localización y medición mantienen el vidrio y la expansión sin borde.
    for boton in (boton_buscar, boton_ir_coordenadas, boton_cambiar,
                  boton_medir, boton_borrar, boton_eliminar_ubicacion):
        boton.border = None
    # Estos controles del mapa y de navegación conservan su estilo propio.
    boton_ajustar_vertices.activar_contorno_hover('#A83D8963')
    boton_continuar.activar_contorno_hover('#A83D8963')

    for boton in (boton_borrar, boton_eliminar_ubicacion):
        aplicar_hover_papelera(boton)



    # ==========================================================
    # MAPA
    # ==============================================================
    #
    # IMPORTANTE:
    #
    # Continuar YA NO está aquí.
    #
    # Lo colocaremos después sobre toda la zona visible.
    #
    # Esto hace que no desaparezca cuando el mapa es más alto
    # que la ventana.
    #
    # ==============================================================

    contenedor_mapa.content = ft.Stack(

        controls=[

            mapa,


            ft.Container(

                content=aviso,

                top=18,

                left=20,

                right=20,

                alignment=(
                    ft.Alignment.TOP_CENTER
                ),
            ),
        ],


        expand=True,
    )


    # ==========================================================
    # RECUADRO COMPACTO DE MEDICIÓN
    # ==============================================================

    tarjeta_medicion = ft.Container(
        padding=ft.Padding(left=14, right=14, top=12, bottom=12),
        bgcolor="#F1F8F4",
        border_radius=22,
        shadow=[
            ft.BoxShadow(
                blur_radius=9,
                color="#18334455",
                offset=ft.Offset(0, 3),
            ),
            ft.BoxShadow(
                blur_radius=5,
                color="#CCFFFFFF",
                offset=ft.Offset(0, -2),
                blur_style=ft.BlurStyle.INNER,
            ),
        ],
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        aplicar_vidrio_icono(ft.Container(
                            gradient=degradado_icono_translucido("#FFFFFF"),
                            width=34,
                            height=34,
                            border_radius=17,
                            bgcolor=FONDO_ICONO_TRANSLUCIDO,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(
                                ft.Icons.STRAIGHTEN,
                                size=18,
                                color=VERDE,
                            ),
                        )),
                        ft.Column(
                            controls=[texto_puntos, texto_area],
                            spacing=1,
                            tight=True,
                            expand=True,
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Container(
                    padding=ft.Padding(left=44, top=2, right=0, bottom=0),
                    content=texto_dimensiones,
                ),
            ],
            spacing=4,
            tight=True,
        ),
    )

    # Tarjeta flotante del mapa con las dimensiones del tejado medido.
    texto_area_mapa = ft.Text(
        "-- m²",
        size=19,
        weight=ft.FontWeight.BOLD,
        color=VERDE_OSCURO,
    )
    texto_ancho_mapa = ft.Text("Ancho corto: -- m", size=11, color=GRIS)
    texto_alto_mapa = ft.Text("Largo: -- m", size=11, color=GRIS)

    tarjeta_medicion_mapa = CapsulaVidrio(
        width=230,
        visible=False,
        opacity=0,
        scale=0.94,
        animate_opacity=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
        animate_scale=ft.Animation(340, ft.AnimationCurve.EASE_OUT_BACK),
        padding=14,
        bgcolor="#F7FFFFFF",
        border=ft.Border.all(1, "#C9D4E2"),
        border_radius=18,
        content=ft.Column(
            controls=[
                ft.Text(
                    "DIMENSIONES DEL TEJADO",
                    size=10,
                    weight=ft.FontWeight.BOLD,
                    color=GRIS,
                ),
                texto_area_mapa,
                ft.Row(
                    controls=[texto_ancho_mapa, texto_alto_mapa],
                    spacing=10,
                    wrap=True,
                ),
            ],
            spacing=5,
            tight=True,
        ),
    )

    tarjeta_medicion_mapa.activar_contorno_hover('#A83D8963')
    # El mapa ya es una capa inferior de este Stack. La tarjeta se ubica
    # arriba a la derecha para mantener despejada la superficie medida.
    contenedor_mapa.content.controls.append(
        ft.Container(
            content=tarjeta_medicion_mapa,
            top=76,
            right=16,
        )
    )

    tarjeta_ajuste_mapa = ft.Container(
        visible=(len(puntos) == NUM_PUNTOS),
        left=14,
        bottom=14,
        padding=10,
        bgcolor="#F7FFFFFF",
        border=ft.Border.all(1, "#C9D4E2"),
        border_radius=16,
        content=ft.Column(
            controls=[
                boton_ajustar_vertices,
                ft.Text(
                    "Activa la mano y arrastra una esquina numerada.",
                    size=10,
                    color=GRIS,
                ),
            ],
            spacing=5,
            tight=True,
        ),
    )
    contenedor_mapa.content.controls.append(tarjeta_ajuste_mapa)

    # Inicializa las cifras una vez creadas las tarjetas enlazadas.
    actualizar_datos()
    redibujar()


    # ==========================================================
    # PANEL IZQUIERDO
    # ==============================================================

    circulo_localizacion = aplicar_vidrio_icono(ft.Container(
        width=40,
        height=40,
        border_radius=20,
        gradient=degradado_icono_translucido("#2563EB"),
        shadow=ft.BoxShadow(blur_radius=16, color="#100F172A", offset=ft.Offset(0, 0)),
        alignment=ft.Alignment.CENTER,
        scale=1,
        animate_scale=ft.Animation(190, ft.AnimationCurve.EASE_OUT_CUBIC),
        content=ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, size=25, color="#E62563EB"),
    ))
    circulo_medicion = aplicar_vidrio_icono(ft.Container(
        width=40,
        height=40,
        border_radius=20,
        gradient=degradado_icono_translucido("#0D9488"),
        shadow=ft.BoxShadow(blur_radius=16, color="#100F172A", offset=ft.Offset(0, 0)),
        alignment=ft.Alignment.CENTER,
        scale=1,
        animate_scale=ft.Animation(190, ft.AnimationCurve.EASE_OUT_CUBIC),
        content=ft.Icon(ft.Icons.STRAIGHTEN, size=25, color="#E60D9488"),
    ))

    def animar_circulo_cabecera(e, circulo):
        circulo.scale = 1.15 if e.data is True or e.data == "true" else 1
        try:
            circulo.update()
        except RuntimeError:
            pass

    # El hover se limita a cada medallón, no a toda la tarjeta ni al título.
    circulo_localizacion.on_hover = lambda e: animar_circulo_cabecera(e, circulo_localizacion)
    circulo_medicion.on_hover = lambda e: animar_circulo_cabecera(e, circulo_medicion)

    contenido_capsula_localizacion = ft.Container(
        opacity=0 if animar_mapa_cargado else 1,
        offset=ft.Offset(0, 0.025) if animar_mapa_cargado else ft.Offset(0, 0),
        animate_opacity=ft.Animation(330, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(380, ft.AnimationCurve.EASE_OUT_CUBIC),
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        circulo_localizacion,
                        ft.Text(
                            "Localización",
                            size=21,
                            weight=ft.FontWeight.BOLD,
                            color="#1E3A5F",
                        ),
                    ],
                    spacing=9,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=[direccion, boton_buscar],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    "Insertar coordenadas",
                    size=12,
                    weight=ft.FontWeight.W_600,
                    color="#334155",
                ),
                ft.Row(controls=[campo_lat, campo_lon], spacing=8),
                ft.Row(
                    controls=[boton_ir_coordenadas, boton_cambiar,
                              mini_confirmacion_eliminar(boton_eliminar_ubicacion)],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                texto_estado,
            ],
            spacing=12,
            tight=True,
        ),
    )

    capsula_localizacion = ft.Container(
        opacity=0 if animar_mapa_cargado else 1,
        offset=ft.Offset(0, 0.055) if animar_mapa_cargado else ft.Offset(0, 0),
        animate_opacity=ft.Animation(380, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(430, ft.AnimationCurve.EASE_OUT_CUBIC),
        padding=18,
        bgcolor="#DBEAFE",
        border=None,
        border_radius=28,
        content=contenido_capsula_localizacion,
    )

    contenido_capsula_medicion = ft.Container(
        opacity=0 if animar_mapa_cargado else 1,
        offset=ft.Offset(0, 0.03) if animar_mapa_cargado else ft.Offset(0, 0),
        animate_opacity=ft.Animation(360, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(410, ft.AnimationCurve.EASE_OUT_CUBIC),
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        circulo_medicion,
                        ft.Text(
                            "Medición del tejado",
                            size=21,
                            weight=ft.FontWeight.BOLD,
                            color=VERDE_OSCURO,
                        ),
                    ],
                    spacing=9,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    (
                        "Pulsa «Medir tejado» y marca las cuatro esquinas en orden. "
                        "El ancho y el alto son la media de cada pareja de lados "
                        "opuestos; el área se calcula con los cuatro vértices. "
                        "Después podrás ajustar cada esquina desde el mapa."
                    ),
                    size=11,
                    color="#435569",
                ),
                ft.Row(controls=[boton_medir, mini_confirmacion_eliminar(boton_borrar, "¿Borrar la medición del tejado?")], spacing=18),
                tarjeta_medicion,
            ],
            spacing=13,
            tight=True,
        ),
    )

    capsula_medicion = ft.Container(
        opacity=0 if animar_mapa_cargado else 1,
        offset=ft.Offset(0, 0.075) if animar_mapa_cargado else ft.Offset(0, 0),
        animate_opacity=ft.Animation(420, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(470, ft.AnimationCurve.EASE_OUT_CUBIC),
        padding=18,
        bgcolor="#D9F5E5",
        border=None,
        border_radius=28,
        content=contenido_capsula_medicion,
    )

    panel = ft.Container(

        width=ancho_panel,


        height=alto_zona,


        padding=20,


        bgcolor=BLANCO,


        border=ft.Border.all(
            1,
            BORDE,
        ),


        border_radius=20,


        content=ft.Column(

            controls=[

                # =================================================
                # TÍTULO
                # =================================================

                ft.Row(
                    controls=[
                        aplicar_vidrio_icono(ft.Container(
                            width=54, height=54, border_radius=27,
                            gradient=degradado_icono_translucido("#2563EB"), alignment=ft.Alignment.CENTER,
                            content=ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, size=29, color="#E62563EB"),
                        )),
                        ft.Text("Ubicación y tejado", size=24,
                                weight=ft.FontWeight.BOLD, color="#2563EB"),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),


                ft.Text(

                    (
                        "Selecciona la vivienda "
                        "y mide las cuatro esquinas "
                        "del tejado."
                    ),

                    size=12,

                    color=GRIS,
                ),


                ft.Divider(
                    color=BORDE
                ),


                ft.Container(
                    content=capsula_localizacion,
                    padding=ft.Padding(right=16),
                ),

                ft.Container(
                    content=capsula_medicion,
                    padding=ft.Padding(right=16),
                ),
            ],


            spacing=18,
            scroll=ft.ScrollMode.HIDDEN,
            auto_scroll=False,
            expand=True,
        ),
    )


    # ==========================================================
    # FILA PRINCIPAL
    # ==============================================================

    fila_principal = ft.Row(

        controls=[

            panel,


            ft.Container(

                content=(
                    contenedor_mapa
                ),

                expand=True,
            ),
        ],


        spacing=18,


        vertical_alignment=(
            ft.CrossAxisAlignment.START
        ),
    )
    fila_principal_escritorio = fila_principal
    fila_principal = ft.Container(content=fila_principal_escritorio)


    # ==========================================================
    # CONTENIDO QUE PUEDE DESPLAZARSE
    # ==============================================================

    contenido_scroll = ft.Column(

        controls=[

            fila_principal,
        ],


        spacing=0,


        scroll=(
            ft.ScrollMode.HIDDEN
        ),


        auto_scroll=False,


        expand=True,
    )


    # ==========================================================
    # VISTA FINAL
    # ==============================================================
    #
    # Esta es la parte que soluciona el problema de Continuar.
    #
    # Tenemos:
    #
    #     Stack
    #       ├── contenido que puede desplazarse
    #       └── Continuar FIJO
    #
    # Por eso Continuar se ve desde el primer momento.
    #
    # ==============================================================

    def adaptar_tamano_ventana(e=None):
        if datos.get("paso", 1) != 1:
            return
        ancho_actual = float(getattr(page, "width", None) or 1280)
        alto_actual = float(getattr(page, "height", None) or (ALTO_ZONA + 100))
        apilado = ancho_actual < 1100
        if apilado:
            # En móvil/tablet el panel y el mapa se apilan, así que el
            # desplazamiento de página debe seguir disponible.
            contenido_scroll.scroll = ft.ScrollMode.HIDDEN
            panel.width = min(
                640,
                max(300, ancho_actual - (32 if ancho_actual < 500 else 64)),
            )
            panel.height = None
            panel.content.expand = False
            panel.content.scroll = None
            contenedor_mapa.height = min(620, max(320, alto_actual * 0.56))
            fila_principal.content = ft.Column(
                controls=[panel, ft.Container(content=contenedor_mapa)],
                spacing=14,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        else:
            # En escritorio, solo la columna izquierda se desplaza. Si el
            # contenedor exterior también tiene scroll, la rueda termina
            # moviendo el mapa junto con el panel.
            contenido_scroll.scroll = None
            ancho_disponible = max(760, ancho_actual - 340)
            panel.width = min(
                560,
                max(360, ancho_disponible * 0.36),
            )
            alto_mapa = min(1000, max(420, alto_actual - 30))
            panel.height = alto_mapa
            panel.content.expand = True
            panel.content.scroll = (
                ft.ScrollMode.HIDDEN
                if alto_actual < 1100
                else ft.ScrollMode.HIDDEN
            )
            contenedor_mapa.height = alto_mapa
            fila_principal.content = fila_principal_escritorio
        page.update()

    # El manejador global de la app conserva el control del resize y llama a
    # esta adaptación cuando el paso 1 está activo.
    page._adaptar_ubicacion_resize = adaptar_tamano_ventana
    adaptar_tamano_ventana()

    async def animar_paneles_cargados():
        """Anima el fondo de cada cápsula y luego su información interior."""
        await asyncio.sleep(0.18)
        capsula_localizacion.opacity = 1
        capsula_localizacion.offset = ft.Offset(0, 0)
        page.update(capsula_localizacion)

        await asyncio.sleep(0.12)
        contenido_capsula_localizacion.opacity = 1
        contenido_capsula_localizacion.offset = ft.Offset(0, 0)
        page.update(contenido_capsula_localizacion)

        await asyncio.sleep(0.14)
        capsula_medicion.opacity = 1
        capsula_medicion.offset = ft.Offset(0, 0)
        page.update(capsula_medicion)

        await asyncio.sleep(0.12)
        contenido_capsula_medicion.opacity = 1
        contenido_capsula_medicion.offset = ft.Offset(0, 0)
        page.update(contenido_capsula_medicion)

    if animar_mapa_cargado:
        page.run_task(animar_paneles_cargados)
        page.run_task(animar_hacia_tejado_cargado)

    return ft.Stack(

        controls=[

            # ==================================================
            # PÁGINA
            # ==================================================

            contenido_scroll,


            # ==================================================
            # CONTINUAR SIEMPRE VISIBLE
            # ==================================================
            #
            # Como la zona derecha contiene el mapa,
            # visualmente queda superpuesto encima del mapa.
            #
            # Pero ya no depende del final del mapa.
            #
            # ==================================================

            ft.Container(

                content=(
                    boton_continuar
                ),


                right=24,


                bottom=24,
            ),
        ],


        expand=True,
    )
