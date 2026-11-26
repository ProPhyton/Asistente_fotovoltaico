# NOMBRES Y REPARTO DE PARTIDAS
# Define las claves comunes del presupuesto para que interfaz, cálculo e informe usen los mismos conceptos.

"""Partidas del presupuesto, expresadas como importes totales en euros."""

PARTIDAS_FV = {
    "paneles": "Paneles fotovoltaicos",
    "inversor": "Inversor",
    "estructura": "Estructura y fijaciones",
    "electricidad": "Cableado y protecciones eléctricas",
    "montaje": "Mano de obra y montaje",
    "legalizacion": "Proyecto, permisos y legalización",
    "otros": "Otros gastos e impuestos no incluidos",
}


def estimar_partidas(total):
    """Reparto de ejemplo, no precios de catálogo ni oferta comercial."""
    pesos = [0.35, 0.20, 0.10, 0.10, 0.15, 0.05]
    valores = [round(total * peso, 2) for peso in pesos]
    valores.append(round(total - sum(valores), 2))
    return dict(zip(PARTIDAS_FV, valores))
