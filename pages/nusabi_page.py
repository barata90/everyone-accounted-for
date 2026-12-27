"""NusaBI: my own version of Power BI, what it does for people data, and how both tools use the same formulas."""

import json

from people.paths import DATA, ROOT, SITE

from .counts import counts
from .shell import code, hint, n, page, pic, table

NUSABI, SOURCE = "https://nusabi.vercel.app", "https://github.com/barata90/NusaBI"
QUESTIONS = [
    {"q": "Why is this number different from last month's?", "pic": "nusabi-walk.webp", "alt": "Every reason as one step between the people at the start and at the end of September 2026", "name": "Headcount walk", "kind": "miss",
     "read": "Read it from top to bottom. The first bar is last month. Every step adds or takes away one group, and the last bar is this month.", "care": "The steps are small next to two million people. So the scale starts just below the smallest number, and a cut in the full bars says so.", "use": "Use it for every number that is compared with the month before."},
    {"q": "Where did the people go inside the company?", "pic": "nusabi-flow.webp", "alt": "Lines from the units that people left to the units that they joined", "name": "Moves between units", "kind": "move",
     "read": "Each line is a move from one unit to another. A thicker line means more people.", "care": "All lines share one scale, so two lines can be compared. Moves that do not fit are named with their number, not left out in silence.", "use": "Use it before anybody writes that a unit has high turnover."},
    {"q": "Can we trust the data of this month?", "pic": "nusabi-board.webp", "alt": "Six checks in fourteen months, with a sign for every open point", "name": "Board of checks", "kind": "out",
     "read": "One line for each check, one box for each month. An empty box is fine. A question mark needs a note, and an exclamation mark stops the number.", "care": "Every state is a sign and a colour, so it also works in black and white and for people who do not see all colours.", "use": "Use it as the first page of a meeting about data."},
    {"q": "How old are we, and what will change?", "pic": "nusabi-pyramid.webp", "alt": "People by age group in October 2016 and October 2026", "name": "Two groups by age", "kind": "in",
     "read": "Left is ten years ago, right is today. Compare the bars of one line.", "care": "Groups with fewer than ten people stay hidden. The rule sits in the calculation, so it also holds for tables and exports.", "use": "Use it for workforce planning, and next to the page about retirement."},
    {"q": "I clicked on something. What does it mean?", "pic": "nusabi-click.webp", "alt": "After a click on one reason, a panel explains the number, its share, its rank and the next step", "name": "An explanation after every click", "kind": "miss",
     "read": "A click on any bar, line, box or table row opens an explanation: the number, its share, its place in the order, and what to do next.", "care": "Fixed rules write the sentences from the numbers on the screen. They cannot invent a number, and they make no forecast.", "use": "Use it when readers have nobody next to them who can explain the chart."},
]  # fmt: skip
SHOW = ["people", "best", "turnover", "gap_share", "span", "typical", "real", "can_retire", "shown", "late"]


def write():
    about, k = json.loads((ROOT / "nusabi" / "about.json").read_text()), counts()
    by = {m["id"]: m for m in json.loads((SITE / "report" / "data" / "people.nusabi.json").read_text())["model"]["measures"]}
    formulas = []
    for id_ in SHOW:
        m, rule = by[id_], by[id_].get("smallest")
        formulas.append(
            {
                "name": m["name"],
                "why": m.get("description", ""),
                "nusabi": m["expression"],
                "bi": f"IF([{by[rule['of']]['name']}] >= {rule['min']}, {m['expression']})" if rule else m["expression"],
                "rule": bool(rule),
            }
        )
    (DATA / "nusabi.json").write_text(json.dumps({"questions": QUESTIONS, "formulas": formulas}, ensure_ascii=False))
    buttons = "".join(f'<li><button type="button" data-q="{i}" aria-pressed="{str(i == 0).lower()}">{q["q"]}</button></li>' for i, q in enumerate(QUESTIONS))
    options = "".join(f'<option value="{i}"{" selected" if f["name"] == "Turnover" else ""}>{f["name"]}</option>' for i, f in enumerate(formulas))
    body = f"""<section class="peach" style="padding-top:clamp(36px,5vw,66px)"><div class="wrap"><h1 style="max-width:17ch">NusaBI, my own version of Power BI</h1><p class="lead">I built it alone, from the calculations to the charts, and I am still developing it. It runs in the browser, needs no licence, and your data stays on your computer.</p>
<p class="row" style="margin-top:28px"><a class="btn main" href="/report">Open the dashboard</a><a class="btn" href="/report?edit">Change it in the editor</a><a class="btn" href="{
        NUSABI
    }">Try NusaBI with your own file</a></p>
<a href="/report" style="display:block;margin-top:40px">{
        pic("report.webp", "The dashboard of this site, made with NusaBI: 30,232 people disappeared from the report in September 2026", lazy=False)
    }</a></div></section>

<section><div class="wrap"><h2>New charts for people data</h2><p style="margin:10px 0 22px;max-width:78ch">I added these for this project, because standard charts did not answer the questions that HR teams ask.</p>{
        hint(
            "Click a question.",
            "The picture changes, and the card says how to read it.",
            ("#questions li:nth-child(2) button", "#questions li:nth-child(4) button", "#questions li:nth-child(6) button"),
        )
    }
<ol class="picks" id="questions">{buttons}</ol><div class="with-answer" style="margin-top:28px"><figure><img class="shot" id="q-pic" src="/img/{QUESTIONS[0]["pic"]}" alt="{
        QUESTIONS[0]["alt"]
    }" width="1200" height="569"></figure><div class="answer miss" id="q-said" data-act="Click a question" aria-live="polite"><h2>&nbsp;</h2></div></div></div></section>

<section class="soft" id="formulas"><div class="wrap"><h2>One formula, two tools</h2><p style="margin:10px 0 22px;max-width:78ch">The dashboard exists twice: in NusaBI and as a Power BI project. Both are written from the same {
        k["tables"]
    } tables, the same formulas and the same {k["pages"]} pages, so a change reaches both. NusaBI understands {
        about["functions"]
    } functions of the formula language that Power BI uses.</p>
<label class="field" style="max-width:420px">Number<select id="m-pick">{options}</select></label><p id="m-why" class="said" aria-live="polite" style="margin-top:20px"></p>
<div class="two" style="margin-top:18px"><div><h3>In NusaBI</h3><pre class="wrapped" id="m-nusabi"></pre></div><div><h3>In Power BI</h3><pre class="wrapped" id="m-bi"></pre></div></div>
<p style="margin-top:18px"><a href="/files/power-bi-project.zip">Download the Power BI project</a>. It opens in Power BI Desktop and reads its data from this site.</p></div></section>

<section><div class="wrap"><h2>When I would use which</h2><p style="margin:10px 0 20px;max-width:78ch">NusaBI helps readers who have no licence, and files that must stay on one computer. In a large company it does not replace Power BI.</p>{
        table(
            ["You need", "Power BI", "NusaBI"],
            [
                [
                    "<b>Rights for every reader, inside a company</b>",
                    "Yes, with the accounts that people already have",
                    "No. A published report is open to everybody who has the address",
                ],
                ["<b>New data every morning by itself</b>", "Yes, planned in the service", "Only if another program renews the files, as on this site"],
                ["<b>A report for people without a licence</b>", "Only with a paid capacity, or as a public page", "Yes. One link, any modern browser"],
                ["<b>A sensitive file that must not be uploaded</b>", "Power BI Desktop, on a Windows computer", "Yes. The file never leaves the browser"],
                ["<b>A sentence for every click</b>", "Possible with measures and tooltips, one by one", "Built in, for every chart"],
                ["<b>Help from a company when something breaks</b>", "Yes", "Only me"],
            ],
        )
    }</div></section>

<section class="soft"><div class="wrap two"><div><h2>How it is made</h2><p style="margin-top:12px">TypeScript and React for the screens. My own translator turns each formula into database language, and DuckDB calculates it inside the browser.</p><p style="margin-top:12px">Today it has {
        about["visuals"]
    } kinds of charts, tables and filters, a step-by-step editor for cleaning data, and an interface in Indonesian and English. {
        n(about["tests"])
    } automatic tests compare its results with sums made by hand.</p><p style="margin-top:12px"><a href="{SOURCE}">The code of NusaBI</a>, and {
        code("nusabi/additions.patch", "the additions that this dashboard uses")
    }.</p></div>
<div><h2>Still in development</h2><p style="margin-top:12px">I use it in every project, and every project adds something. This one added four charts, the explanations after a click, and the rule that hides small groups.</p><p style="margin-top:12px">Next on my list:</p><ul style="margin:8px 0 0 20px"><li>Sign-in for readers, so that a report can be shared with some people only</li><li>Reports that open from one link, with the data inside</li><li>Relationships in both directions between tables</li></ul></div></div></section>"""
    style = """.picks{list-style:none;display:flex;flex-wrap:wrap;gap:8px}.picks button{padding:9px 14px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;font-weight:560;font-size:16px;text-align:left;cursor:pointer}.picks button:hover{border-color:var(--ink)}.picks [aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:#fff}
pre.wrapped{margin-top:10px;white-space:pre-wrap;overflow-wrap:anywhere;background:#fff;border:1.5px solid var(--line-2);min-height:120px}pre.wrapped mark{background:var(--move-soft);color:inherit;border-radius:3px}
#q-pic{transition:opacity .18s}"""
    page(
        "nusabi",
        "NusaBI, my own version of Power BI",
        "A business intelligence tool that I built alone and still develop. It runs in the browser, and the dashboard of this site is made with it.",
        body,
        "/nusabi",
        ["nusabi"],
        peach=True,
        style=style,
    )
