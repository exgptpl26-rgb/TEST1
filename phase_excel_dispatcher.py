"""Phase workbook dispatcher for mixed P1 / P2 / P3 execution.

ROOT -> BRANCH -> LEAF:
- ROOT: one workbook/csv input file
- BRANCH: routed phase bucket (P1 scrape, P2 submit queue, P3 export)
- LEAF: one routed input row or one export request row

Rule:
- Keep existing stable runners intact.
- Split a shared workbook into phase-specific temporary files.
- Execute phases in safe order: P1 -> P2 -> P3.
- Backup SQLite before any routed P1/P2 execution unless skipped explicitly.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from export_office_bundle import parse_formats
from portal_submit_queue import resolve_user_action_type, validate_row
from runtime_manifest import build_manifest, utc_now_iso, write_manifest_files
from config.output_settings import runtime_output_dir
from sqlite_store import clean_text
from workflow_text_inputs import merge_text_inputs_into_queue_rows

DEFAULT_INPUT_SHEET_NAMES = ("INPUT_QUEUE", "01_INPUT_QUEUE", "INPUT")
PHASE_FIELD_CANDIDATES = ("hs_phase_code", "phase_code", "phase")
CONTROL_WORKBOOK_FIELD_ALIASES = {
    "STT (No.)": "stt",
    "Created date (Ngày tạo)": "created_date",
    "Ngày tạo (Created date)": "created_date",
    "Run ID": "run_id",
    "Mã lần chạy (Run ID)": "run_id",
    "Action Ref": "action_ref",
    "Mã tham chiếu thao tác (Action Ref)": "action_ref",
    "MSDN (Mã số DN)": "ma_so_dn",
    "Mã số DN (MSDN)": "ma_so_dn",
    "Enterprise name (Tên công ty)": "enterprise_name",
    "Tên công ty (Enterprise name)": "enterprise_name",
    "Phase (Pha)": "hs_phase_code",
    "Pha (Phase)": "hs_phase_code",
    "Lane (Luồng)": "hs_lane_code",
    "Luồng (Lane)": "hs_lane_code",
    "Operation (Nghiệp vụ)": "hs_action_code",
    "Nghiệp vụ (Operation)": "hs_action_code",
    "Mode (Chế độ)": "execution_mode",
    "Chế độ (Mode)": "execution_mode",
    "Status (Trạng thái)": "workbook_status",
    "Trạng thái (Status)": "workbook_status",
    "Draft/Submit (Dự thảo/Trình)": "draft_submit_status",
    "Dự thảo/Trình (Draft/Submit)": "draft_submit_status",
    "Case code (Mã trường hợp)": "case_code",
    "Mã trường hợp (Case code)": "case_code",
    "Basis code (Mã căn cứ)": "basis_code",
    "Mã căn cứ (Basis code)": "basis_code",
    "Agency code (Cơ quan)": "agency_code",
    "Mã cơ quan (Agency code)": "agency_code",
    "Text source ref (Nguồn text)": "text_source_ref",
    "Tham chiếu nguồn text (Text source ref)": "text_source_ref",
    "Upload group ref (Nhóm file)": "upload_group_ref",
    "Tham chiếu nhóm file (Upload group ref)": "upload_group_ref",
    "Review gate ref (Checklist)": "review_gate_ref",
    "Tham chiếu checklist (Review gate ref)": "review_gate_ref",
    "SQLite action id": "sqlite_action_id",
    "Mã thao tác SQLite (SQLite action id)": "sqlite_action_id",
    "Last checkpoint": "last_checkpoint",
    "Checkpoint cuối (Last checkpoint)": "last_checkpoint",
    "Last result": "last_result",
    "Kết quả cuối (Last result)": "last_result",
    "User note (Ghi chú)": "user_note",
    "Ghi chú người dùng (User note)": "user_note",
    "Scrape required? (Cần scrape?)": "scrape_required",
    "Cần scrape? (Scrape required?)": "scrape_required",
    "Scrape sequence (Lần scrape)": "scrape_sequence",
    "Lần scrape (Scrape sequence)": "scrape_sequence",
    "Scrape status (Trạng thái scrape)": "scrape_status",
    "Trạng thái scrape (Scrape status)": "scrape_status",
    "Scrape checkpoint (Checkpoint scrape)": "scrape_checkpoint",
    "Checkpoint scrape (Scrape checkpoint)": "scrape_checkpoint",
    "Scrape completed at (Hoàn tất scrape lúc)": "scrape_completed_at",
    "Hoàn tất scrape lúc (Scrape completed at)": "scrape_completed_at",
    "Ready for P2? (Sẵn sàng P2?)": "ready_for_p2",
    "Sẵn sàng P2? (Ready for P2?)": "ready_for_p2",
    "Scrape trace note (Ghi chú scrape)": "scrape_trace_note",
    "Ghi chú scrape (Scrape trace note)": "scrape_trace_note",
}
P2_SIGNAL_FIELDS = (
    "hs_lane_code",
    "hs_business_code",
    "hs_action_code",
    "action_type",
    "tieu_de",
    "mo_ta",
    "target_table_code",
    "target_row_code",
)
P3_SIGNAL_FIELDS = (
    "export_formats",
    "export_output_dir",
    "export_mode",
    "export_run_ref",
    "export_output_name",
)
PHASE_ALIAS_MAP = {
    "p1": "p1",
    "phase_1": "p1",
    "phase1": "p1",
    "sc": "p1",
    "scrape": "p1",
    "lookup": "p1",
    "collect": "p1",
    "portal_lookup": "p1",
    "p1_scrape": "p1",
    "scrape_only": "p1",
    "p2": "p2",
    "phase_2": "p2",
    "phase2": "p2",
    "sub": "p2",
    "submit": "p2",
    "online": "p2",
    "p2_submit": "p2",
    "p3": "p3",
    "phase_3": "p3",
    "phase3": "p3",
    "exp": "p3",
    "export": "p3",
    "office": "p3",
    "report": "p3",
    "p3_export": "p3",
}
PHASE_EXECUTION_ORDER = ("p1", "p2", "p3")
PHASE_LABELS = {
    "p1": "P1 - Scrape current portal information",
    "p2": "P2 - Queue submit/review actions",
    "p3": "P3 - Export office/report files",
}
ALLOWED_P3_EXPORT_MODES = {"append", "new"}


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def normalize_code(value: Any) -> str:
    text = clean_text(value).lower()
    if not text:
        return ""
    normalized = []
    for char in text:
        if char.isalnum():
            normalized.append(char)
        else:
            normalized.append("_")
    token = "".join(normalized)
    while "__" in token:
        token = token.replace("__", "_")
    return token.strip("_")


def row_has_content(row: dict[str, Any]) -> bool:
    content_values = [
        clean_text(value)
        for key, value in row.items()
        if normalize_code(key) not in {"stt", "source_row_number"}
        and not normalize_code(key).startswith("stt_")
    ]
    return any(content_values)


def canonical_key_from_user_header(header: str) -> str:
    token = normalize_code(header)
    if token.startswith("stt"):
        return "stt"
    if token.startswith("created_date"):
        return "created_date"
    if token.startswith("run_id"):
        return "run_id"
    if token.startswith("action_ref"):
        return "action_ref"
    if token.startswith("msdn"):
        return "ma_so_dn"
    if token.startswith("enterprise_name"):
        return "enterprise_name"
    if token.startswith("phase"):
        return "hs_phase_code"
    if token.startswith("lane"):
        return "hs_lane_code"
    if token.startswith("operation"):
        return "hs_action_code"
    if token.startswith("mode"):
        return "execution_mode"
    if token.startswith("status"):
        return "workbook_status"
    if token.startswith("draft_submit"):
        return "draft_submit_status"
    if token.startswith("case_code"):
        return "case_code"
    if token.startswith("basis_code"):
        return "basis_code"
    if token.startswith("agency_code"):
        return "agency_code"
    if token.startswith("text_source_ref"):
        return "text_source_ref"
    if token.startswith("upload_group_ref"):
        return "upload_group_ref"
    if token.startswith("review_gate_ref"):
        return "review_gate_ref"
    if token.startswith("sqlite_action_id"):
        return "sqlite_action_id"
    if token.startswith("last_checkpoint"):
        return "last_checkpoint"
    if token.startswith("last_result"):
        return "last_result"
    if token.startswith("user_note"):
        return "user_note"
    if token.startswith("scrape_required"):
        return "scrape_required"
    if token.startswith("scrape_sequence"):
        return "scrape_sequence"
    if token.startswith("scrape_status"):
        return "scrape_status"
    if token.startswith("scrape_checkpoint"):
        return "scrape_checkpoint"
    if token.startswith("scrape_completed_at"):
        return "scrape_completed_at"
    if token.startswith("ready_for_p2"):
        return "ready_for_p2"
    if token.startswith("scrape_trace_note"):
        return "scrape_trace_note"
    return ""


def apply_control_workbook_aliases(row: dict[str, Any]) -> dict[str, Any]:
    """Add canonical machine-readable keys for user-facing workbook headers."""

    normalized = dict(row)
    for source_key, canonical_key in CONTROL_WORKBOOK_FIELD_ALIASES.items():
        value = clean_text(row.get(source_key))
        if value and not clean_text(normalized.get(canonical_key)):
            normalized[canonical_key] = value
    for source_key, value in row.items():
        canonical_key = canonical_key_from_user_header(source_key)
        if canonical_key and clean_text(value) and not clean_text(normalized.get(canonical_key)):
            normalized[canonical_key] = clean_text(value)
    return normalized


def has_control_workbook_column(row: dict[str, Any], canonical_key: str) -> bool:
    if canonical_key in row:
        return True
    return any(canonical_key_from_user_header(key) == canonical_key for key in row)


def p2_row_is_ready(row: dict[str, Any]) -> bool:
    value = clean_text(row.get("ready_for_p2")).lower()
    return value in {"1", "true", "yes", "y", "pass", "passed", "checked", "done"}


def resolve_input_sheet_name(workbook: Any, requested_sheet_name: str = "") -> str:
    normalized_requested = clean_text(requested_sheet_name)
    if normalized_requested:
        if normalized_requested not in workbook.sheetnames:
            raise ValueError(
                "Input Excel sheet not found. Available sheets: " + ", ".join(workbook.sheetnames)
            )
        return normalized_requested
    for candidate in DEFAULT_INPUT_SHEET_NAMES:
        if candidate in workbook.sheetnames:
            return candidate
    return workbook.sheetnames[0]


def excel_cell_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def load_dispatch_rows(
    input_path: Path,
    *,
    sheet_name: str = "",
) -> tuple[list[dict[str, Any]], list[str]]:
    suffix = input_path.suffix.lower()
    if suffix in {".xlsx", ".xlsm", ".xltx", ".xltm"}:
        workbook = load_workbook(input_path, read_only=True, data_only=True)
        active_sheet_name = resolve_input_sheet_name(workbook, sheet_name)
        sheet = workbook[active_sheet_name]
        iterator = sheet.iter_rows(values_only=True)
        try:
            header_row = next(iterator)
        except StopIteration:
            workbook.close()
            return [], []
        headers = [excel_cell_text(value) for value in header_row]
        headers = [
            header if header else f"column_{index + 1:04d}" for index, header in enumerate(headers)
        ]
        rows: list[dict[str, Any]] = []
        for row_index, raw_row in enumerate(iterator, start=2):
            values = [excel_cell_text(value) for value in raw_row]
            row = {
                headers[index]: values[index] if index < len(values) else ""
                for index in range(len(headers))
            }
            row = apply_control_workbook_aliases(row)
            if not row_has_content(row):
                continue
            row["_source_row_number"] = row_index
            rows.append(row)
        rows = merge_text_inputs_into_queue_rows(rows, workbook)
        workbook.close()
        return rows, headers

    if suffix == ".jsonl":
        rows = []
        header_names: list[str] = []
        for row_index, line in enumerate(
            input_path.read_text(encoding="utf-8").splitlines(),
            start=1,
        ):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                continue
            row = {str(key): value for key, value in row.items()}
            row["_source_row_number"] = row_index
            rows.append(row)
            for key in row:
                if key != "_source_row_number" and key not in header_names:
                    header_names.append(key)
        return rows, header_names

    delimiter = "\t" if suffix == ".tsv" else ","
    with input_path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, delimiter=delimiter)
        headers = list(reader.fieldnames or [])
        rows = []
        for row_index, row in enumerate(reader, start=2):
            normalized_row = {str(key): value for key, value in (row or {}).items()}
            if not row_has_content(normalized_row):
                continue
            normalized_row["_source_row_number"] = row_index
            rows.append(normalized_row)
    return rows, headers


def first_present_text(row: dict[str, Any], *field_names: str) -> str:
    for field_name in field_names:
        value = clean_text(row.get(field_name))
        if value:
            return value
    return ""


def infer_phase_from_row(row: dict[str, Any]) -> tuple[str, str]:
    if any(clean_text(row.get(field_name)) for field_name in P3_SIGNAL_FIELDS):
        return "p3", "inferred_from_export_fields"
    if any(clean_text(row.get(field_name)) for field_name in P2_SIGNAL_FIELDS):
        return "p2", "inferred_from_submit_fields"
    if clean_text(row.get("ma_so_dn")):
        return "p1", "inferred_from_ma_so_dn_only"
    return "", ""


def classify_row(row: dict[str, Any]) -> dict[str, Any]:
    source_row_number = int(row.get("_source_row_number") or 0)
    ma_so_dn = clean_text(row.get("ma_so_dn"))
    raw_phase_code = first_present_text(row, *PHASE_FIELD_CANDIDATES)
    normalized_phase_code = normalize_code(raw_phase_code)
    resolved_phase_code = PHASE_ALIAS_MAP.get(normalized_phase_code, "")
    resolution_mode = "explicit" if resolved_phase_code else ""
    warnings: list[str] = []
    errors: list[str] = []

    if raw_phase_code and not resolved_phase_code:
        errors.append(
            "Unsupported hs_phase_code / phase_code. Use P1, P2, or P3 "
            "(aliases: SC/SCRAPE, SUB/SUBMIT, EXP/EXPORT)."
        )

    if not resolved_phase_code:
        inferred_phase, inferred_reason = infer_phase_from_row(row)
        if inferred_phase:
            resolved_phase_code = inferred_phase
            resolution_mode = inferred_reason
            warnings.append(
                "Phase code was blank. Dispatcher auto-routed this row by field pattern."
            )

    if not resolved_phase_code and not errors:
        errors.append(
            "Could not resolve phase. Fill hs_phase_code explicitly or provide enough routed fields."
        )

    if resolved_phase_code in {"p1", "p2"} and not ma_so_dn:
        errors.append("ma_so_dn is required for P1/P2 rows.")

    if resolved_phase_code == "p3" and not any(
        clean_text(row.get(field_name)) for field_name in P3_SIGNAL_FIELDS
    ):
        warnings.append(
            "P3 row has no export-specific settings. Dispatcher will use export defaults."
        )

    return {
        "source_row_number": source_row_number,
        "ma_so_dn": ma_so_dn,
        "input_phase_code": raw_phase_code,
        "resolved_phase_code": resolved_phase_code.upper() if resolved_phase_code else "",
        "resolved_phase_key": resolved_phase_code,
        "resolution_mode": resolution_mode,
        "route_status": "dead_letter" if errors else "routed",
        "warnings": warnings,
        "errors": errors,
    }


def preflight_p2_row(
    row: dict[str, Any],
    *,
    default_governance_status: str,
) -> tuple[list[str], list[str], dict[str, Any]]:
    action_type, selector_meta, selector_errors = resolve_user_action_type(row)
    errors = validate_row(
        row,
        default_governance_status,
        resolved_action_type=action_type,
        selector_meta=selector_meta,
        selector_errors=selector_errors,
    )
    warnings: list[str] = []
    metadata = {
        "resolved_action_type": action_type,
        "resolved_selector_mode": clean_text(selector_meta.get("resolved_mode")),
        "selector_meta": selector_meta,
    }
    return warnings, errors, metadata


def preflight_p3_row(row: dict[str, Any]) -> tuple[list[str], list[str], dict[str, Any]]:
    warnings: list[str] = []
    errors: list[str] = []
    raw_formats = clean_text(row.get("export_formats")) or "xlsx"
    raw_export_mode = clean_text(row.get("export_mode")) or "append"

    try:
        normalized_formats = parse_formats(raw_formats)
    except ValueError as exc:
        errors.append(str(exc))
        normalized_formats = []

    if raw_export_mode.lower() not in ALLOWED_P3_EXPORT_MODES:
        errors.append("Unsupported export_mode. Use append or new.")

    if not clean_text(row.get("export_output_dir")):
        warnings.append(
            "P3 row has no export_output_dir. Dispatcher will use export config default."
        )

    metadata = {
        "normalized_formats": normalized_formats,
        "normalized_export_mode": raw_export_mode.lower(),
    }
    return warnings, errors, metadata


def preflight_row(
    row: dict[str, Any],
    *,
    phase_key: str,
    default_governance_status: str,
) -> tuple[list[str], list[str], dict[str, Any]]:
    if phase_key == "p2":
        return preflight_p2_row(row, default_governance_status=default_governance_status)
    if phase_key == "p3":
        return preflight_p3_row(row)
    return [], [], {}


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv_rows(path: Path, rows: list[dict[str, Any]], headers: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def parse_json_from_stdout(stdout_text: str) -> dict[str, Any]:
    stripped = stdout_text.strip()
    if not stripped:
        return {}
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass
    for start_index in range(len(stripped)):
        if stripped[start_index] != "{":
            continue
        candidate = stripped[start_index:]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    return {}


def summarize_phase_result(phase_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    if phase_key == "p1":
        return {
            "processed": payload.get("processed", 0),
            "found": payload.get("found", 0),
            "not_found": payload.get("not_found", 0),
            "needs_review": payload.get("needs_review", 0),
            "run_dir": payload.get("run_dir", ""),
        }
    if phase_key == "p2":
        summary = payload.get("summary") or {}
        return {
            "processed": summary.get("processed", 0),
            "queued": summary.get("queued", 0),
            "reused_existing": summary.get("reused_existing", 0),
            "company_missing": summary.get("company_missing", 0),
            "validation_failed": summary.get("validation_failed", 0),
            "run_dir": payload.get("run_dir", ""),
        }
    if phase_key == "p3":
        generated = payload.get("generated") or []
        return {
            "requested_formats": payload.get("requested_formats", []),
            "generated_count": len(generated),
            "base_xlsx_retained": payload.get("base_xlsx_retained", False),
            "output_path": ((payload.get("base_xlsx") or {}).get("output_path") or ""),
        }
    return payload


def run_subprocess(
    *,
    command: list[str],
    workdir: Path,
    stdout_path: Path,
    stderr_path: Path,
) -> tuple[int, str, str]:
    result = subprocess.run(
        command,
        cwd=workdir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stdout_path.write_text(result.stdout or "", encoding="utf-8")
    stderr_path.write_text(result.stderr or "", encoding="utf-8")
    return result.returncode, result.stdout or "", result.stderr or ""


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Dispatch one mixed workbook into P1 scrape, P2 submit queue, and P3 export."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Input workbook/csv/jsonl path containing hs_phase_code + shared rows.",
    )
    parser.add_argument(
        "--sheet-name",
        default="",
        help="Optional sheet name when input is Excel. Default uses INPUT_QUEUE fallback order.",
    )
    parser.add_argument(
        "--output-dir",
        default="",
        help="Base output directory for dispatcher runs. Default reads config/output/output_user_config.json runtime_root.",
    )
    parser.add_argument(
        "--python-path",
        default=sys.executable,
        help="Python executable used to call sub-runners.",
    )
    parser.add_argument(
        "--node-path",
        default="node",
        help="Node executable used only for P3 export rows.",
    )
    parser.add_argument(
        "--default-governance-status",
        default="draft",
        help="Fallback governance status for routed P2 rows.",
    )
    parser.add_argument(
        "--p1-max-items",
        type=int,
        default=1000,
        help="Max items passed to portal_bulk_lookup_worker.py for routed P1 rows.",
    )
    parser.add_argument(
        "--p1-delay-seconds",
        type=float,
        default=0.8,
        help="Delay seconds passed to portal_bulk_lookup_worker.py.",
    )
    parser.add_argument(
        "--p1-max-retries",
        type=int,
        default=3,
        help="Max retries passed to portal_bulk_lookup_worker.py.",
    )
    parser.add_argument(
        "--p1-parallel-tabs",
        type=int,
        default=1,
        help="Parallel tabs passed to portal_bulk_lookup_worker.py.",
    )
    parser.add_argument(
        "--p1-skip-sqlite-write",
        action="store_true",
        help="Route P1 rows into scrape-only runtime files without inline SQLite write.",
    )
    parser.add_argument(
        "--p1-sqlite-write-mode",
        choices=["append", "current_state"],
        default="",
        help="Optional SQLite write mode override for P1 routed rows.",
    )
    parser.add_argument(
        "--p3-default-formats",
        default="xlsx",
        help="Fallback export formats for P3 rows when export_formats is blank.",
    )
    parser.add_argument(
        "--p3-default-export-mode",
        choices=["append", "new"],
        default="append",
        help="Fallback export mode for P3 rows when export_mode is blank.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Prepare routed files only, do not execute sub-runners.",
    )
    parser.add_argument(
        "--skip-backup",
        action="store_true",
        help="Skip automatic SQLite backup before routed P1/P2 execution.",
    )
    return parser


def main() -> int:
    configure_stdout()
    args = build_argument_parser().parse_args()
    project_root = Path(__file__).resolve().parent
    input_path = Path(args.input).resolve()
    output_base = (
        (project_root / args.output_dir).resolve()
        if args.output_dir
        else runtime_output_dir("phase_dispatcher")
    )
    run_dir = (output_base / f"{utc_stamp()}_phase_dispatcher").resolve()
    run_dir.mkdir(parents=True, exist_ok=False)
    routed_input_dir = run_dir / "routed_inputs"
    routed_input_dir.mkdir(parents=True, exist_ok=True)

    rows, input_headers = load_dispatch_rows(input_path, sheet_name=args.sheet_name)
    routes: list[dict[str, Any]] = []
    preflight_rows: list[dict[str, Any]] = []
    routed_rows: dict[str, list[dict[str, Any]]] = {phase: [] for phase in PHASE_EXECUTION_ORDER}
    dead_letters: list[dict[str, Any]] = []
    deferred_rows: list[dict[str, Any]] = []

    for row in rows:
        route = classify_row(row)
        route_record = {
            **route,
            "warnings_text": " | ".join(route["warnings"]),
            "errors_text": " | ".join(route["errors"]),
        }
        routes.append(route_record)
        if route["errors"]:
            dead_letters.append({**row, **route_record})
            continue
        if route["resolved_phase_key"] == "p2" and has_control_workbook_column(row, "ready_for_p2"):
            if not p2_row_is_ready(row):
                deferred_record = {
                    **route_record,
                    "route_status": "deferred",
                    "warnings_text": (
                        route_record["warnings_text"] + " | "
                        if route_record["warnings_text"]
                        else ""
                    )
                    + "P2 row deferred until Ready for P2? = yes/pass/checked.",
                }
                routes[-1] = deferred_record
                deferred_rows.append({**row, **deferred_record})
                continue
        preflight_warnings, preflight_errors, preflight_meta = preflight_row(
            row,
            phase_key=route["resolved_phase_key"],
            default_governance_status=clean_text(args.default_governance_status) or "draft",
        )
        preflight_record = {
            "source_row_number": route["source_row_number"],
            "ma_so_dn": route["ma_so_dn"],
            "resolved_phase_code": route["resolved_phase_code"],
            "resolved_phase_key": route["resolved_phase_key"],
            "preflight_status": "failed" if preflight_errors else "passed",
            "warnings_text": " | ".join(preflight_warnings),
            "errors_text": " | ".join(preflight_errors),
            "metadata_json": json.dumps(preflight_meta, ensure_ascii=False),
        }
        preflight_rows.append(preflight_record)
        if preflight_errors:
            dead_letters.append(
                {
                    **row,
                    **route_record,
                    "preflight_status": "failed",
                    "preflight_warnings_text": preflight_record["warnings_text"],
                    "preflight_errors_text": preflight_record["errors_text"],
                    "preflight_metadata_json": preflight_record["metadata_json"],
                }
            )
            continue
        routed_rows[route["resolved_phase_key"]].append(row)

    write_jsonl(run_dir / "dispatch_routes.jsonl", routes)
    write_jsonl(run_dir / "dispatch_preflight.jsonl", preflight_rows)
    if dead_letters:
        dead_letter_headers = list(
            dict.fromkeys((input_headers or []) + list(dead_letters[0].keys()))
        )
        write_csv_rows(run_dir / "dispatch_dead_letters.csv", dead_letters, dead_letter_headers)
    if deferred_rows:
        deferred_headers = list(
            dict.fromkeys((input_headers or []) + list(deferred_rows[0].keys()))
        )
        write_csv_rows(run_dir / "dispatch_deferred.csv", deferred_rows, deferred_headers)

    p1_headers = ["ma_so_dn"]
    p2_headers = input_headers or []
    if any(row.get("ma_so_dn") for row in routed_rows["p1"]):
        write_csv_rows(
            routed_input_dir / "p1_input.csv",
            [{"ma_so_dn": clean_text(row.get("ma_so_dn"))} for row in routed_rows["p1"]],
            p1_headers,
        )
    if routed_rows["p2"]:
        write_csv_rows(routed_input_dir / "p2_input.csv", routed_rows["p2"], p2_headers)

    phase_commands: list[dict[str, Any]] = []
    backup_manifest: dict[str, Any] = {}
    execution_failed = False

    needs_backup = bool(routed_rows["p1"] or routed_rows["p2"])
    if needs_backup and not args.skip_backup and not args.dry_run:
        backup_stdout = run_dir / "backup_stdout.log"
        backup_stderr = run_dir / "backup_stderr.log"
        backup_command = [args.python_path, "backup_sqlite.py", "--purpose", "operations"]
        exit_code, stdout_text, stderr_text = run_subprocess(
            command=backup_command,
            workdir=project_root,
            stdout_path=backup_stdout,
            stderr_path=backup_stderr,
        )
        backup_manifest = parse_json_from_stdout(stdout_text)
        phase_commands.append(
            {
                "phase_key": "backup",
                "phase_label": "SQLite backup before routed write phases",
                "command": backup_command,
                "exit_code": exit_code,
                "stdout_path": str(backup_stdout.resolve()),
                "stderr_path": str(backup_stderr.resolve()),
                "summary": {
                    "backup_db": backup_manifest.get("backup_db", ""),
                    "export_dir": backup_manifest.get("export_dir", ""),
                },
            }
        )
        if exit_code != 0:
            execution_failed = True

    p3_request_summaries: list[dict[str, Any]] = []
    if not execution_failed and not args.dry_run:
        for phase_key in PHASE_EXECUTION_ORDER:
            phase_rows = routed_rows[phase_key]
            if not phase_rows:
                continue

            if phase_key == "p1":
                command = [
                    args.python_path,
                    "portal_bulk_lookup_worker.py",
                    "--input",
                    str((routed_input_dir / "p1_input.csv").resolve()),
                    "--max-items",
                    str(max(1, int(args.p1_max_items))),
                    "--delay-seconds",
                    str(float(args.p1_delay_seconds)),
                    "--max-retries",
                    str(int(args.p1_max_retries)),
                    "--parallel-tabs",
                    str(int(args.p1_parallel_tabs)),
                ]
                if args.p1_skip_sqlite_write:
                    command.append("--skip-sqlite-write")
                if clean_text(args.p1_sqlite_write_mode):
                    command.extend(["--sqlite-write-mode", clean_text(args.p1_sqlite_write_mode)])
                stdout_path = run_dir / "p1_stdout.log"
                stderr_path = run_dir / "p1_stderr.log"
                exit_code, stdout_text, stderr_text = run_subprocess(
                    command=command,
                    workdir=project_root,
                    stdout_path=stdout_path,
                    stderr_path=stderr_path,
                )
                parsed = parse_json_from_stdout(stdout_text)
                phase_commands.append(
                    {
                        "phase_key": phase_key,
                        "phase_label": PHASE_LABELS[phase_key],
                        "command": command,
                        "exit_code": exit_code,
                        "stdout_path": str(stdout_path.resolve()),
                        "stderr_path": str(stderr_path.resolve()),
                        "summary": summarize_phase_result(phase_key, parsed),
                    }
                )
                if exit_code != 0:
                    execution_failed = True
                    break
                continue

            if phase_key == "p2":
                command = [
                    args.python_path,
                    "portal_submit_queue.py",
                    "--input",
                    str((routed_input_dir / "p2_input.csv").resolve()),
                    "--default-governance-status",
                    clean_text(args.default_governance_status) or "draft",
                ]
                stdout_path = run_dir / "p2_stdout.log"
                stderr_path = run_dir / "p2_stderr.log"
                exit_code, stdout_text, stderr_text = run_subprocess(
                    command=command,
                    workdir=project_root,
                    stdout_path=stdout_path,
                    stderr_path=stderr_path,
                )
                parsed = parse_json_from_stdout(stdout_text)
                phase_commands.append(
                    {
                        "phase_key": phase_key,
                        "phase_label": PHASE_LABELS[phase_key],
                        "command": command,
                        "exit_code": exit_code,
                        "stdout_path": str(stdout_path.resolve()),
                        "stderr_path": str(stderr_path.resolve()),
                        "summary": summarize_phase_result(phase_key, parsed),
                    }
                )
                if exit_code != 0:
                    execution_failed = True
                    break
                continue

            if phase_key == "p3":
                for export_index, export_row in enumerate(phase_rows, start=1):
                    export_formats = (
                        clean_text(export_row.get("export_formats"))
                        or clean_text(args.p3_default_formats)
                        or "xlsx"
                    )
                    export_mode = (
                        clean_text(export_row.get("export_mode"))
                        or clean_text(args.p3_default_export_mode)
                        or "append"
                    )
                    export_output_dir = clean_text(export_row.get("export_output_dir"))
                    export_run_ref = clean_text(export_row.get("export_run_ref"))
                    export_output_name = clean_text(export_row.get("export_output_name"))
                    command = [
                        args.python_path,
                        "export_office_bundle.py",
                        "--formats",
                        export_formats,
                        "--node-path",
                        args.node_path,
                        "--python-path",
                        args.python_path,
                        "--export-mode",
                        export_mode,
                    ]
                    if export_output_dir:
                        command.extend(["--output-dir", export_output_dir])
                    if export_run_ref:
                        command.extend(["--run-ref", export_run_ref])
                    if export_output_name:
                        command.extend(["--output-name", export_output_name])

                    stdout_path = run_dir / f"p3_export_{export_index:02d}_stdout.log"
                    stderr_path = run_dir / f"p3_export_{export_index:02d}_stderr.log"
                    exit_code, stdout_text, stderr_text = run_subprocess(
                        command=command,
                        workdir=project_root,
                        stdout_path=stdout_path,
                        stderr_path=stderr_path,
                    )
                    parsed = parse_json_from_stdout(stdout_text)
                    export_summary = summarize_phase_result(phase_key, parsed)
                    export_summary["source_row_number"] = int(
                        export_row.get("_source_row_number") or 0
                    )
                    p3_request_summaries.append(export_summary)
                    phase_commands.append(
                        {
                            "phase_key": phase_key,
                            "phase_label": PHASE_LABELS[phase_key],
                            "command": command,
                            "exit_code": exit_code,
                            "stdout_path": str(stdout_path.resolve()),
                            "stderr_path": str(stderr_path.resolve()),
                            "source_row_number": export_summary["source_row_number"],
                            "summary": export_summary,
                        }
                    )
                    if exit_code != 0:
                        execution_failed = True
                        break
                if execution_failed:
                    break

    write_jsonl(run_dir / "phase_commands.jsonl", phase_commands)

    phase_counts = {phase.upper(): len(routed_rows[phase]) for phase in PHASE_EXECUTION_ORDER}
    summary = {
        "input_file": str(input_path.resolve()),
        "sheet_name": clean_text(args.sheet_name) or "",
        "run_dir": str(run_dir.resolve()),
        "dry_run": bool(args.dry_run),
        "backup_performed": bool(backup_manifest),
        "backup_manifest": backup_manifest,
        "total_rows_loaded": len(rows),
        "routed_phase_counts": phase_counts,
        "dead_letter_count": len(dead_letters),
        "deferred_count": len(deferred_rows),
        "phase_route_status_counts": dict(Counter(route["route_status"] for route in routes)),
        "preflight_status_counts": dict(
            Counter(record["preflight_status"] for record in preflight_rows)
        ),
        "phase_commands_executed": len(phase_commands),
        "p3_request_count": len(routed_rows["p3"]),
        "p3_request_summaries": p3_request_summaries,
        "execution_status": (
            "failed" if execution_failed else ("dry_run" if args.dry_run else "completed")
        ),
    }
    summary_path = run_dir / "summary.json"
    write_json(summary_path, summary)
    write_manifest_files(
        run_dir,
        build_manifest(
            run_dir=run_dir,
            scrape_summary={
                "processed": len(rows),
                "found": sum(phase_counts.values()),
                "not_found": len(dead_letters),
                "needs_review": sum(
                    1
                    for route in routes
                    if route["warnings_text"] and route["route_status"] == "routed"
                ),
                "sqlite_write_mode": "phase_excel_dispatcher",
                "sqlite_storage_mode": clean_text(args.p1_sqlite_write_mode) or "inherit_subrunner",
                "sqlite_written": len(routed_rows["p1"]) + len(routed_rows["p2"]),
                "sqlite_failed": 1 if execution_failed else 0,
                "sqlite_deferred": 0,
            },
            scrape_mode="phase_excel_dispatcher",
            input_file=str(input_path.resolve()),
            sqlite_sync={
                "status": summary["execution_status"],
                "last_synced_at": utc_now_iso(),
                "sqlite_written": len(routed_rows["p1"]) + len(routed_rows["p2"]),
                "sqlite_failed": 1 if execution_failed else 0,
                "sqlite_storage_mode": clean_text(args.p1_sqlite_write_mode) or "inherit_subrunner",
                "latest_summary_json": str(summary_path.resolve()),
            },
        ),
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if execution_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
