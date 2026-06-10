"""Build user-facing launcher wrappers inside the `run/` folder.

The root scripts remain the source of truth. The `run/` folder becomes the
single user-facing entrypoint with thin wrappers that call the root scripts.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

RUN_DIR = Path("run")
LAUNCHER_DIR = Path("launchers")

LAUNCHERS = {
    "run_project_user.bat": "Launcher menu for non-technical users.",
    "setup_portable.bat": "Portable setup: create venv, install packages, init config.",
    "setup.bat": "Standard setup for the project environment.",
    "quality.bat": "Run quality checks / lint-style checks.",
    "cleanup.bat": "Cleanup generated artifacts / temp files.",
    "cleanup_portal_sessions.bat": "Close/cleanup portal sessions.",
    "open_portal_browser.bat": "Open the portal browser session.",
    "build_portable_bundle.bat": "Build a portable project bundle.",
    "run.bat": "Run the API server / default project runtime.",
    "run_monitor.bat": "Run dashboard/monitor process.",
    "run_collector_review.bat": "Run collector review flow.",
    "run_enterprise_decision_card.bat": "Review a single enterprise decision card.",
    "run_enterprise_operations_review.bat": "Review enterprise operations queue.",
    "run_upload_intake_tool.bat": "Upload/select intake files into the intake folder.",
    "run_portal_bulk_lookup.bat": "Bulk lookup portal worker.",
    "run_portal_explorer.bat": "Portal explorer / UI probing helper.",
    "run_portal_small_lookup.bat": "Small lookup helper for quick tests.",
    "run_portal_worker.bat": "General portal worker.",
    "run_portal_scrape_only.bat": "Scrape-only portal run.",
    "run_phase_intake_flow.bat": "Phase intake flow: scrape + route + review.",
    "run_phase_excel_dispatcher.bat": "Dispatcher workbook runner.",
    "run_phase_step3_to_p2_bridge.bat": "Bridge Step 3 output into P2 queue.",
    "run_portal_submit_queue.bat": "Queue submit actions with batch limit/resume.",
    "run_portal_submit_review_update.bat": "Review/update submit queue items.",
    "run_portal_submit_add_queue.bat": "Queue ADD actions.",
    "run_portal_submit_add_worker.bat": "Run ADD submit worker.",
    "run_portal_submit_add_wr_controlled_verify.bat": "Controlled verify for ADD_WR.",
    "run_portal_submit_approval_worker.bat": "Approval/leader submit worker.",
    "run_portal_submit_mixed_bhs_queue.bat": "Mixed BHS submit queue.",
    "run_portal_submit_remove_queue.bat": "Queue DEL actions.",
    "run_portal_open_add_wr_mapper.bat": "Open ADD_WR mapping helper.",
    "run_portal_print_draft_worker.bat": "Print draft / PDF generation worker.",
    "run_sqlite_backup.bat": "Backup SQLite database.",
    "run_sqlite_review.bat": "Review SQLite data / status.",
    "run_sqlite_sync_from_runtime.bat": "Sync runtime changes back to SQLite.",
    "run_sync_vio_revo_followup.bat": "Generate VIO -> REVO follow-up queue.",
    "run_import_msdn_to_master_workbook.bat": "Import MSDN batch into master workbook.",
    "run_validate_master_workbook_quality.bat": "Validate workbook quality for reporting.",
}


def write_wrapper(name: str) -> None:
    root_call = f'call "%~dp0..\\{LAUNCHER_DIR.name}\\{name}"\r\n'
    content = (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        f'title Business Violation System - {name}\r\n'
        "\r\n"
        "set \"ROOT_DIR=%~dp0..\"\r\n"
        f'if not exist "%ROOT_DIR%\\{LAUNCHER_DIR.name}\\{name}" (\r\n'
        f"    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\\{LAUNCHER_DIR.name}\\{name}\r\n"
        "    pause\r\n"
        "    exit /b 1\r\n"
        ")\r\n"
        f"{root_call}"
        "pause\r\n"
    )
    target = RUN_DIR / name
    target.write_text(content, encoding="utf-8")


def main() -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    LAUNCHER_DIR.mkdir(parents=True, exist_ok=True)
    for name in LAUNCHERS:
        write_wrapper(name)

    index_lines = [
        "# Run Folder Index",
        "",
        "Folder nay la noi user mo launcher chinh. Moi file `.bat` trong day la wrapper",
        "goi ve file thuc thi trong `launchers/`.",
        "",
        "| File | Mo ta |",
        "|---|---|",
    ]
    for name, desc in sorted(LAUNCHERS.items()):
        index_lines.append(f"| [{name}]({name}) | {desc} |")
    index_lines.append("")
    index_lines.append("Mo file `run_project_user.bat` de vao menu tong.")
    (RUN_DIR / "README.md").write_text("\n".join(index_lines), encoding="utf-8")

    manifest = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "count": len(LAUNCHERS),
        "purpose": "User-facing launcher folder",
    }
    (RUN_DIR / "RUN_FOLDER_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Created/updated {len(LAUNCHERS)} launchers in {RUN_DIR.resolve()}")


if __name__ == "__main__":
    main()
