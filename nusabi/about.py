"""Counts what NusaBI can do, in its own code, for the page about it.

python -m nusabi.about path/to/NusaBI tests browser-tests kinds-before
"""

import json
import re
import sys
from pathlib import Path

from people.paths import ROOT


def main(folder: str, tests: str, browser: str, before: str) -> None:
    app = Path(folder)
    kinds = re.findall(r"^\s{2}(\w+): \{", (app / "src/visuals/registry.ts").read_text(), re.M)
    functions = set(re.findall(r"`([A-Z][A-Z0-9.]+)\(", (app / "docs/MEASURES.md").read_text()))
    visuals = len([k for k in kinds if k not in ("defaultSize", "text", "button")])
    about = {"visuals": visuals, "functions": len(functions), "tests": int(tests), "browser": int(browser), "added": visuals - int(before)}
    (ROOT / "nusabi" / "about.json").write_text(json.dumps(about, indent=2) + "\n")
    print(about)


if __name__ == "__main__":
    main(*sys.argv[1:5])
