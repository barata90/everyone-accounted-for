"""How surely a record finds the same person one month later. Without an employee number this has to be measured, not assumed."""

from __future__ import annotations

import json

from . import trace
from .paths import DATA
from .source import label, newest, number

WORDS = [
    "Thirteen facts are the same: unit, service date, job, education, grade, step, age group, contract and five more.",
    "Age group, contract or working time has changed. The unit, the service date, the job, the grade and the education are the same.",
    "The grade has changed, most often after a promotion. Unit, service date, job and education are the same.",
    "The job has changed inside the unit. Service date, education and pay plan are the same.",
    "The unit has changed, and eleven other facts are the same. This is how a reorganisation shows.",
    "Unit and age group or contract have changed. Service date, job, grade and education are the same.",
    "Another unit of the same department and another grade, with the same service date, job and education.",
    "Only unit, service date and job are the same. The education was often corrected.",
]


def run(month: str = "202609", say=print) -> None:
    files, con = newest("employment"), trace.connect()
    trace.load(con, "before", files[label(number(month) - 1)].path)
    trace.load(con, "after", files[month].path)
    trace.match(con)
    rounds = dict(con.execute("select round, count(*) from pairs group by 1").fetchall())
    people = con.execute("select count(*) from before").fetchone()[0]
    alone = con.execute(f"select count(*) from (select {trace.ROUNDS[0]} from before group by all having count(*) = 1)").fetchone()[0]
    out = {"month": month, "people": people, "followed": sum(rounds.values()), "alone": alone, "rounds": [{"n": rounds.get(i, 0), "why": w} for i, w in enumerate(WORDS, 1)]}
    (DATA / "quality.json").write_text(json.dumps(out))
    say(f"{out['followed']:,} of {people:,} followed, {rounds[1] / out['followed']:.1%} in the first round, {alone / people:.1%} are the only ones with their facts")


if __name__ == "__main__":
    run()
