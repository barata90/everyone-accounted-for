"""How much room the parts need that a script fills: the height, and the width of a list to choose from. The page keeps this room free from the start, so nothing jumps while it loads.

python -m tests.serve 8123 &
python -m pages.space http://127.0.0.1:8123
python -m pages.build
"""

import json
import re
import shutil
import sys
from pathlib import Path

from people.paths import SITE

STORE = Path(__file__).with_name("space.json")
SCREENS = [(1400, 900), (820, 1100), (390, 844)]  # one for each layout of style.css
EMPTY = re.compile(r'<(\w+)((?: [^<>]*)?\bid="([^"]+)"[^<>]*)></\1>')


def measure(base: str) -> None:
    from playwright.sync_api import sync_playwright

    out: dict[str, dict[str, list[int]]] = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"), args=["--no-sandbox"])
        for file in sorted(SITE.glob("*.html")):
            found = {m[2]: m[0] for m in EMPTY.findall(file.read_text()) if m[0] not in ("datalist", "span", "b", "textarea")}
            ids = list(found)
            if not ids:
                continue
            heights = {i: [] for i in ids}
            for width, height in SCREENS:
                page = browser.new_context(viewport={"width": width, "height": height}).new_page()
                page.goto(f"{base}/{'' if file.stem == 'index' else file.stem}")
                page.wait_for_timeout(9000 if file.stem == "build" else 2500)
                for i, h in page.evaluate(
                    "(ids) => ids.map((i) => { const e = document.getElementById(i); const b = e.getBoundingClientRect(); return [i, Math.round(e.tagName === 'SELECT' ? b.width : b.height)]; })",
                    ids,
                ):
                    heights[i].append(h)
                page.close()
            out[file.stem] = {i: h for i, h in heights.items() if max(h) >= 12}
            print(file.stem, out[file.stem])
        browser.close()
    STORE.write_text(json.dumps(out, indent=1) + "\n")


def reserve(name: str, html: str) -> str:
    room = json.loads(STORE.read_text()).get(name, {}) if STORE.exists() else {}

    def put(m: re.Match) -> str:
        tag, rest, id_ = m.groups()
        if id_ not in room:
            return m[0]
        size = ";".join(f"--{k}:{h}px" for k, h in zip("hms", room[id_], strict=True))
        rest = rest.replace('style="', f'style="{size};', 1) if 'style="' in rest else f'{rest} style="{size}"'
        return f"<{tag}{rest}></{tag}>"

    return EMPTY.sub(put, html)


if __name__ == "__main__":
    measure(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8123")
