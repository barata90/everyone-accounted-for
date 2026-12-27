"""Folders that people take home as one file: the Power BI project, the Power Platform solution and the Salesforce package.

python -m files.zips

The Power Platform solution is packed by Microsoft's own tool, so that it can be imported. Install it once with
dotnet tool install Microsoft.PowerApps.CLI.Tool --global. Without the tool, the file of the last run stays as it is.
"""

import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from people.paths import ROOT, SITE

OUT = SITE / "files"
SKIP = {"__pycache__", "__init__.py", "build.py", "node_modules", ".DS_Store"}
DAY = (2026, 12, 27, 9, 0, 0)  # one fixed time, so that the same content gives the same file


def pack(name: str, *parts: tuple[Path, str], flat: bool = False) -> None:
    with zipfile.ZipFile(OUT / name, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for folder, inside in parts:
            files = [folder] if folder.is_file() else sorted(f for f in folder.rglob("*") if f.is_file() and not SKIP & set(f.relative_to(folder).parts))
            for f in files:
                info = zipfile.ZipInfo(f"{inside}{f.name if folder.is_file() else f.relative_to(folder).as_posix()}", DAY)
                info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                z.writestr(info, f.read_bytes())
    print(name, f"{(OUT / name).stat().st_size / 1000:.0f} KB")


def solution() -> None:
    if not shutil.which("pac"):
        return print("power-platform-solution.zip stays as it is, because the tool pac is not here")
    with tempfile.TemporaryDirectory() as box:
        file = Path(box) / "solution.zip"
        subprocess.run(
            ["pac", "solution", "pack", "--folder", str(ROOT / "power-platform" / "solution"), "--zipfile", str(file), "--packagetype", "Unmanaged"],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with zipfile.ZipFile(file) as old, zipfile.ZipFile(OUT / "power-platform-solution.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as new:
            for name in sorted(old.namelist()):
                info = zipfile.ZipInfo(name, DAY)
                info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                new.writestr(info, old.read(name))
    print("power-platform-solution.zip, packed by Microsoft's tool")


def main() -> None:
    pack("power-bi-project.zip", (ROOT / "powerbi", "Everyone Accounted For/"))
    solution()
    pack("salesforce-package.zip", (ROOT / "salesforce" / "force-app", "force-app/"), (ROOT / "salesforce" / "sfdx-project.json", ""))
    pack("excel-tools.zip", (ROOT / "excel" / "compare-lists.ts", ""), (ROOT / "excel" / "compare-lists.pq", ""), (ROOT / "excel" / "README.md", ""))


if __name__ == "__main__":
    main()
