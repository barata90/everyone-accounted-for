"""The reasons, in one file that every page reads: name, meaning, what to do, and the Workday setting that belongs to it."""

import json

import yaml

from nusabi.tables import REASONS
from people.balance import SIGNS
from people.paths import DATA, ROOT

COLOUR = {"Headcount": "stay", "Joined": "in", "Left": "out", "Moved": "move", "Not explained": "miss", "Small numbers": "small"}
SETTING = {
    "moved_in": "moved",
    "moved_out": "moved",
    "missing": "late",
    "back": "late",
    "gone": "unsent",
    "here": "unsent",
    "last_day": "lastday",
    "twice": "late",
    "untwice": "corrected",
    "away": "definition",
}


def write() -> dict:
    settings = yaml.safe_load((ROOT / "workday" / "settings.yml").read_text())["reasons"]
    out = {}
    for name, order, kind, column, meaning, todo in REASONS:
        out[column] = {"name": name, "order": order, "kind": kind, "color": COLOUR[kind], "sign": SIGNS.get(column, 1), "meaning": meaning, "todo": todo}
        if column in SETTING:
            out[column] |= {"setting": settings[SETTING[column]]["setting"], "setting_why": settings[SETTING[column]]["why"]}
    (DATA / "reasons.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(len(write()), "reasons")
