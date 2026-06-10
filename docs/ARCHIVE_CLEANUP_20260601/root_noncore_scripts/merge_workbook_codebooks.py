"""Merge workbook codebook sheets into one user-facing codebook.

Creates/refreshes 05_CODEBOOK_MASTER immediately after 00_NAV, then hides the
older 05_CODEBOOK and 09_ID_CODEBOOK sheets for compatibility.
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

MASTER = "05_CODEBOOK_MASTER"
OLD_CODEBOOK = "05_CODEBOOK"
OLD_ID = "09_ID_CODEBOOK"
NAV = "00_NAV"


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"merge_codebook_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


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


def create_or_clear_master(wb):
    if MASTER in wb.sheetnames:
        ws = wb[MASTER]
        clear_sheet(ws)
    else:
        ws = wb.create_sheet(MASTER)
    if MASTER in wb.sheetnames:
        sheet = wb[MASTER]
        wb._sheets.remove(sheet)
        insert_at = wb.sheetnames.index(NAV) + 1 if NAV in wb.sheetnames else 1
        wb._sheets.insert(insert_at, sheet)
    return ws


def style_header(cell, fill="DDEBF7") -> None:
    cell.fill = PatternFill(fill_type="solid", fgColor=fill)
    cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
    cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)


def style_body(cell) -> None:
    cell.font = Font(name=FONT_NAME, size=BODY_SIZE)
    cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)


def add_row(ws, row: int, values: list[object], *, header: bool = False) -> None:
    thin = Side(style="thin", color="D9E2F3")
    for col, value in enumerate(values, start=1):
        cell = ws.cell(row, col, value)
        if header:
            style_header(cell)
        else:
            style_body(cell)
        cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)


def copy_legacy_codebook(src, dst, start_row: int) -> int:
    add_row(
        dst,
        start_row,
        [
            "Loại codebook (Codebook type)",
            "Nhóm mã (Code group)",
            "Mã (Code)",
            "Ý nghĩa tiếng Việt (Meaning VI)",
            "Ý nghĩa tiếng Anh (Meaning EN)",
            "Cách dùng / Selector / Ghi chú (Usage / Selector / Note)",
            "Nhập ở đâu (Where to enter)",
        ],
        header=True,
    )
    row = start_row + 1
    for src_row in range(2, src.max_row + 1):
        group = clean(src.cell(src_row, 1).value)
        code = clean(src.cell(src_row, 2).value)
        if not group and not code:
            continue
        note = clean(src.cell(src_row, 5).value)
        where = ""
        if group in {"Operation", "ADD_VIO_BASIS", "INPUT_GUIDE"} or "BASIS" in group:
            where = "01_QUEUE"
        if "CELL" in group:
            where = "02_TEXT_INPUTS"
        add_row(
            dst,
            row,
            [
                "Portal/Business code",
                group,
                code,
                src.cell(src_row, 3).value,
                src.cell(src_row, 4).value,
                note,
                where,
            ],
        )
        row += 1
    return row + 2


def copy_id_codebook(src, dst, start_row: int) -> int:
    add_row(
        dst,
        start_row,
        [
            "Loại codebook (Codebook type)",
            "Tên hiển thị (Display name)",
            "Tên kỹ thuật (Technical key)",
            "Mục đích (Purpose)",
            "Dùng ở đâu (Used in)",
            "Ví dụ (Example)",
            "Ghi chú (Note)",
        ],
        header=True,
    )
    row = start_row + 1
    for src_row in range(3, src.max_row + 1):
        display = clean(src.cell(src_row, 1).value)
        technical = clean(src.cell(src_row, 2).value)
        if not display and not technical:
            continue
        if display.startswith("Vai trò") or display == "Mã ID (ID)":
            continue
        add_row(
            dst,
            row,
            [
                "ID/Trace code",
                src.cell(src_row, 1).value,
                src.cell(src_row, 2).value,
                src.cell(src_row, 3).value,
                src.cell(src_row, 4).value,
                src.cell(src_row, 5).value,
                "Dùng để nối row giữa các sheet và trace SQLite.",
            ],
        )
        row += 1
    return row + 2


def add_top_guide(ws) -> int:
    ws["A1"] = "CODEBOOK THỐNG NHẤT (UNIFIED CODEBOOK)"
    ws["A1"].fill = PatternFill(fill_type="solid", fgColor="1F4E5F")
    ws["A1"].font = Font(name=FONT_NAME, size=14, bold=True, color="FFFFFF")
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws.merge_cells("A1:G1")
    guide_rows = [
        [
            "Mục đích (Purpose)",
            "Một nơi tra mã duy nhất: operation, case/basis, portal cell, ID/linking code.",
        ],
        [
            "Nhập mã ở đâu (Where to enter)",
            "Operation/Case/Basis nhập tại 01_QUEUE; text/date portal nhập tại 02_TEXT_INPUTS; file tại 03_UPLOAD_FILES; review tại 04_REVIEW_GATES.",
        ],
        [
            "Ví dụ quan trọng (Important example)",
            "K6_D69_ND168 = Khoản 6 Điều 69 NĐ168, nhập tại 01_QUEUE -> Mã căn cứ (Basis code), worker chọn portal value 067.",
        ],
    ]
    row = 3
    for label, value in guide_rows:
        ws.cell(row, 1, label)
        style_header(ws.cell(row, 1), "E2F0D9")
        ws.cell(row, 2, value)
        style_body(ws.cell(row, 2))
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        row += 1
    return row + 1


def update_nav_links(wb) -> None:
    if NAV not in wb.sheetnames:
        return
    ws = wb[NAV]
    for row in range(1, ws.max_row + 1):
        if clean(ws.cell(row, 1).value) in {OLD_CODEBOOK, OLD_ID}:
            ws.cell(row, 1).value = MASTER
            ws.cell(row, 2).value = f"Mở {MASTER}"
            ws.cell(row, 2).hyperlink = f"#'{MASTER}'!A1"
            ws.cell(row, 3).value = "Codebook thống nhất: mã nghiệp vụ, portal, ID."


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    dst = create_or_clear_master(wb)
    row = add_top_guide(dst)
    if OLD_CODEBOOK in wb.sheetnames:
        row = copy_legacy_codebook(wb[OLD_CODEBOOK], dst, row)
    if OLD_ID in wb.sheetnames:
        row = copy_id_codebook(wb[OLD_ID], dst, row)

    dst.freeze_panes = "A7"
    dst.auto_filter.ref = dst.dimensions
    widths = {"A": 22, "B": 24, "C": 24, "D": 34, "E": 30, "F": 42, "G": 32}
    for col, width in widths.items():
        dst.column_dimensions[col].width = width
    dst["A1"].comment = Comment(
        "Primary user-facing codebook. Old codebook sheets are hidden for compatibility.",
        "BVS_CODEBOOK",
    )

    for old in [OLD_CODEBOOK, OLD_ID]:
        if old in wb.sheetnames:
            wb[old].sheet_state = "hidden"
    update_nav_links(wb)
    wb.active = wb.sheetnames.index(MASTER)
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")


if __name__ == "__main__":
    main()
