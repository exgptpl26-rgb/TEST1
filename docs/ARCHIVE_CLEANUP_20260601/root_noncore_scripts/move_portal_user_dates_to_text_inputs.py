"""Move user-operated portal date inputs from 01_QUEUE to 02_TEXT_INPUTS.

New workbook rule:
- 01_QUEUE is the orchestration/scrape/phase queue.
- 02_TEXT_INPUTS stores user-operated portal values: text cells and date fields.
"""

from __future__ import annotations

from copy import copy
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

QUEUE_SHEET = "01_QUEUE"
TEXT_SHEET = "02_TEXT_INPUTS"

DATE_HEADERS = [
    "Mã rule ngày WR (WR date rule code)",
    "Ngày nguồn WR (WR source date)",
    "Ngày bắt đầu thời hạn WR (WR start date)",
    "Ngày kết thúc/Due date WR (WR due/end date)",
    "Ngày cảnh báo hệ thống WR (WR system alert date)",
    "Số ngày thời hạn WR (WR term days)",
    "Số ngày cảnh báo từ ngày bắt đầu WR (WR alert offset days)",
    "Ngày bắt đầu thời hạn VIO (VIO start date)",
    "Ngày kết thúc/Due date VIO (VIO due/end date)",
    "Ngày cảnh báo hệ thống VIO (VIO system alert date)",
    "Số ngày thời hạn VIO (VIO term days)",
    "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)",
]

TEXT_META_HEADERS = [
    "Số ô text portal (Portal text field count)",
    "Biến thể text (Text layout variant)",
    "Người review (Reviewer)",
    "Thời điểm review (Review time)",
    "Ghi chú trace (Trace note)",
]


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"user_dates_to_text_inputs_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def header_map(ws) -> dict[str, int]:
    return {
        clean(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if clean(ws.cell(1, col).value)
    }


def append_missing_headers(ws, new_headers: list[str]) -> None:
    current = header_map(ws)
    next_col = ws.max_column + 1
    for header in new_headers:
        if header in current:
            continue
        ws.cell(1, next_col).value = header
        next_col += 1


def copy_cell_value_and_format(source, target) -> None:
    target.value = source.value
    target.number_format = source.number_format
    target.font = copy(source.font)
    target.fill = copy(source.fill)
    target.border = copy(source.border)
    target.alignment = copy(source.alignment)
    target.protection = copy(source.protection)
    target.comment = copy(source.comment) if source.comment else None


def sync_existing_queue_dates_to_text_sheet(queue_ws, text_ws) -> None:
    queue_headers = header_map(queue_ws)
    text_headers = header_map(text_ws)
    text_by_action = {}
    text_action_col = text_headers.get("Mã tham chiếu thao tác (Action Ref)")
    if not text_action_col:
        return
    for row in range(2, text_ws.max_row + 1):
        action_ref = clean(text_ws.cell(row, text_action_col).value)
        if action_ref:
            text_by_action[action_ref] = row
    queue_action_col = queue_headers.get("Mã tham chiếu thao tác (Action Ref)")
    if not queue_action_col:
        return
    for qrow in range(2, queue_ws.max_row + 1):
        action_ref = clean(queue_ws.cell(qrow, queue_action_col).value)
        if not action_ref or action_ref not in text_by_action:
            continue
        trow = text_by_action[action_ref]
        for header in DATE_HEADERS:
            qcol = queue_headers.get(header)
            tcol = text_headers.get(header)
            if not qcol or not tcol:
                continue
            if clean(text_ws.cell(trow, tcol).value):
                continue
            copy_cell_value_and_format(queue_ws.cell(qrow, qcol), text_ws.cell(trow, tcol))


def move_headers_to_end(ws, headers_to_move: list[str]) -> None:
    current = header_map(ws)
    move_cols = [current[h] for h in headers_to_move if h in current]
    if not move_cols:
        return
    keep_cols = [col for col in range(1, ws.max_column + 1) if col not in move_cols]
    new_order = keep_cols + move_cols
    if new_order == list(range(1, ws.max_column + 1)):
        return
    max_row = ws.max_row
    snapshots = []
    dims = []
    for old_col in new_order:
        letter = get_column_letter(old_col)
        dims.append(copy(ws.column_dimensions[letter]))
        col_cells = []
        for row in range(1, max_row + 1):
            source = ws.cell(row, old_col)
            col_cells.append(
                {
                    "value": source.value,
                    "style": copy(source._style),
                    "font": copy(source.font),
                    "fill": copy(source.fill),
                    "border": copy(source.border),
                    "alignment": copy(source.alignment),
                    "number_format": source.number_format,
                    "protection": copy(source.protection),
                    "comment": copy(source.comment) if source.comment else None,
                    "hyperlink": copy(source.hyperlink) if source.hyperlink else None,
                }
            )
        snapshots.append(col_cells)
    for new_col, col_cells in enumerate(snapshots, start=1):
        for row, payload in enumerate(col_cells, start=1):
            target = ws.cell(row, new_col)
            target.value = payload["value"]
            target._style = payload["style"]
            target.font = payload["font"]
            target.fill = payload["fill"]
            target.border = payload["border"]
            target.alignment = payload["alignment"]
            target.number_format = payload["number_format"]
            target.protection = payload["protection"]
            target.comment = payload["comment"]
            target.hyperlink = payload["hyperlink"]
    for col, dim in enumerate(dims, start=1):
        letter = get_column_letter(col)
        ws.column_dimensions[letter].width = dim.width
        ws.column_dimensions[letter].hidden = dim.hidden


def format_text_sheet(ws) -> None:
    current = header_map(ws)
    date_fill = PatternFill(fill_type="solid", fgColor="DDEBF7")
    calc_fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
    meta_fill = PatternFill(fill_type="solid", fgColor="F2F2F2")
    for header in DATE_HEADERS:
        col = current.get(header)
        if not col:
            continue
        cell = ws.cell(1, col)
        cell.fill = calc_fill if "Số ngày" in header else date_fill
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        cell.comment = Comment(
            "Portal date input. User thao tac tai sheet 02; worker merge ve queue khi run.",
            "BVS_DATE",
        )
        ws.column_dimensions[cell.column_letter].hidden = False
        ws.column_dimensions[cell.column_letter].width = 18
        for row in range(2, ws.max_row + 1):
            body = ws.cell(row, col)
            body.font = Font(name=FONT_NAME, size=BODY_SIZE, italic="Số ngày" in header)
            body.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            if "date" in header.lower() or "Ngày" in header:
                body.number_format = "dd/mm/yyyy"
    for header in TEXT_META_HEADERS:
        col = current.get(header)
        if col:
            cell = ws.cell(1, col)
            cell.fill = meta_fill
            ws.column_dimensions[cell.column_letter].hidden = True


def hide_queue_date_columns(ws) -> None:
    current = header_map(ws)
    move_headers_to_end(ws, DATE_HEADERS)
    current = header_map(ws)
    for header in DATE_HEADERS:
        col = current.get(header)
        if col:
            letter = get_column_letter(col)
            ws.column_dimensions[letter].hidden = True
            ws.cell(1, col).comment = Comment(
                "Helper mirror only. User enters portal dates in 02_TEXT_INPUTS.",
                "BVS_DATE",
            )


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    queue_ws = wb[QUEUE_SHEET]
    text_ws = wb[TEXT_SHEET]
    append_missing_headers(text_ws, DATE_HEADERS)
    sync_existing_queue_dates_to_text_sheet(queue_ws, text_ws)
    move_headers_to_end(text_ws, TEXT_META_HEADERS)
    format_text_sheet(text_ws)
    hide_queue_date_columns(queue_ws)
    text_ws.freeze_panes = "E2"
    text_ws.auto_filter.ref = text_ws.dimensions
    queue_ws.auto_filter.ref = queue_ws.dimensions
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
