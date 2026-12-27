from .shell import code, hint, load, n, page, pct


def write():
    d = load("desk")
    f = d["facts"]
    waited = f["waited"][1][1]
    body = f"""<div class="wrap intro"><h1>Which question comes first this morning?</h1><p class="lead">A reporting team answers many questions every day, and some of them are already in danger. This list puts them first, says why, and gives the next step.</p>
<p class="note" style="margin-top:14px">The cases are real: {n(f["cases"])} requests to an IT service desk, with every step and its time. HR teams do not publish such data, so I use it to test how a shared queue should be handled. The company and the people are anonymous.</p></div>
<div class="wrap"><div class="row" style="align-items:end;gap:16px 22px"><label class="field">Morning<select id="day"></select></label><div class="row" role="group" aria-label="List"><button type="button" class="btn small" data-list="top" aria-pressed="true">Take these first</button><button type="button" class="btn small" data-list="young" aria-pressed="false">New, and likely to be late</button></div></div></div>
<section class="tight"><div class="wrap"><p id="day-text" style="font-weight:620"></p><div style="margin-top:14px">{hint("Click a case.", "The card says why it may be late and what to do next.", ("#list tbody tr:nth-child(2)", "#list tbody tr:nth-child(4)", "#list tbody tr:nth-child(9)"))}</div>
<div class="with-answer"><div><div class="scroll"><table id="list" class="folds brief"></table></div><div class="row" style="margin-top:16px"><button type="button" class="btn small" id="reveal">Show how it ended</button><span id="outcome" class="note" aria-live="polite"></span></div></div>
<div class="answer miss" id="said" data-act="Click a case" aria-live="polite"><h2>&nbsp;</h2></div></div>
<h3 style="margin-top:34px">The first reply for this case</h3><pre class="paper" id="reply"></pre><button type="button" class="btn small" id="copy-reply">Copy the reply</button></div></section>

<section class="soft"><div class="wrap"><h2>Does the list work?</h2><p style="margin:10px 0 24px;max-width:78ch">I let the rule learn from five weeks and tested it on the next {d["test"]["mornings"]} mornings. The bars show how many of the cases at the top were really late in the end. Click a bar.</p>
<div class="two"><div><h3>The 20 cases to take first</h3><div id="c-rule" style="margin-top:12px"></div><p id="t-rule" class="said" aria-live="polite"></p></div><div><h3>New cases, on their first day</h3><div id="c-young" style="margin-top:12px"></div><p id="t-young" class="said" aria-live="polite"></p></div></div></div></section>

<section><div class="wrap"><h2>Where the time goes</h2><p style="margin:10px 0 24px;max-width:78ch">{pct(f["late"] / f["cases"])} of all cases were late. Two habits explain a large part of it.</p>
<div class="two"><div><h3>Handing a case to somebody else</h3><p class="note">Share of late cases</p><div id="c-moves" style="margin-top:12px"></div><p id="t-moves" class="said" aria-live="polite"></p></div><div><h3>Asking the requester for a missing fact</h3><p class="note">Share of late cases, {n(waited)} cases that waited and similar ones that did not</p><div id="c-wait" style="margin-top:12px"></div><p id="t-wait" class="said" aria-live="polite"></p><p style="margin-top:18px">This is why the request form of this project asks for five facts at the start: who needs the number, for which decision, for which date, for which group of people, and by when. <a href="/systems#form">See the form</a></p></div></div></div></section>

<section class="soft"><div class="wrap two"><div><h2>What only one person knows</h2><p style="margin-top:12px">When one colleague solves most cases of a kind, the team depends on that person. The chart shows the share that the busiest person solved, for each kind of case with at least 100 cases.</p><p style="margin-top:12px">The answer is a cover plan: first a written guide, then a second person who solves the next five cases with help. <a href="/training#cover">See the cover plan</a></p></div><div><div id="c-people"></div><p id="t-people" class="said" aria-live="polite"></p></div></div></section>

<section><div class="wrap"><h2>How I would run a shared queue</h2><dl class="rules"><div><dt>One owner for every case</dt><dd>The owner may ask others for help, but does not hand the case over. The requester knows one name.</dd></div><div><dt>A first reply on the same day</dt><dd>What we understood, what happens next, and when. Even if the solution takes a week.</dd></div><div><dt>Ten minutes every morning</dt><dd>The team looks at the first ten cases of the list together. Who is stuck says so, and somebody helps at once.</dd></div><div><dt>The same question three times becomes a guide</dt><dd>One page, with a picture. The next answer is a link, and new colleagues learn from it.</dd></div><div><dt>Once a month, the numbers</dt><dd>Share in time, cases that were handed over, questions that came back. Shown to the team first, not used to compare people.</dd></div></dl>
<p class="note" style="margin-top:20px">The rule and its test are in {code("people/cases.py")}.</p></div></section>"""
    style = """#list td{vertical-align:middle}.rules{margin-top:22px;border-top:2px solid var(--ink)}.rules div{display:grid;grid-template-columns:minmax(220px,1fr) 2fr;gap:6px 36px;padding:16px 0;border-bottom:1px solid var(--line-2)}.rules dt{font-weight:680;font-size:19px}@media(max-width:640px){.rules div{grid-template-columns:1fr}}.pill.hold{background:var(--miss);color:#fff}"""
    page(
        "desk",
        "Question desk: which question comes first this morning?",
        "A list of the cases that are in danger, the reason, the next step and the first reply. Tested on 24,918 real cases.",
        body,
        "/desk",
        ["desk"],
        style=style,
    )
