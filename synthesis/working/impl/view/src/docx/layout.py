"""Word layout for the practice report. Keep Pandoc's editable body and math."""
import re

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align, WD_TAB_ALIGNMENT as Tab, WD_TAB_LEADER as Leader
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def compose(path, data, emblem):
    doc = Document(path)
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.left_margin, section.right_margin = Cm(3), Cm(1.5)
    section.top_margin = section.bottom_margin = Cm(2)
    section.footer_distance = Cm(1)
    section.different_first_page_header_footer = True
    footer = section.footer.paragraphs[0]
    footer.alignment = Align.CENTER
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    normal.paragraph_format.space_before = normal.paragraph_format.space_after = Pt(0)
    body = doc.paragraphs
    if not body:
        raise ValueError("В модели нет текста отчёта")
    contents = False
    for p in body:
        heading = p.style.name.startswith("Heading")
        p.alignment = Align.CENTER if heading else Align.JUSTIFY
        fmt = p.paragraph_format
        fmt.first_line_indent = Cm(0 if heading else 1.25)
        fmt.line_spacing = 1.5
        fmt.space_before = fmt.space_after = Pt(0)
        if heading:
            contents = p.text == "СОДЕРЖАНИЕ"
            if contents:
                fmt.space_after = Pt(12)
        elif contents and p.text.endswith("—"):
            p.alignment = Align.LEFT
            fmt.first_line_indent = Cm(0)
            fmt.left_indent = Cm(0.7 if re.match(r"^\d+\.\d+", p.text) else 0)
            fmt.tab_stops.add_tab_stop(Cm(16.5), Tab.RIGHT, Leader.DOTS)
            p.text = p.text[:-1] + "\t—"
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(14)
            run.font.color.rgb = RGBColor(0, 0, 0)
            if heading:
                run.bold = True
    body[0].paragraph_format.page_break_before = True

    def line(text="", size=12, bold=False, gap=0, align=Align.CENTER):
        p = body[0].insert_paragraph_before(style="Normal")
        p.alignment = align
        fmt = p.paragraph_format
        fmt.line_spacing = 1.0
        fmt.space_before = Pt(gap)
        fmt.first_line_indent = Pt(0)
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        return p

    line().add_run().add_picture(str(emblem), height=Cm(2.7))
    line("МИНОБРНАУКИ РОССИИ", bold=True)
    line("Федеральное государственное бюджетное образовательное учреждение\n"
         "высшего образования\n«МИРЭА — Российский технологический университет»")
    line("РТУ МИРЭА", bold=True)
    line("Институт искусственного интеллекта\nКафедра высшей математики", gap=10)
    line("ОТЧЁТ ПО ПРОИЗВОДСТВЕННОЙ ПРАКТИКЕ\n(НАУЧНО-ИССЛЕДОВАТЕЛЬСКОЙ РАБОТЕ)", 15, True, 64)
    p = line("Тема практики: ", 14, True, 20, Align.JUSTIFY)
    p.add_run(data["topic"]).font.size = Pt(14)
    line("Приказ университета о направлении на практику\nот " + data["orderdate"] +
         " №\u00a0" + data["ordernumber"], gap=12, align=Align.LEFT)

    def signatures(label, role, detail, name, gap):
        line(label, gap=gap, align=Align.LEFT)
        for i, text in enumerate([role + "\t" + name, detail + "\t________________\t«___» __________ " + data["reportyear"] + " г."]):
            p = line(text, gap=0 if i else 9, align=Align.LEFT)
            tabs = p.paragraph_format.tab_stops
            if i:
                tabs.add_tab_stop(Cm(6))
            tabs.add_tab_stop(Cm(16.5), Tab.RIGHT)

    signatures("Отчёт представлен к рассмотрению:", "Студент группы", data["studentgroup"], data["studentname"], 55)
    signatures("Отчёт утверждён. Допущен к защите:", "Руководитель практики", "от кафедры", data["supervisor"], 26)
    line("Москва " + data["reportyear"], gap=72)
    doc.save(path)
