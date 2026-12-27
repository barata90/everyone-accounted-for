"""One look for all Word documents: A4, Arial, dark ink, peach headings in tables, and a page number on every page."""

import io

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

from people.paths import SITE

INK, SOFT = RGBColor(0x2B, 0x18, 0x40), RGBColor(0x56, 0x45, 0x69)
WIDTH = 16.6  # centimetres between the margins


def shade(cell, color):
    x = OxmlElement("w:shd")
    for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", color)):
        x.set(qn(k), v)
    cell._tc.get_or_add_tcPr().append(x)


def edges(table, inside=True):
    x = OxmlElement("w:tblBorders")
    for side in ("top", "bottom", "insideH"):
        e = OxmlElement(f"w:{side}")
        for k, v in (("w:val", "single" if inside or side != "insideH" else "nil"), ("w:sz", "4"), ("w:space", "0"), ("w:color", "C9BCD4")):
            e.set(qn(k), v)
        x.append(e)
    table._tbl.tblPr.append(x)
    room = OxmlElement("w:tblCellMar")
    for side, w in (("top", 70), ("left", 100), ("bottom", 70), ("right", 100)):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:w"), str(w))
        e.set(qn("w:type"), "dxa")
        room.append(e)
    table._tbl.tblPr.append(room)


class Paper:
    def __init__(self, title: str, about: str, facts: list[tuple[str, str]]):
        self.d = d = Document()
        s = d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.2)
        s.top_margin, s.bottom_margin = Cm(2), Cm(2)
        self.fonts()
        d.core_properties.title, d.core_properties.author, d.core_properties.subject, d.core_properties.comments = title, "Amrin Barata", about, ""
        d.core_properties.last_modified_by = "Amrin Barata"
        t = d.add_paragraph(title, style="Title")
        t.paragraph_format.space_after = Pt(4)
        a = d.add_paragraph(about)
        a.runs[0].font.size, a.runs[0].font.color.rgb = Pt(13), SOFT
        a.paragraph_format.space_after = Pt(12)
        self.table(None, facts, [3.6, WIDTH - 3.6], first_bold=True)
        self.foot(title)

    def fonts(self):
        for name, size, before, after in (
            ("Normal", 11, 0, 7),
            ("Title", 26, 0, 4),
            ("Heading 1", 18, 20, 8),
            ("Heading 2", 13.5, 14, 5),
            ("List Number", 11, 0, 4),
            ("List Bullet", 11, 0, 4),
        ):
            st = self.d.styles[name]
            st.font.name, st.font.size, st.font.color.rgb = "Arial", Pt(size), INK
            st.font.bold = name.startswith(("Title", "Heading"))
            fonts = st.element.get_or_add_rPr().get_or_add_rFonts()
            for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(qn(k), "Arial")
            for k in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
                fonts.attrib.pop(qn(k), None)
            f = st.paragraph_format
            f.space_before, f.space_after, f.line_spacing = Pt(before), Pt(after), 1.15
            if name.startswith("Heading"):
                f.keep_with_next = True
        for border in self.d.styles["Title"].element.findall(".//" + qn("w:pBdr")):
            border.getparent().remove(border)

    def foot(self, title):
        p = self.d.sections[0].footer.paragraphs[0]
        p.add_run(f"{title}   |   Page ")
        for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
            r = p.add_run()
            x = OxmlElement("w:fldChar" if kind else "w:instrText")
            if kind:
                x.set(qn("w:fldCharType"), kind)
            else:
                x.text = text
            r._r.append(x)
        for r in p.runs:
            r.font.size, r.font.color.rgb = Pt(9), SOFT

    # ---- parts
    def h1(self, text, new_page=False):
        p = self.d.add_heading(text, 1)
        p.paragraph_format.page_break_before = new_page

    def h2(self, text):
        self.d.add_heading(text, 2)

    def p(self, text, soft=False, keep=False):
        p = self.d.add_paragraph()
        self.rich(p, text)
        p.paragraph_format.keep_with_next = keep
        if soft:
            for r in p.runs:
                r.font.color.rgb = SOFT
        return p

    @staticmethod
    def rich(p, text, size=None):
        """**Bold** parts are the only format in the texts."""
        for i, part in enumerate(str(text).split("**")):
            if part:
                r = p.add_run(part)
                r.bold = True if i % 2 else None
                if size:
                    r.font.size = Pt(size)

    def steps(self, items):
        """A numbered list that starts at one again."""
        numbering = self.d.part.numbering_part.numbering_definitions._numbering
        style = self.d.styles["List Number"].element.pPr.numPr.numId.val
        abstract = next(n for n in numbering.num_lst if n.numId == style).abstractNumId.val
        num = numbering.add_num(abstract)
        num.add_lvlOverride(ilvl=0).add_startOverride(1)
        for x in items:
            p = self.d.add_paragraph(style="List Number")
            self.rich(p, x)
            p._p.get_or_add_pPr().get_or_add_numPr().get_or_add_numId().val = num.numId
            p.paragraph_format.keep_together = True

    def bullets(self, items):
        for x in items:
            self.rich(self.d.add_paragraph(style="List Bullet"), x)

    def table(self, head, rows, widths, first_bold=False, size=10):
        t = self.d.add_table(rows=0, cols=len(widths))
        t.alignment, t.autofit = WD_TABLE_ALIGNMENT.LEFT, False
        edges(t)
        every = ([head] if head else []) + list(rows)
        for r, row in enumerate(every):
            cells = t.add_row().cells
            top = bool(head) and r == 0
            for i, (c, v, w) in enumerate(zip(cells, row, widths, strict=True)):
                c.width = Cm(w)
                p = c.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                # a short table stays on one page
                p.paragraph_format.keep_with_next = len(every) <= 10 and r < len(every) - 1
                self.rich(p, v, size)
                if top or (first_bold and i == 0):
                    for run in p.runs:
                        run.bold = True
                if top:
                    shade(c, "FFD0AE")
            pr = t.rows[-1]._tr.get_or_add_trPr()
            pr.append(OxmlElement("w:cantSplit"))
            if top:
                pr.append(OxmlElement("w:tblHeader"))
        grid = t._tbl.tblGrid.findall(qn("w:gridCol"))
        for g, w in zip(grid, widths, strict=True):
            g.set(qn("w:w"), str(int(w * 567)))
        self.gap()
        return t

    def note(self, text, color="FFF1E6"):
        t = self.d.add_table(rows=1, cols=1)
        t.autofit = False
        c = t.rows[0].cells[0]
        c.width = Cm(WIDTH)
        shade(c, color)
        for i, line in enumerate(text if isinstance(text, list) else [text]):
            p = c.paragraphs[0] if i == 0 else c.add_paragraph()
            p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(4), Pt(4)
            self.rich(p, line)
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        self.gap()

    def gap(self):
        p = self.d.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 0.7

    def pic(self, name, alt, width=WIDTH):
        out = io.BytesIO()
        Image.open(SITE / "img" / name).convert("RGB").save(out, "PNG")
        out.seek(0)
        p = self.d.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(out, width=Cm(width))
        shape = p._p.find(".//" + qn("wp:docPr"))
        shape.set("descr", alt)
        shape.set("name", name.split(".")[0])
        c = self.d.add_paragraph()
        r = c.add_run(alt)
        r.font.size, r.font.color.rgb = Pt(9.5), SOFT

    def page(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def save(self, name):
        (SITE / "files").mkdir(parents=True, exist_ok=True)
        self.d.save(SITE / "files" / name)
        print(name, "written")
