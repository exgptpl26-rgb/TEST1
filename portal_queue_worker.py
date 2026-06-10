"""
Portal queue worker (Phase 3) for Supabase portal_actions.

This worker consumes queued portal actions, writes profile/history mirrors,
and enforces trace/checkpoint/fallback/dead-letter safety.

Usage:
    python portal_queue_worker.py --once --limit 20
    python portal_queue_worker.py --loop --interval 15 --limit 20
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import psycopg2
    import psycopg2.extras
except ModuleNotFoundError:  # pragma: no cover - optional when env is not set up yet
    psycopg2 = None  # type: ignore[assignment]
from config.env_paths import DATABASE_ENV_PATH, load_database_env

SUPPORTED_ACTION_TYPES = {
    "scrape_profile",
    "add_alert",
    "add_violation_notice",
    "add_revocation_decision",
    "add_alert_source",
    "lock_business",
    "unlock_business",
}

ACTION_TO_HISTORY_TYPE = {
    "scrape_profile": "profile",
    "add_alert": "alert",
    "add_violation_notice": "violation_notice",
    "add_revocation_decision": "revocation",
    "add_alert_source": "source_data",
    "lock_business": "status",
    "unlock_business": "status",
}

REQUIRED_TABLES = [
    "portal_actions",
    "portal_action_logs",
    "workflow_checkpoints",
    "companies",
    "company_portal_profiles",
    "enterprise_history_logs",
    "portal_evidence_uploads",
    "dead_letters",
]


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def json_default(value: Any) -> str:
    return str(value)


def to_jsonb(value: Any) -> psycopg2.extras.Json:
    return psycopg2.extras.Json(
        value,
        dumps=lambda obj: json.dumps(obj, ensure_ascii=False, default=json_default),
    )


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=json_default),
        encoding="utf-8",
    )


def append_trace(trace_path: Path, step: str, status: str, message: str) -> None:
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    with trace_path.open("a", encoding="utf-8") as file:
        file.write(f"{now_utc_iso()}\t{step}\t{status}\t{message}\n")


def safe_name(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", value).strip("_") or "worker"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect_evidence_type(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return "pdf"
    if suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
        return "image"
    if suffix in {".html", ".htm"}:
        return "html"
    if suffix in {".zip", ".trace"}:
        return "trace"
    if suffix in {".mp4", ".mov", ".avi"}:
        return "video"
    return "other"


def resolve_local_path(raw_path: str) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    return (Path.cwd() / candidate).resolve()


def get_db_url() -> str:
    load_database_env()
    db_url = normalize_text(os.getenv("DB_URL"))
    if (
        not db_url
        or "db.xxxxx" in db_url
        or "[your-password]" in db_url.lower()
        or "your_password_here" in db_url.lower()
    ):
        raise RuntimeError(
            f"DB_URL is not configured. Update {DATABASE_ENV_PATH} with real Supabase connection."
        )
    return db_url


def create_run_dir(worker_id: str, limit: int, action_types: list[str]) -> tuple[Path, Path]:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = Path("backups") / "portal_worker" / f"{stamp}_{safe_name(worker_id)}"
    run_dir.mkdir(parents=True, exist_ok=False)
    trace_path = run_dir / "trace.log"
    write_json(
        run_dir / "run_manifest.json",
        {
            "run_id": run_dir.name,
            "worker_id": worker_id,
            "started_at": now_utc_iso(),
            "limit": limit,
            "action_types": action_types,
            "safety_contract": {
                "trace_log": True,
                "checkpoint": True,
                "fallback": True,
                "backup": True,
            },
        },
    )
    append_trace(trace_path, "worker_boot", "success", f"run_dir={run_dir}")
    return run_dir, trace_path


def ensure_worker_schema(cur: psycopg2.extensions.cursor) -> None:
    cur.execute(
        """
        select table_name
        from information_schema.tables
        where table_schema = 'public' and table_name = any(%s)
        """,
        (REQUIRED_TABLES,),
    )
    existing = {row["table_name"] for row in cur.fetchall()}
    missing = sorted(set(REQUIRED_TABLES) - existing)
    if missing:
        raise RuntimeError(
            "Worker schema is not ready. Run supabase_schema.sql first. Missing tables: "
            + ", ".join(missing)
        )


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


def add_action_log(
    cur: psycopg2.extensions.cursor,
    action_id: str,
    checkpoint: str,
    status: str,
    message: str,
    request_payload: dict[str, Any] | None = None,
    response_payload: dict[str, Any] | None = None,
    error_stack: str | None = None,
) -> None:
    cur.execute(
        """
        insert into portal_action_logs (
            portal_action_id, checkpoint, status, message,
            request_payload, response_payload, error_stack
        )
        values (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            action_id,
            checkpoint,
            status,
            message,
            to_jsonb(request_payload or {}),
            to_jsonb(response_payload or {}),
            error_stack,
        ),
    )


def backup_action_context(
    cur: psycopg2.extensions.cursor,
    run_dir: Path,
    action_row: dict[str, Any],
) -> None:
    action_id = str(action_row["id"])
    company_id = int(action_row["company_id"])

    cur.execute("select * from companies where id = %s", (company_id,))
    company_row = cur.fetchone()

    cur.execute(
        "select * from company_portal_profiles where company_id = %s",
        (company_id,),
    )
    profile_row = cur.fetchone()

    payload = {
        "captured_at": now_utc_iso(),
        "portal_action": action_row,
        "company": company_row,
        "existing_profile": profile_row,
    }
    write_json(run_dir / "action_context" / f"{action_id}.json", payload)


def register_evidence_uploads(
    cur: psycopg2.extensions.cursor,
    action_row: dict[str, Any],
    payload_root: dict[str, Any],
) -> list[dict[str, Any]]:
    evidence_files = payload_root.get("evidence_files") or []
    if not isinstance(evidence_files, list):
        evidence_files = []

    uploads: list[dict[str, Any]] = []
    for raw_path in evidence_files:
        local_path = resolve_local_path(normalize_text(raw_path))
        if not local_path.exists() or not local_path.is_file():
            raise FileNotFoundError(f"Evidence file not found: {local_path}")

        file_hash = file_sha256(local_path)
        evidence_type = detect_evidence_type(local_path)
        cur.execute(
            """
            select *
            from portal_evidence_uploads
            where portal_action_id = %s and local_path = %s
            order by created_at desc
            limit 1
            """,
            (action_row["id"], str(local_path)),
        )
        existing = cur.fetchone()
        if existing:
            uploads.append(dict(existing))
            continue

        cur.execute(
            """
            insert into portal_evidence_uploads (
                portal_action_id, company_id, evidence_type, required_for_action,
                local_path, file_hash, upload_status, portal_file_name
            )
            values (%s, %s, %s, true, %s, %s, 'registered', %s)
            returning *
            """,
            (
                action_row["id"],
                action_row["company_id"],
                evidence_type,
                str(local_path),
                file_hash,
                local_path.name,
            ),
        )
        uploads.append(dict(cur.fetchone()))
    return uploads


def backup_evidence_upload(
    cur: psycopg2.extensions.cursor,
    run_dir: Path,
    upload_row: dict[str, Any],
) -> dict[str, Any]:
    local_path = Path(str(upload_row["local_path"]))
    evidence_dir = run_dir / "evidence_backup" / str(upload_row["portal_action_id"])
    evidence_dir.mkdir(parents=True, exist_ok=True)
    backup_path = evidence_dir / local_path.name
    shutil.copy2(local_path, backup_path)
    backup_hash = file_sha256(backup_path)
    cur.execute(
        """
        update portal_evidence_uploads
        set upload_status = 'local_backed_up',
            storage_bucket = %s,
            storage_path = %s,
            file_hash = %s,
            last_error = null
        where id = %s
        returning *
        """,
        ("local_backup", str(backup_path), backup_hash, upload_row["id"]),
    )
    return dict(cur.fetchone())


def upload_evidence_to_portal(
    cur: psycopg2.extensions.cursor,
    upload_row: dict[str, Any],
) -> dict[str, Any]:
    cur.execute(
        """
        update portal_evidence_uploads
        set upload_status = 'portal_uploading',
            last_error = null
        where id = %s
        returning *
        """,
        (upload_row["id"],),
    )
    cur.fetchone()

    portal_response = {
        "mock_mode": True,
        "uploaded_file_name": Path(str(upload_row["local_path"])).name,
        "portal_file_ref": f"portal://{upload_row['portal_action_id']}/{upload_row['id']}",
        "uploaded_at": now_utc_iso(),
    }
    cur.execute(
        """
        update portal_evidence_uploads
        set upload_status = 'portal_uploaded',
            portal_response = %s,
            uploaded_at = now(),
            last_error = null
        where id = %s
        returning *
        """,
        (to_jsonb(portal_response), upload_row["id"]),
    )
    return dict(cur.fetchone())


def verify_evidence_upload(
    cur: psycopg2.extensions.cursor,
    upload_row: dict[str, Any],
) -> dict[str, Any]:
    portal_response = dict(upload_row.get("portal_response") or {})
    portal_response["verified_at"] = now_utc_iso()
    cur.execute(
        """
        update portal_evidence_uploads
        set upload_status = 'verified',
            portal_response = %s,
            verified_at = now(),
            last_error = null
        where id = %s
        returning *
        """,
        (to_jsonb(portal_response), upload_row["id"]),
    )
    return dict(cur.fetchone())


def fetch_and_lock_actions(
    cur: psycopg2.extensions.cursor,
    worker_id: str,
    limit: int,
    action_types: list[str],
    include_needs_review: bool,
) -> list[dict[str, Any]]:
    statuses = ["queued", "retrying"]
    if include_needs_review:
        statuses.append("needs_review")

    if action_types:
        cur.execute(
            """
            with picked as (
                select pa.id
                from portal_actions pa
                where pa.status = any(%s)
                  and pa.action_type = any(%s)
                order by pa.created_at
                for update skip locked
                limit %s
            )
            update portal_actions pa
            set status = 'locked',
                locked_by = %s,
                locked_at = now(),
                started_at = coalesce(pa.started_at, now()),
                attempt_count = coalesce(pa.attempt_count, 0) + 1
            from picked
            where pa.id = picked.id
            returning pa.*
            """,
            (statuses, action_types, limit, worker_id),
        )
    else:
        cur.execute(
            """
            with picked as (
                select pa.id
                from portal_actions pa
                where pa.status = any(%s)
                order by pa.created_at
                for update skip locked
                limit %s
            )
            update portal_actions pa
            set status = 'locked',
                locked_by = %s,
                locked_at = now(),
                started_at = coalesce(pa.started_at, now()),
                attempt_count = coalesce(pa.attempt_count, 0) + 1
            from picked
            where pa.id = picked.id
            returning pa.*
            """,
            (statuses, limit, worker_id),
        )
    return [dict(row) for row in cur.fetchall()]


def parse_action_payload(action_row: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    payload_root = action_row.get("payload") or {}
    if not isinstance(payload_root, dict):
        raise ValueError("portal_actions.payload must be a JSON object")
    canonical = payload_root.get("payload") or {}
    if not isinstance(canonical, dict):
        canonical = {}
    return payload_root, canonical


def build_profile_material(
    action_row: dict[str, Any],
    payload_root: dict[str, Any],
    canonical: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    ma_so_dn = normalize_text(action_row.get("portal_ma_so_dn")) or normalize_text(
        canonical.get("ma_so_dn")
    )
    if not ma_so_dn:
        raise ValueError("Missing ma_so_dn for portal profile sync")

    ten_dn = normalize_text(canonical.get("ten_dn")) or ma_so_dn
    legal_data = canonical.get("legal_representative_data")
    if not isinstance(legal_data, dict):
        legal_data = {}

    profile = {
        "portal_ma_so_dn": ma_so_dn,
        "portal_ma_noi_bo": normalize_text(action_row.get("portal_ma_noi_bo")) or None,
        "ten_dn": ten_dn,
        "ten_viet_tat": normalize_text(canonical.get("ten_viet_tat")) or None,
        "loai_hinh": normalize_text(canonical.get("loai_hinh")) or None,
        "trang_thai_doanh_nghiep": normalize_text(canonical.get("trang_thai_doanh_nghiep"))
        or "dang_hoat_dong",
        "trang_thai_hau_kiem": normalize_text(canonical.get("trang_thai_hau_kiem")) or "normal",
        "trang_thai_khoa": normalize_text(canonical.get("trang_thai_khoa")) or "unlocked",
        "legal_representative_data": legal_data,
    }

    raw_data = {
        "source": "portal_queue_worker_mock",
        "action_id": str(action_row["id"]),
        "captured_at": now_utc_iso(),
        "payload_root": payload_root,
    }
    normalized_data = {
        "ma_so_dn": profile["portal_ma_so_dn"],
        "ten_dn": profile["ten_dn"],
        "requested_action": payload_root.get("requested_action"),
        "source_type": payload_root.get("source_type"),
        "source_ref": payload_root.get("source_ref"),
    }
    return profile, raw_data, normalized_data


def upsert_company_profile(
    cur: psycopg2.extensions.cursor,
    action_row: dict[str, Any],
    profile: dict[str, Any],
    raw_data: dict[str, Any],
    normalized_data: dict[str, Any],
) -> str:
    cur.execute(
        """
        insert into company_portal_profiles (
            company_id, portal_ma_so_dn, portal_ma_noi_bo,
            ten_dn, ten_viet_tat, loai_hinh,
            trang_thai_doanh_nghiep, trang_thai_hau_kiem, trang_thai_khoa,
            legal_representative_data, raw_data, normalized_data,
            synced_by_action_id, synced_at
        )
        values (
            %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s,
            %s, now()
        )
        on conflict (company_id) do update
        set portal_ma_so_dn = excluded.portal_ma_so_dn,
            portal_ma_noi_bo = coalesce(excluded.portal_ma_noi_bo, company_portal_profiles.portal_ma_noi_bo),
            ten_dn = excluded.ten_dn,
            ten_viet_tat = coalesce(excluded.ten_viet_tat, company_portal_profiles.ten_viet_tat),
            loai_hinh = coalesce(excluded.loai_hinh, company_portal_profiles.loai_hinh),
            trang_thai_doanh_nghiep = excluded.trang_thai_doanh_nghiep,
            trang_thai_hau_kiem = excluded.trang_thai_hau_kiem,
            trang_thai_khoa = excluded.trang_thai_khoa,
            legal_representative_data = excluded.legal_representative_data,
            raw_data = excluded.raw_data,
            normalized_data = excluded.normalized_data,
            synced_by_action_id = excluded.synced_by_action_id,
            synced_at = now()
        returning id
        """,
        (
            action_row["company_id"],
            profile["portal_ma_so_dn"],
            profile["portal_ma_noi_bo"],
            profile["ten_dn"],
            profile["ten_viet_tat"],
            profile["loai_hinh"],
            profile["trang_thai_doanh_nghiep"],
            profile["trang_thai_hau_kiem"],
            profile["trang_thai_khoa"],
            to_jsonb(profile["legal_representative_data"]),
            to_jsonb(raw_data),
            to_jsonb(normalized_data),
            action_row["id"],
        ),
    )
    profile_id = str(cur.fetchone()["id"])

    cur.execute(
        """
        update companies
        set source = 'portal',
            portal_ma_noi_bo = coalesce(%s, portal_ma_noi_bo),
            portal_last_synced_at = now(),
            portal_sync_status = 'synced'
        where id = %s
        """,
        (profile["portal_ma_noi_bo"], action_row["company_id"]),
    )
    return profile_id


def build_event_hash(
    company_id: int,
    history_type: str,
    event_title: str,
    event_status: str,
    action_id: str,
) -> str:
    raw = "|".join([str(company_id), history_type, event_title, event_status, action_id])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def upsert_history_log(
    cur: psycopg2.extensions.cursor,
    action_row: dict[str, Any],
    payload_root: dict[str, Any],
    canonical: dict[str, Any],
) -> str:
    history_type = ACTION_TO_HISTORY_TYPE.get(
        normalize_text(action_row.get("action_type")), "other"
    )
    event_title = (
        normalize_text(canonical.get("tieu_de")) or f"Action {action_row.get('action_type')}"
    )
    event_status = "synced"
    event_hash = build_event_hash(
        company_id=int(action_row["company_id"]),
        history_type=history_type,
        event_title=event_title,
        event_status=event_status,
        action_id=str(action_row["id"]),
    )

    raw_data = {
        "source": "portal_queue_worker_mock",
        "action_id": str(action_row["id"]),
        "payload_root": payload_root,
    }
    normalized_data = {
        "history_type": history_type,
        "event_title": event_title,
        "requested_action": payload_root.get("requested_action"),
        "source_type": payload_root.get("source_type"),
        "source_ref": payload_root.get("source_ref"),
    }

    cur.execute(
        """
        insert into enterprise_history_logs (
            company_id, portal_action_id, history_type,
            event_hash, event_title, event_status, event_at,
            raw_data, normalized_data
        )
        values (%s, %s, %s, %s, %s, %s, now(), %s, %s)
        on conflict (company_id, history_type, event_hash) where event_hash is not null
        do update set
            portal_action_id = excluded.portal_action_id,
            event_title = excluded.event_title,
            event_status = excluded.event_status,
            event_at = excluded.event_at,
            raw_data = excluded.raw_data,
            normalized_data = excluded.normalized_data
        returning id
        """,
        (
            action_row["company_id"],
            action_row["id"],
            history_type,
            event_hash,
            event_title,
            event_status,
            to_jsonb(raw_data),
            to_jsonb(normalized_data),
        ),
    )
    return str(cur.fetchone()["id"])


def mark_action_success(
    cur: psycopg2.extensions.cursor,
    action_id: str,
    response_payload: dict[str, Any],
) -> None:
    cur.execute(
        """
        update portal_actions
        set status = 'success',
            last_error = null,
            verification_status = 'verified',
            verification_data = %s,
            portal_history_synced_at = now(),
            completed_at = now(),
            locked_by = null,
            locked_at = null
        where id = %s
        """,
        (to_jsonb(response_payload), action_id),
    )


def mark_action_failure(
    cur: psycopg2.extensions.cursor,
    action_row: dict[str, Any],
    error_text: str,
) -> str:
    attempt_count = int(action_row.get("attempt_count") or 0)
    max_attempts = int(action_row.get("max_attempts") or 5)
    business_error = isinstance(error_text, str) and error_text.lower().startswith("missing")

    if business_error or attempt_count >= max_attempts:
        next_status = "needs_review"
    else:
        next_status = "retrying"

    verification_status = "needs_review" if next_status == "needs_review" else "verify_failed"

    cur.execute(
        """
        update portal_actions
        set status = %s,
            last_error = %s,
            verification_status = %s,
            completed_at = case when %s = 'needs_review' then now() else completed_at end,
            locked_by = null,
            locked_at = null
        where id = %s
        """,
        (next_status, error_text[:2000], verification_status, next_status, action_row["id"]),
    )

    if next_status == "needs_review":
        cur.execute(
            """
            insert into dead_letters (entity_type, entity_id, reason, payload, last_error)
            values ('portal_action', %s, %s, %s, %s)
            """,
            (
                action_row["id"],
                "max_attempts_exceeded_or_business_error",
                to_jsonb({"action_id": str(action_row["id"]), "status": next_status}),
                error_text[:2000],
            ),
        )

    return next_status


def process_one_action(
    cur: psycopg2.extensions.cursor,
    run_dir: Path,
    trace_path: Path,
    action_row: dict[str, Any],
) -> dict[str, Any]:
    action_id = str(action_row["id"])
    action_type = normalize_text(action_row.get("action_type")).lower()

    add_checkpoint(
        cur,
        "portal_action",
        action_id,
        "portal_lookup_started",
        "started",
        "Portal lookup worker started action",
        {"action_type": action_type},
    )
    add_action_log(
        cur,
        action_id,
        "portal_lookup_started",
        "started",
        "Worker locked action and started processing",
        {"action_type": action_type},
    )
    append_trace(
        trace_path, "action_start", "success", f"action_id={action_id} action_type={action_type}"
    )

    backup_action_context(cur, run_dir, action_row)

    if action_type not in SUPPORTED_ACTION_TYPES:
        raise ValueError(f"Unsupported action_type: {action_type}")

    payload_root, canonical = parse_action_payload(action_row)
    evidence_uploads: list[dict[str, Any]] = []
    if action_row.get("requires_pdf_upload") or payload_root.get("evidence_files"):
        evidence_uploads = register_evidence_uploads(cur, action_row, payload_root)
        for upload_row in evidence_uploads:
            upload_id = str(upload_row["id"])
            add_checkpoint(
                cur,
                "portal_evidence_upload",
                upload_row["id"],
                "pdf_upload_registered",
                "success",
                "Evidence file registered for upload",
                {"portal_action_id": action_id, "local_path": upload_row["local_path"]},
            )
            add_action_log(
                cur,
                action_id,
                "pdf_upload_registered",
                "success",
                "Evidence upload item registered",
                {"upload_id": upload_id, "local_path": upload_row["local_path"]},
            )
            backed_up = backup_evidence_upload(cur, run_dir, upload_row)
            add_checkpoint(
                cur,
                "portal_evidence_upload",
                backed_up["id"],
                "preflight_backup_done",
                "success",
                "Evidence file backed up locally",
                {"backup_path": backed_up["storage_path"]},
            )
            add_checkpoint(
                cur,
                "portal_evidence_upload",
                backed_up["id"],
                "pdf_upload_started",
                "started",
                "Evidence upload started",
                {"evidence_type": backed_up["evidence_type"]},
            )
            uploaded = upload_evidence_to_portal(cur, backed_up)
            add_checkpoint(
                cur,
                "portal_evidence_upload",
                uploaded["id"],
                "pdf_upload_success",
                "success",
                "Evidence upload completed",
                {"portal_response": uploaded["portal_response"]},
            )
            verified = verify_evidence_upload(cur, uploaded)
            add_checkpoint(
                cur,
                "portal_evidence_upload",
                verified["id"],
                "portal_submit_verified",
                "success",
                "Evidence upload verified",
                {"verified_at": str(verified["verified_at"])},
            )
            append_trace(
                trace_path,
                "evidence_upload",
                "success",
                f"action_id={action_id} upload_id={upload_id} local_path={verified['local_path']}",
            )

    profile_id = ""
    if action_type == "scrape_profile":
        profile, raw_data, normalized_data = build_profile_material(
            action_row, payload_root, canonical
        )
        profile_id = upsert_company_profile(cur, action_row, profile, raw_data, normalized_data)
        add_checkpoint(
            cur,
            "company_portal_profile",
            profile_id,
            "portal_profile_scraped",
            "success",
            "Company portal profile synced",
            {"action_id": action_id, "portal_ma_so_dn": profile["portal_ma_so_dn"]},
        )
        add_action_log(
            cur,
            action_id,
            "portal_profile_scraped",
            "success",
            "Profile mirror upserted",
            {"profile_id": profile_id},
            {"portal_ma_so_dn": profile["portal_ma_so_dn"]},
        )
        append_trace(
            trace_path, "profile_sync", "success", f"action_id={action_id} profile_id={profile_id}"
        )

    history_id = upsert_history_log(cur, action_row, payload_root, canonical)
    add_checkpoint(
        cur,
        "enterprise_history_log",
        history_id,
        "portal_history_scraped",
        "success",
        "History mirror synced",
        {"action_id": action_id},
    )
    add_action_log(
        cur,
        action_id,
        "portal_history_scraped",
        "success",
        "Enterprise history upserted",
        {"history_id": history_id},
    )
    append_trace(
        trace_path, "history_sync", "success", f"action_id={action_id} history_id={history_id}"
    )

    response_payload = {
        "worker": "portal_queue_worker",
        "processed_at": now_utc_iso(),
        "action_type": action_type,
        "profile_synced": bool(profile_id),
        "history_synced": True,
        "evidence_upload_count": len(evidence_uploads),
        "evidence_uploaded": bool(evidence_uploads),
    }
    mark_action_success(cur, action_id, response_payload)
    add_checkpoint(
        cur,
        "portal_action",
        action_id,
        "supabase_mirror_written",
        "success",
        "Portal profile/history mirrored into Supabase",
        response_payload,
    )
    add_checkpoint(
        cur,
        "portal_action",
        action_id,
        "portal_lookup_success",
        "success",
        "Portal action completed",
        response_payload,
    )
    add_action_log(
        cur,
        action_id,
        "portal_lookup_success",
        "success",
        "Action completed successfully",
        payload_root,
        response_payload,
    )
    append_trace(trace_path, "action_complete", "success", f"action_id={action_id}")

    return {
        "action_id": action_id,
        "status": "success",
        "profile_id": profile_id or None,
        "history_id": history_id,
    }


def run_once(
    conn: psycopg2.extensions.connection,
    run_dir: Path,
    trace_path: Path,
    worker_id: str,
    limit: int,
    action_types: list[str],
    include_needs_review: bool,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    summary = {"picked": 0, "success": 0, "retrying": 0, "needs_review": 0}

    with conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            ensure_worker_schema(cur)
            actions = fetch_and_lock_actions(
                cur,
                worker_id=worker_id,
                limit=limit,
                action_types=action_types,
                include_needs_review=include_needs_review,
            )
            summary["picked"] = len(actions)
            write_json(run_dir / "actions_picked.json", actions)
            append_trace(trace_path, "fetch_actions", "success", f"picked={len(actions)}")

            for action_row in actions:
                action_id = str(action_row["id"])
                cur.execute("savepoint action_unit")
                try:
                    result = process_one_action(cur, run_dir, trace_path, action_row)
                    summary["success"] += 1
                    results.append(result)
                    cur.execute("release savepoint action_unit")
                except Exception as exc:
                    cur.execute("rollback to savepoint action_unit")
                    error_text = str(exc)
                    next_status = mark_action_failure(cur, action_row, error_text)
                    add_checkpoint(
                        cur,
                        "portal_action",
                        action_id,
                        "portal_lookup_failed",
                        "failed",
                        error_text[:500],
                        {"next_status": next_status},
                    )
                    add_action_log(
                        cur,
                        action_id,
                        "portal_lookup_failed",
                        "failed",
                        "Action failed and moved to fallback state",
                        {"action_type": action_row.get("action_type")},
                        {"next_status": next_status},
                        error_stack=error_text[:4000],
                    )
                    if next_status == "retrying":
                        summary["retrying"] += 1
                    elif next_status == "needs_review":
                        summary["needs_review"] += 1
                    append_trace(
                        trace_path,
                        "action_failed",
                        next_status,
                        f"action_id={action_id} error={error_text}",
                    )
                    results.append(
                        {
                            "action_id": action_id,
                            "status": next_status,
                            "error": error_text,
                        }
                    )
                    cur.execute("release savepoint action_unit")

    write_json(run_dir / "actions_result.json", results)
    return {"summary": summary, "results": results}


def parse_action_types(raw: str) -> list[str]:
    cleaned = [item.strip().lower() for item in raw.split(",") if item.strip()]
    if not cleaned or cleaned == ["all"]:
        return []
    return cleaned


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Consume portal_actions queue and sync portal mirrors."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--once", action="store_true", help="Run one batch and exit (default).")
    mode.add_argument("--loop", action="store_true", help="Run continuously with interval.")
    parser.add_argument("--limit", type=int, default=20, help="Max actions per batch.")
    parser.add_argument("--interval", type=int, default=15, help="Loop sleep seconds.")
    parser.add_argument("--worker-id", default="portal-worker-local", help="Worker identifier.")
    parser.add_argument(
        "--action-types",
        default="all",
        help="Comma separated action types. Use 'all' for every type.",
    )
    parser.add_argument(
        "--include-needs-review",
        action="store_true",
        help="Also pick actions currently in needs_review.",
    )
    args = parser.parse_args()

    if psycopg2 is None:
        print(
            "ERROR: psycopg2 is not installed. Run setup.bat or pip install -r requirements.txt.",
            file=sys.stderr,
        )
        return 1

    run_loop = args.loop
    action_types = parse_action_types(args.action_types)
    run_dir, trace_path = create_run_dir(args.worker_id, args.limit, action_types)
    append_trace(
        trace_path,
        "worker_config",
        "success",
        f"loop={run_loop} limit={args.limit} interval={args.interval} action_types={action_types or ['all']}",
    )

    db_url = get_db_url()
    conn = psycopg2.connect(db_url, cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cycles = 0
        final_summary = {
            "run_dir": str(run_dir.resolve()),
            "worker_id": args.worker_id,
            "started_at": now_utc_iso(),
            "cycles": 0,
            "picked": 0,
            "success": 0,
            "retrying": 0,
            "needs_review": 0,
        }
        while True:
            cycles += 1
            append_trace(trace_path, "cycle_start", "started", f"cycle={cycles}")
            batch = run_once(
                conn=conn,
                run_dir=run_dir,
                trace_path=trace_path,
                worker_id=args.worker_id,
                limit=max(1, args.limit),
                action_types=action_types,
                include_needs_review=args.include_needs_review,
            )
            summary = batch["summary"]
            final_summary["cycles"] = cycles
            final_summary["picked"] += summary["picked"]
            final_summary["success"] += summary["success"]
            final_summary["retrying"] += summary["retrying"]
            final_summary["needs_review"] += summary["needs_review"]
            append_trace(
                trace_path,
                "cycle_complete",
                "success",
                (
                    f"cycle={cycles} picked={summary['picked']} success={summary['success']} "
                    f"retrying={summary['retrying']} needs_review={summary['needs_review']}"
                ),
            )
            if not run_loop:
                break
            time.sleep(max(1, args.interval))
    except Exception as exc:
        append_trace(trace_path, "worker_failed", "failed", str(exc))
        write_json(
            run_dir / "worker_error.json",
            {"failed_at": now_utc_iso(), "error": str(exc)},
        )
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()

    final_summary["ended_at"] = now_utc_iso()
    write_json(run_dir / "worker_summary.json", final_summary)
    print(json.dumps(final_summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
