from pathlib import Path
import shutil

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "output" / "informe_sin_bateria_tejado_actualizado" / "Caso_sin_bateria_tejado_actualizado.docx"
OUTDIR = ROOT / "output" / "informe_sin_bateria_economia_figuras"
OUTPUT = OUTDIR / "Caso_sin_bateria_balance_economico_con_figuras.docx"
FIG1 = Path(__file__).parent / "figura_5_5_coste_energia.png"
FIG2 = Path(__file__).parent / "figura_5_6_inversion_retorno.png"


def insert_after(paragraph, text=None, style=None):
    element = OxmlElement("w:p")
    paragraph._p.addnext(element)
    new_paragraph = Paragraph(element, paragraph._parent)
    if style:
        new_paragraph.style = style
    if text:
        new_paragraph.add_run(text)
    return new_paragraph


def add_figure_after(paragraph, image_path, caption, alt_text):
    picture_paragraph = insert_after(paragraph)
    picture_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    picture_paragraph.paragraph_format.keep_together = True
    picture_paragraph.paragraph_format.keep_with_next = True
    run = picture_paragraph.add_run()
    shape = run.add_picture(str(image_path), width=Inches(6.0))
    shape._inline.docPr.set("descr", alt_text)

    caption_paragraph = insert_after(picture_paragraph, caption, "Caption")
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption_paragraph.paragraph_format.keep_together = True
    caption_paragraph.paragraph_format.keep_with_next = True

    source_paragraph = insert_after(
        caption_paragraph,
        "Fuente: elaboración propia a partir de los resultados del programa.",
        "Normal",
    )
    source_paragraph.paragraph_format.keep_together = True
    source_paragraph.paragraph_format.space_after = Pt(8)
    for run in source_paragraph.runs:
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(89, 89, 89)
    return source_paragraph


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    if not FIG1.is_file() or not FIG2.is_file():
        raise FileNotFoundError("Faltan las figuras generadas")

    OUTDIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE, OUTPUT)
    document = Document(OUTPUT)

    cost_paragraph = next(
        (p for p in document.paragraphs if p.text.startswith("Con este cálculo, el coste anual estimado")),
        None,
    )
    payback_paragraph = next(
        (p for p in document.paragraphs if p.text.startswith("El coste final de energía con fotovoltaica")),
        None,
    )
    if cost_paragraph is None or payback_paragraph is None:
        raise RuntimeError("No se localizaron los párrafos del balance económico")

    if "figura 5.5" not in cost_paragraph.text.lower():
        cost_paragraph.add_run(" La figura 5.5 compara el coste energético anual estimado en los tres escenarios.")
    if "figura 5.6" not in payback_paragraph.text.lower():
        payback_paragraph.add_run(" La figura 5.6 resume la inversión y el retorno simple de la instalación y de la batería evaluada como inversión adicional.")

    add_figure_after(
        cost_paragraph,
        FIG1,
        "Figura 5.5. Comparación del coste anual estimado de la energía en los escenarios sin FV, con FV sin batería y con batería simulada.",
        "Gráfico de barras con el coste anual estimado: 508,14 euros sin instalación fotovoltaica, 259,62 euros con FV sin batería y 139,70 euros con batería simulada.",
    )
    add_figure_after(
        payback_paragraph,
        FIG2,
        "Figura 5.6. Inversión estimada y retorno simple de la instalación fotovoltaica y de la batería como inversión adicional.",
        "Gráfico comparativo: instalación fotovoltaica, inversión 2.980,70 euros y retorno 11,99 años; batería adicional, inversión 4.109,27 euros y retorno 34,27 años. Se indica el criterio de ocho años del programa.",
    )

    document.save(OUTPUT)
    print(f"Documento generado: {OUTPUT}")
    print(f"Párrafos: {len(document.paragraphs)}; imágenes en el apartado 5.7: 2")


if __name__ == "__main__":
    main()
