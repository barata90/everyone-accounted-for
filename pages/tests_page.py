from .shell import code, hint, page


def write():
    body = f"""<div class="wrap intro"><h1>Break it on purpose, before a user does</h1><p class="lead">This is the test script for a new or changed report. It runs here, on two million real records, while you watch. Add a fault and see which test finds it.</p></div>
<div class="wrap"><fieldset class="faults"><legend>Add a fault</legend><div id="faults"></div></fieldset><p style="margin-top:20px"><button type="button" class="btn main" id="run">Run all tests</button></p>
<div style="margin-top:28px">{hint("Click a test.", "The card says what it checks, and what to do when it fails.", ("#tests tbody tr:nth-child(3)", "#tests tbody tr:nth-child(6)", "#tests tbody tr:nth-child(9)"))}</div>
<div class="with-answer"><div><div class="scroll"><table id="tests" class="folds"></table></div></div><div class="answer out" id="said" data-act="Click a test" aria-live="polite"><h2>&nbsp;</h2></div></div></div>
<section class="soft" style="margin-top:56px"><div class="wrap two"><div><h2>What only a person can test</h2><p style="margin-top:12px">A report can be correct and still be useless. These four tests need a human being, best of all one who has never seen the report.</p><ol id="hand" class="hand"></ol></div>
<div><h2>The decision</h2><div id="verdict" class="verdict v-note" style="margin-top:18px"></div><label class="field" style="margin-top:24px">Tester<input id="tester" autocomplete="off" placeholder="Name or role"></label><label class="field" style="margin-top:14px">Remark<input id="remark" autocomplete="off" placeholder="What the next tester should know"></label><button type="button" class="btn" id="record" style="margin-top:18px">Download the test record</button></div></div></section>
<section><div class="wrap two"><div><h2>How I write a test case</h2><p style="margin-top:12px">I start with the user, not with the system: what does this person expect to see, and what would make them lose trust? Then I write the smallest question that answers it with yes or no.</p><p style="margin-top:12px">Every test has the same five parts: a number, one sentence, what I expect, what I found, and what to do when it fails. A test without the last part only makes people nervous.</p></div>
<div><h3>Also tested with every change</h3><p style="margin-top:8px">The same rules run by machine whenever the code changes: the reading of questions, the rule for small groups, the balance of every month, the Power BI model with Microsoft's own library, and every page of this site on three screen sizes. The results are public: {code(".github/workflows/checks.yml", "the list of checks")}.</p><p style="margin-top:12px"><a href="/files/test-script.xlsx">The test script as an Excel file</a>, with an empty version for the next report.</p></div></div></section>"""
    style = """.faults{border:0;padding:0;margin:0}#faults{display:flex;flex-wrap:wrap;gap:10px}.faults legend{font-weight:640;margin-bottom:10px}.faults label{display:flex;gap:10px;align-items:center;padding:10px 14px;border:1.5px solid var(--line-2);border-radius:10px;cursor:pointer;font-weight:540;font-size:16.5px}.faults label:has(:checked){border-color:var(--ink);background:var(--peach-2)}
#tests small{color:var(--ink-3);font-size:15px}#tests td:nth-child(3),#tests td:nth-child(4){max-width:200px;font-size:16px}.pill.stop{background:var(--miss);color:#fff}.hand{list-style:none;margin-top:18px;border-top:2px solid var(--ink)}.hand li{display:grid;grid-template-columns:1fr auto;gap:10px 24px;align-items:center;padding:16px 0;border-bottom:1px solid var(--line-2)}.hand b{font-weight:640}.hand p{font-size:16px;color:var(--ink-2);margin-top:3px}@media(max-width:640px){.hand li{grid-template-columns:1fr}}"""
    page(
        "tests",
        "Tests before release: break it on purpose",
        "Seventeen tests for a report on two million real records, run in your browser. Add a fault and see which test finds it.",
        body,
        "/tests",
        ["tests"],
        style=style,
    )
