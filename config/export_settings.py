"""Shared export user-config loader for Python workflows."""

from __future__ import annotations

import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any

CONFIG_DIR = Path("config")
EXPORT_CONFIG_DIR = CONFIG_DIR / "export"
EXPORT_USER_CONFIG_PATH = EXPORT_CONFIG_DIR / "export_user_config.json"
EXPORT_USER_TEMPLATE_PATH = EXPORT_CONFIG_DIR / "export_user_config.template.json"

DEFAULT_EXPORT_USER_CONFIG: dict[str, Any] = {
    "version": 1,
    "paths": {
        "default_output_dir": "export_files",
    },
    "naming": {
        "append_workbook_name": "{date_prefix}.phase-3-enterprise-data-grouped.xlsx",
        "new_workbook_name_with_run_ref": "{date_prefix}.phase-3-enterprise-data-grouped-{run_ref}.xlsx",
        "new_workbook_name_without_run_ref": "{date_prefix}.phase-3-enterprise-data-grouped.xlsx",
    },
    "sorting": {
        "enterprise_overview_order": [
            "lock_status",
            "post_inspection_status",
            "enterprise_status",
            "name_or_msdn",
        ],
        "detail_sheets_follow_overview_order": True,
    },
    "excel": {
        "highlight_attention_rows": True,
        "auto_fit_columns": True,
        "auto_fit_rows": True,
        "preserve_wrap_text": True,
        "freeze_overview_until_short_name": True,
        "uniform_font_family": "Calibri",
        "uniform_font_size": 9,
    },
}


def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_dicts(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_json_if_exists(file_path: Path) -> dict[str, Any]:
    if not file_path.exists():
        return {}
    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


@lru_cache(maxsize=1)
def load_export_user_config() -> dict[str, Any]:
    return _merge_dicts(
        DEFAULT_EXPORT_USER_CONFIG,
        _load_json_if_exists(EXPORT_USER_CONFIG_PATH.resolve()),
    )


def get_export_default_output_dir(*, project_root: Path) -> Path:
    config = load_export_user_config()
    default_output_dir = str(
        config.get("paths", {}).get("default_output_dir", "export_files") or "export_files"
    ).strip()
    if not default_output_dir:
        default_output_dir = "export_files"
    output_path = Path(default_output_dir)
    if not output_path.is_absolute():
        output_path = project_root / output_path
    return output_path.resolve()
