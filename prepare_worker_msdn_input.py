from __future__ import annotations

import argparse
import csv
from datetime import datetime
from pathlib import Path

from config.output_settings import project_root
from config.output_settings import resolve_worker_input_dir
from import_msdn_to_master_workbook import detect_source


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Prepare a worker input CSV from file, clipboard, or pasted MSDN text."
    )
    parser.add_argument("--source", default="", help="Input file path: txt/md/csv/json/xlsx.")
    parser.add_argument("--clipboard", action="store_true", help="Read MSDN text from clipboard.")
    parser.add_argument("--text", default="", help="Inline raw text that contains MSDN.")
    parser.add_argument(
        "--output-dir",
        default="",
        help="Folder for generated worker input CSV. Default reads config/output/output_user_config.json.",
    )
    parser.add_argument(
        "--print-path-only",
        action="store_true",
        help="Print only the generated CSV path for .bat capture.",
    )
    parser.add_argument(
        "--path-file",
        default="",
        help="Optional file that receives the generated CSV path.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    msdns = detect_source(args.source, clipboard=args.clipboard, text=args.text)
    if not msdns:
        raise SystemExit("Khong tim thay MSDN hop le trong nguon dau vao.")

    root = project_root()
    if args.output_dir.strip():
        output_dir = Path(args.output_dir)
        if not output_dir.is_absolute():
            output_dir = root / output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
    else:
        output_dir = resolve_worker_input_dir()

    tag = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"worker_msdn_input_{tag}.csv"
    with output_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["ma_so_dn"])
        writer.writeheader()
        for msdn in msdns:
            writer.writerow({"ma_so_dn": msdn})

    if args.path_file:
        path_file = Path(args.path_file)
        if not path_file.is_absolute():
            path_file = root / path_file
        path_file.parent.mkdir(parents=True, exist_ok=True)
        path_file.write_text(str(output_path), encoding="utf-8")

    if args.print_path_only:
        print(str(output_path))
        return
    print(f"Output: {output_path}")
    print(f"MSDN count: {len(msdns)}")


if __name__ == "__main__":
    main()
