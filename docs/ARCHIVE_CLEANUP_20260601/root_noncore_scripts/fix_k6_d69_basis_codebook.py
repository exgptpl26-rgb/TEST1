"""Fix K6 D69 ND168 basis code and add workbook guidance.

User correction:
- The portal basis is "Khoan 6 Dieu 69 ND 168", not "Khoan 2".
- Canonical code is K6_D69_ND168.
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

OLD_CODES = {"K2D69_ND168", "K2_D69_ND168", "ND168_K2D69", "K2D69ND168"}
NEW_CODE = "K6_D69_ND168"


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"fix_k6_d69_basis_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def replace_old_codes(ws) -> int:
    changed = 0
    for row in ws.iter_rows():
        for cell in row:
            value = clean(cell.value)
            if value in OLD_CODES:
                cell.value = NEW_CODE
                changed += 1
            elif value and any(old in value for old in OLD_CODES):
                new_value = value
                for old in OLD_CODES:
                    new_value = new_value.replace(old, NEW_CODE)
                if new_value != value:
                    cell.value = new_value
                    changed += 1
    return changed


def ensure_codebook_rows(ws) -> None:
    existing = {
        (clean(ws.cell(row, 1).value), clean(ws.cell(row, 2).value))
        for row in range(2, ws.max_row + 1)
    }
    rows = [
        (
            "ADD_VIO_BASIS",
            NEW_CODE,
            "Khoản 6 Điều 69 Nghị định 168/2025/NĐ-CP",
            "Clause 6 Article 69 Decree 168/2025",
            "Nhập mã này tại 01_QUEUE -> Mã căn cứ (Basis code). Worker chọn portal option value 067 / VIO_BASIS_067.",
        ),
        (
            "INPUT_GUIDE",
            "WHERE_TO_ENTER_BASIS_CODE",
            "Nơi nhập mã căn cứ",
            "Where to enter basis code",
            "Trong 01_QUEUE, nhập tại cột Mã căn cứ (Basis code). Ví dụ ADD_VIO + VPTH_LDN + K6_D69_ND168.",
        ),
    ]
    next_row = ws.max_row + 1
    fill = PatternFill(fill_type="solid", fgColor="DDEBF7")
    for row_values in rows:
        key = (row_values[0], row_values[1])
        if key in existing:
            continue
        for col, value in enumerate(row_values, start=1):
            cell = ws.cell(next_row, col, value)
            cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=False)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
            if next_row == ws.max_row:
                cell.fill = fill
        next_row += 1


def add_basis_header_comment(ws) -> None:
    for col in range(1, ws.max_column + 1):
        if clean(ws.cell(1, col).value) == "Mã căn cứ (Basis code)":
            cell = ws.cell(1, col)
            cell.comment = Comment(
                "Nhap ma can cu portal tai day. Vi du K6_D69_ND168 = Khoan 6 Dieu 69 ND168, portal option value 067.",
                "BVS_CODEBOOK",
            )
            cell.fill = PatternFill(fill_type="solid", fgColor="DDEBF7")
            cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
            return


def main() -> None:
    workbook_path = master_workbook_path()
    safe_dir = backup(workbook_path)
    wb = load_workbook(workbook_path)
    changed = 0
    for sheet_name in ("01_QUEUE", "02_TEXT_INPUTS", "05_CODEBOOK"):
        if sheet_name in wb.sheetnames:
            changed += replace_old_codes(wb[sheet_name])
    if "05_CODEBOOK" in wb.sheetnames:
        ensure_codebook_rows(wb["05_CODEBOOK"])
    if "01_QUEUE" in wb.sheetnames:
        add_basis_header_comment(wb["01_QUEUE"])
    wb.save(workbook_path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {workbook_path}")
    print(f"Workbook code replacements: {changed}")


if __name__ == "__main__":
    main()
