from __future__ import annotations

import argparse
import csv
from copy import copy
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from import_msdn_to_master_workbook import QUEUE_HEADERS, clean_text, find_header_map
from queue_sheet_layout import apply_queue_row_formulas, find_queue_header_map
from workbook_navigation import apply_workbook_navigation
from workbook_record_schema import ensure_queue_record_ids, ensure_record_id_column
from workbook_style_rules import normalize_workbook_typography
from workbook_view_rules import apply_control_sheet_views


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync worker results.csv back into 00_MASTER 01_QUEUE."
    )
    parser.add_argument(
        "--results-csv",
        default="",
        help="Explicit results.csv path. If omitted, latest runtime portal_bulk_lookup results.csv is used.",
    )
    parser.add_argument(
        "--workbook",
        default="",
        help="Optional workbook path override.",
    )
    return parser.parse_args()


def resolve_results_csv(explicit_path: str) -> Path:
    if explicit_path.strip():
        path = Path(explicit_path)
        if not path.is_absolute():
            path = project_root() / path
        return path.resolve()

    runtime_dir = project_root() / "runtime" / "portal_bulk_lookup"
    candidates = sorted(
        [p / "results.csv" for p in runtime_dir.iterdir() if p.is_dir() and (p / "results.csv").exists()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError("Khong tim thay results.csv nao trong runtime/portal_bulk_lookup.")
    return candidates[0].resolve()


def latest_style_seed_workbook() -> Path | None:
    safe_points = project_root() / "runtime" / "safe_points"
    if not safe_points.exists():
        return None
    candidates = sorted(
        safe_points.glob("**/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def copy_row_style(source_ws, source_row: int, target_ws, target_row: int) -> None:
    target_ws.row_dimensions[target_row].height = source_ws.row_dimensions[source_row].height
    for col in range(1, min(source_ws.max_column, target_ws.max_column) + 1):
        source = source_ws.cell(source_row, col)
        target = target_ws.cell(target_row, col)
        if source.has_style:
            target._style = copy(source._style)
        target.font = copy(source.font)
        target.fill = copy(source.fill)
        target.border = copy(source.border)
        target.alignment = copy(source.alignment)
        target.number_format = source.number_format
        target.protection = copy(source.protection)


def load_results(results_csv: Path) -> list[dict[str, str]]:
    with results_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def find_p1_rows(ws, header_map: dict[str, int]) -> dict[str, list[int]]:
    result: dict[str, list[int]] = {}
    for row in range(2, ws.max_row + 1):
        msdn = clean_text(ws.cell(row, header_map["ma_so_dn"]).value)
        phase = clean_text(ws.cell(row, header_map["phase"]).value)
        if msdn and phase == "P1_SCRAPE":
            result.setdefault(msdn, []).append(row)
    return result


def sync_results_to_workbook(results_csv: Path, workbook_path: Path) -> dict[str, Any]:
    results = load_results(results_csv)
    wb = load_workbook(workbook_path)
    ws = wb["01_QUEUE"]
    header_map = find_header_map(ws)
    formula_header_map = find_queue_header_map(ws)
    record_id_col = ensure_record_id_column(ws)
    ensure_queue_record_ids(
        ws,
        header_map["action_ref"],
        record_id_col,
        msdn_col=header_map["ma_so_dn"],
        case_code_col=header_map.get("case_code"),
        operation_col=header_map["operation"],
        phase_col=header_map["phase"],
    )
    rows_by_msdn = find_p1_rows(ws, header_map)

    seed_path = latest_style_seed_workbook()
    seed_wb = load_workbook(seed_path) if seed_path else None
    seed_ws = seed_wb["01_QUEUE"] if seed_wb else None
    seed_row = 4 if seed_ws and seed_ws.max_row >= 4 else None

    updated = 0
    completed_at = datetime.now().strftime("%d.%m.%y %H:%M")

    for item in results:
        msdn = clean_text(item.get("ma_so_dn"))
        if not msdn:
            continue
        target_rows = rows_by_msdn.get(msdn, [])
        if not target_rows:
            continue

        detail_bits = [
            clean_text(item.get("portal_ma_noi_bo")),
            clean_text(item.get("trang_thai_doanh_nghiep")),
            clean_text(item.get("trang_thai_hau_kiem")),
            clean_text(item.get("trang_thai_khoa")),
        ]
        detail_note = " | ".join(bit for bit in detail_bits if bit)
        for target_row in target_rows:
            if seed_ws and seed_row:
                copy_row_style(seed_ws, seed_row, ws, target_row)

            ws.cell(target_row, header_map["enterprise_name"]).value = clean_text(item.get("ten_dn"))
            ws.cell(target_row, header_map["last_checkpoint"]).value = (
                clean_text(item.get("failed_step")) or "company_profile_scraped"
            )
            ws.cell(target_row, header_map["last_result"]).value = (
                f"{clean_text(item.get('status'))} | {clean_text(item.get('message'))}"
            ).strip(" |")
            ws.cell(target_row, header_map["scrape_status"]).value = (
                "completed" if clean_text(item.get("status")) == "found" else clean_text(item.get("status"))
            )
            ws.cell(target_row, header_map["scrape_checkpoint"]).value = (
                clean_text(item.get("failed_step")) or "company_profile_scraped"
            )
            ws.cell(target_row, header_map["scrape_completed_at"]).value = completed_at
            ws.cell(target_row, header_map["user_note"]).value = detail_note
            apply_queue_row_formulas(ws, target_row, formula_header_map)
            updated += 1

    apply_control_sheet_views(wb)
    apply_workbook_navigation(wb)
    normalize_workbook_typography(wb)
    wb.save(workbook_path)
    wb.close()
    if seed_wb:
        seed_wb.close()
    return {
        "results_csv": str(results_csv),
        "workbook": str(workbook_path),
        "updated_rows": updated,
    }


def main() -> None:
    args = parse_args()
    results_csv = resolve_results_csv(args.results_csv)
    workbook = Path(args.workbook).resolve() if args.workbook else master_workbook_path()
    result = sync_results_to_workbook(results_csv, workbook)
    print(f"Results CSV: {result['results_csv']}")
    print(f"Workbook: {result['workbook']}")
    print(f"Updated rows: {result['updated_rows']}")


if __name__ == "__main__":
    main()
