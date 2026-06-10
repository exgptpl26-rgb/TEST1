"""Phase intake flow orchestrator (Step1 -> Step5) for SQLite-first operations.

Flow model:
1) Step 1 - Intake:
   - User only needs ma_so_dn (+ optional classification code from any source file).
2) Step 2 - Auto scrape + route:
   - Script runs portal scrape (P1) and reads current caseboard from SQLite.
   - Routes each enterprise into add/del/info or mixed-review.
3) Step 3 - Draft prepare:
   - Builds Phase 2 draft-prep rows (not live submit) for review.
4) Step 4 - Human review gate:
   - User reviews/edit draft files before queue/submit online.
5) Step 5 - Trace + checkpoint + SQLite write:
   - Runtime artifacts + SQLite workflow checkpoints are recorded.

Safety contract:
- trace log
- checkpoint
- fallback
- backup
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import unicodedata
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from config.env_paths import load_sqlite_env
from runtime_manifest import build_manifest, utc_now_iso, write_manifest_files
from sqlite_store import SQLiteStore, clean_text
from workflow_runner import parse_input_workflow

SUPPORTED_INPUT_EXTENSIONS = {".txt", ".log", ".csv", ".tsv", ".xlsx", ".xls", ".md", ".markdown", ".jsonl"}
DEFAULT_PHASE_CODE = "P2"
DEFAULT_GOVERNANCE_STATUS = "draft"
DEFAULT_DRAFT_STATUS = "draft"
DEFAULT_TEXT_REVIEW_TOKEN = "unchecked"
DEFAULT_COUNT_REVIEW_STATUS = "pending"

FLOW_CODE_ALIASES = {
    "": "auto",
    "auto": "auto",
    "mixed": "mixed",
    "mix": "mixed",
    "hon_hop": "mixed",
    "honhop": "mixed",
    "info": "info",
    "information": "info",
    "fetch": "info",
    "scrape": "info",
    "p1": "info",
    "lay_thong_tin": "info",
    "add": "add",
    "insert": "add",
    "them": "add",
    "+": "add",
    "del": "del",
    "delete": "del",
    "remove": "del",
    "xoa": "del",
    "go_bo": "del",
    "-": "del",
}

BUSINESS_CODE_ALIASES = {
    "": "auto",
    "auto": "auto",
    "all": "all",
    "*": "all",
    "wr": "wr",
    "warning": "wr",
    "canh_bao": "wr",
    "cb": "wr",
    "vio": "vio",
    "violation": "vio",
    "vi_pham": "vio",
    "vp": "vio",
    "revo": "revo",
    "revocation": "revo",
    "thu_hoi": "revo",
    "th": "revo",
}

ACTION_CODE_TO_META = {
    "ADD_WR": {"flow": "add", "business": "wr", "action_type": "add_alert"},
    "DEL_WR": {"flow": "del", "business": "wr", "action_type": "remove_alert"},
    "ADD_VIO": {"flow": "add", "business": "vio", "action_type": "add_violation_notice"},
    "DEL_VIO": {
        "flow": "del",
        "business": "vio",
        "action_type": "remove_violation_notice",
    },
    "ADD_REVO": {
        "flow": "add",
        "business": "revo",
        "action_type": "add_revocation_decision",
    },
    "DEL_REVO": {
        "flow": "del",
        "business": "revo",
        "action_type": "remove_revocation_decision",
    },
    "ADD_SRC": {"flow": "add", "business": "src", "action_type": "add_alert_source"},
    "DEL_SRC": {"flow": "del", "business": "src", "action_type": "remove_alert_source"},
    "STAT_LOCK": {"flow": "status", "business": "lock", "action_type": "lock_business"},
    "STAT_UNLOCK": {
        "flow": "status",
        "business": "unlock",
        "action_type": "unlock_business",
    },
}
ACTION_TYPE_TO_ACTION_CODE = {
    value["action_type"]: key for key, value in ACTION_CODE_TO_META.items()
}

FLOW_FIELD_CANDIDATES = (
    "intake_flow_code",
    "flow_code",
    "flow",
    "requested_flow",
    "nghiep_vu",
    "hs_lane_code",
)
BUSINESS_FIELD_CANDIDATES = (
    "intake_business_code",
    "business_code",
    "business",
    "issue_scope",
    "hs_business_code",
)
ACTION_FIELD_CANDIDATES = (
    "intake_action_code",
    "action_code",
    "hs_action_code",
    "user_action_code",
    "action_type",
)
MIXED_DECISION_FIELD_CANDIDATES = (
    "mixed_decision_code",
    "decision_code",
    "selected_action_code",
)
SOURCE_REF_FIELD_CANDIDATES = ("source_ref", "source_row_ref", "source_link", "nguon")
NOTE_FIELD_CANDIDATES = ("note", "ghi_chu", "route_note")
EVIDENCE_FIELD_CANDIDATES = ("evidence_files", "tai_lieu_dinh_kem")

OUTPUT_DRAFT_COLUMNS = [
    "ma_so_dn",
    "hs_phase_code",
    "hs_lane_code",
    "hs_business_code",
    "hs_action_code",
    "action_type",
    "source_row_ref",
    "tieu_de",
    "mo_ta",
    "warning_case_option_value",
    "warning_start_date",
    "warning_end_date",
    "warning_alert_date",
    "warning_reason_removal",
    "warning_source_violation",
    "warning_decision_violation",
    "warning_received_violation",
    "ma_vi_pham",
    "muc_do",
    "payload_note",
    "evidence_files",
    "evidence_files_by_row",
    "evidence_upload_mode",
    "text_input_review_confirmed",
    "text_input_review_note",
    "text_input_review_ref",
    "text_input_review_actor",
    "text_input_review_method",
    "governance_status",
    "governance_note",
    "draft_status",
    "count_review_status",
    "reviewed_warning_count_current",
    "reviewed_violation_count_current",
    "reviewed_revocation_count_current",
    "expected_warning_count_after",
    "expected_violation_count_after",
    "expected_revocation_count_after",
    "target_table_code",
    "target_row_code",
    "target_portal_event_id",
    "target_title_match",
    "intake_route_group",
    "intake_decision_source",
    "intake_decision_reason",
]


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def normalize_code(value: Any) -> str:
    text = clean_text(value).lower()
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    for old, new in {
        " ": "_",
        "-": "_",
        "/": "_",
        "\\": "_",
        "|": "_",
        ".": "_",
        ",": "_",
        ":": "_",
        ";": "_",
        "__": "_",
    }.items():
        text = text.replace(old, new)
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv_rows(path: Path, rows: list[dict[str, Any]], headers: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def append_trace(trace_path: Path, step: str, status: str, message: str) -> None:
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).isoformat()
    with trace_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{timestamp}\t{step}\t{status}\t{message}\n")


def parse_json_from_stdout(stdout_text: str) -> dict[str, Any]:
    stripped = clean_text(stdout_text)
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


def first_present_text(row: dict[str, Any], *field_names: str) -> str:
    for field_name in field_names:
        value = clean_text(row.get(field_name))
        if value:
            return value
    return ""


def load_input_rows(input_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    suffix = input_path.suffix.lower()
    if suffix == ".jsonl":
        rows: list[dict[str, Any]] = []
        for index, line in enumerate(input_path.read_text(encoding="utf-8").splitlines(), start=1):
            if not clean_text(line):
                continue
            payload = json.loads(line)
            if not isinstance(payload, dict):
                continue
            row = {normalize_code(key): clean_text(value) for key, value in payload.items()}
            row["_row_number"] = str(index)
            rows.append(row)
        metadata = {
            "source_type": "jsonl",
            "source_ref": str(input_path.resolve()),
            "job_name": input_path.stem,
        }
        return rows, metadata

    parsed = parse_input_workflow(input_path)
    rows = []
    for index, source_row in enumerate(parsed.rows, start=1):
        row = {normalize_code(key): clean_text(value) for key, value in source_row.items()}
        row["_row_number"] = clean_text(source_row.get("_row_number")) or str(index)
        rows.append(row)
    return rows, parsed.metadata


def resolve_requested_action_code(row: dict[str, Any]) -> str:
    token = normalize_code(first_present_text(row, *ACTION_FIELD_CANDIDATES)).upper()
    if not token:
        return ""
    if token in ACTION_CODE_TO_META:
        return token
    return ACTION_TYPE_TO_ACTION_CODE.get(
        clean_text(first_present_text(row, *ACTION_FIELD_CANDIDATES)).lower(), ""
    )


def resolve_requested_flow(row: dict[str, Any], requested_action_code: str) -> str:
    if requested_action_code:
        return clean_text(ACTION_CODE_TO_META[requested_action_code]["flow"]) or "auto"
    token = normalize_code(first_present_text(row, *FLOW_FIELD_CANDIDATES))
    return FLOW_CODE_ALIASES.get(token, "auto")


def resolve_requested_business(row: dict[str, Any], requested_action_code: str) -> str:
    if requested_action_code:
        return clean_text(ACTION_CODE_TO_META[requested_action_code]["business"]) or "auto"
    token = normalize_code(first_present_text(row, *BUSINESS_FIELD_CANDIDATES))
    return BUSINESS_CODE_ALIASES.get(token, "auto")


def resolve_mixed_decision_code(row: dict[str, Any]) -> str:
    token = normalize_code(first_present_text(row, *MIXED_DECISION_FIELD_CANDIDATES)).upper()
    return token if token in ACTION_CODE_TO_META else ""


def load_mixed_decisions(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    if not path.exists():
        return {}
    rows, _ = load_input_rows(path)
    mapping: dict[str, str] = {}
    for row in rows:
        ma_so_dn = clean_text(row.get("ma_so_dn"))
        if not ma_so_dn:
            continue
        selected = resolve_mixed_decision_code(row)
        if selected:
            mapping[ma_so_dn] = selected
    return mapping


def build_action_codes_from_flow(
    *,
    flow_code: str,
    business_code: str,
    current_warning_count: int,
    current_violation_count: int,
    current_revocation_count: int,
) -> list[str]:
    if flow_code not in {"add", "del"}:
        return []
    map_key = "ADD" if flow_code == "add" else "DEL"
    if business_code == "all":
        return [f"{map_key}_WR", f"{map_key}_VIO", f"{map_key}_REVO"]
    if business_code in {"wr", "vio", "revo"}:
        return [f"{map_key}_{business_code.upper()}"]
    if flow_code == "del":
        if current_revocation_count > 0:
            return ["DEL_REVO"]
        if current_violation_count > 0:
            return ["DEL_VIO"]
        if current_warning_count > 0:
            return ["DEL_WR"]
        return ["DEL_WR"]
    return ["ADD_WR"]


def suggest_mixed_action_codes(
    *,
    current_warning_count: int,
    current_violation_count: int,
    current_revocation_count: int,
) -> list[str]:
    suggestions: list[str] = []
    if current_revocation_count > 0:
        suggestions.append("DEL_REVO")
    if current_violation_count > 0:
        suggestions.append("DEL_VIO")
    if current_warning_count > 0:
        suggestions.append("DEL_WR")
    suggestions.extend(["ADD_WR", "ADD_VIO", "ADD_REVO"])
    seen: set[str] = set()
    deduped: list[str] = []
    for item in suggestions:
        if item in seen:
            continue
        seen.add(item)
        deduped.append(item)
    return deduped


def compute_expected_counts(
    action_code: str,
    *,
    current_warning_count: int,
    current_violation_count: int,
    current_revocation_count: int,
) -> tuple[int, int, int]:
    warning_after = current_warning_count
    violation_after = current_violation_count
    revocation_after = current_revocation_count
    if action_code == "ADD_WR":
        warning_after += 1
    elif action_code == "DEL_WR":
        warning_after = max(0, warning_after - 1)
    elif action_code == "ADD_VIO":
        violation_after += 1
    elif action_code == "DEL_VIO":
        violation_after = max(0, violation_after - 1)
    elif action_code == "ADD_REVO":
        revocation_after += 1
    elif action_code == "DEL_REVO":
        revocation_after = max(0, revocation_after - 1)
    return warning_after, violation_after, revocation_after


def fetch_caseboard_map(store: SQLiteStore, msdns: list[str]) -> dict[str, dict[str, Any]]:
    clean_codes = [clean_text(code) for code in msdns if clean_text(code)]
    if not clean_codes:
        return {}
    placeholders = ",".join("?" for _ in clean_codes)
    query = f"""
    SELECT
        company_id,
        bhs_code,
        ma_so_dn,
        ten_dn,
        trang_thai_doanh_nghiep,
        trang_thai_hau_kiem,
        trang_thai_khoa,
        current_warning_count,
        current_violation_count,
        current_revocation_count,
        current_standardization_count,
        monitor_priority_code,
        behavior_complexity_code,
        primary_policy_lane_code,
        pending_review_action_count,
        queued_action_count
    FROM v_enterprise_caseboard
    WHERE ma_so_dn IN ({placeholders})
    """
    rows = [dict(row) for row in store.conn.execute(query, tuple(clean_codes)).fetchall()]
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        result[clean_text(row.get("ma_so_dn"))] = row
    return result


def insert_checkpoint(
    store: SQLiteStore,
    *,
    company_id: int | None,
    root_ref: str,
    checkpoint_name: str,
    phase_code: str,
    status: str,
    state_payload: dict[str, Any],
    fallback_payload: dict[str, Any],
    parent_ref: str,
    lineage_path: str,
) -> None:
    store.conn.execute(
        """
        INSERT INTO workflow_checkpoints (
            checkpoint_name,
            phase_code,
            status,
            company_id,
            portal_action_id,
            state_json,
            fallback_json,
            root_ref,
            parent_ref,
            lineage_path
        )
        VALUES (?, ?, ?, ?, NULL, ?, ?, ?, ?, ?)
        """,
        (
            checkpoint_name,
            phase_code,
            status,
            company_id,
            json.dumps(state_payload, ensure_ascii=False),
            json.dumps(fallback_payload, ensure_ascii=False),
            root_ref,
            parent_ref,
            lineage_path,
        ),
    )


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Step1->Step5 intake flow: user input MSDN, auto scrape, auto route add/del/info/mixed, "
            "draft prepare + trace/checkpoint + SQLite."
        )
    )
    parser.add_argument("--input", required=True, help="Input file (.csv/.xlsx/.md/.jsonl).")
    parser.add_argument(
        "--mixed-decision-input",
        default="",
        help=(
            "Optional decision file for mixed rows. Columns: ma_so_dn, selected_action_code "
            "(ADD_WR/DEL_VIO/...)."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="runtime/phase_intake_flow",
        help="Base output directory for intake flow runs.",
    )
    parser.add_argument(
        "--python-path",
        default=sys.executable,
        help="Python executable path for sub-runner calls.",
    )
    parser.add_argument(
        "--default-flow-if-blank",
        choices=["auto", "mixed", "info", "add", "del"],
        default="auto",
        help="Fallback flow code when user leaves classification blank.",
    )
    parser.add_argument(
        "--skip-scrape",
        action="store_true",
        help="Skip portal scrape step and classify based on current SQLite snapshot only.",
    )
    parser.add_argument(
        "--skip-backup",
        action="store_true",
        help="Skip backup_sqlite.py before scrape/classification run.",
    )
    parser.add_argument("--p1-max-items", type=int, default=1000)
    parser.add_argument("--p1-delay-seconds", type=float, default=0.8)
    parser.add_argument("--p1-max-retries", type=int, default=3)
    parser.add_argument("--p1-parallel-tabs", type=int, default=1)
    parser.add_argument(
        "--p1-sqlite-write-mode",
        choices=["append", "current_state"],
        default="append",
    )
    return parser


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


def main() -> int:
    configure_stdout()
    args = build_argument_parser().parse_args()
    project_root = Path(__file__).resolve().parent
    input_path = Path(args.input).resolve()
    if input_path.suffix.lower() not in SUPPORTED_INPUT_EXTENSIONS:
        raise ValueError(
            "Unsupported input extension. Use one of: "
            + ", ".join(sorted(SUPPORTED_INPUT_EXTENSIONS))
        )

    run_dir = (project_root / args.output_dir / f"{utc_stamp()}_phase_intake_flow").resolve()
    run_dir.mkdir(parents=True, exist_ok=False)
    trace_path = run_dir / "trace.log"
    append_trace(trace_path, "intake_boot", "success", f"run_dir={run_dir}")

    rows, source_metadata = load_input_rows(input_path)
    append_trace(trace_path, "step1_load_input", "success", f"rows={len(rows)}")

    mixed_decision_map = load_mixed_decisions(
        Path(args.mixed_decision_input).resolve() if clean_text(args.mixed_decision_input) else None
    )
    if mixed_decision_map:
        append_trace(
            trace_path,
            "step1_load_mixed_decisions",
            "success",
            f"decision_rows={len(mixed_decision_map)}",
        )

    step1_rows: list[dict[str, Any]] = []
    unique_msdn_seen: set[str] = set()
    duplicate_rows: list[dict[str, Any]] = []
    for row in rows:
        ma_so_dn = clean_text(row.get("ma_so_dn"))
        if not ma_so_dn:
            duplicate_rows.append(
                {
                    "_row_number": row.get("_row_number"),
                    "reason": "missing_ma_so_dn",
                    "raw_json": json.dumps(row, ensure_ascii=False),
                }
            )
            continue
        requested_action_code = resolve_requested_action_code(row)
        requested_flow = resolve_requested_flow(row, requested_action_code)
        if requested_flow == "auto" and clean_text(args.default_flow_if_blank) != "auto":
            requested_flow = clean_text(args.default_flow_if_blank)
        requested_business = resolve_requested_business(row, requested_action_code)
        mixed_selected_action = resolve_mixed_decision_code(row) or mixed_decision_map.get(
            ma_so_dn, ""
        )
        source_ref = first_present_text(row, *SOURCE_REF_FIELD_CANDIDATES) or clean_text(
            source_metadata.get("source_ref")
        )
        note = first_present_text(row, *NOTE_FIELD_CANDIDATES)
        evidence_files = first_present_text(row, *EVIDENCE_FIELD_CANDIDATES)
        row_key = f"{ma_so_dn}|{requested_flow}|{requested_business}|{requested_action_code}|{mixed_selected_action}"
        is_duplicate = ma_so_dn in unique_msdn_seen
        if not is_duplicate:
            unique_msdn_seen.add(ma_so_dn)
        normalized = {
            "_row_number": clean_text(row.get("_row_number")),
            "ma_so_dn": ma_so_dn,
            "requested_flow_code": requested_flow,
            "requested_business_code": requested_business,
            "requested_action_code": requested_action_code,
            "mixed_selected_action_code": mixed_selected_action,
            "source_ref": source_ref,
            "note": note,
            "evidence_files": evidence_files,
            "is_duplicate_ma_so_dn": is_duplicate,
            "dedupe_key": row_key,
            "raw_json": json.dumps(row, ensure_ascii=False),
        }
        step1_rows.append(normalized)
        if is_duplicate:
            duplicate_rows.append(
                {
                    "_row_number": clean_text(row.get("_row_number")),
                    "ma_so_dn": ma_so_dn,
                    "reason": "duplicate_ma_so_dn",
                    "raw_json": json.dumps(row, ensure_ascii=False),
                }
            )

    write_csv_rows(
        run_dir / "step1_intake_normalized.csv",
        step1_rows,
        [
            "_row_number",
            "ma_so_dn",
            "requested_flow_code",
            "requested_business_code",
            "requested_action_code",
            "mixed_selected_action_code",
            "source_ref",
            "note",
            "evidence_files",
            "is_duplicate_ma_so_dn",
            "dedupe_key",
            "raw_json",
        ],
    )
    if duplicate_rows:
        write_csv_rows(
            run_dir / "step1_dead_letters.csv",
            duplicate_rows,
            list(duplicate_rows[0].keys()),
        )

    unique_rows = [row for row in step1_rows if not row["is_duplicate_ma_so_dn"]]
    unique_msdns = [
        clean_text(row.get("ma_so_dn")) for row in unique_rows if clean_text(row.get("ma_so_dn"))
    ]
    lookup_rows = [{"ma_so_dn": msdn} for msdn in unique_msdns]
    write_csv_rows(run_dir / "step2_lookup_input.csv", lookup_rows, ["ma_so_dn"])

    backup_manifest: dict[str, Any] = {}
    scrape_summary: dict[str, Any] = {}
    execution_failed = False

    if not args.skip_backup:
        backup_stdout = run_dir / "backup_stdout.log"
        backup_stderr = run_dir / "backup_stderr.log"
        backup_command = [args.python_path, "backup_sqlite.py", "--purpose", "operations"]
        backup_code, backup_out, _ = run_subprocess(
            command=backup_command,
            workdir=project_root,
            stdout_path=backup_stdout,
            stderr_path=backup_stderr,
        )
        backup_manifest = parse_json_from_stdout(backup_out)
        append_trace(
            trace_path,
            "step2_backup_sqlite",
            "success" if backup_code == 0 else "failed",
            f"exit_code={backup_code}",
        )
        if backup_code != 0:
            execution_failed = True

    if not execution_failed and not args.skip_scrape:
        scrape_stdout = run_dir / "step2_scrape_stdout.log"
        scrape_stderr = run_dir / "step2_scrape_stderr.log"
        scrape_command = [
            args.python_path,
            "portal_bulk_lookup_worker.py",
            "--input",
            str((run_dir / "step2_lookup_input.csv").resolve()),
            "--max-items",
            str(max(1, int(args.p1_max_items))),
            "--delay-seconds",
            str(float(args.p1_delay_seconds)),
            "--max-retries",
            str(max(1, int(args.p1_max_retries))),
            "--parallel-tabs",
            str(max(1, int(args.p1_parallel_tabs))),
            "--sqlite-write-mode",
            clean_text(args.p1_sqlite_write_mode) or "append",
        ]
        scrape_code, scrape_out, _ = run_subprocess(
            command=scrape_command,
            workdir=project_root,
            stdout_path=scrape_stdout,
            stderr_path=scrape_stderr,
        )
        scrape_summary = parse_json_from_stdout(scrape_out)
        append_trace(
            trace_path,
            "step2_portal_scrape",
            "success" if scrape_code == 0 else "failed",
            f"exit_code={scrape_code} | input={len(unique_msdns)}",
        )
        if scrape_code != 0:
            execution_failed = True

    load_sqlite_env()
    with SQLiteStore(init_schema=True) as store:
        caseboard_map = fetch_caseboard_map(store, unique_msdns)
        enriched_rows: list[dict[str, Any]] = []
        mixed_pending_rows: list[dict[str, Any]] = []
        mixed_template_rows: list[dict[str, Any]] = []
        draft_rows: list[dict[str, Any]] = []
        company_missing_rows: list[dict[str, Any]] = []

        run_parent_ref = f"phase_intake_flow::{run_dir.name}"

        for intake_row in unique_rows:
            ma_so_dn = clean_text(intake_row.get("ma_so_dn"))
            caseboard = caseboard_map.get(ma_so_dn, {})
            company_id = int(caseboard.get("company_id") or 0) if caseboard else 0
            root_ref = clean_text(caseboard.get("bhs_code")) or f"BHS_{ma_so_dn}"
            current_warning_count = int(caseboard.get("current_warning_count") or 0)
            current_violation_count = int(caseboard.get("current_violation_count") or 0)
            current_revocation_count = int(caseboard.get("current_revocation_count") or 0)
            total_issue_count = (
                current_warning_count + current_violation_count + current_revocation_count
            )
            requested_flow_code = clean_text(intake_row.get("requested_flow_code")) or "auto"
            requested_business_code = (
                clean_text(intake_row.get("requested_business_code")) or "auto"
            )
            requested_action_code = clean_text(intake_row.get("requested_action_code"))
            mixed_selected_action_code = clean_text(intake_row.get("mixed_selected_action_code"))
            source_ref = clean_text(intake_row.get("source_ref"))
            note = clean_text(intake_row.get("note"))
            evidence_files = clean_text(intake_row.get("evidence_files"))

            decision_source = "user_explicit"
            final_route_group = "MIXED_REVIEW"
            final_flow_code = "mixed"
            decision_reason = ""
            candidate_action_codes: list[str] = []
            needs_user_mixed_decision = False

            if requested_action_code in ACTION_CODE_TO_META:
                meta = ACTION_CODE_TO_META[requested_action_code]
                final_flow_code = clean_text(meta["flow"])
                final_route_group = (
                    "ADD_PREP"
                    if final_flow_code == "add"
                    else ("DEL_PREP" if final_flow_code == "del" else "INFO_ONLY")
                )
                candidate_action_codes = [requested_action_code]
                decision_reason = "user selected explicit action code"
            elif requested_flow_code == "info":
                final_flow_code = "info"
                final_route_group = "INFO_ONLY"
                decision_reason = "user selected info-only flow"
            elif requested_flow_code in {"add", "del"}:
                final_flow_code = requested_flow_code
                final_route_group = "ADD_PREP" if requested_flow_code == "add" else "DEL_PREP"
                candidate_action_codes = build_action_codes_from_flow(
                    flow_code=requested_flow_code,
                    business_code=requested_business_code,
                    current_warning_count=current_warning_count,
                    current_violation_count=current_violation_count,
                    current_revocation_count=current_revocation_count,
                )
                decision_reason = (
                    "user selected flow code with business scope"
                    if requested_business_code != "auto"
                    else "user selected flow code without business scope"
                )
            else:
                decision_source = "auto_routing"
                if total_issue_count == 0:
                    final_flow_code = "add"
                    final_route_group = "ADD_PREP"
                    candidate_action_codes = build_action_codes_from_flow(
                        flow_code="add",
                        business_code=(
                            requested_business_code if requested_business_code != "auto" else "wr"
                        ),
                        current_warning_count=current_warning_count,
                        current_violation_count=current_violation_count,
                        current_revocation_count=current_revocation_count,
                    )
                    decision_reason = "auto routed to ADD because current warning/violation/revocation counts are all zero"
                else:
                    final_flow_code = "mixed"
                    final_route_group = "MIXED_REVIEW"
                    candidate_action_codes = suggest_mixed_action_codes(
                        current_warning_count=current_warning_count,
                        current_violation_count=current_violation_count,
                        current_revocation_count=current_revocation_count,
                    )
                    decision_reason = (
                        "auto routed to MIXED_REVIEW because current issue counts are non-zero"
                    )
                    needs_user_mixed_decision = True

            if (
                final_route_group == "MIXED_REVIEW"
                and mixed_selected_action_code in ACTION_CODE_TO_META
            ):
                final_route_group = (
                    "ADD_PREP"
                    if ACTION_CODE_TO_META[mixed_selected_action_code]["flow"] == "add"
                    else "DEL_PREP"
                )
                final_flow_code = clean_text(
                    ACTION_CODE_TO_META[mixed_selected_action_code]["flow"]
                )
                candidate_action_codes = [mixed_selected_action_code]
                needs_user_mixed_decision = False
                decision_source = "mixed_manual_decision_code"
                decision_reason = "mixed route was resolved by selected_action_code from intake/mixed decision file"

            enriched_row = {
                "_row_number": clean_text(intake_row.get("_row_number")),
                "ma_so_dn": ma_so_dn,
                "source_ref": source_ref,
                "requested_flow_code": requested_flow_code,
                "requested_business_code": requested_business_code,
                "requested_action_code": requested_action_code,
                "mixed_selected_action_code": mixed_selected_action_code,
                "final_flow_code": final_flow_code,
                "final_route_group": final_route_group,
                "decision_source": decision_source,
                "decision_reason": decision_reason,
                "candidate_action_codes": " | ".join(candidate_action_codes),
                "needs_user_mixed_decision": needs_user_mixed_decision,
                "company_found_in_sqlite": bool(caseboard),
                "company_id": company_id,
                "bhs_code": root_ref,
                "ten_dn": clean_text(caseboard.get("ten_dn")),
                "trang_thai_doanh_nghiep": clean_text(caseboard.get("trang_thai_doanh_nghiep")),
                "trang_thai_hau_kiem": clean_text(caseboard.get("trang_thai_hau_kiem")),
                "trang_thai_khoa": clean_text(caseboard.get("trang_thai_khoa")),
                "current_warning_count": current_warning_count,
                "current_violation_count": current_violation_count,
                "current_revocation_count": current_revocation_count,
                "monitor_priority_code": clean_text(caseboard.get("monitor_priority_code")),
                "behavior_complexity_code": clean_text(caseboard.get("behavior_complexity_code")),
                "primary_policy_lane_code": clean_text(caseboard.get("primary_policy_lane_code")),
                "pending_review_action_count": int(
                    caseboard.get("pending_review_action_count") or 0
                ),
                "queued_action_count": int(caseboard.get("queued_action_count") or 0),
                "note": note,
                "evidence_files": evidence_files,
            }
            enriched_rows.append(enriched_row)

            status_for_checkpoint = (
                "needs_review"
                if needs_user_mixed_decision
                else ("success" if caseboard else "warning")
            )
            fallback_payload = (
                {
                    "fallback_reason": "mixed_decision_required",
                    "suggested_action_codes": candidate_action_codes,
                    "instruction": "fill selected_action_code in step2_mixed_decision_template.csv",
                }
                if needs_user_mixed_decision
                else {}
            )
            if not caseboard:
                company_missing_rows.append(
                    {
                        "ma_so_dn": ma_so_dn,
                        "reason": "not_found_in_sqlite_after_scrape",
                        "decision_reason": decision_reason,
                    }
                )

            insert_checkpoint(
                store,
                company_id=company_id if company_id > 0 else None,
                root_ref=root_ref,
                checkpoint_name="intake_step2_route_resolved",
                phase_code="phase_intake_flow",
                status=status_for_checkpoint,
                state_payload=enriched_row,
                fallback_payload=fallback_payload,
                parent_ref=run_parent_ref,
                lineage_path=(
                    f"bia_ho_so/{root_ref}/phase_intake_flow/{run_dir.name}"
                    "/checkpoint/intake_step2_route_resolved"
                ),
            )

            if needs_user_mixed_decision:
                mixed_pending_rows.append(enriched_row)
                mixed_template_rows.append(
                    {
                        "ma_so_dn": ma_so_dn,
                        "selected_action_code": "",
                        "decision_note": (
                            "Nhap ADD_WR/ADD_VIO/ADD_REVO/DEL_WR/DEL_VIO/DEL_REVO roi rerun script "
                            "voi --mixed-decision-input."
                        ),
                        "suggested_action_codes": " | ".join(candidate_action_codes),
                        "reason": decision_reason,
                    }
                )
                continue

            if final_route_group not in {"ADD_PREP", "DEL_PREP"}:
                continue

            for action_code in candidate_action_codes:
                if action_code not in ACTION_CODE_TO_META:
                    continue
                action_meta = ACTION_CODE_TO_META[action_code]
                action_type = clean_text(action_meta["action_type"])
                warning_after, violation_after, revocation_after = compute_expected_counts(
                    action_code,
                    current_warning_count=current_warning_count,
                    current_violation_count=current_violation_count,
                    current_revocation_count=current_revocation_count,
                )
                is_del = action_code.startswith("DEL_")
                target_table_code = ""
                if action_code.endswith("_WR"):
                    target_table_code = "warning_list"
                elif action_code.endswith("_VIO"):
                    target_table_code = "violation_notice_list"
                elif action_code.endswith("_REVO"):
                    target_table_code = "revocation_decision_list"

                row_source_ref = (
                    f"{source_ref}#row={clean_text(intake_row.get('_row_number'))}"
                    if source_ref
                    else f"intake_row_{clean_text(intake_row.get('_row_number'))}"
                )

                draft_row = {
                    "ma_so_dn": ma_so_dn,
                    "hs_phase_code": DEFAULT_PHASE_CODE,
                    "hs_lane_code": "ADD" if action_code.startswith("ADD_") else "DEL",
                    "hs_business_code": clean_text(action_meta["business"]).upper(),
                    "hs_action_code": action_code,
                    "action_type": action_type,
                    "source_row_ref": row_source_ref,
                    "tieu_de": f"DRAFT {action_code} - {ma_so_dn}",
                    "mo_ta": (
                        "Auto-generated draft from intake flow. User must review and complete required fields."
                    ),
                    "warning_case_option_value": "",
                    "warning_start_date": "",
                    "warning_end_date": "",
                    "warning_alert_date": "",
                    "warning_reason_removal": "",
                    "warning_source_violation": "",
                    "warning_decision_violation": "",
                    "warning_received_violation": "",
                    "ma_vi_pham": "",
                    "muc_do": "",
                    "payload_note": (
                        f"{decision_reason}. route_group={final_route_group}; "
                        f"decision_source={decision_source}; monitor={clean_text(caseboard.get('monitor_priority_code'))}"
                    ),
                    "evidence_files": evidence_files,
                    "evidence_files_by_row": "",
                    "evidence_upload_mode": "upload_initial" if evidence_files else "",
                    "text_input_review_confirmed": DEFAULT_TEXT_REVIEW_TOKEN,
                    "text_input_review_note": "",
                    "text_input_review_ref": "",
                    "text_input_review_actor": "",
                    "text_input_review_method": "",
                    "governance_status": DEFAULT_GOVERNANCE_STATUS,
                    "governance_note": "Draft generated by phase_intake_flow; review before queue submit.",
                    "draft_status": DEFAULT_DRAFT_STATUS,
                    "count_review_status": DEFAULT_COUNT_REVIEW_STATUS,
                    "reviewed_warning_count_current": current_warning_count,
                    "reviewed_violation_count_current": current_violation_count,
                    "reviewed_revocation_count_current": current_revocation_count,
                    "expected_warning_count_after": warning_after,
                    "expected_violation_count_after": violation_after,
                    "expected_revocation_count_after": revocation_after,
                    "target_table_code": target_table_code if is_del else "",
                    "target_row_code": "",
                    "target_portal_event_id": "",
                    "target_title_match": "",
                    "intake_route_group": final_route_group,
                    "intake_decision_source": decision_source,
                    "intake_decision_reason": decision_reason,
                }
                if action_code == "ADD_WR":
                    draft_row["mo_ta"] = (
                        "Auto-generated ADD_WR draft. Required before queue: "
                        "warning_case_option_value + required option fields + review gate."
                    )
                if is_del:
                    draft_row["mo_ta"] = (
                        "Auto-generated DEL draft. Required before queue: target locator "
                        "(target_row_code/target_portal_event_id/target_title_match)."
                    )
                draft_rows.append(draft_row)

                insert_checkpoint(
                    store,
                    company_id=company_id if company_id > 0 else None,
                    root_ref=root_ref,
                    checkpoint_name="intake_step3_draft_prepared",
                    phase_code="phase_intake_flow",
                    status="success",
                    state_payload={
                        "ma_so_dn": ma_so_dn,
                        "hs_action_code": action_code,
                        "final_route_group": final_route_group,
                    },
                    fallback_payload={},
                    parent_ref=run_parent_ref,
                    lineage_path=(
                        f"bia_ho_so/{root_ref}/phase_intake_flow/{run_dir.name}"
                        "/checkpoint/intake_step3_draft_prepared"
                    ),
                )

        store.conn.commit()

    write_csv_rows(
        run_dir / "step2_caseboard_enriched.csv",
        enriched_rows,
        (
            list(enriched_rows[0].keys())
            if enriched_rows
            else [
                "_row_number",
                "ma_so_dn",
                "source_ref",
                "requested_flow_code",
                "requested_business_code",
                "requested_action_code",
                "mixed_selected_action_code",
                "final_flow_code",
                "final_route_group",
                "decision_source",
                "decision_reason",
                "candidate_action_codes",
                "needs_user_mixed_decision",
                "company_found_in_sqlite",
                "company_id",
                "bhs_code",
                "ten_dn",
                "trang_thai_doanh_nghiep",
                "trang_thai_hau_kiem",
                "trang_thai_khoa",
                "current_warning_count",
                "current_violation_count",
                "current_revocation_count",
                "monitor_priority_code",
                "behavior_complexity_code",
                "primary_policy_lane_code",
                "pending_review_action_count",
                "queued_action_count",
                "note",
                "evidence_files",
            ]
        ),
    )
    if mixed_pending_rows:
        write_csv_rows(
            run_dir / "step2_mixed_pending.csv",
            mixed_pending_rows,
            list(mixed_pending_rows[0].keys()),
        )
        write_csv_rows(
            run_dir / "step2_mixed_decision_template.csv",
            mixed_template_rows,
            list(mixed_template_rows[0].keys()),
        )
    if company_missing_rows:
        write_csv_rows(
            run_dir / "step2_company_missing.csv",
            company_missing_rows,
            list(company_missing_rows[0].keys()),
        )
    write_csv_rows(run_dir / "step3_draft_prepare_p2.csv", draft_rows, OUTPUT_DRAFT_COLUMNS)
    write_csv_rows(
        run_dir / "step3_dispatcher_input.csv",
        [
            {
                "ma_so_dn": row.get("ma_so_dn", ""),
                "hs_phase_code": "P2",
                **{
                    key: row.get(key, "")
                    for key in OUTPUT_DRAFT_COLUMNS
                    if key not in {"ma_so_dn", "hs_phase_code"}
                },
            }
            for row in draft_rows
        ],
        [
            "ma_so_dn",
            "hs_phase_code",
            *[key for key in OUTPUT_DRAFT_COLUMNS if key not in {"ma_so_dn", "hs_phase_code"}],
        ],
    )

    phase_route_counts = dict(
        Counter(clean_text(row.get("final_route_group")) for row in enriched_rows)
    )
    summary = {
        "run_dir": str(run_dir.resolve()),
        "input_file": str(input_path.resolve()),
        "source_metadata": source_metadata,
        "rows_loaded": len(rows),
        "rows_normalized": len(step1_rows),
        "rows_unique_msdn": len(unique_rows),
        "rows_duplicates_or_missing": len(duplicate_rows),
        "backup_performed": not args.skip_backup,
        "backup_manifest": backup_manifest,
        "scrape_skipped": bool(args.skip_scrape),
        "scrape_summary": scrape_summary,
        "phase_route_counts": phase_route_counts,
        "mixed_pending_count": len(mixed_pending_rows),
        "draft_prepare_count": len(draft_rows),
        "company_missing_count": len(company_missing_rows),
        "execution_status": "failed" if execution_failed else "completed",
    }
    write_json(run_dir / "summary.json", summary)
    write_manifest_files(
        run_dir,
        build_manifest(
            run_dir=run_dir,
            scrape_summary={
                "processed": len(unique_rows),
                "found": len(unique_rows) - len(company_missing_rows),
                "not_found": len(company_missing_rows),
                "needs_review": len(mixed_pending_rows),
                "sqlite_write_mode": "phase_intake_flow",
                "sqlite_storage_mode": clean_text(args.p1_sqlite_write_mode) or "append",
                "sqlite_written": len(draft_rows),
                "sqlite_failed": 1 if execution_failed else 0,
                "sqlite_deferred": len(mixed_pending_rows),
            },
            scrape_mode="phase_intake_flow",
            input_file=str(input_path.resolve()),
            sqlite_sync={
                "status": summary["execution_status"],
                "last_synced_at": utc_now_iso(),
                "sqlite_written": len(draft_rows),
                "sqlite_failed": 1 if execution_failed else 0,
                "sqlite_storage_mode": clean_text(args.p1_sqlite_write_mode) or "append",
                "latest_summary_json": str((run_dir / "summary.json").resolve()),
            },
        ),
    )

    append_trace(
        trace_path,
        "phase_intake_flow_completed",
        "failed" if execution_failed else "success",
        (
            f"routes={phase_route_counts} | mixed_pending={len(mixed_pending_rows)} | "
            f"draft_prepare={len(draft_rows)}"
        ),
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if execution_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
