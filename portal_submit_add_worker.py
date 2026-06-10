"""Guarded Phase 2.1 ADD worker for SQLite queued portal actions.

This worker is intentionally conservative:
- it reads only ADD rows that already passed review/count/governance gates;
- it writes trace/checkpoint for every selected action;
- it blocks live submit until selector config is confirmed.

It does not click the portal yet. The next implementation step is to wire the
confirmed selectors to Playwright fill/click/upload/verify actions.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlite_store import SQLiteStore, clean_text, json_text

ACTION_CODE_TO_TYPE = {
    "ADD_WR": "add_alert",
    "ADD_VIO": "add_violation_notice",
    "ADD_REVO": "add_revocation_decision",
}
ACTION_TYPE_TO_CODE = {value: key for key, value in ACTION_CODE_TO_TYPE.items()}
DEFAULT_SELECTOR_CONFIG = Path("config/portal/submit_add_selectors.json")
RESULT_FIELDS = [
    "portal_action_id",
    "action_ref",
    "ma_so_dn",
    "ten_dn",
    "action_code",
    "action_type",
    "add_queue_stage",
    "queue_gate_status",
    "selector_gate_status",
    "result_verify_gate_status",
    "live_gate_status",
    "result_status",
    "selector_issues",
    "result_verify_issues",
    "evidence_upload_mode",
    "evidence_row_gate_status",
    "evidence_preflight_status",
    "evidence_rows_planned",
    "evidence_files_planned",
    "evidence_issues",
    "count_rule_expected_change",
]


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Config root must be a JSON object: {path}")
    return data


def load_json_object(raw_value: Any) -> dict[str, Any]:
    text = clean_text(raw_value)
    if not text:
        return {}
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def dedupe_text_items(values: list[Any]) -> list[str]:
    unique_values: list[str] = []
    seen: set[str] = set()
    for value in values:
        token = clean_text(value)
        if not token or token in seen:
            continue
        seen.add(token)
        unique_values.append(token)
    return unique_values


def find_lane_config(
    selector_config: dict[str, Any], action_type: str
) -> tuple[str, dict[str, Any] | None]:
    lanes = selector_config.get("lanes")
    if not isinstance(lanes, dict):
        return "", None
    for lane_code, lane_config in lanes.items():
        if not isinstance(lane_config, dict):
            continue
        if clean_text(lane_config.get("action_type")).lower() == action_type:
            return clean_text(lane_code), lane_config
    return "", None


def validate_selector_gate(
    selector_config: dict[str, Any], action_type: str
) -> tuple[str, list[str]]:
    issues: list[str] = []
    safety = selector_config.get("safety")
    if not isinstance(safety, dict):
        safety = {}
    if safety.get("live_submit_enabled") is not True:
        issues.append("global_live_submit_enabled=false")

    lane_code, lane_config = find_lane_config(selector_config, action_type)
    if lane_config is None:
        issues.append(f"lane_missing_for_action_type={action_type}")
        return lane_code, issues

    if clean_text(lane_config.get("status")).lower() != "confirmed":
        issues.append(f"{lane_code}.status_not_confirmed")
    if lane_config.get("live_submit_enabled") is not True:
        issues.append(f"{lane_code}.live_submit_enabled=false")

    selectors = lane_config.get("selectors")
    if not isinstance(selectors, dict):
        issues.append(f"{lane_code}.selectors_missing")
        return lane_code, issues

    for selector_name, selector_meta in selectors.items():
        if not isinstance(selector_meta, dict):
            issues.append(f"{lane_code}.{selector_name}.invalid_selector_meta")
            continue
        if selector_meta.get("required") is not True:
            continue
        if not clean_text(selector_meta.get("selector")):
            issues.append(f"{lane_code}.{selector_name}.selector_empty")
        if selector_meta.get("confirmed") is not True:
            issues.append(f"{lane_code}.{selector_name}.not_confirmed")

    return lane_code, issues


def validate_result_verify_gate(
    selector_config: dict[str, Any], action_type: str
) -> tuple[str, list[str]]:
    issues: list[str] = []
    lane_code, lane_config = find_lane_config(selector_config, action_type)
    if lane_config is None:
        issues.append(f"lane_missing_for_action_type={action_type}")
        return lane_code, issues
    selectors = lane_config.get("selectors")
    if not isinstance(selectors, dict):
        issues.append(f"{lane_code}.selectors_missing")
        return lane_code, issues
    gate = selectors.get("result_verify_gate")
    if not isinstance(gate, dict):
        issues.append(f"{lane_code}.result_verify_gate.missing")
        return lane_code, issues
    if gate.get("required") is not True:
        issues.append(f"{lane_code}.result_verify_gate.required=false")
    if gate.get("confirmed") is not True:
        issues.append(f"{lane_code}.result_verify_gate.not_confirmed")
    pre = gate.get("stage_pre_submit")
    post = gate.get("stage_post_submit")
    if not isinstance(pre, list) or len(pre) == 0:
        issues.append(f"{lane_code}.result_verify_gate.stage_pre_submit_missing")
    if not isinstance(post, list) or len(post) == 0:
        issues.append(f"{lane_code}.result_verify_gate.stage_post_submit_missing")
    if not clean_text(gate.get("count_rule_contract")):
        issues.append(f"{lane_code}.result_verify_gate.count_rule_contract_missing")
    return lane_code, issues


def parse_payload_wrapper(row: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    payload_wrapper = load_json_object(row.get("payload_json"))
    payload = payload_wrapper.get("payload")
    if not isinstance(payload, dict):
        payload = {}
    return payload_wrapper, payload


def build_attachment_row_catalog(
    selector_config: dict[str, Any], action_type: str
) -> dict[str, dict[str, Any]]:
    lane_code, lane_config = find_lane_config(selector_config, action_type)
    if lane_config is None:
        return {}
    selectors = lane_config.get("selectors")
    if not isinstance(selectors, dict):
        return {}
    row_map = selectors.get("section_3_attachment_rows")
    if not isinstance(row_map, dict):
        return {}
    rows = row_map.get("rows")
    if not isinstance(rows, list):
        return {}
    catalog: dict[str, dict[str, Any]] = {}
    for row_meta in rows:
        if not isinstance(row_meta, dict):
            continue
        row_code = clean_text(row_meta.get("row_code")).upper()
        if not row_code:
            continue
        catalog[row_code] = {
            "lane_code": lane_code,
            "row_code": row_code,
            "row_label_vi": clean_text(row_meta.get("row_label_vi")),
            "count_input_selector": clean_text(row_meta.get("count_input_selector")),
            "upload_anchor_selector": clean_text(row_meta.get("upload_anchor_selector")),
            "upload_file_input_selector": clean_text(row_meta.get("upload_file_input_selector")),
            "upload_confirm_button_selector": clean_text(
                row_meta.get("upload_confirm_button_selector")
            ),
            "upload_close_button_selector": clean_text(
                row_meta.get("upload_close_button_selector")
            ),
        }
    return catalog


def normalize_evidence_row_entries(raw_map: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_map, list):
        return []
    normalized: list[dict[str, Any]] = []
    for item in raw_map:
        if not isinstance(item, dict):
            continue
        row_code = clean_text(item.get("row_code")).upper()
        file_paths = dedupe_text_items(item.get("file_paths") or [])
        if not row_code or not file_paths:
            continue
        normalized.append({"row_code": row_code, "file_paths": file_paths})
    return normalized


def normalize_evidence_file_list(raw_list: Any) -> list[str]:
    if not isinstance(raw_list, list):
        return []
    return dedupe_text_items(raw_list)


def resolve_file_probe(raw_path: str) -> dict[str, Any]:
    candidate = Path(raw_path).expanduser()
    resolved = (
        (Path.cwd() / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    )
    exists = resolved.exists() and resolved.is_file()
    size_bytes = resolved.stat().st_size if exists else 0
    return {
        "input_path": raw_path,
        "resolved_path": str(resolved),
        "exists": exists,
        "size_bytes": size_bytes,
    }


def build_evidence_preflight(
    row: dict[str, Any],
    *,
    selector_config: dict[str, Any],
    action_type: str,
    strict_upload_row_map: bool,
    allow_cross_row_duplicate_file: bool,
) -> dict[str, Any]:
    payload_wrapper, payload = parse_payload_wrapper(row)
    catalog = build_attachment_row_catalog(selector_config, action_type)
    evidence_upload_mode = clean_text(
        payload.get("evidence_upload_mode") or payload_wrapper.get("evidence_upload_mode")
    ).lower()

    row_entries = normalize_evidence_row_entries(
        payload.get("evidence_files_by_row_map") or payload_wrapper.get("evidence_files_by_row_map")
    )
    flat_files = normalize_evidence_file_list(
        payload.get("evidence_files") or payload_wrapper.get("evidence_files")
    )

    has_evidence = bool(row_entries or flat_files)
    if has_evidence and not evidence_upload_mode:
        evidence_upload_mode = "upload_initial"

    issues: list[str] = []
    row_plans: list[dict[str, Any]] = []
    cross_row_seen: dict[str, str] = {}

    if row_entries:
        for entry in row_entries:
            row_code = clean_text(entry.get("row_code")).upper()
            files = dedupe_text_items(entry.get("file_paths") or [])
            row_meta = catalog.get(row_code)
            if row_meta is None:
                issues.append(f"unknown_attachment_row_code={row_code}")
                row_meta = {
                    "lane_code": "",
                    "row_code": row_code,
                    "row_label_vi": "",
                    "count_input_selector": "",
                    "upload_anchor_selector": "",
                    "upload_file_input_selector": "",
                    "upload_confirm_button_selector": "",
                    "upload_close_button_selector": "",
                }
            file_items: list[dict[str, Any]] = []
            missing_files = 0
            for file_path in files:
                file_probe = resolve_file_probe(file_path)
                if not file_probe["exists"]:
                    missing_files += 1
                    issues.append("missing_file" f"[{row_code}]={file_probe['input_path']}")
                duplicate_key = file_probe["resolved_path"].lower()
                previous_row = cross_row_seen.get(duplicate_key)
                if previous_row and previous_row != row_code and not allow_cross_row_duplicate_file:
                    issues.append(
                        "cross_row_duplicate_file="
                        f"{file_probe['input_path']} ({previous_row}->{row_code})"
                    )
                else:
                    cross_row_seen[duplicate_key] = row_code
                file_items.append(file_probe)
            row_plans.append(
                {
                    **row_meta,
                    "files": file_items,
                    "planned_count": len(file_items),
                    "missing_files": missing_files,
                }
            )
    elif flat_files:
        if action_type == "add_alert" and strict_upload_row_map:
            issues.append(
                "missing_evidence_files_by_row_map_for_add_wr="
                "use ATTACH_xxxx=>path1|path2 to map by agency row"
            )
        file_items = [resolve_file_probe(file_path) for file_path in flat_files]
        for file_item in file_items:
            if not file_item["exists"]:
                issues.append(f"missing_file[UNMAPPED]={file_item['input_path']}")
        row_plans.append(
            {
                "lane_code": "",
                "row_code": "UNMAPPED",
                "row_label_vi": "Unmapped evidence files",
                "count_input_selector": "",
                "upload_anchor_selector": "",
                "upload_file_input_selector": "",
                "upload_confirm_button_selector": "",
                "upload_close_button_selector": "",
                "files": file_items,
                "planned_count": len(file_items),
                "missing_files": sum(1 for item in file_items if not item["exists"]),
            }
        )

    if not has_evidence:
        status = "not_needed"
        row_gate_status = "not_needed"
    elif issues:
        status = "blocked"
        row_gate_status = "blocked"
    else:
        status = "passed"
        row_gate_status = "passed"

    files_planned = sum(len(item.get("files") or []) for item in row_plans)
    return {
        "status": status,
        "row_gate_status": row_gate_status,
        "upload_mode": evidence_upload_mode,
        "rows_planned": len(row_plans),
        "files_planned": files_planned,
        "issues": issues,
        "rows": row_plans,
        "has_evidence": has_evidence,
    }


def fetch_ready_add_actions(
    store: SQLiteStore, *, action_code: str, limit: int, order: str
) -> list[dict[str, Any]]:
    action_type = ACTION_CODE_TO_TYPE.get(action_code)
    params: list[Any] = []
    query = """
        SELECT *
        FROM v_submit_add_queue
        WHERE add_queue_stage = 'ready_for_live_submit'
          AND submit_ready_flag = 1
          AND count_rule_pass_flag = 1
          AND draft_status = 'reviewed'
          AND governance_status IN ('approved', 'auto_approved')
    """
    if action_type:
        query += " AND action_type = ?"
        params.append(action_type)
    order_token = clean_text(order).lower()
    if order_token == "newest":
        query += " ORDER BY created_at DESC, portal_action_id DESC"
    else:
        query += " ORDER BY created_at ASC, portal_action_id ASC"
    if limit > 0:
        query += " LIMIT ?"
        params.append(limit)
    return [dict(row) for row in store.conn.execute(query, params).fetchall()]


def record_worker_trace(
    store: SQLiteStore,
    row: dict[str, Any],
    *,
    step_name: str,
    status: str,
    message: str,
    context: dict[str, Any],
    fallback: dict[str, Any] | None = None,
) -> None:
    portal_action_id = int(row["portal_action_id"])
    company_id = int(row["company_id"])
    ma_so_dn = clean_text(row.get("ma_so_dn"))
    root_ref = clean_text(row.get("root_ref")) or clean_text(row.get("bhs_code"))
    if not root_ref:
        root_ref = f"BHS_{ma_so_dn}"
    base_lineage_path = clean_text(row.get("lineage_path")) or (
        f"{root_ref}/phase_2/add/{portal_action_id}"
    )
    log_level = "info" if status in {"success", "selected", "dry_run"} else "warning"
    context_payload = {
        "worker": "portal_submit_add_worker",
        "step_name": step_name,
        "status": status,
        "message": message,
        **context,
    }
    fallback_payload = fallback or {
        "fallback": "review_selector_config_then_rerun_add_worker",
        "safe_view": "v_submit_add_queue",
        "config_file": str(DEFAULT_SELECTOR_CONFIG),
    }
    with store.conn:
        store.conn.execute(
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
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                portal_action_id,
                log_level,
                step_name,
                message,
                json_text(context_payload),
                root_ref,
                str(portal_action_id),
                f"{base_lineage_path}/log/{step_name}",
            ),
        )
        store.conn.execute(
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
                step_name,
                status,
                company_id,
                portal_action_id,
                json_text(context_payload),
                json_text(fallback_payload),
                root_ref,
                str(portal_action_id),
                f"{base_lineage_path}/checkpoint/{step_name}",
            ),
        )


def record_evidence_preflight_trace(
    store: SQLiteStore,
    row: dict[str, Any],
    *,
    evidence_preflight: dict[str, Any],
) -> None:
    status = clean_text(evidence_preflight.get("status"))
    if status == "passed":
        step_name = "evidence_upload_preflight_passed"
        step_status = "success"
        message = (
            "Evidence upload preflight passed "
            f"(rows={evidence_preflight.get('rows_planned')}, files={evidence_preflight.get('files_planned')})."
        )
    elif status == "blocked":
        step_name = "evidence_upload_preflight_failed"
        step_status = "blocked"
        message = (
            "Evidence upload preflight blocked due to mapping/file issues. "
            "Review evidence_files_by_row before live submit."
        )
    else:
        step_name = "evidence_upload_preflight_not_needed"
        step_status = "success"
        message = "No evidence upload attached for this action."

    fallback = {
        "fallback": "review_v_submit_evidence_queue_then_fix_mapping",
        "safe_view": "v_submit_evidence_queue",
        "input_field": "evidence_files_by_row",
    }
    record_worker_trace(
        store,
        row,
        step_name=step_name,
        status=step_status,
        message=message,
        context={
            "evidence_upload_mode": evidence_preflight.get("upload_mode"),
            "evidence_row_gate_status": evidence_preflight.get("row_gate_status"),
            "evidence_rows_planned": evidence_preflight.get("rows_planned"),
            "evidence_files_planned": evidence_preflight.get("files_planned"),
            "evidence_issues": evidence_preflight.get("issues") or [],
        },
        fallback=fallback,
    )

    for row_plan in evidence_preflight.get("rows") or []:
        row_code = clean_text(row_plan.get("row_code"))
        row_label = clean_text(row_plan.get("row_label_vi"))
        missing_files = int(row_plan.get("missing_files") or 0)
        row_status = "blocked" if missing_files > 0 else "success"
        row_step_name = (
            "evidence_upload_row_preflight_failed"
            if row_status == "blocked"
            else "evidence_upload_row_preflight_passed"
        )
        row_message = (
            f"Row {row_code} preflight {row_status}; files={row_plan.get('planned_count', 0)}."
        )
        record_worker_trace(
            store,
            row,
            step_name=row_step_name,
            status=row_status,
            message=row_message,
            context={
                "attachment_row_code": row_code,
                "attachment_row_label_vi": row_label,
                "planned_count": row_plan.get("planned_count"),
                "count_input_selector": row_plan.get("count_input_selector"),
                "upload_anchor_selector": row_plan.get("upload_anchor_selector"),
            },
            fallback=fallback,
        )
        for file_item in row_plan.get("files") or []:
            file_ok = bool(file_item.get("exists"))
            file_step_name = (
                "evidence_upload_file_preflight_passed"
                if file_ok
                else "evidence_upload_file_preflight_failed"
            )
            file_status = "success" if file_ok else "blocked"
            file_message = (
                f"Evidence file {'ready' if file_ok else 'missing'} "
                f"for {row_code}: {file_item.get('input_path')}"
            )
            record_worker_trace(
                store,
                row,
                step_name=file_step_name,
                status=file_status,
                message=file_message,
                context={
                    "attachment_row_code": row_code,
                    "evidence_file_path": file_item.get("input_path"),
                    "evidence_file_path_resolved": file_item.get("resolved_path"),
                    "evidence_file_exists": file_ok,
                    "evidence_file_size_bytes": file_item.get("size_bytes"),
                },
                fallback=fallback,
            )


def update_evidence_preflight_rows(
    store: SQLiteStore, row: dict[str, Any], *, evidence_preflight: dict[str, Any]
) -> None:
    portal_action_id = int(row["portal_action_id"])
    upload_mode = clean_text(evidence_preflight.get("upload_mode")) or "upload_initial"
    checked_at = datetime.now(UTC).isoformat()
    with store.conn:
        for row_plan in evidence_preflight.get("rows") or []:
            row_code = clean_text(row_plan.get("row_code"))
            for file_item in row_plan.get("files") or []:
                input_path = clean_text(file_item.get("input_path"))
                resolved_path = clean_text(file_item.get("resolved_path"))
                if not input_path:
                    continue
                evidence_row = store.conn.execute(
                    """
                    SELECT id, upload_status, portal_response_json
                    FROM portal_evidence_uploads
                    WHERE portal_action_id = ?
                      AND (file_path = ? OR file_path = ?)
                    ORDER BY id DESC
                    LIMIT 1
                    """,
                    (portal_action_id, input_path, resolved_path),
                ).fetchone()
                if evidence_row is None:
                    continue

                existing_context = load_json_object(evidence_row["portal_response_json"])
                file_exists = bool(file_item.get("exists"))
                trace_status = "preflight_passed" if file_exists else "preflight_failed"
                existing_context.update(
                    {
                        "upload_intent": upload_mode,
                        "attachment_row_code": row_code,
                        "trace_status": trace_status,
                        "preflight_worker": "portal_submit_add_worker",
                        "preflight_checked_at": checked_at,
                        "evidence_file_path": input_path,
                        "evidence_file_path_resolved": resolved_path,
                        "evidence_file_exists": file_exists,
                        "evidence_file_size_bytes": file_item.get("size_bytes"),
                    }
                )
                current_upload_status = (
                    clean_text(evidence_row["upload_status"]).lower() or "registered"
                )
                if file_exists:
                    upload_status = (
                        current_upload_status
                        if current_upload_status in {"uploaded", "verified"}
                        else "registered"
                    )
                    last_error = ""
                else:
                    upload_status = "failed"
                    last_error = f"Evidence file missing at preflight: {input_path}"
                store.conn.execute(
                    """
                    UPDATE portal_evidence_uploads
                    SET upload_status = ?,
                        last_error = ?,
                        portal_response_json = ?
                    WHERE id = ?
                    """,
                    (
                        upload_status,
                        last_error,
                        json_text(existing_context),
                        int(evidence_row["id"]),
                    ),
                )


def process_action(
    store: SQLiteStore,
    row: dict[str, Any],
    *,
    selector_config: dict[str, Any],
    mode: str,
    allow_live_submit: bool,
    write_db_trace: bool,
    strict_upload_row_map: bool,
    allow_cross_row_duplicate_file: bool,
) -> dict[str, Any]:
    action_type = clean_text(row.get("action_type")).lower()
    action_code = ACTION_TYPE_TO_CODE.get(action_type, "ADD_UNKNOWN")
    lane_code, selector_issues = validate_selector_gate(selector_config, action_type)
    _, result_verify_issues = validate_result_verify_gate(selector_config, action_type)
    evidence_preflight = build_evidence_preflight(
        row,
        selector_config=selector_config,
        action_type=action_type,
        strict_upload_row_map=strict_upload_row_map,
        allow_cross_row_duplicate_file=allow_cross_row_duplicate_file,
    )
    evidence_issues = list(evidence_preflight.get("issues") or [])
    selector_gate_status = "passed" if not selector_issues else "blocked"
    result_verify_gate_status = "passed" if not result_verify_issues else "blocked"
    evidence_preflight_status = clean_text(evidence_preflight.get("status"))
    evidence_row_gate_status = clean_text(evidence_preflight.get("row_gate_status"))
    gate_issues = selector_issues + result_verify_issues + evidence_issues

    if mode == "dry-run":
        live_gate_status = "not_requested"
        if selector_issues or result_verify_issues:
            result_status = "dry_run_selector_mapping_required"
        elif evidence_preflight_status == "blocked":
            result_status = "dry_run_evidence_preflight_required"
        else:
            result_status = "dry_run_live_gate_passed"
        step_status = "dry_run"
        step_name = "submit_add_worker_dry_run"
        message = "ADD action inspected in dry-run mode. No portal submit was performed."
    elif not allow_live_submit:
        live_gate_status = "blocked_manual_confirmation_required"
        result_status = "blocked_need_allow_live_submit_flag"
        step_status = "blocked"
        step_name = "submit_add_worker_live_blocked"
        message = "Live submit blocked because --allow-live-submit was not provided."
    elif gate_issues:
        live_gate_status = "blocked_selector_mapping_required"
        result_status = "blocked_selector_mapping_required"
        step_status = "blocked"
        step_name = "submit_add_worker_live_blocked"
        message = "Live submit blocked because selector/result-verify gate is not confirmed."
    elif evidence_preflight_status == "blocked":
        live_gate_status = "blocked_evidence_mapping_required"
        result_status = "blocked_evidence_mapping_required"
        step_status = "blocked"
        step_name = "submit_add_worker_live_blocked"
        message = (
            "Live submit blocked because evidence upload preflight failed. "
            "Fix row-code map/file path before live run."
        )
    else:
        live_gate_status = "blocked_worker_implementation_pending"
        result_status = "blocked_live_submit_implementation_pending"
        step_status = "blocked"
        step_name = "submit_add_worker_live_blocked"
        message = (
            "Selector gate passed, but portal click/fill/upload implementation "
            "is intentionally pending until live portal mapping is reviewed."
        )

    context = {
        "mode": mode,
        "allow_live_submit": allow_live_submit,
        "action_code": action_code,
        "lane_code": lane_code,
        "selector_gate_status": selector_gate_status,
        "result_verify_gate_status": result_verify_gate_status,
        "selector_issues": selector_issues,
        "result_verify_issues": result_verify_issues,
        "evidence_upload_mode": clean_text(evidence_preflight.get("upload_mode")),
        "evidence_row_gate_status": evidence_row_gate_status,
        "evidence_preflight_status": evidence_preflight_status,
        "evidence_rows_planned": evidence_preflight.get("rows_planned"),
        "evidence_files_planned": evidence_preflight.get("files_planned"),
        "evidence_issues": evidence_issues,
        "count_rule_expected_change": clean_text(row.get("count_rule_expected_change")),
        "add_queue_stage": clean_text(row.get("add_queue_stage")),
    }
    if write_db_trace:
        record_evidence_preflight_trace(store, row, evidence_preflight=evidence_preflight)
        update_evidence_preflight_rows(store, row, evidence_preflight=evidence_preflight)
        record_worker_trace(
            store,
            row,
            step_name=step_name,
            status=step_status,
            message=message,
            context=context,
        )

    return {
        "portal_action_id": row.get("portal_action_id"),
        "action_ref": row.get("action_ref"),
        "ma_so_dn": row.get("ma_so_dn"),
        "ten_dn": row.get("ten_dn"),
        "action_code": action_code,
        "action_type": action_type,
        "add_queue_stage": row.get("add_queue_stage"),
        "queue_gate_status": "passed",
        "selector_gate_status": selector_gate_status,
        "result_verify_gate_status": result_verify_gate_status,
        "live_gate_status": live_gate_status,
        "result_status": result_status,
        "selector_issues": " | ".join(selector_issues),
        "result_verify_issues": " | ".join(result_verify_issues),
        "evidence_upload_mode": evidence_preflight.get("upload_mode"),
        "evidence_row_gate_status": evidence_row_gate_status,
        "evidence_preflight_status": evidence_preflight_status,
        "evidence_rows_planned": evidence_preflight.get("rows_planned"),
        "evidence_files_planned": evidence_preflight.get("files_planned"),
        "evidence_issues": " | ".join(evidence_issues),
        "count_rule_expected_change": row.get("count_rule_expected_change"),
    }


def write_outputs(run_dir: Path, results: list[dict[str, Any]]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = run_dir / "results.jsonl"
    csv_path = run_dir / "results.csv"
    summary_path = run_dir / "summary.json"
    md_path = run_dir / "summary.md"

    with jsonl_path.open("w", encoding="utf-8") as file:
        for result in results:
            file.write(json.dumps(result, ensure_ascii=False) + "\n")

    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        for result in results:
            writer.writerow({field: result.get(field, "") for field in RESULT_FIELDS})

    summary = {
        "processed": len(results),
        "ready_queue_passed": len(results),
        "selector_blocked": sum(
            1 for result in results if result.get("selector_gate_status") == "blocked"
        ),
        "evidence_preflight_blocked": sum(
            1 for result in results if result.get("evidence_preflight_status") == "blocked"
        ),
        "live_blocked": sum(
            1
            for result in results
            if clean_text(result.get("live_gate_status")).startswith("blocked")
        ),
        "result_status_counts": {},
    }
    for result in results:
        status = clean_text(result.get("result_status")) or "unknown"
        summary["result_status_counts"][status] = summary["result_status_counts"].get(status, 0) + 1
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(
        "\n".join(
            [
                "# P2.1 ADD Worker Summary",
                "",
                f"- processed: {summary['processed']}",
                f"- selector_blocked: {summary['selector_blocked']}",
                f"- evidence_preflight_blocked: {summary['evidence_preflight_blocked']}",
                f"- live_blocked: {summary['live_blocked']}",
                f"- results_csv: `{csv_path}`",
                f"- results_jsonl: `{jsonl_path}`",
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Guarded P2.1 ADD worker for approved SQLite submit queue."
    )
    parser.add_argument(
        "--mode",
        choices=["dry-run", "live"],
        default="dry-run",
        help="dry-run is default and never submits to portal.",
    )
    parser.add_argument(
        "--action-code",
        choices=["ALL", "ADD_WR", "ADD_VIO", "ADD_REVO"],
        default="ALL",
        help="Filter one ADD lane or process all ready ADD lanes.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Max ready actions to inspect. 0 = all.",
    )
    parser.add_argument(
        "--order",
        choices=["oldest", "newest"],
        default="oldest",
        help="Queue read order for ready actions.",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_SELECTOR_CONFIG),
        help="Portal ADD selector config JSON.",
    )
    parser.add_argument(
        "--allow-live-submit",
        action="store_true",
        help="Required extra flag for mode=live. Still gated by selector config.",
    )
    parser.add_argument(
        "--no-db-write",
        action="store_true",
        help="Do not insert worker trace/checkpoint rows. Use only for tests.",
    )
    parser.add_argument(
        "--allow-flat-evidence-for-add-wr",
        action="store_true",
        help=(
            "Allow ADD_WR evidence_files fallback without evidence_files_by_row map. "
            "Default is strict row-map mode for precise multi-agency upload."
        ),
    )
    parser.add_argument(
        "--allow-cross-row-duplicate-file",
        action="store_true",
        help=(
            "Allow same file path to be mapped to multiple ATTACH_xxxx rows. "
            "Default blocks to avoid cross-agency mismatch."
        ),
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    selector_config = load_json(Path(args.config))
    run_dir = (
        Path("runtime") / "portal_submit_add_worker" / (f"{utc_stamp()}_portal_submit_add_worker")
    )

    action_code = clean_text(args.action_code).upper()
    with SQLiteStore() as store:
        rows = fetch_ready_add_actions(
            store,
            action_code="" if action_code == "ALL" else action_code,
            limit=max(0, int(args.limit)),
            order=clean_text(args.order).lower() or "oldest",
        )
        results = [
            process_action(
                store,
                row,
                selector_config=selector_config,
                mode=args.mode,
                allow_live_submit=bool(args.allow_live_submit),
                write_db_trace=not bool(args.no_db_write),
                strict_upload_row_map=not bool(args.allow_flat_evidence_for_add_wr),
                allow_cross_row_duplicate_file=bool(args.allow_cross_row_duplicate_file),
            )
            for row in rows
        ]

    write_outputs(run_dir, results)
    print(f"[INFO] P2.1 ADD worker mode: {args.mode}")
    print(f"[INFO] Ready actions processed: {len(results)}")
    print(f"[INFO] Output folder: {run_dir}")
    if not results:
        print("[INFO] No ready ADD actions found. Review v_submit_add_queue.")
    blocked = [row for row in results if row["selector_gate_status"] == "blocked"]
    if blocked:
        print("[WARN] Selector mapping is not confirmed. Live submit remains blocked.")
        return 2 if args.mode == "live" else 0
    if args.mode == "live":
        print("[WARN] Live click/fill/upload implementation is still gated for safety.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
