"""The records behind the report builder: one line for each person, with twelve broad fields and no name.

Two million lines fit in less than three megabytes, because equal values are stored next to each other.
The browser reads only the columns that a report needs.
"""

from __future__ import annotations

import re

from .names import DEPARTMENTS, nice
from .paths import DATA, WORK
from .results import save
from .source import newest
from .trace import connect

AGE = "case age_bracket when 'LESS THAN 20' then 'Under 20' when '65 OR MORE' then '65 and over' when '' then 'Not reported' when 'UNSPECIFIED' then 'Not reported' else coalesce(age_bracket, 'Not reported') end"
SERVICE = """case when los is null then 'Not reported' when los < 1 then 'Under 1 year' when los < 3 then '1 to 2 years' when los < 5 then '3 to 4 years'
  when los < 10 then '5 to 9 years' when los < 15 then '10 to 14 years' when los < 20 then '15 to 19 years' when los < 25 then '20 to 24 years'
  when los < 30 then '25 to 29 years' else '30 years or more' end"""
EDUCATION = """case when education_level_code between '01' and '04' then 'High school or less' when education_level_code between '05' and '12' then 'Some college or associate degree'
  when education_level_code in ('13','14') then 'Bachelor degree' when education_level_code between '15' and '20' then 'Master or professional degree'
  when education_level_code in ('21','22') then 'Doctorate' else 'Not reported' end"""
ROLE = "case when supervisory_status_code in ('2','4','5') then 'Manager' when supervisory_status_code in ('6','7') then 'Team leader' else 'Staff' end"
FIELDS = f"""agency_code ag, agency_subelement_code u, {AGE} age, {SERVICE} service, {EDUCATION} edu, occupational_group_code fam, occupational_series_code job,
  {ROLE} "role", case when nsftp_indicator = 'Y' then 'Permanent, full-time' else 'Temporary or part-time' end contract,
  case when work_schedule_code in ('F','G') then 'Full-time' else 'Part-time or on call' end sched,
  coalesce(duty_station_state_abbreviation, '') st, round(try_cast(annualized_adjusted_basic_pay as double) / 1000)::smallint pay"""
ORDER = 'u, job, "role", contract, sched, edu, st, service, age'
FORMAT = "(format parquet, compression zstd, compression_level 19, row_group_size 250000, parquet_version v1)"
LEFT = {"SA": "Moved to another agency", "SB": "Moved to another agency", "SC": "Quit", "SD": "Retired", "SE": "Retired", "SF": "Retired", "SG": "Retired",
        "SH": "Job cuts", "SI": "Dismissed or end of trial period", "SJ": "Contract or term ended", "SK": "Died", "SL": "Other"}  # fmt: skip
STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
          "DC": "Washington, D.C.", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
          "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
          "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
          "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island",
          "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
          "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming"}  # fmt: skip


def families(rows) -> dict[str, str]:
    out = {}
    for code, name in rows:
        text = re.sub(r" (GROUP|WORK FAMILY|FAMILY)$", "", re.sub(r"\s*\([^)]*\)", "", name or ""))
        out[code] = "Not reported" if text in ("INVALID", "") else nice(text)
    return out


def run(month: str, extra: list[str], years: int = 3, say=print) -> None:
    folder = DATA / "build"
    folder.mkdir(parents=True, exist_ok=True)
    con = connect("9GB")
    now = newest("employment")
    for m in [month, *extra]:
        con.execute(f"""copy (select {FIELDS} from (select *, try_cast(length_of_service_years as double) los from '{now[m].path}') order by {ORDER})
            to '{folder}/people_{m}.parquet' {FORMAT}""")
    start = f"{int(month[:4]) - years}{month[4:]}"
    parts = []
    for kind, name, category in (("accessions", "Joined", "accession_category_code"), ("separations", "Left", "separation_category_code")):
        for m, f in newest(kind).items():
            if start < m <= month:
                parts.append(f"""select {m}::int as ym, '{name}' what, {category} cat, {FIELDS} from (select *, try_cast(length_of_service_years as double) los from '{f.path}')""")
    con.execute(f"copy (select * from ({' union all '.join(parts)}) order by ym, what, {ORDER}) to '{folder}/moves.parquet' {FORMAT}")
    jobs = con.execute(f"select occ, name from '{WORK}/jobs.parquet'").fetchall()
    fams = con.execute(f"select distinct fam, family from '{WORK}/jobs.parquet'").fetchall()
    cats = {}
    for kind, code, name in (("accessions", "accession_category_code", "accession_category"), ("separations", "separation_category_code", "separation_category")):
        cats.update(dict(con.execute(f"select {code}, any_value({name}) from '{newest(kind)[month].path}' group by 1").fetchall()))
    records = {p.stem: con.execute(f"select count(*) from '{p}'").fetchall()[0][0] for p in sorted(folder.glob("*.parquet"))}
    save("build/names", {"records": records,
                         "job": {c: ("Not reported" if (v or "") in ("INVALID", "") else nice(v)) for c, v in jobs}, "fam": families(fams), "ag": DEPARTMENTS,
                         "st": STATES, "cat": cats, "months": [month, *extra], "events": [start, month]})  # fmt: skip
    say({p.name: round(p.stat().st_size / 1e6, 2) for p in sorted(folder.iterdir())})
