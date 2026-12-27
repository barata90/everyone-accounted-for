"""The dashboard behind a sign-in, with a PostgreSQL database as its source: what the server of NusaBI adds.

docker run -d -p 127.0.0.1:5432:5432 -e POSTGRES_PASSWORD=try-me postgres:17-alpine
python -m nusabi.team work/team postgresql://postgres:try-me@127.0.0.1:5432/postgres
node path/to/NusaBI/server/dist/main.js work/team/settings.json

Then open http://localhost:8080 and sign in as data, director or justice. The password is "try-" and the name, twice: try-data-data.
"""

import base64
import gzip
import io
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pyarrow as pa
import pyarrow.csv

from people.paths import SITE

from .embed import THEME

TYPES = {"date": "date", "text": "text", "integer": "bigint", "decimal": "double precision"}
READER, WORD = "report_reader", "only-reads-1"
PEOPLE = {
    "data": {"title": "Data team", "email": "data@example.org", "admin": True},
    "director": {"title": "People director", "email": "director@example.org", "reads": {"people": "*"}},
    "justice": {"title": "Department lead, Justice", "email": "justice@example.org", "reads": {"people": "role_lead"}},
}


def rows(packed: dict) -> pa.Table:
    """The rows of one table, as NusaBI keeps them in a report file."""
    raw = base64.b64decode(next(v for v in packed.values() if isinstance(v, str) and len(v) > 100))
    raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    return pa.ipc.open_stream(raw).read_all()


def fill(report: dict, address: str) -> int:
    """Writes every table into the database, and an account that can only read."""
    import psycopg

    count = 0
    with psycopg.connect(address, autocommit=True) as db:
        db.execute("DROP DATABASE IF EXISTS people")
        db.execute("CREATE DATABASE people")
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [READER]).fetchone():
            db.execute(f"CREATE ROLE {READER} LOGIN PASSWORD '{WORD}'")
    with psycopg.connect(address, dbname="people") as db:
        for t in report["model"]["tables"]:
            data, kinds = rows(report["data"][t["id"]]), {c["name"]: c["dataType"] for c in t["columns"]}
            name = t["sqlName"].removeprefix("tbl_")
            db.execute(f'CREATE TABLE "{name}" ({", ".join(f'"{c}" {TYPES[kinds[c]]}' for c in data.schema.names)})')
            columns = [
                c.cast(pa.date32()) if kinds[n] == "date" else c.cast(pa.int64()) if kinds[n] == "integer" else c for n, c in zip(data.schema.names, data.columns, strict=True)
            ]
            text = io.BytesIO()
            pyarrow.csv.write_csv(pa.table(columns, names=data.schema.names), text, pyarrow.csv.WriteOptions(include_header=False))
            with db.cursor().copy(f'COPY "{name}" FROM STDIN WITH (FORMAT csv)') as into:
                into.write(text.getvalue())
            count += data.num_rows
        db.execute(f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {READER}")
    return count


def main(out: Path, address: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    report = json.loads((SITE / "report" / "data" / "people.nusabi.json").read_text())
    count = fill(report, address)
    for t in report["model"]["tables"]:
        name = t["sqlName"].removeprefix("tbl_")
        t["source"] = {"format": "database", "fileName": name, "database": {"connection": "people", "table": {"schema": "public", "name": name}}}
    del report["data"]
    (out / "people.nusabi.json").write_text(json.dumps(report | {"version": 17}))
    # The colours and the font of this site, without the line about NusaBI in the title of a report.
    look = out / "look"
    look.mkdir(exist_ok=True)
    shutil.copy(SITE / "fonts" / "mona.woff2", look)
    css = re.sub(r"(?m)^\.reader-bar h1::after .*\n", "", THEME.replace("\\\\@", "\\@").replace("/fonts/", "/look/")).replace(
        ".reader-bar h1::after { display: block; margin: 4px 0 0; } ", ""
    )
    (look / "look.css").write_text(css + "* { font-variant-numeric: normal !important; }\n")
    at = urlsplit(address)
    settings = {
        "title": "People reporting",
        "language": "en",
        "look": "look",
        "store": "store",
        "timezone": "Asia/Jakarta",
        "databases": {
            "people": {
                "type": "postgres",
                "title": "People database",
                "host": at.hostname,
                "port": at.port or 5432,
                "database": "people",
                "user": READER,
                "password": WORD,
                "encrypt": False,
            }
        },
        "mail": {"host": "127.0.0.1", "port": 1025, "from": "People reporting <reports@example.org>", "withoutEncryption": True},
        "reports": {"people": {"title": "Everyone Accounted For", "file": "people.nusabi.json", "schedule": {"at": "06:30", "days": [1, 2, 3, 4, 5]}}},
        "people": {name: {"password": f"try-{name}-{name}", **p} for name, p in PEOPLE.items()},
    }
    (out / "settings.json").write_text(json.dumps(settings, indent=2) + "\n")
    print(f"{count:,} rows in {len(report['model']['tables'])} tables. Start the server with {out / 'settings.json'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2])
