"""Method and limits: where the data comes from, how two million people are followed without names, and what nobody can say from outside."""

import json

from people.paths import ROOT

from .counts import counts, flow_tests
from .shell import code, folder, hint, load, n, page, pct, table


def write():
    q, m, r, k, o = load("quality"), load("months"), load("reasons"), counts(), load("official")
    emptied = lambda found: next(f["n"] for f in found if f["check"] == "emptied")  # noqa: E731
    once, again = emptied(load("checks")["months"]["202610"]), emptied(json.loads((ROOT / "gate" / "202610.json").read_text())["found"])
    months = len(m["months"])
    two = (q["rounds"][0]["n"] + q["rounds"][1]["n"]) / q["followed"]
    order = sorted((v for key, v in r.items() if key != "open"), key=lambda v: v["order"])
    reasons = table(["Reason", "Meaning", "What to do"], [[f"<b>{v['name']}</b>", v["meaning"], v["todo"]] for v in order if v["name"] != "At the end"])
    body = f"""<div class="wrap intro"><h1>How I know, and what I do not know</h1><p class="lead">Every number on this site can be calculated again from public files. This page shows how, how sure it is, and where the knowledge ends.</p></div>
<section class="tight"><div class="wrap"><h2>The data</h2><div style="margin-top:18px">{
        table(
            ["What", "From", "Used for"],
            [
                [
                    f"<b>Every employee of the U.S. government, every month</b>, July 2011 to October 2026, {months} months",
                    '<a href="https://data.opm.gov">U.S. Office of Personnel Management</a>, public domain',
                    "Headcount, moves, pay, age, service, jobs, ratings, retirement",
                ],
                [
                    "<b>Every joining and leaving record</b> of the same months, with all earlier versions of the files",
                    "The same publisher",
                    "The reason for each difference, and the first number that readers saw",
                ],
                [
                    "<b>24,918 requests to a service desk</b> with every step and its time, 2016",
                    '<a href="https://doi.org/10.24432/C57S4H">UCI Machine Learning Repository</a>, CC BY 4.0',
                    "The question desk. HR teams do not publish such data",
                ],
                [
                    "<b>Hires and quits of all employers</b>, and consumer prices",
                    '<a href="https://www.bls.gov/jlt/">U.S. Bureau of Labor Statistics</a>, public domain',
                    "The comparison with others, and pay in today's prices",
                ],
            ],
        )
    }</div></div></section>

<section class="soft" id="follow"><div class="wrap"><h2>Following two million people without a name</h2><p style="margin:10px 0 22px;max-width:78ch">The files have no names and no employee numbers. So I compare facts that rarely change from one month to the next. The first round asks for thirteen equal facts and finds {
        n(q["rounds"][0]["n"])
    } of {n(q["followed"])} people again. Seven more rounds ask for fewer facts and find the others.</p>{
        hint("Click a bar.", "The card explains this round.", ("#rounds [data-i='0']", "#rounds [data-i='2']", "#rounds [data-i='5']"))
    }
<div class="with-answer"><div><div class="chart" id="rounds"></div><p class="note" style="margin-top:10px">People who were found after the first round, from August to September 2026.</p></div><div class="answer in" id="round-said" data-act="Click a bar" aria-live="polite"><h2>&nbsp;</h2></div></div>
<p style="margin-top:22px;max-width:78ch">After two rounds, {pct(two)} are found. {
        pct(q["alone"] / q["people"])
    } of all people are the only ones in their unit with these facts. Where two people share all of them, the count stays right whichever of the two is followed.</p></div></section>

<section><div class="wrap"><h2>One reason for everybody</h2><p style="margin:10px 0 20px;max-width:78ch">The best evidence is tried first. A leaving record of the same month counts more than one of a later month, and a return to the file counts more than an assumption. Everybody gets exactly one reason, so the sum closes to the person.</p>{
        reasons
    }</div></section>

<section class="soft"><div class="wrap two"><div><h2>How it is checked</h2><ul style="margin:14px 0 0 20px;display:grid;gap:9px"><li>For every unit and all {
        months
    } months: start, plus everybody who came, minus everybody who went, gives the end.</li><li>My totals match {o["equal"]} of {
        o["compared"]
    } figures that the publisher shows with the same definition.</li><li>No page and no file shows a group of fewer than ten people. Small numbers go into one common line.</li><li>{
        flow_tests()
    } tests follow the flows, and Microsoft's own library reads the Power BI model with its {k["measures"]} measures.</li><li>A program runs all of this again with every change: {
        code(".github/workflows/checks.yml", "the list of checks")
    }.</li></ul>
<p style="margin-top:16px">Every step is a small program: {folder("people", "from the first download to the last sentence")}. The reasons behind the choices are in {
        code("docs/decisions.md", "Decisions, and why")
    }.</p></div>
<div><h2>What I could not check</h2><ul style="margin:14px 0 0 20px;display:grid;gap:9px"><li>Why one single person is missing. Only the unit knows.</li><li>Whether two records of neighbouring months are really the same person. It is very likely, but without an employee number it stays an assumption.</li><li>Who is missing in the newest month and comes back later. That needs the next file.</li><li>Every last person. When I ran October 2026 again from nothing, the decision was the same, but {
        n(again)
    } people were gone without a record instead of {
        n(once)
    }. Two people with the same facts can be exchanged. The program now sorts equal records, so every new run gives the same result.</li><li>One mistake that my checks did not see: about 1,700 joining and leaving records of the Defense Logistics Agency arrived late in September 2025. The rule looks at whole departments.</li><li>Pay is hidden for many records. The dashboard shows for how many, next to each average.</li><li>The reports for Workday, the flows and the Salesforce package have never run in a paid system. The page <a href="/systems">Workday, Power Platform, Salesforce</a> says what was tested.</li><li>Microsoft's own library reads the Power BI project without an error. I have not opened it in Power BI Desktop, because that program needs Windows.</li><li>The server of NusaBI was tested with real databases, but no company uses it yet. For Snowflake and Databricks I had to use stand-ins, for BigQuery its emulator.</li><li>What I write about Power BI and Tableau comes from their official pages of December 2026. Prices and editions change.</li><li>The desk data comes from an IT desk, not from an HR desk. The habits that cost time should be tested again with your own cases.</li></ul></div></div></section>

<section class="tight"><div class="wrap"><h2>Found a mistake?</h2><p style="margin-top:10px;max-width:78ch">Please tell me. <a href="https://github.com/barata90/everyone-accounted-for/issues">Write a note on GitHub</a>, with the page and the number. I correct it and say on the page what has changed.</p></div></section>"""
    page(
        "method",
        "Method and limits",
        "Where the data comes from, how two million people are followed without names, how it is checked, and what nobody can say from outside.",
        body,
        "/method",
        ["method"],
    )
