from __future__ import annotations

from config.input_settings import master_workbook_path
from config.output_settings import (
    project_root,
    resolve_debug_profile_dir,
    resolve_export_menu_path,
    resolve_runtime_root,
    resolve_worker_input_dir,
)


def batch_set_line(name: str, value: object) -> str:
    return f'set "{name}={value}"'


def main() -> None:
    root = project_root()
    runtime_root = resolve_runtime_root()
    print(batch_set_line("ROOT_DIR", f"{root}\\"))
    print(batch_set_line("MASTER_WORKBOOK", master_workbook_path()))
    print(batch_set_line("EXPORT_MENU", resolve_export_menu_path()))
    print(batch_set_line("WORKER_INPUT_DIR", resolve_worker_input_dir()))
    print(batch_set_line("RUNTIME_ROOT", runtime_root))
    print(batch_set_line("WORKER_LAST_INPUT_FILE", runtime_root / "last_worker_input_path.txt"))
    print(batch_set_line("DEBUG_PROFILE_DIR", resolve_debug_profile_dir()))


if __name__ == "__main__":
    main()
