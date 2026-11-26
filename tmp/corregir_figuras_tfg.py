from io import BytesIO
from pathlib import Path
import json
import sys

from PIL import Image
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'output/informe_sin_bateria_capturas_integradas/Caso_sin_bateria_capturas_integradas.docx'
OUT = ROOT/'output/informe_sin_bateria_figuras_corregidas'
WORK = ROOT/'tmp/figuras_corregidas'
OUT.mkdir(parents=True, exist_ok=True)
WORK.mkdir(parents=True, exist_ok=True)
TARGET = OUT/'Caso_sin_bateria_figuras_corregidas.docx'
doc = Document(SOURCE)
before_text = [p.text for p in doc.paragraphs]
before_math = [etree.tostring(e) for e in doc._element.xpath('//m:oMath')]
before_tables = [etree.tostring(t._tbl) for t in doc.tables]
audit = []

for n, shape in enumerate(list(doc.inline_shapes), 1):
    old = shape._inline
    width = shape.width
    description = old.docPr.get('descr', '')
    rid = old.xpath('.//a:blip')[0].get(qn('r:embed'))
    original = Image.open(BytesIO(doc.part.related_parts[rid].blob))
    original.load()
    crop = old.xpath('.//a:srcRect')
    if crop:
        values = {k: int(crop[0].get(k, '0'))/100000 for k in ('l','t','r','b')}
        w, h = original.size
        box = (round(w*values['l']), round(h*values['t']),
               round(w*(1-values['r'])), round(h*(1-values['b'])))
        original = original.crop(box)
    # Store the visible screenshot itself. No drawing-level crop remains for a
    # document viewer to offset, and no application pixels are reconstructed.
    if original.mode not in ('RGB', 'RGBA'):
        original = original.convert('RGB')
    picture_path = WORK/f'figura-5-{n}.png'
    original.save(picture_path, dpi=(96,96))
    p_element = old.getparent().getparent().getparent()
    assert p_element.tag == qn('w:p')
    p = Paragraph(p_element, doc._body)
    drawing = old.getparent()
    drawing.getparent().remove(drawing)
    new = p.add_run().add_picture(str(picture_path), width=width)
    new._inline.docPr.set('descr', description)
    new._inline.docPr.set('name', f'Figura 5.{n}')
    for key in ('distT','distB','distL','distR'):
        new._inline.set(key, '0')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.left_indent = Pt(0)
    pf.right_indent = Pt(0)
    pf.first_line_indent = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    pf.keep_together = True
    pf.keep_with_next = True
    audit.append({'figure': f'5.{n}', 'pixels': original.size,
                  'width_cm': round(new.width/360000,3),
                  'height_cm': round(new.height/360000,3)})

# Drop the superseded full screenshots; only the five independent pictures
# referenced by the final document should remain embedded.
used_rids = set(doc._element.xpath('//a:blip/@r:embed'))
for rel_id, rel in list(doc.part.rels.items()):
    if rel.reltype.endswith('/image') and rel_id not in used_rids:
        doc.part.drop_rel(rel_id)

assert before_text == [p.text for p in doc.paragraphs]
assert before_math == [etree.tostring(e) for e in doc._element.xpath('//m:oMath')]
assert before_tables == [etree.tostring(t._tbl) for t in doc.tables]
assert len(doc.inline_shapes) == 5
assert not doc._element.xpath('//wp:anchor')
assert not doc._element.xpath('//a:srcRect')
for shape in doc.inline_shapes:
    assert shape.width <= doc.sections[0].page_width-doc.sections[0].left_margin-doc.sections[0].right_margin
doc.save(TARGET)
check = Document(TARGET)
assert len(check.tables) == 2
assert len(check._element.xpath('//m:oMath')) == 34
assert len(check.inline_shapes) == 5

template = (ROOT/'tmp/capturas_intercaladas/renderizar_word.ps1').read_text(encoding='utf-8-sig')
template = template.replace('output\\informe_sin_bateria_capturas_integradas\\Caso_sin_bateria_capturas_integradas.docx',
    'output\\informe_sin_bateria_figuras_corregidas\\Caso_sin_bateria_figuras_corregidas.docx')
template = template.replace('tmp\\capturas_intercaladas\\render', 'tmp\\figuras_corregidas\\render')
(WORK/'renderizar_word.ps1').write_text(template, encoding='utf-8-sig')
(WORK/'auditoria.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
print(TARGET)
print(json.dumps(audit, ensure_ascii=False, indent=2))
print('Cinco figuras independientes en línea; texto, tablas y ecuaciones conservados.')
