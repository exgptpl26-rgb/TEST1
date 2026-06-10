"""Central output path settings for portal-generated artifacts."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

DEFAULT_OUTPUT_CONFIG: dict[str, Any] = {
    "paths": {
        "portal_output_root": "portal_outputs",
        "runtime_root": "runtime",
        "worker_input_dir": "runtime/worker_inputs",
        "debug_profile_dir": "runtime/portal_chromium_profile",
        "export_menu_path": "export_files/run_export_files.bat",
    },
    "phase_folders": {
        "P1_SCRAPE": "PHASE_1_SCRAPE",
        "P2_SAVE_PRINT": "PHASE_2_SAVE_PRINT",
        "P3_SUBMIT_APPROVAL": "PHASE_3_SUBMIT_APPROVAL",
        "P3_EXPORT": "PHASE_3_EXPORT",
    },
    "company_folder": {
        "max_length": 120,
        "fallback_name": "UNKNOWN_COMPANY",
        "fallback_short_name": "NO_SHORT_NAME",
    },
}


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_output_config() -> dict[str, Any]:
    config_path = project_root() / "config" / "output" / "output_user_config.json"
    config = json.loads(json.dumps(DEFAULT_OUTPUT_CONFIG))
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


def resolve_output_root() -> Path:
    config = load_output_config()
    output_root = resolve_configured_path(
        config.get("paths", {}).get("portal_output_root"),
        default="portal_outputs",
    )
    output_root.mkdir(parents=True, exist_ok=True)
    return output_root


def resolve_configured_path(value: Any, *, default: str) -> Path:
    raw_path = str(value or default).strip() or default
    path = Path(raw_path).expanduser()
    if not path.is_absolute():
        path = project_root() / path
    return path.resolve()


def resolve_runtime_root() -> Path:
    config = load_output_config()
    folder = resolve_configured_path(config.get("paths", {}).get("runtime_root"), default="runtime")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def runtime_output_dir(name: str) -> Path:
    folder = resolve_runtime_root() / safe_path_token(name, fallback="runtime").lower()
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def resolve_worker_input_dir() -> Path:
    config = load_output_config()
    folder = resolve_configured_path(
        config.get("paths", {}).get("worker_input_dir"),
        default="runtime/worker_inputs",
    )
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def resolve_debug_profile_dir() -> Path:
    config = load_output_config()
    folder = resolve_configured_path(
        config.get("paths", {}).get("debug_profile_dir"),
        default="runtime/portal_chromium_profile",
    )
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def resolve_export_menu_path() -> Path:
    config = load_output_config()
    return resolve_configured_path(
        config.get("paths", {}).get("export_menu_path"),
        default="export_files/run_export_files.bat",
    )


def phase_output_dir(phase_code: str) -> Path:
    config = load_output_config()
    phase_folders = config.get("phase_folders", {})
    folder_name = str(phase_folders.get(phase_code) or phase_code or "UNKNOWN_PHASE")
    folder = resolve_output_root() / safe_path_token(folder_name)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def safe_path_token(value: str, *, fallback: str = "UNKNOWN", max_length: int = 120) -> str:
    text = str(value or "").strip()
    if not text:
        text = fallback
    vietnamese_map = {
        "\u0111": "d",
        "\u0110": "D",
        "\u00f4": "o",
        "\u00d4": "O",
        "\u01a1": "o",
        "\u01a0": "O",
        "\u01b0": "u",
        "\u01af": "U",
        "\u0103": "a",
        "\u0102": "A",
        "\u00e2": "a",
        "\u00c2": "A",
        "\u00ea": "e",
        "\u00ca": "E",
    }
    text = text.translate(str.maketrans(vietnamese_map))
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.upper()
    text = re.sub(r"[^A-Z0-9._-]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("._-")
    if not text:
        text = fallback
    return text[:max_length].strip("._-") or fallback


def company_output_dir(
    *,
    phase_code: str,
    ma_so_dn: str,
    enterprise_name: str = "",
    short_name: str = "",
) -> Path:
    config = load_output_config()
    company_config = config.get("company_folder", {})
    max_length = int(company_config.get("max_length") or 120)
    fallback_name = str(company_config.get("fallback_name") or "UNKNOWN_COMPANY")
    fallback_short_name = str(company_config.get("fallback_short_name") or "NO_SHORT_NAME")
    parts = [
        safe_path_token(ma_so_dn, fallback="UNKNOWN_MSDN", max_length=30),
        safe_path_token(enterprise_name, fallback=fallback_name, max_length=70),
        safe_path_token(short_name, fallback=fallback_short_name, max_length=40),
    ]
    folder_name = safe_path_token("_".join(parts), max_length=max_length)
    folder = phase_output_dir(phase_code) / folder_name
    folder.mkdir(parents=True, exist_ok=True)
    return folder.resolve()
