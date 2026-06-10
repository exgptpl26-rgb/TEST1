"""Add ADD_VIO portal date fields to the master workflow workbook.

These fields belong in 01_QUEUE because they are structured date fields, not
free-text portal cells. The submit worker reads them by canonical header alias.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from shutil import copy2

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE

DATE_HEADERS = [
    "Ngày bắt đầu thời hạn VIO (VIO start date)",
    "Ngày kết thúc/Due date VIO (VIO due/end date)",
    "Ngày cảnh báo hệ thống VIO (VIO system alert date)",
    "Số ngày thời hạn VIO (VIO term days)",
    "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)",
]

HEADER_COMMENTS = {
    DATE_HEADERS[0]: (
        "Portal field: Ngay bat dau thoi han. Canonical: violation_start_date. "
        "Nhap dd/MM/yyyy neu user muon override gia tri mac dinh tren portal."
    ),
    DATE_HEADERS[1]: (
        "Portal field: Ngay ket thuc thoi han / due date. Canonical: "
        "violation_end_date. Nhap dd/MM/yyyy."
    ),
    DATE_HEADERS[2]: (
        "Portal field: Ngay canh bao tren he thong. Canonical: "
        "violation_alert_date. Nhap dd/MM/yyyy."
    ),
    DATE_HEADERS[3]: (
        "Cot tinh toan: due/end date - start date. Dung de review, worker khong " "can user nhap."
    ),
    DATE_HEADERS[4]: (
        "Cot tinh toan: alert date - start date. Dung de review, worker khong " "can user nhap."
    ),
}


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"add_vio_dates_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def normalize(value: object) -> str:
    return "" if value is None else str(value).strip()


def header_map(ws) -> dict[str, int]:
    return {
        normalize(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if normalize(ws.cell(1, col).value)
    }


def insert_after_header(ws, anchor_header: str, headers: list[str]) -> None:
    existing = header_map(ws)
    if all(header in existing for header in headers):
        return
    anchor_col = existing.get(anchor_header, ws.max_column)
    missing = [header for header in headers if header not in existing]
    ws.insert_cols(anchor_col + 1, amount=len(missing))
    for offset, header in enumerate(missing, start=1):
        ws.cell(1, anchor_col + offset).value = header


def add_formulas(ws) -> None:
    headers = header_map(ws)
    start_col = headers.get(DATE_HEADERS[0])
    due_col = headers.get(DATE_HEADERS[1])
    alert_col = headers.get(DATE_HEADERS[2])
    term_col = headers.get(DATE_HEADERS[3])
    alert_offset_col = headers.get(DATE_HEADERS[4])
    if not all([start_col, due_col, alert_col, term_col, alert_offset_col]):
        return
    start_letter = get_column_letter(start_col)
    due_letter = get_column_letter(due_col)
    alert_letter = get_column_letter(alert_col)
    term_letter = get_column_letter(term_col)
    alert_offset_letter = get_column_letter(alert_offset_col)
    for row in range(2, ws.max_row + 1):
        if not normalize(ws.cell(row, term_col).value):
            ws.cell(row, term_col).value = (
                f'=IF(OR({start_letter}{row}="",{due_letter}{row}=""),"",'
                f"{due_letter}{row}-{start_letter}{row})"
            )
        if not normalize(ws.cell(row, alert_offset_col).value):
            ws.cell(row, alert_offset_col).value = (
                f'=IF(OR({start_letter}{row}="",{alert_letter}{row}=""),"",'
                f"{alert_letter}{row}-{start_letter}{row})"
            )
        ws.cell(row, start_col).number_format = "dd/mm/yyyy"
        ws.cell(row, due_col).number_format = "dd/mm/yyyy"
        ws.cell(row, alert_col).number_format = "dd/mm/yyyy"
        ws.cell(row, term_col).number_format = "0"
        ws.cell(row, alert_offset_col).number_format = "0"

    ws.column_dimensions[start_letter].width = 16
    ws.column_dimensions[due_letter].width = 18
    ws.column_dimensions[alert_letter].width = 20
    ws.column_dimensions[term_letter].width = 14
    ws.column_dimensions[alert_offset_letter].width = 18


def format_headers(ws) -> None:
    user_fill = PatternFill(fill_type="solid", fgColor="FFF2CC")
    calc_fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
    for header in DATE_HEADERS:
        col = header_map(ws).get(header)
        if not col:
            continue
        cell = ws.cell(1, col)
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        cell.fill = calc_fill if "Số ngày" in header else user_fill
        cell.comment = Comment(HEADER_COMMENTS[header], "BVS_DATE")
        for row in range(2, ws.max_row + 1):
            body = ws.cell(row, col)
            body.font = Font(name=FONT_NAME, size=BODY_SIZE, italic="Số ngày" in header)
            body.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    ws = wb["01_QUEUE"]
    insert_after_header(ws, "Mã căn cứ (Basis code)", DATE_HEADERS)
    add_formulas(ws)
    format_headers(ws)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
