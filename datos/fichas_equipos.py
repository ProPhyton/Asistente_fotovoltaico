# ENLACES DE LOS EQUIPOS
# Relaciona los modelos seleccionados con sus páginas o fichas de fabricante.

"""Fichas oficiales de los modelos incluidos en el catálogo del proyecto."""

import re


FICHAS_MODULOS = {
    "CS3K-300P": (
        "https://www.canadiansolar.com/wp-content/uploads/2020/05/"
        "Canadian_Solar-Datasheet-KuPower_CS3K-P_EN.pdf"
    ),
    "CS1U-400MS": (
        "https://www.canadiansolar.com/wp-content/uploads/2019/12/"
        "Canadian_Solar-Datasheet-HiDM_CS1U-MS_EN.pdf"
    ),
    "CS3Y-500MS": (
        "https://static.csisolar.com/wp-content/uploads/2020/06/18133454/"
        "Canadian_Solar-Datasheet-HiKu5_CS3Y-MS_EN.pdf"
    ),
    "CS6W-600T": (
        "https://static.csisolar.com/wp-content/uploads/sites/2/2024/04/03140938/"
        "CS-Datasheet-TOPHiKu6-TOPCon_CS6W-T_v1.9_AU.pdf"
    ),
}

FICHA_HUAWEI_MAP0 = "https://solar.huawei.com/en/products/SUN2000-5-12K-MAP0/specs/"
FICHAS_FRONIUS = (
    "https://www.fronius.com/en-gb/uk/solar-energy/installers-partners/"
    "technical-data/all-products/inverters/fronius-symo-gen24-plus/"
)


def ficha_modulo(modulo):
    """Devuelve la ficha de la variante exacta seleccionada, si se conoce."""
    modelo = str((modulo or {}).get("modelo") or "").upper()
    return FICHAS_MODULOS.get(modelo)


def ficha_inversor(inversor):
    """Devuelve la ficha del modelo de inversor elegido, si existe."""
    modelo = str((inversor or {}).get("modelo") or "").strip()
    if re.fullmatch(r"SUN2000-(5|6|8|10|12)K-MAP0", modelo, re.IGNORECASE):
        return FICHA_HUAWEI_MAP0
    fronius = re.fullmatch(
        r"Symo GEN24 Plus (3|4|5|6|8|10)\.0", modelo, re.IGNORECASE
    )
    if fronius:
        return FICHAS_FRONIUS + f"fronius-symo-gen24-{fronius.group(1)}-0-plus"
    return None
