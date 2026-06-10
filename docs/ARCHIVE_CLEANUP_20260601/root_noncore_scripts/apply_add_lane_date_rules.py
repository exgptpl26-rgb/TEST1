"""Apply contextual date rules for ADD_WR and ADD_VIO workbook rows."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from shutil import copy2
from typing import Any

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill, Protection
from openpyxl.worksheet.datavalidation import DataValidation

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE

WR_CONFIG = Path("config/input/add_wr_date_rules.json")
VIO_CONFIG = Path("config/input/add_vio_date_rules.json")

QUEUE_SHEET = "01_QUEUE"
CODEBOOK_SHEET = "05_CODEBOOK"

LANES = {
    "ADD_WR": {
        "config": WR_CONFIG,
        "rule_header": "Mã rule ngày WR (WR date rule code)",
        "source_header": "Ngày nguồn WR (WR source date)",
        "start_header": "Ngày bắt đầu thời hạn WR (WR start date)",
        "due_header": "Ngày kết thúc/Due date WR (WR due/end date)",
        "alert_header": "Ngày cảnh báo hệ thống WR (WR system alert date)",
        "term_header": "Số ngày thời hạn WR (WR term days)",
        "offset_header": "Số ngày cảnh báo từ ngày bắt đầu WR (WR alert offset days)",
        "operation": "ADD_WR",
        "prefix": "WR",
        "portal_note": "Portal ADD_WR date fields: #START_DATE, #END_DATE, #ALERT_DATE.",
        "term_input_field": "warning_term_days_input",
    },
}


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"lane_date_rules_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def header_map(ws) -> dict[str, int]:
    return {
        clean(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if clean(ws.cell(1, col).value)
    }


def insert_headers_after(ws, anchor: str, new_headers: list[str]) -> None:
    current = header_map(ws)
    missing = [header for header in new_headers if header not in current]
    if not missing:
        return
    anchor_col = current.get(anchor, ws.max_column)
    ws.insert_cols(anchor_col + 1, len(missing))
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


def parse_int(value: Any) -> int | None:
    text = clean(value)
    if not text or text.startswith("="):
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def row_dict(ws, row: int) -> dict[str, Any]:
    return {header: ws.cell(row, col).value for header, col in header_map(ws).items()}


def resolve_rule(row: dict[str, Any], lane: dict[str, str], config: dict[str, Any]) -> str:
    explicit = clean(row.get(lane["rule_header"]))
    if explicit:
        return explicit
    basis = clean(row.get("Mã căn cứ (Basis code)"))
    case = clean(row.get("Mã trường hợp (Case code)"))
    return (
        clean(config.get("basis_defaults", {}).get(basis))
        or clean(config.get("case_defaults", {}).get(case))
        or clean(config.get("default_rule_code"))
        or "PORTAL_DEFAULT"
    )


def compute_date(rule_part: dict[str, Any], source_date: datetime | None, term_days: int | None):
    if clean(rule_part.get("source")) != "source_date" or source_date is None:
        return None
    days = parse_int(rule_part.get("add_days")) or 0
    if clean(rule_part.get("add_days_from_field")):
        days = term_days or 0
    return source_date + timedelta(days=days)


def apply_lane(ws, lane_code: str, lane: dict[str, str], config: dict[str, Any]) -> None:
    insert_headers_after(
        ws,
        "Mã căn cứ (Basis code)",
        [
            lane["rule_header"],
            lane["source_header"],
            lane["start_header"],
            lane["due_header"],
            lane["alert_header"],
            lane["term_header"],
            lane["offset_header"],
        ],
    )
    current = header_map(ws)
    for row_idx in range(2, ws.max_row + 1):
        row = row_dict(ws, row_idx)
        if clean(row.get("Nghiệp vụ (Operation)")) != lane["operation"]:
            continue
        rule_code = resolve_rule(row, lane, config)
        rule = config.get("rules", {}).get(rule_code, {})
        ws.cell(row_idx, current[lane["rule_header"]]).value = rule_code
        source_date = parse_date(row.get(lane["source_header"]))
        term_days = parse_int(row.get(lane["term_header"]))
        calculated = {
            lane["start_header"]: compute_date(rule.get("start_date", {}), source_date, term_days),
            lane["due_header"]: compute_date(rule.get("due_date", {}), source_date, term_days),
            lane["alert_header"]: compute_date(rule.get("alert_date", {}), source_date, term_days),
        }
        for header, value in calculated.items():
            col = current[header]
            if value is not None and not clean(ws.cell(row_idx, col).value):
                ws.cell(row_idx, col).value = value
                ws.cell(row_idx, col).number_format = "dd/mm/yyyy"


def add_validation(ws, lane: dict[str, str]) -> None:
    current = header_map(ws)
    op_col = current.get("Nghiệp vụ (Operation)")
    rule_col = current.get(lane["rule_header"])
    if not op_col or not rule_col:
        return
    op_letter = ws.cell(1, op_col).column_letter
    rule_letter = ws.cell(1, rule_col).column_letter
    for header in [lane["start_header"], lane["due_header"], lane["alert_header"]]:
        col = current.get(header)
        if not col:
            continue
        letter = ws.cell(1, col).column_letter
        dv = DataValidation(
            type="custom",
            formula1=(
                f'=OR({letter}2="",AND(${op_letter}2="{lane["operation"]}",'
                f'${rule_letter}2<>"NO_DATE"))'
            ),
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="Không nhập ngày cho lane/rule này",
            error=(
                "Date field này chỉ nhập khi row đúng nghiệp vụ và date rule không phải NO_DATE."
            ),
        )
        ws.add_data_validation(dv)
        dv.add(f"{letter}2:{letter}{ws.max_row}")


def format_lane(ws, lane: dict[str, str]) -> None:
    current = header_map(ws)
    user_fill = PatternFill(fill_type="solid", fgColor="FFF2CC")
    calc_fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
    all_headers = [
        lane["rule_header"],
        lane["source_header"],
        lane["start_header"],
        lane["due_header"],
        lane["alert_header"],
        lane["term_header"],
        lane["offset_header"],
    ]
    for header in all_headers:
        col = current.get(header)
        if not col:
            continue
        cell = ws.cell(1, col)
        cell.fill = calc_fill if "Số ngày" in header else user_fill
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        cell.comment = Comment(f"{lane['portal_note']} Header: {header}", "BVS_DATE_RULE")
        ws.column_dimensions[cell.column_letter].width = 18
        for row in range(2, ws.max_row + 1):
            body = ws.cell(row, col)
            body.font = Font(name=FONT_NAME, size=BODY_SIZE, italic="Số ngày" in header)
            body.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            if "date" in header.lower() or "Ngày" in header:
                body.number_format = "dd/mm/yyyy"
            body.protection = Protection(locked=False)


def refresh_formulas(ws, lane: dict[str, str]) -> None:
    current = header_map(ws)
    start = current.get(lane["start_header"])
    due = current.get(lane["due_header"])
    alert = current.get(lane["alert_header"])
    term = current.get(lane["term_header"])
    offset = current.get(lane["offset_header"])
    if not all([start, due, alert, term, offset]):
        return
    start_l = ws.cell(1, start).column_letter
    due_l = ws.cell(1, due).column_letter
    alert_l = ws.cell(1, alert).column_letter
    for row in range(2, ws.max_row + 1):
        ws.cell(row, term).value = (
            f'=IF(OR({start_l}{row}="",{due_l}{row}=""),"",{due_l}{row}-{start_l}{row})'
        )
        ws.cell(row, offset).value = (
            f'=IF(OR({start_l}{row}="",{alert_l}{row}=""),"",{alert_l}{row}-{start_l}{row})'
        )


def append_codebook(ws, lane_code: str, config: dict[str, Any]) -> None:
    existing = {
        (clean(ws.cell(r, 1).value), clean(ws.cell(r, 2).value)) for r in range(2, ws.max_row + 1)
    }
    next_row = ws.max_row + 1
    for code, rule in config.get("rules", {}).items():
        group = f"{lane_code}_DATE_RULE"
        if (group, code) in existing:
            continue
        ws.cell(next_row, 1).value = group
        ws.cell(next_row, 2).value = code
        ws.cell(next_row, 3).value = clean(rule.get("label_vi"))
        ws.cell(next_row, 4).value = clean(rule.get("label_en"))
        ws.cell(next_row, 5).value = clean(rule.get("description_vi"))
        next_row += 1


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    ws = wb[QUEUE_SHEET]
    for lane_code, lane in LANES.items():
        config = load_json(Path(lane["config"]))
        apply_lane(ws, lane_code, lane, config)
        format_lane(ws, lane)
        refresh_formulas(ws, lane)
        add_validation(ws, lane)
        if CODEBOOK_SHEET in wb.sheetnames:
            append_codebook(wb[CODEBOOK_SHEET], lane_code, config)
    ws.auto_filter.ref = ws.dimensions
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
