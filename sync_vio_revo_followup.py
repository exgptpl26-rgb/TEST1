"""Sync follow-up logic from completed ADD_VIO rows to ADD_REVO queue rows."""

from __future__ import annotations

import argparse
from copy import copy
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from config.input_settings import load_input_config, master_workbook_path
from config.output_settings import project_root
from queue_sheet_layout import compact_queue_sheet, next_business_row

QUEUE_TRACKING_HEADERS = [
    "Mã thao tác liên quan (Related action ref)",
    "Loại quan hệ (Relation type)",
    "Mã nhóm quan hệ (Relation group ref)",
]

PROCESSED_TRACKING_HEADERS = [
    "Mã trường hợp (Case code)",
    "Mã căn cứ (Basis code)",
    "Mã thao tác liên quan (Related action ref)",
    "Loại quan hệ (Relation type)",
    "Số ngày chờ REVO (REVO wait days)",
    "Ngày đến hạn REVO (REVO due date)",
    "Trạng thái follow-up REVO (REVO follow-up status)",
    "Mã REVO liên kết (Related REVO action ref)",
]


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def backup_workbook(path: Path) -> None:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"sync_vio_revo_followup_pre_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    target = safe_dir / path.name
    target.write_bytes(path.read_bytes())


def copy_row_style(ws, source_row: int, target_row: int) -> None:
    ws.row_dimensions[target_row].height = ws.row_dimensions[source_row].height
    for col in range(1, ws.max_column + 1):
        source = ws.cell(source_row, col)
        target = ws.cell(target_row, col)
        if source.has_style:
            target._style = copy(source._style)
        target.font = copy(source.font)
        target.fill = copy(source.fill)
        target.border = copy(source.border)
        target.alignment = copy(source.alignment)
        target.number_format = source.number_format
        target.protection = copy(source.protection)


def find_headers(ws) -> dict[str, int]:
    result: dict[str, int] = {}
    for col in range(1, ws.max_column + 1):
        result[clean_text(ws.cell(1, col).value)] = col
    return result


def ensure_headers(ws, headers: list[str]) -> dict[str, int]:
    current = find_headers(ws)
    next_col = ws.max_column + 1
    template_col = ws.max_column
    for header in headers:
        if header in current:
            continue
        ws.cell(1, next_col).value = header
        if template_col >= 1:
            source = ws.cell(1, template_col)
            target = ws.cell(1, next_col)
            if source.has_style:
                target._style = copy(source._style)
            target.font = copy(source.font)
            target.fill = copy(source.fill)
            target.border = copy(source.border)
            target.alignment = copy(source.alignment)
            target.number_format = source.number_format
            target.protection = copy(source.protection)
            width = ws.column_dimensions[source.column_letter].width
            ws.column_dimensions[target.column_letter].width = width
        current[header] = next_col
        next_col += 1
    return current


def parse_date(value: str) -> datetime | None:
    text = clean_text(value)
    if not text:
        return None
    for fmt in ("%d.%m.%y", "%d.%m.%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def format_date(value: datetime) -> str:
    return value.strftime("%d.%m.%y")


def build_relation_group_ref(msdn: str, vio_action_ref: str) -> str:
    base = clean_text(vio_action_ref).replace("BHS_", "").replace("__", "_")
    return f"REL_{msdn}_{base}"[:120]


def next_revo_action_ref(msdn: str, existing_action_refs: list[str]) -> str:
    prefix = f"BHS_{msdn}__ADD_REVO__"
    max_seq = 0
    for value in existing_action_refs:
        text = clean_text(value)
        if not text.startswith(prefix):
            continue
        try:
            max_seq = max(max_seq, int(text.split("__")[-1]))
        except ValueError:
            continue
    return f"{prefix}{max_seq + 1:03d}"


def max_stt(ws, stt_col: int) -> int:
    values = []
    for row in range(2, ws.max_row + 1):
        raw = ws.cell(row, stt_col).value
        try:
            values.append(int(raw))
        except (TypeError, ValueError):
            continue
    return max(values or [0])


def sync_followup(*, create_queue: bool = False) -> dict[str, Any]:
    config = load_input_config()
    defaults = config.get("follow_up_defaults", {})
    default_wait_days = int(defaults.get("vio_to_revo_wait_days_default") or 10)
    eligible_case_codes = {
        clean_text(item).upper() for item in defaults.get("eligible_vio_case_codes", []) if item
    } or {"VPTH_LDN", "VPTH_TA"}

    workbook_path = master_workbook_path()
    backup_workbook(workbook_path)
    wb = load_workbook(workbook_path)
    queue_ws = wb["01_QUEUE"]
    processed_ws = wb["08_DA_XU_LY"]
    compact_queue_sheet(queue_ws)

    queue_headers = ensure_headers(queue_ws, QUEUE_TRACKING_HEADERS)
    processed_headers = ensure_headers(processed_ws, PROCESSED_TRACKING_HEADERS)

    q = queue_headers
    p = processed_headers

    existing_queue_action_refs = [
        clean_text(queue_ws.cell(row, q["Mã tham chiếu thao tác (Action Ref)"]).value)
        for row in range(2, queue_ws.max_row + 1)
    ]
    queue_by_action_ref = {
        clean_text(queue_ws.cell(row, q["Mã tham chiếu thao tác (Action Ref)"]).value): row
        for row in range(2, queue_ws.max_row + 1)
        if clean_text(queue_ws.cell(row, q["Mã tham chiếu thao tác (Action Ref)"]).value)
    }

    created = 0
    due = 0
    updated = 0
    next_stt = max_stt(queue_ws, q["STT (No.)"])
    template_row = 3 if queue_ws.max_row >= 3 else 2

    for row in range(2, processed_ws.max_row + 1):
        operation = clean_text(processed_ws.cell(row, 8).value).upper()
        if operation != "ADD_VIO":
            continue

        vio_action_ref = clean_text(processed_ws.cell(row, 5).value)
        msdn = clean_text(processed_ws.cell(row, 6).value)
        case_code = clean_text(processed_ws.cell(row, p["Mã trường hợp (Case code)"]).value).upper()
        if case_code not in eligible_case_codes:
            continue

        wait_days_cell = processed_ws.cell(row, p["Số ngày chờ REVO (REVO wait days)"])
        if not clean_text(wait_days_cell.value):
            wait_days_cell.value = default_wait_days
            updated += 1
        wait_days = int(wait_days_cell.value or default_wait_days)

        due_date_cell = processed_ws.cell(row, p["Ngày đến hạn REVO (REVO due date)"])
        if not clean_text(due_date_cell.value):
            source_date = parse_date(clean_text(processed_ws.cell(row, 3).value)) or parse_date(
                clean_text(processed_ws.cell(row, 2).value)
            )
            if source_date:
                due_date_cell.value = format_date(source_date + timedelta(days=wait_days))
                updated += 1

        relation_type_cell = processed_ws.cell(row, p["Loại quan hệ (Relation type)"])
        if not clean_text(relation_type_cell.value):
            relation_type_cell.value = "vio_to_revo"
            updated += 1

        related_action_cell = processed_ws.cell(
            row, p["Mã thao tác liên quan (Related action ref)"]
        )
        if not clean_text(related_action_cell.value):
            related_action_cell.value = vio_action_ref
            updated += 1

        status_cell = processed_ws.cell(row, p["Trạng thái follow-up REVO (REVO follow-up status)"])
        related_revo_cell = processed_ws.cell(row, p["Mã REVO liên kết (Related REVO action ref)"])
        due_date = parse_date(clean_text(due_date_cell.value))
        if related_revo_cell.value:
            if clean_text(status_cell.value) != "queue_created":
                status_cell.value = "queue_created"
                updated += 1
            continue

        if due_date and due_date.date() <= datetime.now().date():
            if clean_text(status_cell.value) != "due_for_revo":
                status_cell.value = "due_for_revo"
                updated += 1
            due += 1
            if create_queue:
                target_queue_row = queue_by_action_ref.get(vio_action_ref)
                related_group = build_relation_group_ref(msdn, vio_action_ref)
                new_action_ref = next_revo_action_ref(msdn, existing_queue_action_refs)
                target_row = next_business_row(queue_ws)
                copy_row_style(queue_ws, template_row, target_row)
                next_stt += 1

                queue_ws.cell(target_row, q["STT (No.)"]).value = next_stt
                queue_ws.cell(target_row, q["Ngày tạo (Created date)"]).value = (
                    datetime.now().strftime("%d.%m.%y")
                )
                queue_ws.cell(target_row, q["Mã lần chạy (Run ID)"]).value = (
                    clean_text(processed_ws.cell(row, 4).value)
                    or f"RUN_{datetime.now().strftime('%Y%m%d')}_FOLLOWUP"
                )
                queue_ws.cell(target_row, q["Mã tham chiếu thao tác (Action Ref)"]).value = (
                    new_action_ref
                )
                queue_ws.cell(target_row, q["Mã số DN (MSDN)"]).value = msdn
                queue_ws.cell(target_row, q["Tên công ty (Enterprise name)"]).value = clean_text(
                    processed_ws.cell(row, 7).value
                )
                queue_ws.cell(target_row, q["Pha (Phase)"]).value = "P2_SUBMIT"
                queue_ws.cell(target_row, q["Luồng (Lane)"]).value = "ADD"
                queue_ws.cell(target_row, q["Nghiệp vụ (Operation)"]).value = "ADD_REVO"
                queue_ws.cell(target_row, q["Chế độ (Mode)"]).value = "DRAFT"
                queue_ws.cell(target_row, q["Trạng thái (Status)"]).value = "PENDING"
                queue_ws.cell(target_row, q["Dự thảo/Trình (Draft/Submit)"]).value = "DRAFT"
                queue_ws.cell(target_row, q["Mã trường hợp (Case code)"]).value = "THUHOI"
                queue_ws.cell(target_row, q["Mã căn cứ (Basis code)"]).value = clean_text(
                    processed_ws.cell(row, p["Mã căn cứ (Basis code)"]).value
                )
                queue_ws.cell(target_row, q["Mã cơ quan (Agency code)"]).value = clean_text(
                    processed_ws.cell(row, 9).value
                )
                queue_ws.cell(target_row, q["Ghi chú người dùng (User note)"]).value = (
                    f"Tu dong follow-up REVO tu VIO sau {wait_days} ngay. "
                    f"related_vio_action_ref={vio_action_ref}; relation_type=vio_to_revo"
                )
                queue_ws.cell(target_row, q["Mã thao tác liên quan (Related action ref)"]).value = (
                    vio_action_ref
                )
                queue_ws.cell(target_row, q["Loại quan hệ (Relation type)"]).value = "revo_from_vio"
                queue_ws.cell(target_row, q["Mã nhóm quan hệ (Relation group ref)"]).value = (
                    related_group
                )

                if target_queue_row:
                    queue_ws.cell(
                        target_queue_row, q["Mã thao tác liên quan (Related action ref)"]
                    ).value = new_action_ref
                    queue_ws.cell(target_queue_row, q["Loại quan hệ (Relation type)"]).value = (
                        "vio_to_revo"
                    )
                    queue_ws.cell(
                        target_queue_row, q["Mã nhóm quan hệ (Relation group ref)"]
                    ).value = related_group

                related_revo_cell.value = new_action_ref
                status_cell.value = "queue_created"
                existing_queue_action_refs.append(new_action_ref)
                queue_by_action_ref[new_action_ref] = target_row
                created += 1
        else:
            if clean_text(status_cell.value) != "pending_wait":
                status_cell.value = "pending_wait"
                updated += 1

    wb.save(workbook_path)
    wb.close()
    return {
        "workbook": str(workbook_path),
        "default_wait_days": default_wait_days,
        "eligible_case_codes": sorted(eligible_case_codes),
        "updated": updated,
        "due_for_revo": due,
        "created_revo_rows": created,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Sync VIO -> REVO follow-up in workbook.")
    parser.add_argument(
        "--create-queue",
        action="store_true",
        help="Tu dong tao row ADD_REVO vao 01_QUEUE khi row VIO den han.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = sync_followup(create_queue=args.create_queue)
    print(f"Workbook: {result['workbook']}")
    print(f"Default wait days: {result['default_wait_days']}")
    print(f"Eligible case codes: {', '.join(result['eligible_case_codes'])}")
    print(f"Updated cells: {result['updated']}")
    print(f"Due for REVO: {result['due_for_revo']}")
    print(f"Created REVO queue rows: {result['created_revo_rows']}")


if __name__ == "__main__":
    main()
