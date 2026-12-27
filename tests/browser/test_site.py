"""The site as visitors use it: every page on a desk and on a phone, every click that promises an explanation, and no page that stops answering."""

import csv
import io
import json
import re
import time

import pytest

from people.paths import DATA, SITE

PAGES = ["/", "/check", "/build", "/desk", "/privacy", "/training", "/skills", "/tests", "/better", "/calendar", "/systems", "/plan", "/nusabi", "/downloads", "/method"]
MONTHS = json.loads((DATA / "months.json").read_text())
CALM = 400  # no single pause may be longer than this, in thousandths of a second


def until(page, js, arg=None, seconds=20):
    """Asks again and again until the answer is yes. The security rules of the site do not allow the usual way to wait."""
    end = time.time() + seconds
    while not page.evaluate(js if js.startswith("(") else f"() => {js}", arg):
        assert time.time() < end, f"still waiting for: {js}"
        page.wait_for_timeout(80)


def explained(page, box, act):
    """After a click the explanation must be a different one, with a title and at least one reason."""
    before = page.inner_text(box)
    act()
    until(page, "([q, old]) => document.querySelector(q).innerText !== old", [box, before], seconds=20)
    text = page.inner_text(box)
    assert len(text) > 40, text
    return text


@pytest.mark.parametrize("width", [1440, 768, 390])
@pytest.mark.parametrize("path", PAGES)
def test_every_page_fits_and_can_be_read(visit, path, width):
    page = visit(path, width, 1000 if width > 600 else 844)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(2500 if path == "/build" else 500)
    assert page.evaluate("document.documentElement.scrollWidth - innerWidth") <= 0, "the page is wider than the screen"
    assert page.evaluate("window.moved") < 0.05, "the page moves while it loads: measure again with python -m pages.space"
    assert page.locator("h1").count() == 1
    assert page.evaluate("[...document.images].filter((i) => !i.alt).length") == 0
    nameless = "[...document.querySelectorAll('input, select, textarea, button')].filter((e) => !e.hidden && !(e.labels?.length || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || e.textContent.trim() || e.title)).map((e) => e.outerHTML.slice(0, 120))"
    assert page.evaluate(nameless) == []
    small = "[...document.querySelectorAll('main p, main td, main li, main label, main button, main a, main figcaption, main text')].filter((e) => e.offsetParent !== null || e.tagName === 'text').filter((e) => e.textContent.trim() && parseFloat(getComputedStyle(e).fontSize) < 13).map((e) => e.outerHTML.slice(0, 120))"
    assert page.evaluate(small) == [], "text too small to read"


@pytest.mark.parametrize("width", [1440, 390])
@pytest.mark.parametrize("path", [*PAGES, "/report"])
def test_nothing_shuts_a_reader_out(visit, path, width):
    """axe-core looks for the barriers of WCAG 2.1, levels A and AA: contrast, names of fields, order of headings, use without a mouse."""
    axe = SITE.parent / "node_modules" / "axe-core" / "axe.min.js"
    if not axe.exists():
        pytest.skip("needs npm ci in the folder site")
    page = visit(path, width, 1000 if width > 600 else 844, bypass_csp=True)
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(6000 if path in ("/report", "/build") else 800)
    page.evaluate(axe.read_text())
    found = page.evaluate(
        "axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }).then((r) => r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).slice(0, 4).join(', ')}`))"
    )
    assert found == []


@pytest.mark.parametrize("path", [p for p in PAGES if p != "/downloads"])
def test_every_page_shows_where_to_click(visit, path):
    """A visitor who only looks would miss the explanations. So a sign, a ring and the card itself say that a click changes the text."""
    page = visit(path)
    page.wait_for_timeout(9000 if path == "/build" else 2600)
    assert page.locator(".hint").count() >= 1
    assert "explanation" in page.locator(".answer .auto").first.inner_text().lower()
    assert "and it changes" in page.locator(".answer .self").first.inner_text()
    ring = page.locator(".beacon")
    assert ring.count() == 1 and ring.locator("b").is_visible()
    before = page.locator(".answer").first.inner_text()
    page.locator(".hint .demo").first.click()
    until(page, "(old) => document.querySelector('.answer').innerText !== old", before)
    assert ring.count() == 0, "the ring stays after the first click"
    until(page, "document.querySelector('.answer .state').innerText === 'Just changed'")
    until(page, "[...document.querySelectorAll('.demo')].some((b) => b.innerText === 'Show me again')", seconds=30)


def test_a_visitor_can_stop_the_examples(visit):
    page = visit("/")
    page.locator(".hint .demo").first.click()
    until(page, "document.querySelector('.demo').innerText === 'Example 1 of 3'")
    page.keyboard.press("Escape")
    until(page, "document.querySelector('.demo').innerText === 'Show me again'", seconds=6)
    assert page.locator(".demo-hand").count() == 0


def test_a_wrong_address_leads_to_all_pages(visit):
    page = visit("/404")
    assert page.locator("main .list a").count() == 8


@pytest.mark.parametrize("path", ["/", "/check", "/desk", "/skills", "/plan"])
def test_the_menu_opens_on_a_phone(visit, path):
    page = visit(path, 390, 844)
    assert not page.locator(".top nav").is_visible()
    page.click(".menu")
    assert page.locator(".top nav a").count() == 8 and page.locator(".top nav").is_visible()


# ---- the pages about headcount


def test_the_first_page_explains_every_group_of_people(visit, longest):
    page = visit("/")
    page.wait_for_timeout(1500)
    for key in ("left", "last_day", "missing", "gone"):
        explained(page, "#said", lambda key=key: page.click(f'[data-k="{key}"]'))
    for i in range(4):
        page.locator("[data-find]").nth(i).click()
        assert page.locator(f"#find{i}").is_visible()
    assert longest(page) < CALM


def test_the_check_answers_for_every_reason_and_every_month(visit, longest):
    page = visit("/check#202609")
    page.wait_for_selector("#walk [data-i]")
    for i in range(1, page.locator("#walk [data-i]").count() - 1):
        text = explained(page, "#said", lambda i=i: page.locator("#walk [data-i]").nth(i).click())
        assert re.search(r"\d", text)
    note = page.inner_text("#note")
    assert "2,017,021" in note and "15,624" in note
    page.select_option("#month", "202606")
    until(page, "document.querySelector('#note').innerText.includes('June 2026')")
    assert "202606" in page.url
    assert longest(page) < CALM


def test_a_unit_has_its_own_balance_and_its_own_question(visit):
    page = visit("/check#202609")
    page.wait_for_selector("#units tr[tabindex], #units [data-u]")
    before = page.inner_text("#message")
    page.locator("#units [data-u]").nth(1).click()
    until(page, "(old) => document.querySelector('#message').innerText !== old", before)
    assert "Everybody" not in page.inner_text("#title")


def test_the_report_builder_counts_explains_and_hides(visit):
    page = visit("/build?q=turnover%20by%20department%20and%20age")
    page.wait_for_selector("#result td[data-a]", timeout=60_000)
    assert page.inner_text("#title") == "Turnover in 12 months by department and age"
    assert page.locator("#result td.few").count() > 5 and "Not reported" not in page.inner_text("#result thead")
    text = explained(page, "#said", lambda: page.click('#result td[data-a="Interior"][data-b="Under 20"]'))
    assert "More than 100% means" in text
    until(page, "document.querySelector('#said').innerText.includes('What is different here')", seconds=30)
    explained(page, "#said", lambda: page.locator("#result td.few").first.click())
    assert "hidden" in page.inner_text("#said")


@pytest.mark.parametrize(
    ("question", "title"),
    [
        ("how many people work in each department", "People by department"),
        ("average pay of nurses by state", "Average pay by state"),
        ("people who joined by month", "People who joined by month"),
    ],
)
def test_a_question_in_plain_english_becomes_a_report(visit, question, title):
    page = visit("/build")
    page.fill("#question", question)
    page.keyboard.press("Enter")
    until(page, "(t) => document.querySelector('#title').innerText.startsWith(t)", title, seconds=60)


def test_an_unclear_question_gets_a_question_back(visit):
    page = visit("/build")
    page.fill("#question", "turnover by reason")
    page.keyboard.press("Enter")
    page.wait_for_selector("#talk button", timeout=30_000)
    assert page.locator("#talk button").count() >= 2


def test_the_download_of_a_report_keeps_small_groups_back(visit):
    page = visit("/build?q=people%20by%20unit%20and%20age")
    page.wait_for_selector("#result td[data-a]", timeout=60_000)
    with page.expect_download() as d:
        page.click("#csv")
    rows = list(csv.reader(io.StringIO(open(d.value.path(), encoding="utf-8-sig").read())))
    numbers = [int(x) for r in rows for x in r[1:] if re.fullmatch(r"\d+", x)]
    assert len(numbers) > 500 and not [x for x in numbers if 0 < x < 10]


def test_the_desk_says_why_a_case_comes_first(visit, longest):
    page = visit("/desk")
    page.wait_for_selector("#list [data-i]")
    text = explained(page, "#said", lambda: page.locator("#list [data-i]").nth(4).click())
    assert "Why it is on this list" in text
    page.click("#reveal")
    assert "were late in the end" in page.inner_text("#outcome")
    for chart in ("rule", "young", "moves", "wait", "people"):
        explained(page, f"#t-{chart}", lambda chart=chart: page.locator(f"#c-{chart} [data-i]").last.click())
    assert longest(page) < CALM


def test_the_dashboard_explains_a_click_and_filters_the_page(visit):
    page = visit("/report")
    page.wait_for_selector(".reader-tabs button", timeout=60_000)
    assert page.locator(".reader-tabs button").count() == 12
    page.locator(".reader-tabs button").nth(1).click()
    page.wait_for_selector('[data-visual-id="d_walk"] svg', timeout=30_000)
    page.wait_for_timeout(2500)
    page.locator('[data-visual-id="d_walk"] svg rect').nth(3).click(force=True)
    page.wait_for_selector("text=Clear selection", timeout=15_000)
    page.click("text=Clear selection")


# What every chart of the open page shows: its words, its shapes and its picture.
SHOWN = """() => Object.fromEntries([...document.querySelectorAll('.reader [data-visual-id]')].map((e) => [e.dataset.visualId, e.innerText
  + [...e.querySelectorAll('path, rect, circle')].map((x) => (x.getAttribute('d') ?? '') + (x.getAttribute('width') ?? '')).join() + [...e.querySelectorAll('canvas')].map((c) => c.toDataURL()).join()]))"""
CLICKABLE = "[...document.querySelectorAll('.reader [data-visual-id]')].filter((e) => e.querySelector('.click-hint')).map((e) => e.dataset.visualId)"


@pytest.mark.parametrize("part", range(12))
def test_a_click_explains_and_never_empties_the_other_charts(visit, part):
    """One click in every chart of a page. The others follow it or stay the same, and the last sentence of the explanation says which."""
    page = visit("/report", 1360)
    page.wait_for_selector(".reader-tabs button", timeout=60_000)
    page.locator(".reader-tabs button").nth(part).click()
    page.wait_for_timeout(1800)
    answered = 0
    for chart in page.evaluate(CLICKABLE):
        before = page.evaluate(SHOWN)
        page.evaluate("(id) => window.dispatchEvent(new CustomEvent('nusabi:example', { detail: id }))", chart)
        page.wait_for_timeout(1500)
        if not page.locator(".reader-explain").count():
            continue  # it answers inside its own picture
        answered += 1
        said, after = page.inner_text(".reader-explain"), page.evaluate(SHOWN)
        empty = [k for k, v in after.items() if "(Blank)" in v or "Nothing to show" in v]
        assert not empty, f"{chart} empties {empty}"
        changed = [k for k in before if k != chart and before[k] != after[k]]
        assert bool(changed) == any(x in said for x in ("this selection only", "mark this selection", "marks this selection", "now follow this selection")), (
            f"{chart}: {said} Changed: {changed}"
        )
        page.get_by_role("button", name="Clear selection").first.click()
        page.wait_for_timeout(700)
    assert answered


def test_a_month_on_the_line_changes_the_whole_page(visit):
    page = visit("/report", 1360)
    head = '[data-visual-id="s_text"] h2'
    until(page, "(q) => (document.querySelector(q)?.innerText ?? '').includes('Oct 2026')", head, seconds=60)
    page.wait_for_timeout(1500)
    box = page.locator('[data-visual-id="s_line"] canvas').first.bounding_box()
    follows = "([q, m]) => document.querySelector(q).innerText.replace(/\\s+/g, ' ').includes(m)"
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] * 0.85)  # below the line, not on it
    until(page, "document.querySelector('.reader-explain h2')?.innerText.trim()")  # the panel opens first, its words follow
    month = page.inner_text(".reader-explain h2")
    assert month != "Oct 2026"
    until(page, follows, [head, f"at the end of {month}."])
    # The first months have no twelve months before them, and the page says so.
    page.mouse.click(box["x"] + 62, box["y"] + box["height"] * 0.85)
    until(page, follows, [head, "Left in twelve months: not known."])


def test_the_name_of_a_department_can_be_tapped(visit):
    page = visit("/report", 390, 844)
    page.wait_for_selector('[data-visual-id="s_dept"] canvas', timeout=60_000)
    page.wait_for_timeout(2500)
    chart = page.locator('[data-visual-id="s_dept"] canvas').first
    chart.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    box = chart.bounding_box()
    page.touchscreen.tap(box["x"] + 60, box["y"] + 60)
    until(page, "document.querySelector('.reader-explain')?.innerText.includes('people')")


@pytest.mark.parametrize("width", [1440, 768, 390])
def test_the_dashboard_stays_still_while_it_loads(visit, width):
    page = visit("/report", width, 1000 if width > 600 else 844)
    page.wait_for_selector(".reader-tabs button", timeout=60_000)
    page.wait_for_timeout(4000)
    assert page.evaluate("window.moved") < 0.05


def test_an_address_opens_one_part_of_the_dashboard(visit):
    page = visit("/report?tour")
    page.wait_for_selector('[data-testid="tour"]', timeout=60_000)
    assert "Turnover in 12 months" in page.inner_text('[data-testid="tour-text"]')
    page.keyboard.press("ArrowRight")
    until(page, "document.querySelector('[data-testid=\"tour\"]').innerText.includes('2 of')")

    page = visit("/report?about")
    until(page, "(document.querySelector('[role=dialog]')?.innerText ?? '').includes('rules are met')", seconds=60)
    assert "20 of 21 rules are met" in page.inner_text("[role=dialog]")

    page = visit("/report?edit=catalog")
    until(page, "(document.querySelector('[data-testid=\"govern-view\"]')?.innerText ?? '').includes('248 of 248 have a meaning')", seconds=60)

    page = visit('/report?edit=sql&sql=SELECT COUNT(*) AS people FROM "Units"')
    page.wait_for_selector('[data-testid="lab-result"]', timeout=60_000)
    assert "SELECT COUNT(*)" in page.input_value('[data-testid="lab-sql"]')


def test_a_visitor_can_try_an_own_file(visit):
    page = visit("/nusabi")
    page.click("text=Try NusaBI with your own file")
    page.wait_for_selector("text=Start with your data", timeout=60_000)
    page.get_by_role("button", name="File", exact=True).click()
    with page.expect_file_chooser() as chosen:
        page.get_by_role("menuitem", name="Import data").click()
    chosen.value.set_files({"name": "staff.csv", "mimeType": "text/csv", "buffer": b"Department,People\nSales,120\nService,75\n"})
    page.get_by_role("button", name="Import", exact=True).click()
    until(page, "document.body.innerText.includes('Service')", seconds=30)


def test_a_slider_changes_the_plan_and_its_headline(visit):
    page = visit("/report#plan")
    page.wait_for_selector('[data-visual-id="f_leave"] [role=slider], [data-visual-id="f_leave"] input[type=range]', timeout=60_000)
    head = '[data-visual-id="f_text"] h2'
    until(page, "(q) => /in|from now: [\\d,]+ people/.test(document.querySelector(q)?.innerText ?? '')", head, seconds=30)
    before = page.inner_text(head)
    assert "1,976,981" in before.replace("\n", " ")
    page.locator('[data-visual-id="f_leave"]').get_by_role("slider").focus()
    page.keyboard.press("Home")
    until(page, "([q, old]) => document.querySelector(q).innerText !== old", [head, before])
    assert "2,094,821" in page.inner_text(head)


# ---- privacy, training, tests, improvements


def test_a_few_facts_find_a_person(visit):
    page = visit("/privacy")
    first = page.inner_text("#said")
    page.locator("#facts input").nth(4).check()
    until(page, "(old) => document.querySelector('#said').innerText !== old", first)
    page.fill("#guess input", "4")
    page.click("#guess button")
    assert len(page.inner_text("#guess-said")) > 20
    explained(page, "#matrix-said", lambda: page.locator("#matrix td").nth(8).click())
    page.locator("#cases button").first.click()
    assert page.locator("#cases .verdict").count() >= 1


def test_the_training_has_eight_cases_and_a_cover_plan(visit):
    page = visit("/training")
    for i in range(6):
        page.locator("#lessons button").nth(i).click()
        assert len(page.inner_text("#said")) > 80
    for i in range(8):
        page.locator("#quiz [data-o]").first.click()
        assert f"Case {i + 1} of 8" in page.inner_text("#quiz")
        page.locator("#quiz .btn").last.click()
    explained(page, "#cover-said", lambda: page.locator("#away button").nth(2).click())


@pytest.mark.parametrize("fault", ["none", "twice"])
def test_the_test_script_finds_a_fault(visit, fault):
    page = visit("/tests")
    page.locator(f'#faults input[value="{fault}"]').check()
    page.click("#run")
    until(page, "document.querySelectorAll('#tests .pill').length >= 17 && !document.querySelector('#run').disabled", seconds=120)
    failed = page.locator("#tests .pill.stop, #tests .pill.hold").count()
    assert failed == 0 if fault == "none" else failed >= 1


def test_the_sliders_change_the_result(visit):
    page = visit("/better")
    before = page.inner_text("#desk-said")
    page.locator("#form").fill("80")
    assert page.inner_text("#desk-said") != before
    explained(page, "#change-said", lambda: page.locator("#changes [data-c]").nth(3).click())


def test_a_reporting_day_is_free_in_every_city(visit):
    page = visit("/calendar")
    page.wait_for_selector("#dates tr, #dates li")
    before = page.inner_text("#dates")
    page.select_option("#nth", index=4)
    until(page, "(old) => document.querySelector('#dates').innerText !== old", before)


# ---- the systems, NusaBI, the plan and the skills


def test_the_request_form_does_what_the_flow_does(visit):
    page = visit("/systems", reduced_motion="reduce")
    assert "2 facts missing" in page.inner_text("#ask-steps")
    page.click("#fill")
    until(page, "document.querySelector('#ask-mail').innerText.includes('takes care of your request')")
    page.check('[name="SinglePeople"]')
    page.click("#ask button[type=submit]")
    page.click('[data-say="no"]')
    until(page, "document.querySelector('#ask-mail').innerText.includes('groups of 10 or more')")


def test_no_number_goes_out_while_everybody_is_silent(visit):
    page = visit("/systems")
    page.select_option("#p-deputy", "silent")
    assert "does not go out" in page.inner_text("#p-said")
    page.select_option("#p-checks", "Hold")
    assert "stays here" in page.inner_text("#p-said") and not page.locator("#w-lead").is_visible()
    for i in range(13):
        page.locator("#reports button").nth(i).click()
        assert len(page.inner_text("#r-said")) > 60 and page.locator("#r-facts div").count() >= 4


def test_every_question_has_a_chart_and_every_formula_two_tools(visit):
    page = visit("/nusabi")
    for i in range(18):
        explained(page, "#asked-said", lambda i=i: page.locator("#asked-chart .hit").nth(17 - i).click())
        until(page, "document.querySelector('#asked-pic').complete && document.querySelector('#asked-pic').naturalWidth > 500")
        assert page.get_attribute("#asked-open", "href").startswith(("/report", "/nusabi#team"))
    for i in range(16, -1, -1):
        explained(page, "#versus-said", lambda i=i: page.locator("#versus tbody tr").nth(i).click())
    for i in range(6):
        page.locator("#questions button").nth(i).click()
        until(page, "document.querySelector('#q-pic').complete && document.querySelector('#q-pic').naturalWidth > 500")
    page.select_option("#m-pick", label="Typical pay")
    assert page.locator("#m-bi mark").count() == 2


def test_the_server_for_a_team_is_shown_step_by_step(visit):
    page = visit("/nusabi")
    steps = page.locator("#team-steps button")
    assert steps.count() == 9
    for i in (1, 2, 3, 4, 5, 6, 7, 8, 0):
        explained(page, "#team-said", lambda i=i: steps.nth(i).click())
        until(page, "document.querySelector('#team-pic').complete && document.querySelector('#team-pic').naturalWidth > 1000")
        assert len(page.get_attribute("#team-pic", "alt")) > 25
    assert "12 of these 18" in page.inner_text("#compared")


def test_a_card_only_claims_to_be_calculated_when_it_is(visit):
    """Some cards choose between texts that a person wrote. They must not say that the page wrote them from the numbers."""
    for path in ("/nusabi", "/skills", "/plan", "/better"):
        page = visit(path)
        until(page, "[...document.querySelectorAll('.answer[data-fixed]')].every((a) => a.querySelector('.self'))")
        for card in page.locator(".answer[data-fixed]").all():
            assert "numbers" not in card.locator(".self").inner_text()
            assert card.locator(".auto").inner_text().startswith("Explanation")


def test_the_plan_explains_every_step_and_every_partner(visit):
    page = visit("/plan")
    for i in range(12):
        page.locator("[data-s]").nth(i).click()
        assert "It worked when" in page.inner_text("#s-said")
    for i in range(6):
        page.locator("[data-p]").nth(i).click()
    page.locator("#hours").fill("4")
    assert "longer than 90 days" in page.inner_text("#h-said")


def test_a_job_ad_is_read_line_by_line(visit):
    page = visit("/skills")
    page.click("#ad summary")
    page.click("#ad-example")
    assert "11 lines with a proof" in page.inner_text("#ad-said") and "forklift" in page.locator("#ad-said details li").text_content()
    page.locator("#ad-said [data-go]").first.click()
    assert page.locator('#skills [aria-pressed="true"]').count() == 1
    page.fill("#find", "privacy")
    assert 1 <= page.locator("#skills li:not([hidden])").count() < 10


def test_the_page_about_the_method_counts_people(visit):
    page = visit("/method")
    explained(page, "#round-said", lambda: page.locator("#rounds [data-i]").first.click())


@pytest.mark.parametrize("path", ["/plan", "/check#202609", "/desk"])
def test_on_a_phone_the_explanation_comes_into_view(visit, path):
    page = visit(path, 390, 844)
    page.wait_for_timeout(1200)
    page.locator(".with-answer [data-s], .with-answer [data-i]").nth(1).click()
    page.wait_for_timeout(1300)
    box = page.locator(".with-answer .answer").first.bounding_box()
    assert box["y"] < 844 - 100 and box["y"] + box["height"] > 60
