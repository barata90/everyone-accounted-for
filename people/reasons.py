"""Give every person who disappears from a monthly file a reason, and every person who appears in one.

The order matters. A leaving record is the best evidence, so it is tried first: same month, the month before
(people whose last day was the last day of the month are still in that month's file), then the months after
(late records). Next come people who return within a year, and last the records whose service date was corrected,
which look like one person leaving and another arriving on the same day.
"""

from __future__ import annotations

import time

import duckdb

from .paths import WORK
from .source import files, number
from .trace import FIELDS, FOLDER

STORE = WORK / "reasons.duckdb"

NUMBER = "(cast(substr(ym, 1, 4) as int) * 12 + cast(substr(ym, 5, 2) as int))"
FULL = "u,scd,occ,edu,pp,gr,vet,age,ten,app,ws,sup"
GOOD = "u,scd,occ,edu,pp,gr,vet"
SHORT = "u,scd,occ"
AGENCY = "ag,scd,occ,edu"
ANYWHERE = "scd,occ,edu,vet"
ORDER = "mi, u, scd, occ, edu, pp, gr, age, vet, ten, app, ws, sup"  # equal records get their numbers in a fixed order, so every run gives the same result
RECORD_ROUNDS = [
    (0, FULL), (0, GOOD), (0, SHORT), (-1, FULL), (-1, GOOD), (-1, SHORT), (0, AGENCY),
    (1, GOOD), (1, SHORT), (0, "u,scd,edu"), (-1, AGENCY), (0, ANYWHERE), (-1, ANYWHERE),
]  # fmt: skip
LATE_ROUNDS = [(2, GOOD), (3, GOOD), (-2, GOOD), (-3, GOOD)]
# a corrected service date moves the years of service by one month more or less than expected
CORRECTED_ROUNDS = [
    ("u,occ,edu,pp,gr,age,vet,ten,app,ws,sup", 1), ("u,occ,edu,pp,gr,age,vet,ten,app,ws,sup", 0),
    ("u,occ,edu,pp,gr,age,vet,ten,app,ws,sup", 2), ("u,occ,edu,pp,gr,vet", 1), ("u,occ,edu,pp,gr,vet", 0),
    ("u,occ,edu,pp,gr,vet", 2), ("u,edu,vet,age", 1), ("u,edu,vet,age", 0), ("ag,occ,edu,vet,pp", 1), ("ag,occ,edu,vet,pp", 0),
]  # fmt: skip


def load(con: duckdb.DuckDBPyConnection, months: list[str] | None) -> None:
    traced = sorted(p.stem[5:] for p in FOLDER.glob("done_*")) if months is None else months
    for table, name in (("gone", "gone"), ("fresh", "new")):
        paths = [f"{FOLDER}/{name}_{m}.parquet" for m in traced if (FOLDER / f"{name}_{m}.parquet").exists()]
        con.execute(f"""create or replace table {table} as select (row_number() over (order by {ORDER}, ns, los))::int id, * from (select {NUMBER} mi,
            u, ag, scd, occ, edu, pp, gr, age, vet, ten, app, ws, sup, ns, los from read_parquet({paths}))""")
    low, high = number(traced[0]) - 3, number(traced[-1]) + 3
    for kind, table, category in (("separations", "leaving", "separation_category_code"), ("accessions", "joining", "accession_category_code")):
        parts = [f"select {number(f.month)} mi, {FIELDS}, {category} cat from '{f.path}'" for f in files(kind) if f.newest and low <= number(f.month) <= high and f.path.exists()]
        con.execute(f"create or replace table {table} as select (row_number() over (order by {ORDER}, cat))::int id, * from ({' union all '.join(parts)})")
    for table in ("gone_why", "fresh_why"):
        con.execute(f"create or replace table {table}(id int, other int, kind varchar, shift int, round int)")


def by_record(con, people: str, records: str, why: str, months: int, key: str, round_: int) -> int:
    con.execute(f"""create or replace temp table found as
        with a as (select id, mi, {key}, row_number() over (partition by mi, {key} order by id) rn from {people} anti join {why} using (id) where scd <> ''),
             b as (select id, mi - ({months}) mi, {key}, row_number() over (partition by mi, {key} order by id) rn from {records}
                   anti join (select other id from {why} where kind = 'record') using (id) where scd <> '')
        select a.id ida, b.id idb from a join b using (mi, {key}, rn)""")
    con.execute(f"insert into {why} select ida, idb, 'record', {months}, {round_} from found")
    return con.execute("select count(*) from found").fetchone()[0]


def by_return(con, months: int, key: str, round_: int) -> int:
    con.execute(f"""create or replace temp table found as
        with a as (select id, mi, {key}, row_number() over (partition by mi, {key} order by id) rn from gone anti join gone_why using (id) where scd <> ''),
             b as (select id, mi - {months} mi, {key}, row_number() over (partition by mi, {key} order by id) rn from fresh anti join fresh_why using (id) where scd <> '')
        select a.id ida, b.id idb from a join b using (mi, {key}, rn)""")
    con.execute(f"insert into gone_why select ida, idb, 'back', {months}, {round_} from found")
    con.execute(f"insert into fresh_why select idb, ida, 'back', {-months}, {round_} from found")
    return con.execute("select count(*) from found").fetchone()[0]


def by_correction(con, key: str, shift: int, round_: int) -> int:
    con.execute(f"""create or replace temp table found as
        with a as (select id, mi, {key}, cast(round(los * 10) as int) l, row_number() over (partition by mi, {key}, cast(round(los * 10) as int) order by id) rn
                   from gone anti join gone_why using (id)),
             b as (select id, mi, {key}, cast(round(los * 10) as int) - ({shift}) l, row_number() over (partition by mi, {key}, cast(round(los * 10) as int) order by id) rn
                   from fresh anti join fresh_why using (id))
        select a.id ida, b.id idb from a join b using (mi, {key}, l, rn)""")
    con.execute(f"insert into gone_why select ida, idb, 'fixed', 0, {round_} from found")
    con.execute(f"insert into fresh_why select idb, ida, 'fixed', 0, {round_} from found")
    return con.execute("select count(*) from found").fetchone()[0]


GONE_WORDS = """case when kind = 'record' and shift = 0 then 'left' when kind = 'record' and shift < 0 then 'left_last_day'
  when kind = 'record' then 'left_late' when kind = 'back' and shift <= 3 then 'missing' when kind = 'back' then 'away'
  when kind = 'fixed' then 'fixed' else 'no_record' end"""
FRESH_WORDS = """case when kind = 'record' and shift = 0 then 'joined' when kind = 'record' and shift < 0 then 'joined_before'
  when kind = 'record' then 'joined_late' when kind = 'back' and -shift <= 3 then 'missing' when kind = 'back' then 'away'
  when kind = 'fixed' then 'fixed' else 'no_record' end"""


def run(months: list[str] | None = None, store=STORE, say=print) -> duckdb.DuckDBPyConnection:
    start = time.time()
    con = duckdb.connect(str(store))
    con.execute("set memory_limit='10GB'")
    con.execute("set preserve_insertion_order=false")
    con.execute("set enable_progress_bar=false")
    load(con, months)
    for people, records, why in (("gone", "leaving", "gone_why"), ("fresh", "joining", "fresh_why")):
        for i, (shift, key) in enumerate(RECORD_ROUNDS):
            by_record(con, people, records, why, shift, key, i)
    for k in range(1, 13):
        for i, key in enumerate((GOOD, SHORT, ANYWHERE if k <= 3 else AGENCY)):
            by_return(con, k, key, i)
    for i, (shift, key) in enumerate(LATE_ROUNDS, 50):
        by_record(con, "gone", "leaving", "gone_why", shift, key, i)
        by_record(con, "fresh", "joining", "fresh_why", shift, key, i)
    for i, (key, shift) in enumerate(CORRECTED_ROUNDS, 80):
        by_correction(con, key, shift, i)
    con.execute(f"""create or replace table went as select g.mi, g.u, g.ag, {GONE_WORDS} why, count(*)::int n
        from gone g left join gone_why using (id) group by all""")
    con.execute(f"""create or replace table came as select g.mi, g.u, g.ag, {FRESH_WORDS} why, count(*)::int n
        from fresh g left join fresh_why using (id) group by all""")
    traced = sorted(p.stem[5:] for p in FOLDER.glob("done_*")) if months is None else months
    con.execute(f"""create or replace table links as select {NUMBER} mi, ua, ub, aa, ab, n, grade_changed, job_changed
        from read_parquet({[f"{FOLDER}/links_{m}.parquet" for m in traced]})""")
    say(f"reasons found, {time.time() - start:.0f} s")
    return con
