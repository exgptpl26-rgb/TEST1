from __future__ import annotations


CONTROL_SHEET_FREEZE_PANES = {
    "01_QUEUE": "A2",
    "02_TEXT_INPUTS": "A2",
    "03_UPLOAD_FILES": "A2",
    "04_REVIEW_GATES": "A2",
}


def apply_control_sheet_views(workbook) -> None:
    for sheet_name, freeze_cell in CONTROL_SHEET_FREEZE_PANES.items():
        if sheet_name not in workbook.sheetnames:
            continue
        workbook[sheet_name].freeze_panes = freeze_cell
