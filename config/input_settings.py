"""Central input path settings for user-facing workflow files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config.output_settings import project_root, safe_path_token

DEFAULT_INPUT_CONFIG: dict[str, Any] = {
    "paths": {
        "input_user_root": "data/INPUT_USER",
        "external_input_root": "",
    },
    "phase_folders": {
        "P0_MASTER_WORKFLOW": "00_MASTER_WORKFLOW",
        "P1_SCRAPE": "01_PHASE_SCRAPE",
        "P1_5_PREPARE_INPUT": "02_PHASE_PREPARE_INPUT",
        "P2_SUBMIT": "03_PHASE_SUBMIT",
        "P3_EXPORT": "04_PHASE_EXPORT",
        "REFERENCE_LEGACY": "90_REFERENCE_LEGACY",
    },
    "master_workbook": {
        "file_name": "00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx",
        "default_sheet": "01_QUEUE",
    },
    "follow_up_defaults": {
        "vio_to_revo_wait_days_default": 10,
        "eligible_vio_case_codes": ["VPTH_LDN", "VPTH_TA"],
    },
}


def load_input_config() -> dict[str, Any]:
    config_path = project_root() / "config" / "input" / "input_user_config.json"
    config = json.loads(json.dumps(DEFAULT_INPUT_CONFIG))
    if not config_path.exists():
        return config
    try:
        user_config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return config
    for key, value in user_config.items():
        if isinstance(value, dict) and isinstance(config.get(key), dict):
            config[key].update(value)
        else:
            config[key] = value
    return config


def resolve_input_user_root() -> Path:
    config = load_input_config()
    raw_root = str(config.get("paths", {}).get("input_user_root") or "data/INPUT_USER")
    root = Path(raw_root)
    if not root.is_absolute():
        root = project_root() / root
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def resolve_external_input_root() -> Path | None:
    config = load_input_config()
    raw_root = str(config.get("paths", {}).get("external_input_root") or "").strip()
    if not raw_root:
        return None
    root = Path(raw_root)
    if not root.is_absolute():
        root = project_root() / root
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def phase_input_dir(phase_code: str) -> Path:
    config = load_input_config()
    phase_folders = config.get("phase_folders", {})
    folder_name = str(phase_folders.get(phase_code) or phase_code or "UNKNOWN_PHASE")
    folder = resolve_input_user_root() / safe_path_token(folder_name)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def master_workbook_path() -> Path:
    config = load_input_config()
    file_name = str(
        config.get("master_workbook", {}).get("file_name")
        or DEFAULT_INPUT_CONFIG["master_workbook"]["file_name"]
    )
    return phase_input_dir("P0_MASTER_WORKFLOW") / file_name
