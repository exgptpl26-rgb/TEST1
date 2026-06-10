from __future__ import annotations

import argparse
import json
import shutil
from copy import copy
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from config.input_settings import master_workbook_path, resolve_input_user_root
from queue_sheet_layout import compact_queue_sheet
from sync_phase_intake_draft_to_master_workbook import (
    QUEUE_HEADER_ALIASES,
    REVIEW_HEADER_ALIASES,
    TEXT_HEADER_ALIASES,
    UPLOAD_HEADER_ALIASES,
)
from workbook_header_utils import clean_text, find_headers_by_aliases
from workbook_header_utils import normalize_header_token
from workbook_navigation import apply_workbook_navigation
from workbook_style_rules import normalize_workbook_typography
from workbook_view_rules import apply_control_sheet_views

KEEP_SHEETS = [
    "00_DASHBOARD",
    "01_QUEUE",
    "02_TEXT_INPUTS",
    "03_UPLOAD_FILES",
    "04_REVIEW_GATES",
]

LANE_DEFS = [
    {
        "key": "WR",
        "index": 1,
        "file_prefix": "MS_BOOK_1_WR",
        "title": "Canh bao doanh nghiep",
        "operations": {"ADD_WR", "DEL_WR"},
    },
    {
        "key": "VIO_REVO",
        "index": 2,
        "file_prefix": "MS_BOOK_2_VIO_REVO",
        "title": "Vi pham - Thu hoi doanh nghiep",
        "operations": {"ADD_VIO", "DEL_VIO", "ADD_REVO", "DEL_REVO"},
    },
    {
        "key": "OTHER",
        "index": 3,
        "file_prefix": "MS_BOOK_3_OTHER",
        "title": "Ho so khac",
        "operations": {"MIXED_REVIEW"},
    },
]

QUEUE_ALIAS_MAP = {
    "action_ref": QUEUE_HEADER_ALIASES["action_ref"],
    "ma_so_dn": QUEUE_HEADER_ALIASES["ma_so_dn"],
    "phase": QUEUE_HEADER_ALIASES["phase"],
    "operation": QUEUE_HEADER_ALIASES["operation"],
}

TEXT_ALIAS_MAP = {
    "action_ref": TEXT_HEADER_ALIASES["action_ref"],
    "ma_so_dn": TEXT_HEADER_ALIASES["ma_so_dn"],
}

UPLOAD_ALIAS_MAP = {
    "action_ref": UPLOAD_HEADER_ALIASES["action_ref"],
    "ma_so_dn": UPLOAD_HEADER_ALIASES["ma_so_dn"],
}

REVIEW_ALIAS_MAP = {
    "action_ref": REVIEW_HEADER_ALIASES["action_ref"],
    "ma_so_dn": REVIEW_HEADER_ALIASES["ma_so_dn"],
}

TEXT_VIO_KEYS = {
    "vio_source",
    "vio_reason",
    "vio_content",
    "vio_recipients",
    "vio_start",
    "vio_end",
    "vio_alert",
}

TEXT_VIO_DERIVED_HEADER_TOKENS = {
    "so_ngay_thoi_han_vio_vio_term_days",
    "so_ngay_canh_bao_tu_ngay_bat_au_vio_alert_offset_days",
}

TEXT_WR_KEYS = {
    "wr_source",
    "wr_content",
    "wr_recipients",
    "warning_date_rule_code",
    "warning_source_date",
    "warning_start_date",
    "warning_end_date",
    "warning_alert_date",
}

TEXT_WR_DERIVED_HEADER_TOKENS = {
    "so_ngay_thoi_han_wr_wr_term_days",
    "so_ngay_canh_bao_tu_ngay_bat_au_wr_wr_alert_offset_days",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build lane-specific MS_BOOK workbooks from the current 00_MASTER workbook."
    )
    parser.add_argument("--workbook", default="", help="Optional workbook path override.")
    parser.add_argument(
        "--day-stamp",
        default="",
        help="Optional folder/file date stamp in dd.mm.yy format. Defaults to today.",
    )
    return parser.parse_args()


def snapshot_cell(cell) -> dict[str, Any]:
    return {
        "value": cell.value,
        "has_style": cell.has_style,
        "style": copy(cell._style) if cell.has_style else None,
        "number_format": cell.number_format,
        "font": copy(cell.font),
        "fill": copy(cell.fill),
        "border": copy(cell.border),
        "alignment": copy(cell.alignment),
        "protection": copy(cell.protection),
        "hyperlink": copy(cell.hyperlink) if cell.hyperlink else None,
        "comment": copy(cell.comment) if cell.comment else None,
    }


def apply_snapshot(source: dict[str, Any], target) -> None:
    target.value = source["value"]
    if source["has_style"]:
        target._style = copy(source["style"])
    target.number_format = source["number_format"]
    target.font = copy(source["font"])
    target.fill = copy(source["fill"])
    target.border = copy(source["border"])
    target.alignment = copy(source["alignment"])
    target.protection = copy(source["protection"])
    target._hyperlink = copy(source["hyperlink"]) if source["hyperlink"] else None
    target.comment = copy(source["comment"]) if source["comment"] else None


def rewrite_rows(ws, rows_to_keep: list[int]) -> int:
    original_max_row = ws.max_row
    snapshots = []
    for row in rows_to_keep:
        snapshots.append(
            {
                "height": ws.row_dimensions[row].height,
                "cells": [snapshot_cell(ws.cell(row, col)) for col in range(1, ws.max_column + 1)],
            }
        )

    target_row = 2
    for snapshot in snapshots:
        for col_index, source in enumerate(snapshot["cells"], start=1):
            apply_snapshot(source, ws.cell(target_row, col_index))
        ws.row_dimensions[target_row].height = snapshot["height"]
        target_row += 1

    if target_row <= original_max_row:
        ws.delete_rows(target_row, original_max_row - target_row + 1)
    return len(snapshots)


def write_dashboard_summary(ws, lines: list[str]) -> None:
    fallback_columns = ("Z", "AA", "AB", "AC")
    for row_offset, line in enumerate(lines, start=2):
        for column in fallback_columns:
            cell = ws[f"{column}{row_offset}"]
            if cell.__class__.__name__ == "MergedCell":
                continue
            cell.value = line
            break


def apply_text_layout_for_lane(text_ws, lane_key: str) -> None:
    alias_to_col: dict[str, int] = {}
    for key, aliases in TEXT_HEADER_ALIASES.items():
        try:
            found = find_headers_by_aliases(text_ws, {key: aliases})
        except ValueError:
            continue
        if key in found:
            alias_to_col[key] = found[key]

    token_to_col = {
        normalize_header_token(text_ws.cell(1, col).value): col
        for col in range(1, text_ws.max_column + 1)
        if clean_text(text_ws.cell(1, col).value)
    }

    hide_keys: set[str] = set()
    hide_tokens: set[str] = set()

    if lane_key == "WR":
        hide_keys = set(TEXT_VIO_KEYS)
        hide_tokens = set(TEXT_VIO_DERIVED_HEADER_TOKENS)
    elif lane_key == "VIO_REVO":
        hide_keys = set(TEXT_WR_KEYS)
        hide_tokens = set(TEXT_WR_DERIVED_HEADER_TOKENS)
    elif lane_key == "OTHER":
        hide_keys = (
            (TEXT_VIO_KEYS | TEXT_WR_KEYS)
            - {"vio_reason", "vio_content", "wr_content"}
        )
        hide_tokens = TEXT_VIO_DERIVED_HEADER_TOKENS | TEXT_WR_DERIVED_HEADER_TOKENS

    for key, col in alias_to_col.items():
        text_ws.column_dimensions[get_column_letter(col)].hidden = key in hide_keys

    for token, col in token_to_col.items():
        if token in hide_tokens:
            text_ws.column_dimensions[get_column_letter(col)].hidden = True


def output_folder_for_day(day_stamp: str) -> Path:
    return resolve_input_user_root() / f"MS_BOOK__{day_stamp}"


def staging_output_folder(day_stamp: str) -> Path:
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    return resolve_input_user_root() / f"MS_BOOK__{day_stamp}__BUILDING__{stamp}"


def prepare_staging_folder(day_stamp: str) -> Path:
    input_root = resolve_input_user_root()
    for stale in input_root.glob(f"MS_BOOK__{day_stamp}__BUILDING__*"):
        if stale.is_dir():
            shutil.rmtree(stale, ignore_errors=True)
    folder = staging_output_folder(day_stamp)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def publish_output_folder(staging_folder: Path, day_stamp: str) -> Path:
    target_folder = output_folder_for_day(day_stamp)
    if target_folder.exists():
        try:
            shutil.rmtree(target_folder)
        except PermissionError as exc:
            target_folder.mkdir(parents=True, exist_ok=True)
            for child in staging_folder.iterdir():
                target_child = target_folder / child.name
                if target_child.exists():
                    try:
                        if target_child.is_dir():
                            shutil.rmtree(target_child)
                        else:
                            target_child.unlink()
                    except PermissionError as child_exc:
                        raise PermissionError(
                            f"Khong the ghi de file dich vi dang bi mo/khoa: {target_child}"
                        ) from child_exc
                child.replace(target_child)
            try:
                staging_folder.rmdir()
            except OSError:
                pass
            return target_folder
    staging_folder.replace(target_folder)
    return target_folder


def map_queue_rows(queue_ws) -> dict[str, list[dict[str, Any]]]:
    headers = find_headers_by_aliases(queue_ws, QUEUE_ALIAS_MAP)
    by_lane: dict[str, list[dict[str, Any]]] = {lane["key"]: [] for lane in LANE_DEFS}
    supporting_p1_by_lane: dict[str, set[str]] = {lane["key"]: set() for lane in LANE_DEFS}

    for row in range(2, queue_ws.max_row + 1):
        msdn = clean_text(queue_ws.cell(row, headers["ma_so_dn"]).value)
        phase = clean_text(queue_ws.cell(row, headers["phase"]).value)
        operation = clean_text(queue_ws.cell(row, headers["operation"]).value).upper()
        action_ref = clean_text(queue_ws.cell(row, headers["action_ref"]).value)
        if not msdn:
            continue
        if phase == "P1_SCRAPE":
            continue
        for lane in LANE_DEFS:
            if operation in lane["operations"]:
                by_lane[lane["key"]].append(
                    {
                        "row": row,
                        "msdn": msdn,
                        "phase": phase,
                        "operation": operation,
                        "action_ref": action_ref,
                    }
                )
                supporting_p1_by_lane[lane["key"]].add(msdn)
                break

    for row in range(2, queue_ws.max_row + 1):
        msdn = clean_text(queue_ws.cell(row, headers["ma_so_dn"]).value)
        phase = clean_text(queue_ws.cell(row, headers["phase"]).value)
        operation = clean_text(queue_ws.cell(row, headers["operation"]).value).upper()
        action_ref = clean_text(queue_ws.cell(row, headers["action_ref"]).value)
        if phase != "P1_SCRAPE" or not msdn:
            continue
        for lane in LANE_DEFS:
            if msdn in supporting_p1_by_lane[lane["key"]]:
                by_lane[lane["key"]].append(
                    {
                        "row": row,
                        "msdn": msdn,
                        "phase": phase,
                        "operation": operation,
                        "action_ref": action_ref,
                    }
                )
    return by_lane


def filter_lane_workbook(
    workbook_path: Path,
    *,
    lane: dict[str, Any],
    output_path: Path,
    lane_rows: list[dict[str, Any]],
    day_stamp: str,
) -> dict[str, Any]:
    shutil.copy2(workbook_path, output_path)
    wb = load_workbook(output_path)

    for sheet_name in list(wb.sheetnames):
        if sheet_name not in KEEP_SHEETS:
            del wb[sheet_name]

    queue_ws = wb["01_QUEUE"]
    text_ws = wb["02_TEXT_INPUTS"]
    upload_ws = wb["03_UPLOAD_FILES"]
    review_ws = wb["04_REVIEW_GATES"]
    dashboard_ws = wb["00_DASHBOARD"]

    queue_headers = find_headers_by_aliases(queue_ws, QUEUE_ALIAS_MAP)
    text_headers = find_headers_by_aliases(text_ws, TEXT_ALIAS_MAP)
    upload_headers = find_headers_by_aliases(upload_ws, UPLOAD_ALIAS_MAP)
    review_headers = find_headers_by_aliases(review_ws, REVIEW_ALIAS_MAP)

    queue_rows = sorted({item["row"] for item in lane_rows})
    included_action_refs = {
        item["action_ref"]
        for item in lane_rows
        if clean_text(item["action_ref"]) and clean_text(item["phase"]) != "P1_SCRAPE"
    }
    included_p1_refs = {
        item["action_ref"]
        for item in lane_rows
        if clean_text(item["action_ref"]) and clean_text(item["phase"]) == "P1_SCRAPE"
    }
    included_all_refs = included_action_refs | included_p1_refs
    included_msdns = {item["msdn"] for item in lane_rows if clean_text(item["msdn"])}

    text_rows = [
        row
        for row in range(2, text_ws.max_row + 1)
        if clean_text(text_ws.cell(row, text_headers["action_ref"]).value) in included_action_refs
    ]
    upload_rows = [
        row
        for row in range(2, upload_ws.max_row + 1)
        if clean_text(upload_ws.cell(row, upload_headers["action_ref"]).value) in included_action_refs
    ]
    review_rows = [
        row
        for row in range(2, review_ws.max_row + 1)
        if clean_text(review_ws.cell(row, review_headers["action_ref"]).value) in included_all_refs
    ]

    rewrite_rows(queue_ws, queue_rows)
    rewrite_rows(text_ws, text_rows)
    rewrite_rows(upload_ws, upload_rows)
    rewrite_rows(review_ws, review_rows)
    compact_queue_sheet(queue_ws)
    apply_text_layout_for_lane(text_ws, lane["key"])

    write_dashboard_summary(
        dashboard_ws,
        [
            f"MS_BOOK lane: {lane['file_prefix']}",
            f"Ngay tao: {day_stamp}",
            f"Lane title: {lane['title']}",
            f"So MSDN: {len(included_msdns)}",
            f"So action lane: {len(included_action_refs)}",
        ],
    )

    apply_workbook_navigation(wb)
    apply_control_sheet_views(wb)
    normalize_workbook_typography(wb)
    for ws in (queue_ws, text_ws, upload_ws, review_ws):
        if ws.max_row >= 1 and ws.max_column >= 1:
            ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

    wb.save(output_path)
    wb.close()
    return {
        "file": str(output_path.resolve()),
        "lane": lane["key"],
        "msdn_count": len(included_msdns),
        "queue_rows": max(len(queue_rows) - 0, 0),
        "action_rows": len(included_action_refs),
        "text_rows": len(text_rows),
        "upload_rows": len(upload_rows),
        "review_rows": len(review_rows),
    }


def build_ms_lane_workbooks(workbook: Path, *, day_stamp: str) -> dict[str, Any]:
    try:
        wb = load_workbook(workbook, read_only=True, data_only=False)
    except PermissionError as exc:
        raise PermissionError(
            f"Khong doc duoc workbook nguon. Hay dong file Excel truoc khi tao MS_BOOK: {workbook}"
        ) from exc
    queue_ws = wb["01_QUEUE"]
    lane_rows = map_queue_rows(queue_ws)
    wb.close()

    output_folder = prepare_staging_folder(day_stamp)
    generated: list[dict[str, Any]] = []
    skipped: list[str] = []

    for lane in LANE_DEFS:
        rows = lane_rows.get(lane["key"], [])
        has_non_p1 = any(clean_text(item["phase"]) != "P1_SCRAPE" for item in rows)
        if not has_non_p1:
            skipped.append(lane["file_prefix"])
            continue
        output_path = output_folder / f"{lane['file_prefix']}__{day_stamp}.xlsx"
        generated.append(
            filter_lane_workbook(
                workbook,
                lane=lane,
                output_path=output_path,
                lane_rows=rows,
                day_stamp=day_stamp,
            )
        )

    published_folder = publish_output_folder(output_folder, day_stamp)
    normalized_generated = []
    for item in generated:
        normalized = dict(item)
        normalized["file"] = str((published_folder / Path(item["file"]).name).resolve())
        normalized_generated.append(normalized)

    summary = {
        "source_workbook": str(workbook.resolve()),
        "output_folder": str(published_folder.resolve()),
        "day_stamp": day_stamp,
        "generated_count": len(normalized_generated),
        "generated_files": normalized_generated,
        "skipped_empty_lanes": skipped,
    }
    summary_path = published_folder / "ms_book_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    summary["summary_file"] = str(summary_path.resolve())
    return summary


def main() -> None:
    args = parse_args()
    workbook = Path(args.workbook).resolve() if clean_text(args.workbook) else master_workbook_path()
    day_stamp = clean_text(args.day_stamp) or datetime.now().strftime("%d.%m.%y")
    result = build_ms_lane_workbooks(workbook, day_stamp=day_stamp)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
