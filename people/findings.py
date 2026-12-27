"""The four findings on the first page, with every number taken from the files. Dated, because the publisher may correct them."""

from __future__ import annotations

import duckdb

from .names import nice
from .paths import WORK
from .privacy import or_few
from .results import save
from .source import newest


def run(say=print) -> dict:
    con = duckdb.connect(str(WORK / "build.duckdb"), read_only=True)
    names = dict(con.execute(f"select u, name from '{WORK}/units.parquet'").fetchall())
    twice = con.execute("select u, extra from doubled where mi = 2026 * 12 + 6 order by 2 desc").fetchall()
    sizes = {u: [r[0] for r in con.execute(f"select n from heads where u = '{u}' and mi between 2026 * 12 + 5 and 2026 * 12 + 7 order by mi").fetchall()] for u, _ in twice}
    left = con.execute(
        f"select ym, ag, sum(n)::int from '{WORK}/counts_separations.parquet' where cur and ag in ('AR', 'AF') and ym between '202508' and '202610' group by 1, 2 order by 1"
    ).fetchall()
    files = newest("employment")
    tenure = {}
    for m in ("202608", "202609", "202610"):
        tenure[m] = dict(con.execute(f"select tenure_code, count(*)::int from '{files[m].path}' group by 1").fetchall())
    fields = len(con.execute(f"describe select * from '{files['202606'].path}'").fetchall())
    out = {
        "date": "2026-12-27",
        "fields": fields,
        "twice": {"people": sum(n for _, n in twice), "units": [[nice(names[u], u), n, sizes[u]] for u, n in twice]},
        "left": {ag: [[ym, or_few(n)] for ym, a, n in left if a == ag] for ag in ("AR", "AF")},
        "tenure": {m: {"three": t.get("3", 0), "invalid": t.get("*", 0)} for m, t in tenure.items()},
    }
    save("findings", out)
    say(f"findings: {out['twice']['people']:,} counted twice, tenure {out['tenure']}")
    return out
