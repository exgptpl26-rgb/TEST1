"""Add or refresh the ID codebook sheet inside the master workflow workbook."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE, WORKBOOK_PATH

SHEET_NAME = "09_ID_CODEBOOK"

HEADER_FILL = PatternFill(fill_type="solid", fgColor="D9EAF7")
SECTION_FILL = PatternFill(fill_type="solid", fgColor="EEF5FB")


TABLE_HEADERS = [
    "Tên hiển thị (Display name)",
    "Tên kỹ thuật (Technical key)",
    "Mục đích (Purpose)",
    "Dùng ở đâu (Used in)",
    "Ví dụ (Example)",
]

TABLE_ROWS = [
    [
        "Mã số DN (MSDN)",
        "ma_so_dn",
        "Xác định doanh nghiệp gốc",
        "01_QUEUE, 02_TEXT_INPUTS, 03_UPLOAD_FILES, 04_REVIEW_GATES, SQLite",
        "0313644161",
    ],
    [
        "Mã lần chạy (Run ID)",
        "run_id",
        "Xác định một lần chạy tool/workflow",
        "01_QUEUE, 07_TRACELOG_VIEW, 08_DA_XU_LY",
        "RUN_20260529_001",
    ],
    [
        "Mã tham chiếu thao tác (Action Ref)",
        "action_ref",
        "Xác định 1 công việc/1 hồ sơ nghiệp vụ trong workbook",
        "01_QUEUE, 02_TEXT_INPUTS, 03_UPLOAD_FILES, 04_REVIEW_GATES, 07_TRACELOG_VIEW, 08_DA_XU_LY",
        "BHS_0313644161__ADD_VIO__001",
    ],
    [
        "Tham chiếu text (Text Ref)",
        "text_ref",
        "Nối 1 nhóm text input với 1 action",
        "02_TEXT_INPUTS, link về 01_QUEUE qua Text source ref",
        "TXT_001",
    ],
    [
        "Tham chiếu nhóm file (Upload group ref)",
        "upload_group_ref",
        "Nối 1 nhóm file upload với 1 action",
        "01_QUEUE, 03_UPLOAD_FILES",
        "UP_001",
    ],
    [
        "Tham chiếu checklist (Review gate ref)",
        "review_gate_ref",
        "Nối 1 nhóm review gate/checklist với 1 action",
        "01_QUEUE, 04_REVIEW_GATES",
        "RG_001",
    ],
    [
        "Mã thao tác SQLite (SQLite action id)",
        "sqlite_action_id",
        "Xác định bản ghi action sau khi đã queue/ghi vào SQLite",
        "01_QUEUE, 08_DA_XU_LY, SQLite",
        "152",
    ],
]

USAGE_ROWS = [
    ["MSDN", "Root doanh nghiệp (Enterprise root)", "Dùng để group/sort/filter theo doanh nghiệp"],
    ["Run ID", "Lần chạy (Execution run)", "Dùng để resume log/checkpoint theo đợt chạy"],
    [
        "Action Ref",
        "Root công việc (Work item root)",
        "Dùng để nối các sheet con và trace 1 hồ sơ cụ thể",
    ],
    ["Text Ref", "Nhóm text (Text group)", "Dùng để gom text input cho 1 action"],
    ["Upload group ref", "Nhóm upload (Upload group)", "Dùng để gom file upload cho 1 action"],
    ["Review gate ref", "Nhóm review (Review group)", "Dùng để gom checklist review cho 1 action"],
    ["SQLite action id", "Khóa DB (Database key)", "Dùng để drill down từ workbook sang SQLite"],
]

LINK_ROWS = [
    [
        "01_QUEUE -> 02_TEXT_INPUTS",
        "Mã tham chiếu thao tác (Action Ref)",
        "01_QUEUE.Action Ref = 02_TEXT_INPUTS.Action Ref",
    ],
    [
        "01_QUEUE -> 03_UPLOAD_FILES",
        "Mã tham chiếu thao tác (Action Ref)",
        "01_QUEUE.Action Ref = 03_UPLOAD_FILES.Action Ref",
    ],
    [
        "01_QUEUE -> 04_REVIEW_GATES",
        "Mã tham chiếu thao tác (Action Ref)",
        "01_QUEUE.Action Ref = 04_REVIEW_GATES.Action Ref",
    ],
    [
        "Workbook -> SQLite",
        "MSDN + Action Ref + SQLite action id",
        "Dùng để đối chiếu workbook với database",
    ],
]


def write_section_title(ws, row: int, title: str) -> int:
    cell = ws.cell(row, 1, title)
    cell.font = Font(name=FONT_NAME, size=10, bold=True, italic=True)
    cell.fill = SECTION_FILL
    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
    return row + 1


def write_table(ws, row: int, headers: list[str], rows: list[list[str]]) -> int:
    for col, value in enumerate(headers, start=1):
        cell = ws.cell(row, col, value)
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
    row += 1
    for values in rows:
        for col, value in enumerate(values, start=1):
            cell = ws.cell(row, col, value)
            cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=True)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        row += 1
    return row


def set_layout(ws) -> None:
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = "A2:E9"
    widths = {
        "A": 30,
        "B": 22,
        "C": 34,
        "D": 48,
        "E": 28,
    }
    for col, width in widths.items():
        ws.column_dimensions[col].width = width
    for row in range(1, ws.max_row + 1):
        ws.row_dimensions[row].height = 24 if row <= 2 else 36


def add_or_refresh_sheet(workbook_path: Path = WORKBOOK_PATH) -> None:
    wb = load_workbook(workbook_path)
    if SHEET_NAME in wb.sheetnames:
        ws = wb[SHEET_NAME]
        ws.delete_rows(1, ws.max_row)
    else:
        ws = wb.create_sheet(SHEET_NAME)

    ws["A1"] = "Bảng chú giải mã ID (ID Codebook)"
    ws["A1"].font = Font(name=FONT_NAME, size=11, bold=True, italic=True)
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.merge_cells("A1:E1")

    row = 2
    row = write_table(ws, row, TABLE_HEADERS, TABLE_ROWS)
    row += 1

    row = write_section_title(ws, row, "Vai trò từng ID (Role of each ID)")
    row = write_table(
        ws,
        row,
        ["Mã ID (ID)", "Vai trò (Role)", "Ghi chú vận hành (Operational note)"],
        USAGE_ROWS,
    )
    row += 1

    row = write_section_title(ws, row, "Cách nối giữa các sheet (Cross-sheet linking)")
    write_table(
        ws,
        row,
        ["Liên kết (Link)", "Khóa chính (Primary key)", "Cách đọc (How to read)"],
        LINK_ROWS,
    )

    set_layout(ws)
    wb.save(workbook_path)


if __name__ == "__main__":
    add_or_refresh_sheet()
