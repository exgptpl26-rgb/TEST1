"""Open one BHS ADD_VIO form and focus the violation basis field.

Safety contract:
- search and open the enterprise detail page;
- click only the ADD_VIO action button and the SOURCE_REV_ID field;
- do not fill dates/text, save, submit, or upload files;
- capture artifacts so the selector mapping can be audited later.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from portal_bulk_lookup_worker import (
    LOGIN_PASSWORD_SELECTOR,
    LOGIN_SUBMIT_SELECTOR,
    LOGIN_USER_SELECTOR,
    PortalBulkLookupWorker,
    looks_logged_in,
)
from portal_config import load_portal_config
from portal_open_add_wr_mapper import (
    capture_add_wr_candidates,
    find_result_table_matching_code,
    save_mapping_artifacts,
    utc_stamp,
)
from sqlite_store import clean_text, searchable_text

try:
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("Playwright is not installed. Run setup.bat first.") from exc

DEFAULT_OUTPUT_DIR = Path("runtime/portal_add_vio_mapper")
ADD_VIO_BUTTON_SELECTOR = "a.a-btn[href^='/EntViolation/Create/']"
ADD_VIO_FORM_SELECTOR = "form#create-form[action^='/EntViolation/Create/']"
VIO_CASE_SELECTOR = "#REV_REASON_TYPE_ID"
VIO_BASIS_SELECTOR = "#SOURCE_REV_ID"
VIO_BASIS_SELECT2_SELECTOR = "#select2-SOURCE_REV_ID-container"
VIO_BASIS_SELECT2_CLICK_SELECTOR = (
    "span.select2-selection[aria-labelledby='select2-SOURCE_REV_ID-container']"
)
VIO_START_DATE_SELECTOR = "#START_DATE"
VIO_END_DATE_SELECTOR = "#END_DATE"
VIO_ALERT_DATE_SELECTOR = "#ALERT_DATE"
VIO_SOURCE_TEXT_SELECTOR = "#SOURCE_REVOCATION"
VIO_REASON_TEXT_SELECTOR = "#REASON_REMOVAL"
VIO_DECISION_TEXT_SELECTOR = "#DECISION_VIOLATION"
VIO_RECEIVED_TEXT_SELECTOR = "#RECEIVED_VIOLATION"
UPLOAD_FILE_INPUT_SELECTOR = "#UploadedFiles"
UPLOAD_CONFIRM_BUTTON_SELECTOR = "#Submit_btn"
UPLOAD_CLOSE_BUTTON_SELECTOR = "#Cancel_btn"
UPLOAD_ROW_ALIASES = {
    "ATTACH_1792": "Ban an, quyet dinh cua Toa an",
    "ATTACH_1793": "Van ban cua co quan thi hanh an dan su",
    "ATTACH_1794": "Van ban cua co quan thue",
    "ATTACH_1795": "Van ban cua co quan cong an",
    "ATTACH_1796": "Ket luan cua co quan thanh tra",
    "ATTACH_1797": "Thong bao vi pham cua Phong Dang ky kinh doanh",
    "ATTACH_1964": "Khac",
    "UP_01": "Ban an, quyet dinh cua Toa an",
    "UP_02": "Van ban cua co quan thi hanh an dan su",
    "UP_03": "Van ban cua co quan thue",
    "UP_04": "Van ban cua co quan cong an",
    "UP_05": "Ket luan cua co quan thanh tra",
    "UP_06": "Thong bao vi pham cua Phong Dang ky kinh doanh",
    "UP_07": "Khac",
    "TOAAN": "Ban an, quyet dinh cua Toa an",
    "THIHANHAN": "Van ban cua co quan thi hanh an dan su",
    "THUE": "Van ban cua co quan thue",
    "CONGAN": "Van ban cua co quan cong an",
    "THANHTRA": "Ket luan cua co quan thanh tra",
    "DKKD": "Thong bao vi pham cua Phong Dang ky kinh doanh",
    "OTHER": "Khac",
}


def load_fill_payload(args: argparse.Namespace) -> dict[str, str]:
    payload = {
        "violation_start_date": clean_text(args.start_date),
        "violation_end_date": clean_text(args.end_date),
        "violation_alert_date": clean_text(args.alert_date),
        "violation_source_text": clean_text(args.source_text),
        "violation_reason_text": clean_text(args.reason_text),
        "violation_decision_text": clean_text(args.decision_text),
        "violation_received_text": clean_text(args.received_text),
    }
    if not args.fill_json:
        return payload

    json_path = Path(args.fill_json).expanduser().resolve()
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise RuntimeError(f"Fill JSON must be an object: {json_path}")

    merged = payload.copy()
    for key in merged:
        json_value = clean_text(raw.get(key))
        if json_value:
            merged[key] = json_value
    return merged


def has_fill_payload(fill_payload: dict[str, str]) -> bool:
    return any(clean_text(value) for value in fill_payload.values())


def parse_upload_files(raw_value: str) -> list[Path]:
    files: list[Path] = []
    for item in (raw_value or "").split("|"):
        text = clean_text(item)
        if not text:
            continue
        path = Path(text).expanduser().resolve()
        if not path.exists() or not path.is_file():
            raise RuntimeError(f"Upload file not found: {path}")
        files.append(path)
    return files


def wait_for_result_table_matching_code(
    page: Any,
    ma_so_dn: str,
    *,
    timeout_ms: int = 30000,
    poll_ms: int = 500,
) -> dict[str, Any]:
    """Wait for the AJAX search table to finish rendering the expected row."""
    deadline = page.evaluate("() => Date.now()") + timeout_ms
    last_table_data: dict[str, Any] = {}
    while page.evaluate("() => Date.now()") <= deadline:
        table_data = find_result_table_matching_code(page, ma_so_dn)
        last_table_data = table_data
        if table_data.get("has_rows") and table_data.get("matched_expected_code"):
            return table_data
        page.wait_for_timeout(poll_ms)
    return last_table_data or find_result_table_matching_code(page, ma_so_dn)


def set_input_value(page: Any, selector: str, value: str) -> None:
    locator = page.locator(selector).first
    locator.wait_for(timeout=15000)
    locator.scroll_into_view_if_needed()
    locator.click(timeout=15000)
    locator.fill("")
    locator.fill(value)
    page.evaluate(
        """(params) => {
            const el = document.querySelector(params.selector);
            if (!el) return;
            el.value = params.value;
            el.dispatchEvent(new Event("input", { bubbles: true }));
            el.dispatchEvent(new Event("change", { bubbles: true }));
            if (window.jQuery) {
              window.jQuery(el).trigger("input");
              window.jQuery(el).trigger("change");
            }
        }""",
        {"selector": selector, "value": value},
    )
    page.wait_for_timeout(250)


def capture_add_vio_upload_rows(page: Any) -> list[dict[str, Any]]:
    rows = page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          return Array.from(document.querySelectorAll("#dvlstAttachFile tbody tr")).map((tr, index) => {
            const cells = Array.from(tr.querySelectorAll("td"));
            const labelCell = cells.length > 1 ? cells[1] : null;
            const label = normalize(labelCell ? (labelCell.innerText || labelCell.textContent || "") : "");
            const countInput = tr.querySelector("input[name^='listAttachFia']");
            const uploadAnchor = tr.querySelector("td.action-upl a");
            const ajaxSuccess = uploadAnchor ? (uploadAnchor.getAttribute("data-ajax-success") || "") : "";
            const href = uploadAnchor ? (uploadAnchor.getAttribute("href") || "") : "";
            const attachmentMatch = ajaxSuccess.match(/multipleFiles_addMode\\((\\d+)/)
              || href.match(/ENTERPRISE_ATTACHMENT_ID=(\\d+)/);
            return {
              row_index: index + 1,
              row_label_vi: label,
              attachment_id: attachmentMatch ? attachmentMatch[1] : "",
              count_input_id: countInput ? (countInput.id || "") : "",
              count_input_name: countInput ? (countInput.getAttribute("name") || "") : "",
              upload_ajax_success: ajaxSuccess,
              upload_href: href,
            };
          });
        }
        """)
    return rows if isinstance(rows, list) else []


def resolve_add_vio_upload_row(page: Any, requested_row_code: str) -> dict[str, Any]:
    normalized_request = clean_text(requested_row_code).upper()
    if not normalized_request:
        raise RuntimeError("Missing ADD_VIO upload row code.")

    rows = capture_add_vio_upload_rows(page)
    if not rows:
        raise RuntimeError("ADD_VIO upload rows are not visible on portal.")

    alias_label = clean_text(UPLOAD_ROW_ALIASES.get(normalized_request, requested_row_code))
    requested_search = searchable_text(alias_label)
    requested_numeric = clean_text(normalized_request.removeprefix("ATTACH_"))

    for row in rows:
        row_label_search = searchable_text(row.get("row_label_vi"))
        if row_label_search and row_label_search == requested_search:
            return {
                "requested_row_code": requested_row_code,
                "resolved_by": "row_label_exact",
                "requested_alias_label": alias_label,
                **row,
            }

    for row in rows:
        attachment_id = clean_text(row.get("attachment_id"))
        if requested_numeric and attachment_id == requested_numeric:
            return {
                "requested_row_code": requested_row_code,
                "resolved_by": "attachment_id_exact",
                "requested_alias_label": alias_label,
                **row,
            }

    for row in rows:
        row_label_search = searchable_text(row.get("row_label_vi"))
        if requested_search and requested_search in row_label_search:
            return {
                "requested_row_code": requested_row_code,
                "resolved_by": "row_label_contains",
                "requested_alias_label": alias_label,
                **row,
            }

    raise RuntimeError(
        "Cannot resolve ADD_VIO upload row. " f"requested={requested_row_code}; visible_rows={rows}"
    )


def fill_add_vio_form(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    fill_payload: dict[str, str],
    run_dir: Path,
) -> None:
    date_map = (
        ("VIO_START_DATE", VIO_START_DATE_SELECTOR, fill_payload.get("violation_start_date", "")),
        ("VIO_END_DATE", VIO_END_DATE_SELECTOR, fill_payload.get("violation_end_date", "")),
        ("VIO_ALERT_DATE", VIO_ALERT_DATE_SELECTOR, fill_payload.get("violation_alert_date", "")),
    )
    for step_name, selector, value in date_map:
        text = clean_text(value)
        if not text:
            continue
        set_input_value(page, selector, text)
        worker.collector.record_checkpoint(
            f"add_vio_{step_name.lower()}_filled",
            "success",
            f"{selector}={text}",
            "phase_2_add",
        )

    text_map = (
        ("CanCu_CELL_01", VIO_SOURCE_TEXT_SELECTOR, fill_payload.get("violation_source_text", "")),
        ("LyDo_CELL_02", VIO_REASON_TEXT_SELECTOR, fill_payload.get("violation_reason_text", "")),
        (
            "NoiDung_CELL_03",
            VIO_DECISION_TEXT_SELECTOR,
            fill_payload.get("violation_decision_text", ""),
        ),
        (
            "NoiNhan_CELL_04",
            VIO_RECEIVED_TEXT_SELECTOR,
            fill_payload.get("violation_received_text", ""),
        ),
    )
    for cell_name, selector, value in text_map:
        text = clean_text(value)
        if not text:
            continue
        set_input_value(page, selector, text)
        worker.collector.record_checkpoint(
            f"add_vio_{cell_name.lower()}_filled",
            "success",
            f"{selector}: length={len(text)}",
            "phase_2_add",
        )

    save_add_vio_state(page, run_dir, "add_vio_prefill_completed")


def upload_add_vio_row_files(
    worker: PortalBulkLookupWorker,
    page: Any,
    *,
    row_code: str,
    upload_files: list[Path],
    run_dir: Path,
) -> None:
    normalized_row_code = clean_text(row_code).upper()
    resolved_row = resolve_add_vio_upload_row(page, normalized_row_code)
    attachment_id = clean_text(resolved_row.get("attachment_id"))
    if not attachment_id:
        raise RuntimeError(f"Resolved ADD_VIO upload row without attachment id: {resolved_row}")
    anchor_selector = f'a[data-ajax-success*="multipleFiles_addMode({attachment_id}"]'
    (run_dir / f"add_vio_upload_row_resolution_{normalized_row_code}.json").write_text(
        json.dumps(resolved_row, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    worker.collector.record_checkpoint(
        "add_vio_upload_row_resolved",
        "success",
        (
            f"{normalized_row_code} -> row_{resolved_row.get('row_index')} -> "
            f"{resolved_row.get('row_label_vi')} -> attachment_id={attachment_id}"
        ),
        "phase_2_add",
    )

    for index, file_path in enumerate(upload_files, start=1):
        anchor = page.locator(anchor_selector).first
        anchor.wait_for(timeout=15000)
        anchor.scroll_into_view_if_needed()
        anchor.click(timeout=15000)
        page.wait_for_timeout(1200)

        file_input = page.locator(UPLOAD_FILE_INPUT_SELECTOR).first
        file_input.wait_for(timeout=15000)
        file_input.set_input_files(str(file_path))
        page.wait_for_timeout(500)

        worker.collector.record_checkpoint(
            "add_vio_upload_file_selected",
            "success",
            f"{normalized_row_code} -> {file_path.name}",
            "phase_2_add",
        )

        confirm_button = page.locator(UPLOAD_CONFIRM_BUTTON_SELECTOR).first
        confirm_button.wait_for(timeout=15000)
        confirm_button.click(timeout=15000)
        page.wait_for_timeout(1800)

        worker.collector.record_checkpoint(
            "add_vio_upload_file_confirmed",
            "success",
            f"{normalized_row_code} -> file_{index:02d} -> {file_path.name}",
            "phase_2_add",
        )
        save_add_vio_state(page, run_dir, f"add_vio_upload_{normalized_row_code}_{index:02d}")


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
        checkpoint_name="add_vio_portal_opened",
        success_message_builder=lambda: page.url,
        attempts=attempts,
        timeout_ms=timeout_ms,
    )
    worker.collector.record_checkpoint("add_vio_portal_opened", "success", page.url, "phase_3")
    if looks_logged_in(page):
        worker.collector.record_checkpoint(
            "add_vio_portal_login_completed",
            "success",
            "session_reused",
            "phase_3",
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
        raise RuntimeError("Cannot confirm portal login state for ADD_VIO mapper.")
    worker.collector.record_checkpoint(
        "add_vio_portal_login_completed",
        "success",
        page.url,
        "phase_3",
    )


def capture_add_vio_state(page: Any) -> dict[str, Any]:
    return page.evaluate("""
        () => {
          const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
          const isVisible = (el) => {
            if (!el) return false;
            const style = window.getComputedStyle(el);
            if (!style) return false;
            if (style.display === "none" || style.visibility === "hidden") return false;
            const rect = el.getBoundingClientRect();
            return rect.width > 0 && rect.height > 0;
          };
          const optionList = (selector) => Array.from(document.querySelectorAll(`${selector} option`))
            .map((option) => ({
              value: option.value || "",
              text: normalize(option.innerText || option.textContent || ""),
              selected: option.selected === true,
            }))
            .filter((item) => item.value || item.text);
          const control = (selector) => {
            const el = document.querySelector(selector);
            if (!el) return null;
            return {
              id: el.id || "",
              name: el.getAttribute("name") || "",
              tag: el.tagName.toLowerCase(),
              value: el.value || "",
              placeholder: el.getAttribute("placeholder") || "",
              visible: isVisible(el),
              required: el.hasAttribute("required")
                || Boolean(el.getAttribute("data-val-required")),
              data_val_required: el.getAttribute("data-val-required") || "",
            };
          };
          const textFieldDefs = [
            {
              portal_label: "Can cu",
              technical_field: "VIO_SOURCE_TEXT",
              selector: "#SOURCE_REVOCATION",
            },
            {
              portal_label: "Ly do/Yeu cau bao cao cu the",
              technical_field: "VIO_REASON_TEXT",
              selector: "#REASON_REMOVAL",
            },
            {
              portal_label: "Noi dung",
              technical_field: "VIO_DECISION_TEXT",
              selector: "#DECISION_VIOLATION",
            },
            {
              portal_label: "Noi nhan",
              technical_field: "VIO_RECEIVED_TEXT",
              selector: "#RECEIVED_VIOLATION",
            },
          ];
          const textFieldSurface = textFieldDefs.map((item, index) => {
            const controlMeta = control(item.selector);
            const el = document.querySelector(item.selector);
            return {
              khung_index: index + 1,
              portal_label: item.portal_label,
              technical_field: item.technical_field,
              selector: item.selector,
              visible_now: isVisible(el),
              required_now: Boolean(controlMeta && controlMeta.required),
              placeholder: controlMeta ? controlMeta.placeholder : "",
              value_length: controlMeta && controlMeta.value ? controlMeta.value.length : 0,
            };
          });
          const visibleTextFields = textFieldSurface.filter((item) => item.visible_now);
          const requiredVisibleTextFields = visibleTextFields.filter((item) => item.required_now);
          const hiddenTextFields = textFieldSurface.filter((item) => !item.visible_now);
          return {
            page_title: document.title,
            page_url: location.href,
            captured_at: new Date().toISOString(),
            form_found: Boolean(document.querySelector("form#create-form[action^='/EntViolation/Create/']")),
            add_vio_fields: {
              violation_case: control("#REV_REASON_TYPE_ID"),
              violation_basis: control("#SOURCE_REV_ID"),
              start_date: control("#START_DATE"),
              end_date: control("#END_DATE"),
              alert_date: control("#ALERT_DATE"),
              source_textarea: control("#SOURCE_REVOCATION"),
              reason_textarea: control("#REASON_REMOVAL"),
              decision_textarea: control("#DECISION_VIOLATION"),
              received_textarea: control("#RECEIVED_VIOLATION"),
            },
            text_field_surface: textFieldSurface,
            visible_text_fields: visibleTextFields,
            visible_text_field_count: visibleTextFields.length,
            required_visible_text_fields: requiredVisibleTextFields,
            required_visible_text_field_count: requiredVisibleTextFields.length,
            hidden_text_fields: hiddenTextFields,
            hidden_text_field_count: hiddenTextFields.length,
            violation_case_options: optionList("#REV_REASON_TYPE_ID"),
            violation_basis_options: optionList("#SOURCE_REV_ID"),
          };
        }
        """)


def save_add_vio_state(page: Any, run_dir: Path, prefix: str) -> None:
    save_mapping_artifacts(page, run_dir, prefix)
    state_payload = capture_add_vio_state(page)
    state_path = run_dir / f"{prefix}_add_vio_state.json"
    state_path.write_text(
        __import__("json").dumps(state_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    summary_path = run_dir / f"{prefix}_input_text_surface_summary.md"
    visible_fields = state_payload.get("visible_text_fields") or []
    required_fields = state_payload.get("required_visible_text_fields") or []
    hidden_fields = state_payload.get("hidden_text_fields") or []
    summary_lines = [
        "# ADD_VIO Input Text Surface Summary",
        "",
        f"- visible_text_field_count: `{state_payload.get('visible_text_field_count', 0)}`",
        f"- required_visible_text_field_count: `{state_payload.get('required_visible_text_field_count', 0)}`",
        f"- hidden_text_field_count: `{state_payload.get('hidden_text_field_count', 0)}`",
        "",
        "## Visible Text Fields",
        "",
    ]
    if visible_fields:
        summary_lines.append(
            "| Khung | Portal label | Technical field | Selector | Required now | Placeholder |"
        )
        summary_lines.append("|---|---|---|---|---|---|")
        for item in visible_fields:
            summary_lines.append(
                f"| `{item.get('khung_index', '')}` | `{item.get('portal_label', '')}` | "
                f"`{item.get('technical_field', '')}` | `{item.get('selector', '')}` | "
                f"`{'co' if item.get('required_now') else 'khong'}` | `{item.get('placeholder', '')}` |"
            )
    else:
        summary_lines.append("- khong co text field nao dang visible")
    summary_lines.extend(["", "## Hidden Text Fields", ""])
    if hidden_fields:
        summary_lines.append("| Khung | Portal label | Technical field | Selector |")
        summary_lines.append("|---|---|---|---|")
        for item in hidden_fields:
            summary_lines.append(
                f"| `{item.get('khung_index', '')}` | `{item.get('portal_label', '')}` | "
                f"`{item.get('technical_field', '')}` | `{item.get('selector', '')}` |"
            )
    else:
        summary_lines.append("- khong co text field nao dang hidden")
    summary_lines.extend(
        [
            "",
            "## User Rule",
            "",
            "- Chi lay text tu source khac theo so `visible_text_field_count` cua session hien tai.",
            "- Neu user doi option/field ky thuat, phai quet lai summary nay.",
            f"- Required visible fields hien tai: `{len(required_fields)}`.",
            "",
        ]
    )
    summary_path.write_text("\n".join(summary_lines), encoding="utf-8")


def select_vio_case_value(page: Any, value: str) -> dict[str, Any]:
    target_value = clean_text(value)
    if not target_value:
        raise RuntimeError("Missing violation case value.")

    select_locator = page.locator(VIO_CASE_SELECTOR).first
    select_locator.wait_for(timeout=15000)

    select_locator.select_option(value=target_value, timeout=15000)
    page.wait_for_timeout(800)

    result = page.evaluate(
        """(params) => {
            const targetValue = params.value;
            const select = document.querySelector("#REV_REASON_TYPE_ID");
            if (!select) {
              return { ok: false, reason: "select_not_found" };
            }
            const applyEvents = () => {
              select.dispatchEvent(new Event("input", { bubbles: true }));
              select.dispatchEvent(new Event("change", { bubbles: true }));
              if (window.jQuery) {
                window.jQuery(select).trigger("change");
              }
            };
            if ((select.value || "") !== targetValue) {
              select.value = targetValue;
              applyEvents();
            } else {
              applyEvents();
            }
            const selected = select.options[select.selectedIndex];
            return {
              ok: (select.value || "") === targetValue,
              selected_value: select.value || "",
              selected_text: selected ? (selected.textContent || "").trim() : "",
              selected_index: select.selectedIndex,
            };
        }""",
        {"value": target_value},
    )
    page.wait_for_timeout(1200)
    return result if isinstance(result, dict) else {"ok": False, "reason": "invalid_result"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Open one BHS ADD_VIO form for mapping.")
    parser.add_argument("--ma-so-dn", default="0313644161", help="MSDN to open.")
    parser.add_argument(
        "--hold-seconds",
        type=float,
        default=1800.0,
        help="Keep browser visible after opening ADD_VIO basis field.",
    )
    parser.add_argument(
        "--no-click-basis",
        action="store_true",
        help="Open ADD_VIO form but do not click SOURCE_REV_ID.",
    )
    parser.add_argument(
        "--select-case-only",
        action="store_true",
        help="Select VIO_CASE only, then stop before clicking SOURCE_REV_ID.",
    )
    parser.add_argument(
        "--violation-case-value",
        default="01",
        help=(
            "REV_REASON_TYPE_ID option to select before opening SOURCE_REV_ID. "
            "Default 01 maps the recall-certificate violation case."
        ),
    )
    parser.add_argument(
        "--navigation-timeout-ms",
        type=int,
        default=15000,
        help="Short guarded navigation timeout for mapping runs.",
    )
    parser.add_argument(
        "--navigation-attempts",
        type=int,
        default=2,
        help="Short guarded navigation attempts for mapping runs.",
    )
    parser.add_argument(
        "--keep-open",
        action="store_true",
        help="Keep the browser open after reaching the target ADD_VIO state.",
    )
    parser.add_argument(
        "--fill-json",
        help=(
            "Optional JSON file with keys: violation_start_date, violation_end_date, "
            "violation_alert_date, violation_source_text, violation_reason_text, "
            "violation_decision_text, violation_received_text."
        ),
    )
    parser.add_argument("--start-date", help="Fill VIO_START_DATE in dd/MM/yyyy format.")
    parser.add_argument("--end-date", help="Fill VIO_END_DATE in dd/MM/yyyy format.")
    parser.add_argument("--alert-date", help="Fill VIO_ALERT_DATE in dd/MM/yyyy format.")
    parser.add_argument("--source-text", help="Fill CanCu_CELL_01 / VIO_SOURCE_TEXT.")
    parser.add_argument("--reason-text", help="Fill LyDo_CELL_02 / VIO_REASON_TEXT.")
    parser.add_argument("--decision-text", help="Fill NoiDung_CELL_03 / VIO_DECISION_TEXT.")
    parser.add_argument("--received-text", help="Fill NoiNhan_CELL_04 / VIO_RECEIVED_TEXT.")
    parser.add_argument(
        "--upload-row-code",
        help="Upload row code in Muc 3. Example: ATTACH_1794.",
    )
    parser.add_argument(
        "--upload-files",
        help="One or many files separated by | for the chosen upload row.",
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    ma_so_dn = clean_text(args.ma_so_dn)
    if not ma_so_dn:
        raise RuntimeError("Missing --ma-so-dn.")
    fill_payload = load_fill_payload(args)
    upload_files = parse_upload_files(args.upload_files or "")

    run_dir = DEFAULT_OUTPUT_DIR / f"{utc_stamp()}_add_vio_{ma_so_dn}"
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
        "P2.1 ADD_VIO selector mapping",
        "started",
        10,
        f"Opening BHS for ADD_VIO mapping: {ma_so_dn}",
    )
    navigation_timeout_ms = max(5000, int(args.navigation_timeout_ms))
    navigation_attempts = max(1, int(args.navigation_attempts))

    with sync_playwright() as playwright:
        context = worker._open_context(playwright)
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.set_default_navigation_timeout(navigation_timeout_ms)
            page.set_default_timeout(navigation_timeout_ms)
            guarded_login(
                worker,
                page,
                attempts=navigation_attempts,
                timeout_ms=navigation_timeout_ms,
            )
            worker._goto_with_retry(
                page,
                worker._business_module_url(),
                checkpoint_name="add_vio_business_module_route",
                success_message_builder=lambda: page.url,
                attempts=navigation_attempts,
                timeout_ms=navigation_timeout_ms,
            )
            page.wait_for_timeout(1200)
            if not worker._has_search_input(page):
                worker._open_business_module(page)

            pre_submit_error = worker._submit_search(page, ma_so_dn, wait_after_submit=True)
            if pre_submit_error is not None:
                save_mapping_artifacts(page, run_dir, "add_vio_search_failed")
                raise RuntimeError(pre_submit_error.get("message") or "Search failed.")

            table_data = wait_for_result_table_matching_code(page, ma_so_dn)
            if not table_data.get("has_rows"):
                save_mapping_artifacts(page, run_dir, "add_vio_search_no_matching_row")
                raise RuntimeError("Search returned no result row.")
            if not table_data.get("matched_expected_code"):
                save_mapping_artifacts(page, run_dir, "add_vio_search_code_mismatch")
                raise RuntimeError("Search result row does not match target MSDN.")

            worker.collector.record_checkpoint(
                "add_vio_bhs_search_result_verified",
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
            save_mapping_artifacts(page, run_dir, "add_vio_detail_opened")

            add_vio_button = page.locator(ADD_VIO_BUTTON_SELECTOR).first
            if not add_vio_button.count():
                save_mapping_artifacts(page, run_dir, "add_vio_button_not_found")
                raise RuntimeError("Cannot find action button 'Them vi pham'.")
            add_vio_button.click(timeout=15000)
            page.wait_for_timeout(1800)
            page.locator(ADD_VIO_FORM_SELECTOR).wait_for(timeout=15000)
            worker.collector.record_checkpoint(
                "add_vio_action_button_clicked",
                "success",
                f"{ma_so_dn}: {page.url}",
                "phase_2_add",
            )
            save_add_vio_state(page, run_dir, "add_vio_create_opened")

            if not args.no_click_basis:
                case_result = select_vio_case_value(page, args.violation_case_value)
                if not case_result.get("ok"):
                    save_add_vio_state(page, run_dir, "add_vio_case_select_failed")
                    raise RuntimeError(
                        "Failed to select VIO_CASE " f"{args.violation_case_value}: {case_result}"
                    )
                worker.collector.record_checkpoint(
                    "add_vio_variant_case_selected",
                    "success",
                    (
                        f"{VIO_CASE_SELECTOR}={args.violation_case_value} "
                        f"text={case_result.get('selected_text', '')}"
                    ),
                    "phase_2_add",
                )
                save_add_vio_state(page, run_dir, "add_vio_case_selected")

                if not args.select_case_only:
                    basis_click_target = page.locator(VIO_BASIS_SELECT2_CLICK_SELECTOR).first
                    basis_visible = page.locator(VIO_BASIS_SELECT2_SELECTOR).first
                    if basis_click_target.count() and basis_click_target.is_visible():
                        basis_click_target.click(timeout=15000)
                    elif basis_visible.count() and basis_visible.is_visible():
                        basis_visible.click(timeout=15000)
                    else:
                        page.locator(VIO_BASIS_SELECTOR).focus()
                        page.locator(VIO_BASIS_SELECTOR).dispatch_event("mousedown")
                        page.locator(VIO_BASIS_SELECTOR).dispatch_event("click")
                    page.wait_for_timeout(1000)
                    worker.collector.record_checkpoint(
                        "add_vio_basis_field_clicked",
                        "success",
                        "#SOURCE_REV_ID",
                        "phase_2_add",
                    )
                    save_add_vio_state(page, run_dir, "add_vio_basis_clicked")
                    if has_fill_payload(fill_payload):
                        fill_add_vio_form(
                            worker,
                            page,
                            fill_payload=fill_payload,
                            run_dir=run_dir,
                        )
                        worker.collector.record_checkpoint(
                            "add_vio_prefill_ready_for_manual_review",
                            "success",
                            (
                                "Pre-save autofill completed. "
                                "Review visible date fields + text cells before save."
                            ),
                            "phase_2_add",
                        )
                    if clean_text(args.upload_row_code) and upload_files:
                        upload_add_vio_row_files(
                            worker,
                            page,
                            row_code=clean_text(args.upload_row_code),
                            upload_files=upload_files,
                            run_dir=run_dir,
                        )
                        worker.collector.record_checkpoint(
                            "add_vio_upload_ready_for_manual_review",
                            "success",
                            ("Upload completed for selected row. " "Review Muc 3 before save."),
                            "phase_2_add",
                        )

            candidate_path = run_dir / "add_vio_live_candidates.json"
            candidate_path.write_text(
                json.dumps(
                    capture_add_wr_candidates(page),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            print(f"[INFO] ADD_VIO mapper artifacts: {run_dir.resolve()}")
            if args.keep_open or worker.config.keep_open:
                print("[INFO] Keep-open mode enabled for ADD_VIO mapper. Browser stays open.")
                page.wait_for_timeout(24 * 60 * 60 * 1000)
            else:
                page.wait_for_timeout(int(args.hold_seconds * 1000))
        finally:
            worker.collector.stop()
            if not (args.keep_open or worker.config.keep_open):
                context.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
