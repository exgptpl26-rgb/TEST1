from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from config.export_settings import get_export_default_output_dir


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Resolve the export output directory for the interactive export runner. "
            "Supports preview, remembered path, Tkinter browse, and manual paste."
        )
    )
    parser.add_argument(
        "--mode",
        choices=["preview", "default", "browse", "manual"],
        required=True,
        help="Directory selection mode.",
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root used to resolve relative paths.",
    )
    parser.add_argument(
        "--last-path-file",
        default="runtime/export_last_output_dir.txt",
        help="State file that remembers the most recently used export directory.",
    )
    parser.add_argument(
        "--default-subdir",
        default="export_files",
        help="Fallback relative output directory when no remembered path exists.",
    )
    parser.add_argument(
        "--requested-path",
        default="",
        help="Manual path pasted by the user when mode=manual.",
    )
    return parser.parse_args()


def normalize_text(value: str) -> str:
    return (value or "").strip().strip('"').strip("'")


def normalize_path(value: str, *, project_root: Path) -> Path | None:
    text = normalize_text(value)
    if not text:
        return None
    expanded = os.path.expandvars(os.path.expanduser(text))
    path = Path(expanded)
    if not path.is_absolute():
        path = project_root / path
    return Path(os.path.abspath(path))


def load_remembered_path(*, last_path_file: Path, project_root: Path, fallback: Path) -> Path:
    if last_path_file.exists():
        remembered = normalize_path(
            last_path_file.read_text(encoding="utf-8"), project_root=project_root
        )
        if remembered is not None:
            return remembered
    return fallback


def browse_output_dir(initial_dir: Path) -> Path | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None

    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        selected = filedialog.askdirectory(
            initialdir=str(initial_dir),
            title="Chon thu muc export file",
            mustexist=False,
        )
        if not selected:
            return None
        return Path(selected)
    except Exception:
        return None
    finally:
        if root is not None:
            try:
                root.destroy()
            except Exception:
                pass


def save_remembered_path(*, last_path_file: Path, output_dir: Path) -> None:
    last_path_file.parent.mkdir(parents=True, exist_ok=True)
    last_path_file.write_text(str(output_dir), encoding="utf-8")


def resolve_output_dir(args: argparse.Namespace) -> Path:
    project_root = Path(args.project_root).resolve()
    last_path_file = normalize_path(args.last_path_file, project_root=project_root)
    if last_path_file is None:
        last_path_file = project_root / "runtime" / "export_last_output_dir.txt"
    fallback = get_export_default_output_dir(project_root=project_root)
    cli_fallback = normalize_path(args.default_subdir, project_root=project_root)
    if cli_fallback is not None and normalize_text(args.default_subdir):
        fallback = fallback or cli_fallback
    if fallback is None:
        fallback = project_root / "export_files"

    current_output_dir = load_remembered_path(
        last_path_file=last_path_file,
        project_root=project_root,
        fallback=fallback,
    )

    if args.mode == "preview":
        return current_output_dir

    if args.mode == "browse":
        selected_dir = browse_output_dir(current_output_dir) or current_output_dir
    elif args.mode == "manual":
        selected_dir = (
            normalize_path(args.requested_path, project_root=project_root) or current_output_dir
        )
    else:
        selected_dir = current_output_dir

    selected_dir.mkdir(parents=True, exist_ok=True)
    save_remembered_path(last_path_file=last_path_file, output_dir=selected_dir)
    return selected_dir


def main() -> int:
    configure_stdout()
    args = parse_args()
    output_dir = resolve_output_dir(args)
    print(output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
