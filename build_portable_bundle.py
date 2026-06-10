"""Create a secrets-safe portable package for another Windows machine.

Portable package goals:
- run SQLite-first on another machine
- never bundle real secret env files
- include current source code and optional SQLite DB snapshot
- include a fresh backup/export set for safety and migration
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORTABLE_BASE = ROOT / "backups" / "portable"
CONFIG_DIR = ROOT / "config"
LAUNCHER_VERSION_ENV = CONFIG_DIR / "launcher_version.env"


def read_launcher_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for line in LAUNCHER_VERSION_ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


LAUNCHER_ENV = read_launcher_env()

INCLUDE_PATHS = [
    "BUILD_PORTABLE_BUNDLE.bat",
    f"data/INPUT_USER/{LAUNCHER_ENV['CONTROL_CENTER_BAT']}",
    f"data/INPUT_USER/{LAUNCHER_ENV['CLASSIC_MENU_BAT']}",
    "README.md",
    "HANDOFF.md",
    "PROJECT_SINGLE_SOURCE_OF_TRUTH.md",
    "PROJECT_RULE_CHANGELOG.md",
    "PROJECT_ARCHITECTURE_MINDMAP.md",
    "PORTAL_FORM_CODEBOOK.md",
    "headroom_context_bridge.py",
    "backup_sqlite.py",
    "check_sqlite_connection.py",
    "cleanup_portal_sessions.py",
    "export_enterprise_only_data.py",
    "export_enterprise_only_workbook.mjs",
    "export_enterprise_only_workbook_fallback.py",
    "export_office_bundle.py",
    "export_output_dir_helper.py",
    "import_msdn_to_master_workbook.py",
    "monitor_dashboard.py",
    "open_portal_browser.py",
    "phase_excel_dispatcher.py",
    "phase_intake_flow.py",
    "portal_artifact_naming.py",
    "portal_bulk_lookup_worker.py",
    "portal_config.py",
    "portal_debug_autostart.py",
    "portal_deep_debug.py",
    "portal_form_codebook.py",
    "portal_open_add_vio_mapper.py",
    "portal_open_add_wr_mapper.py",
    "portal_print_draft_worker.py",
    "portal_queue_worker.py",
    "portal_submit_add_worker.py",
    "portal_submit_add_wr_controlled_verify.py",
    "portal_submit_approval_worker.py",
    "portal_submit_queue.py",
    "portal_submit_review_update.py",
    "portal_ui_explorer.py",
    "prepare_worker_msdn_input.py",
    "print_start_project_paths.py",
    "pyproject.toml",
    "requirements.txt",
    "requirements-headroom.txt",
    "review_sqlite.py",
    "runtime_manifest.py",
    "sqlite_schema.sql",
    "sqlite_store.py",
    "sync_portal_results_to_sqlite.py",
    "sync_vio_revo_followup.py",
    "validate_master_workbook_quality.py",
    "workflow_runner.py",
    "work_ref.py",
    "launchers",
    "config/CONFIG_GUIDE.md",
    "config/__init__.py",
    "config/env_paths.py",
    "config/export_settings.py",
    "config/input_settings.py",
    "config/operations_settings.py",
    "config/output_settings.py",
    "config/sqlite.template.env",
    "config/portal.template.env",
    "config/database.template.env",
    "config/export",
    "config/input",
    "config/operations",
    "config/output",
    "config/portal",
    "config/headroom",
    "config/upload",
    "data/input",
    "data/INPUT_USER",
    "data/reference",
    "export_files/README.md",
    "export_files/run_export_files.bat",
]

EXCLUDE_DIR_NAMES = {
    "venv",
    "__pycache__",
    ".ruff_cache",
    ".pytest_cache",
    ".mypy_cache",
    ".git",
    ".idea",
    ".vscode",
    "runtime",
}

EXCLUDE_FILE_PREFIXES = ("~$",)
EXCLUDE_FILE_SUFFIXES = (".pyc",)


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def run_backup(python_exe: Path, purpose: str) -> dict:
    result = subprocess.run(
        [str(python_exe), "backup_sqlite.py", "--purpose", purpose],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def copy_path(src_rel: str, dest_root: Path) -> list[str]:
    copied: list[str] = []
    src = ROOT / src_rel
    dest = dest_root / src_rel
    if not src.exists():
        return copied
    ensure_dir(dest.parent)
    if src.is_file():
        if src.name.startswith(EXCLUDE_FILE_PREFIXES) or src.name.endswith(EXCLUDE_FILE_SUFFIXES):
            return copied
        shutil.copy2(src, dest)
        copied.append(src_rel)
        return copied

    for item in src.rglob("*"):
        parts = set(item.parts)
        if EXCLUDE_DIR_NAMES & parts:
            continue
        if item.is_dir():
            continue
        if item.name.startswith(EXCLUDE_FILE_PREFIXES) or item.name.endswith(EXCLUDE_FILE_SUFFIXES):
            continue
        rel = item.relative_to(ROOT)
        target = dest_root / rel
        ensure_dir(target.parent)
        shutil.copy2(item, target)
        copied.append(str(rel).replace("\\", "/"))
    return copied


def write_manifest(
    bundle_root: Path, backup_info: dict, include_sqlite_db: bool, copied: list[str]
) -> None:
    manifest = {
        "created_at": utc_stamp(),
        "bundle_type": "portable_windows_sqlite_first",
        "include_sqlite_db": include_sqlite_db,
        "rules": {
            "secrets_included": False,
            "sqlite_primary": True,
            "supabase_fallback": True,
            "backup_required_before_bundle": True,
            "portable_run_script": f"data/INPUT_USER/{LAUNCHER_ENV['CONTROL_CENTER_BAT']}",
            "internal_setup_script": "launchers/setup.bat",
        },
        "included_items": copied,
        "backup_summary": {
            "backup_db": backup_info.get("backup_db"),
            "export_dir": backup_info.get("export_dir"),
            "purpose": backup_info.get("purpose"),
        },
        "post_copy_steps": [
            "Review config/output/output_user_config.json and config/export/export_user_config.json if output paths need changing",
            "Fill config/sqlite.env if paths need changing",
            "Fill config/portal.env with portal URL and credentials on the target machine",
            "Optionally fill config/database.env only for Supabase/Postgres fallback",
            f"Run data/INPUT_USER/{LAUNCHER_ENV['CONTROL_CENTER_BAT']}; file nay se tu setup local runtime neu may dich chua co moi truong",
        ],
    }
    (bundle_root / "PORTABLE_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def build_bundle(include_sqlite_db: bool) -> Path:
    python_exe = Path(sys.executable).resolve()
    if not python_exe.exists():
        raise FileNotFoundError("Missing local Python runtime. Run setup.bat first.")

    backup_info = run_backup(python_exe, "migration")

    bundle_root = PORTABLE_BASE / f"{utc_stamp()}_portable_bundle"
    app_root = bundle_root / "business-violation-system"
    ensure_dir(app_root)

    copied: list[str] = []
    for rel in INCLUDE_PATHS:
        copied.extend(copy_path(rel, app_root))

    backup_db_path = Path(backup_info["backup_db"])
    export_dir_path = Path(backup_info["export_dir"])

    if include_sqlite_db:
        target_db = app_root / "data" / "business_violation.sqlite"
        ensure_dir(target_db.parent)
        source_db = ROOT / "data" / "business_violation.sqlite"
        if source_db.exists():
            shutil.copy2(source_db, target_db)
            copied.append("data/business_violation.sqlite")

    target_backup_dir = app_root / "portable_seed_backup"
    ensure_dir(target_backup_dir)
    if backup_db_path.exists():
        shutil.copy2(backup_db_path, target_backup_dir / "business_violation.sqlite")
        copied.append("portable_seed_backup/business_violation.sqlite")
    if export_dir_path.exists():
        shutil.copytree(export_dir_path, target_backup_dir / "exports", dirs_exist_ok=True)
        copied.append("portable_seed_backup/exports")

    write_manifest(app_root, backup_info, include_sqlite_db, copied)

    archive_path = shutil.make_archive(str(bundle_root), "zip", root_dir=bundle_root, base_dir=".")
    (bundle_root / "PORTABLE_ZIP_PATH.txt").write_text(archive_path, encoding="utf-8")
    return Path(archive_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a secrets-safe portable package.")
    parser.add_argument(
        "--without-sqlite-db",
        action="store_true",
        help="Do not include the live SQLite DB file, only include the portable backup/export seed.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    archive_path = build_bundle(include_sqlite_db=not args.without_sqlite_db)
    print(
        json.dumps(
            {
                "status": "success",
                "portable_zip": str(archive_path.resolve()),
                "mode": (
                    "without_live_sqlite_db" if args.without_sqlite_db else "with_live_sqlite_db"
                ),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
