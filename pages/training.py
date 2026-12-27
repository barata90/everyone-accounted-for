import json

from people.paths import DATA

from .shell import hint, load, n, page, table


def lessons():
    m, f, c = load("months"), load("findings"), load("changes")
    i = lambda ym: m["months"].index(ym)  # noqa: E731
    sep, oct25 = i("202609"), i("202510")
    nov = next(r for r in c["accessions"] if r[0] == "202511")
    return [
        {"key": "moved", "color": "move", "name": "People moved to another unit", "see": "One unit loses almost everybody, another unit grows by the same number, and there are few leaving records.",
         "real": "In September 2026 the Army Futures Command went from 12,972 people to 147. 12,641 of them were in the new Transformation and Training Command.", "bars": [["Futures Command, August", 12972], ["Futures Command, September", 147], ["New command, August", 1092], ["New command, September", 24332]],
         "do": "Show both units in one line for this month, and write that it is a reorganisation.", "setting": "Transfer In Count and Transfer Out Count in the headcount walk, and the prompt Include Subordinate Organizations", "link": "/check#202609/ARAF"},
        {"key": "late", "color": "miss", "name": "A file arrived incomplete or late", "see": "Many people disappear at once from units that share the same sender, and most of them are back one or two months later.",
         "real": f"In September 2026, {n(m['missing'][sep])} people disappeared without a leaving record and were back in October.", "bars": [["Missing in September 2026", m["missing"][sep]], ["Missing in a usual month", int(sorted(m["missing"])[len(m["missing"]) // 2])]],
         "do": "Ask the sender before you publish. Until the answer comes, show the best estimate next to the number.", "setting": "Worker Trending Audit, and a check that every feed has arrived before the report is run", "link": "/check#202609"},
        {"key": "unsent", "color": "miss", "name": "Leaving records were not sent", "see": "People are gone, the file is complete, and a department that usually sends hundreds of leaving records sent almost none.",
         "real": f"The Army sent {f['left']['AR'][-2][1] or 'fewer than 10'} leaving records in September 2026. About 1,900 a month is usual.", "bars": [["Army, May 2026", f["left"]["AR"][-6][1]], ["Army, June 2026", f["left"]["AR"][-5][1]], ["Army, August 2026", f["left"]["AR"][-3][1]], ["Army, September 2026", f["left"]["AR"][-2][1]]],
         "do": "Headcount can go out with a note. Turnover of this department has to wait.", "setting": "The prompts Effective Date and Entry Date", "link": "/check#202609/Army"},
        {"key": "lastday", "color": "out", "name": "They left on the last day of the month", "see": "The leaving records are there, but the headcount falls only one month later.",
         "real": f"120,540 people had a leaving record for September 2025. Most had their last day on 30 September, so {n(m['last_day'][oct25])} of them were still in the September file and disappeared in October.", "bars": [["Leaving records, September 2025", m["sent_left"][oct25 - 1]], ["Fall in headcount, September", m["open"][oct25 - 1] - m["close"][oct25 - 1]], ["Fall in headcount, October", m["open"][oct25] - m["close"][oct25]]],
         "do": "Decide once whether people who leave on the last day still count, and write it under every report.", "setting": "Maintain Trended Workers, Configuration, Include Terminations on Period End Date", "link": "/check#202510"},
        {"key": "corrected", "color": "in", "name": "The number was corrected later", "see": "Two reports for the same month show different numbers, and both were right on the day they were made.",
         "real": f"For November 2025, the first file said that {n(nov[1])} people joined. Today it says {n(nov[2])}.", "bars": [["First number, January 2026", nov[1]], ["Number today", nov[2]]],
         "do": "Put the date of the data next to the date of the month, and say how far back you correct.", "setting": "Maintain Trended Workers, Configuration, Number of Retroactive Periods (1 to 6)", "link": "/check"},
        {"key": "definition", "color": "stay", "name": "Two definitions of who counts", "see": "Both reports are complete, both have the same date, and one is always lower.",
         "real": "The publisher shows 269,037 people in grade 12. The file has 277,056. The chart counts only permanent full-time staff, the file counts everybody.", "bars": [["Grade 12, permanent full-time", 269037], ["Grade 12, everybody", 277056]],
         "do": "Agree on one definition for the regular report, and give the other one a different name.", "setting": "The prompts Worker Types, Employee Type, Active and Remove Exclude From Headcount", "link": "/build?q=headcount%20by%20contract"},
    ]  # fmt: skip


QUIZ = [
    {"t": "Defense Commissary Agency, June 2026", "rows": [["People in May", "10,136"], ["People in June", "19,172"], ["Joining records in June", "40"], ["People in July", "10,078"]], "a": "twice", "o": ["moved", "twice", "corrected", "late"],
     "w": "Nobody hires 9,000 people with 40 records. 8,922 lines repeat another line in every field, and in July the number is normal again.", "l": "/check#202606/DD34"},
    {"t": "Army Futures Command, September 2026", "rows": [["People in August", "12,972"], ["People in September", "147"], ["Leaving records", "none"], ["Army Transformation and Training Command", "from 1,092 to 24,332"]], "a": "moved", "o": ["unsent", "lastday", "moved", "late"],
     "w": "The same people appear under a new unit. Nobody left.", "l": "/check#202609/ARAF"},
    {"t": "Everybody, October 2025", "rows": [["People in September", "2,190,219"], ["People in October", "2,097,534"], ["Leaving records in October", "12,407"], ["Leaving records in September", "120,540"]], "a": "lastday", "o": ["unsent", "lastday", "definition", "twice"],
     "w": "The fall of 92,685 comes one month after the leaving records. Most of these people had their last day on 30 September, so they still counted in September.", "l": "/check#202510"},
    {"t": "Army Financial Management Command, April 2021", "rows": [["People in March", "1,051"], ["People in April", "0"], ["Leaving records", "13"], ["Back within three months", "997"]], "a": "late", "o": ["late", "moved", "lastday", "corrected"],
     "w": "A whole unit does not vanish and return. The file of this unit was not in the April delivery.", "l": "/check#202104/ARXF"},
    {"t": "People who joined in November 2025", "rows": [["Published in January 2026", "13,838"], ["Published in October 2026", "11,668"], ["Month in both reports", "November 2025"]], "a": "corrected", "o": ["definition", "corrected", "unsent", "twice"],
     "w": "Same month, same definition, another publication date. Records were corrected in between, and in all eleven months the number went down.", "l": "/"},
    {"t": "Defense Education Activity, June 2025", "rows": [["People in May", "13,607"], ["People in June", "9,287"], ["Leaving records", "612"], ["The same fall in June 2024 and 2023", "yes"]], "a": "season", "o": ["late", "season", "unsent", "moved"],
     "w": "These are schools. Many staff have no contract over the summer and return in August. A check that does not know this would raise a false alarm every year.", "l": "/check#202506/DD16"},
    {"t": "Type of tenure, October 2026", "rows": [["Not valid in August", "14"], ["Not valid in October", "67,231"], ["Code 3 in August", "67,127"], ["Code 3 in October", "0"]], "a": "list", "o": ["list", "late", "twice", "definition"],
     "w": "The people are the same. The code list was changed, and the old code is no longer accepted.", "l": "/"},
    {"t": "Grade 12 in two reports for October 2026", "rows": [["Report of the publisher", "269,037"], ["Count of the file", "277,056"], ["Same day, same source", "yes"]], "a": "definition", "o": ["corrected", "twice", "definition", "moved"],
     "w": "One report counts permanent full-time staff only. Neither number is wrong, but they need different names.", "l": "/build"},
]  # fmt: skip
ANSWERS = {"moved": "They moved to another unit", "late": "The file was incomplete", "unsent": "Leaving records were not sent", "lastday": "They left on the last day of the month before", "corrected": "The number was corrected later",
           "definition": "Two definitions", "twice": "People are counted twice", "season": "It happens every year at this time", "list": "The code list changed"}  # fmt: skip

DAYS = [
    ("Week 1: see", "Know what we send out, and to whom", ["Read the user guide and the word list", "Open the dashboard and click through all twelve pages", "Sit next to two colleagues for one morning each and listen to their questions", "Get access to the systems, and only to the ones you need"], "You can explain the headcount of last month to a friend."),
    ("Week 2: check", "Know when a number is wrong", ["Do the eight practice questions on this page", "Go through the headcount check for the last three months", "Find one difference by yourself and write the question to the unit", "Do the seven privacy cases and talk about the ones that surprised you"], "You find the reason for a difference without help."),
    ("Week 3: build", "Make a report that others can trust", ["Build three reports from the list of thirteen designs", "Write the definition under each of them", "Run the test script before anybody else sees the report", "Ask one user to try it while you watch and say nothing"], "A user finds the answer in your report without asking you."),
    ("Week 4: own", "Take over one thing completely", ["Answer ten cases as the owner, with a second person in the background", "Take over one monthly report", "Write or correct one page of the guide", "Tell the team what confused you in your first month"], "The report goes out, and nobody had to remind you."),
]  # fmt: skip
TASKS = [
    ("Close the monthly headcount", "Aisha", "Ben", "Runbook, part 1"), ("Answer pay questions", "Aisha", "", "None yet"), ("Workday report designs", "Ben", "Chitra", "Report designs"), ("Dashboard and its data", "Chitra", "Ben", "User guide"),
    ("Access requests", "Dewi", "Aisha", "Privacy note"), ("Question desk, morning list", "Dewi", "Chitra", "Runbook, part 3"), ("Monthly pack for leaders", "Chitra", "", "Runbook, part 2"), ("Tests before release", "Ben", "Dewi", "Test script"),
]  # fmt: skip


def write():
    ls = lessons()
    (DATA / "training.json").write_text(
        json.dumps(
            {"lessons": ls, "quiz": QUIZ, "answers": ANSWERS, "days": [{"name": a, "goal": b, "steps": c, "done": d} for a, b, c, d in DAYS], "tasks": TASKS}, ensure_ascii=False
        )
    )
    months = "".join(
        f'<li><button type="button" data-l="{i}" aria-pressed="{str(i == 0).lower()}"><i class="tag c-{x["color"]}"></i>{x["name"]}</button></li>' for i, x in enumerate(ls)
    )
    body = f"""<div class="wrap intro"><h1>Six reasons why two headcounts differ</h1><p class="lead">Every reporting team hears this question. Learn the six reasons with real months, practise on eight cases, and use the plan for the first 30 days of a new colleague.</p></div>
<div class="wrap lesson"><ol id="lessons" class="steps">{months}</ol><div class="with-answer"><div>{hint("Click a bar, or another lesson.", "The explanation follows.", ("#lessons li:nth-child(2) button", "#lessons li:nth-child(4) button", "#lessons li:nth-child(6) button"))}<p id="lesson-real" class="lead" style="font-size:20px"></p><div id="lesson-chart" style="margin-top:20px"></div><p id="lesson-bar" class="said" aria-live="polite"></p></div><div class="answer move" id="said" data-fixed data-act="Click a lesson" aria-live="polite"><h2>&nbsp;</h2></div></div></div>

<section class="soft" style="margin-top:60px"><div class="wrap"><h2>What happened here?</h2><p style="margin:10px 0 22px;max-width:76ch">Eight real cases. Look at the numbers, choose the reason, and read why.</p><div id="quiz" class="quiz"></div></div></section>

<section><div class="wrap"><h2>The first 30 days of a new colleague</h2><p style="margin:10px 0 22px;max-width:76ch">Four weeks, one goal for each. Tick what is done. The ticks stay on this device.</p><div id="days" class="days"></div></div></section>

<section class="soft" id="cover"><div class="wrap"><h2>Who can do it when somebody is away?</h2><p style="margin:10px 0 20px;max-width:76ch">A cover plan for a small team with invented names. Choose who is on holiday and see which work would stop.</p><div class="row" id="away" role="group" aria-label="Who is away"></div><div class="with-answer" style="margin-top:20px"><div><div class="scroll"><table id="tasks" class="folds"></table></div></div><div class="answer in" id="cover-said" data-act="Choose who is away" aria-live="polite"><h2>&nbsp;</h2></div></div></div></section>

<section><div class="wrap two"><div><h2>How I pass on what I know</h2></div><div><p>I write the guide while I do the work, not afterwards, because later the small steps are forgotten. Then a colleague does the task with the guide while I sit next to them and say nothing. Every place where they stop is a mistake in the guide, not in the colleague.</p>
<p style="margin-top:12px">All material can be taken and changed:</p>{table(["Material", "For whom"], [['<a href="/files/user-guide.docx">User guide</a>', "Everybody who reads the reports"], ['<a href="/files/training-deck.pptx">Training slides with speaker notes</a>', "Whoever gives the training, 60 minutes"], ['<a href="/files/runbook.docx">Runbook of the month</a>', "The reporting team"], ['<a href="/files/word-list.docx">Word list</a>', "New colleagues and leaders"]])}</div></div></section>"""
    style = """.steps{list-style:none;display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:30px}.steps button{display:flex;gap:12px;align-items:center;width:100%;height:100%;padding:14px 16px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;text-align:left;font-weight:600;line-height:1.25;cursor:pointer}.steps button:hover{border-color:var(--ink)}.steps button[aria-pressed=true]{border-color:var(--ink);background:var(--peach-2);box-shadow:inset 0 0 0 1px var(--ink)}.steps .tag{flex:none}
.quiz{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:26px 56px;padding:28px 30px;background:#fff;border-radius:16px}.quiz h3{font-size:24px}.quiz .opts{display:grid;gap:10px;align-content:start}.quiz .opts button{padding:14px 18px;border:1.5px solid var(--line-2);border-radius:10px;background:#fff;text-align:left;font-weight:600;cursor:pointer}.quiz .opts button:hover:enabled{border-color:var(--ink)}.quiz .opts .right{border-color:var(--in);background:var(--in-soft)}.quiz .opts .wrong{border-color:var(--miss);background:var(--miss-soft)}.quiz .end{grid-column:1/-1;border-top:1px solid var(--line);padding-top:18px;min-height:5em}
.days{display:grid;grid-template-columns:repeat(4,1fr);gap:26px 30px}.days ul{list-style:none;margin:14px 0}.days li{margin:0}.days label{display:grid;grid-template-columns:22px 1fr;gap:10px;padding:8px 0;cursor:pointer;line-height:1.4;font-size:16.5px}.days .goal{font-weight:600;margin-top:4px}.days .done{padding-top:12px;border-top:2px solid var(--ink);font-size:16px}
#tasks .gap td{background:var(--miss-soft)}
@media(max-width:1000px){.days{grid-template-columns:1fr 1fr}.steps{grid-template-columns:1fr 1fr}.quiz{grid-template-columns:1fr}}@media(max-width:560px){.days,.steps{grid-template-columns:1fr}.quiz{padding:20px 18px}}"""
    page(
        "training",
        "Training: six reasons why two headcounts differ",
        "Real months, a practice quiz, a plan for the first 30 days and a cover plan for a reporting team.",
        body,
        "/training",
        ["training"],
        style=style,
    )
