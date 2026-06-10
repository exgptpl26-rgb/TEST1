"""Create clean SQLite backups and data-only exports."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config.env_paths import load_sqlite_env
from sqlite_store import SQLiteStore


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def load_paths() -> tuple[Path, Path]:
    load_sqlite_env()
    db_path = Path(os.getenv("SQLITE_DB_PATH", "data/business_violation.sqlite").strip())
    backup_dir = Path(os.getenv("SQLITE_BACKUP_DIR", "backups/sqlite").strip())
    return db_path.expanduser(), backup_dir.expanduser()


def list_export_objects(conn: sqlite3.Connection) -> list[dict[str, str]]:
    rows = conn.execute("""
        SELECT name, type
        FROM sqlite_master
        WHERE type IN ('table', 'view')
          AND name NOT LIKE 'sqlite_%'
        ORDER BY type, name
        """).fetchall()
    return [{"name": str(row["name"]), "type": str(row["type"])} for row in rows]


def fetch_rows(conn: sqlite3.Connection, table_name: str) -> list[dict[str, Any]]:
    rows = conn.execute(f'SELECT * FROM "{table_name}"').fetchall()
    return [dict(row) for row in rows]


def table_columns(conn: sqlite3.Connection, table_name: str) -> list[str]:
    rows = conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
    return [str(row["name"]) for row in rows]


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def backup_database(source_db: Path, backup_db: Path) -> None:
    backup_db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source_db) as source:
        with sqlite3.connect(backup_db) as target:
            source.backup(target)


def run_backup(purpose: str) -> dict[str, Any]:
    db_path, backup_root = load_paths()
    if not db_path.exists():
        raise FileNotFoundError(f"SQLite DB does not exist: {db_path}")

    run_dir = backup_root / f"{utc_stamp()}_{purpose}"
    export_dir = run_dir / "exports"
    export_dir.mkdir(parents=True, exist_ok=False)
    backup_db_path = run_dir / db_path.name

    backup_database(db_path, backup_db_path)

    table_manifest: list[dict[str, Any]] = []
    with SQLiteStore(db_path=db_path, init_schema=True) as store:
        for export_object in list_export_objects(store.conn):
            table_name = export_object["name"]
            object_type = export_object["type"]
            rows = fetch_rows(store.conn, table_name)
            columns = table_columns(store.conn, table_name)
            csv_path = export_dir / f"{table_name}.csv"
            jsonl_path = export_dir / f"{table_name}.jsonl"
            write_csv(csv_path, rows, columns)
            write_jsonl(jsonl_path, rows)
            table_manifest.append(
                {
                    "table": table_name,
                    "object_type": object_type,
                    "rows": len(rows),
                    "csv": str(csv_path.resolve()),
                    "jsonl": str(jsonl_path.resolve()),
                    "lineage_level": "branch",
                    "root_ref": "sqlite_backup",
                    "parent_ref": purpose,
                    "lineage_path": f"backup/{purpose}/table/{table_name}",
                }
            )

    manifest = {
        "purpose": purpose,
        "created_at": utc_stamp(),
        "source_db": str(db_path.resolve()),
        "backup_db": str(backup_db_path.resolve()),
        "export_dir": str(export_dir.resolve()),
        "tables": table_manifest,
        "rule": (
            "data-only exports are csv/jsonl; binary files are excluded by default; "
            "SQLite views are exported as sheet-like review tables"
        ),
    }
    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Backup SQLite DB and export clean data files.")
    parser.add_argument(
        "--purpose",
        choices=["backup", "migration", "operations"],
        default="backup",
        help="Backup purpose. Default: backup.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = run_backup(args.purpose)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
