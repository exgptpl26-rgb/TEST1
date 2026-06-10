"""Group and format 02_TEXT_INPUTS for batch-friendly user entry."""

from __future__ import annotations

from copy import copy
from datetime import datetime
from pathlib import Path
from shutil import copy2

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE

SHEET = "02_TEXT_INPUTS"

OPERATION_ORDER = {
    "ADD_WR": 10,
    "ADD_VIO": 20,
    "ADD_REVO": 30,
    "DEL_WR": 40,
    "DEL_VIO": 50,
    "DEL_REVO": 60,
}

OPERATION_FILLS = {
    "ADD_WR": "EAF4FF",
    "ADD_VIO": "FFF2CC",
    "ADD_REVO": "E2F0D9",
    "DEL_WR": "FCE4D6",
    "DEL_VIO": "F4CCCC",
    "DEL_REVO": "D9EAD3",
}

WR_HEADERS = {
    "CanhBaoCanCu_CELL_01",
    "CanhBaoNoiDung_CELL_02",
    "CanhBaoNoiNhan_CELL_03",
    "Mã rule ngày WR (WR date rule code)",
    "Ngày nguồn WR (WR source date)",
    "Ngày bắt đầu thời hạn WR (WR start date)",
    "Ngày kết thúc/Due date WR (WR due/end date)",
    "Ngày cảnh báo hệ thống WR (WR system alert date)",
    "Số ngày thời hạn WR (WR term days)",
    "Số ngày cảnh báo từ ngày bắt đầu WR (WR alert offset days)",
}

VIO_HEADERS = {
    "CanCu_CELL_01",
    "LyDo_CELL_02",
    "NoiDung_CELL_03",
    "NoiNhan_CELL_04",
    "Ngày bắt đầu thời hạn VIO (VIO start date)",
    "Ngày kết thúc/Due date VIO (VIO due/end date)",
    "Ngày cảnh báo hệ thống VIO (VIO system alert date)",
    "Số ngày thời hạn VIO (VIO term days)",
    "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)",
}


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"text_inputs_grouping_{ts}"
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


def snapshot_row(ws, row: int) -> list[dict[str, object]]:
    cells = []
    for col in range(1, ws.max_column + 1):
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


def restore_row(ws, row: int, cells: list[dict[str, object]]) -> None:
    for col, payload in enumerate(cells, start=1):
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


def sort_rows(ws) -> None:
    headers = header_map(ws)
    op_col = headers.get("Nghiệp vụ (Operation)")
    msdn_col = headers.get("Mã số DN (MSDN)")
    action_col = headers.get("Mã tham chiếu thao tác (Action Ref)")
    if not op_col or ws.max_row <= 2:
        return
    rows = [snapshot_row(ws, row) for row in range(2, ws.max_row + 1)]

    def row_key(cells: list[dict[str, object]]) -> tuple[object, ...]:
        op = clean(cells[op_col - 1]["value"])
        msdn = clean(cells[msdn_col - 1]["value"]) if msdn_col else ""
        action = clean(cells[action_col - 1]["value"]) if action_col else ""
        return (OPERATION_ORDER.get(op, 999), op, msdn, action)

    rows.sort(key=row_key)
    for index, cells in enumerate(rows, start=2):
        restore_row(ws, index, cells)


def apply_group_format(ws) -> None:
    headers = header_map(ws)
    op_col = headers.get("Nghiệp vụ (Operation)")
    if not op_col:
        return
    for col in range(1, ws.max_column + 1):
        header = clean(ws.cell(1, col).value)
        cell = ws.cell(1, col)
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        if header in WR_HEADERS:
            cell.fill = PatternFill(fill_type="solid", fgColor="DDEBF7")
        elif header in VIO_HEADERS:
            cell.fill = PatternFill(fill_type="solid", fgColor="FFF2CC")
        elif "Reviewed" in header or "review" in header.lower():
            cell.fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
        else:
            cell.fill = PatternFill(fill_type="solid", fgColor="F2F2F2")

    previous_op = ""
    for row in range(2, ws.max_row + 1):
        operation = clean(ws.cell(row, op_col).value)
        fill = PatternFill(fill_type="solid", fgColor=OPERATION_FILLS.get(operation, "FFFFFF"))
        is_new_group = operation and operation != previous_op
        previous_op = operation or previous_op
        if is_new_group:
            ws.row_dimensions[row].height = 34
        else:
            ws.row_dimensions[row].height = 28
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row, col)
            header = clean(ws.cell(1, col).value)
            cell.fill = fill
            cell.font = Font(
                name=FONT_NAME,
                size=BODY_SIZE,
                italic=header
                in {
                    "Số ô text portal (Portal text field count)",
                    "Biến thể text (Text layout variant)",
                    "Người review (Reviewer)",
                    "Thời điểm review (Review time)",
                    "Ghi chú trace (Trace note)",
                },
            )
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

    ws["D1"].comment = Comment(
        "Rows are sorted/grouped by Operation first, then MSDN and Action Ref. "
        "This keeps ADD_WR rows near ADD_WR rows and ADD_VIO rows near ADD_VIO rows.",
        "BVS_GROUPING",
    )


def add_filter_and_freeze(ws) -> None:
    ws.freeze_panes = "E2"
    ws.auto_filter.ref = ws.dimensions
    widths = {
        "A": 14,
        "B": 28,
        "C": 14,
        "D": 14,
        "E": 28,
        "F": 28,
        "G": 34,
        "H": 28,
        "I": 24,
        "J": 26,
        "K": 24,
        "L": 14,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    ws = wb[SHEET]
    sort_rows(ws)
    apply_group_format(ws)
    add_filter_and_freeze(ws)
    wb.active = wb.sheetnames.index(SHEET)
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
