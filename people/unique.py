"""How many people are one of a kind when a few facts about them are known. No names needed.

Eight broad fields give 256 combinations. For each of them this counts the people who are alone in their group,
and the people in groups with fewer than ten members.
"""

from __future__ import annotations

import time

from .paths import DATA
from .results import save
from .trace import connect

FIELDS = ["u", "job", "age", "service", "edu", "st", '"role"', "contract"]


def run(month: str, say=print) -> None:
    con, start = connect("8GB"), time.time()
    codes = ", ".join(f"dense_rank() over (order by {f})::int as f{i}" for i, f in enumerate(FIELDS))
    con.execute(f"create table r as select {codes} from '{DATA}/build/people_{month}.parquet'")
    total = con.execute("select count(*) from r").fetchone()[0]
    out = [[0, 0]]
    for mask in range(1, 1 << len(FIELDS)):
        keys = ", ".join(f"f{i}" for i in range(len(FIELDS)) if mask >> i & 1)
        one, few = con.execute(f"select count(*) filter (n = 1), coalesce(sum(n) filter (n < 10), 0) from (select count(*) n from r group by {keys})").fetchone()
        out.append([int(one), int(few)])
    save("unique", {"month": month, "total": total, "fields": ["unit", "job", "age", "service", "education", "state", "role", "contract"], "counts": out})
    say(f"256 combinations, {time.time() - start:.0f} s, all fields: {out[-1][0]:,} people are one of a kind ({out[-1][0] / total:.0%})")
