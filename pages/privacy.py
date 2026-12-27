from .shell import code, hint, page

ROLES = ["Leader", "Line manager", "HR partner", "Payroll", "Reporting team", "Outside the company"]
DATA = [
    ("Headcount and turnover", "ggyggg", ["Needs totals to plan.", "Knows the team anyway, and sees the numbers of other teams as totals.", "Works with single cases every day.", "Needs totals to check the pay run.", "Sees records while checking them, but reports groups only.", "Only what the company publishes."]),
    ("Pay", "gyyygn", ["Pay by job and grade is enough for a decision.", "For the own team, at the time of the pay review, and only in the system.", "For the people in their area.", "This is their work.", "Needs it for checks in a separate, protected area. Reports groups only.", "Nobody outside needs the pay of employees."]),
    ("Performance rating", "gyyngn", ["The spread of ratings, not single names.", "For the own team.", "For the people in their area.", "Not needed to pay correctly. The result of the pay review is enough.", "To check that the numbers are complete. Reports groups only.", "No."]),
    ("Health and absence reasons", "nnynnn", ["No decision needs it.", "May know that somebody is away, not why.", "Only the specially named partner.", "Needs the number of days, not the reason.", "Reports the number of days as a total. The reason stays in the HR case system.", "No."]),
    ("Home address, bank account", "nnnynn", ["No decision needs it.", "No.", "Can ask the employee to correct it, but does not need to see it.", "Needed to pay and to send the tax form.", "Never part of a report. If it arrives by mistake, delete it and tell the sender.", "No."]),
]  # fmt: skip


def write():
    mark = {"y": "Yes", "g": "As a group", "n": "No"}
    head = "".join(f'<th scope="col">{r}</th>' for r in ROLES)
    rows = "".join(
        f'<tr><th scope="row">{field}</th>'
        + "".join(
            f'<td class="m-{a}" data-a="{a}" data-r="{r}" data-f="{field.lower()}" data-w="{w}" tabindex="0">{mark[a]}</td>' for a, r, w in zip(marks, ROLES, why, strict=True)
        )
        + "</tr>"
        for field, marks, why in DATA
    )
    checks = [
        "I know who asked, and for which decision.",
        "The person may see this data. If I am not sure, I asked the data owner.",
        "Every column is needed. The others are gone.",
        "No group has fewer than ten people, and no hidden number can be worked out from a total.",
        "Names, employee numbers and exact dates are gone, also from hidden sheets, filters and file properties.",
        "The file goes to a folder with access rights, not into a mail.",
        "I wrote down what I sent, to whom, and when it will be deleted.",
        "I read the name in the address line once more.",
    ]
    body = f"""<div class="wrap intro"><h1>A file without names can still point to one person</h1><p class="lead">This is the workforce of two million people again. Choose what somebody already knows about a colleague, and see how many people can then be found.</p></div>
<div class="wrap with-answer"><div>{hint("Choose a fact about a person.", "The card counts how many people it gives away.", ("#facts label:nth-of-type(3) input", "#facts label:nth-of-type(4) input", "#facts label:nth-of-type(5) input"))}<fieldset class="facts" id="facts"></fieldset><div id="crowd" style="margin-top:22px"></div><p class="key" style="margin-top:14px"><span><i class="tag c-miss"></i>The only one with these facts</span><span><i class="tag c-move"></i>In a group under ten</span><span><i class="tag c-stay"></i>In a larger group</span></p><p class="note" style="margin-top:8px">One hundred badges stand for all employees. Counted from the public file of October 2026, for all 256 combinations of these eight facts.</p></div><div class="answer miss" id="said" data-act="Choose a fact" aria-live="polite"><h2>&nbsp;</h2></div></div>

<section class="soft" style="margin-top:56px"><div class="wrap two"><div><h2>One hidden number is not hidden</h2><p style="margin-top:12px">This office is invented, so nobody is harmed. The youngest group is small, and the report hides it. Can you still work out the number?</p><div class="scroll" style="max-width:420px;margin-top:16px"><table id="small"></table></div></div>
<div><form id="guess" class="row" style="align-items:end"><label class="field">People under 30<input type="number" min="0" max="162" inputmode="numeric" style="width:150px"></label><button class="btn main">Check</button></form><p id="guess-said" class="said" aria-live="polite"></p><button type="button" class="btn" id="second" aria-pressed="false" style="margin-top:14px">Hide a second group</button><p class="note" style="margin-top:16px">The same rule works in the <a href="/build">report builder</a> and in the files of the <a href="/report">dashboard</a>. It is tested with every change: {code("tests/js/model.test.mjs", "the tests")}.</p></div></div></section>

<section id="access"><div class="wrap"><h2>Who may see what</h2><p style="margin:10px 0 20px;max-width:76ch">A proposal to start the talk with the privacy office, not a rule that fits every company.</p>{hint("Click a box.", "The line below the table gives the reason.")}<div class="scroll"><table id="matrix"><thead><tr><th scope="col">Data</th>{head}</tr></thead><tbody>{rows}</tbody></table></div><p id="matrix-said" class="said" aria-live="polite">Give access to groups of people with the same role, never to single names. When somebody changes the job, the access changes by itself.</p></div></section>

<section class="soft" id="requests"><div class="wrap"><h2>Would you send it?</h2><p style="margin:10px 0 6px;max-width:76ch">Seven requests that every reporting team knows. Choose what you would do, then read what I would do, and why.</p><p id="score" class="note" aria-live="polite"></p><ol id="cases" class="cases"></ol></div></section>

<section><div class="wrap two"><div><h2>Before I send a file</h2><ol class="before">{"".join(f"<li>{c}</li>" for c in checks)}</ol></div>
<div><h2>When something goes wrong</h2><p style="margin-top:12px">Tell the privacy office first, on the same day. Then write down what was sent, to whom and when, and ask the receiver to delete it. The law gives little time:</p>
<table class="folds" style="margin-top:14px"><tbody><tr><th scope="row">Malaysia</th><td>Since June 2025 the Commissioner must know within 72 hours, and the people within seven days when the harm can be large. <a href="https://www.rajahtannasia.com/viewpoints/launch-of-the-personal-data-protection-guidelines-for-mandatory-data-breach-notification-and-data-protection-officer-appointment/">Guideline</a></td></tr><tr><th scope="row">European Union</th><td>The authority must know within 72 hours, unless there is no real risk for the people. <a href="https://eur-lex.europa.eu/eli/reg/2016/679/oj">Articles 33 and 34</a></td></tr><tr><th scope="row">Indonesia</th><td>The people and the authority must know within three times 24 hours. <a href="https://pasal.id/peraturan/uu/uu-no-27-tahun-2022/pasal-46">Article 46</a></td></tr></tbody></table>
<p class="note" style="margin-top:14px">I am not a lawyer. The privacy office of the company decides, and this table only shows why the first call cannot wait.</p></div></div></section>

<section class="soft" id="site"><div class="wrap two"><div><h2>What this site does with data</h2></div><div><p>The staff records are public and without names. I still put small groups together before I write any file, because a file can be opened without this site. The report builder reads broad fields only: age groups, bands of service, no exact dates.</p><p style="margin-top:12px">The site sets no cookies and counts no visitors. Your quiz answers and test results stay on your device. The rule for small groups is one short file: {code("people/privacy.py")}. {code("docs/privacy-note.md", "The privacy note")} is ready for a team to adapt.</p></div></div></section>"""
    style = """.facts{border:0;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px 18px}.facts label{display:flex;gap:10px;align-items:center;padding:11px 14px;border:1.5px solid var(--line-2);border-radius:10px;cursor:pointer;font-weight:560}.facts label:has(:checked){border-color:var(--ink);background:var(--peach-2)}
#matrix th[scope=row]{font-weight:600;min-width:170px}#matrix td{cursor:pointer;white-space:nowrap;padding:11px 14px 11px 0}#matrix td::before{content:'';display:inline-block;width:12px;height:12px;margin-right:9px;border-radius:3px;vertical-align:-1px}#matrix .m-y::before{background:var(--in)}#matrix .m-g::before{background:linear-gradient(90deg,var(--in) 50%,transparent 50%);box-shadow:inset 0 0 0 1.5px var(--in)}#matrix .m-n::before{box-shadow:inset 0 0 0 1.5px var(--ink-3)}#matrix td:hover,#matrix td.on{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px}
.cases{list-style:none;margin-top:18px;border-top:2px solid var(--ink)}.cases li{padding:20px 0;border-bottom:1px solid var(--line-2)}.cases li>p:first-child{font-size:19px;font-weight:560;max-width:80ch;margin-bottom:12px}.cases .verdict{max-width:92ch}
.before{margin:16px 0 0 22px}.before li{padding:7px 0 7px 6px}"""
    page(
        "privacy",
        "Privacy: a file without names can still point to one person",
        "See how few facts are enough to find a person, why one hidden number is not hidden, and decide on seven real-life requests.",
        body,
        "/privacy",
        ["privacy"],
        style=style,
    )
