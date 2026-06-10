"""Normalize workbook rules: ADD_VIO dates are fixed lane fields.

Current portal finding:
- ADD_VIO always has START_DATE / END_DATE / ALERT_DATE after opening the create
  form, regardless of many basis options.
- ADD_WR remains variant/context-dependent.

This script keeps existing VIO date columns but removes contextual VIO rule
columns from the visible user workflow by moving them to the far right and
hiding them. The worker still reads VIO start/due/alert directly.
"""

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

QUEUE_SHEET = "01_QUEUE"

VIO_RULE_HEADERS = [
    "Mã rule ngày VIO (VIO date rule code)",
    "Ngày nguồn VIO (VIO source date)",
]

VIO_DATE_HEADERS = [
    "Ngày bắt đầu thời hạn VIO (VIO start date)",
    "Ngày kết thúc/Due date VIO (VIO due/end date)",
    "Ngày cảnh báo hệ thống VIO (VIO system alert date)",
    "Số ngày thời hạn VIO (VIO term days)",
    "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)",
]


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"vio_fixed_dates_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def header_map(ws) -> dict[str, int]:
    return {
        clean(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if clean(ws.cell(1, col).value)
    }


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
    dimensions = []
    for old_col in new_order:
        letter = ws.cell(1, old_col).column_letter
        dimensions.append(copy(ws.column_dimensions[letter]))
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

    for col, dim in enumerate(dimensions, start=1):
        letter = ws.cell(1, col).column_letter
        ws.column_dimensions[letter].width = dim.width
        ws.column_dimensions[letter].hidden = dim.hidden


def normalize_vio_columns(ws) -> None:
    move_headers_to_end(ws, VIO_RULE_HEADERS)
    current = header_map(ws)
    user_fill = PatternFill(fill_type="solid", fgColor="FFF2CC")
    calc_fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
    note = (
        "ADD_VIO fixed date field. Portal create form has START_DATE, END_DATE, "
        "ALERT_DATE as lane-level date inputs. Basis code changes legal basis/text "
        "layout, not the existence of these date fields."
    )
    for header in VIO_DATE_HEADERS:
        col = current.get(header)
        if not col:
            continue
        cell = ws.cell(1, col)
        cell.fill = calc_fill if "Số ngày" in header else user_fill
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        cell.comment = Comment(note, "BVS_VIO_DATE")
        ws.column_dimensions[cell.column_letter].hidden = False
        ws.column_dimensions[cell.column_letter].width = 18
        for row in range(2, ws.max_row + 1):
            body = ws.cell(row, col)
            body.font = Font(name=FONT_NAME, size=BODY_SIZE, italic="Số ngày" in header)
            body.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

    current = header_map(ws)
    for header in VIO_RULE_HEADERS:
        col = current.get(header)
        if not col:
            continue
        letter = ws.cell(1, col).column_letter
        ws.column_dimensions[letter].hidden = True
        ws.cell(1, col).comment = Comment(
            "Legacy/helper only. ADD_VIO dates are fixed lane fields; use direct VIO date columns.",
            "BVS_VIO_DATE",
        )


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    ws = wb[QUEUE_SHEET]
    normalize_vio_columns(ws)
    ws.auto_filter.ref = ws.dimensions
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
