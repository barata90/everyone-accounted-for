"""Everything, from the publisher's files to the files of this site.

    python -m people            all steps that are not done yet
    python -m people results    only the steps that you name

The first run downloads about 20 GB and takes about an hour on two processors. Later runs only read what is new.
"""

from __future__ import annotations

import json
import sys

import duckdb

from . import balance, cases, checks, facts, findings, history, names_of, official, outside, pack, quality, reasons, results, source, trace, unique
from .paths import WORK

STORE = WORK / "build.duckdb"
MONTH, OTHERS = "202610", ["202609", "202510"]


def fetch() -> None:
    source.fetch_months()
    # the first version of recent months shows what readers saw on the day
    for f in source.files("employment") + source.files("accessions") + source.files("separations"):
        if f.version == 1 and f.month >= "202509":
            source.fetch(f)
    outside.fetch()


def count() -> None:
    facts.counts("accessions")
    facts.counts("separations")


def explain() -> None:
    con = reasons.run(store=STORE)
    balance.run(con)


def check() -> None:
    con = duckdb.connect(str(STORE))
    out = checks.run(con)
    (WORK / "checks.json").write_text(json.dumps(out))
    history.save(con)


STEPS = {
    "fetch": fetch, "count": count, "trace": trace.run, "facts": facts.run, "names": names_of.run, "explain": explain, "check": check,
    "results": lambda: results.run(json.loads((WORK / "checks.json").read_text()), STORE), "findings": findings.run, "official": official.run, "cases": cases.run,
    "pack": lambda: pack.run(MONTH, OTHERS), "unique": lambda: unique.run(MONTH), "quality": quality.run,
}  # fmt: skip


def main(wanted: list[str]) -> None:
    for name, step in STEPS.items():
        if not wanted or name in wanted:
            print(f"--- {name}")
            step()


if __name__ == "__main__":
    main(sys.argv[1:])
