"""Migrate 02_TEXT_INPUTS from long layout to wide layout."""

from __future__ import annotations

from datetime import datetime

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from format_workflow_workbook import BODY_SIZE, FONT_NAME, HEADER_SIZE, format_sheet
from optimize_master_workbook_ux import format_text_inputs
from workflow_text_inputs import parse_text_input_rows

WIDE_HEADERS = [
    "Tham chiếu text (Text Ref)",
    "Mã tham chiếu thao tác (Action Ref)",
    "Mã số DN (MSDN)",
    "Nghiệp vụ (Operation)",
    "Số ô text portal (Portal text field count)",
    "Biến thể text (Text layout variant)",
    "CanCu_CELL_01",
    "LyDo_CELL_02",
    "NoiDung_CELL_03",
    "NoiNhan_CELL_04",
    "CanhBaoCanCu_CELL_01",
    "CanhBaoNoiDung_CELL_02",
    "CanhBaoNoiNhan_CELL_03",
    "Đã review? (Reviewed?)",
    "Người review (Reviewer)",
    "Thời điểm review (Review time)",
    "Ghi chú trace (Trace note)",
]

TEXT_COLUMN_COMMENTS = {
    "CanCu_CELL_01": "Portal field: Can cu / selector: #SOURCE_REVOCATION / canonical: violation_source_text",
    "LyDo_CELL_02": "Portal field: Ly do / selector: #REASON_REMOVAL / canonical: violation_reason_text",
    "NoiDung_CELL_03": "Portal field: Noi dung / selector: #DECISION_VIOLATION / canonical: violation_decision_text",
    "NoiNhan_CELL_04": "Portal field: Noi nhan / selector: #RECEIVED_VIOLATION / canonical: violation_received_text",
    "CanhBaoCanCu_CELL_01": "Portal field: Can cu canh bao / canonical: warning_source_violation",
    "CanhBaoNoiDung_CELL_02": "Portal field: Noi dung canh bao / canonical: warning_decision_violation",
    "CanhBaoNoiNhan_CELL_03": "Portal field: Noi nhan canh bao / canonical: warning_received_violation",
}


def clean_text(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def backup_workbook(path) -> None:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"text_inputs_wide_pre_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    target = safe_dir / path.name
    target.write_bytes(path.read_bytes())


def build_text_ref(count: int, seq: int) -> str:
    return f"TXT{count:02d}_{seq:03d}"


def migrate() -> None:
    workbook_path = master_workbook_path()
    backup_workbook(workbook_path)
    wb = load_workbook(workbook_path)
    text_ws = wb["02_TEXT_INPUTS"]
    queue_ws = wb["01_QUEUE"]

    by_text_ref, by_action_ref = parse_text_input_rows(text_ws)
    payloads = []
    for action_ref, payload in by_action_ref.items():
        item = dict(payload)
        item["action_ref"] = action_ref
        payloads.append(item)

    payloads.sort(
        key=lambda item: (clean_text(item.get("ma_so_dn")), clean_text(item.get("action_ref")))
    )

    old_to_new_text_ref: dict[str, str] = {}
    action_ref_to_new_text_ref: dict[str, str] = {}
    seq = 1
    for item in payloads:
        count = int(clean_text(item.get("portal_text_field_count")) or 0)
        if count <= 0:
            count = sum(
                1
                for key in (
                    "CanCu_CELL_01",
                    "LyDo_CELL_02",
                    "NoiDung_CELL_03",
                    "NoiNhan_CELL_04",
                    "CanhBaoCanCu_CELL_01",
                    "CanhBaoNoiDung_CELL_02",
                    "CanhBaoNoiNhan_CELL_03",
                )
                if clean_text(item.get(key))
            )
        text_ref = build_text_ref(count or 1, seq)
        seq += 1
        old_ref = clean_text(item.get("text_ref"))
        if old_ref:
            old_to_new_text_ref[old_ref] = text_ref
        action_ref_to_new_text_ref[clean_text(item.get("action_ref"))] = text_ref
        item["new_text_ref"] = text_ref
        item["text_layout_variant"] = f"TXT{count or 1:02d}"
        item["portal_text_field_count"] = count or 1

    if text_ws.max_row > 1:
        text_ws.delete_rows(2, text_ws.max_row - 1)
    for col, header in enumerate(WIDE_HEADERS, start=1):
        text_ws.cell(1, col).value = header
        text_ws.cell(1, col).font = Font(name=FONT_NAME, size=HEADER_SIZE, bold=True, italic=True)
        text_ws.cell(1, col).alignment = Alignment(
            horizontal="center", vertical="top", wrap_text=True
        )
        if header in TEXT_COLUMN_COMMENTS:
            text_ws.cell(1, col).comment = Comment(TEXT_COLUMN_COMMENTS[header], "BVS_TEXT")

    template_row = 2
    for row_index, item in enumerate(payloads, start=2):
        if row_index > template_row and text_ws.max_row >= template_row:
            text_ws.row_dimensions[row_index].height = text_ws.row_dimensions[template_row].height
        values = {
            "Tham chiếu text (Text Ref)": item.get("new_text_ref"),
            "Mã tham chiếu thao tác (Action Ref)": item.get("action_ref"),
            "Mã số DN (MSDN)": item.get("ma_so_dn"),
            "Nghiệp vụ (Operation)": item.get("operation"),
            "Số ô text portal (Portal text field count)": item.get("portal_text_field_count"),
            "Biến thể text (Text layout variant)": item.get("text_layout_variant"),
            "CanCu_CELL_01": item.get("CanCu_CELL_01") or item.get("violation_source_text"),
            "LyDo_CELL_02": item.get("LyDo_CELL_02") or item.get("violation_reason_text"),
            "NoiDung_CELL_03": item.get("NoiDung_CELL_03") or item.get("violation_decision_text"),
            "NoiNhan_CELL_04": item.get("NoiNhan_CELL_04") or item.get("violation_received_text"),
            "CanhBaoCanCu_CELL_01": item.get("CanhBaoCanCu_CELL_01")
            or item.get("warning_source_violation"),
            "CanhBaoNoiDung_CELL_02": item.get("CanhBaoNoiDung_CELL_02")
            or item.get("warning_decision_violation"),
            "CanhBaoNoiNhan_CELL_03": item.get("CanhBaoNoiNhan_CELL_03")
            or item.get("warning_received_violation"),
            "Đã review? (Reviewed?)": item.get("reviewed"),
            "Người review (Reviewer)": item.get("reviewer"),
            "Thời điểm review (Review time)": item.get("review_time"),
            "Ghi chú trace (Trace note)": item.get("trace_note"),
        }
        for col, header in enumerate(WIDE_HEADERS, start=1):
            cell = text_ws.cell(row_index, col)
            cell.value = values.get(header)
            cell.font = Font(name=FONT_NAME, size=BODY_SIZE, italic=False)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)

    for row in range(2, queue_ws.max_row + 1):
        action_ref = clean_text(queue_ws.cell(row, 4).value)
        old_text_ref = clean_text(queue_ws.cell(row, 16).value)
        new_ref = action_ref_to_new_text_ref.get(action_ref) or old_to_new_text_ref.get(
            old_text_ref
        )
        if new_ref:
            queue_ws.cell(row, 16).value = new_ref

    format_sheet(text_ws)
    format_text_inputs(text_ws)
    wb.save(workbook_path)
    wb.close()


if __name__ == "__main__":
    migrate()
