"""What the site shows: every line closes, no small group is visible, and every page says what the data says."""

import json
import re

import duckdb
import pytest

from people import official
from people.paths import DATA, ROOT, SITE, SMALLEST

PAGES = sorted(p for p in SITE.glob("*.html"))
UNITS = json.loads((DATA / "units.json").read_text())
MONTHS = json.loads((DATA / "months.json").read_text())
COLS = {c: i for i, c in enumerate(UNITS["cols"])}
FILES = sorted((DATA / "unit").glob("*.json"))
small = lambda v: v is not None and 0 < abs(v) < SMALLEST  # noqa: E731


def test_there_is_one_file_for_each_month():
    assert [f.stem for f in FILES] == MONTHS["months"] and len(FILES) == 184


def test_every_line_of_every_month_closes():
    """People at the start, plus everybody who came, minus everybody who went, gives the people at the end."""
    lines = 0
    for f in FILES:
        rows = json.loads(f.read_text())["rows"]
        for r in rows:
            assert (r[COLS["open"]] or 0) + sum(r[COLS["joined"] :]) == (r[COLS["close"]] or 0), (f.stem, r)
            lines += 1
        i = MONTHS["months"].index(f.stem)
        assert sum(r[COLS["open"]] or 0 for r in rows) == MONTHS["open"][i] and sum(r[COLS["close"]] or 0 for r in rows) == MONTHS["close"][i]
    assert lines > 90_000


def test_no_unit_shows_a_small_group():
    for f in FILES:
        found = json.loads(f.read_text())
        for r in found["rows"]:
            assert not any(small(v) for v in r[COLS["open"] : COLS["small"]]), (f.stem, r)
        assert all(n >= SMALLEST for *_, n in found["flows"])


def test_no_file_of_the_dashboard_shows_a_small_group():
    """All columns that count people, in every table of NusaBI and Power BI, and in the kept history."""
    con, seen = duckdb.connect(), 0
    for f in [*(SITE / "bi").glob("*.parquet"), *(ROOT / "sources" / "history").glob("*.parquet")]:
        kept = f.parent.name == "history"
        for name, kind, *_ in con.execute(f"describe select * from '{f}'").fetchall():
            counts = kind in ("INTEGER", "BIGINT") and (
                name not in ("mi",) if kept else "people" in name.lower() and "order" not in name.lower() and "difference" not in name.lower()
            )
            if counts:
                seen += 1
                # the common line holds what is left of several small numbers with different signs. It is not the size of a group
                real = "Reason <> 'Small numbers, put together'" if f.stem == "balance" else "true"
                assert con.execute(f"""select count(*) from '{f}' where {real} and abs("{name}") between 1 and {SMALLEST - 1}""").fetchone()[0] == 0, (f.name, name)
    assert seen > 20


def test_the_dashboard_adds_up_like_the_check():
    """People, joiners and leavers of all departments together, for every month, and for the twelve months before it."""
    rows = duckdb.sql(
        f"""select strftime(Month, '%Y%m'), sum(People)::int, sum("Joined people")::int, sum("Left people")::int, sum("Joined year")::int, sum("Left year")::int from '{SITE / "bi" / "history.parquet"}' group by 1 order by 1"""
    ).fetchall()
    assert len(rows) == 184
    for i, (month, people, joined, left, joined_year, left_year) in enumerate(rows):
        assert (month, people, joined, left) == tuple(MONTHS[k][i] for k in ("months", "close", "sent_joined", "sent_left"))
        if i >= 11:
            assert joined_year == sum(MONTHS["sent_joined"][i - 11 : i + 1]) and left_year == sum(MONTHS["sent_left"][i - 11 : i + 1])


def test_a_hidden_month_cannot_be_worked_out_from_the_year():
    """In any twelve months of a department there is no hidden month, or there are at least two."""
    con = duckdb.connect()
    for column in ("Joined people", "Left people"):
        for (hidden,) in con.execute(f"""select list("{column}" is null order by Month) from '{SITE / "bi" / "history.parquet"}' group by Department""").fetchall():
            assert all(sum(hidden[i : i + 12]) != 1 for i in range(len(hidden) - 11))


def test_every_figure_of_the_publisher_is_met():
    pairs = official.compare()
    assert len(pairs) == 57 and [p for p in pairs if p[1] != p[2]] == []


def test_the_numbers_on_the_first_page_come_from_the_data():
    text = (SITE / "index.html").read_text()
    i = MONTHS["months"].index("202609")
    gone = sum(MONTHS[k][i] for k in ("left", "last_day", "missing", "away", "gone"))
    for n in (MONTHS["sent_joined"][i], MONTHS["sent_left"][i], MONTHS["open"][i] - MONTHS["close"][i], abs(MONTHS["gap"][i]), gone, MONTHS["best"][i]):
        assert f"{n:,}" in text, n
    assert MONTHS["gap"][i] == MONTHS["close"][i] - MONTHS["open"][i] - MONTHS["sent_joined"][i] + MONTHS["sent_left"][i]


def test_the_monthly_check_agrees_with_the_history():
    """The quick check of one month starts from nothing and reads four files. It must reach the same decision as the long calculation."""
    for f in (ROOT / "gate").glob("20*.json"):
        quick, i = json.loads(f.read_text()), MONTHS["months"].index(f.stem)
        assert quick["decision"] == MONTHS["decision"][i] and quick["head"] == MONTHS["close"][i] and quick["gap"] == MONTHS["gap"][i]
        long = {c["check"]: c["n"] for c in json.loads((DATA / "checks.json").read_text())["months"][f.stem]}
        assert {c["check"] for c in quick["found"]} == set(long)
        assert all(abs(c["n"] - long[c["check"]]) <= 0.01 * long[c["check"]] for c in quick["found"])


# ---- pages and files


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem)
def test_every_link_leads_somewhere(page):
    text = page.read_text()
    ids = {p.stem: set(re.findall(r'\bid="([^"]+)"', p.read_text())) for p in PAGES}
    for link in set(re.findall(r'(?:href|src)="([^"]+)"', text)) | set(re.findall(r'"(/[a-z][a-z/#.-]*)"', (DATA / "skills.json").read_text()) if page.stem == "skills" else []):
        if m := re.match(r"https://github\.com/barata90/everyone-accounted-for/(?:blob|tree)/main/?([^#]*)", link):
            assert (ROOT / m[1]).exists(), link
        elif link.startswith("/"):
            path, _, anchor = link[1:].split("?")[0].partition("#")
            if path in ("report", "feed") or path.startswith(("js/", "duckdb/")):
                continue
            stem = path or "index"
            assert (SITE / path).is_file() or stem in ids, link
            if anchor and not anchor.isdigit():
                assert anchor in ids[stem], link


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.stem)
def test_the_text_stays_plain(page):
    """No long dashes in sentences, no arrows, no words in capital letters only for looks, and one heading of the first level."""
    text = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", page.read_text())
    words = re.sub(r"<[^>]+>", " ", text)
    assert not re.search("[\u2014\u2013\u2192\u00b7]", words)
    assert text.count("<h1") == 1 and "text-transform" not in page.read_text()


def test_every_file_to_download_is_there_and_says_who_wrote_it():
    import zipfile

    files = list((SITE / "files").iterdir())
    assert len(files) == 12
    for f in files:
        with zipfile.ZipFile(f) as z:
            assert z.testzip() is None
            if f.suffix in (".xlsx", ".docx", ".pptx"):
                assert "Amrin Barata" in z.read("docProps/core.xml").decode(), f.name


def test_the_workbooks_have_no_error_and_keep_their_results():
    from openpyxl import load_workbook

    for f in (SITE / "files").glob("*.xlsx"):
        formulas, values = load_workbook(f), load_workbook(f, data_only=True)
        for sheet in formulas:
            for row in sheet.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        shown = values[sheet.title][c.coordinate].value
                        assert not str(shown).startswith("#"), (f.name, sheet.title, c.coordinate, shown)
