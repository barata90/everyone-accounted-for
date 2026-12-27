"""The monthly pack in Excel: choose a unit and a month, and every table, chart and sentence follows.

The numbers are the same protected numbers that the site shows. Everything on the first four sheets is a formula.
"""

import json

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.formatting.rule import DataBarRule, FormulaRule
from openpyxl.worksheet.datavalidation import DataValidation

from people.names import ORDER
from people.paths import DATA

from .style import CHANGE, COUNT, INK, MIST, PALE, ROSE, ROSE_SOFT, SHARE, TEAL, TEAL_SOFT, VIOLET, L, entry, fill, font, head, lines, printing, put, save, title, widths

MONTHS = 13
NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WORDS = {"publish": "Publish", "note": "Publish with a note", "hold": "Do not publish yet"}
long = lambda ym: f"{NAMES[int(ym[4:]) - 1]} {ym[:4]}"  # noqa: E731


def load(name):
    return json.loads((DATA / f"{name}.json").read_text())


def write():
    reasons, units, months = load("reasons"), load("units"), load("months")
    reasons["close"] = {
        "name": "At the end",
        "kind": "Headcount",
        "order": 99,
        "meaning": "Everybody in the file of this month.",
        "todo": "Compare it with the start, and read the reasons in between.",
    }
    cols = units["cols"]
    parts = sorted((k for k in reasons if k not in ("open", "close") and k in cols), key=lambda k: reasons[k]["order"])
    shown = months["months"][-MONTHS:]
    wb = Workbook()
    walk, ask, deps, past, data, words = (
        wb.active,
        wb.create_sheet("Units to ask"),
        wb.create_sheet("Departments"),
        wb.create_sheet("Months"),
        wb.create_sheet("Data"),
        wb.create_sheet("Definitions"),
    )
    walk.title = "Headcount walk"

    # ---- data: one line for every unit and month
    title(data, "Data", "One line for every unit and month. Small numbers of a department are added up in one line of their own.")
    names = ["Key", "Unit", "Department", "Month", "Start", *(reasons[p]["name"] for p in parts), "End", "Joining records", "Leaving records", "Not explained", "Order"]
    head(data, 4, names, height=48, right=[L(i) for i in range(5, 30)])
    row = 5
    where = {c: i for i, c in enumerate(cols)}
    twice_named = {}
    for ym in shown:
        for r in load(f"unit/{ym}")["rows"]:
            name, dep = units["names"][r[0]]
            name = f"{name}, {dep}" if r[0].endswith("~~") else name
            twice_named.setdefault(name, set()).add(r[0])
    label = lambda code: (lambda n, d: f"{n}, {d}" if code.endswith("~~") else f"{n} ({code})" if len(twice_named.get(n, ())) > 1 else n)(*units["names"][code])  # noqa: E731
    unexplained = [p for p in parts if reasons[p]["kind"] == "Not explained"]
    last_col = 5 + len(parts) + 5
    col = {
        "Start": 5,
        **{p: 6 + i for i, p in enumerate(parts)},
        "End": 6 + len(parts),
        "joins": 7 + len(parts),
        "leaves": 8 + len(parts),
        "open": 9 + len(parts),
        "order": last_col,
    }
    for ym in shown:
        for r in load(f"unit/{ym}")["rows"]:
            name = label(r[0])
            values = [
                f"{name}|{long(ym)}",
                name,
                units["names"][r[0]][1],
                long(ym),
                r[where["open"]],
                *(r[where[p]] for p in parts),
                r[where["close"]],
                r[where["sent_joined"]],
                r[where["sent_left"]],
            ]
            for i, v in enumerate(values, 1):
                c = data.cell(row, i, "under 10" if v is None else v)
                c.font = font(9)
                if i >= 5:
                    c.number_format = COUNT if i in (5, col["End"], col["joins"], col["leaves"]) else CHANGE
            data.cell(row, col["open"], "=" + "+".join(f"{L(col[p])}{row}" for p in unexplained)).number_format = CHANGE
            # the row number makes equal values different, so that every unit gets its own place in the list
            data.cell(
                row, col["order"], f"=IF(AND(D{row}='Headcount walk'!$C$5,COUNT({L(col['open'])}{row})=1),ABS({L(col['open'])}{row})+ROW()/1000000,0)"
            ).number_format = "0.000000"
            for k in ("open", "order"):
                data.cell(row, col[k]).font = font(9)
            row += 1
    end = row - 1
    data.freeze_panes = "E5"
    data.auto_filter.ref = f"A4:{L(last_col)}{end}"
    widths(data, 14, 44, 22, 17, *([12] * (last_col - 4)))
    span = lambda k: f"Data!${L(col[k])}$5:${L(col[k])}${end}"  # noqa: E731
    KEY, UNIT, DEP, MONTH = (f"Data!${c}$5:${c}${end}" for c in "ABCD")

    # ---- lists for the two choices, and the meaning of every word
    title(words, "Definitions", "What every word in this file means, and what to do when the number is large.")
    head(words, 4, ["Reason", "Kind", "What it means", "What to do"])
    for i, k in enumerate(["open", *parts, "close"], 5):
        x = reasons[k]
        for j, v in enumerate((x["name"], x["kind"], x["meaning"], x["todo"])):
            put(words, f"{'ABCD'[j]}{i}", v, wrap=True, bold=j == 0)
        words.row_dimensions[i].height = 44
    lines(words, 5, 5 + len(parts) + 1, 4)
    note = 5 + len(parts) + 3
    for i, text in enumerate([
        "Source: Federal Workforce Data, U.S. Office of Personnel Management, public domain. The people are real, and nobody is named.",
        "A reason with fewer than 10 people is not shown for a single unit. These people are counted in the line Small units and small numbers of the department, so every total stays exact.",
        "Missing and Away are known only when people come back. The newest month therefore has the largest open part, and later months can still change it.",
        "The formulas use functions that exist in Excel 2010 and later. The file contains no macros and no links to other files.",
    ]):  # fmt: skip
        put(words, f"A{note + i}", text, color="564569")
    widths(words, 40, 18, 62, 62)
    first_month = put(words, "F4", "Months in this file", bold=True).row + 1
    for i, ym in enumerate(reversed(shown)):
        put(words, f"F{first_month + i}", long(ym))
    put(words, "G4", "Units in this file", bold=True)
    every = sorted({label(r[0]) for ym in shown for r in load(f"unit/{ym}")["rows"]}, key=lambda s: (s.startswith("Small units"), s))
    for i, name in enumerate(["All units", *every]):
        put(words, f"G{first_month + i}", name)
    words.column_dimensions["F"].width, words.column_dimensions["G"].width = 22, 52

    # ---- the walk
    title(walk, "Why is this month's headcount different from last month's?", "Choose a unit and a month in the yellow cells. Everything else follows.")
    put(walk, "B4", "Unit", bold=True)
    put(walk, "B5", "Month", bold=True)
    entry(walk, "C4", "All units")
    entry(walk, "C5", "September 2026")
    for ref, source, text in (
        ("C4", f"Definitions!$G${first_month}:$G${first_month + len(every)}", "a unit"),
        ("C5", f"Definitions!$F${first_month}:$F${first_month + MONTHS - 1}", "a month"),
    ):
        v = DataValidation(type="list", formula1=f"={source}", allow_blank=False, showErrorMessage=True, errorTitle="Not in the list", error=f"Please choose {text} from the list.")
        walk.add_data_validation(v)
        v.add(ref)
    put(walk, "G3", "Line of the data sheet", color="72657F", size=9)
    put(walk, "G4", f'=IF($C$4="All units",0,IFERROR(MATCH($C$4&"|"&$C$5,{KEY},0),-1))', color="72657F", size=9)
    head(walk, 8, ["", "Reason", "People", "Size", "What it means"], right="CD")
    value = lambda k: f"=IF($G$4=0,SUMIFS({span(k)},{MONTH},$C$5),IF($G$4<0,0,N(INDEX({span(k)},$G$4))))"  # noqa: E731
    first = 9
    order = ["open", *parts, "close"]
    kinds = {"Joined": TEAL, "Left": VIOLET, "Moved": "CE7C11", "Not explained": ROSE, "Small numbers": "CFC5DA", "Headcount": INK}
    for i, k in enumerate(order):
        r = first + i
        x = reasons[k]
        walk[f"A{r}"].fill = fill(kinds[x["kind"]])
        put(walk, f"B{r}", x["name"], bold=k in ("open", "close"))
        put(walk, f"C{r}", value("Start" if k == "open" else "End" if k == "close" else k), COUNT if k in ("open", "close") else CHANGE, bold=k in ("open", "close"), side="right")
        if k not in ("open", "close"):
            # for everybody together, moves add up to zero and are not a reason for a change
            put(walk, f"D{r}", f"=IF($G$4=0,0,ABS(C{r}))" if k.startswith("moved") else f"=ABS(C{r})", COUNT, side="right", color="72657F")
        put(walk, f"E{r}", x["meaning"], color="564569", size=9)
    a, z = first + 1, first + len(parts)
    total = first + len(parts) + 1
    lines(walk, first, total, 5)
    for c in "BCDE":
        walk[f"{c}{first}"].fill = walk[f"{c}{total}"].fill = fill(MIST)
    put(walk, f"B{total + 1}", "Start plus all reasons minus end", color="564569")
    put(walk, f"C{total + 1}", f"=C{first}+SUM(C{a}:C{z})-C{total}", COUNT, side="right")
    put(
        walk,
        f"E{total + 1}",
        f'=IF($G$4<0,"This unit is not in the file of this month.",IF(C{total + 1}=0,"It adds up to the person.","Something is wrong. Do not use this page."))',
        bold=True,
        size=9,
    )
    walk.conditional_formatting.add(f"C{total + 1}:E{total + 1}", FormulaRule(formula=[f"$C${total + 1}<>0"], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    walk.conditional_formatting.add(f"D{a}:D{z}", DataBarRule(start_type="num", start_value=0, end_type="max", color=VIOLET, showValue=True))
    big = f"MATCH(MAX($D${a}:$D${z}),$D${a}:$D${z},0)"
    opened = "+".join(f"C{first + order.index(p)}" for p in unexplained)
    put(walk, "B6", "In one sentence", bold=True)
    walk.merge_cells("C6:E6")
    put(
        walk,
        "C6",
        f'=IF($G$4<0,$C$4&" is not in the file of "&$C$5&".","In "&$C$5&", "&IF($G$4=0,"everybody together",$C$4)&" went from "&TEXT(C{first},"#,##0")&" to "&TEXT(C{total},"#,##0")&" people. The largest reason is: "&INDEX($B${a}:$B${z},{big})&" ("&TEXT(INDEX($C${a}:$C${z},{big}),"+#,##0;-#,##0")&"). Not explained by any record: "&TEXT(ABS({opened}),"#,##0")&".")',
        wrap=True,
        size=11,
    )
    walk["C6"].fill = fill(PALE)
    walk.row_dimensions[6].height = 50
    put(walk, "B7", "What the checks say about the whole month", color="564569")
    put(walk, "C7", '=IFERROR(INDEX(Months!$I$5:$I$28,MATCH($C$5,Months!$A$5:$A$28,0)),"")', bold=True)
    chart = BarChart()
    chart.type, chart.style, chart.gapWidth = "bar", 10, 45
    chart.title = "Reasons for the change, in people"
    chart.add_data(Reference(walk, min_col=3, min_row=a, max_row=z), titles_from_data=False)
    chart.set_categories(Reference(walk, min_col=2, min_row=a, max_row=z))
    chart.series[0].graphicalProperties.solidFill = VIOLET
    chart.series[0].invertIfNegative = False
    for i, k in enumerate(parts):
        p = DataPoint(idx=i, invertIfNegative=False)
        p.graphicalProperties.solidFill = kinds[reasons[k]["kind"]]
        chart.series[0].dPt.append(p)
    chart.legend, chart.height, chart.width = None, 9.5, 27
    chart.y_axis.numFmt, chart.y_axis.majorGridlines = "#,##0", None
    chart.x_axis.scaling.orientation = "maxMin"
    chart.x_axis.tickLblPos = "low"
    finish(chart)
    walk.add_chart(chart, f"B{total + 4}")
    widths(walk, 2, 44, 36, 15, 104, 3, 22)
    walk.print_area = f"A1:E{total + 24}"
    walk.freeze_panes = "A9"
    printing(walk)
    walk.page_setup.fitToHeight = 1

    # ---- units to ask
    title(ask, "Which units should we ask first?", "The 20 units with the most people that no record explains, in the month of the first sheet.")
    put(ask, "A3", "=\"Month: \"&'Headcount walk'!$C$5", bold=True)
    head(
        ask, 5, ["Place", "Unit", "Department", "People at the start", "People at the end", "Not explained", "Share of the unit", "Leaving records", "The question"], right="DEFGH"
    )
    for i in range(1, 21):
        r = 5 + i
        at = f"MATCH(LARGE({span('order')},$A{r}),{span('order')},0)"
        put(ask, f"A{r}", i, side="center")
        put(ask, f"B{r}", f"=INDEX({UNIT},{at})", bold=True)
        put(ask, f"C{r}", f"=INDEX({DEP},{at})")
        for c, k, fmt in (("D", "Start", COUNT), ("E", "End", COUNT), ("F", "open", CHANGE), ("H", "leaves", COUNT)):
            put(ask, f"{c}{r}", f"=INDEX({span(k)},{at})", fmt, side="right")
        put(ask, f"G{r}", f"=IF(N(D{r})=0,0,ABS(F{r})/D{r})", SHARE, side="right")
        twice = f"N(INDEX({span('twice')},{at}))"
        put(
            ask,
            f"I{r}",
            f'=IF({twice}>=10,"Are people in your file twice?",IF(F{r}>=0,"Can you send the missing joining records?",IF(G{r}>=0.2,"Did your file arrive complete?","Can you send the missing leaving records?")))',
        )
    lines(ask, 6, 25, 9)
    ask.conditional_formatting.add("G6:G25", FormulaRule(formula=["$G6>=0.2"], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    widths(ask, 8, 48, 24, 15, 15, 15, 14, 14, 48)
    ask.freeze_panes = "A6"
    printing(ask, repeat=5)

    # ---- departments
    title(deps, "The same month for every department", "Moves inside a department add up to zero and are not shown.")
    put(deps, "A3", "=\"Month: \"&'Headcount walk'!$C$5", bold=True)
    head(
        deps,
        5,
        ["Department", "People at the start", "Joined", "Left", "Moved, net", "Not explained, with small numbers", "People at the end", "Change", "Change in percent", "Check"],
        right="BCDEFGHI",
        height=48,
    )
    present = [d for d in ORDER if any(units["names"][r[0]][1] == d for ym in shown for r in load(f"unit/{ym}")["rows"])]
    group = {kind: [p for p in parts if reasons[p]["kind"] == kind] for kind in ("Joined", "Left", "Moved", "Not explained")}
    one = lambda k, r: f"SUMIFS({span(k)},{DEP},$A{r},{MONTH},'Headcount walk'!$C$5)"  # noqa: E731
    rest = [p for p in parts if reasons[p]["kind"] not in group]
    for i, d in enumerate(present):
        r = 6 + i
        put(deps, f"A{r}", d, bold=True)
        put(deps, f"B{r}", "=" + one("Start", r), COUNT, side="right")
        for c, kind in zip("CDEF", group, strict=True):
            put(deps, f"{c}{r}", "=" + "+".join(one(p, r) for p in group[kind] + (rest if kind == "Not explained" else [])), CHANGE, side="right")
        put(deps, f"G{r}", "=" + one("End", r), COUNT, side="right")
        put(deps, f"H{r}", f"=G{r}-B{r}", CHANGE, side="right")
        put(deps, f"I{r}", f"=IF(B{r}=0,0,H{r}/B{r})", "+0.0%;-0.0%;0.0%", side="right")
        put(deps, f"J{r}", f'=IF(B{r}+SUM(C{r}:F{r})=G{r},"Adds up","Look again")')
    r = 6 + len(present)
    put(deps, f"A{r}", "Everybody", bold=True)
    for c in "BCDEFGH":
        put(deps, f"{c}{r}", f"=SUM({c}6:{c}{r - 1})", COUNT if c in "BG" else CHANGE, side="right", bold=True)
    put(deps, f"I{r}", f"=IF(B{r}=0,0,H{r}/B{r})", "+0.0%;-0.0%;0.0%", side="right", bold=True)
    put(deps, f"J{r}", f'=IF(B{r}+SUM(C{r}:F{r})=G{r},"Adds up","Look again")', bold=True)
    lines(deps, 6, r, 10)
    for c in "ABCDEFGHIJ":
        deps[f"{c}{r}"].fill = fill(MIST)
    deps.conditional_formatting.add(f"J6:J{r}", FormulaRule(formula=['$J6="Look again"'], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    deps.conditional_formatting.add(f"F6:F{r - 1}", FormulaRule(formula=["ABS($F6)>0.01*$B6"], fill=fill(ROSE_SOFT)))
    widths(deps, 26, 15, 13, 13, 13, 17, 15, 13, 14, 16)
    deps.freeze_panes = "B6"
    printing(deps, repeat=5)
    deps.page_setup.fitToHeight = 1

    # ---- months
    title(past, "Two years at a glance", "Best estimate: the file, plus people who were missing and came back within three months, minus people who were counted twice.")
    head(
        past,
        4,
        ["Month", "In the file", "Best estimate", "Joining records", "Leaving records", "Records say", "Difference", "Difference in percent", "What the checks say"],
        right="BCDEFGH",
    )
    at = [months["months"].index(m) for m in months["months"][-24:]]
    for i, k in enumerate(at):
        r = 5 + i
        put(past, f"A{r}", long(months["months"][k]), bold=True)
        put(past, f"B{r}", months["close"][k], COUNT, side="right")
        put(past, f"C{r}", months["best"][k], COUNT, side="right")
        put(past, f"D{r}", months["sent_joined"][k], COUNT, side="right")
        put(past, f"E{r}", months["sent_left"][k], COUNT, side="right")
        put(past, f"F{r}", f"={'B' + str(r - 1) if i else months['open'][k]}+D{r}-E{r}", COUNT, side="right")
        put(past, f"G{r}", f"=B{r}-F{r}", CHANGE, side="right")
        put(past, f"H{r}", f"=G{r}/F{r}", "+0.00%;-0.00%;0.00%", side="right")
        put(past, f"I{r}", WORDS[months["decision"][k]])
    lines(past, 5, 28, 9)
    past.conditional_formatting.add("H5:H28", FormulaRule(formula=["ABS($H5)>0.005"], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    past.conditional_formatting.add("I5:I28", FormulaRule(formula=['$I5="Publish"'], fill=fill(TEAL_SOFT)))
    past.conditional_formatting.add("I5:I28", FormulaRule(formula=['$I5="Do not publish yet"'], fill=fill(ROSE_SOFT), font=font(color=ROSE, bold=True)))
    chart = LineChart()
    chart.title, chart.height, chart.width = "People in the file and best estimate", 8.5, 26
    chart.add_data(Reference(past, min_col=2, max_col=3, min_row=4, max_row=28), titles_from_data=True)
    chart.set_categories(Reference(past, min_col=1, min_row=5, max_row=28))
    for s, color, dash in zip(chart.series, (VIOLET, TEAL), (None, "sysDash"), strict=True):
        s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width, s.smooth = color, 28000, False
        if dash:
            s.graphicalProperties.line.dashStyle = dash
    chart.y_axis.scaling.min, chart.y_axis.numFmt, chart.legend.position = 1950000, "#,##0", "t"
    chart.legend.overlay = False
    finish(chart)
    past.add_chart(chart, "A31")
    put(past, "A30", "The axis starts at 1,950,000 people, so that the difference between the two lines can be seen.", color="72657F", size=9)
    widths(past, 20, 14, 15, 15, 15, 15, 14, 15, 26)
    past.freeze_panes = "B5"
    printing(past)
    past.page_setup.fitToHeight = 1
    printing(data, repeat=4)
    printing(words)
    save(wb, "headcount-pack.xlsx", "Monthly headcount pack")


def finish(chart):
    chart.roundedCorners = False
    if chart.y_axis.majorGridlines is not None:
        chart.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="E6DEEC"))
    chart.title.overlay = False
    chart.x_axis.delete = chart.y_axis.delete = False


if __name__ == "__main__":
    write()
