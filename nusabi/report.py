"""The dashboard, written for NusaBI.

NusaBI is my own business intelligence tool: my own version of Power BI, which runs in the browser. I built it alone, and it is
still growing. It has a data model with relationships, a measure language close to DAX, filters that work across charts, and an
editor. This file writes the report the way NusaBI would save it. The Power BI project in ../powerbi is written from the same
tables, measures and pages, so the two stay equal.

    python -m nusabi.report
"""

import base64
import gzip
import io
import json

import pandas as pd
import pyarrow as pa

from people.paths import DATA, SITE, SMALLEST
from people.quits import FACTS

from .meaning import NUMBERS, meaning_of
from .tables import CHECK_NAMES, REASONS, Tables

OUT = SITE / "report"
TYPES = {"int64": ("BIGINT", "integer"), "double": ("DOUBLE", "decimal"), "string": ("VARCHAR", "text"), "date32[day]": ("DATE", "date")}
INT, PCT, PCT1 = {"kind": "number", "decimals": 0, "compact": False}, {"kind": "percent", "decimals": 0}, {"kind": "percent", "decimals": 1}
USD, ONE, WORD = {"kind": "currency", "currency": "USD", "decimals": 0}, {"kind": "number", "decimals": 1}, {"kind": "text"}
JOINED, LEFT, MOVED, OPEN, GREY, BLUE, OLIVE, BROWN, INK = range(9)  # places in the palette. INK is for plain counts, where a color would suggest a meaning


def col(table, column, part=None):
    return {"kind": "column", "tableId": table, "column": column} | ({"datePart": part} if part else {})


def m(id_):
    return {"kind": "measure", "measureId": id_}


def visual(id_, kind, at, title=None, options=None, filters=None, selection=None, **fields):
    x, y, w, h = at
    out = {"id": id_, "type": kind, "layout": {"x": x, "y": y, "w": w, "h": h}, "options": options or {}}
    out["fields"] = {k: v if isinstance(v, list) else [v] for k, v in fields.items()}
    if title:
        out["title"] = title
    if filters:
        out["filters"] = filters
    if selection:
        out["selection"] = {"kind": "in", "values": selection}
    return out


def text(id_, at, heading, body="", ignores=None):
    return visual(id_, "text", at, options={"text": {"heading": heading, "body": body}} | ({"ignores": ignores} if ignores else {}))


def reading(id_, at, title, axis, measure, one, many, filters=None, overlap=False, what="", ignores=None):
    """A block of text that NusaBI writes by fixed rules from the numbers on the page. It changes with every filter."""
    return visual(
        id_,
        "reading",
        at,
        title,
        {"words": {"one": one, "many": many} | ({"what": what} if what else {})} | ({"overlap": True} if overlap else {}) | ({"ignores": ignores} if ignores else {}),
        filters,
        axis=axis,
        values=measure,
    )


def only(id_, table, column, *values):
    return {"id": id_, "field": {"tableId": table, "column": column}, "filter": {"kind": "basic", "mode": "include", "values": list(values)}, "locked": True, "hidden": True}


def since(id_, table, column, low):
    return {"id": id_, "field": {"tableId": table, "column": column}, "filter": {"kind": "range", "min": low}, "locked": True, "hidden": True}


class Report:
    """Tables, measures and pages. Both the NusaBI file and the Power BI project read them from here."""

    names = {
        "months": "Months", "departments": "Departments", "units": "Units", "reasons": "Reasons", "balance": "Balance", "heads": "Heads", "moves": "Moves", "history": "History",
        "leaving": "Leaving", "ages": "Ages", "service": "Service", "education": "Education", "roles": "Roles", "pay": "Pay", "pay_department": "Averages", "jobs": "Jobs",
        "retire": "Retire", "ratings": "Ratings", "outside": "Outside", "cases": "Cases", "errors": "Errors", "checks": "Checks", "quits": "Quits", "starters": "Starters",
    }  # fmt: skip
    sort = {
        "months": {"Month name": "Month order", "Decision": "Decision order"},
        "departments": {"Department": "Department order"},
        "reasons": {"Reason": "Reason order", "Kind": "Kind order"},
        "leaving": {"Why": "Why order"},
        "ages": {"Age": "Age order"},
        "service": {"Service": "Service order"},
        "education": {"Education": "Education order"},
        "roles": {"Role": "Role order"},
        "pay": {"Grade": "Grade order"},
        "retire": {"When": "When order"},
        "ratings": {"Rating": "Rating order"},
        "cases": {"Handed over": "Handed over order"},
        "checks": {"Check": "Check order", "Result": "Result order"},
        "quits": {name: f"{name} order" for name in FACTS},
    }
    links = [
        ("units", "Department", "departments", "Department"),
        ("balance", "Month", "months", "Month"), ("balance", "Unit code", "units", "Unit code"), ("balance", "Reason", "reasons", "Reason"),
        ("heads", "Month", "months", "Month"), ("heads", "Unit code", "units", "Unit code"), ("moves", "Month", "months", "Month"),
        *((t, "Month", "months", "Month") for t in ("history", "leaving", "ages", "service", "education", "roles", "pay", "pay_department", "jobs", "outside", "errors", "checks")),
        *((t, "Department", "departments", "Department") for t in ("history", "leaving", "ages", "service", "education", "roles", "pay_department", "errors")),
    ]  # fmt: skip

    def __init__(self):
        t = Tables()
        self.t = t
        self.last, self.first = t.recent[-1], t.recent[0]
        self.now = pd.Timestamp(int(self.last[:4]), int(self.last[4:]), 1).strftime("%b %Y")
        self.frames = {k: getattr(t, k)() for k in self.names}
        h = self.frames["history"]
        self.frames["history"] = h[h.Month >= pd.Timestamp(2011, 7, 1)]
        for k in ("leaving", "outside"):  # the month before the first headcount has no line in Months
            f = self.frames[k]
            self.frames[k] = f[pd.to_datetime(f.Month) >= pd.Timestamp(2011, 7, 1)].reset_index(drop=True)
        for f in self.frames.values():
            for c in f.columns:
                if str(f[c].dtype).startswith("datetime"):
                    f[c] = pd.to_datetime(f[c]).dt.date
        self.measures = self.formulas()
        self.pages = self.layout()
        self.glossary = self.words()
        self.govern = self.governance()

    def formulas(self):
        now = f'Months[Month name] = "{self.now}"'
        ago = f'Months[Month name] = "{self.now[:4]}2016"'
        last = "LASTDATE(Months[Month])"
        listed = "IF([People for the chosen reason] > 0,"  # the list of units leaves out every unit without people for the chosen reason
        unknown, hidden = {"blank": "not known"}, {"blank": "not shown"}  # what the reader sees where there is no number
        rows = [
            ("people", "People", "history", f"CALCULATE(SUM(History[People]), {last})", INT, "Employees in the file on the last day of the last month you chose."),
            ("people_now", "People today", "history", f"CALCULATE(SUM(History[People]), {now})", INT, f"Employees at the end of {self.now}."),
            ("month_shown", "Month shown", "months", f"CALCULATE(SELECTEDVALUE(Months[Month name]), {last})", WORD, "The last month of your selection, in words."),
            ("people_ago", "People a year before", "history", f"CALCULATE(SUM(History[People]), SAMEPERIODLASTYEAR({last}))", INT, ""),
            ("change_year", "Change in a year", "history", "IF(ISBLANK([People a year before]), BLANK(), [People] - [People a year before])", INT | unknown, ""),
            ("change_share", "Change in a year, in percent", "history", "DIVIDE([Change in a year], [People a year before])", PCT1 | unknown, ""),
            ("best", "Best estimate", "months", f"CALCULATE(SUM(Months[Best people]), {last})", INT, "Reported people, plus the ones who were missing and came back within three months, minus the ones counted twice."),
            ("reported", "Reported people", "months", f"CALCULATE(SUM(Months[Reported people]), {last})", INT, "The number in the file."),
            ("joined", "People who joined", "history", "SUM(History[Joined people])", INT, "Joining records of the month. Months with fewer than ten are counted with the small agencies."),
            ("left", "People who left", "history", "SUM(History[Left people])", INT, "Leaving records of the month. Months with fewer than ten are counted with the small agencies."),
            ("turnover", "Turnover", "history", f"CALCULATE(DIVIDE(SUM(History[Left year]), SUM(History[Average year])), {last})", PCT1, "People who left in twelve months, divided by the average number of people in those months."),
            ("hiring", "Hiring", "history", f"CALCULATE(DIVIDE(SUM(History[Joined year]), SUM(History[Average year])), {last})", PCT1, "People who joined in twelve months, divided by the average number of people."),
            ("turnover_now", "Turnover in 12 months", "history", "[Turnover]", PCT1 | unknown, ""),
            ("joined_now", "People who joined in 12 months", "history", f"CALCULATE(SUM(History[Joined year]), {last})", INT | unknown, ""),
            ("left_now", "People who left in 12 months", "history", f"CALCULATE(SUM(History[Left year]), {last})", INT | unknown, ""),
            ("gap", "Not explained by records", "months", "SUM(Months[Difference people])", INT, "Reported people, minus last month plus joined minus left."),
            ("gap_share", "Difference as a share of people", "months", "DIVIDE([Not explained by records], [Reported people])", {"kind": "percent", "decimals": 2}, ""),
            ("b_people", "People in the balance", "balance", "SUM(Balance[People])", INT, "Every reason with its sign. All reasons together give the people at the end."),
            ("b_open", "People at the start", "balance", f'{listed} CALCULATE([People in the balance], ALL(Reasons), Reasons[Kind] = "Headcount") + 0)', INT, ""),
            ("b_close", "People at the end", "balance", f"{listed} CALCULATE([People in the balance], ALL(Reasons)) + 0)", INT, ""),
            ("b_joined", "Joined", "balance", f'{listed} CALCULATE([People in the balance], ALL(Reasons), Reasons[Kind] = "Joined") + 0)', INT, ""),
            ("b_left", "Left", "balance", f'{listed} 0 - CALCULATE([People in the balance], ALL(Reasons), Reasons[Kind] = "Left"))', INT, ""),
            ("b_moved", "Moved between units", "balance", f'{listed} CALCULATE([People in the balance], ALL(Reasons), Reasons[Kind] = "Moved") + 0)', INT, ""),
            ("b_open_question", "Not explained", "balance", '0 - CALCULATE([People in the balance], ALL(Reasons), Reasons[Kind] = "Not explained")', INT, "People who are gone, minus people who came, without a record that says why."),
            ("b_step", "People", "balance", "SUM(Balance[People])", INT, ""),
            ("reason_shown", "Reason shown", "reasons", 'SELECTEDVALUE(Reasons[Reason], "Not explained")', WORD, "The reason you clicked, in words. Without a click: not explained."),
            ("b_pick", "People for the chosen reason", "balance", "VAR n = IF(HASONEVALUE(Reasons[Reason]), ABS([People for this reason]), ABS([Not explained])) RETURN IF(n > 0, n)", INT, "People who came or went for the reason you clicked. Without a click: the people that no record explains."),
            ("b_pick_share", "Share of its people at the start", "balance", "IF([People for the chosen reason] <= [People at the start], DIVIDE([People for the chosen reason], [People at the start]))", PCT1 | {"blank": "more than it had"}, ""),
            ("moved", "People who moved", "moves", "SUM(Moves[People])", INT, f"Moves of at least {SMALLEST} people between two units."),
            ("why", "Leavers", "leaving", "SUM(Leaving[People])", INT, ""),
            ("age_now", f"People in {self.now[-4:]}", "ages", f"CALCULATE(SUM(Ages[People]), {now})", INT, "", "ages_n"),
            ("age_ago", "People in 2016", "ages", f"CALCULATE(SUM(Ages[People]), {ago})", INT, "", "ages_n"),
            ("ages_n", "People in the age table", "ages", "SUM(Ages[People])", INT, "Used to hide groups with fewer than ten people."),
            ("pay_n", "People with pay shown, by grade", "pay", f"CALCULATE(SUM(Pay[Paid people]), {last})", INT, "Used to hide groups with fewer than ten people."),
            ("dept_pay_n", "People with pay shown", "pay_department", f"CALCULATE(SUM(Averages[Paid people]), {last})", INT, "Used to hide groups with fewer than ten people."),
            ("young", "Share under 30", "ages", 'DIVIDE(CALCULATE(SUM(Ages[People]), Ages[Age order] <= 2), SUM(Ages[People]))', PCT1, ""),
            ("older", "Share 60 and over", "ages", 'DIVIDE(CALCULATE(SUM(Ages[People]), Ages[Age order] >= 9, Ages[Age order] <= 10), SUM(Ages[People]))', PCT1, ""),
            ("service_now", "People with this service", "service", f"CALCULATE(SUM(Service[People]), {last})", INT, ""),
            ("edu_now", "People with this education", "education", f"CALCULATE(SUM(Education[People]), {last})", INT, ""),
            ("managers", "Managers", "roles", f'CALCULATE(SUM(Roles[People]), Roles[Role] = "Managers", {last})', INT, ""),
            ("span", "People per manager", "roles", f'DIVIDE(CALCULATE(SUM(Roles[People]), Roles[Role] <> "Managers", {last}), [Managers])', ONE, "Everybody who is not a manager, divided by the managers."),
            ("typical", "Typical pay", "pay", f"CALCULATE(AVERAGE(Pay[Typical amount]), {last})", USD, "Half of the people in this grade earn more, half earn less. A year of full-time work, before bonuses.", "pay_n"),
            ("real", "Typical pay in today's prices", "pay", "SUMX(Pay, Pay[Typical amount] * Pay[Price factor] * Pay[Paid people]) / SUM(Pay[Paid people])", USD, "Pay of earlier years, raised by the increase in consumer prices since then."),
            ("low", "One in ten earns less than", "pay", f"CALCULATE(AVERAGE(Pay[Low amount]), {last})", USD, "", "pay_n"),
            ("high", "One in ten earns more than", "pay", f"CALCULATE(AVERAGE(Pay[High amount]), {last})", USD, "", "pay_n"),
            ("average_pay", "Average pay", "pay_department", f"CALCULATE(DIVIDE(SUM(Averages[Pay amount]), SUM(Averages[Paid people])), {last})", USD | hidden, "Average of the records that show pay.", "dept_pay_n"),
            ("shown", "Records that show pay", "pay_department", f"CALCULATE(DIVIDE(SUM(Averages[Paid people]), SUM(Averages[People])), {last}) + 0", PCT, "The publisher hides pay for many records. A low share means that the average says little."),
            ("job_people", "People in this job", "jobs", f"CALCULATE(SUM(Jobs[People]), {now})", INT, ""),
            ("job_ago", "People in this job ten years before", "jobs", f"CALCULATE(SUM(Jobs[People]), {ago})", INT | {"blank": "not listed"}, ""),
            ("job_old", "Share aged 60 or more", "jobs", f"DIVIDE(CALCULATE(SUM(Jobs[People aged 60 or more]), {now}), [People in this job])", PCT, ""),
            ("job_pay", "Typical pay in this job", "jobs", f"CALCULATE(AVERAGE(Jobs[Typical amount]), {now})", USD | hidden, "", "job_people"),
            ("can_retire", "Can retire", "retire", "DIVIDE(SUM(Retire[Eligible people]), SUM(Retire[Permanent people]))", PCT1, "Permanent staff who meet the age and service rules for retirement. The publisher counts them."),
            ("can_now", "Can retire today", "retire", 'CALCULATE([Can retire], Retire[When] = "Now")', PCT, ""),
            ("can_five", "Can retire within five years", "retire", 'CALCULATE([Can retire], Retire[When] = "Within 5 years")', PCT, ""),
            ("rating", "Share of people rated", "ratings", "SUM(Ratings[Share of people])", PCT1, ""),
            ("quit_rate", "Quit in a month", "outside", "AVERAGE(Outside[Quit rate])", PCT1, "People who quit in a month, as a share of all jobs."),
            ("left_rate", "Left in a month", "outside", "AVERAGE(Outside[Left rate])", PCT1, ""),
            ("hired_rate", "Hired in a month", "outside", "AVERAGE(Outside[Hired rate])", PCT1, ""),
            ("cases", "Cases", "cases", "COUNTROWS(Cases)", INT, ""),
            ("late", "Share late", "cases", 'DIVIDE(CALCULATE([Cases], Cases[In time] = "Late"), [Cases]) + 0', PCT, "Cases that missed the agreed time, as the desk itself recorded it."),
            ("k_late_n", "Late cases", "cases", 'CALCULATE([Cases], Cases[In time] = "Late") + 0', INT, ""),
            ("case_hours", "Average hours to solve", "cases", "AVERAGE(Cases[Hours to solve])", INT, ""),
            ("waited", "Share that waited for the requester", "cases", 'DIVIDE(CALCULATE([Cases], Cases[Waited for the requester] = "Yes"), [Cases]) + 0', PCT, ""),
            ("wrong", "Share of wrong records", "errors", "DIVIDE(SUM(Errors[Wrong records]), SUM(Errors[Checked records]))", PCT1, "Only units with at least one wrong record are in the publisher's list, so this is higher than the share for everybody."),
            ("wrong_n", "Wrong records", "errors", f"CALCULATE(SUM(Errors[Wrong records]), {last})", INT, ""),
            ("concerned", "People concerned", "checks", "SUM(Checks[People concerned])", INT, ""),
            ("quit_n", "People who quit", "quits", "SUM(Quits[Quit people])", INT, "People with regular hours who quit in twelve months. Retirement, dismissal and moves to another agency are not counted."),
            ("quit_of", "People with regular hours", "quits", "SUM(Quits[People])", INT, "Average of twelve month ends. Seasonal work and work on call are left out."),
            ("quit_share", "Share who quit in twelve months", "quits", "DIVIDE([People who quit], [People with regular hours])", PCT1, ""),
            ("quit_first", "Share who quit in the first year", "quits", 'CALCULATE([Share who quit in twelve months], Quits[Service] = "Under 1 year")', PCT1, "People with less than one year of service."),
            ("quit_rest", "Share who quit after the first year", "quits", 'CALCULATE([Share who quit in twelve months], Quits[Service] <> "Under 1 year")', PCT1, "People with one year of service or more."),
            ("still", "People still here", "starters", "SUM(Starters[People])", INT, ""),
            ("hiring_now", "Hiring in 12 months", "history", f"CALCULATE(DIVIDE(SUM(History[Joined year]), SUM(History[Average year])), {now})", PCT1, ""),
            ("older_now", "Share aged 60 and over", "ages", f'DIVIDE(CALCULATE(SUM(Ages[People]), Ages[Age order] >= 9, Ages[Age order] <= 10, {now}), CALCULATE(SUM(Ages[People]), {now}))', PCT1, ""),
            ("pay_now", "Average pay today", "pay_department", f"CALCULATE(DIVIDE(SUM(Averages[Pay amount]), SUM(Averages[Paid people])), {now})", USD | hidden, "Average of the records that show pay."),
            ("x_leave", "Change in people leaving", "history", "0", PCT, "", None, (-0.5, 0.5, 0.05)),
            ("x_hire", "Change in hiring", "history", "0", PCT, "", None, (-0.5, 1.5, 0.05)),
            ("x_fill", "Months until a job is filled", "history", "3", INT, "", None, (1, 12, 1)),
            ("x_cost", "Cost of replacing one person, as a share of a year of pay", "history", "0.5", PCT, "", None, (0.1, 2, 0.1)),
            ("plan_left", "People who leave in the plan", "history", "[People who left in 12 months] * (1 + [Change in people leaving])", INT, ""),
            ("plan_joined", "People who join in the plan", "history", "[People who joined in 12 months] * (1 + [Change in hiring])", INT, ""),
            ("plan_people", "People in a year", "history", "[People today] + [People who join in the plan] - [People who leave in the plan]", INT, "People today, plus the people who join, minus the people who leave."),
            ("plan_change", "Change against today", "history", "[People in a year] - [People today]", INT, ""),
            ("plan_empty", "Jobs that wait for a new person", "history", "[People who leave in the plan] * [Months until a job is filled] / 12", INT, "People who leave in a year, times the months until the job is filled, divided by twelve."),
            ("plan_cost", "Cost of replacing people in a year", "history", "[People who leave in the plan] * [Cost of replacing one person, as a share of a year of pay] * [Average pay today]", {"kind": "currency", "currency": "USD", "compact": True, "blank": "not known"}, "Every person who leaves, times a share of a year of average pay. The share is an assumption that you choose."),
        ]  # fmt: skip
        out = []
        for id_, name, home, formula, fmt, note, *rest in rows:
            x = {"id": id_, "name": name, "tableId": home, "expression": formula, "format": fmt, "description": note or NUMBERS[id_]}
            if len(rest) > 1:
                x["parameter"] = dict(zip(("min", "max", "step"), rest[1], strict=True))
            if rest and rest[0]:
                x["smallest"] = {"of": rest[0], "min": SMALLEST}  # NusaBI shows nothing when fewer people stand behind the number
            out.append(x)
        # two measures cannot share one name
        next(x for x in out if x["id"] == "b_step")["name"] = "People for this reason"
        return out

    def layout(self):
        start = json.loads((DATA / "start.json").read_text())
        gone = sum(start["total"][:4])
        recorded = sum(start["total"][:2])
        gap = abs(int(self.frames["months"].set_index("Month name").loc["Sep 2026", "Difference people"]))
        h = self.frames["history"]
        people = int(h[h.Month == h.Month.max()].People.sum())
        year = [str(y) for y in range(2012, 2027)]
        recent = self.frames["months"]["Month name"].tolist()[-14:]
        octobers = [f"Oct {y}" for y in range(2011, 2027)]

        def month(id_, at, first="Sep 2026"):
            return visual(
                id_,
                "slicer",
                at,
                "Month",
                {"slicerMode": "dropdown", "singleSelect": True, "required": True, "sort": "axisDesc"},
                selection=[first],
                field=col("months", "Month name"),
                filters=[since(f"{id_}f", "months", "Month", f"{self.first[:4]}-{self.first[4:]}-01")],
            )

        dept = lambda id_, at: visual(id_, "slicer", at, "Department", {"slicerMode": "dropdown"}, field=col("departments", "Department"))  # noqa: E731
        return [
            {"id": "summary", "name": "Summary", "visuals": [
                text("s_text", (0, 0, 24, 5), "{People} people at the end of {Month shown}. Left in twelve months: {People who left in 12 months}. Joined: {People who joined in 12 months}.", "Real records of the U.S. federal government, without names. Click a month in the line below, and the whole page shows that month."),
                visual("s_people", "card", (0, 5, 6, 4), None, values=m("people")),
                visual("s_joined", "card", (6, 5, 6, 4), None, values=m("joined_now")),
                visual("s_left", "card", (12, 5, 6, 4), None, values=m("left_now")),
                visual("s_turn", "card", (18, 5, 6, 4), None, values=m("turnover_now")),
                visual("s_line", "line", (0, 9, 24, 12), "People at the end of every month", {"sort": "axisAsc", "slots": [INK], "near": True, "maxCategories": 400, "subtitle": "The number in the file. Small steps up and down can come from late files. The next page explains them. The scale does not start at zero.", "next": "To see why a month moved, open the page \"Does it add up?\" and choose the month there. It covers the last three years."}, axis=col("months", "Month"), values=m("people")),
                reading("s_say", (0, 21, 24, 5), "The departments, in words", col("departments", "Department"), m("left_now"), "department", "departments", ignores=["s_dept", "s_table"]),
                visual("s_dept", "bar", (0, 26, 12, 28), "People by department", {"sort": "valueDesc", "dataLabels": True, "slots": [INK], "maxCategories": 26, "next": "Look at \"Change in a year\" next. It says how much this department grew or shrank, and how many of its people left."}, axis=col("departments", "Department"), values=m("people")),
                visual("s_table", "table", (12, 26, 12, 28), "Change in a year", {"totals": True}, columns=[col("departments", "Department")], values=[m("people"), m("change_year"), m("change_share"), m("turnover_now")]),
            ]},
            {"id": "adds", "name": "Does it add up?", "visuals": [
                text("d_text", (0, 0, 24, 5), f"{gone:,.0f} people disappeared from this report in September 2026. {recorded:,.0f} have a leaving record.", f"The usual sum, last month plus joined minus left, was wrong by {gap:,.0f}. This page gives every person a reason. Choose another month or a department, then click a reason."),
                month("d_month", (0, 5, 7, 4)), dept("d_dept", (7, 5, 8, 4)),
                visual("d_q", "card", (15, 5, 9, 4), None, values=m("b_open_question")),
                visual("d_walk", "walk", (0, 9, 24, 18), "From the start of the month to its end", {"subtitle": "Full bars are people. Short bars are changes. The scale starts just below the smallest number, so that the changes are visible.", "slots": [JOINED, LEFT, MOVED, OPEN, GREY], "next": "The table at the end of the page now lists the units with the most people for this reason."}, axis=col("reasons", "Reason"), legend=col("reasons", "Kind"), values=m("b_step")),
                visual("d_flow", "flow", (0, 27, 24, 16), "Where people moved in this month", {"words": {"one": "person", "many": "people"}, "subtitle": f"Moves of at least {SMALLEST} people between two units. The thickness shows the number of people.", "next": "A thick line is almost always a reorganisation. Give both units one line in the report that says so."}, start=col("moves", "From unit"), end=col("moves", "To unit"), values=m("moved")),
                reading("d_say", (0, 43, 24, 5), "The units, in words: {Reason shown}", col("units", "Unit"), m("b_pick"), "unit", "units", what="people", ignores=["d_units"]),
                visual("d_units", "table", (0, 48, 24, 18), "The units with the most people: {Reason shown}", {"totals": False, "sort": "valueDesc", "wrap": True, "subtitle": f"Click a reason in the first chart, and this table shows the units behind it. Units with at least {SMALLEST} people. Smaller ones are put together."}, columns=[col("units", "Unit"), col("departments", "Department")], values=[m("b_pick"), m("b_pick_share"), m("b_open"), m("b_joined"), m("b_left"), m("b_moved"), m("b_close")]),
            ]},
            {"id": "checks", "name": "Data quality", "visuals": [
                text("q_text", (0, 0, 24, 5), "Six checks decide whether a number can go out", "Five of 184 months stop at these checks. The board shows the last fourteen months. Click a box to read what was found."),
                visual("q_board", "board", (0, 5, 24, 11), "The six checks", {"subtitle": "An empty box is fine. A question mark needs a note. An exclamation mark stops the number.", "next": "The rule, its limit and the text for the note are on the site, under Headcount check.", "ignores": ["q_gap", "q_dept"]}, rows=col("checks", "Check"), columns=col("months", "Month name"), legend=col("checks", "Result"), values=m("concerned"), filters=[only("fq", "months", "Month name", *recent)]),
                visual("q_gap", "column", (0, 16, 24, 12), "Difference between the file and the records, every month", {"sort": "axisAsc", "maxCategories": 400, "slots": [OPEN], "subtitle": "Above zero: more people than the records explain. Below zero: fewer. Within half a percent is normal.", "ignores": ["q_board", "q_dept"]}, axis=col("months", "Month"), values=m("gap_share")),
                reading("q_say", (0, 28, 24, 5), "The fields in {Month shown}, in words", col("errors", "Field"), m("wrong_n"), "field", "fields", ignores=["q_gap", "q_field"]),
                visual("q_field", "bar", (0, 33, 12, 16), "Wrong records by field, {Month shown}", {"sort": "valueDesc", "dataLabels": True, "maxCategories": 12, "slots": [OPEN], "subtitle": f"From the publisher's own validation. In {self.now} the type of tenure leads, because one of its codes was retired that autumn.", "ignores": ["q_gap"]}, axis=col("errors", "Field"), values=m("wrong_n")),
                visual("q_dept", "heatmap", (12, 33, 12, 16), "Share of wrong records", {"colorScale": "pink", "dataLabels": True, "subtitle": "Large departments, last six months.", "next": "The chart \"Wrong records by field\" now shows this department in this month.", "ignores": ["q_board", "q_gap"]}, rows=col("departments", "Department"), columns=col("months", "Month name"), values=m("wrong"), filters=[only("fq4", "months", "Month name", *recent[-6:]), only("fq5", "departments", "Department", "Navy", "Army", "Air Force", "Other defense", "Veterans Affairs", "Homeland Security", "Justice", "Treasury", "Agriculture", "Health")]),
            ]},
            {"id": "turnover", "name": "Joined and left", "visuals": [
                text("j_text", (0, 0, 24, 4), "Turnover is {Turnover in 12 months} in the twelve months to {Month shown}", "People who left in twelve months, divided by the average number of people. The large wave of September 2025 left the twelve months in September 2026."),
                dept("j_dept", (0, 4, 8, 4)),
                visual("j_line", "line", (0, 8, 24, 12), "Hiring and turnover, twelve months at a time", {"sort": "axisAsc", "slots": [JOINED, LEFT], "endLabels": True, "maxCategories": 400}, axis=col("months", "Month"), values=[m("hiring"), m("turnover")], filters=[since("fj0", "months", "Month", "2012-06-01")]),
                visual("j_why", "column", (0, 20, 24, 13), "Why people leave, by year", {"sort": "axisAsc", "stacking": "stacked", "slots": [LEFT, BLUE, JOINED, MOVED, OPEN, GREY], "subtitle": "2026 counts ten months."}, axis=col("months", "Year"), legend=col("leaving", "Why"), values=m("why"), filters=[only("fj1", "months", "Year", *year)]),
                visual("j_rate", "bar", (0, 33, 24, 20), "Turnover by department", {"sort": "valueDesc", "dataLabels": True, "maxCategories": 26, "slots": [LEFT]}, axis=col("departments", "Department"), values=m("turnover_now")),
            ]},
            {"id": "who", "name": "Who works here", "visuals": [
                text("w_text", (0, 0, 24, 5), "Most people here are now between 40 and 49. Ten years ago they were between 50 and 59.", "Age, service and education come from the same file, so every chart counts the same people. Groups with fewer than ten people are put together."),
                dept("w_dept", (0, 5, 8, 4)),
                visual("w_span", "card", (8, 5, 8, 4), None, values=m("span")),
                visual("w_man", "card", (16, 5, 8, 4), None, values=m("managers")),
                visual("w_age", "pyramid", (0, 9, 14, 17), "Age, October 2016 and October 2026", {"slots": [GREY, JOINED], "next": "Choose a department at the top of the page. The shape is very different between them.", "ignores": ["w_line"]}, axis=col("ages", "Age"), values=m("age_ago"), y=m("age_now"), filters=[only("fw1", "ages", "Age", *AGE)]),
                visual("w_line", "line", (14, 9, 10, 17), "Share of young and older people", {"sort": "axisAsc", "slots": [JOINED, MOVED], "endLabels": True, "subtitle": "Every October.", "ignores": ["w_age"]}, axis=col("months", "Month"), values=[m("young"), m("older")], filters=[only("fw2", "months", "Month name", *octobers)]),
                visual("w_serv", "column", (0, 26, 12, 12), "Years of service, {Month shown}", {"sort": "axisAsc", "dataLabels": True, "slots": [INK]}, axis=col("service", "Service"), values=m("service_now")),
                visual("w_edu", "bar", (12, 26, 12, 12), "Education, {Month shown}", {"sort": "axisAsc", "dataLabels": True, "slots": [INK]}, axis=col("education", "Education"), values=m("edu_now")),
                reading("w_say", (0, 38, 24, 5), "The jobs, in words", col("jobs", "Job"), m("job_people"), "job", "jobs", what="people", ignores=["w_line", "w_jobs"]),
                visual("w_jobs", "table", (0, 43, 24, 18), "The largest jobs", {"totals": False, "sort": "valueDesc", "ignores": ["w_line"]}, columns=[col("jobs", "Job"), col("jobs", "Job family")], values=[m("job_people"), m("job_ago"), m("job_old"), m("job_pay")], filters=[only("fw3", "months", "Month name", "Oct 2016", self.now)]),
            ]},
            {"id": "pay", "name": "Pay", "visuals": [
                text("p_text", (0, 0, 24, 5), "Pay went up, and prices went up too", "Typical pay in the main pay table of the government. Earlier years are shown in the prices of October 2026, so that a line that falls means less buying power."),
                visual("p_line", "line", (0, 5, 24, 13), "Typical pay in today's prices", {"sort": "axisAsc", "endLabels": True, "slots": [0, 0, GREY, 0, JOINED, 0, BLUE, 0, LEFT, 0, MOVED], "subtitle": "Every October. Half of the people in a grade earn more, half earn less.", "next": "The two tables now show this year.", "ignores": ["p_table"]}, axis=col("months", "Month"), legend=col("pay", "Grade"), values=m("real"), filters=[only("fp1", "pay", "Grade", "Grade 5", "Grade 7", "Grade 9", "Grade 11", "Grade 13"), only("fp2", "months", "Month name", *octobers)]),
                reading("p_say", (0, 18, 24, 5), f"The grades in {self.now}, in words", col("pay", "Grade"), m("typical"), "grade", "grades", overlap=True, ignores=["p_line", "p_table"]),
                visual("p_table", "table", (0, 23, 12, 18), "The pay table, {Month shown}", {"totals": False, "say": "One line for each grade: the lowest, the typical and the highest pay of the people in it."}, columns=[col("pay", "Grade")], values=[m("low"), m("typical"), m("high")]),
                visual("p_dept", "table", (12, 23, 12, 18), "Average pay by department, {Month shown}, and how many records show it", {"totals": True, "sort": "valueDesc", "subtitle": "Compare departments only when most of their records show pay."}, columns=[col("departments", "Department")], values=[m("average_pay"), m("shown")]),
            ]},
            {"id": "talent", "name": "Talent and succession", "visuals": [
                text("t_text", (0, 0, 24, 5), "{Can retire today} can retire today, {Can retire within five years} within five years", "Three facts for a talent review: who can leave soon, which jobs depend on older staff, and how performance is rated. The first and the third come straight from the publisher."),
                visual("t_ret", "heatmap", (0, 5, 14, 22), "Permanent staff who can retire", {"colorScale": "orange", "dataLabels": True, "next": "Look at the jobs with the largest share aged 60 or more first. A person who can retire is not a person who will."}, rows=col("retire", "Department"), columns=col("retire", "When"), values=m("can_retire")),
                visual("t_jobs", "bar", (14, 5, 10, 22), "Jobs with the largest share aged 60 or more", {"sort": "valueDesc", "dataLabels": True, "maxCategories": 14, "slots": [MOVED], "subtitle": "Jobs with at least 5,000 people."}, axis=col("jobs", "Job"), values=m("job_old"), filters=[since("ft1", "jobs", "People", 5000), only("ft2", "months", "Month name", self.now)]),
                visual("t_rate", "column", (0, 27, 24, 12), "Performance ratings, financial year 2025", {"sort": "axisAsc", "dataLabels": True, "slots": [INK], "subtitle": "726,111 people. Almost nobody is below 3, so the scale separates people only at the top.", "next": "Before a pay decision leans on this scale, ask whether the three upper steps mean the same in every department."}, axis=col("ratings", "Rating"), values=m("rating")),
            ]},
            {"id": "why", "name": "Why people quit", "visuals": [
                text("y_text", (0, 0, 24, 5), "New people quit most. In the first year of service {Share who quit in the first year} quit, against {Share who quit after the first year} of everybody else.", "{People who quit} people with regular hours quit in twelve months. Retirement, dismissal and moves to another agency are not counted here. Records with a missing fact are left out.", ignores=["y_drive"]),
                visual("y_drive", "drivers", (0, 5, 24, 21), "What makes the difference", {"subtitle": "Every group is compared with everybody else. Only differences that cannot be chance are shown. The black mark is the share of all people.", "slots": [LEFT], "next": "Talk to the people in the first group before you change a rule for everybody."}, values=m("quit_n"), size=m("quit_of"), category=[col("quits", f) for f in FACTS]),
                visual("y_stay", "cohort", (0, 26, 24, 21), "Of the people who started in one month, how many are still here?", {"slots": [JOINED], "subtitle": "Read every line from left to right."}, start=col("starters", "Start month"), when=col("starters", "Month"), values=m("still")),
                visual("y_tree", "breakdown", (0, 47, 24, 19), "Take the leavers apart, step by step", {"slots": [LEFT, JOINED], "subtitle": "Everybody who left in 2026, retirement included. Choose what comes next, or let the data choose.", "breakdown": [{"by": 0, "value": "Quit"}, {"by": 1, "value": "Veterans Affairs"}, {"by": 2}]}, values=m("why"), category=[col("leaving", "Why"), col("departments", "Department"), col("months", "Month name")], filters=[only("fy1", "months", "Year", "2026")]),
            ]},
            {"id": "side", "name": "Side by side", "visuals": [
                text("i_text", (0, 0, 24, 5), "Departments with the same pattern can learn from each other", "First every department with the same picture and the same scale. Then the ones that are alike in turnover, hiring, age and people per manager, whatever their name or size."),
                visual("i_many", "multiples", (0, 5, 24, 29), "Turnover in twelve months, every department", {"slots": [LEFT], "maxCategories": 26, "sort": "valueDesc", "subtitle": "The number is the turnover today. Every line starts in January 2022."}, group=col("departments", "Department"), axis=col("months", "Month"), values=m("turnover"), filters=[since("fi1", "months", "Month", "2022-01-01")]),
                visual("i_alike", "groups", (0, 34, 24, 24), "Departments that are alike", {"slots": [JOINED, LEFT, MOVED, BLUE, OPEN, OLIVE], "subtitle": "One point is one department. Click a group to see it in the pictures above.", "words": {"one": "department", "many": "departments"}, "ignores": ["i_many"]}, details=col("departments", "Department"), values=[m("turnover_now"), m("hiring_now"), m("older_now"), m("span")]),
            ]},
            {"id": "plan", "name": "What if?", "visuals": [
                text("f_text", (0, 0, 24, 5), "A year from now: {People in a year} people. Today there are {People today}.", "Move a slider and every number follows. The starting point is the last twelve months, straight from the records. The months until a job is filled and the cost of replacing a person are assumptions, so set them to your own numbers."),
                dept("f_dept", (0, 5, 8, 4)),
                visual("f_leave", "parameter", (0, 9, 8, 5), "Change in people leaving", values=m("x_leave")),
                visual("f_hire", "parameter", (0, 14, 8, 5), "Change in hiring", values=m("x_hire")),
                visual("f_fill", "parameter", (0, 19, 8, 5), "Months until a job is filled", values=m("x_fill")),
                visual("f_cost", "parameter", (0, 24, 8, 6), "Cost of replacing a person, as a share of a year of pay", values=m("x_cost")),
                visual("f_people", "card", (8, 5, 8, 4), None, values=m("plan_people")),
                visual("f_change", "card", (16, 5, 8, 4), None, values=m("plan_change")),
                visual("f_empty", "card", (8, 9, 8, 4), None, values=m("plan_empty")),
                visual("f_money", "card", (16, 9, 8, 4), None, values=m("plan_cost")),
                visual("f_moves", "sensitivity", (8, 13, 16, 17), "What moves the number of people most", {"slots": [JOINED], "goal": round(people / 1000) * 1000, "subtitle": "Type the number of people that you want to have in a year. The page works out how far each slider would have to move."}, values=m("plan_people"), tooltips=[m("x_leave"), m("x_hire")]),
                visual("f_dep", "bar", (0, 30, 24, 24), "Change against today, by department", {"sort": "valueDesc", "dataLabels": True, "maxCategories": 26, "slots": [JOINED], "subtitle": "The same plan for every department."}, axis=col("departments", "Department"), values=m("plan_change")),
            ]},
            {"id": "others", "name": "Compared with others", "visuals": [
                text("o_text", (0, 0, 24, 5), "People quit the government much less often than other jobs", "Official monthly survey of the U.S. Bureau of Labor Statistics. The same definition for every industry, so the comparison is fair."),
                visual("o_line", "line", (0, 5, 24, 13), "People who quit in a month", {"sort": "axisAsc", "maxCategories": 400, "endLabels": True, "slots": [GREY, LEFT, JOINED, MOVED], "subtitle": "Share of all jobs. Not adjusted for seasons.", "ignores": ["o_bar", "o_hire"]}, axis=col("months", "Month"), legend=col("outside", "Industry"), values=m("quit_rate"), filters=[only("fo1", "outside", "Industry", "All private industries", "Federal government", "Professional and business services", "Private education and health")]),
                reading("o_say", (0, 18, 24, 5), "The industries, in words", col("outside", "Industry"), m("quit_rate"), "industry", "industries", [since("fo2", "months", "Month", "2025-11-01")], overlap=True, ignores=["o_line", "o_bar", "o_hire"]),
                visual("o_bar", "bar", (0, 23, 12, 15), "Quit in a month, average of the last twelve months", {"sort": "valueDesc", "dataLabels": True, "slots": [LEFT], "ignores": ["o_line"], "follow": "mark"}, axis=col("outside", "Industry"), values=m("quit_rate"), filters=[since("fo3", "months", "Month", "2025-11-01")]),
                visual("o_hire", "bar", (12, 23, 12, 15), "Hired in a month, average of the last twelve months", {"sort": "valueDesc", "dataLabels": True, "slots": [JOINED], "ignores": ["o_line"], "follow": "mark"}, axis=col("outside", "Industry"), values=m("hired_rate"), filters=[since("fo4", "months", "Month", "2025-11-01")]),
            ]},
            {"id": "desk", "name": "Question desk", "visuals": [
                text("k_text", (0, 0, 24, 5), "Every time a case changes hands, it gets later", "{Cases} real cases of an IT service desk, used here to plan how a shared question queue should work. The company and the people are anonymous."),
                visual("k_n", "card", (0, 5, 6, 4), None, values=m("cases")),
                visual("k_late", "card", (6, 5, 6, 4), None, values=m("late")),
                visual("k_hours", "card", (12, 5, 6, 4), None, values=m("case_hours")),
                visual("k_wait", "card", (18, 5, 6, 4), None, values=m("waited")),
                visual("k_drive", "drivers", (0, 9, 24, 21), "What late cases have in common", {"subtitle": "Every group is compared with all other cases. Click a line to filter this page.", "next": "The number of hand-overs is something the desk can change. Start there."}, values=m("k_late_n"), size=m("cases"), category=[col("cases", "Handed over"), col("cases", "Waited for the requester"), col("cases", "Team"), col("cases", "Category"), col("cases", "Priority")]),
                visual("k_moves", "column", (0, 30, 12, 14), "Share late, by the number of hand-overs", {"sort": "axisAsc", "dataLabels": True, "slots": [OPEN], "follow": "mark", "next": "Send a case to the right person the first time. A short form that asks for the right facts does most of the work."}, axis=col("cases", "Handed over"), values=m("late")),
                visual("k_test", "compare", (12, 30, 12, 14), "Does asking back make a case late?", {"compareWith": "No", "slots": [OPEN], "subtitle": "The two groups are compared, and the test says whether the difference can be chance."}, group=col("cases", "Waited for the requester"), values=m("k_late_n"), size=m("cases")),
                reading("k_say", (0, 44, 24, 5), "The teams, in words", col("cases", "Team"), m("cases"), "team", "teams", ignores=["k_team"]),
                visual("k_team", "table", (0, 49, 24, 18), "The teams", {"totals": True, "sort": "valueDesc"}, columns=[col("cases", "Team")], values=[m("cases"), m("late"), m("case_hours"), m("waited")]),
            ]},
        ]  # fmt: skip

    def words(self):
        out = {r[0]: f"{r[4]} What to do: {r[5][0].lower() + r[5][1:]}" for r in REASONS}
        out |= {
            "Headcount": "People at one moment, not a change.",
            "Not explained": "The file changed and no record says why. This is the list to send to the units.",
            "Moved": "The same people under another unit code. The total does not change.",
            "Fine": "The check found nothing.",
            "Needs a note": "The number can go out, with one sentence that says what is missing.",
            "Stops the number": "Do not publish this number before the cause is known.",
            "Quit": "The person chose to leave for another job or another reason.",
            "Retired": "Includes early retirement offers.",
            "Job cuts": "The job itself ended.",
            "Small groups, put together": "Groups with fewer than ten people. They are put together so that nobody can be singled out.",
            "Oct 2025": "Many people had their last day on 30 September 2025. They are counted in September, and they disappear from the file in October.",
            "Tenure": "Code 3 was retired in the code list of November 2026. Records that still use it are marked as wrong.",
        }
        return out

    def governance(self):
        """Rules that run in the reader's browser, the meaning of every table, and one example of a role."""
        rows = [  # table, column, kind, level, the rest of the rule
            ("months", "Month", "unique", "stop", {}),
            ("months", "Month", "notFuture", "stop", {}),
            ("months", "Month", "fresh", "note", {"days": 180}),
            ("history", None, "rows", "stop", {"min": 4000}),
            ("history", "Department", "inTable", "stop", {"other": ("departments", "Department")}),
            ("history", "Month", "inTable", "stop", {"other": ("months", "Month")}),
            ("balance", "Reason", "inTable", "stop", {"other": ("reasons", "Reason")}),
            ("balance", "Unit code", "inTable", "stop", {"other": ("units", "Unit code")}),
            ("leaving", "Month", "inTable", "stop", {"other": ("months", "Month")}),
            *[(k, "People", "range", "stop", {"min": SMALLEST}) for k in ("moves", "ages", "service", "education", "roles", "jobs", "quits")],
            ("cases", "In time", "oneOf", "stop", {"values": ["In time", "Late"]}),
            ("cases", "Hours to solve", "notEmpty", "note", {}),
            ("ratings", "Share of people", "range", "stop", {"min": 0, "max": 1}),
            ("outside", "Quit rate", "range", "note", {"min": 0, "max": 0.2}),
        ]
        rules = []
        for i, (table, column, kind, level, more) in enumerate(rows, 1):
            other = {"other": dict(zip(("tableId", "column"), more["other"], strict=True))} if "other" in more else {}
            rules.append({"id": f"q{i}", "tableId": table, "kind": kind, "level": level} | ({"column": column} if column else {}) | more | other)
        rules.append({"id": "q_turnover", "tableId": "history", "kind": "measure", "measureId": "turnover_now", "min": 0.02, "max": 0.3, "level": "note"})
        meaning = {
            "months": "One line for every month: the people in the file, the best estimate, and the decision to publish, add a note or hold.",
            "departments": "The names of the departments. Every other table points here.",
            "units": "The offices inside the departments, with their codes.",
            "reasons": "Every reason why a headcount can change, what it means and what to do about it.",
            "balance": "People at the start, every change with its reason, and people at the end, for every unit and month.",
            "heads": "People, joining records and leaving records of every unit and month.",
            "moves": "People who moved from one unit to another in a month.",
            "history": "People, joining records and leaving records of every department since 2011.",
            "leaving": "Leaving records by reason, department and month.",
            "ages": "People by age group.", "service": "People by years of service.", "education": "People by highest education.",
            "roles": "Managers, team leaders and staff.",
            "pay": "Pay in the main pay table, by grade.", "pay_department": "Average pay by department, and how many records show it.",
            "jobs": "People by job, with typical pay and the share aged 60 or more.",
            "retire": "Permanent staff who can retire, counted by the publisher.", "ratings": "Performance ratings of one financial year.",
            "outside": "Hiring and leaving in all industries, from the Bureau of Labor Statistics.",
            "cases": "Cases of a real IT service desk. The company and the people are anonymous.",
            "errors": "Records that the publisher itself marked as wrong.", "checks": "The result of the six checks for every month.",
            "quits": "People with regular hours and how many of them quit in twelve months, by six facts.",
            "starters": "People who started in one month and how many of them are still in later files.",
        }  # fmt: skip
        assert set(meaning) == set(self.names)
        known = {"owner": "Amrin Barata", "status": "checked", "sensitivity": "public"}
        entries = {f"table:{k}": {"description": v} | known for k, v in meaning.items()} | {f"measure:{m['id']}": known for m in self.measures}
        entries |= {f"column:{k}:{c}": {"description": meaning_of(k, c)} for k, f in self.frames.items() for c in f.columns}
        role = {"id": "role_lead", "name": "Department lead, Justice", "rules": [{"tableId": "departments", "column": "Department", "values": ["Justice"]}]}
        return {"rules": rules, "entries": entries, "roles": [role]}

    def tables(self):
        out = []
        for id_, frame in self.frames.items():
            schema = arrow(frame).schema
            t = {"id": id_, "name": self.names[id_], "sqlName": f"tbl_{id_}", "rowCount": 0, "source": {"format": "parquet", "fileName": f"{id_}.parquet"},
                 "columns": [{"name": f.name, "sqlType": TYPES[str(f.type)][0], "dataType": TYPES[str(f.type)][1]} for f in schema]}  # fmt: skip
            if id_ in self.sort:
                t |= {"sortBy": self.sort[id_], "hiddenColumns": list(self.sort[id_].values())}
            out.append(t)
        return out

    def relationships(self):
        return [{"id": f"r_{i}", "fromTableId": a, "fromColumn": b, "toTableId": c, "toColumn": d, "active": True} for i, (a, b, c, d) in enumerate(self.links, 1)]


AGE = ["Under 20", "20 to 24", "25 to 29", "30 to 34", "35 to 39", "40 to 44", "45 to 49", "50 to 54", "55 to 59", "60 to 64", "65 and over"]
assert len(CHECK_NAMES) == 6


def arrow(frame):
    t = pa.Table.from_pandas(frame, preserve_index=False).replace_schema_metadata(None)
    swap = {"large_string": pa.string(), "null": pa.string(), "int32": pa.int64(), "float": pa.float64(), "date32[day]": pa.date32()}
    return t.cast(pa.schema([(f.name, swap.get(str(f.type), f.type)) for f in t.schema]))


def pack(frame) -> dict:
    t, stream = arrow(frame).combine_chunks(), io.BytesIO()
    with pa.ipc.new_stream(stream, t.schema) as w:
        w.write_table(t)
    return {"encoding": "arrow-ipc-stream+gzip+base64", "rows": t.num_rows, "payload": base64.b64encode(gzip.compress(stream.getvalue(), 9, mtime=0)).decode()}


def write(r: Report) -> None:
    report = {
        "format": "nusabi-report", "version": 16, "app": "NusaBI 0.1.0", "savedAt": "2026-12-27T12:00:00.000Z", "name": "Everyone Accounted For",
        "model": {"tables": r.tables(), "relationships": r.relationships(), "measures": r.measures, "govern": r.govern},
        "report": {"pages": r.pages, "theme": {"mode": "light", "paletteId": "lencana"}, "bookmarks": [], "filters": [], "glossary": r.glossary},
        "data": {k: pack(f) for k, f in r.frames.items()},
    }  # fmt: skip
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "data" / "people.nusabi.json").write_text(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    (OUT / "publish.json").write_text(
        json.dumps({"report": "data/people.nusabi.json", "title": "Everyone Accounted For", "lang": "en", "home": {"label": "Back to the site", "href": "/"}}, indent=2) + "\n"
    )
    size = (OUT / "data" / "people.nusabi.json").stat().st_size
    print(len(r.pages), "pages,", len(r.measures), "measures,", len(r.frames), "tables,", f"{size / 1e6:.2f} MB,", {k: len(f) for k, f in r.frames.items()})


if __name__ == "__main__":
    write(Report())
