"""Delete legacy codebook sheets after merging into 05_CODEBOOK_MASTER."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from shutil import copy2

from openpyxl import load_workbook

from config.input_settings import master_workbook_path
from config.output_settings import project_root

MASTER = "05_CODEBOOK_MASTER"
LEGACY_SHEETS = ["05_CODEBOOK", "09_ID_CODEBOOK"]


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"delete_legacy_codebooks_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    if MASTER not in wb.sheetnames:
        raise RuntimeError(f"Missing required merged codebook sheet: {MASTER}")
    deleted = []
    for sheet_name in LEGACY_SHEETS:
        if sheet_name in wb.sheetnames:
            del wb[sheet_name]
            deleted.append(sheet_name)
    wb.active = wb.sheetnames.index(MASTER)
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Deleted: {', '.join(deleted) if deleted else '(none)'}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
