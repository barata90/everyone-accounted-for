from .shell import code, hint, load, n, page, table


def write():
    c = load("checks")
    word = {"publish": '<span class="pill ok">Publish</span>', "note": '<span class="pill note">Note</span>', "hold": '<span class="pill hold">Stop</span>'}
    names = {
        "adds_up": "the sum was off",
        "emptied": "units lost many people",
        "records": "leaving records were missing",
        "twice": "people were counted twice",
        "codes": "unknown unit codes",
        "fields": "fields were empty",
    }
    later = {
        "202509": "Not corrected. The gap closed one month later: most people who left had their last day on 30 September.",
        "202510": "The other side of September. Together the two months add up.",
        "202606": "Right. The release notes say that about 83,000 records were missing. A second version brought 77,743 of them back.",
        "202609": "Right. The release notes confirm about 10,000 missing Army records. 6,581 people were back in October.",
        "202608": "The missing leaving records are still open.",
        "202610": "Still open.",
        "202605": "Still in the file today.",
    }
    label = lambda m: f"{['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][int(m[4:]) - 1]} {m[:4]}"  # noqa: E731
    rows = [
        [
            f'<button type="button" class="link nowrap" data-jump="{r["month"]}">{label(r["month"])}</button>',
            n(r["head"]),
            word[r["decision"]],
            ", ".join(names[f["check"]] for f in r["found"]).capitalize() or "Nothing",
            later.get(r["month"], ""),
        ]
        for r in c["first"]
    ]
    body = f"""<div class="wrap intro"><h1>Does this month add up?</h1><p class="lead">Choose a month since July 2011, a department or a unit. The page shows where every person went, decides whether the number can go out, and writes the note and the question to the unit.</p></div>
<div class="wrap"><div class="choices"><label class="field">Month<span class="row tight-row"><button type="button" class="btn small" data-go="-1" aria-label="One month earlier">Earlier</button><select id="month"></select><button type="button" class="btn small" data-go="1" aria-label="One month later">Later</button></span></label>
<label class="field">Department<select id="dept"></select></label><label class="field">Unit<input id="unit" list="unit-list" placeholder="Type a name, for example Census" autocomplete="off"><datalist id="unit-list"></datalist></label><button type="button" class="btn small" id="clear" hidden>Show everybody</button></div></div>
<section class="tight"><div class="wrap"><h2 id="title">Everybody</h2><p id="change" class="note"></p>
<div style="margin-top:18px">{hint("Click a bar.", "The card explains the number and says what to do.", ("#walk [aria-label^=Gone]", "#walk [aria-label^=Missing]", "#walk [aria-label^=Left]"))}</div>
<div class="with-answer"><div><div id="walk"></div><p id="scale" class="note" style="margin-top:10px"></p></div><div class="answer miss" id="said" data-act="Click a bar" aria-live="polite"><h2>&nbsp;</h2></div></div></div></section>

<section class="soft"><div class="wrap"><div id="decision" class="verdict"></div>
<div style="margin-top:22px">{hint("Click a check.", "The card shows the rule, the reason for it, and what it found in this month.", ("#checks li:nth-child(2) button", "#checks li:nth-child(3) button", "#checks li:nth-child(5) button"))}</div>
<div class="with-answer"><div><ul id="checks" class="checks"></ul></div><div class="answer" id="rule" data-act="Click a check" aria-live="polite"><h2>&nbsp;</h2></div></div>
<h3 style="margin-top:34px">The note that goes under the number</h3><p class="paper" id="note"></p><button type="button" class="btn small" id="copy-note">Copy the note</button></div></section>

<section><div class="wrap two"><div><h2 id="units-title">Units with the most open questions</h2><div style="margin-top:14px">{hint("Click a unit.", "The top of this page then shows and explains its own balance.")}</div><div class="scroll"><table id="units" class="folds"></table></div></div>
<div><h2>The question to the unit</h2><p class="note" style="margin:8px 0 14px">It changes with the month and the unit that you choose.</p><pre class="paper" id="message"></pre><button type="button" class="btn small" id="copy-message">Copy the message</button></div></div></section>

<section class="soft"><div class="wrap"><h2>Who changed unit</h2><p id="moves-text" class="note" style="margin:10px 0 18px"></p>{hint("Click a bar.", "The line below explains the move.")}<div id="moves"></div><p id="moves-said" class="said" aria-live="polite"></p></div></section>

<section><div class="wrap"><h2>All months since July 2011</h2><p class="note" style="margin:10px 0 18px">The line shows the difference between the file and its records, as a share of headcount. Orange points need a note, red points are stopped.</p>{hint("Click a point.", "The whole page then opens and explains this month.")}<div id="history"></div><p id="history-said" class="said" aria-live="polite"></p></div></section>

<section class="soft"><div class="wrap"><h2>Would the checks have helped on the day?</h2><p style="margin:10px 0 20px;max-width:76ch">The publisher keeps every old version of its files. So I could run the checks on the numbers as they were on the first day, and compare the decision with what became known later. In {c["numbers"]["months"]} months the checks stop {c["count"]["hold"]} and ask for a note in {c["count"]["note"]}.</p>
{table(["Month", "First number", "Decision that day", "Why", "What became known later"], rows, right=(1,))}
<p class="note" style="margin-top:18px">One miss: about 1,700 joining and leaving records of the Defense Logistics Agency were not in the September file, and no check saw it, because the rule looks at whole departments. The limits are in {code("people/checks.py")}.</p></div></section>"""
    style = """.choices{display:flex;flex-wrap:wrap;gap:16px 22px;align-items:end}.choices .field:nth-child(3){flex:1 1 300px;max-width:420px}.tight-row{gap:8px;flex-wrap:nowrap}.tight-row select{min-width:0}
.checks{list-style:none;border-top:2px solid var(--ink)}.checks li{border-bottom:1px solid var(--line-2)}.checks button{display:grid;grid-template-columns:74px 1fr;gap:16px;width:100%;padding:14px 8px;border:0;background:none;text-align:left;cursor:pointer;line-height:1.42}.checks button:hover{background:rgb(255 255 255/.7)}.checks button[aria-pressed=true]{background:#fff;box-shadow:inset 0 0 0 1.5px var(--ink);border-radius:8px}.checks .pill{justify-self:start;align-self:start}.pill.hold{background:var(--miss);color:#fff}.checks .pill.ok{background:var(--in-soft)}
.nowrap{white-space:nowrap}td small{color:var(--ink-3);font-size:15px}
@media(max-width:640px){.choices .field{flex:1 1 100%;min-width:0}.tight-row{min-width:0}.tight-row select{flex:1 1 0;width:0}}"""
    page(
        "check",
        "Headcount check: does this month add up?",
        "Choose a month and a unit. See where every person went, whether the number can be published, and the text for the note.",
        body,
        "/check",
        ["check"],
        style=style,
    )
