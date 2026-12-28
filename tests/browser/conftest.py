"""A real browser, large or small, on the finished site. SITE_URL=https://… checks the published site instead of the files here."""

import os
import shutil
import threading

import pytest
from playwright.sync_api import sync_playwright

from tests.serve import server

# Counts how long the page could not answer a click or a scroll. The browser reports every pause of more than 50 thousandths of a second.
# And adds up how much of the screen moved while the page was loading: 0 is nothing, 1 is everything.
WATCH = """window.pauses = []; new PerformanceObserver((l) => l.getEntries().forEach((e) => window.pauses.push(Math.round(e.duration)))).observe({ type: 'longtask', buffered: true });
window.moved = 0; new PerformanceObserver((l) => l.getEntries().forEach((e) => { if (!e.hadRecentInput) window.moved += e.value; })).observe({ type: 'layout-shift', buffered: true });"""


@pytest.fixture(scope="session")
def base():
    if url := os.environ.get("SITE_URL"):
        yield url.rstrip("/")
        return
    s = server()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()


@pytest.fixture(scope="session")
def chrome():
    path = next((p for c in ("google-chrome", "chromium", "chromium-browser") if (p := shutil.which(c))), None)
    with sync_playwright() as p:
        proxy = {"server": os.environ["HTTPS_PROXY"]} if os.environ.get("SITE_URL") and os.environ.get("HTTPS_PROXY") else None
        b = p.chromium.launch(executable_path=path, args=["--no-sandbox"], proxy=proxy)
        yield b
        b.close()


@pytest.fixture
def visit(chrome, base):
    """Opens a page and fails at the end if anything went wrong behind the scenes: an error, a blocked script or a missing file."""
    opened = []

    def go(path, width=1440, height=1000, before=None, **more):
        phone = width < 600
        context = chrome.new_context(
            viewport={"width": width, "height": height}, device_scale_factor=2 if phone else 1, is_mobile=phone, has_touch=phone, accept_downloads=True, **more
        )
        context.add_init_script(WATCH)
        page = context.new_page()
        page.trouble = []
        page.on("pageerror", lambda e: page.trouble.append(f"error: {e}"))
        page.on("console", lambda m: page.trouble.append(f"console: {m.text[:300]}") if m.type == "error" else None)
        page.on("response", lambda r: page.trouble.append(f"{r.status}: {r.url}") if r.status >= 400 else None)
        if before:
            before(page)
        page.goto(base + path)
        opened.append((context, page))
        return page

    yield go
    for context, page in opened:
        trouble = [t for t in page.trouble if not any(x in t for x in getattr(page, "expected", ()))]
        context.close()
        assert not trouble, trouble


@pytest.fixture
def longest():
    """The longest pause of the page so far, in thousandths of a second."""
    return lambda page: max(page.evaluate("window.pauses"), default=0)
