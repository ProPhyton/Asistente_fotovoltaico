# PASO 2: PRODUCCIÓN SOLAR Y CONSUMO ANUAL
# Recoge los parámetros de PVGIS y permite introducir consumo manual o importar el CSV.
# Actualiza los datos de producción y consumo que necesitan dimensionado y baterías.

import asyncio
import math
from copy import deepcopy
import flet as ft
from core.ranura_guardado import invalidar_instalacion
from ui.estilos import degradado_icono_translucido, FONDO_ICONO_TRANSLUCIDO, aplicar_vidrio_icono

from pasos.pvgis import (
    consultar_pvgis,
    extraer_resultados_pvgis,
    calcular_inclinacion_recomendada,
)

from core.consumo import leer_consumo_csv
from core.perfil_consumo import preparar_perfil_csv_anual
from core.estimacion_consumo import estimar_consumo_hogar, PERFILES

from ui.botones_burbuja import (
    crear_boton_burbuja,
    actualizar_texto_boton_burbuja,
    aplicar_expansion_hover,
)
from ui.estilos import CapsulaVidrio
from ui.acciones_datos import confirmar_eliminacion, avisar_cambios_sin_guardar, mini_confirmacion_eliminar, aplicar_hover_papelera, animar_papelera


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
ROJO_CLARO = "#FEF2F2"

TEXTO = "#1F2937"
# Los textos secundarios conservan contraste sobre los fondos más coloreados.
GRIS = "#525E70"

BORDE = "#E5E7EB"
BLANCO = "#FFFFFF"

# Fondos más intensos para separar las tres secciones y hacer visibles los
# reflejos blancos de sus botones e iconos de vidrio, sin volverlos opacos.
FONDO_ESTIMACION_SOLAR = "#FFD3AC"
FONDO_CONSUMO_ELECTRICO = "#C5DAFF"
FONDO_ESTIMAR_CONSUMO = "#DFD0F8"


# ==============================================================
# MESES
# ==============================================================

MESES = [
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]

ICONOS_MESES = [
    (ft.Icons.SNOWING, "#0284C7", "#E0F2FE"),
    (ft.Icons.AC_UNIT, "#3B82F6", "#DBEAFE"),
    (ft.Icons.LOCAL_FLORIST, "#DB2777", "#FCE7F3"),
    (ft.Icons.LOCAL_FLORIST, "#16A34A", "#DCFCE7"),
    (ft.Icons.GRASS, "#65A30D", "#ECFCCB"),
    (ft.Icons.WATER_DROP, "#0284C7", "#E0F2FE"),
    (ft.Icons.BEACH_ACCESS, "#0369A1", "#CFFAFE"),
    (ft.Icons.WATER_DROP, "#0891B2", "#CFFAFE"),
    (ft.Icons.ECO, "#4D7C0F", "#ECFCCB"),
    (ft.Icons.PARK, "#B45309", "#FEF3C7"),
    (ft.Icons.FOGGY, "#475569", "#F1F5F9"),
    (ft.Icons.CLOUDY_SNOWING, "#2563EB", "#DBEAFE"),
]


_ESTADOS_AURA_CABECERAS = {}


# ==============================================================
# PASO 2
# ==============================================================

def mostrar_datos_solares(
    page,
    datos,
    siguiente,
    anterior,
):

    # Solo las ediciones del usuario generan pendientes; abrir una vista no.
    datos['_cambios_sin_guardar'] = []
    def marcar_pendiente(nombre, pendiente=True):
        pendientes = datos.setdefault('_cambios_sin_guardar', [])
        if pendiente and nombre not in pendientes:
            pendientes.append(nombre)
        elif not pendiente and nombre in pendientes:
            pendientes.remove(nombre)

    def puede_cambiar_bloque(destino):
        otros = [n for n in datos.get('_cambios_sin_guardar', []) if n != destino]
        if otros:
            avisar_cambios_sin_guardar(page, otros)
        return True

    clave_aura = id(page)
    estado_aura_anterior = _ESTADOS_AURA_CABECERAS.get(clave_aura)
    if estado_aura_anterior is not None:
        estado_aura_anterior["activa"] = False
    estado_aura = {"activa": True}
    _ESTADOS_AURA_CABECERAS[clave_aura] = estado_aura
    iconos_cabecera = []

    # ==========================================================
    # ESTADOS
    # ==============================================================

    solar = datos.setdefault(
        "solar",
        {},
    )

    revision_parametros_solares = {'valor': 0}

    consumo = datos.setdefault(
        "consumo",
        {},
    )

    def invalidar_consumo_dependiente():
        # Conserva ubicación/tejado y equipo escogido; exige recalcular lo que
        # dependía del consumo anterior, también al pasar de estimación a CSV.
        previo = (datos.get('bateria') or {}).get('tipo_perfil', 'diurno')
        invalidar_instalacion(datos)
        datos['bateria'] = {'tipo_perfil': previo if previo != 'csv' else 'diurno', 'completado': False}
        datos['balance_economico'] = {}

    # Las sesiones antiguas pueden contener un total generado por el estimador.
    # Se conserva la configuración del hogar y se solicita un consumo real.
    if consumo.get('origen_dato') == 'estimado':
        hogar_anterior = consumo.pop('estimacion_hogar', None)
        if hogar_anterior:
            consumo.setdefault('referencia_hogar', hogar_anterior)
        consumo.update(consumo_anual_kwh=0, consumo_diario_medio_kwh=0,
                       origen_dato=None, perfil_horario=None)
        invalidar_consumo_dependiente()

    ubicacion = datos.get(
        "ubicacion",
        {},
    )


    # ==========================================================
    # COORDENADAS
    # ==============================================================

    latitud = ubicacion.get(
        "latitud"
    )

    longitud = ubicacion.get(
        "longitud"
    )


    # ==========================================================
    # INCLINACIÓN RECOMENDADA
    # ==========================================================
    #
    # Criterio utilizado en el TFG:
    #
    #       inclinación = latitud - 10°
    #
    # ==============================================================

    inclinacion_recomendada = (
        calcular_inclinacion_recomendada(
            latitud
        )
    )


    misma_ubicacion_guardada = (

        solar.get("latitud")
        == latitud

        and

        solar.get("longitud")
        == longitud
    )


    if (
        misma_ubicacion_guardada
        and
        solar.get("inclinacion") is not None
    ):

        inclinacion_inicial = (
            solar.get(
                "inclinacion"
            )
        )

    else:

        inclinacion_inicial = (
            inclinacion_recomendada
        )


    # ==========================================================
    # TARJETA
    # ==============================================================

    def tarjeta(
        contenido,
        padding=16,
        height=None,
        fondo=BLANCO,
    ):

        return ft.Container(

            padding=padding,

            height=height,

            bgcolor=fondo,

            border_radius=34,

            content=contenido,
        )


    # ==========================================================
    # CABECERA
    # ==============================================================

    def cabecera(
        icono,
        titulo,
        subtitulo,
        color,
        indicador=None,
    ):
        es_solar = color == NARANJA
        color_icono = color if es_solar else "#1D4ED8"
        icono_principal = ft.Icon(
            icono,
            color=ft.Colors.with_opacity(0.9, color_icono),
            size=30 if es_solar else 40,
        )
        fondo_circular = ft.Container(
            width=58,
            height=58,
            alignment=ft.Alignment.CENTER,
            content=aplicar_vidrio_icono(ft.Container(
                width=46,
                height=46,
                border_radius=23,
                gradient=degradado_icono_translucido(color_icono),
            )),
        )
        destellos = []

        if es_solar:
            contenido_icono = ft.Stack(
                width=58,
                height=58,
                controls=[
                    fondo_circular,
                    ft.Container(
                        width=58,
                        height=58,
                        alignment=ft.Alignment.CENTER,
                        content=icono_principal,
                    ),
                ],
            )
        else:
            posiciones_destellos = [
                (ft.Alignment.TOP_RIGHT, ft.Padding(0, 5, 6, 0), 11, "#38BDF8"),
                (ft.Alignment.TOP_LEFT, ft.Padding(6, 7, 0, 0), 9, "#67E8F9"),
                (ft.Alignment.BOTTOM_RIGHT, ft.Padding(0, 0, 5, 6), 10, "#60A5FA"),
                (ft.Alignment.BOTTOM_LEFT, ft.Padding(6, 0, 0, 5), 9, "#22D3EE"),
            ]
            capas_destellos = []
            for alineacion, margen, tamano, color_destello in posiciones_destellos:
                destello = ft.Icon(
                    ft.Icons.BOLT,
                    size=tamano,
                    color=color_destello,
                    opacity=0,
                    animate_opacity=ft.Animation(
                        110,
                        ft.AnimationCurve.EASE_OUT,
                    ),
                )
                destellos.append(destello)
                capas_destellos.append(
                    ft.Container(
                        width=58,
                        height=58,
                        alignment=alineacion,
                        padding=margen,
                        content=destello,
                    )
                )

            contenido_icono = ft.Stack(
                width=58,
                height=58,
                controls=[
                    fondo_circular,
                    ft.Container(
                        width=58,
                        height=58,
                        alignment=ft.Alignment.CENTER,
                        content=icono_principal,
                    ),
                    *capas_destellos,
                ],
            )

        insignia = ft.Container(
            width=58,
            height=58,
            alignment=ft.Alignment.CENTER,
            content=contenido_icono,
        )
        # Solo la insignia crece al pasar el cursor; el título conserva su posición.
        aplicar_expansion_hover(insignia, escala=1.10)
        iconos_cabecera.append(
            {
                "insignia": insignia,
                "icono": icono_principal,
                "color_icono": color_icono,
                "es_solar": es_solar,
                "destellos": destellos,
            }
        )

        controles_cabecera = [
                insignia,

                ft.Column(

                    controls=[

                        ft.Text(
                            titulo,
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            color="#C2410C" if es_solar else color_icono,
                        ),


                        ft.Text(
                            subtitulo,
                            size=11,
                            color=GRIS,
                        ),
                    ],

                    spacing=1,

                    expand=True,
                ),
        ]

        # El pequeño indicador solo se usa en la tarjeta solar para orientar
        # sobre tamaños habituales; los límites son una guía, no una norma.
        if indicador is not None:
            controles_cabecera.append(indicador)

        return ft.Row(

            controls=controles_cabecera,

            spacing=12,
        )


    async def animar_aura_cabeceras():
        def insignias_montadas():
            try:
                return all(
                    estado["insignia"].page is page
                    for estado in iconos_cabecera
                )
            except RuntimeError:
                return False

        try:
            # Espera a que la vista devuelta por esta función se monte.
            for _ in range(30):
                if not estado_aura["activa"]:
                    return
                if insignias_montadas():
                    break
                await asyncio.sleep(0.1)
            else:
                return

            while estado_aura["activa"] and insignias_montadas():
                for estado in iconos_cabecera:
                    for destello in estado["destellos"]:
                        destello.opacity = 0

                destellos_electricos = next(
                    (
                        estado["destellos"]
                        for estado in iconos_cabecera
                        if not estado["es_solar"]
                    ),
                    [],
                )
                if destellos_electricos:
                    destellos_electricos[0].opacity = 1
                    destellos_electricos[2].opacity = 1
                page.update()
                await asyncio.sleep(0.18)

                if not estado_aura["activa"] or not insignias_montadas():
                    break

                if destellos_electricos:
                    destellos_electricos[0].opacity = 0
                    destellos_electricos[2].opacity = 0
                    destellos_electricos[1].opacity = 1
                    destellos_electricos[3].opacity = 1
                page.update()
                await asyncio.sleep(0.18)

                if not estado_aura["activa"] or not insignias_montadas():
                    break

                if destellos_electricos:
                    destellos_electricos[1].opacity = 0
                    destellos_electricos[3].opacity = 0
                    page.update()
                await asyncio.sleep(0.7)

                if not estado_aura["activa"] or not insignias_montadas():
                    break

                page.update()
                await asyncio.sleep(0.8)
        except RuntimeError:
            # La vista puede desmontarse mientras se navega a otro paso.
            pass
        finally:
            estado_aura["activa"] = False
            if _ESTADOS_AURA_CABECERAS.get(clave_aura) is estado_aura:
                _ESTADOS_AURA_CABECERAS.pop(clave_aura, None)


    # ==========================================================
    # POTENCIA FV
    # ==============================================================

    estilo_campo_solar = {
        # Resalta las etiquetas dentro del recorte del borde y conserva el
        # mismo campo outlined que ya usa la pantalla.
        "label_style": ft.TextStyle(
            size=16,
            weight=ft.FontWeight.W_700,
            color=TEXTO,
        ),
        "text_size": 22,
        "color": TEXTO,
        "border_width": 2.4,
        "border_color": "#52657A",
        "focused_border_width": 3.0,
        "focused_border_color": NARANJA,
    }

    campo_potencia = ft.TextField(

        label="Potencia FV pico (kWp) *",

        value=(
            ""
            if solar.get("potencia_kwp", 4.0) is None
            else str(solar.get("potencia_kwp", 4.0))
        ),

        border_radius=12,

        **estilo_campo_solar,

        expand=True,
    )


    # ==========================================================
    # PÉRDIDAS
    # ==============================================================

    campo_perdidas = ft.TextField(

        label="Pérdidas sistema (%) *",

        value=(
            str(
                solar.get("perdidas_sistema_pct")
                if solar.get("perdidas_sistema_pct") is not None
                else 14.0
            )
        ),

        border_radius=12,

        **estilo_campo_solar,

        expand=True,
    )


    # ==========================================================
    # INCLINACIÓN
    # ==============================================================

    campo_inclinacion = ft.TextField(

        label="Inclinación (°) *",

        value=(
            ""
            if inclinacion_inicial is None
            else f"{float(inclinacion_inicial):.2f}"
        ),

        border_radius=12,

        **estilo_campo_solar,

        expand=True,
    )


    # ==========================================================
    # AZIMUT
    # ==============================================================

    campo_azimut = ft.TextField(

        label="Azimut (°) *",

        value=(
            str(
                solar.get("azimut")
                if solar.get("azimut") is not None
                else 0.0
            )
        ),

        border_radius=12,

        **estilo_campo_solar,

        expand=True,
    )


    # ==========================================================
    # ESTADO PVGIS
    # ==============================================================

    texto_estado_pvgis = ft.Text(

        "",

        size=12,

        color=GRIS,
        animate_opacity=ft.Animation(900, ft.AnimationCurve.EASE_IN_OUT),
    )


    # ==========================================================
    # CONSUMO
    # ==============================================================

    consumo_guardado = (
        consumo.get(
            "consumo_anual_kwh"
        )
    )


    estilo_campo_consumo = {
        **estilo_campo_solar,
        "focused_border_color": AZUL,
        "text_size": 17,
        "label_style": ft.TextStyle(
            size=13,
            weight=ft.FontWeight.W_600,
            color=TEXTO,
        ),
    }

    campo_consumo = ft.TextField(

        label="Consumo anual (kWh/año)",

        value=(

            f"{consumo_guardado:.2f}"

            if consumo_guardado

            else ""
        ),

        border_radius=12,
        height=60,
        **estilo_campo_consumo,
    )


    texto_estado_consumo = ft.Text(

        "",

        size=12,

        color=GRIS,

        height=20,
        offset=ft.Offset(0, -1.0),
        animate_opacity=ft.Animation(900, ft.AnimationCurve.EASE_IN_OUT),
    )
    revision_mensaje_consumo = {"valor": 0}
    revision_mensaje_pvgis = {"valor": 0}

    # Hace temporal el mensaje mostrado; esta animación solo afecta a la presentación.
    def programar_desvanecimiento(control, revision_estado, espera=1.5):
        mensaje = control.value
        if not mensaje:
            return
        revision_estado["valor"] += 1
        revision = revision_estado["valor"]

        async def ocultar():
            await asyncio.sleep(espera)
            if (
                revision_estado["valor"] != revision
                or control.value != mensaje
            ):
                return

            control.opacity = 0
            page.update()
            await asyncio.sleep(0.9)

            if revision_estado["valor"] == revision:
                control.value = ""
                control.opacity = 1
                page.update()

        page.run_task(ocultar)

    def formato_consumo_csv(valor):
        return f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def csv_parcial(informacion):
        dias = informacion.get("dias_periodo")
        es_anual = informacion.get("es_periodo_anual")
        return es_anual is False or (
            es_anual is None and dias is not None and not 330 <= int(dias) <= 370
        )

    def nombre_y_periodo_csv(nombre, informacion):
        if not csv_parcial(informacion):
            return nombre
        if informacion.get("es_periodo_anual") is None:
            return f"{nombre} · recarga el CSV para estimar el año"
        dias = informacion.get("dias_periodo")
        return f"{nombre} · estimación anual desde {dias} días" if dias else f"{nombre} · estimación anual"

    def etiqueta_consumo_csv(informacion):
        if csv_parcial(informacion) and informacion.get("es_periodo_anual") is None:
            return "Consumo del periodo (kWh)"
        return (
            "Estimación del CSV (kWh/año)" if csv_parcial(informacion)
            else "Consumo del CSV (kWh/año)"
        )

    campo_consumo_csv = ft.TextField(
        label=etiqueta_consumo_csv(consumo),
        value=(
            formato_consumo_csv(consumo_guardado)
            if consumo.get("origen_dato") == "archivo" and consumo_guardado
            else ""
        ),
        hint_text="Carga un CSV para mostrar su consumo",
        read_only=True,
        border_radius=12,
        height=60,
        **estilo_campo_consumo,
        expand=True,
    )
    texto_nombre_archivo = ft.Text(
        "", size=10, color=GRIS, visible=False,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )


    # ==========================================================
    # FILE PICKER
    # ==============================================================

    selector_archivo = ft.FilePicker()


    # ==========================================================
    # CARGAR CSV
    # ==============================================================

    # Gestiona la lectura del CSV seleccionado y traslada el resultado a los datos de consumo.
    async def cargar_archivo(e):

        archivos = await selector_archivo.pick_files(

            allow_multiple=False,

            file_type=(
                ft.FilePickerFileType.CUSTOM
            ),

            allowed_extensions=[
                "csv",
            ],
        )


        if not archivos:

            return


        archivo = archivos[0]
        archivo_procesado = False


        # ======================================================
        # COMPROBAR RUTA
        # ==============================================================

        if not archivo.path:

            establecer_estado_boton_archivo("inicial")

            texto_estado_consumo.value = (

                "No se ha podido acceder "
                "al archivo seleccionado."
            )

            texto_estado_consumo.color = (
                ROJO
            )

            page.update()

            return


        # ======================================================
        # ESTADO
        # ==============================================================

        establecer_estado_boton_archivo("procesando")
        texto_estado_consumo.value = ""

        page.update()


        # ======================================================
        # PROCESAR CSV
        # ==============================================================

        try:

            resultado = await asyncio.to_thread(
                leer_consumo_csv,
                archivo.path,
            )


            perfil_anual = await asyncio.to_thread(
                preparar_perfil_csv_anual, resultado["perfil_horario"]
            )
            valor = sum(perfil_anual)


            consumo.update({

                "consumo_anual_kwh":
                    valor,


                "consumo_diario_medio_kwh":
                    valor / 365,


                "origen_dato":
                    "archivo",


                "perfil_horario":
                    resultado[
                        "perfil_horario"
                    ],


                "nombre_factura":
                    archivo.name,


                "ruta_factura":
                    archivo.path,


                "numero_registros":
                    resultado[
                        "numero_registros"
                    ],


                "fecha_inicial":
                    resultado[
                        "fecha_inicial"
                    ],


                "fecha_final":
                    resultado[
                        "fecha_final"
                    ],


                "dias_periodo":
                    resultado.get(
                        "dias_periodo"
                    ),

                "es_periodo_anual":
                    resultado.get("es_periodo_anual", True),
            })
            consumo.pop('estimacion_hogar', None)
            invalidar_consumo_dependiente()
            actualizar_estimacion(actualizar=False)


            # ==================================================
            # ACTUALIZAR CAMPO
            # ==================================================

            campo_consumo.value = (
                f"{valor:.2f}"
            )


            texto_nombre_archivo.value = (
                nombre_y_periodo_csv(archivo.name, resultado)
            )
            texto_nombre_archivo.visible = True
            campo_consumo_csv.value = formato_consumo_csv(valor)
            campo_consumo_csv.label = etiqueta_consumo_csv(resultado)


            establecer_estado_boton_archivo("procesado")
            texto_estado_consumo.value = ""

            registrar_estado_consumo()
            archivo_procesado = True


        except Exception as error:

            establecer_estado_boton_archivo(
                "procesado" if consumo.get("origen_dato") == "archivo" else "inicial"
            )


            texto_estado_consumo.value = (

                f"CSV nuevo rechazado: {error}"
            )


            texto_estado_consumo.color = (
                ROJO
            )


        page.update()

        if archivo_procesado:
            await cambiar_opcion_consumo(1)


    # ==========================================================
    # GUARDAR CONSUMO MANUAL
    # ==============================================================

    # Valida y conserva el consumo manual para que el dimensionado use ese valor anual.
    def guardar_consumo(e):

        try:

            valor = float(

                campo_consumo.value
                .replace(
                    ",",
                    ".",
                )
            )


            if valor <= 0:

                raise ValueError


        except Exception:

            texto_estado_consumo.value = (

                "Introduce un consumo anual válido."
            )


            texto_estado_consumo.color = (
                ROJO
            )


            programar_desvanecimiento(
                texto_estado_consumo,
                revision_mensaje_consumo,
            )

            page.update()

            return


        consumo.update({

            "consumo_anual_kwh":
                valor,


            "consumo_diario_medio_kwh":
                valor / 365,


            "origen_dato":
                "manual",


            "perfil_horario":
                None,


            "nombre_factura":
                None,


            "ruta_factura":
                None,


            "numero_registros":
                None,


            "fecha_inicial":
                None,


            "fecha_final":
                None,


            "dias_periodo":
                None,

            "es_periodo_anual":
                None,
        })
        # Confirma únicamente un consumo válido ya guardado.
        marcar_pendiente('Consumo eléctrico', False)
        actualizar_texto_boton_burbuja(boton_guardar_consumo, 'Guardar')
        consumo.pop('estimacion_hogar', None)
        invalidar_consumo_dependiente()
        actualizar_estimacion(actualizar=False)


        campo_consumo_csv.value = ""
        campo_consumo_csv.label = "Consumo del CSV (kWh/año)"
        texto_nombre_archivo.value = ""
        texto_nombre_archivo.visible = False
        establecer_estado_boton_archivo("inicial")


        texto_estado_consumo.value = (

            "Consumo guardado correctamente."
        )


        texto_estado_consumo.color = (
            VERDE
        )


        registrar_estado_consumo()
        page.update()


    def boton_icono_consumo(
        icono,
        accion,
        color,
        tooltip,
        contenido=None,
        texto=None,
        ancho=40,
    ):
        controles_contenido = [
            contenido
            if contenido is not None
            else ft.Icon(icono, size=17, color=color)
        ]
        if texto:
            controles_contenido.append(
                ft.Text(
                    texto,
                    size=12,
                    weight=ft.FontWeight.W_600,
                    color=ROJO if icono == ft.Icons.DELETE_OUTLINE else AZUL,
                )
            )
        return CapsulaVidrio(
            width=ancho,
            height=38,
            border_radius=20,
            bgcolor="#B8FFFFFF",
            border=ft.Border.all(1.2, "#E8FFFFFF"),
            alignment=ft.Alignment.CENTER,
            padding=(
                ft.Padding(left=10, right=10, top=0, bottom=0)
                if texto
                else 0
            ),
            ink=False,
            on_click=accion,
            offset=ft.Offset(0, -0.15),
            content=(
                ft.Row(
                    controls=controles_contenido,
                    spacing=6,
                    alignment=ft.MainAxisAlignment.CENTER,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            ),
        )

    async def animar_accion_paso2(boton, icono, accion, e, *, borrar=False):
        """Comparte la misma pulsación para guardar y borrar en todo el paso 2."""
        if boton.data is None:
            boton.data = {}
        if boton.data.get('animando_paso2') or boton.data.get('confirmando_borrado') or boton.data.get('animando_papelera'):
            return
        if borrar:
            boton.data['confirmando_borrado'] = True
            try:
                confirmado = await confirmar_eliminacion(page, boton=boton)
            finally:
                boton.data['confirmando_borrado'] = False
            if not confirmado:
                return
            # La animación de borrar es exactamente la del paso 1.
            await animar_papelera(boton, accion, e)
            return
        boton.data['animando_paso2'] = True
        color_original = icono.color
        icono_original = icono.icon
        estado_hover = boton.data.get('_estado_expansion_hover', {})

        def refrescar():
            try:
                boton.update()
            except RuntimeError:
                # El callback sigue siendo válido si la vista se reconstruye.
                pass

        try:
            boton.scale = 1.07
            icono.scale = 1.4
            icono.rotate = -0.23 if borrar else 0.12
            icono.color = ROJO if borrar else AZUL
            if borrar:
                icono.icon = ft.Icons.DELETE
            refrescar()
            await asyncio.sleep(0.15)
            accion(e)
            if borrar:
                # La papelera vuelve a cerrarse antes de volver al reposo.
                icono.rotate = 0
                icono.scale = 1.18
                refrescar()
            await asyncio.sleep(0.16)
        finally:
            boton.data['animando_paso2'] = False
            boton.scale = 1.05 if estado_hover.get('hover') else 1
            icono.scale = 1.16 if estado_hover.get('hover') else 1
            icono.rotate = 0
            icono.icon = icono_original
            # Guardar puede haber cambiado la cápsula a azul durante la acción.
            icono.color = '#FFFFFF' if (not borrar and getattr(boton, '_paleta_vidrio', None) == ['#2563EB', '#2563EB', '#1D4ED8']) else color_original
            refrescar()

    def animar_icono_hover_paso2(boton, icono):
        """Extiende al símbolo la expansión de la cápsula, sin mover el texto."""
        if icono.icon in (ft.Icons.DELETE_OUTLINE, ft.Icons.DELETE):
            aplicar_hover_papelera(boton)
            return
        icono.animate_scale = ft.Animation(220, ft.AnimationCurve.EASE_OUT_CUBIC)
        icono.animate_rotation = ft.Animation(220, ft.AnimationCurve.EASE_OUT_CUBIC)
        hover_base = boton.on_hover

        def hover(e):
            if hover_base is not None:
                hover_base(e)
            if not (isinstance(boton.data, dict) and boton.data.get('animando_paso2')):
                icono.scale = 1.16 if e.data is True or e.data == 'true' else 1
                try:
                    boton.update()
                except RuntimeError:
                    pass

        boton.on_hover = hover

    icono_guardar_consumo = ft.Icon(
        ft.Icons.SAVE_OUTLINED,
        size=17,
        color=AZUL,
        scale=1,
        animate_scale=ft.Animation(240, ft.AnimationCurve.EASE_OUT_BACK),
    )

    async def guardar_consumo_animado(e):
        await animar_accion_paso2(
            boton_guardar_consumo, icono_guardar_consumo, guardar_consumo, e)

    icono_papelera = ft.Icon(
        ft.Icons.DELETE_OUTLINE,
        size=17,
        color=ROJO,
        scale=1,
        rotate=0,
        animate_scale=ft.Animation(240, ft.AnimationCurve.EASE_OUT_BACK),
        animate_rotation=ft.Animation(220, ft.AnimationCurve.EASE_OUT_BACK),
    )

    def borrar_consumo_manual(e):
        eliminar_consumo_manual(e)
        ocultar_mensaje_consumo_temporal()

    async def eliminar_consumo_manual_animado(e):
        await animar_accion_paso2(
            boton_eliminar_consumo, icono_papelera,
            borrar_consumo_manual, e, borrar=True)

    boton_guardar_consumo = boton_icono_consumo(
        ft.Icons.SAVE_OUTLINED,
        guardar_consumo_animado,
        AZUL,
        "Guardar consumo manual",
        contenido=icono_guardar_consumo,
        texto="Guardar como",
        ancho=126,
    )
    boton_eliminar_consumo = boton_icono_consumo(
        ft.Icons.DELETE_OUTLINE,
        eliminar_consumo_manual_animado,
        ROJO,
        "Eliminar consumo manual",
        contenido=icono_papelera,
        texto="Eliminar" if float(page.width or 1200) >= 1600 else None,
        ancho=94 if float(page.width or 1200) >= 1600 else 40,
    )
    boton_guardar_consumo.key = 'guardar_consumo_manual'
    boton_eliminar_consumo.key = 'eliminar_consumo_manual'
    # Historial compartido por Manual y CSV; los datos del hogar son independientes.
    def estado_consumo_actual():
        return {
            'datos': {k: v for k, v in consumo.items() if k not in ('referencia_hogar', 'estimacion_hogar')},
            'manual': campo_consumo.value, 'csv': campo_consumo_csv.value,
            'etiqueta_csv': campo_consumo_csv.label,
            'nombre': texto_nombre_archivo.value, 'nombre_visible': texto_nombre_archivo.visible,
            'pendiente': 'Consumo eléctrico' in datos.get('_cambios_sin_guardar', []),
        }

    historial_consumo = {'actual': estado_consumo_actual(), 'pasos': []}
    botones_deshacer_consumo = []

    def actualizar_deshacer_consumo():
        for boton in botones_deshacer_consumo:
            boton.disabled = not historial_consumo['pasos']
            boton.opacity = 1 if historial_consumo['pasos'] else 0.45

    def registrar_estado_consumo():
        nuevo = estado_consumo_actual()
        if nuevo != historial_consumo['actual']:
            historial_consumo['pasos'].append(historial_consumo['actual'])
            historial_consumo['pasos'] = historial_consumo['pasos'][-30:]
            historial_consumo['actual'] = nuevo
        actualizar_deshacer_consumo()

    def deshacer_consumo(e):
        if not historial_consumo['pasos']:
            return
        anterior = historial_consumo['pasos'].pop()
        hogar = {k: consumo[k] for k in ('referencia_hogar', 'estimacion_hogar') if k in consumo}
        cambio_guardado = anterior['datos'] != historial_consumo['actual']['datos']
        consumo.clear()
        consumo.update(anterior['datos'])
        consumo.update(hogar)
        campo_consumo.value = anterior['manual']
        campo_consumo_csv.value = anterior['csv']
        campo_consumo_csv.label = anterior['etiqueta_csv']
        texto_nombre_archivo.value = anterior['nombre']
        texto_nombre_archivo.visible = anterior['nombre_visible']
        marcar_pendiente('Consumo eléctrico', anterior['pendiente'])
        if cambio_guardado:
            invalidar_consumo_dependiente()
            estado_carrusel_consumo['indice'] = 1 if consumo.get('origen_dato') == 'archivo' else 0
            contenido_opcion_consumo.content = opciones_consumo[estado_carrusel_consumo['indice']]
            actualizar_navegacion_consumo()
        establecer_estado_boton_archivo('procesado' if consumo.get('origen_dato') == 'archivo' else 'inicial')
        actualizar_texto_boton_burbuja(boton_guardar_consumo,
            'Guardar' if consumo.get('origen_dato') == 'manual' and not anterior['pendiente'] else 'Guardar como')
        historial_consumo['actual'] = estado_consumo_actual()
        actualizar_deshacer_consumo()
        actualizar_estimacion(actualizar=False)
        texto_estado_consumo.value = 'Último cambio de consumo deshecho.'
        texto_estado_consumo.color = GRIS
        ocultar_mensaje_consumo_temporal()
        page.update()

    def crear_deshacer_consumo(clave):
        boton = crear_boton_burbuja(texto='', icono=ft.Icons.UNDO_ROUNDED,
            accion=deshacer_consumo, ancho=40, alto=40, padding_horizontal=0,
            color_texto=AZUL, sin_borde=True, habilitado=False, escala_hover=1.05)
        boton.key = clave
        boton.tooltip = 'Deshacer el último cambio de consumo'
        botones_deshacer_consumo.append(boton)
        return boton

    boton_deshacer_consumo = crear_deshacer_consumo('deshacer_consumo_manual')
    boton_deshacer_csv = crear_deshacer_consumo('deshacer_consumo_csv')

    # Al editar el valor deja de mostrarse como guardado.
    def editar_consumo_manual(e):
        actualizar_texto_boton_burbuja(boton_guardar_consumo, 'Guardar como')
        marcar_pendiente('Consumo eléctrico', True)
        registrar_estado_consumo()
    campo_consumo.on_change = editar_consumo_manual
    campo_consumo.on_focus = lambda e: puede_cambiar_bloque('Consumo eléctrico')
    # Los botones manuales usan el mismo estado de hover que los de burbuja.
    boton_guardar_consumo.data = {}
    boton_eliminar_consumo.data = {}
    aplicar_expansion_hover(boton_guardar_consumo, escala=1.05)
    aplicar_expansion_hover(boton_eliminar_consumo, escala=1.05)
    animar_icono_hover_paso2(boton_guardar_consumo, icono_guardar_consumo)
    animar_icono_hover_paso2(boton_eliminar_consumo, icono_papelera)


    # ==========================================================
    # BOTÓN PVGIS
    # ==============================================================

    texto_boton_calcular = ft.Text(
        "Calcular",
        size=14,
        weight=ft.FontWeight.W_600,
        color="#111827",
    )
    sol_carga_calcular = ft.Icon(
        ft.Icons.WB_SUNNY,
        size=17,
        color="#C2410C",
        scale=1,
        rotate=0,
        animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        animate_rotation=ft.Animation(650, ft.AnimationCurve.EASE_IN_OUT),
    )

    # El sol comparte el vidrio anaranjado de la acción en una minicápsula
    # circular. Se anima el icono interior para conservar el giro y el brillo.
    icono_estado_calcular = CapsulaVidrio(
        tinte="#EA580C",
        paleta_vidrio=["#C4FED7AA", "#D9FB923C", "#E6F97316"],
        width=32,
        height=32,
        border_radius=999,
        alignment=ft.Alignment.CENTER,
        content=sol_carga_calcular,
    )

    # Una paleta naranja con más opacidad distingue la acción sobre blanco.
    # Conserva el reflejo claro y el texto negro para facilitar la lectura.
    # El tinte se conserva también al actualizar el vidrio durante la carga.
    boton_calcular = CapsulaVidrio(
        tinte="#EA580C",
        paleta_vidrio=["#C4FED7AA", "#D9FB923C", "#E6F97316"],
        width=160,
        height=44,
        animate_size=ft.Animation(260, ft.AnimationCurve.EASE_OUT_CUBIC),
        padding=ft.Padding(left=16, right=12, top=0, bottom=0),
        border_radius=999,
        bgcolor="#B8FFFFFF",
        border=ft.Border.all(1.2, "#E8FFFFFF"),
        alignment=ft.Alignment.CENTER,
        scale=1,
        animate_scale=ft.Animation(240, ft.AnimationCurve.EASE_OUT_BACK),
        ink=False,
        ink_color="#33EA580C",
        on_click=None,
        shadow=None,
        content=ft.Row(
            controls=[
                ft.Container(
                    expand=True,
                    alignment=ft.Alignment.CENTER_LEFT,
                    padding=ft.Padding(left=6, right=0, top=0, bottom=0),
                    content=texto_boton_calcular,
                ),
                icono_estado_calcular,
            ],
            spacing=6,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
    estado_hover_calcular = aplicar_expansion_hover(boton_calcular)
    giro_calculo = {'version': 0}

    async def girar_sol_mientras_calcula(version):
        while version == giro_calculo['version'] and texto_boton_calcular.value == 'Cargando…':
            sol_carga_calcular.scale = 1.3
            sol_carga_calcular.rotate = (sol_carga_calcular.rotate or 0) + 2 * math.pi
            sol_carga_calcular.shadows = [ft.BoxShadow(blur_radius=12, color='#CCF59E0B')]
            try:
                sol_carga_calcular.update()
            except RuntimeError:
                break
            await asyncio.sleep(0.68)

    def establecer_estado_boton_calcular(estado):
        giro_calculo['version'] += 1
        # Solo el estado de carga permite girar. Al salir se cancela la
        # transición y se restablece el ángulo sin un giro de vuelta.
        if estado == "calculando":
            sol_carga_calcular.animate_rotation = ft.Animation(650, ft.AnimationCurve.EASE_IN_OUT)
        else:
            sol_carga_calcular.animate_rotation = None
            sol_carga_calcular.rotate = 0
            sol_carga_calcular.scale = 1
            sol_carga_calcular.shadows = None
        if estado == "calculando":
            boton_calcular.width = 160
            # El texto y el bloqueo indican la carga de PVGIS.
            texto_boton_calcular.value = "Cargando…"
            texto_boton_calcular.color = "#111827"
            boton_calcular.bgcolor = "#E8FFFFFF"
            boton_calcular.border = ft.Border.all(1.5, "#9916A34A")
            boton_calcular.scale = 1.03
            boton_calcular.disabled = True
            page.run_task(girar_sol_mientras_calcula, giro_calculo['version'])
        elif estado == "calculado":
            boton_calcular.width = 160
            texto_boton_calcular.value = "Calculado"
            texto_boton_calcular.color = "#111827"
            boton_calcular.bgcolor = "#B8FFFFFF"
            boton_calcular.border = ft.Border.all(1.2, "#E8FFFFFF")
            boton_calcular.scale = 1.08 if estado_hover_calcular["hover"] else 1
            boton_calcular.disabled = False
        else:
            boton_calcular.width = 160
            sol_carga_calcular.scale = 1
            sol_carga_calcular.shadows = None
            texto_boton_calcular.value = "Calcular"
            texto_boton_calcular.color = "#111827"
            boton_calcular.bgcolor = "#B8FFFFFF"
            boton_calcular.border = ft.Border.all(1.2, "#E8FFFFFF")
            boton_calcular.scale = 1.08 if estado_hover_calcular["hover"] else 1
            boton_calcular.disabled = False

    icono_cargar_csv = ft.Icon(
        ft.Icons.UPLOAD_FILE_OUTLINED,
        size=17,
        color=AZUL,
    )
    texto_cargar_csv = ft.Text(
        "Cargar CSV",
        size=12,
        weight=ft.FontWeight.W_600,
        color="#334155",
    )

    async def cargar_archivo_animado(e):
        control_icono = boton_cargar_archivo.content.controls[0]
        color_icono_original = getattr(control_icono, "color", None)
        boton_cargar_archivo.scale = 1.06
        boton_cargar_archivo.bgcolor = "#EFF6FF"
        boton_cargar_archivo.border = ft.Border.all(1.8, "#93C5FD")
        if hasattr(control_icono, "scale"):
            control_icono.scale = 1.35
            if hasattr(control_icono, "color"):
                control_icono.color = "#1D4ED8"
        try:
            boton_cargar_archivo.update()
        except RuntimeError:
            return
        await asyncio.sleep(0.11)
        boton_cargar_archivo.scale = 1.08 if estado_hover_csv["hover"] else 1
        boton_cargar_archivo.bgcolor = "#B8FFFFFF"
        boton_cargar_archivo.border = ft.Border.all(1.2, "#E8FFFFFF")
        if hasattr(control_icono, "scale"):
            control_icono.scale = 1
            if color_icono_original is not None:
                control_icono.color = color_icono_original
        boton_cargar_archivo.update()
        await cargar_archivo(e)

    boton_cargar_archivo = boton_icono_consumo(
        ft.Icons.UPLOAD_FILE_OUTLINED,
        cargar_archivo_animado,
        AZUL,
        "Cargar CSV",
        contenido=ft.Row(
            controls=[icono_cargar_csv, texto_cargar_csv],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        ancho=126,
    )
    estado_hover_csv = aplicar_expansion_hover(boton_cargar_archivo)

    def establecer_estado_boton_archivo(estado):
        if estado == "procesando":
            icono_estado_archivo = ft.ProgressRing(
                width=17,
                height=17,
                stroke_width=2,
                color=AZUL,
            )
            texto_cargar_csv.value = "Procesando"
            texto_cargar_csv.color = "#334155"
            boton_cargar_archivo.tooltip = "Procesando archivo CSV…"
            boton_cargar_archivo.disabled = True
            boton_cargar_archivo.opacity = 0.7
        elif estado == "procesado":
            icono_estado_archivo = ft.Icon(
                ft.Icons.CHECK_CIRCLE_OUTLINE, size=17, color=VERDE
            )
            texto_cargar_csv.value = "Cambiar CSV"
            texto_cargar_csv.color = "#334155"
            boton_cargar_archivo.tooltip = "Cambiar CSV"
            boton_cargar_archivo.disabled = False
            boton_cargar_archivo.opacity = 1
        else:
            icono_estado_archivo = icono_cargar_csv
            texto_cargar_csv.value = "Cargar CSV"
            texto_cargar_csv.color = "#334155"
            boton_cargar_archivo.tooltip = "Cargar CSV"
            boton_cargar_archivo.disabled = False
            boton_cargar_archivo.opacity = 1
        boton_cargar_archivo.content = ft.Row(
            controls=[icono_estado_archivo, texto_cargar_csv],
            spacing=6,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )


    def limpiar_consumo_guardado():
        consumo.update({
            "consumo_anual_kwh": 0,
            "consumo_diario_medio_kwh": 0,
            "origen_dato": None,
            "perfil_horario": None,
            "nombre_factura": None,
            "ruta_factura": None,
            "numero_registros": None,
            "fecha_inicial": None,
            "fecha_final": None,
            "dias_periodo": None,
            "es_periodo_anual": None,
        })
        consumo.pop('estimacion_hogar', None)
        invalidar_consumo_dependiente()

    def eliminar_consumo_manual(e=None):
        marcar_pendiente('Consumo eléctrico', False)
        actualizar_texto_boton_burbuja(boton_guardar_consumo, "Guardar como")
        campo_consumo.value = ""
        if consumo.get("origen_dato") == "manual":
            limpiar_consumo_guardado()
            texto_estado_consumo.value = "Consumo manual eliminado."
        else:
            texto_estado_consumo.value = "Campo de consumo manual limpiado."
        registrar_estado_consumo()
        texto_estado_consumo.color = GRIS
        page.update()

    def eliminar_csv_consumo(e=None):
        habia_csv = consumo.get("origen_dato") == "archivo"
        if habia_csv:
            limpiar_consumo_guardado()

        campo_consumo.value = ""
        campo_consumo_csv.value = ""
        campo_consumo_csv.label = "Consumo del CSV (kWh/año)"
        texto_nombre_archivo.value = ""
        texto_nombre_archivo.visible = False
        establecer_estado_boton_archivo("inicial")
        texto_estado_consumo.value = (
            "CSV eliminado del consumo actual."
            if habia_csv else "No hay ningún CSV cargado."
        )
        registrar_estado_consumo()
        texto_estado_consumo.color = GRIS
        page.update()

    def ocultar_mensaje_consumo_temporal():
        programar_desvanecimiento(
            texto_estado_consumo,
            revision_mensaje_consumo,
        )

    icono_papelera_csv = ft.Icon(
        ft.Icons.DELETE_OUTLINE,
        size=17,
        color=ROJO,
        scale=1,
        rotate=0,
        animate_scale=ft.Animation(240, ft.AnimationCurve.EASE_OUT_BACK),
        animate_rotation=ft.Animation(220, ft.AnimationCurve.EASE_OUT_BACK),
    )

    async def eliminar_csv_consumo_animado(e):
        await animar_accion_paso2(
            boton_eliminar_csv, icono_papelera_csv,
            borrar_csv_consumo, e, borrar=True)

    def borrar_csv_consumo(e):
        eliminar_csv_consumo(e)
        ocultar_mensaje_consumo_temporal()

    boton_eliminar_csv = boton_icono_consumo(
        ft.Icons.DELETE_OUTLINE,
        eliminar_csv_consumo_animado,
        ROJO,
        "Quitar CSV cargado",
        contenido=icono_papelera_csv,
        texto="Eliminar",
        ancho=94,
    )
    boton_eliminar_csv.key = 'eliminar_consumo_csv'
    boton_eliminar_csv.data = {}
    aplicar_expansion_hover(boton_eliminar_csv, escala=1.05)
    animar_icono_hover_paso2(boton_eliminar_csv, icono_papelera_csv)


    # ==========================================================
    # TARJETA SOLAR
    # ==============================================================

    # Ambas tarjetas comparten altura y cabecera: los controles no cambian
    # de fila según el ancho total de la ventana, que incluye el menú lateral.
    altura_tarjeta_solar = 260
    # La guía se sitúa bajo el título; la esquina queda para guardar y borrar.
    # Ayuda a interpretar los kWp
    # sin convertir los rangos orientativos en requisitos de dimensionamiento.
    # Misma referencia discreta y sin superficie adicional que Consumo eléctrico.
    guia_potencia_solar = ft.Text(
        'Guía orientativa · potencia instalada\n<3 baja · 3–6 habitual · >6 alta kWp',
        size=11, color='#6B4B2A', key='guia_potencia_solar',
    )
    campos_solares = (campo_potencia, campo_perdidas, campo_inclinacion, campo_azimut)
    # Las cuatro casillas comparten altura y mantienen sus dos columnas.
    for campo in campos_solares:
        campo.height = 60
    claves_solares = ('potencia_kwp', 'perdidas_sistema_pct', 'inclinacion', 'azimut')
    if solar.get('parametros_eliminados'):
        for campo in campos_solares:
            campo.value = ''

    # Historial local de las cuatro casillas: deshacer no consulta PVGIS
    # ni altera el consumo del usuario. Los valores recuperados se pueden guardar.
    def valores_formulario_solar():
        return tuple(str(c.value or '') for c in campos_solares)

    historial_solar = {
        'actual': valores_formulario_solar(), 'pasos': [],
        'guardado': valores_formulario_solar() if solar.get('parametros_guardados') else None,
    }

    def registrar_edicion_solar():
        nuevos = valores_formulario_solar()
        if nuevos != historial_solar['actual']:
            historial_solar['pasos'].append(historial_solar['actual'])
            historial_solar['actual'] = nuevos
            boton_deshacer_solar.disabled = False
            boton_deshacer_solar.opacity = 1

    def deshacer_solar(e):
        if not historial_solar['pasos']:
            return
        anteriores = historial_solar['pasos'].pop()
        for campo, valor in zip(campos_solares, anteriores):
            campo.value = valor
        historial_solar['actual'] = anteriores
        # Si se había borrado, recuperar las casillas requiere guardarlas otra vez.
        guardados = anteriores == historial_solar['guardado'] and not solar.get('parametros_eliminados')
        marcar_pendiente('Estimación solar', not guardados and all(anteriores))
        actualizar_texto_boton_burbuja(boton_guardar_solar, 'Guardar' if guardados else 'Guardar como')
        boton_deshacer_solar.disabled = not historial_solar['pasos']
        boton_deshacer_solar.opacity = 0.45 if boton_deshacer_solar.disabled else 1
        texto_estado_pvgis.value = 'Último cambio deshecho.'
        texto_estado_pvgis.color = GRIS
        programar_desvanecimiento(texto_estado_pvgis, revision_mensaje_pvgis)
        page.update()

    def limpiar_resultados_solares():
        # Los resultados anteriores dejan de describir estos parámetros.
        revision_parametros_solares['valor'] += 1
        solar.pop('resultados', None)
        solar.pop('respuesta_pvgis', None)
        solar.pop('perfil_fv_horario', None)
        solar['completado'] = False
        invalidar_consumo_dependiente()
        for texto in (texto_anual, texto_diaria, texto_irradiacion, texto_perdidas):
            texto.value = '--'
        contenedor_meses.controls.clear()
        estado_animacion_meses['version'] += 1
        establecer_estado_boton_calcular('inicial')

    def guardar_parametros_solares(e):
        try:
            valores = [leer_valor_numerico(c, c.label) for c in campos_solares]
            if not all(math.isfinite(v) for v in valores):
                raise ValueError('Introduce valores numéricos finitos.')
            potencia, perdidas, inclinacion, azimut = valores
            if potencia <= 0 or not 0 <= perdidas < 100 or not 0 <= inclinacion <= 90 or not -180 <= azimut <= 180:
                raise ValueError('Revisa potencia (>0), pérdidas (0–100 %), inclinación (0–90°) y azimut (−180–180°).')
            if any(solar.get(k) != v for k, v in zip(claves_solares, valores)):
                limpiar_resultados_solares()
            solar.update(dict(zip(claves_solares, valores)))
            solar.update(latitud=latitud, longitud=longitud, parametros_eliminados=False, parametros_guardados=True)
            historial_solar['guardado'] = valores_formulario_solar()
            marcar_pendiente('Estimación solar', False)
            actualizar_texto_boton_burbuja(boton_guardar_solar, 'Guardar')
            texto_estado_pvgis.value = 'Parámetros guardados. Calcula los resultados en PVGIS.'
            texto_estado_pvgis.color = VERDE
        except ValueError as error:
            texto_estado_pvgis.value = str(error)
            texto_estado_pvgis.color = ROJO
        programar_desvanecimiento(texto_estado_pvgis, revision_mensaje_pvgis)
        page.update()

    def eliminar_parametros_solares(e):
        marcar_pendiente('Estimación solar', False)
        limpiar_resultados_solares()
        for clave, campo in zip(claves_solares, campos_solares):
            solar[clave] = None
            campo.value = ''
        registrar_edicion_solar()
        solar['parametros_eliminados'] = True
        solar['parametros_guardados'] = False
        actualizar_texto_boton_burbuja(boton_guardar_solar, 'Guardar como')
        texto_estado_pvgis.value = 'Las cuatro casillas se han vaciado.'
        texto_estado_pvgis.color = GRIS
        programar_desvanecimiento(texto_estado_pvgis, revision_mensaje_pvgis)
        page.update()

    async def animar_accion_solar(e, borrar=False):
        boton = boton_eliminar_solar if borrar else boton_guardar_solar
        icono = boton.content.controls[0]
        accion = eliminar_parametros_solares if borrar else guardar_parametros_solares
        await animar_accion_paso2(boton, icono, accion, e, borrar=borrar)

    boton_deshacer_solar = crear_boton_burbuja(
        texto='', icono=ft.Icons.UNDO_ROUNDED, accion=deshacer_solar,
        ancho=40, alto=40, padding_horizontal=0, color_texto=AZUL, habilitado=False,
        sin_borde=True, feedback_click=False, escala_hover=1.04,
    )
    boton_deshacer_solar.key = 'deshacer_parametros_solares'
    boton_guardar_solar = crear_boton_burbuja(
        texto='Guardar como', icono=ft.Icons.SAVE_OUTLINED,
        accion=lambda e: animar_accion_solar(e),
        ancho=128, alto=40, tamano_texto=12, padding_horizontal=10, color_texto=AZUL,
        sin_borde=True, feedback_click=False, escala_hover=1.05)
    boton_guardar_solar.key = 'guardar_parametros_solares'
    boton_eliminar_solar = crear_boton_burbuja(
        texto='', icono=ft.Icons.DELETE_OUTLINE,
        accion=lambda e: animar_accion_solar(e, borrar=True),
        ancho=40, alto=40, padding_horizontal=0, tamano_texto=13, color_texto=ROJO,
        sin_borde=True, feedback_click=False, escala_hover=1.05)
    boton_eliminar_solar.key = 'eliminar_parametros_solares'
    for boton in (boton_guardar_solar, boton_eliminar_solar):
        icono = boton.content.controls[0]
        animar_icono_hover_paso2(boton, icono)
    def editar_parametro_solar(e):
        registrar_edicion_solar()
        actualizar_texto_boton_burbuja(boton_guardar_solar, 'Guardar como')
        marcar_pendiente('Estimación solar', all(str(c.value or '').strip() for c in campos_solares))
    for campo in campos_solares:
        campo.on_change = editar_parametro_solar
        campo.on_focus = lambda e: puede_cambiar_bloque('Estimación solar')
    if solar.get('parametros_guardados'):
        actualizar_texto_boton_burbuja(boton_guardar_solar, 'Guardar')
    if consumo.get('origen_dato') == 'manual' and float(consumo.get('consumo_anual_kwh') or 0) > 0:
        actualizar_texto_boton_burbuja(boton_guardar_consumo, 'Guardar')
    titulo_solar = cabecera(
        ft.Icons.WB_SUNNY_OUTLINED, 'Estimación solar', '', NARANJA)
    # Título + guía forman una columna; los botones quedan a la derecha.
    titulo_solar.controls[1].controls[-1] = guia_potencia_solar
    # Icono y título a la izquierda, acciones centradas verticalmente a la
    # derecha. La guía permanece bajo el título, sin una fila vacía encima.
    acciones_solar = ft.Row(
        controls=[boton_deshacer_solar, boton_guardar_solar,
                  mini_confirmacion_eliminar(boton_eliminar_solar)],
        spacing=8, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    cabecera_solar = ft.Row(
        key='cabecera_solar_alineada',
        controls=[ft.Container(content=titulo_solar, expand=True), acciones_solar],
        spacing=8, vertical_alignment=ft.CrossAxisAlignment.START,
    )

    contenido_tarjeta_solar = tarjeta(

        ft.Column(

            expand=True,

            controls=[

                cabecera_solar,


                # Potencia + pérdidas

                ft.Row(

                    controls=[

                        campo_potencia,

                        campo_perdidas,
                    ],

                    spacing=16,
                ),


                # Inclinación + azimut

                ft.Row(

                    controls=[

                        campo_inclinacion,

                        campo_azimut,
                    ],

                    spacing=16,
                ),


                texto_estado_pvgis,

            ],

            spacing=5,

            alignment=ft.MainAxisAlignment.START,
        ),
        height=altura_tarjeta_solar,
        # Margen superior y derecho reducido para acercar las acciones a la esquina.
        padding=ft.Padding(left=16, top=10, right=10, bottom=16),
        fondo=FONDO_ESTIMACION_SOLAR,
    )
    # Usa el mismo contenedor y radio de esquinas que la tarjeta de consumo.
    tarjeta_solar = contenido_tarjeta_solar


    # ==========================================================
    # TARJETA CONSUMO
    # ==============================================================

    estado_carrusel_consumo = {
        "indice": 1 if consumo.get('origen_dato') == 'archivo' else 0,
        "animando": False,
    }

    opcion_manual = ft.Column(
        controls=[
            ft.Text(
                "Opción 1 · Introducir manualmente",
                size=15,
                weight=ft.FontWeight.W_700,
                color="#172B4D",
            ),
            ft.Text(
                "Escribe tu consumo anual y guárdalo para usarlo en el cálculo.",
                size=12,
                weight=ft.FontWeight.W_500,
                color="#334155",
            ),
            ft.Row(
                controls=[
                    ft.Container(
                        expand=True,
                        content=campo_consumo,
                    ),
                    boton_guardar_consumo,
                    mini_confirmacion_eliminar(boton_eliminar_consumo),
                    boton_deshacer_consumo,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        ],
        spacing=5,
    )

    opcion_csv = ft.Column(
        controls=[
            ft.Text(
                "Opción 2 · Archivo de distribuidora",
                size=15,
                weight=ft.FontWeight.W_700,
                color="#172B4D",
            ),
            ft.Text(
                "Usa el icono de subir para seleccionar el CSV de tu distribuidora.",
                size=12,
                weight=ft.FontWeight.W_500,
                color="#334155",
            ),
            ft.Row(
                controls=[
                    ft.Container(
                        expand=True,
                        content=campo_consumo_csv,
                    ),
                    boton_cargar_archivo,
                    mini_confirmacion_eliminar(boton_eliminar_csv, "¿Eliminar el CSV cargado?"),
                    boton_deshacer_csv,
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            texto_nombre_archivo,
        ],
        spacing=5,
    )

    # Datos opcionales para el reparto estacional. El consumo anual procede
    # exclusivamente de Manual o CSV y no se obtiene de este formulario.
    hogar_guardado = (consumo.get('referencia_hogar') or consumo.get('estimacion_hogar') or {}).get('configuracion') or {}
    def selector_uso_hogar(clave, titulo):
        # Dos opciones visibles de vidrio, sin el desplegable opaco del sistema.
        opciones = []
        selector = CapsulaVidrio(
            key='hogar_' + clave, width=176, height=48, padding=5, border_radius=24,
            data={'valor': hogar_guardado.get(clave, 'ocasional')},
        )
        for valor, etiqueta in [('ocasional', 'Ocasional'), ('habitual', 'Habitual')]:
            def elegir(e, valor=valor):
                if selector.disabled or not puede_cambiar_bloque('Datos del hogar'):
                    return
                selector.data['valor'] = valor
                actualizar_estimacion()

            opcion = CapsulaVidrio(
                key='hogar_' + clave + '_' + valor,
                expand=True, height=38, border_radius=19, alignment=ft.Alignment.CENTER,
                conservar_borde=True, data={'valor': valor}, on_click=elegir,
                animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
                content=ft.Text(etiqueta, size=13, color=GRIS),
            )
            aplicar_expansion_hover(opcion, escala=1.035)
            opciones.append(opcion)
        selector.content = ft.Column(controls=[
            ft.Row(controls=opciones, spacing=4, height=38),
        ], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        return selector
    hogar_personas = ft.Text(
        str(max(1, min(5, int(hogar_guardado.get('personas', 2))))),
        key='hogar_personas', size=24, weight=ft.FontWeight.BOLD, color=AZUL,
        expand=True, text_align=ft.TextAlign.CENTER,
        scale=1, opacity=1,
        animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT_CUBIC),
        animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
    )
    revision_personas = {'valor': 0}

    icono_personas = ft.Container(
        key='icono_personas_hogar', width=38, height=32, scale=1,
        animate_scale=ft.Animation(200, ft.AnimationCurve.EASE_OUT_CUBIC),
    )
    hover_icono_personas = aplicar_expansion_hover(icono_personas, escala=1.10)

    def actualizar_icono_personas():
        # Dibuja una silueta por residente, con un espacio fijo para que el
        # contador no se mueva. También se usa al recuperar o borrar datos.
        cantidad = int(hogar_personas.value)
        posiciones = {
            1: [(8, 3)],
            2: [(1, 4), (18, 4)],
            3: [(0, 0), (19, 0), (10, 13)],
            4: [(0, 0), (19, 0), (0, 14), (19, 14)],
            5: [(0, 0), (19, 0), (0, 14), (19, 14), (10, 7)],
        }
        icono_personas.content = ft.Stack(
            width=38, height=32,
            controls=[ft.Icon(ft.Icons.PERSON_ROUNDED,
                              size=24 if cantidad == 1 else 18,
                              color=AZUL, left=x, top=y)
                      for x, y in posiciones[cantidad]],
        )

    async def cambiar_personas(incremento):
        if not puede_cambiar_bloque('Datos del hogar'):
            return
        # El número pulsa suavemente; el contador y sus flechas no se desplazan.
        # La revisión evita que un clic anterior deshaga la animación del último.
        nuevo = str(max(1, min(5, int(hogar_personas.value) + incremento)))
        if nuevo == hogar_personas.value:
            return
        revision_personas['valor'] += 1
        revision = revision_personas['valor']
        hogar_personas.value = nuevo
        hogar_personas.scale = 1.15
        hogar_personas.opacity = 0.55
        icono_personas.scale = 1.18
        actualizar_estimacion()
        await asyncio.sleep(0.11)
        if revision == revision_personas['valor']:
            hogar_personas.scale = 1
            hogar_personas.opacity = 1
            icono_personas.scale = 1.10 if hover_icono_personas['hover'] else 1
            page.update()

    def flecha_personas(incremento):
        async def pulsar(e):
            await cambiar_personas(incremento)

        flecha = CapsulaVidrio(
            key='hogar_personas_mas' if incremento > 0 else 'hogar_personas_menos',
            width=28, height=23, border_radius=12, alignment=ft.Alignment.CENTER,
            on_click=pulsar,
            content=ft.Icon(
                ft.Icons.KEYBOARD_ARROW_UP_ROUNDED if incremento > 0
                else ft.Icons.KEYBOARD_ARROW_DOWN_ROUNDED,
                size=20, color=AZUL,
            ),
        )
        aplicar_expansion_hover(flecha, escala=1.08)
        return flecha

    aumentar_personas = flecha_personas(1)
    reducir_personas = flecha_personas(-1)
    contador_personas = CapsulaVidrio(
        width=140, height=58, border_radius=25,
        padding=ft.Padding(left=10, right=5, top=3, bottom=3),
        content=ft.Row(
            controls=[icono_personas, hogar_personas, ft.Column(
                controls=[aumentar_personas, reducir_personas], spacing=0, tight=True,
            )],
            spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
    perfil_hogar = hogar_guardado.get('perfil') or (datos.get('bateria') or {}).get('tipo_perfil', 'diurno')
    if perfil_hogar not in PERFILES:
        perfil_hogar = 'diurno'
    hogar_uso_aire = selector_uso_hogar('uso_aire', 'Uso del aire')
    hogar_uso_calor = selector_uso_hogar('uso_calefaccion', 'Uso de radiadores')
    aire_activado = {'valor': bool(hogar_guardado.get('aire_acondicionado', False))}
    calor_activado = {'valor': hogar_guardado.get('calefaccion') == 'radiadores'}
    opciones_climatizacion = []

    def vidrio_climatizacion(color_aire):
        # Azul hielo y rojo rosado: una base coloreada más definida limita
        # la mezcla con el lavanda, conservando reflejos claros en los extremos.
        # Solo se desenfoca lo que hay detrás; texto e iconos siguen nítidos.
        return dict(
            bgcolor='#40A8CFFF' if color_aire else '#40FFA8B7',
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                colors=[
                    '#D9EAF6FF' if color_aire else '#D9FFF0F2',
                    '#BD91C7FF' if color_aire else '#BDFF9EAD',
                    '#C2B8DCFF' if color_aire else '#C2FFC3CD',
                    '#B3E9F5FF' if color_aire else '#B3FFF0F2',
                ],
                stops=[0.0, 0.26, 0.72, 1.0],
            ),
            blur=ft.Blur(7, 7),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border=ft.Border.all(1, '#B8FFFFFF'),
            shadow=[
                ft.BoxShadow(blur_radius=2, color='#B8FFFFFF', offset=ft.Offset(-1, -1),
                             blur_style=ft.BlurStyle.INNER),
                ft.BoxShadow(blur_radius=2, color='#10000000', offset=ft.Offset(1, 1),
                             blur_style=ft.BlurStyle.INNER),
            ],
        )

    def selector_equipo(clave, nombre, estacion, icono, color, estado):
        opciones = []
        for valor, etiqueta, simbolo in [
            (True, 'Sí', ft.Icons.CHECK_ROUNDED),
            (False, 'No', ft.Icons.CLOSE_ROUNDED),
        ]:
            def elegir(e, valor=valor):
                if not puede_cambiar_bloque('Datos del hogar'):
                    return
                estado['valor'] = valor
                actualizar_estimacion()

            opcion = CapsulaVidrio(
                key='hogar_' + clave + ('_si' if valor else '_no'),
                width=56, height=38, border_radius=19, alignment=ft.Alignment.CENTER,
                conservar_borde=True, on_click=elegir,
                animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
                content=ft.Row(controls=[
                    ft.Icon(simbolo, size=19, color=VERDE_OSCURO if valor else ROJO),
                    ft.Text(etiqueta, size=13),
                ], spacing=2, tight=True),
            )
            aplicar_expansion_hover(opcion, escala=1.015)
            opciones.append((opcion, valor))
        opciones_climatizacion.append((estado, opciones))
        simbolo_equipo = ft.Icon(
            icono, size=25, color=color, scale=1, rotate=0,
            offset=ft.Offset(0, 0),
            animate_scale=ft.Animation(360, ft.AnimationCurve.EASE_OUT_BACK),
            animate_rotation=ft.Animation(
                650 if clave == 'aire' else 360,
                ft.AnimationCurve.EASE_IN_OUT,
            ),
            animate_offset=ft.Animation(360, ft.AnimationCurve.EASE_IN_OUT),
        )
        def animar_icono(e):
            activo = e.data is True or e.data == 'true'
            # Solo se transforma el símbolo y su círculo: las etiquetas y los
            # selectores mantienen su posición mientras se mueve el cursor.
            simbolo_equipo.scale = 1.3 if activo else 1
            simbolo_equipo.rotate = (1 if clave == 'aire' else 0.08) if activo else 0
            simbolo_equipo.offset = ft.Offset(0, -0.1 if activo and clave != 'aire' else 0)
            simbolo_equipo.shadows = [
                ft.BoxShadow(blur_radius=13, color='#AA3B82F6' if clave == 'aire' else '#AAEF4444')
            ] if activo else None
            zona_icono.scale = 1.14 if activo else 1
            zona_icono.update()
        zona_icono = CapsulaVidrio(
            width=38, height=38, border_radius=19, alignment=ft.Alignment.CENTER,
            tinte=color,
            content=simbolo_equipo, on_hover=animar_icono,
            animate_scale=ft.Animation(360, ft.AnimationCurve.EASE_OUT_BACK),
        )
        return ft.Container(
            key='hogar_' + clave, expand=True, height=68,
            padding=ft.Padding(left=12, right=10, top=9, bottom=9), border_radius=26,
            **vidrio_climatizacion(clave == 'aire'),
            content=ft.Row(controls=[
                zona_icono,
                ft.Column(controls=[
                    ft.Text(nombre, size=14, weight=ft.FontWeight.BOLD,
                            color='#153E75' if clave == 'aire' else '#8F243D'),
                    ft.Text(estacion, size=12, color=GRIS),
                ], expand=True, spacing=3, alignment=ft.MainAxisAlignment.CENTER),
                *[opcion for opcion, _ in opciones],
            ], spacing=7, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        )

    capsula_aire = selector_equipo('aire', 'Aire acondicionado', 'Verano',
                                  ft.Icons.AC_UNIT_ROUNDED, AZUL, aire_activado)
    capsula_calor = selector_equipo('radiadores', 'Radiadores eléctricos', 'Invierno',
                                   ft.Icons.THERMOSTAT_ROUNDED, ROJO, calor_activado)
    # Esta cápsula resume exclusivamente los equipos activados. La base por
    # personas no se añade al dato visible ni al consumo anual real guardado.
    total_orientativo_hogar = ft.Text('', key='hogar_total_orientativo', size=18,
                                     weight=ft.FontWeight.BOLD, color='#153E75')
    consumo_aire_visible = ft.Text('', key='hogar_consumo_aire_anual', size=13,
                                  weight=ft.FontWeight.BOLD, color=AZUL)
    consumo_radiadores_visible = ft.Text('', key='hogar_consumo_radiadores_anual', size=13,
                                        weight=ft.FontWeight.BOLD, color=ROJO)
    fila_aire_consumo = ft.Row(controls=[
        ft.Text('Aire acondicionado', size=12, color=GRIS, expand=True), consumo_aire_visible,
    ], spacing=6, visible=False)
    fila_radiadores_consumo = ft.Row(controls=[
        ft.Text('Radiadores', size=12, color=GRIS, expand=True), consumo_radiadores_visible,
    ], spacing=6, visible=False)
    resumen_consumo_hogar = CapsulaVidrio(
        key='hogar_resumen_consumo', tinte=AZUL, padding=12, border_radius=22,
        content=ft.Column(controls=[
            ft.Text('Consumo estimado de climatización', size=13, weight=ft.FontWeight.BOLD, color='#153E75'),
            total_orientativo_hogar,
            fila_aire_consumo, fila_radiadores_consumo,
            ft.Text('Solo equipos activados · ajuste orientativo por personas.', size=11, color=GRIS),
        ], spacing=8, tight=True))
    referencia_nivel_consumo = ft.Text(
        '', key='referencia_bajo_alto_consumo', size=11, color='#375070',
    )
    mensaje_estimacion = ft.Text(
        '', size=12, color=VERDE_OSCURO, visible=False,
        animate_opacity=ft.Animation(900, ft.AnimationCurve.EASE_IN_OUT),
    )
    revision_mensaje_estimacion = {'valor': 0}
    def leer_estimacion():
        return estimar_consumo_hogar({
            'personas': hogar_personas.value, 'perfil': perfil_hogar,
            'aire_acondicionado': aire_activado['valor'], 'uso_aire': hogar_uso_aire.data['valor'],
            'calefaccion': 'radiadores' if calor_activado['valor'] else 'ninguna',
            'uso_calefaccion': hogar_uso_calor.data['valor'],
        })
    def estado_hogar_actual():
        return {'configuracion': leer_estimacion()['configuracion'],
                'guardado': deepcopy(consumo.get('referencia_hogar')),
                'pendiente': 'Datos del hogar' in datos.get('_cambios_sin_guardar', [])}

    historial_hogar = {'actual': estado_hogar_actual(), 'pasos': []}

    def registrar_estado_hogar():
        nuevo = estado_hogar_actual()
        if nuevo != historial_hogar['actual']:
            historial_hogar['pasos'].append(historial_hogar['actual'])
            historial_hogar['pasos'] = historial_hogar['pasos'][-30:]
            historial_hogar['actual'] = nuevo
        boton_deshacer_hogar.disabled = not historial_hogar['pasos']
        boton_deshacer_hogar.opacity = 1 if historial_hogar['pasos'] else 0.45

    def deshacer_hogar(e):
        if not historial_hogar['pasos']:
            return
        anterior = historial_hogar['pasos'].pop()
        config = anterior['configuracion']
        revision_personas['valor'] += 1
        hogar_personas.value = str(config['personas'])
        hogar_personas.scale = hogar_personas.opacity = 1
        aire_activado['valor'] = config['aire_acondicionado']
        calor_activado['valor'] = config['calefaccion'] == 'radiadores'
        hogar_uso_aire.data['valor'] = config['uso_aire']
        hogar_uso_calor.data['valor'] = config['uso_calefaccion']
        if anterior['guardado'] != consumo.get('referencia_hogar'):
            if anterior['guardado'] is None:
                consumo.pop('referencia_hogar', None)
            else:
                consumo['referencia_hogar'] = deepcopy(anterior['guardado'])
            invalidar_reparto_hogar()
        actualizar_estimacion(actualizar=False)
        marcar_pendiente('Datos del hogar', anterior['pendiente'])
        actualizar_texto_boton_burbuja(boton_guardar_estimacion,
            'Guardar' if anterior['guardado'] and not anterior['pendiente'] else 'Guardar como')
        historial_hogar['actual'] = estado_hogar_actual()
        boton_deshacer_hogar.disabled = not historial_hogar['pasos']
        boton_deshacer_hogar.opacity = 1 if historial_hogar['pasos'] else 0.45
        mensaje_estimacion.value = 'Último cambio del hogar deshecho.'
        mensaje_estimacion.visible = True
        programar_desvanecimiento(mensaje_estimacion, revision_mensaje_estimacion, espera=2.5)
        page.update()

    def actualizar_estimacion(actualizar=True):
        actualizar_icono_personas()
        # Las opciones nuevas necesitan guardarse de nuevo; durante la creación
        # inicial el botón todavía no está construido.
        try:
            if actualizar:
                actualizar_texto_boton_burbuja(boton_guardar_estimacion, 'Guardar como')
            if actualizar:
                marcar_pendiente('Datos del hogar')
                registrar_estado_hogar()
        except NameError:
            pass
        referencia_nivel_consumo.value = 'Consumo anual introducido en Manual o importado desde CSV.'
        estimacion_visible = leer_estimacion()
        # Se suman únicamente aire y radiadores, sin la referencia por personas.
        total_orientativo_hogar.value = (
            f"{estimacion_visible['aire_kwh'] + estimacion_visible['calefaccion_kwh']:,.0f} kWh/año".replace(',', '.'))
        # Muestra únicamente las aportaciones activadas; pertenecen al total
        # de referencia del hogar y no se añaden al anual guardado en Manual.
        fila_aire_consumo.visible = aire_activado['valor']
        fila_radiadores_consumo.visible = calor_activado['valor']
        consumo_aire_visible.value = f"{estimacion_visible['aire_kwh']:,.0f} kWh/año".replace(',', '.')
        consumo_radiadores_visible.value = f"{estimacion_visible['calefaccion_kwh']:,.0f} kWh/año".replace(',', '.')
        aumentar_personas.disabled = int(hogar_personas.value) >= 5
        reducir_personas.disabled = int(hogar_personas.value) <= 1
        aumentar_personas.opacity = 0.4 if aumentar_personas.disabled else 1
        reducir_personas.opacity = 0.4 if reducir_personas.disabled else 1
        revision_mensaje_estimacion['valor'] += 1
        mensaje_estimacion.visible = False
        mensaje_estimacion.value = ''
        mensaje_estimacion.opacity = 1
        for selector, activado in [(hogar_uso_aire, aire_activado), (hogar_uso_calor, calor_activado)]:
            selector.disabled = not activado['valor']
            selector.opacity = 1 if activado['valor'] else 0.45
            for opcion in selector.content.controls[0].controls:
                activo = opcion.data['valor'] == selector.data['valor']
                opcion.border = ft.Border.all(1.2, '#552563EB' if activo else '#00000000')
                opcion.content.color = AZUL if activo else GRIS
                opcion.content.weight = ft.FontWeight.BOLD if activo else ft.FontWeight.W_500
        for estado, opciones in opciones_climatizacion:
            for opcion, valor in opciones:
                activo = estado['valor'] == valor
                color = VERDE_OSCURO if valor else ROJO
                opcion.border = ft.Border.all(1.8,
                    ft.Colors.with_opacity(0.75, color) if activo else '#00000000')
                opcion.content.controls[0].color = color if activo else '#94A3B8'
                texto = opcion.content.controls[1]
                texto.color = color if activo else GRIS
                texto.weight = ft.FontWeight.BOLD if activo else ft.FontWeight.W_500
        if actualizar:
            page.update()
    def invalidar_reparto_hogar():
        # Cambiar el horario estimado afecta a batería y factura. El total
        # anual no cambia: se conserva el dimensionamiento ya confirmado.
        tipo = (datos.get('bateria') or {}).get('tipo_perfil', 'diurno')
        datos['bateria'] = {'tipo_perfil': tipo, 'completado': False}
        datos['balance_economico'] = {}

    def guardar_estimacion(e):
        estimacion = leer_estimacion()
        consumo['referencia_hogar'] = estimacion
        invalidar_reparto_hogar()
        actualizar_estimacion(actualizar=False)
        marcar_pendiente('Datos del hogar', False)
        registrar_estado_hogar()
        actualizar_texto_boton_burbuja(boton_guardar_estimacion, 'Guardar')
        mensaje_estimacion.value = (
            'Datos del hogar guardados. Se conserva el consumo del CSV.'
            if consumo.get('origen_dato') == 'archivo' else
            'Datos del hogar guardados. Se mantiene tu consumo anual y se ajusta su reparto estacional.'
            if float(consumo.get('consumo_anual_kwh') or 0) > 0 else
            'Datos del hogar guardados. Introduce tu consumo anual en Manual o carga un CSV para continuar.')
        mensaje_estimacion.visible = True
        mensaje_estimacion.opacity = 1
        programar_desvanecimiento(mensaje_estimacion, revision_mensaje_estimacion, espera=2.5)
        page.update()

    def eliminar_estimacion(e):
        marcar_pendiente('Datos del hogar', False)
        actualizar_texto_boton_burbuja(boton_guardar_estimacion, 'Guardar como')
        # Restablecer el hogar conserva los consumos y medidas introducidos.
        habia_referencia = consumo.pop('referencia_hogar', None)
        if habia_referencia:
            invalidar_reparto_hogar()
        hogar_personas.value = '2'
        revision_personas['valor'] += 1
        hogar_personas.scale = hogar_personas.opacity = 1
        icono_personas.scale = 1
        aire_activado['valor'] = calor_activado['valor'] = False
        hogar_uso_aire.data['valor'] = hogar_uso_calor.data['valor'] = 'ocasional'
        actualizar_estimacion(actualizar=False)
        registrar_estado_hogar()
        mensaje_estimacion.value = 'Datos del hogar reiniciados.'
        mensaje_estimacion.visible = True
        programar_desvanecimiento(mensaje_estimacion, revision_mensaje_estimacion, espera=2.5)
        page.update()

    async def guardar_estimacion_animado(e):
        await animar_accion_paso2(
            boton_guardar_estimacion, boton_guardar_estimacion.content.controls[0],
            guardar_estimacion, e)

    async def eliminar_estimacion_animado(e):
        await animar_accion_paso2(
            boton_eliminar_estimacion, boton_eliminar_estimacion.content.controls[0],
            eliminar_estimacion, e, borrar=True)

    boton_guardar_estimacion = crear_boton_burbuja(
        texto='Guardar como', icono=ft.Icons.SAVE_OUTLINED,
        accion=guardar_estimacion,
        ancho=142, alto=40, color_texto=AZUL, sin_borde=True,
        feedback_click=False, escala_hover=1.05,
    )
    boton_guardar_estimacion.key = 'guardar_estimacion_hogar'
    boton_eliminar_estimacion = crear_boton_burbuja(
        texto='Eliminar' if float(page.width or 1200) >= 900 else '', icono=ft.Icons.DELETE_OUTLINE,
        accion=eliminar_estimacion,
        ancho=108 if float(page.width or 1200) >= 900 else 40, alto=40, color_texto=ROJO, sin_borde=True,
        feedback_click=False, escala_hover=1.05,
    )
    boton_eliminar_estimacion.key = 'eliminar_estimacion_hogar'
    boton_eliminar_estimacion.tooltip = 'Eliminar datos del hogar'
    boton_deshacer_hogar = crear_boton_burbuja(
        texto='', icono=ft.Icons.UNDO_ROUNDED, accion=deshacer_hogar,
        ancho=40, alto=40, padding_horizontal=0, color_texto=AZUL,
        sin_borde=True, habilitado=False, escala_hover=1.05)
    boton_deshacer_hogar.key = 'deshacer_datos_hogar'
    boton_deshacer_hogar.tooltip = 'Deshacer el último cambio del hogar'
    # La acción guardada sigue siendo síncrona para las llamadas internas;
    # el clic visible ejecuta la misma acción con la animación compartida.
    boton_guardar_estimacion.on_click = guardar_estimacion_animado
    boton_eliminar_estimacion.on_click = eliminar_estimacion_animado
    animar_icono_hover_paso2(
        boton_guardar_estimacion, boton_guardar_estimacion.content.controls[0])
    animar_icono_hover_paso2(
        boton_eliminar_estimacion, boton_eliminar_estimacion.content.controls[0])
    if consumo.get('referencia_hogar'):
        actualizar_texto_boton_burbuja(boton_guardar_estimacion, 'Guardar')
    icono_hogar = aplicar_vidrio_icono(ft.Container(
        width=42, height=42, border_radius=21, alignment=ft.Alignment.CENTER,
        gradient=degradado_icono_translucido(AZUL),
        content=ft.Icon(ft.Icons.HOME_OUTLINED, size=25, color=AZUL),
    ))
    aplicar_expansion_hover(icono_hogar, escala=1.10)
    capsula_estimar = ft.Container(
        key='estimacion_consumo_independiente', padding=18, border_radius=28,
        bgcolor=FONDO_ESTIMAR_CONSUMO,
        content=ft.Column(controls=[
            ft.Row(controls=[
                icono_hogar,
                ft.Text('Datos del hogar', size=18, weight=ft.FontWeight.BOLD, color='#1E3A5F', expand=True),
                # El título ocupa el espacio central y lleva las acciones
                # al extremo superior derecho, conservando sus animaciones.
                ft.Row(controls=[boton_guardar_estimacion, mini_confirmacion_eliminar(boton_eliminar_estimacion, "¿Reiniciar los datos del hogar?"), boton_deshacer_hogar],
                       spacing=10, tight=True, height=40),
            ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Text('Indica cuántas personas viven en casa y el uso de aire acondicionado y radiadores. Estos datos ajustan el reparto del consumo anual guardado en Manual o CSV.', size=12, color=GRIS),
            ft.ResponsiveRow(controls=[
                ft.Container(col={'xs': 12, 'lg': 2}, content=ft.Column(controls=[
                    ft.Text('Personas en casa', size=12, weight=ft.FontWeight.BOLD, color='#1E3A5F'),
                    contador_personas,
                    ft.Text('Máximo 5 personas', size=12, color=GRIS),
                ], spacing=5)),
                ft.Container(col={'xs': 12, 'lg': 6}, content=ft.Column(controls=[
                    ft.Row(controls=[
                        ft.Text('Climatización de la casa', size=14, weight=ft.FontWeight.BOLD,
                                color='#1E3A5F', expand=True),
                        ft.Container(width=176, content=ft.Text(
                            'Uso del aire', size=14, color='#1E3A5F', weight=ft.FontWeight.BOLD)),
                    ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Row(controls=[capsula_aire, ft.Container(
                        width=176, border_radius=22, content=hogar_uso_aire,
                        **vidrio_climatizacion(True))], spacing=8,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Row(controls=[
                        capsula_calor,
                        ft.Column(controls=[
                            ft.Text('Uso de radiadores', size=14, color='#1E3A5F', weight=ft.FontWeight.BOLD),
                            ft.Container(width=176, border_radius=22, content=hogar_uso_calor,
                                         **vidrio_climatizacion(False)),
                        ], spacing=3),
                    ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                ], spacing=6)),
                # Tercera columna: total y aportaciones, a la derecha de los
                # controles. En pantallas pequeñas pasa debajo sin recortes.
                ft.Container(col={'xs': 12, 'lg': 4},
                             content=resumen_consumo_hogar, padding=ft.Padding.only(top=20)),
            ], spacing=12, run_spacing=14),
            mensaje_estimacion,
        ], spacing=10),
    )
    bloque_estimacion = ft.Row(
        controls=[ft.Container(
            content=capsula_estimar, expand=True,
        )],
    )
    actualizar_estimacion(actualizar=False)
    opciones_consumo = [opcion_manual, opcion_csv]
    contenido_opcion_consumo = ft.Container(
        height=125,
        alignment=ft.Alignment.CENTER,
        opacity=1,
        offset=ft.Offset(0, 0),
        animate_opacity=ft.Animation(190, ft.AnimationCurve.EASE_IN_OUT),
        animate_offset=ft.Animation(240, ft.AnimationCurve.EASE_IN_OUT),
        content=opciones_consumo[estado_carrusel_consumo['indice']],
    )

    botones_opcion_consumo = []

    def actualizar_navegacion_consumo():
        indice_activo = estado_carrusel_consumo["indice"]
        for indice, boton in enumerate(botones_opcion_consumo):
            activo = indice == indice_activo
            boton.scale = 1.02 if activo else 1
            boton.bgcolor = "#E8FFFFFF" if activo else "#B8FFFFFF"
            boton.border = ft.Border.all(
                1.2 if activo else 1,
                "#E8FFFFFF",
            )
            boton.shadow = None
            boton.content.color = "#1E3A5F" if activo else "#64748B"
            boton.content.weight = (
                ft.FontWeight.W_700 if activo else ft.FontWeight.W_600
            )

    async def cambiar_opcion_consumo(indice_nuevo):
        if datos.get('_cambios_sin_guardar'):
            avisar_cambios_sin_guardar(page, datos['_cambios_sin_guardar'])
        if estado_carrusel_consumo["animando"]:
            return

        indice_anterior = estado_carrusel_consumo["indice"]
        indice_nuevo %= 2
        if indice_nuevo == indice_anterior:
            return

        estado_carrusel_consumo["animando"] = True
        try:
            direccion = 1 if indice_nuevo > indice_anterior else -1
            contenido_opcion_consumo.opacity = 0
            contenido_opcion_consumo.offset = ft.Offset(-0.035 * direccion, 0)
            page.update()
            await asyncio.sleep(0.14)

            estado_carrusel_consumo["indice"] = indice_nuevo
            contenido_opcion_consumo.content = opciones_consumo[indice_nuevo]
            texto_estado_consumo.offset = ft.Offset(0, -1)
            contenido_opcion_consumo.offset = ft.Offset(0.035 * direccion, 0)
            actualizar_navegacion_consumo()
            boton_activo = botones_opcion_consumo[indice_nuevo]
            boton_activo.scale = 1.08
            page.update()
            await asyncio.sleep(0.02)

            contenido_opcion_consumo.opacity = 1
            contenido_opcion_consumo.offset = ft.Offset(0, 0)
            page.update()
            await asyncio.sleep(0.24)
            boton_activo.scale = 1.02
            page.update()
        finally:
            estado_carrusel_consumo["animando"] = False

    def crear_selector_opcion_consumo(indice, etiqueta):
        async def cambiar(e):
            await cambiar_opcion_consumo(indice)

        return CapsulaVidrio(
            width=68 if indice != 1 else 52,
            height=34,
            border_radius=999,
            alignment=ft.Alignment.CENTER,
            bgcolor="#B8FFFFFF",
            border=ft.Border.all(1, "#E8FFFFFF"),
            shadow=None,
            ink=False,
            on_click=cambiar,
            animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT_BACK),
            content=ft.Text(
                etiqueta,
                size=12,
                weight=ft.FontWeight.W_600,
                color="#64748B",
            ),
        )

    botones_opcion_consumo.extend([
        crear_selector_opcion_consumo(0, "Manual"),
        crear_selector_opcion_consumo(1, "CSV"),
    ])
    for indice, boton_opcion in enumerate(botones_opcion_consumo):
        aplicar_expansion_hover(
            boton_opcion,
            escala=1.08,
            escala_reposo=lambda indice=indice: (
                1.02 if estado_carrusel_consumo["indice"] == indice else 1
            ),
        )
    actualizar_navegacion_consumo()

    # Indicación breve junto al selector, sin añadir otra cápsula ni tooltip.
    selector_consumo = ft.Row(
        controls=[ft.Text('Elige una opción', size=10, color='#334155',
                          no_wrap=True, key='ayuda_opciones_consumo'),
                  *botones_opcion_consumo],
        spacing=6,
        tight=True,
        alignment=ft.MainAxisAlignment.END,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    titulo_consumo = cabecera(
        ft.Icons.BOLT,
        "Consumo eléctrico",
        "Elige cómo introducir tu consumo anual",
        AZUL,
    )
    # Aprovecha el subtítulo existente para orientar sin añadir otra cápsula
    # ni restar espacio a los campos o a sus mensajes de validación.
    titulo_consumo.controls[1].controls[1] = referencia_nivel_consumo
    cabecera_consumo = ft.Row(
        controls=[ft.Container(content=titulo_consumo, expand=True), selector_consumo],
        spacing=8, vertical_alignment=ft.CrossAxisAlignment.START,
    )

    tarjeta_consumo = tarjeta(
        ft.Column(
            expand=True,
            controls=[
                cabecera_consumo,
                contenido_opcion_consumo,
                texto_estado_consumo,
            ],
            spacing=5,
            alignment=ft.MainAxisAlignment.START,
        ),
        padding=ft.Padding(left=16, top=10, right=10, bottom=16),
        height=altura_tarjeta_solar,
        fondo=FONDO_CONSUMO_ELECTRICO,
    )

    tarjeta_solar.height = tarjeta_consumo.height

    bloque_tarjetas_entrada = ft.ResponsiveRow(
        controls=[
            ft.Container(content=tarjeta_solar, col={"xs": 12, "md": 6}),
            ft.Container(content=tarjeta_consumo, col={"xs": 12, "md": 6}),
        ],
        spacing=18,
        run_spacing=18,
    )
    tarjetas_con_entrada = [
        (tarjeta_solar, ft.Offset(-0.035, 0)),
        (tarjeta_consumo, ft.Offset(0.035, 0)),
    ]
    for tarjeta_entrada, desplazamiento_inicial in tarjetas_con_entrada:
        tarjeta_entrada.opacity = 0
        tarjeta_entrada.offset = desplazamiento_inicial
        tarjeta_entrada.animate_opacity = ft.Animation(
            480,
            ft.AnimationCurve.EASE_OUT,
        )
        tarjeta_entrada.animate_offset = ft.Animation(
            560,
            ft.AnimationCurve.EASE_OUT,
        )

    async def animar_entrada_tarjetas():
        for _ in range(40):
            try:
                montadas = all(
                    tarjeta_entrada.page is page
                    for tarjeta_entrada, _ in tarjetas_con_entrada
                )
            except RuntimeError:
                montadas = False

            if montadas:
                break
            await asyncio.sleep(0.05)
        else:
            # Si la vista tarda en montarse, evita dejar las tarjetas ocultas.
            for tarjeta_entrada, _ in tarjetas_con_entrada:
                tarjeta_entrada.opacity = 1
                tarjeta_entrada.offset = ft.Offset(0, 0)
            return

        tarjeta_solar.opacity = 1
        tarjeta_solar.offset = ft.Offset(0, 0)
        try:
            page.update()
        except RuntimeError:
            # La ventana puede cerrarse mientras se ejecuta la animación.
            return

        await asyncio.sleep(0.12)
        try:
            if tarjeta_consumo.page is not page:
                return
        except RuntimeError:
            return

        tarjeta_consumo.opacity = 1
        tarjeta_consumo.offset = ft.Offset(0, 0)
        try:
            page.update()
        except RuntimeError:
            return


    # ==========================================================
    # RESULTADOS PVGIS
    # ==============================================================

    texto_anual = ft.Text(

        "--",

        size=34,

        weight=(
            ft.FontWeight.BOLD
        ),

        color=VERDE,
    )


    texto_diaria = ft.Text(

        "--",

        size=22,

        weight=(
            ft.FontWeight.BOLD
        ),

        color=TEXTO,
    )


    texto_irradiacion = ft.Text(

        "--",

        size=22,

        weight=(
            ft.FontWeight.BOLD
        ),

        color=TEXTO,
    )


    texto_perdidas = ft.Text(

        "--",

        size=22,

        weight=(
            ft.FontWeight.BOLD
        ),

        color=ROJO,
    )


    # ==========================================================
    # RESULTADO PEQUEÑO
    # ==============================================================

    def resultado_pequeno(
        icono,
        titulo,
        texto,
        unidad,
        color,
        fondo,
        fondo_capsula,
    ):

        return ft.Container(

            expand=True,

            padding=14,

            bgcolor=fondo_capsula,

            border_radius=22,

            shadow=[
                ft.BoxShadow(
                    blur_radius=24,
                    spread_radius=0,
                    offset=ft.Offset(0, 8),
                    color="#3A34475B",
                ),
                ft.BoxShadow(
                    blur_radius=4,
                    spread_radius=0,
                    offset=ft.Offset(0, -2),
                    color="#F2FFFFFF",
                    blur_style=ft.BlurStyle.INNER,
                ),
            ],

            opacity=1,

            scale=1,

            offset=ft.Offset(
                0,
                0,
            ),

            animate_opacity=ft.Animation(
                220,
                ft.AnimationCurve.EASE_OUT,
            ),

            animate_offset=ft.Animation(
                320,
                ft.AnimationCurve.EASE_OUT,
            ),

            animate_scale=ft.Animation(
                360,
                ft.AnimationCurve.EASE_OUT_BACK,
            ),

            content=ft.Column(

                controls=[

                    ft.Row(

                        controls=[

                            aplicar_vidrio_icono(ft.Container(
                                gradient=degradado_icono_translucido("#FFFFFF"),

                                width=40,

                                height=40,

                                border_radius=20,

                                bgcolor=FONDO_ICONO_TRANSLUCIDO,

                                alignment=(
                                    ft.Alignment.CENTER
                                ),

                                content=ft.Icon(
                                    icono,
                                    color=color,
                                    size=21,
                                ),
                            )),


                            ft.Text(
                                titulo,
                                size=16,
                                weight=ft.FontWeight.W_700,
                                color=TEXTO,
                                expand=True,
                            ),
                        ],

                        spacing=7,
                    ),


                    ft.Row(

                        controls=[

                            texto,


                            ft.Text(
                                unidad,
                                size=12,
                                weight=ft.FontWeight.W_600,
                                color=GRIS,
                            ),
                        ],

                        spacing=4,
                    ),
                ],

                spacing=7,
            ),
        )


    # ==========================================================
    # PRODUCCIÓN ANUAL
    # ==============================================================

    resultado_principal = ft.Container(

        padding=ft.Padding(left=22, right=22, top=18, bottom=18),

        bgcolor="#E2F5E9",

        border_radius=28,

        shadow=[
            ft.BoxShadow(
                blur_radius=25,
                spread_radius=0,
                offset=ft.Offset(0, 9),
                color="#40306B4B",
            ),
            ft.BoxShadow(
                blur_radius=4,
                spread_radius=0,
                offset=ft.Offset(0, -2),
                color="#F2FFFFFF",
                blur_style=ft.BlurStyle.INNER,
            ),
        ],

        opacity=1,

        scale=1,

        offset=ft.Offset(
            0,
            0,
        ),

        animate_opacity=ft.Animation(
            220,
            ft.AnimationCurve.EASE_OUT,
        ),

        animate_offset=ft.Animation(
            320,
            ft.AnimationCurve.EASE_OUT,
        ),

        animate_scale=ft.Animation(
            360,
            ft.AnimationCurve.EASE_OUT_BACK,
        ),

        content=ft.Column(

            controls=[

                aplicar_vidrio_icono(ft.Container(
                    gradient=degradado_icono_translucido("#FFFFFF"),

                    width=56,

                    height=56,

                    border_radius=28,

                    bgcolor=FONDO_ICONO_TRANSLUCIDO,

                    alignment=(
                        ft.Alignment.CENTER
                    ),

                    content=ft.Icon(

                        ft.Icons.SOLAR_POWER,

                        color=VERDE,

                        size=28,
                    ),
                )),


                ft.Column(

                    controls=[

                        ft.Text(

                            "Producción anual estimada",

                            size=16,

                            weight=ft.FontWeight.W_700,
                            color=TEXTO,
                        ),


                        ft.Row(

                            controls=[

                                texto_anual,


                                ft.Text(

                                    "kWh/año",

                                    size=12,

                                    weight=ft.FontWeight.W_600,
                                    color=GRIS,
                                ),
                            ],

                            spacing=5,
                            alignment=ft.MainAxisAlignment.CENTER,
                        ),
                    ],

                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],

            spacing=8,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )


    # ==========================================================
    # MEDIA DIARIA
    # ==============================================================

    r_diaria = resultado_pequeno(

        ft.Icons.CALENDAR_MONTH_OUTLINED,

        "Media diaria",

        texto_diaria,

        "kWh/día",

        AZUL,

        AZUL_CLARO,

        "#EAF2FF",
    )


    # ==========================================================
    # IRRADIACIÓN ANUAL
    # ==============================================================

    r_irradiacion = resultado_pequeno(

        ft.Icons.WB_SUNNY_OUTLINED,

        "Irradiación anual",

        texto_irradiacion,

        "kWh/m²",

        NARANJA,

        NARANJA_CLARO,

        "#FFF4E4",
    )


    # ==========================================================
    # PÉRDIDAS
    # ==============================================================

    r_perdidas = resultado_pequeno(

        ft.Icons.TRENDING_DOWN,

        "Pérdidas del sistema",

        texto_perdidas,

        "%",

        ROJO,

        ROJO_CLARO,

        "#FFECEC",
    )


    # ==========================================================
    # BLOQUE RESULTADOS
    # ==============================================================

    titulo_resultados = ft.Text(
        "Resultados PVGIS",
        size=22,
        weight=ft.FontWeight.BOLD,
        color=TEXTO,
    )

    etiqueta_version_pvgis = ft.Container(
        padding=ft.Padding(left=10, right=10, top=5, bottom=5),
        bgcolor="#EAF2FF",
        border_radius=16,
        tooltip="Resultados calculados con la API oficial PVGIS versión 6.",
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.INFO_OUTLINE, size=14, color="#1D4ED8"),
                ft.Text(
                    "PVGIS v6",
                    size=11,
                    weight=ft.FontWeight.W_600,
                    color="#1D4ED8",
                ),
            ],
            spacing=5,
            tight=True,
        ),
    )

    bloque_resultados = ft.Container(
        padding=22,
        bgcolor="#FFFFFF",
        border_radius=30,
        shadow=[
            ft.BoxShadow(
                blur_radius=30,
                spread_radius=0,
                offset=ft.Offset(0, 10),
                color="#38344558",
            ),
            ft.BoxShadow(
                blur_radius=2,
                spread_radius=0,
                offset=ft.Offset(0, -1),
                color="#CCFFFFFF",
                blur_style=ft.BlurStyle.INNER,
            ),
        ],
        content=ft.Column(
            controls=[
                # Título y acción comparten la cabecera; la ayuda queda a la
                # izquierda del botón. Si falta ancho, el grupo baja completo.
                ft.Row(
                    controls=[
                        ft.Row(
                            controls=[titulo_resultados, etiqueta_version_pvgis],
                            spacing=10,
                            tight=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Row(
                            controls=[
                                ft.Text(
                                    "Haz clic para calcular los resultados",
                                    size=13,
                                    color=GRIS,
                                    width=170,
                                ),
                                boton_calcular,
                            ],
                            spacing=12,
                            tight=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ],
                    spacing=12,
                    run_spacing=8,
                    wrap=True,
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=[resultado_principal],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Row(
                    controls=[
                        r_diaria,
                        r_irradiacion,
                        r_perdidas,
                    ],
                    spacing=14,
                ),
            ],
            spacing=14,
        ),
    )


    # ==========================================================
    # PRODUCCIÓN MENSUAL
    # ==============================================================

    titulo_meses = ft.Row(
        controls=[
            ft.Text(
                "Producción mensual",
                size=22,
                weight=ft.FontWeight.BOLD,
                color=TEXTO,
            ),
            ft.Container(
                padding=ft.Padding(
                    left=10,
                    right=10,
                    top=5,
                    bottom=5,
                ),
                bgcolor="#EAF2FF",
                border_radius=16,
                tooltip="Valores estimados mediante la API oficial PVGIS versión 6.",
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.INFO_OUTLINE,
                            size=14,
                            color="#1D4ED8",
                        ),
                        ft.Text(
                            "Estimación PVGIS v6",
                            size=11,
                            weight=ft.FontWeight.W_600,
                            color="#1D4ED8",
                        ),
                    ],
                    spacing=5,
                    tight=True,
                ),
            ),
        ],
        spacing=10,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        opacity=1,
        offset=ft.Offset(0, 0),
        animate_opacity=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
        animate_offset=ft.Animation(280, ft.AnimationCurve.EASE_OUT_CUBIC),
    )


    contenedor_meses = ft.ResponsiveRow(
        controls=[],
        columns=12,
        spacing=10,
        run_spacing=10,
    )


    # ==========================================================
    # CREAR MES
    # ==============================================================

    def crear_mes(
        nombre,
        diaria,
        mensual,
        irradiacion,
    ):

        icono_mes, color_mes, fondo_mes = ICONOS_MESES[
            MESES.index(nombre)
        ]

        fila = ft.Container(
            col={'xs': 12, 'sm': 12, 'md': 6, 'lg': 6},
            padding=14,
            bgcolor='#B8FFFFFF',
            border_radius=24,
            border=ft.Border.all(1.2, '#E8FFFFFF'),
            shadow=None,
            opacity=1,
            offset=ft.Offset(0, 0),
            scale=1,
            animate_opacity=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            animate_offset=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
            content=ft.Row(
                controls=[
                    ft.Row(
                        controls=[
                            aplicar_vidrio_icono(ft.Container(
                                gradient=degradado_icono_translucido("#FFFFFF"),
                                width=28,
                                height=28,
                                border_radius=14,
                                bgcolor=FONDO_ICONO_TRANSLUCIDO,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Icon(icono_mes, color=color_mes, size=15),
                            )),
                            ft.Text(
                                nombre,
                                width=78,
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                color=TEXTO,
                                max_lines=1,
                                overflow=ft.TextOverflow.ELLIPSIS,
                            ),
                        ],
                        spacing=6,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    ft.Column(
                        controls=[
                            ft.Text('Producción', size=10, color=GRIS),
                            ft.Text(f'{mensual:.0f} kWh', size=15,
                                    weight=ft.FontWeight.BOLD, color=VERDE_OSCURO),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                    ft.Column(
                        controls=[
                            ft.Text('Media/día', size=10, color=GRIS),
                            ft.Text(f'{diaria:.1f} kWh/día', size=12,
                                    weight=ft.FontWeight.W_600, color=TEXTO),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                    ft.Column(
                        controls=[
                            ft.Text('Irradiación', size=10, color=GRIS),
                            ft.Text(f'{irradiacion:.1f} kWh/m²', size=12,
                                    weight=ft.FontWeight.W_600, color=TEXTO),
                        ],
                        spacing=1,
                        expand=True,
                    ),
                ],
                spacing=6,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )


        # ======================================================
        # HOVER
        # ==============================================================

        def hover(e):

            if e.data == "true":

                fila.scale = 1.008
                fila.bgcolor = '#E8FFFFFF'

            else:

                fila.scale = 1
                fila.bgcolor = '#B8FFFFFF'


            fila.update()


        fila.on_hover = hover


        return fila


    # ==========================================================
    # ANIMACIÓN RESULTADOS
    # ==============================================================

    controles_resultado = [

        titulo_resultados,

        resultado_principal,

        r_diaria,

        r_irradiacion,

        r_perdidas,
    ]

    estado_animacion_meses = {
        "pendiente": False,
        "animando": False,
        "version": 0,
    }


    async def animar_resultados():

        # ======================================================
        # RESULTADOS SUPERIORES
        # ==============================================================

        for control in (
            controles_resultado
        ):

            control.opacity = 1


            if hasattr(
                control,
                "offset",
            ):

                control.offset = (
                    ft.Offset(
                        0,
                        0,
                    )
                )

            if hasattr(control, "scale"):
                control.scale = 1


            control.update()


            await asyncio.sleep(
                0.055
            )


    async def animar_meses_al_aparecer(version):
        if version != estado_animacion_meses["version"]:
            return
        estado_animacion_meses["pendiente"] = False
        estado_animacion_meses["animando"] = True
        titulo_meses.opacity = 1
        titulo_meses.offset = ft.Offset(0, 0.025)
        titulo_meses.update()
        await asyncio.sleep(0.03)
        titulo_meses.offset = ft.Offset(0, 0)
        titulo_meses.update()

        for fila in contenedor_meses.controls:
            if version != estado_animacion_meses["version"]:
                return
            fila.opacity = 1
            fila.offset = ft.Offset(0, 0)
            fila.scale = 1
            fila.update()
            await asyncio.sleep(0.025)

        if version == estado_animacion_meses["version"]:
            estado_animacion_meses["animando"] = False


    # ==========================================================
    # ACTUALIZAR RESULTADOS
    # ==============================================================

    def actualizar_resultados(
        resultados,
        animar=False,
    ):

        if not resultados:

            return


        # ======================================================
        # RESULTADOS PVGIS
        # ==============================================================

        anual = (

            resultados.get(
                "produccion_anual_kwh",
                0,
            )

            or 0
        )


        diaria = (

            resultados.get(
                "produccion_diaria_kwh",
                0,
            )

            or 0
        )


        irradiacion = (

            resultados.get(
                "irradiacion_anual_kwh_m2",
                0,
            )

            or 0
        )


        perdidas = (

            resultados.get(

                "perdidas_totales_pct",

                resultados.get(
                    "perdidas_pct",
                    0,
                ),
            )

            or 0
        )


        # ======================================================
        # MOSTRAR RESULTADOS
        # ==============================================================

        texto_anual.value = (
            f"{anual:,.0f}"
        )


        texto_diaria.value = (
            f"{diaria:.1f}"
        )


        texto_irradiacion.value = (
            f"{irradiacion:,.0f}"
        )


        texto_perdidas.value = (
            f"{perdidas:.1f}"
        )


        # ======================================================
        # LIMPIAR MESES
        # ==============================================================

        contenedor_meses.controls.clear()
        estado_animacion_meses["version"] += 1
        estado_animacion_meses["animando"] = False
        altura_ventana = float(getattr(page, "height", None) or 900)
        estado_animacion_meses["pendiente"] = bool(animar and altura_ventana < 1050)


        meses = (

            resultados.get(
                "mensual",
                [],
            )

            or []
        )


        # ======================================================
        # CREAR 12 MESES
        # ==============================================================

        for indice, mes in enumerate(
            meses
        ):

            try:

                numero_mes = int(

                    mes.get(
                        "mes",
                        indice + 1,
                    )
                )

            except (
                TypeError,
                ValueError,
            ):

                continue


            if not (
                1
                <= numero_mes
                <= 12
            ):

                continue


            fila = crear_mes(

                MESES[
                    numero_mes - 1
                ],


                (
                    mes.get(
                        "produccion_diaria_kwh",
                        0,
                    )

                    or 0
                ),


                (
                    mes.get(
                        "produccion_mensual_kwh",
                        0,
                    )

                    or 0
                ),


                (
                    mes.get(
                        "irradiacion_mensual_kwh_m2",
                        0,
                    )

                    or 0
                ),
            )


            # ==================================================
            # PREPARAR ANIMACIÓN
            # ==================================================

            if animar:

                fila.opacity = 0

                fila.offset = (
                    ft.Offset(
                        0,
                        0.05,
                    )
                )

                fila.scale = 0.98


            contenedor_meses.controls.append(
                fila
            )


        # ======================================================
        # COMPROBAR NÚMERO DE MESES
        # ==============================================================

        numero_meses = len(
            contenedor_meses.controls
        )


        if numero_meses != 12:

            print(

                "AVISO PVGIS: "
                f"se han recibido "
                f"{numero_meses} meses."
            )

        if not animar:
            titulo_meses.opacity = 1
            for fila in contenedor_meses.controls:
                fila.opacity = 1
                fila.offset = ft.Offset(0, 0)
                fila.scale = 1


        # ======================================================
        # ANIMAR
        # ==============================================================

        if animar:

            for control in (
                controles_resultado
            ):

                control.opacity = 0


                if hasattr(
                    control,
                    "offset",
                ):

                    control.offset = (
                        ft.Offset(
                            0,
                            0.05,
                        )
                    )

                if hasattr(control, "scale"):
                    control.scale = 0.94


            titulo_meses.opacity = 0


            page.update()


            page.run_task(
                animar_resultados
            )
            if not estado_animacion_meses["pendiente"]:
                page.run_task(
                    animar_meses_al_aparecer,
                    estado_animacion_meses["version"],
                )


    # ==========================================================
    # CALCULAR PVGIS
    # ==============================================================

    def leer_valor_numerico(campo, nombre):
        valor = (campo.value or "").strip().replace(",", ".")
        if not valor:
            raise ValueError(f"Introduce {nombre}.")
        try:
            return float(valor)
        except ValueError:
            raise ValueError(
                f"Introduce un valor numérico válido para {nombre}."
            ) from None

    # Valida los campos solares, solicita la estimación PVGIS y actualiza resultados y estado del paso.
    async def calcular_pvgis(e):

        # La cápsula confirma el clic; el sol comienza a girar únicamente
        # después de validar los parámetros y entrar en el estado de carga.
        if not boton_calcular.disabled:
            boton_calcular.scale = 1.08
            page.update()
            await asyncio.sleep(0.12)
            boton_calcular.scale = 1.08 if estado_hover_calcular["hover"] else 1
            page.update()

        # ======================================================
        # LEER CAMPOS
        # ==============================================================

        try:

            potencia = leer_valor_numerico(
                campo_potencia,
                "la potencia FV pico instalada",
            )
            perdidas = leer_valor_numerico(
                campo_perdidas,
                "las pérdidas del sistema",
            )
            inclinacion = leer_valor_numerico(
                campo_inclinacion,
                "la inclinación",
            )
            azimut = leer_valor_numerico(
                campo_azimut,
                "el azimut",
            )


            # ==================================================
            # VALIDACIONES
            # ==================================================

            if potencia <= 0:

                raise ValueError(

                    "La potencia debe ser "
                    "mayor que 0 kWp."
                )


            if not (
                0
                <= perdidas
                < 100
            ):

                raise ValueError(

                    "Las pérdidas deben estar "
                    "entre 0 y 100 %."
                )


            if not (
                0
                <= inclinacion
                <= 90
            ):

                raise ValueError(

                    "La inclinación debe estar "
                    "entre 0° y 90°."
                )


            if not (
                -180
                <= azimut
                <= 180
            ):

                raise ValueError(

                    "El azimut debe estar "
                    "entre -180° y 180°."
                )


        except ValueError as error:
            establecer_estado_boton_calcular("inicial")
            texto_estado_pvgis.value = (
                str(error)
            )


            texto_estado_pvgis.color = (
                ROJO
            )

            programar_desvanecimiento(
                texto_estado_pvgis,
                revision_mensaje_pvgis,
            )

            page.update()

            return


        except Exception:
            establecer_estado_boton_calcular("inicial")
            texto_estado_pvgis.value = (

                "Comprueba los cuatro parámetros."
            )


            texto_estado_pvgis.color = (
                ROJO
            )

            programar_desvanecimiento(
                texto_estado_pvgis,
                revision_mensaje_pvgis,
            )

            page.update()

            return


        # ======================================================
        # COMPROBAR UBICACIÓN
        # ==============================================================

        if (
            latitud is None
            or
            longitud is None
        ):

            establecer_estado_boton_calcular("inicial")
            texto_estado_pvgis.value = (

                "Primero debes seleccionar "
                "una ubicación."
            )


            texto_estado_pvgis.color = (
                ROJO
            )

            programar_desvanecimiento(
                texto_estado_pvgis,
                revision_mensaje_pvgis,
            )

            page.update()

            return


        # ======================================================
        # CONSULTANDO
        # ==============================================================

        establecer_estado_boton_calcular("calculando")

        texto_estado_pvgis.value = ""


        texto_estado_pvgis.color = (
            GRIS
        )


        page.update()


        # ======================================================
        # LLAMADA A API
        # ==============================================================

        revision_consulta = revision_parametros_solares['valor']
        try:
            respuesta = await asyncio.to_thread(
                consultar_pvgis,
                latitud=latitud,
                longitud=longitud,
                potencia_kwp=potencia,
                inclinacion=inclinacion,
                perdidas_sistema=perdidas,
                azimut=azimut,
            )
            if revision_consulta != revision_parametros_solares['valor']:
                return
        except Exception:
            establecer_estado_boton_calcular("inicial")
            texto_estado_pvgis.value = (
                "No se pudo conectar con PVGIS. "
                "Revisa la conexión e inténtalo de nuevo."
            )
            texto_estado_pvgis.color = ROJO
            programar_desvanecimiento(
                texto_estado_pvgis,
                revision_mensaje_pvgis,
            )
            page.update()
            return


        # ======================================================
        # ERROR API
        # ==============================================================

        if not respuesta:

            establecer_estado_boton_calcular("inicial")

            texto_estado_pvgis.value = (

                "No se ha podido consultar PVGIS."
            )


            texto_estado_pvgis.color = (
                ROJO
            )

            programar_desvanecimiento(
                texto_estado_pvgis,
                revision_mensaje_pvgis,
            )

            page.update()

            return


        # ======================================================
        # EXTRAER RESULTADOS
        # ==============================================================

        resultados = (
            extraer_resultados_pvgis(
                respuesta
            )
        )


        if not resultados:

            establecer_estado_boton_calcular("inicial")

            texto_estado_pvgis.value = (

                "PVGIS no devolvió "
                "resultados válidos."
            )


            texto_estado_pvgis.color = (
                ROJO
            )

            programar_desvanecimiento(
                texto_estado_pvgis,
                revision_mensaje_pvgis,
            )

            page.update()

            return


        # ======================================================
        # COMPROBAR PRODUCCIÓN
        # ==============================================================

        produccion_anual = (

            resultados.get(
                "produccion_anual_kwh",
                0,
            )

            or 0
        )


        if produccion_anual <= 0:

            establecer_estado_boton_calcular("inicial")

            texto_estado_pvgis.value = (

                "PVGIS devolvió una producción "
                "anual no válida."
            )


            texto_estado_pvgis.color = (
                ROJO
            )

            programar_desvanecimiento(
                texto_estado_pvgis,
                revision_mensaje_pvgis,
            )

            page.update()

            return


        # ======================================================
        # GUARDAR
        # ==============================================================

        invalidar_consumo_dependiente()
        solar.pop('perfil_fv_horario', None)
        solar['parametros_guardados'] = True
        solar['parametros_eliminados'] = False
        solar.update({

            "potencia_kwp":
                potencia,


            "perdidas_sistema_pct":
                perdidas,


            "inclinacion":
                inclinacion,


            "azimut":
                azimut,


            "latitud":
                latitud,


            "longitud":
                longitud,


            "resultados":
                resultados,


            "respuesta_pvgis":
                respuesta,
        })


        # ======================================================
        # MOSTRAR
        # ==============================================================

        actualizar_resultados(

            resultados,

            animar=True,
        )

        establecer_estado_boton_calcular("calculado")


        # ======================================================
        # COMPROBAR MESES
        # ==============================================================

        numero_meses = (

            resultados
            .get(
                "comprobacion",
                {},
            )
            .get(
                "numero_meses",
                0,
            )
        )


        if numero_meses == 12:

            texto_estado_pvgis.value = ""


            texto_estado_pvgis.color = GRIS

        else:

            texto_estado_pvgis.value = (

                "Cálculo realizado, pero PVGIS "
                f"ha devuelto "
                f"{numero_meses}/12 meses."
            )


            texto_estado_pvgis.color = (
                "#D97706"
            )


        page.update()
        await asyncio.sleep(0.7)
        if texto_boton_calcular.value == 'Calculado':
            sol_carga_calcular.scale = 1
            sol_carga_calcular.shadows = None
            page.update()


    # ==========================================================
    # ASIGNAR ACCIÓN BOTÓN PVGIS
    # ==============================================================

    boton_calcular.on_click = calcular_pvgis


    # ==========================================================
    # RESTAURAR PVGIS
    # ==============================================================

    if solar.get(
        "resultados"
    ):

        actualizar_resultados(

            solar[
                "resultados"
            ],

            animar=False,
        )


        texto_estado_pvgis.value = (

            "Cálculo completado correctamente."
        )


        texto_estado_pvgis.color = (
            VERDE
        )


    # ==========================================================
    # RESTAURAR CONSUMO CSV
    # ==============================================================

    if (

        consumo.get(
            "origen_dato"
        )
        == "archivo"

        and

        consumo.get(
            "nombre_factura"
        )
    ):

        texto_nombre_archivo.value = nombre_y_periodo_csv(
            consumo["nombre_factura"], consumo
        )
        texto_nombre_archivo.visible = True


        campo_consumo_csv.value = formato_consumo_csv(
            consumo.get("consumo_anual_kwh", 0)
        )
        campo_consumo_csv.label = etiqueta_consumo_csv(consumo)
        establecer_estado_boton_archivo("procesado")
        texto_estado_consumo.value = ""


    # ==========================================================
    # RESTAURAR CONSUMO MANUAL
    # ==============================================================

    elif consumo_guardado:

        texto_estado_consumo.value = (

            "Consumo guardado correctamente."
        )


        texto_estado_consumo.color = (
            VERDE
        )


    # ==========================================================
    # CONTINUAR
    # ==============================================================

    def continuar(e):
        if datos.get('_cambios_sin_guardar'):
            avisar_cambios_sin_guardar(page, datos['_cambios_sin_guardar'])
        pvgis_valido = bool(solar.get("resultados"))
        consumo_valido = float(consumo.get("consumo_anual_kwh") or 0) > 0

        if not pvgis_valido:
            texto_estado_pvgis.value = (
                "Pulsa «Calcular» en Resultados PVGIS y espera a que termine el cálculo."
            )
            texto_estado_pvgis.color = ROJO
        elif texto_estado_pvgis.color == ROJO:
            texto_estado_pvgis.value = ""
            texto_estado_pvgis.color = GRIS

        if not consumo_valido:
            texto_estado_consumo.value = (
                "Guarda tu consumo eléctrico anual o carga un archivo."
            )
            texto_estado_consumo.color = ROJO
        elif texto_estado_consumo.color == ROJO:
            texto_estado_consumo.value = ""
            texto_estado_consumo.color = GRIS

        if not (pvgis_valido and consumo_valido):
            page.update()
            return

        siguiente()


    # ==========================================================
    # RESULTADOS CENTRADOS
    # ==============================================================

    resultados_centrados = ft.ResponsiveRow(
        controls=[
            ft.Container(
                content=bloque_resultados,
                col={'xs': 12, 'sm': 12, 'md': 10, 'lg': 7},
            ),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
    )


    # ==========================================================
    # CONTENIDO QUE HACE SCROLL
    # ==============================================================
    #
    # Solamente este contenido se desplaza.
    #
    # La barra inferior NO está dentro de esta columna.
    #
    # ==============================================================

    contenido_scroll = ft.Column(

        controls=[

            # ==================================================
            # PARTE SUPERIOR
            # ==================================================

            bloque_tarjetas_entrada,

            bloque_estimacion,

            resultados_centrados,


            # ==================================================
            # SEPARACIÓN
            # ==================================================

            ft.Container(
                height=5
            ),


            # ==================================================
            # PRODUCCIÓN MENSUAL
            # ==================================================

            titulo_meses,

            contenedor_meses,


            # ==================================================
            # ESPACIO INFERIOR
            # ==================================================
            #
            # Permite desplazar diciembre por encima de la barra flotante.
            #
            # ==================================================

            ft.Container(height=120),
        ],

        spacing=16,

        scroll=(
            ft.ScrollMode.HIDDEN
            if float(getattr(page, "height", None) or 900) < 1050
            else ft.ScrollMode.HIDDEN
        ),

        expand=True,
    )

    def al_desplazar_paso_solar(e):
        if not estado_animacion_meses["pendiente"]:
            return
        viewport = max(1.0, float(getattr(e, "viewport_dimension", 1) or 1))
        umbral = max(60.0, min(220.0, viewport * 0.30))
        extension = float(getattr(e, "max_scroll_extent", 0) or 0)
        if extension > 0:
            umbral = min(umbral, max(40.0, extension * 0.3))
        if float(getattr(e, "pixels", 0) or 0) >= umbral:
            estado_animacion_meses["pendiente"] = False
            page.run_task(
                animar_meses_al_aparecer,
                estado_animacion_meses["version"],
            )

    contenido_scroll.on_scroll = al_desplazar_paso_solar


    # ==========================================================
    # IR ARRIBA
    # ==============================================================

    async def ir_arriba(e):

        await contenido_scroll.scroll_to(

            offset=0,

            duration=500,

            curve=(
                ft.AnimationCurve.EASE_OUT
            ),
        )


    # ==========================================================
    # BARRA FLOTANTE
    # ==============================================================
    #
    # Esta barra permanece siempre visible.
    #
    # ==============================================================

    ancho_vista_paso = float(getattr(page, "width", None) or 1200)
    pie_compacto = ancho_vista_paso < 650
    pie_intermedio = 650 <= ancho_vista_paso < 1100

    ancho_anterior = 96 if pie_compacto else (150 if pie_intermedio else 180)
    ancho_arriba = 84 if pie_compacto else (110 if pie_intermedio else 150)
    ancho_continuar = 105 if pie_compacto else (150 if pie_intermedio else 190)
    alto_botones_pie = 44 if pie_compacto else (48 if pie_intermedio else 56)

    boton_anterior = crear_boton_burbuja(
        texto="Anterior",
        icono=ft.Icons.ARROW_BACK_ROUNDED,
        accion=lambda e: anterior(),
        ancho=ancho_anterior,
        alto=alto_botones_pie,
        color_texto=GRIS,
        resaltado=True,
        feedback_click_suave=True,
        sin_borde=True,
    )
    boton_arriba = crear_boton_burbuja(
        texto="Arriba" if pie_compacto else "Ir arriba",
        icono=ft.Icons.ARROW_UPWARD_ROUNDED,
        accion=ir_arriba,
        ancho=ancho_arriba,
        alto=alto_botones_pie,
        color_texto=TEXTO,
        feedback_click_suave=True,
        sin_borde=True,
    )
    boton_continuar = crear_boton_burbuja(
        texto="Continuar",
        icono=ft.Icons.ARROW_FORWARD_ROUNDED,
        accion=continuar,
        ancho=ancho_continuar,
        alto=alto_botones_pie,
        color_texto=VERDE,
        resaltado=True,
        feedback_click_suave=True,
        sin_borde=True,
    )

    def animar_expansion_navegacion(boton):
        accion_original = boton.data.get("accion")

        async def accion_con_expansion(e):
            boton.scale = 1.08
            boton.update()
            await asyncio.sleep(0.14)
            boton.scale = 1
            boton.update()
            resultado = accion_original(e) if accion_original else None
            if hasattr(resultado, "__await__"):
                await resultado

        boton.data["accion"] = accion_con_expansion

    for boton_navegacion in (
        boton_anterior,
        boton_arriba,
        boton_continuar,
    ):
        animar_expansion_navegacion(boton_navegacion)

    controles_pie = [boton_anterior]
    if not pie_compacto:
        controles_pie.append(ft.Container(expand=True))
    controles_pie.extend([boton_arriba, boton_continuar])

    barra_flotante = ft.Container(
        margin=ft.Margin(
            left=4 if pie_compacto else 22,
            right=4 if pie_compacto else 22,
            top=6,
            bottom=8 if pie_compacto else 18,
        ),

        padding=ft.Padding(
            left=6 if pie_compacto else 14,
            right=6 if pie_compacto else 14,
            top=6 if pie_compacto else 10,
            bottom=6 if pie_compacto else 10,
        ),


        # ------------------------------------------------------
        # CRISTAL TRANSLÚCIDO
        # ------------------------------------------------------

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
            controls=controles_pie,
            spacing=6 if pie_compacto else 10,
            alignment=(
                ft.MainAxisAlignment.SPACE_BETWEEN
                if pie_compacto
                else ft.MainAxisAlignment.START
            ),
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )


    # ==========================================================
    # VISTA FINAL
    # ==============================================================
    #
    # STACK:
    #
    # 1. Contenido con scroll
    # 2. Barra flotante
    #
    # ==============================================================

    vista_principal = ft.Stack(
        controls=[
            ft.Container(
                content=contenido_scroll,
                expand=True,
                padding=ft.Padding(left=0, top=0, right=0, bottom=0),
                clip_behavior=ft.ClipBehavior.HARD_EDGE,
            ),
            ft.Container(
                content=barra_flotante,
                left=0,
                right=0,
                bottom=0,
            ),
        ],
        fit=ft.StackFit.EXPAND,
        expand=True,
    )


    # ==========================================================
    # DEVOLVER PASO 2
    # ==============================================================

    page.run_task(animar_aura_cabeceras)
    page.run_task(animar_entrada_tarjetas)

    return vista_principal
