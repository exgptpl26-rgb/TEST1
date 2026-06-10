from __future__ import annotations

import argparse
import json
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from config.input_settings import master_workbook_path
from config.output_settings import project_root


ROOT_DIR = project_root()
WORKER_LAST_INPUT_FILE = ROOT_DIR / "runtime" / "last_gui_worker_input_path.txt"
PORTAL_RUNTIME_DIR = ROOT_DIR / "runtime" / "portal_bulk_lookup"
EXPORT_DIR = ROOT_DIR / "export_files"
BACKUP_ROOT = ROOT_DIR / "backups" / "user_control_center_snapshots"


def safe_content_token(value: str) -> str:
    text = str(value or "").strip()
    if not text:
        text = "manual-backup"
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    cleaned: list[str] = []
    for char in text:
        if char.isalnum():
            cleaned.append(char.lower())
        elif char in {" ", "-", "_", "."}:
            cleaned.append("-")
    token = "".join(cleaned).strip("-")
    while "--" in token:
        token = token.replace("--", "-")
    return token[:50] or "manual-backup"


def build_snapshot_name(content: str) -> str:
    stamp = datetime.now().strftime("%d.%m.%y")
    clock = datetime.now().strftime("%I.%M.%p")
    return f"{stamp}.{safe_content_token(content)}.{clock}"


def latest_child(folder: Path) -> Path | None:
    if not folder.exists():
        return None
    items = list(folder.iterdir())
    if not items:
        return None
    return max(items, key=lambda item: item.stat().st_mtime)


def read_last_input_path() -> Path | None:
    try:
        if not WORKER_LAST_INPUT_FILE.exists():
            return None
        value = WORKER_LAST_INPUT_FILE.read_text(encoding="utf-8").strip()
        if not value:
            return None
        path = Path(value)
        return path if path.exists() else None
    except Exception:
        return None


def copy_file_if_exists(source: Path | None, target_dir: Path) -> str | None:
    if source is None or not source.exists():
        return None
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    shutil.copy2(source, target)
    return str(target.resolve())


def copy_tree_if_exists(source: Path | None, target_dir: Path) -> str | None:
    if source is None or not source.exists():
        return None
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / source.name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    return str(target.resolve())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a manual control-center backup snapshot.")
    parser.add_argument("--content", default="manual-backup", help="Short content label for the backup folder name.")
    parser.add_argument("--batch-note-file", default="", help="Optional text file describing the current batch.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    snapshot_name = build_snapshot_name(args.content)
    snapshot_dir = BACKUP_ROOT / snapshot_name
    snapshot_dir.mkdir(parents=True, exist_ok=False)

    workbook_copy = copy_file_if_exists(master_workbook_path(), snapshot_dir / "workbook")
    last_input_path = read_last_input_path()
    worker_input_copy = copy_file_if_exists(last_input_path, snapshot_dir / "worker_input")
    latest_runtime = latest_child(PORTAL_RUNTIME_DIR)
    runtime_copy = copy_tree_if_exists(latest_runtime, snapshot_dir / "portal_runtime")
    latest_export = latest_child(EXPORT_DIR)
    export_copy = copy_file_if_exists(latest_export if latest_export and latest_export.is_file() else None, snapshot_dir / "export")

    batch_note_copy = None
    if args.batch_note_file:
        note_path = Path(args.batch_note_file)
        batch_note_copy = copy_file_if_exists(note_path if note_path.exists() else None, snapshot_dir / "batch_note")

    manifest = {
        "snapshot_name": snapshot_name,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "content": args.content,
        "snapshot_dir": str(snapshot_dir.resolve()),
        "workbook_copy": workbook_copy,
        "worker_input_copy": worker_input_copy,
        "portal_runtime_copy": runtime_copy,
        "export_copy": export_copy,
        "batch_note_copy": batch_note_copy,
        "rule": "manual control-center backup for workbook, scrape input, runtime scrape, and export snapshot",
    }
    (snapshot_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
