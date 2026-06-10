"""Optional Headroom bridge for project context packing and agent wrapping."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config.output_settings import project_root, resolve_runtime_root

DEFAULT_CONFIG: dict[str, Any] = {
    "enabled": False,
    "python_package": "headroom-ai[proxy,code,memory]",
    "agent_default": "codex",
    "workspace_root": ".",
    "profile_default": "core",
    "context_profiles": {
        "core": {
            "output_dir": "runtime/headroom",
            "output_name": "project_context_pack_core.md",
            "max_files": 6,
            "max_chars_per_file": 4000,
            "include_files": [
                "README.md",
                "PROJECT_SINGLE_SOURCE_OF_TRUTH.md",
                "HANDOFF.md",
                "config/CONFIG_GUIDE.md",
                "data/INPUT_USER/README.md",
                "PHASE_DISPATCHER_PLAYBOOK.md",
            ],
            "summary_lines": [
                "START_PROJECT.bat la entrypoint chinh cho user.",
                "00_MASTER workbook la control plane cho batch dang thao tac.",
                "SQLite la system of record cho status, checkpoint, trace, queue, submit va verify.",
                "P3 export sinh report user-facing tu SQLite, khong dung Excel lam database dai han.",
                "Headroom mac dinh phai uu tien repo core compact context.",
            ],
        },
        "full": {
            "output_dir": "runtime/headroom",
            "output_name": "project_context_pack_full.md",
            "max_files": 9,
            "max_chars_per_file": 6000,
            "include_files": [
                "README.md",
                "PROJECT_SINGLE_SOURCE_OF_TRUTH.md",
                "HANDOFF.md",
                "config/CONFIG_GUIDE.md",
                "data/INPUT_USER/README.md",
                "data/INPUT_USER/RUN_PROJECT_AND_INPUT_GUIDE.md",
                "PHASE_DISPATCHER_PLAYBOOK.md",
                "PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md",
                "PHASE1_TO_PHASE2_OPERATION_GUIDE.md",
            ],
            "summary_lines": [
                "Profile nay dung khi user muon doc lai hoac doc sau hon.",
                "Van chi doc tai lieu active, khong keo archive docs vao mac dinh.",
                "SQLite van la status source; workbook va playbook chi la layer dieu khien/huong dan.",
            ],
        },
    },
    "exclude_globs": [
        "venv/**",
        "backups/**",
        "runtime/**",
        "docs/ARCHIVE_CLEANUP_20260531/**",
        "docs/ARCHIVE_CLEANUP_20260601/**",
    ],
}


def merge_nested_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(base))
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_nested_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def resolve_profile_config(config: dict[str, Any], profile_name: str) -> dict[str, Any]:
    profiles = config.get("context_profiles", {})
    profile = profiles.get(profile_name) or profiles.get(str(config.get("profile_default") or "core")) or {}
    return {
        **profile,
        "exclude_globs": list(config.get("exclude_globs", [])),
        "profile_name": profile_name,
    }


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def load_config() -> dict[str, Any]:
    config_path = project_root() / "config" / "headroom" / "headroom_user_config.json"
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    if not config_path.exists():
        return config
    try:
        user_config = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return config
    return merge_nested_dict(config, user_config)


def resolve_configured_path(value: str | None, *, default: str) -> Path:
    raw = str(value or default).strip() or default
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = project_root() / path
    return path.resolve()


def resolve_output_dir(profile: dict[str, Any]) -> Path:
    folder = resolve_configured_path(
        profile.get("output_dir"),
        default="runtime/headroom",
    )
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def build_include_candidates(config: dict[str, Any], profile: dict[str, Any]) -> list[Path]:
    workspace = resolve_configured_path(config.get("workspace_root"), default=".")
    include_files = profile.get("include_files", [])
    exclude_globs = tuple(profile.get("exclude_globs", []))
    candidates: list[Path] = []
    for rel in include_files:
        path = (workspace / rel).resolve()
        if not path.exists() or not path.is_file():
            continue
        relative = path.relative_to(project_root()).as_posix()
        if any(path.match(pattern) for pattern in exclude_globs):
            continue
        if any(relative.startswith(prefix[:-3]) for prefix in exclude_globs if prefix.endswith("/**")):
            continue
        candidates.append(path)
    max_files = int(profile.get("max_files") or 6)
    return candidates[:max_files]


def trim_text(text: str, max_chars: int) -> str:
    cleaned = text.replace("\r\n", "\n")
    if len(cleaned) <= max_chars:
        return cleaned
    suffix = "\n\n[TRUNCATED FOR CONTEXT PACK]\n"
    return cleaned[: max_chars - len(suffix)] + suffix


def write_context_pack(config: dict[str, Any], profile_name: str) -> dict[str, Any]:
    profile = resolve_profile_config(config, profile_name)
    output_dir = resolve_output_dir(profile)
    output_name = str(profile.get("output_name") or f"project_context_pack_{profile_name}.md")
    max_chars = int(profile.get("max_chars_per_file") or 4000)
    files = build_include_candidates(config, profile)
    output_path = output_dir / output_name
    manifest_path = output_dir / f"project_context_manifest_{profile_name}.json"
    summary_lines = list(profile.get("summary_lines", []))

    sections: list[str] = []
    manifest_files: list[dict[str, Any]] = []
    header = [
        "# Project Context Pack",
        "",
        f"- created_at_utc: {utc_stamp()}",
        f"- workspace_root: {project_root()}",
        f"- profile: {profile_name}",
        f"- source_count: {len(files)}",
        f"- max_chars_per_file: {max_chars}",
        "",
        "Muc dich:",
        "- gom tai lieu active de dua vao agent/handoff",
        "- uu tien file governance, phase playbook, input guide, rule van hanh",
        "- khong keo archive docs vao context pack mac dinh",
        "",
    ]
    if summary_lines:
        header.append("Tom tat nhanh:")
        header.extend(f"- {line}" for line in summary_lines)
        header.append("")
    sections.append("\n".join(header))

    for path in files:
        relative = path.relative_to(project_root()).as_posix()
        text = trim_text(path.read_text(encoding="utf-8", errors="ignore"), max_chars)
        sections.append(f"## FILE: {relative}\n\n```text\n{text}\n```")
        manifest_files.append(
            {
                "path": relative,
                "included_chars": len(text),
                "source_size_bytes": path.stat().st_size,
            }
        )

    output_path.write_text("\n\n".join(sections), encoding="utf-8")
    manifest = {
        "created_at_utc": utc_stamp(),
        "profile": profile_name,
        "output_path": str(output_path.resolve()),
        "source_count": len(files),
        "files": manifest_files,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def resolve_headroom_command() -> str | None:
    return shutil.which("headroom")


def run_headroom_wrap(agent: str) -> int:
    command = resolve_headroom_command()
    if not command:
        print(
            json.dumps(
                {
                    "status": "missing_headroom",
                    "next": 'Install with: venv\\Scripts\\python.exe -m pip install "headroom-ai[proxy,code,memory]"',
                },
                ensure_ascii=False,
            )
        )
        return 1
    result = subprocess.run([command, "wrap", agent], cwd=project_root())
    return result.returncode


def print_status(config: dict[str, Any]) -> int:
    command = resolve_headroom_command()
    profile_name = str(config.get("profile_default") or "core")
    profile = resolve_profile_config(config, profile_name)
    output_dir = resolve_output_dir(profile)
    print(
        json.dumps(
            {
                "enabled": bool(config.get("enabled")),
                "headroom_cli_found": bool(command),
                "headroom_cli_path": command,
                "python_package": config.get("python_package"),
                "agent_default": config.get("agent_default"),
                "profile_default": profile_name,
                "profiles_available": sorted(list(config.get("context_profiles", {}).keys())),
                "context_output_dir": str(output_dir),
                "runtime_root": str(resolve_runtime_root()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Optional Headroom bridge for this project.")
    parser.add_argument(
        "--mode",
        choices=["status", "pack", "pack-full", "wrap"],
        default="status",
        help="status=show config, pack=build core pack, pack-full=build full pack, wrap=launch headroom wrap agent",
    )
    parser.add_argument(
        "--agent",
        default="",
        help="Agent name for headroom wrap, for example codex or claude.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    config = load_config()
    if args.mode == "status":
        return print_status(config)
    if args.mode == "pack":
        profile_name = str(config.get("profile_default") or "core")
        manifest = write_context_pack(config, profile_name)
        print(json.dumps({"status": "ok", **manifest}, ensure_ascii=False, indent=2))
        return 0
    if args.mode == "pack-full":
        manifest = write_context_pack(config, "full")
        print(json.dumps({"status": "ok", **manifest}, ensure_ascii=False, indent=2))
        return 0
    agent = (args.agent or str(config.get("agent_default") or "codex")).strip().lower()
    return run_headroom_wrap(agent)


if __name__ == "__main__":
    raise SystemExit(main())
