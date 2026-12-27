"""The rules on invented cases: small groups, sums that must close, and people who are followed from one month to the next."""

import itertools
import random

import duckdb
import pytest

from people import trace
from people.balance import PARTS
from people.names import nice
from people.paths import SMALLEST
from people.privacy import hide, or_few
from people.results import split
from people.source import label, number


def test_one_small_group_takes_the_next_one_with_it():
    shown, rest = hide({"joined": 40, "left": -3, "moved": 12, "gone": -200})
    assert shown == {"joined": 40, "gone": -200} and rest == 9


def test_two_small_groups_hide_each_other():
    shown, rest = hide({"joined": 4, "left": -3, "moved": 12})
    assert shown == {"moved": 12} and rest == 1


def test_zero_is_not_a_secret_and_ten_may_be_shown():
    assert hide({"joined": 0, "left": 10}) == ({"joined": 0, "left": 10}, 0)


@pytest.mark.parametrize(("n", "shown"), [(0, 0), (1, None), (9, None), (10, 10), (2_020_602, 2_020_602)])
def test_a_single_number(n, shown):
    assert or_few(n) == shown


def test_no_sum_gives_a_small_group_away():
    """Two thousand invented units: the total is always exact, and never is exactly one small number missing from it."""
    r = random.Random(7)
    for _ in range(2000):
        values = {k: r.choice([0, 0, 1, 2, 5, 9, 10, 40, 700]) * r.choice([1, -1]) for k in "abcdefg"}
        shown, rest = hide(values)
        assert sum(shown.values()) + rest == sum(values.values())
        assert not any(0 < abs(v) < SMALLEST for v in shown.values())
        missing = [v for k, v in values.items() if k not in shown]
        assert len(missing) != 1 or len(values) == 1 or not any(abs(v) >= SMALLEST for v in shown.values())


def test_small_units_share_one_line_and_the_department_stays_exact():
    r = random.Random(11)
    for _ in range(300):
        group = [(f"U{i}", [r.choice([0, 3, 9, 10, 80, 900]) for _ in range(4)], dict.fromkeys(PARTS, 0)) for i in range(r.randint(1, 9))]
        own, pool = split(list(group))
        assert not any(0 < x < SMALLEST for x in pool["head"][:2]) or not own
        for side in (0, 1):
            visible = sum(x if x >= SMALLEST else 0 for _, head, _ in own for x in [head[side]])
            assert visible + pool["head"][side] == sum(head[side] for _, head, _ in group)


@pytest.mark.parametrize(
    ("code", "text", "wanted"),
    [("", "BUREAU OF LAND MANAGEMENT", "Bureau of Land Management"), ("XX**", "INVALID", "Code that is not on the list"), ("", "U.S. ARMY WAR COLLEGE", "U.S. Army War College")],
)
def test_names_are_written_like_names(code, text, wanted):
    assert nice(text, code) == wanted


def test_months_can_be_counted():
    assert number("202701") - number("202612") == 1 and label(number("202701") - 1) == "202612"


# ---- following people without a name

COLUMNS = ["u", "ag", "scd", "occ", "edu", "pp", "gr", "age", "vet", "ten", "app", "ws", "sup", "stp"]
ANNA = dict(zip(COLUMNS, ["HR01", "HR", "20100315", "0201", "13", "GS", "11", "35-39", "N", "1", "10", "F", "8", "2"], strict=True))


def person(**changes):
    return ANNA | changes


def follow(before: list[dict], after: list[dict]) -> dict:
    con = duckdb.connect()
    for name, people in (("before", before), ("after", after)):
        con.execute(f"create table {name}(id int, {', '.join(f'{c} varchar' for c in COLUMNS)})")
        con.executemany(f"insert into {name} values ({', '.join('?' * (len(COLUMNS) + 1))})", [[i, *p.values()] for i, p in enumerate(people)])
    trace.match(con)
    return {a: (b, r) for a, b, r in con.execute("select ida, idb, round from pairs").fetchall()}


@pytest.mark.parametrize(
    ("change", "round_"),
    [
        ({}, 1),
        ({"age": "40-44"}, 2),
        ({"gr": "12"}, 3),
        ({"occ": "0343"}, 4),
        ({"u": "HR02"}, 5),
        ({"u": "HR02", "age": "40-44"}, 6),
        ({"u": "HR02", "gr": "12"}, 7),
        ({"edu": "17", "gr": "12"}, 8),
    ],
)
def test_a_person_is_found_again_after_a_change(change, round_):
    assert follow([person()], [person(**change)]) == {0: (0, round_)}


def test_a_new_colleague_is_not_taken_for_the_one_who_left():
    assert follow([person()], [person(scd="20260901")]) == {}


def test_without_a_service_date_a_new_grade_is_not_enough():
    assert follow([person(scd="")], [person(scd="", gr="12")]) == {}


def test_nobody_is_used_twice():
    pairs = follow([person(), person(), person(gr="12")], [person(), person(gr="12")])
    assert len(pairs) == 2 and len({b for b, _ in pairs.values()}) == 2


def test_the_order_of_the_file_does_not_matter(tmp_path):
    """Equal records get their numbers by content, so that every run gives the same result."""
    source = ["agency_subelement_code", "agency_code", "service_computation_date_leave", "occupational_series_code", "education_level_code", "pay_plan_code", "grade", "age_bracket", "veteran_indicator", "tenure_code",
              "appointment_type_code", "work_schedule_code", "supervisory_status_code", "step_or_rate_type_code"]  # fmt: skip
    people, seen = [person(gr=str(g), u=f"HR0{u}") for g, u in itertools.product(range(5, 12), range(1, 4))], []
    for seed in (1, 2):
        random.Random(seed).shuffle(people)
        con, path = duckdb.connect(), tmp_path / f"{seed}.parquet"
        con.execute(f"create table t({', '.join(f'{c} varchar' for c in source)}, nsftp_indicator varchar, length_of_service_years varchar)")
        con.executemany(f"insert into t values ({', '.join('?' * (len(source) + 2))})", [[*p.values(), "Y", "7"] for p in people])
        con.execute(f"copy t to '{path}'")
        trace.load(con, "month", path)
        seen.append(con.execute("select * from month order by id").fetchall())
    assert seen[0] == seen[1]
