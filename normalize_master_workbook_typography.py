from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import load_workbook

from config.input_settings import master_workbook_path
from workbook_style_rules import normalize_workbook_typography


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize workbook typography theo rule italic workbook.")
    parser.add_argument("--workbook", default="", help="Optional workbook path override.")
    args = parser.parse_args()

    workbook_path = Path(args.workbook).resolve() if args.workbook else master_workbook_path()
    wb = load_workbook(workbook_path)
    normalize_workbook_typography(wb)
    wb.save(workbook_path)
    wb.close()
    print(f"Normalized workbook typography: {workbook_path}")


if __name__ == "__main__":
    main()
