"""NusaBI: my own version of Power BI, what it does for people data, and how both tools use the same formulas."""

import json

import pyarrow.parquet as pq

from people.paths import DATA, ROOT, SITE

from .counts import counts
from .nusabi_asked import ADS, COMPARED, PAGES, READ, asked
from .nusabi_team import DOC, START, measured, steps
from .shell import esc, hint, n, page, pic, table

NUSABI, SOURCE = "/report?new", "https://github.com/barata90/NusaBI"
QUESTIONS = [
    {"q": "Why is this number different from last month's?", "pic": "nusabi-walk.webp", "alt": "Every reason as one step between the people at the start and at the end of September 2026", "name": "Headcount walk", "kind": "miss",
     "read": "Read it from top to bottom. The first bar is last month. Every step adds or takes away one group, and the last bar is this month.", "care": "The steps are small next to two million people. So the scale starts just below the smallest number, and a cut in the full bars says so.", "use": "Use it for every number that is compared with the month before."},
    {"q": "Who quits most often?", "pic": "nusabi-why.webp", "alt": "Groups of people who quit more often or less often than everybody else", "name": "What makes the difference", "kind": "out",
     "read": "Every line is a group. The bar shows how many of them quit, and the black mark shows the share of all people.", "care": "Many groups are compared at once, so NusaBI is strict: it only shows a difference that chance can hardly explain.", "use": "Use it before somebody guesses why people leave."},
    {"q": "Where did the people go inside the company?", "pic": "nusabi-flow.webp", "alt": "Lines from the units that people left to the units that they joined", "name": "Moves between units", "kind": "move",
     "read": "Each line is a move from one unit to another. A thicker line means more people.", "care": "All lines share one scale, so two lines can be compared. Moves that do not fit are named with their number, not left out in silence.", "use": "Use it before anybody writes that a unit has high turnover."},
    {"q": "Can we trust the data of this month?", "pic": "nusabi-board.webp", "alt": "Six checks in fourteen months, with a sign for every open point", "name": "Board of checks", "kind": "out",
     "read": "One line for each check, one box for each month. An empty box is fine. A question mark needs a note, and an exclamation mark stops the number.", "care": "Every state is a sign and a colour, so it also works in black and white and for people who do not see all colours.", "use": "Use it as the first page of a meeting about data."},
    {"q": "How old are we, and what will change?", "pic": "nusabi-pyramid.webp", "alt": "People by age group in October 2016 and October 2026", "name": "Two groups by age", "kind": "in",
     "read": "Left is ten years ago, right is today. Compare the bars of one line.", "care": "Groups with fewer than ten people stay hidden. The rule sits in the calculation, so it also holds for tables and exports.", "use": "Use it for workforce planning, and next to the page about retirement."},
    {"q": "I clicked on something. What does it mean?", "pic": "nusabi-click.webp", "alt": "After a click on one reason, a panel explains the number, its share, its rank and the next step", "name": "An explanation after every click", "kind": "miss",
     "read": "A click on any bar, line, box or table row opens an explanation: the number, its share, its place in the order, and what to do next. The other charts then show the same month or department.", "care": "Fixed rules write the sentences from the numbers on the screen. They cannot invent a number, and they make no forecast.", "use": "Use it when readers have nobody next to them who can explain the chart."},
]  # fmt: skip
SHOW = ["people", "best", "turnover", "gap_share", "span", "typical", "real", "can_retire", "shown", "late"]


def facts() -> dict:
    """Numbers for the texts, counted in the published data."""
    report = json.loads((SITE / "report" / "data" / "people.nusabi.json").read_text())
    cases, quits = (pq.read_table(SITE / "bi" / f"{k}.parquet").to_pandas() for k in ("cases", "quits"))
    wait, late, new = cases["Waited for the requester"] == "Yes", cases["In time"] == "Late", quits["Service"] == "Under 1 year"
    share = lambda part: part["Quit people"].sum() / part["People"].sum()  # noqa: E731
    return {
        "rules": len(report["model"]["govern"]["rules"]), "entries": len(report["model"]["govern"]["entries"]), "tables": len(report["model"]["tables"]), "numbers": len(report["model"]["measures"]),
        "rows": sum(x["rows"] for x in report["data"].values()), "empty": int(cases["Hours to solve"].isna().sum()), "pages": len(report["report"]["pages"]),
        "waited": late[wait].mean(), "not_waited": late[~wait].mean(), "first": share(quits[new]), "rest": share(quits[~new]),
    }  # fmt: skip


def write():
    about, k, f = json.loads((ROOT / "nusabi" / "about.json").read_text()), counts(), facts()
    want = sorted(asked(f), key=lambda x: -x["n"])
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
    team = steps(f)
    compared = [{"title": c["need"], "best": c["best"], "why": c["why"], "from": [PAGES[x] for x in c["from"]]} for c in COMPARED]
    (DATA / "nusabi.json").write_text(json.dumps({"ads": ADS, "asked": want, "compared": compared, "questions": QUESTIONS, "formulas": formulas, "team": team}, ensure_ascii=False))
    lines = "".join(
        f'<tr tabindex="0" data-v="{i}" aria-selected="{str(i == 0).lower()}"><td><b>{c["need"]}</b></td>'
        + "".join(
            f'<td data-h="{h}"{" class=best" if c["best"] == "same" or (c["best"] == "nusabi") == (h == "NusaBI") else ""}>{c[x]}</td>'
            for h, x in (("NusaBI", "nusabi"), ("Power BI", "bi"), ("Tableau", "tab"))
        )
        + "</tr>"
        for i, c in enumerate(COMPARED)
    )
    sources = ", ".join(f'<a href="{url}">{esc(label)}</a>' for label, url in PAGES.values())
    ahead, same = (sum(c["best"] == x for c in COMPARED) for x in ("nusabi", "same"))
    walk = "".join(f'<li><button type="button" data-t="{i}" aria-pressed="{str(i == 0).lower()}">{s["step"]}</button></li>' for i, s in enumerate(team))
    buttons = "".join(f'<li><button type="button" data-q="{i}" aria-pressed="{str(i == 0).lower()}">{q["q"]}</button></li>' for i, q in enumerate(QUESTIONS))
    options = "".join(f'<option value="{i}"{" selected" if f["name"] == "Turnover" else ""}>{f["name"]}</option>' for i, f in enumerate(formulas))
    body = f"""<section class="peach" style="padding-top:clamp(36px,5vw,66px)"><div class="wrap"><h1 style="max-width:17ch">NusaBI, my own version of Power BI</h1><p class="lead">I built it alone, from the calculations to the charts, and I am still developing it. It runs in the browser, needs no licence, and your data stays on your computer. For a team there is a small server, with accounts, databases and new data every morning.</p>
<p class="row" style="margin-top:28px"><a class="btn main" href="/report?tour">Let it walk you through a page</a><a class="btn" href="/report">Open the dashboard</a><a class="btn" href="/report?edit">Change it in the editor</a><a class="btn" href="{
        NUSABI
    }">Try NusaBI with your own file</a></p>
<a href="/report" style="display:block;margin-top:40px">{
        pic("report.webp", "The dashboard of this site, made with NusaBI: 30,232 people disappeared from the report in September 2026", lazy=False)
    }</a></div></section>

<section id="asked"><div class="wrap"><h2>What job ads ask for, and what NusaBI does about it</h2><p style="margin:10px 0 22px;max-width:78ch">In December 2026 I read {
        ADS
    } job ads for data work and counted what they ask for. Then I built what was missing. A bar shows how many of the {ADS} ads ask for it.</p>
<div class="with-answer wide"><div>{
        hint(
            "Click a bar.", "The picture and the explanation change.", ("#asked-chart .hit:nth-of-type(3)", "#asked-chart .hit:nth-of-type(8)", "#asked-chart .hit:nth-of-type(12)")
        )
    }<div class="chart" id="asked-chart"></div></div><div class="side"><a id="asked-open" href="{want[0]["go"][1]}"><img class="shot" id="asked-pic" src="/img/{
        want[0]["pic"]
    }" alt="{
        esc(want[0]["alt"])
    }" width="1200" height="750" loading="lazy"></a><div class="answer in" id="asked-said" data-fixed data-act="Click a bar" aria-live="polite" style="margin-top:22px"><h2>&nbsp;</h2></div></div></div></div></section>

<section class="soft" id="compared"><div class="wrap"><h2>Next to Power BI and Tableau</h2><p style="margin:10px 0 22px;max-width:78ch">For {ahead} of these {
        len(COMPARED)
    } needs I would choose NusaBI, and for {len(COMPARED) - ahead - same} a paid tool. In the other {
        {1: "one", 2: "two", 3: "three"}[same]
    }, all are equally good. My choice is in bold. Prices are for one person, in US dollars, from the official pages on {READ}.</p>
<div class="with-answer"><div>{
        hint(
            "Click a line.",
            "The card says why it matters and names the source.",
            ("#compared tbody tr:nth-child(3)", "#compared tbody tr:nth-child(7)", "#compared tbody tr:nth-child(11)"),
        )
    }<div class="scroll"><table class="folds" id="versus"><thead><tr><th scope="col">You need</th><th scope="col">NusaBI</th><th scope="col">Power BI</th><th scope="col">Tableau</th></tr></thead><tbody>{
        lines
    }</tbody></table></div><p class="note" style="margin-top:14px">Sources: {
        sources
    }.</p></div><div class="answer in" id="versus-said" data-fixed data-act="Click a line" aria-live="polite"><h2>&nbsp;</h2></div></div>
<p style="margin-top:28px;max-width:78ch"><b>Where I would use which.</b> NusaBI is the better choice for readers without a licence, for files that must stay on one computer, and for a team that wants the main point in words and can run a small program on its own computer. A company with thousands of readers, rare systems or numbers that change every second should use Power BI or Tableau. Both can work side by side, because NusaBI writes Power BI projects.</p></div></section>

<section id="team"><div class="wrap"><h2>NusaBI for a whole team</h2><p style="margin:10px 0 22px;max-width:78ch">The newest part is a small server. A company runs it on its own computer, so reports, accounts and data never leave the company. The pictures show the dashboard of this site, with a PostgreSQL database behind it.</p>{
        hint(
            "Click a step.",
            "The picture and the explanation change.",
            ("#team-steps li:nth-child(3) button", "#team-steps li:nth-child(5) button", "#team-steps li:nth-child(8) button"),
        )
    }
<ol class="picks" id="team-steps">{walk}</ol><div class="with-answer wide" style="margin-top:24px"><figure><img class="shot" id="team-pic" src="/img/{team[0]["pic"]}" alt="{
        esc(team[0]["alt"])
    }" width="1200" height="750" loading="lazy"></figure><div class="answer in" id="team-said" data-fixed data-act="Click a step" aria-live="polite"><h2>&nbsp;</h2></div></div>
<div class="two" style="margin-top:44px"><div><h3>What I measured</h3><p style="margin:8px 0 14px">On a small computer with two processors.</p>{
        table(["What I did", "Result"], measured(f))
    }</div><div><h3>Start it on your computer</h3><p style="margin:8px 0 14px">You need Docker, which is free for personal use. The example brings a PostgreSQL database, three accounts and a mailbox. Nothing leaves your computer.</p><pre class="wrapped" style="min-height:0">{
        START
    }</pre><p style="margin-top:14px">Then open localhost:8080. <a href="{
        DOC
    }">The guide</a> has the names and passwords, and all settings for an office.</p><h3 style="margin-top:26px">What I have not tried</h3><p style="margin-top:8px">Snowflake and Databricks with a real account, BigQuery outside its emulator, and the daily work of a real company. The other databases were tested for real, and every change is tested again.</p></div></div></div></section>

<section><div class="wrap"><h2>New charts for people data</h2><p style="margin:10px 0 22px;max-width:78ch">I added these for this project, because standard charts did not answer the questions that HR teams ask.</p>{
        hint(
            "Click a question.",
            "The picture changes, and the card says how to read it.",
            ("#questions li:nth-child(2) button", "#questions li:nth-child(4) button", "#questions li:nth-child(6) button"),
        )
    }
<ol class="picks" id="questions">{buttons}</ol><div class="with-answer" style="margin-top:28px"><figure><img class="shot" id="q-pic" src="/img/{QUESTIONS[0]["pic"]}" alt="{
        QUESTIONS[0]["alt"]
    }" width="1200" height="569"></figure><div class="answer miss" id="q-said" data-fixed data-act="Click a question" aria-live="polite"><h2>&nbsp;</h2></div></div></div></section>

<section class="peach" id="phone"><div class="wrap two"><div><h2>The same report on a phone</h2><p style="margin-top:12px">Nobody prepared a second version of the dashboard. On a small screen NusaBI puts everything in one column, and every chart is as high as its names and numbers need.</p><ul style="margin:14px 0 0 20px"><li>Long names get a second line. Columns with long names are drawn as bars.</li><li>A wide table keeps its first column in place, and its edge fades as long as there are more columns on the right.</li><li>A tap brings the explanation to the bottom of the screen. What you tapped stays visible above it.</li><li>Once the first page has appeared, all twelve pages and every chart keep answering, even when the connection is gone.</li></ul>
<div class="scan"><img src="/img/open-on-phone.svg" alt="A square that the camera of a phone can read. It opens the dashboard." width="132" height="132" loading="lazy"><p><b>Try it on your phone.</b><br>Point the camera at this square, and the dashboard opens.</p></div></div><a href="/report">{
        pic("nusabi-phone.webp", "Three screens of the dashboard on a phone: every reason of the month, the explanation after a tap, and the moves between units").replace(
            'class="shot"', 'class="screens"'
        )
    }</a></div></section>

<section class="soft" id="formulas"><div class="wrap"><h2>One formula, two tools</h2><p style="margin:10px 0 22px;max-width:78ch">The dashboard exists twice: in NusaBI and as a Power BI project. Both are written from the same {
        k["tables"]
    } tables and the same formulas, so a change reaches both. {k["pages"]} of the {f["pages"]} pages exist in both tools. The other {
        f["pages"] - k["pages"]
    } use charts that Power BI does not have. NusaBI understands {about["functions"]} functions of the formula language that Power BI uses.</p>
<label class="field" style="max-width:420px">Number<select id="m-pick">{options}</select></label><p id="m-why" class="said" aria-live="polite" style="margin-top:20px"></p>
<div class="two" style="margin-top:18px"><div><h3>In NusaBI</h3><pre class="wrapped" id="m-nusabi"></pre></div><div><h3>In Power BI</h3><pre class="wrapped" id="m-bi"></pre></div></div>
<p style="margin-top:18px"><a href="/files/power-bi-project.zip">Download the Power BI project</a>. It is made for Power BI Desktop and reads its data from this site. Microsoft's own library reads the model without an error.</p></div></section>

<section><div class="wrap two"><div><h2>How it is made</h2><p style="margin-top:12px">TypeScript and React for the screens. My own translator turns each formula into database language, and DuckDB calculates it inside the browser.</p><p style="margin-top:12px">Today it has {
        about["visuals"]
    } kinds of charts, tables and filters, a step-by-step editor for cleaning data, and an interface in Indonesian and English. {
        n(about["tests"])
    } automatic tests compare its results with numbers that were calculated in another way, and {
        about["browser"]
    } more tests use it in a real browser, as a person would.</p><p style="margin-top:12px">NusaBI also has an assistant that builds charts from a sentence. It needs a key for an AI service, so this site runs without it. All explanations here come from fixed rules.</p><p style="margin-top:12px"><a href="{
        SOURCE
    }">The code of NusaBI on GitHub</a>.</p></div>
<div><h2>Still in development</h2><p style="margin-top:12px">I use NusaBI in every project, and every project adds something. This one added {
        about["added"]
    } kinds of charts, the explanation after every click, the walk through a page, the rules for data, the SQL screen, the files for PowerPoint, Excel, Power BI and dbt, and the server for a team.</p><p style="margin-top:12px">Next on my list:</p><ul style="margin:8px 0 0 20px"><li>Charts that ask the database at every click</li><li>One server that shares its work with others</li><li>Snowflake and Databricks with a real account</li></ul></div></div></section>"""
    style = """.picks{list-style:none;display:flex;flex-wrap:wrap;gap:8px}.picks button{padding:9px 14px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;font-weight:560;font-size:16px;text-align:left;cursor:pointer}.picks button:hover{border-color:var(--ink)}.picks [aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:#fff}
pre.wrapped{margin-top:10px;white-space:pre-wrap;overflow-wrap:anywhere;background:#fff;border:1.5px solid var(--line-2);min-height:120px}pre.wrapped mark{background:var(--move-soft);color:inherit;border-radius:3px}
.go{display:flex;flex-wrap:wrap;gap:9px;margin-top:14px}.with-answer.wide{grid-template-columns:minmax(0,1fr) minmax(0,1.25fr)}#asked-open{display:block}#asked-pic{aspect-ratio:1200/750;object-fit:contain;object-position:top;background:#fff}
.screens{display:block;width:100%;height:auto}@media (min-width:1081px){#phone .two{grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);align-items:center}}
.scan{display:grid;grid-template-columns:132px minmax(0,1fr);gap:18px;align-items:center;margin-top:26px}.scan img{border-radius:8px}@media (max-width:760px){.scan{display:none}}
#team-pic{aspect-ratio:1200/750;object-fit:contain;object-position:top;background:#fff}#team .with-answer.wide{grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)}
#versus td{width:25%}#versus .best{font-weight:620}#versus .best::before{content:'';display:inline-block;width:9px;height:9px;margin-right:8px;border-radius:50%;background:var(--in)}
@media(min-width:641px){#team td:last-child{width:40%}}@media(max-width:1080px){.with-answer.wide,#team .with-answer.wide{grid-template-columns:minmax(0,1fr)}}@media(max-width:640px){#versus td{width:100%}#versus .best::before{content:attr(data-h) ': ';width:auto;height:auto;margin:0;background:none;color:var(--ink-3);font-weight:400;display:inline}}"""
    page(
        "nusabi",
        "NusaBI, my own version of Power BI",
        "A business intelligence tool that I built alone and still develop. It runs in the browser or on the server of a team, and the dashboard of this site is made with it.",
        body,
        "/nusabi",
        ["nusabi"],
        peach=True,
        style=style,
    )
