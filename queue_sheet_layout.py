"""Helpers for keeping 01_QUEUE compact and user-visible."""

from __future__ import annotations

import re
from copy import copy
from typing import Any

from openpyxl.utils import get_column_letter
from workbook_header_utils import find_headers_by_aliases

CORE_BUSINESS_COLUMNS = (
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
    13,
    14,
    15,
    16,
    17,
    18,
    19,
    20,
    21,
    22,
    25,
    26,
    27,
    30,
    31,
    32,
    33,
    34,
    35,
    36,
    37,
    38,
    39,
    42,
    43,
    44,
    47,
    48,
    49,
)

QUEUE_HEADER_NAMES = {
    "stt": "STT (No.)",
    "scrape_required": "Cần scrape? (Scrape required?)",
    "scrape_sequence": "Lần scrape (Scrape sequence)",
    "ready_for_p2": "Sẵn sàng P2? (Ready for P2?)",
    "scrape_trace_note": "Ghi chú scrape (Scrape trace note)",
    "wr_term_days": "Số ngày thời hạn WR (WR term days)",
    "wr_alert_offset_days": "Số ngày cảnh báo từ ngày bắt đầu WR (WR alert offset days)",
    "vio_term_days": "Số ngày thời hạn VIO (VIO term days)",
    "vio_alert_offset_days": "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)",
}

QUEUE_HEADER_ALIASES = {
    "stt": ("stt", "no"),
    "relation_type": ("relation type",),
    "relation_group_ref": ("relation group ref",),
    "scrape_required": ("scrape required",),
    "scrape_sequence": ("scrape sequence",),
    "ready_for_p2": ("ready for p2",),
    "scrape_trace_note": ("scrape trace note",),
    "wr_term_days": ("wr term days",),
    "wr_alert_offset_days": ("wr alert offset days",),
    "vio_term_days": ("vio term days",),
    "vio_alert_offset_days": ("vio alert offset days",),
}


def find_queue_header_map(ws) -> dict[str, int]:
    return find_headers_by_aliases(ws, QUEUE_HEADER_ALIASES)


def row_has_business_data(ws, row_number: int) -> bool:
    for col in CORE_BUSINESS_COLUMNS:
        if col > ws.max_column:
            continue
        value = ws.cell(row_number, col).value
        if value not in (None, ""):
            return True
    return False


def find_last_business_row(ws) -> int:
    last_row = 1
    for row_number in range(2, ws.max_row + 1):
        if row_has_business_data(ws, row_number):
            last_row = row_number
    return last_row


def next_business_row(ws) -> int:
    return find_last_business_row(ws) + 1


def apply_queue_row_formulas(ws, row_number: int, header_map: dict[str, int]) -> None:
    ws.cell(row_number, header_map["scrape_required"]).value = (
        f'=IF(E{row_number}="","",IF(OR(G{row_number}="P1_SCRAPE",'
        f'I{row_number}="SCRAPE_ONLY",I{row_number}="ADD_WR",I{row_number}="ADD_VIO",'
        f'I{row_number}="ADD_REVO",I{row_number}="DEL_WR",I{row_number}="DEL_VIO",'
        f'I{row_number}="DEL_REVO"),"yes",""))'
    )
    ws.cell(row_number, header_map["scrape_sequence"]).value = (
        f'=IF(E{row_number}="","",COUNTIFS($E$2:E{row_number},E{row_number},'
        f'$G$2:G{row_number},"P1_SCRAPE"))'
    )
    ws.cell(row_number, header_map["ready_for_p2"]).value = (
        f'=IF(E{row_number}="","",IF(OR(G{row_number}="P1_SCRAPE",I{row_number}="SCRAPE_ONLY"),'
        f'IF(Y{row_number}="done","yes","no"),IF(X{row_number}>0,"yes","no")))'
    )
    ws.cell(row_number, header_map["scrape_trace_note"]).value = (
        f'=IF(E{row_number}="","",IF(X{row_number}=0,"chưa có scrape trong workbook",'
        f'"scrape lần "&X{row_number}&" theo workbook"))'
    )
    ws.cell(row_number, header_map["wr_term_days"]).value = (
        f'=IF(OR(Q{row_number}="",R{row_number}=""),"",R{row_number}-Q{row_number})'
    )
    ws.cell(row_number, header_map["wr_alert_offset_days"]).value = (
        f'=IF(OR(Q{row_number}="",S{row_number}=""),"",S{row_number}-Q{row_number})'
    )
    ws.cell(row_number, header_map["vio_term_days"]).value = (
        f'=IF(OR(X{row_number}="",Y{row_number}=""),"",Y{row_number}-X{row_number})'
    )
    ws.cell(row_number, header_map["vio_alert_offset_days"]).value = (
        f'=IF(OR(X{row_number}="",Z{row_number}=""),"",Z{row_number}-X{row_number})'
    )


def _copy_cell(source, target) -> None:
    target.value = source["value"]
    if source["has_style"]:
        target._style = copy(source["style"])
    target.number_format = source["number_format"]
    target.font = copy(source["font"])
    target.fill = copy(source["fill"])
    target.border = copy(source["border"])
    target.alignment = copy(source["alignment"])
    target.protection = copy(source["protection"])
    target._hyperlink = copy(source["hyperlink"]) if source["hyperlink"] else None
    target.comment = copy(source["comment"]) if source["comment"] else None


def _snapshot_cell(cell) -> dict[str, Any]:
    return {
        "value": cell.value,
        "has_style": cell.has_style,
        "style": copy(cell._style) if cell.has_style else None,
        "number_format": cell.number_format,
        "font": copy(cell.font),
        "fill": copy(cell.fill),
        "border": copy(cell.border),
        "alignment": copy(cell.alignment),
        "protection": copy(cell.protection),
        "hyperlink": copy(cell.hyperlink) if cell.hyperlink else None,
        "comment": copy(cell.comment) if cell.comment else None,
    }


def compact_queue_sheet(ws) -> int:
    header_map = find_queue_header_map(ws)
    original_max_row = ws.max_row
    snapshots: list[dict[str, Any]] = []

    for row_number in range(2, ws.max_row + 1):
        if not row_has_business_data(ws, row_number):
            continue
        snapshots.append(
            {
                "height": ws.row_dimensions[row_number].height,
                "cells": [_snapshot_cell(ws.cell(row_number, col)) for col in range(1, ws.max_column + 1)],
            }
        )

    def _cell_value(snapshot: dict[str, Any], col_idx: int) -> str:
        if col_idx <= 0 or col_idx > len(snapshot["cells"]):
            return ""
        value = snapshot["cells"][col_idx - 1]["value"]
        return "" if value is None else str(value).strip()

    def _action_rank(phase: str, operation: str) -> int:
        if phase == "P1_SCRAPE":
            return 0
        order = {
            "MIXED_REVIEW": 5,
            "ADD_WR": 10,
            "ADD_VIO": 20,
            "ADD_REVO": 30,
            "DEL_WR": 40,
            "DEL_VIO": 50,
            "DEL_REVO": 60,
        }
        return order.get(operation, 90)

    def _action_seq(text: str) -> int:
        match = re.search(r"__(\d{3})$", text or "")
        if not match:
            return 0
        try:
            return int(match.group(1))
        except ValueError:
            return 0

    if all(key in header_map for key in ("scrape_required", "scrape_sequence", "ready_for_p2", "scrape_trace_note")):
        msdn_col = 5
        enterprise_name_col = 6
        action_ref_col = 4
        phase_col = 7
        operation_col = 9
        related_action_ref_col = 30 if ws.max_column >= 30 else 0
        relation_type_col = 31 if ws.max_column >= 31 else 0
        relation_group_ref_col = 32 if ws.max_column >= 32 else 0

        snapshots.sort(
            key=lambda snapshot: (
                _cell_value(snapshot, relation_group_ref_col)
                or _cell_value(snapshot, related_action_ref_col)
                or _cell_value(snapshot, action_ref_col),
                _cell_value(snapshot, msdn_col),
                _action_rank(_cell_value(snapshot, phase_col), _cell_value(snapshot, operation_col)),
                _cell_value(snapshot, relation_type_col),
                _action_seq(_cell_value(snapshot, action_ref_col)),
            )
        )

        previous_msdn = ""
        for snapshot in snapshots:
            current_msdn = _cell_value(snapshot, msdn_col)
            if current_msdn and current_msdn == previous_msdn:
                snapshot["cells"][enterprise_name_col - 1]["value"] = ""
            else:
                previous_msdn = current_msdn

    target_row = 2
    for snapshot in snapshots:
        for col_index, source in enumerate(snapshot["cells"], start=1):
            _copy_cell(source, ws.cell(target_row, col_index))
        ws.row_dimensions[target_row].height = snapshot["height"]
        ws.cell(target_row, header_map["stt"]).value = target_row - 1
        apply_queue_row_formulas(ws, target_row, header_map)
        target_row += 1

    for row_number in range(target_row, original_max_row + 1):
        for col in range(1, ws.max_column + 1):
            target = ws.cell(row_number, col)
            target.value = None
            target._hyperlink = None
            target.comment = None

    trailing_rows = original_max_row - (target_row - 1)
    if trailing_rows > 0:
        ws.delete_rows(target_row, trailing_rows)

    if ws.max_row >= 1 and ws.max_column >= 1:
        ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

    ws.sheet_view.topLeftCell = "A1"
    if ws.sheet_view.selection:
        ws.sheet_view.selection[0].activeCell = "A1"
        ws.sheet_view.selection[0].sqref = "A1"
    return len(snapshots)
