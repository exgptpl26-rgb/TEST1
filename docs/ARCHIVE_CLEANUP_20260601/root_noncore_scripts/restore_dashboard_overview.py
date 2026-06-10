"""Restore 00_DASHBOARD as a full workflow overview page.

00_NAV remains the quick navigation sheet. 00_DASHBOARD should explain the
workflow, workbook responsibilities, and where users enter data.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from shutil import copy2

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE

DASHBOARD = "00_DASHBOARD"
NAV = "00_NAV"


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"restore_dashboard_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def clear_sheet(ws) -> None:
    for merged in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(merged))
    for row in ws.iter_rows():
        for cell in row:
            cell.value = None
            cell.hyperlink = None
            cell.comment = None
            cell.fill = PatternFill(fill_type=None)
            cell.border = Border()


def style_title(cell) -> None:
    cell.fill = PatternFill(fill_type="solid", fgColor="1F4E5F")
    cell.font = Font(name=FONT_NAME, size=14, bold=True, color="FFFFFF")
    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)


def style_section(cell) -> None:
    cell.fill = PatternFill(fill_type="solid", fgColor="DDEBF7")
    cell.font = Font(name=FONT_NAME, size=10, bold=True, italic=True)
    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)


def style_body(cell, *, link: bool = False) -> None:
    cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=False)
    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
    if link:
        cell.style = "Hyperlink"


def write_table(ws, start_row: int, headers: list[str], rows: list[list[str]]) -> int:
    thin = Side(style="thin", color="D9E2F3")
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(start_row, col, header)
        cell.fill = PatternFill(fill_type="solid", fgColor="EAF4FF")
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for r_offset, row_values in enumerate(rows, start=1):
        for col, value in enumerate(row_values, start=1):
            cell = ws.cell(start_row + r_offset, col, value)
            style_body(cell)
            cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    return start_row + len(rows) + 2


def restore_dashboard(wb) -> None:
    ws = wb[DASHBOARD]
    clear_sheet(ws)
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A6"

    ws["A1"] = "MASTER WORKFLOW DASHBOARD - Tổng quan vận hành P1/P2/P3"
    style_title(ws["A1"])
    ws.merge_cells("A1:H1")

    ws["A2"] = "Vai trò sheet này (Purpose)"
    style_section(ws["A2"])
    ws["B2"] = (
        "Đây là trang tổng quan workflow. Dùng 00_NAV để chuyển sheet nhanh; "
        "dùng dashboard này để hiểu nhập gì ở đâu và chạy phase nào."
    )
    style_body(ws["B2"])
    ws.merge_cells("B2:H2")

    ws["A3"] = "Mở menu nhanh (Quick nav)"
    style_section(ws["A3"])
    ws["B3"] = "Mở 00_NAV"
    ws["B3"].hyperlink = f"#'{NAV}'!A1"
    style_body(ws["B3"], link=True)
    ws.merge_cells("B3:C3")

    row = 5
    ws.cell(row, 1, "1. Workflow tổng quát (Overall workflow)")
    style_section(ws.cell(row, 1))
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
    row += 1
    row = write_table(
        ws,
        row,
        ["Phase", "User thao tác ở đâu", "Tool/worker làm gì", "Output chính"],
        [
            [
                "P1 Scrape",
                "01_QUEUE: nhập MSDN, Phase/Scrape",
                "Login portal, tìm doanh nghiệp, scrape current state",
                "SQLite + export/snapshot nếu cần",
            ],
            [
                "P2 Submit/Draft",
                "02_TEXT_INPUTS, 03_UPLOAD_FILES, 04_REVIEW_GATES",
                "Điền form portal, upload file, lưu/in/trình theo checklist",
                "Trace SQLite + portal_outputs/PDF",
            ],
            [
                "P3 Export",
                "Config/export hoặc runner export",
                "Xuất Excel/CSV/office theo mode append/new",
                "Folder output cấu hình",
            ],
        ],
    )

    ws.cell(row, 1, "2. Nhập dữ liệu ở đâu (Where to enter data)")
    style_section(ws.cell(row, 1))
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
    row += 1
    row = write_table(
        ws,
        row,
        ["Nhu cầu", "Sheet", "Cột quan trọng", "Ghi chú"],
        [
            [
                "Chạy scrape ban đầu",
                "01_QUEUE",
                "MSDN, Phase, Operation",
                "Queue chỉ điều phối batch/phase; hạn chế nhập nội dung portal tại đây.",
            ],
            [
                "Nhập text/date portal",
                "02_TEXT_INPUTS",
                "CELL_01..CELL_04, WR/VIO date fields, Reviewed?",
                "Mỗi Action Ref/Text Ref là một row thao tác portal.",
            ],
            [
                "Upload file",
                "03_UPLOAD_FILES",
                "Upload group ref, agency/row code, file path",
                "Một action có thể có nhiều file, nhiều cơ quan.",
            ],
            [
                "Review trước submit",
                "04_REVIEW_GATES",
                "Review gate ref, pass/fail, reviewer",
                "Không submit thật nếu review chưa PASS.",
            ],
            [
                "Tra mã",
                "05_CODEBOOK / 09_ID_CODEBOOK",
                "Operation, Case code, Basis code, ID",
                "Sắp tới sẽ merge thành một codebook thống nhất.",
            ],
        ],
    )

    ws.cell(row, 1, "3. Rule quan trọng (Critical rules)")
    style_section(ws.cell(row, 1))
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
    row += 1
    rules = [
        "Root -> Branch -> Leaf: mọi dữ liệu/action phải trace về BHS/MSDN và Action Ref.",
        "01_QUEUE là điều phối. 02_TEXT_INPUTS là nơi nhập text/date portal do user thao tác.",
        "ADD_VIO: start/due/alert là field cứng của lane. Basis code chọn căn cứ pháp lý.",
        "ADD_WR: date field tùy option/case; dùng WR date rule, NO_DATE thì không nhập ngày.",
        "Basis code K6_D69_ND168 = Khoản 6 Điều 69 NĐ168, nhập ở 01_QUEUE -> Mã căn cứ.",
        "Submit thật phải có review gate/checklist và trace đầy đủ.",
        "PDF/portal artifacts sinh ra phải lưu theo naming convention và folder phase.",
    ]
    for item in rules:
        ws.cell(row, 1, f"- {item}")
        style_body(ws.cell(row, 1))
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
        row += 1
    row += 1

    ws.cell(row, 1, "4. Link nhanh (Quick links)")
    style_section(ws.cell(row, 1))
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
    row += 1
    links = [
        ("00_NAV", "Menu chuyển sheet nhanh"),
        ("01_QUEUE", "Queue điều phối"),
        ("02_TEXT_INPUTS", "Nhập text/date portal"),
        ("03_UPLOAD_FILES", "File upload"),
        ("04_REVIEW_GATES", "Review gate"),
        ("05_CODEBOOK", "Codebook hiện tại"),
        ("09_ID_CODEBOOK", "ID codebook hiện tại"),
    ]
    for idx, (sheet, note) in enumerate(links, start=1):
        ws.cell(row, 1, idx)
        ws.cell(row, 2, sheet)
        ws.cell(row, 3, note)
        ws.cell(row, 4, f"Mở {sheet}")
        ws.cell(row, 4).hyperlink = f"#'{sheet}'!A1"
        ws.cell(row, 4).style = "Hyperlink"
        for col in range(1, 5):
            style_body(ws.cell(row, col), link=(col == 4))
        row += 1

    ws["A1"].comment = Comment(
        "00_DASHBOARD = overview. 00_NAV = quick navigation.", "BVS_DASHBOARD"
    )
    widths = {"A": 18, "B": 26, "C": 34, "D": 26, "E": 18, "F": 18, "G": 18, "H": 18}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    for r in range(1, row + 1):
        ws.row_dimensions[r].height = 24


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    restore_dashboard(wb)
    wb.active = wb.sheetnames.index(DASHBOARD)
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
