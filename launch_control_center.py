from __future__ import annotations

import argparse
import os
import subprocess
import sys
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent
LOG_DIR = ROOT_DIR / "runtime" / "control_center_logs"
WEB_URL = "http://127.0.0.1:8765"


def configure_tk_paths() -> None:
    candidates = [
        (Path.home() / "tcl" / "tcl8.6", Path.home() / "tcl" / "tk8.6"),
        (Path(sys.base_prefix) / "Lib" / "tcl8.6", Path(sys.base_prefix) / "Lib" / "tk8.6"),
        (Path(sys.prefix) / "Lib" / "tcl8.6", Path(sys.prefix) / "Lib" / "tk8.6"),
    ]
    for tcl_library, tk_library in candidates:
        if (tcl_library / "init.tcl").exists() and (tk_library / "tk.tcl").exists():
            os.environ["TCL_LIBRARY"] = str(tcl_library)
            os.environ["TK_LIBRARY"] = str(tk_library)
            return
    os.environ.pop("TCL_LIBRARY", None)
    os.environ.pop("TK_LIBRARY", None)


def log_path() -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    return LOG_DIR / f"control_center_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"


def write_log(path: Path, text: str) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(text.rstrip() + "\n")


def launch_native(log_file: Path) -> int:
    configure_tk_paths()
    write_log(log_file, "[native] starting project_run_gui.py")
    try:
        import tkinter as tk
        from project_run_gui import ProjectRunGUI

        # Fail fast before building the UI, so a broken Tcl/Tk install falls
        # back cleanly instead of showing a half-built window.
        probe = tk.Tcl()
        probe.eval("info patchlevel")
        root = tk.Tk()
        ProjectRunGUI(root)
        root.mainloop()
        write_log(log_file, "[native] closed normally")
        return 0
    except Exception:  # noqa: BLE001
        error = traceback.format_exc()
        write_log(log_file, "[native] failed")
        write_log(log_file, error)
        return 1


def launch_web(log_file: Path) -> int:
    write_log(log_file, "[web] starting project_run_web.py")
    command = [sys.executable, str(ROOT_DIR / "project_run_web.py")]
    subprocess.Popen(
        command,
        cwd=ROOT_DIR,
        stdout=(LOG_DIR / "web_stdout.log").open("a", encoding="utf-8"),
        stderr=subprocess.STDOUT,
        text=True,
    )
    webbrowser.open(WEB_URL)
    write_log(log_file, f"[web] opened {WEB_URL}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch native Control Center with web fallback.")
    parser.add_argument("--mode", choices=["native", "web"], default=os.environ.get("BVS_CONTROL_CENTER_MODE", "native"))
    args = parser.parse_args()

    log_file = log_path()
    write_log(log_file, f"[launcher] python={sys.executable}")
    write_log(log_file, f"[launcher] mode={args.mode}")
    if args.mode == "web":
        return launch_web(log_file)

    native_code = launch_native(log_file)
    if native_code == 0:
        return 0
    return launch_web(log_file)


if __name__ == "__main__":
    raise SystemExit(main())
