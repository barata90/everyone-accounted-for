"""Who quits, and how long new people stay. Read straight from the publisher's monthly files.

Two small tables come out of it, and both hold counts only:

* everybody with regular hours by six facts about them, with the number who quit in the last twelve months
* everybody who started in one month, and how many of them are still in the file one, two, three and more months later
"""

from __future__ import annotations

import duckdb
import pandas as pd

from .paths import SMALLEST
from .source import label, newest, number

REGULAR = "('F', 'P', 'S')"  # full time and part time. Seasonal work and work on call end by design, so they are left out
AGE = ["Under 30", "30 to 39", "40 to 49", "50 to 59", "60 and over"]
SERVICE = ["Under 1 year", "1 to 2 years", "3 to 4 years", "5 to 9 years", "10 to 19 years", "20 years or more"]
EDUCATION = ["High school or less", "Some college", "Bachelor degree", "Master degree or higher"]
ROLE = ["Staff", "Team leader", "Manager"]
WORK = ["Professional", "Administrative", "Technical", "Clerical", "Trades and crafts", "Security and other"]
HOURS = ["Full time", "Part time"]
FACTS = {"Age": AGE, "Service": SERVICE, "Education": EDUCATION, "Role": ROLE, "Kind of work": WORK, "Hours": HOURS}

SQL = """
  case when age_bracket in ('LESS THAN 20', '20-24', '25-29') then 0 when age_bracket in ('30-34', '35-39') then 1 when age_bracket in ('40-44', '45-49') then 2
       when age_bracket in ('50-54', '55-59') then 3 when age_bracket in ('60-64', '65 OR MORE') then 4 end a,
  case when los < 1 then 0 when los < 3 then 1 when los < 5 then 2 when los < 10 then 3 when los < 20 then 4 when los >= 20 then 5 end s,
  case education_level_bracket when 'HIGH SCHOOL OR LESS' then 0 when 'SOME COLLEGE OR ASSOCIATES DEGREE' then 1 when 'BACHELORS DEGREE' then 2
       when 'MASTERS OR PROFESSIONAL DEGREE' then 3 when 'DOCTORATE DEGREE' then 3 end e,
  case when supervisory_status_code in ('2', '4', '5') then 2 when supervisory_status_code in ('6', '7') then 1 when supervisory_status_code = '8' then 0 end r,
  case k when 'P' then 0 when 'A' then 1 when 'T' then 2 when 'C' then 3 when 'B' then 4 when 'O' then 5 end w,
  case when work_schedule_code = 'F' then 0 else 1 end h"""


def months(last: str, count: int) -> list[str]:
    return [label(number(last) - i) for i in range(count - 1, -1, -1)]


def by_facts(last: str) -> pd.DataFrame:
    """People with regular hours, as the average of twelve month ends, and the ones who quit in these months."""
    con = duckdb.connect()
    con.execute("set threads = 2")
    con.execute("set memory_limit = '6GB'")
    stock, out = newest("employment"), newest("separations")
    year = months(last, 12)
    here, gone = [str(stock[m].path) for m in year], [str(out[m].path) for m in year]
    # The leaving files leave the kind of work empty for most people, but they do have the occupation. Its usual kind of work is taken for both.
    con.execute(
        f"""create table kinds as select occupational_series_code code, mode(occupational_category_code) k from read_parquet({here}, union_by_name = true)
        where occupational_category_code in ('P', 'A', 'T', 'C', 'B', 'O') group by 1"""
    )

    def count(files, where):
        return con.execute(
            f"""with f as (select f.*, kinds.k, try_cast(length_of_service_years as double) los, try_cast("count" as int) n from read_parquet({files}, union_by_name = true) f
              left join kinds on kinds.code = f.occupational_series_code where work_schedule_code in {REGULAR} and {where})
            select {SQL}, sum(n)::double n from f group by all"""
        ).df()

    keys = list("asrwhe")
    people = count(here, "true")
    # People who left under the special programme of 2025 did not simply quit, so they are not counted here.
    quits = count(gone, "separation_category_code = 'SC' and coalesce(drp_indicator, 'N') <> 'Y'")
    f = people.assign(n=people.n / 12).merge(quits.rename(columns={"n": "q"}), on=keys, how="outer").fillna({"n": 0, "q": 0})
    f = f.dropna(subset=keys).sort_values(keys, ignore_index=True)
    f["people"], f["quit"] = no_small(f.n.tolist(), f.q.tolist())
    f = f[(f.people > 0) | (f.quit > 0)]
    out = pd.DataFrame()
    for key, (name, words) in zip("aserwh", FACTS.items(), strict=True):
        out[name] = [words[int(i)] for i in f[key]]
        out[f"{name} order"] = f[key].astype(int).to_numpy()
    out["People"], out["Quit people"] = f.people.to_numpy(), f.quit.to_numpy()
    return out


def no_small(people: list[float], quits: list[float]) -> tuple[list[int], list[int]]:
    """One to nine people become none or ten, and the rest is carried to the next line.

    The lines are sorted by the facts that matter most, so the totals of every fact stay right within a few people,
    and nobody can be singled out from the file.
    """
    out, carry = [], [0.0, 0.0]
    for n, q in zip(people, quits, strict=True):
        line = []
        for i, v in enumerate((n, q)):
            if v >= SMALLEST:
                line.append(round(v))
                continue
            carry[i] += v
            put = SMALLEST if carry[i] >= SMALLEST / 2 else 0
            carry[i] -= put
            line.append(put)
        if line[1] > line[0]:  # nobody can quit who is not there
            carry[0] -= line[1] - line[0]
            line[0] = line[1]
        out.append(line)
    return [a for a, _ in out], [b for _, b in out]


def starters(last: str, back: int = 19) -> pd.DataFrame:
    """People whose service began in one month, and how many of them are in each later file.

    New people often appear one or two files late, so the largest of the first three files is taken as the number who started.
    """
    con = duckdb.connect()
    con.execute("set threads = 2")
    stock = newest("employment")
    begin = months(last, back)
    seen: dict[str, dict[str, int]] = {m: {} for m in begin}
    for i, m in enumerate(begin):
        known = ", ".join(f"'{x}'" for x in begin[: i + 1])
        for s, n in con.execute(
            f"""select strftime(try_cast(service_computation_date_leave as date), '%Y%m') s, sum(try_cast("count" as int))::int from '{stock[m].path}'
            where work_schedule_code in {REGULAR} and strftime(try_cast(service_computation_date_leave as date), '%Y%m') in ({known}) group by 1"""
        ).fetchall():
            seen[s][m] = n
    rows = []
    for s, files in seen.items():
        ms = sorted(files)
        started = max(files[m] for m in ms[:3])
        rows += [(s, m, started if i == 0 else min(files[m], started)) for i, m in enumerate(ms)]
    f = pd.DataFrame(rows, columns=["start", "month", "people"])
    return f[f.people >= SMALLEST].sort_values(["start", "month"], ignore_index=True)
