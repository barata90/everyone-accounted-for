"""Compare two employee lists in Excel: paste last month and this month, and every difference gets a reason.

It works without any other system, which makes it the first thing that I would give to a unit. The people in the
example are invented. The formulas also run in old versions of Excel.
"""

import datetime as dt
import random

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment

from .style import CHANGE, COUNT, MIST, PALE, ROSE, ROSE_SOFT, TEAL_SOFT, entry, fill, font, head, lines, printing, put, save, title, widths

FIRST, LAST = 6, 1005  # room for 1,000 people on each list
UNITS = ["Finance", "Operations", "People Services", "Technology", "Customer Care", "Legal"]
JOBS = ["Analyst", "Specialist", "Team Leader", "Coordinator", "Engineer", "Adviser", "Assistant"]
A, B = "'Last month'", "'This month'"
OUT_, IN_ = "'Leaving records'", "'Joining records'"
rng = lambda sheet, col: f"{sheet}!${col}${FIRST}:${col}${LAST}"  # noqa: E731


def example():
    """260 invented people, with every kind of difference that happens in real life."""
    pick = random.Random(2027)
    staff = [[f"E{10400 + i * 7}", pick.choice(UNITS), pick.choice(JOBS), dt.date(2026, 11, 1) - dt.timedelta(days=pick.randint(40, 6200))] for i in range(260)]
    before = [list(x) for x in staff]
    after = [list(x) for x in staff]
    order = pick.sample(range(260), 60)
    left, last_day, silent, moved = order[:9], order[9:13], order[13:16], order[16:23]
    leaving = [[staff[i][0], dt.date(2026, 11, pick.randint(3, 27)), pick.choice(["Own wish", "Retired", "End of contract"])] for i in left]
    leaving += [[staff[i][0], dt.date(2026, 10, 31), "Retired"] for i in last_day]
    for i in moved:
        after[i][1] = pick.choice([u for u in UNITS if u != staff[i][1]])
    for i in silent:
        after[i][1] = before[i][1] = "Customer Care"
    joining, new = [], []
    for k in range(11):
        person = [f"E{12600 + k * 7}", pick.choice(UNITS), pick.choice(JOBS), dt.date(2026, 11, pick.choice([2, 9, 16, 23]))]
        new.append(person)
        if k < 9:
            joining.append([person[0], person[3]])
    after = [x for i, x in enumerate(after) if i not in {*left, *last_day, *silent}] + new
    after.insert(40, list(after[31]))  # the same person twice
    after.insert(120, list(after[88]))
    pick.shuffle(after)
    return before, after, leaving, joining


def write():
    before, after, leaving, joining = example()
    wb = Workbook()
    out, last, this, left, joined = wb.active, *(wb.create_sheet(n) for n in ("Last month", "This month", "Leaving records", "Joining records"))
    out.title = "Result"

    # ---- the four lists
    for ws, rows, text, names in (
        (last, before, "Last month", ["Employee number", "Unit", "Job", "Start date", "What happened", "Unit now"]),
        (this, after, "This month", ["Employee number", "Unit", "Job", "Start date", "What happened", "Unit before"]),
        (left, leaving, "Leaving records", ["Employee number", "Last day", "Reason", "Found in last month's list?"]),
        (joined, joining, "Joining records", ["Employee number", "First day", "Found in this month's list?"]),
    ):
        title(ws, text, "Paste your own list into the yellow columns, from row 6 on. Up to 1,000 people. The other columns are formulas.")
        head(ws, 5, names)
        own = 4 if ws in (last, this) else 3 if ws is left else 2
        for r in range(FIRST, LAST + 1):
            row = rows[r - FIRST] if r - FIRST < len(rows) else [None] * own
            for c, v in enumerate(row, 1):
                cell = ws.cell(r, c, v)
                cell.font, cell.fill, cell.alignment = font(color="0000FF"), fill("FFFFE5"), Alignment(horizontal="left", indent=1)
                if isinstance(v, dt.date) or (c == 4 and own == 4) or (c == 2 and own < 4):
                    cell.number_format = "d mmm yyyy"
        ws.freeze_panes = "B6"
        printing(ws, repeat=5)
    for r in range(FIRST, LAST + 1):
        last[f"E{r}"] = (f'=IF(A{r}="","",IF(COUNTIF(A${FIRST}:A{r},A{r})>1,"Twice in the list",IF(COUNTIF({rng(B, "A")},A{r})>0,IF(F{r}=B{r},"Stayed","Moved to another unit"),'
                         f'IF(COUNTIF({rng(OUT_, "A")},A{r})=0,"Gone without a record",IF(INDEX({rng(OUT_, "B")},MATCH(A{r},{rng(OUT_, "A")},0))<=Result!$C$5,"Left on the last day of last month","Left")))))')  # fmt: skip
        last[f"F{r}"] = f'=IF(A{r}="","",IFERROR(INDEX({rng(B, "B")},MATCH(A{r},{rng(B, "A")},0)),""))'
        this[f"E{r}"] = (f'=IF(A{r}="","",IF(COUNTIF(A${FIRST}:A{r},A{r})>1,"Twice in the list",IF(COUNTIF({rng(A, "A")},A{r})>0,IF(F{r}=B{r},"Stayed","Moved from another unit"),'
                         f'IF(COUNTIF({rng(IN_, "A")},A{r})>0,"Joined","Here without a record"))))')  # fmt: skip
        this[f"F{r}"] = f'=IF(A{r}="","",IFERROR(INDEX({rng(A, "B")},MATCH(A{r},{rng(A, "A")},0)),""))'
        left[f"D{r}"] = f'=IF(A{r}="","",IF(COUNTIF({rng(A, "A")},A{r})>0,IF(COUNTIF({rng(B, "A")},A{r})>0,"Has a record, but is still here","Yes"),"No"))'
        joined[f"C{r}"] = f'=IF(A{r}="","",IF(COUNTIF({rng(B, "A")},A{r})>0,"Yes","No"))'
        for ws, cs in ((last, "EF"), (this, "EF"), (left, "D"), (joined, "C")):
            for c in cs:
                ws[f"{c}{r}"].font, ws[f"{c}{r}"].alignment = font(), Alignment(horizontal="left", indent=1)
    for ws in (last, this):
        ws.conditional_formatting.add(
            f"E{FIRST}:F{LAST}",
            FormulaRule(
                formula=[f'OR($E{FIRST}="Gone without a record",$E{FIRST}="Here without a record",$E{FIRST}="Twice in the list")'],
                fill=fill(ROSE_SOFT),
                font=font(color=ROSE, bold=True),
            ),
        )
        ws.conditional_formatting.add(f"E{FIRST}:F{LAST}", FormulaRule(formula=[f'LEFT($E{FIRST},5)="Moved"'], fill=fill(PALE)))
        widths(ws, 20, 22, 18, 16, 36, 22)
    left.conditional_formatting.add(
        f"D{FIRST}:D{LAST}", FormulaRule(formula=[f'OR($D{FIRST}="No",$D{FIRST}="Has a record, but is still here")'], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True))
    )
    joined.conditional_formatting.add(f"C{FIRST}:C{LAST}", FormulaRule(formula=[f'$C{FIRST}="No"'], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    widths(left, 20, 16, 24, 36)
    widths(joined, 20, 16, 34)

    # ---- the result
    title(out, "Two lists, and a reason for every difference", "Paste your lists into the next four sheets. This page needs no work, except for the yellow cell.")
    put(out, "B5", "Last day of last month", bold=True)
    entry(out, "C5", dt.date(2026, 10, 31), "d mmm yyyy")
    put(out, "D5", "It separates people who left on that day: they are still in last month's list.", color="564569")
    head(out, 7, ["", "Step", "People", "What to do", *[""] * 7], right="C")
    steps = [
        ("Last month's list", f"=COUNTA({rng(A, 'A')})", COUNT, "The starting point."),
        ("Left", f'=-COUNTIF({rng(A, "E")},"Left")', CHANGE, "Nothing. A record explains them."),
        ("Left on the last day of last month", f'=-COUNTIF({rng(A, "E")},"Left on the last day of last month")', CHANGE, "Say in your report whether they still count in last month."),
        ("Gone without a record", f'=-COUNTIF({rng(A, "E")},"Gone without a record")', CHANGE, "Ask the unit: did they leave, or is the list incomplete?"),
        ("Twice in last month's list", f'=-COUNTIF({rng(A, "E")},"Twice in the list")', CHANGE, "Correct last month's number."),
        ("Joined", f'=COUNTIF({rng(B, "E")},"Joined")', CHANGE, "Nothing. A record explains them."),
        ("Here without a record", f'=COUNTIF({rng(B, "E")},"Here without a record")', CHANGE, "Ask for the joining records."),
        ("Twice in this month's list", f'=COUNTIF({rng(B, "E")},"Twice in the list")', CHANGE, "Count each person once, and tell the sender of the list."),
        ("This month's list", f"=COUNTA({rng(B, 'A')})", COUNT, "Compare it with the check below."),
    ]  # fmt: skip
    for i, (name, formula, fmt, do) in enumerate(steps, 8):
        ends = i in (8, 16)
        put(out, f"B{i}", name, bold=ends)
        put(out, f"C{i}", formula, fmt, bold=ends, side="right")
        put(out, f"D{i}", do, color="564569")
    lines(out, 8, 16, 11)
    for c in "ABCDEFGHIJK":
        out[f"{c}8"].fill = out[f"{c}16"].fill = fill(MIST)
    put(out, "B17", "Check: the steps minus the list", color="564569")
    put(out, "C17", "=SUM(C8:C15)-C16", COUNT, side="right")
    put(out, "D17", '=IF(C17=0,"It adds up. Every difference has a reason.","It does not add up. Look for empty lines or spaces in the employee numbers.")', bold=True)
    out.conditional_formatting.add("C17:K17", FormulaRule(formula=["$C$17<>0"], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    out.conditional_formatting.add("C17:K17", FormulaRule(formula=["$C$17=0"], fill=fill(TEAL_SOFT)))
    put(out, "B19", "In one sentence", bold=True)
    out.merge_cells("C19:K19")
    put(
        out,
        "C19",
        '="The list went from "&C8&" to "&C16&" people. "&(C13-C9-C10)&" people joined or left with a record, "&COUNTIF('
        + rng(A, "E")
        + ',"Moved to another unit")&" moved to another unit, and "&(C14-C11)&" need a question to the unit. The real number of people is "&(C16-C15)&"."',
        wrap=True,
        size=11,
    )
    out["C19"].fill = fill(PALE)
    out.row_dimensions[19].height = 50

    put(out, "B22", "By unit", bold=True, size=14)
    head(out, 23, ["", "Unit", "Last month", "Joined", "Left", "Moved in", "Moved out", "Without a record", "Twice", "This month", "Check"], right="CDEFGHIJ")
    for i, u in enumerate([*UNITS, None, None], 24):
        c = entry(out, f"B{i}", u)
        c.font = font(color="0000FF", bold=True)
        n = lambda sheet, col, word: f'COUNTIFS({rng(sheet, "B")},$B{i},{rng(sheet, col)},"{word}")'  # noqa: B023, E731
        cells = {
            "C": f"COUNTIF({rng(A, 'B')},$B{i})", "D": n(B, "E", "Joined"), "E": f"-{n(A, 'E', 'Left*')}", "F": n(B, "E", "Moved*"), "G": f"-{n(A, 'E', 'Moved*')}",
            "H": f"{n(B, 'E', 'Here*')}-{n(A, 'E', 'Gone*')}", "I": f"{n(B, 'E', 'Twice*')}-{n(A, 'E', 'Twice*')}", "J": f"COUNTIF({rng(B, 'B')},$B{i})",
        }  # fmt: skip
        for col, formula in cells.items():
            put(out, f"{col}{i}", f'=IF($B{i}="","",{formula})', COUNT if col in "CJ" else CHANGE, side="right")
        put(out, f"K{i}", f'=IF($B{i}="","",IF(SUM(C{i}:I{i})=J{i},"Adds up","Look again"))')
    lines(out, 24, 31, 11)
    put(out, "B32", '=IF(SUM(C24:C31)=C8,"All units of the list are in this table.","At least one unit is missing in this table. Add its name in a yellow cell.")', color="564569")
    put(out, "B35", "People to ask about", bold=True, size=14)
    put(out, "D35", "Employee numbers only. Send this list through a protected channel, never in an open message.", color="564569")
    head(out, 36, ["", "Employee number", "Unit", "The question", *[""] * 7])
    row = f"ROW({rng(A, 'A')})"
    for i in range(1, 11):
        r = 36 + i
        k = f'SUMPRODUCT(SMALL(({rng(A, "E")}<>"Gone without a record")*100000+{row},{i}))'
        put(out, f"B{r}", f'=IF({i}>-$C$11,"",INDEX({A}!$A:$A,{k}))', bold=True)
        put(out, f"C{r}", f'=IF(B{r}="","",INDEX({rng(A, "B")},MATCH(B{r},{rng(A, "A")},0)))')
        put(out, f"D{r}", f'=IF(B{r}="","","Did this person leave, and on which day? If not: why is the person not in the list?")')
    lines(out, 37, 46, 11)
    for r in (5, *range(7, 18), 35, *range(36, 47)):
        out.merge_cells(f"D{r}:K{r}")
    widths(out, 3, 40, 22, 13, 13, 13, 13, 17, 13, 14, 15)
    out.freeze_panes = "A5"
    printing(out)
    out.page_setup.fitToHeight = 1
    save(wb, "compare-two-lists.xlsx", "Compare two employee lists")


if __name__ == "__main__":
    write()
