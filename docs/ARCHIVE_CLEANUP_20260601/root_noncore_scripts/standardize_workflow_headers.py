"""Standardize master workflow workbook headers to Vietnamese (English)."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from format_workflow_workbook import WORKBOOK_PATH, format_sheet

HEADER_RENAMES: dict[str, dict[str, str]] = {
    "01_QUEUE": {
        "STT (No.)": "STT (No.)",
        "Created date (Ngày tạo)": "Ngày tạo (Created date)",
        "Run ID": "Mã lần chạy (Run ID)",
        "Action Ref": "Mã tham chiếu thao tác (Action Ref)",
        "MSDN (Mã số DN)": "Mã số DN (MSDN)",
        "Enterprise name (Tên công ty)": "Tên công ty (Enterprise name)",
        "Phase (Pha)": "Pha (Phase)",
        "Lane (Luồng)": "Luồng (Lane)",
        "Operation (Nghiệp vụ)": "Nghiệp vụ (Operation)",
        "Mode (Chế độ)": "Chế độ (Mode)",
        "Status (Trạng thái)": "Trạng thái (Status)",
        "Draft/Submit (Dự thảo/Trình)": "Dự thảo/Trình (Draft/Submit)",
        "Case code (Mã trường hợp)": "Mã trường hợp (Case code)",
        "Basis code (Mã căn cứ)": "Mã căn cứ (Basis code)",
        "Agency code (Cơ quan)": "Mã cơ quan (Agency code)",
        "Text source ref (Nguồn text)": "Tham chiếu nguồn text (Text source ref)",
        "Upload group ref (Nhóm file)": "Tham chiếu nhóm file (Upload group ref)",
        "Review gate ref (Checklist)": "Tham chiếu checklist (Review gate ref)",
        "SQLite action id": "Mã thao tác SQLite (SQLite action id)",
        "Last checkpoint": "Checkpoint cuối (Last checkpoint)",
        "Last result": "Kết quả cuối (Last result)",
        "User note (Ghi chú)": "Ghi chú người dùng (User note)",
        "Scrape required? (Cần scrape?)": "Cần scrape? (Scrape required?)",
        "Scrape sequence (Lần scrape)": "Lần scrape (Scrape sequence)",
        "Scrape status (Trạng thái scrape)": "Trạng thái scrape (Scrape status)",
        "Scrape checkpoint (Checkpoint scrape)": "Checkpoint scrape (Scrape checkpoint)",
        "Scrape completed at (Hoàn tất scrape lúc)": "Hoàn tất scrape lúc (Scrape completed at)",
        "Ready for P2? (Sẵn sàng P2?)": "Sẵn sàng P2? (Ready for P2?)",
        "Scrape trace note (Ghi chú scrape)": "Ghi chú scrape (Scrape trace note)",
    },
    "02_TEXT_INPUTS": {
        "Text Ref": "Tham chiếu text (Text Ref)",
        "Action Ref": "Mã tham chiếu thao tác (Action Ref)",
        "MSDN": "Mã số DN (MSDN)",
        "Operation": "Nghiệp vụ (Operation)",
        "Cell code (Mã ô)": "Mã ô (Cell code)",
        "Portal field VI": "Trường portal tiếng Việt (Portal field VI)",
        "Portal selector": "Selector portal (Portal selector)",
        "Input text (Nội dung nhập)": "Nội dung nhập (Input text)",
        "Source type": "Loại nguồn (Source type)",
        "Source link/path": "Link/đường dẫn nguồn (Source link/path)",
        "Reviewed? (checked)": "Đã review? (Reviewed?)",
        "Reviewer": "Người review (Reviewer)",
        "Review time": "Thời điểm review (Review time)",
        "Trace note": "Ghi chú trace (Trace note)",
    },
    "03_UPLOAD_FILES": {
        "Upload group ref": "Tham chiếu nhóm file (Upload group ref)",
        "Action Ref": "Mã tham chiếu thao tác (Action Ref)",
        "MSDN": "Mã số DN (MSDN)",
        "Operation": "Nghiệp vụ (Operation)",
        "Portal section": "Mục portal (Portal section)",
        "Agency code": "Mã cơ quan (Agency code)",
        "Agency name": "Tên cơ quan (Agency name)",
        "Row code": "Mã dòng (Row code)",
        "File path": "Đường dẫn file (File path)",
        "Upload mode": "Chế độ upload (Upload mode)",
        "Required?": "Bắt buộc? (Required?)",
        "Uploaded status": "Trạng thái upload (Uploaded status)",
        "Uploaded at": "Thời điểm upload (Uploaded at)",
        "Trace note": "Ghi chú trace (Trace note)",
    },
    "04_REVIEW_GATES": {
        "Review gate ref": "Tham chiếu checklist (Review gate ref)",
        "Action Ref": "Mã tham chiếu thao tác (Action Ref)",
        "MSDN": "Mã số DN (MSDN)",
        "Gate code": "Mã cổng kiểm soát (Gate code)",
        "Gate meaning": "Ý nghĩa cổng kiểm soát (Gate meaning)",
        "Required?": "Bắt buộc? (Required?)",
        "Status": "Trạng thái (Status)",
        "Checked by": "Người kiểm tra (Checked by)",
        "Checked at": "Thời điểm kiểm tra (Checked at)",
        "Block reason": "Lý do chặn (Block reason)",
        "Trace note": "Ghi chú trace (Trace note)",
    },
    "05_CODEBOOK": {
        "Code group": "Nhóm mã (Code group)",
        "Code": "Mã (Code)",
        "Meaning VI": "Ý nghĩa tiếng Việt (Meaning VI)",
        "Meaning EN": "Ý nghĩa tiếng Anh (Meaning EN)",
        "Portal selector / note": "Selector portal / ghi chú (Portal selector / note)",
    },
    "06_SQLITE_LINKS": {
        "Need": "Nhu cầu (Need)",
        "SQLite view/table": "View/table SQLite (SQLite view/table)",
        "Key field": "Trường khóa (Key field)",
        "Use when": "Dùng khi (Use when)",
        "Example SQL": "Ví dụ SQL (Example SQL)",
    },
    "07_TRACELOG_VIEW": {
        "Run ID": "Mã lần chạy (Run ID)",
        "Action Ref": "Mã tham chiếu thao tác (Action Ref)",
        "MSDN": "Mã số DN (MSDN)",
        "Step code": "Mã bước (Step code)",
        "Checkpoint status": "Trạng thái checkpoint (Checkpoint status)",
        "Started at": "Bắt đầu lúc (Started at)",
        "Ended at": "Kết thúc lúc (Ended at)",
        "Latency ms": "Độ trễ ms (Latency ms)",
        "Result": "Kết quả (Result)",
        "Next action": "Bước tiếp theo (Next action)",
        "SQLite ref": "Tham chiếu SQLite (SQLite ref)",
    },
    "08_DA_XU_LY": {
        "STT (No.)": "STT (No.)",
        "Processed date (Ngày xử lý)": "Ngày xử lý (Processed date)",
        "Submit time (Thời điểm trình thật)": "Thời điểm trình thật (Submit time)",
        "Run ID": "Mã lần chạy (Run ID)",
        "Action Ref": "Mã tham chiếu thao tác (Action Ref)",
        "MSDN (Mã số DN)": "Mã số DN (MSDN)",
        "Enterprise name (Tên công ty)": "Tên công ty (Enterprise name)",
        "Operation (Nghiệp vụ)": "Nghiệp vụ (Operation)",
        "Agency code (Cơ quan)": "Mã cơ quan (Agency code)",
        "Submit result (Kết quả trình)": "Kết quả trình (Submit result)",
        "Leader code (Lãnh đạo)": "Mã lãnh đạo (Leader code)",
        "Lock enterprise? (Khóa DN?)": "Khóa DN? (Lock enterprise?)",
        "DX PDF path": "Đường dẫn PDF đề xuất (DX PDF path)",
        "Draft PDF path": "Đường dẫn PDF dự thảo (Draft PDF path)",
        "SQLite action id": "Mã thao tác SQLite (SQLite action id)",
        "Final checkpoint": "Checkpoint cuối (Final checkpoint)",
        "Result verify status": "Trạng thái xác thực kết quả (Result verify status)",
        "Archive note (Ghi chú lưu trữ)": "Ghi chú lưu trữ (Archive note)",
    },
}


def standardize_headers(workbook_path: Path = WORKBOOK_PATH) -> None:
    wb = load_workbook(workbook_path)
    for sheet_name, rename_map in HEADER_RENAMES.items():
        if sheet_name not in wb.sheetnames:
            continue
        ws = wb[sheet_name]
        for col in range(1, ws.max_column + 1):
            current = ws.cell(1, col).value
            replacement = rename_map.get(str(current).strip()) if current else None
            if replacement:
                ws.cell(1, col).value = replacement
        format_sheet(ws)
    wb.save(workbook_path)


if __name__ == "__main__":
    standardize_headers()
