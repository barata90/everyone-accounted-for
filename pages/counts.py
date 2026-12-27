"""Numbers about the project itself, counted in its files, so that no page can state an old one."""

import functools
import json
import re

import yaml

from people.paths import ROOT, SITE


def _count(pattern, *globs, base=ROOT):
    return sum(len(re.findall(pattern, f.read_text(), re.M)) for g in globs for f in sorted(base.glob(g)))


@functools.cache
def counts() -> dict:
    import openpyxl

    books = sorted((SITE / "files").glob("*.xlsx"))
    formulas = sum(1 for b in books for ws in openpyxl.load_workbook(b) for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("="))
    model = "powerbi/*.SemanticModel/definition/tables/*.tmdl"
    case = ROOT / "salesforce" / "force-app" / "main" / "default"
    boards = yaml.safe_load((ROOT / "workday" / "boards.yml").read_text())
    form = yaml.safe_load((ROOT / "power-platform" / "app" / "AskForANumber.pa.yaml").read_text())
    return {
        "report_pages": len(json.loads((SITE / "report" / "data" / "people.nusabi.json").read_text())["report"]["pages"]),
        "books": len(books), "formulas": formulas,
        "tables": len(list(ROOT.glob(model))), "measures": _count(r"^\tmeasure ", model), "pages": len(list(ROOT.glob("powerbi/*.Report/definition/pages/*/page.json"))),
        "reports": len(yaml.safe_load((ROOT / "workday" / "reports.yml").read_text())["reports"]), "fields": len(yaml.safe_load((ROOT / "workday" / "calculated-fields.yml").read_text())["fields"]),
        "boards": len(boards["boards"]), "metrics": len(boards["metrics"]),
        "flows": len(list((ROOT / "power-platform" / "solution" / "Workflows").glob("*.json"))), "lists": len(yaml.safe_load((ROOT / "power-platform" / "lists.yml").read_text())["lists"]), "screens": len(form["Screens"]),
        "sf_fields": len(list(case.glob("objects/Case/fields/*"))), "sf_rules": len(list(case.glob("objects/Case/validationRules/*"))), "sf_reports": len(list(case.glob("reports/*/*.report-meta.xml"))), "sf_tests": _count(r"^\s*@IsTest\s*\n\s*static|^\s*@IsTest static", "salesforce/apex/*.cls"),
        "script_tests": _count(r"^test\(", "tests/js/office-script.test.mjs"),
    }  # fmt: skip


@functools.cache
def flow_tests() -> int:
    """The number that pytest itself reports, with every variant."""
    import subprocess
    import sys

    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "tests/test_flows.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return sum("::" in line for line in out.splitlines())


WORDS = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
    "twenty",
]
word = lambda k: WORDS[k] if k < len(WORDS) else f"{k:,}"  # noqa: E731

if __name__ == "__main__":
    print(json.dumps(counts() | {"flow_tests": flow_tests()}, indent=1))
