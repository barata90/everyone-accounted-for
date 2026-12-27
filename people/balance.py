"""One line per unit and month that explains the headcount completely.

    people at the end of last month
  + joined                      a joining record, or a late one
  - left                        a leaving record, or a late one
  - left on the last day        their record belongs to last month, and they were still in last month's file
  + moved in  - moved out       the same person in another unit
  - missing from this file      not in this file, back within three months, no leaving record
  - away for a while            back within a year
  - gone without a record       nothing explains it yet
  + back in the file            the other side of missing and away
  + here without a record       in the file, no joining record
  + counted twice               exact copies of other records, more than this unit normally has
  - double count removed        the same copies, gone again a month later
  = people at the end of this month

The line must close to the person for every unit in every month. If it does not, the run stops.
"""

from __future__ import annotations

from .paths import WORK
from .reasons import NUMBER
from .source import files, number

PARTS = ("joined", "left", "last_day", "moved_in", "moved_out", "missing", "away", "gone", "back", "here", "twice", "untwice")
SIGNS = {"joined": 1, "left": -1, "last_day": -1, "moved_in": 1, "moved_out": -1, "missing": -1, "away": -1, "gone": -1,
         "back": 1, "here": 1, "twice": 1, "untwice": -1}  # fmt: skip


def run(con, facts=WORK / "facts", store=WORK / "balance.parquet", say=print) -> None:
    newest = [f for f in files("employment") if f.newest and (facts / f"unit_{f.month}_{f.version}.parquet").exists()]
    con.execute(f"""create or replace table heads as select {NUMBER} mi, u, any_value(ag) ag, sum(n)::int n, sum(copies)::int copies
        from read_parquet({[str(facts / f"unit_{f.month}_{f.version}.parquet") for f in newest]}) group by 1, 2""")
    for kind, table in (("separations", "sent_left"), ("accessions", "sent_joined")):
        con.execute(f"""create or replace table {table} as select {NUMBER} mi, u, sum(n)::int n
            from read_parquet('{WORK}/counts_{kind}.parquet') where cur group by 1, 2""")

    # a corrected record that sits in another unit is a move
    con.execute("""create or replace table moves as select mi, ua, ub, sum(n)::int n from (
        select mi, ua, ub, n from links where ua <> ub union all
        select g.mi, g.u, f.u, count(*) from gone_why w join gone g on g.id = w.id join fresh f on f.id = w.other
        where w.kind = 'fixed' and g.u <> f.u group by 1, 2, 3) group by 1, 2, 3""")

    # exact copies: a unit is counted twice when a fifth of its records repeat another record in every field
    # and that is far above what the same unit has in the months around it
    con.execute("""create or replace table doubled as
        with a as (select mi, u, copies, n, median(copies) over (partition by u order by mi rows between 6 preceding and 6 following) usual from heads)
        select mi, u, (copies - usual)::int extra from a where copies - usual > 100 and copies > 0.2 * n and copies > 4 * usual""")

    low, high = con.execute("select min(mi), max(mi) from went").fetchone()
    con.execute(f"""create or replace table balance as with
        k as (select mi, u from heads where mi between {low} and {high} union select mi + 1, u from heads where mi + 1 between {low} and {high}
              union select mi, u from sent_left where mi between {low} and {high} union select mi, u from sent_joined where mi between {low} and {high}),
        d as (pivot (select mi, u, why, n from went) on why in ('left','left_last_day','left_late','missing','away','fixed','no_record') using sum(n) group by mi, u),
        e as (pivot (select mi, u, why, n from came) on why in ('joined','joined_before','joined_late','missing','away','fixed','no_record') using sum(n) group by mi, u),
        o as (select mi, ua u, sum(n) n from moves group by 1, 2), i as (select mi, ub u, sum(n) n from moves group by 1, 2),
        base as (select k.mi, k.u, coalesce(a.n, 0) open, coalesce(b.n, 0) "close", coalesce(sj.n, 0) sent_joined, coalesce(sl.n, 0) sent_left,
          coalesce(e.joined, 0) + coalesce(e.joined_late, 0) + coalesce(e.joined_before, 0) joined,
          coalesce(d.left, 0) + coalesce(d.left_late, 0) "left", coalesce(d.left_last_day, 0) last_day,
          coalesce(i.n, 0) moved_in, coalesce(o.n, 0) moved_out, coalesce(d.missing, 0) missing, coalesce(d.away, 0) away,
          coalesce(e.missing, 0) + coalesce(e.away, 0) back, coalesce(d.no_record, 0) gone0, coalesce(e.no_record, 0) here0,
          least(coalesce(e.no_record, 0), coalesce(t.extra, 0)) twice, least(coalesce(d.no_record, 0), coalesce(t0.extra, 0)) untwice
          from k left join heads b on b.mi = k.mi and b.u = k.u left join heads a on a.mi = k.mi - 1 and a.u = k.u
          left join sent_left sl on sl.mi = k.mi and sl.u = k.u left join sent_joined sj on sj.mi = k.mi and sj.u = k.u
          left join d on d.mi = k.mi and d.u = k.u left join e on e.mi = k.mi and e.u = k.u
          left join o on o.mi = k.mi and o.u = k.u left join i on i.mi = k.mi and i.u = k.u
          left join doubled t on t.mi = k.mi and t.u = k.u left join doubled t0 on t0.mi = k.mi - 1 and t0.u = k.u)
        select mi, u, substr(u, 1, 2) ag, open::int open, "close"::int "close", sent_joined::int sent_joined, sent_left::int sent_left,
          joined::int joined, "left"::int "left", last_day::int last_day, moved_in::int moved_in, moved_out::int moved_out, missing::int missing,
          away::int away, (gone0 - untwice)::int gone, back::int back, (here0 - twice)::int here, twice::int twice, untwice::int untwice from base""")
    total = " ".join(f'{"+" if s > 0 else "-"} "{p}"' for p, s in SIGNS.items())
    lines, off = con.execute(f'select count(*), sum(abs("close" - (open {total}))) from balance').fetchone()
    if off:
        raise RuntimeError(f"the balance does not close: {off} people in {lines} lines")
    con.execute(f"copy balance to '{store}'")
    con.execute(f"copy moves to '{WORK}/moves.parquet'")
    say(f"balance closes for all {lines:,} lines of unit and month")


def first_versions(facts=WORK / "facts") -> dict[str, int]:
    """The number of employees each month had when it was published for the first time."""
    return {f.month: f.version for f in files("employment") if (facts / f"unit_{f.month}_{f.version}.parquet").exists() and not f.newest}


def month(m: str) -> int:
    return number(m)
