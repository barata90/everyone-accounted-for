"""Workday, Power Platform, Salesforce and Excel: what was built, how it was tested, and a form that shows each step."""

import json
import sys

import yaml

from people.paths import DATA, ROOT, SITE

from .counts import counts, flow_tests, word
from .shell import code, folder, hint, load, n, page, table

sys.path.insert(0, str(ROOT / "power-platform" / "simulator"))
sys.path.insert(0, str(ROOT))

WHY = {
    "Matrix": "A matrix counts one thing in two directions at once, such as units down and worker types across. A list would need a pivot table afterwards, and every copy of it would look a little different.",
    "Trending": "The question compares months. A trending report reads the saved picture of every month, so last month does not change when somebody corrects a record today.",
    "Advanced": "The report shows one line for each person or position, with fields from related objects. A simple report cannot reach those fields.",
    "Composite": "The pack puts several reports on one page. A composite report reads them all with the same month and the same unit, so the parts cannot disagree.",
}
# what each step of the flows means, for people who have never opened Power Automate
STEP = {
    "Reporting_day": "Look at the calendar: is today a reporting day?", "Read_the_checks": "Ask Power BI what the six checks say", "Newest_month": "Take the newest month",
    "Ask_the_lead": "Ask the reporting lead: can the number go out?", "Ask_the_deputy": "No answer after one day: ask the deputy", "Send_to_the_readers": "Send the number to the readers",
    "Send_to_the_readers_2": "Send the number to the readers", "Write_down_who_decided": "Write down who said yes", "Write_down_who_decided_2": "Write down who said yes", "Write_down_the_reason": "Write down why it did not go out",
    "Write_down_the_reason_2": "Write down why it did not go out", "Tell_the_desk": "Tell the team", "Tell_the_desk_2": "Tell the team", "Units_to_ask": "Find the units with the largest open part",
    "Ask_the_unit": "Send each unit its question", "Keep_the_question": "Keep the question in a list", "Tell_the_readers_it_is_late": "Tell the readers that the number comes later", "Try_again_tomorrow": "Plan a new attempt for tomorrow",
}  # fmt: skip
HUMAN = {"Ask_the_lead", "Ask_the_deputy"}


def paths() -> dict:
    """Every way through the release flow, taken from a real run of the flow file, not written by hand."""
    from tests.test_flows import release

    out = {}
    for decision in ("Publish", "Publish with a note", "Hold"):
        for lead in ("Approve", "Reject", None):
            for deputy in ("Approve", "Reject", None):
                office, run = release(month={"[Decision]": decision}, answers=(lead, deputy))
                done = [r["name"] for r in run.results.values() if r["status"] in ("Succeeded", "TimedOut") and r["name"] in STEP]
                mails = [
                    {"to": m["emailMessage/To"].split("@")[0].replace(".", " ").capitalize(), "subject": m["emailMessage/Subject"], "body": m["emailMessage/Body"]}
                    for m in office.mails
                ]
                key = f"{decision}|{lead or 'silent'}|{deputy or 'silent'}"
                out[key] = {
                    "steps": [{"t": STEP[x], "human": x in HUMAN, "silent": run.results[x]["status"] == "TimedOut"} for x in dict.fromkeys(done)],
                    "mails": mails[:2] + mails[-1:] if len(mails) > 3 else mails,
                    "sent": any("comes later" not in m["subject"] and m["to"].startswith("People report") for m in mails),
                }
    return out


def cases() -> list:
    """Requests and what the flow does with them. The form on the page must give the same answers (tests/js/request.test.mjs)."""
    from tests.test_flows import FACTS, KNOWS, request

    out = []
    for name, changed, more in (
        ("complete", {}, {}), ("two facts missing", {"Decision": "", "NeededBy": None}, {}), ("tomorrow", {"NeededBy": "2026-11-25"}, {}), ("in three days", {"NeededBy": "2026-11-27"}, {}), ("yesterday", {"NeededBy": "2026-11-20"}, {}),
        ("single people, yes", {"SinglePeople": True}, {}), ("single people, no", {"SinglePeople": True}, {"answers": ("Reject",)}), ("owner away", {}, {"lists": {"Who knows what": [KNOWS[0] | {"AwayUntil": "2026-12-04"}]}}),
        ("holidays", {}, {"lists": {"Holidays": [{"Title": "2026-11-26"}, {"Title": "2026-11-30"}]}}),
    ):  # fmt: skip
        office, _ = request(**changed, **more)
        change = office.changes[0]
        out.append({"name": name, "facts": FACTS | changed, "owner": (more.get("lists", {}).get("Who knows what") or KNOWS)[0], "holidays": [h["Title"] for h in more.get("lists", {}).get("Holidays", [])], "agrees": more.get("answers", ("Approve",))[0] == "Approve",
                    "status": change["item/Status/Value"], "due": change.get("item/Due"), "to": change.get("item/Owner")})  # fmt: skip
    return out


def feed() -> None:
    """The same shape as a Workday report that is opened as a web service: a list called Report_Entry."""
    ym = load("months")["months"][-1]
    units, month = load("units"), json.loads((DATA / "unit" / f"{ym}.json").read_text())
    at = {c: i for i, c in enumerate(units["cols"])}
    text = lambda v: "" if v is None else str(abs(v))  # noqa: E731
    rows = [{"Organization_Reference_ID": r[0], "Unit": units["names"][r[0]][0], "Month": f"{ym[:4]}-{ym[4:]}", "Headcount": text(r[at["close"]]), "Joined": text(r[at["joined"]]), "Left": text(r[at["left"]] + r[at["last_day"]]),
             "Moved_In": text(r[at["moved_in"]]), "Moved_Out": text(r[at["moved_out"]])} for r in month["rows"] if not r[0].endswith("~~")]  # fmt: skip
    (SITE / "feed.json").write_text(json.dumps({"Report_Entry": rows}, ensure_ascii=False, separators=(",", ":")))
    return len(rows)


def write():
    book = lambda name: yaml.safe_load((ROOT / "workday" / f"{name}.yml").read_text())  # noqa: E731
    reports, fields, boards = book("reports"), book("calculated-fields")["fields"], book("boards")
    lists = yaml.safe_load((ROOT / "power-platform" / "lists.yml").read_text())["lists"]
    knows = [
        ["Headcount", "Ben", "Chitra", 0],
        ["Joiners and leavers", "Ben", "Aisha", 0],
        ["Pay", "Aisha", "Ben", 1],
        ["Learning", "Dewi", "Chitra", 0],
        ["Talent", "Chitra", "Dewi", 0],
        ["Hiring", "Dewi", "Ben", 0],
        ["Data correction", "Ben", "Dewi", 0],
        ["Something else", "Aisha", "Dewi", 1],
    ]
    free = next(c for c in load("calendar")["cities"] if c["city"] == "Kuala Lumpur")["free"]
    lines = feed()
    (DATA / "systems.json").write_text(json.dumps({
        "reports": reports["reports"], "why": WHY, "notes": [reports["security_note"], reports["small_groups"]], "fields": fields, "boards": boards, "paths": paths(), "cases": cases(), "knows": knows,
        "holidays": [f"2027-{d[:2]}-{d[2:]}" for d in free], "subjects": next(c["choices"] for c in lists[0]["columns"] if c["name"] == "Subject"),
    }, ensure_ascii=False))  # fmt: skip
    names = "".join(f'<li><button type="button" data-r="{i}" aria-pressed="{str(i == 1).lower()}">{r["name"]}</button></li>' for i, r in enumerate(reports["reports"]))
    options = "".join(f'<option value="{i}">{f["name"]}</option>' for i, f in enumerate(fields))
    k, tests = counts(), flow_tests()
    proof = table(["Part", "What it is", "How it was tested", "What is still open"], [
        ["Workday", f"{k['reports']} report designs, {k['fields']} calculated fields, {k['boards']} discovery boards, {k['metrics']} metrics", "The names follow the public guides. The numbers behind the designs are on this site", "Typing them into a real tenant. There is no public one"],
        ["Power Platform", f"{k['flows']} flows, a request form with {k['screens']} screens, {k['lists']} lists", f"{tests} tests follow the flows step by step with invented services. Microsoft's own tool packs them into a solution file, and the form passes Microsoft's published schema", "Importing the file into a real environment"],
        ["Salesforce", f"{k['sf_fields']} fields, {k['sf_rules']} rules, a queue, a list, {k['sf_reports']} reports, a permission set, and code with {k['sf_tests']} tests", "Salesforce's own library reads the package and turns it into a deployment", "Deploying it, and running its tests there"],
        ["Excel", f"{k['books']} workbooks, an Office Script, a Power Query", f"{n(k['formulas'])} formulas calculated without an error, with LibreOffice. The script passes {k['script_tests']} tests, and Microsoft's parser reads the query", "Running the script and the query inside Excel"],
        ["Power BI", f"{k['tables']} tables, {k['measures']} measures and {k['pages']} pages, as a project in text files", "Microsoft's own library reads the model after every change", "Publishing it to a workspace"],
    ])  # fmt: skip
    body = f"""<div class="wrap intro"><h1>The same work in the systems you already use</h1><p class="lead">Report designs for Workday, flows and a form for the Power Platform, a package for Salesforce, and tools for Excel. Try the parts here, or take the files.</p></div>

<section class="tight" id="workday"><div class="wrap"><h2>{
        word(k["reports"]).capitalize()
    } report designs for Workday</h2><p style="margin:10px 0 22px;max-width:78ch">Each design starts with a question from a reader, not with a data source.</p>{
        hint(
            "Click a design.",
            "The card gives the reason for this type of report.",
            ("#reports li:nth-child(2) button", "#reports li:nth-child(4) button", "#reports li:nth-child(6) button"),
        )
    }
<ol class="picks" id="reports">{
        names
    }</ol><div class="with-answer" style="margin-top:26px"><div><h3 id="r-name"></h3><p id="r-question" class="lead" style="margin-top:6px;font-size:20px"></p><dl class="facts" id="r-facts"></dl></div><div class="answer out" id="r-said" data-fixed data-act="Click a design" aria-live="polite"><h2>&nbsp;</h2></div></div>
<div class="two" style="margin-top:44px"><div><h3>{
        word(k["fields"]).capitalize()
    } calculated fields, each with a test</h3><p style="margin:8px 0 14px">A field may be used only after its test came out as written.</p><label class="field">Field<select id="f-pick">{
        options
    }</select></label><div id="f-said" class="paper" style="margin-top:14px" aria-live="polite"></div></div>
<div><h3>{word(k["boards"]).capitalize()} boards and {
        word(k["metrics"])
    } metrics</h3><p style="margin:8px 0 14px">A metric without an action is only a number. Each of these has a target and a next step.</p>{
        table(["Metric", "Good", "If it is not"], [[f"<b>{m['name']}</b>", m["good"], m["act"]] for m in boards["metrics"]])
    }</div></div>
<p style="margin-top:22px"><a href="/files/report-designs.xlsx">All designs as an Excel file</a>, or {
        folder("workday", "as text files")
    }. Power BI reads the last design as a web service: <a href="/feed">this address answers in the same shape</a>, with {n(lines)} units.</p></div></section>

<section class="soft" id="form"><div class="wrap"><h2>A request form that asks everything at once</h2><p style="margin:10px 0 24px;max-width:78ch">Fill in the form and send it. Nothing leaves your browser. On the right you see what the flow does with your request, step by step. The names are invented.</p>
<div class="two"><form id="ask" class="paper form" novalidate><label class="field">What do you want to know?<input name="Title" autocomplete="off" value="Headcount of engineers"></label><label class="field">Which subject fits best?<select name="Subject"></select></label>
<label class="field">Who needs the number?<input name="ForWhom" autocomplete="off" value="Head of engineering"></label><label class="field">Which decision will it support?<input name="Decision" autocomplete="off" placeholder="What will you do differently?"></label>
<label class="field">For which date or month?<input name="AsOf" autocomplete="off" value="End of October 2026"></label><label class="field">For which group of people?<input name="Group" autocomplete="off" value="All permanent engineers"></label><label class="field">By when do you need it?<input name="NeededBy" type="date"></label>
<label class="tick"><input type="checkbox" name="SinglePeople"> I need names or data about single people</label><p class="row" style="margin-top:6px"><button class="btn main" type="submit">Send the request</button><button class="btn" type="button" id="fill">Fill in what is missing</button></p></form>
<div><ol class="flow" id="ask-steps"></ol><div id="ask-mail"></div></div></div></div></section>

<section id="release"><div class="wrap"><h2>No number goes out without a person</h2><p style="margin:10px 0 22px;max-width:78ch">This flow runs on every reporting day. Choose what the checks say and what the people answer. The steps come from a real run of the flow file.</p>
<div class="row" style="gap:14px 26px;align-items:end"><label class="field">The checks say<select id="p-checks"><option>Publish</option><option selected>Publish with a note</option><option value="Hold">Do not publish yet</option></select></label><label class="field" id="w-lead">The reporting lead<select id="p-lead"><option value="Approve">says yes</option><option value="Reject">says no</option><option value="silent" selected>does not answer</option></select></label><label class="field" id="w-deputy">The deputy<select id="p-deputy"><option value="Approve">says yes</option><option value="Reject">says no</option><option value="silent">does not answer</option></select></label></div>
<div class="with-answer" style="margin-top:26px"><div><ol class="flow" id="p-steps"></ol></div><div><div class="answer in" id="p-said" data-act="Change an answer" aria-live="polite"><h2>&nbsp;</h2></div></div></div><div id="p-mail" style="margin-top:22px"></div>
<p style="margin-top:22px">{folder("power-platform", "The flows, the form and the lists")} are in the repository as one solution. {
        code("tests/test_flows.py", f"The {tests} tests")
    } cover the days on which something goes wrong: nobody answers, a service is down, or the file of last month is still missing.</p></div></section>

<section class="soft" id="salesforce"><div class="wrap two"><div><h2>The question desk in Salesforce</h2><p style="margin-top:12px">The same five questions, as fields of a case. A case cannot start while a fact is missing, and the second hand-over needs a reason.</p><p style="margin-top:12px">Every request gets one promised date: the date that was asked for when it is possible, and five working days at the latest. Weekends and holidays do not count.</p><p style="margin-top:12px">{
        folder("salesforce", "The package")
    } and {code("salesforce/apex/ReportRequestsTest.cls", "its tests")} are in the repository.</p></div>
<div>{
        table(
            ["Part", "What it prevents"],
            [
                ["Rule: five facts before work", "Asking back, again and again"],
                ["Rule: a reason for the second hand-over", "Cases that travel from team to team"],
                ["Code: one promised date", "The answer: as soon as possible"],
                ["List: the oldest date first", "New cases that push old ones down"],
                ["Report: subjects with one person", "Work that stops during a holiday"],
                ["Permission set for the desk", "Rights that are given one by one"],
            ],
        )
    }</div></div></section>

<section id="excel"><div class="wrap"><h2>Excel, for everybody without a new system</h2><p style="margin:10px 0 22px;max-width:78ch">Four workbooks that calculate everything with formulas. No macros and no links to other files.</p>{
        table(
            ["File", "What it does"],
            [
                [
                    '<a href="/files/compare-two-lists.xlsx">Compare two lists</a>',
                    "Paste last month and this month. Every difference gets a reason, and the page says whether it adds up",
                ],
                ['<a href="/files/headcount-pack.xlsx">Monthly headcount pack</a>', "Choose a unit and a month. Table, chart and one sentence follow. With the units to ask first"],
                ['<a href="/files/test-script.xlsx">Test script</a>', "21 tests for a new report, and a decision that fills itself in"],
                ['<a href="/files/report-designs.xlsx">Report designs</a>', "The Workday designs, ready to be typed in"],
            ],
        )
    }
<p style="margin-top:18px">The comparison also exists {code("excel/compare-lists.ts", "as an Office Script")}, which a flow can start by itself, and {
        code("excel/compare-lists.pq", "as a Power Query")
    }.</p></div></section>

<section class="soft"><div class="wrap"><h2>What was tested, and what was not</h2><p style="margin:10px 0 20px;max-width:78ch">I had no paid system for this project. This table says what was tested, how, and where the work ends.</p>{
        proof
    }</div></section>"""
    style = """.picks{list-style:none;display:flex;flex-wrap:wrap;gap:8px}.picks button{padding:9px 14px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;font-weight:560;font-size:16px;cursor:pointer}.picks button:hover{border-color:var(--ink)}.picks [aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:#fff}
.facts{margin-top:20px;border-top:2px solid var(--ink)}.facts div{display:grid;grid-template-columns:190px 1fr;gap:4px 22px;padding:11px 0;border-bottom:1px solid var(--line-2)}.facts dt{font-weight:640}.facts span{display:inline-block;margin:0 6px 5px 0;padding:2px 10px;border-radius:7px;background:var(--mist)}
.form{display:grid;gap:15px;background:#fff;padding:26px 28px;border-radius:16px}.form .bad input{border-color:var(--miss);background:var(--miss-soft)}.tick{display:flex;gap:10px;align-items:center;font-weight:560;cursor:pointer}
.flow{list-style:none;display:grid;gap:0}.flow li{position:relative;display:grid;grid-template-columns:30px 1fr;gap:4px 16px;padding:0 0 18px}.flow li::before{content:'';width:22px;height:22px;margin:3px 0 0 3px;border-radius:7px;background:var(--out);grid-row:1/span 2}.flow li:not(:last-child)::after{content:'';position:absolute;left:13px;top:29px;bottom:0;width:2px;background:var(--line-2)}.flow .person::before{background:var(--move);border-radius:50%}.flow .stop::before{background:var(--miss)}.flow .done::before{background:var(--in)}.flow b{font-weight:640}.flow p{grid-column:2;font-size:16px;color:var(--ink-2)}
.mail{background:#fff;border:1.5px solid var(--line-2);border-radius:12px;padding:18px 22px;max-width:74ch}.mail+.mail{margin-top:14px}.mail .head{font-size:15px;color:var(--ink-3);margin-bottom:10px}.mail p{margin-top:8px}.mail ul{margin:8px 0 0 20px}
@media(max-width:640px){.facts div{grid-template-columns:1fr}.form{padding:20px 18px}}"""
    page(
        "systems",
        "Workday, Power Platform, Salesforce and Excel",
        "Report designs, flows, a request form and workbooks for people reports. Try the form and see each step.",
        body,
        "/systems",
        ["systems"],
        style=style,
    )
