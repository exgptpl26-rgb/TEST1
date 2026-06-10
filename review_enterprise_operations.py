"""Focused operations review for enterprise caseboard, behavior groups, and policy queue."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from config.env_paths import load_sqlite_env
from config.operations_settings import load_operations_user_config
from sqlite_store import SQLiteStore
from work_ref import (
    build_case_work_ref,
    build_lane_step_plan,
    build_scope_root_code,
    build_work_ref,
)


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def parse_csv_list(raw_value: str | None) -> list[str]:
    if not raw_value:
        return []
    return [item for item in (clean_text(part) for part in raw_value.split(",")) if item]


def load_db_path() -> Path:
    load_sqlite_env()
    return Path(os.getenv("SQLITE_DB_PATH", "data/business_violation.sqlite").strip()).expanduser()


def fetch_all(store: SQLiteStore, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    return [dict(row) for row in store.conn.execute(query, params).fetchall()]


def build_priority_case(priority_order: list[str], column_name: str) -> str:
    parts = [
        f"WHEN '{clean_text(priority)}' THEN {index}"
        for index, priority in enumerate(priority_order, start=1)
    ]
    joined = " ".join(parts)
    return f"CASE {column_name} {joined} ELSE 999 END"


def build_filter_sql(
    *,
    priorities: list[str],
    lanes: list[str],
    msdns: list[str],
    alias: str,
) -> tuple[str, list[str]]:
    conditions: list[str] = []
    params: list[str] = []

    if priorities:
        placeholders = ",".join("?" for _ in priorities)
        conditions.append(f"{alias}.monitor_priority_code IN ({placeholders})")
        params.extend(priorities)

    if lanes:
        placeholders = ",".join("?" for _ in lanes)
        conditions.append(f"{alias}.primary_policy_lane_code IN ({placeholders})")
        params.extend(lanes)

    if msdns:
        placeholders = ",".join("?" for _ in msdns)
        conditions.append(f"{alias}.ma_so_dn IN ({placeholders})")
        params.extend(msdns)

    if not conditions:
        return "", params
    return "WHERE " + " AND ".join(conditions), params


def truncate_text(value: Any, max_width: int) -> str:
    text = clean_text(value)
    if max_width <= 0 or len(text) <= max_width:
        return text
    if max_width <= 3:
        return text[:max_width]
    return text[: max_width - 3] + "..."


def render_table(rows: list[dict[str, Any]], columns: list[tuple[str, str, int]]) -> str:
    if not rows:
        return "(khong co row)"

    widths: list[int] = []
    for key, label, max_width in columns:
        max_seen = len(label)
        for row in rows:
            max_seen = max(max_seen, len(truncate_text(row.get(key, ""), max_width)))
        widths.append(min(max_seen, max_width))

    def render_row(row: dict[str, Any] | None = None) -> str:
        parts: list[str] = []
        for width, (key, label, max_width) in zip(widths, columns, strict=True):
            cell_value = label if row is None else truncate_text(row.get(key, ""), max_width)
            parts.append(cell_value.ljust(width))
        return " | ".join(parts)

    separator = "-+-".join("-" * width for width in widths)
    output_lines = [render_row(None), separator]
    output_lines.extend(render_row(row) for row in rows)
    return "\n".join(output_lines)


def build_behavior_rows(
    raw_rows: list[dict[str, Any]],
    *,
    tag_limit_per_enterprise: int,
) -> list[dict[str, str]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    names: dict[str, str] = {}

    for row in raw_rows:
        msdn = clean_text(row.get("ma_so_dn"))
        if not msdn:
            continue
        grouped[msdn].append(row)
        names[msdn] = clean_text(row.get("ten_dn"))

    result_rows: list[dict[str, str]] = []
    for msdn in sorted(grouped):
        items = grouped[msdn][:tag_limit_per_enterprise]
        tag_codes = " | ".join(clean_text(item.get("behavior_tag_code")) for item in items)
        policy_hints = " | ".join(
            clean_text(item.get("suggested_policy_lane_code")) for item in items
        )
        result_rows.append(
            {
                "ma_so_dn": msdn,
                "ten_dn": names.get(msdn, ""),
                "behavior_tags": tag_codes,
                "policy_hints": policy_hints,
            }
        )
    return result_rows


def build_selected_case_refs(selected_caseboard: list[dict[str, Any]]) -> list[dict[str, str]]:
    case_refs: list[dict[str, str]] = []
    for row in selected_caseboard:
        ma_so_dn = clean_text(row.get("ma_so_dn"))
        if not ma_so_dn:
            continue
        current_ref = build_case_work_ref(
            ma_so_dn=ma_so_dn,
            lane_code="LANE_2A",
            step_code="STEP_2A_05",
            checkpoint_code="surveillance_review_completed",
        )
        next_ref = build_case_work_ref(
            ma_so_dn=ma_so_dn,
            lane_code="LANE_2B",
            step_code="STEP_2B_01",
        )
        case_refs.append(
            {
                "ma_so_dn": ma_so_dn,
                "ten_dn": clean_text(row.get("ten_dn")),
                "current_work_ref_short": current_ref["work_ref_short"],
                "next_work_ref_short": next_ref["work_ref_short"],
                "next_work_ref_code": next_ref["work_ref_code"],
            }
        )
    return case_refs


def build_review(
    *,
    limit: int,
    priorities: list[str],
    lanes: list[str],
    msdns: list[str],
    output_format: str,
) -> dict[str, Any]:
    config = load_operations_user_config()
    review_config = config.get("review", {})
    priority_order = [
        clean_text(item).lower()
        for item in review_config.get("priority_order", ["critical", "high", "medium", "low"])
        if clean_text(item)
    ]
    include_policy_queue = bool(review_config.get("include_policy_queue", True))
    include_behavior_tags = bool(review_config.get("include_behavior_tags", True))
    tag_limit_per_enterprise = max(
        1,
        int(review_config.get("behavior_tag_limit_per_enterprise", 5) or 5),
    )
    global_behavior_summary_limit = max(
        1,
        int(review_config.get("global_behavior_summary_limit", 10) or 10),
    )

    db_path = load_db_path()
    with SQLiteStore(db_path=db_path, init_schema=True) as store:
        global_priority_summary = fetch_all(
            store,
            f"""
            SELECT
                monitor_priority_code,
                COUNT(*) AS enterprise_count
            FROM v_enterprise_caseboard
            GROUP BY monitor_priority_code
            ORDER BY {build_priority_case(priority_order, "monitor_priority_code")}, monitor_priority_code
            """,
        )
        global_lane_summary = fetch_all(
            store,
            """
            SELECT
                primary_policy_lane_code,
                COUNT(*) AS enterprise_count
            FROM v_enterprise_policy_queue
            GROUP BY primary_policy_lane_code
            ORDER BY enterprise_count DESC, primary_policy_lane_code
            """,
        )
        global_behavior_summary = fetch_all(
            store,
            """
            SELECT
                behavior_tag_code,
                COUNT(DISTINCT ma_so_dn) AS enterprise_count
            FROM v_enterprise_behavior_tags
            GROUP BY behavior_tag_code
            ORDER BY enterprise_count DESC, behavior_tag_code
            LIMIT ?
            """,
            (global_behavior_summary_limit,),
        )
        overall_operating_totals = fetch_all(
            store,
            """
            SELECT
                COUNT(*) AS enterprise_count,
                COALESCE(SUM(pending_review_action_count), 0) AS pending_review_action_total,
                COALESCE(SUM(queued_action_count), 0) AS queued_action_total
            FROM v_enterprise_caseboard
            """,
        )[0]

        where_sql, filter_params = build_filter_sql(
            priorities=priorities,
            lanes=lanes,
            msdns=msdns,
            alias="ecb",
        )
        priority_case = build_priority_case(priority_order, "ecb.monitor_priority_code")

        selected_caseboard = fetch_all(
            store,
            f"""
            SELECT
                ecb.company_id,
                ecb.bhs_code,
                ecb.ma_so_dn,
                ecb.ten_dn,
                ecb.trang_thai_doanh_nghiep,
                ecb.trang_thai_hau_kiem,
                ecb.trang_thai_khoa,
                ecb.current_warning_count,
                ecb.current_violation_count,
                ecb.current_revocation_count,
                ecb.current_standardization_count,
                ecb.history_log_count,
                ecb.pending_review_action_count,
                ecb.queued_action_count,
                ecb.monitor_priority_code,
                ecb.behavior_complexity_code,
                ecb.primary_policy_lane_code
            FROM v_enterprise_caseboard ecb
            {where_sql}
            ORDER BY {priority_case}, ecb.ma_so_dn
            LIMIT ?
            """,
            tuple([*filter_params, limit]),
        )

        selected_policy_queue: list[dict[str, Any]] = []
        if include_policy_queue:
            policy_where_sql, policy_params = build_filter_sql(
                priorities=priorities,
                lanes=lanes,
                msdns=msdns,
                alias="epq",
            )
            policy_priority_case = build_priority_case(priority_order, "epq.monitor_priority_code")
            selected_policy_queue = fetch_all(
                store,
                f"""
                SELECT
                    epq.company_id,
                    epq.bhs_code,
                    epq.ma_so_dn,
                    epq.ten_dn,
                    epq.primary_policy_lane_code,
                    epq.policy_action_label,
                    epq.suggested_review_frequency_code,
                    epq.recommended_next_step,
                    epq.monitor_priority_code,
                    epq.behavior_complexity_code
                FROM v_enterprise_policy_queue epq
                {policy_where_sql}
                ORDER BY {policy_priority_case}, epq.ma_so_dn
                LIMIT ?
                """,
                tuple([*policy_params, limit]),
            )

        selected_behavior_rows: list[dict[str, Any]] = []
        behavior_group_rows: list[dict[str, str]] = []
        if include_behavior_tags:
            behavior_where_sql, behavior_params = build_filter_sql(
                priorities=priorities,
                lanes=lanes,
                msdns=msdns,
                alias="ecb",
            )
            selected_behavior_rows = fetch_all(
                store,
                f"""
                SELECT
                    ebt.company_id,
                    ebt.bhs_code,
                    ebt.ma_so_dn,
                    ebt.ten_dn,
                    ebt.behavior_tag_code,
                    ebt.behavior_tag_label,
                    ebt.suggested_policy_lane_code,
                    ebt.tag_priority_score
                FROM v_enterprise_behavior_tags ebt
                INNER JOIN v_enterprise_caseboard ecb
                    ON ecb.company_id = ebt.company_id
                {behavior_where_sql}
                ORDER BY
                    {priority_case},
                    ebt.ma_so_dn,
                    ebt.tag_priority_score DESC,
                    ebt.behavior_tag_code
                """,
                tuple(behavior_params),
            )
            selected_caseboard_msdns = {
                clean_text(row.get("ma_so_dn"))
                for row in selected_caseboard
                if clean_text(row.get("ma_so_dn"))
            }
            behavior_group_rows = build_behavior_rows(
                [
                    row
                    for row in selected_behavior_rows
                    if clean_text(row.get("ma_so_dn")) in selected_caseboard_msdns
                ],
                tag_limit_per_enterprise=tag_limit_per_enterprise,
            )

    scope_root_code = build_scope_root_code(msdns)
    work_stage = build_work_ref(
        scope_root_code=scope_root_code,
        lane_code="LANE_2A",
        step_code="STEP_2A_05",
        checkpoint_code="surveillance_review_completed",
    )
    lane_step_plan = build_lane_step_plan(scope_root_code=scope_root_code, lane_code="LANE_2A")
    selected_case_refs = build_selected_case_refs(selected_caseboard)

    return {
        "db_path": str(db_path.resolve()),
        "config_path": "config/operations/operations_user_config.json",
        "output_format": output_format,
        "work_stage": work_stage,
        "lane_step_plan": lane_step_plan,
        "filters": {
            "priorities": priorities,
            "lanes": lanes,
            "ma_so_dn": msdns,
            "limit": limit,
        },
        "rule_note": (
            "Lane nay chi doc current/history/workflow derive views. "
            "Khong ghi de len raw/current/history goc."
        ),
        "overall_operating_totals": overall_operating_totals,
        "global_priority_summary": global_priority_summary,
        "global_lane_summary": global_lane_summary,
        "global_behavior_summary": global_behavior_summary,
        "selected_caseboard": selected_caseboard,
        "selected_case_refs": selected_case_refs,
        "selected_policy_queue": selected_policy_queue,
        "selected_behavior_groups": behavior_group_rows,
    }


def render_text(review: dict[str, Any]) -> str:
    filters = review["filters"]
    priorities = filters.get("priorities") or ["all"]
    lanes = filters.get("lanes") or ["all"]
    msdns = filters.get("ma_so_dn") or ["all"]
    totals = review["overall_operating_totals"]
    work_stage = review["work_stage"]

    lines = [
        "==============================================",
        "  ENTERPRISE OPERATIONS REVIEW",
        "==============================================",
        f"DB path: {review['db_path']}",
        f"Config:  {review['config_path']}",
        f"Rule:    {review['rule_note']}",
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
    for step_ref in review["lane_step_plan"]:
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
            "Selection",
            f"- priority filter: {', '.join(priorities)}",
            f"- lane filter: {', '.join(lanes)}",
            f"- ma_so_dn filter: {', '.join(msdns)}",
            f"- limit: {filters['limit']}",
            "",
            "Operating totals",
            f"- enterprise_count: {totals.get('enterprise_count', 0)}",
            f"- pending_review_action_total: {totals.get('pending_review_action_total', 0)}",
            f"- queued_action_total: {totals.get('queued_action_total', 0)}",
            "",
            "[1] Priority summary (Tong quan muc uu tien)",
            render_table(
                review["global_priority_summary"],
                [
                    ("monitor_priority_code", "Priority", 12),
                    ("enterprise_count", "Enterprises", 12),
                ],
            ),
            "",
            "[2] Policy lane summary (Tong quan lane chinh sach)",
            render_table(
                review["global_lane_summary"],
                [
                    ("primary_policy_lane_code", "Policy lane", 26),
                    ("enterprise_count", "Enterprises", 12),
                ],
            ),
            "",
            "[3] Behavior summary (Tong quan nhom hanh vi)",
            render_table(
                review["global_behavior_summary"],
                [
                    ("behavior_tag_code", "Behavior tag", 30),
                    ("enterprise_count", "Enterprises", 12),
                ],
            ),
            "",
            "[4] Selected caseboard (Bang dieu hanh duoc chon)",
            render_table(
                review["selected_caseboard"],
                [
                    ("ma_so_dn", "MSDN", 12),
                    ("monitor_priority_code", "Priority", 8),
                    ("primary_policy_lane_code", "Lane", 24),
                    ("trang_thai_khoa", "Khoa", 8),
                    ("trang_thai_hau_kiem", "Hau kiem", 26),
                    ("current_warning_count", "WR", 4),
                    ("current_violation_count", "VIO", 4),
                    ("current_revocation_count", "REVO", 4),
                    ("pending_review_action_count", "Pend", 4),
                    ("queued_action_count", "Queue", 5),
                    ("ten_dn", "Ten doanh nghiep", 44),
                ],
            ),
        ]
    )

    if review["selected_case_refs"]:
        lines.extend(["", "[4A] Selected case work refs"])
        for row in review["selected_case_refs"]:
            lines.append(
                "- "
                + " | ".join(
                    [
                        f"ma_so_dn={row['ma_so_dn']}",
                        f"current_ref={row['current_work_ref_short']}",
                        f"next_decision_ref={row['next_work_ref_short']}",
                    ]
                )
            )

    if review["selected_policy_queue"]:
        lines.extend(
            [
                "",
                "[5] Selected policy queue (Hang doi chinh sach duoc chon)",
                render_table(
                    review["selected_policy_queue"],
                    [
                        ("ma_so_dn", "MSDN", 12),
                        ("primary_policy_lane_code", "Lane", 24),
                        ("suggested_review_frequency_code", "Freq", 8),
                        ("recommended_next_step", "Next step", 52),
                    ],
                ),
            ]
        )

    if review["selected_behavior_groups"]:
        lines.extend(
            [
                "",
                "[6] Selected behavior groups (Nhom hanh vi duoc chon)",
                render_table(
                    review["selected_behavior_groups"],
                    [
                        ("ma_so_dn", "MSDN", 12),
                        ("behavior_tags", "Behavior tags", 60),
                        ("policy_hints", "Policy hints", 48),
                    ],
                ),
            ]
        )

    lines.extend(
        [
            "",
            "Next operating rule",
            "- review caseboard truoc",
            "- doc policy queue de biet lane phai vao",
            "- neu can thao tac, moi di tiep sang Phase 2 add/remove queue",
        ]
    )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    config = load_operations_user_config()
    review_config = config.get("review", {})

    parser = argparse.ArgumentParser(
        description="Focused enterprise operations review for caseboard/policy lanes."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=int(review_config.get("default_limit", 15) or 15),
        help="Max selected enterprise rows to show.",
    )
    parser.add_argument(
        "--priority",
        default=",".join(review_config.get("default_priority_filter", [])),
        help="Comma-separated priority filter. Example: critical,high",
    )
    parser.add_argument(
        "--lane",
        default=",".join(review_config.get("default_lane_filter", [])),
        help="Comma-separated policy lane filter. Example: lock_control,warning_watch",
    )
    parser.add_argument(
        "--ma-so-dn",
        default="",
        help="Comma-separated enterprise registration codes.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default=clean_text(review_config.get("default_output_format", "text")).lower() or "text",
        help="Output format.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    review = build_review(
        limit=max(1, int(args.limit)),
        priorities=[item.lower() for item in parse_csv_list(args.priority)],
        lanes=[item.lower() for item in parse_csv_list(args.lane)],
        msdns=parse_csv_list(args.ma_so_dn),
        output_format=args.format,
    )
    if args.format == "json":
        print(json.dumps(review, ensure_ascii=False, indent=2))
    else:
        print(render_text(review))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
