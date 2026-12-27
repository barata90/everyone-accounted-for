"""Everything the site shows about headcount, written as small files."""

from __future__ import annotations

import json

import duckdb

from .balance import PARTS, SIGNS
from .names import DEPARTMENTS, OTHERS, department, nice
from .paths import DATA, SMALLEST, WORK
from .privacy import hide, or_few
from .source import label, number

CODES = {**{name: code for code, name in DEPARTMENTS.items()}, OTHERS: "ZZ"}


def save(name: str, value) -> None:
    path = DATA / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, separators=(",", ":"), ensure_ascii=False))


def unit_names(con) -> dict[str, tuple[str, str]]:
    rows = con.execute(f"select u, name, ag from '{WORK}/units.parquet'").fetchall()
    return {u: (nice(name, u), department(ag)) for u, name, ag in rows}


def months(con, checks: dict) -> None:
    cols = ["open", "close", "sent_joined", "sent_left", *PARTS]
    rows = con.execute(f"select mi, {', '.join(f'sum("{c}")::int' for c in cols)} from balance group by 1 order by 1").fetchall()
    # people who were out of the file for one to three months and came back were probably employees all along
    absent = dict(
        con.execute("""select m.mi, count(*)::int from (select distinct mi from balance) m join gone g on g.mi <= m.mi
        join gone_why w on w.id = g.id and w.kind = 'back' and w.shift <= 3 and m.mi < g.mi + w.shift group by 1""").fetchall()
    )
    twice = dict(con.execute("select mi, sum(twice)::int from balance group by 1").fetchall())
    found = {r["month"]: r for r in checks["now"]}
    out = {"months": [label(r[0]) for r in rows], **{c: [r[i + 1] for r in rows] for i, c in enumerate(cols)}}
    out["absent"] = [absent.get(r[0], 0) for r in rows]
    out["best"] = [r[2] + absent.get(r[0], 0) - twice.get(r[0], 0) for r in rows]
    out["decision"] = [found[m]["decision"] for m in out["months"]]
    out["gap"] = [found[m]["gap"] for m in out["months"]]
    save("months", out)


def units(con, names) -> None:
    """One file for each month: every unit with ten people or more, and where people moved to.

    A unit never shows a reason with fewer than ten people, and no unit with fewer than ten people has a line of its own.
    All small numbers of a department go to one extra line. If that line would show fewer than ten people itself, the
    next smallest unit joins it. So every single line closes, the department stays exact, and nothing can be worked out.
    """
    cols = list(PARTS)
    used = {}
    for (mi,) in con.execute("select distinct mi from balance order by 1").fetchall():
        rows = con.execute(f'select u, ag, open, "close", sent_joined, sent_left, {", ".join(f'"{c}"' for c in cols)} from balance where mi = {mi}').fetchall()
        lines = []
        by_department: dict[str, list] = {}
        for u, ag, *v in rows:
            # a few records of one department have an empty unit code, so the list of names decides before the code does
            by_department.setdefault(names[u][1] if u in names else department(ag), []).append((u, v[:4], {c: SIGNS[c] * x for c, x in zip(cols, v[4:], strict=True)}))
        for name, group in by_department.items():
            own, pool = split(group)
            for u, head, signed in own:
                shown, small = hide(signed)
                for c in signed.keys() - shown.keys():
                    pool["parts"][c] += signed[c]
                # a side with fewer than ten people is not shown, and its people move to the line of the small numbers
                start, end = (x if 0 < x < SMALLEST else 0 for x in head[:2])
                small += start - end
                lines.append([u, or_few(head[0]), or_few(head[1]), or_few(head[2]), or_few(head[3]), *(shown.get(c, 0) for c in cols), small])
                pool["small"] -= small
                used[u] = name
            shown, small = hide(pool["parts"])
            if any(pool["head"]) or any(shown.values()):
                code = f"{CODES[name]}~~"
                lines.append([code, *pool["head"][:2], *(or_few(x) for x in pool["head"][2:]), *(shown.get(c, 0) for c in cols), small + pool["small"]])
                used[code] = name
        flows = con.execute(f"select ua, ub, n from moves where mi = {mi} and n >= {SMALLEST} order by n desc, ua, ub").fetchall()
        used.update({x: x[:2] for f in flows for x in f[:2]})
        save(f"unit/{label(mi)}", {"rows": sorted(lines, key=lambda r: (-(r[2] or 0), r[0])), "flows": [list(f) for f in flows]})
    look = {}
    for u in sorted(used):
        look[u] = ["Small units and small numbers", used[u]] if u.endswith("~~") else list(names.get(u, (nice("INVALID", u), department(u[:2]))))
    save("units", {"cols": ["unit", "open", "close", "sent_joined", "sent_left", *cols, "small"], "names": look})


def split(group: list) -> tuple[list, dict]:
    """Which units of a department get a line of their own, and what the common line of the small ones holds."""
    size = lambda x: max(x[1][0], x[1][1])  # noqa: E731
    group = sorted(group, key=lambda x: (size(x), x[0]))
    pool = {"head": [0, 0, 0, 0], "parts": dict.fromkeys(PARTS, 0), "small": 0}
    # people on a side that is too small to be shown are counted in the common line
    hidden = lambda side: sum(x[1][side] for x in group if 0 < x[1][side] < SMALLEST and size(x) >= SMALLEST)  # noqa: E731
    pool["head"][0], pool["head"][1] = hidden(0), hidden(1)
    while group and (size(group[0]) < SMALLEST or any(0 < x < SMALLEST for x in pool["head"][:2])):
        _, head, signed = group.pop(0)
        for i, x in enumerate(head):
            # its small side is in the common line already
            pool["head"][i] += 0 if i < 2 and 0 < x < SMALLEST <= max(head[:2]) else x
        for c, x in signed.items():
            pool["parts"][c] += x
    return group, pool


def checks_file(checks: dict, names) -> None:
    for r in (*checks["now"], *checks["first"]):
        for f in r["found"]:
            if f["check"] == "records":
                f["detail"] = [[ag, usual, or_few(sent)] for ag, usual, sent in f["detail"]]
    keep = lambda r: {k: r[k] for k in ("month", "head", "before", "joined", "left", "gap", "decision", "found")}  # noqa: E731
    first = [{**keep(r), "version": r["version"]} for r in checks["first"]]
    save("checks", {"rules": checks["rules"], "numbers": checks["numbers"], "count": checks["count"], "months": {r["month"]: r["found"] for r in checks["now"]}, "first": first})


def changes(con) -> None:
    """The number of people who joined and left, on the first day and today."""
    out = {}
    for kind in ("accessions", "separations"):
        rows = con.execute(
            f"""select ym, sum(n) filter (v = 1)::int, sum(n) filter (cur)::int, max(v) from '{WORK}/counts_{kind}.parquet' where ym >= '202509' group by 1 having max(v) > 1 order by 1"""
        ).fetchall()
        out[kind] = [list(r) for r in rows]
    save("changes", out)


def september(con, month: str) -> None:
    """The people behind the picture on the first page: everybody who was in last month's file and is not in this one."""
    mi = number(month)
    rows = con.execute(f"""select u, ag, "left", last_day, missing + away, gone, joined, back, here from balance where mi = {mi}""").fetchall()
    out: dict[str, list[int]] = {}
    for r in rows:
        d = department(r[1])
        out[d] = [a + b for a, b in zip(out.get(d, [0] * 7), r[2:], strict=True)]
    total = [sum(v[i] for v in out.values()) for i in range(7)]
    save("start", {"month": month, "parts": ["left", "last_day", "missing", "gone", "joined", "back", "here"], "total": total,
                   "departments": {d: [or_few(x) for x in v] for d, v in sorted(out.items(), key=lambda kv: -sum(kv[1][:4]))}})  # fmt: skip


def run(checks: dict, store=WORK / "build.duckdb", month: str = "202609", say=print) -> None:
    con = duckdb.connect(str(store), read_only=True)
    names = unit_names(con)
    months(con, checks)
    units(con, names)
    checks_file(checks, names)
    changes(con)
    september(con, month)
    size = sum(p.stat().st_size for p in DATA.rglob("*.json"))
    say(f"results written, {size / 1e6:.1f} MB")
