"""Add batch control columns to the master workbook queue."""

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

QUEUE = "01_QUEUE"
HEADERS = [
    "Trạng thái batch (Batch status)",
    "Lần chạy batch gần nhất (Batch last run at)",
    "Kết quả batch gần nhất (Batch last result)",
]


def backup(path: Path) -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"batch_control_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    copy2(path, safe_dir / path.name)
    return safe_dir


def clean(value: object) -> str:
    return "" if value is None else str(value).strip()


def ensure_header(ws, header: str) -> int:
    for col in range(1, ws.max_column + 1):
        if clean(ws.cell(1, col).value) == header:
            return col
    col = ws.max_column + 1
    ws.cell(1, col).value = header
    return col


def main() -> None:
    path = master_workbook_path()
    safe_dir = backup(path)
    wb = load_workbook(path)
    ws = wb[QUEUE]
    fill = PatternFill(fill_type="solid", fgColor="E2F0D9")
    comments = {
        HEADERS[
            0
        ]: "pending/blank = se duoc lay khi batch-scope=pending. queued/done/submitted = lan sau bo qua.",
        HEADERS[1]: "Tool tu ghi thoi diem gan nhat row nay duoc chay trong batch.",
        HEADERS[2]: "Tool tu ghi ket qua gan nhat: queued/reused_existing/validation_failed/...",
    }
    for header in HEADERS:
        col = ensure_header(ws, header)
        cell = ws.cell(1, col)
        cell.fill = fill
        cell.font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        cell.comment = Comment(comments[header], "BVS_BATCH")
        ws.column_dimensions[cell.column_letter].width = 18
        for row in range(2, ws.max_row + 1):
            ws.cell(row, col).font = Font(name=FONT_NAME, size=BODY_SIZE)
            ws.cell(row, col).alignment = Alignment(
                horizontal="left", vertical="top", wrap_text=True
            )
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)
    wb.close()
    print(f"Safe point: {safe_dir}")
    print(f"Updated: {path}")


if __name__ == "__main__":
    main()
