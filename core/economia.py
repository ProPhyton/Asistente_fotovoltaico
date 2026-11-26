# VALORACIÓN ECONÓMICA DE LOS FLUJOS ENERGÉTICOS
# Convierte las compras y los excedentes horarios en euros mediante la tarifa seleccionada.
# La compensación y la Wallet se liquidan por meses; el ahorro anual se compara con la inversión.
# El resultado depende de las condiciones de tarifa incluidas en el modelo.

"""
Modelo económico mensual.

Los precios y costes deben estar en la misma base fiscal.

No reproduce una factura fiscal completa ni una venta al mercado.
El saldo pendiente del monedero no cuenta como ahorro realizado.
"""

from datetime import datetime, timedelta
from math import isfinite


def generar_resumen_pdf(datos):
    """Genera un resumen PDF de dos páginas para el usuario."""
    from core.informe_breve import generar_resumen_pdf as generar_informe_breve

    return generar_informe_breve(datos)


P1 = "P1"
P2 = "P2"
P3 = "P3"


def _positivo(valor, nombre):
    valor = float(valor)

    if not isfinite(valor) or valor < 0:
        raise ValueError(
            f"{nombre} debe ser finito y no negativo."
        )

    return valor


# Asigna el periodo de energía según el calendario horario utilizado por el modelo.
def obtener_periodo(fecha_hora):
    """
    Determina el periodo horario de energía 2.0TD.

    Incluye fines de semana, festivos nacionales de fecha fija
    y el 6 de enero.

    Otros días aplicables pueden indicarse en tarifa['festivos'].
    """
    festivos = {
        (1, 1),
        (1, 6),
        (5, 1),
        (8, 15),
        (10, 12),
        (11, 1),
        (12, 6),
        (12, 8),
        (12, 25),
    }

    if (
        fecha_hora.weekday() >= 5
        or fecha_hora.hour < 8
        or (
            fecha_hora.month,
            fecha_hora.day,
        ) in festivos
    ):
        return P3

    if (
        10 <= fecha_hora.hour < 14
        or 18 <= fecha_hora.hour < 22
    ):
        return P1

    return P2


def crear_calendario(numero_horas, anio=2026):
    fecha = datetime(anio, 1, 1)
    fechas = []

    while len(fechas) < numero_horas:
        if (
            numero_horas != 8760
            or (fecha.month, fecha.day) != (2, 29)
        ):
            fechas.append(fecha)

        fecha += timedelta(hours=1)

    return fechas


def _periodo(fecha, tarifa):
    if fecha.strftime("%Y-%m-%d") in tarifa.get(
        "festivos",
        [],
    ):
        return P3

    return obtener_periodo(fecha)


def obtener_precio_compra(fecha_hora, tarifa):
    periodo = _periodo(
        fecha_hora,
        tarifa,
    ).lower()

    clave = f"precio_{periodo}_eur_kwh"

    return _positivo(
        tarifa[clave],
        "Precio",
    )


# Valora cada compra horaria: energía tomada de red (kWh) × precio de su periodo (€/kWh).
def calcular_compra_red(
    perfil_red,
    tarifa,
    anio=2026,
):
    energia = dict.fromkeys(
        (P1, P2, P3),
        0.0,
    )

    costes = dict.fromkeys(
        (P1, P2, P3),
        0.0,
    )

    fechas = crear_calendario(
        len(perfil_red),
        anio,
    )

    for valor, fecha in zip(perfil_red, fechas):
        valor = _positivo(
            valor,
            "Consumo horario",
        )

        periodo = _periodo(
            fecha,
            tarifa,
        )

        precio = obtener_precio_compra(
            fecha,
            tarifa,
        )

        energia[periodo] += valor
        costes[periodo] += valor * precio

    return {
        "energia_total_kwh": sum(energia.values()),
        "coste_compra_eur": sum(costes.values()),

        **{
            f"energia_{periodo.lower()}_kwh": energia[periodo]
            for periodo in energia
        },

        **{
            f"coste_{periodo.lower()}_eur": costes[periodo]
            for periodo in costes
        },
    }


# Valora la energía vertida y limita la compensación al coste de compra de ese periodo.
# El importe restante se trata como saldo Wallet solo cuando la tarifa/modelo lo permite.
def calcular_excedentes(
    perfil_excedentes,
    coste_compra_eur,
    tarifa,
    considerar_wallet=True,
):
    """
    Liquida un único periodo de facturación de máximo un mes.
    """
    energia = sum(
        _positivo(valor, "Excedente")
        for valor in perfil_excedentes
    )

    precio = _positivo(
        tarifa["precio_excedente_eur_kwh"],
        "Precio excedente",
    )

    valor = energia * precio

    compensacion = min(
        valor,
        coste_compra_eur,
    )

    restante = max(
        valor - compensacion,
        0.0,
    )

    wallet = 0.0

    if (
        considerar_wallet
        and tarifa.get("solar_wallet", False)
    ):
        wallet = restante

    return {
        "excedentes_kwh": energia,
        "valor_excedentes_eur": valor,
        "compensacion_factura_eur": compensacion,
        "saldo_wallet_eur": wallet,
        "coste_energia_neto_eur": (
            coste_compra_eur - compensacion
        ),
        "excedente_sin_compensar_eur": (
            restante - wallet
        ),
    }


# Agrupa los flujos horarios por mes para aplicar compensación y gestionar saldo, uso y límites de Wallet.
def calcular_escenario(
    nombre,
    perfil_red,
    perfil_excedentes,
    tarifa,
    inversion_eur,
    anio=2026,
    considerar_wallet=True,
):
    if len(perfil_red) != len(perfil_excedentes):
        raise ValueError(
            "Consumo y excedentes deben tener "
            "la misma longitud."
        )

    compra = calcular_compra_red(
        perfil_red,
        tarifa,
        anio,
    )

    fechas = crear_calendario(
        len(perfil_red),
        anio,
    )

    meses = {}

    for red, excedente, fecha in zip(
        perfil_red,
        perfil_excedentes,
        fechas,
    ):
        registro = meses.setdefault(
            (fecha.year, fecha.month),
            {
                "compra": 0.0,
                "excedentes": [],
            },
        )

        precio = obtener_precio_compra(
            fecha,
            tarifa,
        )

        registro["compra"] += (
            _positivo(red, "Consumo")
            * precio
        )

        registro["excedentes"].append(
            excedente
        )

    fijo = _positivo(
        tarifa.get("costes_fijos_eur_mes", 0.0),
        "Costes fijos",
    )

    saldo = 0.0
    generado = 0.0
    usado = 0.0
    compensacion = 0.0
    neto = 0.0

    mensual = []

    for (year, mes), registro in sorted(
        meses.items()
    ):
        resultado = calcular_excedentes(
            registro["excedentes"],
            registro["compra"],
            tarifa,
            considerar_wallet,
        )

        nuevo_saldo = resultado["saldo_wallet_eur"]
        saldo += nuevo_saldo

        factura = (
            resultado["coste_energia_neto_eur"]
            + fijo
        )

        uso = min(
            saldo,
            factura,
        )

        saldo -= uso

        # La generación de este mes cubre primero su factura.
        # El saldo anterior cubre después lo que falte.
        nuevo_usado = min(
            nuevo_saldo,
            uso,
        )

        nuevo_pendiente = max(
            nuevo_saldo - nuevo_usado,
            0.0,
        )

        limite = tarifa.get(
            "limite_wallet_kwh_mes"
        )

        descartado = 0.0

        if limite is not None:
            limite_eur = (
                _positivo(limite, "Límite Wallet")
                * tarifa["precio_excedente_eur_kwh"]
            )

            descartado = max(
                nuevo_pendiente - limite_eur,
                0.0,
            )

            saldo -= descartado

        resultado["saldo_wallet_eur"] = (
            nuevo_saldo - descartado
        )

        resultado["excedente_sin_compensar_eur"] += (
            descartado
        )

        generado += resultado["saldo_wallet_eur"]
        usado += uso

        compensacion += (
            resultado["compensacion_factura_eur"]
        )

        neto += resultado["coste_energia_neto_eur"]

        mensual.append({
            "anio": year,
            "mes": mes,
            **resultado,
            "coste_compra_eur": registro["compra"],
            "wallet_usado_eur": uso,
            "wallet_acumulado_eur": saldo,
            "coste_factura_modelada_eur": (
                factura - uso
            ),
        })

    return {
        "nombre": nombre,

        "inversion_eur": _positivo(
            inversion_eur,
            "Inversión",
        ),

        "energia_red_kwh": (
            compra["energia_total_kwh"]
        ),

        **{
            clave: compra[clave]
            for clave in (
                "energia_p1_kwh",
                "energia_p2_kwh",
                "energia_p3_kwh",
                "coste_p1_eur",
                "coste_p2_eur",
                "coste_p3_eur",
                "coste_compra_eur",
            )
        },

        "excedentes_kwh": sum(
            registro["excedentes_kwh"]
            for registro in mensual
        ),

        "valor_excedentes_eur": sum(
            registro["valor_excedentes_eur"]
            for registro in mensual
        ),

        "compensacion_factura_eur": compensacion,
        "saldo_wallet_eur": generado,
        "wallet_usado_eur": usado,
        "wallet_acumulado_eur": saldo,
        "coste_energia_neto_eur": neto,

        "coste_factura_modelada_eur": (
            neto
            + fijo * len(meses)
            - usado
        ),

        "mensual": mensual,
    }


# Ahorro = factura modelada de referencia − factura modelada del escenario.
# Si ahorro e inversión son positivos, el retorno simple es inversión / ahorro anual; no es un VAN.
def completar_rentabilidad(
    escenario,
    escenario_base,
    considerar_wallet=True,
):
    ahorro = (
        escenario_base["coste_factura_modelada_eur"]
        - escenario["coste_factura_modelada_eur"]
    )

    inversion = escenario["inversion_eur"]

    if ahorro > 0 and inversion > 0:
        amortizacion = inversion / ahorro
    else:
        amortizacion = None

    escenario.update(
        ahorro_factura_eur=ahorro,
        beneficio_anual_eur=ahorro,
        amortizacion_anios=amortizacion,
    )

    return escenario


def _indicadores(escenario, balance):
    produccion = balance["produccion_total_kwh"]
    consumo = balance["consumo_total_kwh"]
    directo = balance["autoconsumo_directo_kwh"]

    bateria = balance.get(
        "energia_desde_bateria_kwh",
        0.0,
    )

    energia_local = directo + bateria

    if consumo:
        autosuficiencia = (
            energia_local / consumo * 100
        )
    else:
        autosuficiencia = 0.0

    if produccion:
        aprovechamiento = (
            energia_local / produccion * 100
        )
    else:
        aprovechamiento = 0.0

    escenario.update(
        produccion_anual_kwh=produccion,
        autoconsumo_directo_kwh=directo,
        energia_desde_bateria_kwh=bateria,
        autosuficiencia_pct=autosuficiencia,
        aprovechamiento_util_fv_pct=aprovechamiento,
        cobertura_sin_sol_pct=balance.get(
            "cobertura_sin_sol_pct",
            0.0,
        ),
    )

    return escenario


# Reúne los escenarios calculados con una misma tarifa y completa sus indicadores para compararlos.
def analizar_economia(
    perfil_consumo,
    balance_sin_bateria,
    candidatos_baterias,
    tarifa,
    coste_fv_eur,
    costes_baterias,
    anio=2026,
    considerar_wallet=True,
    alternativas_fv=None,
    costes_alternativas=None,
):
    if len(perfil_consumo) not in (8760, 8784):
        raise ValueError(
            "El análisis anual requiere un año "
            "completo de consumo horario."
        )

    if (
        len(balance_sin_bateria["compra_red_horaria"])
        != len(perfil_consumo)
    ):
        raise ValueError(
            "El balance y el consumo corresponden "
            "a periodos distintos."
        )

    base = calcular_escenario(
        "Sin instalación FV",
        perfil_consumo,
        [0.0] * len(perfil_consumo),
        tarifa,
        0.0,
        anio,
        False,
    )

    base.update(
        ahorro_factura_eur=0.0,
        beneficio_anual_eur=0.0,
        amortizacion_anios=None,
        produccion_anual_kwh=0.0,
        autoconsumo_directo_kwh=0.0,
        energia_desde_bateria_kwh=0.0,
        autosuficiencia_pct=0.0,
        aprovechamiento_util_fv_pct=0.0,
        cobertura_sin_sol_pct=0.0,
    )

    def escenario_fv(
        nombre,
        balance,
        inversion,
        compensar=True,
    ):
        condiciones = dict(tarifa)

        if not compensar:
            condiciones.update(
                precio_excedente_eur_kwh=0.0,
                solar_wallet=False,
            )

        excedentes = balance.get(
            "excedentes_horarios",
            balance.get(
                "excedentes_red_horarios"
            ),
        )

        resultado = calcular_escenario(
            nombre,
            balance["compra_red_horaria"],
            excedentes,
            condiciones,
            inversion,
            anio,
            considerar_wallet and compensar,
        )

        completar_rentabilidad(
            resultado,
            base,
        )

        return _indicadores(
            resultado,
            balance,
        )

    sin_compensacion = escenario_fv(
        "FV sin retribución de excedentes",
        balance_sin_bateria,
        coste_fv_eur,
        False,
    )

    fv = escenario_fv(
        "FV + compensación",
        balance_sin_bateria,
        coste_fv_eur,
    )

    baterias = []

    for bateria in candidatos_baterias:
        coste = _positivo(
            costes_baterias[bateria["id"]],
            "Coste batería",
        )

        escenario = escenario_fv(
            "FV + " + bateria["modelo"],
            bateria,
            coste_fv_eur + coste,
        )

        extra = (
            escenario["beneficio_anual_eur"]
            - fv["beneficio_anual_eur"]
        )

        if extra > 0 and coste > 0:
            amortizacion_bateria = coste / extra
        else:
            amortizacion_bateria = None

        escenario.update(
            id_bateria=bateria["id"],
            modelo_bateria=bateria["modelo"],

            capacidad_bateria_kwh=(
                bateria["capacidad_util_kwh"]
            ),

            coste_bateria_eur=coste,
            beneficio_extra_bateria_eur=extra,

            amortizacion_bateria_anios=(
                amortizacion_bateria
            ),
        )

        baterias.append(escenario)

    alternativas = []

    for alternativa in alternativas_fv or []:
        coste = (
            costes_alternativas or {}
        ).get(alternativa["id"])

        if coste is None:
            continue

        for compensar in (False, True):
            sufijo = (
                " + compensación"
                if compensar
                else " sin retribución"
            )

            nombre = (
                alternativa["nombre"]
                + sufijo
            )

            escenario = escenario_fv(
                nombre,
                alternativa["balance"],
                coste,
                compensar,
            )

            escenario.update(
                numero_paneles=(
                    alternativa["numero_paneles"]
                ),
                potencia_kwp=(
                    alternativa["potencia_kwp"]
                ),
            )

            alternativas.append(escenario)

    return {
        "sin_fv": base,
        "fv_sin_compensacion": sin_compensacion,
        "fv_sin_bateria": fv,
        "fv_con_baterias": baterias,
        "alternativas_fv": alternativas,
        "tarifa": tarifa,
        "considerar_wallet": considerar_wallet,
    }
