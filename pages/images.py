"""Pictures of the finished pages, taken by a browser, for the site and for the documents.

python -m tests.serve 8123 &
python -m pages.images http://127.0.0.1:8123
"""

import io
import shutil
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

from people.paths import SITE

OUT = SITE / "img"
CARD = """<!doctype html><meta charset=utf-8><style>@font-face{font-family:Mona;src:url('/fonts/mona.woff2');font-weight:200 900;font-stretch:75% 125%}
body{margin:0;width:1200px;height:630px;background:#ffd0ae;font-family:Mona;color:#2b1840;position:relative;overflow:hidden}
h1{position:absolute;left:64px;top:56px;margin:0;font-size:80px;line-height:1.02;letter-spacing:-.022em;font-weight:780;font-stretch:108%}p{position:absolute;left:67px;top:252px;margin:0;font-size:31px;font-weight:560}
.badges{position:absolute;left:67px;top:338px;display:grid;grid-template-columns:repeat(37,22px);gap:7px}.badges i{width:22px;height:28px;border-radius:5px;background:#fff;border-top:7px solid #553cac;box-sizing:border-box}.badges .b{border-top-color:#8b78d2}.badges .c{border-top-color:#dd1b51}.badges .d{border-top-color:#8f1238}</style>
<h1>30,232 people disappeared<br>from this report</h1><p>Two million real records. Every person gets a reason.</p><div class=badges>BADGES</div>"""


def save(png: bytes, name: str, width: int | None = None, quality: int = 84) -> None:
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(OUT / name, quality=quality, method=6) if name.endswith("webp") else im.save(OUT / name)
    print(name, im.size, f"{(OUT / name).stat().st_size / 1000:.0f} KB")


def dashboard(browser, base: str) -> None:
    page = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1.5).new_page()
    page.goto(f"{base}/report")
    page.wait_for_selector(".reader-tabs button")
    page.wait_for_timeout(5000)

    def tab(i):
        page.locator(".reader-tabs button").nth(i).click()
        page.wait_for_timeout(3200)

    def one(id_, name, width=1200, side=24):
        box = page.locator(f'[data-visual-id="{id_}"]')
        box.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        b = box.bounding_box()
        save(page.screenshot(clip={"x": b["x"] - side, "y": b["y"] - 12, "width": b["width"] + 2 * side, "height": b["height"] + 24}), name, width)

    tab(1)
    save(page.screenshot(), "report.webp", 1440)
    page.mouse.click(900, 632)
    page.wait_for_timeout(1800)
    page.mouse.move(700, 20)
    page.wait_for_timeout(400)
    save(page.screenshot(), "nusabi-click.webp", 1440)
    page.get_by_role("button", name="Clear selection").click()
    page.set_viewport_size({"width": 1440, "height": 1100})
    page.wait_for_timeout(1500)
    one("d_walk", "nusabi-walk.webp")
    one("d_flow", "nusabi-flow.webp")
    tab(2)
    one("q_board", "nusabi-board.webp")
    tab(4)
    one("w_age", "nusabi-pyramid.webp", 900, -6)
    page.close()


def site(browser, base: str) -> None:
    page = browser.new_context(viewport={"width": 1280, "height": 1000}, device_scale_factor=1.5).new_page()
    page.goto(f"{base}/check#202609/ARAF")
    page.wait_for_timeout(2500)
    page.locator("#walk [data-i='1']").first.click()
    page.wait_for_timeout(700)
    page.evaluate("document.querySelector('#walk').closest('.with-answer').scrollIntoView({block: 'start'})")
    save(page.screenshot(), "page-check.webp", 1280)
    page.goto(f"{base}/build?q=average%20pay%20of%20nurses%20by%20state")
    page.wait_for_timeout(9000)
    save(page.screenshot(), "page-build.webp", 1280)
    page.goto(f"{base}/desk")
    page.wait_for_timeout(2500)
    save(page.screenshot(), "page-desk.webp", 1280)
    page.close()


def card(browser, base: str) -> None:
    page = browser.new_context(viewport={"width": 1200, "height": 630}).new_page()
    page.goto(base)
    # 7,338 left, 3,748 left on the last day, 6,581 missing, 12,565 without a record: one badge is about 117 people
    kinds = "a" * 63 + "b" * 32 + "c" * 56 + "d" * 108
    page.set_content(CARD.replace("BADGES", "".join(f'<i class="{k}"></i>' for k in kinds)).replace("/fonts/", f"{base}/fonts/"))
    page.wait_for_timeout(1200)
    save(page.screenshot(), "card.png")
    page.close()


def main(base: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"), args=["--no-sandbox"])
        for step in (card, dashboard, site):
            step(browser, base)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8123")
