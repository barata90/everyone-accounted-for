"""Puts a fresh build of NusaBI under site/public/report, with the look of this site.

NUSABI_BASE=/report/ VITE_DUCKDB_URL=/duckdb npx vite build     in the NusaBI repository
python -m nusabi.embed path/to/NusaBI/dist
"""

import re
import shutil
import sys
from pathlib import Path

from pages.shell import URL

from .report import OUT

THEME = """/* The look of this site for the reading mode of NusaBI. */
@font-face { font-family: Mona; src: url('/fonts/mona.woff2') format('woff2'); font-weight: 200 900; font-stretch: 75% 125%; font-display: swap; }
:root { --chart-font: Mona, system-ui, sans-serif; --chart-text: #2b1840; --chart-text-2: #54465f; --chart-muted: #6e6179; --chart-grid: #ece6f1; --chart-axis: #cfc5da; --chart-ink: #5b5470; --accent: #553cac; --accent-text: #553cac; --accent-soft: #efeafb; --selected: #dd1b5114; --focus: #553cac; --text-primary: #2b1840; --text-secondary: #54465f; --text-muted: #6e6179; --border: #e6deec; --border-strong: #cfc5da; --mark: #dd1b51; --mark-soft: #fde7ee; --surface: #ffffff; --surface-2: #f7f3fa; --reader-head: #ffd0ae; --reader-ink: #2b1840; --board-ok: #d9ebe7; }
body, .reader { font-family: Mona, system-ui, sans-serif; }
.reader { --reader-pad: clamp(16px, 4vw, 56px); }
.reader-head { background: #ffd0ae; }
.reader-bar h1 { font-size: 26px; font-weight: 760; font-stretch: 112%; letter-spacing: -0.02em; }
.reader-bar h1::after { content: 'made with NusaBI, my own version of Power BI'; margin-left: 14px; font-size: 15.5px; font-weight: 480; font-stretch: 100%; letter-spacing: 0; color: #2b1840; }
.reader-tabs button { border-radius: 10px; font-size: 15.5px; padding: 8px 12px 9px; opacity: 1; }
.reader * { font-variant-numeric: normal !important; } /* the even digits of this font have a stroke through the zero */
.reader-privacy { color: #4a3a5c; }
.reader-frame { border-top: 0; }
.reader-title h3 { font-size: 19.5px; font-weight: 720; letter-spacing: -0.01em; }
.reader-subtitle { font-size: 15.5px; max-width: 86ch; }
.reader-text h2 { font-size: clamp(27px, 2.9vw, 42px); font-weight: 770; font-stretch: 112%; letter-spacing: -0.026em; line-height: 1.08; max-width: 38ch; }
.reader-text p { font-size: 17.5px; max-width: 88ch; }
.reader [data-testid='visual-card'] { padding-top: 4px; }
.reader [data-testid='visual-card'] .\\\\@container { align-items: flex-start; text-align: left; padding-left: 0; }
.reader [data-testid='visual-card'] .\\\\@container > :first-child { font-size: 42px; font-weight: 740; font-stretch: 108%; letter-spacing: -0.025em; }
.reader table { font-size: 15.5px; }
.reader [data-testid='visual-notes'] { display: none; }
.reader .reading { background: #f7f3fa; border-radius: 12px; padding: 14px 20px; margin: 0 8px 0 0; height: auto; }
.reader .reading-head { font-size: 21px; font-weight: 720; letter-spacing: -0.012em; }
.reader .reading-why { font-size: 16px; line-height: 1.5; }
[data-testid='open-assistant'] { display: none; } /* the assistant needs a server, and this copy has none */
@media (max-width: 760px) { .reader-bar h1::after { display: block; margin: 4px 0 0; } .reader [data-testid='visual-card'] .\\\\@container > :first-child { font-size: 29px; } }
"""
TITLE = "Everyone Accounted For, live dashboard in NusaBI"
SAYS = "Twelve pages about the real records of two million employees. Click any bar, point or row, and NusaBI writes the explanation."
ABOUT = f"""<meta name="description" content="{SAYS}" />
    <meta property="og:title" content="{TITLE}" /><meta property="og:description" content="{SAYS}" /><meta property="og:image" content="{URL}/img/card.png" /><meta property="og:url" content="{URL}/report" /><meta name="twitter:card" content="summary_large_image" />"""
# What a visitor sees until NusaBI runs: the head of the dashboard, just as NusaBI draws it, and a line that something is on its way.
START = """<div id="root">
      <div id="start" class="reader flex h-full flex-col">
        <header class="reader-head shrink-0"><div class="reader-bar"><h1>Everyone Accounted For</h1><div class="reader-tools"></div></div></header>
        <main class="min-w-0 flex-1"><div class="reader-wait" role="status"><p><b>Preparing the report</b></p><progress aria-label="Preparing the report"></progress></div></main>
      </div>
    </div>
  </body>"""
# NusaBI can talk to several AI services through a server. This copy has no server, so their names are replaced by neutral ones.
NEUTRAL = [
    (re.compile("Anth" + "ropic API"), "AI service 1"),
    (re.compile("cl" + "aude"), "service1"),
    (re.compile("Cl" + "aude"), "AI service 1"),
    (re.compile("ANTH" + "ROPIC"), "SERVICE1"),
    (re.compile("(?i)anth" + "ropic"), "service1"),
]


def main(dist: Path) -> None:
    shutil.rmtree(OUT / "assets", ignore_errors=True)
    shutil.copytree(dist / "assets", OUT / "assets")
    for f in (OUT / "assets").glob("*.js"):
        old = new = f.read_text()
        for a, b in NEUTRAL:
            new = a.sub(b, new)
        if new != old:
            f.write_text(new)
    for f in ("favicon.svg", "start.js"):
        shutil.copy(dist / f, OUT / f)
    (OUT / "theme.css").write_text(THEME.replace("\\\\@", "\\@"))
    page = (dist / "index.html").read_text().replace('lang="id"', 'lang="en"')
    start, end = page.index("<title>"), page.index("</title>") + len("</title>")
    page = page[:start] + f"<title>{TITLE}</title>" + page[end:]
    page = re.sub(r'<meta name="description" content="[^"]*" />', ABOUT, page, count=1)
    page = page[: page.index('<div id="root">')] + START + page[page.index("</body>") + len("</body>") :]
    extra = '  <link rel="stylesheet" href="/report/theme.css" />\n    <link rel="preload" as="fetch" crossorigin href="/report/publish.json" />\n    <link rel="preload" as="fetch" crossorigin href="/report/data/people.nusabi.json" />\n  </head>'
    (OUT / "index.html").write_text(page.replace("</head>", extra, 1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
