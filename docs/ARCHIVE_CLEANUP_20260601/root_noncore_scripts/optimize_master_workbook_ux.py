"""Improve UX for the master workflow workbook without changing engine data.

Rules applied here:
- Keep row 1 headers intact so Python runners can still read the workbook.
- Hide technical helper columns instead of deleting them.
- Use a lighter header color for 02_TEXT_INPUTS.
- Add comments explaining what each text-input column means.
- Keep sheet navigation on 00_DASHBOARD to avoid inserting rows into data sheets.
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

NAV_FILL = PatternFill(fill_type="solid", fgColor="EAF4FF")
NAV_HEADER_FILL = PatternFill(fill_type="solid", fgColor="CFE7F7")
TEXT_INPUT_HEADER_FILL = PatternFill(fill_type="solid", fgColor="DDEBF7")
TEXT_INPUT_USER_FILL = PatternFill(fill_type="solid", fgColor="FFF9E6")
TEXT_INPUT_HELPER_FILL = PatternFill(fill_type="solid", fgColor="F2F2F2")
TEXT_INPUT_REVIEW_FILL = PatternFill(fill_type="solid", fgColor="E2F0D9")

SHEET_GUIDE = {
    "00_DASHBOARD": "Mo nhanh cac sheet va xem huong dan tong quan.",
    "01_QUEUE": "Hang cho chinh. Moi row la mot action can chay.",
    "02_TEXT_INPUTS": "User dien noi dung text portal theo tung CELL.",
    "03_UPLOAD_FILES": "Khai bao file upload theo dung action va co quan.",
    "04_REVIEW_GATES": "Tick review bat buoc truoc khi submit that.",
    "05_CODEBOOK": "Bang ma nghiep vu va portal field.",
    "06_SQLITE_LINKS": "Chi dan bang/view SQLite lien quan.",
    "07_TRACELOG_VIEW": "Xem nhanh trace/checkpoint/result.",
    "08_DA_XU_LY": "Ho so da xu ly/da submit that.",
    "09_ID_CODEBOOK": "Chu giai ID lien ket giua cac sheet.",
}

TEXT_INPUT_COMMENTS = {
    "Tham chiếu text (Text Ref)": (
        "Ma nhom text. Vi du TXT04_001 = portal hien 4 o text, nhom thu 001."
    ),
    "Mã tham chiếu thao tác (Action Ref)": (
        "Lien ket ve row tuong ung tren 01_QUEUE. Khong sua neu khong can."
    ),
    "Mã số DN (MSDN)": "Ma so doanh nghiep cua action.",
    "Nghiệp vụ (Operation)": "Nghiep vu portal: ADD_VIO, ADD_WR, ADD_REVO, DEL_*.",
    "Số ô text portal (Portal text field count)": (
        "Cot ky thuat an. Tool dung de biet portal hien bao nhieu o text."
    ),
    "Biến thể text (Text layout variant)": (
        "Cot ky thuat an. Vi du TXT03/TXT04 de tool chon layout text phu hop."
    ),
    "CanCu_CELL_01": (
        "User input. ADD_VIO CELL 01: Can cu tren portal. Tool dien vao " "violation_source_text."
    ),
    "LyDo_CELL_02": ("User input. ADD_VIO CELL 02: Ly do/noi dung vi pham tren portal."),
    "NoiDung_CELL_03": ("User input. ADD_VIO CELL 03: Noi dung thong bao/quyet dinh tren portal."),
    "NoiNhan_CELL_04": ("User input. ADD_VIO CELL 04: Noi nhan tren portal."),
    "CanhBaoCanCu_CELL_01": (
        "User input cho ADD_WR. An mac dinh khi dang lam ADD_VIO; unhide khi lam WR."
    ),
    "CanhBaoNoiDung_CELL_02": ("User input cho ADD_WR. Noi dung canh bao tren portal."),
    "CanhBaoNoiNhan_CELL_03": ("User input cho ADD_WR. Noi nhan canh bao tren portal."),
    "Đã review? (Reviewed?)": (
        "Bat buoc user tick/nhap YES sau khi da doi chieu text truoc khi submit."
    ),
    "Người review (Reviewer)": "Cot trace an. Luu nguoi review neu co.",
    "Thời điểm review (Review time)": "Cot trace an. Luu thoi diem review neu co.",
    "Ghi chú trace (Trace note)": "Cot trace an. Ghi chu trace/checkpoint neu co.",
}

HIDE_TEXT_INPUT_HEADERS = {
    "Số ô text portal (Portal text field count)",
    "Biến thể text (Text layout variant)",
    "Người review (Reviewer)",
    "Thời điểm review (Review time)",
    "Ghi chú trace (Trace note)",
}


def move_hidden_text_input_columns_to_end(ws) -> None:
    """Move hidden helper columns to the far right of 02_TEXT_INPUTS.

    The parser resolves columns by header name, so physical order can be optimized
    for user entry without changing engine behavior.
    """
    headers = [normalize(ws.cell(1, col).value) for col in range(1, ws.max_column + 1)]
    hidden_cols = [
        col for col, header in enumerate(headers, start=1) if header in HIDE_TEXT_INPUT_HEADERS
    ]
    visible_cols = [col for col in range(1, ws.max_column + 1) if col not in hidden_cols]
    new_order = visible_cols + hidden_cols
    if new_order == list(range(1, ws.max_column + 1)):
        return

    max_row = ws.max_row
    snapshots = []
    dimensions = []
    for old_col in new_order:
        col_letter = get_column_letter(old_col)
        dimensions.append(copy(ws.column_dimensions[col_letter]))
        col_cells = []
        for row in range(1, max_row + 1):
            source = ws.cell(row, old_col)
            col_cells.append(
                {
                    "value": source.value,
                    "style": copy(source._style),
                    "number_format": source.number_format,
                    "font": copy(source.font),
                    "fill": copy(source.fill),
                    "border": copy(source.border),
                    "alignment": copy(source.alignment),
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
            target.number_format = payload["number_format"]
            target.font = payload["font"]
            target.fill = payload["fill"]
            target.border = payload["border"]
            target.alignment = payload["alignment"]
            target.protection = payload["protection"]
            target.comment = payload["comment"]
            target.hyperlink = payload["hyperlink"]

    for col in range(1, ws.max_column + 1):
        new_letter = get_column_letter(col)
        source_dim = dimensions[col - 1]
        ws.column_dimensions[new_letter].width = source_dim.width
        ws.column_dimensions[new_letter].hidden = source_dim.hidden
        ws.column_dimensions[new_letter].outlineLevel = source_dim.outlineLevel


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"master_workbook_ux_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def normalize(value: object) -> str:
    return "" if value is None else str(value).strip()


def first_matching_col(ws, header: str) -> int | None:
    for col in range(1, ws.max_column + 1):
        if normalize(ws.cell(1, col).value) == header:
            return col
    return None


def set_comment(cell, text: str) -> None:
    cell.comment = Comment(text, "BVS_UX")


def add_dashboard_navigation(wb) -> None:
    ws = wb["00_DASHBOARD"]
    ws.sheet_view.showGridLines = True
    ws.freeze_panes = "A7"

    for merged_range in list(ws.merged_cells.ranges):
        min_col, min_row, max_col, max_row = merged_range.bounds
        if 8 <= min_row <= 35 or 8 <= max_row <= 35:
            ws.unmerge_cells(str(merged_range))

    for row in ws.iter_rows(min_row=8, max_row=35, min_col=1, max_col=8):
        for cell in row:
            cell.value = None
            cell.hyperlink = None
            cell.comment = None
            cell.fill = PatternFill(fill_type=None)

    title = ws["A8"]
    title.value = "Điều hướng nhanh giữa các sheet (Quick sheet navigation)"
    title.fill = NAV_HEADER_FILL
    title.font = Font(name=FONT_NAME, size=10, bold=True, italic=True)
    title.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.merge_cells("A8:H8")

    headers = [
        "STT (No.)",
        "Sheet",
        "Dùng khi nào (When to use)",
        "Mở sheet (Open)",
        "Ghi chú thao tác nhanh (Quick tip)",
    ]
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(9, col, header)
        cell.fill = NAV_FILL
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for idx, sheet_name in enumerate(wb.sheetnames, start=1):
        row = 9 + idx
        ws.cell(row, 1, idx)
        ws.cell(row, 2, sheet_name)
        ws.cell(row, 3, SHEET_GUIDE.get(sheet_name, "Sheet nghiep vu."))
        link = ws.cell(row, 4, f"Mở {sheet_name}")
        link.hyperlink = f"#'{sheet_name}'!A1"
        link.style = "Hyperlink"
        ws.cell(row, 5, "Ctrl+PageUp/PageDown hoặc click link này")
        for col in range(1, 6):
            cell = ws.cell(row, col)
            cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=True)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

    guide_row = 21
    ws.cell(guide_row, 1, "Mẹo Excel (Excel tips)")
    ws.cell(guide_row, 1).fill = NAV_HEADER_FILL
    ws.cell(guide_row, 1).font = Font(name=FONT_NAME, size=10, bold=True, italic=True)
    ws.merge_cells(start_row=guide_row, start_column=1, end_row=guide_row, end_column=8)
    tips = [
        "Right-click cụm mũi tên tab sheet ở góc trái dưới Excel để mở danh sách sheet.",
        "Ctrl + Page Down/Page Up để chuyển sheet kế tiếp/trước đó.",
        "Không chèn dòng phía trên header ở các sheet dữ liệu vì runner đọc header tại row 1.",
    ]
    for offset, tip in enumerate(tips, start=1):
        cell = ws.cell(guide_row + offset, 1, tip)
        cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=True)
        cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        ws.merge_cells(
            start_row=guide_row + offset,
            start_column=1,
            end_row=guide_row + offset,
            end_column=8,
        )

    widths = {"A": 8, "B": 22, "C": 42, "D": 20, "E": 36}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def add_back_links(wb) -> None:
    """Add a non-destructive back-to-dashboard link on A1 of each sheet."""
    for ws in wb.worksheets:
        ws.sheet_state = "visible"
        if ws.title == "00_DASHBOARD":
            continue
        cell = ws["A1"]
        existing_note = cell.comment.text if cell.comment else ""
        back_note = "Click this header cell to return to 00_DASHBOARD."
        if back_note not in existing_note:
            note = f"{existing_note}\n\n{back_note}".strip()
            cell.comment = Comment(note, "BVS_NAV")
        cell.hyperlink = "#'00_DASHBOARD'!A8"


def format_text_inputs(ws) -> None:
    move_hidden_text_input_columns_to_end(ws)
    ws.sheet_view.showGridLines = True
    ws.freeze_panes = "G2"
    ws.auto_filter.ref = ws.dimensions
    ws.sheet_view.zoomScale = 90

    input_headers = {
        "CanCu_CELL_01",
        "LyDo_CELL_02",
        "NoiDung_CELL_03",
        "NoiNhan_CELL_04",
        "CanhBaoCanCu_CELL_01",
        "CanhBaoNoiDung_CELL_02",
        "CanhBaoNoiNhan_CELL_03",
    }
    review_headers = {"Đã review? (Reviewed?)"}

    for col in range(1, ws.max_column + 1):
        cell = ws.cell(1, col)
        header = normalize(cell.value)
        letter = get_column_letter(col)
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)

        if header in input_headers:
            cell.fill = TEXT_INPUT_USER_FILL
            ws.column_dimensions[letter].width = 28 if "NoiDung" not in header else 34
        elif header in review_headers:
            cell.fill = TEXT_INPUT_REVIEW_FILL
            ws.column_dimensions[letter].width = 14
        else:
            cell.fill = TEXT_INPUT_HEADER_FILL
            ws.column_dimensions[letter].width = min(max(len(header) * 0.65 + 2, 8), 22)

        if header in HIDE_TEXT_INPUT_HEADERS:
            ws.column_dimensions[letter].hidden = True
            cell.fill = TEXT_INPUT_HELPER_FILL
        else:
            ws.column_dimensions[letter].hidden = False

        if header in TEXT_INPUT_COMMENTS:
            set_comment(cell, TEXT_INPUT_COMMENTS[header])

    # Keep ADD_WR-only input columns available but visually de-emphasized.
    for header in (
        "CanhBaoCanCu_CELL_01",
        "CanhBaoNoiDung_CELL_02",
        "CanhBaoNoiNhan_CELL_03",
    ):
        col = first_matching_col(ws, header)
        if col:
            ws.column_dimensions[get_column_letter(col)].width = 22
            ws.cell(1, col).fill = TEXT_INPUT_USER_FILL

    for row in range(2, ws.max_row + 1):
        ws.row_dimensions[row].height = 42
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row, col)
            header = normalize(ws.cell(1, col).value)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            italic = header in HIDE_TEXT_INPUT_HEADERS or header in {
                "Tham chiếu text (Text Ref)",
                "Mã tham chiếu thao tác (Action Ref)",
                "Số ô text portal (Portal text field count)",
                "Biến thể text (Text layout variant)",
            }
            cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=italic)


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    if "00_DASHBOARD" in wb.sheetnames:
        ws = wb["00_DASHBOARD"]
        wb._sheets.remove(ws)
        wb._sheets.insert(0, ws)
    add_dashboard_navigation(wb)
    add_back_links(wb)
    if "02_TEXT_INPUTS" in wb.sheetnames:
        format_text_inputs(wb["02_TEXT_INPUTS"])
    wb.active = wb.sheetnames.index("00_DASHBOARD")
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
