from __future__ import annotations

from copy import copy
from typing import Any

from openpyxl.styles import Font, PatternFill
from workbook_header_utils import normalize_header_token


TOOL_TEXT_COLUMNS = {
    "01_QUEUE": {
        "Mã lần chạy (Run ID)",
        "Mã tham chiếu thao tác (Action Ref)",
        "Tham chiếu nguồn text (Text source ref)",
        "Tham chiếu nhóm file (Upload group ref)",
        "Tham chiếu checklist (Review gate ref)",
        "Mã thao tác SQLite (SQLite action id)",
        "Checkpoint cuối (Last checkpoint)",
        "Kết quả cuối (Last result)",
        "Ghi chú người dùng (User note)",
        "Ghi chú scrape (Scrape trace note)",
        "Mã thao tác liên quan (Related action ref)",
        "Loại quan hệ (Relation type)",
        "Mã nhóm quan hệ (Relation group ref)",
        "Trạng thái batch (Batch status)",
        "Lần chạy batch gần nhất (Batch last run at)",
        "Kết quả batch gần nhất (Batch last result)",
    },
    "02_TEXT_INPUTS": {
        "Tham chiếu text (Text Ref)",
        "Mã tham chiếu thao tác (Action Ref)",
        "Đã review? (Reviewed?)",
        "Số ô text portal (Portal text field count)",
        "Biến thể text (Text layout variant)",
        "Người review (Reviewer)",
        "Thời điểm review (Review time)",
        "Ghi chú trace (Trace note)",
    },
    "03_UPLOAD_FILES": {
        "Tham chiếu nhóm file (Upload group ref)",
        "Mã tham chiếu thao tác (Action Ref)",
        "Trạng thái upload (Uploaded status)",
        "Thời điểm upload (Uploaded at)",
        "Ghi chú trace (Trace note)",
    },
    "04_REVIEW_GATES": {
        "Tham chiếu checklist (Review gate ref)",
        "Mã tham chiếu thao tác (Action Ref)",
        "Người kiểm tra (Checked by)",
        "Thời điểm kiểm tra (Checked at)",
        "Lý do chặn (Block reason)",
        "Ghi chú trace (Trace note)",
    },
}

HEADER_FILL = PatternFill(fill_type="solid", fgColor="FFE9EFF5")
BODY_FILL = PatternFill(fill_type="solid", fgColor="FFFFFFFF")
TOOL_FILL = PatternFill(fill_type="solid", fgColor="FFF7FAFC")
ATTENTION_FILL = PatternFill(fill_type="solid", fgColor="FFFFF7E6")

COLOR_DARK_TEXT = "FF1F2937"
COLOR_MUTED_TEXT = "FF667085"
COLOR_HEADER_TEXT = "FF0F172A"


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def set_cell_font_flags(cell, *, bold: bool | None = None, italic: bool | None = None) -> None:
    current = cell.font
    cell.font = Font(
        name=current.name,
        sz=current.sz,
        b=current.bold if bold is None else bold,
        i=current.italic if italic is None else italic,
        charset=current.charset,
        u=current.underline,
        strike=current.strike,
        color=copy(current.color),
        vertAlign=current.vertAlign,
        outline=current.outline,
        shadow=current.shadow,
        condense=current.condense,
        extend=current.extend,
        scheme=current.scheme,
        family=current.family,
    )


def set_cell_fill(cell, fill: PatternFill) -> None:
    cell.fill = copy(fill)


def normalize_sheet_typography(ws) -> None:
    header_to_col = {
        clean_text(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if clean_text(ws.cell(1, col).value)
    }
    tool_headers = TOOL_TEXT_COLUMNS.get(ws.title, set())
    tool_header_tokens = {
        "mo_sheet_02_open_text_inputs",
        "quay_lai_sheet_01_back_to_queue",
    }

    for col in range(1, ws.max_column + 1):
        header_cell = ws.cell(1, col)
        set_cell_font_flags(header_cell, bold=True, italic=False)
        set_cell_fill(header_cell, HEADER_FILL)
        header_cell.font = Font(
            name=header_cell.font.name,
            sz=header_cell.font.sz,
            b=True,
            i=False,
            charset=header_cell.font.charset,
            u=header_cell.font.underline,
            strike=header_cell.font.strike,
            color=COLOR_HEADER_TEXT,
            vertAlign=header_cell.font.vertAlign,
            outline=header_cell.font.outline,
            shadow=header_cell.font.shadow,
            condense=header_cell.font.condense,
            extend=header_cell.font.extend,
            scheme=header_cell.font.scheme,
            family=header_cell.font.family,
        )

    for row in range(2, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row, col)
            header = clean_text(ws.cell(1, col).value)
            header_token = normalize_header_token(header)
            is_tool = header in tool_headers or header_token in tool_header_tokens
            is_attention = (
                ws.title == "02_TEXT_INPUTS"
                and header_token in {"trace_note", "text_layout_variant", "portal_text_field_count"}
            )
            if is_tool:
                set_cell_font_flags(cell, bold=False, italic=True)
                set_cell_fill(cell, TOOL_FILL)
                font_color = COLOR_MUTED_TEXT
            else:
                set_cell_font_flags(cell, bold=False, italic=False)
                set_cell_fill(cell, ATTENTION_FILL if is_attention else BODY_FILL)
                font_color = COLOR_DARK_TEXT
            cell.font = Font(
                name=cell.font.name,
                sz=cell.font.sz,
                b=False,
                i=is_tool,
                charset=cell.font.charset,
                u=cell.font.underline,
                strike=cell.font.strike,
                color=font_color,
                vertAlign=cell.font.vertAlign,
                outline=cell.font.outline,
                shadow=cell.font.shadow,
                condense=cell.font.condense,
                extend=cell.font.extend,
                scheme=cell.font.scheme,
                family=cell.font.family,
            )


def normalize_workbook_typography(workbook) -> None:
    for sheet_name in ("01_QUEUE", "02_TEXT_INPUTS", "03_UPLOAD_FILES", "04_REVIEW_GATES"):
        if sheet_name in workbook.sheetnames:
            normalize_sheet_typography(workbook[sheet_name])
