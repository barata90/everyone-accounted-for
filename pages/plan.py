"""The first 90 days: how the monthly check comes into a team that already has its reports. The page and docs/first-90-days.md say the same."""

import json

from people.paths import DATA, ROOT

from .shell import folder, hint, page, table

TRACKS = ["Listen", "Numbers", "Questions", "Knowledge"]
# track, name, first week, last week, what happens, my hours, hours of others, who, it worked when, what can go wrong
STEPS = [
    (0, "Ask ten readers", 1, 2, "Ten talks of half an hour. Which report do you use, for which decision, and which number have you doubted?", 10, 5, "Ten readers, half an hour each", "There is a list of the reports that people really use, with one owner for each.", "Everybody asks for something new. I write it down and promise nothing yet."),
    (0, "Show the work every two weeks", 3, 13, "Half an hour with everybody who is interested: what is new, what did not work, what comes next. The plan changes when the readers say so.", 6, 9, "Three readers, half an hour every two weeks", "Somebody has changed the plan at least once. Then people are really listening.", "It becomes a presentation. So the first ten minutes belong to questions."),
    (1, "Write down who counts", 1, 3, "One page: who is in the headcount, on which day, and who is not. The owner of the number signs it.", 8, 3, "The owner of the headcount, and payroll", "Two reports for the same month show the same number, or have different names.", "Two departments need different definitions. Both may stay, but not under one name."),
    (1, "Run the check beside the old report", 4, 10, "For two real months, the old report goes out as always. The check runs next to it, and only the team sees the result.", 16, 4, "The person who makes the report today", "The check finds every mistake that the team finds by hand, and at least one more.", "The check is wrong in the first month. That is why nobody depends on it yet."),
    (1, "Let the check prepare the decision", 10, 13, "The check now runs first. A person reads three lines and decides: publish, publish with a note, or not yet.", 20, 3, "The reporting lead, ten minutes a month", "One month goes out on the promised day, with a name under the decision.", "People stop reading and only click yes. So each month one difference is explained in full."),
    (2, "Read two hundred old questions", 2, 4, "Which questions come back, who answers them, and where do they wait?", 14, 2, "Two people from the desk, one hour each", "Five subjects cover about half of all questions.", "The old questions contain personal data. I read them in the system and copy nothing."),
    (2, "One form with five facts", 5, 7, "Who needs the number, for which decision, for which month, for which group, and by when?", 12, 4, "Two people from the desk try it first", "Fewer questions are sent back for a missing fact. Counted before and after.", "People go around the form and write a mail. Then the desk fills in the form for them, in one minute."),
    (2, "One list every morning", 8, 13, "Fifteen minutes with the whole desk. The oldest date comes first, and every question has one name.", 10, 25, "The desk, fifteen minutes a day", "No question is older than its promised date without a reason.", "The meeting gets longer. Difficult cases are discussed afterwards, with two people."),
    (3, "Find what only one person knows", 2, 5, "A list of all reports and subjects, with a first and a second person for each.", 6, 4, "Everybody in the team, half an hour", "Every important subject has a second name.", "Somebody feels replaced. I explain the reason first: holidays without phone calls."),
    (3, "Write the guide while doing the month", 4, 8, "I do the monthly report with the team and write down every click, every reason and every person to ask.", 12, 3, "The person who makes the report today", "A colleague does the month with the guide while I say nothing.", "The guide gets old. So every page has an owner and a date."),
    (3, "Train the first six people", 9, 11, "One hour with real months, then eight practice cases in the own time.", 9, 12, "Six colleagues, two hours each", "After one week, everybody solves the eight cases.", "Some people stay silent in the group. I ask them afterwards, one by one."),
    (3, "Look back and decide what stays", 12, 13, "One page with three columns: keep, change, stop. Then the lead decides about the next three months.", 4, 6, "The team and the reporting lead", "At least one thing is on the list of things to stop.", "Everybody is polite. So the first answers are written, without names."),
]  # fmt: skip
PARTNERS = [
    {"name": "Head of HR", "cares": "One number that still holds in the meeting next week.", "start": "Which number do you have to explain most often?", "offer": "The number with one sentence, and an early message when it comes later.", "ask": "Ten minutes a month for the decision."},
    {"name": "Unit lead", "cares": "Fewer mails, and no surprise in front of others.", "start": "What do you know about your people that my report does not show?", "offer": "The differences of the unit, before anybody else sees them.", "ask": "One contact person, and an answer within a day."},
    {"name": "Payroll", "cares": "The right people, paid on the right day.", "start": "What do you correct most often after the month is closed?", "offer": "My list of differences. The same mistakes cost money in payroll.", "ask": "The exact day on which the month is closed."},
    {"name": "HR system team", "cares": "A stable system, few special reports, and clear rights.", "start": "Which reports cost you the most care?", "offer": "A test script with every change, and a list of reports that nobody opens any more.", "ask": "Rights for groups of people with the same role, never for single names."},
    {"name": "Privacy office", "cares": "A clear purpose, and as little personal data as possible.", "start": "What would make you stop this report?", "offer": "A privacy note before the first run, not after it.", "ask": "A decision in writing, with a date for the next look."},
    {"name": "Employee representatives", "cares": "Fair treatment, and no watching of single people.", "start": "Which use of people data worries your members?", "offer": "The design of the report before it starts: what is counted, what is not, and how small groups are protected.", "ask": "The questions that employees really ask."},
]  # fmt: skip
EMPLOYEES = [
    ("What is counted?", "People, units, job groups, and the dates of joining, moving and leaving. Not counted: names, health, home addresses and the reasons for a single absence."),
    ("Can my manager find me in this report?", "No. A group with fewer than ten people is never shown, and nobody can work it out from a total."),
    ("Is it used to judge single people?", "No. The report has no names, and its privacy note says what it is for. Another use needs a new decision."),
    ("Who decided this?", "The owner of the data. The name, the date and the purpose are in the privacy note, and employee representatives saw it before the start."),
    ("My record is wrong. What now?", "Tell the HR desk. The correction also changes the past months, and the next report shows the new number with its date."),
    ("What if the numbers show that a unit will shrink?", "A report shows what has happened. Plans about jobs are told to the people concerned and to their representatives first, never by a chart."),
]  # fmt: skip
MEASURES = [
    ["Numbers that had to be taken back", "Count them for the last six months", "None in the second three months"],
    ["Questions answered by the promised date", "From the desk system, for the last three months", "Nine out of ten"],
    ["Questions sent back for a missing fact", "Read two hundred old questions", "Half of the number at the start"],
    ["Subjects that only one person knows", "The list from week five", "None among the five most frequent subjects"],
    ["Hours by hand for the monthly report", "Ask the person who makes it, step by step", "Half of the hours at the start"],
]


def notes() -> None:
    """The same plan as a text file, for people who want to copy it into their own tool."""
    out = [
        "# The first 90 days",
        "",
        "How the monthly check comes into a team that already has its reports, without stopping the daily work. The page <https://everyone-accounted-for.vercel.app/plan> shows the same plan.",
        "",
    ]
    for i, t in enumerate(TRACKS):
        out += [f"## {t}", "", "| Step | Weeks | My hours | Hours of others | It worked when |", "| --- | --- | ---: | ---: | --- |"]
        out += [f"| {s[1]} | {s[2]} to {s[3]} | {s[5]} | {s[6]} | {s[8]} |" for s in STEPS if s[0] == i] + [""]
    out += [
        f"In total {sum(s[5] for s in STEPS)} hours of mine and {sum(s[6] for s in STEPS)} hours of others.",
        "",
        "## What we measure",
        "",
        "| Measure | How we know the start | Aim |",
        "| --- | --- | --- |",
    ]
    out += [f"| {' | '.join(m)} |" for m in MEASURES] + ["", "## Partners", ""]
    out += [
        f'- **{p["name"]}** cares about: {p["cares"][0].lower() + p["cares"][1:]} My first question: "{p["start"]}" I offer: {p["offer"][0].lower() + p["offer"][1:]} I need: {p["ask"][0].lower() + p["ask"][1:]}'
        for p in PARTNERS
    ]
    out += ["", "## What employees and their representatives hear", ""] + [f"- **{q}** {a}" for q, a in EMPLOYEES] + [""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "first-90-days.md").write_text("\n".join(out))


def write():
    keys = ("track", "name", "from", "to", "what", "mine", "others", "who", "worked", "risk")
    (DATA / "plan.json").write_text(json.dumps({"steps": [dict(zip(keys, s, strict=True)) for s in STEPS], "partners": PARTNERS}, ensure_ascii=False))
    notes()
    mine, others = sum(s[5] for s in STEPS), sum(s[6] for s in STEPS)
    rows = ""
    for t, track in enumerate(TRACKS):
        lines, bars = [], ""
        for i, s in enumerate(STEPS):
            if s[0] != t:
                continue
            line = next((k for k, end in enumerate(lines) if end < s[2]), len(lines))
            lines[line : line + 1] = [s[3]]
            bars += f'<li style="grid-column:{s[2]}/{s[3] + 1};grid-row:{line + 1}"><button type="button" data-s="{i}" aria-pressed="false">{s[1]}<span>, week {s[2]}{f" to {s[3]}" if s[3] > s[2] else ""}</span></button></li>'
        rows += f'<div class="track t{t}"><h3>{track}</h3><ol>{bars}</ol></div>'
    weeks = "".join(f"<span>{w}</span>" for w in range(1, 14))
    partners = "".join(f'<li><button type="button" data-p="{i}" aria-pressed="{str(i == 1).lower()}">{p["name"]}</button></li>' for i, p in enumerate(PARTNERS))
    asked = "".join(f"<details{' open' if i == 1 else ''}><summary>{q}</summary><p>{a}</p></details>" for i, (q, a) in enumerate(EMPLOYEES))
    body = f"""<div class="wrap intro"><h1>My first 90 days in your team</h1><p class="lead">You already have reports, habits and people who know them. This plan brings the monthly check in without stopping the daily work.</p></div>
<section class="tight"><div class="wrap with-answer"><div>{hint("Click a step.", "The card says what happens, who helps and what you get.", (".plan button[data-s='2']", ".plan button[data-s='5']", ".plan button[data-s='8']"))}<div class="plan"><div class="weeks" aria-hidden="true"><b>Week</b><div>{weeks}</div></div>{rows}</div></div><div class="answer in" id="s-said" data-fixed data-act="Click a step" aria-live="polite"><h2>&nbsp;</h2></div></div></section>

<section class="soft" id="costs"><div class="wrap two"><div><h2>What it costs</h2><p style="margin-top:12px">I estimate {mine} hours of my time and {others} hours of other people. Every step has its own estimate, and after every two weeks I compare it with the real hours.</p>
<label class="field" style="margin-top:20px"><span>Hours a week that I can use for this plan: <b id="h-v"></b></span><input type="range" id="hours" min="3" max="20" value="10"></label><p id="h-said" class="said" aria-live="polite"></p></div>
<div><h2>How we know that it worked</h2><p style="margin:12px 0 14px">First we measure how it is today. Otherwise nobody can say later what has changed.</p>{table(["Measure", "How we know the start", "Aim"], MEASURES)}</div></div></section>

<section id="partners"><div class="wrap"><h2>Six partners, and the first question to each</h2><p style="margin:10px 0 22px;max-width:78ch">A report changes only when the people around it want the change. So I start with a question, not with a proposal.</p><ol class="picks" id="partner-list">{partners}</ol>
<div class="with-answer" style="margin-top:26px"><dl class="facts" id="p-facts"></dl><div class="answer out" id="p-words" data-fixed data-act="Choose a partner" aria-live="polite"><h2>&nbsp;</h2></div></div>
<h3 style="margin-top:40px">When the partner is in another country</h3><p style="margin-top:8px;max-width:78ch">I look for a time that is inside working hours for both sides, and I <a href="/calendar">check the holidays</a> first. I send the question before the talk, so that nobody has to answer in a second language without preparation. After the talk I write down in simple words what we decided, and I ask people who stayed silent for their view in a separate message.</p></div></section>

<section class="soft"><div class="wrap two"><div><h2>Two weeks at a time</h2><p style="margin-top:12px">I plan 90 days in outline and two weeks in detail. Every round is the same:</p><ol style="margin:12px 0 0 22px;display:grid;gap:7px"><li>Choose the one or two steps that help most now.</li><li>Finish them. Nothing counts as finished before somebody has used it.</li><li>Show the result, also when it is small.</li><li>Ask one question: do we go on, change the plan, or stop?</li></ol><p style="margin-top:14px">I would stop when the check finds nothing new in two months, or when nobody uses the list in the morning. Then the time belongs to something else.</p></div>
<div id="employees"><h2>What employees and their representatives hear</h2><p style="margin:12px 0 14px">People data is about people. They should hear about a new report from us, before it starts.</p><div class="asked">{asked}</div></div></div></section>
<section class="tight"><div class="wrap"><p>The plan and the messages are {folder("docs", "text files in the repository")}, ready to copy. What changes in the daily work, and how much time it saves, is on the page <a href="/better">Faster and simpler</a>.</p></div></section>"""
    style = """.plan{display:grid;gap:20px}.weeks,.track{display:grid;grid-template-columns:112px 1fr;gap:14px;align-items:start}.weeks b{font-size:15px;font-weight:560;color:var(--ink-3)}.weeks div{display:grid;grid-template-columns:repeat(13,1fr);font-size:15px;color:var(--ink-3);text-align:center;border-bottom:2px solid var(--ink)}
.track h3{padding-top:7px}.track ol{list-style:none;display:grid;grid-template-columns:repeat(13,1fr);gap:6px 4px}.track button{width:100%;min-height:44px;padding:6px 11px;border:2px solid transparent;border-radius:9px;background:var(--b);color:var(--ink);font-size:15.5px;font-weight:600;line-height:1.22;text-align:left;cursor:pointer}.track button:hover{border-color:var(--ink)}.track [aria-pressed=true]{background:var(--ink);color:#fff}.track button span{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.t0{--b:var(--in-soft)}.t1{--b:var(--out-soft)}.t2{--b:var(--move-soft)}.t3{--b:var(--miss-soft)}
.picks{list-style:none;display:flex;flex-wrap:wrap;gap:8px}.picks button{padding:9px 14px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;font-weight:560;font-size:16px;cursor:pointer}.picks button:hover{border-color:var(--ink)}.picks [aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:#fff}
.facts{border-top:2px solid var(--ink)}.facts div{display:grid;grid-template-columns:190px 1fr;gap:4px 22px;padding:14px 0;border-bottom:1px solid var(--line-2)}.facts dt{font-weight:640}.facts dd{font-size:19px}
.asked details{border-bottom:1px solid var(--line-2)}.asked summary{padding:13px 0;font-weight:620;cursor:pointer}.asked p{padding:0 0 16px;max-width:66ch}
@media(max-width:760px){.weeks{display:none}.track{grid-template-columns:1fr;gap:8px}.track ol{grid-template-columns:1fr}.track li{grid-column:1!important;grid-row:auto!important}.track button span{position:static;width:auto;height:auto;clip-path:none;font-weight:460}.facts div{grid-template-columns:1fr}}"""
    page(
        "plan",
        "My first 90 days in your team",
        "A plan that brings a monthly data check into an HR reporting team: steps, hours, partners, risks and measures.",
        body,
        "/plan",
        ["plan"],
        style=style,
    )
