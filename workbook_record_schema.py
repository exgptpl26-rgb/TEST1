from __future__ import annotations

from copy import copy
from typing import Any

from workbook_header_utils import clean_text, normalize_header_token

RECORD_ID_HEADER = "Mã bản ghi (Record ID)"


def ensure_record_id_column(ws) -> int:
    for col in range(1, ws.max_column + 1):
        token = normalize_header_token(ws.cell(1, col).value)
        if token == "record_id" or token.endswith("_record_id") or "record_id" in token:
            return col

    target_col = ws.max_column + 1
    source_col = max(1, ws.max_column)
    source = ws.cell(1, source_col)
    target = ws.cell(1, target_col)
    target.value = RECORD_ID_HEADER
    if source.has_style:
        target._style = copy(source._style)
    target.font = copy(source.font)
    target.fill = copy(source.fill)
    target.border = copy(source.border)
    target.alignment = copy(source.alignment)
    target.number_format = source.number_format
    target.protection = copy(source.protection)
    ws.column_dimensions[target.column_letter].width = max(
        ws.column_dimensions[source.column_letter].width or 14,
        28,
    )
    return target_col


def _safe_token(value: Any) -> str:
    text = clean_text(value).upper()
    for old in (" ", "-", "/", "\\", ".", ",", ":", ";"):
        text = text.replace(old, "_")
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_")


def _action_parts_from_ref(action_ref: Any) -> tuple[str, str, str]:
    text = clean_text(action_ref)
    parts = text.split("__")
    if len(parts) >= 3:
        return parts[0].removeprefix("BHS_"), parts[-2], parts[-1]
    return "", "", ""


def queue_record_id(
    action_ref: Any,
    *,
    msdn: Any = "",
    case_code: Any = "",
    operation: Any = "",
    phase: Any = "",
) -> str:
    ref_msdn, ref_operation, ref_seq = _action_parts_from_ref(action_ref)
    resolved_msdn = _safe_token(msdn or ref_msdn)
    resolved_case = _safe_token(case_code)
    resolved_operation = _safe_token(ref_operation or operation)
    resolved_seq = _safe_token(ref_seq or "001")
    if not resolved_case:
        resolved_case = "SCRAPE" if clean_text(phase).upper() == "P1_SCRAPE" else "GENERAL"
    if not resolved_msdn or not resolved_operation:
        fallback = _safe_token(action_ref)
        return f"REC__{fallback}" if fallback else ""
    return f"REC__{resolved_msdn}__{resolved_case}__{resolved_operation}__{resolved_seq}"


def ensure_queue_record_ids(
    ws,
    action_ref_col: int,
    record_id_col: int,
    *,
    msdn_col: int | None = None,
    case_code_col: int | None = None,
    operation_col: int | None = None,
    phase_col: int | None = None,
) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for row in range(2, ws.max_row + 1):
        action_ref = clean_text(ws.cell(row, action_ref_col).value)
        if not action_ref:
            continue
        record_id = queue_record_id(
            action_ref,
            msdn=ws.cell(row, msdn_col).value if msdn_col else "",
            case_code=ws.cell(row, case_code_col).value if case_code_col else "",
            operation=ws.cell(row, operation_col).value if operation_col else "",
            phase=ws.cell(row, phase_col).value if phase_col else "",
        )
        ws.cell(row, record_id_col).value = record_id
        mapping[action_ref] = record_id
    return mapping


def sync_child_record_ids(ws, action_ref_col: int, record_id_col: int, queue_record_by_action_ref: dict[str, str]) -> int:
    updated = 0
    for row in range(2, ws.max_row + 1):
        action_ref = clean_text(ws.cell(row, action_ref_col).value)
        if not action_ref:
            continue
        record_id = queue_record_by_action_ref.get(action_ref, "")
        if not record_id:
            continue
        if clean_text(ws.cell(row, record_id_col).value) != record_id:
            ws.cell(row, record_id_col).value = record_id
            updated += 1
    return updated
