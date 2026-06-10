"""Canonical work reference helpers for BHS phase/lane/step identity."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

PHASE_CATALOG = {
    "PHASE_0": "Foundation and Config",
    "PHASE_1": "Latest Lookup and Scrape",
    "PHASE_2": "Decision and Submit Workflow",
    "PHASE_3": "Export and Reporting",
    "PHASE_4": "Backup and Portability",
    "PHASE_5": "Monitor and Collector",
}

PHASE_LABEL_CATALOG = {
    "PHASE_0": {"code": "FDN", "label": "foundation"},
    "PHASE_1": {"code": "SC", "label": "scrape"},
    "PHASE_2": {"code": "SUB", "label": "submit"},
    "PHASE_3": {"code": "EXP", "label": "export"},
    "PHASE_4": {"code": "BKP", "label": "backup"},
    "PHASE_5": {"code": "MON", "label": "monitor"},
}


LANE_CATALOG = {
    "LANE_0A": {"phase_code": "PHASE_0", "lane_name": "env-config"},
    "LANE_0B": {"phase_code": "PHASE_0", "lane_name": "sqlite-init"},
    "LANE_0C": {"phase_code": "PHASE_0", "lane_name": "quality-cleanup"},
    "LANE_1A": {"phase_code": "PHASE_1", "lane_name": "portal-lookup"},
    "LANE_1B": {"phase_code": "PHASE_1", "lane_name": "detail-scrape"},
    "LANE_1C": {"phase_code": "PHASE_1", "lane_name": "sqlite-sync"},
    "LANE_1D": {"phase_code": "PHASE_1", "lane_name": "sqlite-review"},
    "LANE_2A": {"phase_code": "PHASE_2", "lane_name": "surveillance-policy-review"},
    "LANE_2B": {"phase_code": "PHASE_2", "lane_name": "single-enterprise-decision-card"},
    "LANE_2C": {"phase_code": "PHASE_2", "lane_name": "submit-queue-review"},
    "LANE_2D": {"phase_code": "PHASE_2", "lane_name": "add-insert"},
    "LANE_2E": {"phase_code": "PHASE_2", "lane_name": "remove-delete"},
    "LANE_2F": {"phase_code": "PHASE_2", "lane_name": "status-change"},
    "LANE_2G": {"phase_code": "PHASE_2", "lane_name": "live-submit-writeback"},
    "LANE_3A": {"phase_code": "PHASE_3", "lane_name": "enterprise-export"},
    "LANE_3B": {"phase_code": "PHASE_3", "lane_name": "office-bundle"},
    "LANE_4A": {"phase_code": "PHASE_4", "lane_name": "scheduled-backup"},
    "LANE_4B": {"phase_code": "PHASE_4", "lane_name": "portable-bundle"},
    "LANE_5A": {"phase_code": "PHASE_5", "lane_name": "runtime-monitor"},
    "LANE_5B": {"phase_code": "PHASE_5", "lane_name": "collector-analysis"},
}

LANE_LABEL_CATALOG = {
    "LANE_0A": {"code": "CFG", "label": "config"},
    "LANE_0B": {"code": "DBI", "label": "sqlite-init"},
    "LANE_0C": {"code": "QCL", "label": "quality-cleanup"},
    "LANE_1A": {"code": "LOOKUP", "label": "portal-lookup"},
    "LANE_1B": {"code": "DETAIL", "label": "detail-scrape"},
    "LANE_1C": {"code": "SYNC", "label": "sqlite-sync"},
    "LANE_1D": {"code": "RVW", "label": "sqlite-review"},
    "LANE_2A": {"code": "OPS", "label": "operations-review"},
    "LANE_2B": {"code": "CARD", "label": "decision-card"},
    "LANE_2C": {"code": "QUEUE", "label": "queue-review"},
    "LANE_2D": {"code": "ADD", "label": "add-insert"},
    "LANE_2E": {"code": "DEL", "label": "remove-delete"},
    "LANE_2F": {"code": "STAT", "label": "status-change"},
    "LANE_2G": {"code": "LIVE", "label": "live-submit-writeback"},
    "LANE_3A": {"code": "FILE", "label": "enterprise-export"},
    "LANE_3B": {"code": "OFFICE", "label": "office-bundle"},
    "LANE_4A": {"code": "BKP", "label": "scheduled-backup"},
    "LANE_4B": {"code": "PORT", "label": "portable-bundle"},
    "LANE_5A": {"code": "DASH", "label": "runtime-monitor"},
    "LANE_5B": {"code": "BOT", "label": "collector-analysis"},
}


STEP_CATALOG = {
    "LANE_2A": {
        "STEP_2A_01": "open-review",
        "STEP_2A_02": "read-priority-summary",
        "STEP_2A_03": "read-policy-lane-summary",
        "STEP_2A_04": "select-enterprise-group",
        "STEP_2A_05": "hand-off-to-decision-card-or-submit",
    },
    "LANE_2B": {
        "STEP_2B_01": "load-caseboard",
        "STEP_2B_02": "derive-lead-lane",
        "STEP_2B_03": "derive-support-lanes",
        "STEP_2B_04": "build-target-rows",
        "STEP_2B_05": "build-action-matrix",
        "STEP_2B_06": "hold-go-conclusion",
    },
    "LANE_2C": {
        "STEP_2C_01": "prepare-submit-csv",
        "STEP_2C_02": "validate-action-type",
        "STEP_2C_03": "validate-count-gate",
        "STEP_2C_04": "validate-target-locator",
        "STEP_2C_05": "create-portal-action",
        "STEP_2C_06": "review-v_submit_action_queue",
        "STEP_2C_07": "approve-or-reject",
    },
    "LANE_2D": {
        "STEP_2D_01": "choose-add-action",
        "STEP_2D_02": "review-current-counts",
        "STEP_2D_03": "draft-add-queue",
        "STEP_2D_04": "review-v_submit_add_queue",
        "STEP_2D_05": "approve-add",
    },
    "LANE_2E": {
        "STEP_2E_01": "get-target-row",
        "STEP_2E_02": "confirm-business-intent",
        "STEP_2E_03": "draft-remove-queue",
        "STEP_2E_04": "review-target-locator",
        "STEP_2E_05": "approve-remove",
    },
    "LANE_2F": {
        "STEP_2F_01": "review-current-lock-state",
        "STEP_2F_02": "confirm-business-reason",
        "STEP_2F_03": "draft-status-action",
        "STEP_2F_04": "approve-status-action",
    },
    "LANE_2G": {
        "STEP_2G_01": "open-approved-row",
        "STEP_2G_02": "portal-live-submit",
        "STEP_2G_03": "upload-evidence-if-needed",
        "STEP_2G_04": "verify-result",
        "STEP_2G_05": "write-back-current-state",
        "STEP_2G_06": "append-history-log",
    },
}


PHASE_2_ACTION_ENTRY_MAP = {
    "add_alert": ("LANE_2D", "STEP_2D_01"),
    "remove_alert": ("LANE_2E", "STEP_2E_01"),
    "add_violation_notice": ("LANE_2D", "STEP_2D_01"),
    "remove_violation_notice": ("LANE_2E", "STEP_2E_01"),
    "add_revocation_decision": ("LANE_2D", "STEP_2D_01"),
    "remove_revocation_decision": ("LANE_2E", "STEP_2E_01"),
    "add_alert_source": ("LANE_2D", "STEP_2D_01"),
    "remove_alert_source": ("LANE_2E", "STEP_2E_01"),
    "lock_business": ("LANE_2F", "STEP_2F_01"),
    "unlock_business": ("LANE_2F", "STEP_2F_01"),
}


PHASE_2_ACTION_DRAFT_MAP = {
    "add_alert": ("LANE_2D", "STEP_2D_03"),
    "add_violation_notice": ("LANE_2D", "STEP_2D_03"),
    "add_revocation_decision": ("LANE_2D", "STEP_2D_03"),
    "add_alert_source": ("LANE_2D", "STEP_2D_03"),
    "remove_alert": ("LANE_2E", "STEP_2E_03"),
    "remove_violation_notice": ("LANE_2E", "STEP_2E_03"),
    "remove_revocation_decision": ("LANE_2E", "STEP_2E_03"),
    "remove_alert_source": ("LANE_2E", "STEP_2E_03"),
    "lock_business": ("LANE_2F", "STEP_2F_03"),
    "unlock_business": ("LANE_2F", "STEP_2F_03"),
}


PHASE_2_QUEUE_CREATE_MAP = ("LANE_2C", "STEP_2C_05")
PHASE_2_QUEUE_REVIEW_MAP = ("LANE_2C", "STEP_2C_06")
PHASE_2_QUEUE_APPROVAL_MAP = ("LANE_2C", "STEP_2C_07")


DECISION_STATUS_ENTRY_MAP = {
    "hold_before_live_submit": ("LANE_2F", "STEP_2F_01"),
    "clear_backlog_first": ("LANE_2C", "STEP_2C_06"),
    "execute_ready_queue": ("LANE_2G", "STEP_2G_01"),
    "draft_queue_candidate": ("LANE_2C", "STEP_2C_01"),
}


@dataclass(frozen=True)
class WorkRef:
    scope_root_code: str
    scope_root_label: str
    phase_code: str
    phase_name: str
    lane_code: str
    lane_name: str
    step_code: str
    step_name: str
    phase_label_code: str
    phase_label_name: str
    lane_label_code: str
    lane_label_name: str
    step_label_code: str
    step_label_name: str
    checkpoint_code: str
    phase_ref_code: str
    lane_ref_code: str
    step_ref_code: str
    work_ref_code: str
    work_ref_short: str
    work_ref_tech_short: str
    work_ref_user_code: str
    work_ref_user_short: str
    root_branch_leaf_path: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_msdn(ma_so_dn: str) -> str:
    text = clean_text(ma_so_dn)
    digits_only = "".join(ch for ch in text if ch.isdigit())
    return digits_only or text.upper()


def build_case_root_code(ma_so_dn: str) -> str:
    normalized = normalize_msdn(ma_so_dn)
    return f"BHS_{normalized}" if normalized else "BHS_UNKNOWN"


def build_scope_root_code(msdns: list[str]) -> str:
    normalized = [normalize_msdn(item) for item in msdns if normalize_msdn(item)]
    if len(normalized) == 1:
        return build_case_root_code(normalized[0])
    if normalized:
        return f"BATCH_{len(normalized):04d}_ENTERPRISES"
    return "PORTFOLIO_ENTERPRISES"


def build_scope_root_label(scope_root_code: str) -> str:
    if scope_root_code.startswith("BHS_"):
        return f"Ho so doanh nghiep ({scope_root_code})"
    if scope_root_code.startswith("BATCH_"):
        return f"Batch enterprise review ({scope_root_code})"
    return f"Portfolio enterprise review ({scope_root_code})"


def phase_short_code(phase_code: str) -> str:
    suffix = clean_text(phase_code).split("_")[-1]
    return f"P{suffix}" if suffix else "P?"


def lane_short_code(lane_code: str) -> str:
    suffix = clean_text(lane_code).split("_")[-1]
    return f"L{suffix}" if suffix else "L?"


def step_short_code(step_code: str) -> str:
    suffix = clean_text(step_code).split("_")[-1]
    return f"S{suffix}" if suffix else "S?"


def action_short_code(action_id: int | str) -> str:
    text = clean_text(action_id)
    if not text:
        return "AUNKNOWN"
    if text.isdigit():
        return f"A{int(text):08d}"
    return f"A{text}"


def resolve_phase_code(lane_code: str) -> str:
    lane_meta = LANE_CATALOG.get(clean_text(lane_code))
    if not lane_meta:
        return "PHASE_UNKNOWN"
    return clean_text(lane_meta.get("phase_code")) or "PHASE_UNKNOWN"


def resolve_phase_name(phase_code: str) -> str:
    return PHASE_CATALOG.get(clean_text(phase_code), "Unknown Phase")


def resolve_phase_label_meta(phase_code: str) -> dict[str, str]:
    return PHASE_LABEL_CATALOG.get(
        clean_text(phase_code),
        {"code": "UNK", "label": "unknown-phase"},
    )


def resolve_lane_name(lane_code: str) -> str:
    lane_meta = LANE_CATALOG.get(clean_text(lane_code), {})
    return clean_text(lane_meta.get("lane_name")) or "unknown-lane"


def resolve_lane_label_meta(lane_code: str) -> dict[str, str]:
    return LANE_LABEL_CATALOG.get(
        clean_text(lane_code),
        {"code": "UNK", "label": "unknown-lane"},
    )


def resolve_step_name(lane_code: str, step_code: str) -> str:
    step_meta = STEP_CATALOG.get(clean_text(lane_code), {})
    return step_meta.get(clean_text(step_code), "unknown-step")


def build_step_label_code(step_name: str) -> str:
    text = clean_text(step_name).upper()
    if not text:
        return "UNKNOWN_STEP"
    normalized = re.sub(r"[^A-Z0-9]+", "_", text)
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    return normalized or "UNKNOWN_STEP"


def build_work_ref(
    *,
    scope_root_code: str,
    lane_code: str,
    step_code: str,
    checkpoint_code: str = "",
    scope_root_label: str | None = None,
) -> dict[str, str]:
    normalized_lane_code = clean_text(lane_code)
    normalized_step_code = clean_text(step_code)
    phase_code = resolve_phase_code(normalized_lane_code)
    phase_name = resolve_phase_name(phase_code)
    lane_name = resolve_lane_name(normalized_lane_code)
    step_name = resolve_step_name(normalized_lane_code, normalized_step_code)
    phase_label_meta = resolve_phase_label_meta(phase_code)
    lane_label_meta = resolve_lane_label_meta(normalized_lane_code)
    step_label_code = build_step_label_code(step_name)
    normalized_scope_root = clean_text(scope_root_code) or "UNKNOWN_SCOPE"
    normalized_scope_label = scope_root_label or build_scope_root_label(normalized_scope_root)
    phase_ref_code = f"{normalized_scope_root}__{phase_code}"
    lane_ref_code = f"{phase_ref_code}__{normalized_lane_code}"
    step_ref_code = f"{lane_ref_code}__{normalized_step_code}"
    work_ref_tech_short = " | ".join(
        [
            normalized_scope_root,
            phase_short_code(phase_code),
            lane_short_code(normalized_lane_code),
            step_short_code(normalized_step_code),
        ]
    )
    work_ref_user_code = "__".join(
        [
            normalized_scope_root,
            clean_text(phase_label_meta.get("code")) or "UNK",
            clean_text(lane_label_meta.get("code")) or "UNK",
            step_label_code,
        ]
    )
    work_ref_user_short = " | ".join(
        [
            normalized_scope_root,
            clean_text(phase_label_meta.get("code")) or "UNK",
            clean_text(lane_label_meta.get("code")) or "UNK",
            step_label_code,
        ]
    )
    return WorkRef(
        scope_root_code=normalized_scope_root,
        scope_root_label=normalized_scope_label,
        phase_code=phase_code,
        phase_name=phase_name,
        lane_code=normalized_lane_code,
        lane_name=lane_name,
        step_code=normalized_step_code,
        step_name=step_name,
        phase_label_code=clean_text(phase_label_meta.get("code")) or "UNK",
        phase_label_name=clean_text(phase_label_meta.get("label")) or "unknown-phase",
        lane_label_code=clean_text(lane_label_meta.get("code")) or "UNK",
        lane_label_name=clean_text(lane_label_meta.get("label")) or "unknown-lane",
        step_label_code=step_label_code,
        step_label_name=step_name,
        checkpoint_code=clean_text(checkpoint_code),
        phase_ref_code=phase_ref_code,
        lane_ref_code=lane_ref_code,
        step_ref_code=step_ref_code,
        work_ref_code=step_ref_code,
        work_ref_short=work_ref_user_short,
        work_ref_tech_short=work_ref_tech_short,
        work_ref_user_code=work_ref_user_code,
        work_ref_user_short=work_ref_user_short,
        root_branch_leaf_path=(
            f"ROOT[{normalized_scope_root}] -> "
            f"BRANCH[{phase_code}/{normalized_lane_code}/{clean_text(lane_label_meta.get('code')) or 'UNK'}] -> "
            f"LEAF[{normalized_step_code}/{step_label_code}]"
        ),
    ).to_dict()


def build_case_work_ref(
    *,
    ma_so_dn: str,
    lane_code: str,
    step_code: str,
    checkpoint_code: str = "",
) -> dict[str, str]:
    return build_work_ref(
        scope_root_code=build_case_root_code(ma_so_dn),
        lane_code=lane_code,
        step_code=step_code,
        checkpoint_code=checkpoint_code,
    )


def build_lane_step_plan(
    *,
    scope_root_code: str,
    lane_code: str,
) -> list[dict[str, str]]:
    step_map = STEP_CATALOG.get(clean_text(lane_code), {})
    return [
        build_work_ref(scope_root_code=scope_root_code, lane_code=lane_code, step_code=step_code)
        for step_code in step_map
    ]


def build_case_lane_step_plan(*, ma_so_dn: str, lane_code: str) -> list[dict[str, str]]:
    return build_lane_step_plan(scope_root_code=build_case_root_code(ma_so_dn), lane_code=lane_code)


def build_phase2_action_entry_ref(*, ma_so_dn: str, action_type: str) -> dict[str, str] | None:
    mapping = PHASE_2_ACTION_ENTRY_MAP.get(clean_text(action_type))
    if not mapping:
        return None
    lane_code, step_code = mapping
    return build_case_work_ref(ma_so_dn=ma_so_dn, lane_code=lane_code, step_code=step_code)


def build_phase2_action_draft_ref(*, ma_so_dn: str, action_type: str) -> dict[str, str] | None:
    mapping = PHASE_2_ACTION_DRAFT_MAP.get(clean_text(action_type))
    if not mapping:
        return None
    lane_code, step_code = mapping
    return build_case_work_ref(ma_so_dn=ma_so_dn, lane_code=lane_code, step_code=step_code)


def build_phase2_queue_create_ref(*, ma_so_dn: str) -> dict[str, str]:
    lane_code, step_code = PHASE_2_QUEUE_CREATE_MAP
    return build_case_work_ref(ma_so_dn=ma_so_dn, lane_code=lane_code, step_code=step_code)


def build_phase2_queue_review_ref(*, ma_so_dn: str) -> dict[str, str]:
    lane_code, step_code = PHASE_2_QUEUE_REVIEW_MAP
    return build_case_work_ref(ma_so_dn=ma_so_dn, lane_code=lane_code, step_code=step_code)


def build_phase2_queue_approval_ref(*, ma_so_dn: str) -> dict[str, str]:
    lane_code, step_code = PHASE_2_QUEUE_APPROVAL_MAP
    return build_case_work_ref(ma_so_dn=ma_so_dn, lane_code=lane_code, step_code=step_code)


def build_action_ref(
    *, ma_so_dn: str, lane_code: str, step_code: str, action_id: int | str
) -> dict[str, str]:
    work_ref = build_case_work_ref(ma_so_dn=ma_so_dn, lane_code=lane_code, step_code=step_code)
    action_numeric_code = clean_text(action_id)
    if action_numeric_code.isdigit():
        action_numeric_code = f"{int(action_numeric_code):08d}"
    elif not action_numeric_code:
        action_numeric_code = "UNKNOWN"
    action_code = action_short_code(action_id)
    return {
        **work_ref,
        "action_numeric_code": action_numeric_code,
        "action_code": action_code,
        "action_ref_code": f"{work_ref['work_ref_code']}__ACTION_{action_numeric_code}",
        "action_ref_short": f"{work_ref['work_ref_short']} | {action_code}",
        "action_ref_tech_short": f"{work_ref['work_ref_tech_short']} | {action_code}",
        "action_ref_user_short": f"{work_ref['work_ref_user_short']} | {action_code}",
    }


def build_phase2_queue_action_bundle(
    *,
    ma_so_dn: str,
    action_type: str,
    action_id: int | str,
) -> dict[str, dict[str, str]] | None:
    queue_review_ref = build_phase2_queue_create_ref(ma_so_dn=ma_so_dn)
    action_entry_ref = build_phase2_action_entry_ref(ma_so_dn=ma_so_dn, action_type=action_type)
    action_draft_ref = build_phase2_action_draft_ref(ma_so_dn=ma_so_dn, action_type=action_type)
    if action_entry_ref is None or action_draft_ref is None:
        return None
    action_ref = build_action_ref(
        ma_so_dn=ma_so_dn,
        lane_code=action_draft_ref["lane_code"],
        step_code=action_draft_ref["step_code"],
        action_id=action_id,
    )
    return {
        "queue_review_ref": queue_review_ref,
        "action_entry_ref": action_entry_ref,
        "action_draft_ref": action_draft_ref,
        "action_ref": action_ref,
    }


def build_decision_status_entry_ref(
    *,
    ma_so_dn: str,
    decision_status_code: str,
) -> dict[str, str] | None:
    mapping = DECISION_STATUS_ENTRY_MAP.get(clean_text(decision_status_code))
    if not mapping:
        return None
    lane_code, step_code = mapping
    return build_case_work_ref(ma_so_dn=ma_so_dn, lane_code=lane_code, step_code=step_code)
