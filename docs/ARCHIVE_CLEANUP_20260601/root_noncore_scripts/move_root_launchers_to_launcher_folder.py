"""Move root launcher .bat files into the launchers/ folder.

The run/ folder remains the user-facing entrypoint. Root should keep source
files, docs, configs, and scripts only.
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from build_run_folder_wrappers import LAUNCHERS
from config.output_settings import project_root

ROOT = project_root()
LAUNCHER_DIR = ROOT / "launchers"


def backup_manifest() -> Path:
    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    safe_dir = ROOT / "runtime" / "safe_points" / f"move_root_launchers_{ts}"
    safe_dir.mkdir(parents=True, exist_ok=True)
    return safe_dir


def main() -> None:
    safe_dir = backup_manifest()
    LAUNCHER_DIR.mkdir(parents=True, exist_ok=True)
    moved = []
    for name in LAUNCHERS:
        src = ROOT / name
        if not src.exists():
            continue
        dst = LAUNCHER_DIR / name
        shutil.move(str(src), str(dst))
        moved.append(name)
    print(f"Safe point: {safe_dir}")
    print(f"Moved {len(moved)} launchers to {LAUNCHER_DIR}")


if __name__ == "__main__":
    main()
