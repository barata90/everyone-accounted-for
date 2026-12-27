"""One pass over every monthly file. Everything the dashboard needs is counted here, so the large files are read once."""

from __future__ import annotations

import time

from .paths import WORK
from .source import File, files, newest
from .trace import connect

FOLDER = WORK / "facts"
SERVICE_BANDS = """case when los is null then 'Not reported' when los < 1 then 'Under 1 year' when los < 3 then '1 to 2 years' when los < 5 then '3 to 4 years'
  when los < 10 then '5 to 9 years' when los < 15 then '10 to 14 years' when los < 20 then '15 to 19 years' when los < 25 then '20 to 24 years'
  when los < 30 then '25 to 29 years' else '30 years or more' end"""
ROLE = "case when sup in ('2','4','5') then 'Managers' when sup in ('6','7') then 'Team leaders' else 'Staff' end"
GROUPS = {"age": "age", "service": SERVICE_BANDS, "edu": "edu", "family": "fam", "state": "coalesce(st, '')", "sup": ROLE,
          "perm": "case when ns = 'Y' then 'Permanent, full-time' else 'All other' end"}  # fmt: skip


# files from before 2010 have the detailed education code only
EDUCATION = """case when education_level_code between '01' and '04' then 'HIGH SCHOOL OR LESS' when education_level_code between '05' and '12' then 'SOME COLLEGE OR ASSOCIATES DEGREE'
  when education_level_code in ('13','14') then 'BACHELORS DEGREE' when education_level_code between '15' and '20' then 'MASTERS OR PROFESSIONAL DEGREE'
  when education_level_code in ('21','22') then 'DOCTORATE DEGREE' else 'NO DATA REPORTED' end"""


def one(con, file: File) -> None:
    path, tag = file.path, f"{file.month}_{file.version}"
    have = [r[0] for r in con.execute(f"describe select * from '{path}'").fetchall()]
    columns = ", ".join(f'"{c}"' for c in have)
    or_nothing = lambda c: c if c in have else "null"  # noqa: E731
    con.execute(f"""create or replace table r as select agency_subelement_code u, agency_code ag, age_bracket age,
        try_cast(length_of_service_years as float) los, {EDUCATION} edu, occupational_group_code fam, occupational_series_code occ,
        pay_plan_code pp, grade gr, supervisory_status_code sup, work_schedule_code ws, {or_nothing("nsftp_indicator")} ns,
        try_cast(annualized_adjusted_basic_pay as double) pay, duty_station_state_abbreviation st, {or_nothing("tenure_code")} ten, hash({columns}) h from '{path}'""")
    # copies: records that repeat another record in every field of the file
    con.execute(f"""copy (select '{file.month}' ym, {file.version} v, u, any_value(ag) ag, count(*)::int n, count(*) filter (ns = 'Y')::int perm,
        count(*) filter (ws = 'F')::int fulltime, count(*) filter (sup in ('2','4','5'))::int managers, count(pay)::int pay_n, sum(pay) pay_sum,
        approx_quantile(pay, 0.5) pay_mid, count(*) filter (age in ('60-64','65 OR MORE'))::int over60,
        count(*) filter (age in ('LESS THAN 20','20-24','25-29'))::int under30, count(*) filter (los < 1)::int first_year,
        count(*) filter (los >= 20 and age in ('60-64','65 OR MORE'))::int could_retire, sum(los) los_sum,
        (count(*) - count(distinct h))::int copies, count(*) filter (occ is null or occ in ('', ' ', '****'))::int no_job,
        count(*) filter (edu = 'NO DATA REPORTED')::int no_edu, count(*) filter (ten is null or ten not in ('0','1','2','3'))::int no_tenure
        from r group by u) to '{FOLDER}/unit_{tag}.parquet'""")
    if not file.newest:
        return
    for name, rule in GROUPS.items():
        con.execute(f"""copy (select '{file.month}' ym, ag, {rule} k, count(*)::int n, count(pay)::int pay_n, sum(pay) pay_sum
            from r group by 2, 3) to '{FOLDER}/{name}_{file.month}.parquet'""")
    con.execute(f"""copy (select '{file.month}' ym, gr, count(*)::int n, count(pay)::int pay_n, quantile_cont(pay, [.1, .25, .5, .75, .9]) q,
        avg(pay) mean from r where pp = 'GS' group by 2) to '{FOLDER}/grade_{file.month}.parquet'""")
    con.execute(f"""copy (select '{file.month}' ym, occ, count(*)::int n, count(pay)::int pay_n, median(pay) mid,
        count(*) filter (age in ('60-64','65 OR MORE'))::int over60 from r group by 2) to '{FOLDER}/job_{file.month}.parquet'""")


def run(months: list[str] | None = None, say=print) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    con, start = connect("9GB"), time.time()
    wanted = list(newest("employment").values())
    # the first version of a month shows what a reader saw on the day it came out
    wanted += [f for f in files("employment") if f.version == 1 and not f.newest and f.month >= "202509"]
    for file in sorted(wanted, key=lambda f: f.month, reverse=True):
        if (months is None or file.month in months) and file.path.exists() and not (FOLDER / f"unit_{file.month}_{file.version}.parquet").exists():
            one(con, file)
    say(f"facts counted, {time.time() - start:.0f} s")


def counts(kind: str, say=print) -> None:
    """How many records each unit sent, for every version of every month."""
    con = connect("8GB")
    category = {"accessions": "accession_category_code", "separations": "separation_category_code"}[kind]
    parts = [f"""select '{f.month}' ym, {f.version} v, {f.newest} cur, agency_subelement_code u, agency_code ag, {category} cat, count(*)::int n
        from '{f.path}' group by 4, 5, 6""" for f in files(kind) if f.path.exists()]  # fmt: skip
    con.execute(f"copy ({' union all '.join(parts)}) to '{WORK}/counts_{kind}.parquet'")
    say(f"{kind} counted")
