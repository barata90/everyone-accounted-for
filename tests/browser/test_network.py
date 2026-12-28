"""A network that loses files. A page asks again by itself, and when that does not help it says so. No page stays empty, and no click stays without an answer."""

from .test_site import explained, until

BAR = ".missing"
GONE = "#walk [aria-label^=Gone]"


def refuse(page, address, times=10_000):
    """The first requests for a file are refused, the way a busy server does it."""
    page.expected = ("403",)
    seen = []

    def answer(route):
        seen.append(route.request.url)
        if len(seen) <= times:
            route.fulfill(status=403, content_type="text/html", body="refused")
        else:
            route.continue_()

    page.route(address, answer)
    return seen


def quiet(page):
    """Waits until no new file has arrived for two seconds."""
    count, same = -1, 0
    while same < 4:
        page.wait_for_timeout(500)
        now = page.evaluate("performance.getEntriesByType('resource').length")
        count, same = now, same + 1 if now == count else 0


def test_a_page_loads_once_more_when_its_script_does_not_arrive(visit):
    page = visit("/check", before=lambda p: refuse(p, "**/js/check.js", 1))
    until(page, "document.querySelector('#walk [aria-label^=Gone]')", seconds=20)
    explained(page, "#said", lambda: page.locator(GONE).first.click())
    assert not page.locator(BAR).count()


def test_a_page_says_what_is_missing_and_offers_another_try(visit):
    page = visit("/check", before=lambda p: refuse(p, "**/js/check.js"))
    until(page, "document.querySelector('.missing')", seconds=20)
    assert "did not arrive" in page.inner_text(BAR)
    assert "Does this month add up?" in page.inner_text("h1").replace("\n", " ")  # the words of the page are there all the same
    page.unroute("**/js/check.js")
    page.locator(BAR).get_by_role("button", name="Try again").click()
    until(page, "document.querySelector('#walk [aria-label^=Gone]')", seconds=20)


def test_numbers_that_do_not_arrive_are_asked_for_again(visit):
    seen = []
    page = visit("/check", before=lambda p: seen.append(refuse(p, "**/data/unit/*.json", 2)))
    until(page, "document.querySelector('#walk [aria-label^=Gone]')", seconds=20)
    assert len(seen[0]) > 2
    assert not page.locator(BAR).count()


def test_the_database_of_the_report_builder_starts_after_a_refusal(visit):
    page = visit("/build", before=lambda p: refuse(p, "**/duckdb/duckdb-browser-eh.worker.js", 2))
    until(page, "document.querySelectorAll('#result td').length > 20", seconds=60)


def test_the_dashboard_opens_after_refusals_and_then_needs_no_network(visit):
    first = "**/report/assets/libraries-*.js"

    def before(p):
        refuse(p, first)
        refuse(p, "**/people.nusabi.json", 2)

    page = visit("/report", before=before)
    # The head of the dashboard is there from the first moment, also while files are missing.
    assert page.inner_text("h1").startswith("Everyone Accounted For")
    until(page, "document.querySelector('#start')?.innerText.includes('loads once more')", seconds=10)
    page.unroute(first)
    page.locator('[data-visual-id="s_line"] canvas').first.wait_for(timeout=90_000)
    quiet(page)  # the drawing code of the other pages follows as soon as the first page stands
    page.expected += ("ERR_INTERNET_DISCONNECTED",)
    asked = []
    page.on("requestfailed", lambda r: asked.append(r.url))
    page.context.set_offline(True)
    tabs = page.locator(".reader-tabs button")
    for i in reversed(range(tabs.count())):
        tabs.nth(i).click()
        until(page, "!document.querySelector('[data-visual-id][data-status=loading]') && document.querySelectorAll('[data-visual-id][data-status=ready]').length > 0", seconds=30)
        assert not page.locator('[data-testid="visual-boundary"]').count(), tabs.nth(i).inner_text()
    page.get_by_role("button", name="Show me an example").click()
    until(page, "/[0-9]/.test(document.querySelector('.reader-explain')?.innerText ?? '')", seconds=20)
    assert [u for u in asked if not u.endswith("/favicon.svg")] == []  # the browser itself asks for the small picture of the tab
