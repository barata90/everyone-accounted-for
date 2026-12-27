"""The publisher's own totals, copied from its dashboard on 27 December 2026. The tests compare my numbers with them."""

from __future__ import annotations

import csv
import re

from .paths import ROOT
from .results import save

FOLDER = ROOT / "sources" / "publisher"
DEFENSE = ["Navy", "Army", "Air Force", "Other defense"]
NAMES = {"DEPARTMENT OF WAR": "Defense, all four", "DEPARTMENT OF VETERANS AFFAIRS": "Veterans Affairs", "DEPARTMENT OF HOMELAND SECURITY": "Homeland Security", "DEPARTMENT OF JUSTICE": "Justice",
         "DEPARTMENT OF THE TREASURY": "Treasury", "DEPARTMENT OF AGRICULTURE": "Agriculture", "DEPARTMENT OF HEALTH AND HUMAN SERVICES": "Health", "DEPARTMENT OF THE INTERIOR": "Interior",
         "DEPARTMENT OF TRANSPORTATION": "Transportation", "SOCIAL SECURITY ADMINISTRATION": "Social Security", "DEPARTMENT OF COMMERCE": "Commerce", "NATIONAL AERONAUTICS AND SPACE ADMINISTRATION": "Space (NASA)",
         "DEPARTMENT OF ENERGY": "Energy", "ENVIRONMENTAL PROTECTION AGENCY": "Environment", "DEPARTMENT OF LABOR": "Labor", "DEPARTMENT OF STATE": "State", "GENERAL SERVICES ADMINISTRATION": "General Services",
         "DEPARTMENT OF HOUSING AND URBAN DEVELOPMENT": "Housing", "SMALL BUSINESS ADMINISTRATION": "Small Business", "NUCLEAR REGULATORY COMMISSION": "Nuclear Regulation", "DEPARTMENT OF EDUCATION": "Education",
         "OFFICE OF PERSONNEL MANAGEMENT": "Personnel Management"}  # fmt: skip


def rows(name: str) -> list[tuple[str, int]]:
    with (FOLDER / name).open() as f:
        return [(r[0], int(re.sub(r"\D", "", r[1]))) for r in list(csv.reader(f))[1:] if len(r) > 1 and r[1].strip()]


def run(say=print) -> dict:
    departments: dict[str, int] = {}
    for name, count in rows("workforce-size-and-composition-federal-workforce-by-agency-and-occupation.csv"):
        key = NAMES.get(name, "Small agencies")
        departments[key] = departments.get(key, 0) + count
    ages = {{"<20": "Under 20", "65+": "65 and over"}.get(k, k): v for k, v in rows("demographics-employees-by-age.csv")}
    education = dict(zip(["High school or less", "Some college or associate degree", "Bachelor degree", "Master or professional degree", "Doctorate", "Not reported"],
                         [v for _, v in rows("demographics-employees-by-education-level.csv")], strict=True))  # fmt: skip
    out = {"month": "202610", "total": sum(departments.values()), "department": departments, "age": ages, "education": education}
    save("official", out)
    say(f"publisher's totals: {out['total']:,} people, {len(departments)} departments")
    return out
