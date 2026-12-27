"""How other employers do: official rates of hiring, quitting and leaving, and the price index.

The figures come from the U.S. Bureau of Labor Statistics, read through FRED, the free data service of the Federal Reserve Bank of St. Louis.
"""

from __future__ import annotations

import csv
import io
import time

import requests

from .paths import RAW

CHART = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
INDUSTRIES = {
    "All industries": "JTU", "All private industries": "JTU1000", "Construction": "JTU2300", "Manufacturing": "JTU3000", "Mining and logging": "JTU110099",
    "Trade, transport and utilities": "JTU4000", "Information": "JTU5100", "Financial activities": "JTU510099", "Professional and business services": "JTU540099",
    "Private education and health": "JTU6000", "Leisure and hospitality": "JTU7000", "Federal government": "JTU9100", "State and local government": "JTU9200",
}  # fmt: skip
RATES = {"QUR": "Quit", "TSR": "Left for any reason", "HIR": "Hired"}


def series(name: str) -> list[tuple[str, float]]:
    answer = requests.get(CHART.format(name), timeout=60)
    answer.raise_for_status()
    time.sleep(1.2)  # one request a second is polite
    rows = list(csv.reader(io.StringIO(answer.text)))[1:]
    return [(d, float(v)) for d, v in rows if v not in (".", "")]


def fetch(refresh: bool = False) -> None:
    folder = RAW / "bls"
    folder.mkdir(parents=True, exist_ok=True)
    if refresh or not (folder / "jolts.csv").exists():
        with (folder / "jolts.csv").open("w", newline="") as f:
            out = csv.writer(f)
            out.writerow(["date", "value", "industry", "rate", "id"])
            for industry, stem in INDUSTRIES.items():
                for rate in RATES:
                    out.writerows([d, v, industry, rate, stem + rate] for d, v in series(stem + rate))
    if refresh or not (folder / "cpi.csv").exists():
        with (folder / "cpi.csv").open("w", newline="") as f:
            out = csv.writer(f)
            out.writerow(["observation_date", "CPIAUCNS"])
            out.writerows(series("CPIAUCNS"))
