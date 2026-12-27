"""The monthly check. It looks for a new month, follows every record, runs the six checks and writes a draft.

It never publishes anything. The result is a proposal for a person: publish, publish with a note, or hold.

    python -m people.gate --new      is there a month that was not checked before?
    python -m people.gate            check the newest month and remember it
    python -m people.gate 202609     check a month of your choice, and remember nothing
"""

from __future__ import annotations

import json
import os
import sys

from . import balance, checks, facts, history, reasons, trace
from .names import nice
from .paths import ROOT, WORK
from .source import KINDS, fetch, files, label, newest, number

OUT = ROOT / "gate"
WORDS = {"publish": "Publish", "note": "Publish with a note", "hold": "Do not publish yet"}
AGENCY = {"NV": "Navy", "AR": "Army", "AF": "Air Force", "DD": "other defense", "VA": "Veterans Affairs", "HS": "Homeland Security", "DJ": "Justice", "TR": "Treasury",
          "AG": "Agriculture", "HE": "Health", "IN": "Interior", "TD": "Transportation", "SZ": "Social Security", "CM": "Commerce"}  # fmt: skip
FIELDS = {"no_job": "job", "no_edu": "education", "no_tenure": "type of tenure"}


def count_records(kind: str, months: list[str]) -> str:
    con = trace.connect("4GB")
    category = {"accessions": "accession_category_code", "separations": "separation_category_code"}[kind]
    parts = [f"""select '{m}' ym, {newest(kind)[m].version} v, true cur, agency_subelement_code u, agency_code ag, {category} cat, count(*)::int n
        from '{newest(kind)[m].path}' group by 4, 5, 6""" for m in months if m in newest(kind)]  # fmt: skip
    path = str(WORK / f"fresh_{kind}.parquet")
    con.execute(f"copy ({' union all '.join(parts)}) to '{path}'")
    return path


def describe(found: dict, name) -> str:
    n, detail = f"{abs(found['n']):,}", found["detail"]
    match found["check"]:
        case "adds_up":
            return f"Joining and leaving records do not explain {n} of the change."
        case "emptied":
            return f"{n} people are gone from {len(detail)} units without a record: {units(detail, name)}."
        case "records":
            return "Very few leaving records: " + ", ".join(f"{AGENCY[d[0]]} {'fewer than 10' if d[2] < 10 else f'{d[2]:,}'} instead of about {d[1]:,}" for d in detail) + "."
        case "twice":
            return f"About {n} records are repeated: {units(detail, name)}."
        case "codes":
            return f"{n} people are in a unit code that is not on the list."
        case _:
            return f"{n} people have an empty or invalid field: {', '.join(FIELDS[f] for f in detail)}."


def units(detail: list, name) -> str:
    rest = len(detail) - 4
    return ", ".join(f"{name(d[0])} ({d[2]:,})" for d in detail[:4]) + (f" and {rest} more" if rest > 0 else "")


def run(month: str | None = None, say=print) -> dict:
    WORK.mkdir(parents=True, exist_ok=True)
    for kind in KINDS:
        files(kind, refresh=True)
    m = month or max(newest("employment"))
    mi = number(m)
    near = [label(mi - k) for k in range(3, -1, -1)]
    # a leaving record belongs to one person only, so the two months before are followed as well: they may have used it already
    pairs = near[1:]
    history.unpack(near[0])
    for k in near:
        fetch(newest("employment")[k])
    for kind in ("accessions", "separations"):
        for k in near:
            fetch(newest(kind)[k])
        history.records(kind, count_records(kind, near))
    trace.run(pairs, say)
    facts.run(near, say)
    con = reasons.run(pairs, WORK / "gate.duckdb", say)
    balance.run(con, store=WORK / "gate-balance.parquet", say=say)
    con.execute(f"""insert into balance by name select mi, u, ag, open, n "close", 0 sent_joined, 0 sent_left, 0 joined, 0 "left", 0 last_day, 0 moved_in, 0 moved_out, 0 missing, 0 away,
        lost gone, 0 back, 0 here, 0 twice, 0 untwice from '{history.UNITS}' where mi = {mi - 12} and open is not null""")
    checks.build(con)
    result = checks.judge(con, mi)
    # the month before comes first, so that a unit that is gone keeps its name
    names = {}
    for k in near[-2:]:
        names |= dict(con.execute(f"select agency_subelement_code, any_value(agency_subelement) from '{newest('employment')[k].path}' group by 1").fetchall())
    name = lambda u: nice(names.get(u, u), u)  # noqa: E731
    top = con.execute(f"""select u, open, gone + missing + away lost, sent_left from balance where mi = {mi} and gone + missing + away >= 10 order by 3 desc limit 10""").fetchall()
    lines = [f"# {WORDS[result['decision']]}: headcount of {month_name(m)}", "",
             f"The file has **{result['head']:,}** people. Last month it had {result['before']:,}. Records say that {result['joined']:,} joined and {result['left']:,} left, "
             f"so the file has {abs(result['gap']):,} {'more' if result['gap'] > 0 else 'fewer'} people than expected.", "", "## What the six checks found", ""]  # fmt: skip
    lines += [f"- **{'Stop' if f['level'] == 'hold' else 'Note'}**: {describe(f, name)}" for f in result["found"]] or ["- All six checks are fine."]
    lines += ["", "## Units to ask first", "", "| Unit | People before | Gone without a record so far | Leaving records |", "|---|---:|---:|---:|"]
    lines += [f"| {name(u)} | {o:,} | {lost:,} | {'under 10' if 0 < left < 10 else f'{left:,}'} |" for u, o, lost, left in top]
    lines += ["", "People who are gone may come back in the next file. The newest month is always provisional.", "",
              "This is a draft. A person reads it, asks the units, and decides."]  # fmt: skip
    OUT.mkdir(exist_ok=True)
    (OUT / f"{m}.md").write_text("\n".join(lines) + "\n")
    (OUT / f"{m}.json").write_text(json.dumps(result, indent=1))
    if month is None:
        history.extend(con, pairs, near)
    say("\n".join(lines))
    if target := os.environ.get("GITHUB_OUTPUT"):
        with open(target, "a") as f:
            f.write(f"month={m}\ndecision={result['decision']}\ntitle={WORDS[result['decision']]}: headcount of {month_name(m)}\n")
    return result


def month_name(m: str) -> str:
    names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    return f"{names[int(m[4:]) - 1]} {m[:4]}"


def is_new() -> bool:
    """True when the publisher has a month without a draft in the folder gate."""
    for kind in KINDS:
        files(kind, refresh=True)
    m = max(newest("employment"))
    fresh = not (OUT / f"{m}.json").exists()
    if target := os.environ.get("GITHUB_OUTPUT"):
        with open(target, "a") as f:
            f.write(f"new={'yes' if fresh else 'no'}\n")
    print(f"{month_name(m)} is new." if fresh else f"No new month. The newest one is {month_name(m)}, and it was checked before.")
    return fresh


if __name__ == "__main__":
    if sys.argv[1:] == ["--new"]:
        is_new()
    else:
        run(*sys.argv[1:2])
