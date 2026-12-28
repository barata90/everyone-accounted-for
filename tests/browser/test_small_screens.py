"""The dashboard on a phone, on a tablet and on a desk: nothing is cut off, on no page. And the words fit the way a visitor points."""

import pytest

from .test_site import explained, until

# Everything that does not fit: a page wider than the screen, a name or a drawing outside its chart, a chart that is not ready, text hidden below an edge.
CUT = """() => {
  const found = [];
  if (document.documentElement.scrollWidth > innerWidth + 1) found.push('the page is wider than the screen');
  for (const chart of document.querySelectorAll('[data-visual-id]')) {
    const [name, own] = [chart.dataset.visualId, chart.getBoundingClientRect()];
    if (own.left < -1 || own.right > innerWidth + 1) found.push(`${name}: outside the screen`);
    if (chart.dataset.status && chart.dataset.status !== 'ready') found.push(`${name}: ${chart.dataset.status}`);
    for (const e of chart.querySelectorAll('svg text, canvas')) {
      const r = e.getBoundingClientRect();
      if (r.width > 0 && (r.left < own.left - 1 || r.right > own.right + 1 || r.bottom > own.bottom + 1)) found.push(`${name}: ${e.textContent || 'the drawing'}`);
    }
    for (const e of chart.querySelectorAll('*')) {
      if (e.clientWidth < 2) continue;  // words for screen readers only
      if (getComputedStyle(e).overflowY === 'hidden' && e.clientHeight > 0 && e.scrollHeight > e.clientHeight + 3) found.push(`${name}: hidden below ${e.textContent.slice(0, 40)}`);
      if (chart.matches('[data-testid="visual-card"], [data-testid="visual-kpi"]') && e.scrollWidth > e.clientWidth + 1) found.push(`${name}: ${e.textContent}`);
    }
  }
  return found;
}"""
SHOWN = "([id]) => [...document.querySelectorAll(id)].filter((e) => e.getClientRects().length).length"


@pytest.mark.parametrize(("width", "height"), [(390, 844), (820, 1180), (1440, 900)])
def test_nothing_in_the_dashboard_is_cut_off(visit, width, height):
    page = visit("/report", width, height)
    tabs = page.locator(".reader-tabs button")
    tabs.first.wait_for(timeout=60_000)
    page.wait_for_timeout(2500)
    assert tabs.count() == 12
    for i in range(tabs.count()):
        tabs.nth(i).click()
        page.wait_for_timeout(900)
        for chart in page.locator("[data-visual-id]").all():
            chart.scroll_into_view_if_needed()
        for _ in range(20):  # the numbers of the last charts may still be on their way
            page.wait_for_timeout(300)
            if not (found := page.evaluate(CUT)):
                break
        assert found == [], tabs.nth(i).inner_text()


def test_a_finger_taps_and_a_mouse_clicks(visit):
    count = "(word) => (document.body.innerText.match(new RegExp(`\\\\b${word}`, 'gi')) ?? []).length"
    page = visit("/check", 390, 844)
    page.wait_for_timeout(1500)
    explained(page, "#said", lambda: page.locator("#walk [aria-label^=Gone]").first.tap())
    assert page.evaluate(count, "tap") > 3
    assert page.evaluate(count, "click") == 0
    page = visit("/check")
    page.wait_for_timeout(1500)
    assert page.evaluate(count, "click") > 3
    assert page.evaluate(count, "tap") == 0


def test_the_square_that_opens_the_dashboard_on_a_phone(visit):
    page = visit("/nusabi")
    page.locator("#phone").scroll_into_view_if_needed()
    until(page, "[...document.querySelectorAll('#phone img')].every((i) => i.complete && i.naturalWidth > 0)")
    assert page.evaluate(SHOWN, ['img[src="/img/open-on-phone.svg"]']) == 1
    page = visit("/nusabi", 390, 844)
    assert page.evaluate(SHOWN, ['img[src="/img/open-on-phone.svg"]']) == 0, "a phone does not need the square, it is already one"
