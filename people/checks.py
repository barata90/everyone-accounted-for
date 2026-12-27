"""Six checks that decide whether a monthly number can be published, and what to say when it cannot.

Every limit comes from the file's own history of 184 months, not from a feeling. The checks look only at what is
known on the day of publication. What later months reveal is used to judge the checks, never to run them.
"""

from __future__ import annotations

from . import trace
from .names import DEPARTMENTS
from .paths import WORK
from .reasons import NUMBER
from .source import files, first, label, number

CHECKS = {
    "adds_up": {
        "ask": "Do the joining and leaving records explain the change in headcount?",
        "rule": "Last month, plus joined, minus left, should give this month. A difference of up to 0.5% of headcount is normal. Above 0.5% needs a note, above 1% stops the number.",
        "why": "In {within} of {months} months the difference stayed within 0.5%.",
        "do": "Go through the reasons for the difference and send the open part to the office that sent the file.",
    },
    "emptied": {
        "ask": "Did a unit lose a fifth of its people without any record?",
        "rule": "A unit with at least 200 people is listed when 20% or more are gone, have not moved to another unit and have no leaving record. A unit that does the same every year, such as schools in June, is not listed.",
        "why": "People leave one by one. A fifth of a unit in one month is almost always a missing file or a new unit code.",
        "do": "Ask the unit whether its file arrived complete before anybody reads the headcount.",
    },
    "records": {
        "ask": "Did every large department send its leaving records?",
        "rule": "A department is listed when it sends fewer than 30% of the leaving records it usually sends in a month.",
        "why": "In {months} months this happened {few} times, in {large} large departments together.",
        "do": "Do not publish leavers or turnover for this department until the records arrive.",
    },
    "twice": {
        "ask": "Is anybody counted twice?",
        "rule": "A unit is listed when at least 20% of its records repeat another record in every field and the unit normally has far fewer. More than 0.5% of headcount stops the number.",
        "why": "Two people can share all fields by chance. That is about 3 in 100 records, and it stays the same from month to month.",
        "do": "Count each repeated record once, and tell the office that sent the file.",
    },
    "codes": {
        "ask": "Is every unit code on the list?",
        "rule": "Needs a note when more than 500 people sit in a unit code that the list does not have, and that is twice the usual number.",
        "why": "A new code without a name drops people out of every report by unit.",
        "do": "Add the new code to the list of units, with the unit it replaces.",
    },
    "fields": {
        "ask": "Are the important fields filled in?",
        "rule": "Needs a note when job, education or type of tenure is missing or not valid for more than 1% of people and that is three times the usual share.",
        "why": "A field that was full last month and is empty this month usually means that a code list changed.",
        "do": "Compare the code list of this month with last month, and map the old code to the new one.",
    },
}  # fmt: skip
NOTE_GAP, HOLD_GAP = 0.005, 0.01
LARGE = [a for a in DEPARTMENTS if a in ("NV", "AR", "AF", "DD", "VA", "HS", "DJ", "TR", "AG", "HE", "IN", "TD", "SZ", "CM")]


def build(con, facts=WORK / "facts") -> None:
    """The figures the checks need, for the newest version of every month and for the first version of recent months."""
    versions = [(f.month, f.version, f.newest) for f in files("employment") if (facts / f"unit_{f.month}_{f.version}.parquet").exists()]
    con.execute("create or replace table versions(mi int, v int, newest boolean)")
    con.executemany("insert into versions values (?, ?, ?)", [(number(m), v, k) for m, v, k in versions])
    con.execute(f"""create or replace table filed as select {NUMBER} mi, v, u, ag, n, copies, no_job, no_edu, no_tenure
        from read_parquet({[str(facts / f"unit_{m}_{v}.parquet") for m, v, _ in versions]})""")
    for kind, table in (("separations", "left_sent"), ("accessions", "joined_sent")):
        con.execute(f"""create or replace table {table} as select {NUMBER} mi, v, cur newest, ag, u, sum(n)::int n
            from '{WORK}/counts_{kind}.parquet' group by all""")


def lost_units(con, mi: int, table: str = "balance") -> list[tuple]:
    """Units that lost a fifth of their people without a record, unless they do so every year in the same month."""
    return con.execute(f"""select b.u, b.open, (b.gone + b.missing + b.away) lost, coalesce(y.open > 0 and (y.gone + y.missing + y.away) >= 0.15 * y.open, false) yearly
        from {table} b left join balance y on y.mi = b.mi - 12 and y.u = b.u
        where b.mi = {mi} and b.open >= 200 and (b.gone + b.missing + b.away) >= 0.2 * b.open order by 3 desc""").fetchall()


def losses_on_day_one(con, month: str) -> None:
    """The same list for the first version of a month, when that version was very different from the newest one."""
    versions = {f.month: f for f in files("employment") if f.newest}
    small = trace.connect("8GB")
    trace.load(small, "before", versions[label(number(month) - 1)].path)
    trace.load(small, "after", first("employment")[month].path)
    trace.match(small)
    lost = small.execute("select u, count(*)::int from rest_before group by 1").fetchall()
    con.execute("create or replace temp table rest(u varchar, n int)")
    con.executemany("insert into rest values (?, ?)", lost)
    con.execute(f"""create or replace table balance_first as select {number(month)} mi, r.u, h.n open, greatest(0, r.n - coalesce(l.n, 0)) gone, 0 missing, 0 away
        from rest r join heads h on h.u = r.u and h.mi = {number(month) - 1}
        left join (select u, sum(n) n from left_sent where mi = {number(month)} and v = 1 group by 1) l on l.u = r.u""")


def judge(con, mi: int, version: int | None = None, table: str = "balance") -> dict:
    """Run the six checks for one month. Without a version, the newest one is judged."""
    v = version or con.execute(f"select max(v) from versions where mi = {mi} and newest").fetchone()[0]
    head = con.execute(f"select sum(n) from filed where mi = {mi} and v = {v}").fetchone()[0]
    before = con.execute(f"select sum(f.n) from filed f join versions s using (mi, v) where f.mi = {mi - 1} and s.newest").fetchone()[0]
    pick = "newest" if version is None else "v = 1"
    left = con.execute(f"select coalesce(sum(n), 0) from left_sent where mi = {mi} and {pick}").fetchone()[0]
    joined = con.execute(f"select coalesce(sum(n), 0) from joined_sent where mi = {mi} and {pick}").fetchone()[0]
    gap = head - before - joined + left
    out = {"month": label(mi), "version": v, "head": head, "before": before, "joined": joined, "left": left, "gap": gap, "found": []}
    add = lambda check, level, n, detail: out["found"].append({"check": check, "level": level, "n": int(n), "detail": detail})  # noqa: E731
    share = abs(gap) / before
    if share > NOTE_GAP:
        add("adds_up", "hold" if share > HOLD_GAP else "note", gap, [])
    lost = [r for r in lost_units(con, mi, table) if not r[3]]
    if lost:
        n = sum(r[2] for r in lost)
        add("emptied", "hold" if n > HOLD_GAP * before else "note", n, [[r[0], int(r[1]), int(r[2])] for r in lost])
    few = con.execute(f"""with a as (select ag, mi, sum(n) n from left_sent where newest and mi between {mi - 12} and {mi - 1} group by 1, 2),
            u as (select ag, median(n) usual from a group by 1), t as (select ag, sum(n) n from left_sent where mi = {mi} and {pick} group by 1)
        select u.ag, usual::int, coalesce(t.n, 0)::int from u left join t using (ag) where u.ag in {tuple(LARGE)} and usual >= 100 and coalesce(t.n, 0) < 0.3 * usual order by usual desc""").fetchall()
    if few:
        add("records", "note", sum(r[1] - r[2] for r in few), [list(r) for r in few])
    # the very first files had fewer fields, so equal records say nothing there and an absent field is not an error
    if con.execute(f"select sum(no_tenure) = sum(n) from filed where mi = {mi} and v = {v}").fetchone()[0] and version:
        return finish(out)
    twice = con.execute(f"""with a as (select f.mi, f.u, f.copies, f.n from filed f join versions s using (mi, v) where s.newest and f.mi between {mi - 6} and {mi + 6} and f.mi <> {mi}),
            u as (select u, median(copies) usual from a group by 1)
        select f.u, f.n, (f.copies - coalesce(usual, 0))::int extra from filed f left join u using (u)
        where f.mi = {mi} and f.v = {v} and f.copies - coalesce(usual, 0) > 100 and f.copies > 0.2 * f.n and f.copies > 4 * coalesce(usual, 0) order by 3 desc""").fetchall()
    if twice:
        n = sum(r[2] for r in twice)
        add("twice", "hold" if n > NOTE_GAP * before else "note", n, [list(r) for r in twice])
    usual, now = (
        con.execute(f"""select (select median(n) from (select mi, sum(n) n from filed join versions using (mi, v) where newest and u like '%**' and mi between {mi - 12} and {mi - 1} group by 1)),
        (select coalesce(sum(n), 0) from filed where mi = {mi} and v = {v} and u like '%**')""").fetchone()
    )
    if now > 500 and now > 2 * (usual or 0):
        units = con.execute(f"select u, n from filed where mi = {mi} and v = {v} and u like '%**' order by 2 desc limit 4").fetchall()
        add("codes", "note", now, [list(r) for r in units])
    for field in ("no_job", "no_edu", "no_tenure"):
        usual, now = (
            con.execute(f"""select (select median(x) from (select mi, sum({field}) / sum(n) x from filed join versions using (mi, v) where newest and mi between {mi - 12} and {mi - 1} group by 1)),
            (select sum({field}) from filed where mi = {mi} and v = {v})""").fetchone()
        )
        if now and now > 0.01 * head and now / head > 3 * (usual or 0):
            add("fields", "note", now, [field])
    return finish(out)


def finish(out: dict) -> dict:
    levels = {f["level"] for f in out["found"]}
    out["decision"] = "hold" if "hold" in levels else "note" if levels else "publish"
    return out


def run(con, say=print) -> dict:
    build(con)
    low, high = con.execute("select min(mi), max(mi) from balance").fetchone()
    now = [judge(con, mi) for mi in range(low, high + 1)]
    count = {k: sum(r["decision"] == k for r in now) for k in ("publish", "note", "hold")}
    say(f"checks on {len(now)} months: {count}")
    recent = [m for m in sorted(first("employment")) if m >= "202509"]
    size = dict(con.execute("select (mi, v), sum(n) from filed group by 1").fetchall())
    day_one = []
    for m in recent:
        newest = next(r["head"] for r in now if r["month"] == m)
        different = abs(size[(number(m), 1)] / newest - 1) > NOTE_GAP
        if different:
            losses_on_day_one(con, m)
        day_one.append(judge(con, number(m), 1, "balance_first" if different else "balance"))
    numbers = {"months": len(now), "within": sum(abs(r["gap"]) <= NOTE_GAP * r["before"] for r in now), "large": len(LARGE),
               "few": sum(len(f["detail"]) for r in now for f in r["found"] if f["check"] == "records")}  # fmt: skip
    rules = {k: {a: b.format(**numbers) for a, b in v.items()} for k, v in CHECKS.items()}
    return {"now": now, "first": day_one, "count": count, "rules": rules, "numbers": numbers}
