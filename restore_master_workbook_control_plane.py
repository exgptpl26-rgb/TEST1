from __future__ import annotations

import argparse
from copy import copy, deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

from config.input_settings import master_workbook_path
from config.output_settings import project_root
from workbook_header_utils import find_headers_by_aliases
from workbook_navigation import apply_workbook_navigation
from workbook_style_rules import normalize_workbook_typography
from workbook_view_rules import apply_control_sheet_views

WORKBOOK_NAME = "00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx"
DONOR_CANDIDATES = (
    "runtime/safe_points/import_msdn_pre_20260531T000656/" + WORKBOOK_NAME,
    "runtime/safe_points/batch_control_20260529T193345/" + WORKBOOK_NAME,
)

QUEUE_HEADERS = {
    "action_ref": "Mã tham chiếu thao tác (Action Ref)",
    "ma_so_dn": "Mã số DN (MSDN)",
    "phase": "Pha (Phase)",
    "operation": "Nghiệp vụ (Operation)",
    "review_gate_ref": "Tham chiếu checklist (Review gate ref)",
    "scrape_status": "Trạng thái scrape (Scrape status)",
}

REVIEW_HEADERS = {
    "review_gate_ref": "Tham chiếu checklist (Review gate ref)",
    "action_ref": "Mã tham chiếu thao tác (Action Ref)",
    "ma_so_dn": "Mã số DN (MSDN)",
    "gate_code": "Mã cổng kiểm soát (Gate code)",
    "gate_meaning": "Ý nghĩa cổng kiểm soát (Gate meaning)",
    "required": "Bắt buộc? (Required?)",
    "status": "Trạng thái (Status)",
    "trace_note": "Ghi chú trace (Trace note)",
}

QUEUE_HEADER_ALIASES = {
    "action_ref": ("action ref",),
    "ma_so_dn": ("msdn",),
    "phase": ("phase",),
    "operation": ("operation",),
    "review_gate_ref": ("review gate ref",),
    "scrape_status": ("scrape status",),
}

REVIEW_HEADER_ALIASES = {
    "review_gate_ref": ("review gate ref",),
    "action_ref": ("action ref",),
    "ma_so_dn": ("msdn",),
    "gate_code": ("gate code",),
    "gate_meaning": ("gate meaning",),
    "required": ("required",),
    "status": ("status",),
    "trace_note": ("trace note",),
}

QUEUE_SHEET = "01_QUEUE"
TEXT_SHEET = "02_TEXT_INPUTS"
UPLOAD_SHEET = "03_UPLOAD_FILES"
REVIEW_SHEET = "04_REVIEW_GATES"
SHEET_FREEZE_PANES = {
    QUEUE_SHEET: "A2",
    TEXT_SHEET: "A2",
    UPLOAD_SHEET: "A2",
    REVIEW_SHEET: "A2",
}


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def backup_workbook(path: Path) -> None:
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    target_dir = project_root() / "runtime" / "safe_points" / f"restore_control_plane_pre_{timestamp}"
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / path.name).write_bytes(path.read_bytes())


def resolve_donor_workbook() -> Path:
    for relative_path in DONOR_CANDIDATES:
        candidate = (project_root() / relative_path).resolve()
        if candidate.exists():
            return candidate
    raise FileNotFoundError("Khong tim thay donor workbook de phuc hoi control plane.")


def find_headers(ws, expected_map: dict[str, str]) -> dict[str, int]:
    alias_map = QUEUE_HEADER_ALIASES if ws.title == QUEUE_SHEET else REVIEW_HEADER_ALIASES
    return find_headers_by_aliases(ws, alias_map)


def copy_cell_style(source, target) -> None:
    if source.has_style:
        target._style = copy(source._style)
    target.font = copy(source.font)
    target.fill = copy(source.fill)
    target.border = copy(source.border)
    target.alignment = copy(source.alignment)
    target.number_format = source.number_format
    target.protection = copy(source.protection)


def copy_row_style(source_ws, source_row: int, target_ws, target_row: int) -> None:
    target_ws.row_dimensions[target_row].height = source_ws.row_dimensions[source_row].height
    for col in range(1, min(source_ws.max_column, target_ws.max_column) + 1):
        copy_cell_style(source_ws.cell(source_row, col), target_ws.cell(target_row, col))


def clear_row_values(ws, row_number: int) -> None:
    if row_number > ws.max_row:
        return
    for col in range(1, ws.max_column + 1):
        cell = ws.cell(row_number, col)
        cell.value = None
        cell._hyperlink = None
        cell.comment = None


def restore_sheet_layout_from_donor(target_ws, donor_ws, *, template_row: int | None = None) -> None:
    target_ws.freeze_panes = SHEET_FREEZE_PANES.get(target_ws.title, donor_ws.freeze_panes)
    target_ws.sheet_view.topLeftCell = donor_ws.sheet_view.topLeftCell
    if donor_ws.sheet_view.selection and target_ws.sheet_view.selection:
        target_ws.sheet_view.selection[0].activeCell = donor_ws.sheet_view.selection[0].activeCell
        target_ws.sheet_view.selection[0].sqref = donor_ws.sheet_view.selection[0].sqref

    for col in range(1, donor_ws.max_column + 1):
        letter = get_column_letter(col)
        target_ws.column_dimensions[letter].width = donor_ws.column_dimensions[letter].width
        copy_cell_style(donor_ws.cell(1, col), target_ws.cell(1, col))

    if template_row is not None and donor_ws.max_row >= template_row and target_ws.max_row >= 2:
        copy_row_style(donor_ws, template_row, target_ws, 2)

    target_ws.conditional_formatting._cf_rules = deepcopy(donor_ws.conditional_formatting._cf_rules)
    if target_ws.max_row >= 1 and target_ws.max_column >= 1:
        target_ws.auto_filter.ref = f"A1:{get_column_letter(target_ws.max_column)}{target_ws.max_row}"


def ensure_scrape_review_gates(wb) -> int:
    queue_ws = wb[QUEUE_SHEET]
    review_ws = wb[REVIEW_SHEET]
    queue_headers = find_headers(queue_ws, QUEUE_HEADERS)
    review_headers = find_headers(review_ws, REVIEW_HEADERS)

    existing_keys: dict[tuple[str, str], int] = {}
    max_suffix = 0
    for row in range(2, review_ws.max_row + 1):
        gate_ref = clean_text(review_ws.cell(row, review_headers["review_gate_ref"]).value)
        action_ref = clean_text(review_ws.cell(row, review_headers["action_ref"]).value)
        gate_code = clean_text(review_ws.cell(row, review_headers["gate_code"]).value)
        if gate_ref:
            existing_keys[(gate_ref, gate_code)] = row
            if gate_ref.startswith("RG_SCRAPE_"):
                try:
                    max_suffix = max(max_suffix, int(gate_ref.split("_")[-1]))
                except ValueError:
                    pass

    inserted_or_updated = 0
    next_row = review_ws.max_row + 1
    template_row = 2 if review_ws.max_row >= 2 else 1

    for row in range(2, queue_ws.max_row + 1):
        phase = clean_text(queue_ws.cell(row, queue_headers["phase"]).value)
        action_ref = clean_text(queue_ws.cell(row, queue_headers["action_ref"]).value)
        msdn = clean_text(queue_ws.cell(row, queue_headers["ma_so_dn"]).value)
        if phase != "P1_SCRAPE" or not action_ref or not msdn:
            continue

        gate_ref = clean_text(queue_ws.cell(row, queue_headers["review_gate_ref"]).value)
        if not gate_ref:
            max_suffix += 1
            gate_ref = f"RG_SCRAPE_{max_suffix:03d}"
            queue_ws.cell(row, queue_headers["review_gate_ref"]).value = gate_ref

        scrape_status = clean_text(queue_ws.cell(row, queue_headers["scrape_status"]).value).lower()
        gate_status = "pass" if scrape_status in {"done", "completed", "pass"} else "pending"
        trace_note = "Gate chuyển P1 scrape sang P2 text/input."
        key = (gate_ref, "SCRAPE_READY_FOR_P2")
        target_row = existing_keys.get(key)
        if not target_row:
            target_row = next_row
            next_row += 1
            copy_row_style(review_ws, template_row, review_ws, target_row)
            existing_keys[key] = target_row

        review_ws.cell(target_row, review_headers["review_gate_ref"]).value = gate_ref
        review_ws.cell(target_row, review_headers["action_ref"]).value = action_ref
        review_ws.cell(target_row, review_headers["ma_so_dn"]).value = msdn
        review_ws.cell(target_row, review_headers["gate_code"]).value = "SCRAPE_READY_FOR_P2"
        review_ws.cell(target_row, review_headers["gate_meaning"]).value = (
            "P1 scrape done/pass before P2 ADD/DEL"
        )
        review_ws.cell(target_row, review_headers["required"]).value = "yes"
        review_ws.cell(target_row, review_headers["status"]).value = gate_status
        review_ws.cell(target_row, review_headers["trace_note"]).value = trace_note
        inserted_or_updated += 1

    return inserted_or_updated


def restore_control_plane(workbook_path: Path) -> dict[str, Any]:
    donor_path = resolve_donor_workbook()
    backup_workbook(workbook_path)

    wb = load_workbook(workbook_path)
    donor = load_workbook(donor_path)

    restore_sheet_layout_from_donor(wb[QUEUE_SHEET], donor[QUEUE_SHEET], template_row=2)
    restore_sheet_layout_from_donor(wb[TEXT_SHEET], donor[TEXT_SHEET], template_row=2)
    restore_sheet_layout_from_donor(wb[UPLOAD_SHEET], donor[UPLOAD_SHEET], template_row=2)
    restore_sheet_layout_from_donor(wb[REVIEW_SHEET], donor[REVIEW_SHEET], template_row=2)
    clear_row_values(wb[TEXT_SHEET], 2)
    clear_row_values(wb[UPLOAD_SHEET], 2)
    clear_row_values(wb[REVIEW_SHEET], 2)

    gate_updates = ensure_scrape_review_gates(wb)
    apply_control_sheet_views(wb)
    apply_workbook_navigation(wb)
    normalize_workbook_typography(wb)

    wb.save(workbook_path)
    wb.close()
    donor.close()
    return {
        "workbook": str(workbook_path),
        "donor": str(donor_path),
        "scrape_gate_updates": gate_updates,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phuc hoi scaffold control-plane cho 00_MASTER.")
    parser.add_argument("--workbook", default="", help="Optional workbook path override.")
    args = parser.parse_args()

    workbook_path = Path(args.workbook).resolve() if clean_text(args.workbook) else master_workbook_path()
    result = restore_control_plane(workbook_path)
    print(f"Workbook: {result['workbook']}")
    print(f"Donor: {result['donor']}")
    print(f"Scrape gate updates: {result['scrape_gate_updates']}")


if __name__ == "__main__":
    main()
