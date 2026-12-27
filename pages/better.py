import json

from people.paths import DATA, ROOT

from .shell import code, hint, page

STEPS = [
    {"name": "Collect the files of the month", "now": "Fetched by itself as soon as they are there", "minutes": 30, "who": "Nobody has to", "stays": False},
    {"name": "Compare this month with last month", "now": "Every person is followed from one file to the next", "minutes": 90, "who": "Nobody has to", "stays": False},
    {"name": "Find the reason for every difference", "now": "Thirteen reasons, checked in a fixed order", "minutes": 150, "who": "Nobody has to", "stays": False},
    {"name": "Decide whether the number can go out", "now": "Six checks make a proposal", "minutes": 20, "who": "The person on duty", "stays": True},
    {"name": "Write the note under the number", "now": "A draft is there, the person corrects it", "minutes": 15, "who": "The person on duty", "stays": True},
    {"name": "Ask the units", "now": "The question is written, the talk is not automatic", "minutes": 60, "who": "The person on duty", "stays": True},
    {"name": "Build tables and charts for the leaders", "now": "The dashboard reads the same files", "minutes": 80, "who": "Nobody has to", "stays": False},
]  # fmt: skip
CHANGES = [
    {"name": "One request form with five questions", "effort": "One week", "who": "Everybody who asks, and the desk", "why": "The desk had to ask back in 22% of all cases, and these cases were late almost twice as often as similar ones.",
     "effect": "fewer cases that wait, and a first answer on the same day.", "measure": "share of cases in which the desk has to ask back, before and after.", "first": "Read the last 50 requests and mark the fact that was missing in each."},
    {"name": "Six checks before any headcount goes out", "effort": "Two weeks", "who": "Leaders, and the team that answers their questions", "why": "In June 2026 the first number showed a fall of 72,693 people. The corrected file shows a rise of 9,540. The checks stop the first number.",
     "effect": "no correction after publication, and a note that explains the number.", "measure": "number of corrections after publication in a year.", "first": "Run the checks on the last twelve months and show the team what they would have found."},
    {"name": "One owner for every case", "effort": "One meeting", "who": "The person who waits for the answer", "why": "43% of cases with one hand-over were late, and 86% of cases with five or more.",
     "effect": "fewer hand-overs, and one name to call.", "measure": "average number of hand-overs.", "first": "Agree on the rule in the team meeting, and try it for four weeks."},
    {"name": "A second person for every task", "effort": "Two hours a week for a quarter", "who": "The team, and everybody during holidays", "why": "In one kind of case, one person solved 73% of 548 cases.",
     "effect": "nothing stops when one colleague is away.", "measure": "number of tasks that only one person can do.", "first": "List the ten most common tasks and write two names next to each."},
    {"name": "Fewer reports, each with a clear reader", "effort": "One month, a little every day", "who": "Leaders", "why": "Old reports stay alive because nobody asks who still reads them. Each one can show another number for the same question.",
     "effect": "one number for one question.", "measure": "number of regular reports, and how often each is opened.", "first": "Ask every reader which decision the report helped with last month."},
    {"name": "A page of answers for repeated questions", "effort": "One page a week", "who": "New colleagues and busy managers", "why": "The same question three times is a guide that nobody has written yet.",
     "effect": "a link instead of a new answer.", "measure": "share of questions answered with a link.", "first": "Take the most common question of last week and write the answer with one picture."},
]  # fmt: skip


def write():
    timing = json.loads((ROOT / "gate" / "timing.json").read_text())
    (DATA / "better.json").write_text(json.dumps({"steps": STEPS, "changes": CHANGES, "seconds": round(timing["seconds"])}, ensure_ascii=False))
    body = f"""<div class="wrap intro"><h1>Six changes, and the one I would start with</h1><p class="lead">I look for the place where people wait, not for the place where a new tool would be nice. Every proposal here has a number behind it, a first step and a way to see whether it worked.</p></div>
<div class="wrap with-answer"><div>{hint("Click a change.", "The card gives the reason, the effect and the first step.", ("#changes tr:nth-child(2)", "#changes tr:nth-child(4)", "#changes tr:nth-child(5)"))}<div class="scroll"><table class="folds"><thead><tr><th scope="col">Order</th><th scope="col">Change</th><th scope="col">Work to do</th><th scope="col">Who benefits</th></tr></thead><tbody id="changes"></tbody></table></div></div><div class="answer in" id="change-said" data-fixed data-act="Click a change" aria-live="polite"><h2>&nbsp;</h2></div></div>

<section class="soft" style="margin-top:56px"><div class="wrap"><h2>What would it bring?</h2><p style="margin:10px 0 24px;max-width:78ch">Move the sliders. The calculation uses the 24,918 real cases of the <a href="/desk">question desk</a>.</p>
<div class="with-answer"><div>{hint("Move a slider.", "The card counts the late cases again.")}<label class="slide"><span>Of the cases that waited for a missing fact, a better form prevents <b id="form-v"></b></span><input type="range" id="form" min="0" max="100" step="5"></label>
<label class="slide"><span>Of the cases that were handed over twice or more, a clear list of who knows what brings this share to the right person earlier: <b id="route-v"></b></span><input type="range" id="route" min="0" max="100" step="5"></label><div id="desk-chart" style="margin-top:26px"></div></div><div class="answer in" id="desk-said" data-act="Move a slider" aria-live="polite"><h2>&nbsp;</h2></div></div></div></section>

<section><div class="wrap"><h2>The time of one monthly headcount</h2><p style="margin:10px 0 20px;max-width:78ch">The minutes are my estimates for a careful person with a spreadsheet. Change them to yours.</p>
<div class="scroll"><table class="folds"><thead><tr><th scope="col">Step</th><th scope="col">How it works now</th><th scope="col">Minutes by hand</th><th scope="col">Who decides</th></tr></thead><tbody id="steps"></tbody></table></div><p id="month-said" class="said" aria-live="polite"></p></div></section>

<section class="soft"><div class="wrap two"><div><h2>What runs by itself</h2><p style="margin-top:12px">Every working day a small program looks whether the publisher has a new month. When there is one, it follows every record, runs the six checks and writes a draft with the units to ask. Then it stops and calls a person.</p><p style="margin-top:12px">The draft appears as a task in the repository, with the decision in the title. {code(".github/workflows/month.yml", "The program")} and {code("gate/202610.md", "the draft for October 2026")} are public.</p></div>
<div><h2>What I would not automate</h2><p style="margin-top:12px">The talk with the unit. A machine can write the question, but only a person hears that the office moved last week and three people are still on the old list.</p><p style="margin-top:12px">The decision to publish. A check can be wrong, and somebody has to stand behind the number.</p><p style="margin-top:12px">Anything about one single employee.</p></div></div></section>"""
    style = """.slide{display:grid;gap:10px;margin-bottom:24px;font-size:18px}.slide b{font-size:24px;font-weight:720}#steps input{width:96px;min-height:42px;padding:6px 10px;border:1.5px solid var(--line-2);border-radius:8px;font-size:17px}#steps td{vertical-align:middle}"""
    page(
        "better",
        "Faster and simpler: six changes and what they bring",
        "Where a reporting team loses time, which change comes first, and what it brings. With sliders and real cases.",
        body,
        "/better",
        ["better"],
        style=style,
    )
