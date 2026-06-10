"""Open a real BHS detail page for P2.1 ADD_WR selector mapping.

Safety contract:
- search and open the enterprise detail page only;
- do not click any ADD/SUBMIT button;
- capture screenshot/html/candidate UI nodes;
- keep the browser visible so user and Codex can map selectors together.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from portal_bulk_lookup_worker import PortalBulkLookupWorker
from portal_config import load_portal_config
from sqlite_store import SQLiteStore, clean_text

try:
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("Playwright is not installed. Run setup.bat first.") from exc

DEFAULT_OUTPUT_DIR = Path("runtime/portal_add_wr_mapper")
DEFAULT_UPLOAD_ROW_CODES = [
    "ATTACH_1792",
    "ATTACH_1793",
    "ATTACH_1794",
    "ATTACH_1795",
    "ATTACH_1796",
    "ATTACH_1797",
    "ATTACH_1964",
]


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def resolve_ready_add_wr_code() -> str:
    with SQLiteStore() as store:
        row = store.conn.execute("""
            SELECT ma_so_dn
            FROM v_submit_add_wr_queue
            WHERE add_queue_stage = 'ready_for_live_submit'
              AND submit_ready_flag = 1
              AND count_rule_pass_flag = 1
            ORDER BY created_at ASC, portal_action_id ASC
            LIMIT 1
            """).fetchone()
    return clean_text(row["ma_so_dn"]) if row else ""


def write_temp_input(run_dir: Path, ma_so_dn: str) -> Path:
    input_path = run_dir / "input_msdn.csv"
    input_path.write_text("ma_so_dn\n" + ma_so_dn + "\n", encoding="utf-8")
    return input_path


def capture_add_wr_candidates(page: Any) -> dict[str, Any]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const isVisible = (el) => {
            const style = window.getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            return style.display !== "none"
              && style.visibility !== "hidden"
              && rect.width > 0
              && rect.height > 0;
          };
          const cssPath = (el) => {
            if (el.id) return "#" + CSS.escape(el.id);
            const parts = [];
            let current = el;
            while (current && current.nodeType === Node.ELEMENT_NODE && parts.length < 5) {
              let part = current.tagName.toLowerCase();
              if (current.className && typeof current.className === "string") {
                const firstClass = current.className.trim().split(/\\s+/).filter(Boolean)[0];
                if (firstClass) part += "." + CSS.escape(firstClass);
              }
              const parent = current.parentElement;
              if (parent) {
                const siblings = Array.from(parent.children)
                  .filter((item) => item.tagName === current.tagName);
                if (siblings.length > 1) part += `:nth-of-type(${siblings.indexOf(current) + 1})`;
              }
              parts.unshift(part);
              current = parent;
            }
            return parts.join(" > ");
          };
          const describe = (el, index) => ({
            index,
            tag: el.tagName.toLowerCase(),
            text: normalize(el.innerText || el.textContent || "").slice(0, 180),
            id: el.id || "",
            name: el.getAttribute("name") || "",
            type: el.getAttribute("type") || "",
            value: el.getAttribute("value") || "",
            placeholder: el.getAttribute("placeholder") || "",
            aria_label: el.getAttribute("aria-label") || "",
            selector_hint: cssPath(el),
          });
          const controls = Array.from(document.querySelectorAll(
            "button, input, textarea, select, a, [role='button']"
          ))
            .filter(isVisible)
            .map(describe);
          const warningLike = controls.filter((item) => {
            const haystack = [
              item.text, item.id, item.name, item.value, item.placeholder, item.aria_label
            ].join(" ").toLowerCase();
            return haystack.includes("cảnh báo")
              || haystack.includes("canh bao")
              || haystack.includes("warning")
              || haystack.includes("add")
              || haystack.includes("thêm")
              || haystack.includes("them");
          });
          const tables = Array.from(document.querySelectorAll("table"))
            .filter(isVisible)
            .map((table, index) => ({
              index,
              text: normalize(table.innerText || table.textContent || "").slice(0, 400),
              selector_hint: cssPath(table),
            }));
          return {
            page_title: document.title,
            page_url: location.href,
            captured_at: new Date().toISOString(),
            controls,
            warning_like_controls: warningLike,
            tables,
          };
        }
        """)


def save_mapping_artifacts(page: Any, run_dir: Path, prefix: str) -> None:
    screenshot_path = run_dir / f"{prefix}.png"
    html_path = run_dir / f"{prefix}.html"
    candidates_path = run_dir / f"{prefix}_candidate_selectors.json"
    page.screenshot(path=str(screenshot_path), full_page=True)
    html_path.write_text(page.content(), encoding="utf-8")
    candidates = capture_add_wr_candidates(page)
    candidates_path.write_text(
        json.dumps(candidates, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def slugify_token(value: str) -> str:
    token = "".join(ch.lower() if ch.isalnum() else "_" for ch in clean_text(value))
    return "_".join(part for part in token.split("_") if part) or "unknown"


def extract_warning_field_state(page: Any) -> dict[str, Any]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const isVisible = (el) => {
            const style = window.getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            return style.display !== "none"
              && style.visibility !== "hidden"
              && rect.width > 0
              && rect.height > 0;
          };
          const tryLabel = (el) => {
            if (el.id) {
              const byFor = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
              if (byFor) return normalize(byFor.innerText || byFor.textContent || "");
            }
            const container = el.closest("li, .form-group, .col-md-12, .col-sm-12, .col-xs-12");
            if (!container) return "";
            const anyLabel = container.querySelector("label");
            return anyLabel ? normalize(anyLabel.innerText || anyLabel.textContent || "") : "";
          };
          const hasValidationRequired = (nameOrId) => {
            if (!nameOrId) return false;
            const el = document.querySelector(
              `[data-valmsg-for="${CSS.escape(nameOrId)}"]`
            );
            if (!el) return false;
            const text = normalize(el.innerText || el.textContent || "");
            return text.length > 0;
          };
          const form = document.querySelector("form#create-form") || document;
          const controls = Array.from(form.querySelectorAll("input, textarea, select"))
            .filter((el) => {
              const type = normalize(el.getAttribute("type")).toLowerCase();
              if (type === "hidden") return false;
              const name = normalize(el.getAttribute("name")).toLowerCase();
              if (name === "__requestverificationtoken") return false;
              return true;
            });
          const fields = controls.map((el, index) => {
            const id = normalize(el.id || "");
            const name = normalize(el.getAttribute("name") || "");
            const tag = el.tagName.toLowerCase();
            const type = normalize(el.getAttribute("type") || "");
            const label = tryLabel(el);
            const placeholder = normalize(el.getAttribute("placeholder") || "");
            const requiredAttr = el.hasAttribute("required");
            const dataValRequired = normalize(el.getAttribute("data-val-required") || "");
            const requiredByValidation = hasValidationRequired(name) || hasValidationRequired(id);
            const visible = isVisible(el);
            const fieldKey = id || name || `${tag}_${index}`;
            return {
              field_key: fieldKey,
              id,
              name,
              tag,
              type,
              label,
              placeholder,
              visible,
              required: requiredAttr || dataValRequired.length > 0 || requiredByValidation,
              required_attr: requiredAttr,
              required_data_val: dataValRequired,
              required_validation_marker: requiredByValidation,
            };
          });
          const visibleFields = fields
            .filter((item) => item.visible)
            .map((item) => item.field_key);
          const requiredVisibleFields = fields
            .filter((item) => item.visible && item.required)
            .map((item) => item.field_key);
          const hiddenFields = fields
            .filter((item) => !item.visible)
            .map((item) => item.field_key);
          return {
            page_title: document.title,
            page_url: location.href,
            captured_at: new Date().toISOString(),
            visible_fields: visibleFields,
            required_visible_fields: requiredVisibleFields,
            hidden_fields: hiddenFields,
            fields,
          };
        }
        """)


def map_warning_case_option_variants(
    page: Any,
    run_dir: Path,
    worker: PortalBulkLookupWorker,
) -> Path:
    options = page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const select = document.querySelector("#REV_REASON_TYPE_ID");
          if (!select) return [];
          return Array.from(select.options).map((opt, index) => ({
            index,
            value: normalize(opt.value),
            label: normalize(opt.textContent || ""),
          }));
        }
        """)
    active_options = [item for item in options if clean_text(item.get("value"))]
    if not active_options:
        raise RuntimeError("Cannot map warning case options: no active options found.")

    variants: list[dict[str, Any]] = []
    for option in active_options:
        value = clean_text(option.get("value"))
        label = clean_text(option.get("label"))
        page.locator("#REV_REASON_TYPE_ID").first.select_option(value=value, timeout=15000)
        page.wait_for_timeout(1000)
        prefix = f"add_wr_option_{slugify_token(value)}_{slugify_token(label)[:48]}"
        save_mapping_artifacts(page, run_dir, prefix)
        state = extract_warning_field_state(page)
        variants.append(
            {
                "option_value": value,
                "option_label": label,
                "artifact_prefix": prefix,
                "visible_fields": state.get("visible_fields") or [],
                "required_visible_fields": state.get("required_visible_fields") or [],
                "hidden_fields": state.get("hidden_fields") or [],
                "fields": state.get("fields") or [],
            }
        )
        worker.collector.record_checkpoint(
            f"add_wr_option_mapped_{value}",
            "success",
            (
                f"{value} | {label} | "
                f"visible={len(state.get('visible_fields') or [])} | "
                f"required_visible={len(state.get('required_visible_fields') or [])}"
            ),
            "phase_2_add",
        )

    output = {
        "captured_at_utc": datetime.now(UTC).isoformat(),
        "page_url": page.url,
        "selector": "#REV_REASON_TYPE_ID",
        "option_count": len(active_options),
        "options": active_options,
        "variants": variants,
    }
    output_path = run_dir / "add_wr_option_variants.json"
    output_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    worker.collector.record_checkpoint(
        "add_wr_option_variants_saved",
        "success",
        str(output_path.resolve()),
        "phase_2_add",
    )
    return output_path


def parse_attachment_id(upload_row_code: str) -> str:
    token = clean_text(upload_row_code).upper()
    if token.startswith("ATTACH_"):
        suffix = token.removeprefix("ATTACH_")
        if suffix.isdigit():
            return suffix
    digits = normalize_digits(token)
    return digits


def inspect_upload_surface(page: Any) -> dict[str, Any]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const isVisible = (el) => {
            const style = window.getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            return style.display !== "none"
              && style.visibility !== "hidden"
              && rect.width > 0
              && rect.height > 0;
          };
          const cssPath = (el) => {
            if (el.id) return "#" + CSS.escape(el.id);
            const parts = [];
            let current = el;
            while (current && current.nodeType === Node.ELEMENT_NODE && parts.length < 6) {
              let part = current.tagName.toLowerCase();
              if (current.className && typeof current.className === "string") {
                const firstClass = current.className.trim().split(/\\s+/).filter(Boolean)[0];
                if (firstClass) part += "." + CSS.escape(firstClass);
              }
              const parent = current.parentElement;
              if (parent) {
                const siblings = Array.from(parent.children).filter(
                  (item) => item.tagName === current.tagName
                );
                if (siblings.length > 1) {
                  part += `:nth-of-type(${siblings.indexOf(current) + 1})`;
                }
              }
              parts.unshift(part);
              current = parent;
            }
            return parts.join(" > ");
          };
          const describe = (el) => ({
            tag: el.tagName.toLowerCase(),
            id: el.id || "",
            name: el.getAttribute("name") || "",
            type: el.getAttribute("type") || "",
            text: normalize(el.innerText || el.textContent || "").slice(0, 200),
            value: el.getAttribute("value") || "",
            placeholder: el.getAttribute("placeholder") || "",
            selector_hint: cssPath(el),
          });
          const fileInputs = Array.from(document.querySelectorAll("input[type='file']"))
            .filter(isVisible)
            .map(describe);
          const dialogs = Array.from(
            document.querySelectorAll(".modal, [role='dialog'], .ui-dialog, .bootbox")
          )
            .filter(isVisible)
            .map((el) => ({
              ...describe(el),
              title: normalize(
                (el.querySelector(".modal-title, .ui-dialog-title, h4, h5") || {}).innerText || ""
              ),
            }));
          const confirmButtons = Array.from(
            document.querySelectorAll("button, input[type='button'], input[type='submit'], a")
          )
            .filter(isVisible)
            .map(describe)
            .filter((item) => {
              const hay = [item.text, item.id, item.name, item.value].join(" ").toLowerCase();
              return hay.includes("tải lên")
                || hay.includes("tai len")
                || hay.includes("upload")
                || hay.includes("lưu")
                || hay.includes("luu")
                || hay.includes("xác nhận")
                || hay.includes("xac nhan")
                || hay.includes("đóng")
                || hay.includes("dong")
                || hay.includes("hủy")
                || hay.includes("huy")
                || hay.includes("chọn tệp")
                || hay.includes("chon tep")
                || hay.includes("choose file");
            });
          const iframes = Array.from(document.querySelectorAll("iframe"))
            .filter(isVisible)
            .map(describe);
          return {
            page_url: location.href,
            page_title: document.title,
            captured_at: new Date().toISOString(),
            file_inputs_visible: fileInputs,
            dialogs_visible: dialogs,
            candidate_confirm_buttons: confirmButtons,
            iframes_visible: iframes,
          };
        }
        """)


def map_upload_popup(
    page: Any,
    run_dir: Path,
    worker: PortalBulkLookupWorker,
    *,
    upload_row_code: str,
) -> Path:
    attachment_id = parse_attachment_id(upload_row_code)
    base_selector = "a[data-ajax='true'][href*='/Uploader/UplodMultiple']"
    row_selector = (
        f'a[data-ajax-success*="multipleFiles_addMode({attachment_id}"]' if attachment_id else ""
    )
    anchor = page.locator(row_selector).first if row_selector else page.locator(base_selector).first
    if not anchor.count():
        anchor = page.locator(base_selector).first
    if not anchor.count():
        raise RuntimeError("Cannot find upload link for ADD_WR attachment section.")

    anchor_meta = anchor.evaluate("""
        (el) => ({
          text: (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim(),
          href: el.getAttribute('href') || '',
          id: el.id || '',
          name: el.getAttribute('name') || '',
          data_ajax_success: el.getAttribute('data-ajax-success') || '',
          data_ajax_update: el.getAttribute('data-ajax-update') || '',
        })
        """)
    save_mapping_artifacts(page, run_dir, f"add_wr_upload_before_click_{upload_row_code.lower()}")

    def overlay_visible() -> bool:
        overlay = page.locator(".blockUI.blockOverlay").first
        if overlay.count() <= 0:
            return False
        try:
            return overlay.is_visible()
        except Exception:
            return False

    def wait_overlay_clear(timeout_ms: int = 12000) -> bool:
        elapsed = 0
        while elapsed < timeout_ms:
            if not overlay_visible():
                return True
            page.wait_for_timeout(250)
            elapsed += 250
        return not overlay_visible()

    wait_overlay_clear(timeout_ms=8000)
    page_refs_before = {id(p): p for p in page.context.pages}
    popup_page = None
    popup_trigger = "same_page_modal_or_inline"
    click_error = ""
    clicked = False
    for attempt in range(1, 4):
        try:
            anchor.click(timeout=8000)
            clicked = True
            break
        except PlaywrightTimeoutError as exc:
            click_error = f"{type(exc).__name__}: {exc}"
            wait_overlay_clear(timeout_ms=5000)
    if not clicked:
        try:
            anchor.click(timeout=8000, force=True)
            clicked = True
            popup_trigger = "same_page_force_click"
        except Exception as exc:
            click_error = f"{type(exc).__name__}: {exc}"
    if not clicked:
        try:
            anchor.evaluate("el => el.click()")
            clicked = True
            popup_trigger = "same_page_js_click"
        except Exception as exc:
            click_error = f"{type(exc).__name__}: {exc}"
    if not clicked:
        raise RuntimeError(f"Upload link click failed after retry/fallback: {click_error}")

    page.wait_for_timeout(1800)
    page_refs_after = {id(p): p for p in page.context.pages}
    new_popup_candidates = [
        page_item
        for page_id, page_item in page_refs_after.items()
        if page_id not in page_refs_before
    ]
    if new_popup_candidates:
        popup_page = new_popup_candidates[0]
        popup_trigger = "popup_page"

    output: dict[str, Any] = {
        "captured_at_utc": datetime.now(UTC).isoformat(),
        "upload_row_code": clean_text(upload_row_code).upper(),
        "attachment_id": attachment_id,
        "anchor_selector_attempted": row_selector or base_selector,
        "anchor_meta": anchor_meta,
        "popup_trigger": popup_trigger,
        "main_page_url": page.url,
        "click_retry_policy": {
            "max_retry": 3,
            "fallback_order": ["normal_click", "force_click", "js_click"],
        },
    }

    if popup_page is not None:
        popup_page.wait_for_timeout(1600)
        save_mapping_artifacts(
            popup_page, run_dir, f"add_wr_upload_popup_page_{upload_row_code.lower()}"
        )
        output["popup_page"] = inspect_upload_surface(popup_page)
        output["popup_page"]["url"] = popup_page.url
        try:
            popup_page.close()
        except Exception:
            pass
    else:
        save_mapping_artifacts(
            page, run_dir, f"add_wr_upload_after_click_{upload_row_code.lower()}"
        )
        output["main_page_after_click"] = inspect_upload_surface(page)
        close_mode = "not_required"
        cancel_btn = page.locator("#Cancel_btn").first
        if cancel_btn.count():
            try:
                cancel_btn.click(timeout=5000)
                page.wait_for_timeout(600)
                close_mode = "cancel_button_clicked"
            except Exception:
                try:
                    cancel_btn.click(timeout=5000, force=True)
                    page.wait_for_timeout(600)
                    close_mode = "cancel_button_force_clicked"
                except Exception:
                    close_mode = "cancel_button_click_failed"
        output["inline_surface_close_mode"] = close_mode

    output_path = run_dir / f"add_wr_upload_popup_map_{upload_row_code.lower()}.json"
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    worker.collector.record_checkpoint(
        f"add_wr_upload_popup_mapped_{upload_row_code.lower()}",
        "success",
        str(output_path.resolve()),
        "phase_2_add",
    )
    return output_path


def resolve_upload_row_codes(*, map_all: bool, raw_value: str) -> list[str]:
    if map_all:
        return DEFAULT_UPLOAD_ROW_CODES
    tokens = [clean_text(part).upper() for part in str(raw_value or "").split(",")]
    cleaned = [token for token in tokens if token]
    return cleaned or ["ATTACH_1792"]


def page_signature(page: Any) -> str:
    try:
        payload = page.evaluate("""
            () => JSON.stringify({
              url: location.href,
              title: document.title,
              text: (document.body.innerText || "").replace(/\\s+/g, " ").slice(0, 4000)
            })
            """)
    except Exception:
        payload = f"{page.url}|{page.title()}"
    return hashlib.sha256(str(payload).encode("utf-8", errors="ignore")).hexdigest()


def hold_with_change_snapshots(
    page: Any,
    run_dir: Path,
    *,
    hold_seconds: float,
    interval_seconds: float,
) -> None:
    remaining_ms = int(max(0.0, hold_seconds) * 1000)
    interval_ms = int(max(2.0, interval_seconds) * 1000)
    last_signature = page_signature(page)
    event_path = run_dir / "live_monitor_events.jsonl"
    snapshot_index = 0
    while remaining_ms > 0:
        wait_ms = min(interval_ms, remaining_ms)
        page.wait_for_timeout(wait_ms)
        remaining_ms -= wait_ms
        current_signature = page_signature(page)
        if current_signature == last_signature:
            continue
        snapshot_index += 1
        prefix = f"add_wr_live_snapshot_{snapshot_index:03d}"
        save_mapping_artifacts(page, run_dir, prefix)
        event = {
            "captured_at": datetime.now(UTC).isoformat(),
            "prefix": prefix,
            "page_title": page.title(),
            "page_url": page.url,
            "signature": current_signature,
        }
        with event_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")
        last_signature = current_signature


def normalize_digits(value: Any) -> str:
    return "".join(ch for ch in str(value or "") if ch.isdigit())


def find_result_table_matching_code(page: Any, ma_so_dn: str) -> dict[str, Any]:
    expected_digits = normalize_digits(ma_so_dn)
    tables = page.locator("table")
    table_count = min(20, tables.count())
    for table_index in range(table_count):
        table = tables.nth(table_index)
        try:
            if not table.is_visible():
                continue
        except Exception:
            continue
        rows = table.locator("tbody tr")
        if rows.count() <= 0:
            rows = table.locator("tr:has(td)")
        row_count = rows.count()
        if row_count <= 0:
            continue
        headers = [clean_text(item) for item in table.locator("thead th").all_inner_texts()]
        for row_index in range(row_count):
            row = rows.nth(row_index)
            cells = row.locator("td")
            values: list[str] = []
            for cell_index in range(cells.count()):
                values.append(clean_text(cells.nth(cell_index).inner_text()))
            row_digits = normalize_digits(" ".join(values))
            if expected_digits and expected_digits in row_digits:
                row_map = {
                    headers[index] if index < len(headers) else f"col_{index + 1}": values[index]
                    for index in range(len(values))
                }
                return {
                    "has_rows": True,
                    "matched_expected_code": True,
                    "table": table,
                    "headers": headers,
                    "row_index": row_index,
                    "first_row": row_map,
                    "table_index": table_index,
                }
    return {
        "has_rows": False,
        "matched_expected_code": False,
        "table": None,
        "headers": [],
        "row_index": 0,
        "first_row": {},
        "table_index": -1,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Open one BHS detail page for ADD_WR selector mapping."
    )
    parser.add_argument(
        "--ma-so-dn",
        default="",
        help="MSDN to open. Default: first ready row from v_submit_add_wr_queue.",
    )
    parser.add_argument(
        "--hold-seconds",
        type=float,
        default=1800.0,
        help="Keep browser visible after opening detail page.",
    )
    parser.add_argument(
        "--snapshot-interval-seconds",
        type=float,
        default=8.0,
        help="Capture a new artifact only when page content changes during hold.",
    )
    parser.add_argument(
        "--click-add-warning",
        action="store_true",
        help="After opening enterprise detail, click action button 'Them canh bao'.",
    )
    parser.add_argument(
        "--map-warning-options",
        action="store_true",
        help="On ADD_WR page, map all #REV_REASON_TYPE_ID options and capture per-option fields.",
    )
    parser.add_argument(
        "--map-upload-popup",
        action="store_true",
        help="Click one upload link in Section 3 and capture popup/modal file selectors.",
    )
    parser.add_argument(
        "--upload-row-code",
        default="ATTACH_1792",
        help="Attachment row code(s) for upload popup mapping. Comma-separated allowed.",
    )
    parser.add_argument(
        "--map-upload-popup-all",
        action="store_true",
        help="Map upload popup for all known attachment rows: 1792,1793,1794,1795,1796,1797,1964.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    ma_so_dn = clean_text(args.ma_so_dn) or resolve_ready_add_wr_code()
    if not ma_so_dn:
        raise RuntimeError("No MSDN provided and no ready ADD_WR queue row found.")

    run_dir = DEFAULT_OUTPUT_DIR / f"{utc_stamp()}_add_wr_{ma_so_dn}"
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

    worker.collector.start()
    worker.collector.record_phase(
        "phase_2_add",
        "P2.1 ADD_WR selector mapping",
        "started",
        10,
        f"Opening BHS for ADD_WR mapping: {ma_so_dn}",
    )
    click_add_warning = bool(
        args.click_add_warning
        or args.map_warning_options
        or args.map_upload_popup
        or args.map_upload_popup_all
    )
    opened = False
    with sync_playwright() as playwright:
        context = worker._open_context(playwright)
        try:
            page = context.pages[0] if context.pages else context.new_page()
            worker._login(page)
            worker._goto_with_retry(
                page,
                worker._business_module_url(),
                checkpoint_name="add_wr_business_module_route",
                success_message_builder=lambda: page.url,
            )
            page.wait_for_timeout(1500)
            if not worker._has_search_input(page):
                worker._open_business_module(page)
            pre_submit_error = worker._submit_search(page, ma_so_dn, wait_after_submit=True)
            if pre_submit_error is not None:
                save_mapping_artifacts(page, run_dir, "add_wr_search_failed")
                raise RuntimeError(pre_submit_error.get("message") or "Search failed.")
            table_data = find_result_table_matching_code(page, ma_so_dn)
            if not table_data.get("has_rows"):
                save_mapping_artifacts(page, run_dir, "add_wr_search_no_matching_row")
                raise RuntimeError("Search returned no result row.")
            if not table_data.get("matched_expected_code"):
                save_mapping_artifacts(page, run_dir, "add_wr_search_code_mismatch")
                raise RuntimeError("Search result row does not match target MSDN.")
            worker.collector.record_checkpoint(
                "add_wr_bhs_search_result_verified",
                "success",
                f"{ma_so_dn}: result row matched",
                "phase_2_add",
            )
            opened = worker._click_company_name(
                page,
                table_data["table"],
                table_data["headers"],
                row_index=int(table_data.get("row_index") or 0),
            )
            if not opened:
                raise RuntimeError("Could not click enterprise name result.")
            page.wait_for_timeout(1500)
            worker.collector.record_checkpoint(
                "add_wr_bhs_detail_opened",
                "success",
                f"{ma_so_dn}: {page.url}",
                "phase_2_add",
            )
            save_mapping_artifacts(page, run_dir, "add_wr_detail_opened")
            worker.collector.record_checkpoint(
                "add_wr_mapping_artifacts_captured",
                "success",
                str(run_dir.resolve()),
                "phase_2_add",
            )
            if click_add_warning:
                add_button = page.locator("a.a-btn[href^='/EntWarning/Create/']").first
                if not add_button.count():
                    save_mapping_artifacts(page, run_dir, "add_wr_button_not_found")
                    raise RuntimeError("Cannot find action button 'Them canh bao'.")
                add_button.click(timeout=15000)
                page.wait_for_timeout(1800)
                worker.collector.record_checkpoint(
                    "add_wr_action_button_clicked",
                    "success",
                    f"{ma_so_dn}: {page.url}",
                    "phase_2_add",
                )
                save_mapping_artifacts(page, run_dir, "add_wr_create_opened")
                if args.map_warning_options:
                    option_output = map_warning_case_option_variants(page, run_dir, worker)
                    print(f"[INFO] Option variants mapped: {option_output}")
                if args.map_upload_popup or args.map_upload_popup_all:
                    upload_row_codes = resolve_upload_row_codes(
                        map_all=bool(args.map_upload_popup_all),
                        raw_value=clean_text(args.upload_row_code),
                    )
                    upload_outputs: list[str] = []
                    upload_failures: list[str] = []
                    for upload_row_code in upload_row_codes:
                        try:
                            upload_map_output = map_upload_popup(
                                page,
                                run_dir,
                                worker,
                                upload_row_code=upload_row_code,
                            )
                            upload_outputs.append(str(upload_map_output))
                            print(f"[INFO] Upload popup mapped: {upload_map_output}")
                        except Exception as exc:  # noqa: BLE001 - continue mapping next row
                            upload_failures.append(f"{upload_row_code}: {exc}")
                            worker.collector.record_checkpoint(
                                f"add_wr_upload_popup_map_failed_{upload_row_code.lower()}",
                                "failed",
                                str(exc),
                                "phase_2_add",
                            )
                    summary = {
                        "captured_at_utc": datetime.now(UTC).isoformat(),
                        "upload_row_codes": upload_row_codes,
                        "mapped_outputs": upload_outputs,
                        "failures": upload_failures,
                    }
                    summary_path = run_dir / "add_wr_upload_popup_map_summary.json"
                    summary_path.write_text(
                        json.dumps(summary, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    print(f"[INFO] Upload popup map summary: {summary_path}")
            print(f"[INFO] Opened ADD_WR BHS: {ma_so_dn}")
            print(f"[INFO] Mapping artifacts: {run_dir}")
            print(f"[INFO] Click add warning: {bool(click_add_warning)}")
            print(f"[INFO] Map warning options: {bool(args.map_warning_options)}")
            print(f"[INFO] Map upload popup: {bool(args.map_upload_popup)}")
            print(f"[INFO] Map upload popup all: {bool(args.map_upload_popup_all)}")
            print(f"[INFO] Browser hold seconds: {float(args.hold_seconds):.1f}")
            hold_with_change_snapshots(
                page,
                run_dir,
                hold_seconds=float(args.hold_seconds),
                interval_seconds=float(args.snapshot_interval_seconds),
            )
        finally:
            context.close()
            worker.collector.record_phase(
                "phase_2_add",
                "P2.1 ADD_WR selector mapping",
                "completed" if opened else "needs_review",
                100 if opened else 50,
                f"Opened={opened}; ma_so_dn={ma_so_dn}",
            )
            worker.collector.stop(finalize=True)
    return 0 if opened else 2


if __name__ == "__main__":
    raise SystemExit(main())
