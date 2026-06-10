"""Repair workbook navigation without changing data headers.

Adds:
- A compact 00_NAV sheet next to 00_DASHBOARD.
- A hyperlink on A1 of every non-dashboard sheet back to 00_NAV.

The text in A1 is not changed because runners read row 1 headers.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from shutil import copy2

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE

NAV_SHEET = "00_NAV"
DASHBOARD_SHEET = "00_DASHBOARD"

SHEET_NOTES = {
    "00_DASHBOARD": "Tong quan workflow va dieu huong day du.",
    "01_QUEUE": "Hang cho dieu phoi phase/scrape/action.",
    "02_TEXT_INPUTS": "Nhap text va ngay portal.",
    "03_UPLOAD_FILES": "Mapping file upload.",
    "04_REVIEW_GATES": "Checklist review truoc khi submit.",
    "05_CODEBOOK": "Ma nghiep vu, case, basis, rule.",
    "06_SQLITE_LINKS": "Huong dan bang/view SQLite.",
    "07_TRACELOG_VIEW": "Trace/checkpoint/result.",
    "08_DA_XU_LY": "Ho so da xu ly.",
    "09_ID_CODEBOOK": "Chu giai ID noi cac sheet.",
}


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"repair_nav_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def ensure_nav_sheet(wb) -> None:
    if NAV_SHEET in wb.sheetnames:
        ws = wb[NAV_SHEET]
        for row in ws.iter_rows():
            for cell in row:
                cell.value = None
                cell.hyperlink = None
                cell.comment = None
    else:
        ws = wb.create_sheet(NAV_SHEET)

    # Keep dashboard and nav at the beginning.
    for sheet_name in [DASHBOARD_SHEET, NAV_SHEET]:
        if sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            wb._sheets.remove(sheet)
            insert_at = 0 if sheet_name == DASHBOARD_SHEET else 1
            wb._sheets.insert(insert_at, sheet)

    ws = wb[NAV_SHEET]
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A4"
    ws["A1"] = "MENU ĐIỀU HƯỚNG NHANH (QUICK NAVIGATION)"
    ws["A1"].fill = PatternFill(fill_type="solid", fgColor="1F4E5F")
    ws["A1"].font = Font(name=FONT_NAME, size=12, bold=True, color="FFFFFF")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("A1:D1")

    headers = ["Sheet", "Mo nhanh", "Dung khi nao", "Meo"]
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(3, col, header)
        cell.fill = PatternFill(fill_type="solid", fgColor="DDEBF7")
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)

    row = 4
    for sheet_name in wb.sheetnames:
        if sheet_name == NAV_SHEET:
            continue
        ws.cell(row, 1, sheet_name)
        link = ws.cell(row, 2, f"Mở {sheet_name}")
        link.hyperlink = f"#'{sheet_name}'!A1"
        link.style = "Hyperlink"
        ws.cell(row, 3, SHEET_NOTES.get(sheet_name, "Sheet nghiep vu."))
        ws.cell(row, 4, "Bấm A1 ở sheet bất kỳ để quay về menu này")
        for col in range(1, 5):
            cell = ws.cell(row, col)
            cell.font = Font(name=FONT_NAME, size=BODY_SIZE)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        row += 1

    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 44
    ws.column_dimensions["D"].width = 34


def add_back_links(wb) -> None:
    for ws in wb.worksheets:
        ws.sheet_state = "visible"
        if ws.title in {NAV_SHEET, DASHBOARD_SHEET}:
            continue
        cell = ws["A1"]
        cell.hyperlink = f"#'{NAV_SHEET}'!A1"
        existing = cell.comment.text if cell.comment else ""
        note = "Navigation: click this A1 header cell to return to 00_NAV."
        if note not in existing:
            cell.comment = Comment(f"{existing}\n\n{note}".strip(), "BVS_NAV")


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    ensure_nav_sheet(wb)
    add_back_links(wb)
    wb.active = wb.sheetnames.index(NAV_SHEET)
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
