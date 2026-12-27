"""The question desk: 24,918 real cases of an IT service desk, with every step and its time.

The log is used for one purpose: to test how a shared queue should be handled. Which case first, where time is lost,
and which knowledge sits with one person. The people and the company in the log are anonymous.
Source: UCI Machine Learning Repository, Incident management process enriched event log, CC BY 4.0.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import duckdb
import requests

from .paths import RAW
from .results import save

ADDRESS = "https://archive.ics.uci.edu/static/public/498/incident+management+process+enriched+event+log.zip"
LOG = RAW / "desk" / "x" / "incident_event_log.csv"
SPLIT = "2016-04-18"  # the rule learns before this day and is tested after it
AGES = [(6, "under 6 hours"), (24, "6 to 24 hours"), (48, "1 to 2 days"), (72, "2 to 3 days"), (96, "3 to 4 days"), (120, "4 to 5 days")]
AGE_BAND = "case " + " ".join(f"when age < {h} then '{name}'" for h, name in AGES) + " end"
STATE = """case when st = 'New' then 'Not started' when st = 'Active' then 'In progress' when st = 'Awaiting User Info' then 'Waiting for the requester'
  when st like 'Awaiting%' then 'Waiting for somebody else' else 'Reopened' end"""


def fetch() -> Path:
    if not LOG.exists():
        answer = requests.get(ADDRESS, timeout=300)
        answer.raise_for_status()
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(io.BytesIO(answer.content)) as pack:
            name = next(n for n in pack.namelist() if n.endswith(".csv"))
            LOG.write_bytes(pack.read(name))
    return LOG


def load(con) -> None:
    time = "strptime({0}, '%d/%m/%Y %H:%M')"
    con.execute(f"""create or replace table steps as select number, {time.format("sys_updated_at")} upd, {time.format("opened_at")} opened,
        {time.format("resolved_at")} resolved, incident_state st, cast(reassignment_count as int) moves, upper(made_sla) = 'FALSE' late, category, priority,
        assignment_group team, assigned_to who, resolved_by solver, caller_id caller, knowledge = 'true' article, row_number() over () rn
        from read_csv('{fetch()}', nullstr = '?', all_varchar = true)""")
    con.execute("""create or replace table cases as select number, any_value(opened) opened, max(resolved) resolved, bool_or(late) late, max(moves) moves,
        arg_max(category, rn) category, arg_max(priority, rn) priority, arg_max(team, rn) filter (team is not null) team, arg_max(solver, rn) solver, bool_or(article) article,
        bool_or(st = 'Awaiting User Info') waited, count(distinct team) teams, date_diff('minute', any_value(opened), max(resolved)) / 60.0 as took
        from steps group by 1""")


def mornings(con) -> None:
    """Every case that is open at nine in the morning on a working day, as it looked at that moment."""
    con.execute("""create or replace table mornings as select t::timestamp + interval 9 hour t from range(date '2016-03-14', date '2016-05-28', interval 1 day) r(t)
        where dayofweek(t) between 1 and 5""")
    con.execute("""create or replace table open_cases as select m.t, c.number, c.opened, c.priority, c.late, c.took, date_diff('minute', c.opened, m.t) / 60.0 age
        from mornings m join cases c on c.opened <= m.t and c.resolved > m.t""")
    con.execute(f"""create or replace table queue as select o.*, {STATE} state, least(s.moves, 2) mv, s.moves, s.team, s.who, s.category, {AGE_BAND} band
        from open_cases o asof join (select * from steps order by number, upd, rn) s on s.number = o.number and o.t >= s.upd
        where o.age < 120 and o.priority = '3 - Moderate'""")


def learn(con) -> float:
    """Share of late cases in the same position, from the first five weeks. Small groups lean towards the average."""
    base = con.execute(f"select avg(late::int) from queue where t < '{SPLIT}'").fetchone()[0]
    con.execute(f"""create or replace table rate as select band, state, mv, (sum(late::int) + 30 * {base}) / (count(*) + 30) p, count(*) n
        from queue where t < '{SPLIT}' group by 1, 2, 3""")
    con.execute(f"""create or replace table team_rate as select team, (sum(late::int) + 30 * {base}) / (count(*) + 30) p, count(*) n
        from queue where t < '{SPLIT}' group by 1""")
    con.execute(f"""create or replace table ranked as with a as (select q.*, coalesce(r.p, {base}) p, coalesce(g.p, {base}) g from queue q left join rate r using (band, state, mv)
          left join team_rate g on g.team is not distinct from q.team where q.t >= '{SPLIT}'),
        b as (select *, (p / (1 - p)) * (g / (1 - g)) / ({base} / (1 - {base})) odds from a)
        select *, odds / (1 + odds) score from b""")
    return base


def top(con, order: str, k: int) -> float:
    return con.execute(f"select avg(late::int) from (select late, row_number() over (partition by t order by {order}, number) r from ranked) where r <= {k}").fetchone()[0]


def run(say=print) -> None:
    con = duckdb.connect()
    con.execute("set threads = 2")
    load(con)
    mornings(con)
    learn(con)
    one = lambda q: con.execute(q).fetchone()  # noqa: E731
    test = {
        "mornings": one("select count(distinct t) from ranked")[0], "average": one("select avg(late::int) from ranked")[0],
        "open": round(one("select count(*) / count(distinct t) from ranked")[0]),
        "rule": top(con, "score desc", 20), "oldest": top(con, "age desc", 20), "newest": top(con, "age", 20),
        "young": {"rule": one("""select avg(late::int) from (select late, row_number() over (partition by t order by g desc, number) r from ranked where age < 24) where r <= 10""")[0],
                  "average": one("select avg(late::int) from ranked where age < 24")[0],
                  "best": one("""select avg(late::int) from (select late, row_number() over (partition by t order by g, number) r from ranked where age < 24) where r <= 10""")[0]},
        "calibration": [list(r) for r in con.execute("select round(floor(score * 10) / 10, 1) s, count(*)::int, avg(score), avg(late::int) from ranked group by 1 having count(*) >= 100 order by 1").fetchall()],
    }  # fmt: skip
    days = []
    for (t,) in con.execute("select distinct t from ranked order by 1").fetchall():
        rows = con.execute(f"""select number, opened, round(age, 1), state, moves, team, category, round(p, 3), round(g, 3), round(score, 3), late, round(took, 1), who is null
            from ranked where t = '{t}' order by score desc, number limit 20""").fetchall()
        young = con.execute(f"""select number, opened, round(age, 1), state, moves, team, category, round(p, 3), round(g, 3), round(score, 3), late, round(took, 1), who is null
            from ranked where t = '{t}' and age < 24 order by g desc, number limit 10""").fetchall()
        clean = lambda r: [r[0], r[1].strftime("%Y-%m-%d %H:%M"), *r[2:]]  # noqa: E731
        days.append(
            {"day": t.strftime("%Y-%m-%d"), "open": one(f"select count(*) from ranked where t = '{t}'")[0], "top": [clean(r) for r in rows], "young": [clean(r) for r in young]}
        )
    done = "resolved is not null"
    share = lambda q: [list(r) for r in con.execute(q).fetchall()]  # noqa: E731
    facts = {
        "cases": one("select count(*) from cases")[0], "late": one("select sum(late::int)::int from cases")[0],
        "moves": share("select least(moves, 5) m, count(*)::int, round(median(took), 1), avg(late::int) from cases group by 1 order by 1"),
        "waited": share("select waited, count(*)::int, round(median(took), 1), avg(late::int) from cases group by 1 order by 1"),
        "teams": share("select teams > 1, count(*)::int, round(median(took), 1), avg(late::int) from cases group by 1 order by 1"),
        # the same question for cases that are alike: same category, same priority, same number of hand-overs
        "alike": one("""with k as (select *, least(moves, 3) mv from cases), g as (select category, priority, mv, avg(late::int) filter (not waited) late0, avg(late::int) filter (waited) late1,
              count(*) filter (waited) n1, count(*) filter (not waited) n0 from k group by all having count(*) filter (waited) >= 5 and count(*) filter (not waited) >= 5)
            select sum(n1)::int, sum(late1 * n1) / sum(n1), sum(late0 * n1) / sum(n1) from g"""),
        "article": share("select article, count(*)::int, avg(late::int) from cases group by 1 order by 1"),
        "people": share(f"""with a as (select category, solver, count(*) n from cases where {done} and solver is not null and category is not null group by all),
              b as (select category, sum(n)::int cases, max(n)::int most, count(*)::int solvers, arg_max(solver, n) who from a group by 1)
            select category, cases, most, solvers, who from b where cases >= 100 order by most / cases desc limit 14"""),
        "team": share("""select team, count(*)::int n, round(median(took), 1), avg(late::int), avg(waited::int), avg((moves > 1)::int) from cases where team is not null group by 1 having n >= 250 order by n desc limit 18"""),
        "hour": share("select hour(opened) h, count(*)::int from cases group by 1 order by 1"),
    }  # fmt: skip
    rates = share("select band, state, mv, round(p, 3), n::int from rate where n >= 40")
    save("desk", {"test": test, "days": days, "facts": facts, "rates": rates, "split": SPLIT})
    say(f"question desk: top 20 late {test['rule']:.1%}, oldest first {test['oldest']:.1%}, average {test['average']:.1%}")
