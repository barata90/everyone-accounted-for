"""The tables behind the dashboard. NusaBI and the Power BI project read the same ones.

Every table holds counts of people, never persons. A group with fewer than ten people is put together with others
before it is written, so the file itself holds no small group. Hiding it on the screen only would not be enough.
"""

import json

import duckdb
import pandas as pd

from people.names import ORDER, OTHERS, department, nice
from people.pack import families
from people.paths import DATA, RAW, ROOT, SMALLEST, WORK
from people.quits import by_facts, starters
from people.source import label

FIRST_UNIT_MONTH = "202311"  # units and reasons: the last three years
GOVERNMENT = ROOT / "sources" / "publisher"
REASONS = [  # name, order, kind, column in the unit files, meaning, what to do
    ("At the start", 0, "Headcount", "open", "Everybody in the file of the month before.", "Nothing. This is the starting point."),
    ("Joined", 1, "Joined", "joined", "New in this month's file, with a joining record.", "Nothing. This is a normal start."),
    ("Left", 2, "Left", "left", "Gone from the file, with a leaving record.", "Nothing. This is a normal end."),
    ("Left on the last day of the month before", 3, "Left", "last_day", "Their leaving record belongs to the month before. They worked until its last day, so they were still in that file.", "Say in the report whether people who leave on the last day still count."),
    ("Moved in from another unit", 4, "Moved", "moved_in", "The same person, now under another unit code.", "Tell both units, so that nobody reads a reorganisation as hiring."),
    ("Moved out to another unit", 5, "Moved", "moved_out", "The same person, now under another unit code.", "Tell both units, so that nobody reads a reorganisation as a loss."),
    ("Back in the file", 6, "Not explained", "back", "Missing in an earlier file, and here again now.", "Correct the earlier month, or add a note to it."),
    ("Here without a joining record", 7, "Not explained", "here", "In the file, and no record says when or how they joined.", "Ask the unit for the joining records."),
    ("Counted twice", 8, "Not explained", "twice", "Records that repeat another record in every field.", "Count each person once, and tell the office that sent the file."),
    ("Missing here, back within three months", 9, "Not explained", "missing", "Not in this file, back in a later one, and no leaving record. Most likely employees all along.", "Ask for the missing file before the number is used."),
    ("Away, back within a year", 10, "Not explained", "away", "Not in this file, back after four to twelve months.", "Check whether this is unpaid leave or seasonal work."),
    ("Gone without a leaving record", 11, "Not explained", "gone", "No longer in the file, and no record says why.", "Send the list to the unit and ask for the leaving records."),
    ("Double count removed", 12, "Not explained", "untwice", "The repeated records of the month before are gone again.", "Correct the month before."),
    ("Small numbers, put together", 13, "Small numbers", "small", "Reasons with fewer than ten people in this unit. They are shown as one number, so nobody can be singled out.", "Ask the unit if the details matter."),
]  # fmt: skip
AGES = ["LESS THAN 20", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64", "65 OR MORE"]
AGE_NAMES = ["Under 20", "20 to 24", "25 to 29", "30 to 34", "35 to 39", "40 to 44", "45 to 49", "50 to 54", "55 to 59", "60 to 64", "65 and over"]
SERVICE = ["Under 1 year", "1 to 2 years", "3 to 4 years", "5 to 9 years", "10 to 14 years", "15 to 19 years", "20 to 24 years", "25 to 29 years", "30 years or more"]
SERVICE_KEYS = ["0", "1", "3", "5", "10", "15", "20", "25", "30"]
EDU = ["HIGH SCHOOL OR LESS", "SOME COLLEGE OR ASSOCIATES DEGREE", "BACHELORS DEGREE", "MASTERS OR PROFESSIONAL DEGREE", "DOCTORATE DEGREE"]
EDU_NAMES = ["High school or less", "Some college", "Bachelor degree", "Master or professional degree", "Doctorate"]
WHY_LEFT = {"SC": "Quit", "SD": "Retired", "SE": "Retired", "SF": "Retired", "SG": "Retired", "SA": "Moved to another agency", "SB": "Moved to another agency",
            "SJ": "Contract ended or dismissed", "SI": "Contract ended or dismissed", "SH": "Job cuts"}  # fmt: skip
WHY_ORDER = ["Quit", "Retired", "Moved to another agency", "Contract ended or dismissed", "Job cuts", "Other"]
CHECK_NAMES = {"adds_up": "Does it add up?", "emptied": "Did a unit suddenly empty?", "records": "Are all leaving records here?", "twice": "Is anybody counted twice?",
               "codes": "Are all unit codes known?", "fields": "Are the fields filled in?"}  # fmt: skip


def day(month: str) -> pd.Timestamp:
    return pd.Timestamp(int(month[:4]), int(month[4:]), 1)


class Tables:
    def __init__(self):
        self.db = duckdb.connect(str(WORK / "build.duckdb"), read_only=True)
        self.db.execute("set threads = 2")
        self.m = json.loads((DATA / "months.json").read_text())
        self.u = json.loads((DATA / "units.json").read_text())
        self.recent = [m for m in self.m["months"] if m >= FIRST_UNIT_MONTH]
        self.rows = {m: json.loads((DATA / "unit" / f"{m}.json").read_text()) for m in self.recent}
        seen: dict[str, int] = {}
        for name, _ in self.u["names"].values():
            seen[name] = seen.get(name, 0) + 1
        self.unit_name = {c: (f"{n}, {d}" if c.endswith("~~") else n if seen[n] == 1 else f"{n} ({c})") for c, (n, d) in self.u["names"].items()}

    def facts(self, name: str) -> pd.DataFrame:
        f = self.db.execute(f"select ym, ag, k, n, pay_n, pay_sum from read_parquet('{WORK}/facts/{name}_*.parquet') where ym >= '201001'").df()
        f["Department"] = f.ag.map(department)
        return f

    @staticmethod
    def safe(f: pd.DataFrame, group: str, count: str = "People") -> pd.DataFrame:
        """Put groups with fewer than ten people into one line for each month and department."""
        small = f[count] < SMALLEST
        rest = f[small].groupby(["Month", "Department"], as_index=False)[count].sum()
        rest[group] = "Small groups, put together"
        rest = rest[rest[count] >= SMALLEST]
        return pd.concat([f[~small], rest], ignore_index=True)

    def months(self) -> pd.DataFrame:
        out = pd.DataFrame({"Month": [day(m) for m in self.m["months"]]})
        out["Month name"] = [d.strftime("%b %Y") for d in out.Month]
        out["Month order"] = range(len(out))
        out["Year"] = [str(d.year) for d in out.Month]
        out["Decision"] = [{"publish": "Publish", "note": "Publish with a note", "hold": "Hold"}[x] for x in self.m["decision"]]
        out["Decision order"] = [{"publish": 0, "note": 1, "hold": 2}[x] for x in self.m["decision"]]
        for col, key in (("Reported people", "close"), ("Best people", "best"), ("Joining records", "sent_joined"), ("Leaving records", "sent_left"), ("Difference people", "gap")):
            out[col] = self.m[key]
        return out

    def departments(self) -> pd.DataFrame:
        return pd.DataFrame({"Department": ORDER, "Department order": range(len(ORDER))})

    def units(self) -> pd.DataFrame:
        return pd.DataFrame([(c, self.unit_name[c], d) for c, (_, d) in self.u["names"].items()], columns=["Unit code", "Unit", "Department"])

    def reasons(self) -> pd.DataFrame:
        return pd.DataFrame([(r[0], r[1], r[2], ["Headcount", "Joined", "Left", "Moved", "Not explained", "Small numbers"].index(r[2]), r[4], r[5]) for r in REASONS],
                            columns=["Reason", "Reason order", "Kind", "Kind order", "Meaning", "What to do"])  # fmt: skip

    def balance(self) -> pd.DataFrame:
        at = {c: i for i, c in enumerate(self.u["cols"])}
        out = []
        for m, f in self.rows.items():
            for r in f["rows"]:
                for name, _, _, column, _, _ in REASONS:
                    v = r[at[column]]
                    if v:
                        out.append((day(m), r[0], name, v))
        return pd.DataFrame(out, columns=["Month", "Unit code", "Reason", "People"])

    def heads(self) -> pd.DataFrame:
        at = {c: i for i, c in enumerate(self.u["cols"])}
        rows = [(day(m), r[0], r[at["close"]], r[at["sent_joined"]], r[at["sent_left"]]) for m, f in self.rows.items() for r in f["rows"]]
        counts = dict.fromkeys(["People", "Joined people", "Left people"], "Int64")  # an empty field means fewer than ten people
        return pd.DataFrame(rows, columns=["Month", "Unit code", *counts]).astype(counts)

    def moves(self) -> pd.DataFrame:
        rows = [(day(m), self.unit_name[a], self.unit_name[b], self.u["names"][a][1], self.u["names"][b][1], n) for m, f in self.rows.items() for a, b, n in f["flows"]]
        return pd.DataFrame(rows, columns=["Month", "From unit", "To unit", "From department", "To department", "People"])

    def history(self) -> pd.DataFrame:
        """Every department in every month since 2010: people, joined, left."""
        f = self.db.execute("""with h as (select mi, ag, sum(n) n from heads where mi >= 24121 group by 1, 2), j as (select mi, substr(u, 1, 2) ag, sum(n) n from sent_joined group by 1, 2),
              l as (select mi, substr(u, 1, 2) ag, sum(n) n from sent_left group by 1, 2)
            select mi, ag, coalesce(h.n, 0) n, coalesce(j.n, 0) j, coalesce(l.n, 0) l from h full join j using (mi, ag) full join l using (mi, ag) where mi >= 24121""").df()  # fmt: skip
        f["Month"] = [day(label(int(x))) for x in f.mi]
        f["Department"] = f.ag.map(department)
        f = f[f.Month >= pd.Timestamp(2011, 6, 1)]
        out = f.groupby(["Month", "Department"], as_index=False)[["n", "j", "l"]].sum().rename(columns={"n": "People", "j": "Joined people", "l": "Left people"})
        out = out.astype({"People": int, "Joined people": int, "Left people": int}).sort_values(["Department", "Month"], ignore_index=True)
        # twelve months together, so that seasons do not look like a trend. Counted before the small numbers of single months are hidden
        g = out.groupby("Department")
        for new, column in (("Joined year", "Joined people"), ("Left year", "Left people")):
            out[new] = g[column].transform(lambda s: s.rolling(12, min_periods=12).sum())
        out["Average year"] = g["People"].transform(lambda s: s.rolling(12, min_periods=12).mean())
        for column in ("Joined people", "Left people"):
            out[column] = self.months_with_few(out, column)
        return out

    @staticmethod
    def months_with_few(f: pd.DataFrame, column: str) -> pd.Series:
        """Hide a month of a department in which one to nine people joined or left. Their records are counted with the small agencies.

        The sum of twelve months is shown as well. If only one of these twelve were hidden, it could be worked out, so the next smallest is hidden with it.
        """
        values, moved = f[column].astype("Int64").copy(), {}
        for name, group in f.groupby("Department"):
            if name == OTHERS:
                continue
            v = group[column].tolist()
            gone = {i for i, x in enumerate(v) if 0 < x < SMALLEST}
            while alone := next((w for w in (range(i, i + 12) for i in range(len(v) - 11)) if len(gone & set(w)) == 1), None):
                gone.add(min((i for i in alone if i not in gone), key=lambda i: v[i]))
            for i in gone:
                at = group.index[i]
                moved[f.Month[at]] = moved.get(f.Month[at], 0) + v[i]
                values[at] = pd.NA
        rest = f.index[f.Department == OTHERS]
        values[rest] += pd.Series([moved.get(f.Month[i], 0) for i in rest], index=rest, dtype="Int64")
        return values

    def leaving(self) -> pd.DataFrame:
        f = self.db.execute(f"select ym, ag, cat, sum(n) n from read_parquet('{WORK}/counts_separations.parquet') where cur and ym >= '201106' group by 1, 2, 3").df()
        f["Month"], f["Department"], f["Why"] = f.ym.map(day), f.ag.map(department), f.cat.map(lambda c: WHY_LEFT.get(c, "Other"))
        out = f.groupby(["Month", "Department", "Why"], as_index=False).n.sum().rename(columns={"n": "People"}).astype({"People": int})
        out = self.safe(out, "Why")
        out["Why order"] = out.Why.map(lambda w: WHY_ORDER.index(w) if w in WHY_ORDER else 6)
        return out

    def _band(self, name, keys, names, column) -> pd.DataFrame:
        f = self.facts(name)
        f = f[f.ym.str[4:].isin(["10"]) | (f.ym >= "202511")]
        f["Month"] = f.ym.map(day)
        look = dict(zip(keys, names, strict=True))
        f[column] = f.k.map(lambda k: look.get(k, "Not reported"))
        out = f.groupby(["Month", "Department", column], as_index=False).n.sum().rename(columns={"n": "People"}).astype({"People": int})
        out = self.safe(out, column)
        order = {**{n: i for i, n in enumerate(names)}, "Not reported": 90, "Small groups, put together": 91}
        out[f"{column} order"] = out[column].map(order)
        return out

    def ages(self) -> pd.DataFrame:
        return self._band("age", AGES, AGE_NAMES, "Age")

    def service(self) -> pd.DataFrame:
        keys = SERVICE if (self.facts("service").k == SERVICE[0]).any() else SERVICE_KEYS
        return self._band("service", keys, SERVICE, "Service")

    def education(self) -> pd.DataFrame:
        return self._band("edu", EDU, EDU_NAMES, "Education")

    def roles(self) -> pd.DataFrame:
        return self._band("sup", ["Managers", "Team leaders", "Staff"], ["Managers", "Team leaders", "Staff"], "Role")

    def pay(self) -> pd.DataFrame:
        """Typical pay in the main pay table, every October, next to prices."""
        f = self.db.execute(
            f"select ym, gr, n, pay_n, q, mean from read_parquet('{WORK}/facts/grade_*.parquet') where (substr(ym, 5, 2) = '10' and ym >= '201110') and gr between '03' and '15'"
        ).df()
        prices = pd.read_csv(RAW / "bls" / "cpi.csv", parse_dates=["observation_date"]).set_index("observation_date").CPIAUCNS
        base = prices[pd.Timestamp(2026, 10, 1)]
        # October 2025 was never collected, because the statistics office was closed. The months around it stand in.
        at = lambda d: prices[d] if pd.notna(prices[d]) else (prices[d - pd.DateOffset(months=1)] + prices[d + pd.DateOffset(months=1)]) / 2  # noqa: E731
        f["Month"] = f.ym.map(day)
        out = pd.DataFrame({"Month": f.Month, "Grade": "Grade " + f.gr.str.lstrip("0"), "Grade order": f.gr.astype(int), "Paid people": f.pay_n.astype(int),
                            "Typical amount": [q[2] for q in f.q], "Low amount": [q[0] for q in f.q], "High amount": [q[4] for q in f.q]})  # fmt: skip
        out["Price factor"] = [base / at(d) for d in out.Month]
        return out[out["Paid people"] >= 30]

    def pay_department(self) -> pd.DataFrame:
        f = self.db.execute(
            f"select ym, ag, sum(n)::int n, sum(pay_n)::int pay_n, sum(pay_sum) pay_sum from read_parquet({[str(p) for p in sorted((WORK / 'facts').glob('unit_*10_*.parquet'))]}) where ym >= '201110' group by 1, 2"
        ).df()
        f["Month"], f["Department"] = f.ym.map(day), f.ag.map(department)
        out = f.groupby(["Month", "Department"], as_index=False)[["n", "pay_n", "pay_sum"]].sum()
        return out.rename(columns={"n": "People", "pay_n": "Paid people", "pay_sum": "Pay amount"}).astype({"People": int, "Paid people": int})

    def jobs(self) -> pd.DataFrame:
        f = self.db.execute(
            f"select f.ym, f.occ, f.n, f.pay_n, f.mid, f.over60, j.name, j.fam, j.family from read_parquet('{WORK}/facts/job_*.parquet') f join '{WORK}/jobs.parquet' j using (occ) where f.ym in ('201610', '202110', '202510', '202610')"
        ).df()
        fam = families(set(zip(f.fam, f.family, strict=True)))
        f = f[(f.n >= SMALLEST) & (f.name != "INVALID")]
        out = pd.DataFrame(
            {
                "Month": f.ym.map(day),
                "Job": f.name.map(nice),
                "Job family": f.fam.map(fam),
                "People": f.n.astype(int),
                "Typical amount": f.mid.where(f.pay_n >= 30),
                "People aged 60 or more": f.over60.where(f.over60 >= SMALLEST),
            }
        )
        return out.sort_values(["Month", "People"], ascending=[True, False])

    def retire(self) -> pd.DataFrame:
        lines = (GOVERNMENT / "demographics-employees-by-retirement-eligibility.csv").read_text().splitlines()
        start = next(i for i, x in enumerate(lines) if x.startswith("Department,"))
        rows = pd.read_csv(pd.io.common.StringIO("\n".join(lines[start:])))
        out = []
        for r in rows.itertuples(index=False):
            who = r[0].strip()
            total = int(str(r[1]).replace(",", ""))
            for when, share in zip(("Now", "Within 1 year", "Within 2 years", "Within 5 years", "Within 10 years"), r[2:7], strict=True):
                out.append(
                    (
                        OFFICIAL.get(who, nice(who)),
                        when,
                        ("Now", "Within 1 year", "Within 2 years", "Within 5 years", "Within 10 years").index(when),
                        total,
                        round(total * float(str(share).strip("%")) / 100),
                    )
                )
        return pd.DataFrame(out, columns=["Department", "When", "When order", "Permanent people", "Eligible people"])

    def ratings(self) -> pd.DataFrame:
        names = ["1, not acceptable", "2, needs to improve", "3, fully successful", "4, more than expected", "5, outstanding"]
        return pd.DataFrame({"Rating": names, "Rating order": range(5), "Share of people": [0.002, 0.003, 0.382, 0.220, 0.393]})

    def outside(self) -> pd.DataFrame:
        f = pd.read_csv(RAW / "bls" / "jolts.csv", parse_dates=["date"])
        f = f[f.date >= "2011-06-01"]
        out = f.pivot_table(index=["date", "industry"], columns="rate", values="value").reset_index()
        return out.rename(columns={"date": "Month", "industry": "Industry", "HIR": "Hired rate", "QUR": "Quit rate", "TSR": "Left rate"}).assign(
            **{"Hired rate": lambda d: d["Hired rate"] / 100, "Quit rate": lambda d: d["Quit rate"] / 100, "Left rate": lambda d: d["Left rate"] / 100}
        )[["Month", "Industry", "Hired rate", "Quit rate", "Left rate"]]

    def cases(self) -> pd.DataFrame:
        from people import cases

        con = duckdb.connect()
        cases.load(con)
        f = con.execute(
            """select cast(opened as date) "Day", coalesce(team, 'No team') "Team", coalesce(category, 'No category') "Category", substr(priority, 5) "Priority", least(moves, 5) mv, waited, late, took from cases"""
        ).df()
        f["Day"] = pd.to_datetime(f["Day"])
        f["Handed over"] = f.mv.map({0: "Never", 1: "Once", 2: "Twice", 3: "3 times", 4: "4 times", 5: "5 or more"})
        f["Handed over order"] = f.mv
        f["Waited for the requester"] = f.waited.map({True: "Yes", False: "No"})
        f["In time"] = f.late.map({True: "Late", False: "In time"})
        f["Hours to solve"] = f.took.round(1)
        return f[["Day", "Team", "Category", "Priority", "Handed over", "Handed over order", "Waited for the requester", "In time", "Hours to solve"]].sort_values(
            ["Day", "Team", "Category", "Priority", "Hours to solve"]
        )

    def errors(self) -> pd.DataFrame:
        f = self.db.execute(
            f"""select "month" "Month", agency, field, sum(errors)::int e, sum(records)::int r from '{GOVERNMENT}/data-quality-error-rates.parquet' group by 1, 2, 3"""
        ).df()
        f["Month"] = pd.to_datetime(f["Month"])
        f["Department"], f["Field"] = f.agency.map(department), f.field.map(lambda x: x.replace("_", " ").capitalize())
        out = f.groupby(["Month", "Department", "Field"], as_index=False)[["e", "r"]].sum()
        return out.rename(columns={"e": "Wrong records", "r": "Checked records"})

    def quits(self) -> pd.DataFrame:
        """Everybody with regular hours by six facts about them, and how many of them quit in the last twelve months."""
        return by_facts(self.recent[-1])

    def starters(self) -> pd.DataFrame:
        """People who started in one month, and how many of them are still in the file later."""
        f = starters(self.recent[-1])
        return pd.DataFrame({"Start month": f.start.map(day), "Month": f.month.map(day), "People": f.people.astype(int)})

    def checks(self) -> pd.DataFrame:
        found = json.loads((DATA / "checks.json").read_text())["months"]
        out = []
        for m in self.recent:
            hit = {f["check"]: f for f in found[m]}
            for i, (key, name) in enumerate(CHECK_NAMES.items()):
                f = hit.get(key)
                out.append(
                    (
                        day(m),
                        name,
                        i,
                        "Fine" if f is None else {"note": "Needs a note", "hold": "Stops the number"}[f["level"]],
                        0 if f is None else {"note": 1, "hold": 2}[f["level"]],
                        0 if f is None else abs(f["n"]),
                    )
                )
        return pd.DataFrame(out, columns=["Month", "Check", "Check order", "Result", "Result order", "People concerned"])


OFFICIAL = {
    "SMALL BUSINESS ADMINISTRATION": "Small Business", "NUCLEAR REGULATORY COMMISSION": "Nuclear Regulation", "NATIONAL SCIENCE FOUNDATION": "National Science Foundation",
    "DEPARTMENT OF HOUSING AND URBAN DEVELOPMENT": "Housing", "NATIONAL AERONAUTICS AND SPACE ADMINISTRATION": "Space (NASA)", "NON CFO ACT AGENCY": "Small agencies",
    "DEPARTMENT OF HEALTH AND HUMAN SERVICES": "Health", "DEPARTMENT OF TRANSPORTATION": "Transportation", "DEPARTMENT OF WAR": "Defense, all four", "DEPARTMENT OF VETERANS AFFAIRS": "Veterans Affairs",
    "DEPARTMENT OF HOMELAND SECURITY": "Homeland Security", "DEPARTMENT OF JUSTICE": "Justice", "DEPARTMENT OF THE TREASURY": "Treasury", "DEPARTMENT OF AGRICULTURE": "Agriculture",
    "DEPARTMENT OF THE INTERIOR": "Interior", "SOCIAL SECURITY ADMINISTRATION": "Social Security", "DEPARTMENT OF COMMERCE": "Commerce", "DEPARTMENT OF ENERGY": "Energy",
    "ENVIRONMENTAL PROTECTION AGENCY": "Environment", "DEPARTMENT OF LABOR": "Labor", "DEPARTMENT OF STATE": "State", "GENERAL SERVICES ADMINISTRATION": "General Services",
    "DEPARTMENT OF EDUCATION": "Education", "OFFICE OF PERSONNEL MANAGEMENT": "Personnel Management", "U.S. AGENCY FOR INTERNATIONAL DEVELOPMENT": "International Development",
}  # fmt: skip
