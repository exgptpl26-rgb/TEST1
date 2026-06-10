"""Apply large-batch friendly formatting to the master workflow workbook.

This script edits the existing workbook in place. It does not rebuild sheets or
delete user-entered content, so formulas, comments, validations, and styles are
preserved as much as possible.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

WORKBOOK_PATH = Path(
    "data/INPUT_USER/00_MASTER_WORKFLOW/"
    "00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx"
)

FONT_NAME = "Calibri"
HEADER_SIZE = 9
BODY_SIZE = 8
COMMENT_AUTHOR = "BVS_FORMAT"
PRESERVE_USER_LAYOUT = True

ALWAYS_ITALIC_SHEETS = {
    "00_DASHBOARD",
    "05_CODEBOOK",
    "06_SQLITE_LINKS",
    "07_TRACELOG_VIEW",
    "09_ID_CODEBOOK",
}

NARROW_HEADERS = {
    "STT (No.)": 6,
    "No.": 6,
}

MAPPING_KEYWORDS = (
    "MSDN",
    "Phase",
    "Lane",
    "Operation",
    "Mode",
    "Draft/Submit",
    "Case code",
    "Basis code",
    "Agency code",
    "Text source ref",
    "Upload group ref",
    "Review gate ref",
    "Cell code",
    "Portal field",
    "Portal selector",
    "Input text",
    "File path",
    "Upload mode",
    "Required",
    "Reviewed",
    "Gate code",
    "Status",
)

TRACE_KEYWORDS = (
    "Trace",
    "Trace note",
    "Last checkpoint",
    "Last result",
    "checkpoint",
    "result",
    "SQLite",
    "Uploaded status",
    "Uploaded at",
    "Started at",
    "Ended at",
    "Latency",
    "Next action",
    "Archive note",
    "Block reason",
)

TOOL_MANAGED_HEADER_KEYWORDS = (
    "Run ID",
    "Action Ref",
    "SQLite",
    "checkpoint",
    "trace",
    "Latency",
    "Started at",
    "Ended at",
    "STT",
    "No.",
    "Text Ref",
    "Upload group ref",
    "Review gate ref",
)


def text_len(value: object) -> int:
    if value is None:
        return 0
    return len(str(value))


def normalize(value: object) -> str:
    return "" if value is None else str(value).strip()


def estimate_width(header: str, values: list[object], *, is_mapping: bool) -> float:
    if header in NARROW_HEADERS:
        return NARROW_HEADERS[header]

    max_len = max([text_len(header), *(text_len(v) for v in values[:80])], default=8)
    if is_mapping:
        return min(max(max_len * 0.9 + 2, 10), 38)
    return min(max(max_len * 0.75 + 2, 8), 24)


def estimate_row_height(values: list[object], widths: dict[int, float]) -> float:
    max_lines = 1
    for idx, value in enumerate(values, start=1):
        if value is None:
            continue
        width = max(widths.get(idx, 12), 6)
        content = str(value)
        logical_lines = content.count("\n") + 1
        wrapped_lines = max(1, int((len(content) / max(width, 1)) + 0.75))
        max_lines = max(max_lines, min(logical_lines + wrapped_lines - 1, 5))
    return min(max(13, 11 + max_lines * 6), 42)


def is_mapping_header(header: str) -> bool:
    return any(keyword.lower() in header.lower() for keyword in MAPPING_KEYWORDS)


def is_trace_header(header: str) -> bool:
    return any(keyword.lower() in header.lower() for keyword in TRACE_KEYWORDS)


def is_tool_managed_header(header: str) -> bool:
    return any(keyword.lower() in header.lower() for keyword in TOOL_MANAGED_HEADER_KEYWORDS)


def is_formula_cell(cell) -> bool:
    return isinstance(cell.value, str) and cell.value.startswith("=")


def should_use_italic(ws_title: str, row: int, header: str, cell) -> bool:
    if row == 1:
        return True
    if ws_title in ALWAYS_ITALIC_SHEETS:
        return True
    if is_formula_cell(cell):
        return True
    if is_tool_managed_header(header):
        return True
    return False


def add_full_text_comment(cell, header: str) -> None:
    if cell.value is None:
        return
    value = str(cell.value)
    if len(value) < 70:
        return
    existing = cell.comment.text if cell.comment else ""
    if value in existing:
        return
    comment_text = f"{header}\n\nFull text:\n{value}"
    cell.comment = Comment(comment_text[:30000], COMMENT_AUTHOR)


def format_sheet(ws) -> None:
    if ws.max_row < 1 or ws.max_column < 1:
        return

    headers = {col: normalize(ws.cell(1, col).value) for col in range(1, ws.max_column + 1)}
    widths: dict[int, float] = {}

    ws.sheet_view.showGridLines = True
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    for col in range(1, ws.max_column + 1):
        header = headers[col]
        col_letter = get_column_letter(col)
        values = [ws.cell(row, col).value for row in range(2, min(ws.max_row, 120) + 1)]
        mapping_col = is_mapping_header(header)
        trace_col = is_trace_header(header)
        existing_width = ws.column_dimensions[col_letter].width
        if PRESERVE_USER_LAYOUT and existing_width:
            width = existing_width
        else:
            width = estimate_width(header, values, is_mapping=mapping_col)
            if trace_col and not mapping_col:
                width = min(width, 18)
            ws.column_dimensions[col_letter].width = width
        widths[col] = width

    for row in range(1, ws.max_row + 1):
        row_values = [ws.cell(row, col).value for col in range(1, ws.max_column + 1)]
        existing_height = ws.row_dimensions[row].height
        if not (PRESERVE_USER_LAYOUT and existing_height):
            ws.row_dimensions[row].height = (
                22 if row == 1 else estimate_row_height(row_values, widths)
            )
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row, col)
            cell.alignment = Alignment(
                horizontal="center" if row == 1 else "left",
                vertical="top",
                wrap_text=True,
            )
            if row == 1:
                cell.font = Font(
                    name=FONT_NAME,
                    size=HEADER_SIZE,
                    bold=True,
                    color=cell.font.color,
                    italic=True,
                    underline=cell.font.underline,
                )
            else:
                header = headers[col]
                cell.font = Font(
                    name=FONT_NAME,
                    size=BODY_SIZE,
                    bold=cell.font.bold,
                    color=cell.font.color,
                    italic=should_use_italic(ws.title, row, header, cell),
                    underline=cell.font.underline,
                )
                if is_trace_header(header) and not is_mapping_header(header):
                    add_full_text_comment(cell, header)


def main() -> None:
    wb = load_workbook(WORKBOOK_PATH)
    for ws in wb.worksheets:
        format_sheet(ws)
    wb.save(WORKBOOK_PATH)


if __name__ == "__main__":
    main()
