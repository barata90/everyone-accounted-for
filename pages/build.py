"""Writes every page of the site.

python -m pages.build
"""

import importlib
import sys

from . import words

PAGES = [
    "start",
    "check",
    "build_page",
    "desk",
    "privacy",
    "training",
    "skills",
    "tests_page",
    "better",
    "calendar_page",
    "systems",
    "plan",
    "nusabi_page",
    "downloads",
    "method",
    "missing",
]


def main(names: list[str]) -> None:
    words.write()
    for name in names or PAGES:
        importlib.import_module(f"pages.{name}").write()
        print(name, "written")


if __name__ == "__main__":
    main(sys.argv[1:])
