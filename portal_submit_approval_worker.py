"""Live submit approval worker for post-save portal detail pages.

This worker handles the separate P2_SUBMIT_APPROVAL phase:
DetailViolation -> Trinh duyet ho so -> SendForDecitionForm -> guarded submit.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from portal_artifact_naming import (
    build_portal_proposal_pdf_name,
    clean_token,
    resolve_portal_pdf_output_path,
)
from portal_bulk_lookup_worker import (
    LOGIN_PASSWORD_SELECTOR,
    LOGIN_SUBMIT_SELECTOR,
    LOGIN_USER_SELECTOR,
    PortalBulkLookupWorker,
    looks_logged_in,
)
from portal_config import load_portal_config
from portal_open_add_wr_mapper import save_mapping_artifacts, utc_stamp
from sqlite_store import clean_text

try:
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("Playwright is not installed. Run setup.bat first.") from exc


DEFAULT_OUTPUT_DIR = Path("runtime/portal_submit_approval")
SUBMIT_BUTTON_SELECTOR = "a.a-btn[href='#SendForDecitionForm']"
SUBMIT_MODAL_SELECTOR = "#SendForDecitionForm"
PROCESS_DECISION_SELECTOR = "#SendForDecitionForm #ProcessDecision"
ASSIGNED_USER_SELECTOR = "#SendForDecitionForm #DecisionAssignedUser"
DECISION_REASON_SELECTOR = "#SendForDecitionForm #DecisionReason"
MODAL_SUBMIT_SELECTOR = "#SendForDecitionForm button[type='submit']"
PROPOSAL_PRINT_LINK_SELECTOR = "#SendForDecitionForm a[href='#FormPrintProposedCard']"
PROPOSAL_PRINT_MODAL_SELECTOR = "#FormPrintProposedCard"
PROPOSAL_PRINT_BUTTON_SELECTOR = "#FormPrintProposedCard button[onclick*='onPrintProposedCard']"


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def write_temp_input(run_dir: Path, ma_so_dn: str) -> Path:
    input_path = run_dir / "input_msdn.csv"
    input_path.write_text("ma_so_dn\n" + ma_so_dn + "\n", encoding="utf-8")
    return input_path


def guarded_login(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    attempts: int,
    timeout_ms: int,
) -> None:
    worker._goto_with_retry(
        page,
        worker.config.portal_url,
        checkpoint_name="submit_approval_portal_opened",
        success_message_builder=lambda: page.url,
        attempts=attempts,
        timeout_ms=timeout_ms,
    )
    if looks_logged_in(page):
        worker.collector.record_checkpoint(
            "submit_approval_login_completed",
            "success",
            "session_reused",
            "P2_SUBMIT_APPROVAL",
        )
        return
    if page.locator(LOGIN_USER_SELECTOR).count() and page.locator(LOGIN_PASSWORD_SELECTOR).count():
        if worker.config.portal_username:
            page.fill(LOGIN_USER_SELECTOR, worker.config.portal_username)
        if worker.config.portal_password:
            page.fill(LOGIN_PASSWORD_SELECTOR, worker.config.portal_password)
        page.click(LOGIN_SUBMIT_SELECTOR)
        page.wait_for_timeout(1200)
    if not worker._wait_logged_in(page, seconds=min(15, worker.config.semi_auto_timeout_seconds)):
        raise RuntimeError("Cannot confirm portal login state for submit approval worker.")
    worker.collector.record_checkpoint(
        "submit_approval_login_completed",
        "success",
        page.url,
        "P2_SUBMIT_APPROVAL",
    )


def capture_submit_modal(page: Any) -> dict[str, Any]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const modal = document.querySelector("#SendForDecitionForm");
          const optionList = (selector) => Array.from(document.querySelectorAll(`${selector} option`))
            .map((option) => ({
              value: option.value || "",
              text: normalize(option.innerText || option.textContent || ""),
              selected: option.selected === true,
            }));
          const control = (selector) => {
            const el = document.querySelector(selector);
            if (!el) return null;
            return {
              id: el.id || "",
              name: el.getAttribute("name") || "",
              tag: el.tagName.toLowerCase(),
              value: el.value || "",
              text: normalize(el.innerText || el.textContent || ""),
              required: el.hasAttribute("required")
                || Boolean(el.getAttribute("data-val-required")),
              data_val_required: el.getAttribute("data-val-required") || "",
            };
          };
          const leaderOptions = optionList("#SendForDecitionForm #DecisionAssignedUser");
          const leaderCodebook = leaderOptions
            .filter((item) => item.value)
            .map((item, index) => ({
              leader_code: `LEADER_${String(index + 1).padStart(2, "0")}`,
              portal_value: item.value,
              portal_label: item.text,
              selected: item.selected,
            }));
          const valueOf = (selector) => {
            const el = document.querySelector(selector);
            if (!el) return "";
            if (el.type === "checkbox") return el.checked ? "true" : "false";
            return el.value || "";
          };
          const visibleTextNear = (selector) => {
            const el = document.querySelector(selector);
            if (!el) return "";
            const row = el.closest("li") || el.closest(".row") || el.parentElement;
            return row ? normalize(row.innerText || row.textContent || "") : normalize(el.innerText || el.textContent || "");
          };
          return {
            page_title: document.title,
            page_url: location.href,
            modal_found: Boolean(modal),
            captured_at: new Date().toISOString(),
            form_action: modal && modal.closest("form") ? modal.closest("form").getAttribute("action") || "" : "",
            process_decision: control("#SendForDecitionForm #ProcessDecision"),
            decision_assigned_user: control("#SendForDecitionForm #DecisionAssignedUser"),
            decision_reason: control("#SendForDecitionForm #DecisionReason"),
            process_decision_options: optionList("#SendForDecitionForm #ProcessDecision"),
            decision_assigned_user_options: optionList("#SendForDecitionForm #DecisionAssignedUser"),
            decision_assigned_user_codebook: leaderCodebook,
            lock_status: {
              is_ent_lock_value: valueOf("#SendForDecitionForm [name='IsEntLock']"),
              is_ent_lock_text: visibleTextNear("#SendForDecitionForm [name='IsEntLock']"),
              is_ent_lock_child_value: valueOf("#SendForDecitionForm [name='IsEntLockChild']"),
              is_ent_lock_child_text: visibleTextNear("#SendForDecitionForm [name='IsEntLockChild']"),
              is_ent_lock_child_visible: Boolean(document.querySelector("#SendForDecitionForm #IsEntLockChild"))
            },
            modal_text_sample: modal ? normalize(modal.innerText || modal.textContent || "").slice(0, 5000) : "",
          };
        }
        """)


def save_submit_state(page: Any, run_dir: Path, prefix: str) -> None:
    save_mapping_artifacts(page, run_dir, prefix)
    payload = capture_submit_modal(page)
    (run_dir / f"{prefix}_submit_modal.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def set_select_value(page: Any, selector: str, value: str) -> None:
    text = clean_text(value)
    if not text:
        return
    locator = page.locator(selector).first
    locator.wait_for(timeout=15000)
    locator.select_option(value=text, timeout=15000)
    page.evaluate(
        """(params) => {
          const el = document.querySelector(params.selector);
          if (!el) return;
          el.dispatchEvent(new Event("input", { bubbles: true }));
          el.dispatchEvent(new Event("change", { bubbles: true }));
          if (window.jQuery) window.jQuery(el).trigger("change");
        }""",
        {"selector": selector},
    )
    page.wait_for_timeout(500)


def resolve_leader_value(page: Any, raw_value: str) -> str:
    token = clean_text(raw_value)
    if not token:
        return ""
    payload = capture_submit_modal(page)
    options = payload.get("decision_assigned_user_codebook") or []
    for item in options:
        if not isinstance(item, dict):
            continue
        if token.lower() in {
            clean_text(item.get("leader_code")).lower(),
            clean_text(item.get("portal_value")).lower(),
            clean_text(item.get("portal_label")).lower(),
        }:
            return clean_text(item.get("portal_value"))
    return token


def set_text_value(page: Any, selector: str, value: str) -> None:
    text = clean_text(value)
    if not text:
        return
    locator = page.locator(selector).first
    locator.wait_for(timeout=15000)
    locator.fill("")
    locator.fill(text)
    page.evaluate(
        """(params) => {
          const el = document.querySelector(params.selector);
          if (!el) return;
          el.value = params.value;
          el.dispatchEvent(new Event("input", { bubbles: true }));
          el.dispatchEvent(new Event("change", { bubbles: true }));
          if (window.jQuery) window.jQuery(el).trigger("change");
        }""",
        {"selector": selector, "value": text},
    )
    page.wait_for_timeout(250)


def extract_enterprise_names(page: Any) -> dict[str, str]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const text = normalize(document.body.innerText || "");
          const readAfter = (label) => {
            const escaped = label.replace(/[.*+?^${}()|[\\]\\\\]/g, "\\\\$&");
            const pattern = new RegExp(escaped + "\\\\s+([^\\\\n]+)", "i");
            const match = text.match(pattern);
            return match ? normalize(match[1]) : "";
          };
          return {
            enterprise_name: readAfter("Tên doanh nghiệp viết bằng tiếng Việt")
              || readAfter("Tên doanh nghiệp"),
            short_name: readAfter("Tên doanh nghiệp viết tắt")
          };
        }
        """)


def load_submit_payload(path_value: str) -> dict[str, Any]:
    path_text = clean_text(path_value)
    if not path_text:
        return {}
    path = Path(path_text).expanduser()
    resolved = (Path.cwd() / path).resolve() if not path.is_absolute() else path.resolve()
    data = json.loads(resolved.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError(f"Submit payload must be a JSON object: {resolved}")
    return data


def truthy_source_value(value: Any, *, expected_token: str = "") -> bool:
    text = clean_text(value).lower()
    accepted = {"1", "true", "yes", "y", "on", "co", "có"}
    if expected_token:
        accepted.add(expected_token.lower())
    return text in accepted


def merge_submit_args_with_payload(args: argparse.Namespace) -> argparse.Namespace:
    payload = load_submit_payload(args.submit_payload_json)
    if not payload:
        return args
    args.ma_so_dn = clean_text(payload.get("ma_so_dn")) or args.ma_so_dn
    args.operation_code = clean_text(payload.get("operation_code")) or args.operation_code
    args.agency_code = clean_text(payload.get("agency_code")) or args.agency_code
    args.decision = clean_text(payload.get("submit_decision_code")) or args.decision
    args.assigned_user = clean_text(payload.get("submit_leader_code")) or args.assigned_user
    args.reason = clean_text(payload.get("submit_note_text")) or args.reason
    args.lock_enterprise_expected = clean_text(
        payload.get("submit_lock_enterprise_expected")
    ) or clean_text(args.lock_enterprise_expected)
    args.lock_child_expected = clean_text(payload.get("submit_lock_child_expected")) or clean_text(
        args.lock_child_expected
    )
    args.proposal_print_confirmed = args.proposal_print_confirmed or truthy_source_value(
        payload.get("submit_print_dx_confirmed"), expected_token="PRINT"
    )
    args.submit_confirmed = args.submit_confirmed or truthy_source_value(
        payload.get("submit_live_confirmed"), expected_token="SUBMIT"
    )
    return args


def submit_gate_issues(
    payload: dict[str, Any],
    *,
    lock_enterprise_expected: str,
    lock_child_expected: str,
    proposal_print_confirmed: bool,
    proposal_already_saved: bool,
    submit_confirmed: bool,
) -> list[str]:
    issues: list[str] = []
    if not payload.get("modal_found"):
        issues.append("submit_modal_not_found")
    process_decision = payload.get("process_decision") or {}
    assigned_user = payload.get("decision_assigned_user") or {}
    if not clean_text(process_decision.get("value")):
        issues.append("missing_ProcessDecision")
    if not clean_text(assigned_user.get("value")):
        issues.append("missing_DecisionAssignedUser")
    lock_status = payload.get("lock_status") or {}
    if clean_text(lock_status.get("is_ent_lock_value")).lower() not in {"true", "false"}:
        issues.append("missing_lock_enterprise_state")
    expected_lock = clean_text(lock_enterprise_expected).lower()
    if expected_lock:
        actual_lock = clean_text(lock_status.get("is_ent_lock_value")).lower()
        normalized_expected = (
            "true" if expected_lock in {"co", "có", "true", "yes", "1"} else "false"
        )
        if actual_lock != normalized_expected:
            issues.append(
                f"lock_enterprise_mismatch expected={normalized_expected} actual={actual_lock}"
            )
    expected_child = clean_text(lock_child_expected).lower()
    if expected_child:
        actual_child = clean_text(lock_status.get("is_ent_lock_child_value")).lower()
        normalized_child = "true" if expected_child in {"co", "có", "true", "yes", "1"} else "false"
        if actual_child != normalized_child:
            issues.append(f"lock_child_mismatch expected={normalized_child} actual={actual_child}")
    if not proposal_print_confirmed and not proposal_already_saved:
        issues.append("proposal_print_not_confirmed")
    if not submit_confirmed:
        issues.append("user_submit_not_confirmed")
    return issues


def enforce_submit_gate(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    run_dir: Path,
    lock_enterprise_expected: str,
    lock_child_expected: str,
    proposal_print_confirmed: bool,
    proposal_already_saved: bool,
    submit_confirmed: bool,
) -> dict[str, Any]:
    payload = capture_submit_modal(page)
    issues = submit_gate_issues(
        payload,
        lock_enterprise_expected=lock_enterprise_expected,
        lock_child_expected=lock_child_expected,
        proposal_print_confirmed=proposal_print_confirmed,
        proposal_already_saved=proposal_already_saved,
        submit_confirmed=submit_confirmed,
    )
    payload["issues"] = issues
    payload["proposal_print_confirmed"] = proposal_print_confirmed
    payload["proposal_already_saved"] = proposal_already_saved
    payload["submit_confirmed"] = submit_confirmed
    report_path = run_dir / "submit_approval_review_gate.json"
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if issues:
        worker.collector.record_checkpoint(
            "submit_approval_review_gate_blocked",
            "blocked",
            json.dumps(
                {"issues": issues, "report": str(report_path.resolve())}, ensure_ascii=False
            ),
            "P2_SUBMIT_APPROVAL",
        )
        raise RuntimeError(
            "Submit approval gate blocked. Review ProcessDecision, DecisionAssignedUser, "
            "and explicit submit confirmation first."
        )
    worker.collector.record_checkpoint(
        "submit_approval_review_gate_passed",
        "success",
        json.dumps(
            {
                "process_decision": (payload.get("process_decision") or {}).get("value"),
                "decision_assigned_user": (payload.get("decision_assigned_user") or {}).get(
                    "value"
                ),
                "lock_status": payload.get("lock_status"),
            },
            ensure_ascii=False,
        ),
        "P2_SUBMIT_APPROVAL",
    )
    return payload


def proposal_pdf_path(
    *,
    run_dir: Path,
    operation_code: str,
    agency_code: str,
    ma_so_dn: str,
    enterprise_name: str = "",
    short_name: str = "",
) -> Path:
    file_name = build_portal_proposal_pdf_name(
        operation_code=operation_code,
        agency_code=agency_code,
        ma_so_dn=ma_so_dn,
    )
    return resolve_portal_pdf_output_path(
        phase_code="P3_SUBMIT_APPROVAL",
        file_name=file_name,
        ma_so_dn=ma_so_dn,
        enterprise_name=enterprise_name,
        short_name=short_name,
    )


def print_proposal_card(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    run_dir: Path,
    operation_code: str,
    agency_code: str,
    ma_so_dn: str,
    enterprise_name: str,
    short_name: str,
    timeout_ms: int,
) -> dict[str, Any]:
    final_path = proposal_pdf_path(
        run_dir=run_dir,
        operation_code=operation_code,
        agency_code=agency_code,
        ma_so_dn=ma_so_dn,
        enterprise_name=enterprise_name,
        short_name=short_name,
    )
    page.locator(PROPOSAL_PRINT_LINK_SELECTOR).first.click(timeout=timeout_ms)
    page.locator(PROPOSAL_PRINT_MODAL_SELECTOR).wait_for(timeout=timeout_ms)
    page.wait_for_timeout(600)
    save_mapping_artifacts(page, run_dir, "submit_approval_proposal_modal_opened")
    worker.collector.record_checkpoint(
        "submit_approval_proposal_print_modal_detected",
        "success",
        PROPOSAL_PRINT_MODAL_SELECTOR,
        "P2_SUBMIT_APPROVAL",
    )
    with page.expect_download(timeout=timeout_ms) as download_info:
        page.locator(PROPOSAL_PRINT_BUTTON_SELECTOR).first.click(timeout=timeout_ms)
    download = download_info.value
    suggested = download.suggested_filename
    download.save_as(str(final_path))
    result = {
        "artifact_code": "DX_PROPOSAL_CARD",
        "original_download_name": suggested,
        "final_pdf_name": final_path.name,
        "download_path": str(final_path.resolve()),
        "unified_output_dir": str(final_path.parent.resolve()),
        "saved_at": datetime.now(UTC).isoformat(),
    }
    (run_dir / "submit_approval_proposal_print_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    worker.collector.record_checkpoint(
        "submit_approval_proposal_print_saved",
        "success",
        json.dumps(result, ensure_ascii=False),
        "P2_SUBMIT_APPROVAL",
    )
    close_button = page.locator("#FormPrintProposedCard button[data-dismiss='modal']").first
    if close_button.count():
        close_button.click(timeout=timeout_ms)
        page.wait_for_timeout(700)
        worker.collector.record_checkpoint(
            "submit_approval_proposal_modal_closed",
            "success",
            "#FormPrintProposedCard",
            "P2_SUBMIT_APPROVAL",
        )
    return result


def run_submit_approval(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    run_dir: Path,
    operation_code: str,
    agency_code: str,
    ma_so_dn: str,
    enterprise_name: str,
    short_name: str,
    decision: str,
    assigned_user: str,
    reason: str,
    lock_enterprise_expected: str,
    lock_child_expected: str,
    review_only: bool,
    proposal_print_confirmed: bool,
    proposal_already_saved: bool,
    submit_confirmed: bool,
    timeout_ms: int,
) -> dict[str, Any]:
    button = page.locator(SUBMIT_BUTTON_SELECTOR).first
    button.wait_for(timeout=timeout_ms)
    button.scroll_into_view_if_needed()
    worker.collector.record_checkpoint(
        "submit_approval_action_selected",
        "success",
        SUBMIT_BUTTON_SELECTOR,
        "P2_SUBMIT_APPROVAL",
    )
    button.click(timeout=timeout_ms)
    page.locator(SUBMIT_MODAL_SELECTOR).wait_for(timeout=timeout_ms)
    page.wait_for_timeout(800)
    save_submit_state(page, run_dir, "submit_approval_modal_opened")

    set_select_value(page, PROCESS_DECISION_SELECTOR, decision)
    set_select_value(page, ASSIGNED_USER_SELECTOR, resolve_leader_value(page, assigned_user))
    set_text_value(page, DECISION_REASON_SELECTOR, reason)
    save_submit_state(page, run_dir, "submit_approval_prefill_completed")
    if review_only:
        review_payload = capture_submit_modal(page)
        review_payload["review_only"] = True
        (run_dir / "submit_approval_review_only.json").write_text(
            json.dumps(review_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        worker.collector.record_checkpoint(
            "submit_approval_review_only_ready",
            "success",
            str((run_dir / "submit_approval_review_only.json").resolve()),
            "P2_SUBMIT_APPROVAL",
        )
        return {
            "review_only": True,
            "result_url": page.url,
            "report_path": str((run_dir / "submit_approval_review_only.json").resolve()),
        }

    gate_payload = enforce_submit_gate(
        worker,
        page,
        run_dir=run_dir,
        lock_enterprise_expected=lock_enterprise_expected,
        lock_child_expected=lock_child_expected,
        proposal_print_confirmed=proposal_print_confirmed,
        proposal_already_saved=proposal_already_saved,
        submit_confirmed=submit_confirmed,
    )

    if proposal_already_saved:
        proposal_result = {
            "artifact_code": "DX_PROPOSAL_CARD",
            "status": "already_saved",
            "message": "User confirmed DX proposal sheet was already saved in prior run.",
        }
        worker.collector.record_checkpoint(
            "submit_approval_proposal_print_already_saved",
            "success",
            json.dumps(proposal_result, ensure_ascii=False),
            "P2_SUBMIT_APPROVAL",
        )
    else:
        proposal_result = print_proposal_card(
            worker,
            page,
            run_dir=run_dir,
            operation_code=operation_code,
            agency_code=agency_code,
            ma_so_dn=ma_so_dn,
            enterprise_name=enterprise_name,
            short_name=short_name,
            timeout_ms=timeout_ms,
        )
    page.locator(SUBMIT_MODAL_SELECTOR).wait_for(timeout=timeout_ms)

    page.once("dialog", lambda dialog: dialog.accept())
    submit_button = page.locator(MODAL_SUBMIT_SELECTOR).first
    submit_button.wait_for(timeout=timeout_ms)
    submit_button.scroll_into_view_if_needed()
    worker.collector.record_checkpoint(
        "submit_approval_live_submit_started",
        "success",
        MODAL_SUBMIT_SELECTOR,
        "P2_SUBMIT_APPROVAL",
    )
    submit_button.click(timeout=timeout_ms)
    page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
    page.wait_for_timeout(1500)
    save_mapping_artifacts(page, run_dir, "submit_approval_result")
    result = {
        "submitted_at": datetime.now(UTC).isoformat(),
        "result_url": page.url,
        "process_decision": (gate_payload.get("process_decision") or {}).get("value"),
        "decision_assigned_user": (gate_payload.get("decision_assigned_user") or {}).get("value"),
        "reason_length": len(clean_text((gate_payload.get("decision_reason") or {}).get("value"))),
        "lock_status": gate_payload.get("lock_status"),
        "proposal_pdf": proposal_result,
    }
    (run_dir / "submit_approval_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    worker.collector.record_checkpoint(
        "submit_approval_completed",
        "success",
        json.dumps(result, ensure_ascii=False),
        "P2_SUBMIT_APPROVAL",
    )
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Submit a saved portal dossier for approval.")
    parser.add_argument("--detail-url", required=True, help="Detail page URL after save/print.")
    parser.add_argument("--ma-so-dn", required=True, help="Enterprise MSDN.")
    parser.add_argument("--operation-code", default="ADD_VIO", help="Operation code, e.g. ADD_VIO.")
    parser.add_argument("--agency-code", default="NO_AGENCY", help="Agency code, e.g. THUE.")
    parser.add_argument(
        "--decision",
        default="APPROVE",
        help="ProcessDecision value. Normal submit usually uses APPROVE.",
    )
    parser.add_argument("--assigned-user", default="", help="DecisionAssignedUser value.")
    parser.add_argument("--reason", default="", help="DecisionReason / ghi chu.")
    parser.add_argument(
        "--submit-payload-json",
        default="",
        help="Optional JSON payload with submit_decision_code, submit_leader_code, submit_note_text, and gates.",
    )
    parser.add_argument(
        "--lock-enterprise-expected",
        default="",
        help="Expected IsEntLock value from source. Example: true/false/Co/Khong.",
    )
    parser.add_argument(
        "--lock-child-expected",
        default="",
        help="Expected IsEntLockChild value if portal shows it.",
    )
    parser.add_argument(
        "--review-only",
        action="store_true",
        help="Open/fill the submit modal and stop for human review; do not print DX or submit.",
    )
    parser.add_argument(
        "--proposal-print-confirmed",
        action="store_true",
        help="Required before printing the one-time leadership proposal card.",
    )
    parser.add_argument(
        "--proposal-already-saved",
        action="store_true",
        help="Use when DX proposal PDF was already printed/saved in a previous run.",
    )
    parser.add_argument(
        "--submit-confirmed",
        action="store_true",
        help="Required to click the real submit button.",
    )
    parser.add_argument(
        "--keep-open",
        action="store_true",
        help="Keep browser open after reaching/capturing the submit modal.",
    )
    parser.add_argument("--navigation-timeout-ms", type=int, default=30000)
    parser.add_argument("--navigation-attempts", type=int, default=2)
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    args = merge_submit_args_with_payload(args)
    ma_so_dn = clean_text(args.ma_so_dn)
    run_dir = DEFAULT_OUTPUT_DIR / f"{utc_stamp()}_{clean_token(args.operation_code)}_{ma_so_dn}"
    run_dir.mkdir(parents=True, exist_ok=False)
    input_path = write_temp_input(run_dir, ma_so_dn)
    worker = PortalBulkLookupWorker(
        config=load_portal_config(),
        input_path=input_path,
        output_dir=run_dir,
        max_items=1,
        delay_seconds=0.0,
        max_retries=3,
        parallel_tabs=1,
        skip_sqlite_write=True,
        sqlite_write_mode=None,
    )
    timeout_ms = max(5000, int(args.navigation_timeout_ms))
    attempts = max(1, int(args.navigation_attempts))

    worker.collector.start()
    worker.collector.record_phase(
        "P2_SUBMIT_APPROVAL",
        "P2 submit approval",
        "started",
        10,
        f"Opening detail page for submit approval: {args.detail_url}",
    )
    with sync_playwright() as playwright:
        context = worker._open_context(playwright)
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.set_default_navigation_timeout(timeout_ms)
            page.set_default_timeout(timeout_ms)
            guarded_login(worker, page, attempts=attempts, timeout_ms=timeout_ms)
            worker._goto_with_retry(
                page,
                args.detail_url,
                checkpoint_name="submit_approval_detail_view_detected",
                success_message_builder=lambda: page.url,
                attempts=attempts,
                timeout_ms=timeout_ms,
            )
            page.wait_for_timeout(1200)
            save_mapping_artifacts(page, run_dir, "submit_approval_detail_view")
            enterprise_names = extract_enterprise_names(page)
            result = run_submit_approval(
                worker,
                page,
                run_dir=run_dir,
                operation_code=args.operation_code,
                agency_code=args.agency_code,
                ma_so_dn=ma_so_dn,
                enterprise_name=clean_text(enterprise_names.get("enterprise_name")),
                short_name=clean_text(enterprise_names.get("short_name")),
                decision=args.decision,
                assigned_user=args.assigned_user,
                reason=args.reason,
                lock_enterprise_expected=args.lock_enterprise_expected,
                lock_child_expected=args.lock_child_expected,
                review_only=args.review_only,
                proposal_print_confirmed=args.proposal_print_confirmed,
                proposal_already_saved=args.proposal_already_saved,
                submit_confirmed=args.submit_confirmed,
                timeout_ms=timeout_ms,
            )
            worker.collector.record_phase(
                "P2_SUBMIT_APPROVAL",
                "P2 submit approval",
                "completed",
                100,
                f"Submit result URL: {result.get('result_url')}",
            )
            print(f"[INFO] Submit approval artifacts: {run_dir.resolve()}")
            print(f"[INFO] Submit result: {result.get('result_url')}")
            if args.keep_open or worker.config.keep_open:
                page.wait_for_timeout(24 * 60 * 60 * 1000)
        finally:
            worker.collector.stop()
            if not (args.keep_open or worker.config.keep_open):
                context.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
