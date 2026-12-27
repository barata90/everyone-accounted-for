from .shell import folder, hint, load, n, page, pct


def write():
    s, m, changes, f, o = load("start"), load("months"), load("changes"), load("findings"), load("official")
    i = m["months"].index(s["month"])
    joined, left, opening, closing = m["sent_joined"][i], m["sent_left"][i], m["open"][i], m["close"][i]
    gap = abs(m["gap"][i])
    gone = sum(s["total"][:4])
    june = m["months"].index("202606")
    first = changes["accessions"]
    drops = sorted(1 - r[2] / r[1] for r in first)
    left_by = {ag: dict(rows) for ag, rows in f["left"].items()}
    army, air = ({ym: "fewer than 10" if v is None else v for ym, v in left_by[ag].items()} for ag in ("AR", "AF"))
    big = f["twice"]["units"][0]
    groups = [("left", "Left"), ("last_day", "Left on 31\u00a0August"), ("missing", "Missing here, back in October"), ("gone", "Gone without a record")]
    crowd = "".join(f'<button type="button" data-k="{k}" aria-pressed="false"><b>{n(v)}</b><span>{t}</span></button>' for (k, t), v in zip(groups, s["total"], strict=False))
    finds = [
        (
            f"{n(f['twice']['people'])} people are counted twice in the June 2026 file",
            f"Four units have about twice as many records as in May and in July. The extra records repeat another record in every one of the {f['fields']} fields. The largest is the Defense Commissary Agency with {n(big[1])}. "
            f"In July the numbers are normal again. The published total of {n(m['close'][june])} should be about {n(round(m['close'][june] - f['twice']['people'], -2))}. The release notes do not mention it.",
            "Count every repeated record once, and tell the publisher.",
        ),
        (
            "The leaving records of the Army almost stopped in August 2026",
            f"The files hold {army['202608']}, {army['202609']} and {army['202610']} leaving records for August, September and October. About 1,900 a month is usual. "
            f"For the Air Force the numbers are {air['202608']}, {air['202609']} and {air['202610']}, instead of about 1,300. Any turnover figure for these months is too low.",
            "Leave both departments out of turnover until the records arrive, and say so under the chart.",
        ),
        (
            f"{n(f['tenure']['202610']['invalid'])} people have no valid type of tenure in October 2026",
            f"Two months earlier it was {f['tenure']['202608']['invalid']}. The code list changed in between: code 3, for limited appointments, was retired. In August {n(f['tenure']['202608']['three'])} people had this code. "
            "The people did not change. The list did.",
            "Map the old code to the new list before anybody compares permanent and temporary staff over time.",
        ),
        (
            "The first number of new hires is always too high",
            f"In each of the {len(first)} months that were published again, the number of people who joined went down later, by {pct(drops[0])} to {pct(drops[-1])}. November 2025 started with {n(first[2][1])} and is now {n(first[2][2])}.",
            "Call the first number provisional, and show the latest version next to it.",
        ),
    ]
    found = "".join(
        f'<li><button type="button" data-find aria-expanded="false" aria-controls="find{k}"><b>{t}</b></button><div id="find{k}" hidden><div class="two"><div><p>{why}</p><p class="do">{do}</p></div><div class="mini"><p class="mini-said" aria-live="polite"></p><div class="mini-chart"></div><p class="note" style="margin-top:8px">Click a bar, and the line above the chart explains it.</p></div></div></div></li>'
        for k, (t, why, do) in enumerate(finds)
    )
    inside = [
        ("Headcount check", "/check", "Any month since 2011, any unit: where every person went, and whether the number can go out."),
        ("Dashboard", "/report", "Nine pages for leaders. Every click filters the page and says in words what the number means."),
        ("Build a report", "/build", "Two million records in your browser. Choose the fields, or ask in plain English, and read the explanation."),
        ("Question desk", "/desk", "Which question comes first this morning, tested on 24,918 real cases."),
        ("Privacy", "/privacy", "Why a file without names can still point to one person, and the rule that prevents it."),
        ("Training", "/training", "The six reasons why two headcounts differ, with real months to practise on, and a plan for new colleagues."),
        ("Tests before release", "/tests", "The test script for a new report. It runs here, on this site, while you watch."),
        ("Faster and simpler", "/better", "Where time is lost, what I would change first, and what it brings."),
        ("Dates for every country", "/calendar", "Reporting days that work in Kuala Lumpur, Houston and Oslo at the same time."),
        ("Workday, Power Platform, Salesforce", "/systems", "Report designs, flows, a request form and packages, and how each of them was tested."),
        ("My first 90 days", "/plan", "How the monthly check comes into your team: steps, hours, partners and risks."),
    ]
    rows = "".join(f'<li><a href="{h}"><b>{t}</b><span>{d}</span></a></li>' for t, h, d in inside)
    body = f"""<section class="peach hero"><div class="wrap">
<h1>More people joined than left. The report says headcount fell.</h1>
<div class="hero-two"><p class="lead">This is the September 2026 headcount of a real employer with two million people. Its own records say that {n(joined)} people joined and {n(left)} left. The report still shows {n(opening - closing)} fewer people than the month before. I followed every record to find out why.</p>
<dl class="sum"><div><dt>What the records say</dt><dd>+{n(joined - left)}</dd></div><div><dt>What the report shows</dt><dd>−{n(opening - closing)}</dd></div><div class="apart"><dt>Difference</dt><dd>{n(gap)} people</dd></div></dl></div>
<h2 class="crowd-h">{n(gone)} people disappeared from this report in one month</h2>
<p>Nobody is named in the data. Each badge is a person who was in the August report and is not in the September report. <span class="scale">One badge is one person.</span></p>
<div style="margin-top:16px">{hint("Click a group of badges.", "The card explains who these people are and what to do.", ("#crowd [data-k=gone]", "#crowd [data-k=missing]", "#crowd [data-k=last_day]"))}</div>
<div class="with-answer crowd"><div><div id="crowd"><canvas aria-hidden="true"></canvas>{crowd}</div></div><div class="answer miss" id="said" data-act="Click a group" aria-live="polite"><h2>&nbsp;</h2></div></div>
</div></section>

<section><div class="wrap two">
<div><h2>If you have one minute</h2><p class="lead" style="margin-top:14px">Do not report a fall in headcount for September. Most of it is a file that arrived incomplete, not people who left.</p>
<p style="margin-top:14px">The best estimate is {n(m["best"][i])} people, about the same as in August. The number may go out with a note. The turnover of the Army and the Air Force should wait.</p>
<p class="row" style="margin-top:22px"><a class="btn main" href="/check">See the check for September</a><a class="btn" href="/report">Open the dashboard</a></p></div>
<div><h3>How sure is this?</h3><p style="margin-top:8px">The check closes to the person for every unit in all {len(m["months"])} months since July 2011: start, plus everybody who came, minus everybody who went, gives the end. My totals match {o["equal"]} of {o["compared"]} figures that the publisher shows with the same definition.</p>
<p style="margin-top:12px">What nobody can prove from the outside: why one single person is missing. That answer belongs to the unit, so the last step is always a question to them. The text for that question is written automatically.</p></div>
</div></section>

<section class="soft"><div class="wrap">
<h2>Four things I found in the published data</h2><p class="lead">Checked on 27 December 2026 against the files and the release notes. Click one to read the evidence and what I would do.</p>
<ol class="finds">{found}</ol>
</div></section>

<section><div class="wrap">
<h2>What you can do here</h2><p style="margin:10px 0 22px;max-width:70ch">Everything runs on real data, in your browser. Click any bar, row or point, and the page explains it in words.</p>
<ul class="list">{rows}</ul>
</div></section>

<section class="soft"><div class="wrap two">
<div><h2>The dashboard runs in NusaBI, my own version of Power BI</h2><p style="margin-top:14px">I built NusaBI by myself, and I am still developing it. For this project it learned twelve new kinds of charts, an explanation for every click, a walk through every page, and rules that check the data while you read.</p>
<p style="margin-top:12px">The same tables and formulas also exist as a normal Power BI project, so a team that works with Power BI can use them at once. A team that wants NusaBI itself can run its small server, with accounts, databases and new data every morning.</p>
<p class="row" style="margin-top:20px"><a class="btn" href="/report?tour">Let it walk you through a page</a><a class="btn" href="/nusabi#compared">NusaBI next to Power BI and Tableau</a><a class="btn" href="/nusabi#team">NusaBI for a whole team</a></p></div>
<div><a href="/report" aria-label="Open the dashboard"><img class="shot" src="/img/report.webp" width="1400" height="1040" loading="lazy" alt="The page Does it add up? in NusaBI: a step chart from the people at the start of the month to the people at its end"></a></div>
</div></section>

<section><div class="wrap two">
<div><h2>Who made this</h2><p style="margin-top:14px">Amrin Barata. I have worked in official statistics for more than ten years: collecting data, checking it, and explaining it to people who have to decide. I am also a master's student in artificial intelligence.</p></div>
<div><p>I chose the workforce of the U.S. government because it is the largest set of real staff records that anybody may use. The method is the same for a company with 500 people.</p><p style="margin-top:12px"><a href="/skills">Every skill, and the page that shows it</a><br>{folder("", "All code and all files on GitHub")}</p></div>
</div></section>"""
    style = """.hero{padding-bottom:64px}.hero h1{max-width:17ch}.hero-two{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(280px,1fr);gap:24px 64px;align-items:end;margin-top:22px}
.sum{font-size:18px}.sum div{display:flex;justify-content:space-between;align-items:baseline;gap:18px;padding:8px 0;border-bottom:1.5px solid rgb(43 24 64/.25)}.sum dd{font-size:26px;font-weight:720;white-space:nowrap}.sum .apart{border:0}.sum .apart dt{font-weight:680}.sum .apart dd{color:#b3103d}
.crowd-h{margin-top:58px}.crowd{margin-top:26px;grid-template-columns:minmax(0,1fr) minmax(300px,344px)}#crowd{position:relative}#crowd canvas{display:block;width:100%}
#crowd button:not([style]){visibility:hidden}#crowd button{position:absolute;padding:0;border:0;background:none;text-align:left;cursor:pointer;display:flex;flex-direction:column;justify-content:flex-start;align-items:flex-start;border-radius:8px}#crowd button b{display:block;font-size:clamp(23px,2.2vw,31px);font-weight:760;letter-spacing:-.02em;line-height:1.1}#crowd button span{display:block;font-size:15.5px;line-height:1.2;font-weight:560;max-width:15ch}
#crowd button[data-k=missing] span,#crowd button[data-k=gone] span{max-width:17ch}#crowd button:hover span,#crowd button[aria-pressed=true] span{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:3px}
.finds{list-style:none;margin-top:26px;border-top:2px solid var(--ink)}.finds li{border-bottom:1px solid var(--line-2)}.finds button{display:flex;width:100%;justify-content:space-between;gap:20px;align-items:center;padding:19px 0;border:0;background:none;text-align:left;cursor:pointer;font-size:clamp(19px,1.8vw,23px);line-height:1.25}.finds button b{font-weight:690}
.finds button::after{content:'';flex:none;width:12px;height:12px;border:solid var(--ink);border-width:0 2.5px 2.5px 0;transform:rotate(45deg) translate(-3px,-3px)}.finds button[aria-expanded=true]::after{transform:rotate(225deg) translate(-3px,-3px)}.finds li>div{padding:0 0 28px}.mini-said{min-height:3.2em;font-weight:620;padding-left:6px}.finds .do{margin-top:10px;font-weight:640}
@media(max-width:1080px){.crowd{grid-template-columns:minmax(0,1fr)}}@media(max-width:900px){.hero-two{grid-template-columns:1fr}}@media(max-width:719px){#crowd button span{max-width:none!important}}"""
    page(
        "index",
        "Everyone Accounted For: a reason for every person in a headcount",
        "A monthly headcount of two million people was wrong by 15,624. See where every person went, and use the same check on your own reports.",
        body,
        "/",
        ["start"],
        True,
        style,
    )
