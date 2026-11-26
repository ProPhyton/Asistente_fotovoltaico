# PUNTO DE ENTRADA Y COORDINACIÓN DEL ASISTENTE
# Crea la ventana Flet y conserva el diccionario «datos» durante la sesión.
# Recorrido: ubicación y tejado → producción y consumo → dimensionado → baterías → balance y PDF.
# Las pantallas se construyen en pasos/; las operaciones numéricas se encuentran principalmente en core/.

import asyncio
import copy
from datetime import datetime
from pathlib import Path
import flet as ft
from ui.acciones_datos import avisar_cambios_sin_guardar
from ui.estilos import degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono, sombra_vidrio_icono
from ui.estilos import aplicar_borde_hover, CapsulaVidrio
from core.ranura_guardado import cargar_ranura, guardar_ranura, copiar_datos_persistentes

from pasos.ubicacion import (
    mostrar_ubicacion,
)

from pasos.datos_solares import (
    mostrar_datos_solares,
)

from pasos.dimensionado import (
    mostrar_dimensionado,
)

from pasos.baterias import (
    mostrar_baterias,
)

from pasos.balance_economico import (
    mostrar_balance_economico,
)

from ui.componentes import (
    crear_menu_lateral,
    ACENTOS_MENU,
    FONDOS_ICONOS_MENU,
)

from ui.bienvenida import (
    crear_pantalla_bienvenida,
)

from ui.botones_burbuja import (
    crear_boton_burbuja,
    actualizar_texto_boton_burbuja,
    aplicar_expansion_hover,
)


_DATOS_INICIALES = None
_CAMPOS_TEJADO_GUARDADOS = (
    "direccion", "latitud", "longitud", "puntos_tejado",
    "area_tejado", "ancho_tejado", "alto_tejado",
    "inclinacion_tejado", "azimut_tejado",
)


def registrar_datos_iniciales(datos):
    """Conserva una plantilla limpia para reiniciar los pasos al cargar."""
    global _DATOS_INICIALES
    _DATOS_INICIALES = copy.deepcopy(datos)


def tiene_tejado_guardable(datos):
    """Comprueba que la sesión tiene una ubicación y un tejado medido completos."""
    ubicacion = datos.get("ubicacion") or {}
    try:
        area_tejado = float(ubicacion.get("area_tejado") or 0)
    except (TypeError, ValueError):
        area_tejado = 0
    return (
        ubicacion.get("latitud") is not None
        and ubicacion.get("longitud") is not None
        and len(ubicacion.get("puntos_tejado") or []) == 4
        and area_tejado > 0
    )


def vaciar_datos_desde_paso_dos(datos):
    """Deja vacías las casillas solares al recuperar únicamente el paso 1."""
    solar = datos.setdefault("solar", {})
    solar.clear()
    solar.update({
        "potencia_kwp": None,
        "perdidas_sistema_pct": None,
        "inclinacion": None,
        "azimut": None,
        "parametros_eliminados": True,
        "parametros_guardados": False,
    })
    for clave in (
        "latitud",
        "longitud",
        "resultados",
        "respuesta_pvgis",
        "perfil_fv_horario",
    ):
        solar[clave] = None


# La ranura conserva todos los apartados confirmados, sin objetos de interfaz.
def guardar_proyecto_desde_inicio(datos):
    """Conserva todos los apartados guardados, sin objetos de la interfaz."""
    if datos.get('_cambios_sin_guardar'):
        raise ValueError('Guarda los cambios de cada apartado antes de guardar el proyecto.')
    if not tiene_tejado_guardable(datos):
        raise ValueError(
            "Mide o carga un tejado completo antes de sobrescribir el guardado."
        )

    instantanea = copiar_datos_persistentes(datos)
    for clave in ('analisis_en_curso', 'calculando_umbral_consumo', 'consultando_sol_local'):
        instantanea.setdefault('bateria', {})[clave] = False
    resultado = guardar_ranura(instantanea)
    return {**resultado, "datos": instantanea}


async def expandir_disquete_guardar(page, icono, sincronizar_capsula=False):
    """Expande el disquete del botón y lo devuelve a su tamaño normal."""
    if sincronizar_capsula:
        animacion_anterior = icono.animate_scale
        icono.animate_scale = ft.Animation(230, ft.AnimationCurve.EASE_IN_OUT)
        icono.scale = 1.35
        page.update()
        await asyncio.sleep(0.23)
        icono.scale = 1
        page.update()
        await asyncio.sleep(0.23)
        icono.animate_scale = animacion_anterior
        page.update()
        return

    icono.scale = 1.35
    page.update()
    await asyncio.sleep(0.18)
    icono.scale = 1
    page.update()
    await asyncio.sleep(0.18)


async def expandir_capsula_ranura(page, capsula, sincronizar_animacion=False):
    """Da un pulso de expansión a la cápsula de Guardar o Cargar."""
    estado_hover = (capsula.data or {}).get("_estado_expansion_hover", {})
    escala_reposo = 1.08 if estado_hover.get("hover") else 1
    escala_pulso = 1.14 if estado_hover.get("hover") else 1.08
    if not sincronizar_animacion:
        capsula.scale = escala_pulso
        capsula.update()
        await asyncio.sleep(0.14)
        capsula.scale = escala_reposo
        capsula.update()
        await asyncio.sleep(0.08)
        return

    animacion_anterior = capsula.animate_scale
    capsula.animate_scale = ft.Animation(230, ft.AnimationCurve.EASE_IN_OUT)
    capsula.scale = escala_pulso
    capsula.update()
    await asyncio.sleep(0.23)
    capsula.scale = escala_reposo
    capsula.update()
    await asyncio.sleep(0.23)
    capsula.animate_scale = animacion_anterior
    capsula.update()


async def animar_flecha_cargar(page, icono):
    """Gira la flecha de restaurar y acentúa su trazo durante el clic."""
    icono.rotate = -6.283
    icono.weight = 700
    icono.grade = 200
    icono.scale = 1.2
    page.update()
    await asyncio.sleep(0.46)
    icono.animate_rotation = ft.Animation(0, ft.AnimationCurve.LINEAR)
    icono.rotate = 0
    icono.weight = 400
    icono.grade = 0
    icono.scale = 1
    page.update()
    icono.animate_rotation = ft.Animation(460, ft.AnimationCurve.EASE_IN_OUT)


# Prepara los datos restaurados para reanudar el recorrido desde la ubicación.
def preparar_proyecto_cargado(datos):
    """Recupera solo ubicación y tejado; descarta los demás pasos de la sesión."""
    if _DATOS_INICIALES is None:
        raise RuntimeError("No se ha inicializado la plantilla del proyecto.")
    ubicacion_guardada = datos.get('ubicacion') or {}
    limpio = copy.deepcopy(_DATOS_INICIALES)
    for campo in _CAMPOS_TEJADO_GUARDADOS:
        if campo in ubicacion_guardada:
            limpio['ubicacion'][campo] = copy.deepcopy(ubicacion_guardada[campo])
    limpio['paso'] = 1
    limpio['progreso'] = {'max_paso_desbloqueado': 1, 'paso_recien_desbloqueado': None}
    vaciar_datos_desde_paso_dos(limpio)
    datos.clear()
    datos.update(limpio)
    return datos


# ==============================================================
# APP
# ==============================================================

"""Resumen de alternativas para que el usuario tome su decisión."""


def configurar_manejo_reset_windows():
    """Evita el traceback de asyncio al cerrar conexiones reseteadas en Windows.

    asyncio intenta hacer shutdown del socket durante
    ``_ProactorBasePipeTransport._call_connection_lost``. Si el otro extremo
    ya lo cerró de golpe, Windows devuelve WSAECONNRESET (10054). Solo se
    omite ese aviso de limpieza; cualquier otra excepción conserva el manejo
    anterior de Flet o el predeterminado de asyncio.
    """
    loop = asyncio.get_running_loop()
    manejador_anterior = loop.get_exception_handler()
    if getattr(manejador_anterior, "_filtra_reset_proactor_10054", False):
        return

    def manejar_excepcion(loop, contexto):
        error = contexto.get("exception")
        handle = contexto.get("handle")
        callback = getattr(handle, "_callback", None)
        callback_nombre = getattr(callback, "__qualname__", "")
        detalle_callback = " ".join((
            str(contexto.get("message", "")),
            callback_nombre,
            repr(handle),
        ))
        if (
            isinstance(error, ConnectionResetError)
            and getattr(error, "winerror", None) == 10054
            and "_ProactorBasePipeTransport._call_connection_lost" in detalle_callback
        ):
            return

        if manejador_anterior is not None:
            manejador_anterior(loop, contexto)
        else:
            loop.default_exception_handler(contexto)

    manejar_excepcion._filtra_reset_proactor_10054 = True
    loop.set_exception_handler(manejar_excepcion)




def mostrar_resumen_economico(
    resultado,
    page=None,
    datos=None,
    reanudar_proyecto=None,
):
    if not resultado:
        return ft.Text(
            "Todavía no existen resultados económicos."
        )

    escenarios = [
        resultado["sin_fv"],
        resultado["fv_sin_bateria"],
        
        *resultado.get("fv_con_baterias", []),
    ]

    def numero(valor, unidad=""):
        if valor is None:
            return "—"

        texto = f"{valor:,.1f} {unidad}"

        return (
            texto
            .replace(",", "X")
            .replace(".", ",")
            .replace("X", ".")
        )

    filas = []

    for escenario in escenarios:
        filas.append(
            ft.DataRow(
                cells=[
                    ft.DataCell(
                        ft.Text(
                            escenario["nombre"]
                        )
                    ),

                    ft.DataCell(
                        ft.Text(
                            numero(
                                escenario.get(
                                    "produccion_anual_kwh"
                                ),
                                "kWh",
                            )
                        )
                    ),

                    ft.DataCell(
                        ft.Text(
                            numero(
                                escenario["inversion_eur"],
                                "€",
                            )
                        )
                    ),

                    ft.DataCell(
                        ft.Text(
                            numero(
                                escenario["beneficio_anual_eur"],
                                "€",
                            )
                        )
                    ),

                    ft.DataCell(
                        ft.Text(
                            numero(
                                escenario["amortizacion_anios"],
                                "años",
                            )
                        )
                    ),

                    ft.DataCell(
                        ft.Text(
                            numero(
                                escenario.get(
                                    "autosuficiencia_pct"
                                ),
                                "%",
                            )
                        )
                    ),
                ]
            )
        )

    titulos = (
        "Escenario",
        "Producción anual",
        "Inversión",
        "Ahorro anual usado",
        "Amortización simple",
        "Autosuficiencia",
    )

    tabla = ft.DataTable(
        columns=[
            ft.DataColumn(
                ft.Text(titulo)
            )
            for titulo in titulos
        ],
        rows=filas,
    )

    estado_pdf = ft.Text("", size=12)

    async def descargar_pdf(e):
        from core.economia import generar_resumen_pdf
        boton_pdf.disabled = True
        estado_pdf.value = "Preparando el resumen…"
        page.update()
        try:
            contenido = await asyncio.to_thread(generar_resumen_pdf, datos)
            destino = await ft.FilePicker().save_file(
                dialog_title="Guardar resumen de la instalación",
                file_name="resumen_fotovoltaico.pdf",
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["pdf"],
                src_bytes=contenido,
            )
            estado_pdf.value = (
                "Descarga enviada al navegador." if page.web else
                f"Resumen guardado en {destino}" if destino else
                "Guardado cancelado."
            )
        except Exception as error:
            estado_pdf.value = f"No se pudo guardar el PDF: {error}"
        finally:
            boton_pdf.disabled = False
            page.update()

    boton_pdf = crear_boton_burbuja(
        texto="Generar resumen en PDF",
        icono=ft.Icons.PICTURE_AS_PDF,
        accion=descargar_pdf,
        ancho=245,
        alto=46,
        color_texto="#166534",
        habilitado=page is not None and datos is not None,
    )

    texto_estado_ranura = ft.Text("", size=11, color="#475569")
    try:
        ranura_existente = cargar_ranura()
        error_lectura_ranura = None
    except Exception as error:
        ranura_existente = None
        error_lectura_ranura = str(error)

    if ranura_existente:
        fecha_guardado = ranura_existente.get("guardado_en")
        try:
            fecha_visible = datetime.fromisoformat(fecha_guardado).astimezone().strftime("%d/%m/%Y a las %H:%M")
        except (TypeError, ValueError):
            fecha_visible = "fecha no disponible"
        datos_guardados = ranura_existente.get("datos", {})
        direccion_guardada = datos_guardados.get("ubicacion", {}).get("direccion") or "Ubicación sin nombre"
        texto_ranura = ft.Text(
            f"Último guardado · {fecha_visible}\n{direccion_guardada}",
            size=12,
            weight=ft.FontWeight.W_500,
            color="#334155",
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
    elif error_lectura_ranura:
        texto_ranura = ft.Text(
            f"No se pudo leer la ranura: {error_lectura_ranura}",
            size=12,
            color="#B91C1C",
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
    else:
        texto_ranura = ft.Text(
            "Esta ranura aún está vacía. Guarda una ubicación para retomarla después.",
            size=12,
            weight=ft.FontWeight.W_500,
            color="#475569",
            max_lines=2,
            overflow=ft.TextOverflow.ELLIPSIS,
        )

    icono_logo_ranura_inicio = ft.Icon(
        ft.Icons.SAVE_OUTLINED,
        color="#15803D" if ranura_existente else "#64748B",
        size=20,
        shadows=None,
    )
    logo_ranura_inicio = aplicar_vidrio_icono(ft.Container(
        width=38,
        height=38,
        border_radius=13,
        bgcolor=FONDO_ICONO_TRANSLUCIDO, gradient=degradado_icono_translucido("#FFFFFF"),
        border=None,
        shadow=ft.BoxShadow(
            blur_radius=16,
            spread_radius=0,
            color="#100F172A",
            offset=ft.Offset(0, 0),
        ),
        alignment=ft.Alignment.CENTER,
        content=icono_logo_ranura_inicio,
    ))
    guardando_inicio = {"en_curso": False}

    async def guardar_proyecto_actual(e):
        if guardando_inicio["en_curso"]:
            return
        guardando_inicio["en_curso"] = True
        try:
            await asyncio.gather(
                expandir_capsula_ranura(page, boton_guardar_proyecto, sincronizar_animacion=True),
                expandir_disquete_guardar(page, icono_guardar_inicio, sincronizar_capsula=True),
            )
            guardado = guardar_proyecto_desde_inicio(datos)
            fecha_visible = datetime.fromisoformat(guardado["guardado_en"]).astimezone().strftime(
                "%d/%m/%Y a las %H:%M"
            )
            direccion = guardado["datos"].get("ubicacion", {}).get("direccion") or "proyecto actual"
            texto_ranura.value = f"Último guardado · {fecha_visible}\n{direccion}"
            texto_ranura.color = "#166534"
            texto_ranura.size = 12
            texto_ranura.weight = ft.FontWeight.W_600
            boton_cargar_proyecto.disabled = False
            boton_cargar_proyecto.opacity = 1
            logo_ranura_inicio.bgcolor = FONDO_ICONO_TRANSLUCIDO
            logo_ranura_inicio.shadow = sombra_vidrio_icono()
            icono_logo_ranura_inicio.color = "#15803D"
            icono_logo_ranura_inicio.shadows = None
            # Confirma el guardado únicamente después de escribir la ranura.
            actualizar_texto_boton_burbuja(boton_guardar_proyecto, "Guardado")
            texto_estado_ranura.value = f"Guardado el {fecha_visible}."
            texto_estado_ranura.color = "#15803D"
        except Exception as error:
            texto_estado_ranura.value = f"No se pudo guardar el proyecto: {error}"
            texto_estado_ranura.color = "#B91C1C"
        finally:
            guardando_inicio["en_curso"] = False
        page.update()

    def cargar_proyecto_actual(e):
        try:
            guardado = cargar_ranura()
            if not guardado:
                texto_estado_ranura.value = "La ranura todavía está vacía."
                texto_estado_ranura.color = "#B91C1C"
                page.update()
                return
            datos.clear()
            datos.update(guardado["datos"])
            # Solo recupera ubicación y tejado, también desde ranuras antiguas.
            preparar_proyecto_cargado(datos)
            datos["_animar_mapa_al_cargar"] = len(
                datos.get("ubicacion", {}).get("puntos_tejado") or []
            ) == 4
            if callable(reanudar_proyecto):
                reanudar_proyecto()
            else:
                texto_estado_ranura.value = "Proyecto cargado."
                texto_estado_ranura.color = "#15803D"
                page.update()
        except Exception as error:
            texto_estado_ranura.value = f"No se pudo cargar el proyecto: {error}"
            texto_estado_ranura.color = "#B91C1C"
            page.update()

    async def cargar_proyecto_con_animacion(e):
        await asyncio.gather(
            expandir_capsula_ranura(page, boton_cargar_proyecto, sincronizar_animacion=True),
            animar_flecha_cargar(page, icono_cargar_inicio),
        )
        cargar_proyecto_actual(e)

    boton_guardar_proyecto = crear_boton_burbuja(
        texto="Guardar en mi ranura",
        icono=ft.Icons.SAVE_OUTLINED,
        accion=guardar_proyecto_actual,
        ancho=220,
        alto=44,
        color_texto="#166534",
        feedback_click=False,
        sin_hover=True,
        relieve_neutro=True,
        color_fondo_normal="#FFFFFF",
        color_fondo_hover="#FFFFFF",
        habilitado=page is not None and datos is not None,
    )
    boton_guardar_proyecto._guardar_estilo_original = True
    icono_guardar_inicio = boton_guardar_proyecto.content.controls[0]
    icono_guardar_inicio.animate_scale = ft.Animation(
        160,
        ft.AnimationCurve.EASE_OUT_BACK,
    )
    boton_cargar_proyecto = crear_boton_burbuja(
        texto="Cargar último guardado",
        icono=ft.Icons.RESTORE_OUTLINED,
        accion=cargar_proyecto_con_animacion,
        ancho=230,
        alto=44,
        color_texto="#1D4ED8",
        feedback_click=False,
        sin_hover=True,
        habilitado=page is not None and datos is not None and ranura_existente is not None,
    )
    aplicar_borde_hover(boton_guardar_proyecto, color="#B315803D", color_reposo="#6615803D")
    aplicar_borde_hover(boton_cargar_proyecto, color="#B32563EB", color_reposo="#662563EB")
    aplicar_expansion_hover(boton_guardar_proyecto)
    aplicar_expansion_hover(boton_cargar_proyecto)
    icono_cargar_inicio = boton_cargar_proyecto.content.controls[0]
    icono_cargar_inicio.animate_rotation = ft.Animation(
        460,
        ft.AnimationCurve.EASE_IN_OUT,
    )
    icono_cargar_inicio.animate_scale = ft.Animation(
        180,
        ft.AnimationCurve.EASE_OUT_BACK,
    )
    icono_cargar_inicio.weight = 400
    icono_cargar_inicio.grade = 0

    # La ranura comparte el material de vidrio del menú, con su acento verde.
    tarjeta_ranura_guardado = CapsulaVidrio(
        tinte='#15803D',
        padding=18,
        bgcolor="#EFF6FF",
        border=None,
        border_radius=18,
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        logo_ranura_inicio,
                        ft.Text(
                            "Historial y ranura de guardado",
                            size=17,
                            weight=ft.FontWeight.BOLD,
                            color="#1E3A8A",
                            expand=True,
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Text(
                    "Al cargar se recuperan solo la ubicación y el tejado del paso 1; "
                    "los demás pasos empiezan vacíos. Cada guardado reemplaza al anterior.",
                    size=11,
                    color="#475569",
                ),
                texto_ranura,
                ft.Row(
                    controls=[boton_guardar_proyecto, boton_cargar_proyecto],
                    wrap=True,
                    spacing=10,
                ),
                texto_estado_ranura,
            ],
            spacing=9,
        ),
    )
    aplicar_borde_hover(tarjeta_ranura_guardado, color="#8092BCA5")

    return ft.Column(
        controls=[
            ft.Text(
                "Tu comparación de instalaciones",
                size=25,
                weight=ft.FontWeight.BOLD,
                color="#111827",
            ),

            ft.Text(
                "Todas las alternativas usan el mismo consumo "
                "y la misma tarifa. Puedes decidir según inversión, "
                "ahorro y cobertura de tu consumo.",
                color="#64748B",
            ),

            ft.Row(
                controls=[tabla],
                scroll=ft.ScrollMode.HIDDEN,
            ),

            ft.Text(
                "El ahorro incluye compensación y saldo Wallet "
                "utilizado. El saldo pendiente no se suma al ahorro. "
                "Consulta el balance económico para ver el detalle."
            ),

            ft.Text(
                "Estimación con las hipótesis actuales: "
                "amortización simple, sin degradación, mantenimiento, "
                "financiación ni sustitución de equipos.",
                color="#64748B",
                size=12,
            ),

            ft.Container(
                margin=ft.Margin(top=8, bottom=8, left=0, right=0),
                padding=18,
                bgcolor="#ECFDF5",
                border=ft.Border.all(1, "#A7F3D0"),
                border_radius=18,
                content=ft.Column(
                    controls=[
                        ft.Row(
                            controls=[
                                aplicar_vidrio_icono(ft.Container(
                                    width=42,
                                    height=42,
                                    border_radius=21,
                                    bgcolor=FONDO_ICONO_TRANSLUCIDO, gradient=degradado_icono_translucido("#FFFFFF"),
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Icon(
                                        ft.Icons.PICTURE_AS_PDF,
                                        color="#166534",
                                        size=23,
                                    ),
                                )),
                                ft.Column(
                                    controls=[
                                        ft.Text(
                                            "Guarda tu resumen",
                                            size=17,
                                            weight=ft.FontWeight.BOLD,
                                            color="#166534",
                                        ),
                                        ft.Text(
                                            "Descarga un informe con los resultados, costes e hipótesis del cálculo.",
                                            size=11,
                                            color="#3F6212",
                                        ),
                                    ],
                                    spacing=2,
                                    expand=True,
                                ),
                            ],
                            spacing=12,
                        ),
                        boton_pdf,
                        estado_pdf,
                    ],
                    spacing=10,
                ),
            ),
            tarjeta_ranura_guardado,
        ],
        spacing=20,
        scroll=ft.ScrollMode.HIDDEN,
        expand=True,
    )

# Inicia una sesión de la aplicación. Las funciones internas comparten «datos» y los controles de esta ventana.
async def main(
    page: ft.Page,
):

    configurar_manejo_reset_windows()

    # ==========================================================
    # CONFIGURACIÓN
    # ==============================================================

    page.title = (
        "Asistente inteligente de autoconsumo fotovoltaico"
    )

    # Icono de la ventana y de la barra de tareas en Windows.
    page.window.icon = str(Path(__file__).resolve().parent / "assets" / "app_icon.ico")

    page.bgcolor = "#F5F7FA"

    page.padding = 0

    page.spacing = 0


    # Permite ejecutar el asistente en portátiles pequeños y tabletas; el
    # diseño cambia a navegación compacta cuando ya no cabe el lateral.
    page.window.min_width = 360

    page.window.min_height = 540

    # Abre maximizada, conservando la barra de título y sus controles
    # habituales de minimizar, restaurar y cerrar.
    page.window.full_screen = False
    page.window.maximized = True


    # ==========================================================
    # DATOS
    # ==============================================================

    # Estado compartido del proyecto: cada pantalla recibe este mismo diccionario.
    # «ubicacion» aporta coordenadas y tejado; «solar», la estimación de producción;
    # «consumo», la demanda manual o del CSV; «dimensionado», los equipos elegidos;
    # «bateria», perfiles, simulaciones y selección; «balance_economico», costes y resultados.
    # «paso» y «progreso» controlan la navegación. Los resultados dependientes deben
    # volver a calcularse cuando cambia uno de sus datos de partida.
    datos = {

        "paso": 1,


        # ======================================================
        # PASO 1 · UBICACIÓN
        # ==============================================================

        "ubicacion": {

            "direccion": "",

            "latitud": None,

            "longitud": None,

            "puntos_tejado": [],

            "area_tejado": 0.0,

            "ancho_tejado": 0.0,

            "alto_tejado": 0.0,

            "inclinacion_tejado": 30.0,

            "azimut_tejado": 0.0,
        },


        # ======================================================
        # PASO 2 · DATOS SOLARES
        # ==============================================================

        "solar": {

            "potencia_kwp": None,

            "perdidas_sistema_pct": 14.0,

            "inclinacion": 30.0,

            "azimut": 0.0,

            "latitud": None,

            "longitud": None,

            "resultados": None,

            "respuesta_pvgis": None,

            "perfil_fv_horario": None,
        },


        # ======================================================
        # PASO 2 · CONSUMO
        # ==============================================================

        "consumo": {

            "consumo_anual_kwh": None,

            "consumo_diario_medio_kwh": None,

            "origen_dato": None,

            "perfil_horario": None,

            "nombre_factura": None,

            "ruta_factura": None,

            "numero_registros": None,

            "fecha_inicial": None,

            "fecha_final": None,

            "dias_periodo": None,
        },


        # ======================================================
        # PASO 3 · DIMENSIONADO FV
        # ==============================================================

        "dimensionado": {

            "modulo": None,

            # --------------------------------------------------
            # ESTRATEGIA
            # --------------------------------------------------

            "estrategia": None,

            # mayor_potencia
            # adecuar_consumo


            # --------------------------------------------------
            # CONFIGURACIÓN FV
            # --------------------------------------------------

            "numero_paneles": None,

            "potencia_kwp": None,

            "produccion_anual_kwh": None,

            "cobertura_pct": None,

            "excedente_kwh": None,

            "deficit_kwh": None,


            # --------------------------------------------------
            # COLOCACIÓN
            # --------------------------------------------------

            "orientacion_panel": None,

            "filas_paneles": None,

            "columnas_paneles": None,

            "area_ocupada_m2": None,

            "ocupacion_tejado_pct": None,


            # --------------------------------------------------
            # CÁLCULOS
            # --------------------------------------------------

            "produccion_especifica_kwh_kwp": None,

            "produccion_por_panel_kwh": None,

            "paneles_consumo": None,

            "max_paneles_tejado": None,

            "calculo_adecuar_consumo": None,


            # --------------------------------------------------
            # INVERSOR
            # --------------------------------------------------

            "inversor": None,

            "inversor_seleccionado": None,


            # --------------------------------------------------
            # PRODUCCIÓN HORARIA
            # --------------------------------------------------

            "perfil_fv_horario": None,
        },


        # ======================================================
        # PASO 4 · BATERÍAS
        # ==============================================================

        "bateria": {

            "analisis_completado": False,

            "completado": False,

            "perfil_consumo": None,

            "perfil_consumo_info": None,

            "perfil_fv": None,

            "anio_pvgis": None,

            "balance_sin_bateria": None,

            "candidatos": [],

            "recomendada": None,

            "seleccionada": None,

            "seleccion_automatica": False,

            "motivo_recomendacion": None,
        },


        # ======================================================
        # PASO 5 · BALANCE ECONÓMICO
        # ==============================================================

        "balance_economico": {

            "completado": False,

            "tarifa": None,

            "precio_p1_eur_kwh": None,

            "precio_p2_eur_kwh": None,

            "precio_p3_eur_kwh": None,

            "precio_excedente_eur_kwh": None,

            "coste_fv_eur": None,

            "costes_baterias": {},

            "considerar_wallet": True,

            "resultado": None,
        },


        # ======================================================
        # PASO 6 · RESULTADOS
        # ==============================================================

        "resultados": {

            "completado": False,
        },


        # ======================================================
        # PROGRESO
        # ==============================================================

        "progreso": {

            "max_paso_desbloqueado": 1,

            "paso_recien_desbloqueado": None,
        },
    }

    registrar_datos_iniciales(datos)

    # ==========================================================
    # ESTADO UI
    # ==============================================================

    estado_ui = {

        "menu_animado": False,

        "cambiando_paso": False,

        "aviso_carga_mostrado": False,

        "aviso_carga_cerrado": False,

        "proyecto_cargado_recientemente": False,

        "elementos_menu": [],
    }

    def crear_tarjeta_ranura_lateral(animar_entrada=False, compacto=False):
        """Controles compactos de guardado visibles durante cualquier paso."""
        try:
            guardado_actual = cargar_ranura()
        except Exception:
            guardado_actual = None

        aviso_de_carga_completada = estado_ui["proyecto_cargado_recientemente"]
        mostrar_aviso_carga = not compacto and guardado_actual is not None and (
            aviso_de_carga_completada
            or (
                not estado_ui["aviso_carga_mostrado"]
                and not estado_ui["aviso_carga_cerrado"]
            )
        )
        if mostrar_aviso_carga and not aviso_de_carga_completada:
            estado_ui["aviso_carga_mostrado"] = True

        if guardado_actual:
            try:
                fecha = datetime.fromisoformat(
                    guardado_actual.get("guardado_en", "")
                ).astimezone().strftime("%d/%m/%Y a las %H:%M")
                direccion_guardada = (
                    guardado_actual.get("datos", {})
                    .get("ubicacion", {})
                    .get("direccion")
                    or "Ubicación sin nombre"
                )
                texto_estado = ft.Text(
                    f"Guardado el {fecha}\n{direccion_guardada}",
                    size=10 if compacto else 11,
                    weight=ft.FontWeight.W_500,
                    color="#166534",
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                )
            except (TypeError, ValueError):
                texto_estado = ft.Text(
                    "Hay una ubicación guardada en este equipo.",
                    size=10 if compacto else 11,
                    weight=ft.FontWeight.W_500,
                    color="#334155",
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                )
        else:
            texto_estado = ft.Text(
                "Sin ubicaciones guardadas. Guarda una para retomarla después.",
                size=10 if compacto else 11,
                weight=ft.FontWeight.W_500,
                color="#475569",
                max_lines=2,
                overflow=ft.TextOverflow.ELLIPSIS,
            )

        icono_logo_ranura = ft.Icon(
            ft.Icons.SAVE_OUTLINED,
            size=14 if compacto else 16,
            color="#15803D" if guardado_actual else "#64748B",
            shadows=None,
        )
        logo_ranura = aplicar_vidrio_icono(ft.Container(
            width=26 if compacto else 29,
            height=26 if compacto else 29,
            border_radius=15,
            alignment=ft.Alignment.CENTER,
            bgcolor=FONDO_ICONO_TRANSLUCIDO, gradient=degradado_icono_translucido("#FFFFFF"),
            border=None,
            shadow=ft.BoxShadow(
                blur_radius=15,
                spread_radius=0,
                color="#100F172A",
                offset=ft.Offset(0, 0),
            ),
            content=icono_logo_ranura,
        ))
        guardando_lateral = {"en_curso": False}

        async def guardar_desde_lateral(e=None):
            if guardando_lateral["en_curso"]:
                return
            guardando_lateral["en_curso"] = True
            try:
                await asyncio.gather(
                    expandir_capsula_ranura(page, boton_guardar, sincronizar_animacion=True),
                    expandir_disquete_guardar(page, icono_guardar, sincronizar_capsula=True),
                )
                guardado = guardar_proyecto_desde_inicio(datos)
                fecha_guardado = datetime.fromisoformat(
                    guardado["guardado_en"]
                ).astimezone().strftime("%d/%m/%Y a las %H:%M")
                direccion_guardada = (
                    guardado["datos"]["ubicacion"].get("direccion")
                    or "Ubicación sin nombre"
                )
                actualizar_texto_boton_burbuja(boton_guardar, "Guardado")
                texto_estado.value = f"Guardado el {fecha_guardado}\n{direccion_guardada}"
                texto_estado.color = "#166534"
                logo_ranura.bgcolor = FONDO_ICONO_TRANSLUCIDO
                logo_ranura.shadow = sombra_vidrio_icono()
                icono_logo_ranura.color = "#15803D"
                icono_logo_ranura.shadows = None
                # El botón se crea deshabilitado si aún no había una ranura.
                # Habilitarlo al guardar permite cargar sin cambiar de paso.
                boton_cargar.disabled = False
                boton_cargar.opacity = 1
            except Exception as error:
                texto_estado.value = f"No se pudo guardar: {error}"
                texto_estado.color = "#B91C1C"
            finally:
                guardando_lateral["en_curso"] = False
            page.update()

        async def cargar_desde_lateral(e=None):
            try:
                await asyncio.gather(
                    expandir_capsula_ranura(page, boton_cargar, sincronizar_animacion=True),
                    animar_flecha_cargar(page, icono_cargar),
                )
                guardado = cargar_ranura()
                if not guardado:
                    texto_estado.value = "La ranura está vacía."
                    texto_estado.color = "#B91C1C"
                    page.update()
                    return
                datos.clear()
                datos.update(guardado["datos"])
                # Solo recupera ubicación y tejado, también desde ranuras antiguas.
                preparar_proyecto_cargado(datos)
                datos["_animar_mapa_al_cargar"] = len(
                    datos.get("ubicacion", {}).get("puntos_tejado") or []
                ) == 4
                estado_ui["proyecto_cargado_recientemente"] = True
                estado_ui["aviso_carga_cerrado"] = False
                mostrar_aplicacion()
            except Exception as error:
                texto_estado.value = f"No se pudo cargar: {error}"
                texto_estado.color = "#B91C1C"
                page.update()

        boton_guardar = crear_boton_burbuja(
            texto="Guardar",
            icono=ft.Icons.SAVE_OUTLINED,
            accion=guardar_desde_lateral,
            # Reserva espacio para «Guardado» sin pegarlo al borde derecho.
            ancho=132,
            alto=38,
            color_texto="#166534",
            feedback_click=False,
            sin_hover=True,
            relieve_neutro=True,
            color_fondo_normal="#FFFFFF",
            color_fondo_hover="#FFFFFF",
        )
        boton_guardar._guardar_estilo_original = True
        icono_guardar = boton_guardar.content.controls[0]
        icono_guardar.animate_scale = ft.Animation(
            160,
            ft.AnimationCurve.EASE_OUT_BACK,
        )
        boton_cargar = crear_boton_burbuja(
            texto="Cargar",
            icono=ft.Icons.RESTORE_OUTLINED,
            accion=cargar_desde_lateral,
            ancho=105,
            alto=38,
            color_texto="#1D4ED8",
            feedback_click=False,
            sin_hover=True,
            habilitado=guardado_actual is not None,
            relieve_neutro=True,
        )
        # El tinte se conserva también al guardar, cargar o pasar el cursor.
        for boton, acento in ((boton_guardar, '#15803D'), (boton_cargar, '#2563EB')):
            boton._tinte_vidrio = acento
            boton._aplicar_tinte()
        aplicar_borde_hover(boton_guardar, color="#B315803D", color_reposo="#6615803D")
        aplicar_borde_hover(boton_cargar, color="#B32563EB", color_reposo="#662563EB")
        aplicar_expansion_hover(boton_guardar)
        aplicar_expansion_hover(boton_cargar)
        icono_cargar = boton_cargar.content.controls[0]
        icono_cargar.animate_rotation = ft.Animation(
            460,
            ft.AnimationCurve.EASE_IN_OUT,
        )
        icono_cargar.animate_scale = ft.Animation(
            180,
            ft.AnimationCurve.EASE_OUT_BACK,
        )
        icono_cargar.weight = 400
        icono_cargar.grade = 0

        def cerrar_aviso_carga(e=None):
            estado_ui["aviso_carga_cerrado"] = True
            estado_ui["proyecto_cargado_recientemente"] = False
            aviso_carga.visible = False
            page.update()

        color_aviso = "#15803D" if aviso_de_carga_completada else "#2563EB"
        color_titulo_aviso = "#166534" if aviso_de_carga_completada else "#1E3A8A"
        fondo_aviso = "#F0FDF4" if aviso_de_carga_completada else "#F8FBFF"
        borde_aviso = "#BBF7D0" if aviso_de_carga_completada else "#BFDBFE"
        aviso_carga = ft.Container(
            visible=mostrar_aviso_carga,
            padding=ft.Padding(left=9, right=7, top=8, bottom=8),
            border_radius=12,
            bgcolor=fondo_aviso,
            border=ft.Border.all(1, borde_aviso),
            shadow=ft.BoxShadow(
                blur_radius=10,
                spread_radius=0,
                offset=ft.Offset(0, 3),
                color=("#2634D399" if aviso_de_carga_completada else "#263B82F6"),
            ),
            content=ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.CHECK_CIRCLE_OUTLINED
                        if aviso_de_carga_completada
                        else ft.Icons.RESTORE_OUTLINED,
                        size=17,
                        color=color_aviso,
                    ),
                    ft.Column(
                        controls=[
                            ft.Text(
                                "Ubicación cargada correctamente"
                                if aviso_de_carga_completada
                                else "Tienes una ubicación guardada",
                                size=10,
                                weight=ft.FontWeight.BOLD,
                                color=color_titulo_aviso,
                            ),
                            ft.Text(
                                "Completa los demás pasos desde cero."
                                if aviso_de_carga_completada
                                else "Pulsa Cargar para retomarlo.",
                                size=9,
                                color="#475569",
                            ),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.Container(
                        width=23,
                        height=23,
                        border_radius=12,
                        alignment=ft.Alignment.CENTER,
                        tooltip="Cerrar aviso",
                        ink=True,
                        on_click=cerrar_aviso_carga,
                        content=ft.Icon(ft.Icons.CLOSE_ROUNDED, size=14, color="#64748B"),
                    ),
                ],
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        tarjeta_ranura = CapsulaVidrio(
            tinte='#15803D',
            margin=ft.Margin(
                left=0,
                right=0,
                top=5 if compacto else 8,
                bottom=6 if compacto else 10,
            ),
            width=270,
            padding=ft.Padding(
                left=10 if compacto else 12,
                right=10 if compacto else 12,
                top=8 if compacto else 11,
                bottom=8 if compacto else 11,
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
            opacity=0 if animar_entrada else 1,
            scale=0.96 if animar_entrada else 1,
            offset=ft.Offset(0, 0.04) if animar_entrada else ft.Offset(0, 0),
            animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
            animate_opacity=ft.Animation(210, ft.AnimationCurve.EASE_OUT),
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            logo_ranura,
                            ft.Text(
                                "Ranura de guardado",
                                size=12 if compacto else 13,
                                weight=ft.FontWeight.BOLD,
                                color="#0F172A",
                                expand=True,
                            ),
                        ],
                        spacing=8,
                    ),
                    texto_estado,
                    aviso_carga,
                    ft.Row(
                        controls=[boton_guardar, boton_cargar],
                        spacing=6,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
                spacing=5 if compacto else 8,
                tight=True,
            ),
        )
        aplicar_borde_hover(tarjeta_ranura, color="#8092BCA5")
        return tarjeta_ranura


    # ==========================================================
    # CONTENIDO
    # ==============================================================

    contenido = ft.Container(

        expand=True,

        bgcolor="#F5F7FA",

        padding=25,

        opacity=1,

        scale=1,

        offset=ft.Offset(0, 0),

        animate_opacity=ft.Animation(
            140,
            ft.AnimationCurve.EASE_IN_OUT,
        ),

        animate_scale=ft.Animation(
            280,
            ft.AnimationCurve.EASE_IN_OUT,
        ),

        animate_offset=ft.Animation(
            300,
            ft.AnimationCurve.EASE_IN_OUT,
        ),
    )


    # ==========================================================
    # PASO COMPLETO
    # ==============================================================

    # Valida los datos obligatorios del paso antes de permitir avanzar; una animación completada no implica datos válidos.
    def paso_completo(
        numero,
    ):

        # ======================================================
        # 1 · UBICACIÓN
        # ==============================================================

        if numero == 1:

            u = datos[
                "ubicacion"
            ]


            return (

                u.get(
                    "latitud"
                )
                is not None

                and

                u.get(
                    "longitud"
                )
                is not None

                and

                len(
                    u.get(
                        "puntos_tejado",
                        [],
                    )
                )
                ==
                4

                and

                (
                    u.get(
                        "area_tejado"
                    )
                    or
                    0
                )
                >
                0

                and

                (
                    u.get(
                        "ancho_tejado"
                    )
                    or
                    0
                )
                >
                0

                and

                (
                    u.get(
                        "alto_tejado"
                    )
                    or
                    0
                )
                >
                0
            )


        # ======================================================
        # 2 · SOLAR + CONSUMO
        # ==============================================================

        if numero == 2:

            solar_ok = (

                datos[
                    "solar"
                ].get(
                    "resultados"
                )
                is not None
            )


            consumo_ok = (

                (
                    datos[
                        "consumo"
                    ].get(
                        "consumo_anual_kwh"
                    )
                    or
                    0
                )
                >
                0
            )


            return (

                solar_ok

                and

                consumo_ok
            )


        # ======================================================
        # 3 · DIMENSIONADO
        # ==============================================================

        if numero == 3:

            d = datos[
                "dimensionado"
            ]


            estrategia = d.get(
                "estrategia"
            )


            return (

                d.get(
                    "modulo"
                )
                is not None

                and

                estrategia
                in
                (
                    "mayor_potencia",
                    "adecuar_consumo",
                )

                and

                (
                    d.get(
                        "numero_paneles"
                    )
                    or
                    0
                )
                >
                0

                and

                (
                    d.get(
                        "potencia_kwp"
                    )
                    or
                    0
                )
                >
                0
            )


        # ======================================================
        # 4 · BATERÍAS
        # ==============================================================

        if numero == 4:

            bateria = datos.get(
                "bateria",
                {},
            )


            return bool(
                bateria.get("analisis_completado")
            )


        # ======================================================
        # 5 · BALANCE ECONÓMICO
        # ==============================================================

        if numero == 5:

            economia = datos.get(
                "balance_economico",
                {},
            )


            return bool(

                economia.get(
                    "completado"
                )
            )


        return False


    # ==========================================================
    # CAMBIAR PASO DESDE MENÚ
    # ==============================================================

    def guardar_progreso_automatico(e=None):
        """Conserva los apartados confirmados al cerrar o desconectar."""
        # El cierre/desconexión de una sesión sin cargar no debe sustituir la
        # ranura existente por un proyecto vacío.
        if not tiene_tejado_guardable(datos):
            return
        try:
            guardar_proyecto_desde_inicio(datos)
        except Exception:
            # El cambio de pantalla debe seguir funcionando aunque falle el disco.
            pass

    page.on_close = guardar_progreso_automatico
    page.on_disconnect = guardar_progreso_automatico

    # Coordina el cambio de paso con los efectos visuales para que menú y contenido reflejen la misma selección.
    async def transicionar_a_paso(numero):
        """Mueve el contorno y sincroniza el pulso de iconos y candado."""
        actual = datos["paso"]

        if numero == actual:
            return
        # Avisa de las ediciones pendientes sin impedir cambiar de paso.
        if actual == 2 and datos.get('_cambios_sin_guardar'):
            avisar_cambios_sin_guardar(page, datos['_cambios_sin_guardar'])

        datos["paso"] = numero

        indice = numero - 1
        indicadores = estado_ui.get("indicadores_progreso", [])
        iconos_capsulas = estado_ui.get("iconos_capsulas", [])
        if not (0 <= indice < len(indicadores)):
            return

        icono_paso, numero_paso = indicadores[indice]
        numero_origen = indicadores[actual - 1][1] if 0 <= actual - 1 < len(indicadores) else None
        acento_icono = ACENTOS_MENU[numero]
        fondo_acento = FONDOS_ICONOS_MENU[numero]
        componentes_capsula = (
            iconos_capsulas[indice]
            if indice < len(iconos_capsulas)
            else None
        )
        if componentes_capsula is None:
            return

        (
            fondo_capsula_icono,
            icono_central,
            texto_capsula,
            estado_capsula,
            icono_estado_capsula,
            subrayado_capsula,
            subrayado_consumo,
        ) = componentes_capsula

        icono_superior = icono_paso.content
        duracion_transicion = 350
        escala_icono_central = icono_central.scale
        opacidad_icono_central = icono_central.opacity
        escala_central_original = fondo_capsula_icono.scale
        icono_estado_original = icono_estado_capsula.icon
        color_estado_original = icono_estado_capsula.color
        fondo_estado_original = estado_capsula.bgcolor
        escala_estado_original = estado_capsula.scale
        rotacion_estado_original = estado_capsula.rotate
        animar_apertura_candado = icono_estado_original == ft.Icons.LOCK_OUTLINE

        # Anima el menú que ya está montado. Así la barra inferior y el
        # selector lateral pueden recorrer sus trayectos al mismo tiempo.
        opcion_deslizante = estado_ui.get("opcion_deslizante")
        geometria = estado_ui.get("geometria_deslizador", {})
        distancia = geometria.get("distancia", 68)
        ajuste = geometria.get("ajuste_centrado", 4)
        if opcion_deslizante is not None:
            # Actualiza el control del Stack directamente para que Flet
            # interpole su posición desde la cápsula que estaba seleccionada.
            # La actualización específica evita que el cambio se pierda entre
            # las actualizaciones de los iconos y del resto de la página.
            opcion_deslizante.animate_position = ft.Animation(
                420,
                ft.AnimationCurve.EASE_IN_OUT,
            )
            # La expansión por hover no debe arrastrarse al resto del trayecto.
            opcion_deslizante.scale = 1
            opcion_deslizante.offset = ft.Offset(0, 0)
            opcion_deslizante.top = (numero - 1) * distancia - ajuste
            opcion_deslizante.update()

        if 0 <= actual - 1 < len(iconos_capsulas):
            iconos_capsulas[actual - 1][5].width = 0
            if iconos_capsulas[actual - 1][6] is not None:
                iconos_capsulas[actual - 1][6].width = 0
        subrayado_capsula.width = (105 if texto_capsula.size == 14 else 113) if numero == 2 else min(140, len(max(texto_capsula.value.split('\n'), key=len)) * 8.5)
        if subrayado_consumo is not None:
            subrayado_consumo.width = 67

        # El deslizador inicia el recorrido en el primer fotograma; las
        # cápsulas e indicadores terminan su realce justo al completar esos
        # mismos 420 ms (70 ms de apertura + 350 ms de animación).
        icono_paso.animate = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        icono_paso.animate_scale = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        icono_paso.animate_opacity = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        fondo_capsula_icono.animate = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        fondo_capsula_icono.animate_scale = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        icono_central.animate_scale = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        icono_central.animate_opacity = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        estado_capsula.animate = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        estado_capsula.animate_scale = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        numero_paso.animate = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        numero_paso.animate_scale = ft.Animation(duracion_transicion, ft.AnimationCurve.EASE_IN_OUT)
        if numero_origen is not None:
            numero_origen.animate_scale = ft.Animation(
                duracion_transicion, ft.AnimationCurve.EASE_IN_OUT
            )

        icono_paso.scale = 0.78
        icono_paso.opacity = 0.58
        fondo_capsula_icono.scale = 0.82
        fondo_capsula_icono.bgcolor = FONDO_ICONO_TRANSLUCIDO
        icono_central.scale = 0.78
        icono_central.opacity = 0.58
        # Los nombres conservan color, tamaño y opacidad mientras pasa el borde.
        numero_paso.scale = 0.88
        if animar_apertura_candado:
            icono_estado_capsula.icon = ft.Icons.LOCK_OUTLINE
            icono_estado_capsula.color = "#64748B"
            estado_capsula.scale = 0.84
            estado_capsula.rotate = -0.18
        page.update()

        await asyncio.sleep(0.07)

        # Al abrirse el candado, los iconos se realzan mientras el contorno
        # sigue deslizándose. Los nombres mantienen el acento de su apartado.
        if animar_apertura_candado:
            icono_estado_capsula.icon = ft.Icons.LOCK_OPEN_OUTLINED
            icono_estado_capsula.color = "#16A34A"
            estado_capsula.bgcolor = FONDO_ICONO_TRANSLUCIDO
            estado_capsula.scale = 1.14
            estado_capsula.rotate = 0.16
        if isinstance(icono_superior, ft.Icon):
            icono_superior.color = acento_icono
            icono_superior.shadows = None
        icono_paso.bgcolor = FONDO_ICONO_TRANSLUCIDO
        icono_paso.shadow = sombra_vidrio_icono()
        icono_paso.scale = 1.12
        icono_paso.opacity = 1
        fondo_capsula_icono.bgcolor = FONDO_ICONO_TRANSLUCIDO
        fondo_capsula_icono.shadow = sombra_vidrio_icono()
        fondo_capsula_icono.scale = 1.14
        icono_central.color = acento_icono
        icono_central.shadows = None
        icono_central.scale = 1.12
        icono_central.opacity = 1
        # El número nuevo crece durante todo el desplazamiento del selector;
        # el anterior se reduce hasta el tamaño de los pasos no seleccionados.
        numero_paso.bgcolor = "#FFFFFF"
        # Un borde uniforme conserva la forma circular durante toda la animación.
        numero_paso.border = ft.Border.all(2.5, "#16A34A")
        numero_paso.shadow = ft.BoxShadow(
            blur_radius=16,
            color="#2516A34A",
            offset=ft.Offset(0, 0),
        )
        if isinstance(numero_paso.content, ft.Text):
            numero_paso.content.color = "#14532D"
        numero_paso.scale = 1.15
        if numero_origen is not None:
            numero_origen.scale = 0.86
        page.update()

        # Suaviza la salida del apartado mientras termina de moverse el menú.
        await asyncio.sleep(0.21)
        contenido.opacity = 0.72
        contenido.update()
        await asyncio.sleep(0.14)

        # El contenido se reconstruye cuando ambos deslizamientos han
        # completado su recorrido de 420 ms.

        # Mantiene el color del paso de destino hasta que se reconstruye el menú.
        icono_paso.bgcolor = FONDO_ICONO_TRANSLUCIDO
        icono_paso.scale = 1
        icono_paso.opacity = 1
        if isinstance(icono_superior, ft.Icon):
            icono_superior.color = acento_icono
        icono_paso.update()
        # La opción destino queda con el mismo icono verde que el indicador
        # superior; los valores grises iniciales solo sirven para el arranque
        # visual de la animación.
        fondo_capsula_icono.bgcolor = FONDO_ICONO_TRANSLUCIDO
        fondo_capsula_icono.scale = escala_central_original
        icono_central.color = acento_icono
        icono_central.scale = escala_icono_central
        icono_central.opacity = opacidad_icono_central
        fondo_capsula_icono.update()
        if animar_apertura_candado:
            # El candado se abre una sola vez y conserva el estado abierto.
            icono_estado_capsula.icon = ft.Icons.LOCK_OPEN_OUTLINED
            icono_estado_capsula.color = "#16A34A"
            estado_capsula.bgcolor = FONDO_ICONO_TRANSLUCIDO
            estado_capsula.scale = escala_estado_original
            estado_capsula.rotate = rotacion_estado_original
        else:
            icono_estado_capsula.icon = icono_estado_original
            icono_estado_capsula.color = color_estado_original
            estado_capsula.bgcolor = FONDO_ICONO_TRANSLUCIDO
            estado_capsula.scale = escala_estado_original
            estado_capsula.rotate = rotacion_estado_original
        icono_estado_capsula.update()
        estado_capsula.update()
        if datos["progreso"].get("paso_recien_desbloqueado") == numero:
            # El candado ya se abrió durante el desplazamiento. Al reconstruir
            # el menú se muestra el paso activo directamente, sin repetirlo.
            datos["progreso"]["paso_recien_desbloqueado"] = None
        mostrar_aplicacion(opacidad_inicial=0.72)
        await asyncio.sleep(0.04)
        contenido.opacity = 1
        contenido.update()


    async def cambiar_paso_animado(numero):
        if estado_ui["cambiando_paso"]:
            return

        maximo = datos["progreso"]["max_paso_desbloqueado"]

        if numero > maximo:
            return

        estado_ui["cambiando_paso"] = True

        try:
            await transicionar_a_paso(numero)
        finally:
            estado_ui["cambiando_paso"] = False


    def cambiar_paso(
        numero,
    ):

        maximo = datos[
            "progreso"
        ][
            "max_paso_desbloqueado"
        ]


        if numero > maximo:

            return


        page.run_task(
            cambiar_paso_animado,
            numero,
        )


    # ==========================================================
    # ANTERIOR
    # ==============================================================

    # Gestiona el retroceso del usuario a una pantalla anterior.
    def anterior_paso():

        if datos[
            "paso"
        ] > 1:

            cambiar_paso(
                datos["paso"] - 1
            )


    # ==========================================================
    # AVANZAR
    # ==============================================================

    async def avanzar_animado():

        if estado_ui[
            "cambiando_paso"
        ]:

            return


        actual = datos[
            "paso"
        ]


        if actual >= 5:

            return


        if not paso_completo(
            actual
        ):

            return


        estado_ui[
            "cambiando_paso"
        ] = True


        siguiente_numero = (

            actual

            +

            1
        )


        progreso = datos[
            "progreso"
        ]


        nuevo_desbloqueo = (

            siguiente_numero

            >

            progreso[
                "max_paso_desbloqueado"
            ]
        )


        # ======================================================
        # DESBLOQUEAR
        # ==============================================================

        if nuevo_desbloqueo:

            progreso[
                "max_paso_desbloqueado"
            ] = siguiente_numero


            progreso[
                "paso_recien_desbloqueado"
            ] = siguiente_numero


        try:
            await transicionar_a_paso(
                siguiente_numero
            )
        finally:
            if nuevo_desbloqueo:
                progreso["paso_recien_desbloqueado"] = None
            estado_ui["cambiando_paso"] = False


    # ==========================================================
    # SIGUIENTE
    # ==============================================================

    # Es la acción de avance utilizada por las pantallas; la navegación comprueba antes los requisitos.
    def siguiente_paso():

        page.run_task(
            avanzar_animado
        )


    # ==========================================================
    # MENÚ
    # ==============================================================

    def ir_ubicacion(e=None):

        cambiar_paso(
            1
        )


    def ir_solar(e=None):

        cambiar_paso(
            2
        )


    def ir_dimensionado(e=None):

        cambiar_paso(
            3
        )


    def ir_baterias(e=None):

        cambiar_paso(
            4
        )


    def ir_balance(e=None):

        cambiar_paso(
            5
        )


    # ==========================================================
    # RESUMEN DE LA COMPARACIÓN
    # ==============================================================

    # Actúa como selector de pantalla: lee datos['paso'] y llama al constructor del apartado correspondiente.
    # Se pasa el mismo diccionario para conservar las elecciones entre pantallas.
    def obtener_contenido():

        paso = datos[
            "paso"
        ]


        if paso == 1:

            return mostrar_ubicacion(

                page,

                datos,

                siguiente_paso,

                anterior_paso,
            )


        if paso == 2:

            return mostrar_datos_solares(

                page,

                datos,

                siguiente_paso,

                anterior_paso,
            )


        if paso == 3:

            return mostrar_dimensionado(

                page,

                datos,

                siguiente_paso,

                anterior_paso,
            )


        if paso == 4:

            return mostrar_baterias(

                page,

                datos,

                siguiente_paso,

                anterior_paso,
            )


        if paso == 5:

            return mostrar_balance_economico(

                page,

                datos,

                siguiente_paso,

                anterior_paso,

                volver_inicio=lambda: cambiar_paso(1),
            )


        # Si un guardado antiguo apunta al paso final retirado, vuelve al balance.
        datos["paso"] = 5
        return mostrar_balance_economico(
            page,
            datos,
            siguiente_paso,
            anterior_paso,
            volver_inicio=lambda: cambiar_paso(1),
        )


    # ==========================================================
    # ANIMACIÓN ENTRADA MENÚ
    # ==============================================================

    async def animar_menu(
        controles,
    ):

        await asyncio.sleep(
            0.20
        )


        for control in controles:

            control.opacity = 1


            control.offset = ft.Offset(
                0,
                0,
            )


            control.scale = 1


            try:

                control.update()

            except Exception:

                pass


            await asyncio.sleep(
                0.11
            )


    # ==========================================================
    # ANIMACIÓN DESBLOQUEO
    # ==============================================================

    async def animar_desbloqueo(
        info,
    ):

        if not info:

            return


        capsula = info[
            "capsula"
        ]


        circulo = info[
            "estado"
        ]


        icono = info[
            "icono"
        ]

        capsula_bgcolor = info.get("capsula_bgcolor", "#F8FAFC")
        capsula_border = info.get("capsula_border")
        capsula_shadow = info.get("capsula_shadow")
        activo = info.get("activo", False)


        await asyncio.sleep(0.04)

        # El candado se inclina y se encoge antes de abrirse.
        circulo.scale = 0.86
        circulo.rotate = -0.22


        try:

            capsula.update()

            circulo.update()

        except Exception:

            return


        await asyncio.sleep(0.09)


        icono.icon = (
            ft.Icons.LOCK_OPEN_OUTLINED
        )


        icono.color = "#16A34A"


        circulo.bgcolor = "#ECFDF5"

        circulo.scale = 1.12
        circulo.rotate = 0.20


        try:

            icono.update()

            circulo.update()

            capsula.update()

        except Exception:

            return

        # El candado abierto es solo el remate de la animación. El cuerpo de
        # la cápsula no recibe un resplandor verde que tape sus textos.
        await asyncio.sleep(0.22)

        icono.icon = (
            ft.Icons.RADIO_BUTTON_CHECKED
            if activo
            else ft.Icons.CHECK_CIRCLE_OUTLINE
        )
        icono.color = "#16A34A"
        circulo.bgcolor = "#DCFCE7"
        circulo.scale = 1
        circulo.rotate = 0
        capsula.bgcolor = capsula_bgcolor
        capsula.border = capsula_border
        capsula.shadow = capsula_shadow

        try:

            icono.update()
            circulo.update()
            capsula.update()

        except Exception:

            return


        await asyncio.sleep(0.11)


        circulo.scale = 1
        circulo.rotate = 0

        capsula.scale = 1


        try:

            circulo.update()

            capsula.update()

        except Exception:

            pass


    # ==========================================================
    # MOSTRAR APLICACIÓN
    # ==============================================================

    # Reconstruye la distribución de la ventana y enlaza contenido, menú y controles de navegación.
    def mostrar_aplicacion(
        animar_entrada=False,
        opacidad_inicial=1,
        paso_origen_menu=None,
    ):

        datos["paso"] = min(max(int(datos.get("paso") or 1), 1), 5)
        progreso_actual = datos.setdefault("progreso", {})
        progreso_actual["max_paso_desbloqueado"] = min(
            max(int(progreso_actual.get("max_paso_desbloqueado") or 1), 1),
            5,
        )

        ancho_vista = float(getattr(page, "width", None) or 1280)
        alto_vista = float(getattr(page, "height", None) or 900)
        es_compacto = ancho_vista < 1100
        compacto_vertical = alto_vista < 1050
        estado_ui["tramo_pantalla"] = "compacto" if es_compacto else "escritorio"
        estado_ui["tramo_vertical"] = "compacto" if compacto_vertical else "normal"
        contenido.padding = 10 if ancho_vista < 650 else (16 if es_compacto else 25)

        contenido.opacity = opacidad_inicial
        contenido.content = (
            obtener_contenido()
        )


        progreso = datos[
            "progreso"
        ]


        (
            menu,
            elementos,
            desbloqueo,
            indicadores,
            opcion_deslizante,
            geometria_deslizador,
            iconos_capsulas,
        ) = crear_menu_lateral(

            accion_ubicacion=
                ir_ubicacion,

            accion_solar=
                ir_solar,

            accion_dimensionado=
                ir_dimensionado,

            accion_baterias=
                ir_baterias,

            accion_balance=
                ir_balance,

            paso_actual=
                datos[
                    "paso"
                ],

            max_paso_desbloqueado=
                progreso[
                    "max_paso_desbloqueado"
                ],

            paso_recien_desbloqueado=
                progreso[
                    "paso_recien_desbloqueado"
                ],

            animacion_entrada=
                animar_entrada,

            paso_origen_deslizamiento=
                paso_origen_menu,

            mostrar_cabecera=False,
            compacto=compacto_vertical,
        )

        estado_ui["elementos_menu"] = elementos
        estado_ui["indicadores_progreso"] = indicadores
        estado_ui["iconos_capsulas"] = iconos_capsulas
        estado_ui["opcion_deslizante"] = opcion_deslizante
        estado_ui["geometria_deslizador"] = geometria_deslizador
        tarjeta_ranura = crear_tarjeta_ranura_lateral(
            animar_entrada=animar_entrada,
            compacto=compacto_vertical,
        )
        if es_compacto:
            tarjeta_ranura.width = None
            tarjeta_ranura.expand = True
        if animar_entrada:
            elementos.append(tarjeta_ranura)


        cabecera_lateral = ft.Container(
            width=270,
            padding=ft.Padding(left=10, right=10, top=0, bottom=0),
            content=ft.Column(
                controls=[
                    aplicar_vidrio_icono(ft.Container(
                        width=48 if compacto_vertical else 58,
                        height=48 if compacto_vertical else 58,
                        border_radius=18 if compacto_vertical else 20,
                        gradient=degradado_icono_translucido("#FFFFFF"),
                        border=None,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(
                            ft.Icons.SOLAR_POWER,
                            size=27 if compacto_vertical else 32,
                            color="#15803D",
                        ),
                    )),
                    ft.Text(
                        "ENERGÍA SOLAR",
                        size=10,
                        weight=ft.FontWeight.BOLD,
                        color="#15803D",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Autoconsumo FV",
                        size=19 if compacto_vertical else 21,
                        weight=ft.FontWeight.BOLD,
                        color="#0F172A",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        "Asistente inteligente",
                        size=11,
                        color="#64748B",
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(
                        width=40,
                        height=2,
                        border_radius=2,
                        margin=ft.Margin(top=4, bottom=0),
                        bgcolor="#B8DEC5",
                    ),
                ],
                spacing=2,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        contenido_menu_lateral = ft.Column(
            controls=[menu, tarjeta_ranura],
            spacing=10,
            alignment=ft.MainAxisAlignment.START,
        )
        barra_lateral = ft.Container(
            content=ft.Column(
                controls=[cabecera_lateral, contenido_menu_lateral],
                spacing=10,
                alignment=ft.MainAxisAlignment.CENTER,
                scroll=ft.ScrollMode.HIDDEN,
                auto_scroll=False,
                expand=True,
            ),
            width=290,
            padding=ft.Padding(
                left=10,
                right=10,
                top=8,
                bottom=8,
            ),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_CENTER,
                end=ft.Alignment.BOTTOM_CENTER,
                colors=["#EAF1F8", "#DCE8F2"],
            ),
            opacity=0 if animar_entrada else 1,
            offset=ft.Offset(-0.16, 0) if animar_entrada else ft.Offset(0, 0),
            animate_offset=ft.Animation(360, ft.AnimationCurve.EASE_OUT_CUBIC),
            animate_opacity=ft.Animation(240, ft.AnimationCurve.EASE_OUT),
        )
        if animar_entrada:
            elementos.insert(0, barra_lateral)

        if es_compacto:
            acciones_paso = {
                1: ir_ubicacion,
                2: ir_solar,
                3: ir_dimensionado,
                4: ir_baterias,
                5: ir_balance,
            }
            nombres_paso = {
                1: "Ubicación y tejado",
                2: "Datos solares y consumo",
                3: "Dimensionado FV",
                4: "Baterías",
                5: "Balance económico",
            }
            maximo = progreso["max_paso_desbloqueado"]

            def cambiar_desde_selector(e):
                try:
                    acciones_paso[int(e.control.value)]()
                except (TypeError, ValueError, KeyError):
                    pass

            selector_paso = ft.Dropdown(
                label="Ir al apartado",
                value=str(datos["paso"]),
                options=[
                    ft.dropdown.Option(str(numero), f"{numero}. {nombre}")
                    for numero, nombre in nombres_paso.items()
                    if numero <= maximo
                ],
                on_select=cambiar_desde_selector,
                expand=True,
                dense=True,
            )
            cabecera_compacta = ft.Container(
                padding=ft.Padding(left=14, right=14, top=12, bottom=10),
                border_radius=18,
                bgcolor="#FFFFFF",
                border=ft.Border.all(1, "#DCE5EF"),
                content=ft.Row(
                    controls=[
                        aplicar_vidrio_icono(ft.Container(
                            width=38,
                            height=38,
                            border_radius=13,
                            bgcolor=FONDO_ICONO_TRANSLUCIDO, gradient=degradado_icono_translucido("#FFFFFF"),
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(
                                ft.Icons.SOLAR_POWER,
                                size=23,
                                color="#16A34A",
                            ),
                        )),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    "Autoconsumo FV",
                                    size=16,
                                    weight=ft.FontWeight.BOLD,
                                    color="#0F172A",
                                ),
                                ft.Text(
                                    f"Paso {datos['paso']} de 5",
                                    size=11,
                                    color="#64748B",
                                ),
                            ],
                            spacing=1,
                            expand=True,
                        ),
                    ],
                    spacing=10,
                ),
            )
            aplicacion = ft.Column(
                controls=[
                    cabecera_compacta,
                    selector_paso,
                    contenido,
                    tarjeta_ranura,
                ],
                spacing=10,
                expand=True,
            )
        else:
            aplicacion = ft.Row(
                controls=[
                    barra_lateral,
                    ft.Container(width=1, bgcolor="#E5E7EB"),
                    contenido,
                ],
                expand=True,
                spacing=0,
            )


        # Conserva la raíz al navegar dentro del mismo diseño. Así Flet solo
        # actualiza el menú y el apartado, sin desmontar toda la ventana.
        raiz_anterior = estado_ui.get("raiz_aplicacion")
        if (
            raiz_anterior is not None
            and estado_ui.get("raiz_compacta") == es_compacto
            and page.controls
            and page.controls[0] is raiz_anterior
        ):
            if es_compacto:
                raiz_anterior.controls[0] = cabecera_compacta
                raiz_anterior.controls[1] = selector_paso
                raiz_anterior.controls[3] = tarjeta_ranura
            else:
                raiz_anterior.controls[0] = barra_lateral
            aplicacion = raiz_anterior
        else:
            # También al entrar desde la bienvenida se publica un solo
            # fotograma; clean() dejaba visible una página vacía entre pasos.
            page.controls[:] = [aplicacion]
        estado_ui["raiz_aplicacion"] = aplicacion
        estado_ui["raiz_compacta"] = es_compacto
        page.update()


        if animar_entrada:

            page.run_task(

                animar_menu,

                elementos,
            )


        if desbloqueo:

            page.run_task(

                animar_desbloqueo,

                desbloqueo,
            )

    # Recompone el armazón solo cuando se cruza un punto de adaptación. El
    # resto de cambios de tamaño los resuelven las filas y columnas flexibles.
    estado_ui["tramo_pantalla"] = None

    # Adapta la distribución al nuevo tamaño disponible de la ventana.
    async def manejar_redimensionado(e=None):
        await asyncio.sleep(0.12)
        ancho = float(getattr(page, "width", None) or 1280)
        alto = float(getattr(page, "height", None) or 900)
        tramo = "compacto" if ancho < 1100 else "escritorio"
        tramo_vertical = "compacto" if alto < 1050 else "normal"
        contenido.padding = 10 if ancho < 650 else (16 if ancho < 1100 else 25)
        anterior = estado_ui.get("tramo_pantalla")
        anterior_vertical = estado_ui.get("tramo_vertical")
        cambio_distribucion = (
            (anterior is not None and anterior != tramo)
            or (anterior_vertical is not None and anterior_vertical != tramo_vertical)
        )
        if cambio_distribucion and estado_ui.get("menu_animado"):
            estado_ui["tramo_pantalla"] = tramo
            estado_ui["tramo_vertical"] = tramo_vertical
            mostrar_aplicacion()
        else:
            estado_ui["tramo_pantalla"] = tramo
            estado_ui["tramo_vertical"] = tramo_vertical

        adaptar_ubicacion = getattr(page, "_adaptar_ubicacion_resize", None)
        if callable(adaptar_ubicacion):
            adaptar_ubicacion()
        else:
            page.update()

    page.on_resize = lambda e: page.run_task(manejar_redimensionado, e)
    

    # ==========================================================
    # CERRAR BIENVENIDA
    # ==============================================================

    def cerrar_bienvenida(
        e=None,
    ):

        if not estado_ui[
            "menu_animado"
        ]:

            estado_ui[
                "menu_animado"
            ] = True


            mostrar_aplicacion(
                animar_entrada=True
            )


        else:

            mostrar_aplicacion()


    # ==========================================================
    # BIENVENIDA
    # ==============================================================

    (
        bienvenida,
        animar_bienvenida,
    ) = crear_pantalla_bienvenida(
        cerrar_bienvenida
    )


    # ==========================================================
    # ARRANQUE
    # ==============================================================

    page.add(
        bienvenida
    )


    page.update()


    await animar_bienvenida()


# ==============================================================
# EJECUTAR
# ==============================================================

if __name__ == '__main__':
    ft.run(main)
