"""Post-save draft print worker for portal detail pages.

This worker starts after a create/save flow has already produced a detail page,
for example `/Home/DetailViolation/{id}`. It handles only the draft-print branch:
trace -> screenshot/html -> click print draft -> capture download or popup -> rename PDF.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from portal_artifact_naming import (
    build_portal_print_pdf_name,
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


DEFAULT_OUTPUT_DIR = Path("runtime/portal_print_draft")
PRINT_DRAFT_TEXTS = (
    "In dự thảo",
    "In du thao",
    "In thông tin",
    "In thong tin",
)
DEFAULT_TEXT_MARKERS = (
    "Luật Doanh nghiệp ngày",
    "Nghị định số",
    "Thông tư số",
    "Cơ quan đăng ký kinh doanh đăng tải",
    "- Như trên",
)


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
        checkpoint_name="print_draft_portal_opened",
        success_message_builder=lambda: page.url,
        attempts=attempts,
        timeout_ms=timeout_ms,
    )
    if looks_logged_in(page):
        worker.collector.record_checkpoint(
            "print_draft_portal_login_completed",
            "success",
            "session_reused",
            "phase_2_add_post_save",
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
        raise RuntimeError("Cannot confirm portal login state for print draft worker.")
    worker.collector.record_checkpoint(
        "print_draft_portal_login_completed",
        "success",
        page.url,
        "phase_2_add_post_save",
    )


def capture_detail_surface(page: Any) -> dict[str, Any]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const visible = (el) => {
            if (!el) return false;
            const style = window.getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            return style.display !== "none"
              && style.visibility !== "hidden"
              && rect.width > 0
              && rect.height > 0;
          };
          const actions = Array.from(document.querySelectorAll("a,button,input[type='button'],input[type='submit']"))
            .map((el, index) => ({
              index: index + 1,
              tag: el.tagName.toLowerCase(),
              id: el.id || "",
              name: el.getAttribute("name") || "",
              type: el.getAttribute("type") || "",
              text: normalize(el.innerText || el.textContent || el.value || ""),
              href: el.getAttribute("href") || "",
              onclick: el.getAttribute("onclick") || "",
              visible: visible(el),
            }))
            .filter((item) => item.visible && (item.text || item.id || item.href || item.onclick));
          return {
            page_title: document.title,
            page_url: location.href,
            captured_at: new Date().toISOString(),
            actions,
          };
        }
        """)


def save_detail_surface(page: Any, run_dir: Path, prefix: str) -> None:
    save_mapping_artifacts(page, run_dir, prefix)
    surface = capture_detail_surface(page)
    (run_dir / f"{prefix}_detail_surface.json").write_text(
        json.dumps(surface, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def capture_print_modal_review(page: Any) -> dict[str, Any]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const modal = document.querySelector("#FormPrint");
          const fields = modal
            ? Array.from(modal.querySelectorAll("input:not([type='hidden']), textarea, select"))
                .map((el, index) => ({
                  index: index + 1,
                  tag: el.tagName.toLowerCase(),
                  id: el.id || "",
                  name: el.getAttribute("name") || "",
                  type: el.getAttribute("type") || "",
                  value: normalize(el.value || ""),
                  text: normalize(el.innerText || el.textContent || ""),
                  required: el.hasAttribute("required")
                    || Boolean(el.getAttribute("data-val-required")),
                }))
            : [];
          const previewText = modal ? normalize(modal.innerText || modal.textContent || "") : "";
          return {
            modal_found: Boolean(modal),
            captured_at: new Date().toISOString(),
            field_count: fields.length,
            fields,
            preview_text_length: previewText.length,
            preview_text_sample: previewText.slice(0, 5000),
          };
        }
        """)


def find_default_text_issues(review_payload: dict[str, Any]) -> list[str]:
    parts = [str(review_payload.get("preview_text_sample") or "")]
    for field in review_payload.get("fields") or []:
        if isinstance(field, dict):
            parts.append(str(field.get("value") or ""))
            parts.append(str(field.get("text") or ""))
    haystack = "\n".join(parts)
    issues = [
        f"default_text_marker_detected={marker}"
        for marker in DEFAULT_TEXT_MARKERS
        if marker in haystack
    ]
    if not review_payload.get("modal_found"):
        issues.append("print_modal_not_found")
    return issues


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


def enforce_print_review_gate(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    run_dir: Path,
    review_confirmed: bool,
) -> None:
    review_payload = capture_print_modal_review(page)
    issues = find_default_text_issues(review_payload)
    review_payload["issues"] = issues
    review_payload["review_confirmed"] = review_confirmed
    report_path = run_dir / "post_save_print_review_gate.json"
    report_path.write_text(
        json.dumps(review_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if not review_confirmed:
        if not issues:
            issues.append("user_review_not_confirmed")
        worker.collector.record_checkpoint(
            "post_save_print_review_gate_blocked",
            "blocked",
            json.dumps(
                {"issues": issues, "report": str(report_path.resolve())}, ensure_ascii=False
            ),
            "phase_2_add_post_save",
        )
        raise RuntimeError(
            "Print review gate blocked: default/unreviewed text detected. "
            "Review portal text first, then rerun with --review-confirmed."
        )
    worker.collector.record_checkpoint(
        "post_save_print_review_gate_passed",
        "success",
        json.dumps({"issues": issues, "review_confirmed": review_confirmed}, ensure_ascii=False),
        "phase_2_add_post_save",
    )


def print_button_locator(page: Any, explicit_selector: str = "") -> Any:
    if clean_text(explicit_selector):
        return page.locator(explicit_selector).first
    for text in PRINT_DRAFT_TEXTS:
        locator = page.get_by_text(text, exact=False).first
        if locator.count():
            return locator
    text_predicate = " or ".join(
        [
            f"contains(normalize-space(.), '{text}')"
            for text in ("In dự thảo", "In du thao", "In thông tin", "In thong tin")
        ]
    )
    return page.locator(
        f"xpath=//*[self::a or self::button or self::input][{text_predicate}]"
    ).first


def resolve_download_path(
    *,
    run_dir: Path,
    operation_code: str,
    agency_code: str,
    ma_so_dn: str,
    enterprise_name: str = "",
    short_name: str = "",
) -> Path:
    file_name = build_portal_print_pdf_name(
        operation_code=operation_code,
        agency_code=agency_code,
        ma_so_dn=ma_so_dn,
    )
    return resolve_portal_pdf_output_path(
        phase_code="P2_SAVE_PRINT",
        file_name=file_name,
        ma_so_dn=ma_so_dn,
        enterprise_name=enterprise_name,
        short_name=short_name,
    )


def click_print_and_capture(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    run_dir: Path,
    operation_code: str,
    agency_code: str,
    ma_so_dn: str,
    enterprise_name: str,
    short_name: str,
    print_selector: str,
    review_confirmed: bool,
    timeout_ms: int,
) -> dict[str, Any]:
    final_path = resolve_download_path(
        run_dir=run_dir,
        operation_code=operation_code,
        agency_code=agency_code,
        ma_so_dn=ma_so_dn,
        enterprise_name=enterprise_name,
        short_name=short_name,
    )
    button = print_button_locator(page, print_selector)
    button.wait_for(timeout=timeout_ms)
    button.scroll_into_view_if_needed()
    worker.collector.record_checkpoint(
        "post_save_action_selected",
        "success",
        f"VIO_DTL_PRINT_DRAFT -> target={print_selector or 'text_locator'}",
        "phase_2_add_post_save",
    )

    download_meta: dict[str, Any] = {
        "operation_code": clean_token(operation_code),
        "agency_code": clean_token(agency_code),
        "ma_so_dn": clean_text(ma_so_dn),
        "final_pdf_name": final_path.name,
        "download_path": str(final_path.resolve()),
        "unified_output_dir": str(final_path.parent.resolve()),
    }

    downloads: list[Any] = []
    popups: list[Any] = []
    page.on("download", lambda download: downloads.append(download))
    page.context.on("page", lambda popup: popups.append(popup))

    button.click(timeout=timeout_ms)
    page.wait_for_timeout(600)
    save_detail_surface(page, run_dir, "post_save_print_modal_opened")

    modal_submit = page.locator("#FormPrint button[type='submit']").first
    if modal_submit.count() and modal_submit.is_visible():
        worker.collector.record_checkpoint(
            "post_save_print_modal_detected",
            "success",
            "#FormPrint -> button[type='submit']",
            "phase_2_add_post_save",
        )
        modal_submit.scroll_into_view_if_needed()
        enforce_print_review_gate(
            worker,
            page,
            run_dir=run_dir,
            review_confirmed=review_confirmed,
        )
        modal_submit.click(timeout=timeout_ms)
    else:
        worker.collector.record_checkpoint(
            "post_save_print_modal_not_detected",
            "warning",
            "No #FormPrint submit button detected after print draft click.",
            "phase_2_add_post_save",
        )

    deadline = datetime.now(UTC).timestamp() + (timeout_ms / 1000)
    while datetime.now(UTC).timestamp() < deadline:
        if downloads or popups:
            break
        page.wait_for_timeout(250)

    if downloads:
        download = downloads[0]
        suggested = download.suggested_filename
        worker.collector.record_checkpoint(
            "add_vio_print_info_download_started",
            "success",
            suggested,
            "phase_2_add_post_save",
        )
        download.save_as(str(final_path))
        download_meta.update(
            {
                "capture_mode": "download",
                "original_download_name": suggested,
                "saved_at": datetime.now(UTC).isoformat(),
            }
        )
        worker.collector.record_checkpoint(
            "add_vio_print_info_download_saved",
            "success",
            json.dumps(download_meta, ensure_ascii=False),
            "phase_2_add_post_save",
        )
        return download_meta

    worker.collector.record_checkpoint(
        "add_vio_print_info_download_not_detected",
        "warning",
        "No browser download event detected; checking popup/new tab capture.",
        "phase_2_add_post_save",
    )

    if popups:
        popup = popups[-1]
        popup.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
        save_detail_surface(popup, run_dir, "post_save_print_popup")
        pdf_bytes = popup.pdf(format="A4", print_background=True)
        final_path.write_bytes(pdf_bytes)
        download_meta.update(
            {
                "capture_mode": "popup_pdf_render",
                "original_download_name": "",
                "popup_url": popup.url,
                "saved_at": datetime.now(UTC).isoformat(),
            }
        )
        worker.collector.record_checkpoint(
            "add_vio_print_info_download_saved",
            "success",
            json.dumps(download_meta, ensure_ascii=False),
            "phase_2_add_post_save",
        )
        return download_meta

    worker.collector.record_checkpoint(
        "post_save_action_result_captured",
        "blocked",
        "Print action produced neither download nor popup within timeout.",
        "phase_2_add_post_save",
    )
    raise RuntimeError("Cannot capture print draft output: no download or popup detected.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Print draft PDF from a portal detail page.")
    parser.add_argument("--detail-url", required=True, help="Detail page URL after save.")
    parser.add_argument("--ma-so-dn", required=True, help="Enterprise MSDN.")
    parser.add_argument(
        "--operation-code",
        default="ADD_VIO",
        help="Operation code for PDF naming. Example: ADD_VIO, ADD_WR, DEL_VIO.",
    )
    parser.add_argument(
        "--agency-code",
        default="NO_AGENCY",
        help="Agency upload short code for PDF naming. Example: THUE.",
    )
    parser.add_argument(
        "--print-selector",
        default="",
        help="Optional exact selector for the print draft button.",
    )
    parser.add_argument(
        "--navigation-timeout-ms",
        type=int,
        default=20000,
        help="Navigation/action timeout in milliseconds.",
    )
    parser.add_argument(
        "--navigation-attempts",
        type=int,
        default=2,
        help="Guarded navigation attempts.",
    )
    parser.add_argument(
        "--keep-open",
        action="store_true",
        help="Keep browser open after print capture.",
    )
    parser.add_argument(
        "--review-confirmed",
        action="store_true",
        help="Confirm the user reviewed print text before allowing PDF download.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    ma_so_dn = clean_text(args.ma_so_dn)
    if not ma_so_dn:
        raise RuntimeError("Missing --ma-so-dn.")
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
        "phase_2_add_post_save",
        "P2 post-save print draft",
        "started",
        10,
        f"Opening detail page for print draft: {args.detail_url}",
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
                checkpoint_name="post_save_detail_view_detected",
                success_message_builder=lambda: page.url,
                attempts=attempts,
                timeout_ms=timeout_ms,
            )
            page.wait_for_timeout(1200)
            save_detail_surface(page, run_dir, "post_save_detail_view")
            enterprise_names = extract_enterprise_names(page)
            worker.collector.record_checkpoint(
                "post_save_detail_view_detected",
                "success",
                page.url,
                "phase_2_add_post_save",
            )
            result = click_print_and_capture(
                worker,
                page,
                run_dir=run_dir,
                operation_code=args.operation_code,
                agency_code=args.agency_code,
                ma_so_dn=ma_so_dn,
                enterprise_name=clean_text(enterprise_names.get("enterprise_name")),
                short_name=clean_text(enterprise_names.get("short_name")),
                print_selector=args.print_selector,
                review_confirmed=args.review_confirmed,
                timeout_ms=timeout_ms,
            )
            (run_dir / "post_save_print_draft_result.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            worker.collector.record_checkpoint(
                "post_save_print_draft_completed",
                "success",
                json.dumps(result, ensure_ascii=False),
                "phase_2_add_post_save",
            )
            worker.collector.record_phase(
                "phase_2_add_post_save",
                "P2 post-save print draft",
                "completed",
                100,
                f"Saved draft PDF: {result.get('download_path')}",
            )
            print(f"[INFO] Print draft artifacts: {run_dir.resolve()}")
            print(f"[INFO] Draft PDF: {result.get('download_path')}")
            if args.keep_open or worker.config.keep_open:
                page.wait_for_timeout(24 * 60 * 60 * 1000)
        finally:
            worker.collector.stop()
            if not (args.keep_open or worker.config.keep_open):
                context.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
