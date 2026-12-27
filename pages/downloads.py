"""Everything that people can take home, with the size and the reader of each file."""

from people.paths import SITE

from .shell import folder, page, table

FILES = [
    ("For leaders and HR partners", [
        ("headcount-pack.xlsx", "Monthly headcount pack", "Choose a unit and a month. Table, chart, note and the units to ask first."),
        ("user-guide.docx", "User guide", "How to read the reports, with pictures. Five pages."),
        ("word-list.docx", "Word list", "28 words with one meaning each, from headcount to turnover."),
    ]),
    ("For the reporting team", [
        ("compare-two-lists.xlsx", "Compare two lists", "Paste last month and this month of your own staff list. Every difference gets a reason."),
        ("runbook.docx", "Guide for the monthly work", "The month step by step, the question desk, and what to do when something breaks."),
        ("test-script.xlsx", "Test script", "21 tests for a new report, with a decision at the end."),
        ("report-designs.xlsx", "Report designs for Workday", "Thirteen designs, fifteen calculated fields, boards and metrics."),
        ("training-deck.pptx", "Training slides", "One hour about the six reasons, with notes for the trainer and three real cases."),
    ]),
    ("For the people who run the systems", [
        ("power-bi-project.zip", "Power BI project", "Open the file with the ending .pbip in Power BI Desktop. The data comes from this site."),
        ("power-platform-solution.zip", "Power Platform solution", "Three flows and nine settings. The lists and the form are in the repository."),
        ("salesforce-package.zip", "Salesforce package", "Fields, rules, queue, reports and code for the question desk."),
        ("excel-tools.zip", "Office Script and Power Query", "The comparison of two lists, for a flow or for a refresh button."),
    ]),
]  # fmt: skip


def size(name: str) -> str:
    kb = (SITE / "files" / name).stat().st_size / 1000
    return f"{kb / 1000:.1f} MB" if kb >= 1000 else f"{max(1, round(kb))} KB"


def write():
    parts = "".join(
        f'<h2 style="margin:{44 if i else 8}px 0 14px">{title}</h2>'
        + table(["File", "What it is for", "Size"], [[f'<a href="/files/{f}" download><b>{name}</b></a>', what, size(f)] for f, name, what in files], right=(2,))
        for i, (title, files) in enumerate(FILES)
    )
    body = f"""<div class="wrap intro"><h1>Take it with you</h1><p class="lead">All files are free to use and to change. None of them holds data about single people, a macro or a link to another file.</p></div>
<div class="wrap" style="padding-bottom:70px">{parts}<p style="margin-top:34px;max-width:78ch">Privacy note, message templates and the plan for 90 days are {folder("docs", "text files in the repository")}. The whole project, with all data that the pages use, is {folder("", "on GitHub")}.</p></div>"""
    page(
        "downloads",
        "Downloads",
        "Excel files, guides, training slides, a Power BI project, a Power Platform solution and a Salesforce package. Free to use and to change.",
        body,
        "/downloads",
    )
