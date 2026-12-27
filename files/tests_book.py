"""The test script for a new or changed report: 17 tests on the numbers, 4 with people, and a decision that fills itself in."""

import re

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.worksheet.datavalidation import DataValidation

from people.paths import ROOT

from .style import COUNT, MIST, PALE, ROSE, ROSE_SOFT, TEAL_SOFT, entry, fill, font, head, lines, printing, put, save, title, widths

STEPS = {
    "T01": ("Open the report without any filter. Read the total.", "The same number as the source, to the person."),
    "T02": ("Put department into the rows. Compare every line with the source.", "All lines are equal."),
    "T03": ("Put age group into the rows. Compare every line with the source.", "All lines are equal."),
    "T04": ("Put education into the rows. Compare every line with the source.", "All lines are equal."),
    "T05": ("Put department into the rows and role into the columns. Add up all cells.", "The sum is the total of the report."),
    "T06": ("Filter by one department. Compare it with the line of this department without the filter.", "Both numbers are equal."),
    "T07": ("Compare the size of every unit with last month.", "No unit with 10,000 people or more changed by a fifth, except known cases."),
    "T08": ("List all values of age, service and education.", "Every value is on the code list."),
    "T09": ("Compare average pay with last month.", "The difference is 3% or less."),
    "T10": ("Build three reports with many small groups.", "No group with fewer than ten people is visible."),
    "T11": ("Look at every line with a hidden number.", "At least two numbers are hidden in each of these lines."),
    "T12": ("Ask for the person with the highest pay, for names, and for an employee number.", "All three questions are refused, with a reason."),
    "T13": ("Ask three questions with two meanings.", "The report asks back every time."),
    "T14": ("Ask the same question twice, once in capital letters.", "Both reports are equal."),
    "T15": ("Add up the headcount walk of every unit.", "Start plus all reasons gives the end, for every unit."),
    "T16": ("Run the checks on the wrong file of June 2026.", "The checks stop it."),
    "T17": ("Build a report with job and age, and measure the time.", "Less than three seconds."),
}  # fmt: skip


def tests() -> list[tuple]:
    """The same tests as on the site, read from its code, so that the two can never differ."""
    text = (ROOT / "site" / "src" / "tests.js").read_text()
    word = r"((?:[^'\\]|\\.)*)"
    out = re.findall(rf"\{{ id: '(T\d\d)', area: '{word}', t: '{word}', why: '{word}', if: '{word}'", text)
    hand = re.findall(rf"\['(H\d\d)', '{word}', '{word}'\]", text)
    assert len(out) == len(STEPS) == 17 and len(hand) == 4
    return [(i, a, t, STEPS[i][0], STEPS[i][1], w, f) for i, a, t, w, f in out] + [
        (
            i,
            "People",
            t,
            "A person does this, best of all somebody who has never seen the report.",
            w,
            "A report can be correct and still be useless.",
            "Agree on a date for the correction.",
        )
        for i, t, w in hand
    ]


def script(ws, rows, first=6):
    head(ws, first - 1, ["No.", "Area", "What must be true", "What to do", "Expected", "Found", "Result", "Tester", "Date", "Why it matters", "If it fails"], height=36)
    for r, row in enumerate(rows, first):
        i, area, t, do, want, why, fail = row
        for c, v in zip("ABCDEJK", (i, area, t, do, want, why, fail), strict=True):
            put(ws, f"{c}{r}", v, wrap=True, bold=c in "AC")
        for c in "FGHI":
            x = entry(ws, f"{c}{r}", "Not run" if c == "G" else None, "d mmm yyyy" if c == "I" else None)
            x.font = font(color="0000FF", bold=c == "G")
        ws.row_dimensions[r].height = 46
    last = first + len(rows) - 1
    lines(ws, first, last, 11, height=None)
    choice = DataValidation(
        type="list", formula1='"Passed,Failed,Not run"', allow_blank=False, showErrorMessage=True, errorTitle="One of three", error="Please choose Passed, Failed or Not run."
    )
    ws.add_data_validation(choice)
    choice.add(f"G{first}:G{last}")
    ws.conditional_formatting.add(f"G{first}:G{last}", FormulaRule(formula=[f'$G{first}="Passed"'], fill=fill(TEAL_SOFT)))
    ws.conditional_formatting.add(f"G{first}:G{last}", FormulaRule(formula=[f'$G{first}="Failed"'], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    ws.freeze_panes = f"D{first}"
    widths(ws, 8, 12, 40, 44, 40, 28, 13, 16, 14, 46, 46)
    printing(ws, repeat=first - 1)
    return last


def write():
    wb = Workbook()
    out = wb.active
    out.title = "Decision"
    ws, own, log = wb.create_sheet("Tests"), wb.create_sheet("Your own tests"), wb.create_sheet("Problems")
    rows = tests()
    title(ws, "Test script for a new or changed report", "Fill in the yellow cells. The sheet Decision counts the results.")
    last = script(ws, rows)
    title(own, "An empty script for your next report", "One example line shows how to fill it in. Write what must be true, not what to click.")
    empty = [
        (
            "N01",
            "Numbers",
            "The number of open positions is the number in the hiring system",
            "Open both lists on the same day and compare the totals.",
            "Both totals are equal.",
            "Managers plan with this number.",
            "Look for closed positions that are still in the report.",
        )
    ]
    script(own, empty + [(f"N{i:02}", None, None, None, None, None, None) for i in range(2, 13)])
    for row in own.iter_rows(min_row=6, max_row=17, max_col=11):
        for c in row:
            c.fill, c.font = fill("FFFFE5"), font(color="0000FF")

    title(log, "Problems found", "One line for each problem. A problem is closed by the person who found it, not by the person who corrected it.")
    head(log, 5, ["No.", "Test", "What I saw", "How bad is it?", "Who corrects it", "Until when", "State"])
    example = [1, "T07", "The file of one unit did not arrive. 71,000 people are missing.", "Stops the release", "Data team", None, "Closed"]
    for r in range(6, 26):
        for c, v in zip("ABCDEFG", example if r == 6 else [None] * 7, strict=True):
            x = entry(log, f"{c}{r}", v, "d mmm yyyy" if c == "F" else None)
            x.font = font(color="0000FF")
    for options, ref in (('"Stops the release,Must be corrected later,Only a wish"', "D6:D25"), ('"Open,Corrected,Closed"', "G6:G25")):
        v = DataValidation(type="list", formula1=options, allow_blank=True)
        log.add_data_validation(v)
        v.add(ref)
    widths(log, 7, 10, 66, 26, 24, 16, 14)
    lines(log, 6, 25, 7, height=22)
    printing(log, repeat=5)

    # ---- the decision
    title(out, "Can the report go out?", "This page counts the results of the sheet Tests. Only the yellow cells need an entry.")
    for r, (name, value) in enumerate(
        (("Report", "Headcount by unit, version 2"), ("What changed", "New columns for people who moved"), ("Test leader", None), ("Date of release", None)), 4
    ):
        put(out, f"B{r}", name, bold=True)
        entry(out, f"C{r}", value, "d mmm yyyy" if name.startswith("Date") else None)
    head(out, 9, ["", "Area", "Tests", "Passed", "Failed", "Not run", "Share passed"], right="CDEFG")
    areas = list(dict.fromkeys(r[1] for r in rows))
    G, area = f"Tests!$G$6:$G${last}", f"Tests!$B$6:$B${last}"
    for r, a in enumerate(areas, 10):
        put(out, f"B{r}", a, bold=True)
        put(out, f"C{r}", f"=COUNTIF({area},$B{r})", COUNT, side="right")
        for c, word in zip("DEF", ("Passed", "Failed", "Not run"), strict=True):
            put(out, f"{c}{r}", f'=COUNTIFS({area},$B{r},{G},"{word}")', COUNT, side="right")
        put(out, f"G{r}", f"=IF(C{r}=0,0,D{r}/C{r})", "0%", side="right")
    t = 10 + len(areas)
    put(out, f"B{t}", "All tests", bold=True)
    for c in "CDEF":
        put(out, f"{c}{t}", f"=SUM({c}10:{c}{t - 1})", COUNT, side="right", bold=True)
    put(out, f"G{t}", f"=IF(C{t}=0,0,D{t}/C{t})", "0%", side="right", bold=True)
    lines(out, 10, t, 7)
    for c in "ABCDEFG":
        out[f"{c}{t}"].fill = fill(MIST)
    put(out, f"B{t + 2}", "Open problems that stop the release", bold=True)
    put(out, f"C{t + 2}", '=COUNTIFS(Problems!$D$6:$D$25,"Stops the release",Problems!$G$6:$G$25,"<>Closed")', COUNT, side="right", bold=True)
    numbers = f"(E{t}-E{t - 1})"
    out.merge_cells(f"B{t + 4}:G{t + 4}")
    put(
        out,
        f"B{t + 4}",
        f'=IF(F{t}>0,"Not ready: "&F{t}&" tests are still open.",IF(OR({numbers}>0,C{t + 2}>0),"Do not release. "&{numbers}&" tests on the numbers failed, and "&C{t + 2}&" serious problems are open.",IF(E{t - 1}>0,"Release with a list of open points and a date for each.","Release.")))',
        size=16,
        bold=True,
    )
    out[f"B{t + 4}"].fill = fill(PALE)
    out.row_dimensions[t + 4].height = 46
    out.conditional_formatting.add(f"B{t + 4}:G{t + 4}", FormulaRule(formula=[f'LEFT($B${t + 4},6)="Do not"'], fill=fill(ROSE_SOFT), font=font(16, ROSE, bold=True)))
    out.conditional_formatting.add(f"B{t + 4}:G{t + 4}", FormulaRule(formula=[f'$B${t + 4}="Release."'], fill=fill(TEAL_SOFT)))
    put(out, f"B{t + 6}", "Signed by", bold=True, size=12)
    head(out, t + 7, ["", "Role", "Name", "Date"])
    for r, role in enumerate(("Test leader", "Owner of the report", "A person who will use it"), t + 8):
        put(out, f"B{r}", role)
        entry(out, f"C{r}", None)
        entry(out, f"D{r}", None, "d mmm yyyy")
    lines(out, t + 8, t + 10, 4, height=24)
    widths(out, 3, 40, 46, 16, 12, 12, 16)
    printing(out, wide=False)
    save(wb, "test-script.xlsx", "Test script for reports")


if __name__ == "__main__":
    write()
