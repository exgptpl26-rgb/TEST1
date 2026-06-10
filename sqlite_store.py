"""SQLite storage adapter for local portal workflow data."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import unicodedata
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from config.env_paths import load_sqlite_env
from work_ref import (
    build_phase2_action_draft_ref,
    build_phase2_action_entry_ref,
    build_phase2_queue_action_bundle,
    build_phase2_queue_approval_ref,
    build_phase2_queue_create_ref,
    build_phase2_queue_review_ref,
)

SCHEMA_PATH = Path("sqlite_schema.sql")
SECTION_HISTORY_TYPE_MAP = {
    "enterprise_information": "profile",
    "status_history": "status_history",
    "warning_list": "alert",
    "violation_notice_list": "violation_notice",
    "revocation_decision_list": "revocation",
    "data_standardization_list": "data_standardization",
}
STATUS_LABEL_HINTS = (
    "trang thai",
    "tinh trang",
    "lich su trang thai",
    "lich su vi pham",
)
SQLITE_WRITE_MODES = {"append", "current_state"}
SUBMIT_ACTION_TYPES = {
    "add_alert",
    "add_violation_notice",
    "add_revocation_decision",
    "add_alert_source",
    "remove_alert",
    "remove_violation_notice",
    "remove_revocation_decision",
    "remove_alert_source",
    "lock_business",
    "unlock_business",
}
ADD_SUBMIT_ACTIONS = {
    "add_alert",
    "add_violation_notice",
    "add_revocation_decision",
    "add_alert_source",
}
APPROVED_GOVERNANCE_STATUSES = {"approved", "auto_approved"}
SUBMIT_GOVERNANCE_STATUSES = {
    "draft",
    "not_reviewed",
    "approved",
    "rejected",
    "auto_approved",
}
SUBMIT_DRAFT_STATUSES = {"draft", "reviewed"}
SUBMIT_COUNT_REVIEW_STATUSES = {"not_required", "pending", "verified"}
COUNT_FIELD_GROUPS = {
    "warning": (
        "reviewed_warning_count_current",
        "expected_warning_count_after",
    ),
    "violation": (
        "reviewed_violation_count_current",
        "expected_violation_count_after",
    ),
    "revocation": (
        "reviewed_revocation_count_current",
        "expected_revocation_count_after",
    ),
}
COUNT_GROUP_LABELS = {
    "warning": "WR (Warning)",
    "violation": "VIO (Violation)",
    "revocation": "REVO (Revocation)",
}
COUNT_ACTION_RULES = {
    "add_alert": {"group": "warning", "delta": 1},
    "remove_alert": {"group": "warning", "delta": -1},
    "add_violation_notice": {"group": "violation", "delta": 1},
    "remove_violation_notice": {"group": "violation", "delta": -1},
    "add_revocation_decision": {"group": "revocation", "delta": 1},
    "remove_revocation_decision": {"group": "revocation", "delta": -1},
}
COUNT_SENSITIVE_SUBMIT_ACTIONS = set(COUNT_ACTION_RULES)
LIVE_SUBMIT_RESULT_STATUSES = {
    "submitted_pending_verify",
    "submitted_verified",
    "submitted_refresh_required",
    "verification_failed",
    "portal_failed",
    "retry_later",
}
LIVE_EVIDENCE_UPLOAD_STATUSES = {
    "",
    "registered",
    "uploaded",
    "verified",
    "failed",
    "skipped",
    "not_needed",
}
EVIDENCE_UPLOAD_MODE_ALIASES = {
    "upload_initial": "upload_initial",
    "upload_first": "upload_initial",
    "initial_upload": "upload_initial",
    "first_upload": "upload_initial",
    "tai_file": "upload_initial",
    "tai_len": "upload_initial",
    "add_file": "add_file",
    "append_file": "add_file",
    "add_more": "add_file",
    "them_file": "add_file",
    "them_them": "add_file",
}
LIVE_ACTION_TABLE_PREFIX_MAP = {
    "add_alert": "warning_list",
    "remove_alert": "warning_list",
    "add_violation_notice": "violation_notice_list",
    "remove_violation_notice": "violation_notice_list",
    "add_revocation_decision": "revocation_decision_list",
    "remove_revocation_decision": "revocation_decision_list",
}
LIVE_TABLE_HEADER_TEMPLATES = {
    "warning_list": [
        "Mã cảnh báo",
        "Tiêu đề",
        "Ngày bắt đầu thời hạn",
        "Ngày kết thúc thời hạn",
        "Lý do/Yêu cầu báo cáo cụ thể",
        "Khoá doanh nghiệp",
        "Người tạo",
        "Tình trạng hồ sơ",
    ],
    "violation_notice_list": [
        "Mã vi phạm",
        "Tiêu đề",
        "Ngày bắt đầu thời hạn",
        "Ngày kết thúc thời hạn",
        "Lý do/Yêu cầu báo cáo cụ thể",
        "Khoá doanh nghiệp",
        "Người tạo",
        "Tình trạng hồ sơ",
    ],
    "revocation_decision_list": [
        "Số quyết định",
        "Tiêu đề",
        "Ngày quyết định",
        "Ngày hiệu lực",
        "Lý do/Nội dung",
        "Khoá doanh nghiệp",
        "Người tạo",
        "Tình trạng hồ sơ",
    ],
    "status_history": [
        "STT",
        "Ngày giờ thay đổi trạng thái",
        "Trạng thái",
        "Người thay đổi tình trạng",
        "Ghi chú",
    ],
}
LIVE_TABLE_CAPTION_TEMPLATES = {
    "warning_list": "Danh sách cảnh báo",
    "violation_notice_list": "Danh sách thông báo vi phạm",
    "revocation_decision_list": "Danh sách quyết định thu hồi",
    "status_history": "Lịch sử trạng thái",
}
LIVE_TABLE_FALLBACK_MESSAGES = {
    "warning_list": "Chưa có cảnh báo cho doanh nghiệp",
    "violation_notice_list": "Chưa có thông báo vi phạm cho doanh nghiệp",
    "revocation_decision_list": "Chưa có quyết định thu hồi cho doanh nghiệp",
}
LIVE_ACTION_DEFAULT_STATUS_LABELS = {
    "add_alert": "Đang cảnh báo",
    "remove_alert": "Gỡ cảnh báo",
    "add_violation_notice": "Đang vi phạm",
    "remove_violation_notice": "Gỡ vi phạm",
    "add_revocation_decision": "Đã thu hồi",
    "remove_revocation_decision": "Gỡ thu hồi",
    "add_alert_source": "Cập nhật nguồn dữ liệu",
    "remove_alert_source": "Gỡ nguồn dữ liệu",
    "lock_business": "Khóa doanh nghiệp",
    "unlock_business": "Mở khóa doanh nghiệp",
}
LIVE_ACTION_HISTORY_TYPE_MAP = {
    "add_alert": "alert",
    "remove_alert": "alert",
    "add_violation_notice": "violation_notice",
    "remove_violation_notice": "violation_notice",
    "add_revocation_decision": "revocation",
    "remove_revocation_decision": "revocation",
    "add_alert_source": "source_data",
    "remove_alert_source": "source_data",
    "lock_business": "status",
    "unlock_business": "status",
}
WR_TEXT_TRACE_FIELDS = (
    "warning_reason_removal",
    "warning_source_violation",
    "warning_decision_violation",
    "warning_received_violation",
)
WR_TEXT_TRACE_META_FIELDS = (
    "text_input_source_type",
    "text_input_source_ref",
    "text_input_capture_method",
    "text_input_capture_actor",
    "text_input_trace_ref",
    "text_input_capture_note",
)
TEXT_INPUT_REVIEW_GATE_STEP_BY_STATUS = {
    "passed": "text_input_review_gate_passed",
    "skipped_no_text_input": "text_input_review_gate_skipped",
    "blocked_not_confirmed": "text_input_review_gate_blocked",
}


def json_text(value: Any) -> str:
    return json.dumps(value or {}, ensure_ascii=False, sort_keys=True)


def json_object(value: Any) -> dict[str, Any]:
    text = clean_text(value)
    if not text:
        return {}
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def clean_text(value: Any) -> str:
    return str(value or "").strip()


def searchable_text(value: Any) -> str:
    text = clean_text(value).lower()
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").strip()


def is_bhs_root_ref(root_ref: str) -> bool:
    clean_root_ref = clean_text(root_ref)
    return (
        clean_root_ref.startswith("BHS-")
        or clean_root_ref.startswith("BHS_")
        or "_BHS_" in clean_root_ref
    )


def parse_sqlite_timestamp(value: str) -> datetime | None:
    clean_value = clean_text(value)
    if not clean_value:
        return None
    try:
        return datetime.fromisoformat(clean_value.replace("Z", "+00:00"))
    except ValueError:
        try:
            return datetime.strptime(clean_value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
        except ValueError:
            return None


def build_event_hash(*parts: Any) -> str:
    raw = "|".join(clean_text(part) for part in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def is_status_label(label: str) -> bool:
    normalized = searchable_text(label)
    return any(hint in normalized for hint in STATUS_LABEL_HINTS)


def detect_evidence_type(file_path: str) -> str:
    suffix = Path(clean_text(file_path)).suffix.lower()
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


def normalize_evidence_upload_mode(raw_value: Any, *, has_evidence: bool) -> str:
    token = searchable_text(raw_value)
    if not token:
        return "upload_initial" if has_evidence else ""
    mapped = EVIDENCE_UPLOAD_MODE_ALIASES.get(token)
    if mapped:
        return mapped
    return "upload_initial" if has_evidence else ""


def extract_wr_text_trace_context(
    *,
    action_type: str,
    payload_wrapper: dict[str, Any],
    action_id: int,
    action_ref: str,
    source_ref: str = "",
) -> dict[str, Any]:
    if clean_text(action_type).lower() != "add_alert":
        return {}

    payload = payload_wrapper.get("payload")
    if not isinstance(payload, dict):
        payload = {}
    option_payload = payload.get("option_variant_payload")
    if not isinstance(option_payload, dict):
        option_payload = {}
    trace_meta = payload.get("text_input_trace")
    if not isinstance(trace_meta, dict):
        trace_meta = {}

    wr_text_fields: dict[str, str] = {}
    for field_name in WR_TEXT_TRACE_FIELDS:
        value = clean_text(option_payload.get(field_name))
        if value:
            wr_text_fields[field_name] = value

    meta_fields = {
        field_name: clean_text(trace_meta.get(field_name))
        for field_name in WR_TEXT_TRACE_META_FIELDS
    }
    has_meta = any(meta_fields.values())
    if not wr_text_fields and not has_meta:
        return {}

    char_counts = {field_name: len(value) for field_name, value in wr_text_fields.items()}
    total_chars = sum(char_counts.values())
    return {
        "trace_kind": "wr_text_input",
        "trace_scope": clean_text(trace_meta.get("trace_scope")) or "per_wr_action_row",
        "portal_action_id": action_id,
        "action_ref": clean_text(action_ref),
        "source_ref": clean_text(source_ref),
        **meta_fields,
        "wr_text_fields": wr_text_fields,
        "wr_text_char_counts": char_counts,
        "wr_text_field_count": len(wr_text_fields),
        "wr_text_total_chars": total_chars,
        "captured_at_utc": datetime.now(UTC).isoformat(),
    }


def extract_text_input_review_gate_context(
    *,
    payload_wrapper: dict[str, Any],
    action_id: int,
    action_ref: str,
    source_ref: str = "",
) -> dict[str, Any]:
    payload = payload_wrapper.get("payload")
    if not isinstance(payload, dict):
        payload = {}
    gate = payload.get("text_input_review_gate")
    if not isinstance(gate, dict):
        return {}

    required_fields = gate.get("required_text_fields")
    if not isinstance(required_fields, list):
        required_fields = []
    required_fields = [
        clean_text(field_name) for field_name in required_fields if clean_text(field_name)
    ]
    required_portal_input_fields = gate.get("required_portal_input_fields")
    if not isinstance(required_portal_input_fields, list):
        required_portal_input_fields = list(required_fields)
    required_portal_input_fields = [
        clean_text(field_name)
        for field_name in required_portal_input_fields
        if clean_text(field_name)
    ]
    status = clean_text(gate.get("status"))
    review_confirmed = bool(gate.get("review_confirmed"))
    return {
        "trace_kind": "text_input_review_gate",
        "trace_scope": "per_action_row",
        "portal_action_id": action_id,
        "action_ref": clean_text(action_ref),
        "source_ref": clean_text(source_ref),
        "gate_name": clean_text(gate.get("gate_name")) or "TEXT_INPUT_REVIEW_GATE",
        "gate_status": status,
        "review_confirmed": review_confirmed,
        "review_confirm_token": clean_text(gate.get("review_confirm_token")),
        "required_text_fields": required_fields,
        "required_text_field_count": len(required_fields),
        "required_portal_input_fields": required_portal_input_fields,
        "required_portal_input_field_count": len(required_portal_input_fields),
        "text_input_review_note": clean_text(gate.get("text_input_review_note")),
        "text_input_review_ref": clean_text(gate.get("text_input_review_ref")),
        "text_input_review_actor": clean_text(gate.get("text_input_review_actor")),
        "text_input_review_method": clean_text(gate.get("text_input_review_method")),
        "captured_at_utc": datetime.now(UTC).isoformat(),
    }


def resolve_text_input_review_gate_step_name(gate_status: str) -> str:
    normalized_status = clean_text(gate_status)
    return TEXT_INPUT_REVIEW_GATE_STEP_BY_STATUS.get(
        normalized_status, "text_input_review_gate_checkpoint"
    )


def build_text_input_review_gate_message(gate_status: str) -> str:
    normalized_status = clean_text(gate_status)
    if normalized_status == "passed":
        return "Text-input review gate passed. User confirmed review before queue continuation."
    if normalized_status == "skipped_no_text_input":
        return "Text-input review gate skipped (no text fields in payload)."
    if normalized_status == "blocked_not_confirmed":
        return "Text-input review gate blocked (review confirmation missing)."
    return f"Text-input review gate checkpoint captured. status={normalized_status}"


def _parse_non_negative_count(value: Any, field_name: str) -> int:
    # Count-review fields must preserve numeric zero instead of treating it as blank.
    text = "" if value is None else str(value).strip()
    if not text:
        raise ValueError(f"Count review field is required: {field_name}.")
    try:
        parsed = int(text)
    except ValueError as exc:
        raise ValueError(f"Count review field must be an integer: {field_name}.") from exc
    if parsed < 0:
        raise ValueError(f"Count review field cannot be negative: {field_name}.")
    return parsed


def normalize_count_sensitive_payload(action_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    normalized_action_type = clean_text(action_type).lower()
    rule = COUNT_ACTION_RULES.get(normalized_action_type)
    if rule is None:
        return dict(payload)

    normalized_payload = dict(payload)
    current_counts: dict[str, int] = {}
    expected_counts: dict[str, int] = {}
    for group_name, (current_field, expected_field) in COUNT_FIELD_GROUPS.items():
        current_value = _parse_non_negative_count(
            normalized_payload.get(current_field), current_field
        )
        expected_value = _parse_non_negative_count(
            normalized_payload.get(expected_field),
            expected_field,
        )
        current_counts[group_name] = current_value
        expected_counts[group_name] = expected_value
        normalized_payload[current_field] = current_value
        normalized_payload[expected_field] = expected_value

    target_group = rule["group"]
    delta = int(rule["delta"])
    target_label = COUNT_GROUP_LABELS[target_group]
    if delta < 0 and current_counts[target_group] == 0:
        raise ValueError(
            f"Count review mismatch for {normalized_action_type}: cannot remove when current "
            f"{target_label} count is 0."
        )
    target_expected_after = current_counts[target_group] + delta
    if expected_counts[target_group] != target_expected_after:
        sign = "+" if delta >= 0 else ""
        raise ValueError(
            f"Count review mismatch for {normalized_action_type}: expected "
            f"{target_label} after-count = current {sign}{delta}."
        )

    for group_name in COUNT_FIELD_GROUPS:
        if group_name == target_group:
            continue
        if expected_counts[group_name] != current_counts[group_name]:
            raise ValueError(
                f"Count review mismatch for {normalized_action_type}: "
                f"{COUNT_GROUP_LABELS[group_name]} must stay unchanged."
            )

    return normalized_payload


def build_phase2_queue_work_refs(ma_so_dn: str, action_type: str) -> dict[str, Any]:
    queue_review_ref = build_phase2_queue_create_ref(ma_so_dn=ma_so_dn)
    action_entry_ref = build_phase2_action_entry_ref(ma_so_dn=ma_so_dn, action_type=action_type)
    action_draft_ref = build_phase2_action_draft_ref(ma_so_dn=ma_so_dn, action_type=action_type)
    return {
        "queue_review_ref": queue_review_ref,
        "action_entry_ref": action_entry_ref or {},
        "action_draft_ref": action_draft_ref or {},
    }


def resolve_submit_queue_status(
    *,
    governance_status: str,
    draft_status: str,
    count_verification_required: bool,
    count_review_status: str,
) -> tuple[str, bool]:
    normalized_governance_status = clean_text(governance_status).lower() or "not_reviewed"
    normalized_draft_status = clean_text(draft_status).lower() or "draft"
    normalized_count_review_status = clean_text(count_review_status).lower() or (
        "pending" if count_verification_required else "not_required"
    )
    submit_ready_flag = (
        normalized_governance_status in APPROVED_GOVERNANCE_STATUSES
        and normalized_draft_status == "reviewed"
        and ((not count_verification_required) or normalized_count_review_status == "verified")
    )
    queued_status = (
        "rejected"
        if normalized_governance_status == "rejected"
        else ("queued" if submit_ready_flag else "draft_review_pending")
    )
    return queued_status, submit_ready_flag


class SQLiteStore:
    """Small sqlite3 wrapper with project stability pragmas enabled."""

    @staticmethod
    def resolve_write_mode(write_mode: str | None = None) -> str:
        load_sqlite_env()
        mode = clean_text(write_mode or os.getenv("SQLITE_WRITE_MODE", "append")).lower()
        if mode not in SQLITE_WRITE_MODES:
            raise ValueError("Invalid SQLite write mode. Use one of: append, current_state.")
        return mode

    def __init__(self, db_path: Path | None = None, init_schema: bool = True) -> None:
        load_sqlite_env()
        self.db_path = db_path or Path(
            os.getenv("SQLITE_DB_PATH", "data/business_violation.sqlite").strip()
        )
        self.db_path = self.db_path.expanduser()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.configure()
        if init_schema:
            self.initialize_schema()

    def configure(self) -> None:
        journal_mode = os.getenv("SQLITE_JOURNAL_MODE", "WAL").strip() or "WAL"
        synchronous = os.getenv("SQLITE_SYNCHRONOUS", "NORMAL").strip() or "NORMAL"
        busy_timeout = int(os.getenv("SQLITE_BUSY_TIMEOUT_MS", "10000").strip() or "10000")
        foreign_keys = os.getenv("SQLITE_FOREIGN_KEYS", "ON").strip() or "ON"

        self.conn.execute(f"PRAGMA journal_mode = {journal_mode}")
        self.conn.execute(f"PRAGMA synchronous = {synchronous}")
        self.conn.execute(f"PRAGMA busy_timeout = {busy_timeout}")
        self.conn.execute(f"PRAGMA foreign_keys = {foreign_keys}")

    def initialize_schema(self) -> None:
        if not SCHEMA_PATH.exists():
            raise FileNotFoundError(f"Missing schema file: {SCHEMA_PATH}")
        self._apply_pre_schema_migrations()
        self.conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        self._apply_post_schema_migrations()
        self.conn.commit()

    def _table_exists(self, table_name: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (table_name,),
        ).fetchone()
        return row is not None

    def _column_exists(self, table_name: str, column_name: str) -> bool:
        if not self._table_exists(table_name):
            return False
        rows = self.conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
        return any(clean_text(row["name"]) == column_name for row in rows)

    def _ensure_column(self, table_name: str, column_name: str, ddl: str) -> None:
        if not self._column_exists(table_name, column_name):
            self.conn.execute(f'ALTER TABLE "{table_name}" ADD COLUMN {column_name} {ddl}')

    def _apply_pre_schema_migrations(self) -> None:
        portal_action_columns = {
            "source_lookup_action_id": "INTEGER REFERENCES portal_actions(id) ON DELETE SET NULL",
            "action_ref": "TEXT",
            "governance_note": "TEXT",
            "idempotency_key": "TEXT",
            "requires_pdf_upload": "INTEGER NOT NULL DEFAULT 0",
            "approved_by": "TEXT",
            "approved_at": "TEXT",
            "submitted_at": "TEXT",
        }
        for column_name, ddl in portal_action_columns.items():
            self._ensure_column("portal_actions", column_name, ddl)

    def _apply_post_schema_migrations(self) -> None:
        self._apply_pre_schema_migrations()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> SQLiteStore:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def upsert_lookup_result(
        self,
        item: dict[str, Any],
        *,
        source_ref: str,
        run_ref: str,
        write_mode: str | None = None,
    ) -> int:
        """Persist one portal lookup result using ROOT -> BRANCH -> LEAF lineage."""
        ma_so_dn = clean_text(item.get("ma_so_dn"))
        if not ma_so_dn:
            raise ValueError("Lookup result is missing ma_so_dn.")
        resolved_write_mode = self.resolve_write_mode(write_mode)

        profile = item.get("storage_profile") or item.get("supabase_profile") or {}
        fields = item.get("fields") or {}
        root_ref = clean_text(item.get("root_ref")) or f"BHS-{ma_so_dn}"
        company_path = (
            f"bia_ho_so/{root_ref}" if is_bhs_root_ref(root_ref) else f"company/{ma_so_dn}"
        )
        item["sqlite_storage_mode"] = resolved_write_mode

        with self.conn:
            company_id = self._upsert_company(ma_so_dn, profile, fields, root_ref, company_path)
            self._upsert_company_profile(
                company_id, ma_so_dn, profile, fields, root_ref, company_path
            )
            action_id = self._insert_portal_action(
                company_id,
                item,
                source_ref,
                run_ref,
                root_ref,
                write_mode=resolved_write_mode,
            )
            self._mark_company_profile_synced_action(company_id, action_id)
            self._insert_company_detail_nodes(company_id, action_id, item, root_ref)
            self._insert_company_detail_relations(company_id, action_id, item, root_ref)
            item["history_delta_summary"] = self._append_enterprise_history_deltas(
                company_id, action_id, item, root_ref
            )
            if resolved_write_mode == "current_state":
                item["current_state_prune_summary"] = self._prune_previous_lookup_snapshots(
                    company_id,
                    keep_action_id=action_id,
                )
            self._insert_portal_action_log(action_id, item, root_ref)
            self._insert_workflow_checkpoint(company_id, action_id, item, root_ref)
        return company_id

    def resolve_bhs_code(self, ma_so_dn: str, *, fallback_now: datetime | None = None) -> str:
        clean_ma_so_dn = clean_text(ma_so_dn)
        if not clean_ma_so_dn:
            raise ValueError("ma_so_dn is required to resolve BHS code.")

        row = self.conn.execute(
            "SELECT root_ref, first_seen_at FROM companies WHERE ma_so_dn = ?",
            (clean_ma_so_dn,),
        ).fetchone()
        if row is not None:
            existing_root_ref = clean_text(row["root_ref"])
            if existing_root_ref.startswith("BHS_"):
                return existing_root_ref
        return self.build_bhs_code(clean_ma_so_dn)

    def resolve_bhs_year_code(self, ma_so_dn: str, *, fallback_now: datetime | None = None) -> str:
        clean_ma_so_dn = clean_text(ma_so_dn)
        if not clean_ma_so_dn:
            raise ValueError("ma_so_dn is required to resolve BHS year code.")

        row = self.conn.execute(
            "SELECT first_seen_at FROM companies WHERE ma_so_dn = ?",
            (clean_ma_so_dn,),
        ).fetchone()
        if row is not None:
            first_seen_at = parse_sqlite_timestamp(clean_text(row["first_seen_at"]))
            if first_seen_at is not None:
                return self.build_bhs_year_code(first_seen_at)

        timestamp = fallback_now or datetime.now(UTC)
        return self.build_bhs_year_code(timestamp)

    def queue_submit_action(
        self,
        *,
        ma_so_dn: str,
        action_type: str,
        payload: dict[str, Any],
        evidence_files: list[str] | None = None,
        governance_status: str = "not_reviewed",
        governance_note: str = "",
        source_ref: str = "",
    ) -> dict[str, Any]:
        clean_ma_so_dn = clean_text(ma_so_dn)
        normalized_action_type = clean_text(action_type).lower()
        normalized_governance_status = clean_text(governance_status).lower() or "not_reviewed"
        if normalized_action_type not in SUBMIT_ACTION_TYPES:
            raise ValueError(
                "Unsupported submit action type. "
                f"Use one of: {', '.join(sorted(SUBMIT_ACTION_TYPES))}."
            )

        company_row = self.conn.execute(
            """
            SELECT id, ma_so_dn, ten_dn, root_ref
            FROM companies
            WHERE ma_so_dn = ?
            """,
            (clean_ma_so_dn,),
        ).fetchone()
        if company_row is None:
            raise LookupError(f"Company not found in SQLite for ma_so_dn={clean_ma_so_dn}.")

        company_id = int(company_row["id"])
        root_ref = clean_text(company_row["root_ref"]) or self.resolve_bhs_code(clean_ma_so_dn)
        root_path = f"bia_ho_so/{root_ref}"
        evidence_list = [clean_text(value) for value in (evidence_files or []) if clean_text(value)]
        normalized_payload = dict(payload)
        raw_evidence_row_map = normalized_payload.get("evidence_files_by_row_map")
        evidence_row_map: list[dict[str, Any]] = []
        if isinstance(raw_evidence_row_map, list):
            for item in raw_evidence_row_map:
                if not isinstance(item, dict):
                    continue
                row_code = clean_text(item.get("row_code")).upper()
                file_paths = [
                    clean_text(path) for path in (item.get("file_paths") or []) if clean_text(path)
                ]
                if not row_code or not file_paths:
                    continue
                evidence_row_map.append({"row_code": row_code, "file_paths": file_paths})
        evidence_items: list[dict[str, str]] = []
        seen_item_keys: set[tuple[str, str]] = set()
        for entry in evidence_row_map:
            row_code = clean_text(entry.get("row_code")).upper()
            for file_path in entry.get("file_paths") or []:
                normalized_path = clean_text(file_path)
                if not normalized_path:
                    continue
                key = (row_code, normalized_path)
                if key in seen_item_keys:
                    continue
                seen_item_keys.add(key)
                evidence_items.append(
                    {
                        "file_path": normalized_path,
                        "attachment_row_code": row_code,
                        "source_mode": "row_map",
                    }
                )
        for file_path in evidence_list:
            normalized_path = clean_text(file_path)
            key = ("", normalized_path)
            if not normalized_path or key in seen_item_keys:
                continue
            seen_item_keys.add(key)
            evidence_items.append(
                {
                    "file_path": normalized_path,
                    "attachment_row_code": "",
                    "source_mode": "flat",
                }
            )
        requires_pdf_upload = 1 if evidence_items else 0
        evidence_upload_mode = normalize_evidence_upload_mode(
            normalized_payload.get("evidence_upload_mode"),
            has_evidence=bool(evidence_items),
        )
        if evidence_upload_mode:
            normalized_payload["evidence_upload_mode"] = evidence_upload_mode
        if evidence_row_map:
            normalized_payload["evidence_files_by_row_map"] = evidence_row_map
        if normalized_action_type in COUNT_SENSITIVE_SUBMIT_ACTIONS:
            normalized_payload = normalize_count_sensitive_payload(
                normalized_action_type,
                normalized_payload,
            )
        draft_status = clean_text(normalized_payload.get("draft_status")).lower() or "draft"
        count_verification_required = normalized_action_type in COUNT_SENSITIVE_SUBMIT_ACTIONS
        count_review_status = clean_text(normalized_payload.get("count_review_status")).lower() or (
            "pending" if count_verification_required else "not_required"
        )
        normalized_payload["draft_status"] = draft_status
        normalized_payload["count_review_status"] = count_review_status
        normalized_payload["count_verification_required"] = count_verification_required
        sub_phase_code = (
            "add"
            if normalized_action_type in ADD_SUBMIT_ACTIONS
            else (
                "remove"
                if normalized_action_type.startswith("remove_")
                else (
                    "status"
                    if normalized_action_type in {"lock_business", "unlock_business"}
                    else "other"
                )
            )
        )
        queue_work_refs = build_phase2_queue_work_refs(clean_ma_so_dn, normalized_action_type)
        submit_ready_flag = (
            normalized_governance_status in APPROVED_GOVERNANCE_STATUSES
            and draft_status == "reviewed"
            and ((not count_verification_required) or count_review_status == "verified")
        )
        normalized_payload["submit_ready_flag"] = submit_ready_flag
        source_lookup_row = self.conn.execute(
            """
            SELECT MAX(id) AS latest_lookup_action_id
            FROM portal_actions
            WHERE company_id = ?
              AND action_type = 'lookup_profile'
            """,
            (company_id,),
        ).fetchone()
        source_lookup_action_id = (
            int(source_lookup_row["latest_lookup_action_id"])
            if source_lookup_row is not None
            and source_lookup_row["latest_lookup_action_id"] is not None
            else None
        )
        idempotency_key = build_event_hash(
            clean_ma_so_dn,
            normalized_action_type,
            json_text(normalized_payload),
            "|".join(
                f"{item['attachment_row_code']}::{item['file_path']}" for item in evidence_items
            ),
        )
        lineage_path = (
            f"{root_path}/portal_action/submit/{normalized_action_type}/{idempotency_key[:12]}"
        )
        queued_status = (
            "rejected"
            if normalized_governance_status == "rejected"
            else ("queued" if submit_ready_flag else "draft_review_pending")
        )
        payload_wrapper = {
            "ma_so_dn": clean_ma_so_dn,
            "action_type": normalized_action_type,
            "payload": normalized_payload,
            "evidence_files": evidence_list,
            "evidence_files_by_row_map": evidence_row_map,
            "evidence_upload_mode": evidence_upload_mode,
            "source_ref": clean_text(source_ref),
            "requires_pdf_upload": bool(requires_pdf_upload),
            "sub_phase_code": sub_phase_code,
            "draft_status": draft_status,
            "count_review_status": count_review_status,
            "count_verification_required": count_verification_required,
            "submit_ready_flag": submit_ready_flag,
            "queue_review_work_ref": queue_work_refs["queue_review_ref"],
            "action_entry_work_ref": queue_work_refs["action_entry_ref"],
            "action_draft_work_ref": queue_work_refs["action_draft_ref"],
        }

        existing_row = self.conn.execute(
            """
            SELECT id, action_ref, status, governance_status
            FROM portal_actions
            WHERE idempotency_key = ?
            """,
            (idempotency_key,),
        ).fetchone()
        if existing_row is not None:
            action_id = int(existing_row["id"])
            action_bundle = build_phase2_queue_action_bundle(
                ma_so_dn=clean_ma_so_dn,
                action_type=normalized_action_type,
                action_id=action_id,
            )
            action_ref = (
                action_bundle["action_ref"]["action_ref_code"]
                if action_bundle is not None
                else (clean_text(existing_row["action_ref"]) or f"SUBMIT-{action_id:08d}")
            )
            payload_wrapper_with_refs = {
                **payload_wrapper,
                "action_id": action_id,
                "action_ref": action_ref,
                "action_ref_short": (
                    action_bundle["action_ref"]["action_ref_short"] if action_bundle else ""
                ),
            }
            self.conn.execute(
                """
                UPDATE portal_actions
                SET action_ref = ?,
                    status = ?,
                    governance_status = ?,
                    governance_note = ?,
                    payload_json = ?,
                    requires_pdf_upload = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    action_ref,
                    queued_status,
                    normalized_governance_status,
                    clean_text(governance_note),
                    json_text(payload_wrapper_with_refs),
                    requires_pdf_upload,
                    action_id,
                ),
            )
            self.conn.execute(
                """
                INSERT INTO portal_action_logs (
                    portal_action_id,
                    log_level,
                    step_name,
                    message,
                    context_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, 'info', 'submit_action_queue_duplicate', ?, ?, ?, ?, ?)
                """,
                (
                    action_id,
                    "Existing submit action reused by idempotency key.",
                    json_text(payload_wrapper_with_refs),
                    root_ref,
                    str(action_id),
                    f"{lineage_path}/log/submit_action_queue_duplicate",
                ),
            )
            wr_text_trace_status = "not_provided"
            wr_text_trace_context = extract_wr_text_trace_context(
                action_type=normalized_action_type,
                payload_wrapper=payload_wrapper_with_refs,
                action_id=action_id,
                action_ref=action_ref,
                source_ref=clean_text(source_ref),
            )
            if wr_text_trace_context:
                wr_text_trace_status = "captured_per_wr"
                self.conn.execute(
                    """
                    INSERT INTO portal_action_logs (
                        portal_action_id,
                        log_level,
                        step_name,
                        message,
                        context_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'info', 'wr_text_input_trace_updated', ?, ?, ?, ?, ?)
                    """,
                    (
                        action_id,
                        (
                            "WR text-input trace updated for reused queue action. "
                            "Trace scope is per WR action row."
                        ),
                        json_text(wr_text_trace_context),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/log/wr_text_input_trace_updated",
                    ),
                )
                self.conn.execute(
                    """
                    INSERT INTO workflow_checkpoints (
                        checkpoint_name,
                        phase_code,
                        status,
                        company_id,
                        portal_action_id,
                        state_json,
                        fallback_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES ('wr_text_input_trace_updated', 'phase_2_add', 'queued', ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        company_id,
                        action_id,
                        json_text(wr_text_trace_context),
                        json_text(
                            {
                                "fallback": "review_v_submit_action_logs_and_edit_wr_text_input",
                                "safe_view": "v_submit_action_logs",
                                "trace_scope": "per_wr_action_row",
                            }
                        ),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/checkpoint/wr_text_input_trace_updated",
                    ),
                )
            text_review_gate_context = extract_text_input_review_gate_context(
                payload_wrapper=payload_wrapper_with_refs,
                action_id=action_id,
                action_ref=action_ref,
                source_ref=clean_text(source_ref),
            )
            if text_review_gate_context:
                gate_status = clean_text(text_review_gate_context.get("gate_status"))
                gate_step_name = resolve_text_input_review_gate_step_name(gate_status)
                self.conn.execute(
                    """
                    INSERT INTO portal_action_logs (
                        portal_action_id,
                        log_level,
                        step_name,
                        message,
                        context_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'info', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        action_id,
                        gate_step_name,
                        build_text_input_review_gate_message(gate_status),
                        json_text(text_review_gate_context),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/log/{gate_step_name}",
                    ),
                )
                self.conn.execute(
                    """
                    INSERT INTO workflow_checkpoints (
                        checkpoint_name,
                        phase_code,
                        status,
                        company_id,
                        portal_action_id,
                        state_json,
                        fallback_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'phase_2', ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        gate_step_name,
                        "queued" if queued_status == "queued" else "pending_review",
                        company_id,
                        action_id,
                        json_text(text_review_gate_context),
                        json_text(
                            {
                                "fallback": "update_text_input_review_confirmed_and_requeue",
                                "safe_view": "v_submit_action_logs",
                                "gate_name": "TEXT_INPUT_REVIEW_GATE",
                            }
                        ),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/checkpoint/{gate_step_name}",
                    ),
                )
            return {
                "action_id": action_id,
                "action_ref": action_ref,
                "action_ref_short": (
                    action_bundle["action_ref"]["action_ref_short"] if action_bundle else ""
                ),
                "company_id": company_id,
                "ma_so_dn": clean_ma_so_dn,
                "action_type": normalized_action_type,
                "status": queued_status,
                "governance_status": normalized_governance_status,
                "requires_pdf_upload": bool(requires_pdf_upload),
                "evidence_upload_mode": evidence_upload_mode,
                "source_lookup_action_id": source_lookup_action_id,
                "idempotency_key": idempotency_key,
                "draft_status": draft_status,
                "count_review_status": count_review_status,
                "count_verification_required": count_verification_required,
                "submit_ready_flag": submit_ready_flag,
                "queue_mode": "reused_existing",
                "queue_review_work_ref_code": queue_work_refs["queue_review_ref"]["work_ref_code"],
                "queue_review_work_ref_short": queue_work_refs["queue_review_ref"][
                    "work_ref_short"
                ],
                "action_draft_work_ref_code": (
                    clean_text(queue_work_refs["action_draft_ref"].get("work_ref_code"))
                ),
                "action_draft_work_ref_short": (
                    clean_text(queue_work_refs["action_draft_ref"].get("work_ref_short"))
                ),
                "wr_text_trace_status": wr_text_trace_status,
                "evidence_registered_count": int(
                    self.conn.execute(
                        """
                        SELECT COUNT(*)
                        FROM portal_evidence_uploads
                        WHERE portal_action_id = ?
                        """,
                        (action_id,),
                    ).fetchone()[0]
                ),
            }

        with self.conn:
            cursor = self.conn.execute(
                """
                INSERT INTO portal_actions (
                    company_id,
                    source_lookup_action_id,
                    action_type,
                    status,
                    governance_status,
                    governance_note,
                    idempotency_key,
                    requires_pdf_upload,
                    payload_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company_id,
                    source_lookup_action_id,
                    normalized_action_type,
                    queued_status,
                    normalized_governance_status,
                    clean_text(governance_note),
                    idempotency_key,
                    requires_pdf_upload,
                    json_text(payload_wrapper),
                    root_ref,
                    str(company_id),
                    lineage_path,
                ),
            )
            action_id = int(cursor.lastrowid)
            action_bundle = build_phase2_queue_action_bundle(
                ma_so_dn=clean_ma_so_dn,
                action_type=normalized_action_type,
                action_id=action_id,
            )
            action_ref = (
                action_bundle["action_ref"]["action_ref_code"]
                if action_bundle is not None
                else f"SUBMIT-{action_id:08d}"
            )
            payload_wrapper_with_refs = {
                **payload_wrapper,
                "action_id": action_id,
                "action_ref": action_ref,
                "action_ref_short": (
                    action_bundle["action_ref"]["action_ref_short"] if action_bundle else ""
                ),
            }
            self.conn.execute(
                """
                UPDATE portal_actions
                SET action_ref = ?,
                    payload_json = ?,
                    approved_at = CASE
                        WHEN governance_status IN ('approved', 'auto_approved')
                        THEN CURRENT_TIMESTAMP
                        ELSE approved_at
                    END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (action_ref, json_text(payload_wrapper_with_refs), action_id),
            )
            wr_text_trace_status = "not_provided"
            wr_text_trace_context = extract_wr_text_trace_context(
                action_type=normalized_action_type,
                payload_wrapper=payload_wrapper_with_refs,
                action_id=action_id,
                action_ref=action_ref,
                source_ref=clean_text(source_ref),
            )
            if wr_text_trace_context:
                wr_text_trace_status = "captured_per_wr"
                self.conn.execute(
                    """
                    INSERT INTO portal_action_logs (
                        portal_action_id,
                        log_level,
                        step_name,
                        message,
                        context_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'info', 'wr_text_input_trace_registered', ?, ?, ?, ?, ?)
                    """,
                    (
                        action_id,
                        (
                            "WR text-input trace registered from queue payload. "
                            "Each WR action keeps its own text trace."
                        ),
                        json_text(wr_text_trace_context),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/log/wr_text_input_trace_registered",
                    ),
                )
                self.conn.execute(
                    """
                    INSERT INTO workflow_checkpoints (
                        checkpoint_name,
                        phase_code,
                        status,
                        company_id,
                        portal_action_id,
                        state_json,
                        fallback_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES ('wr_text_input_trace_registered', 'phase_2_add', 'queued', ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        company_id,
                        action_id,
                        json_text(wr_text_trace_context),
                        json_text(
                            {
                                "fallback": "review_v_submit_action_logs_and_edit_wr_text_input",
                                "safe_view": "v_submit_action_logs",
                                "trace_scope": "per_wr_action_row",
                            }
                        ),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/checkpoint/wr_text_input_trace_registered",
                    ),
                )
            text_review_gate_context = extract_text_input_review_gate_context(
                payload_wrapper=payload_wrapper_with_refs,
                action_id=action_id,
                action_ref=action_ref,
                source_ref=clean_text(source_ref),
            )
            if text_review_gate_context:
                gate_status = clean_text(text_review_gate_context.get("gate_status"))
                gate_step_name = resolve_text_input_review_gate_step_name(gate_status)
                self.conn.execute(
                    """
                    INSERT INTO portal_action_logs (
                        portal_action_id,
                        log_level,
                        step_name,
                        message,
                        context_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'info', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        action_id,
                        gate_step_name,
                        build_text_input_review_gate_message(gate_status),
                        json_text(text_review_gate_context),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/log/{gate_step_name}",
                    ),
                )
                self.conn.execute(
                    """
                    INSERT INTO workflow_checkpoints (
                        checkpoint_name,
                        phase_code,
                        status,
                        company_id,
                        portal_action_id,
                        state_json,
                        fallback_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'phase_2', ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        gate_step_name,
                        "queued" if queued_status == "queued" else "pending_review",
                        company_id,
                        action_id,
                        json_text(text_review_gate_context),
                        json_text(
                            {
                                "fallback": "update_text_input_review_confirmed_and_requeue",
                                "safe_view": "v_submit_action_logs",
                                "gate_name": "TEXT_INPUT_REVIEW_GATE",
                            }
                        ),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/checkpoint/{gate_step_name}",
                    ),
                )

            evidence_registered_count = 0
            for evidence_item in evidence_items:
                file_path = clean_text(evidence_item.get("file_path"))
                attachment_row_code = clean_text(evidence_item.get("attachment_row_code")).upper()
                evidence_name = Path(file_path).name
                upload_intent = evidence_upload_mode or "upload_initial"
                evidence_trace_context = {
                    "upload_intent": upload_intent,
                    "trace_status": "registered",
                    "evidence_file_path": file_path,
                    "evidence_file_name": evidence_name,
                    "attachment_row_code": attachment_row_code,
                    "source_mode": clean_text(evidence_item.get("source_mode")),
                    "portal_action_id": action_id,
                }
                try:
                    self.conn.execute(
                        """
                        INSERT INTO portal_evidence_uploads (
                            portal_action_id,
                            company_id,
                            evidence_type,
                            file_path,
                            portal_file_name,
                            upload_status,
                            portal_response_json,
                            root_ref,
                            parent_ref,
                            lineage_path
                        )
                        VALUES (?, ?, ?, ?, ?, 'registered', ?, ?, ?, ?)
                        """,
                        (
                            action_id,
                            company_id,
                            detect_evidence_type(file_path),
                            file_path,
                            evidence_name,
                            json_text(evidence_trace_context),
                            root_ref,
                            str(action_id),
                            f"{lineage_path}/evidence/{evidence_name}",
                        ),
                    )
                    evidence_step_name = (
                        "evidence_add_file_registered"
                        if upload_intent == "add_file"
                        else "evidence_upload_initial_registered"
                    )
                    row_message_suffix = (
                        f"; attachment_row={attachment_row_code}" if attachment_row_code else ""
                    )
                    self.conn.execute(
                        """
                        INSERT INTO portal_action_logs (
                            portal_action_id,
                            log_level,
                            step_name,
                            message,
                            context_json,
                            root_ref,
                            parent_ref,
                            lineage_path
                        )
                        VALUES (?, 'info', ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            action_id,
                            evidence_step_name,
                            (
                                "Evidence file registered for upload queue. "
                                f"intent={upload_intent}; file={evidence_name}{row_message_suffix}"
                            ),
                            json_text(evidence_trace_context),
                            root_ref,
                            str(action_id),
                            f"{lineage_path}/log/{evidence_step_name}/{evidence_name}",
                        ),
                    )
                    self.conn.execute(
                        """
                        INSERT INTO workflow_checkpoints (
                            checkpoint_name,
                            phase_code,
                            status,
                            company_id,
                            portal_action_id,
                            state_json,
                            fallback_json,
                            root_ref,
                            parent_ref,
                            lineage_path
                        )
                        VALUES (?, 'phase_2_add', 'queued', ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            evidence_step_name,
                            company_id,
                            action_id,
                            json_text(evidence_trace_context),
                            json_text(
                                {
                                    "fallback": "review_v_submit_evidence_queue_then_retry_upload",
                                    "upload_intent": upload_intent,
                                    "file": evidence_name,
                                }
                            ),
                            root_ref,
                            str(action_id),
                            f"{lineage_path}/checkpoint/{evidence_step_name}/{evidence_name}",
                        ),
                    )
                    evidence_registered_count += 1
                except Exception as exc:
                    raise RuntimeError(
                        "Evidence registration failed "
                        f"[intent={upload_intent}] file={file_path}: {exc}"
                    ) from exc

            queue_step_name = (
                "submit_action_queued"
                if queued_status == "queued"
                else (
                    "submit_action_rejected"
                    if queued_status == "rejected"
                    else "submit_action_draft_review_pending"
                )
            )
            queue_message = (
                "Submit action queued and ready for approved worker pickup."
                if queued_status == "queued"
                else (
                    "Submit action is rejected and blocked from portal execution."
                    if queued_status == "rejected"
                    else (
                        "Submit action stored as draft/review pending. "
                        "Draft review and WR/VIO/REVO count verification must pass before submit."
                    )
                )
            )
            self.conn.execute(
                """
                INSERT INTO portal_action_logs (
                    portal_action_id,
                    log_level,
                    step_name,
                    message,
                    context_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, 'info', ?, ?, ?, ?, ?, ?)
                """,
                (
                    action_id,
                    queue_step_name,
                    queue_message,
                    json_text(payload_wrapper_with_refs),
                    root_ref,
                    str(action_id),
                    f"{lineage_path}/log/{queue_step_name}",
                ),
            )
            self.conn.execute(
                """
                INSERT INTO workflow_checkpoints (
                    checkpoint_name,
                    phase_code,
                    status,
                    company_id,
                    portal_action_id,
                    state_json,
                    fallback_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, 'phase_2', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    queue_step_name,
                    "queued" if queued_status == "queued" else "pending_review",
                    company_id,
                    action_id,
                    json_text(payload_wrapper_with_refs),
                    json_text(
                        {
                            "fallback": "review_v_submit_action_queue_then_approve_or_edit",
                            "queue_mode": "sqlite_first",
                        }
                    ),
                    root_ref,
                    str(action_id),
                    f"{lineage_path}/checkpoint/{queue_step_name}",
                ),
            )
            if sub_phase_code == "add":
                self.conn.execute(
                    """
                    INSERT INTO portal_action_logs (
                        portal_action_id,
                        log_level,
                        step_name,
                        message,
                        context_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'info', 'submit_add_lane_registered', ?, ?, ?, ?, ?)
                    """,
                    (
                        action_id,
                        (
                            "Add/Insert lane registered. Review draft, governance, "
                            "count gate, and evidence before live submit."
                        ),
                        json_text(payload_wrapper_with_refs),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/log/submit_add_lane_registered",
                    ),
                )
                self.conn.execute(
                    """
                    INSERT INTO workflow_checkpoints (
                        checkpoint_name,
                        phase_code,
                        status,
                        company_id,
                        portal_action_id,
                        state_json,
                        fallback_json,
                        root_ref,
                        parent_ref,
                        lineage_path
                    )
                    VALUES (?, 'phase_2_add', ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "submit_add_lane_registered",
                        "queued" if queued_status == "queued" else "pending_review",
                        company_id,
                        action_id,
                        json_text(payload_wrapper_with_refs),
                        json_text(
                            {
                                "fallback": "review_v_submit_add_queue_then_approve_or_edit",
                                "queue_mode": "sqlite_first",
                                "sub_phase_code": "add",
                            }
                        ),
                        root_ref,
                        str(action_id),
                        f"{lineage_path}/checkpoint/submit_add_lane_registered",
                    ),
                )

        return {
            "action_id": action_id,
            "action_ref": action_ref,
            "action_ref_short": (
                action_bundle["action_ref"]["action_ref_short"] if action_bundle else ""
            ),
            "company_id": company_id,
            "ma_so_dn": clean_ma_so_dn,
            "action_type": normalized_action_type,
            "status": queued_status,
            "governance_status": normalized_governance_status,
            "requires_pdf_upload": bool(requires_pdf_upload),
            "evidence_upload_mode": evidence_upload_mode,
            "source_lookup_action_id": source_lookup_action_id,
            "idempotency_key": idempotency_key,
            "draft_status": draft_status,
            "count_review_status": count_review_status,
            "count_verification_required": count_verification_required,
            "submit_ready_flag": submit_ready_flag,
            "queue_mode": "inserted_new",
            "queue_review_work_ref_code": queue_work_refs["queue_review_ref"]["work_ref_code"],
            "queue_review_work_ref_short": queue_work_refs["queue_review_ref"]["work_ref_short"],
            "action_draft_work_ref_code": (
                clean_text(queue_work_refs["action_draft_ref"].get("work_ref_code"))
            ),
            "action_draft_work_ref_short": (
                clean_text(queue_work_refs["action_draft_ref"].get("work_ref_short"))
            ),
            "wr_text_trace_status": wr_text_trace_status,
            "evidence_registered_count": evidence_registered_count,
        }

    def _fetch_submit_action_row(
        self,
        *,
        action_ref: str = "",
        portal_action_id: int | None = None,
    ) -> dict[str, Any]:
        query = """
            SELECT
                pa.id,
                pa.action_ref,
                pa.action_type,
                pa.status,
                pa.governance_status,
                pa.governance_note,
                pa.idempotency_key,
                pa.requires_pdf_upload,
                pa.payload_json,
                pa.approved_by,
                pa.approved_at,
                pa.root_ref,
                pa.parent_ref,
                pa.lineage_path,
                c.id AS company_id,
                c.ma_so_dn,
                c.ten_dn
            FROM portal_actions pa
            JOIN companies c ON c.id = pa.company_id
            WHERE pa.action_type <> 'lookup_profile'
        """
        row = None
        if portal_action_id is not None:
            row = self.conn.execute(
                query + " AND pa.id = ?",
                (int(portal_action_id),),
            ).fetchone()
        elif clean_text(action_ref):
            normalized_action_ref = clean_text(action_ref)
            row = self.conn.execute(
                query + " AND pa.action_ref = ?",
                (normalized_action_ref,),
            ).fetchone()
            if row is None and normalized_action_ref.upper().startswith("SUBMIT-"):
                maybe_id = normalized_action_ref.split("-", 1)[-1]
                if maybe_id.isdigit():
                    row = self.conn.execute(
                        query + " AND pa.id = ?",
                        (int(maybe_id),),
                    ).fetchone()
        else:
            raise ValueError("Need action_ref or portal_action_id.")

        if row is None:
            raise LookupError("Submit action not found.")
        return dict(row)

    def update_submit_action_review(
        self,
        *,
        action_ref: str = "",
        portal_action_id: int | None = None,
        draft_status: str | None = None,
        count_review_status: str | None = None,
        governance_status: str | None = None,
        governance_note: str = "",
        review_actor: str = "",
        review_note: str = "",
        source_ref: str = "",
    ) -> dict[str, Any]:
        row = self._fetch_submit_action_row(
            action_ref=action_ref, portal_action_id=portal_action_id
        )
        action_id = int(row["id"])
        company_id = int(row["company_id"])
        clean_ma_so_dn = clean_text(row["ma_so_dn"])
        normalized_action_type = clean_text(row["action_type"]).lower()
        root_ref = clean_text(row["root_ref"]) or self.resolve_bhs_code(clean_ma_so_dn)
        base_lineage_path = clean_text(row["lineage_path"])
        payload_wrapper = json_object(row["payload_json"])
        normalized_payload = dict(payload_wrapper.get("payload") or {})
        count_verification_required = normalized_action_type in COUNT_SENSITIVE_SUBMIT_ACTIONS

        current_draft_status = (
            clean_text(payload_wrapper.get("draft_status"))
            or clean_text(normalized_payload.get("draft_status"))
            or "draft"
        ).lower()
        current_count_review_status = (
            clean_text(payload_wrapper.get("count_review_status"))
            or clean_text(normalized_payload.get("count_review_status"))
            or ("pending" if count_verification_required else "not_required")
        ).lower()
        current_governance_status = clean_text(row["governance_status"]).lower() or "not_reviewed"

        resolved_draft_status = clean_text(draft_status).lower() or current_draft_status
        resolved_count_review_status = (
            clean_text(count_review_status).lower() or current_count_review_status
        )
        resolved_governance_status = (
            clean_text(governance_status).lower() or current_governance_status
        )
        resolved_governance_note = clean_text(governance_note) or clean_text(row["governance_note"])
        review_actor_text = clean_text(review_actor)
        review_note_text = clean_text(review_note)

        if resolved_draft_status not in SUBMIT_DRAFT_STATUSES:
            raise ValueError(
                "Unsupported draft_status. Use one of: " + ", ".join(sorted(SUBMIT_DRAFT_STATUSES))
            )
        if resolved_governance_status not in SUBMIT_GOVERNANCE_STATUSES:
            raise ValueError(
                "Unsupported governance_status. Use one of: "
                + ", ".join(sorted(SUBMIT_GOVERNANCE_STATUSES))
            )
        if resolved_count_review_status not in SUBMIT_COUNT_REVIEW_STATUSES:
            raise ValueError(
                "Unsupported count_review_status. Use one of: "
                + ", ".join(sorted(SUBMIT_COUNT_REVIEW_STATUSES))
            )

        if count_verification_required:
            if resolved_count_review_status == "not_required":
                raise ValueError("Count review cannot be 'not_required' for WR/VIO/REVO actions.")
            normalized_payload = normalize_count_sensitive_payload(
                normalized_action_type,
                normalized_payload,
            )
        elif resolved_count_review_status == "verified":
            raise ValueError("Count review 'verified' is only valid for WR/VIO/REVO actions.")

        normalized_payload["draft_status"] = resolved_draft_status
        normalized_payload["count_review_status"] = resolved_count_review_status
        normalized_payload["count_verification_required"] = count_verification_required

        queued_status, submit_ready_flag = resolve_submit_queue_status(
            governance_status=resolved_governance_status,
            draft_status=resolved_draft_status,
            count_verification_required=count_verification_required,
            count_review_status=resolved_count_review_status,
        )
        normalized_payload["submit_ready_flag"] = submit_ready_flag

        queue_create_ref = build_phase2_queue_create_ref(ma_so_dn=clean_ma_so_dn)
        queue_review_ref = build_phase2_queue_review_ref(ma_so_dn=clean_ma_so_dn)
        queue_approval_ref = build_phase2_queue_approval_ref(ma_so_dn=clean_ma_so_dn)
        action_work_refs = build_phase2_queue_work_refs(clean_ma_so_dn, normalized_action_type)
        action_bundle = build_phase2_queue_action_bundle(
            ma_so_dn=clean_ma_so_dn,
            action_type=normalized_action_type,
            action_id=action_id,
        )
        resolved_action_ref = (
            action_bundle["action_ref"]["action_ref_code"]
            if action_bundle is not None
            else clean_text(row["action_ref"])
        )
        resolved_action_ref_short = (
            action_bundle["action_ref"]["action_ref_short"] if action_bundle is not None else ""
        )

        is_approval_transition = resolved_governance_status in APPROVED_GOVERNANCE_STATUSES.union(
            {"rejected"}
        )
        active_review_ref = queue_approval_ref if is_approval_transition else queue_review_ref
        active_step_code = clean_text(active_review_ref.get("step_code"))
        active_step_name = clean_text(active_review_ref.get("step_name"))

        before_state = {
            "status": clean_text(row["status"]),
            "draft_status": current_draft_status,
            "count_review_status": current_count_review_status,
            "governance_status": current_governance_status,
            "governance_note": clean_text(row["governance_note"]),
        }
        after_state = {
            "status": queued_status,
            "draft_status": resolved_draft_status,
            "count_review_status": resolved_count_review_status,
            "governance_status": resolved_governance_status,
            "governance_note": resolved_governance_note,
            "submit_ready_flag": submit_ready_flag,
        }
        payload_wrapper_updated = {
            **payload_wrapper,
            "ma_so_dn": clean_ma_so_dn,
            "action_type": normalized_action_type,
            "payload": normalized_payload,
            "draft_status": resolved_draft_status,
            "count_review_status": resolved_count_review_status,
            "count_verification_required": count_verification_required,
            "submit_ready_flag": submit_ready_flag,
            "queue_review_work_ref": payload_wrapper.get("queue_review_work_ref")
            or queue_create_ref,
            "action_entry_work_ref": payload_wrapper.get("action_entry_work_ref")
            or action_work_refs["action_entry_ref"],
            "action_draft_work_ref": payload_wrapper.get("action_draft_work_ref")
            or action_work_refs["action_draft_ref"],
            "latest_queue_review_work_ref": queue_review_ref,
            "latest_queue_approval_work_ref": queue_approval_ref if is_approval_transition else {},
            "action_ref": resolved_action_ref,
            "action_ref_short": resolved_action_ref_short,
            "last_review_update": {
                "review_actor": review_actor_text,
                "review_note": review_note_text,
                "review_source_ref": clean_text(source_ref),
                "review_step_code": active_step_code,
                "review_step_name": active_step_name,
                "review_work_ref_code": clean_text(active_review_ref.get("work_ref_code")),
                "review_work_ref_short": clean_text(active_review_ref.get("work_ref_short")),
                "updated_at": datetime.now(UTC).isoformat(),
                "before_state": before_state,
                "after_state": after_state,
            },
        }

        if clean_text(payload_wrapper.get("evidence_files")):
            payload_wrapper_updated["evidence_files"] = payload_wrapper.get("evidence_files")

        stage_step_name = (
            "submit_action_rejected"
            if resolved_governance_status == "rejected"
            else (
                "submit_action_queued"
                if submit_ready_flag
                else (
                    "submit_action_draft_review_pending"
                    if resolved_draft_status != "reviewed"
                    else (
                        "submit_action_count_review_pending"
                        if count_verification_required
                        and resolved_count_review_status != "verified"
                        else "submit_action_governance_pending"
                    )
                )
            )
        )
        stage_status = "queued" if submit_ready_flag else "pending_review"
        review_log_step_name = (
            "submit_action_approve_or_reject"
            if is_approval_transition
            else "submit_action_review_update"
        )
        review_log_message = (
            "Submit action approve/reject transition applied."
            if is_approval_transition
            else "Submit action review fields updated."
        )
        stage_message_map = {
            "submit_action_queued": "Submit action now passes review/governance gate and is queued.",
            "submit_action_rejected": "Submit action is rejected and blocked from portal execution.",
            "submit_action_draft_review_pending": "Submit action still waits for draft review.",
            "submit_action_count_review_pending": (
                "Submit action still waits for WR/VIO/REVO count verification."
            ),
            "submit_action_governance_pending": "Submit action still waits for governance approval.",
        }
        review_context = {
            "action_ref": resolved_action_ref,
            "action_ref_short": resolved_action_ref_short,
            "source_ref": clean_text(source_ref),
            "review_actor": review_actor_text,
            "review_note": review_note_text,
            "review_work_ref": active_review_ref,
            "before_state": before_state,
            "after_state": after_state,
        }

        approved_by_value = (
            review_actor_text or clean_text(row["approved_by"])
            if resolved_governance_status in APPROVED_GOVERNANCE_STATUSES
            else ""
        )
        approved_at_value = (
            datetime.now(UTC).isoformat()
            if resolved_governance_status in APPROVED_GOVERNANCE_STATUSES
            else None
        )

        with self.conn:
            self.conn.execute(
                """
                UPDATE portal_actions
                SET action_ref = ?,
                    status = ?,
                    governance_status = ?,
                    governance_note = ?,
                    payload_json = ?,
                    approved_by = ?,
                    approved_at = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    resolved_action_ref,
                    queued_status,
                    resolved_governance_status,
                    resolved_governance_note,
                    json_text(payload_wrapper_updated),
                    approved_by_value or None,
                    approved_at_value,
                    action_id,
                ),
            )
            self.conn.execute(
                """
                INSERT INTO portal_action_logs (
                    portal_action_id,
                    log_level,
                    step_name,
                    message,
                    context_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, 'info', ?, ?, ?, ?, ?, ?)
                """,
                (
                    action_id,
                    review_log_step_name,
                    review_log_message,
                    json_text(review_context),
                    root_ref,
                    str(action_id),
                    f"{base_lineage_path}/log/{active_step_code}/{review_log_step_name}",
                ),
            )
            self.conn.execute(
                """
                INSERT INTO workflow_checkpoints (
                    checkpoint_name,
                    phase_code,
                    status,
                    company_id,
                    portal_action_id,
                    state_json,
                    fallback_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, 'phase_2_review', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "submit_action_review_updated",
                    "applied",
                    company_id,
                    action_id,
                    json_text(review_context),
                    json_text(
                        {
                            "fallback": "review_v_submit_action_logs_then_adjust_fields",
                            "review_step_code": active_step_code,
                        }
                    ),
                    root_ref,
                    str(action_id),
                    f"{base_lineage_path}/checkpoint/{active_step_code}/submit_action_review_updated",
                ),
            )
            self.conn.execute(
                """
                INSERT INTO portal_action_logs (
                    portal_action_id,
                    log_level,
                    step_name,
                    message,
                    context_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, 'info', ?, ?, ?, ?, ?, ?)
                """,
                (
                    action_id,
                    stage_step_name,
                    stage_message_map[stage_step_name],
                    json_text(review_context),
                    root_ref,
                    str(action_id),
                    f"{base_lineage_path}/log/{active_step_code}/{stage_step_name}",
                ),
            )
            self.conn.execute(
                """
                INSERT INTO workflow_checkpoints (
                    checkpoint_name,
                    phase_code,
                    status,
                    company_id,
                    portal_action_id,
                    state_json,
                    fallback_json,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, 'phase_2', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    stage_step_name,
                    stage_status,
                    company_id,
                    action_id,
                    json_text(review_context),
                    json_text(
                        {
                            "fallback": "reopen_review_lane_and_adjust_statuses",
                            "review_step_code": active_step_code,
                            "queue_review_work_ref": queue_review_ref,
                        }
                    ),
                    root_ref,
                    str(action_id),
                    f"{base_lineage_path}/checkpoint/{active_step_code}/{stage_step_name}",
                ),
            )

        return {
            "action_id": action_id,
            "action_ref": resolved_action_ref,
            "action_ref_short": resolved_action_ref_short,
            "company_id": company_id,
            "ma_so_dn": clean_ma_so_dn,
            "ten_dn": clean_text(row["ten_dn"]),
            "action_type": normalized_action_type,
            "status": queued_status,
            "governance_status": resolved_governance_status,
            "draft_status": resolved_draft_status,
            "count_review_status": resolved_count_review_status,
            "count_verification_required": count_verification_required,
            "submit_ready_flag": submit_ready_flag,
            "queue_review_work_ref_code": clean_text(queue_review_ref.get("work_ref_code")),
            "queue_review_work_ref_short": clean_text(queue_review_ref.get("work_ref_short")),
            "queue_approval_work_ref_code": clean_text(queue_approval_ref.get("work_ref_code")),
            "queue_approval_work_ref_short": clean_text(queue_approval_ref.get("work_ref_short")),
            "action_draft_work_ref_code": clean_text(
                action_work_refs["action_draft_ref"].get("work_ref_code")
            ),
            "action_draft_work_ref_short": clean_text(
                action_work_refs["action_draft_ref"].get("work_ref_short")
            ),
            "review_step_code": active_step_code,
            "review_step_name": active_step_name,
            "review_mode": "approval" if is_approval_transition else "review",
            "review_actor": review_actor_text,
            "review_note": review_note_text,
        }

    def preview_purge_bhs(self, ma_so_dn: str) -> dict[str, Any]:
        clean_ma_so_dn = clean_text(ma_so_dn)
        row = self.conn.execute(
            """
            SELECT id, ma_so_dn, ten_dn, root_ref, first_seen_at, last_seen_at
            FROM companies
            WHERE ma_so_dn = ?
            """,
            (clean_ma_so_dn,),
        ).fetchone()
        if row is None:
            return {
                "found": False,
                "ma_so_dn": clean_ma_so_dn,
                "message": "BHS not found.",
            }

        company_id = int(row["id"])
        related_counts = {
            "company_portal_profiles": int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM company_portal_profiles WHERE company_id = ?",
                    (company_id,),
                ).fetchone()[0]
            ),
            "company_portal_detail_nodes": int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM company_portal_detail_nodes WHERE company_id = ?",
                    (company_id,),
                ).fetchone()[0]
            ),
            "company_portal_detail_facts": int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM company_portal_detail_facts WHERE company_id = ?",
                    (company_id,),
                ).fetchone()[0]
            ),
            "company_portal_table_cells": int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM company_portal_table_cells WHERE company_id = ?",
                    (company_id,),
                ).fetchone()[0]
            ),
            "portal_actions": int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM portal_actions WHERE company_id = ?",
                    (company_id,),
                ).fetchone()[0]
            ),
            "workflow_checkpoints": int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM workflow_checkpoints WHERE company_id = ?",
                    (company_id,),
                ).fetchone()[0]
            ),
            "enterprise_history_logs": int(
                self.conn.execute(
                    "SELECT COUNT(*) FROM enterprise_history_logs WHERE company_id = ?",
                    (company_id,),
                ).fetchone()[0]
            ),
        }
        return {
            "found": True,
            "company_id": company_id,
            "ma_so_dn": clean_text(row["ma_so_dn"]),
            "ten_dn": clean_text(row["ten_dn"]),
            "root_ref": clean_text(row["root_ref"]),
            "first_seen_at": clean_text(row["first_seen_at"]),
            "last_seen_at": clean_text(row["last_seen_at"]),
            "related_counts": related_counts,
        }

    def purge_bhs(self, ma_so_dn: str) -> dict[str, Any]:
        preview = self.preview_purge_bhs(ma_so_dn)
        if not preview.get("found"):
            return preview

        company_id = int(preview["company_id"])
        with self.conn:
            self.conn.execute("DELETE FROM companies WHERE id = ?", (company_id,))
        preview["deleted"] = True
        preview["message"] = "BHS deleted from SQLite."
        return preview

    @staticmethod
    def build_bhs_code(ma_so_dn: str) -> str:
        clean_ma_so_dn = clean_text(ma_so_dn)
        return f"BHS_{clean_ma_so_dn}"

    @staticmethod
    def build_bhs_year_code(created_at: datetime) -> str:
        timestamp = created_at.astimezone(UTC) if created_at.tzinfo else created_at
        return f"BHS_{timestamp.year % 100:02d}"

    def _upsert_company(
        self,
        ma_so_dn: str,
        profile: dict[str, Any],
        fields: dict[str, Any],
        root_ref: str,
        lineage_path: str,
    ) -> int:
        self.conn.execute(
            """
            INSERT INTO companies (
                ma_so_dn,
                ten_dn,
                ten_viet_tat,
                trang_thai_doanh_nghiep,
                trang_thai_hau_kiem,
                trang_thai_khoa,
                raw_json,
                normalized_json,
                root_ref,
                parent_ref,
                lineage_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
            ON CONFLICT(ma_so_dn) DO UPDATE SET
                ten_dn = COALESCE(NULLIF(excluded.ten_dn, ''), companies.ten_dn),
                ten_viet_tat = COALESCE(NULLIF(excluded.ten_viet_tat, ''), companies.ten_viet_tat),
                trang_thai_doanh_nghiep = COALESCE(
                    NULLIF(excluded.trang_thai_doanh_nghiep, ''),
                    companies.trang_thai_doanh_nghiep
                ),
                trang_thai_hau_kiem = COALESCE(
                    NULLIF(excluded.trang_thai_hau_kiem, ''),
                    companies.trang_thai_hau_kiem
                ),
                trang_thai_khoa = COALESCE(
                    NULLIF(excluded.trang_thai_khoa, ''),
                    companies.trang_thai_khoa
                ),
                raw_json = excluded.raw_json,
                normalized_json = excluded.normalized_json,
                root_ref = excluded.root_ref,
                lineage_path = excluded.lineage_path,
                last_seen_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                ma_so_dn,
                clean_text(profile.get("ten_dn")),
                clean_text(profile.get("ten_viet_tat")),
                clean_text(profile.get("trang_thai_doanh_nghiep")),
                clean_text(profile.get("trang_thai_hau_kiem")),
                clean_text(profile.get("trang_thai_khoa")),
                json_text(fields),
                json_text(profile),
                root_ref,
                lineage_path,
            ),
        )
        row = self.conn.execute(
            "SELECT id FROM companies WHERE ma_so_dn = ?", (ma_so_dn,)
        ).fetchone()
        return int(row["id"])

    def _upsert_company_profile(
        self,
        company_id: int,
        ma_so_dn: str,
        profile: dict[str, Any],
        fields: dict[str, Any],
        root_ref: str,
        lineage_path: str,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO company_portal_profiles (
                company_id,
                portal_ma_so_dn,
                portal_ma_noi_bo,
                profile_status,
                raw_profile_json,
                normalized_profile_json,
                root_ref,
                parent_ref,
                lineage_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(company_id) DO UPDATE SET
                portal_ma_so_dn = excluded.portal_ma_so_dn,
                portal_ma_noi_bo = excluded.portal_ma_noi_bo,
                profile_status = excluded.profile_status,
                raw_profile_json = excluded.raw_profile_json,
                normalized_profile_json = excluded.normalized_profile_json,
                root_ref = excluded.root_ref,
                parent_ref = excluded.parent_ref,
                lineage_path = excluded.lineage_path,
                synced_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                company_id,
                clean_text(profile.get("portal_ma_so_dn")) or ma_so_dn,
                clean_text(profile.get("portal_ma_noi_bo")),
                clean_text(profile.get("trang_thai_doanh_nghiep")),
                json_text(fields),
                json_text(profile),
                root_ref,
                str(company_id),
                lineage_path,
            ),
        )

    def _insert_portal_action(
        self,
        company_id: int,
        item: dict[str, Any],
        source_ref: str,
        run_ref: str,
        root_ref: str,
        *,
        write_mode: str,
    ) -> int:
        status = clean_text(item.get("status")) or "needs_review"
        action_status = "completed" if status == "found" else status
        parent_ref = str(company_id)
        root_path = clean_text(item.get("bhs_year_path")) or (
            f"bia_ho_so/{root_ref}" if is_bhs_root_ref(root_ref) else f"company/{root_ref}"
        )
        lineage_path = f"{root_path}/portal_action/lookup/{run_ref}"
        payload = {
            "ma_so_dn": item.get("ma_so_dn"),
            "source_ref": source_ref,
            "run_ref": run_ref,
            "sqlite_storage_mode": write_mode,
            "fields": item.get("fields") or {},
        }
        cursor = self.conn.execute(
            """
            INSERT INTO portal_actions (
                company_id,
                action_type,
                status,
                governance_status,
                payload_json,
                submit_result_json,
                last_error,
                root_ref,
                parent_ref,
                lineage_path
            )
            VALUES (?, 'lookup_profile', ?, 'not_reviewed', ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                action_status,
                json_text(payload),
                json_text(item.get("detail_summary") or {}),
                clean_text(item.get("message")) if status == "needs_review" else "",
                root_ref,
                parent_ref,
                lineage_path,
            ),
        )
        return int(cursor.lastrowid)

    def _mark_company_profile_synced_action(self, company_id: int, action_id: int) -> None:
        self.conn.execute(
            """
            UPDATE company_portal_profiles
            SET synced_by_action_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE company_id = ?
            """,
            (action_id, company_id),
        )

    def _insert_company_detail_nodes(
        self,
        company_id: int,
        action_id: int,
        item: dict[str, Any],
        root_ref: str,
    ) -> None:
        detail_scrape = item.get("detail_scrape") or {}
        tree_nodes = detail_scrape.get("tree_nodes") or []
        if not tree_nodes:
            return

        rows = []
        default_detail_path = (
            clean_text(item.get("bhs_year_path")) or f"bia_ho_so/{root_ref}"
        ) + "/portal_detail_full_scrape"
        for node in tree_nodes:
            rows.append(
                (
                    company_id,
                    action_id,
                    clean_text(node.get("node_kind")) or "leaf",
                    clean_text(node.get("node_code")) or "unknown",
                    clean_text(node.get("node_label")) or "unknown",
                    clean_text(node.get("node_value")),
                    clean_text(node.get("source_area")),
                    clean_text(node.get("selector_hint")),
                    int(node.get("display_order") or 0),
                    json_text(node.get("raw_json") or {}),
                    clean_text(node.get("collapse_state")) or "collapsed",
                    clean_text(node.get("lineage_level")) or clean_text(node.get("node_kind")),
                    clean_text(node.get("root_ref")) or root_ref,
                    clean_text(node.get("parent_ref")),
                    clean_text(node.get("lineage_path")) or default_detail_path,
                )
            )

        self.conn.executemany(
            """
            INSERT INTO company_portal_detail_nodes (
                company_id,
                portal_action_id,
                node_kind,
                node_code,
                node_label,
                node_value,
                source_area,
                selector_hint,
                display_order,
                raw_json,
                collapse_state,
                lineage_level,
                root_ref,
                parent_ref,
                lineage_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )

    def _insert_company_detail_relations(
        self,
        company_id: int,
        action_id: int,
        item: dict[str, Any],
        root_ref: str,
    ) -> None:
        detail_scrape = item.get("detail_scrape") or {}
        if not detail_scrape:
            return

        root_path = clean_text(item.get("bhs_year_path")) or (
            f"bia_ho_so/{root_ref}" if is_bhs_root_ref(root_ref) else f"company/{root_ref}"
        )
        detail_branch_path = f"{root_path}/portal_detail_full_scrape"
        fact_rows: list[tuple[Any, ...]] = []
        cell_rows: list[tuple[Any, ...]] = []
        fact_order = 0
        cell_order = 0

        def push_fact(
            *,
            fact_source: str,
            branch_code: str,
            branch_label: str,
            field_code: str,
            field_label: str,
            field_value: Any,
            parent_ref: str,
            lineage_path: str,
            table_code: str = "",
            row_code: str = "",
            value_type: str = "text",
            raw_json: Any = None,
        ) -> None:
            nonlocal fact_order
            fact_order += 1
            fact_rows.append(
                (
                    company_id,
                    action_id,
                    clean_text(fact_source) or "unknown",
                    clean_text(branch_code),
                    clean_text(branch_label),
                    clean_text(table_code),
                    clean_text(row_code),
                    clean_text(field_code) or f"fact_{fact_order:05d}",
                    clean_text(field_label) or clean_text(field_code) or f"fact_{fact_order:05d}",
                    clean_text(field_value),
                    searchable_text(field_value),
                    clean_text(value_type) or "text",
                    fact_order,
                    json_text(raw_json or {}),
                    "leaf",
                    root_ref,
                    clean_text(parent_ref),
                    clean_text(lineage_path),
                )
            )

        def push_cell(
            *,
            table_code: str,
            table_caption: str,
            row_index: int,
            col_index: int,
            column_name: str,
            cell_value: Any,
            parent_ref: str,
            lineage_path: str,
            is_header: int = 0,
            raw_json: Any = None,
        ) -> None:
            nonlocal cell_order
            cell_order += 1
            cell_rows.append(
                (
                    company_id,
                    action_id,
                    clean_text(table_code) or "table_unknown",
                    clean_text(table_caption),
                    int(row_index),
                    int(col_index),
                    clean_text(column_name),
                    clean_text(cell_value),
                    searchable_text(cell_value),
                    int(is_header),
                    cell_order,
                    json_text(raw_json or {}),
                    "leaf",
                    root_ref,
                    clean_text(parent_ref),
                    clean_text(lineage_path),
                )
            )

        metadata_parent = f"{detail_branch_path}/metadata"
        for key in ["title", "url", "scraped_at_client"]:
            value = detail_scrape.get(key)
            if clean_text(value):
                push_fact(
                    fact_source="metadata",
                    branch_code="detail_metadata",
                    branch_label="Thong tin ky thuat cua trang chi tiet",
                    field_code=f"metadata_{key}",
                    field_label=key,
                    field_value=value,
                    parent_ref=metadata_parent,
                    lineage_path=f"{metadata_parent}/{key}",
                    raw_json={"key": key, "value": value},
                )

        visible_text_parent = f"{detail_branch_path}/visible_text"
        for line_index, line in enumerate(detail_scrape.get("text_lines") or [], start=1):
            if not clean_text(line):
                continue
            push_fact(
                fact_source="text_line",
                branch_code="visible_text",
                branch_label="Toan bo text hien thi tren trang sau khi scroll",
                field_code=f"text_line_{line_index:04d}",
                field_label=f"text_line_{line_index:04d}",
                field_value=line,
                parent_ref=visible_text_parent,
                lineage_path=f"{visible_text_parent}/text_line_{line_index:04d}",
                raw_json={"line_index": line_index, "line": line},
            )

        heading_parent = f"{detail_branch_path}/headings"
        for heading in detail_scrape.get("headings") or []:
            heading_index = int(heading.get("heading_index") or 0)
            heading_code = f"heading_{heading_index + 1:04d}"
            push_fact(
                fact_source="heading",
                branch_code="headings",
                branch_label="Tieu de/khoi muc tren trang",
                field_code=heading_code,
                field_label=clean_text(heading.get("tag")) or "heading",
                field_value=heading.get("text"),
                parent_ref=heading_parent,
                lineage_path=f"{heading_parent}/{heading_code}",
                raw_json=heading,
            )

        portal_sections_parent = f"{detail_branch_path}/portal_sections"
        portal_sections = detail_scrape.get("portal_sections") or []
        for section in portal_sections:
            section_code = clean_text(section.get("section_code")) or "portal_section"
            section_label = clean_text(section.get("section_label")) or section_code
            if section_code == "status_history":
                section_path = f"{detail_branch_path}/{section_code}"
            else:
                section_path = f"{portal_sections_parent}/{section_code}"

            for field in section.get("fields") or []:
                field_code = clean_text(field.get("field_code")) or "field"
                push_fact(
                    fact_source=clean_text(field.get("fact_source")) or "portal_field",
                    branch_code=section_code,
                    branch_label=section_label,
                    field_code=field_code,
                    field_label=field.get("field_label") or field_code,
                    field_value=field.get("field_value"),
                    parent_ref=section_path,
                    lineage_path=f"{section_path}/{field_code}",
                    value_type="text",
                    raw_json=field,
                )

            for table in section.get("tables") or []:
                table_code = clean_text(table.get("table_code")) or "portal_table"
                table_path = f"{section_path}/{table_code}"
                table_caption = clean_text(table.get("table_caption")) or section_label
                headers = [clean_text(header) for header in (table.get("headers") or [])]

                for col_index, header in enumerate(headers, start=1):
                    if not header:
                        continue
                    push_cell(
                        table_code=table_code,
                        table_caption=table_caption,
                        row_index=0,
                        col_index=col_index,
                        column_name=header,
                        cell_value=header,
                        is_header=1,
                        parent_ref=table_path,
                        lineage_path=f"{table_path}/header_{col_index:04d}",
                        raw_json={
                            "header": header,
                            "col_index": col_index,
                            "section_code": section_code,
                        },
                    )

                for row_position, row in enumerate(table.get("rows") or [], start=1):
                    row_cells = row.get("cells") or []
                    row_code = f"{table_code}_row_{row_position:04d}"
                    for col_index, cell_value in enumerate(row_cells, start=1):
                        header_name = (
                            headers[col_index - 1]
                            if col_index - 1 < len(headers)
                            else f"col_{col_index:04d}"
                        )
                        cell_path = f"{table_path}/row_{row_position:04d}/col_{col_index:04d}"
                        push_cell(
                            table_code=table_code,
                            table_caption=table_caption,
                            row_index=row_position,
                            col_index=col_index,
                            column_name=header_name,
                            cell_value=cell_value,
                            parent_ref=table_path,
                            lineage_path=cell_path,
                            raw_json={
                                "section_code": section_code,
                                "row_index": row_position,
                                "col_index": col_index,
                                "column_name": header_name,
                                "cell_value": cell_value,
                            },
                        )
                        push_fact(
                            fact_source="table_cell",
                            branch_code=section_code,
                            branch_label=section_label,
                            table_code=table_code,
                            row_code=row_code,
                            field_code=f"{row_code}_col_{col_index:04d}",
                            field_label=header_name,
                            field_value=cell_value,
                            parent_ref=table_path,
                            lineage_path=cell_path,
                            raw_json={
                                "section_code": section_code,
                                "table_caption": table_caption,
                                "row_index": row_position,
                                "col_index": col_index,
                                "column_name": header_name,
                                "cell_value": cell_value,
                            },
                        )

        if fact_rows:
            self.conn.executemany(
                """
                INSERT INTO company_portal_detail_facts (
                    company_id,
                    portal_action_id,
                    fact_source,
                    branch_code,
                    branch_label,
                    table_code,
                    row_code,
                    field_code,
                    field_label,
                    field_value,
                    field_value_normalized,
                    value_type,
                    display_order,
                    raw_json,
                    lineage_level,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                fact_rows,
            )

        if cell_rows:
            self.conn.executemany(
                """
                INSERT INTO company_portal_table_cells (
                    company_id,
                    portal_action_id,
                    table_code,
                    table_caption,
                    row_index,
                    col_index,
                    column_name,
                    cell_value,
                    cell_value_normalized,
                    is_header,
                    display_order,
                    raw_json,
                    lineage_level,
                    root_ref,
                    parent_ref,
                    lineage_path
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                cell_rows,
            )

    def _append_enterprise_history_deltas(
        self,
        company_id: int,
        action_id: int,
        item: dict[str, Any],
        root_ref: str,
    ) -> dict[str, Any]:
        status = clean_text(item.get("status")) or "needs_review"
        summary: dict[str, Any] = {
            "mode": "delta_compare_append_history",
            "status": status,
            "previous_action_id": None,
            "history_event_count": 0,
            "change_counts": {},
            "skipped_reason": "",
        }
        if status != "found":
            summary["skipped_reason"] = "lookup_status_not_found"
            return summary

        detail_scrape = item.get("detail_scrape") or {}
        if not detail_scrape:
            summary["skipped_reason"] = "detail_scrape_missing"
            return summary

        previous_action_id = self._find_previous_lookup_action_id(company_id, action_id)
        summary["previous_action_id"] = previous_action_id

        current_snapshot = self._build_current_business_snapshot(item)
        previous_snapshot = (
            self._load_previous_business_snapshot(company_id, previous_action_id)
            if previous_action_id is not None
            else {"fields": {}, "rows": {}}
        )
        change_events = self._compare_business_snapshots(
            current_snapshot=current_snapshot,
            previous_snapshot=previous_snapshot,
        )
        if not change_events:
            summary["skipped_reason"] = "no_business_delta_detected"
            return summary

        counts: dict[str, int] = {}
        for event in change_events:
            change_type = clean_text(event.get("change_type")) or "changed_field"
            counts[change_type] = counts.get(change_type, 0) + 1
            self._insert_enterprise_history_event(
                company_id=company_id,
                action_id=action_id,
                item=item,
                root_ref=root_ref,
                event=event,
            )

        summary["history_event_count"] = len(change_events)
        summary["change_counts"] = counts
        return summary

    def _prune_previous_lookup_snapshots(
        self,
        company_id: int,
        *,
        keep_action_id: int,
    ) -> dict[str, Any]:
        action_rows = self.conn.execute(
            """
            SELECT id
            FROM portal_actions
            WHERE company_id = ?
              AND action_type = 'lookup_profile'
              AND id <> ?
            ORDER BY id
            """,
            (company_id, keep_action_id),
        ).fetchall()
        action_ids = [int(row["id"]) for row in action_rows]
        summary = {
            "mode": "current_state_prune_previous_lookup_snapshots",
            "company_id": company_id,
            "keep_action_id": keep_action_id,
            "deleted_action_count": len(action_ids),
            "deleted_action_ids": action_ids,
            "deleted_rows": {
                "company_portal_detail_nodes": 0,
                "company_portal_detail_facts": 0,
                "company_portal_table_cells": 0,
                "portal_action_logs": 0,
                "workflow_checkpoints": 0,
                "portal_snapshots": 0,
                "enterprise_history_logs": 0,
                "portal_actions": 0,
            },
        }
        if not action_ids:
            summary["skipped_reason"] = "no_previous_lookup_snapshots"
            return summary

        placeholders = ",".join("?" for _ in action_ids)
        params: tuple[Any, ...] = (company_id, *action_ids)
        delete_specs = [
            (
                "company_portal_detail_nodes",
                (
                    "DELETE FROM company_portal_detail_nodes "
                    f"WHERE company_id = ? AND portal_action_id IN ({placeholders})"
                ),
                params,
            ),
            (
                "company_portal_detail_facts",
                (
                    "DELETE FROM company_portal_detail_facts "
                    f"WHERE company_id = ? AND portal_action_id IN ({placeholders})"
                ),
                params,
            ),
            (
                "company_portal_table_cells",
                (
                    "DELETE FROM company_portal_table_cells "
                    f"WHERE company_id = ? AND portal_action_id IN ({placeholders})"
                ),
                params,
            ),
            (
                "portal_action_logs",
                ("DELETE FROM portal_action_logs " f"WHERE portal_action_id IN ({placeholders})"),
                tuple(action_ids),
            ),
            (
                "workflow_checkpoints",
                (
                    "DELETE FROM workflow_checkpoints "
                    f"WHERE company_id = ? AND portal_action_id IN ({placeholders})"
                ),
                params,
            ),
            (
                "portal_snapshots",
                (
                    "DELETE FROM portal_snapshots "
                    f"WHERE company_id = ? AND portal_action_id IN ({placeholders})"
                ),
                params,
            ),
            (
                "enterprise_history_logs",
                (
                    "DELETE FROM enterprise_history_logs "
                    f"WHERE company_id = ? AND portal_action_id IN ({placeholders})"
                ),
                params,
            ),
            (
                "portal_actions",
                f"DELETE FROM portal_actions WHERE id IN ({placeholders})",
                tuple(action_ids),
            ),
        ]
        for table_name, sql, sql_params in delete_specs:
            cursor = self.conn.execute(sql, sql_params)
            summary["deleted_rows"][table_name] = int(cursor.rowcount or 0)
        return summary

    def _find_previous_lookup_action_id(self, company_id: int, action_id: int) -> int | None:
        row = self.conn.execute(
            """
            SELECT id
            FROM portal_actions
            WHERE company_id = ?
              AND action_type = 'lookup_profile'
              AND id < ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (company_id, action_id),
        ).fetchone()
        if row is None:
            return None
        return int(row["id"])

    def _build_current_business_snapshot(self, item: dict[str, Any]) -> dict[str, Any]:
        detail_scrape = item.get("detail_scrape") or {}
        portal_sections = detail_scrape.get("portal_sections") or []
        fields_snapshot: dict[str, dict[str, Any]] = {}
        rows_snapshot: dict[str, dict[str, Any]] = {}
        field_occurrences: dict[str, int] = {}

        for section in portal_sections:
            section_code = clean_text(section.get("section_code")) or "portal_section"
            section_label = clean_text(section.get("section_label_vi")) or clean_text(
                section.get("section_label")
            )
            history_type = SECTION_HISTORY_TYPE_MAP.get(section_code, "other")

            for field in section.get("fields") or []:
                field_label = clean_text(field.get("field_label")) or clean_text(
                    field.get("field_code")
                )
                field_value = clean_text(field.get("field_value"))
                field_key_root = searchable_text(field_label) or clean_text(field.get("field_code"))
                if not field_key_root:
                    continue
                occurrence_key = f"{section_code}|{field_key_root}"
                field_occurrences[occurrence_key] = field_occurrences.get(occurrence_key, 0) + 1
                snapshot_key = f"{occurrence_key}|{field_occurrences[occurrence_key]:03d}"
                fields_snapshot[snapshot_key] = {
                    "snapshot_key": snapshot_key,
                    "history_type": "status" if is_status_label(field_label) else history_type,
                    "branch_code": section_code,
                    "branch_label": section_label,
                    "table_code": "",
                    "row_key": "",
                    "field_label": field_label,
                    "field_value": field_value,
                    "raw_json": field.get("raw_json") or field,
                }

            for table in section.get("tables") or []:
                table_code = clean_text(table.get("table_code")) or "portal_table"
                table_caption = clean_text(table.get("table_caption")) or section_label
                headers = [clean_text(header) for header in (table.get("headers") or [])]
                row_occurrences: dict[str, int] = {}
                for row_index, row in enumerate(table.get("rows") or [], start=1):
                    row_record = self._build_row_snapshot_record(
                        branch_code=section_code,
                        branch_label=section_label,
                        table_code=table_code,
                        table_caption=table_caption,
                        row_index=row_index,
                        headers=headers,
                        row_cells=row.get("cells") or [],
                        raw_json=row,
                    )
                    base_key = f"{section_code}|{table_code}|{row_record['row_identity']}"
                    row_occurrences[base_key] = row_occurrences.get(base_key, 0) + 1
                    snapshot_key = f"{base_key}|{row_occurrences[base_key]:03d}"
                    row_record["snapshot_key"] = snapshot_key
                    row_record["history_type"] = history_type
                    rows_snapshot[snapshot_key] = row_record

        return {"fields": fields_snapshot, "rows": rows_snapshot}

    def _load_previous_business_snapshot(
        self,
        company_id: int,
        portal_action_id: int,
    ) -> dict[str, Any]:
        fields_snapshot: dict[str, dict[str, Any]] = {}
        rows_snapshot: dict[str, dict[str, Any]] = {}
        field_occurrences: dict[str, int] = {}

        fact_rows = self.conn.execute(
            """
            SELECT branch_code, branch_label, field_code, field_label, field_value, raw_json
            FROM company_portal_detail_facts
            WHERE company_id = ?
              AND portal_action_id = ?
              AND branch_code = 'enterprise_information'
              AND COALESCE(table_code, '') = ''
            ORDER BY display_order, id
            """,
            (company_id, portal_action_id),
        ).fetchall()
        for row in fact_rows:
            field_label = clean_text(row["field_label"]) or clean_text(row["field_code"])
            field_key_root = searchable_text(field_label) or clean_text(row["field_code"])
            if not field_key_root:
                continue
            branch_code = clean_text(row["branch_code"]) or "enterprise_information"
            occurrence_key = f"{branch_code}|{field_key_root}"
            field_occurrences[occurrence_key] = field_occurrences.get(occurrence_key, 0) + 1
            snapshot_key = f"{occurrence_key}|{field_occurrences[occurrence_key]:03d}"
            fields_snapshot[snapshot_key] = {
                "snapshot_key": snapshot_key,
                "history_type": "status" if is_status_label(field_label) else "profile",
                "branch_code": branch_code,
                "branch_label": clean_text(row["branch_label"]),
                "table_code": "",
                "row_key": "",
                "field_label": field_label,
                "field_value": clean_text(row["field_value"]),
                "raw_json": json.loads(row["raw_json"] or "{}"),
            }

        cell_rows = self.conn.execute(
            """
            SELECT table_code, table_caption, row_index, col_index, column_name, cell_value, raw_json
            FROM company_portal_table_cells
            WHERE company_id = ?
              AND portal_action_id = ?
              AND row_index > 0
            ORDER BY table_code, row_index, col_index, id
            """,
            (company_id, portal_action_id),
        ).fetchall()
        grouped_rows: dict[tuple[str, int], list[sqlite3.Row]] = {}
        for row in cell_rows:
            grouped_rows.setdefault(
                (clean_text(row["table_code"]), int(row["row_index"])), []
            ).append(row)

        table_occurrences: dict[str, int] = {}
        for (table_code, row_index), row_cells in grouped_rows.items():
            branch_code = self._infer_branch_code_from_table_code(table_code)
            branch_label = clean_text(row_cells[0]["table_caption"]) or branch_code
            row_record = self._build_row_snapshot_record_from_db(
                branch_code=branch_code,
                branch_label=branch_label,
                table_code=table_code,
                table_caption=clean_text(row_cells[0]["table_caption"]),
                row_index=row_index,
                row_cells=row_cells,
            )
            base_key = f"{branch_code}|{table_code}|{row_record['row_identity']}"
            table_occurrences[base_key] = table_occurrences.get(base_key, 0) + 1
            snapshot_key = f"{base_key}|{table_occurrences[base_key]:03d}"
            row_record["snapshot_key"] = snapshot_key
            row_record["history_type"] = SECTION_HISTORY_TYPE_MAP.get(branch_code, "other")
            rows_snapshot[snapshot_key] = row_record

        return {"fields": fields_snapshot, "rows": rows_snapshot}

    def _compare_business_snapshots(
        self,
        *,
        current_snapshot: dict[str, Any],
        previous_snapshot: dict[str, Any],
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []

        previous_fields = previous_snapshot.get("fields") or {}
        for snapshot_key, current_field in (current_snapshot.get("fields") or {}).items():
            previous_field = previous_fields.get(snapshot_key)
            if previous_field is None:
                change_type = (
                    "status_changed" if current_field["history_type"] == "status" else "new_field"
                )
                events.append(
                    {
                        **current_field,
                        "change_type": change_type,
                        "old_value": "",
                        "new_value": current_field["field_value"],
                    }
                )
                continue
            if clean_text(previous_field.get("field_value")) == clean_text(
                current_field.get("field_value")
            ):
                continue
            change_type = (
                "status_changed" if current_field["history_type"] == "status" else "changed_field"
            )
            events.append(
                {
                    **current_field,
                    "change_type": change_type,
                    "old_value": clean_text(previous_field.get("field_value")),
                    "new_value": clean_text(current_field.get("field_value")),
                }
            )

        previous_rows = previous_snapshot.get("rows") or {}
        for snapshot_key, current_row in (current_snapshot.get("rows") or {}).items():
            previous_row = previous_rows.get(snapshot_key)
            if previous_row is None:
                events.append(
                    {
                        **current_row,
                        "change_type": "new_row",
                        "old_value": "",
                        "new_value": current_row["row_text"],
                    }
                )
                continue
            if clean_text(previous_row.get("row_text")) == clean_text(current_row.get("row_text")):
                continue
            if clean_text(previous_row.get("row_hash")) == clean_text(current_row.get("row_hash")):
                continue
            previous_cells = previous_row.get("cells_by_column") or {}
            current_cells = current_row.get("cells_by_column") or {}
            column_names = list(dict.fromkeys([*previous_cells.keys(), *current_cells.keys()]))
            has_cell_change = False
            for column_name in column_names:
                old_value = clean_text(previous_cells.get(column_name))
                new_value = clean_text(current_cells.get(column_name))
                if old_value == new_value:
                    continue
                has_cell_change = True
                events.append(
                    {
                        **current_row,
                        "change_type": (
                            "status_changed" if is_status_label(column_name) else "changed_field"
                        ),
                        "field_label": column_name,
                        "old_value": old_value,
                        "new_value": new_value,
                    }
                )
            if has_cell_change:
                continue
            if clean_text(previous_row.get("row_text")) == clean_text(current_row.get("row_text")):
                continue
            events.append(
                {
                    **current_row,
                    "change_type": "changed_field",
                    "field_label": current_row.get("table_caption")
                    or current_row.get("table_code"),
                    "old_value": clean_text(previous_row.get("row_text")),
                    "new_value": clean_text(current_row.get("row_text")),
                }
            )

        return events

    def _build_row_snapshot_record(
        self,
        *,
        branch_code: str,
        branch_label: str,
        table_code: str,
        table_caption: str,
        row_index: int,
        headers: list[str],
        row_cells: list[Any],
        raw_json: Any,
    ) -> dict[str, Any]:
        ordered_columns = self._build_ordered_row_columns_from_lists(headers, row_cells)
        row_identity = self._build_row_identity(ordered_columns)
        row_text = " | ".join(
            clean_text(column["cell_value"])
            for column in ordered_columns
            if clean_text(column["cell_value"])
        )
        row_hash = build_event_hash(
            branch_code,
            table_code,
            json_text(
                [
                    {
                        "column_name": column["column_name"],
                        "column_base_name": column["column_base_name"],
                        "cell_value": column["cell_value"],
                    }
                    for column in ordered_columns
                ]
            ),
        )
        return {
            "branch_code": branch_code,
            "branch_label": branch_label,
            "table_code": table_code,
            "table_caption": table_caption,
            "row_index": row_index,
            "row_identity": row_identity,
            "row_hash": row_hash,
            "row_text": row_text,
            "ordered_columns": ordered_columns,
            "cells_by_column": {
                column["column_name"]: clean_text(column["cell_value"])
                for column in ordered_columns
            },
            "raw_json": raw_json or {},
        }

    def _build_row_snapshot_record_from_db(
        self,
        *,
        branch_code: str,
        branch_label: str,
        table_code: str,
        table_caption: str,
        row_index: int,
        row_cells: list[sqlite3.Row],
    ) -> dict[str, Any]:
        ordered_columns = self._build_ordered_row_columns_from_db(row_cells)
        row_identity = self._build_row_identity(ordered_columns)
        row_text = " | ".join(
            clean_text(column["cell_value"])
            for column in ordered_columns
            if clean_text(column["cell_value"])
        )
        row_hash = build_event_hash(
            branch_code,
            table_code,
            json_text(
                [
                    {
                        "column_name": column["column_name"],
                        "column_base_name": column["column_base_name"],
                        "cell_value": column["cell_value"],
                    }
                    for column in ordered_columns
                ]
            ),
        )
        return {
            "branch_code": branch_code,
            "branch_label": branch_label,
            "table_code": table_code,
            "table_caption": table_caption,
            "row_index": row_index,
            "row_identity": row_identity,
            "row_hash": row_hash,
            "row_text": row_text,
            "ordered_columns": ordered_columns,
            "cells_by_column": {
                column["column_name"]: clean_text(column["cell_value"])
                for column in ordered_columns
            },
            "raw_json": [json.loads(cell["raw_json"] or "{}") for cell in row_cells],
        }

    def _build_ordered_row_columns_from_lists(
        self,
        headers: list[str],
        row_cells: list[Any],
    ) -> list[dict[str, Any]]:
        max_cols = max(len(headers), len(row_cells), 1)
        name_occurrences: dict[str, int] = {}
        ordered_columns: list[dict[str, Any]] = []
        for index in range(max_cols):
            base_name = clean_text(headers[index]) if index < len(headers) else ""
            if not base_name:
                base_name = f"col_{index + 1:04d}"
            base_key = searchable_text(base_name) or f"col_{index + 1:04d}"
            name_occurrences[base_key] = name_occurrences.get(base_key, 0) + 1
            resolved_name = (
                base_name
                if name_occurrences[base_key] == 1
                else f"{base_name}__{name_occurrences[base_key]:02d}"
            )
            ordered_columns.append(
                {
                    "column_name": resolved_name,
                    "column_base_name": base_name,
                    "cell_value": clean_text(row_cells[index]) if index < len(row_cells) else "",
                    "col_index": index + 1,
                }
            )
        return ordered_columns

    def _build_ordered_row_columns_from_db(
        self,
        row_cells: list[sqlite3.Row],
    ) -> list[dict[str, Any]]:
        name_occurrences: dict[str, int] = {}
        ordered_columns: list[dict[str, Any]] = []
        for index, row in enumerate(row_cells, start=1):
            base_name = clean_text(row["column_name"]) or f"col_{index:04d}"
            base_key = searchable_text(base_name) or f"col_{index:04d}"
            name_occurrences[base_key] = name_occurrences.get(base_key, 0) + 1
            resolved_name = (
                base_name
                if name_occurrences[base_key] == 1
                else f"{base_name}__{name_occurrences[base_key]:02d}"
            )
            ordered_columns.append(
                {
                    "column_name": resolved_name,
                    "column_base_name": base_name,
                    "cell_value": clean_text(row["cell_value"]),
                    "col_index": int(row["col_index"]),
                }
            )
        return ordered_columns

    def _build_row_identity(self, ordered_columns: list[dict[str, Any]]) -> str:
        populated_columns = [
            (
                clean_text(column["column_base_name"]),
                clean_text(column["cell_value"]),
            )
            for column in ordered_columns
            if clean_text(column["cell_value"])
        ]
        if not populated_columns:
            return "empty_row"

        preferred_columns: list[tuple[str, str]] = []
        preferred_markers = (
            "ma",
            "so",
            "code",
            "id",
            "tieu de",
            "ngay",
            "trang thai",
            "tinh trang",
            "noi dung",
            "ly do",
        )
        for marker in preferred_markers:
            for column_name, cell_value in populated_columns:
                if marker in searchable_text(column_name):
                    candidate = (column_name, cell_value)
                    if candidate not in preferred_columns:
                        preferred_columns.append(candidate)
                if len(preferred_columns) >= 3:
                    break
            if len(preferred_columns) >= 3:
                break
        identity_columns = preferred_columns or populated_columns[:3]
        return searchable_text(
            " | ".join(
                f"{column_name}={cell_value}" for column_name, cell_value in identity_columns
            )
        )

    def _infer_branch_code_from_table_code(self, table_code: str) -> str:
        clean_table_code = clean_text(table_code)
        for section_code in SECTION_HISTORY_TYPE_MAP:
            if clean_table_code.startswith(f"{section_code}_"):
                return section_code
        return "portal_table"

    def _insert_enterprise_history_event(
        self,
        *,
        company_id: int,
        action_id: int,
        item: dict[str, Any],
        root_ref: str,
        event: dict[str, Any],
    ) -> None:
        event_time = datetime.now(UTC).isoformat()
        root_path = clean_text(item.get("bhs_year_path")) or (
            f"bia_ho_so/{root_ref}" if is_bhs_root_ref(root_ref) else f"company/{root_ref}"
        )
        history_type = clean_text(event.get("history_type")) or "other"
        change_type = clean_text(event.get("change_type")) or "changed_field"
        field_label = clean_text(event.get("field_label"))
        row_key = clean_text(event.get("snapshot_key")) or clean_text(event.get("row_identity"))
        title = self._build_history_title(change_type, event)
        description = self._build_history_description(change_type, event)
        normalized_payload = {
            "change_type": change_type,
            "history_type": history_type,
            "branch_code": clean_text(event.get("branch_code")),
            "branch_label": clean_text(event.get("branch_label")),
            "table_code": clean_text(event.get("table_code")),
            "table_caption": clean_text(event.get("table_caption")),
            "row_key": row_key,
            "field_label": field_label,
            "old_value": clean_text(event.get("old_value")),
            "new_value": clean_text(event.get("new_value")),
        }
        event_hash = build_event_hash(
            company_id,
            action_id,
            history_type,
            change_type,
            clean_text(event.get("branch_code")),
            clean_text(event.get("table_code")),
            row_key,
            field_label,
            clean_text(event.get("old_value")),
            clean_text(event.get("new_value")),
        )
        lineage_path = (
            f"{root_path}/enterprise_history_logs/{history_type}/{change_type}/{event_hash[:12]}"
        )
        self.conn.execute(
            """
            INSERT INTO enterprise_history_logs (
                company_id,
                portal_action_id,
                history_type,
                portal_event_id,
                event_hash,
                event_time,
                title,
                description,
                raw_json,
                normalized_json,
                lineage_level,
                root_ref,
                parent_ref,
                lineage_path
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'leaf', ?, ?, ?)
            """,
            (
                company_id,
                action_id,
                history_type,
                f"{change_type}:{clean_text(event.get('branch_code'))}:{field_label or row_key}",
                event_hash,
                event_time,
                title,
                description,
                json_text(event.get("raw_json") or event),
                json_text(normalized_payload),
                root_ref,
                str(action_id),
                lineage_path,
            ),
        )

    def _build_history_title(self, change_type: str, event: dict[str, Any]) -> str:
        labels = {
            "new_field": "Them field moi (new field)",
            "changed_field": "Cap nhat field (changed field)",
            "new_row": "Them row moi (new row)",
            "status_changed": "Thay doi trang thai (status changed)",
        }
        subject = (
            clean_text(event.get("field_label"))
            or clean_text(event.get("table_caption"))
            or clean_text(event.get("branch_label"))
        )
        return f"{labels.get(change_type, 'Cap nhat du lieu (data change)')}: {subject}"

    def _build_history_description(self, change_type: str, event: dict[str, Any]) -> str:
        branch_label = clean_text(event.get("branch_label")) or clean_text(event.get("branch_code"))
        table_caption = clean_text(event.get("table_caption"))
        field_label = clean_text(event.get("field_label"))
        old_value = clean_text(event.get("old_value"))
        new_value = clean_text(event.get("new_value"))
        if change_type == "new_row":
            return (
                f"Table {table_caption or branch_label} co row moi (new row) voi noi dung: "
                f"{clean_text(event.get('new_value'))}"
            )
        if change_type == "status_changed":
            return (
                f"{branch_label} thay doi trang thai (status changed) tai "
                f"{field_label or table_caption}: '{old_value}' -> '{new_value}'"
            )
        if change_type == "new_field":
            return f"{branch_label} them field moi (new field) {field_label} = '{new_value}'"
        return (
            f"{branch_label} cap nhat field (changed field) {field_label or table_caption}: "
            f"'{old_value}' -> '{new_value}'"
        )

    def _insert_portal_action_log(
        self,
        action_id: int,
        item: dict[str, Any],
        root_ref: str,
    ) -> None:
        status = clean_text(item.get("status")) or "needs_review"
        log_level = "info" if status == "found" else "warning"
        self.conn.execute(
            """
            INSERT INTO portal_action_logs (
                portal_action_id,
                log_level,
                step_name,
                message,
                context_json,
                root_ref,
                parent_ref,
                lineage_path
            )
            VALUES (?, ?, 'portal_bulk_lookup_result', ?, ?, ?, ?, ?)
            """,
            (
                action_id,
                log_level,
                clean_text(item.get("message")),
                json_text(item),
                root_ref,
                str(action_id),
                (
                    clean_text(item.get("bhs_year_path"))
                    or (
                        f"bia_ho_so/{root_ref}"
                        if is_bhs_root_ref(root_ref)
                        else f"company/{root_ref}"
                    )
                )
                + f"/portal_action/{action_id}/log/portal_bulk_lookup_result",
            ),
        )

    def _insert_workflow_checkpoint(
        self,
        company_id: int,
        action_id: int,
        item: dict[str, Any],
        root_ref: str,
    ) -> None:
        status = clean_text(item.get("status")) or "needs_review"
        checkpoint_name = {
            "found": "company_detail_opened",
            "not_found": "search_result_not_found",
            "needs_review": "search_result_needs_review",
        }.get(status, "search_result_needs_review")
        self.conn.execute(
            """
            INSERT INTO workflow_checkpoints (
                checkpoint_name,
                phase_code,
                status,
                company_id,
                portal_action_id,
                state_json,
                fallback_json,
                root_ref,
                parent_ref,
                lineage_path
            )
            VALUES (?, 'phase_3', ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                checkpoint_name,
                "success" if status in {"found", "not_found"} else "needs_review",
                company_id,
                action_id,
                json_text(item),
                json_text({"message": item.get("message")}) if status == "needs_review" else "{}",
                root_ref,
                str(action_id),
                (
                    clean_text(item.get("bhs_year_path"))
                    or (
                        f"bia_ho_so/{root_ref}"
                        if is_bhs_root_ref(root_ref)
                        else f"company/{root_ref}"
                    )
                )
                + f"/portal_action/{action_id}/checkpoint/{checkpoint_name}",
            ),
        )


def count_user_tables(db_path: Path | None = None) -> int:
    with SQLiteStore(db_path=db_path, init_schema=True) as store:
        row = store.conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()
        return int(row[0])
