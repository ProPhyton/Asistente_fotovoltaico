from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).parent
FONT = Path(r"C:\Windows\Fonts\arial.ttf")


def font(size, bold=False):
    path = Path(r"C:\Windows\Fonts\arialbd.ttf") if bold else FONT
    return ImageFont.truetype(str(path), size)


def text(draw, xy, value, size, fill="#1F2937", bold=False, anchor=None):
    draw.text(xy, value, font=font(size, bold), fill=fill, anchor=anchor)


def figure_costs():
    width, height = 1800, 900
    image = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(image)
    text(d, (90, 55), "Coste anual estimado de la energía", 52, "#172554", True)
    text(d, (92, 128), "Comparación de escenarios · euros por año", 28, "#64748B")

    rows = [
        ("Sin instalación FV", 508.14, "#64748B"),
        ("FV sin batería", 259.62, "#16864A"),
        ("FV con batería simulada", 139.70, "#7C3AED"),
    ]
    x0, plot_w = 590, 950
    plot_top, plot_bottom = 230, 745
    scale = plot_w / 520
    for tick in range(0, 501, 100):
        x = x0 + tick * scale
        d.line((x, plot_top, x, plot_bottom), fill="#E2E8F0", width=2)
        text(d, (x, 760), f"{tick} €", 22, "#64748B", anchor="mt")
    for i, (label, value, color) in enumerate(rows):
        y = 275 + i * 165
        text(d, (95, y + 17), label, 31, "#334155", True)
        d.rounded_rectangle((x0, y, x0 + plot_w, y + 70), radius=18, fill="#F1F5F9")
        bar_w = value * scale
        d.rounded_rectangle((x0, y, x0 + bar_w, y + 70), radius=18, fill=color)
        text(d, (x0 + bar_w + 22, y + 17), f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", "."), 29, color, True)
    d.rounded_rectangle((90, 830, 1710, 878), radius=18, fill="#F8FAFC")
    text(d, (115, 840), "La compensación de excedentes está incluida en los escenarios FV; no se incluyen costes fijos ni IVA.", 22, "#475569")
    image.save(OUT / "figura_5_5_coste_energia.png", dpi=(300, 300))


def figure_investment_payback():
    width, height = 1800, 980
    image = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(image)
    text(d, (90, 50), "Inversión y retorno simple", 52, "#172554", True)
    text(d, (92, 122), "La batería se valora como una inversión adicional a la instalación FV", 27, "#64748B")

    panel_top, panel_bottom = 205, 790
    d.rounded_rectangle((70, panel_top, 865, panel_bottom), radius=28, fill="#F8FAFC", outline="#CBD5E1", width=2)
    d.rounded_rectangle((935, panel_top, 1730, panel_bottom), radius=28, fill="#F8FAFC", outline="#CBD5E1", width=2)
    text(d, (112, 235), "Inversión estimada", 32, "#334155", True)
    text(d, (978, 235), "Retorno simple", 32, "#334155", True)

    colors = ["#16864A", "#7C3AED"]
    labels = ["Instalación FV sin batería", "Batería como inversión adicional"]
    investments = [2980.70, 4109.27]
    paybacks = [11.99, 34.27]

    # Left panel: investment bars, scaled to 4,500 euros.
    lx0, lwidth = 350, 430
    for tick, label in [(0, "0 €"), (1500, "1,5 k€"), (3000, "3 k€"), (4500, "4,5 k€")]:
        x = lx0 + tick / 4500 * lwidth
        d.line((x, 315, x, 690), fill="#E2E8F0", width=2)
        text(d, (x, 710), label, 19, "#64748B", anchor="mt")
    for i, (label, value, color) in enumerate(zip(labels, investments, colors)):
        y = 375 + i * 165
        text(d, (112, y - 12), label, 21, "#334155", True)
        bar_w = value / 4500 * lwidth
        d.rounded_rectangle((lx0, y + 25, lx0 + lwidth, y + 80), radius=14, fill="#E2E8F0")
        d.rounded_rectangle((lx0, y + 25, lx0 + bar_w, y + 80), radius=14, fill=color)
        text(d, (lx0 + bar_w + 10, y + 34), f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", "."), 20, color, True)

    # Right panel: simple payback bars, with the program's eight-year criterion.
    rx0, rwidth = 1190, 400
    for tick in range(0, 41, 8):
        x = rx0 + tick / 40 * rwidth
        d.line((x, 315, x, 690), fill="#E2E8F0", width=2)
        text(d, (x, 710), f"{tick} años", 19, "#64748B", anchor="mt")
    threshold_x = rx0 + 8 / 40 * rwidth
    for y in range(315, 691, 17):
        d.line((threshold_x, y, threshold_x, min(y + 9, 690)), fill="#DC2626", width=3)
    text(d, (threshold_x + 8, 315), "Criterio: 8 años", 17, "#B91C1C", True)
    for i, (label, value, color) in enumerate(zip(labels, paybacks, colors)):
        y = 375 + i * 165
        bar_w = value / 40 * rwidth
        d.rounded_rectangle((rx0, y + 25, rx0 + rwidth, y + 80), radius=14, fill="#E2E8F0")
        d.rounded_rectangle((rx0, y + 25, rx0 + bar_w, y + 80), radius=14, fill=color)
        text(d, (rx0 + bar_w + 10, y + 34), f"{value:.2f} años".replace(".", ","), 20, color, True)

    text(d, (100, 850), "La batería requiere 4.109,27 € adicionales y su retorno estimado supera el criterio de 8 años.", 23, "#475569")
    image.save(OUT / "figura_5_6_inversion_retorno.png", dpi=(300, 300))


if __name__ == "__main__":
    figure_costs()
    figure_investment_payback()
    print("Figuras creadas en", OUT)
