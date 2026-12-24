"""Word layout for the practice report. Keep Pandoc's editable body and math."""
import re

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align, WD_TAB_ALIGNMENT as Tab, WD_TAB_LEADER as Leader
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def compose(path, data, emblem, colors):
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
    for table in doc.tables:
        table.autofit = False
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "bottom", "left", "right", "insideH", "insideV"):
            rule = OxmlElement("w:" + side)
            rule.set(qn("w:val"), "single")
            rule.set(qn("w:sz"), "4")
            borders.append(rule)
        table._tbl.tblPr.append(borders)
        comparison = table.cell(0, 0).text == "Способ настройки"
        widths = [5.1, 1.8, 1.95, 1.95, 1.8, 2.1, 1.7] if comparison else [16.4 / len(table.columns)] * len(table.columns)
        for index, column in enumerate(table.columns):
            column.width = Cm(widths[index])
            for row, cell in enumerate(column.cells):
                if comparison and index >= 4 and row:
                    shading = OxmlElement("w:shd")
                    shading.set(qn("w:fill"), colors[index - 3, cell.text.strip()])
                    cell._tc.get_or_add_tcPr().append(shading)
                cell.width = column.width * cell._tc.grid_span
                for p in cell.paragraphs:
                    p.alignment = Align.LEFT if comparison and index == 0 else Align.CENTER
                    p.paragraph_format.line_spacing = 1.25
                    p.paragraph_format.first_line_indent = Cm(0)
                    for run in p.runs:
                        run.font.name = "Times New Roman"
                        run.font.size = Pt(11 if comparison else 12)
    body = doc.paragraphs
    if not body:
        raise ValueError("В модели нет текста отчёта")
    # Pandoc places each LaTeX label immediately before the matching heading.
    targets = {}
    for p in body:
        mark = p._p.getprevious()
        if p.style.name.startswith("Heading") and mark is not None and mark.tag == qn("w:bookmarkStart"):
            targets[p.text.casefold()] = mark.get(qn("w:name"))
    previous = None
    equation = 0
    contents = False
    for p in body:
        heading = p.style.name.startswith("Heading")
        p.alignment = Align.CENTER if heading else Align.JUSTIFY
        fmt = p.paragraph_format
        fmt.first_line_indent = Cm(0 if heading else 1.25)
        fmt.line_spacing = 1.5
        fmt.space_before = fmt.space_after = Pt(0)
        display = p._p.find(qn("m:oMathPara"))
        if p.style.name == "Source Code":
            fmt.keep_together = True
            fmt.first_line_indent = Cm(0)
            fmt.line_spacing = 1.0
            fmt.space_before = fmt.space_after = Pt(8)
            p.alignment = Align.LEFT
            if previous is not None:
                previous.paragraph_format.keep_with_next = True
            for run in p.runs:
                run.font.name = "Courier New"
                run.font.size = Pt(11)
            previous = p
            continue
        if heading:
            contents = p.text == "СОДЕРЖАНИЕ"
            fmt.keep_with_next = True
            fmt.page_break_before = p.style.name == "Heading 1"
            fmt.space_after = Pt(10)
            if p.text[:1].isdigit():
                p.alignment = Align.LEFT
                fmt.first_line_indent = Cm(1.25)
                if not fmt.page_break_before:
                    fmt.space_before = Pt(10)
        elif contents:
            p.alignment = Align.LEFT
            fmt.first_line_indent = Cm(0)
            fmt.left_indent = Cm(0.7 if re.match(r"^\d+\.\d+", p.text) else 0)
            fmt.tab_stops.add_tab_stop(Cm(16.5), Tab.RIGHT, Leader.DOTS)
            name = p.text.removesuffix("—").rstrip()
            p.text = name + "\t"
            target = targets.get(name.casefold())
            if target:
                ref = OxmlElement("w:fldSimple")
                ref.set(qn("w:instr"), "PAGEREF " + target)
                ref.set(qn("w:dirty"), "true")
                p._p.append(ref)
            else:
                p.add_run("—")
        elif p._p.find(".//" + qn("w:drawing")) is not None or p.text.startswith("Рисунок "):
            fmt.first_line_indent = Cm(0)
            p.alignment = Align.CENTER
            fmt.line_spacing = 1.0
            fmt.space_before = Pt(6)
            fmt.keep_with_next = not p.text.startswith("Рисунок ")
            if not fmt.keep_with_next:
                fmt.space_after = Pt(10)
        elif p.text.startswith("Таблица ") or p.text == "Параметры регулятора и результаты моделирования":
            fmt.first_line_indent = Cm(0)
            fmt.keep_with_next = True
            p.alignment = Align.LEFT if p.text.startswith("Таблица ") else Align.CENTER
        elif display is not None:
            # Inline OMML between a centred tab and a right-aligned equation number.
            if previous is not None:
                previous.paragraph_format.keep_with_next = True
            equation += 1
            p.alignment = Align.LEFT
            fmt.first_line_indent = Cm(0)
            fmt.line_spacing = 1.0
            fmt.space_before = fmt.space_after = Pt(16)
            fmt.tab_stops.add_tab_stop(Cm(8.25), Tab.CENTER)
            fmt.tab_stops.add_tab_stop(Cm(16.5), Tab.RIGHT)
            p._p.remove(display)
            p.add_run("\t")
            p._p.append(display.find(qn("m:oMath")))
            p.add_run(f"\t({equation})")
            fmt.keep_with_next = True
        elif p.text.startswith("Воспользуемся методом байесовской оптимизации"):
            fmt.page_break_before = True
        elif p.text.startswith("где "):
            fmt.keep_together = True
            p.alignment = Align.LEFT
        previous = p
        if contents and not heading:
            fmt.line_spacing = 1.4
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(12 if contents and not heading else 14)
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
