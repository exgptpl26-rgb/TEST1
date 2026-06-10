"""List or close project-owned portal browser sessions.

This script only targets Playwright/worker processes whose command line points
to this project runtime profile or portal worker files. It does not touch the
user's normal Chrome/Edge sessions.
"""

from __future__ import annotations

import argparse
import subprocess
from dataclasses import dataclass

PROJECT_PATTERNS = (
    "business-violation-system",
    "portal_chromium_profile",
    "portal_edge_profile",
    "portal_profile_",
    "portal_submit_approval_worker.py",
    "portal_print_draft_worker.py",
    "portal_submit_add_worker.py",
    "portal_open_add_vio_mapper.py",
    "portal_open_add_wr_mapper.py",
)


@dataclass(frozen=True)
class PortalProcess:
    pid: int
    name: str
    label: str
    command_line: str


def _run_powershell(command: str) -> str:
    completed = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
        check=False,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _label(command_line: str) -> str:
    lowered = command_line.lower()
    if "portal_submit_approval_worker.py" in lowered:
        return "P2_SUBMIT_APPROVAL_WORKER"
    if "portal_print_draft_worker.py" in lowered:
        return "P2_PRINT_DRAFT_WORKER"
    if "portal_submit_add_worker.py" in lowered:
        return "P2_ADD_WORKER"
    if "portal_profile_" in lowered:
        return "PORTAL_CASE_PROFILE"
    if "portal_chromium_profile" in lowered:
        return "PORTAL_DEFAULT_CHROMIUM_PROFILE"
    if "portal_edge_profile" in lowered:
        return "PORTAL_DEFAULT_EDGE_PROFILE"
    return "PROJECT_PORTAL_SESSION"


def list_project_processes() -> list[PortalProcess]:
    patterns = "|".join(PROJECT_PATTERNS)
    command = rf"""
$patterns = '{patterns}'.Split('|')
Get-CimInstance Win32_Process |
  Where-Object {{
    $_.Name -match 'python|chrome|msedge|chromium' -and
    $_.CommandLine -and
    ($patterns | Where-Object {{ $_ -and $args[0].CommandLine -like "*$_*" }})
  }} |
  ForEach-Object {{
    "$($_.ProcessId)`t$($_.Name)`t$($_.CommandLine -replace "`t", " ")"
  }}
"""
    rows = _run_powershell(command)
    processes: list[PortalProcess] = []
    for row in rows.splitlines():
        parts = row.split("\t", 2)
        if len(parts) != 3:
            continue
        pid, name, command_line = parts
        try:
            pid_int = int(pid)
        except ValueError:
            continue
        processes.append(
            PortalProcess(
                pid=pid_int,
                name=name,
                label=_label(command_line),
                command_line=command_line,
            )
        )
    return processes


def stop_processes(processes: list[PortalProcess]) -> None:
    if not processes:
        return
    ids = ",".join(str(process.pid) for process in processes)
    _run_powershell(
        f"'{ids}'.Split(',') | ForEach-Object {{ "
        "Stop-Process -Id ([int]$_) -Force -ErrorAction SilentlyContinue }"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="List or close project-owned portal sessions.")
    parser.add_argument(
        "--kill",
        action="store_true",
        help="Close the listed project-owned portal sessions.",
    )
    args = parser.parse_args()

    processes = list_project_processes()
    if not processes:
        print("[OK] No project-owned portal browser/worker sessions found.")
        return 0

    print("Project-owned portal sessions:")
    for process in processes:
        print(f"- PID {process.pid} | {process.name} | {process.label}")

    if not args.kill:
        print("\nDry run only. Add --kill to close these sessions.")
        return 0

    stop_processes(processes)
    print(f"\n[OK] Closed {len(processes)} project-owned portal session process(es).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
