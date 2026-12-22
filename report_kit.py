"""生成实验报告 DOCX：数智系统综合应用实验 · 题目一 基于 SeekDB 的智能图书馆管理系统

用法： python build_report.py
输出： docs/数智系统综合应用实验报告.docx
"""
from __future__ import annotations

import pathlib

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = pathlib.Path(__file__).resolve().parent
FIG = BASE / "docs" / "figures"
SHOT = BASE / "docs" / "screenshots"
OUTPUT = BASE / "docs" / "数智系统综合应用实验报告.docx"

BODY_CN = "宋体"
BODY_EN = "Times New Roman"
HEAD_CN = "黑体"
HEAD_EN = "Arial"
CODE_FONT = "Consolas"


# ---------------------------------------------------------------- 底层工具
def _set_run_fonts(run, cn: str, en: str, size: float, bold: bool = False, color=None):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def _set_style_fonts(style, cn: str, en: str, size: float, bold: bool = False):
    style.font.name = en
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)
    rFonts.set(qn("w:eastAsia"), cn)


def _shade(cell_or_par, fill: str):
    el = cell_or_par._tc if hasattr(cell_or_par, "_tc") else cell_or_par._p
    pr = el.get_or_add_tcPr() if hasattr(cell_or_par, "_tc") else el.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pr.append(shd)


class Report:
    def __init__(self):
        self.doc = Document()
        self._setup_page()
        self._setup_styles()
        self.fig_no = 0
        self.tab_no = 0
        self.chapter = 0

    # ---------------- 页面与样式
    def _setup_page(self):
        s = self.doc.sections[0]
        s.page_width = Cm(21.0)
        s.page_height = Cm(29.7)
        s.top_margin = Cm(2.54)
        s.bottom_margin = Cm(2.54)
        s.left_margin = Cm(2.8)
        s.right_margin = Cm(2.6)

    def _setup_styles(self):
        st = self.doc.styles
        normal = st["Normal"]
        _set_style_fonts(normal, BODY_CN, BODY_EN, 10.5)
        pf = normal.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.first_line_indent = Pt(21)

        for name, size, before, after in (
            ("Heading 1", 16, 18, 10),
            ("Heading 2", 13.5, 12, 6),
            ("Heading 3", 11.5, 8, 4),
        ):
            h = st[name]
            _set_style_fonts(h, HEAD_CN, HEAD_EN, size, bold=True)
            h.paragraph_format.first_line_indent = Pt(0)
            h.paragraph_format.space_before = Pt(before)
            h.paragraph_format.space_after = Pt(after)
            h.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE

    # ---------------- 文本
    def h1(self, text: str, chapter_no: int | None = None):
        self.chapter = chapter_no if chapter_no is not None else self.chapter + 1
        self.fig_no = 0
        self.tab_no = 0
        p = self.doc.add_paragraph(style="Heading 1")
        r = p.add_run(text)
        _set_run_fonts(r, HEAD_CN, HEAD_EN, 16, True)

    def h2(self, text: str):
        p = self.doc.add_paragraph(style="Heading 2")
        r = p.add_run(text)
        _set_run_fonts(r, HEAD_CN, HEAD_EN, 13.5, True)

    def h3(self, text: str):
        p = self.doc.add_paragraph(style="Heading 3")
        r = p.add_run(text)
        _set_run_fonts(r, HEAD_CN, HEAD_EN, 11.5, True)

    def _rich(self, para, text: str, size: float, cn: str = BODY_CN,
              en: str = BODY_EN, bold: bool = False):
        """支持两种行内标记：**加粗** 与 `等宽`（表格与正文通用）。"""
        for j, chunk in enumerate(str(text).split("**")):
            cur_bold = bold or (j % 2 == 1)
            for i, seg in enumerate(chunk.split("`")):
                if not seg:
                    continue
                run = para.add_run(seg)
                if i % 2 == 1:  # 反引号内 → 等宽
                    _set_run_fonts(run, cn, CODE_FONT, max(size - 0.5, 7.5), cur_bold,
                                   color=RGBColor(0x1F, 0x3A, 0x5F))
                else:
                    _set_run_fonts(run, cn, en, size, cur_bold)

    def p(self, text: str, indent: bool = True, size: float = 10.5, bold_prefix: str | None = None):
        para = self.doc.add_paragraph()
        if not indent:
            para.paragraph_format.first_line_indent = Pt(0)
        if bold_prefix and text.startswith(bold_prefix):
            r1 = para.add_run(bold_prefix)
            _set_run_fonts(r1, BODY_CN, BODY_EN, size, True)
            self._rich(para, text[len(bold_prefix):], size)
        else:
            self._rich(para, text, size)
        return para

    def bullets(self, items: list[str]):
        for it in items:
            para = self.doc.add_paragraph()
            para.paragraph_format.first_line_indent = Pt(0)
            para.paragraph_format.left_indent = Pt(21)
            r = para.add_run("· ")
            _set_run_fonts(r, BODY_CN, BODY_EN, 10.5)
            self._rich(para, it, 10.5)

    def code(self, text: str):
        para = self.doc.add_paragraph()
        pf = para.paragraph_format
        pf.first_line_indent = Pt(0)
        pf.left_indent = Pt(14)
        pf.space_before = Pt(4)
        pf.space_after = Pt(4)
        pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
        _shade(para, "F6F8FA")
        for i, line in enumerate(text.rstrip("\n").split("\n")):
            if i:
                para.add_run().add_break()
            r = para.add_run(line.replace("\t", "    "))
            _set_run_fonts(r, BODY_CN, CODE_FONT, 9)

    def caption(self, text: str, kind: str = "fig"):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Pt(0)
        para.paragraph_format.space_before = Pt(3)
        para.paragraph_format.space_after = Pt(8)
        para.paragraph_format.keep_with_next = False
        r = para.add_run(text)
        _set_run_fonts(r, BODY_CN, BODY_EN, 9, color=RGBColor(70, 70, 70))

    def figure(self, path: pathlib.Path, caption: str, width_cm: float = 15.5):
        self.fig_no += 1
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Pt(0)
        para.paragraph_format.space_before = Pt(6)
        run = para.add_run()
        run.add_picture(str(path), width=Cm(width_cm))
        self.caption(f"图 {self.chapter}-{self.fig_no}  {caption}")

    def table(self, headers: list[str], rows: list[list[str]], caption: str,
              widths: list[float] | None = None, font_size: float = 9,
              align_center_cols: list[int] | None = None):
        self.tab_no += 1
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.first_line_indent = Pt(0)
        cap.paragraph_format.space_before = Pt(6)
        cap.paragraph_format.space_after = Pt(3)
        cap.paragraph_format.keep_with_next = True
        r = cap.add_run(f"表 {self.chapter}-{self.tab_no}  {caption}")
        _set_run_fonts(r, BODY_CN, BODY_EN, 9, True)

        t = self.doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        align_center_cols = align_center_cols or []

        hdr = t.rows[0].cells
        for i, h in enumerate(headers):
            hdr[i].text = ""
            para = hdr[i].paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.first_line_indent = Pt(0)
            para.paragraph_format.space_before = Pt(2)
            para.paragraph_format.space_after = Pt(2)
            run = para.add_run(h)
            _set_run_fonts(run, BODY_CN, BODY_EN, font_size, True)
            _shade(hdr[i], "EFF3F8")

        for row in rows:
            cells = t.add_row().cells
            for i, val in enumerate(row):
                cells[i].text = ""
                para = cells[i].paragraphs[0]
                para.paragraph_format.first_line_indent = Pt(0)
                para.paragraph_format.space_before = Pt(2)
                para.paragraph_format.space_after = Pt(2)
                if i in align_center_cols:
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                # 支持 **加粗** 与 `等宽` 片段
                for j, part in enumerate(str(val).split("**")):
                    if not part:
                        continue
                    self._rich(para, part, font_size, bold=(j % 2 == 1))

        if widths:
            self._fix_table_layout(t, widths)
        # 表后留白
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    @staticmethod
    def _fix_table_layout(t, widths: list[float]):
        """把列宽真正写死：python-docx 只设 cell.width 时 Word 仍会按内容重排。"""
        tbl = t._tbl
        tblPr = tbl.tblPr

        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)

        tblW = OxmlElement("w:tblW")
        tblW.set(qn("w:type"), "dxa")
        tblW.set(qn("w:w"), str(int(sum(widths) * 567)))
        tblPr.append(tblW)

        grid = tbl.find(qn("w:tblGrid"))
        if grid is not None:
            cols = grid.findall(qn("w:gridCol"))
            for gc, w in zip(cols, widths):
                gc.set(qn("w:w"), str(int(w * 567)))

        for row in t.rows:
            trPr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trPr.append(cant)
            for cell, w in zip(row.cells, widths):
                cell.width = Cm(w)

        # 表头跨页重复
        trPr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        trPr.append(th)

    def page_break(self):
        self.doc.add_page_break()

    def footer_page_number(self):
        footer = self.doc.sections[0].footer
        para = footer.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Pt(0)
        run = para.add_run()
        _set_run_fonts(run, BODY_CN, BODY_EN, 9, color=RGBColor(120, 120, 120))
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = " PAGE "
        fld_sep = OxmlElement("w:fldChar")
        fld_sep.set(qn("w:fldCharType"), "separate")
        txt = OxmlElement("w:t")
        txt.text = "1"
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        for el in (fld_begin, instr, fld_sep, txt, fld_end):
            run._r.append(el)

    def save(self, path: pathlib.Path):
        self.doc.save(str(path))
        print("saved:", path)
