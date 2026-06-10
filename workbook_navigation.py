from __future__ import annotations

from copy import copy
from typing import Any

from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from workbook_header_utils import clean_text, normalize_header_token

QUEUE_SHEET = "01_QUEUE"
TEXT_SHEET = "02_TEXT_INPUTS"

QUEUE_TO_TEXT_HEADER = "Mở sheet 02 (Open text inputs)"
TEXT_TO_QUEUE_HEADER = "Quay lại sheet 01 (Back to queue)"

P2_OPERATIONS = {"ADD_WR", "ADD_VIO", "ADD_REVO", "DEL_WR", "DEL_VIO", "DEL_REVO"}


def _find_column_by_header(ws, header: str) -> int | None:
    wanted = normalize_header_token(header)
    for col in range(1, ws.max_column + 1):
        if normalize_header_token(ws.cell(1, col).value) == wanted:
            return col
    return None


def _ensure_column(ws, header: str, *, width: int = 24) -> int:
    existing = _find_column_by_header(ws, header)
    if existing:
        return existing

    target_col = ws.max_column + 1
    source_col = max(1, ws.max_column)
    source = ws.cell(1, source_col)
    target = ws.cell(1, target_col)
    target.value = header
    if source.has_style:
        target._style = copy(source._style)
    target.font = copy(source.font)
    target.fill = copy(source.fill)
    target.border = copy(source.border)
    target.alignment = copy(source.alignment)
    target.number_format = source.number_format
    target.protection = copy(source.protection)
    ws.column_dimensions[get_column_letter(target_col)].width = width
    return target_col


def _style_link(cell) -> None:
    current = cell.font
    cell.font = Font(
        name=current.name,
        sz=current.sz,
        b=False,
        i=current.italic,
        charset=current.charset,
        u="single",
        strike=current.strike,
        color="0563C1",
        vertAlign=current.vertAlign,
        outline=current.outline,
        shadow=current.shadow,
        condense=current.condense,
        extend=current.extend,
        scheme=current.scheme,
        family=current.family,
    )


def _clear_link(cell, value: Any = "") -> None:
    cell.value = value
    cell.hyperlink = None


def _header_lookup(ws) -> dict[str, int]:
    lookup: dict[str, int] = {}
    for col in range(1, ws.max_column + 1):
        token = normalize_header_token(ws.cell(1, col).value)
        if token:
            lookup[token] = col
    return lookup


def _first_matching_col(lookup: dict[str, int], aliases: tuple[str, ...]) -> int | None:
    for alias in aliases:
        wanted = normalize_header_token(alias)
        for token, col in lookup.items():
            if token == wanted or token.endswith(wanted) or wanted in token:
                return col
    return None


def apply_workbook_navigation(wb) -> dict[str, int]:
    """Create stable Excel hyperlinks between 01_QUEUE and 02_TEXT_INPUTS.

    The key is Action Ref. This keeps user navigation tied to the canonical
    action identity even after rows are compacted or sorted.
    """

    if QUEUE_SHEET not in wb.sheetnames or TEXT_SHEET not in wb.sheetnames:
        return {"queue_links": 0, "text_links": 0}

    queue_ws = wb[QUEUE_SHEET]
    text_ws = wb[TEXT_SHEET]

    queue_lookup = _header_lookup(queue_ws)
    text_lookup = _header_lookup(text_ws)

    q_action_col = _first_matching_col(queue_lookup, ("action ref",))
    q_operation_col = _first_matching_col(queue_lookup, ("operation",))
    t_action_col = _first_matching_col(text_lookup, ("action ref",))
    t_operation_col = _first_matching_col(text_lookup, ("operation",))
    if not q_action_col or not q_operation_col or not t_action_col:
        return {"queue_links": 0, "text_links": 0}

    q_nav_col = _ensure_column(queue_ws, QUEUE_TO_TEXT_HEADER)
    t_nav_col = _ensure_column(text_ws, TEXT_TO_QUEUE_HEADER)

    text_row_by_action: dict[str, int] = {}
    for row in range(2, text_ws.max_row + 1):
        action_ref = clean_text(text_ws.cell(row, t_action_col).value)
        if action_ref:
            text_row_by_action[action_ref] = row

    queue_row_by_action: dict[str, int] = {}
    for row in range(2, queue_ws.max_row + 1):
        action_ref = clean_text(queue_ws.cell(row, q_action_col).value)
        if action_ref:
            queue_row_by_action[action_ref] = row

    queue_links = 0
    for row in range(2, queue_ws.max_row + 1):
        action_ref = clean_text(queue_ws.cell(row, q_action_col).value)
        operation = clean_text(queue_ws.cell(row, q_operation_col).value).upper()
        cell = queue_ws.cell(row, q_nav_col)
        text_row = text_row_by_action.get(action_ref)
        if text_row:
            cell.value = f"Open 02 - {operation or 'TEXT'}"
            cell.hyperlink = f"#'{TEXT_SHEET}'!A{text_row}"
            _style_link(cell)
            queue_links += 1
        elif operation in P2_OPERATIONS:
            _clear_link(cell, "Missing 02 row")
        else:
            _clear_link(cell, "")

    text_links = 0
    for row in range(2, text_ws.max_row + 1):
        action_ref = clean_text(text_ws.cell(row, t_action_col).value)
        operation = clean_text(text_ws.cell(row, t_operation_col).value).upper() if t_operation_col else ""
        cell = text_ws.cell(row, t_nav_col)
        if not action_ref:
            _clear_link(cell, "")
            continue
        queue_row = queue_row_by_action.get(action_ref)
        if queue_row:
            cell.value = f"Back 01 - {operation or 'QUEUE'}"
            cell.hyperlink = f"#'{QUEUE_SHEET}'!A{queue_row}"
            _style_link(cell)
            text_links += 1
        else:
            _clear_link(cell, "Missing 01 row")

    for ws in (queue_ws, text_ws):
        if ws.max_row >= 1 and ws.max_column >= 1:
            ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

    return {"queue_links": queue_links, "text_links": text_links}
