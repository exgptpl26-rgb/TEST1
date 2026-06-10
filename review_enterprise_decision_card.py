"""Phase 2 draft decision card for one enterprise root (BHS_<MSDN>)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from config.env_paths import load_sqlite_env
from sqlite_store import SQLiteStore
from work_ref import (
    build_case_lane_step_plan,
    build_case_work_ref,
    build_decision_status_entry_ref,
    build_phase2_action_entry_ref,
    lane_short_code,
    step_short_code,
)


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def parse_json_text(value: str) -> dict[str, Any]:
    text = clean_text(value)
    if not text:
        return {}
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def load_db_path() -> Path:
    load_sqlite_env()
    return Path(os.getenv("SQLITE_DB_PATH", "data/business_violation.sqlite").strip()).expanduser()


def fetch_all(store: SQLiteStore, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(row) for row in store.conn.execute(query, params).fetchall()]


def fetch_one(
    store: SQLiteStore, query: str, params: tuple[Any, ...] = ()
) -> dict[str, Any] | None:
    row = store.conn.execute(query, params).fetchone()
    return dict(row) if row is not None else None


def build_target_rows(
    store: SQLiteStore,
    *,
    ma_so_dn: str,
    table_prefix: str,
) -> list[dict[str, Any]]:
    summary_rows = fetch_all(
        store,
        """
        SELECT
            table_code,
            table_caption,
            row_index,
            non_empty_cell_count,
            has_no_data_phrase,
            excluded_from_issue_count
        FROM v_current_portal_table_row_summary
        WHERE ma_so_dn = ?
          AND table_code LIKE ?
          AND row_index > 0
          AND excluded_from_issue_count = 0
        ORDER BY table_code, row_index
        """,
        (ma_so_dn, f"{table_prefix}_%"),
    )
    if not summary_rows:
        return []

    cell_rows = fetch_all(
        store,
        """
        SELECT
            table_code,
            table_caption,
            row_index,
            col_index,
            column_name,
            cell_value,
            lineage_path
        FROM v_current_portal_table_cells
        WHERE ma_so_dn = ?
          AND table_code LIKE ?
          AND row_index > 0
        ORDER BY table_code, row_index, col_index
        """,
        (ma_so_dn, f"{table_prefix}_%"),
    )

    grouped_cells: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in cell_rows:
        grouped_cells[(clean_text(row.get("table_code")), int(row.get("row_index") or 0))].append(
            row
        )

    target_rows: list[dict[str, Any]] = []
    for summary in summary_rows:
        table_code = clean_text(summary.get("table_code"))
        row_index = int(summary.get("row_index") or 0)
        cells = grouped_cells.get((table_code, row_index), [])
        cell_map: dict[str, str] = {}
        for cell in cells:
            column_name = (
                clean_text(cell.get("column_name")) or f"col_{int(cell.get('col_index') or 0):04d}"
            )
            cell_map[column_name] = clean_text(cell.get("cell_value"))

        title_match = (
            cell_map.get("Tiêu đề")
            or cell_map.get("Tieu de")
            or cell_map.get("message")
            or next((value for value in cell_map.values() if value), "")
        )
        target_code = (
            cell_map.get("Mã vi phạm")
            or cell_map.get("Ma vi pham")
            or cell_map.get("Mã cảnh báo")
            or cell_map.get("Ma canh bao")
            or cell_map.get("Số quyết định")
            or cell_map.get("So quyet dinh")
            or ""
        )
        target_status = (
            cell_map.get("Tình trạng hồ sơ")
            or cell_map.get("Tinh trang ho so")
            or cell_map.get("Trạng thái")
            or cell_map.get("Trang thai")
            or ""
        )
        target_rows.append(
            {
                "target_table_code": table_prefix,
                "table_code": table_code,
                "table_caption": clean_text(summary.get("table_caption")),
                "row_index": row_index,
                "target_row_code": f"{table_code}|row_{row_index:04d}",
                "target_title_match": title_match,
                "target_code": target_code,
                "target_status": target_status,
                "target_locator_ready_flag": bool(title_match or target_code),
                "cell_map": cell_map,
                "lineage_path": clean_text(cells[0].get("lineage_path")) if cells else "",
            }
        )
    return target_rows


def build_recent_history_events(
    store: SQLiteStore,
    *,
    ma_so_dn: str,
    history_limit: int,
) -> list[dict[str, Any]]:
    rows = fetch_all(
        store,
        """
        SELECT
            id,
            history_type,
            portal_event_id,
            event_time,
            title,
            description,
            normalized_json,
            lineage_path
        FROM enterprise_history_logs
        WHERE company_id = (SELECT company_id FROM v_enterprise_caseboard WHERE ma_so_dn = ? LIMIT 1)
        ORDER BY COALESCE(event_time, created_at) DESC, id DESC
        LIMIT ?
        """,
        (ma_so_dn, max(history_limit * 5, history_limit)),
    )
    events: list[dict[str, Any]] = []
    for row in rows:
        normalized = parse_json_text(clean_text(row.get("normalized_json")))
        events.append(
            {
                "history_type": clean_text(row.get("history_type")),
                "event_time": clean_text(row.get("event_time")),
                "title": clean_text(row.get("title")),
                "description": clean_text(row.get("description")),
                "change_type": clean_text(normalized.get("change_type")),
                "table_caption": clean_text(normalized.get("table_caption")),
                "new_value": clean_text(normalized.get("new_value")),
                "old_value": clean_text(normalized.get("old_value")),
                "lineage_path": clean_text(row.get("lineage_path")),
            }
        )

    def event_priority(event: dict[str, Any]) -> tuple[int, str]:
        history_type = clean_text(event.get("history_type"))
        change_type = clean_text(event.get("change_type"))
        if history_type == "status_history" and change_type == "new_row":
            return (0, clean_text(event.get("event_time")))
        if change_type == "new_row":
            return (1, clean_text(event.get("event_time")))
        if change_type == "status_changed":
            return (2, clean_text(event.get("event_time")))
        if change_type == "changed_field":
            return (3, clean_text(event.get("event_time")))
        return (4, clean_text(event.get("event_time")))

    prioritized_events = sorted(
        events,
        key=lambda item: (
            event_priority(item)[0],
            clean_text(item.get("event_time")),
        ),
        reverse=False,
    )
    return prioritized_events[:history_limit]


def build_existing_submit_queue(
    store: SQLiteStore,
    *,
    ma_so_dn: str,
) -> list[dict[str, Any]]:
    return fetch_all(
        store,
        """
        SELECT
            portal_action_id,
            action_ref,
            action_type,
            status,
            governance_status,
            draft_status,
            count_review_status,
            submit_ready_flag,
            target_table_code,
            target_row_code,
            target_title_match
        FROM v_submit_action_queue
        WHERE ma_so_dn = ?
        ORDER BY portal_action_id DESC
        LIMIT 10
        """,
        (ma_so_dn,),
    )


def build_action_matrix(
    *,
    caseboard: dict[str, Any],
    warning_targets: list[dict[str, Any]],
    violation_targets: list[dict[str, Any]],
    revocation_targets: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    is_locked = clean_text(caseboard.get("trang_thai_khoa")).lower() == "có".lower()
    current_warning_count = int(caseboard.get("current_warning_count") or 0)
    current_violation_count = int(caseboard.get("current_violation_count") or 0)
    current_revocation_count = int(caseboard.get("current_revocation_count") or 0)
    primary_lane = clean_text(caseboard.get("primary_policy_lane_code"))

    hold_reason = (
        "Live submit phai dung lai o buoc lock/state review vi doanh nghiep dang bi khoa."
        if is_locked
        else "Live submit van phai qua queue-first + governance truoc."
    )

    matrix = [
        {
            "action_type": "add_alert",
            "draft_queue_candidate_flag": False,
            "live_submit_now_flag": False,
            "target_locator_ready_flag": False,
            "count_gate_review_required_flag": True,
            "recommended_now_code": "not_recommended_now",
            "reason": "Khong co tin hieu can them warning o thoi diem hien tai.",
        },
        {
            "action_type": "remove_alert",
            "draft_queue_candidate_flag": current_warning_count > 0 and bool(warning_targets),
            "live_submit_now_flag": False,
            "target_locator_ready_flag": bool(warning_targets),
            "count_gate_review_required_flag": True,
            "recommended_now_code": (
                "candidate_after_review"
                if current_warning_count > 0 and bool(warning_targets)
                else "not_applicable"
            ),
            "reason": (
                "Chi co y nghia neu warning hien tai thuc su can go bo va da co target locator."
                if current_warning_count > 0 and bool(warning_targets)
                else "Khong co warning current state de go bo."
            ),
        },
        {
            "action_type": "add_violation_notice",
            "draft_queue_candidate_flag": False,
            "live_submit_now_flag": False,
            "target_locator_ready_flag": False,
            "count_gate_review_required_flag": True,
            "recommended_now_code": "not_recommended_now",
            "reason": "Da co violation hien tai; chua co co so de them violation moi trong decision card nay.",
        },
        {
            "action_type": "remove_violation_notice",
            "draft_queue_candidate_flag": current_violation_count > 0 and bool(violation_targets),
            "live_submit_now_flag": False,
            "target_locator_ready_flag": bool(violation_targets),
            "count_gate_review_required_flag": True,
            "recommended_now_code": (
                "candidate_after_lock_review"
                if current_violation_count > 0 and bool(violation_targets)
                else "not_applicable"
            ),
            "reason": (
                "Co 1 hoac nhieu violation row current state; co the draft remove neu nghiep vu xac nhan can go."
                if current_violation_count > 0 and bool(violation_targets)
                else "Khong co violation current state de go bo."
            ),
        },
        {
            "action_type": "add_revocation_decision",
            "draft_queue_candidate_flag": current_violation_count > 0,
            "live_submit_now_flag": False,
            "target_locator_ready_flag": False,
            "count_gate_review_required_flag": True,
            "recommended_now_code": (
                "candidate_after_lock_review"
                if current_violation_count > 0
                else "not_recommended_now"
            ),
            "reason": (
                "Co violation va noi dung title lien quan thu hoi; chi la candidate suy luan, can business review truoc."
                if current_violation_count > 0
                else "Khong co dau hieu can them revocation trong current state."
            ),
        },
        {
            "action_type": "remove_revocation_decision",
            "draft_queue_candidate_flag": current_revocation_count > 0 and bool(revocation_targets),
            "live_submit_now_flag": False,
            "target_locator_ready_flag": bool(revocation_targets),
            "count_gate_review_required_flag": True,
            "recommended_now_code": (
                "candidate_after_review"
                if current_revocation_count > 0 and bool(revocation_targets)
                else "not_applicable"
            ),
            "reason": (
                "Chi co y nghia neu current state co revocation row can go bo."
                if current_revocation_count > 0 and bool(revocation_targets)
                else "Khong co revocation current state de go bo."
            ),
        },
        {
            "action_type": "lock_business",
            "draft_queue_candidate_flag": not is_locked,
            "live_submit_now_flag": False,
            "target_locator_ready_flag": False,
            "count_gate_review_required_flag": False,
            "recommended_now_code": "not_applicable" if is_locked else "candidate_after_review",
            "reason": (
                "Doanh nghiep da dang o trang thai khoa."
                if is_locked
                else "Chi dung neu can khoa them sau business review."
            ),
        },
        {
            "action_type": "unlock_business",
            "draft_queue_candidate_flag": is_locked,
            "live_submit_now_flag": False,
            "target_locator_ready_flag": False,
            "count_gate_review_required_flag": False,
            "recommended_now_code": (
                "candidate_after_lock_review" if is_locked else "not_applicable"
            ),
            "reason": (
                "La candidate phu hop nhat neu ket qua lock review cho phep mo khoa."
                if is_locked
                else "Doanh nghiep khong bi khoa."
            ),
        },
    ]

    for row in matrix:
        row["phase2_hold_reason"] = hold_reason
        row["policy_lane_context"] = primary_lane
    return matrix


def build_parallel_lanes(
    *,
    caseboard: dict[str, Any],
    behavior_tags: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    lane_priority = {
        "revocation_control": 10,
        "lock_control": 20,
        "violation_remediation": 30,
        "submit_review_backlog": 40,
        "submit_execution_ready": 50,
        "warning_watch": 60,
        "data_standardization_watch": 70,
        "inactive_or_closed": 80,
        "surveillance_deep_dive": 90,
        "clean_monitor": 100,
    }
    lanes: dict[str, dict[str, Any]] = {}

    def ensure_lane(
        lane_code: str,
        *,
        lane_role: str,
        source_code: str,
        reason: str,
    ) -> None:
        normalized_lane = clean_text(lane_code)
        if not normalized_lane:
            return
        if normalized_lane not in lanes:
            lanes[normalized_lane] = {
                "lane_code": normalized_lane,
                "lane_role": lane_role,
                "source_codes": [],
                "reasons": [],
            }
        lane = lanes[normalized_lane]
        if lane_role == "lead":
            lane["lane_role"] = "lead"
        elif lane["lane_role"] != "lead" and lane_role == "workflow_support":
            lane["lane_role"] = "workflow_support"
        if source_code and source_code not in lane["source_codes"]:
            lane["source_codes"].append(source_code)
        if reason and reason not in lane["reasons"]:
            lane["reasons"].append(reason)

    primary_lane = clean_text(caseboard.get("primary_policy_lane_code"))
    ensure_lane(
        primary_lane,
        lane_role="lead",
        source_code="primary_policy_lane_code",
        reason="Lane dan dau hien tai cua doanh nghiep.",
    )

    for tag in behavior_tags:
        ensure_lane(
            clean_text(tag.get("suggested_policy_lane_code")),
            lane_role="support",
            source_code=clean_text(tag.get("behavior_tag_code")),
            reason=clean_text(tag.get("behavior_tag_label")),
        )

    if int(caseboard.get("pending_review_action_count") or 0) > 0:
        ensure_lane(
            "submit_review_backlog",
            lane_role="workflow_support",
            source_code="pending_review_action_count",
            reason="Dang co draft/governance backlog.",
        )
    if int(caseboard.get("queued_action_count") or 0) > 0:
        ensure_lane(
            "submit_execution_ready",
            lane_role="workflow_support",
            source_code="queued_action_count",
            reason="Dang co queue san sang execute.",
        )

    return sorted(
        lanes.values(),
        key=lambda item: (
            0 if item["lane_role"] == "lead" else 1,
            lane_priority.get(clean_text(item.get("lane_code")), 999),
            clean_text(item.get("lane_code")),
        ),
    )


def build_decision_summary(
    *,
    caseboard: dict[str, Any],
    behavior_tags: list[dict[str, Any]],
    violation_targets: list[dict[str, Any]],
    existing_submit_queue: list[dict[str, Any]],
) -> dict[str, Any]:
    primary_lane = clean_text(caseboard.get("primary_policy_lane_code"))
    is_locked = clean_text(caseboard.get("trang_thai_khoa")).lower() == "có".lower()
    pending_review_action_count = int(caseboard.get("pending_review_action_count") or 0)
    queued_action_count = int(caseboard.get("queued_action_count") or 0)

    if primary_lane in {"lock_control", "revocation_control"} or is_locked:
        decision_status_code = "hold_before_live_submit"
        decision_status_label = "Dung truoc live submit (Hold before live submit)"
        recommended_phase2_lane = "lock_control_review_first"
        recommended_next_step = (
            "Review ly do khoa, xac dinh co duoc thao tac nghiep vu online hay khong, "
            "roi moi draft Phase 2."
        )
    elif pending_review_action_count > 0:
        decision_status_code = "clear_backlog_first"
        decision_status_label = "Clear backlog review first"
        recommended_phase2_lane = "submit_review_backlog"
        recommended_next_step = "Xu ly cac draft/governance ton dong truoc khi them queue moi."
    elif queued_action_count > 0:
        decision_status_code = "execute_ready_queue"
        decision_status_label = "Execute approved queue"
        recommended_phase2_lane = "submit_execution_ready"
        recommended_next_step = "Co queue san; uu tien giam sat va write-back."
    else:
        decision_status_code = "draft_queue_candidate"
        decision_status_label = "Co the tao draft queue"
        recommended_phase2_lane = primary_lane or "business_review"
        recommended_next_step = "Co the tao draft queue neu business owner xac nhan hanh dong."

    parallel_lanes = build_parallel_lanes(caseboard=caseboard, behavior_tags=behavior_tags)

    return {
        "decision_status_code": decision_status_code,
        "decision_status_label": decision_status_label,
        "draft_queue_allowed_flag": True,
        "live_submit_allowed_flag": False,
        "lead_phase2_lane": recommended_phase2_lane,
        "primary_policy_lane_code": primary_lane,
        "parallel_lane_allowed_flag": True,
        "active_parallel_lane_codes": [
            clean_text(item.get("lane_code")) for item in parallel_lanes
        ],
        "active_parallel_lane_count": len(parallel_lanes),
        "active_parallel_lanes": parallel_lanes,
        "recommended_next_step": recommended_next_step,
        "remove_violation_target_ready_flag": bool(violation_targets),
        "existing_submit_queue_count": len(existing_submit_queue),
        "inference_note": (
            "Phan candidate action la suy luan tu current state + policy lanes + target rows. "
            "Khong thay the business approval."
        ),
        "multi_lane_note": (
            "Mot BHS co the dong thoi mang nhieu lane. "
            "Primary/lead lane la lane dan dau, nhung support lanes van phai theo doi song song."
        ),
    }


def attach_action_entry_refs(
    *,
    ma_so_dn: str,
    action_matrix: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    enriched_rows: list[dict[str, Any]] = []
    for row in action_matrix:
        enriched_row = dict(row)
        entry_ref = build_phase2_action_entry_ref(
            ma_so_dn=ma_so_dn,
            action_type=clean_text(row.get("action_type")),
        )
        if entry_ref is None:
            enriched_row["entry_lane_code"] = ""
            enriched_row["entry_step_code"] = ""
            enriched_row["entry_lane_tag"] = ""
            enriched_row["entry_step_tag"] = ""
            enriched_row["entry_work_ref_code"] = ""
            enriched_row["entry_work_ref_short"] = ""
        else:
            enriched_row["entry_lane_code"] = entry_ref["lane_code"]
            enriched_row["entry_step_code"] = entry_ref["step_code"]
            enriched_row["entry_lane_tag"] = lane_short_code(entry_ref["lane_code"])
            enriched_row["entry_step_tag"] = step_short_code(entry_ref["step_code"])
            enriched_row["entry_work_ref_code"] = entry_ref["work_ref_code"]
            enriched_row["entry_work_ref_short"] = entry_ref["work_ref_short"]
        enriched_rows.append(enriched_row)
    return enriched_rows


def attach_decision_entry_ref(
    *,
    ma_so_dn: str,
    decision_summary: dict[str, Any],
) -> dict[str, Any]:
    enriched_summary = dict(decision_summary)
    entry_ref = build_decision_status_entry_ref(
        ma_so_dn=ma_so_dn,
        decision_status_code=clean_text(decision_summary.get("decision_status_code")),
    )
    if entry_ref is None:
        enriched_summary["recommended_phase2_entry_lane_code"] = ""
        enriched_summary["recommended_phase2_entry_step_code"] = ""
        enriched_summary["recommended_phase2_entry_work_ref_code"] = ""
        enriched_summary["recommended_phase2_entry_work_ref_short"] = ""
    else:
        enriched_summary["recommended_phase2_entry_lane_code"] = entry_ref["lane_code"]
        enriched_summary["recommended_phase2_entry_step_code"] = entry_ref["step_code"]
        enriched_summary["recommended_phase2_entry_work_ref_code"] = entry_ref["work_ref_code"]
        enriched_summary["recommended_phase2_entry_work_ref_short"] = entry_ref["work_ref_short"]
    return enriched_summary


def build_decision_card(*, ma_so_dn: str, history_limit: int) -> dict[str, Any]:
    db_path = load_db_path()
    with SQLiteStore(db_path=db_path, init_schema=True) as store:
        caseboard = fetch_one(
            store,
            "SELECT * FROM v_enterprise_caseboard WHERE ma_so_dn = ?",
            (ma_so_dn,),
        )
        if caseboard is None:
            raise ValueError(
                f"Khong tim thay doanh nghiep trong v_enterprise_caseboard: {ma_so_dn}"
            )

        behavior_tags = fetch_all(
            store,
            """
            SELECT
                behavior_tag_code,
                behavior_tag_label,
                suggested_policy_lane_code,
                tag_priority_score
            FROM v_enterprise_behavior_tags
            WHERE ma_so_dn = ?
            ORDER BY tag_priority_score DESC, behavior_tag_code
            """,
            (ma_so_dn,),
        )
        policy_queue = fetch_one(
            store,
            "SELECT * FROM v_enterprise_policy_queue WHERE ma_so_dn = ?",
            (ma_so_dn,),
        )
        warning_targets = build_target_rows(store, ma_so_dn=ma_so_dn, table_prefix="warning_list")
        violation_targets = build_target_rows(
            store, ma_so_dn=ma_so_dn, table_prefix="violation_notice_list"
        )
        revocation_targets = build_target_rows(
            store, ma_so_dn=ma_so_dn, table_prefix="revocation_decision_list"
        )
        recent_history_events = build_recent_history_events(
            store,
            ma_so_dn=ma_so_dn,
            history_limit=history_limit,
        )
        existing_submit_queue = build_existing_submit_queue(store, ma_so_dn=ma_so_dn)

    work_stage = build_case_work_ref(
        ma_so_dn=ma_so_dn,
        lane_code="LANE_2B",
        step_code="STEP_2B_06",
        checkpoint_code="decision_card_ready",
    )
    lane_step_plan = build_case_lane_step_plan(ma_so_dn=ma_so_dn, lane_code="LANE_2B")

    decision_summary = build_decision_summary(
        caseboard=caseboard,
        behavior_tags=behavior_tags,
        violation_targets=violation_targets,
        existing_submit_queue=existing_submit_queue,
    )
    decision_summary = attach_decision_entry_ref(
        ma_so_dn=ma_so_dn,
        decision_summary=decision_summary,
    )
    action_matrix = build_action_matrix(
        caseboard=caseboard,
        warning_targets=warning_targets,
        violation_targets=violation_targets,
        revocation_targets=revocation_targets,
    )
    action_matrix = attach_action_entry_refs(ma_so_dn=ma_so_dn, action_matrix=action_matrix)

    return {
        "db_path": str(db_path.resolve()),
        "root": clean_text(caseboard.get("bhs_code")),
        "ma_so_dn": ma_so_dn,
        "ten_dn": clean_text(caseboard.get("ten_dn")),
        "work_stage": work_stage,
        "lane_step_plan": lane_step_plan,
        "caseboard": caseboard,
        "behavior_tags": behavior_tags,
        "policy_queue": policy_queue or {},
        "phase2_decision_summary": decision_summary,
        "phase2_action_matrix": action_matrix,
        "current_targets": {
            "warning_rows": warning_targets,
            "violation_rows": violation_targets,
            "revocation_rows": revocation_targets,
        },
        "recent_history_events": recent_history_events,
        "existing_submit_queue": existing_submit_queue,
        "rule_note": (
            "Decision card nay la lane pre-Phase-2: doc current/policy/history truoc, "
            "khong live submit truc tiep."
        ),
    }


def truncate_text(value: Any, max_width: int) -> str:
    text = clean_text(value)
    if max_width <= 0 or len(text) <= max_width:
        return text
    if max_width <= 3:
        return text[:max_width]
    return text[: max_width - 3] + "..."


def render_action_matrix(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "(khong co action)"
    headers = [
        ("action_type", "Action", 26),
        ("draft_queue_candidate_flag", "Draft", 5),
        ("live_submit_now_flag", "Live", 5),
        ("target_locator_ready_flag", "Target", 6),
        ("entry_lane_tag", "Lane", 4),
        ("entry_step_tag", "Step", 3),
        ("recommended_now_code", "Status", 24),
        ("reason", "Reason", 72),
    ]
    widths: list[int] = []
    for key, label, limit in headers:
        max_seen = len(label)
        for row in rows:
            max_seen = max(max_seen, len(truncate_text(row.get(key, ""), limit)))
        widths.append(min(max_seen, limit))

    def render_row(row: dict[str, Any] | None = None) -> str:
        parts: list[str] = []
        for width, (key, label, limit) in zip(widths, headers, strict=True):
            value = label if row is None else truncate_text(row.get(key, ""), limit)
            parts.append(value.ljust(width))
        return " | ".join(parts)

    separator = "-+-".join("-" * width for width in widths)
    lines = [render_row(None), separator]
    lines.extend(render_row(row) for row in rows)
    return "\n".join(lines)


def render_target_rows(rows: list[dict[str, Any]], title: str) -> list[str]:
    lines = [title]
    if not rows:
        lines.append("- khong co row current state")
        return lines
    for row in rows:
        cell_map = row.get("cell_map", {})
        lines.append(
            "- "
            + " | ".join(
                [
                    f"target_row_code={row['target_row_code']}",
                    f"target_code={clean_text(row.get('target_code')) or '-'}",
                    f"target_title_match={truncate_text(row.get('target_title_match', ''), 80)}",
                    f"target_status={clean_text(row.get('target_status')) or '-'}",
                ]
            )
        )
        if cell_map:
            preview = " | ".join(
                f"{key}={truncate_text(value, 40)}"
                for key, value in list(cell_map.items())[:8]
                if clean_text(value)
            )
            lines.append(f"  row preview: {preview}")
    return lines


def render_text(card: dict[str, Any]) -> str:
    caseboard = card["caseboard"]
    decision = card["phase2_decision_summary"]
    policy = card["policy_queue"]
    work_stage = card["work_stage"]

    lines = [
        "==============================================",
        "  ENTERPRISE DECISION CARD",
        "==============================================",
        f"ROOT:    {card['root']}",
        f"MSDN:    {card['ma_so_dn']}",
        f"Ten DN:  {card['ten_dn']}",
        f"DB path: {card['db_path']}",
        f"Rule:    {card['rule_note']}",
        "",
        "[0] Work stage",
        f"- scope_root_code: {work_stage['scope_root_code']}",
        f"- work_ref_code: {work_stage['work_ref_code']}",
        f"- work_ref_short: {work_stage['work_ref_short']}",
        f"- checkpoint_code: {work_stage['checkpoint_code']}",
        f"- root_branch_leaf_path: {work_stage['root_branch_leaf_path']}",
        "",
        "[0A] Lane step map",
    ]
    for step_ref in card["lane_step_plan"]:
        lines.append(
            "- "
            + " | ".join(
                [
                    step_ref["step_code"],
                    step_ref["step_name"],
                    step_ref["work_ref_short"],
                ]
            )
        )

    lines.extend(
        [
            "",
            "[1] Caseboard",
            f"- trang_thai_doanh_nghiep: {caseboard['trang_thai_doanh_nghiep']}",
            f"- trang_thai_hau_kiem: {caseboard['trang_thai_hau_kiem']}",
            f"- trang_thai_khoa: {caseboard['trang_thai_khoa']}",
            f"- current counts: WR={caseboard['current_warning_count']} | VIO={caseboard['current_violation_count']} | REVO={caseboard['current_revocation_count']}",
            f"- priority/lane: {caseboard['monitor_priority_code']} | {caseboard['primary_policy_lane_code']}",
            "",
            "[2] Decision summary",
            f"- decision_status: {decision['decision_status_code']}",
            f"- decision_label: {decision['decision_status_label']}",
            f"- draft_queue_allowed: {decision['draft_queue_allowed_flag']}",
            f"- live_submit_allowed_now: {decision['live_submit_allowed_flag']}",
            f"- lead_phase2_lane: {decision['lead_phase2_lane']}",
            f"- primary_policy_lane_code: {decision['primary_policy_lane_code']}",
            f"- parallel_lane_allowed: {decision['parallel_lane_allowed_flag']}",
            f"- active_parallel_lane_count: {decision['active_parallel_lane_count']}",
            f"- recommended_phase2_entry_lane_code: {decision['recommended_phase2_entry_lane_code']}",
            f"- recommended_phase2_entry_step_code: {decision['recommended_phase2_entry_step_code']}",
            f"- recommended_phase2_entry_ref: {decision['recommended_phase2_entry_work_ref_short']}",
            f"- recommended_next_step: {decision['recommended_next_step']}",
            f"- multi_lane_note: {decision['multi_lane_note']}",
            f"- inference_note: {decision['inference_note']}",
            "",
            "[2A] Active parallel lanes",
        ]
    )
    if decision["active_parallel_lanes"]:
        for lane in decision["active_parallel_lanes"]:
            lines.append(
                "- "
                + " | ".join(
                    [
                        f"lane_code={clean_text(lane.get('lane_code'))}",
                        f"lane_role={clean_text(lane.get('lane_role'))}",
                        f"source_codes={','.join(lane.get('source_codes') or [])}",
                        f"reasons={truncate_text(' ; '.join(lane.get('reasons') or []), 110)}",
                    ]
                )
            )
    else:
        lines.append("- khong co lane")

    lines.extend(
        [
            "",
            "[3] Policy queue",
            f"- policy_action_label: {clean_text(policy.get('policy_action_label')) or '-'}",
            f"- suggested_review_frequency_code: {clean_text(policy.get('suggested_review_frequency_code')) or '-'}",
            f"- recommended_next_step: {clean_text(policy.get('recommended_next_step')) or '-'}",
            "",
            "[4] Behavior tags",
        ]
    )
    if card["behavior_tags"]:
        for tag in card["behavior_tags"]:
            lines.append(
                "- "
                + " | ".join(
                    [
                        clean_text(tag.get("behavior_tag_code")),
                        clean_text(tag.get("suggested_policy_lane_code")),
                        clean_text(tag.get("behavior_tag_label")),
                    ]
                )
            )
    else:
        lines.append("- khong co behavior tag")

    lines.extend(
        [
            "",
            "[5] Action matrix",
            render_action_matrix(card["phase2_action_matrix"]),
            "",
            "[5A] Action routing refs",
            "",
        ]
    )
    for row in card["phase2_action_matrix"]:
        lines.append(
            "- "
            + " | ".join(
                [
                    f"action_type={clean_text(row.get('action_type'))}",
                    f"entry_lane={clean_text(row.get('entry_lane_code')) or '-'}",
                    f"entry_step={clean_text(row.get('entry_step_code')) or '-'}",
                    f"entry_ref={clean_text(row.get('entry_work_ref_short')) or '-'}",
                ]
            )
        )
    lines.append("")
    lines.extend(render_target_rows(card["current_targets"]["warning_rows"], "[6] Warning targets"))
    lines.append("")
    lines.extend(
        render_target_rows(card["current_targets"]["violation_rows"], "[7] Violation targets")
    )
    lines.append("")
    lines.extend(
        render_target_rows(card["current_targets"]["revocation_rows"], "[8] Revocation targets")
    )
    lines.append("")
    lines.append("[9] Recent history events")
    if card["recent_history_events"]:
        for event in card["recent_history_events"]:
            lines.append(
                "- "
                + " | ".join(
                    [
                        clean_text(event.get("event_time")),
                        clean_text(event.get("history_type")),
                        truncate_text(event.get("title", ""), 42),
                        truncate_text(
                            event.get("new_value", "") or event.get("description", ""), 92
                        ),
                    ]
                )
            )
    else:
        lines.append("- khong co history event")

    lines.append("")
    lines.append("[10] Existing submit queue")
    if card["existing_submit_queue"]:
        for row in card["existing_submit_queue"]:
            lines.append(
                "- "
                + " | ".join(
                    [
                        f"action_ref={clean_text(row.get('action_ref'))}",
                        f"action_type={clean_text(row.get('action_type'))}",
                        f"status={clean_text(row.get('status'))}",
                        f"governance={clean_text(row.get('governance_status'))}",
                    ]
                )
            )
    else:
        lines.append("- chua co submit queue cho doanh nghiep nay")

    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build Phase 2 decision card for one enterprise.")
    parser.add_argument("--ma-so-dn", required=True, help="Enterprise registration code.")
    parser.add_argument("--history-limit", type=int, default=8, help="Recent history event limit.")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format.")
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    card = build_decision_card(
        ma_so_dn=clean_text(args.ma_so_dn),
        history_limit=max(1, int(args.history_limit)),
    )
    if args.format == "json":
        print(json.dumps(card, ensure_ascii=False, indent=2))
    else:
        print(render_text(card))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
