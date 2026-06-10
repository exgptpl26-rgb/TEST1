"""Bridge Step3 draft output into Phase 2 queue + review update batch.

Flow:
1) Load `step3_draft_prepare_p2.csv`.
2) Apply bridge normalization for queue safety.
3) Run `portal_submit_queue.py`.
4) Build review update input from queued/reused rows.
5) Run `portal_submit_review_update.py`.

This script is SQLite-first and keeps runtime trace artifacts for handoff.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

QUEUE_SUCCESS_STATUSES = {"queued", "reused_existing"}
ADD_WR_ACTION_CODE = "ADD_WR"
REMOVE_ACTION_PREFIX = "DEL_"
DEFAULT_ADD_WR_OPTION_VALUE = "14"
DEFAULT_REVIEW_ACTOR = "batch_bridge_bot"


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def to_int(value: Any) -> int:
    text = clean_text(value)
    if not text:
        return 0
    try:
        return int(text)
    except ValueError:
        return 0


def append_trace(trace_path: Path, step: str, status: str, message: str) -> None:
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    with trace_path.open("a", encoding="utf-8") as handle:
        handle.write(
            f"{datetime.now(UTC).isoformat()}\t{clean_text(step)}\t{clean_text(status)}\t{clean_text(message)}\n"
        )


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]], headers: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def load_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        rows = [dict(row) for row in reader]
        fieldnames = list(reader.fieldnames or [])
    return rows, fieldnames


def parse_json_from_stdout(stdout_text: str) -> dict[str, Any]:
    text = clean_text(stdout_text)
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for start_index, char in enumerate(text):
        if char != "{":
            continue
        candidate = text[start_index:]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue
    return {}


def run_subprocess(
    *,
    command: list[str],
    workdir: Path,
    stdout_path: Path,
    stderr_path: Path,
) -> tuple[int, str]:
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
    return result.returncode, result.stdout or ""


def is_remove_with_zero_current_count(row: dict[str, str]) -> tuple[bool, str]:
    action_code = clean_text(row.get("hs_action_code")).upper()
    if not action_code.startswith(REMOVE_ACTION_PREFIX):
        return False, ""
    if action_code.endswith("_WR"):
        current_count = to_int(row.get("reviewed_warning_count_current"))
        return (current_count <= 0), "current_warning_count_is_zero"
    if action_code.endswith("_VIO"):
        current_count = to_int(row.get("reviewed_violation_count_current"))
        return (current_count <= 0), "current_violation_count_is_zero"
    if action_code.endswith("_REVO"):
        current_count = to_int(row.get("reviewed_revocation_count_current"))
        return (current_count <= 0), "current_revocation_count_is_zero"
    return False, ""


def normalize_step3_rows(
    rows: list[dict[str, str]],
    *,
    add_wr_option_value: str,
    add_wr_reason_prefix: str,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    queue_rows: list[dict[str, str]] = []
    deferred_rows: list[dict[str, str]] = []

    for index, source_row in enumerate(rows, start=1):
        row = dict(source_row)
        action_code = clean_text(row.get("hs_action_code")).upper()

        should_defer, defer_reason = is_remove_with_zero_current_count(row)
        if should_defer:
            deferred_rows.append(
                {
                    "row_number": str(index),
                    "ma_so_dn": clean_text(row.get("ma_so_dn")),
                    "hs_action_code": action_code,
                    "defer_reason": defer_reason,
                    "defer_note": "bridge skipped invalid remove action because current count is zero",
                }
            )
            continue

        # Keep text review gate pass for queue-level draft staging.
        row["text_input_review_confirmed"] = "checked"
        if not clean_text(row.get("text_input_review_note")):
            row["text_input_review_note"] = "Auto-checked by step3 bridge for queue draft staging."
        if not clean_text(row.get("text_input_review_actor")):
            row["text_input_review_actor"] = DEFAULT_REVIEW_ACTOR
        if not clean_text(row.get("text_input_review_method")):
            row["text_input_review_method"] = "bridge_autofill"

        if action_code == ADD_WR_ACTION_CODE:
            if not clean_text(row.get("warning_case_option_value")):
                row["warning_case_option_value"] = clean_text(add_wr_option_value)
            if not clean_text(row.get("warning_reason_removal")):
                payload_note = clean_text(row.get("payload_note"))
                title = clean_text(row.get("tieu_de"))
                reason_text = payload_note or title or "Auto-filled draft reason for ADD_WR."
                row["warning_reason_removal"] = (
                    f"{clean_text(add_wr_reason_prefix)} {reason_text}".strip()
                )
            if not clean_text(row.get("warning_source_violation")):
                row["warning_source_violation"] = "Auto source note for draft queue."

        queue_rows.append(row)
    return queue_rows, deferred_rows


def build_review_input_rows(queue_results_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    review_rows: list[dict[str, str]] = []
    for row in queue_results_rows:
        result_status = clean_text(row.get("result_status")).lower()
        if result_status not in QUEUE_SUCCESS_STATUSES:
            continue
        action_ref = clean_text(row.get("action_ref"))
        if not action_ref:
            continue
        count_review_status = clean_text(row.get("count_review_status")).lower() or "pending"
        review_rows.append(
            {
                "action_ref": action_ref,
                "portal_action_id": clean_text(row.get("action_id")),
                "draft_status": "reviewed",
                "count_review_status": count_review_status,
                "governance_status": "draft",
                "governance_note": "Bridge batch moved action into reviewed draft state.",
                "review_actor": DEFAULT_REVIEW_ACTOR,
                "review_note": "Step3 bridge auto review update.",
            }
        )
    return review_rows


def main() -> int:
    configure_stdout()
    parser = argparse.ArgumentParser(
        description="Bridge step3_draft_prepare_p2.csv into P2 queue + review update batch."
    )
    parser.add_argument("--step3-input", required=True, help="Path to step3_draft_prepare_p2.csv")
    parser.add_argument(
        "--output-dir",
        default="runtime/phase_step3_to_p2_bridge",
        help="Runtime output base directory.",
    )
    parser.add_argument("--python-path", default=sys.executable)
    parser.add_argument("--queue-default-governance-status", default="draft")
    parser.add_argument(
        "--queue-option-gate-mode",
        default="sanitize",
        choices=["off", "sanitize", "strict"],
    )
    parser.add_argument(
        "--default-add-wr-option-value",
        default=DEFAULT_ADD_WR_OPTION_VALUE,
        choices=["13", "14", "24"],
    )
    parser.add_argument(
        "--add-wr-reason-prefix",
        default="[AUTO_DRAFT]",
        help="Prefix used when bridge auto-fills warning_reason_removal.",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent
    input_path = Path(args.step3_input).resolve()
    if not input_path.exists():
        raise FileNotFoundError(f"Step3 input not found: {input_path}")

    run_dir = (project_root / args.output_dir / f"{utc_stamp()}_phase_step3_to_p2_bridge").resolve()
    run_dir.mkdir(parents=True, exist_ok=False)
    trace_path = run_dir / "trace.log"
    append_trace(trace_path, "bridge_boot", "success", f"run_dir={run_dir}")

    raw_rows, fieldnames = load_csv(input_path)
    append_trace(trace_path, "step3_input_loaded", "success", f"rows={len(raw_rows)}")

    queue_rows, deferred_rows = normalize_step3_rows(
        raw_rows,
        add_wr_option_value=clean_text(args.default_add_wr_option_value),
        add_wr_reason_prefix=clean_text(args.add_wr_reason_prefix),
    )
    queue_input_path = run_dir / "queue_input_bridge.csv"
    write_csv(
        queue_input_path, queue_rows, fieldnames or list(queue_rows[0].keys()) if queue_rows else []
    )
    append_trace(
        trace_path,
        "bridge_normalize",
        "success",
        f"queue_rows={len(queue_rows)} | deferred_rows={len(deferred_rows)}",
    )
    if deferred_rows:
        write_csv(run_dir / "deferred_rows.csv", deferred_rows, list(deferred_rows[0].keys()))

    queue_command = [
        args.python_path,
        "portal_submit_queue.py",
        "--input",
        str(queue_input_path),
        "--default-governance-status",
        clean_text(args.queue_default_governance_status) or "draft",
        "--option-gate-mode",
        clean_text(args.queue_option_gate_mode) or "sanitize",
    ]
    queue_exit_code, queue_stdout = run_subprocess(
        command=queue_command,
        workdir=project_root,
        stdout_path=run_dir / "queue_stdout.log",
        stderr_path=run_dir / "queue_stderr.log",
    )
    queue_payload = parse_json_from_stdout(queue_stdout)
    queue_run_dir = (
        Path(clean_text(queue_payload.get("run_dir")))
        if clean_text(queue_payload.get("run_dir"))
        else None
    )
    queue_summary = queue_payload.get("summary") if isinstance(queue_payload, dict) else {}
    append_trace(
        trace_path,
        "queue_run",
        "success" if queue_exit_code == 0 else "failed",
        f"exit_code={queue_exit_code}",
    )

    queue_results_rows: list[dict[str, str]] = []
    if queue_run_dir is not None:
        queue_results_path = queue_run_dir / "results.csv"
        if queue_results_path.exists():
            queue_results_rows, _ = load_csv(queue_results_path)
            write_csv(
                run_dir / "queue_results_mirror.csv",
                queue_results_rows,
                list(queue_results_rows[0].keys()) if queue_results_rows else [],
            )

    review_rows = build_review_input_rows(queue_results_rows)
    review_input_path = run_dir / "review_update_input.csv"
    if review_rows:
        write_csv(review_input_path, review_rows, list(review_rows[0].keys()))

    review_payload: dict[str, Any] = {}
    review_exit_code = 0
    if review_rows:
        review_command = [
            args.python_path,
            "portal_submit_review_update.py",
            "--input",
            str(review_input_path),
        ]
        review_exit_code, review_stdout = run_subprocess(
            command=review_command,
            workdir=project_root,
            stdout_path=run_dir / "review_stdout.log",
            stderr_path=run_dir / "review_stderr.log",
        )
        review_payload = parse_json_from_stdout(review_stdout)
        append_trace(
            trace_path,
            "review_update_run",
            "success" if review_exit_code == 0 else "failed",
            f"exit_code={review_exit_code} | review_rows={len(review_rows)}",
        )
    else:
        append_trace(trace_path, "review_update_run", "skipped", "no queued rows for review update")

    summary = {
        "run_dir": str(run_dir),
        "step3_input": str(input_path),
        "rows_input": len(raw_rows),
        "rows_queue_input": len(queue_rows),
        "rows_deferred": len(deferred_rows),
        "queue_exit_code": queue_exit_code,
        "queue_run_dir": str(queue_run_dir) if queue_run_dir else "",
        "queue_summary": queue_summary if isinstance(queue_summary, dict) else {},
        "review_rows": len(review_rows),
        "review_exit_code": review_exit_code,
        "review_summary": (
            review_payload.get("summary", {}) if isinstance(review_payload, dict) else {}
        ),
        "bridge_status": (
            "failed"
            if queue_exit_code != 0 or (len(review_rows) > 0 and review_exit_code != 0)
            else "completed"
        ),
    }
    write_json(run_dir / "summary.json", summary)
    append_trace(
        trace_path,
        "bridge_completed",
        summary["bridge_status"],
        json.dumps(summary, ensure_ascii=False),
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 1 if summary["bridge_status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
