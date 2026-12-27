"""Where things are kept. Raw files stay outside the repository, because they are large and public."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(os.environ.get("PEOPLE_RAW", ROOT / "raw"))  # the publisher's files, about 37 GB with all versions
WORK = Path(os.environ.get("PEOPLE_WORK", ROOT / "work"))  # matched records, never published
DATA = ROOT / "site" / "public" / "data"  # small results, kept in the repository and shown on the site
SITE = ROOT / "site" / "public"
SMALLEST = 10  # a group with fewer people is never shown
