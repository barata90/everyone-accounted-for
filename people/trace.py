"""Follow anonymous records from one month to the next.

The files have no name and no employee number. What they do have is a set of facts that rarely change
from one month to the next: the date that counts for service, the job, the education, the grade, the unit.
Two records that agree on these facts are taken to be the same person.

The matching runs in eight rounds. The first round asks for thirteen equal facts. Later rounds ask for fewer,
so that a promotion or a move to another unit still finds its person. A record is used once and then set aside.
"""

from __future__ import annotations

import itertools
import time

import duckdb

from .paths import WORK
from .source import newest, number

FOLDER = WORK / "trace"

FIELDS = """agency_subelement_code u, agency_code ag, coalesce(service_computation_date_leave, '') scd,
  coalesce(occupational_series_code, '') occ, coalesce(education_level_code, '') edu, coalesce(pay_plan_code, '') pp,
  coalesce(grade, '') gr, coalesce(age_bracket, '') age, coalesce(veteran_indicator, '') vet, coalesce(tenure_code, '') ten,
  coalesce(appointment_type_code, '') app, coalesce(work_schedule_code, '') ws, coalesce(supervisory_status_code, '') sup"""
EXTRA = """, coalesce(step_or_rate_type_code, '') stp, coalesce(nsftp_indicator, '') ns,
  try_cast(length_of_service_years as float) los"""

ROUNDS = [
    "u,scd,occ,edu,pp,gr,age,vet,ten,app,ws,sup,stp",  # the same person, nothing changed
    "u,scd,occ,edu,pp,gr,vet",  # a birthday, a new schedule, a new role
    "u,scd,occ,edu,vet",  # a new grade
    "u,scd,edu,vet,pp",  # a new job in the same unit
    "scd,occ,edu,pp,gr,age,vet,ten,app,ws,sup",  # a new unit, nothing else changed
    "scd,occ,edu,pp,gr,vet",
    "ag,scd,occ,edu,vet",
    "u,scd,occ",
]


def connect(memory: str = "10GB") -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(f"set memory_limit='{memory}'")
    con.execute("set preserve_insertion_order=false")
    con.execute("set enable_progress_bar=false")
    return con


def load(con: duckdb.DuckDBPyConnection, table: str, path) -> None:
    """The numbers of the records follow their content, so that a second run gives exactly the same result."""
    order = "u, scd, occ, edu, pp, gr, age, vet, ten, app, ws, sup, stp, ns, los"
    con.execute(f"create or replace table {table} as select (row_number() over (order by {order}))::int id, * from (select {FIELDS}{EXTRA} from '{path}')")


def match(con: duckdb.DuckDBPyConnection, before: str = "before", after: str = "after") -> None:
    """Fill the table pairs(ida, idb, round). What is left stays in rest_before and rest_after."""
    con.execute("create or replace table pairs(ida int, idb int, round tinyint)")
    con.execute(f"create or replace table rest_before as select * from {before}")
    con.execute(f"create or replace table rest_after as select * from {after}")
    for i, key in enumerate(ROUNDS, 1):
        # from the third round on, a record without a service date is not enough to recognise a person
        needed = "" if i < 3 else "where scd <> ''"
        con.execute(f"""create or replace temp table found as
            with a as (select id, {key}, row_number() over (partition by {key} order by id) rn from rest_before {needed}),
                 b as (select id, {key}, row_number() over (partition by {key} order by id) rn from rest_after {needed})
            select a.id ida, b.id idb from a join b using ({key}, rn)""")
        con.execute(f"insert into pairs select ida, idb, {i} from found")
        con.execute("create or replace table rest_before as select * from rest_before anti join found on rest_before.id = found.ida")
        con.execute("create or replace table rest_after as select * from rest_after anti join found on rest_after.id = found.idb")


def month_pairs() -> list[tuple[str, str]]:
    months = sorted(newest("employment"))
    return [(a, b) for a, b in itertools.pairwise(months) if number(b) - number(a) == 1]


def run(months: list[str] | None = None, say=print) -> None:
    """Trace every pair of neighbouring months that has not been traced yet."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    current = newest("employment")
    todo = [p for p in month_pairs() if (months is None or p[1] in months) and not (FOLDER / f"done_{p[1]}").exists()]
    con, held, start = connect(), None, time.time()
    for a, b in todo:
        if held == a:
            con.execute("drop table if exists before")
            con.execute("alter table after rename to before")
        else:
            load(con, "before", current[a].path)
        load(con, "after", current[b].path)
        held = b
        match(con)
        con.execute(f"copy (select '{b}' ym, * from rest_before) to '{FOLDER}/gone_{b}.parquet'")
        con.execute(f"copy (select '{b}' ym, * from rest_after) to '{FOLDER}/new_{b}.parquet'")
        con.execute(f"""copy (select '{b}' ym, p.u ua, q.u ub, p.ag aa, q.ag ab, count(*)::int n,
              count(*) filter (round in (3, 7))::int grade_changed, count(*) filter (round = 4)::int job_changed
            from pairs join before p on p.id = ida join after q on q.id = idb group by 2, 3, 4, 5) to '{FOLDER}/links_{b}.parquet'""")
        (FOLDER / f"done_{b}").write_text("ok")
        say(f"{b} traced, {time.time() - start:.0f} s")
