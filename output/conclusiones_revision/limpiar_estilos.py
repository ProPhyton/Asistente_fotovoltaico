from docx import Document
from docx.oxml.ns import qn
from docx.shared import RGBColor
p='output/conclusiones_revision/Conclusiones_y_trabajo_futuro_revisado.docx'
d=Document(p)
for st in d.styles:
    for e in list(st.element.iter(qn('w:pBdr'))): e.getparent().remove(e)
    if st.type == 1:
        rpr=st.element.get_or_add_rPr()
        fonts=rpr.find(qn('w:rFonts'))
        if fonts is not None:
            for attr in list(fonts.attrib):
                if 'Theme' in attr or 'theme' in attr: del fonts.attrib[attr]
            fonts.set(qn('w:ascii'),'Times New Roman'); fonts.set(qn('w:hAnsi'),'Times New Roman')
for par in d.paragraphs:
    for e in list(par._p.iter(qn('w:pBdr'))): e.getparent().remove(e)
d.save(p)
