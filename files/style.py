"""One look for all Excel files: Arial, dark ink, peach headings, and yellow cells for everything that a reader may change."""

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

from people.paths import SITE

OUT = SITE / "files"
INK, PEACH, PALE, MIST, TEAL, VIOLET, ROSE, ROSE_SOFT, TEAL_SOFT = "2B1840", "FFD0AE", "FFF1E6", "F7F3FA", "09A198", "553CAC", "DD1B51", "FDE0E8", "D7F1EE"
COUNT, CHANGE, SHARE = "#,##0", "+#,##0;-#,##0;0", "0.0%"
thin = Side(style="thin", color="D9CFE2")


def font(size=10, color=INK, **more):
    return Font(name="Arial", size=size, color=color, **more)


def fill(color):
    return PatternFill("solid", fgColor=color)


def put(ws, ref, value, fmt=None, wrap=False, side="left", **look):
    c = ws[ref]
    c.value, c.font = value, font(**look)
    c.alignment = Alignment(vertical="top" if wrap else "center", wrap_text=wrap, horizontal=side, indent=0 if side == "center" else 1)
    if fmt:
        c.number_format = fmt
    return c


def entry(ws, ref, value, fmt=None):
    """A cell for the reader to change: blue on yellow."""
    c = put(ws, ref, value, fmt, color="0000FF", bold=True, size=12)
    c.fill, c.border = fill("FFFF99"), Border(left=thin, right=thin, top=thin, bottom=thin)
    return c


def title(ws, text, about=""):
    ws.sheet_view.showGridLines = False
    put(ws, "A1", text, size=18, bold=True)
    ws.row_dimensions[1].height = 34
    if about:
        put(ws, "A2", about, color="564569")
        ws.row_dimensions[2].height = 20


def head(ws, row, names, col=1, height=34, right=""):
    """The heading of a table. Columns with numbers, given by their letters, have their heading on the right."""
    for i, name in enumerate(names):
        c = ws.cell(row, col + i, name)
        c.font, c.fill, c.border = font(bold=True), fill(PEACH), Border(bottom=Side(style="medium", color=INK))
        c.alignment = Alignment(vertical="center", wrap_text=True, horizontal="right" if L(col + i) in right else "left", indent=1)
    ws.row_dimensions[row].height = height


def widths(ws, *sizes):
    for i, w in enumerate(sizes, 1):
        ws.column_dimensions[L(i)].width = w


def lines(ws, first, last, cols, height=19):
    """Thin lines under the rows of a table, and one font for every cell."""
    for r in range(first, last + 1):
        if height and ws.row_dimensions[r].height is None:
            ws.row_dimensions[r].height = height
    for row in ws.iter_rows(min_row=first, max_row=last, max_col=cols):
        for c in row:
            c.border = Border(bottom=thin)
            if not c.font or c.font.name != "Arial":
                c.font = font()


def printing(ws, wide=True, repeat=None):
    ws.page_setup.orientation = "landscape" if wide else "portrait"
    ws.page_setup.paperSize = 9
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddFooter.left.text = "Everyone Accounted For"
    ws.oddFooter.right.text = "Page &P of &N"
    if repeat:
        ws.print_title_rows = f"{repeat}:{repeat}"


def save(wb, name, about):
    OUT.mkdir(parents=True, exist_ok=True)
    wb.properties.creator = wb.properties.lastModifiedBy = "Amrin Barata"
    wb.properties.title = about
    for ws in wb:
        ws.sheet_view.zoomScale = 110
    wb.save(OUT / name)
    print(name, "written")
