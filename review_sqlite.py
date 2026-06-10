"""Review SQLite local DB after portal lookup runs."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from config.env_paths import load_sqlite_env
from sqlite_store import SQLiteStore

REVIEW_TABLES = [
    "companies",
    "company_portal_profiles",
    "company_portal_detail_nodes",
    "company_portal_detail_facts",
    "company_portal_table_cells",
    "portal_actions",
    "portal_action_logs",
    "workflow_checkpoints",
    "enterprise_history_logs",
    "dead_letters",
]

REVIEW_VIEWS = [
    "v_bhs_roots",
    "v_bhs_detail_fields",
    "v_bhs_detail_table_rows",
    "v_bhs_detail_tree",
    "v_bhs_query_facts",
    "v_bhs_query_table_cells",
    "v_portal_enterprise_information",
    "v_portal_warning_list",
    "v_portal_violation_notice_list",
    "v_portal_revocation_decision_list",
    "v_portal_data_standardization_list",
    "v_current_portal_table_row_summary",
    "v_current_portal_issue_counts",
    "v_enterprise_history_summary",
    "v_portal_action_operating_counts",
    "v_enterprise_caseboard",
    "v_enterprise_behavior_tags",
    "v_enterprise_policy_queue",
    "v_submit_action_queue",
    "v_submit_add_queue",
    "v_submit_add_wr_queue",
    "v_submit_add_vio_queue",
    "v_submit_add_revo_queue",
    "v_submit_action_logs",
    "v_submit_wr_text_trace",
    "v_submit_wr_text_trace_user_readable",
    "v_submit_text_review_gate",
    "v_submit_evidence_queue",
]


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def load_db_path() -> Path:
    load_sqlite_env()
    return Path(os.getenv("SQLITE_DB_PATH", "data/business_violation.sqlite").strip()).expanduser()


def fetch_all(store: SQLiteStore, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(row) for row in store.conn.execute(query, params).fetchall()]


def build_review(limit: int) -> dict[str, Any]:
    db_path = load_db_path()
    with SQLiteStore(db_path=db_path, init_schema=True) as store:
        counts = {
            table: int(store.conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
            for table in REVIEW_TABLES
        }
        view_counts = {
            view: int(store.conn.execute(f'SELECT COUNT(*) FROM "{view}"').fetchone()[0])
            for view in REVIEW_VIEWS
        }
        recent_companies = fetch_all(
            store,
            """
            SELECT
                c.id,
                c.ma_so_dn,
                cpp.portal_ma_noi_bo,
                c.ten_dn,
                c.ten_viet_tat,
                c.trang_thai_doanh_nghiep,
                c.trang_thai_hau_kiem,
                c.trang_thai_khoa,
                c.last_seen_at,
                c.lineage_path
            FROM companies c
            LEFT JOIN company_portal_profiles cpp ON cpp.company_id = c.id
            ORDER BY c.updated_at DESC, c.id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_actions = fetch_all(
            store,
            """
            SELECT id, company_id, action_type, status, governance_status, last_error, lineage_path
            FROM portal_actions
            ORDER BY updated_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_checkpoints = fetch_all(
            store,
            """
            SELECT id, checkpoint_name, phase_code, status, company_id, portal_action_id, lineage_path
            FROM workflow_checkpoints
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_detail_nodes = fetch_all(
            store,
            """
            SELECT
                id,
                company_id,
                portal_action_id,
                node_kind,
                node_label,
                source_area,
                collapse_state,
                root_ref,
                parent_ref,
                lineage_path
            FROM company_portal_detail_nodes
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_detail_fields = fetch_all(
            store,
            """
            SELECT
                detail_node_id,
                ma_so_dn,
                ten_dn,
                sheet_group,
                field_label,
                field_value,
                bhs_code,
                lineage_path
            FROM v_bhs_detail_fields
            ORDER BY created_at DESC, detail_node_id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_query_facts = fetch_all(
            store,
            """
            SELECT
                fact_id,
                ma_so_dn,
                fact_source,
                branch_code,
                table_code,
                row_code,
                field_label,
                field_value,
                bhs_code
            FROM v_bhs_query_facts
            ORDER BY created_at DESC, fact_id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_table_cells = fetch_all(
            store,
            """
            SELECT
                cell_id,
                ma_so_dn,
                table_code,
                table_caption,
                row_index,
                col_index,
                column_name,
                cell_value,
                bhs_code
            FROM v_bhs_query_table_cells
            ORDER BY created_at DESC, cell_id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_submit_actions = fetch_all(
            store,
            """
            SELECT
                portal_action_id,
                action_ref,
                ma_so_dn,
                ten_dn,
                action_type,
                sub_phase_code,
                status,
                governance_status,
                draft_status,
                count_review_status,
                count_rule_pass_flag,
                count_rule_expected_change,
                submit_ready_flag,
                reviewed_warning_count_current,
                reviewed_violation_count_current,
                reviewed_revocation_count_current,
                expected_warning_count_after,
                expected_violation_count_after,
                expected_revocation_count_after,
                requires_pdf_upload,
                source_lookup_action_id,
                target_table_code,
                target_row_code,
                target_portal_event_id,
                target_title_match
            FROM v_submit_action_queue
            ORDER BY created_at DESC, portal_action_id DESC
            LIMIT ?
            """,
            (limit,),
        )
        recent_enterprise_caseboard = fetch_all(
            store,
            """
            SELECT
                company_id,
                bhs_code,
                ma_so_dn,
                ten_dn,
                trang_thai_doanh_nghiep,
                trang_thai_hau_kiem,
                trang_thai_khoa,
                current_warning_count,
                current_violation_count,
                current_revocation_count,
                current_standardization_count,
                history_log_count,
                history_type_diversity_count,
                pending_review_action_count,
                queued_action_count,
                monitor_priority_code,
                behavior_complexity_code,
                primary_policy_lane_code
            FROM v_enterprise_caseboard
            ORDER BY
                CASE monitor_priority_code
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                ma_so_dn
            LIMIT ?
            """,
            (limit,),
        )
        recent_enterprise_policy_queue = fetch_all(
            store,
            """
            SELECT
                company_id,
                bhs_code,
                ma_so_dn,
                ten_dn,
                primary_policy_lane_code,
                policy_action_label,
                suggested_review_frequency_code,
                recommended_next_step,
                monitor_priority_code,
                behavior_complexity_code
            FROM v_enterprise_policy_queue
            ORDER BY
                CASE monitor_priority_code
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                ma_so_dn
            LIMIT ?
            """,
            (limit,),
        )

    return {
        "db_path": str(db_path.resolve()),
        "counts": counts,
        "view_counts": view_counts,
        "recent_companies": recent_companies,
        "recent_actions": recent_actions,
        "recent_detail_nodes": recent_detail_nodes,
        "recent_detail_fields": recent_detail_fields,
        "recent_query_facts": recent_query_facts,
        "recent_table_cells": recent_table_cells,
        "recent_checkpoints": recent_checkpoints,
        "recent_submit_actions": recent_submit_actions,
        "recent_enterprise_caseboard": recent_enterprise_caseboard,
        "recent_enterprise_policy_queue": recent_enterprise_policy_queue,
        "review_rule": "ROOT -> BRANCH -> LEAF must be visible through lineage_path",
        "sheet_rule": "SQLite views act like Excel sheets for filter/sort in DB Browser",
        "sql_rule": "Portal detail data must be queryable by SELECT/FROM/WHERE/GROUP BY via facts and table cells",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Review SQLite local DB state.")
    parser.add_argument("--limit", type=int, default=10, help="Max recent rows per table.")
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    review = build_review(limit=max(1, int(args.limit)))
    print(json.dumps(review, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
