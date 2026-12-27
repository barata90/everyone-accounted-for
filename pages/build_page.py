from .shell import code, hint, page


def write():
    body = f"""<div class="wrap intro"><h1>Build a report from two million records</h1><p class="lead">Type a question, or choose the fields yourself. The records are counted in your browser, and groups with fewer than ten people stay hidden.</p></div>
<div class="wrap"><form id="ask" class="askbar"><label for="question" class="sr">Your question</label><input id="question" autocomplete="off" placeholder="For example: why do people leave the Treasury?"><button class="btn main">Show me</button></form>
<div id="examples" class="chips" aria-label="Examples"></div><div id="talk" aria-live="polite"></div>
<div class="zones"><label class="field">Show<select id="measure"></select></label><label class="field">For each<select id="rows"></select></label><button type="button" class="btn small" id="swap" title="Swap rows and columns">Swap</button><label class="field">Split by<select id="cols"></select></label><label class="field">When<select id="when"></select></label>
<div class="field">Only for<span class="row" style="gap:8px"><select id="filter-field" aria-label="Field to filter"></select><select id="filter-value" aria-label="Value to keep" hidden></select><span id="filters" class="chips" style="margin:0"></span></span></div></div></div>
<section class="tight"><div class="wrap"><h2 id="title">People by department</h2><p id="definition" class="note" style="max-width:96ch"></p>
<div style="margin-top:18px">{hint("Click a number in the table.", "The card looks for what is special about this group.", ("#result tbody tr:nth-child(2) td[data-a]", "#result tbody tr:nth-child(5) td[data-a]", "#result tbody tr:nth-child(9) td[data-a]"))}</div>
<div class="with-answer"><div><p id="load" class="note" style="margin-bottom:10px">Loading the records.</p><div id="result"></div><p id="cut" class="note" style="margin-top:12px"></p><div class="row" style="margin-top:14px"><button type="button" class="btn small" id="csv">Download for Excel</button></div></div>
<div class="answer out" id="said" data-act="Click a number" aria-live="polite"><h2>One moment</h2><p>The database starts in the background. The page stays usable while it loads.</p></div></div></div></section>
<section class="soft"><div class="wrap"><h2>The same report in the tools of an HR team</h2><p style="margin:10px 0 18px;max-width:76ch">These texts follow the choices above. A colleague can build the report again in Workday, Power BI or a database, and get the same definition.</p>
<div class="tabs" role="tablist" aria-label="Tool"><button type="button" role="tab" aria-selected="true" aria-controls="as-workday" data-kind="workday">Workday</button><button type="button" role="tab" aria-selected="false" tabindex="-1" aria-controls="as-dax" data-kind="dax">Power BI measure</button><button type="button" role="tab" aria-selected="false" tabindex="-1" aria-controls="as-sql" data-kind="sql">Database query</button></div>
<div id="as-workday" role="tabpanel" class="panel"></div><div id="as-dax" role="tabpanel" class="panel" hidden><pre></pre></div><div id="as-sql" role="tabpanel" class="panel" hidden><pre></pre></div>
<button type="button" class="btn small" id="copy-recipe" style="margin-top:14px">Copy</button></div></section>
<section><div class="wrap two"><div><h2>Why it sometimes answers with a question</h2><p style="margin-top:12px">"Turnover by reason" sounds clear, but it cannot be calculated: people who are still here have no reason for leaving. "Who earns the most?" asks for a person, not for a group. In both cases a quick answer would be a wrong answer.</p><p style="margin-top:12px">So the page asks back, says why, and offers the closest reports. It also says every guess aloud, so you can correct it with one click.</p></div>
<div><h3>How it works</h3><p style="margin-top:8px">The question is read by fixed rules, not by a language model. The same words always give the same report, and {code("tests/js/ask.test.mjs", "34 example questions")} are tested with every change.</p><p style="margin-top:12px">Each record has twelve broad fields and no name. The publisher offers them to everybody. In a company these records would stay inside the HR system, and only the finished table would leave it.</p></div></div></section>"""
    style = """.askbar{display:flex;gap:10px}.askbar input{flex:1;min-width:0;min-height:60px;padding:10px 20px;border:2px solid var(--ink);border-radius:12px;font-size:20px}.askbar .btn{min-height:60px;padding:10px 28px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.chip{padding:7px 13px 8px;border:1.5px solid var(--line-2);border-radius:20px;background:#fff;font-size:15.5px;line-height:1.2;cursor:pointer}.chip:hover{border-color:var(--ink)}
.back{margin:16px 0;padding:18px 22px;background:var(--peach-2);border-radius:12px}.back .row{margin-top:12px}.guesses{margin:14px 0 6px;padding-left:20px;font-size:16.5px}.guesses li{margin:4px 0}
.zones{display:flex;flex-wrap:wrap;gap:16px 20px;align-items:end;margin-top:22px;padding:18px 20px 20px;background:var(--mist);border-radius:14px}
.grid th[scope=row]{font-weight:520;padding:9px 14px 9px 0;border-bottom:1px solid var(--line);max-width:340px}.grid td{padding:9px 10px;white-space:nowrap}.grid td[data-a]{cursor:pointer}.grid td[data-a]:hover,.grid td.on{box-shadow:inset 0 0 0 2px var(--ink);border-radius:4px}.grid .bar{width:52%;padding:9px 0}.grid .bar i{display:block;height:18px;border-radius:0 4px 4px 0;min-width:2px}.grid .bar:hover,.grid .bar.on{box-shadow:none}.grid tfoot th[scope=row],.grid tfoot td{border-top:2px solid var(--ink);border-bottom:0;font-weight:680}.few{color:var(--ink-3);font-style:normal}.zero{color:var(--ink-3)}
.grid thead th{vertical-align:bottom}.cross{font-size:15.5px}.cross th.r{padding-left:10px;padding-right:10px;max-width:130px}.cross td.r{padding:9px 10px}.dense{font-size:14px}.dense td.r{padding:8px 5px}.dense th.r{padding-left:5px;padding-right:5px}.dense th[scope=row]{max-width:118px;padding-right:8px;line-height:1.25}#result[aria-busy]{opacity:.55}
.tabs{display:flex;flex-wrap:wrap;gap:4px}.tabs button{padding:11px 18px;border:0;border-radius:10px 10px 0 0;background:none;font-weight:600;cursor:pointer}.tabs button[aria-selected=true]{background:#fff}.panel{padding:16px 22px 20px;background:#fff;border-radius:0 12px 12px 12px;max-width:980px}.panel pre{background:none;padding:6px 0;white-space:pre-wrap}.panel th{width:240px;border-bottom:1px solid var(--line);font-weight:600}
@media(max-width:640px){.askbar{flex-wrap:wrap}.askbar .btn{flex:1}.zones .field{flex:1 1 42%}.grid .bar{width:30%}.grid th[scope=row]{max-width:150px;font-size:15px}}"""
    page(
        "build",
        "Build a report from two million real staff records",
        "Ask in plain English or choose the fields. The report is counted in your browser, explained in words, and written for Workday, Power BI and SQL.",
        body,
        "/build",
        ["build"],
        style=style,
    )
