"""The Workday designs as one Excel file, for colleagues who type them in. Written from the files in the folder workday."""

import yaml
from openpyxl import Workbook

from people.paths import ROOT

from .style import fill, head, lines, printing, put, save, title, widths


def load(name):
    return yaml.safe_load((ROOT / "workday" / f"{name}.yml").read_text())


def text(v):
    return "\n".join(map(str, v)) if isinstance(v, list) else {True: "Yes", False: "No", None: ""}.get(v, v) if not isinstance(v, str) else v


def write():
    reports, fields, boards, settings = load("reports"), load("calculated-fields")["fields"], load("boards"), load("settings")["reasons"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Reports"
    title(ws, "Thirteen report designs for Workday Report Writer", "One line for each report. Type them in from left to right. The names follow Workday's public guides.")
    cols = [("Report", "name", 30), ("The question it answers", "question", 40), ("Type", "type", 12), ("Data source", "data_source", 30), ("Business object", "primary_business_object", 22), ("Rows or fields", "rows", 34), ("Columns", "columns", 24),
            ("Numbers", "summaries", 34), ("Calculated fields", "calculated", 28), ("Prompts", "prompts", 34), ("Filters", "filters", 36), ("Security domain", "domain", 36), ("When it runs", "schedule", 32), ("Note", "note", 44)]  # fmt: skip
    head(ws, 4, [c[0] for c in cols])
    for r, x in enumerate(reports["reports"], 5):
        for c, (_, key, _) in zip("ABCDEFGHIJKLMN", cols, strict=True):
            v = x.get(key) or (x.get("fields") or x.get("sub_reports") if key == "rows" else None)
            put(ws, f"{c}{r}", text(v), wrap=True, bold=c == "A")
        ws.row_dimensions[r].height = 15 * max(3, *(str(ws[f"{c}{r}"].value or "").count("\n") + 1 for c in "FGHIJK")) + 4
    end = 4 + len(reports["reports"])
    lines(ws, 5, end, len(cols), height=None)
    put(ws, f"A{end + 2}", reports["security_note"], color="564569")
    put(ws, f"A{end + 3}", reports["small_groups"], color="564569")
    widths(ws, *(c[2] for c in cols))
    ws.freeze_panes = "B5"

    ws = wb.create_sheet("Calculated fields")
    title(ws, "Fifteen calculated fields, each with a test", "A field may be used only after its test case came out as written.")
    head(ws, 4, ["Field", "Business object", "Function", "Setup", "The test case", "Test passed?"])
    for r, x in enumerate(fields, 5):
        for c, k in zip("ABCDE", ("name", "object", "function", "setup", "test"), strict=True):
            put(ws, f"{c}{r}", x[k], wrap=True, bold=c == "A")
        ws[f"F{r}"].fill = fill("FFFF99")
        ws.row_dimensions[r].height = 34
    lines(ws, 5, 4 + len(fields), 6, height=None)
    widths(ws, 26, 18, 26, 66, 58, 14)
    ws.freeze_panes = "B5"

    ws = wb.create_sheet("Discovery boards")
    title(ws, "Two discovery boards", "What to drag where.")
    head(ws, 4, ["Board", "Sheet", "Picture", "Type", "What goes where"])
    r = 5
    for b in boards["boards"]:
        for s in b["sheets"]:
            for v in s["vizzes"]:
                for c, x in zip("ABCDE", (b["name"], s["name"], v["title"], v["type"], "\n".join(f"{k}: {z}" for k, z in v["drop_zones"].items())), strict=True):
                    put(ws, f"{c}{r}", x, wrap=True, bold=c == "C")
                ws.row_dimensions[r].height = 15 * max(1, len(v["drop_zones"])) + 6
                r += 1
    lines(ws, 5, r - 1, 5, height=None)
    put(ws, f"A{r + 1}", "How to build a board", bold=True, size=12)
    for i, step in enumerate(boards["steps"], 1):
        put(ws, f"A{r + 1 + i}", f"{i}. {step}")
    widths(ws, 24, 20, 30, 16, 92)
    ws.freeze_panes = "A5"

    ws = wb.create_sheet("Metrics")
    title(ws, "Six metrics, and what to do when one is not good", "The targets are examples. Agree on them with the people who act on them.")
    head(ws, 4, ["Metric", "Calculation", "Target", "Good", "What to do when it is not"])
    for r, x in enumerate(boards["metrics"], 5):
        for c, k in zip("ABCDE", ("name", "calculation", "target", "good", "act"), strict=True):
            put(ws, f"{c}{r}", x[k], wrap=True, bold=c == "A")
    lines(ws, 5, 10, 5, height=26)
    widths(ws, 26, 26, 24, 26, 60)

    ws = wb.create_sheet("Why two numbers differ")
    title(ws, "Six reasons, and the setting that decides", "Look here first when two reports show different headcounts.")
    head(ws, 4, ["Reason", "Setting or prompt in Workday", "Why it matters"])
    names = {
        "moved": "People moved to another unit",
        "late": "A file arrived incomplete or late",
        "unsent": "Leaving records were not entered",
        "lastday": "They left on the last day of the month",
        "corrected": "The number was corrected later",
        "definition": "Two definitions of who counts",
    }
    for r, (k, x) in enumerate(settings.items(), 5):
        for c, v in zip("ABC", (names[k], x["setting"], x["why"]), strict=True):
            put(ws, f"{c}{r}", v, wrap=True, bold=c == "A")
    lines(ws, 5, 10, 3, height=36)
    widths(ws, 40, 74, 80)
    for ws in wb:
        printing(ws, repeat=4)
    wb["Reports"].sheet_properties.tabColor = "553CAC"
    wb["Calculated fields"].sheet_properties.tabColor = "09A198"
    save(wb, "report-designs.xlsx", "Workday report designs")


if __name__ == "__main__":
    write()
