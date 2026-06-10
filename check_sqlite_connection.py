"""SQLite local database config checker and optional schema initializer."""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

from config.env_paths import SQLITE_ENV_PATH, load_sqlite_env
from sqlite_store import SQLiteStore


def normalize_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_db_path() -> Path:
    load_sqlite_env()
    raw_path = os.getenv("SQLITE_DB_PATH", "data/business_violation.sqlite").strip()
    return Path(raw_path).expanduser()


def configure_connection(conn: sqlite3.Connection) -> None:
    journal_mode = os.getenv("SQLITE_JOURNAL_MODE", "WAL").strip() or "WAL"
    synchronous = os.getenv("SQLITE_SYNCHRONOUS", "NORMAL").strip() or "NORMAL"
    busy_timeout = os.getenv("SQLITE_BUSY_TIMEOUT_MS", "10000").strip() or "10000"
    foreign_keys = os.getenv("SQLITE_FOREIGN_KEYS", "ON").strip() or "ON"

    conn.execute(f"PRAGMA journal_mode = {journal_mode}")
    conn.execute(f"PRAGMA synchronous = {synchronous}")
    conn.execute(f"PRAGMA busy_timeout = {int(busy_timeout)}")
    conn.execute(f"PRAGMA foreign_keys = {foreign_keys}")


def count_tables(conn: sqlite3.Connection) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchone()
    return int(row[0])


def print_onedrive_hint(db_path: Path) -> None:
    onedrive_mode = normalize_bool(os.getenv("SQLITE_ONEDRIVE_MODE"), default=True)
    normalized = str(db_path.resolve()).lower()
    is_onedrive = "onedrive" in normalized
    print(f"[INFO] SQLITE_ENV={SQLITE_ENV_PATH}")
    print(f"[INFO] SQLITE_DB_PATH={db_path}")
    print(f"[INFO] onedrive_path={is_onedrive} onedrive_mode={onedrive_mode}")
    if is_onedrive:
        print("[RULE] Do not edit the DB in DB Browser while Python is writing.")
        print("[RULE] If OneDrive reports conflicts, move active DB outside OneDrive.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check SQLite local database config.")
    parser.add_argument(
        "--init-schema",
        action="store_true",
        help="Create the SQLite DB file if needed and apply sqlite_schema.sql.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    db_path = load_db_path()
    print_onedrive_hint(db_path)

    if not db_path.exists() and not args.init_schema:
        print("[WAIT] DB file does not exist yet.")
        print("[NEXT] Run: python check_sqlite_connection.py --init-schema")
        return 0

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if args.init_schema:
        with SQLiteStore(db_path=db_path, init_schema=True) as store:
            print("[OK] SQLite schema initialized.")
            print(f"[OK] SQLite connection ready. tables={count_tables(store.conn)}")
        return 0

    with sqlite3.connect(db_path) as conn:
        configure_connection(conn)
        print(f"[OK] SQLite connection ready. tables={count_tables(conn)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
