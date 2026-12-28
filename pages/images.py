"""Pictures of the finished pages, taken by a browser, for the site and for the documents.

python -m tests.serve 8123 &
python -m pages.images http://127.0.0.1:8123
"""

import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

from people.paths import SITE

from .nusabi_asked import ASK
from .shell import URL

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
    row = page.locator('[data-visual-id="d_walk"] svg text').get_by_text("Left", exact=True).first.bounding_box()
    page.mouse.click(931, row["y"] + row["height"] / 2)
    page.wait_for_timeout(1800)
    page.mouse.move(700, 20)
    page.wait_for_timeout(400)
    save(page.screenshot(), "nusabi-click.webp", 1440)
    page.get_by_role("button", name="Clear selection").click()
    page.set_viewport_size({"width": 1440, "height": 1100})
    page.add_style_tag(content=".reader-invite { display: none !important }")
    page.wait_for_timeout(1500)
    one("d_walk", "nusabi-walk.webp")
    one("d_flow", "nusabi-flow.webp")
    tab(2)
    one("q_board", "nusabi-board.webp")
    tab(4)
    one("w_age", "nusabi-pyramid.webp", 900, 10)
    page.close()


def screens(browser, base: str) -> None:
    """NusaBI at work, for the list of what job ads ask for. `nusabi-daily.webp` shows the documentation page that dbt writes from the
    daily project of NusaBI. It is taken by hand: File, Daily refresh in the editor, then the three commands of its README."""
    page = browser.new_context(viewport={"width": 1200, "height": 750}, device_scale_factor=1.5, accept_downloads=True).new_page()

    def go(address):
        page.goto("about:blank")
        page.goto(f"{base}/report{address}")
        page.wait_for_selector("header")
        page.add_style_tag(content=".reader-invite { display: none !important }")
        page.wait_for_timeout(6500)

    for part, name in (("quality", "rules"), ("catalog", "words"), ("lineage", "source"), ("access", "rights"), ("sql", "sql")):
        go(ASK.removeprefix("/report") if part == "sql" else f"?edit={part}")
        if part == "catalog":
            page.get_by_test_id("govern-view").get_by_role("button", name="People who left in 12 months").first.click()
            page.wait_for_timeout(800)
        save(page.screenshot(), f"nusabi-{name}.webp", 1200)
    go("?about")
    save(page.screenshot(), "nusabi-about.webp", 1200)
    go("?tour")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(1500)
    save(page.screenshot(), "nusabi-tour.webp", 1200)
    page.set_viewport_size({"width": 1200, "height": 1150})
    for tab, id_, name in (("why", "y_drive", "why"), ("why", "y_tree", "tree"), ("side", "i_alike", "alike"), ("desk", "k_test", "test")):
        go(f"#{tab}")
        box, head = page.locator(f'[data-visual-id="{id_}"]'), page.locator(".reader-head").bounding_box()["height"]
        box.evaluate(
            """(e, head) => {
          e.scrollIntoView({ block: 'start' });
          let p = e.parentElement;
          while (p && !(p.scrollHeight > p.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(p).overflowY))) p = p.parentElement;
          (p ?? document.scrollingElement).scrollTop -= head + 14;
        }""",
            head,
        )
        page.wait_for_timeout(2500)
        b = box.bounding_box()
        save(page.screenshot(clip={"x": 0, "y": b["y"] - 10, "width": 1200, "height": min(1150 - b["y"], b["height"] + 20)}), f"nusabi-{name}.webp", 1200)
    page.set_viewport_size({"width": 1200, "height": 750})
    go("#plan")
    slider = page.locator('[data-visual-id="f_leave"]').get_by_role("slider")
    slider.focus()
    for _ in range(10):
        page.keyboard.press("ArrowLeft")
    page.wait_for_timeout(2500)
    save(page.screenshot(), "nusabi-plan.webp", 1200)
    old = json.loads((SITE / "report" / "data" / "people.nusabi.json").read_text())  # an older version, made up for the picture
    old["report"]["pages"] = [x for x in old["report"]["pages"] if x["id"] != "plan"]
    for m in old["model"]["measures"]:
        if m["id"] == "turnover":
            m["expression"] = "DIVIDE(SUM(History[Left year]), SUM(History[People]))"
    old["model"]["govern"]["rules"] = [x | {"days": 90} if x["kind"] == "fresh" else x for x in old["model"]["govern"]["rules"]]
    old["savedAt"] = "2026-11-30T09:00:00Z"
    go("?edit")
    page.get_by_role("button", name="File", exact=True).click()
    with page.expect_file_chooser() as chooser:
        page.get_by_role("menuitem", name="Compare with another version").click()
    chooser.value.set_files({"name": "Everyone Accounted For, November.nusabi.json", "mimeType": "application/json", "buffer": json.dumps(old).encode()})
    page.wait_for_timeout(3500)
    save(page.screenshot(), "nusabi-compare.webp", 1200)
    go("#turnover")
    page.get_by_role("button", name="Download", exact=True).click()
    page.wait_for_timeout(500)
    save(page.screenshot(), "nusabi-menu.webp", 1200)
    with page.expect_download(timeout=120_000) as got:
        page.get_by_role("menuitem", name="PowerPoint, this page").click()
    with tempfile.TemporaryDirectory() as d:
        got.value.save_as(f"{d}/page.pptx")
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", d, f"{d}/page.pptx"], check=True, capture_output=True)
        subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "3", "-l", "3", f"{d}/page.pdf", f"{d}/slide"], check=True)
        save(next(Path(d).glob("slide*.png")).read_bytes(), "nusabi-slide.webp", 1200)
    page.close()


def team(browser, base: str) -> None:
    """NusaBI for a team. This step needs the server of NusaBI with the tables of this site, see nusabi/team.py, and a mailbox for tests:
    docker run -d -p 127.0.0.1:1025:1025 -p 127.0.0.1:8025:8025 axllent/mailpit"""

    def open_as(name: str | None):
        page = browser.new_context(viewport={"width": 1200, "height": 750}, device_scale_factor=1.5, base_url="http://localhost:8080", timezone_id="Asia/Jakarta").new_page()
        page.goto("/")
        page.get_by_label("Name", exact=True).wait_for()
        if name:
            page.get_by_label("Name", exact=True).fill(name)
            page.get_by_label("Password", exact=True).fill(f"try-{name}-{name}")
            page.get_by_role("button", name="Sign in", exact=True).click()
            page.get_by_test_id("team-reports").wait_for()
        page.wait_for_timeout(700)
        return page

    save(open_as(None).screenshot(), "team-gate.webp", 1200)
    page = open_as("data")
    save(page.screenshot(), "team-home.webp", 1200)
    page.get_by_role("button", name="Updates").click()
    page.get_by_test_id("team-runs").wait_for()
    page.wait_for_timeout(400)
    save(page.screenshot(), "team-updates.webp", 1200)
    page.goto("/?new")
    page.get_by_test_id("empty-database").click()
    page.get_by_test_id("db-tables").get_by_role("button", name="leaving").click()
    page.get_by_test_id("db-preview").wait_for()
    page.wait_for_timeout(2500)
    save(page.screenshot(), "team-database.webp", 1200)
    lead = open_as("justice")
    lead.get_by_role("button", name="Email").click()
    lead.get_by_test_id("mail-form").locator("select").first.select_option(label="Summary")
    lead.get_by_test_id("mail-now").click()
    lead.get_by_text("An example was sent").wait_for()
    lead.goto("/")
    lead.get_by_role("link", name="Everyone Accounted For").click()
    lead.wait_for_timeout(5000)
    lead.add_style_tag(content=".reader-invite { display: none !important }")
    save(lead.screenshot(), "team-lead.webp", 1200)
    lead.goto("http://localhost:8025/view/latest.html")
    lead.set_viewport_size({"width": 760, "height": 475})
    lead.wait_for_timeout(500)
    save(lead.screenshot(), "team-mail.webp", 1140)
    # The choice to follow the database, in the dialog that publishes a report.
    page.goto("/?report=people&edit")
    page.get_by_role("button", name="File", exact=True).click(timeout=60_000)
    page.get_by_role("menuitem", name="Publish on the server").click()
    page.get_by_test_id("publish-live").check()
    page.get_by_role("combobox", name="Follow the source").select_option("1")
    page.wait_for_timeout(9000)
    save(page.screenshot(), "team-live.webp", 1200)
    # Two people talk about one number beside its chart. What an earlier run wrote is removed first.
    page.goto("/?report=people#adds")
    page.evaluate(
        "fetch('/api/reports/people/comments').then((r) => r.json()).then((all) => Promise.all(all.map((c) => fetch(`/api/reports/people/comments/${c.id}`, { method: 'DELETE' }))))"
    )

    def write(who, text: str) -> None:
        who.goto("/?report=people#adds")
        who.locator('[data-visual-id="d_walk"][data-status="ready"]').wait_for(timeout=60_000)
        who.get_by_test_id("comments-open").click()
        panel = who.get_by_test_id("comments")
        panel.get_by_label("About").select_option(label=who.locator('[data-visual-id="d_walk"]').get_attribute("aria-label"))
        panel.get_by_label("Your comment").fill(text)
        panel.get_by_label("Show it to everybody who reads this report").check()
        panel.get_by_role("button", name="Save comment").click()
        panel.locator("li p").filter(has_text=text).wait_for()

    director = open_as("director")
    write(director, "Did all these people really leave in September?")
    write(page, "No. 6,517 were only missing in the file and came back in October. For 12,535 no leaving record has arrived yet.")
    director.get_by_test_id("comments").get_by_text("No. 6,517 were").wait_for(timeout=40_000)
    director.add_style_tag(content=".reader-invite { display: none !important }")
    director.locator('[data-visual-id="d_walk"]').evaluate("(e) => e.scrollIntoView({ block: 'start' })")
    director.get_by_test_id("comments").evaluate("(e) => { e.scrollTop = 0 }")
    director.wait_for_timeout(1200)
    save(director.screenshot(), "team-talk.webp", 1200)
    # The list of people comes last, when somebody has signed in.
    page.goto("/?people")
    page.get_by_test_id("team-people").wait_for()
    page.wait_for_timeout(400)
    save(page.screenshot(), "team-people.webp", 1200)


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


def phone(browser, base: str) -> None:
    """Three screens of the dashboard on a phone, side by side, and a square that opens the dashboard on the reader's own phone."""
    page = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True).new_page()
    page.goto(f"{base}/report#adds")
    page.locator('[data-visual-id="d_walk"][data-status="ready"]').wait_for(timeout=60_000)
    page.wait_for_timeout(3000)

    def top(id_):
        page.locator(f'[data-visual-id="{id_}"]').evaluate(
            "(e) => { const m = document.getElementById('main'); m.scrollTop += e.getBoundingClientRect().top - m.getBoundingClientRect().top - 70; }"
        )
        page.wait_for_timeout(1200)

    shots = []
    page.add_style_tag(content=".reader-invite { display: none !important }")
    top("d_walk")
    shots.append(page.screenshot())
    row = page.locator('[data-visual-id="d_walk"] svg text').get_by_text("Gone without a leaving record", exact=True).first.bounding_box()
    page.touchscreen.tap(200, row["y"] + row["height"] / 2)
    page.wait_for_timeout(2500)
    shots.append(page.screenshot())
    page.get_by_role("button", name="Clear selection").first.click()
    page.wait_for_timeout(1500)
    top("d_flow")
    shots.append(page.screenshot())
    page.close()
    screens = [Image.open(io.BytesIO(x)).convert("RGB") for x in shots]
    (w, h), gap, edge = screens[0].size, 60, 4
    whole = Image.new("RGB", (3 * w + 2 * gap + 2 * edge, h + 2 * edge), "#ffd0ae")
    draw, round_ = ImageDraw.Draw(whole), Image.new("L", (w, h), 0)
    ImageDraw.Draw(round_).rounded_rectangle((0, 0, w - 1, h - 1), 52, fill=255)
    for i, im in enumerate(screens):
        x = edge + i * (w + gap)
        draw.rounded_rectangle((x - edge, 0, x + w + edge - 1, h + 2 * edge - 1), 56, fill="#2b1840")
        whole.paste(im, (x, edge), round_)
    out = io.BytesIO()
    whole.save(out, "PNG")
    save(out.getvalue(), "nusabi-phone.webp", 1600)
    import segno

    segno.make(f"{URL}/report", error="m").save(OUT / "open-on-phone.svg", dark="#2b1840", light="#ffffff", border=3, xmldecl=False, svgns=True, scale=4)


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
        wanted = sys.argv[2:]
        for step in (card, dashboard, screens, phone, site, team):
            if step.__name__ in wanted or (not wanted and step is not team):
                step(browser, base)
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8123")
