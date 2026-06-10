"""Controlled real ADD_WR submit + post-submit verify for RESULT_VERIFY_GATE.

Safety-first design:
- processes one queued ADD_WR action at a time;
- emits trace/checkpoint to SQLite and runtime artifacts;
- keeps live write explicit via --allow-live-submit;
- updates queue action status to submitted_verified only when post-submit checks pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from portal_bulk_lookup_worker import PortalBulkLookupWorker
from portal_config import load_portal_config
from portal_open_add_wr_mapper import find_result_table_matching_code, parse_attachment_id
from config.output_settings import runtime_output_dir
from sqlite_store import SQLiteStore, clean_text, json_text

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("Playwright is not installed. Run setup.bat first.") from exc

DEFAULT_SELECTOR_CONFIG = Path("config/portal/submit_add_selectors.json")
DEFAULT_RUN_ROOT = runtime_output_dir("portal_submit_add_wr_controlled_verify")
DEFAULT_HOLD_SECONDS = 20.0
VPN_CONFIRM_TOKEN = "VPN_OK"


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def ensure_vpn_gate(*, vpn_confirmed_flag: bool) -> dict[str, Any]:
    if vpn_confirmed_flag:
        return {
            "confirmed": True,
            "confirm_source": "cli_flag",
            "confirm_token": "passed_by_flag",
            "checked_at_utc": utc_now_iso(),
            "message": "VPN gate confirmed via --vpn-confirmed.",
        }

    print("")
    print("[VPN-GATE] TRUOC KHI SUBMIT THAT (LIVE SUBMIT)")
    print("[VPN-GATE] Vui long dam bao VPN da BAT va ket noi portal on dinh.")
    print(f"[VPN-GATE] Nhap EXACT {VPN_CONFIRM_TOKEN} de tiep tuc:")
    answer = clean_text(input("> ")).upper() if sys.stdin.isatty() else ""
    confirmed = answer == VPN_CONFIRM_TOKEN
    if not confirmed:
        raise RuntimeError(
            f"VPN gate not confirmed. Please enable VPN and type {VPN_CONFIRM_TOKEN}."
        )
    return {
        "confirmed": True,
        "confirm_source": "interactive_prompt",
        "confirm_token": answer,
        "checked_at_utc": utc_now_iso(),
        "message": "VPN gate confirmed by user prompt.",
    }


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Config root must be object: {path}")
    return payload


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def save_page_artifacts(page: Any, run_dir: Path, prefix: str) -> dict[str, str]:
    screenshot = run_dir / f"{prefix}.png"
    html = run_dir / f"{prefix}.html"
    output: dict[str, str] = {}
    try:
        page.screenshot(path=str(screenshot), full_page=True, timeout=10000)
        output["screenshot"] = str(screenshot)
    except Exception as exc:  # noqa: BLE001
        output["screenshot_error"] = clean_text(str(exc))
    try:
        html.write_text(page.content(), encoding="utf-8")
        output["html"] = str(html)
    except Exception as exc:  # noqa: BLE001
        output["html_error"] = clean_text(str(exc))
    return output


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", errors="ignore")).hexdigest()


def fetch_target_add_wr_action(
    store: SQLiteStore,
    *,
    portal_action_id: int | None,
    action_ref: str,
) -> dict[str, Any]:
    if portal_action_id is not None:
        row = store.conn.execute(
            """
            SELECT *
            FROM v_submit_add_wr_queue
            WHERE portal_action_id = ?
            """,
            (int(portal_action_id),),
        ).fetchone()
    elif clean_text(action_ref):
        row = store.conn.execute(
            """
            SELECT *
            FROM v_submit_add_wr_queue
            WHERE action_ref = ?
            """,
            (clean_text(action_ref),),
        ).fetchone()
    else:
        row = store.conn.execute("""
            SELECT *
            FROM v_submit_add_wr_queue
            WHERE add_queue_stage = 'ready_for_live_submit'
              AND submit_ready_flag = 1
              AND count_rule_pass_flag = 1
              AND draft_status = 'reviewed'
              AND governance_status IN ('approved', 'auto_approved')
            ORDER BY created_at DESC, portal_action_id DESC
            LIMIT 1
            """).fetchone()
    if row is None:
        raise LookupError("No ADD_WR action found for controlled verify run.")
    return dict(row)


def parse_payload(row: dict[str, Any]) -> dict[str, Any]:
    wrapper = json.loads(row.get("payload_json") or "{}")
    payload = wrapper.get("payload")
    if not isinstance(payload, dict):
        payload = {}
    option_payload = payload.get("option_variant_payload")
    if not isinstance(option_payload, dict):
        option_payload = {}
    text_trace = payload.get("text_input_trace")
    if not isinstance(text_trace, dict):
        text_trace = {}
    review_gate = payload.get("text_input_review_gate")
    if not isinstance(review_gate, dict):
        review_gate = {}
    evidence_map = wrapper.get("evidence_files_by_row_map")
    if not isinstance(evidence_map, list):
        evidence_map = payload.get("evidence_files_by_row_map")
    if not isinstance(evidence_map, list):
        evidence_map = []
    return {
        "wrapper": wrapper,
        "payload": payload,
        "option_payload": option_payload,
        "text_trace": text_trace,
        "review_gate": review_gate,
        "evidence_map": evidence_map,
    }


def find_add_wr_lane(selector_config: dict[str, Any]) -> dict[str, Any]:
    lane = (selector_config.get("lanes") or {}).get("ADD_WR") or {}
    if not isinstance(lane, dict):
        raise ValueError("ADD_WR lane config is missing.")
    selectors = lane.get("selectors")
    if not isinstance(selectors, dict):
        raise ValueError("ADD_WR selectors config is missing.")
    lane["selectors"] = selectors
    return lane


def get_selector(selectors: dict[str, Any], key: str, *, required: bool = True) -> str:
    meta = selectors.get(key) or {}
    if not isinstance(meta, dict):
        meta = {}
    selector = clean_text(meta.get("selector"))
    if required and not selector:
        raise ValueError(f"Missing selector for {key}.")
    return selector


def expected_required_fields_for_option(selectors: dict[str, Any], option_value: str) -> list[str]:
    variants_meta = selectors.get("warning_case_option_variants")
    if not isinstance(variants_meta, dict):
        return []
    variants = variants_meta.get("variants")
    if not isinstance(variants, list):
        return []
    for item in variants:
        if not isinstance(item, dict):
            continue
        if clean_text(item.get("option_value")) == option_value:
            fields = item.get("required_visible_fields") or []
            return [clean_text(field) for field in fields if clean_text(field)]
    return []


def preflight_validate(
    action: dict[str, Any],
    payload_bundle: dict[str, Any],
    selectors: dict[str, Any],
) -> dict[str, Any]:
    errors: list[str] = []
    option_payload = payload_bundle["option_payload"]
    text_trace = payload_bundle["text_trace"]
    review_gate = payload_bundle["review_gate"]
    evidence_map = payload_bundle["evidence_map"]

    option_value = clean_text(option_payload.get("warning_case_option_value"))
    if not option_value:
        errors.append("Missing option value: warning_case_option_value.")

    required_option_fields = expected_required_fields_for_option(selectors, option_value)
    required_field_values: dict[str, str] = {}
    field_map = {
        "REV_REASON_TYPE_ID": option_value,
        "START_DATE": clean_text(option_payload.get("warning_start_date")),
        "END_DATE": clean_text(option_payload.get("warning_end_date")),
        "ALERT_DATE": clean_text(option_payload.get("warning_alert_date")),
        "REASON_REMOVAL": clean_text(option_payload.get("warning_reason_removal")),
        "SOURCE_VIOLATION": clean_text(option_payload.get("warning_source_violation")),
        "DECISION_VIOLATION": clean_text(option_payload.get("warning_decision_violation")),
        "RECEIVED_VIOLATION": clean_text(option_payload.get("warning_received_violation")),
    }
    for field_name in required_option_fields:
        value = clean_text(field_map.get(field_name))
        required_field_values[field_name] = value
        if not value:
            errors.append(f"Required option field is empty: {field_name}.")

    review_confirmed = bool(review_gate.get("review_confirmed"))
    if not review_confirmed:
        errors.append("TEXT_INPUT_REVIEW_GATE is not confirmed.")

    evidence_checks: list[dict[str, Any]] = []
    for row_item in evidence_map:
        if not isinstance(row_item, dict):
            continue
        row_code = clean_text(row_item.get("row_code")).upper()
        file_paths = row_item.get("file_paths") or []
        if not row_code:
            errors.append("Evidence map row_code is empty.")
            continue
        for file_path in file_paths:
            file_text = clean_text(file_path)
            resolved = (Path.cwd() / file_text).resolve() if file_text else Path("")
            exists = resolved.exists() and resolved.is_file()
            evidence_checks.append(
                {
                    "row_code": row_code,
                    "file_path": file_text,
                    "resolved_path": str(resolved) if file_text else "",
                    "exists": exists,
                }
            )
            if not exists:
                errors.append(f"Evidence file missing: {row_code} -> {file_text}")

    expected_delta = int(action.get("expected_warning_count_after") or 0) - int(
        action.get("reviewed_warning_count_current") or 0
    )

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "option_value": option_value,
        "required_option_fields": required_option_fields,
        "required_field_values": required_field_values,
        "text_trace_ref": clean_text(text_trace.get("text_input_trace_ref")),
        "review_confirmed": review_confirmed,
        "evidence_checks": evidence_checks,
        "expected_warning_delta": expected_delta,
    }


def get_warning_table_snapshot(page: Any, row_selector: str) -> dict[str, Any]:
    rows = page.locator(row_selector)
    row_count = rows.count()
    row_texts: list[str] = []
    for index in range(row_count):
        try:
            row_texts.append(normalize_text(rows.nth(index).inner_text()))
        except Exception:  # noqa: BLE001 - keep snapshot robust
            row_texts.append("")
    table_text = "\n".join(row_texts)
    return {
        "row_selector": row_selector,
        "row_count": row_count,
        "table_text_hash": sha256_text(table_text),
        "table_text_preview": table_text[:2000],
    }


def fill_text_field(
    page: Any,
    selector: str,
    value: str,
    *,
    field_name: str,
    required: bool = False,
) -> dict[str, Any]:
    text = clean_text(value)
    if not text:
        return {
            "field_name": field_name,
            "selector": selector,
            "required": required,
            "status": "skipped_empty",
            "value_preview": "",
        }

    target = page.locator(selector).first
    if target.count() <= 0:
        if required:
            raise RuntimeError(f"Required input field not found: {field_name} ({selector})")
        return {
            "field_name": field_name,
            "selector": selector,
            "required": required,
            "status": "selector_not_found",
            "value_preview": text[:120],
        }

    input_type = clean_text(
        page.evaluate(
            """selector => {
                const el = document.querySelector(selector);
                return el ? (el.getAttribute('type') || '') : '';
            }""",
            selector,
        )
    ).lower()
    is_date_like = input_type in {"date", "datetime", "datetime-local"} or (
        "date" in field_name.lower()
    )

    candidate_values = [text]
    match = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", text)
    if match and is_date_like:
        day = int(match.group(1))
        month = int(match.group(2))
        year = int(match.group(3))
        candidate_values.extend(
            [
                f"{year:04d}-{month:02d}-{day:02d}",
                f"{year:04d}-{month:02d}-{day:02d}T00:00",
                f"{year:04d}-{month:02d}-{day:02d}T00:00:00",
                f"{month:02d}/{day:02d}/{year:04d}",
            ]
        )
    dedup_candidates: list[str] = []
    for candidate in candidate_values:
        token = clean_text(candidate)
        if token and token not in dedup_candidates:
            dedup_candidates.append(token)

    target.wait_for(state="visible", timeout=12000)

    def _read_value() -> str:
        try:
            return clean_text(target.input_value(timeout=2000))
        except Exception:  # noqa: BLE001
            return clean_text(
                page.evaluate(
                    """selector => {
                        const el = document.querySelector(selector);
                        return el ? (el.value || '') : '';
                    }""",
                    selector,
                )
            )

    def _apply_candidate(candidate: str) -> str:
        target.click(timeout=6000)
        target.press("Control+A")
        target.fill("", timeout=8000)
        target.type(candidate, delay=20)
        target.dispatch_event("change")
        target.dispatch_event("blur")
        page.wait_for_timeout(150)
        current = _read_value()
        if current:
            return current

        page.evaluate(
            """payload => {
                const el = document.querySelector(payload.selector);
                if (!el) return false;
                el.value = payload.value;
                el.setAttribute('value', payload.value);
                el.dispatchEvent(new Event('input', { bubbles: true }));
                el.dispatchEvent(new Event('change', { bubbles: true }));
                el.dispatchEvent(new Event('blur', { bubbles: true }));
                return true;
            }""",
            {"selector": selector, "value": candidate},
        )
        page.wait_for_timeout(150)
        return _read_value()

    selected_candidate = ""
    current_value = ""
    attempts: list[dict[str, str]] = []
    for candidate in dedup_candidates:
        current_value = _apply_candidate(candidate)
        attempts.append(
            {
                "candidate": candidate,
                "value_after_apply": current_value,
            }
        )
        if is_date_like:
            if clean_text(current_value):
                selected_candidate = candidate
                break
        elif current_value == candidate:
            selected_candidate = candidate
            break

    if required and not clean_text(current_value):
        raise RuntimeError(f"Required input field did not persist value: {field_name} ({selector})")
    return {
        "field_name": field_name,
        "selector": selector,
        "required": required,
        "input_type": input_type,
        "is_date_like": is_date_like,
        "status": "filled" if clean_text(current_value) else "filled_unverified",
        "value_preview": text[:120],
        "selected_candidate": selected_candidate[:120],
        "verified_value_preview": current_value[:120],
        "attempts": attempts[:5],
    }


def capture_field_state(page: Any, field_selector_map: dict[str, str]) -> list[dict[str, Any]]:
    states: list[dict[str, Any]] = []
    for field_name, selector in field_selector_map.items():
        snapshot = page.evaluate(
            """payload => {
                const el = document.querySelector(payload.selector);
                if (!el) {
                    return {
                        field_name: payload.field_name,
                        selector: payload.selector,
                        found: false,
                        type: '',
                        value_property: '',
                        value_attribute: '',
                    };
                }
                return {
                    field_name: payload.field_name,
                    selector: payload.selector,
                    found: true,
                    type: (el.getAttribute('type') || '').toLowerCase(),
                    value_property: el.value || '',
                    value_attribute: el.getAttribute('value') || '',
                };
            }""",
            {"field_name": field_name, "selector": selector},
        )
        states.append(snapshot)
    return states


def upload_files_for_row(
    page: Any,
    *,
    row_code: str,
    row_meta: dict[str, Any],
    file_paths: list[str],
) -> dict[str, Any]:
    count_selector = clean_text(row_meta.get("count_input_selector"))
    anchor_selector = clean_text(row_meta.get("upload_anchor_selector"))
    file_input_selector = clean_text(row_meta.get("upload_file_input_selector")) or "#UploadedFiles"
    confirm_selector = clean_text(row_meta.get("upload_confirm_button_selector")) or "#Submit_btn"
    close_selector = clean_text(row_meta.get("upload_close_button_selector")) or "#Cancel_btn"

    resolved_files = []
    for file_path in file_paths:
        resolved = (Path.cwd() / clean_text(file_path)).resolve()
        resolved_files.append(str(resolved))

    if count_selector:
        count_input = page.locator(count_selector).first
        if count_input.count():
            count_input.click(timeout=8000)
            count_input.fill("", timeout=8000)
            count_input.fill(str(len(resolved_files)), timeout=8000)

    anchor = page.locator(anchor_selector).first if anchor_selector else page.locator("a").first
    if anchor.count() <= 0:
        attachment_id = parse_attachment_id(row_code)
        fallback_selector = f'a[data-ajax-success*="multipleFiles_addMode({attachment_id}"]'
        anchor = page.locator(fallback_selector).first
    if anchor.count() <= 0:
        raise RuntimeError(f"Upload anchor not found for row: {row_code}")
    anchor.click(timeout=12000)
    page.wait_for_timeout(1200)

    file_input = page.locator(file_input_selector).first
    if file_input.count() <= 0:
        raise RuntimeError(f"Upload file input not found for row: {row_code}")
    file_input.set_input_files(resolved_files, timeout=12000)

    confirm_btn = page.locator(confirm_selector).first
    if confirm_btn.count() <= 0:
        raise RuntimeError(f"Upload confirm button not found for row: {row_code}")
    confirm_btn.click(timeout=12000)
    page.wait_for_timeout(1600)

    close_btn = page.locator(close_selector).first
    close_mode = "not_required"
    if close_btn.count():
        try:
            close_btn.click(timeout=5000)
            close_mode = "close_clicked"
        except Exception:  # noqa: BLE001
            close_mode = "close_failed"
    page.wait_for_timeout(600)

    return {
        "row_code": row_code,
        "uploaded_files": resolved_files,
        "close_mode": close_mode,
    }


def enterprise_id_from_url(url: str) -> str:
    text = clean_text(url)
    patterns = [r"/EntWarning/Create/(\d+)", r"/Home/DetailEnt/(\d+)"]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return clean_text(match.group(1))
    return ""


def classify_failure(error_message: str) -> tuple[str, str]:
    token = clean_text(error_message).lower()
    if "vpn gate not confirmed" in token:
        return "submit_add_wr_controlled_verify_vpn_gate_not_confirmed", "retry_later"
    if "page.screenshot" in token:
        return "submit_add_wr_controlled_verify_artifact_capture_failed", "retry_later"
    if "locator.click" in token or "scheduled navigations" in token:
        return "submit_add_wr_controlled_verify_submit_click_timeout_failed", "retry_later"
    if any(
        item in token
        for item in (
            "timed out",
            "timeout",
            "err_connection",
            "connection refused",
            "connection reset",
            "connection timed out",
        )
    ):
        return "submit_add_wr_controlled_verify_network_failed", "retry_later"
    if "no matching rows" in token:
        return "submit_add_wr_controlled_verify_search_no_match_failed", "retry_later"
    if "preflight failed" in token:
        return "submit_add_wr_controlled_verify_preflight_failed", "verification_failed"
    return "submit_add_wr_controlled_verify_failed", "portal_failed"


def insert_action_log(
    store: SQLiteStore,
    *,
    portal_action_id: int,
    root_ref: str,
    parent_ref: str,
    lineage_path: str,
    step_name: str,
    status: str,
    message: str,
    context: dict[str, Any],
    latency_ms: int = 0,
) -> None:
    log_level = "info" if status in {"success", "submitted", "verified"} else "warning"
    store.conn.execute(
        """
        INSERT INTO portal_action_logs (
            portal_action_id,
            log_level,
            step_name,
            message,
            context_json,
            latency_ms,
            root_ref,
            parent_ref,
            lineage_path
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            portal_action_id,
            log_level,
            step_name,
            message,
            json_text(context),
            int(latency_ms),
            root_ref,
            parent_ref,
            lineage_path,
        ),
    )


def insert_checkpoint(
    store: SQLiteStore,
    *,
    checkpoint_name: str,
    status: str,
    company_id: int,
    portal_action_id: int,
    state_json: dict[str, Any],
    fallback_json: dict[str, Any],
    root_ref: str,
    parent_ref: str,
    lineage_path: str,
) -> None:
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
            checkpoint_name,
            status,
            company_id,
            portal_action_id,
            json_text(state_json),
            json_text(fallback_json),
            root_ref,
            parent_ref,
            lineage_path,
        ),
    )


def mark_evidence_uploaded(
    store: SQLiteStore,
    *,
    portal_action_id: int,
    upload_results: list[dict[str, Any]],
) -> None:
    now_text = utc_now_iso()
    upload_by_resolved: dict[str, dict[str, Any]] = {}
    for item in upload_results:
        row_code = clean_text(item.get("row_code")).upper()
        for file_path in item.get("uploaded_files") or []:
            resolved = clean_text(file_path)
            upload_by_resolved[resolved] = {"row_code": row_code}

    evidence_rows = store.conn.execute(
        """
        SELECT id, file_path, portal_response_json
        FROM portal_evidence_uploads
        WHERE portal_action_id = ?
        """,
        (portal_action_id,),
    ).fetchall()
    for row in evidence_rows:
        evidence_id = int(row["id"])
        file_path = clean_text(row["file_path"])
        resolved = (Path.cwd() / file_path).resolve()
        mapped = upload_by_resolved.get(str(resolved))
        if mapped is None:
            continue
        response_payload = json.loads(row["portal_response_json"] or "{}")
        response_payload["live_upload_status"] = "uploaded"
        response_payload["live_upload_checked_at"] = now_text
        response_payload["attachment_row_code"] = clean_text(mapped.get("row_code")).upper()
        store.conn.execute(
            """
            UPDATE portal_evidence_uploads
            SET upload_status = 'uploaded',
                portal_response_json = ?,
                last_error = '',
                uploaded_at = ?,
                verified_at = ?
            WHERE id = ?
            """,
            (json_text(response_payload), now_text, now_text, evidence_id),
        )


def update_action_submit_result(
    store: SQLiteStore,
    *,
    action: dict[str, Any],
    result_status: str,
    submit_result_json: dict[str, Any],
    verification_json: dict[str, Any],
    last_error: str,
) -> None:
    if result_status not in {
        "submitted_pending_verify",
        "submitted_verified",
        "submitted_refresh_required",
        "verification_failed",
        "portal_failed",
        "retry_later",
    }:
        raise ValueError(f"Unsupported result status: {result_status}")
    now_text = utc_now_iso()
    store.conn.execute(
        """
        UPDATE portal_actions
        SET status = ?,
            submit_result_json = ?,
            verification_json = ?,
            last_error = ?,
            submitted_at = CASE
                WHEN ? IN ('submitted_pending_verify', 'submitted_verified', 'submitted_refresh_required')
                    THEN COALESCE(submitted_at, ?)
                ELSE submitted_at
            END,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            result_status,
            json_text(submit_result_json),
            json_text(verification_json),
            clean_text(last_error),
            result_status,
            now_text,
            int(action["portal_action_id"]),
        ),
    )


def maybe_confirm_result_verify_gate(
    selector_config: dict[str, Any],
    *,
    confirm_gate: bool,
    run_dir: Path,
    verification_report: dict[str, Any],
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "config_updated": False,
        "config_path": str(DEFAULT_SELECTOR_CONFIG),
        "reason": "skipped",
    }
    if not confirm_gate:
        result["reason"] = "confirm flag is off"
        return result
    lanes = selector_config.get("lanes")
    if not isinstance(lanes, dict):
        result["reason"] = "lanes missing in selector config"
        return result
    lane = lanes.get("ADD_WR")
    if not isinstance(lane, dict):
        result["reason"] = "ADD_WR lane missing"
        return result
    selectors = lane.get("selectors")
    if not isinstance(selectors, dict):
        result["reason"] = "ADD_WR selectors missing"
        return result
    gate = selectors.get("result_verify_gate")
    if not isinstance(gate, dict):
        result["reason"] = "result_verify_gate missing"
        return result

    gate["confirmed"] = True
    gate["confirmed_by"] = "controlled_real_post_submit_verify"
    gate["confirmed_at_utc"] = utc_now_iso()
    gate["confirmation_artifact_dir"] = str(run_dir.resolve())
    gate["confirmation_summary"] = {
        "portal_action_id": verification_report.get("portal_action_id"),
        "action_ref": verification_report.get("action_ref"),
        "ma_so_dn": verification_report.get("ma_so_dn"),
        "post_submit_passed": bool(verification_report.get("post_submit_passed")),
        "row_count_delta": verification_report.get("row_count_delta"),
        "expected_row_delta": verification_report.get("expected_row_delta"),
        "identity_match": bool(verification_report.get("identity_match")),
    }
    lane["status"] = "confirmed"
    lane["last_verified_run_dir"] = str(run_dir.resolve())

    write_json(DEFAULT_SELECTOR_CONFIG, selector_config)
    result["config_updated"] = True
    result["reason"] = "result_verify_gate.confirmed=true updated"
    return result


def run_controlled_verify(
    *,
    portal_action_id: int | None,
    action_ref: str,
    allow_live_submit: bool,
    vpn_confirmed: bool,
    hold_seconds: float,
    confirm_result_verify_gate: bool,
    selector_config_path: Path,
) -> dict[str, Any]:
    if not allow_live_submit:
        raise RuntimeError("Controlled real run blocked. Use --allow-live-submit.")

    selector_config = load_json(selector_config_path)
    lane = find_add_wr_lane(selector_config)
    selectors = lane["selectors"]

    action: dict[str, Any] = {}
    action_id = 0
    action_ref_text = clean_text(action_ref)
    ma_so_dn = ""
    root_ref = ""
    parent_ref = ""
    base_lineage = ""
    run_dir: Path | None = None

    try:
        with SQLiteStore() as store:
            action = fetch_target_add_wr_action(
                store,
                portal_action_id=portal_action_id,
                action_ref=action_ref,
            )
        payload_bundle = parse_payload(action)
        preflight = preflight_validate(action, payload_bundle, selectors)
        if not preflight["passed"]:
            raise RuntimeError("Preflight failed: " + " | ".join(preflight["errors"]))

        ma_so_dn = clean_text(action.get("ma_so_dn"))
        action_id = int(action["portal_action_id"])
        action_ref_text = clean_text(action.get("action_ref"))
        run_dir = DEFAULT_RUN_ROOT / f"{utc_stamp()}_action_{action_id}_{ma_so_dn}"
        run_dir.mkdir(parents=True, exist_ok=False)

        vpn_gate = ensure_vpn_gate(vpn_confirmed_flag=vpn_confirmed)

        input_path = run_dir / "input_msdn.csv"
        input_path.write_text("ma_so_dn\n" + ma_so_dn + "\n", encoding="utf-8")
        write_json(
            run_dir / "preflight.json",
            {
                "action_id": action_id,
                "action_ref": action_ref_text,
                "ma_so_dn": ma_so_dn,
                "vpn_gate": vpn_gate,
                "preflight": preflight,
            },
        )

        config = load_portal_config()
        worker = PortalBulkLookupWorker(
            config=config,
            input_path=input_path,
            output_dir=run_dir,
            max_items=1,
            delay_seconds=0.0,
            max_retries=3,
            parallel_tabs=1,
            skip_sqlite_write=True,
            sqlite_write_mode=None,
        )

        root_ref = clean_text(action.get("root_ref")) or f"BHS_{ma_so_dn}"
        parent_ref = str(action_id)
        base_lineage = clean_text(action.get("lineage_path")) or (
            f"bia_ho_so/{root_ref}/portal_action/submit/add_alert/{action_id}"
        )
        option_payload = payload_bundle["option_payload"]
        text_trace = payload_bundle["text_trace"]
        evidence_rows = payload_bundle["evidence_map"]
        expected_delta = int(preflight.get("expected_warning_delta") or 0)

        upload_results: list[dict[str, Any]] = []
        fill_results: list[dict[str, Any]] = []
        submit_request_capture: list[dict[str, Any]] = []
        page_before_snapshot: dict[str, Any] = {}
        page_after_snapshot: dict[str, Any] = {}
        post_submit_passed = False
        post_submit_message = ""
        verification_report: dict[str, Any] = {}
        worker.collector.start()
        worker.collector.record_phase(
            "phase_2_add",
            "P2.1 ADD_WR controlled real post-submit verify",
            "started",
            10,
            f"action_id={action_id}; ma_so_dn={ma_so_dn}",
        )

        with sync_playwright() as playwright:
            context = worker._open_context(playwright)
            page = None
            on_request = None
            try:
                page = context.pages[0] if context.pages else context.new_page()

                def on_request(request: Any) -> None:
                    if request.method.upper() != "POST":
                        return
                    if "/EntWarning/Create/" not in request.url:
                        return
                    post_data = request.post_data or ""
                    submit_request_capture.append(
                        {
                            "url": request.url,
                            "method": request.method,
                            "post_data_preview": post_data[:8000],
                        }
                    )

                page.on("request", on_request)
                worker._login(page)
                worker._goto_with_retry(
                    page,
                    worker._business_module_url(),
                    checkpoint_name="add_wr_controlled_business_module_route",
                    success_message_builder=lambda: page.url,
                )
                page.wait_for_timeout(1200)
                if not worker._has_search_input(page):
                    worker._open_business_module(page)

                pre_submit_error = worker._submit_search(page, ma_so_dn, wait_after_submit=True)
                if pre_submit_error is not None:
                    raise RuntimeError(pre_submit_error.get("message") or "Search failed.")
                table_data = find_result_table_matching_code(page, ma_so_dn)
                if not table_data.get("has_rows"):
                    raise RuntimeError("Search has no matching rows.")
                if not table_data.get("matched_expected_code"):
                    raise RuntimeError("Search row does not match active MSDN.")
                opened = worker._click_company_name(
                    page,
                    table_data["table"],
                    table_data["headers"],
                    row_index=int(table_data.get("row_index") or 0),
                )
                if not opened:
                    raise RuntimeError("Cannot open company detail row.")
                page.wait_for_timeout(1500)
                save_page_artifacts(page, run_dir, "01_detail_before_add")

                warning_row_selector = get_selector(selectors, "warning_result_row", required=True)
                page_before_snapshot = get_warning_table_snapshot(page, warning_row_selector)

                add_warning_selector = get_selector(selectors, "add_warning_button", required=True)
                add_btn = page.locator(add_warning_selector).first
                if add_btn.count() <= 0:
                    raise RuntimeError("Add warning button not found.")
                add_btn.click(timeout=15000)
                page.wait_for_timeout(1800)
                save_page_artifacts(page, run_dir, "02_create_before_fill")

                case_selector = get_selector(selectors, "warning_case_select", required=True)
                case_value = clean_text(option_payload.get("warning_case_option_value"))
                if not case_value:
                    raise RuntimeError("Missing warning case option value.")
                page.locator(case_selector).first.select_option(value=case_value, timeout=15000)
                page.wait_for_timeout(900)

                attachment_rows_meta = (
                    ((selectors.get("section_3_attachment_rows") or {}).get("rows") or [])
                    if isinstance(selectors.get("section_3_attachment_rows"), dict)
                    else []
                )
                attachment_map = {
                    clean_text(item.get("row_code")).upper(): item
                    for item in attachment_rows_meta
                    if isinstance(item, dict) and clean_text(item.get("row_code"))
                }
                for evidence_item in evidence_rows:
                    if not isinstance(evidence_item, dict):
                        continue
                    row_code = clean_text(evidence_item.get("row_code")).upper()
                    if not row_code:
                        continue
                    row_meta = attachment_map.get(row_code)
                    if row_meta is None:
                        raise RuntimeError(f"Missing attachment row config: {row_code}")
                    file_paths = [
                        clean_text(path) for path in evidence_item.get("file_paths") or []
                    ]
                    file_paths = [path for path in file_paths if path]
                    if not file_paths:
                        continue
                    upload_result = upload_files_for_row(
                        page,
                        row_code=row_code,
                        row_meta=row_meta,
                        file_paths=file_paths,
                    )
                    upload_results.append(upload_result)
                    save_page_artifacts(page, run_dir, f"04_upload_{row_code.lower()}")

                required_payload_field_map = {
                    "START_DATE": "warning_start_date",
                    "END_DATE": "warning_end_date",
                    "ALERT_DATE": "warning_alert_date",
                    "REASON_REMOVAL": "warning_reason_removal",
                    "SOURCE_VIOLATION": "warning_source_violation",
                    "DECISION_VIOLATION": "warning_decision_violation",
                    "RECEIVED_VIOLATION": "warning_received_violation",
                }
                required_payload_fields = {
                    payload_name
                    for option_field in preflight.get("required_option_fields") or []
                    for payload_name in [required_payload_field_map.get(clean_text(option_field))]
                    if payload_name
                }

                field_selector_map = {
                    "warning_start_date": get_selector(selectors, "warning_start_date_input"),
                    "warning_end_date": get_selector(selectors, "warning_end_date_input"),
                    "warning_alert_date": get_selector(selectors, "warning_alert_date_input"),
                    "warning_reason_removal": get_selector(selectors, "warning_description_input"),
                    "warning_source_violation": get_selector(
                        selectors, "warning_source_violation_textarea"
                    ),
                    "warning_decision_violation": get_selector(
                        selectors, "warning_decision_violation_textarea"
                    ),
                    "warning_received_violation": get_selector(
                        selectors, "warning_received_violation_textarea"
                    ),
                }
                for field_name, selector in field_selector_map.items():
                    field_value = clean_text(option_payload.get(field_name))
                    if not field_value:
                        continue
                    fill_result = fill_text_field(
                        page,
                        selector,
                        field_value,
                        field_name=field_name,
                        required=field_name in required_payload_fields,
                    )
                    fill_results.append(fill_result)
                save_page_artifacts(page, run_dir, "03_create_after_fill")
                form_field_state_before_submit = capture_field_state(page, field_selector_map)

                submit_selector = get_selector(selectors, "warning_submit_button", required=True)
                submit_button = page.locator(submit_selector).first
                if submit_button.count() <= 0:
                    raise RuntimeError("Submit button not found.")
                submit_started_at = datetime.now(UTC)
                submit_button.click(timeout=15000, no_wait_after=True)
                try:
                    page.wait_for_load_state("domcontentloaded", timeout=20000)
                except PlaywrightTimeoutError:
                    pass
                page.wait_for_timeout(2500)
                submit_latency_ms = int(
                    (datetime.now(UTC) - submit_started_at).total_seconds() * 1000
                )
                save_page_artifacts(page, run_dir, "05_after_submit_click")

                enterprise_id = enterprise_id_from_url(page.url)
                if not enterprise_id:
                    enterprise_id = enterprise_id_from_url(clean_text(config.portal_url))
                detail_url = (
                    urljoin(config.portal_url, f"/Home/DetailEnt/{enterprise_id}")
                    if enterprise_id
                    else worker._business_module_url()
                )
                worker._goto_with_retry(
                    page,
                    detail_url,
                    checkpoint_name="add_wr_controlled_post_submit_route",
                    success_message_builder=lambda: page.url,
                )
                page.wait_for_timeout(1800)
                save_page_artifacts(page, run_dir, "06_detail_after_submit")
                page_after_snapshot = get_warning_table_snapshot(page, warning_row_selector)

                before_count = int(page_before_snapshot.get("row_count") or 0)
                after_count = int(page_after_snapshot.get("row_count") or 0)
                row_delta = after_count - before_count

                identity_probe_tokens = [
                    clean_text(option_payload.get("warning_reason_removal")),
                    clean_text(option_payload.get("warning_source_violation")),
                    clean_text(text_trace.get("text_input_trace_ref")),
                ]
                after_text_probe = normalize_text(page_after_snapshot.get("table_text_preview"))
                identity_match = any(
                    token and token in after_text_probe for token in identity_probe_tokens
                )

                hash_changed = clean_text(
                    page_before_snapshot.get("table_text_hash")
                ) != clean_text(page_after_snapshot.get("table_text_hash"))
                delta_pass = row_delta == expected_delta
                post_submit_passed = (
                    delta_pass or identity_match or hash_changed
                ) and after_count > 0
                post_submit_message = (
                    "post-submit verified"
                    if post_submit_passed
                    else "post-submit verify failed: no reliable change signal"
                )

                verification_report = {
                    "portal_action_id": action_id,
                    "action_ref": action_ref_text,
                    "ma_so_dn": ma_so_dn,
                    "submit_latency_ms": submit_latency_ms,
                    "before_snapshot": page_before_snapshot,
                    "after_snapshot": page_after_snapshot,
                    "row_count_delta": row_delta,
                    "expected_row_delta": expected_delta,
                    "delta_pass": delta_pass,
                    "identity_match": identity_match,
                    "hash_changed": hash_changed,
                    "post_submit_passed": post_submit_passed,
                    "post_submit_message": post_submit_message,
                    "detail_url_after_submit": page.url,
                    "upload_results": upload_results,
                    "fill_results": fill_results,
                    "form_field_state_before_submit": form_field_state_before_submit,
                    "submit_request_capture": submit_request_capture,
                }
                write_json(run_dir / "verification_report.json", verification_report)

                if hold_seconds > 0:
                    page.wait_for_timeout(int(hold_seconds * 1000))
            finally:
                if page is not None and on_request is not None:
                    page.remove_listener("request", on_request)
                context.close()
                worker.collector.stop(finalize=True)

        with SQLiteStore() as store:
            with store.conn:
                lineage_log = f"{base_lineage}/log/controlled_post_submit_verify"
                lineage_checkpoint = f"{base_lineage}/checkpoint/controlled_post_submit_verify"
                insert_action_log(
                    store,
                    portal_action_id=action_id,
                    root_ref=root_ref,
                    parent_ref=parent_ref,
                    lineage_path=lineage_log,
                    step_name="submit_add_wr_controlled_verify_completed",
                    status="verified" if post_submit_passed else "failed",
                    message=post_submit_message,
                    context=verification_report,
                    latency_ms=int(verification_report.get("submit_latency_ms") or 0),
                )
                insert_checkpoint(
                    store,
                    checkpoint_name=(
                        "submit_action_post_submit_verified"
                        if post_submit_passed
                        else "submit_action_post_submit_verify_failed"
                    ),
                    status="success" if post_submit_passed else "failed",
                    company_id=int(action["company_id"]),
                    portal_action_id=action_id,
                    state_json=verification_report,
                    fallback_json={
                        "retry_strategy": "restart_from_safe_root_then_replay_forward",
                        "review_view": "v_submit_add_wr_queue",
                    },
                    root_ref=root_ref,
                    parent_ref=parent_ref,
                    lineage_path=lineage_checkpoint,
                )
                if upload_results:
                    mark_evidence_uploaded(
                        store,
                        portal_action_id=action_id,
                        upload_results=upload_results,
                    )
                update_action_submit_result(
                    store,
                    action=action,
                    result_status=(
                        "submitted_verified" if post_submit_passed else "verification_failed"
                    ),
                    submit_result_json={
                        "controlled_run_dir": str(run_dir.resolve()),
                        "submit_time_utc": utc_now_iso(),
                        "upload_results": upload_results,
                    },
                    verification_json=verification_report,
                    last_error="" if post_submit_passed else post_submit_message,
                )

        gate_update = maybe_confirm_result_verify_gate(
            selector_config,
            confirm_gate=confirm_result_verify_gate and post_submit_passed,
            run_dir=run_dir,
            verification_report=verification_report,
        )
        write_json(
            run_dir / "gate_update_result.json",
            gate_update,
        )
        return {
            "run_dir": str(run_dir.resolve()),
            "portal_action_id": action_id,
            "action_ref": action_ref_text,
            "ma_so_dn": ma_so_dn,
            "post_submit_passed": post_submit_passed,
            "post_submit_message": post_submit_message,
            "gate_update": gate_update,
            "verification_report_path": str((run_dir / "verification_report.json").resolve()),
        }
    except Exception as exc:
        failure_message = f"{type(exc).__name__}: {clean_text(str(exc))}"
        checkpoint_name, failure_status = classify_failure(failure_message)

        if run_dir is None:
            suffix_action = str(action_id) if action_id > 0 else "unknown"
            suffix_code = ma_so_dn or "unknown"
            run_dir = (
                DEFAULT_RUN_ROOT / f"{utc_stamp()}_action_{suffix_action}_{suffix_code}_failed"
            )
            run_dir.mkdir(parents=True, exist_ok=True)
        failure_payload = {
            "portal_action_id": action_id if action_id > 0 else None,
            "action_ref": action_ref_text,
            "ma_so_dn": ma_so_dn,
            "error_type": type(exc).__name__,
            "error_message": clean_text(str(exc)),
            "checkpoint_name": checkpoint_name,
            "result_status": failure_status,
            "run_dir": str(run_dir.resolve()),
            "fallback": {
                "retry_strategy": "restart_from_safe_root_then_replay_forward",
                "review_view": "v_submit_add_wr_queue",
            },
        }
        write_json(run_dir / "failure_report.json", failure_payload)

        if action and action_id > 0:
            root_ref = root_ref or (
                clean_text(action.get("root_ref")) or f"BHS_{ma_so_dn or 'UNKNOWN'}"
            )
            parent_ref = parent_ref or str(action_id)
            base_lineage = base_lineage or (
                clean_text(action.get("lineage_path"))
                or f"bia_ho_so/{root_ref}/portal_action/submit/add_alert/{action_id}"
            )
            company_id_raw = action.get("company_id")
            company_id = int(company_id_raw) if company_id_raw is not None else None

            with SQLiteStore() as store:
                with store.conn:
                    insert_action_log(
                        store,
                        portal_action_id=action_id,
                        root_ref=root_ref,
                        parent_ref=parent_ref,
                        lineage_path=f"{base_lineage}/log/controlled_post_submit_verify_failed",
                        step_name=checkpoint_name,
                        status="failed",
                        message=failure_message,
                        context=failure_payload,
                        latency_ms=0,
                    )
                    if company_id is not None:
                        insert_checkpoint(
                            store,
                            checkpoint_name=checkpoint_name,
                            status="failed",
                            company_id=company_id,
                            portal_action_id=action_id,
                            state_json=failure_payload,
                            fallback_json=failure_payload["fallback"],
                            root_ref=root_ref,
                            parent_ref=parent_ref,
                            lineage_path=f"{base_lineage}/checkpoint/controlled_post_submit_verify_failed",
                        )
                    update_action_submit_result(
                        store,
                        action=action,
                        result_status=failure_status,
                        submit_result_json={
                            "controlled_run_dir": str(run_dir.resolve()),
                            "submit_time_utc": utc_now_iso(),
                            "error_stage": checkpoint_name,
                        },
                        verification_json={"failure": failure_payload},
                        last_error=failure_message,
                    )
        raise


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run controlled real ADD_WR submit + post-submit verify for RESULT_VERIFY_GATE."
    )
    parser.add_argument("--portal-action-id", type=int, default=0, help="Target ADD_WR action id.")
    parser.add_argument("--action-ref", default="", help="Target action_ref.")
    parser.add_argument(
        "--allow-live-submit",
        action="store_true",
        help="Required flag to execute live submit click.",
    )
    parser.add_argument(
        "--vpn-confirmed",
        action="store_true",
        help="Confirm VPN is ON before live submit; otherwise script will ask interactively.",
    )
    parser.add_argument(
        "--selector-config",
        default=str(DEFAULT_SELECTOR_CONFIG),
        help="Selector config JSON path.",
    )
    parser.add_argument(
        "--hold-seconds",
        type=float,
        default=DEFAULT_HOLD_SECONDS,
        help="Keep page open briefly after post-submit verify.",
    )
    parser.add_argument(
        "--no-confirm-result-verify-gate",
        action="store_true",
        help="Do not update result_verify_gate.confirmed=true even if verify passes.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    result = run_controlled_verify(
        portal_action_id=(int(args.portal_action_id) if int(args.portal_action_id) > 0 else None),
        action_ref=clean_text(args.action_ref),
        allow_live_submit=bool(args.allow_live_submit),
        vpn_confirmed=bool(args.vpn_confirmed),
        hold_seconds=max(0.0, float(args.hold_seconds)),
        confirm_result_verify_gate=not bool(args.no_confirm_result_verify_gate),
        selector_config_path=Path(args.selector_config).expanduser(),
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if bool(result.get("post_submit_passed")) else 2


if __name__ == "__main__":
    raise SystemExit(main())
