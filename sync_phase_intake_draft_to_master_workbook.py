from __future__ import annotations

import argparse
import csv
import re
import unicodedata
from copy import copy
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from queue_sheet_layout import apply_queue_row_formulas, compact_queue_sheet, find_queue_header_map, next_business_row
from restore_master_workbook_control_plane import restore_control_plane
from workbook_header_utils import find_headers_by_aliases
from workbook_navigation import apply_workbook_navigation
from workbook_record_schema import ensure_queue_record_ids, ensure_record_id_column, queue_record_id, sync_child_record_ids
from workbook_style_rules import normalize_workbook_typography
from workbook_view_rules import apply_control_sheet_views

QUEUE_HEADERS = {
    "stt": "STT (No.)",
    "created_date": "NgÃ y táº¡o (Created date)",
    "run_id": "MÃ£ láº§n cháº¡y (Run ID)",
    "action_ref": "MÃ£ tham chiáº¿u thao tÃ¡c (Action Ref)",
    "ma_so_dn": "MÃ£ sá»‘ DN (MSDN)",
    "enterprise_name": "TÃªn cÃ´ng ty (Enterprise name)",
    "phase": "Pha (Phase)",
    "lane": "Luá»“ng (Lane)",
    "operation": "Nghiá»‡p vá»¥ (Operation)",
    "mode": "Cháº¿ Ä‘á»™ (Mode)",
    "status": "Tráº¡ng thÃ¡i (Status)",
    "draft_submit": "Dá»± tháº£o/TrÃ¬nh (Draft/Submit)",
    "case_code": "MÃ£ trÆ°á»ng há»£p (Case code)",
    "basis_code": "MÃ£ cÄƒn cá»© (Basis code)",
    "agency_code": "MÃ£ cÆ¡ quan (Agency code)",
    "text_source_ref": "Tham chiáº¿u nguá»“n text (Text source ref)",
    "upload_group_ref": "Tham chiáº¿u nhÃ³m file (Upload group ref)",
    "review_gate_ref": "Tham chiáº¿u checklist (Review gate ref)",
    "sqlite_action_id": "MÃ£ thao tÃ¡c SQLite (SQLite action id)",
    "last_checkpoint": "Checkpoint cuá»‘i (Last checkpoint)",
    "last_result": "Káº¿t quáº£ cuá»‘i (Last result)",
    "user_note": "Ghi chÃº ngÆ°á»i dÃ¹ng (User note)",
    "related_action_ref": "MÃ£ thao tÃ¡c liÃªn quan (Related action ref)",
    "vio_date_rule_code": "MÃ£ rule ngÃ y VIO (VIO date rule code)",
    "warning_date_rule_code": "MÃ£ rule ngÃ y WR (WR date rule code)",
}

TEXT_HEADERS = {
    "text_ref": "Tham chiáº¿u text (Text Ref)",
    "action_ref": "MÃ£ tham chiáº¿u thao tÃ¡c (Action Ref)",
    "ma_so_dn": "MÃ£ sá»‘ DN (MSDN)",
    "enterprise_short_name": "Ten ngan (Short name)",
    "operation": "Nghiá»‡p vá»¥ (Operation)",
    "vio_source": "VIO_CanCu_CELL_01 (VIO legal basis/source)",
    "vio_reason": "VIO_LyDo_CELL_02 (VIO reason)",
    "vio_content": "VIO_NoiDung_CELL_03 (VIO content)",
    "vio_recipients": "VIO_NoiNhan_CELL_04 (VIO recipients)",
    "vio_start": "NgÃ y báº¯t Ä‘áº§u thá»i háº¡n VIO (VIO start date)",
    "vio_end": "NgÃ y káº¿t thÃºc/Due date VIO (VIO due/end date)",
    "vio_alert": "NgÃ y cáº£nh bÃ¡o há»‡ thá»‘ng VIO (VIO system alert date)",
    "wr_source": "WR_CanCu_CELL_01 (WR legal basis/source)",
    "wr_content": "WR_NoiDung_CELL_02 (WR content)",
    "wr_recipients": "WR_NoiNhan_CELL_03 (WR recipients)",
    "warning_date_rule_code": "MÃ£ rule ngÃ y WR (WR date rule code)",
    "warning_source_date": "NgÃ y nguá»“n WR (WR source date)",
    "warning_start_date": "NgÃ y báº¯t Ä‘áº§u thá»i háº¡n WR (WR start date)",
    "warning_end_date": "NgÃ y káº¿t thÃºc/Due date WR (WR due/end date)",
    "warning_alert_date": "NgÃ y cáº£nh bÃ¡o há»‡ thá»‘ng WR (WR system alert date)",
    "reviewed": "ÄÃ£ review? (Reviewed?)",
    "portal_text_field_count": "Sá»‘ Ã´ text portal (Portal text field count)",
    "text_layout_variant": "Biáº¿n thá»ƒ text (Text layout variant)",
    "reviewer": "NgÆ°á»i review (Reviewer)",
    "review_time": "Thá»i Ä‘iá»ƒm review (Review time)",
    "trace_note": "Ghi chÃº trace (Trace note)",
}

UPLOAD_HEADERS = {
    "upload_group_ref": "Tham chiáº¿u nhÃ³m file (Upload group ref)",
    "action_ref": "MÃ£ tham chiáº¿u thao tÃ¡c (Action Ref)",
    "ma_so_dn": "MÃ£ sá»‘ DN (MSDN)",
    "operation": "Nghiá»‡p vá»¥ (Operation)",
    "portal_section": "Má»¥c portal (Portal section)",
    "agency_code": "MÃ£ cÆ¡ quan (Agency code)",
    "agency_name": "TÃªn cÆ¡ quan (Agency name)",
    "row_code": "MÃ£ dÃ²ng (Row code)",
    "file_path": "ÄÆ°á»ng dáº«n file (File path)",
    "upload_mode": "Cháº¿ Ä‘á»™ upload (Upload mode)",
    "required": "Báº¯t buá»™c? (Required?)",
    "uploaded_status": "Tráº¡ng thÃ¡i upload (Uploaded status)",
    "trace_note": "Ghi chÃº trace (Trace note)",
}

REVIEW_HEADERS = {
    "review_gate_ref": "Tham chiáº¿u checklist (Review gate ref)",
    "action_ref": "MÃ£ tham chiáº¿u thao tÃ¡c (Action Ref)",
    "ma_so_dn": "MÃ£ sá»‘ DN (MSDN)",
    "gate_code": "MÃ£ cá»•ng kiá»ƒm soÃ¡t (Gate code)",
    "gate_meaning": "Ã nghÄ©a cá»•ng kiá»ƒm soÃ¡t (Gate meaning)",
    "required": "Báº¯t buá»™c? (Required?)",
    "status": "Tráº¡ng thÃ¡i (Status)",
    "block_reason": "LÃ½ do cháº·n (Block reason)",
    "trace_note": "Ghi chÃº trace (Trace note)",
}

QUEUE_HEADER_ALIASES = {
    "stt": ("stt", "no"),
    "created_date": ("created date",),
    "run_id": ("run id",),
    "action_ref": ("action ref",),
    "ma_so_dn": ("msdn",),
    "enterprise_name": ("enterprise name",),
    "phase": ("phase",),
    "lane": ("lane",),
    "operation": ("operation",),
    "mode": ("mode",),
    "status": ("status",),
    "draft_submit": ("draft submit", "draft/submit"),
    "case_code": ("case code",),
    "basis_code": ("basis code",),
    "agency_code": ("agency code",),
    "text_source_ref": ("text source ref",),
    "upload_group_ref": ("upload group ref",),
    "review_gate_ref": ("review gate ref",),
    "sqlite_action_id": ("sqlite action id",),
    "last_checkpoint": ("last checkpoint",),
    "last_result": ("last result",),
    "user_note": ("user note",),
    "related_action_ref": ("related action ref",),
    "relation_type": ("relation type",),
    "relation_group_ref": ("relation group ref",),
    "vio_date_rule_code": ("vio date rule code",),
    "warning_date_rule_code": ("wr date rule code", "warning date rule code"),
}

TEXT_HEADER_ALIASES = {
    "text_ref": ("text ref",),
    "action_ref": ("action ref",),
    "ma_so_dn": ("msdn",),
    "enterprise_short_name": ("short name", "ten ngan", "enterprise short name"),
    "operation": ("operation",),
    "vio_source": ("vio legal basis source",),
    "vio_reason": ("vio reason",),
    "vio_content": ("vio content",),
    "vio_recipients": ("vio recipients",),
    "vio_start": ("vio start date",),
    "vio_end": ("vio due end date",),
    "vio_alert": ("vio system alert date",),
    "wr_source": ("wr legal basis source",),
    "wr_content": ("wr content",),
    "wr_recipients": ("wr recipients",),
    "warning_date_rule_code": ("wr date rule code", "warning date rule code"),
    "warning_source_date": ("wr source date",),
    "warning_start_date": ("wr start date",),
    "warning_end_date": ("wr due end date",),
    "warning_alert_date": ("wr system alert date",),
    "reviewed": ("reviewed",),
    "portal_text_field_count": ("portal text field count",),
    "text_layout_variant": ("text layout variant",),
    "reviewer": ("reviewer",),
    "review_time": ("review time",),
    "trace_note": ("trace note",),
}

UPLOAD_HEADER_ALIASES = {
    "upload_group_ref": ("upload group ref",),
    "action_ref": ("action ref",),
    "ma_so_dn": ("msdn",),
    "operation": ("operation",),
    "portal_section": ("portal section",),
    "agency_code": ("agency code",),
    "agency_name": ("agency name",),
    "row_code": ("row code",),
    "file_path": ("file path",),
    "upload_mode": ("upload mode",),
    "required": ("required",),
    "uploaded_status": ("uploaded status",),
    "trace_note": ("trace note",),
}

REVIEW_HEADER_ALIASES = {
    "review_gate_ref": ("review gate ref",),
    "action_ref": ("action ref",),
    "ma_so_dn": ("msdn",),
    "gate_code": ("gate code",),
    "gate_meaning": ("gate meaning",),
    "required": ("required",),
    "status": ("status",),
    "block_reason": ("block reason",),
    "trace_note": ("trace note",),
}

ALL_UPLOAD_ACTIONS = {"ADD_WR", "ADD_VIO", "ADD_REVO", "DEL_WR", "DEL_VIO", "DEL_REVO"}
MIXED_REVIEW_OPERATION = "MIXED_REVIEW"


def clean_text(value: Any) -> str:
    return "" if value is None else str(value).strip()


SHORT_NAME_SKIP_TOKENS = {
    "cong",
    "ty",
    "cty",
    "tnhh",
    "mtv",
    "cp",
    "co",
    "phan",
    "doanh",
    "nghiep",
    "tu",
    "nhan",
    "trach",
    "nhiem",
    "huu",
    "han",
    "tm",
    "dv",
    "tmdv",
    "thuong",
    "mai",
    "dich",
    "vu",
    "sx",
    "xd",
    "xnk",
    "ql",
    "quan",
    "ly",
}


def normalize_name_token(value: str) -> str:
    text = unicodedata.normalize("NFKD", clean_text(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^A-Za-z0-9]+", "", text).lower()
    return text


def derive_enterprise_short_name(enterprise_name: str) -> str:
    raw = clean_text(enterprise_name)
    if not raw:
        return ""
    words = re.findall(r"[0-9A-Za-zÀ-ỹ]+", raw, flags=re.UNICODE)
    if not words:
        return raw

    cut_index = 0
    for idx, word in enumerate(words):
        token = normalize_name_token(word)
        remaining = len(words) - (idx + 1)
        if token in SHORT_NAME_SKIP_TOKENS and remaining >= 1:
            cut_index = idx + 1
            continue
        break

    shortened = " ".join(words[cut_index:]).strip()
    return shortened or raw


def merge_enterprise_names(
    mapping: dict[str, str],
    rows: list[dict[str, str]],
    *,
    name_field: str = "ten_dn",
) -> None:
    for row in rows:
        msdn = clean_text(row.get("ma_so_dn"))
        name = clean_text(row.get(name_field))
        if msdn and name:
            mapping[msdn] = name


def backfill_queue_enterprise_names(queue_ws, headers: dict[str, int], mapping: dict[str, str]) -> int:
    updated = 0
    for row in range(2, queue_ws.max_row + 1):
        msdn = clean_text(queue_ws.cell(row, headers["ma_so_dn"]).value)
        if not msdn:
            continue
        name = mapping.get(msdn, "")
        if not name:
            continue
        if clean_text(queue_ws.cell(row, headers["enterprise_name"]).value):
            continue
        queue_ws.cell(row, headers["enterprise_name"]).value = name
        updated += 1
    return updated


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sync step3_draft_prepare_p2.csv into 00_MASTER.")
    parser.add_argument("--step3-input", default="", help="Optional explicit step3_draft_prepare_p2.csv path.")
    parser.add_argument("--workbook", default="", help="Optional workbook path override.")
    return parser.parse_args()


def resolve_step3_input(explicit_path: str) -> Path:
    if clean_text(explicit_path):
        path = Path(explicit_path)
        if not path.is_absolute():
            path = (project_root() / path).resolve()
        return path
    base_dir = project_root() / "runtime" / "phase_intake_flow"
    candidates = sorted(
        base_dir.glob("*_phase_intake_flow/step3_draft_prepare_p2.csv"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError("Khong tim thay step3_draft_prepare_p2.csv trong runtime/phase_intake_flow.")
    return candidates[0]


def load_step3_rows(step3_path: Path) -> list[dict[str, str]]:
    with step3_path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_step2_enriched_rows(step3_path: Path) -> list[dict[str, str]]:
    enriched_path = step3_path.with_name("step2_caseboard_enriched.csv")
    if not enriched_path.exists():
        return []
    with enriched_path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def find_headers(ws, expected_map: dict[str, str]) -> dict[str, int]:
    alias_map = {
        "01_QUEUE": QUEUE_HEADER_ALIASES,
        "02_TEXT_INPUTS": TEXT_HEADER_ALIASES,
        "03_UPLOAD_FILES": UPLOAD_HEADER_ALIASES,
        "04_REVIEW_GATES": REVIEW_HEADER_ALIASES,
    }.get(ws.title)
    if alias_map is None:
        raise ValueError(f"Khong co alias map cho sheet {ws.title}")
    return find_headers_by_aliases(ws, alias_map)


def copy_row_style(ws, source_row: int, target_row: int) -> None:
    ws.row_dimensions[target_row].height = ws.row_dimensions[source_row].height
    for col in range(1, ws.max_column + 1):
        source = ws.cell(source_row, col)
        target = ws.cell(target_row, col)
        if source.has_style:
            target._style = copy(source._style)
        target.font = copy(source.font)
        target.fill = copy(source.fill)
        target.border = copy(source.border)
        target.alignment = copy(source.alignment)
        target.number_format = source.number_format
        target.protection = copy(source.protection)


def row_has_values(ws, row_number: int, columns: tuple[int, ...]) -> bool:
    for col in columns:
        if col <= 0 or col > ws.max_column:
            continue
        if clean_text(ws.cell(row_number, col).value):
            return True
    return False


def first_available_row(ws, columns: tuple[int, ...], *, start_row: int = 2) -> int:
    for row in range(start_row, ws.max_row + 1):
        if not row_has_values(ws, row, columns):
            return row
    return max(start_row, ws.max_row + 1)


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


def compact_control_sheet(ws, columns: tuple[int, ...]) -> int:
    original_max_row = ws.max_row
    snapshots: list[dict[str, Any]] = []
    for row in range(2, ws.max_row + 1):
        if not row_has_values(ws, row, columns):
            continue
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

    for row in range(target_row, original_max_row + 1):
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row, col)
            cell.value = None
            cell._hyperlink = None
            cell.comment = None

    return len(snapshots)


def ensure_text_short_name_column(text_ws) -> None:
    try:
        existing_short_name = find_headers_by_aliases(
            text_ws,
            {"enterprise_short_name": TEXT_HEADER_ALIASES["enterprise_short_name"]},
        )
        if "enterprise_short_name" in existing_short_name:
            return
    except ValueError:
        pass

    base_headers = find_headers_by_aliases(
        text_ws,
        {
            "text_ref": TEXT_HEADER_ALIASES["text_ref"],
            "action_ref": TEXT_HEADER_ALIASES["action_ref"],
            "ma_so_dn": TEXT_HEADER_ALIASES["ma_so_dn"],
            "operation": TEXT_HEADER_ALIASES["operation"],
        },
    )
    insert_at = base_headers["ma_so_dn"] + 1
    text_ws.insert_cols(insert_at, 1)
    text_ws.cell(1, insert_at).value = TEXT_HEADERS["enterprise_short_name"]

    source_col = base_headers["ma_so_dn"]
    source_letter = get_column_letter(source_col)
    target_letter = get_column_letter(insert_at)
    text_ws.column_dimensions[target_letter].width = max(
        text_ws.column_dimensions[source_letter].width or 14,
        18,
    )

    for row in range(1, text_ws.max_row + 1):
        source = text_ws.cell(row, source_col)
        target = text_ws.cell(row, insert_at)
        if source.has_style:
            target._style = copy(source._style)
        target.font = copy(source.font)
        target.fill = copy(source.fill)
        target.border = copy(source.border)
        target.alignment = copy(source.alignment)
        target.number_format = source.number_format
        target.protection = copy(source.protection)

    text_ws.cell(1, insert_at).value = TEXT_HEADERS["enterprise_short_name"]


def next_suffix(prefix: str, existing_values: list[str]) -> int:
    max_suffix = 0
    for value in existing_values:
        text = clean_text(value)
        if not text.startswith(prefix):
            continue
        try:
            max_suffix = max(max_suffix, int(text.split("_")[-1]))
        except ValueError:
            continue
    return max_suffix + 1


def build_action_ref(msdn: str, operation: str, existing_refs: list[str]) -> str:
    prefix = f"BHS_{msdn}__{operation}__"
    max_seq = 0
    for value in existing_refs:
        text = clean_text(value)
        if not text.startswith(prefix):
            continue
        try:
            max_seq = max(max_seq, int(text.split("__")[-1]))
        except ValueError:
            continue
    return f"{prefix}{max_seq + 1:03d}"


def latest_matching_action_ref(msdn: str, operation: str, existing_refs: list[str]) -> str:
    prefix = f"BHS_{msdn}__{operation}__"
    matched = [ref for ref in existing_refs if clean_text(ref).startswith(prefix)]
    if not matched:
        return ""
    def _seq(value: str) -> int:
        try:
            return int(clean_text(value).split("__")[-1])
        except ValueError:
            return 0
    matched.sort(key=_seq)
    return matched[-1]


def matching_action_ref_for_source(
    queue_ws,
    headers: dict[str, int],
    *,
    msdn: str,
    operation: str,
    source_ref: str,
) -> str:
    matched: list[str] = []
    for row in range(2, queue_ws.max_row + 1):
        row_msdn = clean_text(queue_ws.cell(row, headers["ma_so_dn"]).value)
        row_operation = clean_text(queue_ws.cell(row, headers["operation"]).value)
        row_action_ref = clean_text(queue_ws.cell(row, headers["action_ref"]).value)
        row_note = clean_text(queue_ws.cell(row, headers["user_note"]).value)
        if row_msdn != msdn or row_operation != operation or not row_action_ref:
            continue
        if source_ref and source_ref in row_note:
            matched.append(row_action_ref)
    if not matched:
        return ""
    def _seq(value: str) -> int:
        try:
            return int(clean_text(value).split("__")[-1])
        except ValueError:
            return 0

    matched.sort(key=_seq)
    return matched[-1]


def map_enterprise_names(queue_ws, headers: dict[str, int]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for row in range(2, queue_ws.max_row + 1):
        msdn = clean_text(queue_ws.cell(row, headers["ma_so_dn"]).value)
        name = clean_text(queue_ws.cell(row, headers["enterprise_name"]).value)
        if msdn and name and msdn not in mapping:
            mapping[msdn] = name
    return mapping


def map_latest_p1_action_refs(queue_ws, headers: dict[str, int]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for row in range(2, queue_ws.max_row + 1):
        phase = clean_text(queue_ws.cell(row, headers["phase"]).value)
        msdn = clean_text(queue_ws.cell(row, headers["ma_so_dn"]).value)
        action_ref = clean_text(queue_ws.cell(row, headers["action_ref"]).value)
        if phase == "P1_SCRAPE" and msdn and action_ref:
            mapping[msdn] = action_ref
    return mapping


def map_queue_rows_by_action_ref(queue_ws, headers: dict[str, int]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for row in range(2, queue_ws.max_row + 1):
        action_ref = clean_text(queue_ws.cell(row, headers["action_ref"]).value)
        if action_ref:
            mapping[action_ref] = row
    return mapping


def find_latest_business_action_ref(queue_ws, headers: dict[str, int], *, msdn: str, business_code: str) -> str:
    target = business_code.upper()
    latest = ""
    for row in range(2, queue_ws.max_row + 1):
        row_msdn = clean_text(queue_ws.cell(row, headers["ma_so_dn"]).value)
        row_action_ref = clean_text(queue_ws.cell(row, headers["action_ref"]).value)
        row_phase = clean_text(queue_ws.cell(row, headers["phase"]).value)
        row_case_code = clean_text(queue_ws.cell(row, headers["case_code"]).value).upper()
        if row_msdn != msdn or row_phase != "P2_SUBMIT" or not row_action_ref:
            continue
        if row_case_code == target:
            latest = row_action_ref
    return latest


def reconcile_queue_relation_fields(queue_ws, headers: dict[str, int], queue_row_by_action_ref: dict[str, int]) -> None:
    changed = True
    while changed:
        changed = False
        for row in range(2, queue_ws.max_row + 1):
            action_ref = clean_text(queue_ws.cell(row, headers["action_ref"]).value)
            phase = clean_text(queue_ws.cell(row, headers["phase"]).value)
            operation = clean_text(queue_ws.cell(row, headers["operation"]).value)
            related_action_ref = clean_text(queue_ws.cell(row, headers["related_action_ref"]).value)
            relation_type = clean_text(queue_ws.cell(row, headers["relation_type"]).value)
            relation_group_ref = clean_text(queue_ws.cell(row, headers["relation_group_ref"]).value)
            if not action_ref:
                continue

            desired_relation_type = relation_type
            desired_relation_group_ref = relation_group_ref

            if phase == "P1_SCRAPE":
                desired_relation_type = desired_relation_type or "independent"
                desired_relation_group_ref = desired_relation_group_ref or action_ref
            else:
                if operation.endswith("_REVO") and related_action_ref:
                    desired_relation_type = desired_relation_type or "revo_from_vio"
                else:
                    desired_relation_type = desired_relation_type or "independent"

                if not desired_relation_group_ref:
                    parent_row = queue_row_by_action_ref.get(related_action_ref)
                    if parent_row:
                        desired_relation_group_ref = clean_text(
                            queue_ws.cell(parent_row, headers["relation_group_ref"]).value
                        ) or related_action_ref
                    else:
                        desired_relation_group_ref = action_ref

            if desired_relation_type != relation_type:
                queue_ws.cell(row, headers["relation_type"]).value = desired_relation_type
                changed = True
            if desired_relation_group_ref != relation_group_ref:
                queue_ws.cell(row, headers["relation_group_ref"]).value = desired_relation_group_ref
                changed = True


def build_queue_relation_trace(queue_ws, headers: dict[str, int], row_number: int, record_id_col: int | None = None) -> str:
    action_ref = clean_text(queue_ws.cell(row_number, headers["action_ref"]).value)
    record_id = clean_text(queue_ws.cell(row_number, record_id_col).value) if record_id_col else "-"
    case_code = clean_text(queue_ws.cell(row_number, headers["case_code"]).value).upper()
    related_action_ref = clean_text(queue_ws.cell(row_number, headers["related_action_ref"]).value) or "-"
    relation_type = clean_text(queue_ws.cell(row_number, headers["relation_type"]).value) or "-"
    relation_group_ref = clean_text(queue_ws.cell(row_number, headers["relation_group_ref"]).value) or "-"
    source_note = clean_text(queue_ws.cell(row_number, headers["user_note"]).value)
    source_marker = "-"
    if "source=" in source_note:
        source_marker = source_note.rsplit("source=", 1)[1].split(" |", 1)[0].strip() or "-"
    return (
        f"record={record_id or '-'}; action={action_ref}; case={case_code or '-'}; related={related_action_ref}; "
        f"relation_type={relation_type}; group={relation_group_ref}; source={source_marker}"
    )


def reconcile_child_trace_notes(
    queue_ws,
    queue_headers: dict[str, int],
    text_ws,
    text_headers: dict[str, int],
    upload_ws,
    upload_headers: dict[str, int],
    review_ws,
    review_headers: dict[str, int],
    queue_record_id_col: int | None = None,
) -> None:
    queue_row_by_action_ref = map_queue_rows_by_action_ref(queue_ws, queue_headers)

    for row in range(2, text_ws.max_row + 1):
        action_ref = clean_text(text_ws.cell(row, text_headers["action_ref"]).value)
        queue_row = queue_row_by_action_ref.get(action_ref)
        if not queue_row:
            continue
        relation_trace = build_queue_relation_trace(queue_ws, queue_headers, queue_row, queue_record_id_col)
        text_ws.cell(row, text_headers["trace_note"]).value = (
            f"Draft sync from phase_intake_flow; {relation_trace}"
        )

    for row in range(2, upload_ws.max_row + 1):
        action_ref = clean_text(upload_ws.cell(row, upload_headers["action_ref"]).value)
        queue_row = queue_row_by_action_ref.get(action_ref)
        if not queue_row:
            continue
        relation_trace = build_queue_relation_trace(queue_ws, queue_headers, queue_row, queue_record_id_col)
        upload_ws.cell(row, upload_headers["trace_note"]).value = (
            f"Draft sync from phase_intake_flow; {relation_trace}"
        )

    for row in range(2, review_ws.max_row + 1):
        action_ref = clean_text(review_ws.cell(row, review_headers["action_ref"]).value)
        gate_code = clean_text(review_ws.cell(row, review_headers["gate_code"]).value)
        queue_row = queue_row_by_action_ref.get(action_ref)
        if not queue_row:
            continue
        relation_trace = build_queue_relation_trace(queue_ws, queue_headers, queue_row, queue_record_id_col)
        prefix = f"{gate_code} gate." if gate_code else "Review gate."
        review_ws.cell(row, review_headers["trace_note"]).value = f"{prefix} {relation_trace}"


def build_text_ref(operation: str, next_text_suffix: int) -> tuple[str, str, int]:
    if operation == "ADD_VIO":
        return (f"TXT04_{next_text_suffix:03d}", "TXT04", 4)
    if operation == "ADD_WR":
        return (f"TXT03_{next_text_suffix:03d}", "TXT03", 3)
    if operation == MIXED_REVIEW_OPERATION:
        return (f"TXT00_{next_text_suffix:03d}", "TXT00", 0)
    if operation in {"ADD_REVO", "DEL_WR", "DEL_VIO", "DEL_REVO"}:
        return (f"TXT00_{next_text_suffix:03d}", "TXT00", 0)
    return ("", "", 0)


def ensure_upload_row(upload_ws, upload_headers: dict[str, int], *, upload_group_ref: str, action_ref: str, msdn: str, operation: str, agency_code: str, trace_note: str) -> bool:
    target_row = None
    for row in range(2, upload_ws.max_row + 1):
        if clean_text(upload_ws.cell(row, upload_headers["action_ref"]).value) == action_ref:
            target_row = row
            break
    if target_row is None:
        target_row = first_available_row(
            upload_ws,
            (
                upload_headers["upload_group_ref"],
                upload_headers["action_ref"],
                upload_headers["ma_so_dn"],
            ),
        )
        is_new_row = True
    else:
        is_new_row = False
    copy_row_style(upload_ws, 2, target_row)
    upload_ws.cell(target_row, upload_headers["upload_group_ref"]).value = upload_group_ref
    upload_ws.cell(target_row, upload_headers["action_ref"]).value = action_ref
    upload_ws.cell(target_row, upload_headers["ma_so_dn"]).value = msdn
    upload_ws.cell(target_row, upload_headers["operation"]).value = operation
    upload_ws.cell(target_row, upload_headers["portal_section"]).value = "Muc 3. Tai lieu dinh kem"
    upload_ws.cell(target_row, upload_headers["agency_code"]).value = agency_code
    upload_ws.cell(target_row, upload_headers["agency_name"]).value = "Co quan thue" if agency_code == "THUE" else ""
    upload_ws.cell(target_row, upload_headers["row_code"]).value = f"ATTACH_{agency_code}"
    upload_ws.cell(target_row, upload_headers["file_path"]).value = ""
    upload_ws.cell(target_row, upload_headers["upload_mode"]).value = "upload_initial"
    upload_ws.cell(target_row, upload_headers["required"]).value = "yes"
    upload_ws.cell(target_row, upload_headers["uploaded_status"]).value = "pending"
    upload_ws.cell(target_row, upload_headers["trace_note"]).value = trace_note
    return is_new_row


def ensure_text_row(
    text_ws,
    text_headers: dict[str, int],
    *,
    text_ref: str,
    action_ref: str,
    msdn: str,
    enterprise_short_name: str,
    operation: str,
    row: dict[str, str],
    trace_note: str,
) -> bool:
    if not text_ref:
        return False
    target_row = None
    for idx in range(2, text_ws.max_row + 1):
        if clean_text(text_ws.cell(idx, text_headers["action_ref"]).value) == action_ref:
            target_row = idx
            break
    if target_row is None:
        target_row = first_available_row(
            text_ws,
            (
                text_headers["text_ref"],
                text_headers["action_ref"],
                text_headers["ma_so_dn"],
                text_headers["operation"],
            ),
        )
        is_new_row = True
    else:
        is_new_row = False
    copy_row_style(text_ws, 2, target_row)
    text_ws.cell(target_row, text_headers["text_ref"]).value = text_ref
    text_ws.cell(target_row, text_headers["action_ref"]).value = action_ref
    text_ws.cell(target_row, text_headers["ma_so_dn"]).value = msdn
    text_ws.cell(target_row, text_headers["enterprise_short_name"]).value = enterprise_short_name
    text_ws.cell(target_row, text_headers["operation"]).value = operation
    if operation == "ADD_VIO":
        text_ws.cell(target_row, text_headers["vio_source"]).value = clean_text(row.get("violation_source_text")) or "[TODO] Bo sung can cu VIO"
        text_ws.cell(target_row, text_headers["vio_reason"]).value = clean_text(row.get("violation_reason_text")) or "[TODO] Bo sung ly do VIO"
        text_ws.cell(target_row, text_headers["vio_content"]).value = clean_text(row.get("violation_decision_text")) or "[TODO] Bo sung noi dung VIO"
        text_ws.cell(target_row, text_headers["vio_recipients"]).value = clean_text(row.get("violation_received_text")) or "[TODO] Bo sung noi nhan VIO"
        text_ws.cell(target_row, text_headers["vio_start"]).value = clean_text(row.get("violation_start_date"))
        text_ws.cell(target_row, text_headers["vio_end"]).value = clean_text(row.get("violation_end_date"))
        text_ws.cell(target_row, text_headers["vio_alert"]).value = clean_text(row.get("violation_alert_date"))
        text_ws.cell(target_row, text_headers["portal_text_field_count"]).value = 4
        text_ws.cell(target_row, text_headers["text_layout_variant"]).value = "TXT04"
    elif operation == "ADD_WR":
        text_ws.cell(target_row, text_headers["wr_source"]).value = clean_text(row.get("warning_source_violation")) or "[TODO] Bo sung can cu WR"
        text_ws.cell(target_row, text_headers["wr_content"]).value = clean_text(row.get("warning_decision_violation")) or "[TODO] Bo sung noi dung WR"
        text_ws.cell(target_row, text_headers["wr_recipients"]).value = clean_text(row.get("warning_received_violation")) or "[TODO] Bo sung noi nhan WR"
        text_ws.cell(target_row, text_headers["warning_date_rule_code"]).value = "SOURCE_DATE_PLUS_10"
        text_ws.cell(target_row, text_headers["warning_source_date"]).value = clean_text(row.get("warning_source_date"))
        text_ws.cell(target_row, text_headers["warning_start_date"]).value = clean_text(row.get("warning_start_date"))
        text_ws.cell(target_row, text_headers["warning_end_date"]).value = clean_text(row.get("warning_end_date"))
        text_ws.cell(target_row, text_headers["warning_alert_date"]).value = clean_text(row.get("warning_alert_date"))
        text_ws.cell(target_row, text_headers["portal_text_field_count"]).value = 3
        text_ws.cell(target_row, text_headers["text_layout_variant"]).value = "TXT03"
    elif operation == MIXED_REVIEW_OPERATION:
        counts_summary = (
            f"WR={clean_text(row.get('current_warning_count')) or '0'} | "
            f"VIO={clean_text(row.get('current_violation_count')) or '0'} | "
            f"REVO={clean_text(row.get('current_revocation_count')) or '0'}"
        )
        suggested = clean_text(row.get("candidate_action_codes")).replace("|", ",")
        text_ws.cell(target_row, text_headers["wr_content"]).value = (
            "Can chon huong xu ly truoc khi tao draft submit."
        )
        text_ws.cell(target_row, text_headers["vio_reason"]).value = (
            f"Current counts: {counts_summary}"
        )
        text_ws.cell(target_row, text_headers["vio_content"]).value = (
            f"Suggested actions: {suggested}" if suggested else "Suggested actions: xem caseboard"
        )
        text_ws.cell(target_row, text_headers["portal_text_field_count"]).value = 0
        text_ws.cell(target_row, text_headers["text_layout_variant"]).value = "TXT00_MIXED_REVIEW"
    else:
        text_ws.cell(target_row, text_headers["portal_text_field_count"]).value = 0
        text_ws.cell(target_row, text_headers["text_layout_variant"]).value = "TXT00_ACTION_CONTROL"
    text_ws.cell(target_row, text_headers["reviewed"]).value = (
        "pending_decision" if operation == MIXED_REVIEW_OPERATION else "unchecked"
    )
    text_ws.cell(target_row, text_headers["trace_note"]).value = trace_note
    return is_new_row


def ensure_review_rows(review_ws, review_headers: dict[str, int], *, review_gate_ref: str, action_ref: str, msdn: str, operation: str, trace_note: str) -> int:
    existing: dict[tuple[str, str], int] = {}
    for row in range(2, review_ws.max_row + 1):
        key = (
            clean_text(review_ws.cell(row, review_headers["action_ref"]).value),
            clean_text(review_ws.cell(row, review_headers["gate_code"]).value),
        )
        if all(key):
            existing[key] = row
    gates = [
        ("TEXT_REVIEW_GATE", "Review toan bo text input truoc khi luu/in/trinh", "pending", ""),
        ("UPLOAD_REVIEW_GATE", "Review dung file upload theo co quan/dong portal", "pending", ""),
        ("PRINT_DRAFT_GATE", "Review truoc khi in du thao", "pending", ""),
        ("LIVE_SUBMIT_GATE", "Review cuoi truoc khi trinh that", "blocked", "Chi PASS khi user xac nhan"),
    ]
    inserted = 0
    template_row = 2 if review_ws.max_row >= 2 else 1
    for gate_code, meaning, status, block_reason in gates:
        key = (action_ref, gate_code)
        target_row = existing.get(key)
        if target_row is None:
            target_row = first_available_row(
                review_ws,
                (
                    review_headers["review_gate_ref"],
                    review_headers["action_ref"],
                    review_headers["ma_so_dn"],
                    review_headers["gate_code"],
                ),
            )
            copy_row_style(review_ws, template_row, target_row)
            inserted += 1
        review_ws.cell(target_row, review_headers["review_gate_ref"]).value = review_gate_ref
        review_ws.cell(target_row, review_headers["action_ref"]).value = action_ref
        review_ws.cell(target_row, review_headers["ma_so_dn"]).value = msdn
        review_ws.cell(target_row, review_headers["gate_code"]).value = gate_code
        review_ws.cell(target_row, review_headers["gate_meaning"]).value = meaning
        review_ws.cell(target_row, review_headers["required"]).value = "yes"
        review_ws.cell(target_row, review_headers["status"]).value = status
        review_ws.cell(target_row, review_headers["block_reason"]).value = block_reason
        review_ws.cell(target_row, review_headers["trace_note"]).value = trace_note
    return inserted


def ensure_mixed_review_gate(
    review_ws,
    review_headers: dict[str, int],
    *,
    review_gate_ref: str,
    action_ref: str,
    msdn: str,
    trace_note: str,
) -> int:
    target_row = None
    for row in range(2, review_ws.max_row + 1):
        same_action = clean_text(review_ws.cell(row, review_headers["action_ref"]).value) == action_ref
        same_gate = clean_text(review_ws.cell(row, review_headers["gate_code"]).value) == "MIXED_DECISION_GATE"
        if same_action and same_gate:
            target_row = row
            break

    inserted = 0
    template_row = 2 if review_ws.max_row >= 2 else 1
    if target_row is None:
        target_row = first_available_row(
            review_ws,
            (
                review_headers["review_gate_ref"],
                review_headers["action_ref"],
                review_headers["ma_so_dn"],
                review_headers["gate_code"],
            ),
        )
        copy_row_style(review_ws, template_row, target_row)
        inserted = 1

    review_ws.cell(target_row, review_headers["review_gate_ref"]).value = review_gate_ref
    review_ws.cell(target_row, review_headers["action_ref"]).value = action_ref
    review_ws.cell(target_row, review_headers["ma_so_dn"]).value = msdn
    review_ws.cell(target_row, review_headers["gate_code"]).value = "MIXED_DECISION_GATE"
    review_ws.cell(target_row, review_headers["gate_meaning"]).value = (
        "Chon ADD/DEL phu hop truoc khi tao draft submit"
    )
    review_ws.cell(target_row, review_headers["required"]).value = "yes"
    review_ws.cell(target_row, review_headers["status"]).value = "blocked"
    review_ws.cell(target_row, review_headers["block_reason"]).value = (
        "Can user chon action tu current state da scrape"
    )
    review_ws.cell(target_row, review_headers["trace_note"]).value = trace_note
    return inserted


def sync_step3_to_workbook(step3_path: Path, workbook_path: Path) -> dict[str, Any]:
    restore_control_plane(workbook_path)
    wb = load_workbook(workbook_path)
    queue_ws = wb["01_QUEUE"]
    text_ws = wb["02_TEXT_INPUTS"]
    upload_ws = wb["03_UPLOAD_FILES"]
    review_ws = wb["04_REVIEW_GATES"]
    ensure_text_short_name_column(text_ws)

    queue_headers = find_headers(queue_ws, QUEUE_HEADERS)
    formula_headers = find_queue_header_map(queue_ws)
    text_headers = find_headers(text_ws, TEXT_HEADERS)
    upload_headers = find_headers(upload_ws, UPLOAD_HEADERS)
    review_headers = find_headers(review_ws, REVIEW_HEADERS)
    queue_record_id_col = ensure_record_id_column(queue_ws)
    text_record_id_col = ensure_record_id_column(text_ws)
    upload_record_id_col = ensure_record_id_column(upload_ws)
    review_record_id_col = ensure_record_id_column(review_ws)

    rows = load_step3_rows(step3_path)
    enriched_rows = load_step2_enriched_rows(step3_path)
    mixed_review_rows: list[dict[str, str]] = []
    for enriched in enriched_rows:
        if clean_text(enriched.get("final_route_group")).upper() != "MIXED_REVIEW":
            continue
        if clean_text(enriched.get("needs_user_mixed_decision")).lower() not in {"1", "true", "yes"}:
            continue
        source_ref = clean_text(enriched.get("source_ref"))
        source_row = clean_text(enriched.get("_row_number"))
        mixed_review_rows.append(
            {
                "ma_so_dn": clean_text(enriched.get("ma_so_dn")),
                "hs_action_code": MIXED_REVIEW_OPERATION,
                "hs_business_code": "MIXED",
                "source_row_ref": (
                    f"{source_ref}#row={source_row}" if source_ref else f"intake_row_{source_row}"
                ),
                "payload_note": (
                    f"{clean_text(enriched.get('decision_reason'))}. "
                    f"Suggested: {clean_text(enriched.get('candidate_action_codes')).replace('|', ', ')}"
                ),
                "intake_decision_reason": clean_text(enriched.get("decision_reason")),
                "candidate_action_codes": clean_text(enriched.get("candidate_action_codes")),
                "current_warning_count": clean_text(enriched.get("current_warning_count")),
                "current_violation_count": clean_text(enriched.get("current_violation_count")),
                "current_revocation_count": clean_text(enriched.get("current_revocation_count")),
            }
        )
    rows.extend(mixed_review_rows)
    enterprise_name_by_msdn = map_enterprise_names(queue_ws, queue_headers)
    merge_enterprise_names(enterprise_name_by_msdn, enriched_rows)
    queue_name_backfills = backfill_queue_enterprise_names(queue_ws, queue_headers, enterprise_name_by_msdn)
    enterprise_short_name_by_msdn = {
        msdn: derive_enterprise_short_name(name)
        for msdn, name in enterprise_name_by_msdn.items()
        if clean_text(msdn) and clean_text(name)
    }
    p1_action_ref_by_msdn = map_latest_p1_action_refs(queue_ws, queue_headers)
    queue_row_by_action_ref = map_queue_rows_by_action_ref(queue_ws, queue_headers)
    existing_queue_refs = [clean_text(queue_ws.cell(row, queue_headers["action_ref"]).value) for row in range(2, queue_ws.max_row + 1)]
    queue_record_by_action_ref = ensure_queue_record_ids(
        queue_ws,
        queue_headers["action_ref"],
        queue_record_id_col,
        msdn_col=queue_headers["ma_so_dn"],
        case_code_col=queue_headers["case_code"],
        operation_col=queue_headers["operation"],
        phase_col=queue_headers["phase"],
    )
    existing_text_refs = [clean_text(text_ws.cell(row, text_headers["text_ref"]).value) for row in range(2, text_ws.max_row + 1)]
    existing_upload_refs = [clean_text(upload_ws.cell(row, upload_headers["upload_group_ref"]).value) for row in range(2, upload_ws.max_row + 1)]
    existing_review_refs = [clean_text(review_ws.cell(row, review_headers["review_gate_ref"]).value) for row in range(2, review_ws.max_row + 1)]

    next_stt = max([int(queue_ws.cell(row, queue_headers["stt"]).value or 0) for row in range(2, queue_ws.max_row + 1)] + [0])
    created_date = datetime.now().strftime("%d.%m.%y")
    run_id = f"RUN_{datetime.now().strftime('%Y%m%d')}_P15"
    inserted_queue = 0
    inserted_text = 0
    inserted_upload = 0
    inserted_review = 0
    queue_template_row = 2 if queue_ws.max_row >= 2 else 1

    for row in rows:
        msdn = clean_text(row.get("ma_so_dn"))
        operation = clean_text(row.get("hs_action_code")).upper()
        if not msdn or not operation:
            continue
        source_ref = clean_text(row.get("source_row_ref"))

        action_ref = matching_action_ref_for_source(
            queue_ws,
            queue_headers,
            msdn=msdn,
            operation=operation,
            source_ref=source_ref,
        ) or build_action_ref(
            msdn, operation, existing_queue_refs
        )

        target_row = queue_row_by_action_ref.get(action_ref)
        is_new_queue = target_row is None
        if is_new_queue:
            target_row = next_business_row(queue_ws)
            copy_row_style(queue_ws, queue_template_row, target_row)
            next_stt += 1
            queue_ws.cell(target_row, queue_headers["stt"]).value = next_stt
            queue_ws.cell(target_row, queue_headers["created_date"]).value = created_date
            queue_ws.cell(target_row, queue_headers["run_id"]).value = run_id
            queue_ws.cell(target_row, queue_headers["action_ref"]).value = action_ref
            existing_queue_refs.append(action_ref)
            queue_row_by_action_ref[action_ref] = target_row
            inserted_queue += 1

        existing_text_ref = clean_text(queue_ws.cell(target_row, queue_headers["text_source_ref"]).value)
        existing_upload_ref = clean_text(queue_ws.cell(target_row, queue_headers["upload_group_ref"]).value)
        existing_review_ref = clean_text(queue_ws.cell(target_row, queue_headers["review_gate_ref"]).value)
        next_text_suffix = next_suffix("TXT", existing_text_refs)
        next_upload_suffix = next_suffix("UP_", existing_upload_refs)
        next_review_suffix = next_suffix(
            "RG_",
            [value for value in existing_review_refs if value.startswith("RG_") and not value.startswith("RG_SCRAPE_")],
        )
        generated_text_ref, _, _ = build_text_ref(operation, next_text_suffix)
        text_ref = existing_text_ref or generated_text_ref
        upload_group_ref = existing_upload_ref or (f"UP_{next_upload_suffix:03d}" if operation in ALL_UPLOAD_ACTIONS else "")
        review_gate_ref = existing_review_ref or f"RG_{next_review_suffix:03d}"
        related_p1_ref = p1_action_ref_by_msdn.get(msdn, "")
        existing_related_ref = clean_text(queue_ws.cell(target_row, queue_headers["related_action_ref"]).value)
        existing_relation_type = clean_text(queue_ws.cell(target_row, queue_headers["relation_type"]).value)
        existing_relation_group_ref = clean_text(queue_ws.cell(target_row, queue_headers["relation_group_ref"]).value)
        related_business_ref = ""
        relation_type = existing_relation_type
        if operation.endswith("_REVO"):
            related_business_ref = find_latest_business_action_ref(
                queue_ws,
                queue_headers,
                msdn=msdn,
                business_code="VIO",
            )
            relation_type = relation_type or ("revo_from_vio" if related_business_ref else "independent")
        else:
            relation_type = relation_type or "independent"
        related_action_ref = existing_related_ref or related_business_ref or related_p1_ref
        relation_group_ref = existing_relation_group_ref
        if not relation_group_ref:
            parent_row = queue_row_by_action_ref.get(related_action_ref)
            if parent_row:
                relation_group_ref = clean_text(
                    queue_ws.cell(parent_row, queue_headers["relation_group_ref"]).value
                ) or related_action_ref
            else:
                relation_group_ref = related_p1_ref or action_ref
        payload_note = clean_text(row.get("payload_note")) or clean_text(row.get("intake_decision_reason"))
        record_id = queue_record_id(
            action_ref,
            msdn=msdn,
            case_code=clean_text(row.get("hs_business_code")),
            operation=operation,
            phase="P1_5_PREP" if operation == MIXED_REVIEW_OPERATION else "P2_SUBMIT",
        )

        queue_ws.cell(target_row, queue_headers["ma_so_dn"]).value = msdn
        queue_ws.cell(target_row, queue_headers["enterprise_name"]).value = enterprise_name_by_msdn.get(msdn, "")
        queue_ws.cell(target_row, queue_headers["phase"]).value = (
            "P1_5_PREP" if operation == MIXED_REVIEW_OPERATION else "P2_SUBMIT"
        )
        queue_ws.cell(target_row, queue_headers["lane"]).value = (
            "REVIEW" if operation == MIXED_REVIEW_OPERATION else ("ADD" if operation.startswith("ADD_") else "DEL")
        )
        queue_ws.cell(target_row, queue_headers["operation"]).value = operation
        queue_ws.cell(target_row, queue_headers["mode"]).value = (
            "REVIEW" if operation == MIXED_REVIEW_OPERATION else "DRAFT"
        )
        queue_ws.cell(target_row, queue_headers["status"]).value = (
            "PENDING_REVIEW" if operation == MIXED_REVIEW_OPERATION else "PENDING"
        )
        queue_ws.cell(target_row, queue_headers["draft_submit"]).value = (
            "REVIEW" if operation == MIXED_REVIEW_OPERATION else "DRAFT"
        )
        queue_ws.cell(target_row, queue_headers["case_code"]).value = clean_text(row.get("hs_business_code"))
        queue_ws.cell(target_row, queue_headers["basis_code"]).value = ""
        queue_ws.cell(target_row, queue_headers["agency_code"]).value = "THUE"
        queue_ws.cell(target_row, queue_record_id_col).value = record_id
        queue_record_by_action_ref[action_ref] = record_id
        relation_trace = (
            f"record={record_id}; action={action_ref}; case={clean_text(row.get('hs_business_code')).upper()}; "
            f"related={related_action_ref or '-'}; relation_type={relation_type}; "
            f"group={relation_group_ref or '-'}; source={source_ref or '-'}"
        )
        queue_ws.cell(target_row, queue_headers["text_source_ref"]).value = text_ref
        queue_ws.cell(target_row, queue_headers["upload_group_ref"]).value = upload_group_ref
        queue_ws.cell(target_row, queue_headers["review_gate_ref"]).value = review_gate_ref
        queue_ws.cell(target_row, queue_headers["sqlite_action_id"]).value = clean_text(queue_ws.cell(target_row, queue_headers["sqlite_action_id"]).value)
        queue_ws.cell(target_row, queue_headers["last_checkpoint"]).value = (
            "phase15_mixed_review_synced" if operation == MIXED_REVIEW_OPERATION else "phase15_draft_synced"
        )
        queue_ws.cell(target_row, queue_headers["last_result"]).value = (
            "mixed_review_required" if operation == MIXED_REVIEW_OPERATION else "draft_scaffold_ready"
        )
        queue_ws.cell(target_row, queue_headers["user_note"]).value = f"{payload_note} | {relation_trace}".strip(" |")
        queue_ws.cell(target_row, queue_headers["related_action_ref"]).value = related_action_ref
        queue_ws.cell(target_row, queue_headers["relation_type"]).value = relation_type
        queue_ws.cell(target_row, queue_headers["relation_group_ref"]).value = relation_group_ref
        queue_record_by_action_ref = ensure_queue_record_ids(
            queue_ws,
            queue_headers["action_ref"],
            queue_record_id_col,
            msdn_col=queue_headers["ma_so_dn"],
            case_code_col=queue_headers["case_code"],
            operation_col=queue_headers["operation"],
            phase_col=queue_headers["phase"],
        )
        if operation == "ADD_VIO":
            queue_ws.cell(target_row, queue_headers["vio_date_rule_code"]).value = "SOURCE_DATE_PLUS_10"
        if operation == "ADD_WR":
            queue_ws.cell(target_row, queue_headers["warning_date_rule_code"]).value = "SOURCE_DATE_PLUS_10"
        apply_queue_row_formulas(queue_ws, target_row, formula_headers)

        if text_ref and ensure_text_row(
            text_ws,
            text_headers,
            text_ref=text_ref,
            action_ref=action_ref,
            msdn=msdn,
            enterprise_short_name=enterprise_short_name_by_msdn.get(msdn, ""),
            operation=operation,
            row=row,
            trace_note=f"Draft sync from phase_intake_flow; {relation_trace}",
        ):
            if text_ref not in existing_text_refs:
                existing_text_refs.append(text_ref)
            inserted_text += 1
        if upload_group_ref and operation != MIXED_REVIEW_OPERATION and ensure_upload_row(
            upload_ws,
            upload_headers,
            upload_group_ref=upload_group_ref,
            action_ref=action_ref,
            msdn=msdn,
            operation=operation,
            agency_code="THUE",
            trace_note=f"Draft sync from phase_intake_flow; {relation_trace}",
        ):
            if upload_group_ref not in existing_upload_refs:
                existing_upload_refs.append(upload_group_ref)
            inserted_upload += 1
        if review_gate_ref not in existing_review_refs:
            existing_review_refs.append(review_gate_ref)
        if operation == MIXED_REVIEW_OPERATION:
            inserted_review += ensure_mixed_review_gate(
                review_ws,
                review_headers,
                review_gate_ref=review_gate_ref,
                action_ref=action_ref,
                msdn=msdn,
                trace_note=f"{operation} review scaffold. {relation_trace}",
            )
        else:
            inserted_review += ensure_review_rows(
                review_ws,
                review_headers,
                review_gate_ref=review_gate_ref,
                action_ref=action_ref,
                msdn=msdn,
                operation=operation,
                trace_note=f"{operation} draft scaffold. {relation_trace}",
            )

    reconcile_queue_relation_fields(queue_ws, queue_headers, queue_row_by_action_ref)
    queue_record_by_action_ref = ensure_queue_record_ids(
        queue_ws,
        queue_headers["action_ref"],
        queue_record_id_col,
        msdn_col=queue_headers["ma_so_dn"],
        case_code_col=queue_headers["case_code"],
        operation_col=queue_headers["operation"],
        phase_col=queue_headers["phase"],
    )
    sync_child_record_ids(text_ws, text_headers["action_ref"], text_record_id_col, queue_record_by_action_ref)
    sync_child_record_ids(upload_ws, upload_headers["action_ref"], upload_record_id_col, queue_record_by_action_ref)
    sync_child_record_ids(review_ws, review_headers["action_ref"], review_record_id_col, queue_record_by_action_ref)
    reconcile_child_trace_notes(
        queue_ws,
        queue_headers,
        text_ws,
        text_headers,
        upload_ws,
        upload_headers,
        review_ws,
        review_headers,
        queue_record_id_col,
    )
    compact_queue_sheet(queue_ws)
    compact_control_sheet(
        text_ws,
        (
            text_headers["text_ref"],
            text_headers["action_ref"],
            text_headers["ma_so_dn"],
            text_headers["operation"],
        ),
    )
    compact_control_sheet(
        upload_ws,
        (
            upload_headers["upload_group_ref"],
            upload_headers["action_ref"],
            upload_headers["ma_so_dn"],
            upload_headers["operation"],
        ),
    )
    compact_control_sheet(
        review_ws,
        (
            review_headers["review_gate_ref"],
            review_headers["action_ref"],
            review_headers["ma_so_dn"],
            review_headers["gate_code"],
        ),
    )
    for ws in (queue_ws, text_ws, upload_ws, review_ws):
        if ws.max_row >= 1 and ws.max_column >= 1:
            ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

    apply_control_sheet_views(wb)
    apply_workbook_navigation(wb)
    normalize_workbook_typography(wb)
    wb.save(workbook_path)
    wb.close()
    return {
        "workbook": str(workbook_path),
        "step3_input": str(step3_path),
        "inserted_queue": inserted_queue,
        "inserted_text": inserted_text,
        "inserted_upload": inserted_upload,
        "inserted_review": inserted_review,
        "queue_name_backfills": queue_name_backfills,
    }


def main() -> None:
    args = parse_args()
    step3_path = resolve_step3_input(args.step3_input)
    workbook_path = Path(args.workbook).resolve() if clean_text(args.workbook) else master_workbook_path()
    result = sync_step3_to_workbook(step3_path, workbook_path)
    print(f"Workbook: {result['workbook']}")
    print(f"Step3 input: {result['step3_input']}")
    print(f"Inserted queue rows: {result['inserted_queue']}")
    print(f"Inserted text rows: {result['inserted_text']}")
    print(f"Inserted upload rows: {result['inserted_upload']}")
    print(f"Inserted review rows: {result['inserted_review']}")


if __name__ == "__main__":
    main()
