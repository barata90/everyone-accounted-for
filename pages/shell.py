"""The frame of every page. No framework: Python writes the text, small modules add what moves."""

import json
from html import escape as esc

from people.paths import DATA, SITE

from .space import reserve

NAME, URL = "Everyone Accounted For", "https://everyone-accounted-for.vercel.app"
REPO = "https://github.com/barata90/everyone-accounted-for"
MENU = [
    ("Start", "/"),
    ("Headcount check", "/check"),
    ("Dashboard", "/report"),
    ("Build a report", "/build"),
    ("Question desk", "/desk"),
    ("Privacy", "/privacy"),
    ("Training", "/training"),
    ("Skills", "/skills"),
]
MORE = [
    ("Tests before release", "/tests"),
    ("Faster and simpler", "/better"),
    ("Dates for every country", "/calendar"),
    ("Workday, Power Platform, Salesforce", "/systems"),
    ("My first 90 days", "/plan"),
    ("NusaBI, my own Power BI", "/nusabi"),
    ("Downloads", "/downloads"),
    ("Method and limits", "/method"),
]
BADGE = '<svg viewBox="0 0 24 30" aria-hidden="true"><rect x="1" y="1" width="22" height="28" rx="4.5" fill="#fff" stroke="#2b1840" stroke-width="2"/><path d="M1 6a5 5 0 0 1 5-5h12a5 5 0 0 1 5 5v4H1z" fill="#dd1b51" stroke="#2b1840" stroke-width="2"/><path d="M7 20l3.6 3.6L17.4 16" fill="none" stroke="#2b1840" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def load(name):
    return json.loads((DATA / f"{name}.json").read_text())


def code(path, label=None):
    return f'<a href="{REPO}/blob/main/{path}">{esc(label or path)}</a>'


def folder(path, label=None):
    return f'<a href="{REPO}/tree/main/{path}">{esc(label or path)}</a>'


def n(v):
    return f"{v:,.0f}"


def pct(v, digits=0):
    return f"{v:.{digits}%}"


def table(head, rows, *, cls="folds", caption="", right=()):
    side = lambda i: ' class="r"' if i in right else ""  # noqa: E731
    top = "".join(f"<th scope=col{side(i)}>{h}</th>" for i, h in enumerate(head))
    label = lambda i: f' data-h="{esc(str(head[i]))}"' if i and head[i] else ""  # noqa: E731
    body = "".join("<tr>" + "".join(f"<td{side(i)}{label(i)}>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in rows)
    title = f"<caption>{caption}</caption>" if caption else ""
    return f'<div class="scroll"{"" if "folds" in cls else " tabindex=0"}><table class="{cls}">{title}<thead><tr>{top}</tr></thead><tbody>{body}</tbody></table></div>'


def pic(name, alt, lazy=True):
    from PIL import Image

    w, h = Image.open(SITE / "img" / name).size
    return f'<img class="shot" src="/img/{name}" width="{w}" height="{h}"{" loading=lazy" if lazy else ""} alt="{esc(alt)}">'


def answer(id_, kind, title, body, live=True):
    return f'<div class="answer {kind}" id="{id_}"{" aria-live=polite" if live else ""}><h2>{title}</h2>{body}</div>'


HAND = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.6 12.6V4.4a1.7 1.7 0 0 1 3.4 0v5.4a1.6 1.6 0 0 1 3.1.4 1.6 1.6 0 0 1 3 .7 1.5 1.5 0 0 1 2.9.6v3.7a7 7 0 0 1-7 7h-1a7 7 0 0 1-5.5-2.7L3.6 14.7a1.7 1.7 0 0 1 2.5-2.2z" fill="#fff" stroke="#2b1840" stroke-width="1.8" stroke-linejoin="round"/></svg>'


def hint(act, then="The explanation changes at once.", tries=()):
    """A sign beside every chart and list that answers a click. `tries` are three good places: the first gets a ring, and Show me how clicks all of them."""
    demo = '<button type="button" class="btn small demo">Show me how</button>' if len(tries) > 1 else ""
    where = f' data-tries="{esc("|".join(tries))}"' if tries else ""
    return f'<div class="hint"{where}>{HAND}<p><b>{act}</b> {then}</p>{demo}</div>'


def page(file, title, description, body, current="", scripts=(), peach=False, style=""):
    link = lambda name, href: f'<li><a href="{href}"{" aria-current=page" if href == current else ""}>{name}</a></li>'  # noqa: E731
    url = URL + ("" if file == "index" else f"/{file}")
    modules = "".join(f'<script type="module" src="/js/{s}.js"></script>' for s in scripts)
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="theme-color" content="{"#ffd0ae" if peach else "#ffffff"}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:image" content="{URL}/img/card.png"><meta property="og:url" content="{url}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<script src="/arrive.js"></script>
<link rel="preload" href="/fonts/mona.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/style.css">{f"<style>{style}</style>" if style else ""}{modules}<script type="module" src="/js/menu.js"></script>
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<header class="top{" on-peach" if peach else ""}"><div class="wrap"><a class="brand" href="/">{BADGE}{NAME}</a><button class="btn small menu" type="button" aria-expanded="false">Menu</button><nav aria-label="Main pages"><ul>{"".join(link(*m) for m in MENU)}</ul></nav></div></header>
<main id="main">
{body}
</main>
<footer class="foot"><div class="wrap">
<div><p><b>Amrin Barata</b></p><p>Statistician with more than ten years in official statistics, now a master's student in artificial intelligence.</p><p style="margin-top:12px"><a href="{REPO}">All code on GitHub</a></p></div>
<nav aria-label="Main pages again"><ul>{"".join(f'<li><a href="{h}">{t}</a></li>' for t, h in MENU)}</ul></nav>
<nav aria-label="More pages"><ul>{"".join(f'<li><a href="{h}">{t}</a></li>' for t, h in MORE)}</ul></nav>
<p class="fine">The people are real, and nobody is named. Data: <a href="https://data.opm.gov">Federal Workforce Data</a>, U.S. Office of Personnel Management, public domain; <a href="https://doi.org/10.24432/C57S4H">Incident management process log</a>, UCI Machine Learning Repository, CC BY 4.0; <a href="https://www.bls.gov/jlt/">Job Openings and Labor Turnover Survey</a>, U.S. Bureau of Labor Statistics. This is an independent study. None of these publishers has reviewed it.</p>
</div></footer>
</body>
</html>
"""
    (SITE / f"{file}.html").write_text(reserve(file, html))
