from __future__ import annotations

import argparse
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config" / "launcher_version.env"
INPUT_USER_DIR = ROOT / "data" / "INPUT_USER"


def read_launcher_env() -> dict[str, str]:
    values: dict[str, str] = {}
    for line in CONFIG_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def write_launcher_env(stamp: str) -> None:
    CONFIG_PATH.write_text(
        "\n".join(
            [
                f"LAUNCHER_DAY_STAMP={stamp}",
                f"CONTROL_CENTER_BAT=CONTROL CENTER.{stamp}.bat",
                f"CLASSIC_MENU_BAT=CLASSIC MENU.{stamp}.bat",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def replace_text(path: Path, old_stamp: str, new_stamp: str) -> None:
    text = path.read_text(encoding="utf-8")
    text = text.replace(f"CONTROL CENTER.{old_stamp}.bat", f"CONTROL CENTER.{new_stamp}.bat")
    text = text.replace(f"CLASSIC MENU.{old_stamp}.bat", f"CLASSIC MENU.{new_stamp}.bat")
    text = text.replace(f"CONTROL CENTER {old_stamp}", f"CONTROL CENTER {new_stamp}")
    text = text.replace(f"CLASSIC MENU {old_stamp}", f"CLASSIC MENU {new_stamp}")
    path.write_text(text, encoding="utf-8")


def rename_launcher(old_name: str, new_name: str) -> None:
    old_path = INPUT_USER_DIR / old_name
    new_path = INPUT_USER_DIR / new_name
    if old_path.exists() and old_path != new_path:
        old_path.rename(new_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Rename launcher BAT files and update stamped references.")
    parser.add_argument("--stamp", required=True, help="New launcher day stamp in dd.mm.yy format")
    args = parser.parse_args()

    if not re.fullmatch(r"\d{2}\.\d{2}\.\d{2}", args.stamp):
        raise SystemExit("Stamp must be in dd.mm.yy format")

    values = read_launcher_env()
    old_stamp = values["LAUNCHER_DAY_STAMP"]
    old_control = values["CONTROL_CENTER_BAT"]
    old_classic = values["CLASSIC_MENU_BAT"]
    new_control = f"CONTROL CENTER.{args.stamp}.bat"
    new_classic = f"CLASSIC MENU.{args.stamp}.bat"

    rename_launcher(old_control, new_control)
    rename_launcher(old_classic, new_classic)
    write_launcher_env(args.stamp)

    text_files = [
        ROOT / "README.md",
        ROOT / "PROJECT_SINGLE_SOURCE_OF_TRUTH.md",
        ROOT / "data" / "INPUT_USER" / "README.md",
        ROOT / "build_portable_bundle.py",
        ROOT / "launchers" / "run_worker_lookup_input.bat",
        ROOT / "launchers" / "setup.bat",
        INPUT_USER_DIR / new_control,
        INPUT_USER_DIR / new_classic,
    ]
    for path in text_files:
        if path.exists():
            replace_text(path, old_stamp, args.stamp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
