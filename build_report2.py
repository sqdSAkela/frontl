# -*- coding: utf-8 -*-
"""Сборка отчёта «Дневник тренировок» в DOCX по разметке report_text.md."""
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = 'Times New Roman'
OUT = '../Otchet_dnevnik_trenirovok_Lyan.docx'
CENTER = WD_ALIGN_PARAGRAPH.CENTER
JUSTIFY = WD_ALIGN_PARAGRAPH.JUSTIFY
LEFT = WD_ALIGN_PARAGRAPH.LEFT
RIGHT = WD_ALIGN_PARAGRAPH.RIGHT

doc = Document()


def force_font(run, name=FONT, size=14, bold=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rFonts.set(qn(a), name)
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:csTheme', 'w:cstheme', 'w:eastAsiaTheme'):
        if rFonts.get(qn(a)) is not None:
            del rFonts.attrib[qn(a)]


def setup_styles():
    s = doc.styles['Normal']
    s.font.name = FONT
    s.font.size = Pt(14)
    rPr = s.element.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rFonts.set(qn(a), FONT)
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:csTheme', 'w:cstheme', 'w:eastAsiaTheme'):
        if rFonts.get(qn(a)) is not None:
            del rFonts.attrib[qn(a)]
    pf = s.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.first_line_indent = Cm(1.25)
    pf.alignment = JUSTIFY

    for name, align in (('Heading 1', CENTER), ('Heading 2', LEFT)):
        h = doc.styles[name]
        h.font.name = FONT
        h.font.size = Pt(14)
        h.font.bold = True
        h.font.italic = False
        h.font.color.rgb = RGBColor(0, 0, 0)
        rPr = h.element.get_or_add_rPr()
        rFonts = rPr.get_or_add_rFonts()
        for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
            rFonts.set(qn(a), FONT)
        for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:csTheme', 'w:cstheme', 'w:eastAsiaTheme'):
            if rFonts.get(qn(a)) is not None:
                del rFonts.attrib[qn(a)]
        hpf = h.paragraph_format
        hpf.line_spacing = 1.5
        hpf.space_before = Pt(12 if name == 'Heading 1' else 6)
        hpf.space_after = Pt(6)
        hpf.first_line_indent = Cm(0)
        hpf.left_indent = Cm(0)
        hpf.alignment = align
        hpf.keep_with_next = True
        hpf.page_break_before = False


def setup_page():
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(3)
    sec.right_margin = Cm(1.5)
    sec.top_margin = Cm(2)
    sec.bottom_margin = Cm(2)
    sec.different_first_page_header_footer = True
    footer_p = sec.footer.paragraphs[0]
    footer_p.alignment = CENTER
    footer_p.paragraph_format.first_line_indent = Cm(0)
    footer_p.paragraph_format.line_spacing = 1.0
    run = footer_p.add_run()
    fld = OxmlElement('w:fldChar')
    fld.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGE '
    fld2 = OxmlElement('w:fldChar')
    fld2.set(qn('w:fldCharType'), 'end')
    for el in (fld, instr, fld2):
        run._r.append(el)
    force_font(run, size=12)


def par(text='', align=JUSTIFY, indent=1.25, size=14, bold=False,
        before=0, after=0, spacing=1.5, left=0, keep=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Cm(indent)
    pf.left_indent = Cm(left)
    pf.alignment = align
    pf.line_spacing = spacing
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = keep
    if text:
        add_runs(p, text, size=size, bold=bold)
    return p


def add_runs(p, text, size=14, bold=False):
    """Добавляет текст в абзац, разбирая **жирный** и `код`."""
    text = text.replace('`', '')
    parts = text.split('**')
    for idx, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run(part)
        force_font(r, size=size, bold=(bold or idx % 2 == 1))


def add_table(cols, rows, font_pt=11):
    t = doc.add_table(rows=1 + len(rows), cols=len(cols))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    w = OxmlElement('w:tblW')
    w.set(qn('w:type'), 'dxa')
    w.set(qn('w:w'), str(int(16.4 * 567)))
    tblPr.append(w)
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)
    data = [cols] + rows
    weights = []
    for j in range(len(cols)):
        longest = max(len(str(r[j])) for r in data)
        words = max(len(str(r[j]).split()) for r in data)
        longest_word = max(max((len(w) for w in str(r[j]).split()), default=1) for r in data)
        weights.append(max(9.0, min(36.0, max(longest_word * 0.75 + words * 0.5,
                                                longest * 0.55 + words * 0.6))))
    total = sum(weights)
    widths = [16.4 * wt / total for wt in weights]
    for j, wcm in enumerate(widths):
        t.columns[j].width = Cm(wcm)
        for cell in t.columns[j].cells:
            cell.width = Cm(wcm)
    for i, row in enumerate(data):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ''
            p = cell.paragraphs[0]
            pf = p.paragraph_format
            pf.first_line_indent = Cm(0)
            pf.line_spacing = 1.0
            pf.space_before = Pt(1)
            pf.space_after = Pt(1)
            text = '' if val is None else str(val)
            pf.alignment = CENTER if (i == 0 or len(text) <= 14) else LEFT
            add_runs(p, text, size=font_pt, bold=(i == 0))
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement('w:tblHeader')
    th.set(qn('w:val'), 'true')
    trPr.append(th)
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement('w:cantSplit')
        cs.set(qn('w:val'), 'true')
        trPr.append(cs)
    for row in t.rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True
    par('', indent=0, spacing=1.0, after=6)


def picture(path, cap, width, after=10):
    p = doc.add_paragraph()
    p.alignment = CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    par(cap, align=CENTER, indent=0, size=12, spacing=1.0, after=after)


def picture_pair(left, right):
    t = doc.add_table(rows=2, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for idx, (path, cap) in enumerate((left, right)):
        t.columns[idx].width = Cm(8.0)
        cell_img = t.cell(0, idx)
        cell_img.width = Cm(8.0)
        p = cell_img.paragraphs[0]
        p.alignment = CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(path, width=Cm(7.4))
        cell_cap = t.cell(1, idx)
        cell_cap.width = Cm(8.0)
        p2 = cell_cap.paragraphs[0]
        p2.alignment = CENTER
        p2.paragraph_format.first_line_indent = Cm(0)
        p2.paragraph_format.line_spacing = 1.0
        p2.paragraph_format.space_before = Pt(0)
        p2.paragraph_format.space_after = Pt(8)
        r = p2.add_run(cap)
        force_font(r, size=12)
    # убрать границы таблицы
    tblPr = t._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'nil')
        borders.append(el)
    tblPr.append(borders)


def title_page():
    par('МИНИСТЕРСТВО СЕЛЬСКОГО ХОЗЯЙСТВА',
        align=CENTER, indent=0, bold=True, spacing=1.0)
    par('РЕСПУБЛИКИ КАЗАХСТАН',
        align=CENTER, indent=0, bold=True, spacing=1.0)
    par('НАО «КАЗАХСКИЙ АГРОТЕХНИЧЕСКИЙ ИССЛЕДОВАТЕЛЬСКИЙ',
        align=CENTER, indent=0, bold=True, spacing=1.0)
    par('УНИВЕРСИТЕТ ИМЕНИ С. СЕЙФУЛЛИНА»',
        align=CENTER, indent=0, bold=True, spacing=1.0)
    for _ in range(4):
        par('', indent=0)
    par('ПРОЕКТНЫЙ ЭКЗАМЕН', align=CENTER, indent=0, size=20, bold=True, spacing=1.0)
    par('по дисциплине «Frontend и backend разработка»', align=CENTER, indent=0, size=14,
        spacing=1.0)
    par('', indent=0)
    par('Тема: «Дневник тренировок с учётом', align=CENTER, indent=0, size=16, bold=True, spacing=1.0)
    par('упражнений и весов»', align=CENTER, indent=0, size=16, bold=True, spacing=1.0)
    for _ in range(5):
        par('', indent=0)
    par('Выполнил: Лян Алеко Григорьевич', align=RIGHT, indent=0, spacing=1.0)
    par('Группа: 06-057-24-13', align=RIGHT, indent=0, spacing=1.0)
    par('', indent=0)
    par('Проверил(а): ______________________', align=RIGHT, indent=0, spacing=1.0)
    for _ in range(4):
        par('', indent=0)
    par('Астана 2026', align=CENTER, indent=0, spacing=1.0)
    doc.add_page_break()


def parse_table_row(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def split_pair(inner):
    parts = [x.strip() for x in inner.split(';;')]
    out = []
    for part in parts:
        path, cap = [x.strip() for x in part.split('|', 1)]
        out.append((path, cap))
    return out


def render(path):
    lines = open(path, encoding='utf-8').read().split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('# '):
            h = doc.add_heading(line[2:].strip(), level=1)
            for r in h.runs:
                force_font(r, size=14, bold=True)
            i += 1
            continue
        if line.startswith('## '):
            h = doc.add_heading(line[3:].strip(), level=2)
            for r in h.runs:
                force_font(r, size=14, bold=True)
            i += 1
            continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = parse_table_row(lines[i])
                if not all(re.fullmatch(r':?-{2,}:?', c) for c in cells):
                    rows.append(cells)
                i += 1
            add_table(rows[0], rows[1:], font_pt=11 if len(rows[0]) <= 5 else 10)
            continue
        if line.startswith('[IMGS:'):
            picture_pair(*split_pair(line[6:].rstrip(']')))
            par('', indent=0, spacing=1.0, after=2)
            i += 1
            continue
        if line.startswith('[IMG:'):
            inner = line[5:].rstrip(']')
            parts = [x.strip() for x in inner.split('|')]
            picture(parts[0], parts[1], float(parts[2]) if len(parts) > 2 else 15.5)
            i += 1
            continue
        if not line.strip():
            i += 1
            continue
        text = line.strip()
        if text.startswith('- '):
            par('–  ' + text[2:], left=1.0, indent=0, after=0, align=LEFT)
        elif re.match(r'\d+\.\s', text):
            par(text, left=1.25, indent=0, after=0, align=LEFT)
        else:
            par(text)
        i += 1


setup_styles()
setup_page()
title_page()
render('report_text2.md')

doc.core_properties.title = 'Дневник тренировок с учётом упражнений и весов'
doc.core_properties.author = 'Лян Алеко Григорьевич'
doc.save(OUT)
print('saved', OUT)
