# RESUMEN FINAL PARA EL USUARIO
# Prepara el PDF con la selección de equipos, la tarifa y los costes del proyecto.
# Presenta resultados ya calculados; no sustituye a los motores de dimensionado o simulación.

"""Informe PDF breve para la decisión sobre la instalación fotovoltaica."""

from datetime import datetime
from html import escape
from io import BytesIO


def generar_resumen_pdf(datos):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
    )

    economico = datos.get("balance_economico") or {}
    resultado = economico.get("resultado")
    if not resultado:
        raise ValueError("Primero completa el balance económico.")

    ubicacion = datos.get("ubicacion") or {}
    consumo = datos.get("consumo") or {}
    dimensionado = datos.get("dimensionado") or {}
    bateria = datos.get("bateria") or {}
    modulo = dimensionado.get("modulo") or {}
    recomendada = bateria.get("recomendada") or {}
    comparada = economico.get("bateria_comparada") or {}
    sin_bateria = resultado.get("fv_sin_bateria") or {}
    alternativas = resultado.get("fv_con_baterias") or []
    con_bateria = next(
        (caso for caso in alternativas if caso.get("modelo_bateria") == comparada.get("modelo")),
        alternativas[0] if comparada and alternativas else None,
    )
    if economico.get("modo_coste") != "con":
        con_bateria = None

    inversor = {}
    for clave in ("inversor", "inversor_seleccionado", "seleccion_inversor", "resultado_inversor"):
        candidato = dimensionado.get(clave)
        while isinstance(candidato, dict):
            if candidato.get("modelo"):
                inversor = candidato
                break
            candidato = candidato.get("inversor") or candidato.get("seleccion")
        if inversor:
            break

    def cifra(valor, unidad="", decimales=0):
        try:
            numero = f"{float(valor):,.{decimales}f}"
        except (TypeError, ValueError):
            return "No disponible"
        numero = numero.replace(",", "X").replace(".", ",").replace("X", ".")
        return f"{numero} {unidad}".strip()

    def nombre(equipo):
        return " ".join(str(equipo.get(clave) or "").strip() for clave in ("fabricante", "modelo")).strip() or "No disponible"

    estilos = getSampleStyleSheet()
    estilos.add(ParagraphStyle(
        name="TituloBreve", fontName="Helvetica-Bold", fontSize=22, leading=27,
        textColor=colors.HexColor("#14532D"), spaceAfter=8,
    ))
    estilos.add(ParagraphStyle(
        name="SubtituloBreve", fontName="Helvetica", fontSize=10, leading=15,
        textColor=colors.HexColor("#475569"), spaceAfter=15,
    ))
    estilos.add(ParagraphStyle(
        name="SeccionBreve", fontName="Helvetica-Bold", fontSize=13, leading=17,
        textColor=colors.HexColor("#17324D"), spaceBefore=12, spaceAfter=8,
    ))
    estilos.add(ParagraphStyle(
        name="EtiquetaBreve", fontName="Helvetica", fontSize=9, leading=13,
        textColor=colors.HexColor("#64748B"), spaceAfter=2,
    ))
    estilos.add(ParagraphStyle(
        name="ValorBreve", fontName="Helvetica-Bold", fontSize=11, leading=16,
        textColor=colors.HexColor("#172B4D"),
    ))
    estilos.add(ParagraphStyle(
        name="NotaBreve", fontName="Helvetica", fontSize=9, leading=14,
        textColor=colors.HexColor("#475569"), spaceAfter=6,
    ))

    def parrafo(valor, estilo="NotaBreve"):
        return Paragraph(escape(str(valor)), estilos[estilo])

    def tarjeta(etiqueta, valor, fondo="#F2F7FB"):
        contenido = [parrafo(etiqueta, "EtiquetaBreve"), parrafo(valor, "ValorBreve")]
        caja = Table([[contenido]], colWidths=[170 * mm])
        caja.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(fondo)),
            ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        return KeepTogether([caja, Spacer(1, 3 * mm)])

    perfil_info = bateria.get("perfil_consumo_info") or {}
    if isinstance(perfil_info, dict):
        # El informe breve muestra el hábito, no toda la explicación técnica
        # de procedencia de la serie; la fuente se resume al final.
        nombres_perfil = {'diurno': 'Más consumo durante el día',
            'nocturno': 'Más consumo al volver del trabajo', 'turnos': 'Por turnos',
            'teletrabajo': 'Teletrabajo en casa', 'csv': 'Mi perfil CSV'}
        perfil = nombres_perfil.get(perfil_info.get('tipo_perfil') or bateria.get('tipo_perfil'))
        if not perfil:
            perfil = 'Mi perfil CSV' if perfil_info.get('origen') == 'CSV_REAL' else 'Perfil de referencia estimado'
    else:
        perfil = str(perfil_info)
    perfil = perfil or consumo.get("origen_dato") or "Perfil no indicado"
    modelo_panel = nombre(modulo)
    cantidad = dimensionado.get("numero_paneles")
    paneles = f"{cantidad} paneles {modelo_panel}" if cantidad else modelo_panel
    tarifa = resultado.get("tarifa") or economico.get("tarifa") or {}
    desglose = economico.get("desglose_costes_fv") or {}
    coste_equipos = sum(float(desglose.get(clave) or 0) for clave in ("paneles", "inversor"))
    coste_resto = sum(float(valor or 0) for clave, valor in desglose.items() if clave not in ("paneles", "inversor"))

    def precio_tarifa(clave):
        return cifra(tarifa.get(clave), "€/kWh", 3)

    fuente_tarifa = tarifa.get("fuente") or "https://octopusenergy.es/precios/tarifa-solar"
    enlace_tarifa = Paragraph(
        '<link href="' + escape(str(fuente_tarifa), quote=True)
        + '"><font color="#2563EB"><u>Consultar tarifa oficial de Octopus Solar</u></font></link>',
        estilos["NotaBreve"],
    )

    contenido = [
        parrafo("Tu proyecto fotovoltaico", "TituloBreve"),
        parrafo("Resumen de las decisiones tomadas en el asistente · " + datetime.now().strftime("%d/%m/%Y"), "SubtituloBreve"),
        parrafo("Instalación elegida", "SeccionBreve"),
        tarjeta("Vivienda", ubicacion.get("direccion") or "Ubicación seleccionada en el mapa"),
        tarjeta("Paneles fotovoltaicos", paneles),
        tarjeta("Inversor", nombre(inversor)),
        parrafo("Consumo y batería", "SeccionBreve"),
        tarjeta(
            ("Consumo estimado · hogar de " + str(consumo['estimacion_hogar']['configuracion']['personas'])
             + (" o más personas" if consumo['estimacion_hogar']['configuracion']['personas'] == 5
                else " persona" if consumo['estimacion_hogar']['configuracion']['personas'] == 1 else " personas")
             if consumo.get('origen_dato') == 'estimado' and consumo.get('estimacion_hogar') else "Consumo anual indicado"),
            cifra(consumo.get("consumo_anual_kwh"), "kWh/año")),
        tarjeta("Perfil utilizado", perfil),
        tarjeta(
            "Resultado del análisis de batería",
            (f"Elección del usuario: {nombre(bateria.get('seleccionada') or {})}. "
             "Se incluye su coste y su aporte energético en la instalación.")
            if bateria.get("seleccionada") else
            (f"Se propone {nombre(recomendada)}; no se ha seleccionado." if recomendada else
             "Se continúa sin batería por elección del usuario o a falta de selección."),
            "#ECFDF5" if recomendada else "#FFF7ED",
        ),
        parrafo(
            "Consumo orientativo: base del IDAE por ocupantes y ajuste supuesto de climatización; no es una lectura de factura."
            if consumo.get('origen_dato') == 'estimado' else
            "El perfil representa cuándo se consume electricidad. La producción solar depende de la ubicación y del dimensionado de los paneles."),
        parrafo("Tarifa de referencia: Octopus Solar", "SeccionBreve"),
        tarjeta(
            "Compra de electricidad",
            "P1: " + precio_tarifa("precio_p1_eur_kwh")
            + "  ·  P2: " + precio_tarifa("precio_p2_eur_kwh")
            + "  ·  P3: " + precio_tarifa("precio_p3_eur_kwh"),
        ),
        tarjeta("Compensación de excedentes", precio_tarifa("precio_excedente_eur_kwh")),
        parrafo(
            "La energía vertida compensa el coste de la energía comprada según las condiciones del contrato. "
            + ("El saldo restante puede pasar a Solar Wallet si corresponde. " if tarifa.get("solar_wallet") else "")
            + "Precios de referencia sin impuestos"
            + (" (" + str(tarifa.get("fecha_referencia")) + ")" if tarifa.get("fecha_referencia") else "")
            + "; revisa la tarifa vigente antes de contratar."
        ),
        enlace_tarifa,
        PageBreak(),
        parrafo("Coste y decisión", "TituloBreve"),
        parrafo("Importes orientativos de los equipos seleccionados y ahorro estimado.", "SubtituloBreve"),
        parrafo("Coste de la instalación", "SeccionBreve"),
    ]

    if desglose:
        contenido.extend([
            tarjeta("Paneles e inversor", cifra(coste_equipos, "€", 2)),
            tarjeta("Estructura, montaje y otros costes FV", cifra(coste_resto, "€", 2)),
        ])
    contenido.append(tarjeta("Total sin batería", cifra(sin_bateria.get("inversion_eur"), "€", 2)))
    if con_bateria:
        coste_bateria = con_bateria.get("coste_bateria_eur")
        if coste_bateria is None:
            try:
                coste_bateria = float(con_bateria.get("inversion_eur")) - float(sin_bateria.get("inversion_eur"))
            except (TypeError, ValueError):
                coste_bateria = None
        contenido.extend([
            tarjeta("Batería: " + str(comparada.get("modelo") or con_bateria.get("modelo_bateria") or "equipo seleccionado"), cifra(coste_bateria, "€", 2)),
            tarjeta("Total con batería", cifra(con_bateria.get("inversion_eur"), "€", 2), "#ECFDF5"),
        ])

    contenido.append(parrafo("Ahorro y retorno estimados", "SeccionBreve"))
    retorno_fv = sin_bateria.get("amortizacion_anios")
    contenido.append(tarjeta(
        "Sin batería",
        cifra(sin_bateria.get("beneficio_anual_eur"), "€/año", 2)
        + " de ahorro · retorno "
        + (cifra(retorno_fv, "años", 1) if retorno_fv is not None else "no estimable"),
    ))
    if con_bateria:
        contenido.append(tarjeta(
            "Con batería",
            cifra(con_bateria.get("beneficio_anual_eur"), "€/año", 2)
            + " de ahorro · retorno "
            + (cifra(con_bateria.get("amortizacion_anios"), "años", 1)
               if con_bateria.get("amortizacion_anios") is not None else "no estimable"),
        ))
    else:
        contenido.append(parrafo("Este balance se ha preparado sin batería."))

    contenido.extend([
        parrafo("Cómo interpretar este resultado", "SeccionBreve"),
        parrafo("El ahorro compara el consumo actual con la instalación solar propuesta. La batería se valora por el ahorro adicional que aporta frente a usar los paneles sin almacenamiento."),
        parrafo("Los importes son orientativos, sin IVA ni financiación; confirma precios y condiciones con un presupuesto y tu contrato."),
        parrafo("Fuentes: estimación solar PVGIS; " + (
            "perfil orientativo Barcelona–Datadis (2019–2022), reparto horario estimado desde franjas de seis horas"
            if isinstance(perfil_info, dict) and perfil_info.get('origen') == 'BARCELONA_DATADIS_ESTIMADO'
            else "perfil de referencia o CSV indicado en el apartado Perfil utilizado"
        ) + "; tarifa de referencia Octopus Solar."),
    ])

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(20 * mm, 10 * mm, "Asistente de autoconsumo fotovoltaico")
        canvas.drawRightString(190 * mm, 10 * mm, f"Página {doc.page} de 2")
        canvas.restoreState()

    memoria = BytesIO()
    documento = SimpleDocTemplate(
        memoria, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=20 * mm,
        title="Resumen de la instalación fotovoltaica",
        author="Asistente fotovoltaico",
    )
    documento.build(contenido, onFirstPage=pie, onLaterPages=pie)
    return memoria.getvalue()
