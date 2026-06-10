"""Phase 2 review/update lane for queued submit actions in SQLite."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from runtime_manifest import build_manifest, utc_now_iso, write_manifest_files
from sqlite_store import (
    SUBMIT_COUNT_REVIEW_STATUSES,
    SUBMIT_DRAFT_STATUSES,
    SUBMIT_GOVERNANCE_STATUSES,
    SQLiteStore,
    clean_text,
    json_text,
)

KNOWN_INPUT_FIELDS = {
    "action_ref",
    "portal_action_id",
    "draft_status",
    "count_review_status",
    "governance_status",
    "governance_note",
    "review_actor",
    "review_note",
}


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def load_input_rows(input_path: Path, limit: int | None) -> list[dict[str, Any]]:
    suffix = input_path.suffix.lower()
    rows: list[dict[str, Any]] = []
    if suffix == ".jsonl":
        for line in input_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rows.append(json.loads(line))
    else:
        with input_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                rows.append(dict(row))
    if limit is None:
        return rows
    return rows[: max(1, int(limit))]


def parse_optional_int(raw_value: Any) -> int | None:
    text = clean_text(raw_value)
    if not text:
        return None
    return int(text)


def validate_row(row: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    action_ref = clean_text(row.get("action_ref"))
    portal_action_id = clean_text(row.get("portal_action_id"))
    draft_status = clean_text(row.get("draft_status")).lower()
    count_review_status = clean_text(row.get("count_review_status")).lower()
    governance_status = clean_text(row.get("governance_status")).lower()
    review_actor = clean_text(row.get("review_actor"))
    governance_note = clean_text(row.get("governance_note"))
    review_note = clean_text(row.get("review_note"))

    if not action_ref and not portal_action_id:
        errors.append("Need action_ref or portal_action_id.")
    if portal_action_id:
        try:
            int(portal_action_id)
        except ValueError:
            errors.append("portal_action_id must be an integer when provided.")
    if (
        not draft_status
        and not count_review_status
        and not governance_status
        and not governance_note
        and not review_note
    ):
        errors.append(
            "Need at least one update field: draft_status, count_review_status, "
            "governance_status, governance_note, or review_note."
        )
    if draft_status and draft_status not in SUBMIT_DRAFT_STATUSES:
        errors.append(
            "Unsupported draft_status. Use one of: "
            + ", ".join(sorted(SUBMIT_DRAFT_STATUSES))
            + "."
        )
    if count_review_status and count_review_status not in SUBMIT_COUNT_REVIEW_STATUSES:
        errors.append(
            "Unsupported count_review_status. Use one of: "
            + ", ".join(sorted(SUBMIT_COUNT_REVIEW_STATUSES))
            + "."
        )
    if governance_status and governance_status not in SUBMIT_GOVERNANCE_STATUSES:
        errors.append(
            "Unsupported governance_status. Use one of: "
            + ", ".join(sorted(SUBMIT_GOVERNANCE_STATUSES))
            + "."
        )
    if governance_status in {"approved", "auto_approved", "rejected"} and not review_actor:
        errors.append(
            "review_actor is required when governance_status is approved/auto_approved/rejected."
        )
    return errors


def register_dead_letter(
    store: SQLiteStore,
    *,
    row_number: int,
    action_ref: str,
    portal_action_id: str,
    reason: str,
    payload: dict[str, Any],
    last_error: str,
) -> None:
    resolved_root_ref = clean_text(action_ref) or (
        f"PORTAL_ACTION_{portal_action_id}" if portal_action_id else "PHASE_2_REVIEW"
    )
    lineage_path = f"phase_2/review_update/dead_letter/input_row_{row_number:04d}"
    store.conn.execute(
        """
        INSERT INTO dead_letters (
            source_table,
            source_id,
            reason,
            payload_json,
            last_error,
            retryable,
            root_ref,
            parent_ref,
            lineage_path
        )
        VALUES ('submit_review_input', ?, ?, ?, ?, 1, ?, ?, ?)
        """,
        (
            row_number,
            reason,
            json_text(payload),
            clean_text(last_error),
            resolved_root_ref,
            str(row_number),
            lineage_path,
        ),
    )


def write_results_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "row_number",
        "action_ref_input",
        "portal_action_id_input",
        "ma_so_dn",
        "action_type",
        "review_mode",
        "review_step_code",
        "review_step_name",
        "queue_review_work_ref_code",
        "queue_review_work_ref_short",
        "queue_approval_work_ref_code",
        "queue_approval_work_ref_short",
        "action_draft_work_ref_code",
        "action_draft_work_ref_short",
        "draft_status",
        "count_review_status",
        "governance_status",
        "submit_ready_flag",
        "result_status",
        "action_ref",
        "action_ref_short",
        "action_id",
        "review_actor",
        "error",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})


def build_summary(results: list[dict[str, Any]], *, input_path: Path) -> dict[str, Any]:
    summary = {
        "processed": len(results),
        "updated": 0,
        "validation_failed": 0,
        "action_missing": 0,
        "sqlite_failed": 0,
        "input_file": str(input_path.resolve()),
    }
    for row in results:
        result_status = clean_text(row.get("result_status"))
        if result_status in summary:
            summary[result_status] += 1
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update review/approval fields for queued submit actions."
    )
    parser.add_argument("--input", required=True, help="CSV or JSONL input file.")
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Optional max rows to update. 0 = all rows.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    input_path = Path(args.input).expanduser()
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    rows = load_input_rows(input_path, None if int(args.limit) == 0 else int(args.limit))
    run_dir = (
        Path("runtime")
        / "portal_submit_review_update"
        / f"{utc_stamp()}_portal_submit_review_update"
    )
    run_dir.mkdir(parents=True, exist_ok=False)
    results_jsonl_path = run_dir / "results.jsonl"
    results_csv_path = run_dir / "results.csv"

    results: list[dict[str, Any]] = []
    with SQLiteStore() as store:
        for row_number, row in enumerate(rows, start=1):
            action_ref_input = clean_text(row.get("action_ref"))
            portal_action_id_input = clean_text(row.get("portal_action_id"))
            errors = validate_row(row)
            if errors:
                result = {
                    "row_number": row_number,
                    "action_ref_input": action_ref_input,
                    "portal_action_id_input": portal_action_id_input,
                    "ma_so_dn": "",
                    "action_type": "",
                    "review_mode": "",
                    "review_step_code": "",
                    "review_step_name": "",
                    "queue_review_work_ref_code": "",
                    "queue_review_work_ref_short": "",
                    "queue_approval_work_ref_code": "",
                    "queue_approval_work_ref_short": "",
                    "action_draft_work_ref_code": "",
                    "action_draft_work_ref_short": "",
                    "draft_status": clean_text(row.get("draft_status")).lower(),
                    "count_review_status": clean_text(row.get("count_review_status")).lower(),
                    "governance_status": clean_text(row.get("governance_status")).lower(),
                    "submit_ready_flag": False,
                    "result_status": "validation_failed",
                    "action_ref": "",
                    "action_ref_short": "",
                    "action_id": "",
                    "review_actor": clean_text(row.get("review_actor")),
                    "error": " | ".join(errors),
                }
                with store.conn:
                    register_dead_letter(
                        store,
                        row_number=row_number,
                        action_ref=action_ref_input,
                        portal_action_id=portal_action_id_input,
                        reason="submit_review_validation_failed",
                        payload={"input_row": row},
                        last_error=result["error"],
                    )
                results.append(result)
                with results_jsonl_path.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(result, ensure_ascii=False) + "\n")
                continue

            try:
                updated = store.update_submit_action_review(
                    action_ref=action_ref_input,
                    portal_action_id=parse_optional_int(portal_action_id_input),
                    draft_status=clean_text(row.get("draft_status")) or None,
                    count_review_status=clean_text(row.get("count_review_status")) or None,
                    governance_status=clean_text(row.get("governance_status")) or None,
                    governance_note=clean_text(row.get("governance_note")),
                    review_actor=clean_text(row.get("review_actor")),
                    review_note=clean_text(row.get("review_note")),
                    source_ref=str(input_path.resolve()),
                )
                result = {
                    "row_number": row_number,
                    "action_ref_input": action_ref_input,
                    "portal_action_id_input": portal_action_id_input,
                    "ma_so_dn": updated.get("ma_so_dn", ""),
                    "action_type": updated.get("action_type", ""),
                    "review_mode": updated.get("review_mode", ""),
                    "review_step_code": updated.get("review_step_code", ""),
                    "review_step_name": updated.get("review_step_name", ""),
                    "queue_review_work_ref_code": updated.get("queue_review_work_ref_code", ""),
                    "queue_review_work_ref_short": updated.get("queue_review_work_ref_short", ""),
                    "queue_approval_work_ref_code": updated.get("queue_approval_work_ref_code", ""),
                    "queue_approval_work_ref_short": updated.get(
                        "queue_approval_work_ref_short", ""
                    ),
                    "action_draft_work_ref_code": updated.get("action_draft_work_ref_code", ""),
                    "action_draft_work_ref_short": updated.get("action_draft_work_ref_short", ""),
                    "draft_status": updated.get("draft_status", ""),
                    "count_review_status": updated.get("count_review_status", ""),
                    "governance_status": updated.get("governance_status", ""),
                    "submit_ready_flag": updated.get("submit_ready_flag", False),
                    "result_status": "updated",
                    "action_ref": updated.get("action_ref", ""),
                    "action_ref_short": updated.get("action_ref_short", ""),
                    "action_id": updated.get("action_id", ""),
                    "review_actor": updated.get("review_actor", ""),
                    "error": "",
                }
                results.append(result)
            except LookupError as exc:
                result = {
                    "row_number": row_number,
                    "action_ref_input": action_ref_input,
                    "portal_action_id_input": portal_action_id_input,
                    "ma_so_dn": "",
                    "action_type": "",
                    "review_mode": "",
                    "review_step_code": "",
                    "review_step_name": "",
                    "queue_review_work_ref_code": "",
                    "queue_review_work_ref_short": "",
                    "queue_approval_work_ref_code": "",
                    "queue_approval_work_ref_short": "",
                    "action_draft_work_ref_code": "",
                    "action_draft_work_ref_short": "",
                    "draft_status": clean_text(row.get("draft_status")).lower(),
                    "count_review_status": clean_text(row.get("count_review_status")).lower(),
                    "governance_status": clean_text(row.get("governance_status")).lower(),
                    "submit_ready_flag": False,
                    "result_status": "action_missing",
                    "action_ref": "",
                    "action_ref_short": "",
                    "action_id": "",
                    "review_actor": clean_text(row.get("review_actor")),
                    "error": str(exc),
                }
                with store.conn:
                    register_dead_letter(
                        store,
                        row_number=row_number,
                        action_ref=action_ref_input,
                        portal_action_id=portal_action_id_input,
                        reason="submit_review_action_missing",
                        payload={"input_row": row},
                        last_error=result["error"],
                    )
                results.append(result)
            except Exception as exc:
                result = {
                    "row_number": row_number,
                    "action_ref_input": action_ref_input,
                    "portal_action_id_input": portal_action_id_input,
                    "ma_so_dn": "",
                    "action_type": "",
                    "review_mode": "",
                    "review_step_code": "",
                    "review_step_name": "",
                    "queue_review_work_ref_code": "",
                    "queue_review_work_ref_short": "",
                    "queue_approval_work_ref_code": "",
                    "queue_approval_work_ref_short": "",
                    "action_draft_work_ref_code": "",
                    "action_draft_work_ref_short": "",
                    "draft_status": clean_text(row.get("draft_status")).lower(),
                    "count_review_status": clean_text(row.get("count_review_status")).lower(),
                    "governance_status": clean_text(row.get("governance_status")).lower(),
                    "submit_ready_flag": False,
                    "result_status": "sqlite_failed",
                    "action_ref": "",
                    "action_ref_short": "",
                    "action_id": "",
                    "review_actor": clean_text(row.get("review_actor")),
                    "error": str(exc),
                }
                with store.conn:
                    register_dead_letter(
                        store,
                        row_number=row_number,
                        action_ref=action_ref_input,
                        portal_action_id=portal_action_id_input,
                        reason="submit_review_sqlite_failed",
                        payload={"input_row": row},
                        last_error=result["error"],
                    )
                results.append(result)

            with results_jsonl_path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(results[-1], ensure_ascii=False) + "\n")

    write_results_csv(results_csv_path, results)
    summary = build_summary(results, input_path=input_path)
    summary_path = run_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    write_manifest_files(
        run_dir,
        build_manifest(
            run_dir=run_dir,
            scrape_summary={
                **summary,
                "found": summary["updated"],
                "not_found": summary["action_missing"],
                "needs_review": summary["validation_failed"] + summary["sqlite_failed"],
                "sqlite_write_mode": "phase_2_submit_review_update",
                "sqlite_storage_mode": "append",
                "sqlite_written": summary["updated"],
                "sqlite_failed": summary["sqlite_failed"],
                "sqlite_deferred": 0,
            },
            scrape_mode="phase_2_submit_review_update",
            input_file=str(input_path.resolve()),
            sqlite_sync={
                "status": (
                    "completed" if summary["sqlite_failed"] == 0 else "completed_with_failures"
                ),
                "last_synced_at": utc_now_iso(),
                "sqlite_written": summary["updated"],
                "sqlite_failed": summary["sqlite_failed"],
                "sqlite_storage_mode": "append",
                "latest_summary_json": str(summary_path.resolve()),
            },
        ),
    )
    print(
        json.dumps(
            {"run_dir": str(run_dir.resolve()), "summary": summary},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
