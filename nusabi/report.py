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

from .tables import CHECK_NAMES, REASONS, Tables

OUT = SITE / "report"
TYPES = {"int64": ("BIGINT", "integer"), "double": ("DOUBLE", "decimal"), "string": ("VARCHAR", "text"), "date32[day]": ("DATE", "date")}
INT, PCT, PCT1 = {"kind": "number", "decimals": 0, "compact": False}, {"kind": "percent", "decimals": 0}, {"kind": "percent", "decimals": 1}
USD, ONE = {"kind": "currency", "currency": "USD", "decimals": 0}, {"kind": "number", "decimals": 1}
JOINED, LEFT, MOVED, OPEN, GREY, BLUE, OLIVE, BROWN = range(8)  # places in the palette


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


def text(id_, at, heading, body=""):
    return visual(id_, "text", at, options={"text": {"heading": heading, "body": body}})


def reading(id_, at, title, axis, measure, one, many, filters=None, overlap=False):
    """A block of text that NusaBI writes by fixed rules from the numbers on the page. It changes with every filter."""
    return visual(id_, "reading", at, title, {"words": {"one": one, "many": many}} | ({"overlap": True} if overlap else {}), filters, axis=axis, values=measure)


def only(id_, table, column, *values):
    return {"id": id_, "field": {"tableId": table, "column": column}, "filter": {"kind": "basic", "mode": "include", "values": list(values)}, "locked": True, "hidden": True}


def since(id_, table, column, low):
    return {"id": id_, "field": {"tableId": table, "column": column}, "filter": {"kind": "range", "min": low}, "locked": True, "hidden": True}


class Report:
    """Tables, measures and pages. Both the NusaBI file and the Power BI project read them from here."""

    names = {
        "months": "Months", "departments": "Departments", "units": "Units", "reasons": "Reasons", "balance": "Balance", "heads": "Heads", "moves": "Moves", "history": "History",
        "leaving": "Leaving", "ages": "Ages", "service": "Service", "education": "Education", "roles": "Roles", "pay": "Pay", "pay_department": "Averages", "jobs": "Jobs",
        "retire": "Retire", "ratings": "Ratings", "outside": "Outside", "cases": "Cases", "errors": "Errors", "checks": "Checks",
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
        # twelve months together, so that seasons do not look like a trend
        h = self.frames["history"].sort_values(["Department", "Month"])
        g = h.groupby("Department")
        for new, old in (("Joined year", "Joined people"), ("Left year", "Left people")):
            h[new] = g[old].transform(lambda s: s.rolling(12, min_periods=12).sum())
        h["Average year"] = g["People"].transform(lambda s: s.rolling(12, min_periods=12).mean())
        self.frames["history"] = h[h.Month >= pd.Timestamp(2011, 7, 1)]
        for f in self.frames.values():
            for c in f.columns:
                if str(f[c].dtype).startswith("datetime"):
                    f[c] = pd.to_datetime(f[c]).dt.date
        self.measures = self.formulas()
        self.pages = self.layout()
        self.glossary = self.words()

    def formulas(self):
        now = f'Months[Month name] = "{self.now}"'
        ago = f'Months[Month name] = "{self.now[:4]}2016"'
        last = "LASTDATE(Months[Month])"
        rows = [
            ("people", "People", "history", f"CALCULATE(SUM(History[People]), {last})", INT, "Employees in the file on the last day of the last month you chose."),
            ("people_now", "People today", "history", f"CALCULATE(SUM(History[People]), {now})", INT, f"Employees at the end of {self.now}."),
            ("people_ago", "People a year before", "history", f'CALCULATE(SUM(History[People]), Months[Month name] = "{self.now[:4]}{int(self.now[4:]) - 1}")', INT, ""),
            ("change_year", "Change in a year", "history", "[People today] - [People a year before]", INT, ""),
            ("change_share", "Change in a year, in percent", "history", "DIVIDE([Change in a year], [People a year before])", PCT1, ""),
            ("best", "Best estimate", "months", f"CALCULATE(SUM(Months[Best people]), {last})", INT, "Reported people, plus the ones who were missing and came back within three months, minus the ones counted twice."),
            ("reported", "Reported people", "months", f"CALCULATE(SUM(Months[Reported people]), {last})", INT, "The number in the file."),
            ("joined", "People who joined", "history", "SUM(History[Joined people])", INT, "Joining records of the month."),
            ("left", "People who left", "history", "SUM(History[Left people])", INT, "Leaving records of the month."),
            ("turnover", "Turnover", "history", f"CALCULATE(DIVIDE(SUM(History[Left year]), SUM(History[Average year])), {last})", PCT1, "People who left in twelve months, divided by the average number of people in those months."),
            ("hiring", "Hiring", "history", f"CALCULATE(DIVIDE(SUM(History[Joined year]), SUM(History[Average year])), {last})", PCT1, "People who joined in twelve months, divided by the average number of people."),
            ("turnover_now", "Turnover in 12 months", "history", f"CALCULATE(DIVIDE(SUM(History[Left year]), SUM(History[Average year])), {now})", PCT1, ""),
            ("joined_now", "People who joined in 12 months", "history", f"CALCULATE(SUM(History[Joined year]), {now})", INT, ""),
            ("left_now", "People who left in 12 months", "history", f"CALCULATE(SUM(History[Left year]), {now})", INT, ""),
            ("gap", "Not explained by records", "months", "SUM(Months[Difference people])", INT, "Reported people, minus last month plus joined minus left."),
            ("gap_share", "Difference, in percent of people", "months", "DIVIDE([Not explained by records], [Reported people])", {"kind": "percent", "decimals": 2}, ""),
            ("b_people", "People in the balance", "balance", "SUM(Balance[People])", INT, "Every reason with its sign. All reasons together give the people at the end."),
            ("b_open", "People at the start", "balance", 'CALCULATE([People in the balance], Reasons[Kind] = "Headcount")', INT, ""),
            ("b_close", "People at the end", "balance", "[People in the balance]", INT, ""),
            ("b_joined", "Joined", "balance", 'CALCULATE([People in the balance], Reasons[Kind] = "Joined") + 0', INT, ""),
            ("b_left", "Left", "balance", '0 - CALCULATE([People in the balance], Reasons[Kind] = "Left")', INT, ""),
            ("b_moved", "Moved between units", "balance", 'CALCULATE([People in the balance], Reasons[Kind] = "Moved") + 0', INT, ""),
            ("b_open_question", "Not explained", "balance", '0 - CALCULATE([People in the balance], Reasons[Kind] = "Not explained")', INT, "People who are gone, minus people who came, without a record that says why."),
            ("b_question_share", "Not explained, in percent", "balance", "DIVIDE([Not explained], [People at the start])", PCT1, ""),
            ("b_step", "People", "balance", "SUM(Balance[People])", INT, ""),
            ("moved", "People who moved", "moves", "SUM(Moves[People])", INT, f"Moves of at least {SMALLEST} people between two units."),
            ("why", "Leavers", "leaving", "SUM(Leaving[People])", INT, ""),
            ("age_now", f"People in {self.now[-4:]}", "ages", f"CALCULATE(SUM(Ages[People]), {now})", INT, "", "ages_n"),
            ("age_ago", "People in 2016", "ages", f"CALCULATE(SUM(Ages[People]), {ago})", INT, "", "ages_n"),
            ("ages_n", "People in the age table", "ages", "SUM(Ages[People])", INT, "Used to hide groups with fewer than ten people."),
            ("pay_n", "People with pay shown, by grade", "pay", "SUM(Pay[Paid people])", INT, "Used to hide groups with fewer than ten people."),
            ("dept_pay_n", "People with pay shown", "pay_department", "SUM(Averages[Paid people])", INT, "Used to hide groups with fewer than ten people."),
            ("young", "Share under 30", "ages", 'DIVIDE(CALCULATE(SUM(Ages[People]), Ages[Age order] <= 2), SUM(Ages[People]))', PCT1, ""),
            ("older", "Share 60 and over", "ages", 'DIVIDE(CALCULATE(SUM(Ages[People]), Ages[Age order] >= 9, Ages[Age order] <= 10), SUM(Ages[People]))', PCT1, ""),
            ("service_now", "People by years of service", "service", f"CALCULATE(SUM(Service[People]), {now})", INT, ""),
            ("edu_now", "People by education", "education", f"CALCULATE(SUM(Education[People]), {now})", INT, ""),
            ("managers", "Managers", "roles", f'CALCULATE(SUM(Roles[People]), Roles[Role] = "Managers", {now})', INT, ""),
            ("span", "People per manager", "roles", f'DIVIDE(CALCULATE(SUM(Roles[People]), Roles[Role] <> "Managers", {now}), [Managers])', ONE, "Everybody who is not a manager, divided by the managers."),
            ("typical", "Typical pay", "pay", "AVERAGE(Pay[Typical amount])", USD, "Half of the people in this grade earn more, half earn less. A year of full-time work, before bonuses.", "pay_n"),
            ("real", "Typical pay in today's prices", "pay", "SUMX(Pay, Pay[Typical amount] * Pay[Price factor] * Pay[Paid people]) / SUM(Pay[Paid people])", USD, "Pay of earlier years, raised by the increase in consumer prices since then."),
            ("low", "One in ten earns less than", "pay", "AVERAGE(Pay[Low amount])", USD, "", "pay_n"),
            ("high", "One in ten earns more than", "pay", "AVERAGE(Pay[High amount])", USD, "", "pay_n"),
            ("average_pay", "Average pay", "pay_department", "DIVIDE(SUM(Averages[Pay amount]), SUM(Averages[Paid people]))", USD, "Average of the records that show pay.", "dept_pay_n"),
            ("shown", "Records that show pay", "pay_department", "DIVIDE(SUM(Averages[Paid people]), SUM(Averages[People])) + 0", PCT, "The publisher hides pay for many records. A low share means that the average says little."),
            ("job_people", "People in this job", "jobs", f"CALCULATE(SUM(Jobs[People]), {now})", INT, ""),
            ("job_ago", "Ten years before", "jobs", f"CALCULATE(SUM(Jobs[People]), {ago})", INT, ""),
            ("job_old", "Share aged 60 or more", "jobs", f"DIVIDE(CALCULATE(SUM(Jobs[People aged 60 or more]), {now}), [People in this job])", PCT, ""),
            ("job_pay", "Typical pay in this job", "jobs", f"CALCULATE(AVERAGE(Jobs[Typical amount]), {now})", USD, "", "job_people"),
            ("can_retire", "Can retire", "retire", "DIVIDE(SUM(Retire[Eligible people]), SUM(Retire[Permanent people]))", PCT1, "Permanent staff who meet the age and service rules for retirement. The publisher counts them."),
            ("rating", "Share of people rated", "ratings", "SUM(Ratings[Share of people])", PCT1, ""),
            ("quit_rate", "Quit in a month", "outside", "AVERAGE(Outside[Quit rate])", PCT1, "People who quit in a month, as a share of all jobs."),
            ("left_rate", "Left in a month", "outside", "AVERAGE(Outside[Left rate])", PCT1, ""),
            ("hired_rate", "Hired in a month", "outside", "AVERAGE(Outside[Hired rate])", PCT1, ""),
            ("cases", "Cases", "cases", "COUNTROWS(Cases)", INT, ""),
            ("late", "Share late", "cases", 'DIVIDE(CALCULATE([Cases], Cases[In time] = "Late"), [Cases]) + 0', PCT, "Cases that missed the agreed time, as the desk itself recorded it."),
            ("case_hours", "Average hours to solve", "cases", "AVERAGE(Cases[Hours to solve])", INT, ""),
            ("waited", "Share that waited for the requester", "cases", 'DIVIDE(CALCULATE([Cases], Cases[Waited for the requester] = "Yes"), [Cases]) + 0', PCT, ""),
            ("wrong", "Share of wrong records", "errors", "DIVIDE(SUM(Errors[Wrong records]), SUM(Errors[Checked records]))", PCT1, "Only units with at least one wrong record are in the publisher's list, so this is higher than the share for everybody."),
            ("wrong_n", "Wrong records", "errors", "SUM(Errors[Wrong records])", INT, ""),
            ("concerned", "People concerned", "checks", "SUM(Checks[People concerned])", INT, ""),
        ]  # fmt: skip
        out = []
        for id_, name, home, formula, fmt, note, *rest in rows:
            x = {"id": id_, "name": name, "tableId": home, "expression": formula, "format": fmt}
            if note:
                x["description"] = note
            if rest:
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
        now = h[h.Month == h.Month.max()]
        turnover = now["Left year"].sum() / now["Average year"].sum()
        people, joined, left = now.People.sum(), now["Joined year"].sum(), now["Left year"].sum()
        r = self.frames["retire"].groupby("When order")[["Eligible people", "Permanent people"]].sum()
        can = (r["Eligible people"] / r["Permanent people"]).tolist()
        year = [str(y) for y in range(2012, 2027)]
        recent = self.frames["months"]["Month name"].tolist()[-14:]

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
                text("s_text", (0, 0, 24, 5), f"{people:,.0f} people. In twelve months {left:,.0f} left and {joined:,.0f} joined.", "Real records of the U.S. federal government, without names. Click any bar or point: the page filters itself and says what the number means."),
                visual("s_people", "card", (0, 5, 6, 4), None, values=m("people_now")),
                visual("s_joined", "card", (6, 5, 6, 4), None, values=m("joined_now")),
                visual("s_left", "card", (12, 5, 6, 4), None, values=m("left_now")),
                visual("s_turn", "card", (18, 5, 6, 4), None, values=m("turnover_now")),
                visual("s_line", "line", (0, 9, 24, 12), "People at the end of every month", {"sort": "axisAsc", "slots": [BLUE], "near": True, "maxCategories": 400, "subtitle": "The number in the file. Small steps up and down can come from late files. The next page explains them. The scale does not start at zero.", "next": "Open the page Does it add up? to see why this month moved."}, axis=col("months", "Month"), values=m("people")),
                reading("s_say", (0, 21, 24, 5), "The departments, in words", col("departments", "Department"), m("left_now"), "department", "departments"),
                visual("s_dept", "bar", (0, 26, 12, 27), "People by department", {"sort": "valueDesc", "dataLabels": True, "slots": [BLUE], "maxCategories": 26, "subtitle": "Click a department to filter this page.", "next": "Compare this department with the others in the table on the right."}, axis=col("departments", "Department"), values=m("people_now")),
                visual("s_table", "table", (12, 26, 12, 27), "Change in a year", {"totals": True}, columns=[col("departments", "Department")], values=[m("people_now"), m("change_year"), m("change_share"), m("turnover_now")]),
            ]},
            {"id": "adds", "name": "Does it add up?", "visuals": [
                text("d_text", (0, 0, 24, 5), f"{gone:,.0f} people disappeared from this report in September 2026. {recorded:,.0f} have a leaving record.", f"The usual sum, last month plus joined minus left, was wrong by {gap:,.0f}. This page gives every person a reason. Choose another month or a department, then click a reason."),
                month("d_month", (0, 5, 7, 4)), dept("d_dept", (7, 5, 8, 4)),
                visual("d_q", "card", (15, 5, 9, 4), None, values=m("b_open_question")),
                visual("d_walk", "walk", (0, 9, 24, 18), "From the start of the month to its end", {"subtitle": "Full bars are people. Short bars are changes. The scale starts just below the smallest number, so that the changes are visible.", "slots": [JOINED, LEFT, MOVED, OPEN, GREY], "next": "The table below now shows the units with this reason."}, axis=col("reasons", "Reason"), legend=col("reasons", "Kind"), values=m("b_step")),
                visual("d_flow", "flow", (0, 27, 24, 16), "Where people moved in this month", {"subtitle": f"Moves of at least {SMALLEST} people between two units. The thickness shows the number of people.", "next": "A thick line is almost always a reorganisation. Give both units one line in the report that says so."}, start=col("moves", "From unit"), end=col("moves", "To unit"), values=m("moved")),
                reading("d_say", (0, 43, 24, 5), "The units, in words", col("units", "Unit"), m("b_open_question"), "unit", "units"),
                visual("d_units", "table", (0, 48, 24, 18), "Units with the most people that no record explains", {"totals": False, "sort": "valueDesc", "subtitle": f"Units with at least {SMALLEST} people. Smaller ones are put together."}, columns=[col("units", "Unit"), col("departments", "Department")], values=[m("b_open_question"), m("b_question_share"), m("b_open"), m("b_joined"), m("b_left"), m("b_moved"), m("b_close")]),
            ]},
            {"id": "checks", "name": "Data quality", "visuals": [
                text("q_text", (0, 0, 24, 5), "Six checks decide whether a number can go out", "Five of 184 months stop at these checks. The board shows the last fourteen months. Click a box to read what was found."),
                visual("q_board", "board", (0, 5, 24, 11), "The six checks", {"subtitle": "An empty box is fine. A question mark needs a note. An exclamation mark stops the number.", "next": "The rule, its limit and the text for the note are on the site, under Headcount check."}, rows=col("checks", "Check"), columns=col("months", "Month name"), legend=col("checks", "Result"), values=m("concerned"), filters=[only("fq", "months", "Month name", *recent)]),
                visual("q_gap", "column", (0, 16, 24, 12), "Difference between the file and the records, every month", {"sort": "axisAsc", "maxCategories": 400, "slots": [OPEN], "subtitle": "Above zero: more people than the records explain. Below zero: fewer. Within half a percent is normal."}, axis=col("months", "Month"), values=m("gap_share")),
                reading("q_say", (0, 28, 24, 5), "The fields, in words", col("errors", "Field"), m("wrong_n"), "field", "fields", [only("fq2", "months", "Month name", self.now)]),
                visual("q_field", "bar", (0, 33, 12, 16), f"Wrong records by field, {self.now}", {"sort": "valueDesc", "dataLabels": True, "maxCategories": 12, "slots": [OPEN], "subtitle": "From the publisher's own validation. The type of tenure leads, because one of its codes was retired in autumn 2026."}, axis=col("errors", "Field"), values=m("wrong_n"), filters=[only("fq3", "months", "Month name", self.now)]),
                visual("q_dept", "heatmap", (12, 33, 12, 16), "Share of wrong records", {"colorScale": "pink", "dataLabels": True, "subtitle": "Large departments, last six months."}, rows=col("departments", "Department"), columns=col("months", "Month name"), values=m("wrong"), filters=[only("fq4", "months", "Month name", *recent[-6:]), only("fq5", "departments", "Department", "Navy", "Army", "Air Force", "Other defense", "Veterans Affairs", "Homeland Security", "Justice", "Treasury", "Agriculture", "Health")]),
            ]},
            {"id": "turnover", "name": "Joined and left", "visuals": [
                text("j_text", (0, 0, 24, 4), f"Turnover is {turnover:.1%} in twelve months", "People who left in twelve months, divided by the average number of people. The large wave of September 2025 left the twelve months in September 2026."),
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
                visual("w_age", "pyramid", (0, 9, 14, 17), "Age, October 2016 and October 2026", {"slots": [GREY, JOINED], "next": "Click a department first. The shape is very different between them."}, axis=col("ages", "Age"), values=m("age_ago"), y=m("age_now"), filters=[only("fw1", "ages", "Age", *AGE)]),
                visual("w_line", "line", (14, 9, 10, 17), "Share of young and older people", {"sort": "axisAsc", "slots": [JOINED, MOVED], "endLabels": True, "subtitle": "Every October."}, axis=col("months", "Year"), values=[m("young"), m("older")], filters=[only("fw2", "months", "Month name", *[f"Oct {y}" for y in range(2011, 2027)])]),
                visual("w_serv", "column", (0, 26, 12, 12), "Years of service", {"sort": "axisAsc", "dataLabels": False, "slots": [BLUE]}, axis=col("service", "Service"), values=m("service_now")),
                visual("w_edu", "bar", (12, 26, 12, 12), "Education", {"sort": "axisAsc", "dataLabels": True, "slots": [OLIVE]}, axis=col("education", "Education"), values=m("edu_now")),
                reading("w_say", (0, 38, 24, 5), "The jobs, in words", col("jobs", "Job"), m("job_people"), "job", "jobs"),
                visual("w_jobs", "table", (0, 43, 24, 18), "The largest jobs", {"totals": False, "sort": "valueDesc"}, columns=[col("jobs", "Job"), col("jobs", "Job family")], values=[m("job_people"), m("job_ago"), m("job_old"), m("job_pay")], filters=[only("fw3", "months", "Month name", "Oct 2016", self.now)]),
            ]},
            {"id": "pay", "name": "Pay", "visuals": [
                text("p_text", (0, 0, 24, 5), "Pay went up, and prices went up too", "Typical pay in the main pay table of the government. Earlier years are shown in the prices of October 2026, so that a line that falls means less buying power."),
                visual("p_line", "line", (0, 5, 24, 13), "Typical pay in today's prices", {"sort": "axisAsc", "endLabels": True, "slots": [0, 0, GREY, 0, JOINED, 0, BLUE, 0, LEFT, 0, MOVED], "subtitle": "Every October. Half of the people in a grade earn more, half earn less."}, axis=col("months", "Year"), legend=col("pay", "Grade"), values=m("real"), filters=[only("fp1", "pay", "Grade", "Grade 5", "Grade 7", "Grade 9", "Grade 11", "Grade 13")]),
                reading("p_say", (0, 18, 24, 5), "The grades, in words", col("pay", "Grade"), m("typical"), "grade", "grades", [only("fp2", "months", "Month name", self.now)], overlap=True),
                visual("p_table", "table", (0, 23, 12, 18), f"The pay table, {self.now}", {"totals": False}, columns=[col("pay", "Grade")], values=[m("low"), m("typical"), m("high")], filters=[only("fp3", "months", "Month name", self.now)]),
                visual("p_dept", "table", (12, 23, 12, 18), "Average pay by department, and how many records show it", {"totals": True, "sort": "valueDesc", "subtitle": "Compare departments only when most of their records show pay."}, columns=[col("departments", "Department")], values=[m("average_pay"), m("shown")], filters=[only("fp4", "months", "Month name", self.now)]),
            ]},
            {"id": "talent", "name": "Talent and succession", "visuals": [
                text("t_text", (0, 0, 24, 5), f"{can[0]:.0%} can retire today, {can[3]:.0%} within five years", "Three facts for a talent review: who can leave soon, which jobs depend on older staff, and how performance is rated. The first and the third come straight from the publisher."),
                visual("t_ret", "heatmap", (0, 5, 14, 22), "Permanent staff who can retire", {"colorScale": "orange", "dataLabels": True, "next": "Start with the jobs on the right. A person who can retire is not a person who will."}, rows=col("retire", "Department"), columns=col("retire", "When"), values=m("can_retire")),
                visual("t_jobs", "bar", (14, 5, 10, 22), "Jobs with the largest share aged 60 or more", {"sort": "valueDesc", "dataLabels": True, "maxCategories": 14, "slots": [MOVED], "subtitle": "Jobs with at least 5,000 people."}, axis=col("jobs", "Job"), values=m("job_old"), filters=[since("ft1", "jobs", "People", 5000), only("ft2", "months", "Month name", self.now)]),
                visual("t_rate", "column", (0, 27, 24, 12), "Performance ratings, financial year 2025", {"sort": "axisAsc", "dataLabels": True, "slots": [BLUE], "subtitle": "726,111 people. Almost nobody is below 3, so the scale separates people only at the top.", "next": "Before a pay decision leans on this scale, ask whether the three upper steps mean the same in every department."}, axis=col("ratings", "Rating"), values=m("rating")),
            ]},
            {"id": "others", "name": "Compared with others", "visuals": [
                text("o_text", (0, 0, 24, 5), "People quit the government much less often than other jobs", "Official monthly survey of the U.S. Bureau of Labor Statistics. The same definition for every industry, so the comparison is fair."),
                visual("o_line", "line", (0, 5, 24, 13), "People who quit in a month", {"sort": "axisAsc", "maxCategories": 400, "endLabels": True, "slots": [GREY, LEFT, JOINED, MOVED], "subtitle": "Share of all jobs. Not adjusted for seasons."}, axis=col("months", "Month name"), legend=col("outside", "Industry"), values=m("quit_rate"), filters=[only("fo1", "outside", "Industry", "All private industries", "Federal government", "Professional and business services", "Private education and health")]),
                reading("o_say", (0, 18, 24, 5), "The industries, in words", col("outside", "Industry"), m("quit_rate"), "industry", "industries", [since("fo2", "months", "Month", "2025-11-01")], overlap=True),
                visual("o_bar", "bar", (0, 23, 12, 15), "Quit in a month, average of the last twelve months", {"sort": "valueDesc", "dataLabels": True, "slots": [LEFT]}, axis=col("outside", "Industry"), values=m("quit_rate"), filters=[since("fo3", "months", "Month", "2025-11-01")]),
                visual("o_hire", "bar", (12, 23, 12, 15), "Hired in a month, average of the last twelve months", {"sort": "valueDesc", "dataLabels": True, "slots": [JOINED]}, axis=col("outside", "Industry"), values=m("hired_rate"), filters=[since("fo4", "months", "Month", "2025-11-01")]),
            ]},
            {"id": "desk", "name": "Question desk", "visuals": [
                text("k_text", (0, 0, 24, 5), "Every time a case changes hands, it gets later", "24,918 real cases of an IT service desk, used here to plan how a shared question queue should work. The company and the people are anonymous."),
                visual("k_n", "card", (0, 5, 6, 4), None, values=m("cases")),
                visual("k_late", "card", (6, 5, 6, 4), None, values=m("late")),
                visual("k_hours", "card", (12, 5, 6, 4), None, values=m("case_hours")),
                visual("k_wait", "card", (18, 5, 6, 4), None, values=m("waited")),
                visual("k_moves", "column", (0, 9, 12, 13), "Share late, by the number of hand-overs", {"sort": "axisAsc", "dataLabels": True, "slots": [OPEN], "next": "Send a case to the right person the first time. A short form that asks for the right facts does most of the work."}, axis=col("cases", "Handed over"), values=m("late")),
                visual("k_waited", "column", (12, 9, 12, 13), "Share late, when the desk had to ask back", {"sort": "axisAsc", "dataLabels": True, "slots": [OPEN]}, axis=col("cases", "Waited for the requester"), values=m("late")),
                reading("k_say", (0, 22, 24, 5), "The teams, in words", col("cases", "Team"), m("cases"), "team", "teams"),
                visual("k_team", "table", (0, 27, 24, 18), "The teams", {"totals": True, "sort": "valueDesc"}, columns=[col("cases", "Team")], values=[m("cases"), m("late"), m("case_hours"), m("waited")]),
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
        "format": "nusabi-report", "version": 15, "app": "NusaBI 0.1.0", "savedAt": "2026-12-27T12:00:00.000Z", "name": "Everyone Accounted For",
        "model": {"tables": r.tables(), "relationships": r.relationships(), "measures": r.measures},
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
