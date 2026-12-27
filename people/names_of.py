"""The latest name of every unit and every job. Names change, codes stay."""

from __future__ import annotations

from .paths import WORK
from .source import newest
from .trace import connect


def run(say=print) -> None:
    con = connect("6GB")
    wanted = [f for m, f in newest("employment").items() if m[4:] in ("03", "06", "09", "12") or m >= "202501"]
    parts = " union all ".join(f"""select '{f.month}' ym, agency_subelement_code u, any_value(agency_subelement) name, any_value(agency_code) ag, any_value(agency) agency, count(*) n
        from '{f.path}' group by 2""" for f in wanted)  # fmt: skip
    con.execute(f"""copy (select u, arg_max(name, ym) name, arg_max(ag, ym) ag, arg_max(agency, ym) agency, min(ym) first, max(ym) last, max(n)::int most from ({parts}) group by 1)
        to '{WORK}/units.parquet'""")
    last = max(newest("employment").values(), key=lambda f: f.month)
    con.execute(f"""copy (select occupational_series_code occ, any_value(occupational_series) name, any_value(occupational_group_code) fam, any_value(occupational_group) family
        from '{last.path}' group by 1) to '{WORK}/jobs.parquet'""")
    say(f"names of {con.execute(f"select count(*) from '{WORK}/units.parquet'").fetchone()[0]} units")
