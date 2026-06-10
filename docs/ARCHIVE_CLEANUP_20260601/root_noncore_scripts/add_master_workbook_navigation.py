"""Add a quick navigation hub to the master workflow workbook dashboard."""

from __future__ import annotations

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from format_workflow_workbook import FONT_NAME, WORKBOOK_PATH

NAV_TITLE_FILL = PatternFill(fill_type="solid", fgColor="D9EAF7")
NAV_LINK_FILL = PatternFill(fill_type="solid", fgColor="F4F9FD")
NAV_GUIDE_FILL = PatternFill(fill_type="solid", fgColor="FFF4D6")


SHEET_LABELS = {
    "00_DASHBOARD": "Điểm vào / Điều hướng (Entry / Navigation)",
    "01_QUEUE": "Hàng chờ chính (Main queue)",
    "02_TEXT_INPUTS": "Nội dung nhập (Text inputs)",
    "03_UPLOAD_FILES": "Tệp tải lên (Upload files)",
    "04_REVIEW_GATES": "Cổng kiểm soát review (Review gates)",
    "05_CODEBOOK": "Bảng mã (Codebook)",
    "06_SQLITE_LINKS": "Liên kết SQLite (SQLite links)",
    "07_TRACELOG_VIEW": "Tracelog nhanh (Quick tracelog)",
    "08_DA_XU_LY": "Đã xử lý (Processed)",
    "09_ID_CODEBOOK": "Chú giải ID (ID codebook)",
}


def add_navigation() -> None:
    wb = load_workbook(WORKBOOK_PATH)
    ws = wb["00_DASHBOARD"]

    for merged_range in list(ws.merged_cells.ranges):
        min_col, min_row, max_col, max_row = merged_range.bounds
        if 9 <= min_row <= 40 or 9 <= max_row <= 40:
            ws.unmerge_cells(str(merged_range))

    # Clear only the dashboard navigation block area to avoid touching user data elsewhere.
    for row in ws.iter_rows(min_row=9, max_row=26, min_col=1, max_col=6):
        for cell in row:
            cell.value = None
            cell.hyperlink = None
            cell.style = "Normal"

    ws["A9"] = "Điều hướng nhanh giữa các sheet (Quick sheet navigator)"
    ws["A9"].font = Font(name=FONT_NAME, size=10, bold=True, italic=True)
    ws["A9"].fill = NAV_TITLE_FILL
    ws["A9"].alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.merge_cells("A9:F9")

    headers = [
        "STT (No.)",
        "Tên sheet (Sheet name)",
        "Ý nghĩa (Meaning)",
        "Bấm để mở (Click to open)",
    ]
    for col, value in enumerate(headers, start=1):
        cell = ws.cell(10, col, value)
        cell.font = Font(name=FONT_NAME, size=9, bold=True, italic=True)
        cell.fill = NAV_LINK_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    row = 11
    for idx, sheet_name in enumerate(wb.sheetnames, start=1):
        label = SHEET_LABELS.get(sheet_name, sheet_name)
        ws.cell(row, 1, idx)
        ws.cell(row, 2, sheet_name)
        ws.cell(row, 3, label)
        link_cell = ws.cell(row, 4, f"Mở {sheet_name}")
        link_cell.hyperlink = f"#'{sheet_name}'!A1"
        link_cell.style = "Hyperlink"
        for col in range(1, 5):
            cell = ws.cell(row, col)
            cell.font = Font(name=FONT_NAME, size=8, italic=True)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        row += 1

    ws[f"A{row + 1}"] = "Mẹo chuyển sheet nhanh trong Excel (Excel quick navigation tips)"
    ws[f"A{row + 1}"].font = Font(name=FONT_NAME, size=10, bold=True, italic=True)
    ws[f"A{row + 1}"].fill = NAV_GUIDE_FILL
    ws[f"A{row + 1}"].alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.merge_cells(start_row=row + 1, start_column=1, end_row=row + 1, end_column=6)

    tips = [
        "Ctrl + Page Down = sang sheet bên phải (next sheet)",
        "Ctrl + Page Up = sang sheet bên trái (previous sheet)",
        "Right-click mũi tên điều hướng sheet ở góc trái dưới Excel = mở danh sách sheet để nhảy nhanh",
        "Ưu tiên dùng 00_DASHBOARD như hub điều hướng thay vì kéo thanh tab sheet",
    ]
    for offset, tip in enumerate(tips, start=2):
        cell = ws.cell(row + offset, 1, tip)
        cell.font = Font(name=FONT_NAME, size=8, italic=True)
        cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        ws.merge_cells(start_row=row + offset, start_column=1, end_row=row + offset, end_column=6)

    widths = {"A": 10, "B": 18, "C": 34, "D": 18, "E": 12, "F": 12}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    for r in range(9, row + 6):
        ws.row_dimensions[r].height = 22

    wb.active = wb.sheetnames.index("00_DASHBOARD")
    wb.save(WORKBOOK_PATH)


if __name__ == "__main__":
    add_navigation()
