"""Phase 2 submit-action queue builder for the SQLite-first workflow.

This script does not perform live portal submit yet.
It prepares action tickets in SQLite with trace, checkpoint, fallback, and evidence registration.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import unicodedata
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from runtime_manifest import build_manifest, utc_now_iso, write_manifest_files
from config.output_settings import runtime_output_dir
from sqlite_store import (
    COUNT_ACTION_RULES,
    SQLiteStore,
    clean_text,
    json_text,
    normalize_count_sensitive_payload,
)
from work_ref import build_phase2_action_draft_ref, build_phase2_queue_create_ref
from workflow_text_inputs import merge_text_inputs_into_queue_rows

DEFAULT_SELECTOR_CONFIG = Path("config/portal/submit_add_selectors.json")
OPTION_VARIANT_GATE_NAME = "OPTION_VARIANT_FIELD_GATE"
TEXT_INPUT_REVIEW_GATE_NAME = "TEXT_INPUT_REVIEW_GATE"
EVIDENCE_UPLOAD_MODES = {"upload_initial", "add_file"}
EVIDENCE_ROW_GATE_NAME = "EVIDENCE_ROW_MAPPING_GATE"
ADD_WR_OPTION_INPUT_TO_PORTAL_FIELD = {
    "warning_case_option_value": "REV_REASON_TYPE_ID",
    "warning_start_date": "START_DATE",
    "warning_end_date": "END_DATE",
    "warning_alert_date": "ALERT_DATE",
    "warning_reason_removal": "REASON_REMOVAL",
    "warning_source_violation": "SOURCE_VIOLATION",
    "warning_decision_violation": "DECISION_VIOLATION",
    "warning_received_violation": "RECEIVED_VIOLATION",
}
ADD_WR_PORTAL_FIELD_TO_INPUT_FIELD = {
    portal_field: input_field
    for input_field, portal_field in ADD_WR_OPTION_INPUT_TO_PORTAL_FIELD.items()
}
ADD_WR_OPTION_INPUT_FIELDS = tuple(ADD_WR_OPTION_INPUT_TO_PORTAL_FIELD.keys())
WR_TEXT_OPTION_FIELDS = (
    "warning_reason_removal",
    "warning_source_violation",
    "warning_decision_violation",
    "warning_received_violation",
)
ADD_VIO_OPTION_INPUT_TO_PORTAL_FIELD = {
    "violation_case_option_value": "REV_REASON_TYPE_ID",
    "violation_basis_option_value": "SOURCE_REV_ID",
    "violation_start_date": "START_DATE",
    "violation_end_date": "END_DATE",
    "violation_alert_date": "ALERT_DATE",
    "violation_source_text": "SOURCE_REVOCATION",
    "violation_reason_text": "REASON_REMOVAL",
    "violation_decision_text": "DECISION_VIOLATION",
    "violation_received_text": "RECEIVED_VIOLATION",
}
ADD_VIO_PORTAL_FIELD_TO_INPUT_FIELD = {
    portal_field: input_field
    for input_field, portal_field in ADD_VIO_OPTION_INPUT_TO_PORTAL_FIELD.items()
}
ADD_VIO_OPTION_INPUT_FIELDS = tuple(ADD_VIO_OPTION_INPUT_TO_PORTAL_FIELD.keys())
VIO_TEXT_OPTION_FIELDS = (
    "violation_source_text",
    "violation_reason_text",
    "violation_decision_text",
    "violation_received_text",
)
VIO_TEXT_PORTAL_FIELDS = {
    "SOURCE_REVOCATION",
    "REASON_REMOVAL",
    "DECISION_VIOLATION",
    "RECEIVED_VIOLATION",
}
TEXT_INPUT_REVIEW_CONFIRM_TRUE_VALUES = {
    "1",
    "true",
    "yes",
    "y",
    "checked",
    "tick",
    "reviewed",
    "confirmed",
    "ok",
}
TEXT_INPUT_REVIEW_CONFIRM_FALSE_VALUES = {
    "",
    "0",
    "false",
    "no",
    "n",
    "unchecked",
    "not_checked",
    "not_reviewed",
    "pending",
}
TEXT_INPUT_REVIEW_META_FIELDS = (
    "text_input_review_note",
    "text_input_review_ref",
    "text_input_review_actor",
    "text_input_review_method",
)
TEXT_INPUT_REVIEW_BASE_FIELDS = (
    "tieu_de",
    "mo_ta",
    "payload_note",
)
TEXT_INPUT_TRACE_META_FIELDS = (
    "text_input_source_type",
    "text_input_source_ref",
    "text_input_capture_method",
    "text_input_capture_actor",
    "text_input_trace_ref",
    "text_input_capture_note",
)
INPUT_FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "warning_case_option_value": (
        "warning_case_option_value",
        "warning_option_value",
        "lua_chon_canh_bao",
        "warning_option",
    ),
    "warning_start_date": (
        "warning_start_date",
        "ngay_bat_dau_canh_bao",
    ),
    "warning_end_date": (
        "warning_end_date",
        "ngay_ket_thuc_canh_bao",
    ),
    "warning_alert_date": (
        "warning_alert_date",
        "ngay_canh_bao",
    ),
    "warning_reason_removal": (
        "warning_reason_removal",
        "ly_do_canh_bao",
        "warning_reason_text",
        "reason_text",
    ),
    "warning_source_violation": (
        "warning_source_violation",
        "can_cu_canh_bao",
        "warning_basis_text",
        "basis_text",
    ),
    "warning_decision_violation": (
        "warning_decision_violation",
        "noi_dung_quyet_dinh",
        "warning_decision_text",
        "decision_text",
    ),
    "warning_received_violation": (
        "warning_received_violation",
        "noi_nhan",
        "warning_recipient_text",
        "recipient_text",
    ),
    "violation_start_date": (
        "violation_start_date",
        "violation_start_date_input",
        "ngay_bat_dau_vi_pham",
    ),
    "violation_end_date": (
        "violation_end_date",
        "violation_end_date_input",
        "ngay_ket_thuc_vi_pham",
    ),
    "violation_alert_date": (
        "violation_alert_date",
        "violation_alert_date_input",
        "ngay_canh_bao_vi_pham",
    ),
    "violation_term_days_input": (
        "violation_term_days_input",
        "so_ngay_thoi_han_vi_pham",
    ),
    "violation_case_option_value": (
        "violation_case_option_value",
        "violation_case_value",
        "truong_hop_vi_pham",
        "violation_case",
    ),
    "violation_basis_option_value": (
        "violation_basis_option_value",
        "violation_basis_value",
        "can_cu_vi_pham",
        "violation_basis",
    ),
    "violation_source_text": (
        "violation_source_text",
        "can_cu",
        "violation_source_basis_text",
    ),
    "violation_reason_text": (
        "violation_reason_text",
        "ly_do_vi_pham",
        "yeu_cau_bao_cao_cu_the",
        "violation_reason_detail_text",
    ),
    "violation_decision_text": (
        "violation_decision_text",
        "noi_dung_vi_pham",
        "violation_content_text",
    ),
    "violation_received_text": (
        "violation_received_text",
        "noi_nhan_vi_pham",
        "violation_recipient_text",
    ),
    "violation_alert_offset_days_input": (
        "violation_alert_offset_days_input",
        "so_ngay_canh_bao_tu_ngay_bat_dau_vi_pham",
    ),
    "violation_term_days_calc": ("violation_term_days_calc",),
    "violation_alert_offset_days_calc": ("violation_alert_offset_days_calc",),
    "evidence_files_by_row": (
        "evidence_files_by_row",
        "tai_lieu_theo_co_quan",
    ),
    "text_input_source_type": (
        "text_input_source_type",
        "nguon_nhap_text",
    ),
    "text_input_source_ref": (
        "text_input_source_ref",
        "tham_chieu_nguon_text",
    ),
    "text_input_capture_method": (
        "text_input_capture_method",
        "cach_nhap_text",
    ),
    "text_input_capture_actor": (
        "text_input_capture_actor",
        "nguoi_nhap_text",
    ),
    "text_input_trace_ref": (
        "text_input_trace_ref",
        "ma_trace_nhap_text",
    ),
    "text_input_capture_note": (
        "text_input_capture_note",
        "ghi_chu_nhap_text",
    ),
    "text_input_review_confirmed": (
        "text_input_review_confirmed",
        "xac_nhan_review_text",
        "text_review_confirmed",
        "review_text_checkbox",
    ),
    "text_input_review_note": (
        "text_input_review_note",
        "ghi_chu_review_text",
    ),
    "text_input_review_ref": (
        "text_input_review_ref",
        "ma_review_text",
    ),
    "text_input_review_actor": (
        "text_input_review_actor",
        "nguoi_review_text",
    ),
    "text_input_review_method": (
        "text_input_review_method",
        "cach_review_text",
    ),
}

SUPPORTED_ACTIONS: dict[str, dict[str, Any]] = {
    "add_alert": {
        "sub_phase_code": "add",
        "required_fields": ("tieu_de",),
    },
    "add_violation_notice": {
        "sub_phase_code": "add",
        "required_fields": ("tieu_de", "mo_ta"),
    },
    "add_revocation_decision": {
        "sub_phase_code": "add",
        "required_fields": ("tieu_de", "mo_ta"),
    },
    "add_alert_source": {
        "sub_phase_code": "add",
        "required_fields": (),
        "requires_note_or_extra_fields": True,
    },
    "remove_alert": {
        "sub_phase_code": "remove",
        "required_fields": (),
        "requires_note_or_extra_fields": True,
        "requires_target_locator": True,
    },
    "remove_violation_notice": {
        "sub_phase_code": "remove",
        "required_fields": (),
        "requires_note_or_extra_fields": True,
        "requires_target_locator": True,
    },
    "remove_revocation_decision": {
        "sub_phase_code": "remove",
        "required_fields": (),
        "requires_note_or_extra_fields": True,
        "requires_target_locator": True,
    },
    "remove_alert_source": {
        "sub_phase_code": "remove",
        "required_fields": (),
        "requires_note_or_extra_fields": True,
        "requires_target_locator": True,
    },
    "lock_business": {
        "sub_phase_code": "status",
        "required_fields": (),
        "requires_note_or_extra_fields": True,
    },
    "unlock_business": {
        "sub_phase_code": "status",
        "required_fields": (),
        "requires_note_or_extra_fields": True,
    },
}
ALLOWED_GOVERNANCE_STATUSES = {
    "draft",
    "not_reviewed",
    "approved",
    "rejected",
    "auto_approved",
}
ALLOWED_DRAFT_STATUSES = {"draft", "reviewed"}
ALLOWED_COUNT_REVIEW_STATUSES = {"not_required", "pending", "verified"}
USER_PHASE_FIELD = "user_phase_code"
USER_BUSINESS_FIELD = "user_business_code"
USER_ACTION_FIELD = "user_action_code"
HS_PHASE_FIELD = "hs_phase_code"
HS_LANE_FIELD = "hs_lane_code"
HS_BUSINESS_FIELD = "hs_business_code"
HS_ACTION_FIELD = "hs_action_code"
PHASE_2_SCOPE_ALIASES = {"p2", "phase_2", "sub", "submit"}
USER_PHASE_ALIASES = {
    "add": "add",
    "them": "add",
    "insert": "add",
    "new": "add",
    "tao_moi": "add",
    "create": "add",
    "del": "remove",
    "delete": "remove",
    "remove": "remove",
    "xoa": "remove",
    "go": "remove",
    "go_bo": "remove",
    "remove_delete": "remove",
    "stat": "status",
    "status": "status",
    "doi_trang_thai": "status",
    "change_status": "status",
}
USER_BUSINESS_ALIASES = {
    "wr": "wr",
    "warning": "wr",
    "cb": "wr",
    "canh_bao": "wr",
    "vio": "vio",
    "violation": "vio",
    "vp": "vio",
    "vi_pham": "vio",
    "revo": "revo",
    "revocation": "revo",
    "thu_hoi": "revo",
    "th": "revo",
    "src": "src",
    "source": "src",
    "nguon": "src",
    "alert_source": "src",
    "lock": "lock",
    "khoa": "lock",
    "unlock": "unlock",
    "mo_khoa": "unlock",
    "unlock_business": "unlock",
}
PHASE_BUSINESS_TO_ACTION = {
    ("add", "wr"): "add_alert",
    ("remove", "wr"): "remove_alert",
    ("add", "vio"): "add_violation_notice",
    ("remove", "vio"): "remove_violation_notice",
    ("add", "revo"): "add_revocation_decision",
    ("remove", "revo"): "remove_revocation_decision",
    ("add", "src"): "add_alert_source",
    ("remove", "src"): "remove_alert_source",
    ("status", "lock"): "lock_business",
    ("status", "unlock"): "unlock_business",
}
USER_ACTION_ALIASES = {
    "add_wr": ("add", "wr"),
    "them_wr": ("add", "wr"),
    "them_cb": ("add", "wr"),
    "add_warning": ("add", "wr"),
    "del_wr": ("remove", "wr"),
    "remove_wr": ("remove", "wr"),
    "xoa_cb": ("remove", "wr"),
    "remove_warning": ("remove", "wr"),
    "add_vio": ("add", "vio"),
    "them_vio": ("add", "vio"),
    "them_vp": ("add", "vio"),
    "add_violation": ("add", "vio"),
    "del_vio": ("remove", "vio"),
    "remove_vio": ("remove", "vio"),
    "xoa_vp": ("remove", "vio"),
    "remove_violation": ("remove", "vio"),
    "add_revo": ("add", "revo"),
    "them_revo": ("add", "revo"),
    "them_thu_hoi": ("add", "revo"),
    "add_revocation": ("add", "revo"),
    "del_revo": ("remove", "revo"),
    "remove_revo": ("remove", "revo"),
    "xoa_thu_hoi": ("remove", "revo"),
    "remove_revocation": ("remove", "revo"),
    "add_src": ("add", "src"),
    "them_nguon": ("add", "src"),
    "del_src": ("remove", "src"),
    "xoa_nguon": ("remove", "src"),
    "stat_lock": ("status", "lock"),
    "status_lock": ("status", "lock"),
    "khoa_dn": ("status", "lock"),
    "stat_unlock": ("status", "unlock"),
    "status_unlock": ("status", "unlock"),
    "mo_khoa_dn": ("status", "unlock"),
}
KNOWN_INPUT_FIELDS = {
    "ma_so_dn",
    USER_PHASE_FIELD,
    USER_BUSINESS_FIELD,
    USER_ACTION_FIELD,
    HS_PHASE_FIELD,
    HS_LANE_FIELD,
    HS_BUSINESS_FIELD,
    HS_ACTION_FIELD,
    "action_type",
    "tieu_de",
    "mo_ta",
    "ma_vi_pham",
    "muc_do",
    "payload_note",
    "evidence_files",
    "evidence_upload_mode",
    "evidence_files_by_row",
    "governance_status",
    "governance_note",
    "target_table_code",
    "target_row_code",
    "target_portal_event_id",
    "target_title_match",
    "draft_status",
    "count_review_status",
    "reviewed_warning_count_current",
    "reviewed_violation_count_current",
    "reviewed_revocation_count_current",
    "expected_warning_count_after",
    "expected_violation_count_after",
    "expected_revocation_count_after",
    "warning_case_option_value",
    "warning_start_date",
    "warning_end_date",
    "warning_alert_date",
    "warning_reason_removal",
    "warning_source_violation",
    "warning_decision_violation",
    "warning_received_violation",
    "violation_case_option_value",
    "violation_basis_option_value",
    "violation_source_text",
    "violation_decision_text",
    "violation_received_text",
    "violation_start_date",
    "violation_end_date",
    "violation_alert_date",
    "violation_term_days_input",
    "violation_alert_offset_days_input",
    "violation_term_days_calc",
    "violation_alert_offset_days_calc",
    "text_input_review_confirmed",
    "text_input_review_note",
    "text_input_review_ref",
    "text_input_review_actor",
    "text_input_review_method",
}
for alias_names in INPUT_FIELD_ALIASES.values():
    KNOWN_INPUT_FIELDS.update(alias_names)
TARGET_LOCATOR_FIELDS = (
    "target_table_code",
    "target_row_code",
    "target_portal_event_id",
    "target_title_match",
)
COUNT_REVIEW_FIELDS = (
    "reviewed_warning_count_current",
    "reviewed_violation_count_current",
    "reviewed_revocation_count_current",
    "expected_warning_count_after",
    "expected_violation_count_after",
    "expected_revocation_count_after",
)
DEFAULT_INPUT_SHEET_NAMES = ("INPUT_QUEUE", "01_INPUT_QUEUE", "INPUT")
BILINGUAL_QUEUE_HEADER_ALIASES = {
    "STT (No.)": "stt",
    "Ngày tạo (Created date)": "created_date",
    "Created date (Ngày tạo)": "created_date",
    "Mã lần chạy (Run ID)": "run_id",
    "Run ID": "run_id",
    "Mã tham chiếu thao tác (Action Ref)": "action_ref",
    "Action Ref": "action_ref",
    "Mã số DN (MSDN)": "ma_so_dn",
    "MSDN (Mã số DN)": "ma_so_dn",
    "Tên công ty (Enterprise name)": "enterprise_name",
    "Enterprise name (Tên công ty)": "enterprise_name",
    "Pha (Phase)": "hs_phase_code",
    "Phase (Pha)": "hs_phase_code",
    "Luồng (Lane)": "hs_lane_code",
    "Lane (Luồng)": "hs_lane_code",
    "Nghiệp vụ (Operation)": "hs_action_code",
    "Operation (Nghiệp vụ)": "hs_action_code",
    "Chế độ (Mode)": "execution_mode",
    "Mode (Chế độ)": "execution_mode",
    "Trạng thái (Status)": "workbook_status",
    "Status (Trạng thái)": "workbook_status",
    "Dự thảo/Trình (Draft/Submit)": "draft_submit_status",
    "Draft/Submit (Dự thảo/Trình)": "draft_submit_status",
    "Trạng thái batch (Batch status)": "batch_status",
    "Batch status": "batch_status",
    "Lần chạy batch gần nhất (Batch last run at)": "batch_last_run_at",
    "Batch last run at": "batch_last_run_at",
    "Kết quả batch gần nhất (Batch last result)": "batch_last_result",
    "Batch last result": "batch_last_result",
    "Mã trường hợp (Case code)": "case_code",
    "Case code (Mã trường hợp)": "case_code",
    "Mã căn cứ (Basis code)": "basis_code",
    "Basis code (Mã căn cứ)": "basis_code",
    "Mã rule ngày WR (WR date rule code)": "warning_date_rule_code",
    "WR date rule code": "warning_date_rule_code",
    "Ngày nguồn WR (WR source date)": "warning_source_date",
    "WR source date": "warning_source_date",
    "Ngày bắt đầu thời hạn WR (WR start date)": "warning_start_date",
    "WR start date": "warning_start_date",
    "Ngày kết thúc/Due date WR (WR due/end date)": "warning_end_date",
    "WR due/end date": "warning_end_date",
    "Ngày cảnh báo hệ thống WR (WR system alert date)": "warning_alert_date",
    "WR system alert date": "warning_alert_date",
    "Số ngày thời hạn WR (WR term days)": "warning_term_days_calc",
    "WR term days": "warning_term_days_calc",
    "Số ngày cảnh báo từ ngày bắt đầu WR (WR alert offset days)": (
        "warning_alert_offset_days_calc"
    ),
    "WR alert offset days": "warning_alert_offset_days_calc",
    "Ngày bắt đầu thời hạn VIO (VIO start date)": "violation_start_date",
    "VIO start date": "violation_start_date",
    "Ngày kết thúc/Due date VIO (VIO due/end date)": "violation_end_date",
    "VIO due/end date": "violation_end_date",
    "Ngày cảnh báo hệ thống VIO (VIO system alert date)": "violation_alert_date",
    "VIO system alert date": "violation_alert_date",
    "Số ngày thời hạn VIO (VIO term days)": "violation_term_days_calc",
    "VIO term days": "violation_term_days_calc",
    "Số ngày cảnh báo từ ngày bắt đầu (VIO alert offset days)": (
        "violation_alert_offset_days_calc"
    ),
    "VIO alert offset days": "violation_alert_offset_days_calc",
    "Mã cơ quan (Agency code)": "agency_code",
    "Agency code (Cơ quan)": "agency_code",
    "Tham chiếu nguồn text (Text source ref)": "text_source_ref",
    "Text source ref (Nguồn text)": "text_source_ref",
    "Tham chiếu nhóm file (Upload group ref)": "upload_group_ref",
    "Upload group ref (Nhóm file)": "upload_group_ref",
    "Tham chiếu checklist (Review gate ref)": "review_gate_ref",
    "Review gate ref (Checklist)": "review_gate_ref",
}


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def split_multi_value(raw_value: Any) -> list[str]:
    text = clean_text(raw_value)
    if not text:
        return []
    normalized = text.replace("\n", "|").replace(";", "|").replace(",", "|")
    return [part.strip() for part in normalized.split("|") if part.strip()]


def parse_optional_int(
    raw_value: Any,
    field_name: str,
    errors: list[str] | None = None,
) -> int | None:
    text = "" if raw_value is None else str(raw_value).strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        if errors is not None:
            errors.append(f"Field {field_name} must be an integer.")
        return None


def normalize_user_code(raw_value: Any) -> str:
    text = clean_text(raw_value).lower()
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    for old, new in {
        " ": "_",
        "-": "_",
        "/": "_",
        "\\": "_",
        "|": "_",
        ".": "_",
        ",": "_",
    }.items():
        text = text.replace(old, new)
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_")


def first_present_text(row: dict[str, Any], *field_names: str) -> str:
    for field_name in field_names:
        value = clean_text(row.get(field_name))
        if value:
            return value
    return ""


def first_alias_text(row: dict[str, Any], canonical_field: str) -> str:
    aliases = INPUT_FIELD_ALIASES.get(canonical_field, (canonical_field,))
    return first_present_text(row, *aliases)


def resolve_user_action_type(row: dict[str, Any]) -> tuple[str, dict[str, str], list[str]]:
    direct_action_type = clean_text(row.get("action_type")).lower()
    raw_scope_phase = first_present_text(row, HS_PHASE_FIELD)
    raw_lane_code = first_present_text(row, USER_PHASE_FIELD, HS_LANE_FIELD)
    raw_business_code = first_present_text(row, USER_BUSINESS_FIELD, HS_BUSINESS_FIELD)
    raw_user_action = first_present_text(row, USER_ACTION_FIELD, HS_ACTION_FIELD)
    normalized_scope_phase = normalize_user_code(raw_scope_phase)
    normalized_phase = normalize_user_code(raw_lane_code)
    normalized_business = normalize_user_code(raw_business_code)
    normalized_user_action = normalize_user_code(raw_user_action)
    metadata = {
        HS_PHASE_FIELD: raw_scope_phase,
        HS_LANE_FIELD: first_present_text(row, HS_LANE_FIELD),
        HS_BUSINESS_FIELD: first_present_text(row, HS_BUSINESS_FIELD),
        HS_ACTION_FIELD: first_present_text(row, HS_ACTION_FIELD),
        USER_PHASE_FIELD: raw_lane_code,
        USER_BUSINESS_FIELD: raw_business_code,
        USER_ACTION_FIELD: raw_user_action,
        "action_type_input": clean_text(row.get("action_type")),
        "resolved_mode": "",
    }
    errors: list[str] = []
    resolved_from_user = ""

    if normalized_scope_phase and normalized_scope_phase not in PHASE_2_SCOPE_ALIASES:
        errors.append("Unsupported hs_phase_code. For this runner, use P2 / PHASE_2 / SUB.")

    if normalized_user_action:
        phase_business = USER_ACTION_ALIASES.get(normalized_user_action)
        if phase_business is None:
            errors.append(
                "Unsupported user_action_code / hs_action_code. Use values like ADD_WR, "
                "DEL_VIO, ADD_REVO, DEL_REVO, STAT_LOCK, STAT_UNLOCK."
            )
        else:
            resolved_from_user = PHASE_BUSINESS_TO_ACTION.get(phase_business, "")
            metadata["resolved_mode"] = (
                "hs_action_code" if first_present_text(row, HS_ACTION_FIELD) else "user_action_code"
            )
    elif normalized_phase or normalized_business:
        if not normalized_phase or not normalized_business:
            errors.append(
                "Need both lane code and business code when action code is empty. "
                "Use user_phase_code + user_business_code or hs_lane_code + hs_business_code."
            )
        else:
            phase_code = USER_PHASE_ALIASES.get(normalized_phase, "")
            business_code = USER_BUSINESS_ALIASES.get(normalized_business, "")
            if not phase_code:
                errors.append("Unsupported lane code. Use ADD/THEM, DEL/XOA/GO_BO, or STAT.")
            if not business_code:
                errors.append(
                    "Unsupported business code. Use WR/CB, VIO/VP, REVO/THU_HOI, SRC, LOCK, or UNLOCK."
                )
            if phase_code and business_code:
                resolved_from_user = PHASE_BUSINESS_TO_ACTION.get((phase_code, business_code), "")
                if not resolved_from_user:
                    errors.append(
                        "Invalid user_phase_code + user_business_code combination for submit queue."
                    )
                else:
                    metadata["resolved_mode"] = (
                        "hs_lane_business_code"
                        if first_present_text(row, HS_LANE_FIELD, HS_BUSINESS_FIELD)
                        else "user_phase_business_code"
                    )

    if direct_action_type and resolved_from_user and direct_action_type != resolved_from_user:
        errors.append(
            "Conflict between action_type and user-facing selector. Keep only one mode "
            "or make them map to the same action."
        )

    resolved_action_type = direct_action_type or resolved_from_user
    if direct_action_type and not metadata["resolved_mode"]:
        metadata["resolved_mode"] = "technical_action_type"

    if not resolved_action_type:
        errors.append(
            "Missing action selector. Fill action_type or use user_phase_code + "
            "user_business_code, user_action_code, hs_lane_code + hs_business_code, "
            "or hs_action_code."
        )

    metadata["resolved_action_type"] = resolved_action_type
    return resolved_action_type, metadata, errors


def build_user_selector_payload(
    row: dict[str, Any],
    *,
    resolved_action_type: str,
    selector_meta: dict[str, str] | None = None,
) -> dict[str, str]:
    payload = {
        "resolved_action_type": clean_text(resolved_action_type),
        "action_type_input": clean_text(row.get("action_type")),
        USER_PHASE_FIELD: clean_text(row.get(USER_PHASE_FIELD)),
        USER_BUSINESS_FIELD: clean_text(row.get(USER_BUSINESS_FIELD)),
        USER_ACTION_FIELD: clean_text(row.get(USER_ACTION_FIELD)),
        HS_PHASE_FIELD: clean_text(row.get(HS_PHASE_FIELD)),
        HS_LANE_FIELD: clean_text(row.get(HS_LANE_FIELD)),
        HS_BUSINESS_FIELD: clean_text(row.get(HS_BUSINESS_FIELD)),
        HS_ACTION_FIELD: clean_text(row.get(HS_ACTION_FIELD)),
        "resolved_mode": clean_text((selector_meta or {}).get("resolved_mode")),
    }
    return {key: value for key, value in payload.items() if value}


def build_submit_work_refs(ma_so_dn: str, action_type: str) -> dict[str, str]:
    queue_ref = build_phase2_queue_create_ref(ma_so_dn=ma_so_dn) if clean_text(ma_so_dn) else {}
    draft_ref = (
        build_phase2_action_draft_ref(ma_so_dn=ma_so_dn, action_type=action_type)
        if clean_text(ma_so_dn) and clean_text(action_type)
        else None
    )
    return {
        "queue_review_work_ref_code": clean_text(queue_ref.get("work_ref_code")),
        "queue_review_work_ref_short": clean_text(queue_ref.get("work_ref_short")),
        "action_draft_work_ref_code": clean_text((draft_ref or {}).get("work_ref_code")),
        "action_draft_work_ref_short": clean_text((draft_ref or {}).get("work_ref_short")),
    }


def load_input_rows(
    input_path: Path,
    limit: int | None,
    *,
    sheet_name: str = "",
) -> list[dict[str, Any]]:
    suffix = input_path.suffix.lower()
    rows: list[dict[str, Any]] = []
    if suffix in {".xlsx", ".xlsm", ".xltx", ".xltm"}:
        return load_input_rows_from_xlsx(input_path, limit=limit, sheet_name=sheet_name)
    if suffix == ".jsonl":
        for line in input_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rows.append(json.loads(line))
    else:
        with input_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                rows.append(normalize_row_headers(row))
    if limit is None:
        return rows
    return rows[: max(1, int(limit))]


BATCH_DONE_STATUSES = {
    "queued",
    "reused_existing",
    "done",
    "submitted",
    "processed",
    "skip",
    "skipped",
}


def is_batch_pending(row: dict[str, Any]) -> bool:
    batch_status = normalize_user_code(row.get("batch_status"))
    workbook_status = normalize_user_code(row.get("workbook_status"))
    result_status = normalize_user_code(row.get("result_status"))
    if batch_status in BATCH_DONE_STATUSES:
        return False
    if workbook_status in BATCH_DONE_STATUSES:
        return False
    if result_status in BATCH_DONE_STATUSES:
        return False
    return True


def apply_batch_selection(
    rows: list[dict[str, Any]],
    *,
    batch_size: int,
    batch_scope: str,
) -> list[dict[str, Any]]:
    scope = clean_text(batch_scope).lower() or "pending"
    candidates = rows if scope == "all" else [row for row in rows if is_batch_pending(row)]
    if batch_size <= 0:
        return candidates
    return candidates[:batch_size]


def excel_cell_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_input_header(raw_header: Any) -> str:
    token = clean_text(raw_header)
    if not token:
        return ""
    aliased = BILINGUAL_QUEUE_HEADER_ALIASES.get(token)
    if aliased:
        return aliased
    if "__" in token:
        token = clean_text(token.split("__", 1)[0])
    return token


def normalize_row_headers(row: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for raw_key, raw_value in row.items():
        key = normalize_input_header(raw_key)
        if not key:
            continue
        value = clean_text(raw_value)
        existing = clean_text(normalized.get(key))
        if key not in normalized or (not existing and value):
            normalized[key] = value
    return normalized


def resolve_input_sheet_name(workbook: Any, requested_sheet_name: str = "") -> str:
    normalized_requested = clean_text(requested_sheet_name)
    if normalized_requested:
        if normalized_requested not in workbook.sheetnames:
            raise ValueError(
                "Input Excel sheet not found. Available sheets: " + ", ".join(workbook.sheetnames)
            )
        return normalized_requested
    for candidate in DEFAULT_INPUT_SHEET_NAMES:
        if candidate in workbook.sheetnames:
            return candidate
    return workbook.sheetnames[0]


def load_input_rows_from_xlsx(
    input_path: Path,
    *,
    limit: int | None = None,
    sheet_name: str = "",
) -> list[dict[str, Any]]:
    workbook = load_workbook(input_path, read_only=True, data_only=True)
    active_sheet_name = resolve_input_sheet_name(workbook, sheet_name)
    sheet = workbook[active_sheet_name]
    iterator = sheet.iter_rows(values_only=True)
    try:
        header_row = next(iterator)
    except StopIteration:
        return []
    headers = [excel_cell_text(value) for value in header_row]
    headers = [
        (
            normalize_input_header(header)
            if normalize_input_header(header)
            else f"column_{index + 1:04d}"
        )
        for index, header in enumerate(headers)
    ]
    rows: list[dict[str, Any]] = []
    for raw_row in iterator:
        values = [excel_cell_text(value) for value in raw_row]
        if not any(values):
            continue
        row = {
            headers[index]: values[index] if index < len(values) else ""
            for index in range(len(headers))
        }
        rows.append(normalize_row_headers(row))
        if limit is not None and len(rows) >= max(1, int(limit)):
            break
    rows = merge_text_inputs_into_queue_rows(rows, workbook)
    workbook.close()
    return rows


def load_add_wr_option_variant_rules(config_path: Path) -> dict[str, dict[str, Any]]:
    if not config_path.exists():
        return {}
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    lanes = payload.get("lanes")
    if not isinstance(lanes, dict):
        return {}
    add_wr = lanes.get("ADD_WR")
    if not isinstance(add_wr, dict):
        return {}
    selectors = add_wr.get("selectors")
    if not isinstance(selectors, dict):
        return {}
    variants_meta = selectors.get("warning_case_option_variants")
    if not isinstance(variants_meta, dict):
        return {}
    variants = variants_meta.get("variants")
    if not isinstance(variants, list):
        return {}
    rules: dict[str, dict[str, Any]] = {}
    for item in variants:
        if not isinstance(item, dict):
            continue
        option_value = clean_text(item.get("option_value"))
        if not option_value:
            continue
        required_fields = [
            clean_text(field_name)
            for field_name in (item.get("required_visible_fields") or [])
            if clean_text(field_name)
        ]
        optional_fields = [
            clean_text(field_name)
            for field_name in (item.get("optional_visible_fields") or [])
            if clean_text(field_name)
        ]
        hidden_fields = [
            clean_text(field_name)
            for field_name in (item.get("hidden_fields") or [])
            if clean_text(field_name)
        ]
        rules[option_value] = {
            "required_visible_fields": required_fields,
            "optional_visible_fields": optional_fields,
            "allowed_fields": sorted(set(required_fields + optional_fields)),
            "hidden_fields": hidden_fields,
            "option_label_vi": clean_text(item.get("option_label_vi")),
            "option_label_en": clean_text(item.get("option_label_en")),
        }
    return rules


def load_add_vio_option_variant_rules(config_path: Path) -> dict[str, dict[str, Any]]:
    if not config_path.exists():
        return {}
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    lanes = payload.get("lanes")
    if not isinstance(lanes, dict):
        return {}
    add_vio = lanes.get("ADD_VIO")
    if not isinstance(add_vio, dict):
        return {}
    selectors = add_vio.get("selectors")
    if not isinstance(selectors, dict):
        return {}
    variants_meta = selectors.get("violation_case_option_variants")
    if not isinstance(variants_meta, dict):
        return {}
    variants = variants_meta.get("variants")
    if not isinstance(variants, list):
        return {}
    rules: dict[str, dict[str, Any]] = {}
    for item in variants:
        if not isinstance(item, dict):
            continue
        option_value = clean_text(item.get("option_value"))
        if not option_value:
            continue
        required_fields = [
            clean_text(field_name)
            for field_name in (item.get("required_visible_fields") or [])
            if clean_text(field_name)
        ]
        optional_fields = [
            clean_text(field_name)
            for field_name in (item.get("optional_visible_fields") or [])
            if clean_text(field_name)
        ]
        hidden_fields = [
            clean_text(field_name)
            for field_name in (item.get("hidden_fields") or [])
            if clean_text(field_name)
        ]
        basis_option_values = [
            clean_text(field_name)
            for field_name in (item.get("allowed_basis_option_values") or [])
            if clean_text(field_name)
        ]
        rules[option_value] = {
            "required_visible_fields": required_fields,
            "optional_visible_fields": optional_fields,
            "allowed_fields": required_fields + optional_fields,
            "hidden_fields": hidden_fields,
            "allowed_basis_option_values": basis_option_values,
            "option_label_vi": clean_text(item.get("option_label_vi")),
            "option_label_en": clean_text(item.get("option_label_en")),
        }
    return rules


def load_add_wr_attachment_row_codes(config_path: Path) -> set[str]:
    if not config_path.exists():
        return set()
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception:
        return set()
    lanes = payload.get("lanes")
    if not isinstance(lanes, dict):
        return set()
    add_wr = lanes.get("ADD_WR")
    if not isinstance(add_wr, dict):
        return set()
    selectors = add_wr.get("selectors")
    if not isinstance(selectors, dict):
        return set()
    section = selectors.get("section_3_attachment_rows")
    if not isinstance(section, dict):
        return set()
    rows = section.get("rows")
    if not isinstance(rows, list):
        return set()
    row_codes: set[str] = set()
    for item in rows:
        if not isinstance(item, dict):
            continue
        row_code = clean_text(item.get("row_code")).upper()
        if row_code:
            row_codes.add(row_code)
    return row_codes


def normalize_attachment_row_code(raw_value: Any) -> str:
    token = clean_text(raw_value).upper().replace(" ", "")
    if not token:
        return ""
    if token.isdigit():
        return f"ATTACH_{token}"
    return token


def parse_evidence_files_by_row(raw_value: Any) -> tuple[list[dict[str, Any]], list[str]]:
    text = clean_text(raw_value)
    if not text:
        return [], []
    errors: list[str] = []
    entries: list[dict[str, Any]] = []

    if text.startswith("{") and text.endswith("}"):
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            payload = {}
            errors.append(
                "Invalid JSON in evidence_files_by_row. "
                "Use JSON object or text syntax ATTACH_1792=>path1|path2."
            )
        if isinstance(payload, dict):
            for raw_row_code, raw_files in payload.items():
                row_code = normalize_attachment_row_code(raw_row_code)
                if isinstance(raw_files, list):
                    files = [clean_text(item) for item in raw_files if clean_text(item)]
                else:
                    files = split_multi_value(raw_files)
                if not row_code:
                    errors.append("Missing row code in evidence_files_by_row JSON.")
                    continue
                if not files:
                    errors.append(f"Missing files for evidence row mapping: {row_code}.")
                    continue
                entries.append({"row_code": row_code, "file_paths": files})
        return entries, errors

    normalized = text.replace("\r\n", "\n").replace(";;", "\n")
    parts = [clean_text(part) for part in normalized.split("\n") if clean_text(part)]
    for part in parts:
        if "=>" not in part:
            errors.append(
                "Invalid evidence_files_by_row syntax. "
                "Use ATTACH_1792=>path1|path2; separate rows by new line or ;;."
            )
            continue
        raw_row_code, raw_files = part.split("=>", 1)
        row_code = normalize_attachment_row_code(raw_row_code)
        files = split_multi_value(raw_files)
        if not row_code:
            errors.append("Missing row code in evidence_files_by_row item.")
            continue
        if not files:
            errors.append(f"Missing files for evidence row mapping: {row_code}.")
            continue
        entries.append({"row_code": row_code, "file_paths": files})
    return entries, errors


def collect_add_wr_option_payload(row: dict[str, Any]) -> dict[str, str]:
    payload: dict[str, str] = {}
    for field_name in ADD_WR_OPTION_INPUT_FIELDS:
        value = first_alias_text(row, field_name)
        if value:
            payload[field_name] = value
    return payload


def collect_add_vio_option_payload(row: dict[str, Any]) -> dict[str, str]:
    payload: dict[str, str] = {}
    for field_name in ADD_VIO_OPTION_INPUT_FIELDS:
        value = first_alias_text(row, field_name)
        if value:
            payload[field_name] = value
    return payload


def hash_text_value(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def build_text_input_trace_payload(
    row: dict[str, Any], *, action_type: str, option_variant_payload: dict[str, Any]
) -> dict[str, Any]:
    trace_payload: dict[str, Any] = {}
    for field_name in TEXT_INPUT_TRACE_META_FIELDS:
        value = first_alias_text(row, field_name)
        if value:
            trace_payload[field_name] = value

    text_fields: dict[str, str] = {}
    normalized_action_type = clean_text(action_type).lower()
    if normalized_action_type == "add_alert":
        for field_name in WR_TEXT_OPTION_FIELDS:
            value = clean_text(option_variant_payload.get(field_name))
            if value:
                text_fields[field_name] = value
        if text_fields:
            trace_payload["trace_scope"] = "per_wr_action_row"
            trace_payload["trace_kind"] = "wr_text_input"
            trace_payload["wr_text_fields"] = text_fields
            trace_payload["wr_text_char_counts"] = {
                field_name: len(value) for field_name, value in text_fields.items()
            }
            trace_payload["wr_text_hashes"] = {
                field_name: hash_text_value(value) for field_name, value in text_fields.items()
            }
            trace_payload["wr_text_field_count"] = len(text_fields)
            trace_payload["wr_text_total_chars"] = sum(len(value) for value in text_fields.values())
    elif normalized_action_type == "add_violation_notice":
        for field_name in VIO_TEXT_OPTION_FIELDS:
            value = clean_text(option_variant_payload.get(field_name))
            if value:
                text_fields[field_name] = value
        if text_fields:
            trace_payload["trace_scope"] = "per_vio_action_row"
            trace_payload["trace_kind"] = "vio_text_input"
            trace_payload["vio_text_fields"] = text_fields
            trace_payload["vio_text_char_counts"] = {
                field_name: len(value) for field_name, value in text_fields.items()
            }
            trace_payload["vio_text_hashes"] = {
                field_name: hash_text_value(value) for field_name, value in text_fields.items()
            }
            trace_payload["vio_text_field_count"] = len(text_fields)
            trace_payload["vio_text_total_chars"] = sum(
                len(value) for value in text_fields.values()
            )

    if trace_payload and "trace_scope" not in trace_payload:
        trace_payload["trace_scope"] = "per_action_row"
        trace_payload["trace_kind"] = "text_input_meta_only"
    return trace_payload


def normalize_text_review_confirm_token(value: Any) -> str:
    return clean_text(value).lower().replace(" ", "_")


def is_text_review_confirmed(value: Any) -> bool:
    token = normalize_text_review_confirm_token(value)
    return token in TEXT_INPUT_REVIEW_CONFIRM_TRUE_VALUES


def collect_text_input_fields_for_review(payload: dict[str, Any], *, action_type: str) -> list[str]:
    text_fields: list[str] = []
    for field_name in TEXT_INPUT_REVIEW_BASE_FIELDS:
        if clean_text(payload.get(field_name)):
            text_fields.append(field_name)

    option_payload = payload.get("option_variant_payload")
    if isinstance(option_payload, dict):
        option_value = clean_text(option_payload.get("warning_case_option_value"))
        if option_value:
            text_fields.append("warning_case_option_value")
        violation_case_value = clean_text(option_payload.get("violation_case_option_value"))
        if violation_case_value:
            text_fields.append("violation_case_option_value")
        violation_basis_value = clean_text(option_payload.get("violation_basis_option_value"))
        if violation_basis_value:
            text_fields.append("violation_basis_option_value")
        for field_name in (
            "warning_start_date",
            "warning_end_date",
            "warning_alert_date",
            "violation_start_date",
            "violation_end_date",
            "violation_alert_date",
        ):
            if clean_text(option_payload.get(field_name)):
                text_fields.append(field_name)
        for field_name in WR_TEXT_OPTION_FIELDS:
            if clean_text(option_payload.get(field_name)):
                text_fields.append(field_name)
        for field_name in VIO_TEXT_OPTION_FIELDS:
            if clean_text(option_payload.get(field_name)):
                text_fields.append(field_name)
    option_gate = payload.get("option_variant_field_gate")
    if isinstance(option_gate, dict):
        required_fields = option_gate.get("required_fields")
        if isinstance(required_fields, list):
            for portal_field_name in required_fields:
                mapped_input_field = None
                if clean_text(action_type).lower() == "add_alert":
                    mapped_input_field = ADD_WR_PORTAL_FIELD_TO_INPUT_FIELD.get(
                        clean_text(portal_field_name)
                    )
                elif clean_text(action_type).lower() == "add_violation_notice":
                    mapped_input_field = ADD_VIO_PORTAL_FIELD_TO_INPUT_FIELD.get(
                        clean_text(portal_field_name)
                    )
                if not mapped_input_field:
                    mapped_input_field = ADD_WR_PORTAL_FIELD_TO_INPUT_FIELD.get(
                        clean_text(portal_field_name)
                    ) or ADD_VIO_PORTAL_FIELD_TO_INPUT_FIELD.get(clean_text(portal_field_name))
                if mapped_input_field:
                    text_fields.append(mapped_input_field)

    extra_fields = payload.get("extra_fields")
    if isinstance(extra_fields, dict):
        for field_name, field_value in extra_fields.items():
            clean_field_name = clean_text(field_name)
            clean_field_value = clean_text(field_value)
            if clean_field_name and clean_field_value:
                text_fields.append(f"extra_fields.{clean_field_name}")

    deduped: list[str] = []
    for field_name in text_fields:
        if field_name not in deduped:
            deduped.append(field_name)
    return deduped


def apply_text_input_review_gate(
    *,
    row: dict[str, Any],
    payload: dict[str, Any],
    action_type: str,
) -> list[str]:
    errors: list[str] = []
    text_input_fields = collect_text_input_fields_for_review(payload, action_type=action_type)
    confirm_token = normalize_text_review_confirm_token(
        first_alias_text(row, "text_input_review_confirmed")
    )
    review_confirmed = is_text_review_confirmed(confirm_token)
    review_meta = {
        field_name: first_alias_text(row, field_name)
        for field_name in TEXT_INPUT_REVIEW_META_FIELDS
    }
    has_review_meta = any(clean_text(value) for value in review_meta.values())

    gate_report: dict[str, Any] = {
        "gate_name": TEXT_INPUT_REVIEW_GATE_NAME,
        "action_type": clean_text(action_type),
        "status": "pending",
        "required_text_fields": text_input_fields,
        "required_text_field_count": len(text_input_fields),
        "required_portal_input_fields": text_input_fields,
        "required_portal_input_field_count": len(text_input_fields),
        "review_confirmed": review_confirmed,
        "review_confirm_token": confirm_token,
        **review_meta,
        "captured_at_utc": datetime.now(UTC).isoformat(),
    }

    if not text_input_fields:
        gate_report["status"] = "skipped_no_text_input"
        payload["text_input_review_gate"] = gate_report
        return errors

    if not review_confirmed:
        gate_report["status"] = "blocked_not_confirmed"
        required_preview = ", ".join(text_input_fields[:8])
        if len(text_input_fields) > 8:
            required_preview += ", ..."
        if confirm_token in TEXT_INPUT_REVIEW_CONFIRM_FALSE_VALUES:
            errors.append(
                "Text input review gate blocked: please tick text_input_review_confirmed "
                "(accepted: checked/true/1/yes) before queue. "
                f"Required review fields: {required_preview}"
            )
        else:
            errors.append(
                "Text input review gate blocked: invalid text_input_review_confirmed value. "
                "Use checked/true/1/yes."
            )
    else:
        gate_report["status"] = "passed"
        if not has_review_meta:
            gate_report["review_note_hint"] = (
                "Optional: fill text_input_review_note for clearer audit trace."
            )

    payload["text_input_review_gate"] = gate_report
    return errors


def apply_add_wr_option_variant_field_gate(
    *,
    action_type: str,
    payload: dict[str, Any],
    option_variant_rules: dict[str, dict[str, Any]],
    gate_mode: str,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if clean_text(action_type).lower() != "add_alert":
        payload["option_variant_field_gate"] = {
            "gate_name": OPTION_VARIANT_GATE_NAME,
            "status": "skipped_non_add_wr",
            "gate_mode": gate_mode,
            "action_type": action_type,
            "captured_at_utc": datetime.now(UTC).isoformat(),
        }
        return errors, warnings

    option_payload = payload.get("option_variant_payload")
    if not isinstance(option_payload, dict):
        option_payload = {}
    option_value = clean_text(option_payload.get("warning_case_option_value"))
    report: dict[str, Any] = {
        "gate_name": OPTION_VARIANT_GATE_NAME,
        "gate_mode": gate_mode,
        "action_type": action_type,
        "option_value": option_value,
        "status": "pending",
        "required_fields": [],
        "allowed_fields": [],
        "provided_fields": [],
        "missing_required_fields": [],
        "sanitized_fields": [],
        "warning_messages": [],
        "captured_at_utc": datetime.now(UTC).isoformat(),
    }

    if gate_mode == "off":
        report["status"] = "skipped_mode_off"
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    if not option_variant_rules:
        warnings.append("No option variant rules loaded from selector config.")
        report["status"] = "skipped_no_rules"
        report["warning_messages"] = list(warnings)
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    if not option_value:
        errors.append("Missing warning_case_option_value for ADD_WR OPTION_VARIANT_FIELD_GATE.")
        report["status"] = "blocked_missing_option"
        report["warning_messages"] = list(warnings)
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    rule = option_variant_rules.get(option_value)
    if not rule:
        errors.append(
            "Unsupported warning_case_option_value for ADD_WR. "
            f"Value={option_value}. Allowed={', '.join(sorted(option_variant_rules.keys()))}"
        )
        report["status"] = "blocked_option_not_supported"
        report["warning_messages"] = list(warnings)
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    required_fields = list(rule.get("required_visible_fields") or [])
    allowed_fields = list(rule.get("allowed_fields") or [])
    configured_hidden_fields = list(rule.get("hidden_fields") or [])
    provided_portal_fields: list[str] = []
    missing_required_fields: list[str] = []
    sanitized_fields: list[str] = []
    all_variant_values = sorted(option_variant_rules.keys())

    for input_field, portal_field in ADD_WR_OPTION_INPUT_TO_PORTAL_FIELD.items():
        if clean_text(option_payload.get(input_field)):
            provided_portal_fields.append(portal_field)

    for field_name in required_fields:
        if field_name not in provided_portal_fields:
            missing_required_fields.append(field_name)
    if missing_required_fields:
        errors.append(
            "Missing required fields for selected warning option "
            f"{option_value}: {', '.join(missing_required_fields)}"
        )

    disallowed_fields = [
        field_name for field_name in provided_portal_fields if field_name not in allowed_fields
    ]
    if disallowed_fields:
        for field_name in disallowed_fields:
            for input_field, mapped_portal_field in ADD_WR_OPTION_INPUT_TO_PORTAL_FIELD.items():
                if mapped_portal_field == field_name:
                    option_payload.pop(input_field, None)
                    sanitized_fields.append(field_name)
                    break
        message = (
            "Sanitized disallowed option fields for warning option "
            f"{option_value}: {', '.join(disallowed_fields)}"
        )
        warnings.append(message)
        if gate_mode == "strict":
            errors.append(
                "Disallowed fields were provided for selected warning option "
                f"{option_value}: {', '.join(disallowed_fields)}"
            )

    report.update(
        {
            "status": "passed" if not errors else "blocked",
            "required_fields": required_fields,
            "allowed_fields": allowed_fields,
            "hidden_fields": configured_hidden_fields,
            "hidden_field_count": len(configured_hidden_fields),
            "provided_fields": provided_portal_fields,
            "missing_required_fields": missing_required_fields,
            "sanitized_fields": sanitized_fields,
            "total_variant_count": len(all_variant_values),
            "active_variant_count": (1 if option_value else 0),
            "hidden_variant_values": [
                item for item in all_variant_values if item and item != option_value
            ],
            "hidden_variant_count": max(0, len(all_variant_values) - (1 if option_value else 0)),
            "warning_messages": warnings,
            "option_label_vi": clean_text(rule.get("option_label_vi")),
            "option_label_en": clean_text(rule.get("option_label_en")),
        }
    )
    payload["option_variant_field_gate"] = report
    payload["option_variant_payload"] = option_payload
    return errors, warnings


def apply_add_vio_option_variant_field_gate(
    *,
    action_type: str,
    payload: dict[str, Any],
    option_variant_rules: dict[str, dict[str, Any]],
    gate_mode: str,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if clean_text(action_type).lower() != "add_violation_notice":
        return errors, warnings

    option_payload = payload.get("option_variant_payload")
    if not isinstance(option_payload, dict):
        option_payload = {}
    option_value = clean_text(option_payload.get("violation_case_option_value"))
    basis_value = clean_text(option_payload.get("violation_basis_option_value"))
    report: dict[str, Any] = {
        "gate_name": OPTION_VARIANT_GATE_NAME,
        "gate_mode": gate_mode,
        "action_type": action_type,
        "option_value": option_value,
        "basis_option_value": basis_value,
        "status": "pending",
        "required_fields": [],
        "allowed_fields": [],
        "provided_fields": [],
        "missing_required_fields": [],
        "sanitized_fields": [],
        "warning_messages": [],
        "captured_at_utc": datetime.now(UTC).isoformat(),
    }

    if gate_mode == "off":
        report["status"] = "skipped_mode_off"
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    if not option_variant_rules:
        warnings.append("No option variant rules loaded from selector config for ADD_VIO.")
        report["status"] = "skipped_no_rules"
        report["warning_messages"] = list(warnings)
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    if not option_value:
        errors.append("Missing violation_case_option_value for ADD_VIO OPTION_VARIANT_FIELD_GATE.")
        report["status"] = "blocked_missing_option"
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    rule = option_variant_rules.get(option_value)
    if not rule:
        errors.append(
            "Unsupported violation_case_option_value for ADD_VIO. "
            f"Value={option_value}. Allowed={', '.join(sorted(option_variant_rules.keys()))}"
        )
        report["status"] = "blocked_option_not_supported"
        payload["option_variant_field_gate"] = report
        payload["option_variant_payload"] = option_payload
        return errors, warnings

    required_fields = list(rule.get("required_visible_fields") or [])
    allowed_fields = list(rule.get("allowed_fields") or [])
    configured_hidden_fields = list(rule.get("hidden_fields") or [])
    allowed_basis_option_values = list(rule.get("allowed_basis_option_values") or [])
    provided_portal_fields: list[str] = []
    missing_required_fields: list[str] = []
    all_variant_values = sorted(option_variant_rules.keys())
    computed_hidden_fields = sorted(
        {
            *configured_hidden_fields,
            *(
                portal_field
                for portal_field in ADD_VIO_OPTION_INPUT_TO_PORTAL_FIELD.values()
                if portal_field not in allowed_fields
            ),
        }
    )

    for input_field, portal_field in ADD_VIO_OPTION_INPUT_TO_PORTAL_FIELD.items():
        if clean_text(option_payload.get(input_field)):
            provided_portal_fields.append(portal_field)

    for field_name in required_fields:
        if field_name not in provided_portal_fields:
            missing_required_fields.append(field_name)
    if missing_required_fields:
        errors.append(
            "Missing required fields for selected violation option "
            f"{option_value}: {', '.join(missing_required_fields)}"
        )

    if (
        allowed_basis_option_values
        and basis_value
        and basis_value not in allowed_basis_option_values
    ):
        errors.append(
            "Unsupported violation_basis_option_value for selected violation option "
            f"{option_value}. Value={basis_value}. "
            f"Allowed={', '.join(allowed_basis_option_values)}"
        )

    report.update(
        {
            "status": "passed" if not errors else "blocked",
            "required_fields": required_fields,
            "allowed_fields": allowed_fields,
            "hidden_fields": computed_hidden_fields,
            "hidden_field_count": len(computed_hidden_fields),
            "visible_fields": allowed_fields,
            "visible_field_count": len(allowed_fields),
            "visible_text_fields": [
                field_name for field_name in allowed_fields if field_name in VIO_TEXT_PORTAL_FIELDS
            ],
            "visible_text_field_count": len(
                [
                    field_name
                    for field_name in allowed_fields
                    if field_name in VIO_TEXT_PORTAL_FIELDS
                ]
            ),
            "required_visible_text_fields": [
                field_name for field_name in required_fields if field_name in VIO_TEXT_PORTAL_FIELDS
            ],
            "required_visible_text_field_count": len(
                [
                    field_name
                    for field_name in required_fields
                    if field_name in VIO_TEXT_PORTAL_FIELDS
                ]
            ),
            "provided_fields": provided_portal_fields,
            "missing_required_fields": missing_required_fields,
            "sanitized_fields": [],
            "total_variant_count": len(all_variant_values),
            "active_variant_count": (1 if option_value else 0),
            "hidden_variant_values": [
                item for item in all_variant_values if item and item != option_value
            ],
            "hidden_variant_count": max(0, len(all_variant_values) - (1 if option_value else 0)),
            "warning_messages": warnings,
            "option_label_vi": clean_text(rule.get("option_label_vi")),
            "option_label_en": clean_text(rule.get("option_label_en")),
            "allowed_basis_option_values": allowed_basis_option_values,
        }
    )
    payload["option_variant_field_gate"] = report
    payload["option_variant_payload"] = option_payload
    return errors, warnings


def build_canonical_payload(
    row: dict[str, Any],
    *,
    resolved_action_type: str = "",
    selector_meta: dict[str, str] | None = None,
    draft_status: str | None = None,
    count_review_status: str | None = None,
    errors: list[str] | None = None,
) -> dict[str, Any]:
    payload = {
        "tieu_de": clean_text(row.get("tieu_de")),
        "mo_ta": clean_text(row.get("mo_ta")),
        "ma_vi_pham": clean_text(row.get("ma_vi_pham")),
        "muc_do": clean_text(row.get("muc_do")),
        "violation_start_date": first_alias_text(row, "violation_start_date"),
        "violation_end_date": first_alias_text(row, "violation_end_date"),
        "violation_alert_date": first_alias_text(row, "violation_alert_date"),
        "violation_term_days_input": first_alias_text(row, "violation_term_days_input"),
        "violation_alert_offset_days_input": first_alias_text(
            row, "violation_alert_offset_days_input"
        ),
        "violation_term_days_calc": first_alias_text(row, "violation_term_days_calc"),
        "violation_alert_offset_days_calc": first_alias_text(
            row, "violation_alert_offset_days_calc"
        ),
        "payload_note": clean_text(row.get("payload_note")),
        "evidence_upload_mode": clean_text(row.get("evidence_upload_mode")).lower(),
        "evidence_files_by_row": first_alias_text(row, "evidence_files_by_row"),
    }
    payload["draft_status"] = clean_text(draft_status or row.get("draft_status")).lower() or "draft"
    payload["count_review_status"] = (
        clean_text(count_review_status or row.get("count_review_status")).lower() or ""
    )
    user_selector_payload = build_user_selector_payload(
        row,
        resolved_action_type=resolved_action_type,
        selector_meta=selector_meta,
    )
    if user_selector_payload:
        payload["user_selector"] = user_selector_payload
    target_locator = {
        field_name: clean_text(row.get(field_name))
        for field_name in TARGET_LOCATOR_FIELDS
        if clean_text(row.get(field_name))
    }
    if target_locator:
        payload["target_locator"] = target_locator
    for field_name in COUNT_REVIEW_FIELDS:
        value = parse_optional_int(row.get(field_name), field_name, errors=errors)
        if value is not None:
            payload[field_name] = value
    option_variant_payload = (
        collect_add_wr_option_payload(row)
        if clean_text(resolved_action_type).lower() == "add_alert"
        else (
            collect_add_vio_option_payload(row)
            if clean_text(resolved_action_type).lower() == "add_violation_notice"
            else {}
        )
    )
    if option_variant_payload:
        payload["option_variant_payload"] = option_variant_payload
    text_input_trace = build_text_input_trace_payload(
        row,
        action_type=resolved_action_type,
        option_variant_payload=option_variant_payload,
    )
    if text_input_trace:
        payload["text_input_trace"] = text_input_trace
    extra_fields = {
        clean_text(key): clean_text(value)
        for key, value in row.items()
        if clean_text(key) and clean_text(key) not in KNOWN_INPUT_FIELDS and clean_text(value)
    }
    if extra_fields:
        payload["extra_fields"] = extra_fields
    return payload


def validate_row(
    row: dict[str, Any],
    default_governance_status: str,
    *,
    resolved_action_type: str | None = None,
    selector_meta: dict[str, str] | None = None,
    selector_errors: list[str] | None = None,
    payload: dict[str, Any] | None = None,
    add_wr_option_variant_rules: dict[str, dict[str, Any]] | None = None,
    add_vio_option_variant_rules: dict[str, dict[str, Any]] | None = None,
    option_gate_mode: str = "sanitize",
    add_wr_attachment_row_codes: set[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    ma_so_dn = clean_text(row.get("ma_so_dn"))
    action_type = clean_text(resolved_action_type).lower()
    governance_status = (
        clean_text(row.get("governance_status")).lower() or default_governance_status
    )
    draft_status = clean_text(row.get("draft_status")).lower() or "draft"
    count_review_status = clean_text(row.get("count_review_status")).lower()
    working_payload = payload
    if working_payload is None:
        working_payload = build_canonical_payload(
            row,
            resolved_action_type=action_type,
            selector_meta=selector_meta,
            draft_status=draft_status,
            count_review_status=count_review_status,
            errors=errors,
        )
    errors.extend(selector_errors or [])
    evidence_paths = split_multi_value(row.get("evidence_files"))

    if not ma_so_dn:
        errors.append("Missing ma_so_dn.")
    if action_type not in SUPPORTED_ACTIONS:
        errors.append(
            "Unsupported resolved action. Use action_type directly or map by "
            "user_phase_code + user_business_code. Allowed technical action_type values: "
            + ", ".join(sorted(SUPPORTED_ACTIONS.keys()))
            + "."
        )
        return errors
    if governance_status not in ALLOWED_GOVERNANCE_STATUSES:
        errors.append(
            "Unsupported governance_status. Use one of: "
            + ", ".join(sorted(ALLOWED_GOVERNANCE_STATUSES))
            + "."
        )
    if draft_status not in ALLOWED_DRAFT_STATUSES:
        errors.append(
            "Unsupported draft_status. Use one of: "
            + ", ".join(sorted(ALLOWED_DRAFT_STATUSES))
            + "."
        )

    for field_name in SUPPORTED_ACTIONS[action_type]["required_fields"]:
        if not clean_text(working_payload.get(field_name)):
            errors.append(f"Missing required field: {field_name}.")

    gate_errors, gate_warnings = apply_add_wr_option_variant_field_gate(
        action_type=action_type,
        payload=working_payload,
        option_variant_rules=add_wr_option_variant_rules or {},
        gate_mode=option_gate_mode,
    )
    errors.extend(gate_errors)
    if gate_warnings:
        gate_report = working_payload.get("option_variant_field_gate")
        if not isinstance(gate_report, dict):
            gate_report = {}
        existing_warnings = gate_report.get("warning_messages")
        if not isinstance(existing_warnings, list):
            existing_warnings = []
        existing_warnings.extend(gate_warnings)
        gate_report["warning_messages"] = existing_warnings
        working_payload["option_variant_field_gate"] = gate_report

    gate_errors, gate_warnings = apply_add_vio_option_variant_field_gate(
        action_type=action_type,
        payload=working_payload,
        option_variant_rules=add_vio_option_variant_rules or {},
        gate_mode=option_gate_mode,
    )
    errors.extend(gate_errors)
    if gate_warnings:
        gate_report = working_payload.get("option_variant_field_gate")
        if not isinstance(gate_report, dict):
            gate_report = {}
        existing_warnings = gate_report.get("warning_messages")
        if not isinstance(existing_warnings, list):
            existing_warnings = []
        existing_warnings.extend(gate_warnings)
        gate_report["warning_messages"] = existing_warnings
        working_payload["option_variant_field_gate"] = gate_report

    refreshed_text_input_trace = build_text_input_trace_payload(
        row,
        action_type=action_type,
        option_variant_payload=working_payload.get("option_variant_payload") or {},
    )
    if refreshed_text_input_trace:
        working_payload["text_input_trace"] = refreshed_text_input_trace
    else:
        working_payload.pop("text_input_trace", None)

    errors.extend(
        apply_text_input_review_gate(
            row=row,
            payload=working_payload,
            action_type=action_type,
        )
    )

    if SUPPORTED_ACTIONS[action_type].get("requires_note_or_extra_fields"):
        has_note = bool(clean_text(working_payload.get("payload_note")))
        has_extra = bool(working_payload.get("extra_fields"))
        if not has_note and not has_extra:
            errors.append("Need payload_note or at least one extra field for this action.")

    evidence_upload_mode = clean_text(working_payload.get("evidence_upload_mode")).lower()
    if evidence_paths and not evidence_upload_mode:
        evidence_upload_mode = "upload_initial"
        working_payload["evidence_upload_mode"] = evidence_upload_mode
    if evidence_upload_mode and evidence_upload_mode not in EVIDENCE_UPLOAD_MODES:
        errors.append(
            "Unsupported evidence_upload_mode. Use one of: "
            + ", ".join(sorted(EVIDENCE_UPLOAD_MODES))
            + "."
        )

    evidence_files_by_row_text = clean_text(working_payload.get("evidence_files_by_row"))
    evidence_row_entries, evidence_row_errors = parse_evidence_files_by_row(
        evidence_files_by_row_text
    )
    errors.extend(evidence_row_errors)
    if evidence_row_entries and action_type != "add_alert":
        errors.append("evidence_files_by_row is only supported for ADD_WR (add_alert).")
    known_row_codes = add_wr_attachment_row_codes or set()
    if evidence_row_entries and known_row_codes:
        unknown_rows = sorted(
            {
                clean_text(item.get("row_code")).upper()
                for item in evidence_row_entries
                if clean_text(item.get("row_code")).upper() not in known_row_codes
            }
        )
        if unknown_rows:
            errors.append(
                "Unknown evidence attachment row code(s): " + ", ".join(unknown_rows) + "."
            )
    if evidence_row_entries:
        dedup_map: dict[str, list[str]] = {}
        for entry in evidence_row_entries:
            row_code = clean_text(entry.get("row_code")).upper()
            files = [clean_text(path) for path in entry.get("file_paths") or [] if clean_text(path)]
            if not row_code or not files:
                continue
            current = dedup_map.setdefault(row_code, [])
            for path in files:
                if path not in current:
                    current.append(path)
        normalized_entries = [
            {"row_code": row_code, "file_paths": file_paths}
            for row_code, file_paths in dedup_map.items()
        ]
        working_payload["evidence_files_by_row_map"] = normalized_entries
    if evidence_files_by_row_text:
        row_gate_errors = [
            issue
            for issue in errors
            if "evidence_files_by_row" in issue or "attachment row code" in issue
        ]
        mapped_entries = working_payload.get("evidence_files_by_row_map") or []
        mapped_rows = (
            len(mapped_entries) if isinstance(mapped_entries, list) else len(evidence_row_entries)
        )
        mapped_files = 0
        if isinstance(mapped_entries, list):
            for item in mapped_entries:
                if isinstance(item, dict):
                    mapped_files += len(item.get("file_paths") or [])
        working_payload[EVIDENCE_ROW_GATE_NAME.lower()] = {
            "gate_name": EVIDENCE_ROW_GATE_NAME,
            "status": "blocked" if row_gate_errors else "passed",
            "mapped_rows": mapped_rows,
            "mapped_files": mapped_files,
            "errors": row_gate_errors,
        }

    if SUPPORTED_ACTIONS[action_type].get("requires_target_locator") and not working_payload.get(
        "target_locator"
    ):
        errors.append(
            "Need target locator for remove action. Fill at least one of: "
            "target_table_code, target_row_code, target_portal_event_id, target_title_match."
        )

    count_verification_required = action_type in COUNT_ACTION_RULES
    if not count_review_status:
        count_review_status = "pending" if count_verification_required else "not_required"
        working_payload["count_review_status"] = count_review_status
    if count_review_status not in ALLOWED_COUNT_REVIEW_STATUSES:
        errors.append(
            "Unsupported count_review_status. Use one of: "
            + ", ".join(sorted(ALLOWED_COUNT_REVIEW_STATUSES))
            + "."
        )

    if count_verification_required:
        if count_review_status == "not_required":
            errors.append("Count review cannot be 'not_required' for WR/VIO/REVO actions.")
        try:
            working_payload.update(normalize_count_sensitive_payload(action_type, working_payload))
        except ValueError as exc:
            errors.append(str(exc))
    elif count_review_status == "verified":
        errors.append("Count review 'verified' is only valid for WR/VIO/REVO actions.")

    evidence_paths_to_verify: list[str] = list(evidence_paths)
    for entry in working_payload.get("evidence_files_by_row_map") or []:
        if not isinstance(entry, dict):
            continue
        for item in entry.get("file_paths") or []:
            file_path = clean_text(item)
            if file_path:
                evidence_paths_to_verify.append(file_path)
    seen_paths: set[str] = set()
    for evidence_path in evidence_paths_to_verify:
        normalized_path = clean_text(evidence_path)
        if not normalized_path or normalized_path in seen_paths:
            continue
        seen_paths.add(normalized_path)
        if not Path(evidence_path).expanduser().exists():
            errors.append(f"Evidence file not found: {evidence_path}")

    return errors


def register_dead_letter(
    store: SQLiteStore,
    *,
    row_number: int,
    ma_so_dn: str,
    reason: str,
    payload: dict[str, Any],
    last_error: str,
) -> None:
    root_ref = f"BHS_{clean_text(ma_so_dn)}" if clean_text(ma_so_dn) else "PHASE_2_SUBMIT"
    lineage_path = f"phase_2/submit_queue/dead_letter/input_row_{row_number:04d}"
    store.conn.execute(
        """
        INSERT INTO dead_letters (
            source_table,
            source_id,
            reason,
            payload_json,
            last_error,
            retryable,
            root_ref,
            parent_ref,
            lineage_path
        )
        VALUES ('submit_queue_input', ?, ?, ?, ?, 1, ?, ?, ?)
        """,
        (
            row_number,
            reason,
            json_text(payload),
            clean_text(last_error),
            root_ref,
            str(row_number),
            lineage_path,
        ),
    )


def write_results_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "row_number",
        "input_action_ref",
        "ma_so_dn",
        "action_type",
        "action_selector_mode",
        "option_variant_gate_status",
        "option_variant_value",
        "option_variant_sanitized_fields",
        "evidence_upload_mode",
        "evidence_row_gate_status",
        "evidence_row_mapped_rows",
        "evidence_row_mapped_files",
        "sub_phase_code",
        "queue_review_work_ref_code",
        "queue_review_work_ref_short",
        "action_draft_work_ref_code",
        "action_draft_work_ref_short",
        "draft_status",
        "count_review_status",
        "submit_ready_flag",
        "result_status",
        "governance_status",
        "action_ref",
        "action_ref_short",
        "action_id",
        "source_lookup_action_id",
        "requires_pdf_upload",
        "evidence_registered_count",
        "wr_text_trace_status",
        "text_review_gate_status",
        "text_review_confirmed",
        "text_review_required_fields",
        "error",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fieldnames})


BATCH_STATUS_HEADERS = {
    "batch_status": "Trạng thái batch (Batch status)",
    "batch_last_run_at": "Lần chạy batch gần nhất (Batch last run at)",
    "batch_last_result": "Kết quả batch gần nhất (Batch last result)",
}


def ensure_workbook_header(sheet, header: str) -> int:
    for col in range(1, sheet.max_column + 1):
        if clean_text(sheet.cell(1, col).value) == header:
            return col
    col = sheet.max_column + 1
    sheet.cell(1, col).value = header
    return col


def update_source_workbook_batch_status(
    input_path: Path,
    *,
    sheet_name: str,
    results: list[dict[str, Any]],
) -> None:
    if input_path.suffix.lower() not in {".xlsx", ".xlsm"} or not results:
        return
    workbook = load_workbook(input_path)
    active_sheet_name = resolve_input_sheet_name(workbook, sheet_name)
    sheet = workbook[active_sheet_name]
    header_to_col = {
        clean_text(sheet.cell(1, col).value): col for col in range(1, sheet.max_column + 1)
    }
    action_col = header_to_col.get("Mã tham chiếu thao tác (Action Ref)") or header_to_col.get(
        "Action Ref"
    )
    if not action_col:
        workbook.close()
        return
    status_col = ensure_workbook_header(sheet, BATCH_STATUS_HEADERS["batch_status"])
    run_at_col = ensure_workbook_header(sheet, BATCH_STATUS_HEADERS["batch_last_run_at"])
    result_col = ensure_workbook_header(sheet, BATCH_STATUS_HEADERS["batch_last_result"])
    rows_by_action = {
        clean_text(sheet.cell(row, action_col).value): row for row in range(2, sheet.max_row + 1)
    }
    now = utc_now_iso()
    for result in results:
        input_action_ref = clean_text(result.get("input_action_ref"))
        action_ref = input_action_ref or clean_text(result.get("action_ref"))
        row = rows_by_action.get(action_ref)
        if not row:
            continue
        result_status = clean_text(result.get("result_status"))
        batch_status = "queued" if result_status in {"queued", "reused_existing"} else result_status
        sheet.cell(row, status_col).value = batch_status or "unknown"
        sheet.cell(row, run_at_col).value = now
        sheet.cell(row, result_col).value = result_status or clean_text(result.get("error"))
    workbook.save(input_path)
    workbook.close()


def build_summary(
    results: list[dict[str, Any]],
    *,
    input_path: Path,
    default_governance_status: str,
) -> dict[str, Any]:
    summary = {
        "processed": len(results),
        "queued": 0,
        "reused_existing": 0,
        "validation_failed": 0,
        "company_missing": 0,
        "sqlite_failed": 0,
        "default_governance_status": default_governance_status,
        "input_file": str(input_path.resolve()),
    }
    for row in results:
        result_status = clean_text(row.get("result_status"))
        if result_status in summary:
            summary[result_status] += 1
    return summary


def option_gate_result_from_payload(payload: dict[str, Any]) -> dict[str, str]:
    gate = payload.get("option_variant_field_gate")
    if not isinstance(gate, dict):
        return {
            "option_variant_gate_status": "",
            "option_variant_value": "",
            "option_variant_basis_value": "",
            "option_variant_hidden_field_count": "",
            "option_variant_hidden_variant_count": "",
            "option_variant_sanitized_fields": "",
        }
    sanitized = gate.get("sanitized_fields")
    sanitized_fields = (
        " | ".join(clean_text(item) for item in sanitized if clean_text(item))
        if isinstance(sanitized, list)
        else ""
    )
    return {
        "option_variant_gate_status": clean_text(gate.get("status")),
        "option_variant_value": clean_text(gate.get("option_value")),
        "option_variant_basis_value": clean_text(gate.get("basis_option_value")),
        "option_variant_hidden_field_count": str(gate.get("hidden_field_count", "")),
        "option_variant_hidden_variant_count": str(gate.get("hidden_variant_count", "")),
        "option_variant_sanitized_fields": sanitized_fields,
    }


def evidence_row_gate_result_from_payload(payload: dict[str, Any]) -> dict[str, str]:
    gate = payload.get(EVIDENCE_ROW_GATE_NAME.lower())
    if not isinstance(gate, dict):
        return {
            "evidence_row_gate_status": "",
            "evidence_row_mapped_rows": "",
            "evidence_row_mapped_files": "",
        }
    return {
        "evidence_row_gate_status": clean_text(gate.get("status")),
        "evidence_row_mapped_rows": str(gate.get("mapped_rows", "")),
        "evidence_row_mapped_files": str(gate.get("mapped_files", "")),
    }


def text_trace_result_from_payload(payload: dict[str, Any]) -> dict[str, str]:
    trace = payload.get("text_input_trace")
    if not isinstance(trace, dict):
        return {
            "wr_text_trace_status": "",
            "vio_text_trace_status": "",
        }
    wr_field_count = trace.get("wr_text_field_count")
    vio_field_count = trace.get("vio_text_field_count")
    wr_status = ""
    vio_status = ""
    if isinstance(wr_field_count, int):
        wr_status = "captured_per_wr" if wr_field_count > 0 else "meta_only"
    if isinstance(vio_field_count, int):
        vio_status = "captured_per_vio" if vio_field_count > 0 else "meta_only"
    if not wr_status and clean_text(trace.get("trace_kind")).startswith("wr_"):
        wr_status = "meta_only"
    if not vio_status and clean_text(trace.get("trace_kind")).startswith("vio_"):
        vio_status = "meta_only"
    return {
        "wr_text_trace_status": wr_status,
        "vio_text_trace_status": vio_status,
    }


def text_review_gate_result_from_payload(payload: dict[str, Any]) -> dict[str, str]:
    gate = payload.get("text_input_review_gate")
    if not isinstance(gate, dict):
        return {
            "text_review_gate_status": "",
            "text_review_confirmed": "",
            "text_review_required_fields": "",
        }
    required_fields = gate.get("required_text_fields")
    required_fields_text = (
        " | ".join(clean_text(item) for item in required_fields if clean_text(item))
        if isinstance(required_fields, list)
        else ""
    )
    return {
        "text_review_gate_status": clean_text(gate.get("status")),
        "text_review_confirmed": ("true" if bool(gate.get("review_confirmed")) else "false"),
        "text_review_required_fields": required_fields_text,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Queue Phase 2 submit actions into SQLite.")
    parser.add_argument("--input", required=True, help="CSV or JSONL input file.")
    parser.add_argument(
        "--sheet-name",
        default="",
        help="Optional Excel sheet name when --input is .xlsx/.xlsm.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Legacy max rows to load before batch selection. 0 = all rows.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=0,
        help="Max pending rows to process this run. 0 = all pending rows.",
    )
    parser.add_argument(
        "--batch-scope",
        choices=["pending", "all"],
        default="pending",
        help="pending = skip rows already marked queued/done; all = ignore batch status.",
    )
    parser.add_argument(
        "--default-governance-status",
        default="draft",
        help="Default governance_status when a row does not provide one.",
    )
    parser.add_argument(
        "--selector-config",
        default=str(DEFAULT_SELECTOR_CONFIG),
        help="Selector config JSON path used for OPTION_VARIANT_FIELD_GATE rules.",
    )
    parser.add_argument(
        "--option-gate-mode",
        choices=["off", "sanitize", "strict"],
        default="sanitize",
        help=(
            "OPTION_VARIANT_FIELD_GATE behavior for ADD_WR. "
            "sanitize=auto-remove disallowed option fields; strict=block when disallowed fields exist."
        ),
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    input_path = Path(args.input).expanduser()
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    default_governance_status = clean_text(args.default_governance_status).lower() or "draft"
    option_gate_mode = clean_text(args.option_gate_mode).lower() or "sanitize"
    selector_config_path = Path(args.selector_config).expanduser()
    add_wr_option_variant_rules = load_add_wr_option_variant_rules(selector_config_path)
    add_vio_option_variant_rules = load_add_vio_option_variant_rules(selector_config_path)
    add_wr_attachment_row_codes = load_add_wr_attachment_row_codes(selector_config_path)
    if default_governance_status not in ALLOWED_GOVERNANCE_STATUSES:
        raise ValueError(
            "Unsupported default governance status. Use one of: "
            + ", ".join(sorted(ALLOWED_GOVERNANCE_STATUSES))
        )

    rows = load_input_rows(
        input_path,
        None if int(args.limit) == 0 else int(args.limit),
        sheet_name=clean_text(args.sheet_name),
    )
    rows = apply_batch_selection(
        rows,
        batch_size=max(0, int(args.batch_size)),
        batch_scope=clean_text(args.batch_scope) or "pending",
    )
    run_dir = runtime_output_dir("portal_submit_queue") / f"{utc_stamp()}_portal_submit_queue"
    run_dir.mkdir(parents=True, exist_ok=False)
    results_jsonl_path = run_dir / "results.jsonl"
    results_csv_path = run_dir / "results.csv"

    results: list[dict[str, Any]] = []
    with SQLiteStore() as store:
        for row_number, row in enumerate(rows, start=1):
            ma_so_dn = clean_text(row.get("ma_so_dn"))
            action_type, selector_meta, selector_errors = resolve_user_action_type(row)
            work_refs = build_submit_work_refs(ma_so_dn, action_type)
            governance_status = (
                clean_text(row.get("governance_status")).lower() or default_governance_status
            )
            draft_status = clean_text(row.get("draft_status")).lower() or "draft"
            count_review_status = clean_text(row.get("count_review_status")).lower()
            governance_note = clean_text(row.get("governance_note"))
            payload = build_canonical_payload(
                row,
                resolved_action_type=action_type,
                selector_meta=selector_meta,
                draft_status=draft_status,
                count_review_status=count_review_status,
            )
            evidence_files = split_multi_value(row.get("evidence_files"))
            errors = validate_row(
                row,
                default_governance_status,
                resolved_action_type=action_type,
                selector_meta=selector_meta,
                selector_errors=selector_errors,
                payload=payload,
                add_wr_option_variant_rules=add_wr_option_variant_rules,
                add_vio_option_variant_rules=add_vio_option_variant_rules,
                option_gate_mode=option_gate_mode,
                add_wr_attachment_row_codes=add_wr_attachment_row_codes,
            )
            if not errors and action_type in COUNT_ACTION_RULES:
                payload = normalize_count_sensitive_payload(action_type, payload)
            count_verification_required = action_type in COUNT_ACTION_RULES
            resolved_count_review_status = clean_text(payload.get("count_review_status")) or (
                "pending" if count_verification_required else "not_required"
            )
            if errors:
                result = {
                    "row_number": row_number,
                    "input_action_ref": clean_text(row.get("action_ref")),
                    "ma_so_dn": ma_so_dn,
                    "action_type": action_type,
                    "action_selector_mode": clean_text(selector_meta.get("resolved_mode")),
                    **option_gate_result_from_payload(payload),
                    **evidence_row_gate_result_from_payload(payload),
                    "sub_phase_code": SUPPORTED_ACTIONS.get(action_type, {}).get(
                        "sub_phase_code", ""
                    ),
                    **work_refs,
                    "draft_status": draft_status,
                    "count_review_status": resolved_count_review_status,
                    "submit_ready_flag": False,
                    "result_status": "validation_failed",
                    "governance_status": governance_status,
                    "action_ref": "",
                    "action_ref_short": "",
                    "action_id": "",
                    "source_lookup_action_id": "",
                    "requires_pdf_upload": bool(evidence_files),
                    "evidence_upload_mode": clean_text(payload.get("evidence_upload_mode")),
                    "evidence_registered_count": 0,
                    **text_trace_result_from_payload(payload),
                    **text_review_gate_result_from_payload(payload),
                    "error": " | ".join(errors),
                }
                with store.conn:
                    register_dead_letter(
                        store,
                        row_number=row_number,
                        ma_so_dn=ma_so_dn,
                        reason="submit_queue_validation_failed",
                        payload={
                            "input_row": row,
                            "payload": payload,
                            "selector_meta": selector_meta,
                            "work_refs": work_refs,
                            "governance_status": governance_status,
                            "draft_status": draft_status,
                            "count_review_status": resolved_count_review_status,
                        },
                        last_error=result["error"],
                    )
                results.append(result)
                with results_jsonl_path.open("a", encoding="utf-8") as file:
                    file.write(json.dumps(result, ensure_ascii=False) + "\n")
                continue

            try:
                queued = store.queue_submit_action(
                    ma_so_dn=ma_so_dn,
                    action_type=action_type,
                    payload=payload,
                    evidence_files=evidence_files,
                    governance_status=governance_status,
                    governance_note=governance_note,
                    source_ref=str(input_path.resolve()),
                )
                result = {
                    "row_number": row_number,
                    "input_action_ref": clean_text(row.get("action_ref")),
                    "ma_so_dn": ma_so_dn,
                    "action_type": action_type,
                    "action_selector_mode": clean_text(selector_meta.get("resolved_mode")),
                    **option_gate_result_from_payload(payload),
                    **evidence_row_gate_result_from_payload(payload),
                    "sub_phase_code": SUPPORTED_ACTIONS.get(action_type, {}).get(
                        "sub_phase_code", ""
                    ),
                    "queue_review_work_ref_code": queued.get("queue_review_work_ref_code", ""),
                    "queue_review_work_ref_short": queued.get("queue_review_work_ref_short", ""),
                    "action_draft_work_ref_code": queued.get("action_draft_work_ref_code", ""),
                    "action_draft_work_ref_short": queued.get("action_draft_work_ref_short", ""),
                    "draft_status": clean_text(payload.get("draft_status")) or draft_status,
                    "count_review_status": resolved_count_review_status,
                    "submit_ready_flag": queued.get("submit_ready_flag", False),
                    "result_status": clean_text(queued.get("queue_mode")) or "queued",
                    "governance_status": governance_status,
                    "action_ref": queued.get("action_ref", ""),
                    "action_ref_short": queued.get("action_ref_short", ""),
                    "action_id": queued.get("action_id", ""),
                    "source_lookup_action_id": queued.get("source_lookup_action_id", ""),
                    "requires_pdf_upload": queued.get("requires_pdf_upload", False),
                    "evidence_upload_mode": queued.get("evidence_upload_mode", ""),
                    "evidence_registered_count": queued.get("evidence_registered_count", 0),
                    **text_trace_result_from_payload(payload),
                    **text_review_gate_result_from_payload(payload),
                    "error": "",
                }
                if result["result_status"] == "inserted_new":
                    result["result_status"] = "queued"
                results.append(result)
            except LookupError as exc:
                result = {
                    "row_number": row_number,
                    "input_action_ref": clean_text(row.get("action_ref")),
                    "ma_so_dn": ma_so_dn,
                    "action_type": action_type,
                    "action_selector_mode": clean_text(selector_meta.get("resolved_mode")),
                    **option_gate_result_from_payload(payload),
                    **evidence_row_gate_result_from_payload(payload),
                    "sub_phase_code": SUPPORTED_ACTIONS.get(action_type, {}).get(
                        "sub_phase_code", ""
                    ),
                    **work_refs,
                    "draft_status": draft_status,
                    "count_review_status": resolved_count_review_status,
                    "submit_ready_flag": False,
                    "result_status": "company_missing",
                    "governance_status": governance_status,
                    "action_ref": "",
                    "action_ref_short": "",
                    "action_id": "",
                    "source_lookup_action_id": "",
                    "requires_pdf_upload": bool(evidence_files),
                    "evidence_upload_mode": clean_text(payload.get("evidence_upload_mode")),
                    "evidence_registered_count": 0,
                    **text_trace_result_from_payload(payload),
                    **text_review_gate_result_from_payload(payload),
                    "error": str(exc),
                }
                with store.conn:
                    register_dead_letter(
                        store,
                        row_number=row_number,
                        ma_so_dn=ma_so_dn,
                        reason="submit_queue_company_missing",
                        payload={
                            "input_row": row,
                            "payload": payload,
                            "selector_meta": selector_meta,
                            "work_refs": work_refs,
                            "governance_status": governance_status,
                            "draft_status": draft_status,
                            "count_review_status": resolved_count_review_status,
                        },
                        last_error=result["error"],
                    )
                results.append(result)
            except Exception as exc:
                result = {
                    "row_number": row_number,
                    "input_action_ref": clean_text(row.get("action_ref")),
                    "ma_so_dn": ma_so_dn,
                    "action_type": action_type,
                    "action_selector_mode": clean_text(selector_meta.get("resolved_mode")),
                    **option_gate_result_from_payload(payload),
                    **evidence_row_gate_result_from_payload(payload),
                    "sub_phase_code": SUPPORTED_ACTIONS.get(action_type, {}).get(
                        "sub_phase_code", ""
                    ),
                    **work_refs,
                    "draft_status": draft_status,
                    "count_review_status": resolved_count_review_status,
                    "submit_ready_flag": False,
                    "result_status": "sqlite_failed",
                    "governance_status": governance_status,
                    "action_ref": "",
                    "action_ref_short": "",
                    "action_id": "",
                    "source_lookup_action_id": "",
                    "requires_pdf_upload": bool(evidence_files),
                    "evidence_upload_mode": clean_text(payload.get("evidence_upload_mode")),
                    "evidence_registered_count": 0,
                    **text_trace_result_from_payload(payload),
                    **text_review_gate_result_from_payload(payload),
                    "error": str(exc),
                }
                with store.conn:
                    register_dead_letter(
                        store,
                        row_number=row_number,
                        ma_so_dn=ma_so_dn,
                        reason="submit_queue_sqlite_failed",
                        payload={
                            "input_row": row,
                            "payload": payload,
                            "selector_meta": selector_meta,
                            "work_refs": work_refs,
                            "governance_status": governance_status,
                            "draft_status": draft_status,
                            "count_review_status": resolved_count_review_status,
                        },
                        last_error=result["error"],
                    )
                results.append(result)

            with results_jsonl_path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(results[-1], ensure_ascii=False) + "\n")

    write_results_csv(results_csv_path, results)
    update_source_workbook_batch_status(
        input_path,
        sheet_name=clean_text(args.sheet_name),
        results=results,
    )
    summary = build_summary(
        results,
        input_path=input_path,
        default_governance_status=default_governance_status,
    )
    summary_path = run_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    write_manifest_files(
        run_dir,
        build_manifest(
            run_dir=run_dir,
            scrape_summary={
                **summary,
                "found": summary["queued"] + summary["reused_existing"],
                "not_found": summary["company_missing"],
                "needs_review": summary["validation_failed"] + summary["sqlite_failed"],
                "sqlite_write_mode": "phase_2_submit_queue",
                "sqlite_storage_mode": "append",
                "sqlite_written": summary["queued"] + summary["reused_existing"],
                "sqlite_failed": summary["sqlite_failed"],
                "sqlite_deferred": 0,
            },
            scrape_mode="phase_2_submit_queue",
            input_file=str(input_path.resolve()),
            sqlite_sync={
                "status": (
                    "completed" if summary["sqlite_failed"] == 0 else "completed_with_failures"
                ),
                "last_synced_at": utc_now_iso(),
                "sqlite_written": summary["queued"] + summary["reused_existing"],
                "sqlite_failed": summary["sqlite_failed"],
                "sqlite_storage_mode": "append",
                "latest_summary_json": str(summary_path.resolve()),
            },
        ),
    )
    print(
        json.dumps(
            {"run_dir": str(run_dir.resolve()), "summary": summary}, ensure_ascii=False, indent=2
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
