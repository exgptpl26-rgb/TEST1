"""Helpers for reading 02_TEXT_INPUTS in both long and wide workbook layouts."""

from __future__ import annotations

from typing import Any

TEXT_METADATA_ALIASES = {
    "Tham chiếu text (Text Ref)": "text_ref",
    "Text Ref": "text_ref",
    "Mã tham chiếu thao tác (Action Ref)": "action_ref",
    "Action Ref": "action_ref",
    "Mã số DN (MSDN)": "ma_so_dn",
    "MSDN": "ma_so_dn",
    "Nghiệp vụ (Operation)": "operation",
    "Operation": "operation",
    "Số ô text portal (Portal text field count)": "portal_text_field_count",
    "Portal text field count": "portal_text_field_count",
    "Biến thể text (Text layout variant)": "text_layout_variant",
    "Text layout variant": "text_layout_variant",
    "Đã review? (Reviewed?)": "reviewed",
    "Reviewed? (checked)": "reviewed",
    "Người review (Reviewer)": "reviewer",
    "Reviewer": "reviewer",
    "Thời điểm review (Review time)": "review_time",
    "Review time": "review_time",
    "Ghi chú trace (Trace note)": "trace_note",
    "Trace note": "trace_note",
    "Mã rule ngày WR (WR date rule code)": "warning_date_rule_code",
    "Ngày nguồn WR (WR source date)": "warning_source_date",
    "Ngày bắt đầu thời hạn WR (WR start date)": "warning_start_date",
    "Ngày kết thúc/Due date WR (WR due/end date)": "warning_end_date",
    "Ngày cảnh báo hệ thống WR (WR system alert date)": "warning_alert_date",
    "Số ngày thời hạn WR (WR term days)": "warning_term_days_calc",
    "Số ngày cảnh báo từ ngày bắt đầu WR (WR alert offset days)": (
        "warning_alert_offset_days_calc"
    ),
    "Ngày bắt đầu thời hạn VIO (VIO start date)": "violation_start_date",
    "Ngày kết thúc/Due date VIO (VIO due/end date)": "violation_end_date",
    "Ngày cảnh báo hệ thống VIO (VIO system alert date)": "violation_alert_date",
    "Số ngày thời hạn VIO (VIO term days)": "violation_term_days_calc",
    "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)": (
        "violation_alert_offset_days_calc"
    ),
    "Mã ô (Cell code)": "cell_code",
    "Cell code (Mã ô)": "cell_code",
    "Trường portal tiếng Việt (Portal field VI)": "portal_field_vi",
    "Portal field VI": "portal_field_vi",
    "Selector portal (Portal selector)": "portal_selector",
    "Portal selector": "portal_selector",
    "Nội dung nhập (Input text)": "input_text",
    "Input text (Nội dung nhập)": "input_text",
    "VIO_CanCu_CELL_01 (VIO legal basis/source)": "VIO_CanCu_CELL_01",
    "VIO_LyDo_CELL_02 (VIO reason)": "VIO_LyDo_CELL_02",
    "VIO_NoiDung_CELL_03 (VIO content)": "VIO_NoiDung_CELL_03",
    "VIO_NoiNhan_CELL_04 (VIO recipients)": "VIO_NoiNhan_CELL_04",
    "WR_CanCu_CELL_01 (WR legal basis/source)": "WR_CanCu_CELL_01",
    "WR_NoiDung_CELL_02 (WR content)": "WR_NoiDung_CELL_02",
    "WR_NoiNhan_CELL_03 (WR recipients)": "WR_NoiNhan_CELL_03",
}

CELL_CODE_TO_CANONICAL_FIELD = {
    "CanCu_CELL_01": "violation_source_text",
    "LyDo_CELL_02": "violation_reason_text",
    "NoiDung_CELL_03": "violation_decision_text",
    "NoiNhan_CELL_04": "violation_received_text",
    "CanhBaoCanCu_CELL_01": "warning_source_violation",
    "CanhBaoNoiDung_CELL_02": "warning_decision_violation",
    "CanhBaoNoiNhan_CELL_03": "warning_received_violation",
    "VIO_CanCu_CELL_01": "violation_source_text",
    "VIO_LyDo_CELL_02": "violation_reason_text",
    "VIO_NoiDung_CELL_03": "violation_decision_text",
    "VIO_NoiNhan_CELL_04": "violation_received_text",
    "WR_CanCu_CELL_01": "warning_source_violation",
    "WR_NoiDung_CELL_02": "warning_decision_violation",
    "WR_NoiNhan_CELL_03": "warning_received_violation",
}

WIDE_HEADER_TO_CANONICAL_FIELD = {
    "CanCu_CELL_01": "violation_source_text",
    "LyDo_CELL_02": "violation_reason_text",
    "NoiDung_CELL_03": "violation_decision_text",
    "NoiNhan_CELL_04": "violation_received_text",
    "CanhBaoCanCu_CELL_01": "warning_source_violation",
    "CanhBaoNoiDung_CELL_02": "warning_decision_violation",
    "CanhBaoNoiNhan_CELL_03": "warning_received_violation",
    "VIO_CanCu_CELL_01": "violation_source_text",
    "VIO_LyDo_CELL_02": "violation_reason_text",
    "VIO_NoiDung_CELL_03": "violation_decision_text",
    "VIO_NoiNhan_CELL_04": "violation_received_text",
    "WR_CanCu_CELL_01": "warning_source_violation",
    "WR_NoiDung_CELL_02": "warning_decision_violation",
    "WR_NoiNhan_CELL_03": "warning_received_violation",
}


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_text_header(raw_header: Any) -> str:
    header = clean_text(raw_header)
    if not header:
        return ""
    if header in TEXT_METADATA_ALIASES:
        return TEXT_METADATA_ALIASES[header]
    if "__" in header:
        header = clean_text(header.split("__", 1)[0])
    if header in WIDE_HEADER_TO_CANONICAL_FIELD:
        return header
    return header


def is_long_layout(headers: list[str]) -> bool:
    normalized = {normalize_text_header(header) for header in headers if clean_text(header)}
    return {"text_ref", "action_ref", "cell_code", "input_text"}.issubset(normalized)


def parse_text_input_rows(sheet) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    iterator = sheet.iter_rows(values_only=True)
    try:
        header_row = next(iterator)
    except StopIteration:
        return {}, {}
    headers = [normalize_text_header(value) for value in header_row]
    by_text_ref: dict[str, dict[str, Any]] = {}
    by_action_ref: dict[str, dict[str, Any]] = {}

    if is_long_layout(headers):
        for raw_row in iterator:
            values = [clean_text(value) for value in raw_row]
            if not any(values):
                continue
            row = {
                headers[index]: values[index] if index < len(values) else ""
                for index in range(len(headers))
            }
            text_ref = clean_text(row.get("text_ref"))
            action_ref = clean_text(row.get("action_ref"))
            cell_code = clean_text(row.get("cell_code"))
            input_text = clean_text(row.get("input_text"))
            if not cell_code:
                continue
            payload = by_text_ref.setdefault(
                text_ref or action_ref or f"ROW_{len(by_text_ref)+1:03d}", {}
            )
            if action_ref and not payload.get("action_ref"):
                payload["action_ref"] = action_ref
            if text_ref and not payload.get("text_ref"):
                payload["text_ref"] = text_ref
            if clean_text(row.get("ma_so_dn")) and not payload.get("ma_so_dn"):
                payload["ma_so_dn"] = clean_text(row.get("ma_so_dn"))
            if clean_text(row.get("operation")) and not payload.get("operation"):
                payload["operation"] = clean_text(row.get("operation"))
            payload[cell_code] = input_text
            canonical_field = CELL_CODE_TO_CANONICAL_FIELD.get(cell_code)
            if canonical_field:
                payload[canonical_field] = input_text
            payload.setdefault("portal_text_field_count", 0)
            payload["portal_text_field_count"] = int(payload["portal_text_field_count"]) + 1
        for payload in by_text_ref.values():
            action_ref = clean_text(payload.get("action_ref"))
            if action_ref:
                by_action_ref[action_ref] = payload
        return by_text_ref, by_action_ref

    for raw_row in iterator:
        values = [clean_text(value) for value in raw_row]
        if not any(values):
            continue
        row = {
            headers[index]: values[index] if index < len(values) else ""
            for index in range(len(headers))
        }
        text_ref = clean_text(row.get("text_ref"))
        action_ref = clean_text(row.get("action_ref"))
        payload: dict[str, Any] = {}
        for key, value in row.items():
            if not clean_text(value):
                continue
            if key in WIDE_HEADER_TO_CANONICAL_FIELD:
                payload[key] = value
                payload[WIDE_HEADER_TO_CANONICAL_FIELD[key]] = value
            else:
                payload[key] = value
        ref_key = text_ref or action_ref or f"ROW_{len(by_text_ref)+1:03d}"
        by_text_ref[ref_key] = payload
        if action_ref:
            by_action_ref[action_ref] = payload
    return by_text_ref, by_action_ref


def merge_text_inputs_into_queue_rows(
    queue_rows: list[dict[str, Any]],
    workbook,
    *,
    text_sheet_name: str = "02_TEXT_INPUTS",
) -> list[dict[str, Any]]:
    if text_sheet_name not in workbook.sheetnames:
        return queue_rows
    text_sheet = workbook[text_sheet_name]
    by_text_ref, by_action_ref = parse_text_input_rows(text_sheet)
    merged_rows: list[dict[str, Any]] = []
    for row in queue_rows:
        merged = dict(row)
        text_ref = clean_text(row.get("text_source_ref"))
        action_ref = clean_text(row.get("action_ref"))
        payload = None
        if text_ref and text_ref in by_text_ref:
            payload = by_text_ref[text_ref]
        elif action_ref and action_ref in by_action_ref:
            payload = by_action_ref[action_ref]
        if payload:
            for key, value in payload.items():
                if key in {"text_ref", "action_ref"}:
                    continue
                if clean_text(value) and not clean_text(merged.get(key)):
                    merged[key] = value
            if clean_text(payload.get("portal_text_field_count")) and not clean_text(
                merged.get("portal_text_field_count")
            ):
                merged["portal_text_field_count"] = clean_text(
                    payload.get("portal_text_field_count")
                )
            if clean_text(payload.get("text_layout_variant")) and not clean_text(
                merged.get("text_layout_variant")
            ):
                merged["text_layout_variant"] = clean_text(payload.get("text_layout_variant"))
        merged_rows.append(merged)
    return merged_rows
