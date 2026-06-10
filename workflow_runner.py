"""
Markdown-driven workflow runner for Supabase.

Usage:
    python workflow_runner.py FLOW_EXAMPLE.md --dry-run
    python workflow_runner.py FLOW_EXAMPLE.md --commit

The script reads a Markdown table, creates/updates companies, records
violations, and queues workflow rows/actions in Supabase.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import traceback
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

try:
    import psycopg2
    import psycopg2.extras
    import psycopg2.sql
except ModuleNotFoundError:  # pragma: no cover - optional in dry-run/monitor mode
    psycopg2 = None  # type: ignore[assignment]
from config.env_paths import DATABASE_ENV_PATH, load_database_env

VALID_SEVERITIES = {"low", "medium", "high", "critical"}
VALID_ACTION_TYPES = {
    "scrape_profile",
    "add_alert",
    "add_violation_notice",
    "add_revocation_decision",
    "add_alert_source",
    "lock_business",
    "unlock_business",
}
REQUIRED_COLUMNS = {"ma_so_dn"}
BACKUP_TABLES = [
    "companies",
    "violations",
    "audit_logs",
    "checkpoints",
    "workflow_documents",
    "batch_jobs",
    "batch_items",
    "portal_actions",
    "workflow_checkpoints",
    "portal_action_logs",
    "portal_snapshots",
    "dead_letters",
]

MSDN_PATTERN = re.compile(r"(?<!\d)(\d{10}(?:-\d{3})?)(?!\d)")

PHASE_LABELS = {
    "phase_1": "Bia ho so + Noi dung ho so",
    "phase_2": "Phieu tiep nhan dau vao",
    "phase_3": "Cua so tra cuu portal",
    "phase_4": "Ban quan tri nghiep vu",
    "phase_5": "Quay nop ho so online",
    "phase_6": "Phong dieu hanh",
}

WorkflowEventHook = Callable[[dict[str, Any]], None]

# PHASE TAG GUIDE (matches master plan + SQL comments):
# - Phase 1 "Bia ho so + Noi dung ho so": company identity/profile sync.
# - Phase 2 "Phieu tiep nhan dau vao": parse/normalize intake and batch rows.
# - Phase 3 "Cua so tra cuu portal": queue portal lookup/submit actions.
# - Phase 4 "Ban quan tri nghiep vu": governance handled mainly in portal_actions.
# - Phase 5 "Quay nop ho so online": submit/upload lifecycle via portal actions/evidence.
# - Phase 6 "Phong dieu hanh": trace, checkpoint, backup, fallback, dead letters.


@dataclass
class ParsedWorkflow:
    metadata: dict[str, str]
    rows: list[dict[str, str]]


def normalize_key(value: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", value.strip().lower()).strip("_")


def normalize_cell(value: str) -> str:
    value = value.strip()
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = value.replace("&vert;", "|")
    return value


def split_md_row(line: str) -> list[str]:
    return [normalize_cell(cell) for cell in line.strip().strip("|").split("|")]


def is_separator_row(line: str) -> bool:
    cells = split_md_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def parse_front_matter(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    if not lines or lines[0].strip() != "---":
        return {}, lines

    metadata: dict[str, str] = {}
    end_index = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_index = index
            break
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[normalize_key(key)] = value.strip().strip('"').strip("'")

    if end_index is None:
        return metadata, lines
    return metadata, lines[end_index + 1 :]


def infer_source_type(path: Path) -> str:
    suffix = path.suffix.lower()
    mapping = {
        ".txt": "text",
        ".log": "text",
        ".md": "markdown",
        ".markdown": "markdown",
        ".csv": "csv",
        ".tsv": "csv",
        ".xlsx": "excel",
        ".xls": "excel",
        ".json": "api",
    }
    return mapping.get(suffix, "manual")


def extract_msdn_list(text: str) -> list[str]:
    seen: set[str] = set()
    results: list[str] = []
    for match in MSDN_PATTERN.findall(text or ""):
        if match in seen:
            continue
        seen.add(match)
        results.append(match)
    return results


def canonical_action_from_row(raw: dict[str, str]) -> str:
    action_type = (raw.get("action_type") or "").strip().lower()
    requested_action = (raw.get("requested_action") or "").strip().lower()
    candidate = action_type or requested_action or "add_violation_notice"
    if candidate not in VALID_ACTION_TYPES:
        return "add_violation_notice"
    return candidate


def parse_csv_workflow(path: Path) -> ParsedWorkflow:
    raw_text = path.read_text(encoding="utf-8-sig")
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    reader = csv.DictReader(raw_text.splitlines(), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError("CSV/TSV khong co header.")

    headers = [normalize_key(field or "") for field in reader.fieldnames]
    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise ValueError("CSV/TSV thieu cot bat buoc: " + ", ".join(sorted(missing)))

    rows: list[dict[str, str]] = []
    row_number = 1
    for source_row in reader:
        row: dict[str, str] = {}
        for field_name, value in source_row.items():
            key = normalize_key(field_name or "")
            row[key] = normalize_cell(value or "")
        if not any(value.strip() for value in row.values()):
            continue
        row["_row_number"] = str(row_number)
        rows.append(row)
        row_number += 1

    if not rows:
        raise ValueError("CSV/TSV khong co dong du lieu hop le.")

    metadata = {
        "job_name": path.stem,
        "source_type": infer_source_type(path),
    }
    return ParsedWorkflow(metadata=metadata, rows=rows)


def parse_xlsx_workflow(path: Path) -> ParsedWorkflow:
    try:
        from openpyxl import load_workbook
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Can openpyxl de doc file Excel. Hay cai openpyxl hoac chuyen sang CSV."
        ) from exc

    workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
    sheet = workbook.active
    values = list(sheet.iter_rows(values_only=True))
    if not values:
        raise ValueError("Excel khong co du lieu.")

    headers = [normalize_key(str(item or "")) for item in values[0]]
    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise ValueError("Excel thieu cot bat buoc: " + ", ".join(sorted(missing)))

    rows: list[dict[str, str]] = []
    row_number = 1
    for row_values in values[1:]:
        row: dict[str, str] = {}
        for idx, value in enumerate(row_values):
            if idx >= len(headers):
                continue
            key = headers[idx]
            if not key:
                continue
            row[key] = normalize_cell(str(value or ""))
        if not any(value.strip() for value in row.values()):
            continue
        row["_row_number"] = str(row_number)
        rows.append(row)
        row_number += 1

    workbook.close()

    if not rows:
        raise ValueError("Excel khong co dong du lieu hop le.")

    metadata = {
        "job_name": path.stem,
        "source_type": infer_source_type(path),
    }
    return ParsedWorkflow(metadata=metadata, rows=rows)


# Phase 2: parse intake sheet (Markdown) into canonical batch rows.
def parse_markdown_workflow(path: Path) -> ParsedWorkflow:
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    metadata, body_lines = parse_front_matter(lines)

    heading = next(
        (line.lstrip("#").strip() for line in body_lines if line.strip().startswith("#")),
        path.stem,
    )
    metadata.setdefault("job_name", heading)
    metadata.setdefault("source_type", infer_source_type(path))

    for index in range(len(body_lines) - 1):
        if not body_lines[index].lstrip().startswith("|"):
            continue
        if not is_separator_row(body_lines[index + 1]):
            continue

        headers = [normalize_key(header) for header in split_md_row(body_lines[index])]
        missing = REQUIRED_COLUMNS - set(headers)
        if missing:
            continue

        rows: list[dict[str, str]] = []
        row_number = 1
        for raw_line in body_lines[index + 2 :]:
            if not raw_line.lstrip().startswith("|"):
                break
            cells = split_md_row(raw_line)
            if len(cells) < len(headers):
                cells += [""] * (len(headers) - len(cells))

            row = dict(zip(headers, cells[: len(headers)]))
            if not any(row.values()):
                continue
            row["_row_number"] = str(row_number)
            rows.append(row)
            row_number += 1

        if rows:
            return ParsedWorkflow(metadata=metadata, rows=rows)

    raise ValueError("Khong tim thay Markdown table hop le. Can cot bat buoc: ma_so_dn.")


def parse_text_workflow(path: Path) -> ParsedWorkflow:
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    matches = extract_msdn_list(text)
    if not matches:
        raise ValueError("Khong tim thay MSDN hop le trong file text.")

    rows: list[dict[str, str]] = []
    for index, msdn in enumerate(matches, start=1):
        rows.append(
            {
                "ma_so_dn": msdn,
                "_row_number": str(index),
            }
        )

    metadata = {
        "job_name": path.stem,
        "source_type": infer_source_type(path),
    }
    return ParsedWorkflow(metadata=metadata, rows=rows)


def parse_input_workflow(path: Path) -> ParsedWorkflow:
    suffix = path.suffix.lower()
    if suffix in {".md", ".markdown"}:
        parsed = parse_markdown_workflow(path)
    elif suffix in {".txt", ".log"}:
        parsed = parse_text_workflow(path)
    elif suffix in {".csv", ".tsv"}:
        parsed = parse_csv_workflow(path)
    elif suffix in {".xlsx", ".xls"}:
        parsed = parse_xlsx_workflow(path)
    else:
        raise ValueError(
            f"Dinh dang file chua duoc ho tro: {path.suffix}. Ho tro: .txt .log .md .csv .tsv .xlsx .xls"
        )

    parsed.metadata.setdefault("source_type", infer_source_type(path))
    parsed.metadata.setdefault("source_ref", str(path.resolve()))
    return parsed


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_db_url() -> str:
    load_database_env()
    db_url = os.getenv("DB_URL", "").strip()
    if (
        not db_url
        or "db.xxxxx" in db_url
        or "[your-password]" in db_url.lower()
        or "your_password_here" in db_url.lower()
    ):
        raise RuntimeError(
            f"DB_URL chua duoc cau hinh. Hay cap nhat file {DATABASE_ENV_PATH} bang Supabase connection string."
        )
    return db_url


def json_default(value: Any) -> str:
    return str(value)


def to_jsonb(value: Any) -> psycopg2.extras.Json:
    return psycopg2.extras.Json(
        value,
        dumps=lambda obj: json.dumps(obj, ensure_ascii=False, default=json_default),
    )


def write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=json_default),
        encoding="utf-8",
    )


def append_trace(trace_path: Path, step: str, status: str, message: str) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    with trace_path.open("a", encoding="utf-8") as file:
        file.write(f"{timestamp}\t{step}\t{status}\t{message}\n")


def emit_event(
    event_hook: WorkflowEventHook | None,
    event_type: str,
    **payload: Any,
) -> None:
    if event_hook is None:
        return
    event = {
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **payload,
    }
    try:
        event_hook(event)
    except Exception:
        # Keep workflow execution safe even if dashboard/collector hooks fail.
        pass


def make_run_id(path: Path) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", path.stem).strip("_") or "workflow"
    return f"{timestamp}_{safe_name}"


# Phase 6: mandatory local backup + trace before mutating Supabase.
def create_preflight_backup(
    path: Path,
    parsed: ParsedWorkflow,
    normalized_rows: list[dict[str, Any]],
    digest: str,
    summary: dict[str, Any],
) -> Path:
    backup_dir = Path("backups") / make_run_id(path)
    backup_dir.mkdir(parents=True, exist_ok=False)
    trace_path = backup_dir / "trace.log"

    append_trace(trace_path, "backup_source", "started", "Creating local preflight backup")
    shutil.copy2(path, backup_dir / path.name)
    write_json(
        backup_dir / "manifest.json",
        {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "source_file": str(path.resolve()),
            "source_file_hash": digest,
            "job_name": parsed.metadata["job_name"],
            "metadata": parsed.metadata,
            "summary": summary,
        },
    )
    write_json(backup_dir / "raw_rows.json", parsed.rows)
    write_json(backup_dir / "normalized_rows.json", normalized_rows)
    append_trace(trace_path, "backup_source", "success", f"Backup directory: {backup_dir}")
    return backup_dir


# Phase 6: snapshot DB tables for rollback/forensics.
def backup_database_tables(
    cur: psycopg2.extensions.cursor,
    backup_dir: Path,
    trace_path: Path,
) -> None:
    db_backup_dir = backup_dir / "db_before"
    db_backup_dir.mkdir(parents=True, exist_ok=True)
    append_trace(trace_path, "backup_database", "started", "Exporting Supabase table snapshots")

    exported_tables: list[dict[str, Any]] = []
    for table_name in BACKUP_TABLES:
        cur.execute("select to_regclass(%s) as table_ref", (f"public.{table_name}",))
        if cur.fetchone()["table_ref"] is None:
            exported_tables.append({"table": table_name, "status": "missing", "rows": 0})
            continue

        cur.execute(
            psycopg2.sql.SQL("select * from {}").format(psycopg2.sql.Identifier(table_name))
        )
        rows = [dict(row) for row in cur.fetchall()]
        write_json(db_backup_dir / f"{table_name}.json", rows)
        exported_tables.append({"table": table_name, "status": "exported", "rows": len(rows)})

    write_json(db_backup_dir / "backup_manifest.json", exported_tables)
    append_trace(
        trace_path, "backup_database", "success", f"Exported {len(exported_tables)} table snapshots"
    )


# Phase 2: normalize incoming row into canonical workflow payload.
def clean_row(raw: dict[str, str]) -> dict[str, Any]:
    ma_so_dn = raw.get("ma_so_dn", "").strip()
    if not ma_so_dn:
        raise ValueError("ma_so_dn khong duoc de trong")

    muc_do = (raw.get("muc_do") or raw.get("severity") or "medium").strip().lower()
    if muc_do not in VALID_SEVERITIES:
        muc_do = "medium"

    action_type = canonical_action_from_row(raw)

    ten_dn = (raw.get("ten_dn") or raw.get("company_name") or ma_so_dn).strip()
    tieu_de = (raw.get("tieu_de") or raw.get("title") or "").strip()
    mo_ta = (raw.get("mo_ta") or raw.get("description") or "").strip()
    source_type = (raw.get("source_type") or "").strip().lower() or "manual"
    source_ref = (raw.get("source_ref") or "").strip()
    requested_action = action_type
    payload_note = (raw.get("payload_note") or raw.get("ghi_chu_payload") or "").strip()

    evidence_files_raw = (
        raw.get("evidence_files") or raw.get("pdf_files") or raw.get("attachments") or ""
    ).strip()
    evidence_files = [
        item.strip() for item in re.split(r"[;,]", evidence_files_raw) if item.strip()
    ]

    legal_representative_data = {
        "full_name": (
            raw.get("legal_full_name") or raw.get("representative_full_name") or ""
        ).strip()
        or None,
        "id_number": (
            raw.get("legal_id_number") or raw.get("representative_id_number") or ""
        ).strip()
        or None,
        "birth_date": (
            raw.get("legal_birth_date") or raw.get("representative_birth_date") or ""
        ).strip()
        or None,
        "gender": (raw.get("legal_gender") or raw.get("representative_gender") or "").strip()
        or None,
        "address": (raw.get("legal_address") or raw.get("representative_address") or "").strip()
        or None,
        "province": (raw.get("legal_province") or raw.get("representative_province") or "").strip()
        or None,
        "district": (raw.get("legal_district") or raw.get("representative_district") or "").strip()
        or None,
        "ward": (raw.get("legal_ward") or raw.get("representative_ward") or "").strip() or None,
    }
    legal_representative_data = {
        key: value for key, value in legal_representative_data.items() if value is not None
    }

    canonical_payload = {
        "ma_so_dn": ma_so_dn,
        "ten_dn": ten_dn,
        "tieu_de": tieu_de,
        "mo_ta": mo_ta,
        "muc_do": muc_do,
        "ma_vi_pham": raw.get("ma_vi_pham") or None,
        "payload_note": payload_note or None,
        "ten_viet_tat": (raw.get("ten_viet_tat") or raw.get("short_name") or "").strip() or None,
        "loai_hinh": (raw.get("loai_hinh") or raw.get("company_type") or "").strip() or None,
        "trang_thai_doanh_nghiep": (
            raw.get("trang_thai_doanh_nghiep") or raw.get("company_status") or ""
        ).strip()
        or None,
        "trang_thai_hau_kiem": (
            raw.get("trang_thai_hau_kiem") or raw.get("post_inspection_status") or ""
        ).strip()
        or None,
        "trang_thai_khoa": (raw.get("trang_thai_khoa") or raw.get("lock_status") or "").strip()
        or None,
        "portal_ma_noi_bo": (raw.get("portal_ma_noi_bo") or raw.get("ma_so_noi_bo") or "").strip()
        or None,
        "legal_representative_data": legal_representative_data or {},
        "extra_fields": {
            key: value
            for key, value in raw.items()
            if key
            not in {
                "_row_number",
                "ma_so_dn",
                "ten_dn",
                "company_name",
                "dia_chi",
                "linh_vuc",
                "ghi_chu",
                "ma_vi_pham",
                "tieu_de",
                "title",
                "mo_ta",
                "description",
                "muc_do",
                "severity",
                "action_type",
                "requested_action",
                "source_type",
                "source_ref",
                "payload_note",
                "ghi_chu_payload",
                "evidence_files",
                "pdf_files",
                "attachments",
                "ten_viet_tat",
                "short_name",
                "loai_hinh",
                "company_type",
                "trang_thai_doanh_nghiep",
                "company_status",
                "trang_thai_hau_kiem",
                "post_inspection_status",
                "trang_thai_khoa",
                "lock_status",
                "portal_ma_noi_bo",
                "ma_so_noi_bo",
                "legal_full_name",
                "representative_full_name",
                "legal_id_number",
                "representative_id_number",
                "legal_birth_date",
                "representative_birth_date",
                "legal_gender",
                "representative_gender",
                "legal_address",
                "representative_address",
                "legal_province",
                "representative_province",
                "legal_district",
                "representative_district",
                "legal_ward",
                "representative_ward",
            }
        },
    }

    return {
        "row_number": int(raw.get("_row_number", "0")),
        "ma_so_dn": ma_so_dn,
        "ten_dn": ten_dn,
        "dia_chi": raw.get("dia_chi") or None,
        "linh_vuc": raw.get("linh_vuc") or None,
        "ghi_chu": raw.get("ghi_chu") or None,
        "ma_vi_pham": raw.get("ma_vi_pham") or None,
        "tieu_de": tieu_de,
        "mo_ta": mo_ta,
        "muc_do": muc_do,
        "action_type": action_type,
        "requested_action": requested_action,
        "source_type": source_type,
        "source_ref": source_ref,
        "evidence_files": evidence_files,
        "canonical_payload": canonical_payload,
    }


# Phase 6: gate check that operational schema is ready.
def ensure_workflow_schema(cur: psycopg2.extensions.cursor) -> None:
    required_tables = [
        "workflow_documents",
        "batch_jobs",
        "batch_items",
        "portal_actions",
        "workflow_checkpoints",
    ]
    cur.execute(
        """
        select table_name
        from information_schema.tables
        where table_schema = 'public' and table_name = any(%s)
        """,
        (required_tables,),
    )
    existing = {row["table_name"] for row in cur.fetchall()}
    missing = sorted(set(required_tables) - existing)
    if missing:
        raise RuntimeError(
            "Supabase workflow schema chua duoc cai. Hay chay supabase_schema.sql. "
            f"Thieu bang: {', '.join(missing)}"
        )


# Phase 2: register source document for intake traceability.
def create_workflow_document(
    cur: psycopg2.extensions.cursor,
    path: Path,
    metadata: dict[str, str],
    digest: str,
) -> str:
    stat = path.stat()
    cur.execute(
        """
        insert into workflow_documents (
            source_type, original_file_name, onedrive_path, file_hash,
            mime_type, file_size, metadata
        )
        values (%s, %s, %s, %s, %s, %s, %s)
        returning id
        """,
        (
            metadata.get("source_type", "manual"),
            path.name,
            str(path.resolve()),
            digest,
            "text/markdown",
            stat.st_size,
            to_jsonb(metadata),
        ),
    )
    return str(cur.fetchone()["id"])


# Phase 2: open one batch run envelope.
def create_batch_job(
    cur: psycopg2.extensions.cursor,
    job_name: str,
    document_id: str,
    total_items: int,
) -> str:
    cur.execute(
        """
        insert into batch_jobs (
            job_name, source_document_id, status, total_items, started_at
        )
        values (%s, %s, 'processing', %s, now())
        returning id
        """,
        (job_name, document_id, total_items),
    )
    return str(cur.fetchone()["id"])


# Phase 6: write checkpoint milestones.
def add_checkpoint(
    cur: psycopg2.extensions.cursor,
    entity_type: str,
    entity_id: str,
    checkpoint: str,
    status: str,
    message: str,
    state_data: dict[str, Any] | None = None,
) -> None:
    cur.execute(
        "select add_workflow_checkpoint(%s, %s, %s, %s, %s, %s)",
        (
            entity_type,
            entity_id,
            checkpoint,
            status,
            message,
            to_jsonb(state_data or {}),
        ),
    )


# Phase 1: upsert enterprise identity master record.
def ensure_company(cur: psycopg2.extensions.cursor, row: dict[str, Any]) -> int:
    cur.execute(
        """
        insert into companies (ma_so_dn, ten_dn, dia_chi, linh_vuc, ghi_chu)
        values (%s, %s, %s, %s, %s)
        on conflict (ma_so_dn) do update
        set ten_dn = excluded.ten_dn,
            dia_chi = coalesce(excluded.dia_chi, companies.dia_chi),
            linh_vuc = coalesce(excluded.linh_vuc, companies.linh_vuc),
            ghi_chu = coalesce(excluded.ghi_chu, companies.ghi_chu)
        returning id
        """,
        (
            row["ma_so_dn"],
            row["ten_dn"],
            row["dia_chi"],
            row["linh_vuc"],
            row["ghi_chu"],
        ),
    )
    return int(cur.fetchone()["id"])


# Legacy bridge: still supports violation records from intake payload.
def create_violation_if_present(
    cur: psycopg2.extensions.cursor,
    company_id: int,
    row: dict[str, Any],
) -> int | None:
    if not row["tieu_de"] and not row["mo_ta"]:
        return None

    title = row["tieu_de"] or row["mo_ta"][:200] or "Imported violation"
    cur.execute(
        """
        insert into violations (
            company_id, ma_vi_pham, tieu_de, mo_ta, muc_do,
            trang_thai, ngay_vi_pham, nguon
        )
        values (%s, %s, %s, %s, %s, 'open', %s, 'api')
        returning id
        """,
        (
            company_id,
            row["ma_vi_pham"],
            title[:200],
            row["mo_ta"] or None,
            row["muc_do"],
            datetime.now(timezone.utc),
        ),
    )
    return int(cur.fetchone()["id"])


# Phase 2: persist one normalized intake row.
def create_batch_item(
    cur: psycopg2.extensions.cursor,
    batch_job_id: str,
    company_id: int,
    raw_row: dict[str, str],
    normalized: dict[str, Any],
    status: str,
) -> str:
    cur.execute(
        """
        insert into batch_items (
            batch_job_id, company_id, row_number, ma_so_dn, ten_dn,
            status, raw_data, normalized_data, started_at, completed_at
        )
        values (%s, %s, %s, %s, %s, %s, %s, %s, now(), now())
        returning id
        """,
        (
            batch_job_id,
            company_id,
            normalized["row_number"],
            normalized["ma_so_dn"],
            normalized["ten_dn"],
            status,
            to_jsonb(raw_row),
            to_jsonb(normalized),
        ),
    )
    return str(cur.fetchone()["id"])


# Phase 3/5: queue portal lookup/submit work ticket.
def create_portal_action(
    cur: psycopg2.extensions.cursor,
    batch_item_id: str,
    company_id: int,
    normalized: dict[str, Any],
    idempotency_key: str,
) -> str:
    payload = {
        "source_type": normalized.get("source_type", "manual"),
        "source_ref": normalized.get("source_ref"),
        "requested_action": normalized.get("requested_action", normalized["action_type"]),
        "payload": normalized.get("canonical_payload", {}),
        "evidence_files": normalized.get("evidence_files", []),
    }
    requires_pdf_upload = bool(normalized.get("evidence_files"))
    cur.execute(
        """
        insert into portal_actions (
            batch_item_id, company_id, action_type, status,
            idempotency_key, portal_ma_so_dn, payload, requires_pdf_upload
        )
        values (%s, %s, %s, 'queued', %s, %s, %s, %s)
        on conflict (idempotency_key) do update
        set batch_item_id = excluded.batch_item_id,
            company_id = excluded.company_id,
            payload = excluded.payload,
            requires_pdf_upload = excluded.requires_pdf_upload
        returning id
        """,
        (
            batch_item_id,
            company_id,
            normalized["action_type"],
            idempotency_key,
            normalized["ma_so_dn"],
            to_jsonb(payload),
            requires_pdf_upload,
        ),
    )
    return str(cur.fetchone()["id"])


# Phase 6: detailed operational trace for each portal action.
def add_portal_action_log(
    cur: psycopg2.extensions.cursor,
    portal_action_id: str,
    checkpoint: str,
    status: str,
    message: str,
    payload: dict[str, Any] | None = None,
) -> None:
    cur.execute(
        """
        insert into portal_action_logs (
            portal_action_id, checkpoint, status, message, request_payload
        )
        values (%s, %s, %s, %s, %s)
        """,
        (
            portal_action_id,
            checkpoint,
            status,
            message,
            to_jsonb(payload or {}),
        ),
    )


# Phase 3/5 safety: prevent duplicate portal actions across retries.
def build_idempotency_key(file_hash: str, row: dict[str, Any]) -> str:
    raw = "|".join(
        [
            file_hash,
            str(row["row_number"]),
            row["ma_so_dn"],
            row["action_type"],
            row["tieu_de"],
            row["ma_vi_pham"] or "",
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# Orchestrator: Phase 2 intake -> Phase 1 identity upsert -> Phase 3 action queue
# with Phase 6 safety controls (backup, trace, checkpoint, fallback).
def run_workflow(
    path: Path,
    dry_run: bool,
    event_hook: WorkflowEventHook | None = None,
) -> dict[str, Any]:
    emit_event(
        event_hook,
        "phase",
        phase_code="phase_2",
        phase_name=PHASE_LABELS["phase_2"],
        status="started",
        progress_pct=5,
        message="Parsing markdown intake",
    )
    parsed = parse_input_workflow(path)
    normalized_rows = [clean_row(row) for row in parsed.rows]
    digest = file_sha256(path)

    summary = {
        "job_name": parsed.metadata["job_name"],
        "file": str(path.resolve()),
        "total_rows": len(normalized_rows),
        "companies": len({row["ma_so_dn"] for row in normalized_rows}),
        "queued_actions": len(normalized_rows) if dry_run else 0,
        "violations": (
            sum(1 for row in normalized_rows if row["tieu_de"] or row["mo_ta"]) if dry_run else 0
        ),
        "dry_run": dry_run,
    }
    emit_event(
        event_hook,
        "progress",
        progress_pct=10,
        total_rows=len(normalized_rows),
        companies=summary["companies"],
        message="Input parsed and normalized",
    )

    if dry_run:
        emit_event(
            event_hook,
            "phase",
            phase_code="phase_2",
            phase_name=PHASE_LABELS["phase_2"],
            status="completed",
            progress_pct=100,
            message="Dry run completed",
        )
        return summary

    if psycopg2 is None:
        raise RuntimeError(
            "psycopg2 is not installed. Run setup.bat or pip install -r requirements.txt."
        )

    db_url = get_db_url()
    emit_event(
        event_hook,
        "phase",
        phase_code="phase_6",
        phase_name=PHASE_LABELS["phase_6"],
        status="started",
        progress_pct=12,
        message="Creating backup and trace",
    )
    backup_dir = create_preflight_backup(path, parsed, normalized_rows, digest, summary)
    trace_path = backup_dir / "trace.log"
    parsed.metadata["backup_dir"] = str(backup_dir.resolve())
    summary["backup_dir"] = str(backup_dir.resolve())
    summary["trace_log"] = str(trace_path.resolve())

    conn = psycopg2.connect(db_url, cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        with conn:
            with conn.cursor() as cur:
                append_trace(trace_path, "connect_database", "success", "Connected to Supabase")
                emit_event(
                    event_hook,
                    "checkpoint",
                    phase_code="phase_6",
                    checkpoint="connect_database",
                    status="success",
                    progress_pct=16,
                )
                ensure_workflow_schema(cur)
                append_trace(
                    trace_path, "check_schema", "success", "Required workflow schema exists"
                )
                emit_event(
                    event_hook,
                    "checkpoint",
                    phase_code="phase_6",
                    checkpoint="check_schema",
                    status="success",
                    progress_pct=18,
                )
                backup_database_tables(cur, backup_dir, trace_path)
                emit_event(
                    event_hook,
                    "checkpoint",
                    phase_code="phase_6",
                    checkpoint="backup_database",
                    status="success",
                    progress_pct=22,
                )

                document_id = create_workflow_document(cur, path, parsed.metadata, digest)
                append_trace(
                    trace_path,
                    "workflow_document",
                    "success",
                    f"Created workflow_document {document_id}",
                )
                batch_job_id = create_batch_job(
                    cur,
                    parsed.metadata["job_name"],
                    document_id,
                    len(normalized_rows),
                )
                append_trace(
                    trace_path, "batch_job", "success", f"Created batch_job {batch_job_id}"
                )
                emit_event(
                    event_hook,
                    "phase",
                    phase_code="phase_2",
                    phase_name=PHASE_LABELS["phase_2"],
                    status="completed",
                    progress_pct=25,
                    message="Batch envelope created",
                )
                add_checkpoint(
                    cur,
                    "batch_job",
                    batch_job_id,
                    "read_markdown",
                    "success",
                    "Markdown file parsed",
                    {"file_hash": digest, "rows": len(normalized_rows)},
                )
                append_trace(
                    trace_path, "checkpoint", "success", "Batch job read_markdown checkpoint saved"
                )
                emit_event(
                    event_hook,
                    "checkpoint",
                    phase_code="phase_6",
                    checkpoint="read_markdown",
                    status="success",
                    progress_pct=28,
                )

                success_count = 0
                failed_count = 0
                total_rows = max(len(normalized_rows), 1)
                emit_event(
                    event_hook,
                    "phase",
                    phase_code="phase_1",
                    phase_name=PHASE_LABELS["phase_1"],
                    status="started",
                    progress_pct=30,
                    message="Upserting companies",
                )
                emit_event(
                    event_hook,
                    "phase",
                    phase_code="phase_3",
                    phase_name=PHASE_LABELS["phase_3"],
                    status="started",
                    progress_pct=32,
                    message="Queueing portal actions",
                )
                for index, (raw_row, normalized) in enumerate(
                    zip(parsed.rows, normalized_rows), start=1
                ):
                    cur.execute("savepoint row_import")
                    try:
                        row_label = (
                            f"row={normalized['row_number']} ma_so_dn={normalized['ma_so_dn']}"
                        )
                        append_trace(trace_path, "row_import", "started", row_label)
                        company_id = ensure_company(cur, normalized)
                        violation_id = create_violation_if_present(cur, company_id, normalized)
                        if violation_id:
                            summary["violations"] += 1

                        batch_item_id = create_batch_item(
                            cur,
                            batch_job_id,
                            company_id,
                            raw_row,
                            normalized,
                            "supabase_success",
                        )
                        add_checkpoint(
                            cur,
                            "batch_item",
                            batch_item_id,
                            "write_supabase",
                            "success",
                            "Company and violation data saved",
                            {"company_id": company_id, "violation_id": violation_id},
                        )

                        action_id = create_portal_action(
                            cur,
                            batch_item_id,
                            company_id,
                            normalized,
                            build_idempotency_key(digest, normalized),
                        )
                        add_checkpoint(
                            cur,
                            "portal_action",
                            action_id,
                            "queued",
                            "success",
                            "Portal action queued",
                            {"batch_item_id": batch_item_id},
                        )
                        add_portal_action_log(
                            cur,
                            action_id,
                            "queued",
                            "info",
                            "Portal action created from Markdown workflow",
                            {
                                "batch_item_id": batch_item_id,
                                "company_id": company_id,
                                "violation_id": violation_id,
                            },
                        )
                        success_count += 1
                        summary["queued_actions"] += 1
                        row_progress = 30 + int((index / total_rows) * 60)
                        emit_event(
                            event_hook,
                            "row_result",
                            phase_code="phase_3",
                            row_number=normalized["row_number"],
                            ma_so_dn=normalized["ma_so_dn"],
                            status="success",
                            company_id=company_id,
                            violation_id=violation_id,
                            action_id=action_id,
                            progress_pct=row_progress,
                            success_items=success_count,
                            failed_items=failed_count,
                            total_rows=total_rows,
                        )
                        append_trace(
                            trace_path,
                            "row_import",
                            "success",
                            f"{row_label} company_id={company_id} violation_id={violation_id} action_id={action_id}",
                        )
                        cur.execute("release savepoint row_import")
                    except Exception as exc:
                        cur.execute("rollback to savepoint row_import")
                        failed_count += 1
                        error_detail = traceback.format_exc()
                        append_trace(
                            trace_path,
                            "row_import",
                            "failed",
                            f"row={normalized.get('row_number')} ma_so_dn={normalized.get('ma_so_dn')} error={exc}\n{error_detail}",
                        )
                        cur.execute(
                            """
                            insert into dead_letters(entity_type, entity_id, reason, payload, last_error)
                            values ('batch_item', gen_random_uuid(), 'row_import_failed', %s, %s)
                            """,
                            (
                                to_jsonb({"raw": raw_row, "normalized": normalized}),
                                f"{exc}\n{error_detail}",
                            ),
                        )
                        row_progress = 30 + int((index / total_rows) * 60)
                        emit_event(
                            event_hook,
                            "row_result",
                            phase_code="phase_6",
                            row_number=normalized.get("row_number"),
                            ma_so_dn=normalized.get("ma_so_dn"),
                            status="failed",
                            error=str(exc),
                            progress_pct=row_progress,
                            success_items=success_count,
                            failed_items=failed_count,
                            total_rows=total_rows,
                        )
                        cur.execute("release savepoint row_import")

                final_status = "completed" if failed_count == 0 else "partial_success"
                cur.execute(
                    """
                    update batch_jobs
                    set status = %s,
                        success_items = %s,
                        failed_items = %s,
                        completed_at = now()
                    where id = %s
                    """,
                    (final_status, success_count, failed_count, batch_job_id),
                )
                add_checkpoint(
                    cur,
                    "batch_job",
                    batch_job_id,
                    "completed",
                    "success" if failed_count == 0 else "failed",
                    f"Imported {success_count} rows, failed {failed_count} rows",
                    {"success_items": success_count, "failed_items": failed_count},
                )
                append_trace(
                    trace_path,
                    "batch_job",
                    final_status,
                    f"Imported {success_count} rows, failed {failed_count} rows",
                )
                summary["batch_job_id"] = batch_job_id
                summary["workflow_document_id"] = document_id
                summary["failed_rows"] = failed_count
                emit_event(
                    event_hook,
                    "phase",
                    phase_code="phase_6",
                    phase_name=PHASE_LABELS["phase_6"],
                    status="completed" if failed_count == 0 else "partial_success",
                    progress_pct=100,
                    message=f"Imported {success_count} rows, failed {failed_count}",
                )
                emit_event(
                    event_hook,
                    "summary",
                    **summary,
                )
        return summary
    except Exception as exc:
        append_trace(trace_path, "workflow", "failed", str(exc))
        emit_event(
            event_hook,
            "error",
            phase_code="phase_6",
            progress_pct=100,
            message=str(exc),
        )
        raise
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a Supabase workflow from Markdown.")
    parser.add_argument("markdown_file", type=Path, help="Path to the Markdown workflow file.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--dry-run", action="store_true", help="Parse only; do not write to Supabase."
    )
    mode.add_argument("--commit", action="store_true", help="Write parsed workflow to Supabase.")
    args = parser.parse_args()

    path = args.markdown_file.resolve()
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2

    dry_run = not args.commit
    try:
        summary = run_workflow(path, dry_run=dry_run)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
    if dry_run:
        print("Dry run only. Add --commit to write to Supabase.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
