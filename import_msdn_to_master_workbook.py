"""Import enterprise IDs from many sources into the master workflow workbook.

Initial workflow rule:
- user starts from enterprise IDs only
- tool appends starter rows into 01_QUEUE as P1_SCRAPE actions
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from collections.abc import Iterable
from copy import copy
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from queue_sheet_layout import compact_queue_sheet, next_business_row
from workbook_header_utils import find_headers_by_aliases
from workbook_navigation import apply_workbook_navigation
from workbook_record_schema import ensure_record_id_column, queue_record_id
from workbook_style_rules import normalize_workbook_typography
from workbook_view_rules import apply_control_sheet_views

MSDN_PATTERN = re.compile(r"(?<!\d)(\d{10}(?:-\d{3})?)(?!\d)")
RUN_ID_PATTERN = re.compile(r"^RUN_(\d{8})_(\d{3})$")
ACTION_REF_PATTERN_TEMPLATE = r"^BHS_{msdn}__P1_SCRAPE__(\d{{3}})$"

QUEUE_HEADERS = {
    "stt": "STT (No.)",
    "created_date": "Ngày tạo (Created date)",
    "run_id": "Mã lần chạy (Run ID)",
    "action_ref": "Mã tham chiếu thao tác (Action Ref)",
    "ma_so_dn": "Mã số DN (MSDN)",
    "enterprise_name": "Tên công ty (Enterprise name)",
    "phase": "Pha (Phase)",
    "lane": "Luồng (Lane)",
    "operation": "Nghiệp vụ (Operation)",
    "mode": "Chế độ (Mode)",
    "status": "Trạng thái (Status)",
    "draft_submit": "Dự thảo/Trình (Draft/Submit)",
    "case_code": "Mã trường hợp (Case code)",
    "basis_code": "Mã căn cứ (Basis code)",
    "agency_code": "Mã cơ quan (Agency code)",
    "text_source_ref": "Tham chiếu nguồn text (Text source ref)",
    "upload_group_ref": "Tham chiếu nhóm file (Upload group ref)",
    "review_gate_ref": "Tham chiếu checklist (Review gate ref)",
    "sqlite_action_id": "Mã thao tác SQLite (SQLite action id)",
    "last_checkpoint": "Checkpoint cuối (Last checkpoint)",
    "last_result": "Kết quả cuối (Last result)",
    "user_note": "Ghi chú người dùng (User note)",
    "relation_type": "Loại quan hệ (Relation type)",
    "relation_group_ref": "Mã nhóm quan hệ (Relation group ref)",
    "scrape_required": "Cần scrape? (Scrape required?)",
    "scrape_sequence": "Lần scrape (Scrape sequence)",
    "scrape_status": "Trạng thái scrape (Scrape status)",
    "scrape_checkpoint": "Checkpoint scrape (Scrape checkpoint)",
    "scrape_completed_at": "Hoàn tất scrape lúc (Scrape completed at)",
    "ready_for_p2": "Sẵn sàng P2? (Ready for P2?)",
    "scrape_trace_note": "Ghi chú scrape (Scrape trace note)",
}

QUEUE_HEADER_ALIASES = {
    "stt": ("stt", "no"),
    "created_date": ("created date",),
    "run_id": ("run id",),
    "action_ref": ("action ref",),
    "ma_so_dn": ("msdn",),
    "enterprise_name": ("enterprise name",),
    "phase": ("phase",),
    "lane": ("lane",),
    "operation": ("operation",),
    "mode": ("mode",),
    "status": ("status",),
    "draft_submit": ("draft submit", "draft/submit"),
    "case_code": ("case code",),
    "basis_code": ("basis code",),
    "agency_code": ("agency code",),
    "text_source_ref": ("text source ref",),
    "upload_group_ref": ("upload group ref",),
    "review_gate_ref": ("review gate ref",),
    "sqlite_action_id": ("sqlite action id",),
    "last_checkpoint": ("last checkpoint",),
    "last_result": ("last result",),
    "user_note": ("user note",),
    "relation_type": ("relation type",),
    "relation_group_ref": ("relation group ref",),
    "scrape_required": ("scrape required",),
    "scrape_sequence": ("scrape sequence",),
    "scrape_status": ("scrape status",),
    "scrape_checkpoint": ("scrape checkpoint",),
    "scrape_completed_at": ("scrape completed at",),
    "ready_for_p2": ("ready for p2",),
    "scrape_trace_note": ("scrape trace note",),
}

SOURCE_COLUMN_CANDIDATES = {
    "msdn",
    "ma_so_dn",
    "ma_so_dn_msdn",
    "ma_so_doanh_nghiep",
    "enterprise_id",
    "enterprise_code",
    "enterprise_number",
    "company_id",
}


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_header(value: Any) -> str:
    text = clean_text(value).lower()
    replacements = {
        " ": "_",
        "-": "_",
        "/": "_",
        "\\": "_",
        ".": "_",
        ",": "_",
        "(": "_",
        ")": "_",
        "?": "_",
        ":": "_",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_")


def extract_msdn_from_text(text: str) -> list[str]:
    seen: set[str] = set()
    results: list[str] = []
    for match in MSDN_PATTERN.findall(text or ""):
        if match not in seen:
            seen.add(match)
            results.append(match)
    return results


def collect_strings(obj: Any) -> Iterable[str]:
    if obj is None:
        return
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield str(key)
            yield from collect_strings(value)
    elif isinstance(obj, (list, tuple, set)):
        for item in obj:
            yield from collect_strings(item)
    else:
        yield str(obj)


def read_text_file(path: Path) -> list[str]:
    return extract_msdn_from_text(path.read_text(encoding="utf-8", errors="ignore"))


def read_csv_file(path: Path) -> list[str]:
    with path.open("r", encoding="utf-8-sig", errors="ignore", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    if rows:
        preferred = None
        for field in reader.fieldnames or []:
            normalized = normalize_header(field)
            if normalized in SOURCE_COLUMN_CANDIDATES:
                preferred = field
                break
        if preferred:
            return unique_preserve_order(
                match
                for row in rows
                for match in (
                    extract_msdn_from_text(clean_text(row.get(preferred)))
                    or [clean_text(row.get(preferred))]
                )
            )
    return unique_preserve_order(
        match
        for row in rows
        for value in row.values()
        for match in extract_msdn_from_text(clean_text(value))
    )


def read_json_file(path: Path) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return unique_preserve_order(
        match for value in collect_strings(payload) for match in extract_msdn_from_text(value)
    )


def read_xlsx_file(path: Path) -> list[str]:
    wb = load_workbook(path, read_only=True, data_only=True)
    matches: list[str] = []
    for ws in wb.worksheets:
        header_values = [clean_text(ws.cell(1, c).value) for c in range(1, ws.max_column + 1)]
        source_col = None
        for idx, header in enumerate(header_values, start=1):
            if normalize_header(header) in SOURCE_COLUMN_CANDIDATES:
                source_col = idx
                break
        if source_col:
            for row in range(2, ws.max_row + 1):
                value = clean_text(ws.cell(row, source_col).value)
                if value:
                    matches.extend(extract_msdn_from_text(value) or [value])
        else:
            for row in ws.iter_rows(values_only=True):
                for value in row:
                    matches.extend(extract_msdn_from_text(clean_text(value)))
    wb.close()
    return unique_preserve_order(matches)


def unique_preserve_order(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    results: list[str] = []
    for raw in values:
        value = clean_text(raw)
        if not value:
            continue
        if value not in seen:
            seen.add(value)
            results.append(value)
    return results


def read_clipboard_text() -> str:
    try:
        return subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
            text=True,
            encoding="utf-8",
        )
    except Exception:
        return ""


def prompt_multiline_input() -> str:
    print("Dan danh sach MSDN hoac text nguon. Ket thuc bang dong rong 2 lan.")
    lines: list[str] = []
    empty_count = 0
    while True:
        line = input()
        if not line.strip():
            empty_count += 1
            if empty_count >= 2:
                break
        else:
            empty_count = 0
        lines.append(line)
    return "\n".join(lines)


def detect_source(source: str = "", *, clipboard: bool = False, text: str = "") -> list[str]:
    if text:
        return extract_msdn_from_text(text)
    if clipboard:
        return extract_msdn_from_text(read_clipboard_text())
    if source:
        path = Path(source)
        if not path.is_absolute():
            path = (project_root() / path).resolve()
        suffix = path.suffix.lower()
        if suffix in {".txt", ".md", ".log"}:
            return read_text_file(path)
        if suffix in {".csv"}:
            return read_csv_file(path)
        if suffix in {".json", ".jsonl"}:
            return read_json_file(path)
        if suffix in {".xlsx", ".xlsm", ".xltx", ".xltm"}:
            return read_xlsx_file(path)
        return read_text_file(path)
    return extract_msdn_from_text(prompt_multiline_input())


def build_run_id(existing_values: Iterable[str]) -> str:
    today = datetime.now().strftime("%Y%m%d")
    max_seq = 0
    for value in existing_values:
        match = RUN_ID_PATTERN.match(clean_text(value))
        if match and match.group(1) == today:
            max_seq = max(max_seq, int(match.group(2)))
    return f"RUN_{today}_{max_seq + 1:03d}"


def next_action_ref(msdn: str, existing_action_refs: Iterable[str]) -> str:
    pattern = re.compile(ACTION_REF_PATTERN_TEMPLATE.format(msdn=re.escape(msdn)))
    max_seq = 0
    for value in existing_action_refs:
        match = pattern.match(clean_text(value))
        if match:
            max_seq = max(max_seq, int(match.group(1)))
    return f"BHS_{msdn}__P1_SCRAPE__{max_seq + 1:03d}"


def backup_workbook(path: Path) -> None:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = project_root() / "runtime" / "safe_points" / f"import_msdn_pre_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    target = safe_dir / path.name
    target.write_bytes(path.read_bytes())


def find_header_map(ws) -> dict[str, int]:
    return find_headers_by_aliases(ws, QUEUE_HEADER_ALIASES)


def copy_row_style(ws, source_row: int, target_row: int) -> None:
    ws.row_dimensions[target_row].height = ws.row_dimensions[source_row].height
    for col in range(1, ws.max_column + 1):
        source = ws.cell(source_row, col)
        target = ws.cell(target_row, col)
        if source.has_style:
            target._style = copy(source._style)
        if source.font:
            target.font = copy(source.font)
        if source.fill:
            target.fill = copy(source.fill)
        if source.border:
            target.border = copy(source.border)
        if source.alignment:
            target.alignment = copy(source.alignment)
        if source.number_format:
            target.number_format = source.number_format
        if source.protection:
            target.protection = copy(source.protection)


def queue_existing_p1_msdn(ws, header_map: dict[str, int]) -> set[str]:
    result: set[str] = set()
    for row in range(2, ws.max_row + 1):
        msdn = clean_text(ws.cell(row, header_map["ma_so_dn"]).value)
        phase = clean_text(ws.cell(row, header_map["phase"]).value)
        if msdn and phase == "P1_SCRAPE":
            result.add(msdn)
    return result


def append_msdn_rows(msdns: list[str], *, duplicate_mode: str = "input") -> dict[str, Any]:
    workbook = master_workbook_path()
    backup_workbook(workbook)
    wb = load_workbook(workbook)
    ws = wb["01_QUEUE"]
    compact_queue_sheet(ws)
    header_map = find_header_map(ws)
    record_id_col = ensure_record_id_column(ws)

    existing_p1 = queue_existing_p1_msdn(ws, header_map)
    existing_run_ids = [
        clean_text(ws.cell(row, header_map["run_id"]).value) for row in range(2, ws.max_row + 1)
    ]
    existing_action_refs = [
        clean_text(ws.cell(row, header_map["action_ref"]).value) for row in range(2, ws.max_row + 1)
    ]
    next_stt = max(
        [int(ws.cell(row, header_map["stt"]).value or 0) for row in range(2, ws.max_row + 1)] + [0]
    )
    run_id = build_run_id(existing_run_ids)
    created_date = datetime.now().strftime("%d.%m.%y")
    template_row = 2 if ws.max_row >= 2 else 1

    inserted = 0
    skipped: list[str] = []
    seen_in_input: set[str] = set()

    for msdn in msdns:
        if duplicate_mode == "input" and msdn in seen_in_input:
            skipped.append(msdn)
            continue
        if duplicate_mode == "workbook" and msdn in existing_p1:
            skipped.append(msdn)
            continue
        seen_in_input.add(msdn)

        target_row = next_business_row(ws)
        copy_row_style(ws, template_row, target_row)
        next_stt += 1
        action_ref = next_action_ref(msdn, existing_action_refs)
        existing_action_refs.append(action_ref)

        ws.cell(target_row, header_map["stt"]).value = next_stt
        ws.cell(target_row, header_map["created_date"]).value = created_date
        ws.cell(target_row, header_map["run_id"]).value = run_id
        ws.cell(target_row, header_map["action_ref"]).value = action_ref
        ws.cell(target_row, record_id_col).value = queue_record_id(
            action_ref,
            msdn=msdn,
            case_code="SCRAPE",
            operation="P1_SCRAPE",
            phase="P1_SCRAPE",
        )
        ws.cell(target_row, header_map["ma_so_dn"]).value = msdn
        ws.cell(target_row, header_map["enterprise_name"]).value = None
        ws.cell(target_row, header_map["phase"]).value = "P1_SCRAPE"
        ws.cell(target_row, header_map["lane"]).value = "SCRAPE"
        ws.cell(target_row, header_map["operation"]).value = "SCRAPE_ONLY"
        ws.cell(target_row, header_map["mode"]).value = "DRAFT"
        ws.cell(target_row, header_map["status"]).value = "PENDING"
        ws.cell(target_row, header_map["draft_submit"]).value = "DRAFT"
        ws.cell(target_row, header_map["case_code"]).value = None
        ws.cell(target_row, header_map["basis_code"]).value = None
        ws.cell(target_row, header_map["agency_code"]).value = None
        ws.cell(target_row, header_map["text_source_ref"]).value = None
        ws.cell(target_row, header_map["upload_group_ref"]).value = None
        ws.cell(target_row, header_map["review_gate_ref"]).value = None
        ws.cell(target_row, header_map["sqlite_action_id"]).value = None
        ws.cell(target_row, header_map["last_checkpoint"]).value = "created"
        ws.cell(target_row, header_map["last_result"]).value = None
        ws.cell(target_row, header_map["user_note"]).value = (
            "Khởi tạo workflow từ import MSDN. Chạy P1 scrape trước."
        )
        if "relation_type" in header_map:
            ws.cell(target_row, header_map["relation_type"]).value = "independent"
        if "relation_group_ref" in header_map:
            ws.cell(target_row, header_map["relation_group_ref"]).value = action_ref
        row_number = target_row
        ws.cell(target_row, header_map["scrape_required"]).value = (
            f'=IF(E{row_number}="","",IF(OR(G{row_number}="P1_SCRAPE",'
            f'I{row_number}="SCRAPE_ONLY",I{row_number}="ADD_WR",I{row_number}="ADD_VIO",'
            f'I{row_number}="ADD_REVO",I{row_number}="DEL_WR",I{row_number}="DEL_VIO",'
            f'I{row_number}="DEL_REVO"),"yes",""))'
        )
        ws.cell(target_row, header_map["scrape_sequence"]).value = (
            f'=IF(E{row_number}="","",COUNTIFS($E$2:E{row_number},E{row_number},'
            f'$G$2:G{row_number},"P1_SCRAPE"))'
        )
        ws.cell(target_row, header_map["scrape_status"]).value = "pending"
        ws.cell(target_row, header_map["scrape_checkpoint"]).value = None
        ws.cell(target_row, header_map["scrape_completed_at"]).value = None
        ws.cell(target_row, header_map["ready_for_p2"]).value = (
            f'=IF(E{row_number}="","",IF(OR(G{row_number}="P1_SCRAPE",I{row_number}="SCRAPE_ONLY"),'
            f'IF(Y{row_number}="done","yes","no"),IF(X{row_number}>0,"yes","no")))'
        )
        ws.cell(target_row, header_map["scrape_trace_note"]).value = (
            f'=IF(E{row_number}="","",IF(X{row_number}=0,"chưa có scrape trong workbook",'
            f'"scrape lần "&X{row_number}&" theo workbook"))'
        )
        inserted += 1
        existing_p1.add(msdn)

    # Keep the sheet filter range aligned with the newest appended rows.
    if ws.max_row >= 1 and ws.max_column >= 1:
        ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

    apply_control_sheet_views(wb)
    apply_workbook_navigation(wb)
    normalize_workbook_typography(wb)
    wb.save(workbook)
    wb.close()
    return {
        "workbook": str(workbook),
        "run_id": run_id,
        "inserted": inserted,
        "skipped": skipped,
        "input_count": len(msdns),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Import MSDN into master workflow workbook.")
    parser.add_argument("--source", default="", help="Input file path: txt/md/csv/json/xlsx.")
    parser.add_argument("--clipboard", action="store_true", help="Read raw text from clipboard.")
    parser.add_argument("--text", default="", help="Inline raw text that contains MSDN.")
    parser.add_argument(
        "--duplicate-mode",
        choices=("input", "workbook", "append"),
        default="input",
        help=(
            "input = chi bo trung trong cung batch input; "
            "workbook = bo qua MSDN da co P1_SCRAPE trong workbook; "
            "append = luon them row moi."
        ),
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    msdns = detect_source(args.source, clipboard=args.clipboard, text=args.text)
    if not msdns:
        raise SystemExit("Khong tim thay MSDN hop le trong nguon dau vao.")

    result = append_msdn_rows(msdns, duplicate_mode=args.duplicate_mode)
    print(f"Workbook: {result['workbook']}")
    print(f"Run ID: {result['run_id']}")
    print(f"Input MSDN: {result['input_count']}")
    print(f"Inserted: {result['inserted']}")
    print(f"Skipped: {len(result['skipped'])}")
    if result["skipped"]:
        print("Skipped MSDN:", ", ".join(result["skipped"]))


if __name__ == "__main__":
    main()
