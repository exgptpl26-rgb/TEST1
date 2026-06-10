"""Offline SQLite sync worker for saved portal runtime results.

Flow:
- portal worker can run in scrape-only mode and save runtime `results.jsonl`
- this script replays those saved results into SQLite later
- useful when user wants portal access and SQLite update to be independent
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from runtime_manifest import (
    SQLITE_SYNC_SUMMARY_FILE_NAME,
    append_sync_history,
    build_manifest,
    load_existing_manifest,
    utc_now_iso,
    write_manifest_files,
)
from sqlite_store import SQLiteStore


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def load_results(results_jsonl_path: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for line in results_jsonl_path.read_text(encoding="utf-8").splitlines():
        clean_line = line.strip()
        if not clean_line:
            continue
        payload = json.loads(clean_line)
        if isinstance(payload, dict):
            items.append(payload)
    return items


def sync_results(
    *,
    results_jsonl_path: Path,
    source_ref: str,
    run_ref: str,
    stop_on_error: bool,
    sqlite_write_mode: str | None,
) -> dict[str, Any]:
    items = load_results(results_jsonl_path)
    synced: list[dict[str, Any]] = []
    written = 0
    failed = 0
    resolved_write_mode = SQLiteStore.resolve_write_mode(sqlite_write_mode)

    with SQLiteStore() as sqlite_store:
        for item in items:
            result = dict(item)
            try:
                company_id = sqlite_store.upsert_lookup_result(
                    result,
                    source_ref=source_ref,
                    run_ref=run_ref,
                    write_mode=resolved_write_mode,
                )
                result["sqlite_write_status"] = "success"
                result["sqlite_company_id"] = company_id
                result["sqlite_storage_mode"] = resolved_write_mode
                written += 1
            except Exception as exc:  # noqa: BLE001 - preserve replay summary
                result["sqlite_write_status"] = "failed"
                result["sqlite_write_error"] = str(exc)
                result["sqlite_storage_mode"] = resolved_write_mode
                failed += 1
                if stop_on_error:
                    synced.append(result)
                    raise
            synced.append(result)

    return {
        "mode": "offline_portal_results_to_sqlite_sync",
        "synced_at": utc_now_iso(),
        "results_jsonl": str(results_jsonl_path.resolve()),
        "source_ref": source_ref,
        "run_ref": run_ref,
        "sqlite_storage_mode": resolved_write_mode,
        "total_items": len(items),
        "sqlite_written": written,
        "sqlite_failed": failed,
        "items": synced,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Replay saved portal results.jsonl into SQLite without reopening portal."
    )
    parser.add_argument(
        "--results-jsonl",
        required=True,
        help="Path to runtime results.jsonl produced by portal_bulk_lookup_worker.py.",
    )
    parser.add_argument(
        "--source-ref",
        default="",
        help="Optional source_ref override. Default = results.jsonl absolute path.",
    )
    parser.add_argument(
        "--run-ref",
        default="",
        help="Optional run_ref override. Default = parent runtime directory name.",
    )
    parser.add_argument(
        "--stop-on-error",
        action="store_true",
        help="Stop immediately on first SQLite sync error.",
    )
    parser.add_argument(
        "--sqlite-write-mode",
        choices=["append", "current_state"],
        default=None,
        help=(
            "SQLite storage mode. "
            "append = keep lookup history; current_state = keep only latest lookup snapshot per company."
        ),
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    results_jsonl_path = Path(args.results_jsonl).resolve()
    if not results_jsonl_path.exists():
        raise FileNotFoundError(f"Missing results.jsonl: {results_jsonl_path}")

    source_ref = args.source_ref or str(results_jsonl_path)
    run_ref = args.run_ref or results_jsonl_path.parent.name
    summary = sync_results(
        results_jsonl_path=results_jsonl_path,
        source_ref=source_ref,
        run_ref=run_ref,
        stop_on_error=bool(args.stop_on_error),
        sqlite_write_mode=args.sqlite_write_mode,
    )
    run_dir = results_jsonl_path.parent
    sync_summary_path = run_dir / SQLITE_SYNC_SUMMARY_FILE_NAME
    sync_summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    append_sync_history(run_dir, summary)
    previous_manifest = load_existing_manifest(run_dir)
    scrape_summary = previous_manifest.get("scrape_summary") or {}
    input_file = previous_manifest.get("input_file") or source_ref
    scrape_mode = previous_manifest.get("scrape_mode") or "scrape_only"
    write_manifest_files(
        run_dir,
        build_manifest(
            run_dir=run_dir,
            scrape_summary=scrape_summary,
            scrape_mode=scrape_mode,
            input_file=input_file,
            sqlite_sync={
                "status": (
                    "completed" if summary["sqlite_failed"] == 0 else "completed_with_failures"
                ),
                "last_synced_at": summary["synced_at"],
                "sqlite_written": summary["sqlite_written"],
                "sqlite_failed": summary["sqlite_failed"],
                "sync_mode": "offline_runtime_replay",
                "sqlite_storage_mode": summary["sqlite_storage_mode"],
                "latest_summary_json": str(sync_summary_path.resolve()),
                "source_results_jsonl": str(results_jsonl_path.resolve()),
            },
            previous_manifest=previous_manifest,
        ),
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["sqlite_failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
