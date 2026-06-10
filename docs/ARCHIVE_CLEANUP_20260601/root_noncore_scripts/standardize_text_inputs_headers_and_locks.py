"""Standardize 02_TEXT_INPUTS headers/order and prevent cross-lane entry."""

from __future__ import annotations

from copy import copy
from datetime import datetime
from pathlib import Path
from shutil import copy2

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE

SHEET = "02_TEXT_INPUTS"

RENAME_HEADERS = {
    "CanCu_CELL_01": "VIO_CanCu_CELL_01 (VIO legal basis/source)",
    "LyDo_CELL_02": "VIO_LyDo_CELL_02 (VIO reason)",
    "NoiDung_CELL_03": "VIO_NoiDung_CELL_03 (VIO content)",
    "NoiNhan_CELL_04": "VIO_NoiNhan_CELL_04 (VIO recipients)",
    "CanhBaoCanCu_CELL_01": "WR_CanCu_CELL_01 (WR legal basis/source)",
    "CanhBaoNoiDung_CELL_02": "WR_NoiDung_CELL_02 (WR content)",
    "CanhBaoNoiNhan_CELL_03": "WR_NoiNhan_CELL_03 (WR recipients)",
}

ORDER = [
    "Tham chiếu text (Text Ref)",
    "Mã tham chiếu thao tác (Action Ref)",
    "Mã số DN (MSDN)",
    "Nghiệp vụ (Operation)",
    "VIO_CanCu_CELL_01 (VIO legal basis/source)",
    "VIO_LyDo_CELL_02 (VIO reason)",
    "VIO_NoiDung_CELL_03 (VIO content)",
    "VIO_NoiNhan_CELL_04 (VIO recipients)",
    "Ngày bắt đầu thời hạn VIO (VIO start date)",
    "Ngày kết thúc/Due date VIO (VIO due/end date)",
    "Ngày cảnh báo hệ thống VIO (VIO system alert date)",
    "Số ngày thời hạn VIO (VIO term days)",
    "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)",
    "WR_CanCu_CELL_01 (WR legal basis/source)",
    "WR_NoiDung_CELL_02 (WR content)",
    "WR_NoiNhan_CELL_03 (WR recipients)",
    "Mã rule ngày WR (WR date rule code)",
    "Ngày nguồn WR (WR source date)",
    "Ngày bắt đầu thời hạn WR (WR start date)",
    "Ngày kết thúc/Due date WR (WR due/end date)",
    "Ngày cảnh báo hệ thống WR (WR system alert date)",
    "Số ngày thời hạn WR (WR term days)",
    "Số ngày cảnh báo từ ngày bắt đầu WR (WR alert offset days)",
    "Đã review? (Reviewed?)",
    "Số ô text portal (Portal text field count)",
    "Biến thể text (Text layout variant)",
    "Người review (Reviewer)",
    "Thời điểm review (Review time)",
    "Ghi chú trace (Trace note)",
]

VIO_HEADERS = set(ORDER[4:13])
WR_HEADERS = set(ORDER[13:23])
HELPER_HEADERS = {
    "Số ô text portal (Portal text field count)",
    "Biến thể text (Text layout variant)",
    "Người review (Reviewer)",
    "Thời điểm review (Review time)",
    "Ghi chú trace (Trace note)",
}


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"text_input_header_lock_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def header_map(ws) -> dict[str, int]:
    return {
        clean(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if clean(ws.cell(1, col).value)
    }


def rename_headers(ws) -> None:
    for col in range(1, ws.max_column + 1):
        value = clean(ws.cell(1, col).value)
        if value in RENAME_HEADERS:
            ws.cell(1, col).value = RENAME_HEADERS[value]


def snapshot_col(ws, col: int) -> list[dict[str, object]]:
    cells = []
    for row in range(1, ws.max_row + 1):
        cell = ws.cell(row, col)
        cells.append(
            {
                "value": cell.value,
                "style": copy(cell._style),
                "font": copy(cell.font),
                "fill": copy(cell.fill),
                "border": copy(cell.border),
                "alignment": copy(cell.alignment),
                "number_format": cell.number_format,
                "protection": copy(cell.protection),
                "comment": copy(cell.comment) if cell.comment else None,
                "hyperlink": copy(cell.hyperlink) if cell.hyperlink else None,
            }
        )
    return cells


def restore_col(ws, col: int, cells: list[dict[str, object]]) -> None:
    for row, payload in enumerate(cells, start=1):
        cell = ws.cell(row, col)
        cell.value = payload["value"]
        cell._style = payload["style"]
        cell.font = payload["font"]
        cell.fill = payload["fill"]
        cell.border = payload["border"]
        cell.alignment = payload["alignment"]
        cell.number_format = payload["number_format"]
        cell.protection = payload["protection"]
        cell.comment = payload["comment"]
        cell.hyperlink = payload["hyperlink"]


def reorder_columns(ws) -> None:
    current = header_map(ws)
    ordered_headers = [header for header in ORDER if header in current]
    trailing = [header for header in current if header not in ordered_headers]
    new_headers = ordered_headers + trailing
    if new_headers == [clean(ws.cell(1, col).value) for col in range(1, ws.max_column + 1)]:
        return
    snapshots = [snapshot_col(ws, current[header]) for header in new_headers]
    dimensions = [
        copy(ws.column_dimensions[ws.cell(1, current[header]).column_letter])
        for header in new_headers
    ]
    for new_col, cells in enumerate(snapshots, start=1):
        restore_col(ws, new_col, cells)
    for col, dim in enumerate(dimensions, start=1):
        letter = ws.cell(1, col).column_letter
        ws.column_dimensions[letter].width = dim.width
        ws.column_dimensions[letter].hidden = dim.hidden


def style_and_validate(ws) -> None:
    headers = header_map(ws)
    op_col = headers["Nghiệp vụ (Operation)"]
    op_letter = ws.cell(1, op_col).column_letter
    grey_fill = PatternFill(fill_type="solid", fgColor="D9D9D9")
    vio_fill = PatternFill(fill_type="solid", fgColor="FFF2CC")
    wr_fill = PatternFill(fill_type="solid", fgColor="DDEBF7")
    review_fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
    helper_fill = PatternFill(fill_type="solid", fgColor="F2F2F2")

    ws.data_validations.dataValidation = []
    ws.conditional_formatting._cf_rules.clear()

    for col in range(1, ws.max_column + 1):
        header = clean(ws.cell(1, col).value)
        letter = ws.cell(1, col).column_letter
        cell = ws.cell(1, col)
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        if header in VIO_HEADERS:
            cell.fill = vio_fill
            ws.column_dimensions[letter].width = 22
            inactive_formula = f'=${op_letter}2<>"ADD_VIO"'
            allowed_operation = "ADD_VIO"
        elif header in WR_HEADERS:
            cell.fill = wr_fill
            ws.column_dimensions[letter].width = 22
            inactive_formula = f'=${op_letter}2<>"ADD_WR"'
            allowed_operation = "ADD_WR"
        elif header == "Đã review? (Reviewed?)":
            cell.fill = review_fill
            ws.column_dimensions[letter].width = 14
            inactive_formula = ""
            allowed_operation = ""
        elif header in HELPER_HEADERS:
            cell.fill = helper_fill
            ws.column_dimensions[letter].hidden = True
            inactive_formula = ""
            allowed_operation = ""
        else:
            cell.fill = helper_fill
            inactive_formula = ""
            allowed_operation = ""

        if header in VIO_HEADERS or header in WR_HEADERS:
            cell.comment = Comment(
                f"Only enter this column when Operation = {allowed_operation}. "
                "Other operation rows are greyed and blocked by validation.",
                "BVS_LOCK",
            )
            data_range = f"{letter}2:{letter}{max(ws.max_row, 5000)}"
            ws.conditional_formatting.add(
                data_range,
                FormulaRule(formula=[inactive_formula], fill=grey_fill),
            )
            dv = DataValidation(
                type="custom",
                formula1=f'=OR({letter}2="",${op_letter}2="{allowed_operation}")',
                allow_blank=True,
                showErrorMessage=True,
                errorTitle="Sai vùng nhập theo nghiệp vụ",
                error=(
                    f"Cột này chỉ dùng cho {allowed_operation}. "
                    "Hãy nhập đúng vùng text/date theo Operation."
                ),
            )
            ws.add_data_validation(dv)
            dv.add(data_range)

    for row in range(2, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row, col)
            header = clean(ws.cell(1, col).value)
            cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=header in HELPER_HEADERS)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

    ws.freeze_panes = "E2"
    ws.auto_filter.ref = ws.dimensions


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    ws = wb[SHEET]
    rename_headers(ws)
    reorder_columns(ws)
    style_and_validate(ws)
    wb.active = wb.sheetnames.index(SHEET)
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
