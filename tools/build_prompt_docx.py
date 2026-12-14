"""Typeset the included prompt text as a polished Word submission document."""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
PROMPT_TXT = ROOT / "prompt" / "流萤桌宠_九问workswarm_Prompt.txt"
OUT_DOCX = ROOT / "prompt" / "流萤桌宠_九问workswarm_Prompt.docx"

TEAL = "0D2B2D"
TEAL_LIGHT = "17484A"
CREAM = "FFF8EC"
MINT = "9CEAD4"
MINT_DARK = "4A9F89"
GOLD = "E3B759"
INK = "2D4143"
BODY = "3F5354"
MUTED = "7C938C"
PAPER = "FCFAF3"
LINE = "D9E6E0"
FONT_CN = "Microsoft YaHei UI"
FONT_PROMPT = "Microsoft YaHei"
FONT_LATIN = "Segoe UI"


def rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color)


def set_font(run, name: str, size: float, color: str, bold: bool = False, italic: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top: float = 0.1, start: float = 0.1, bottom: float = 0.1, end: float = 0.1) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(int(value * 567)))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color: str = LINE, size: int = 4, inside: bool = True,
                      only: set[str] | None = None) -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    edges = ["top", "left", "bottom", "right"]
    if inside:
        edges += ["insideH", "insideV"]
    for edge in edges:
        old = borders.find(qn(f"w:{edge}"))
        if old is not None:
            borders.remove(old)
        el = OxmlElement(f"w:{edge}")
        if only is not None and edge not in only:
            el.set(qn("w:val"), "nil")
        else:
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), str(size))
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), color)
        borders.append(el)


def set_row_height(row, height_cm: float) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_height = OxmlElement("w:trHeight")
    tr_height.set(qn("w:val"), str(int(height_cm * 567)))
    tr_height.set(qn("w:hRule"), "atLeast")
    tr_pr.append(tr_height)


def clear_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tbl_pr.append(borders)


def remove_table_width(table) -> None:
    tbl_pr = table._tbl.tblPr
    width = tbl_pr.find(qn("w:tblW"))
    if width is not None:
        width.set(qn("w:type"), "pct")
        width.set(qn("w:w"), "5000")


def add_field(paragraph, instruction: str, font_size: float = 8, color: str = MUTED) -> None:
    run = paragraph.add_run()
    set_font(run, FONT_LATIN, font_size, color)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    set_font(run, FONT_LATIN, 8, MUTED)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(placeholder)
    run._r.append(fld_end)


def paragraph_border(paragraph, color: str, size: int, edge: str = "bottom") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = p_pr.find(qn("w:pBdr"))
    if p_bdr is None:
        p_bdr = OxmlElement("w:pBdr")
        p_pr.append(p_bdr)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(size))
    el.set(qn("w:space"), "4")
    el.set(qn("w:color"), color)
    p_bdr.append(el)


def spacer(document, points: float = 6) -> None:
    para = document.add_paragraph()
    para.paragraph_format.space_after = Pt(0)
    para.paragraph_format.space_before = Pt(0)
    para.paragraph_format.line_spacing = Pt(points)
    run = para.add_run(" ")
    set_font(run, FONT_CN, max(1, points), BODY)


def build_header_footer(section, first_page: bool = False) -> None:
    header = section.first_page_header if first_page else section.header
    footer = section.first_page_footer if first_page else section.footer
    header.is_linked_to_previous = False
    footer.is_linked_to_previous = False
    if not first_page:
        hp = header.paragraphs[0]
        hp.text = ""
        hp.paragraph_format.space_after = Pt(0)
        tab_stops = hp.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Cm(16.3), alignment=2)
        for text, font in (("九问 workswarm  /  VIBE CODING PROMPT", FONT_LATIN), ("流萤 · 萤火桌宠", FONT_CN)):
            if hp.text:
                hp.add_run("\t")
            run = hp.add_run(text)
            set_font(run, font, 7.8, MUTED)
        paragraph_border(hp, LINE, 4)
        hp.paragraph_format.space_after = Pt(4)
    fp = footer.paragraphs[0]
    fp.text = ""
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fp.paragraph_format.space_before = Pt(0)
    paragraph_border(fp, LINE, 4, edge="top")
    run = fp.add_run("流萤 · 萤火桌宠   |   Prompt  /  ")
    set_font(run, FONT_CN, 8, MUTED)
    add_page_field(fp)


def main() -> None:
    prompt_text = PROMPT_TXT.read_text(encoding="utf-8").strip()
    prompt_lines = [line.rstrip() for line in prompt_text.splitlines()]

    document = Document()
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.7)
    section.left_margin = Cm(2.3)
    section.right_margin = Cm(2.3)
    section.header_distance = Cm(0.8)
    section.footer_distance = Cm(0.7)
    section.different_first_page_header_footer = True
    build_header_footer(section, first_page=False)
    build_header_footer(section, first_page=True)
    # first page should not have the running header, only the footer
    section.first_page_header.paragraphs[0].text = ""

    normal = document.styles["Normal"]
    normal.font.name = FONT_CN
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = rgb(BODY)
    r_pr = normal._element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.insert(0, r_fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        r_fonts.set(qn(attr), FONT_CN)
    normal.paragraph_format.line_spacing = 1.24
    normal.paragraph_format.space_after = Pt(4)

    # ------------------------------------------------------------------
    # Cover / title band
    # ------------------------------------------------------------------
    band = document.add_table(rows=1, cols=1)
    band.alignment = WD_TABLE_ALIGNMENT.CENTER
    band.autofit = False
    remove_table_width(band)
    clear_table_borders(band)
    cell = band.cell(0, 0)
    shade_cell(cell, TEAL)
    set_cell_margins(cell, top=0.45, start=0.7, bottom=0.4, end=0.7)
    set_row_height(band.rows[0], 3.15)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(7)
    run = p.add_run("JIUWEN WORKSWARM   ·   VIBE CODING PROMPT")
    set_font(run, FONT_LATIN, 8, MINT)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(4)
    run = p2.add_run("流萤 · 萤火桌宠")
    set_font(run, FONT_CN, 29, CREAM, bold=True)
    p3 = cell.add_paragraph()
    p3.paragraph_format.space_after = Pt(0)
    run = p3.add_run("《崩坏：星穹铁道》同人桌面宠物  /  Q 版迷你挂件  /  Prompt v1.1")
    set_font(run, FONT_CN, 10.5, "CFE6DE")

    spacer(document, 3)

    # palette strip
    palette = ["FFF8EC", "9CEAD4", "0D2B2D", "F4D37A", "2D4143"]
    palette_table = document.add_table(rows=1, cols=5)
    palette_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    palette_table.autofit = False
    clear_table_borders(palette_table)
    remove_table_width(palette_table)
    set_row_height(palette_table.rows[0], 0.22)
    for index, color in enumerate(palette):
        cell = palette_table.cell(0, index)
        shade_cell(cell, color)
        set_cell_margins(cell, top=0.0, start=0.0, bottom=0.0, end=0.0)
        cell.width = Cm(3.28)
    palette_caption = document.add_paragraph()
    palette_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    palette_caption.paragraph_format.space_before = Pt(2)
    palette_caption.paragraph_format.space_after = Pt(8)
    run = palette_caption.add_run("NIGHT PALETTE   ·   奶油白 / 薄荷绿 / 深青 / 暖金 / 墨色")
    set_font(run, FONT_CN, 7.5, MUTED)

    # ------------------------------------------------------------------
    # Info table
    # ------------------------------------------------------------------
    info = document.add_table(rows=4, cols=2)
    info.alignment = WD_TABLE_ALIGNMENT.CENTER
    info.autofit = False
    set_table_borders(info, color=LINE, size=4, inside=True)
    remove_table_width(info)
    rows = [
        ("目标平台", "Windows 10 / 11"),
        ("技术栈", "Python 3.10+  ·  PySide6  ·  PyInstaller"),
        ("交付形态", "约 3.5cm 的 Q 版透明桌宠 + 单文件 exe + 两张界面图"),
        ("配套素材", "assets/ 用户 Q 版贴纸去底帧（9 张）与图标；Prompt 说明无附件时的占位方案"),
    ]
    for row, (label, value) in zip(info.rows, rows):
        set_row_height(row, 0.64)
        label_cell, value_cell = row.cells
        label_cell.width = Cm(3.3)
        value_cell.width = Cm(13.1)
        label_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        value_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        shade_cell(label_cell, "EEF7F2")
        shade_cell(value_cell, "FFFFFF")
        set_cell_margins(label_cell, top=0.08, start=0.22, bottom=0.08, end=0.1)
        set_cell_margins(value_cell, top=0.08, start=0.24, bottom=0.08, end=0.18)
        p = label_cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(label)
        set_font(run, FONT_CN, 9.3, TEAL, bold=True)
        p = value_cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(value)
        set_font(run, FONT_CN, 9.3, BODY)

    # ------------------------------------------------------------------
    # Usage
    # ------------------------------------------------------------------
    spacer(document, 4)
    heading = document.add_paragraph()
    heading.paragraph_format.space_before = Pt(2)
    heading.paragraph_format.space_after = Pt(5)
    run = heading.add_run("使用方式")
    set_font(run, FONT_CN, 17, TEAL, bold=True)

    steps = [
        ("01", "在九问 workswarm 中新建一个工作区或会话。"),
        ("02", "若平台支持附件，上传同目录的 assets 素材包；如不方便上传，直接发送 Prompt 即可，其中已经写明无附件时用 Q 版占位绘制兜底的方案。"),
        ("03", "复制下方浅色框内的 Prompt 全文并发送给智能体。建议优先使用同目录的 .txt 版本，避免格式干扰。"),
        ("04", "生成完成后按 README 运行或打包。本仓库另外提供可直接双击的 dist/流萤桌宠.exe，以及 screenshots/ 中的两张界面图，可用于本次作业提交。"),
    ]
    for number, text in steps:
        p = document.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.05)
        p.paragraph_format.first_line_indent = Cm(-1.05)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(number + "  ")
        set_font(run, FONT_LATIN, 10, GOLD, bold=True)
        run = p.add_run(text)
        set_font(run, FONT_CN, 10.5, BODY)

    # paired deliverables
    deliverables = document.add_table(rows=3, cols=2)
    deliverables.alignment = WD_TABLE_ALIGNMENT.CENTER
    deliverables.autofit = False
    set_table_borders(deliverables, color=LINE, size=4, inside=True)
    remove_table_width(deliverables)
    rows = [
        ("界面截图", "screenshots/01_桌面陪伴.png、screenshots/02_互动面板.png"),
        ("可执行文件", "dist/流萤桌宠.exe（单文件，无控制台窗口）"),
        ("源码与说明", "firefly_pet.py、pet_ui.py、pet_core.py、README.md、tools/ 打包与自测脚本"),
    ]
    for row, (label, value) in zip(deliverables.rows, rows):
        set_row_height(row, 0.48)
        label_cell, value_cell = row.cells
        label_cell.width = Cm(3.1)
        value_cell.width = Cm(13.3)
        shade_cell(label_cell, "F7F1E4")
        label_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        value_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(label_cell, top=0.06, start=0.2, bottom=0.06, end=0.1)
        set_cell_margins(value_cell, top=0.06, start=0.22, bottom=0.06, end=0.16)
        p = label_cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(label)
        set_font(run, FONT_CN, 9.0, TEAL, bold=True)
        p = value_cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(value)
        set_font(run, FONT_CN, 9.0, BODY)

    # pull quote
    spacer(document, 6)
    quote_table = document.add_table(rows=1, cols=1)
    quote_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    quote_table.autofit = False
    clear_table_borders(quote_table)
    remove_table_width(quote_table)
    quote_cell = quote_table.cell(0, 0)
    shade_cell(quote_cell, "F5F8F3")
    set_cell_margins(quote_cell, top=0.16, start=0.48, bottom=0.16, end=0.48)
    p = quote_cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run("“把灯留在这里吧。只要你回头，就能看见我。”")
    set_font(run, FONT_CN, 11.5, TEAL_LIGHT, italic=True)
    p2 = quote_cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    run = p2.add_run("— 流萤 · 萤火桌宠")
    set_font(run, FONT_CN, 8.5, MUTED)

    # ------------------------------------------------------------------
    # Prompt
    # ------------------------------------------------------------------
    document.add_page_break()

    heading = document.add_paragraph()
    heading.paragraph_format.space_before = Pt(0)
    heading.paragraph_format.space_after = Pt(3)
    run = heading.add_run("Prompt 正文")
    set_font(run, FONT_CN, 20, TEAL, bold=True)

    note = document.add_paragraph()
    note.paragraph_format.space_after = Pt(10)
    run = note.add_run("以下浅色区域为发送给九问 workswarm 的完整 Prompt。发送时只需复制这一部分，标题、使用方式和页脚不属于正文。")
    set_font(run, FONT_CN, 9.2, MUTED)

    box = document.add_table(rows=1, cols=1)
    box.alignment = WD_TABLE_ALIGNMENT.CENTER
    box.autofit = False
    remove_table_width(box)
    set_table_borders(box, color=LINE, size=4, only={"left", "top", "bottom", "right"})
    # accent left border
    tbl_pr = box._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is not None:
        left = borders.find(qn("w:left"))
        if left is not None:
            left.set(qn("w:sz"), "18")
            left.set(qn("w:color"), "79BFAA")
    cell = box.cell(0, 0)
    shade_cell(cell, PAPER)
    set_cell_margins(cell, top=0.32, start=0.48, bottom=0.35, end=0.42)

    first = True
    for raw_line in prompt_lines:
        line = raw_line.strip()
        if not line:
            continue
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.22

        is_section = line.startswith("【") and line.endswith("】")
        if is_section:
            p.paragraph_format.space_before = Pt(9)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(line)
            set_font(run, FONT_CN, 10.4, TEAL, bold=True)
        elif re.match(r"^\d+\.\s", line):
            p.paragraph_format.left_indent = Cm(0.52)
            p.paragraph_format.first_line_indent = Cm(-0.52)
            run = p.add_run(line)
            set_font(run, FONT_PROMPT, 9.4, BODY)
        elif line.startswith("- "):
            p.paragraph_format.left_indent = Cm(0.62)
            p.paragraph_format.first_line_indent = Cm(-0.25)
            run = p.add_run("• " + line[2:])
            set_font(run, FONT_PROMPT, 9.4, BODY)
        elif line.startswith("`pyinstaller"):
            p.paragraph_format.left_indent = Cm(0.62)
            p.paragraph_format.space_before = Pt(2)
            run = p.add_run(line.strip("`"))
            set_font(run, "Consolas", 8.6, TEAL_LIGHT)
        else:
            run = p.add_run(line)
            set_font(run, FONT_PROMPT, 9.4, BODY)

    # closing note after prompt
    end_note = document.add_paragraph()
    end_note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    end_note.paragraph_format.space_before = Pt(14)
    end_note.paragraph_format.space_after = Pt(0)
    run = end_note.add_run("—  Prompt 结束  —")
    set_font(run, FONT_LATIN, 8, MUTED)

    # document properties
    props = document.core_properties
    props.title = "流萤 · 萤火桌宠 — 九问 workswarm Prompt"
    props.subject = "《崩坏：星穹铁道》同人桌面宠物 / 九问 workswarm Vibe Coding Prompt"
    props.author = "课程项目"
    props.keywords = "九问 workswarm, PySide6, 桌面宠物, 流萤, Vibe Coding"
    props.comments = "粉丝向非商业课程作品。"

    document.save(str(OUT_DOCX))
    print("saved", OUT_DOCX)


if __name__ == "__main__":
    main()
