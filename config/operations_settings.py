"""Shared operations review user-config loader for surveillance/policy workflows."""

from __future__ import annotations

import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any

CONFIG_DIR = Path("config")
OPERATIONS_CONFIG_DIR = CONFIG_DIR / "operations"
OPERATIONS_USER_CONFIG_PATH = OPERATIONS_CONFIG_DIR / "operations_user_config.json"
OPERATIONS_USER_TEMPLATE_PATH = OPERATIONS_CONFIG_DIR / "operations_user_config.template.json"

DEFAULT_OPERATIONS_USER_CONFIG: dict[str, Any] = {
    "version": 1,
    "review": {
        "default_limit": 15,
        "default_output_format": "text",
        "default_priority_filter": [
            "critical",
            "high",
            "medium",
        ],
        "default_lane_filter": [],
        "priority_order": [
            "critical",
            "high",
            "medium",
            "low",
        ],
        "behavior_tag_limit_per_enterprise": 5,
        "global_behavior_summary_limit": 10,
        "include_policy_queue": True,
        "include_behavior_tags": True,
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
def load_operations_user_config() -> dict[str, Any]:
    return _merge_dicts(
        DEFAULT_OPERATIONS_USER_CONFIG,
        _load_json_if_exists(OPERATIONS_USER_CONFIG_PATH.resolve()),
    )
