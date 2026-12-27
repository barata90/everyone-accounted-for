"""The publisher's monthly files: which ones exist, which version is newest, and how to fetch them.

Every month has three files: employees on the last day of the month, people who joined, people who left.
A month can be published again. The old versions stay available, so it is possible to see what a report
would have shown on the day it first came out.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import requests

from .paths import RAW

SERVICE = "https://data.opm.gov/api/v1/files"
KINDS = ("employment", "accessions", "separations")


@dataclass(frozen=True)
class File:
    kind: str
    month: str  # 202610
    version: int
    newest: bool
    published: str

    @property
    def path(self) -> Path:
        return RAW / "files" / f"{self.kind}_{self.month}_{self.version}.parquet"

    @property
    def address(self) -> str:
        return f"{SERVICE}/{self.kind}/{self.month[:4]}/{self.month[4:]}/{self.version}/download"


def number(month: str) -> int:
    """Months as whole numbers, so that the month before is always one less. 202610 becomes 24322."""
    return int(month[:4]) * 12 + int(month[4:])


def label(n: int) -> str:
    year, month = (n - 1) // 12, (n - 1) % 12 + 1
    return f"{year}{month:02d}"


def files(kind: str, refresh: bool = False) -> list[File]:
    store = RAW / f"list_{kind}.json"
    if refresh or not store.exists():
        store.parent.mkdir(parents=True, exist_ok=True)
        answer = requests.get(f"{SERVICE}/{kind}", timeout=120)
        answer.raise_for_status()
        store.write_text(json.dumps(answer.json()))
    rows = json.loads(store.read_text())
    out = [File(kind, r["year"] + r["month"], int(r["version"]), bool(r["current"]), r["publishDate"][:10]) for r in rows]
    return sorted(out, key=lambda f: (f.month, f.version))


def newest(kind: str) -> dict[str, File]:
    return {f.month: f for f in files(kind) if f.newest}


def first(kind: str) -> dict[str, File]:
    out: dict[str, File] = {}
    for f in files(kind):
        out.setdefault(f.month, f)
    return out


def fetch(file: File, tries: int = 6) -> Path:
    """Download once, and only accept a complete file."""
    if file.path.exists() and file.path.stat().st_size > 1000:
        return file.path
    file.path.parent.mkdir(parents=True, exist_ok=True)
    part = file.path.with_suffix(".part")
    for attempt in range(tries):
        try:
            with requests.get(file.address, stream=True, timeout=400) as answer:
                answer.raise_for_status()
                with part.open("wb") as out:
                    for block in answer.iter_content(1 << 20):
                        out.write(block)
            with part.open("rb") as check:
                start = check.read(4)
                check.seek(-4, 2)
                if start == b"PAR1" and check.read(4) == b"PAR1":
                    part.rename(file.path)
                    return file.path
        except requests.RequestException:
            pass
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"could not download {file.address}")


def fetch_months(months: list[str] | None = None, every_version: bool = False) -> int:
    """Fetch the newest version of the chosen months, or of every month."""
    wanted = [f for kind in KINDS for f in files(kind) if (f.newest or every_version) and (months is None or f.month in months)]
    with ThreadPoolExecutor(5) as pool:
        return sum(1 for _ in pool.map(fetch, wanted))
