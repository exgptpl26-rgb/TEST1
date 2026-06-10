"""Apply context-aware ADD_VIO date rules to the master workbook.

The workbook remains the user-facing source of control:
- User may manually type VIO start/due/alert dates.
- If those cells are blank, this script can generate them from a rule code.
- Rules live in config/input/add_vio_date_rules.json and can be edited without
  touching Python code.
"""

from __future__ import annotations

import json
from copy import copy
from datetime import datetime, timedelta
from pathlib import Path
from shutil import copy2
from typing import Any

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE

RULE_CONFIG_PATH = Path("config/input/add_vio_date_rules.json")

QUEUE_SHEET = "01_QUEUE"
CODEBOOK_SHEET = "05_CODEBOOK"

HEADER_RULE = "Mã rule ngày VIO (VIO date rule code)"
HEADER_SOURCE_DATE = "Ngày nguồn VIO (VIO source date)"
HEADER_START = "Ngày bắt đầu thời hạn VIO (VIO start date)"
HEADER_DUE = "Ngày kết thúc/Due date VIO (VIO due/end date)"
HEADER_ALERT = "Ngày cảnh báo hệ thống VIO (VIO system alert date)"
HEADER_TERM_INPUT = "Số ngày thời hạn VIO (VIO term days)"
HEADER_ALERT_OFFSET = "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)"

DATE_RULE_HEADERS = [HEADER_RULE, HEADER_SOURCE_DATE]


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"add_vio_date_rules_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def load_rules() -> dict[str, Any]:
    return json.loads(RULE_CONFIG_PATH.read_text(encoding="utf-8"))


def headers(ws) -> dict[str, int]:
    return {
        clean(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if clean(ws.cell(1, col).value)
    }


def insert_missing_headers_after(ws, anchor_header: str, new_headers: list[str]) -> None:
    current = headers(ws)
    missing = [header for header in new_headers if header not in current]
    if not missing:
        return
    anchor_col = current.get(anchor_header, ws.max_column)
    ws.insert_cols(anchor_col + 1, amount=len(missing))
    for offset, header in enumerate(missing, start=1):
        ws.cell(1, anchor_col + offset).value = header


def parse_date(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    text = clean(value)
    if not text:
        return None
    for fmt in ("%d/%m/%Y", "%d.%m.%Y", "%d/%m/%y", "%d.%m.%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def write_date(cell, value: datetime | None) -> None:
    if value is None:
        return
    cell.value = value
    cell.number_format = "dd/mm/yyyy"


def resolve_rule_code(row: dict[str, Any], rules_config: dict[str, Any]) -> str:
    explicit = clean(row.get(HEADER_RULE))
    if explicit:
        return explicit
    basis = clean(row.get("Mã căn cứ (Basis code)"))
    case = clean(row.get("Mã trường hợp (Case code)"))
    basis_defaults = rules_config.get("basis_defaults", {})
    case_defaults = rules_config.get("case_defaults", {})
    return (
        clean(basis_defaults.get(basis))
        or clean(case_defaults.get(case))
        or clean(rules_config.get("default_rule_code"))
        or "PORTAL_DEFAULT"
    )


def int_from_value(value: Any) -> int | None:
    text = clean(value)
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def compute_date(
    rule_part: dict[str, Any],
    *,
    source_date: datetime | None,
    term_days: int | None,
) -> datetime | None:
    source = clean(rule_part.get("source"))
    if source in {"manual_or_blank", "manual_required"}:
        return None
    if source != "source_date" or source_date is None:
        return None
    days = int_from_value(rule_part.get("add_days")) or 0
    if clean(rule_part.get("add_days_from_field")) == "violation_term_days_input":
        days = term_days or 0
    return source_date + timedelta(days=days)


def sheet_row_as_dict(ws, row: int) -> dict[str, Any]:
    current = headers(ws)
    return {header: ws.cell(row, col).value for header, col in current.items()}


def apply_rules_to_queue(ws, rules_config: dict[str, Any]) -> None:
    current = headers(ws)
    needed = [
        HEADER_RULE,
        HEADER_SOURCE_DATE,
        HEADER_START,
        HEADER_DUE,
        HEADER_ALERT,
        HEADER_TERM_INPUT,
        HEADER_ALERT_OFFSET,
    ]
    if any(header not in current for header in needed):
        return

    for row_idx in range(2, ws.max_row + 1):
        row = sheet_row_as_dict(ws, row_idx)
        operation = clean(row.get("Nghiệp vụ (Operation)"))
        if operation != "ADD_VIO":
            continue
        rule_code = resolve_rule_code(row, rules_config)
        rule = rules_config.get("rules", {}).get(rule_code, {})
        ws.cell(row_idx, current[HEADER_RULE]).value = rule_code
        source_date = parse_date(row.get(HEADER_SOURCE_DATE))
        term_days = int_from_value(row.get(HEADER_TERM_INPUT))

        calculated = {
            HEADER_START: compute_date(
                rule.get("start_date", {}), source_date=source_date, term_days=term_days
            ),
            HEADER_DUE: compute_date(
                rule.get("due_date", {}), source_date=source_date, term_days=term_days
            ),
            HEADER_ALERT: compute_date(
                rule.get("alert_date", {}), source_date=source_date, term_days=term_days
            ),
        }
        for header, value in calculated.items():
            col = current[header]
            if not clean(ws.cell(row_idx, col).value):
                write_date(ws.cell(row_idx, col), value)


def format_queue_date_rule_columns(ws) -> None:
    current = headers(ws)
    user_fill = PatternFill(fill_type="solid", fgColor="FFF2CC")
    calc_fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
    comments = {
        HEADER_RULE: (
            "Chon rule sinh ngay theo ngu canh ADD_VIO. Vi du PORTAL_DEFAULT, "
            "SOURCE_DATE_PLUS_10, SOURCE_DATE_PLUS_N, MANUAL_REQUIRED."
        ),
        HEADER_SOURCE_DATE: (
            "Ngay nguon de tinh start/due/alert. Co the la ngay cong van, ngay "
            "quyet dinh, ngay nhan nguon."
        ),
    }
    for header in DATE_RULE_HEADERS:
        col = current.get(header)
        if not col:
            continue
        letter = get_column_letter(col)
        ws.column_dimensions[letter].width = 18 if header == HEADER_RULE else 16
        cell = ws.cell(1, col)
        cell.fill = user_fill
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        cell.comment = Comment(comments[header], "BVS_DATE_RULE")
        for row in range(2, ws.max_row + 1):
            body = ws.cell(row, col)
            body.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=False)
            body.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            if header == HEADER_SOURCE_DATE:
                body.number_format = "dd/mm/yyyy"

    for header in [HEADER_TERM_INPUT, HEADER_ALERT_OFFSET]:
        col = current.get(header)
        if col:
            ws.cell(1, col).fill = calc_fill


def refresh_date_formulas(ws) -> None:
    current = headers(ws)
    start_col = current.get(HEADER_START)
    due_col = current.get(HEADER_DUE)
    alert_col = current.get(HEADER_ALERT)
    term_col = current.get(HEADER_TERM_INPUT)
    alert_offset_col = current.get(HEADER_ALERT_OFFSET)
    if not all([start_col, due_col, alert_col, term_col, alert_offset_col]):
        return
    start_letter = get_column_letter(start_col)
    due_letter = get_column_letter(due_col)
    alert_letter = get_column_letter(alert_col)
    for row in range(2, ws.max_row + 1):
        ws.cell(row, term_col).value = (
            f'=IF(OR({start_letter}{row}="",{due_letter}{row}=""),"",'
            f"{due_letter}{row}-{start_letter}{row})"
        )
        ws.cell(row, alert_offset_col).value = (
            f'=IF(OR({start_letter}{row}="",{alert_letter}{row}=""),"",'
            f"{alert_letter}{row}-{start_letter}{row})"
        )


def append_codebook_rules(ws, rules_config: dict[str, Any]) -> None:
    existing = {
        (clean(ws.cell(row, 1).value), clean(ws.cell(row, 2).value))
        for row in range(2, ws.max_row + 1)
    }
    next_row = ws.max_row + 1
    for rule_code, rule in rules_config.get("rules", {}).items():
        key = ("ADD_VIO_DATE_RULE", rule_code)
        if key in existing:
            continue
        ws.cell(next_row, 1).value = "ADD_VIO_DATE_RULE"
        ws.cell(next_row, 2).value = rule_code
        ws.cell(next_row, 3).value = clean(rule.get("label_vi"))
        ws.cell(next_row, 4).value = clean(rule.get("label_en"))
        ws.cell(next_row, 5).value = clean(rule.get("description_vi"))
        for col in range(1, 6):
            cell = ws.cell(next_row, col)
            cell.font = copy(ws.cell(2, col).font)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        next_row += 1


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    rules_config = load_rules()
    wb = load_workbook(workbook_path)
    queue_ws = wb[QUEUE_SHEET]
    insert_missing_headers_after(queue_ws, "Mã căn cứ (Basis code)", DATE_RULE_HEADERS)
    apply_rules_to_queue(queue_ws, rules_config)
    format_queue_date_rule_columns(queue_ws)
    refresh_date_formulas(queue_ws)
    queue_ws.auto_filter.ref = queue_ws.dimensions

    if CODEBOOK_SHEET in wb.sheetnames:
        append_codebook_rules(wb[CODEBOOK_SHEET], rules_config)

    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
