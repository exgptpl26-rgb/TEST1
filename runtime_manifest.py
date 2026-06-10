"""Runtime manifest/index helpers for portal scrape and SQLite sync lanes."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MANIFEST_FILE_NAME = "run_manifest.json"
INDEX_FILE_NAME = "RUN_INDEX.md"
SQLITE_SYNC_SUMMARY_FILE_NAME = "sqlite_sync_summary.json"
SQLITE_SYNC_HISTORY_FILE_NAME = "sqlite_sync_history.jsonl"
KNOWN_RUNTIME_FILES = {
    "results.jsonl": "raw_replay_source",
    "results.csv": "tabular_run_overview",
    "sqlite_ready_profiles.csv": "sqlite_ready_profile_export",
    "supabase_ready_profiles.csv": "migration_profile_export",
    "detail_tree_nodes.jsonl": "detail_tree_raw",
    "detail_leaf_nodes.csv": "detail_leaf_export",
    "summary.json": "scrape_summary",
    MANIFEST_FILE_NAME: "runtime_manifest",
    INDEX_FILE_NAME: "human_index",
    SQLITE_SYNC_SUMMARY_FILE_NAME: "latest_sqlite_sync_summary",
    SQLITE_SYNC_HISTORY_FILE_NAME: "sqlite_sync_history",
}


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def read_json_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_existing_manifest(run_dir: Path) -> dict[str, Any]:
    manifest_path = run_dir / MANIFEST_FILE_NAME
    if not manifest_path.exists():
        return {}
    return read_json_file(manifest_path)


def detect_runtime_files(run_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    known_names = sorted(KNOWN_RUNTIME_FILES.keys())
    discovered = {path.name: path for path in run_dir.iterdir() if path.is_file()}
    all_names = sorted(set(known_names) | set(discovered.keys()))
    for file_name in all_names:
        path = run_dir / file_name
        if path.exists() and path.is_file():
            stat = path.stat()
            rows.append(
                {
                    "file_name": file_name,
                    "file_role": KNOWN_RUNTIME_FILES.get(file_name, "runtime_artifact"),
                    "path": str(path.resolve()),
                    "exists": True,
                    "size_bytes": stat.st_size,
                    "updated_at": datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(),
                }
            )
            continue
        rows.append(
            {
                "file_name": file_name,
                "file_role": KNOWN_RUNTIME_FILES.get(file_name, "runtime_artifact"),
                "path": str(path.resolve()),
                "exists": False,
                "size_bytes": 0,
                "updated_at": "",
            }
        )
    return rows


def build_manifest(
    *,
    run_dir: Path,
    scrape_summary: dict[str, Any],
    scrape_mode: str,
    input_file: str,
    sqlite_sync: dict[str, Any] | None = None,
    previous_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    previous = previous_manifest or {}
    sync_payload = sqlite_sync or previous.get("sqlite_sync") or {}
    sync_history_path = run_dir / SQLITE_SYNC_HISTORY_FILE_NAME
    sync_replay_count = 0
    if sync_history_path.exists():
        sync_replay_count = sum(
            1 for line in sync_history_path.read_text(encoding="utf-8").splitlines() if line.strip()
        )

    return {
        "manifest_version": 1,
        "generated_at": utc_now_iso(),
        "run_dir": str(run_dir.resolve()),
        "input_file": input_file,
        "scrape_mode": scrape_mode,
        "scrape_summary": scrape_summary,
        "runtime_files": detect_runtime_files(run_dir),
        "sqlite_sync": {
            **sync_payload,
            "history_jsonl": str(sync_history_path.resolve()),
            "replay_count": sync_replay_count,
        },
    }


def write_manifest_files(run_dir: Path, manifest: dict[str, Any]) -> dict[str, str]:
    manifest_path = run_dir / MANIFEST_FILE_NAME
    index_path = run_dir / INDEX_FILE_NAME
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    index_path.write_text(build_index_markdown(manifest), encoding="utf-8")
    return {
        "run_manifest_json": str(manifest_path.resolve()),
        "run_index_md": str(index_path.resolve()),
    }


def append_sync_history(run_dir: Path, sync_summary: dict[str, Any]) -> str:
    history_path = run_dir / SQLITE_SYNC_HISTORY_FILE_NAME
    with history_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(sync_summary, ensure_ascii=False) + "\n")
    return str(history_path.resolve())


def build_index_markdown(manifest: dict[str, Any]) -> str:
    scrape_summary = manifest.get("scrape_summary") or {}
    sqlite_sync = manifest.get("sqlite_sync") or {}
    lines = [
        "# Run Index",
        "",
        "## Overview",
        "",
        f"- `run_dir`: {manifest.get('run_dir') or ''}",
        f"- `input_file`: {manifest.get('input_file') or ''}",
        f"- `scrape_mode`: {manifest.get('scrape_mode') or ''}",
        f"- `generated_at`: {manifest.get('generated_at') or ''}",
        "",
        "## Scrape Summary",
        "",
        f"- `processed`: {scrape_summary.get('processed', '')}",
        f"- `found`: {scrape_summary.get('found', '')}",
        f"- `not_found`: {scrape_summary.get('not_found', '')}",
        f"- `needs_review`: {scrape_summary.get('needs_review', '')}",
        f"- `sqlite_write_mode`: {scrape_summary.get('sqlite_write_mode', '')}",
        f"- `sqlite_storage_mode`: {scrape_summary.get('sqlite_storage_mode', '')}",
        f"- `sqlite_written`: {scrape_summary.get('sqlite_written', '')}",
        f"- `sqlite_failed`: {scrape_summary.get('sqlite_failed', '')}",
        f"- `sqlite_deferred`: {scrape_summary.get('sqlite_deferred', '')}",
        "",
        "## SQLite Sync",
        "",
        f"- `status`: {sqlite_sync.get('status', '')}",
        f"- `last_synced_at`: {sqlite_sync.get('last_synced_at', '')}",
        f"- `sqlite_written`: {sqlite_sync.get('sqlite_written', '')}",
        f"- `sqlite_failed`: {sqlite_sync.get('sqlite_failed', '')}",
        f"- `sqlite_storage_mode`: {sqlite_sync.get('sqlite_storage_mode', '')}",
        f"- `replay_count`: {sqlite_sync.get('replay_count', '')}",
        f"- `latest_summary_json`: {sqlite_sync.get('latest_summary_json', '')}",
        f"- `history_jsonl`: {sqlite_sync.get('history_jsonl', '')}",
        "",
        "## Runtime Files",
        "",
        "| File | Role | Size | Updated |",
        "|---|---|---:|---|",
    ]
    for row in manifest.get("runtime_files") or []:
        lines.append(
            f"| `{row.get('file_name','')}` | `{row.get('file_role','')}` | "
            f"{row.get('size_bytes','')} | `{row.get('updated_at','')}` |"
        )
    lines.extend(
        [
            "",
            "## Operating Notes",
            "",
            "- `results.jsonl` = raw replay source for SQLite sync.",
            "- `sqlite_ready_profiles.csv` = quick review/export layer.",
            "- `sqlite_sync_summary.json` = latest offline/inline sync result.",
            "- `sqlite_sync_history.jsonl` = full replay/sync trace by time.",
        ]
    )
    return "\n".join(lines) + "\n"
