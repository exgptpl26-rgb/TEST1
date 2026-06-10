"""Upload intake tool for normalized portal evidence batches.

Purpose:
- Let user choose many files from anywhere on the PC.
- Copy or move them into a single normalized upload inbox.
- Rename files by a stable convention for large-batch operation.
- Write manifest outputs so later batch mapping can reference only inbox files.

Rule:
- Worker should prefer normalized files in data/upload_inbox.
- Original scattered PC paths are treated as intake source only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import unicodedata
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from tkinter import Tk, filedialog

DEFAULT_CONFIG_PATH = Path("config/upload/upload_intake_user_config.json")
DEFAULT_CONFIG: dict[str, object] = {
    "directories": {
        "upload_inbox": "data/INTAKE_FOLDER/upload_inbox",
        "upload_manifest": "data/INTAKE_FOLDER/upload_manifest",
        "upload_batches": "data/INTAKE_FOLDER/upload_batches",
        "upload_archive": "data/INTAKE_FOLDER/upload_archive",
        "upload_failed": "data/INTAKE_FOLDER/upload_failed",
    },
    "naming": {
        "date_prefix_format": "%d.%m.%y",
        "stored_file_name_pattern": (
            "{date_prefix}__{packet_ref}__{agency_short}__{seq:03d}__" "{safe_original_name}{ext}"
        ),
    },
    "agency_aliases": {
        "toa_an": "TOAAN",
        "ban_an_toa_an": "TOAAN",
        "thi_hanh_an": "THIHANHAN",
        "thue": "THUE",
        "cong_an": "CONGAN",
        "thanh_tra": "THANHTRA",
        "dkkd": "DKKD",
        "khac": "KHAC",
    },
    "batch_template": {
        "file_name": "upload_batch_template.csv",
        "columns": [
            "packet_ref",
            "ma_so_dn",
            "hs_action_code",
            "portal_row_label",
            "row_code_internal",
            "file_path",
            "file_order_in_row",
            "upload_mode",
            "required_flag",
            "review_status",
        ],
    },
    "manual_manifest_template": {
        "file_name": "manual_intake_manifest_template.csv",
    },
    "dialog": {
        "supported_file_patterns": [
            "*.pdf",
            "*.doc",
            "*.docx",
            "*.xls",
            "*.xlsx",
            "*.csv",
            "*.png",
            "*.jpg",
            "*.jpeg",
        ]
    },
}


@dataclass
class IntakeRecord:
    packet_ref: str
    stored_file_name: str
    stored_path: str
    source_original_path: str
    source_file_name: str
    file_ext: str
    file_size: int
    file_hash_sha256: str
    copy_mode: str
    agency_short: str
    source_note: str
    copied_at_utc: str
    intake_status: str


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def sanitize_token(value: str, *, allow_dot: bool = False) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_text = ascii_text.lower().strip()
    pattern = r"[^a-z0-9._-]+" if allow_dot else r"[^a-z0-9_-]+"
    compact = re.sub(pattern, "-", ascii_text)
    compact = re.sub(r"-{2,}", "-", compact).strip("-._")
    return compact or "file"


def sha256_file(path: Path, *, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while True:
            chunk = file.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> dict[str, object]:
    if not config_path.exists():
        return DEFAULT_CONFIG
    try:
        loaded = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return DEFAULT_CONFIG
    if not isinstance(loaded, dict):
        return DEFAULT_CONFIG
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    for key, value in loaded.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


def get_directories(config: dict[str, object]) -> dict[str, Path]:
    raw = config.get("directories")
    if not isinstance(raw, dict):
        raw = DEFAULT_CONFIG["directories"]
    return {key: Path(str(value)) for key, value in raw.items()}


def get_batch_template_path(config: dict[str, object]) -> Path:
    directories = get_directories(config)
    batch = config.get("batch_template")
    file_name = "upload_batch_template.csv"
    if isinstance(batch, dict):
        file_name = str(batch.get("file_name") or file_name)
    return directories["upload_batches"] / file_name


def get_manual_manifest_path(config: dict[str, object]) -> Path:
    directories = get_directories(config)
    manifest = config.get("manual_manifest_template")
    file_name = "manual_intake_manifest_template.csv"
    if isinstance(manifest, dict):
        file_name = str(manifest.get("file_name") or file_name)
    return directories["upload_manifest"] / file_name


def date_prefix(config: dict[str, object]) -> str:
    naming = config.get("naming")
    fmt = "%d.%m.%y"
    if isinstance(naming, dict):
        fmt = str(naming.get("date_prefix_format") or fmt)
    return datetime.now().strftime(fmt)


def ensure_directories(config: dict[str, object]) -> None:
    directories = get_directories(config)
    for directory in directories.values():
        directory.mkdir(parents=True, exist_ok=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normalize portal upload evidence files.")
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="Path to upload intake config JSON.",
    )
    parser.add_argument(
        "--packet-ref",
        default="",
        help="Short batch/packet id. Example: PKT001. If empty, tool will ask interactively.",
    )
    parser.add_argument(
        "--agency-short",
        default="KHAC",
        help="Short agency code for naming. Example: THUE, TOAAN, KHAC.",
    )
    parser.add_argument(
        "--copy-mode",
        choices=["copy", "move"],
        default="copy",
        help="Copy or move source files into upload inbox.",
    )
    parser.add_argument(
        "--source-note",
        default="",
        help="Optional note to write into manifest.",
    )
    parser.add_argument(
        "--choose-files",
        action="store_true",
        help="Open file dialog to choose many files.",
    )
    parser.add_argument(
        "--input-list",
        help="Optional txt/csv file containing one source file path per line.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="Optional direct file paths.",
    )
    return parser.parse_args()


def normalize_agency_short(raw_value: str, config: dict[str, object]) -> str:
    token = sanitize_token(raw_value)
    aliases = config.get("agency_aliases")
    if not isinstance(aliases, dict):
        aliases = DEFAULT_CONFIG["agency_aliases"]
    return str(aliases.get(token) or token.upper() or "KHAC")


def prompt_if_missing(value: str, prompt_text: str, default: str = "") -> str:
    if value:
        return value
    message = f"{prompt_text} [Enter = {default}]: " if default else f"{prompt_text}: "
    user_value = input(message).strip()
    return user_value or default


def choose_files_from_dialog(config: dict[str, object]) -> list[Path]:
    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    dialog = config.get("dialog")
    patterns = ["*.pdf", "*.doc", "*.docx", "*.xls", "*.xlsx", "*.csv", "*.png", "*.jpg", "*.jpeg"]
    if isinstance(dialog, dict) and isinstance(dialog.get("supported_file_patterns"), list):
        patterns = [str(item) for item in dialog["supported_file_patterns"] if str(item).strip()]
    selected = filedialog.askopenfilenames(
        title="Chon file upload de dua vao upload_inbox",
        filetypes=[
            ("Supported files", " ".join(patterns)),
            ("All files", "*.*"),
        ],
    )
    root.destroy()
    return [Path(item) for item in selected]


def load_paths_from_list(input_list: str) -> list[Path]:
    path = Path(input_list).expanduser()
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    result: list[Path] = []
    for line in lines:
        text = line.strip().strip('"')
        if text:
            result.append(Path(text))
    return result


def collect_source_paths(args: argparse.Namespace, config: dict[str, object]) -> list[Path]:
    candidates: list[Path] = []
    if args.input_list:
        candidates.extend(load_paths_from_list(args.input_list))
    if args.paths:
        candidates.extend(Path(item) for item in args.paths)
    if args.choose_files or not candidates:
        candidates.extend(choose_files_from_dialog(config))

    unique: list[Path] = []
    seen: set[str] = set()
    for item in candidates:
        resolved = item.expanduser().resolve()
        key = str(resolved).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(resolved)
    return unique


def build_stored_file_name(
    *,
    config: dict[str, object],
    packet_ref: str,
    agency_short: str,
    seq: int,
    source_name: str,
) -> str:
    source_path = Path(source_name)
    safe_stem = sanitize_token(source_path.stem, allow_dot=False)
    safe_ext = source_path.suffix.lower() or ".bin"
    naming = config.get("naming")
    pattern = "{date_prefix}__{packet_ref}__{agency_short}__{seq:03d}__{safe_original_name}{ext}"
    if isinstance(naming, dict):
        pattern = str(naming.get("stored_file_name_pattern") or pattern)
    return pattern.format(
        date_prefix=date_prefix(config),
        packet_ref=packet_ref,
        agency_short=agency_short,
        seq=seq,
        safe_original_name=safe_stem,
        ext=safe_ext,
    )


def write_manifest_csv(path: Path, records: list[IntakeRecord]) -> None:
    fieldnames = list(asdict(records[0]).keys()) if records else list(IntakeRecord.__annotations__)
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow(asdict(record))


def write_manifest_jsonl(path: Path, records: list[IntakeRecord]) -> None:
    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")


def create_batch_template_if_missing(config: dict[str, object]) -> None:
    batch_template = get_batch_template_path(config)
    if batch_template.exists():
        return
    template = config.get("batch_template")
    columns = list(DEFAULT_CONFIG["batch_template"]["columns"])
    if isinstance(template, dict) and isinstance(template.get("columns"), list):
        columns = [str(item) for item in template["columns"] if str(item).strip()]
    rows = [
        columns,
        [
            "PKT001",
            "0313644161",
            "ADD_VIO",
            "Van ban cua co quan thue",
            "ATTACH_1794",
            f"{get_directories(config)['upload_inbox'].as_posix()}/"
            f"{date_prefix(config)}__PKT001__THUE__001__cong-van-thue.pdf",
            "1",
            "upload_initial",
            "yes",
            "reviewed",
        ],
        [
            "PKT001",
            "0313644161",
            "ADD_VIO",
            "Van ban cua co quan thue",
            "ATTACH_1794",
            f"{get_directories(config)['upload_inbox'].as_posix()}/"
            f"{date_prefix(config)}__PKT001__THUE__002__phu-luc.pdf",
            "2",
            "add_file",
            "yes",
            "reviewed",
        ],
    ]
    with batch_template.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerows(rows)


def create_manual_manifest_template_if_missing(config: dict[str, object]) -> None:
    manifest_path = get_manual_manifest_path(config)
    if manifest_path.exists():
        return
    rows = [
        [
            "packet_ref",
            "stored_file_name",
            "stored_path",
            "source_original_path",
            "source_file_name",
            "file_ext",
            "file_size",
            "file_hash_sha256",
            "copy_mode",
            "agency_short",
            "source_note",
            "copied_at_utc",
            "intake_status",
        ],
        [
            "PKT001",
            f"{date_prefix(config)}__PKT001__THUE__001__cong-van-thue.pdf",
            f"{get_directories(config)['upload_inbox'].as_posix()}/"
            f"{date_prefix(config)}__PKT001__THUE__001__cong-van-thue.pdf",
            r"C:\SOURCE\cong-van-thue.pdf",
            "cong-van-thue.pdf",
            ".pdf",
            "",
            "",
            "manual",
            "THUE",
            "Nhap tay cho batch nho",
            "",
            "stored",
        ],
    ]
    with manifest_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerows(rows)


def intake_files(
    *,
    config: dict[str, object],
    source_paths: list[Path],
    packet_ref: str,
    agency_short: str,
    copy_mode: str,
    source_note: str,
) -> tuple[list[IntakeRecord], list[str]]:
    records: list[IntakeRecord] = []
    warnings: list[str] = []
    seen_hashes: dict[str, str] = {}

    for index, source_path in enumerate(source_paths, start=1):
        if not source_path.exists() or not source_path.is_file():
            warnings.append(f"missing_file={source_path}")
            continue
        stored_name = build_stored_file_name(
            config=config,
            packet_ref=packet_ref,
            agency_short=agency_short,
            seq=index,
            source_name=source_path.name,
        )
        stored_path = get_directories(config)["upload_inbox"] / stored_name
        file_hash = sha256_file(source_path)
        duplicate = seen_hashes.get(file_hash)
        if duplicate:
            warnings.append(f"duplicate_hash={source_path} matches_existing_source={duplicate}")
        else:
            seen_hashes[file_hash] = str(source_path)

        if copy_mode == "move":
            shutil.move(str(source_path), str(stored_path))
        else:
            shutil.copy2(str(source_path), str(stored_path))

        stat = stored_path.stat()
        records.append(
            IntakeRecord(
                packet_ref=packet_ref,
                stored_file_name=stored_name,
                stored_path=str(stored_path.as_posix()),
                source_original_path=str(source_path),
                source_file_name=source_path.name,
                file_ext=stored_path.suffix.lower(),
                file_size=stat.st_size,
                file_hash_sha256=file_hash,
                copy_mode=copy_mode,
                agency_short=agency_short,
                source_note=source_note,
                copied_at_utc=datetime.now(UTC).isoformat(),
                intake_status="stored",
            )
        )
    return records, warnings


def main() -> int:
    configure_stdout()
    args = parse_args()
    config = load_config(Path(args.config).expanduser())
    ensure_directories(config)
    create_batch_template_if_missing(config)
    create_manual_manifest_template_if_missing(config)

    packet_ref = sanitize_token(
        prompt_if_missing(args.packet_ref, "Nhap packet_ref", default=f"pkt-{date_prefix(config)}")
    ).upper()
    agency_short = normalize_agency_short(
        prompt_if_missing(args.agency_short, "Nhap agency_short", default="KHAC"),
        config,
    )
    source_note = args.source_note or input("Ghi chu nguon file [Enter = bo qua]: ").strip()
    source_paths = collect_source_paths(args, config)
    if not source_paths:
        print("[LOI] Khong co file nao duoc chon.")
        return 1

    records, warnings = intake_files(
        config=config,
        source_paths=source_paths,
        packet_ref=packet_ref,
        agency_short=agency_short,
        copy_mode=args.copy_mode,
        source_note=source_note,
    )
    if not records:
        print("[LOI] Khong luu duoc file nao vao upload_inbox.")
        return 1

    manifest_base = get_directories(config)["upload_manifest"] / (
        f"{date_prefix(config)}__{packet_ref}__manifest"
    )
    csv_path = manifest_base.with_suffix(".csv")
    jsonl_path = manifest_base.with_suffix(".jsonl")
    write_manifest_csv(csv_path, records)
    write_manifest_jsonl(jsonl_path, records)

    summary = {
        "packet_ref": packet_ref,
        "agency_short": agency_short,
        "copy_mode": args.copy_mode,
        "stored_count": len(records),
        "warning_count": len(warnings),
        "config_path": str(Path(args.config).expanduser().as_posix()),
        "manifest_csv": str(csv_path.as_posix()),
        "manifest_jsonl": str(jsonl_path.as_posix()),
        "batch_template": str(get_batch_template_path(config).as_posix()),
        "manual_manifest_template": str(get_manual_manifest_path(config).as_posix()),
    }
    print(json.dumps({"summary": summary, "warnings": warnings}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
