"""A small memory of all past months, kept in the repository, so that the monthly check does not have to read 37 GB again."""

from __future__ import annotations

import duckdb

from .paths import ROOT, WORK
from .source import label, newest, number

FOLDER = ROOT / "sources" / "history"
UNITS, RECORDS = FOLDER / "units.parquet", FOLDER / "records.parquet"
FORMAT = "(format parquet, compression zstd, compression_level 19, parquet_version v1)"


def save(con, say=print) -> None:
    """What the checks need to know about the past: size, repeated records and empty fields of every unit, and the records it sent."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    con.execute(f"""copy (select f.mi, f.u, f.ag, f.n, f.copies, f.no_job, f.no_edu, f.no_tenure, b.open, (b.gone + b.missing + b.away)::int lost
        from filed f join versions v using (mi, v) left join balance b using (mi, u) where v.newest and f.mi >= 24120 order by f.u, f.mi) to '{UNITS}' {FORMAT}""")
    con.execute(f"""copy (select 'separations' kind, mi, ag, u, sum(n)::int n from left_sent where newest and mi >= 24120 group by all
        union all select 'accessions', mi, ag, u, sum(n)::int from joined_sent where newest and mi >= 24120 group by all order by kind, u, mi) to '{RECORDS}' {FORMAT}""")
    say(f"history kept: {UNITS.stat().st_size / 1e6:.1f} MB and {RECORDS.stat().st_size / 1e6:.1f} MB")


def extend(con, months: list[str], recounted: list[str]) -> None:
    """After a monthly check: put the checked months into the memory, so that the next month can be compared with them."""
    now, sent = ", ".join(str(number(m)) for m in months), ", ".join(str(number(m)) for m in recounted)
    for path, query in (
        (
            UNITS,
            f"""select * from '{UNITS}' where mi not in ({now}) union all by name
            select f.mi, f.u, f.ag, f.n, f.copies, f.no_job, f.no_edu, f.no_tenure, b.open, (b.gone + b.missing + b.away)::int lost
            from filed f join versions v using (mi, v) left join balance b using (mi, u) where v.newest and f.mi in ({now}) order by u, mi""",
        ),
        (
            RECORDS,
            f"""select * from '{RECORDS}' where mi not in ({sent})
            union all select 'separations', mi, ag, u, sum(n)::int from left_sent where newest and mi in ({sent}) group by all
            union all select 'accessions', mi, ag, u, sum(n)::int from joined_sent where newest and mi in ({sent}) group by all order by kind, u, mi""",
        ),
    ):
        fresh = path.with_suffix(".part")
        con.execute(f"copy ({query}) to '{fresh}' {FORMAT}")
        fresh.rename(path)


def unpack(before: str, months: int = 14) -> None:
    """Write the kept months as if they had just been counted. Files that exist are left alone."""
    con = duckdb.connect()
    facts = WORK / "facts"
    facts.mkdir(parents=True, exist_ok=True)
    versions = {m: f.version for m, f in newest("employment").items()}
    for mi in range(number(before) - months, number(before)):
        m = label(mi)
        out = facts / f"unit_{m}_{versions[m]}.parquet"
        if not out.exists():
            con.execute(f"""copy (select '{m}' ym, {versions[m]} v, u, ag, n, copies, no_job, no_edu, no_tenure from '{UNITS}' where mi = {mi}) to '{out}'""")


def records(kind: str, fresh: str) -> None:
    """Join the kept record counts with the months that were counted again just now."""
    con = duckdb.connect()
    path = WORK / f"counts_{kind}.parquet"
    ym = "(((mi - 1) // 12)::int * 100 + (mi - 1) % 12 + 1)::varchar"
    con.execute(f"create table fresh as select * from '{fresh}'")
    con.execute(f"""copy (select {ym} ym, 0 v, true cur, u, ag, '' cat, n from '{RECORDS}' where kind = '{kind}' and {ym} not in (select distinct ym from fresh)
        union all by name select * from fresh) to '{path}'""")
