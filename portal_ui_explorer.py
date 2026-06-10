"""
Portal UI explorer for Phase 3.

Purpose:
- open the real portal with config-driven credentials
- capture trace/checkpoint/evidence for BOT COLLECTOR
- identify important UI nodes using the project rules
- optionally click the "Doanh nghiep" navigation selector
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from collector_bot import CollectorBot, ProbeTarget
from portal_config import PortalConfig, load_portal_config

try:
    from playwright.sync_api import BrowserContext, Page, TimeoutError, sync_playwright
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("Playwright is not installed. Run setup.bat first.") from exc


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def safe_name(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", value).strip("_") or "node"


@dataclass
class UiNode:
    node_id: str
    node_type: str
    label: str
    ui_function: str
    color: str
    status: str
    can_continue: bool
    retryable: bool
    selector: str | None = None
    page_name: str | None = None
    page_url: str | None = None


class PortalUiExplorer:
    def __init__(
        self,
        config: PortalConfig,
        open_business_module: bool,
        keep_open_seconds: float,
        headed: bool,
    ) -> None:
        self.config = config
        self.open_business_module = open_business_module
        self.keep_open_seconds = max(0.0, keep_open_seconds)
        self.headed = headed
        self.run_dir = Path("runtime") / "portal_ui_explorer" / f"{utc_stamp()}_phase_3"
        self.run_dir.mkdir(parents=True, exist_ok=False)
        self._browser: Any | None = None
        self.collector = CollectorBot(
            run_name="portal_ui_explorer",
            base_dir=self.run_dir,
            probe_targets=[ProbeTarget(name="portal", url=self.config.portal_url)],
            probe_interval_seconds=5.0,
            checkpoint_interval_seconds=4.0,
        )

    def run(self) -> dict[str, Any]:
        self.collector.start()
        self.collector.record_phase(
            "phase_3",
            "Phase 3 - Cua so tra cuu portal",
            "started",
            5,
            "Explorer booted",
        )
        self.collector.record_checkpoint(
            "explorer_boot",
            "success",
            message=f"run_dir={self.run_dir.resolve()}",
            phase_code="phase_3",
        )

        try:
            with sync_playwright() as playwright:
                page: Page | None = None
                context = self._open_context(playwright)
                try:
                    page = context.new_page()
                    summary = self._inspect_portal(page)
                finally:
                    if page is not None and self.keep_open_seconds > 0:
                        self.collector.record_log(
                            "portal_ui_explorer",
                            f"Keeping browser open for {self.keep_open_seconds:.1f}s",
                        )
                        page.wait_for_timeout(int(self.keep_open_seconds * 1000))
                    context.close()
                    if self._browser is not None:
                        self._browser.close()
        except Exception as exc:
            self.collector.record_error(
                "portal_ui_explorer",
                str(exc),
                phase_code="phase_3",
                context={"run_dir": str(self.run_dir.resolve())},
            )
            raise
        finally:
            report = self.collector.stop(finalize=True)
            if report:
                (self.run_dir / "collector_report.json").write_text(
                    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
                )
        return summary

    def _open_context(self, playwright: Any) -> BrowserContext:
        browser_kind = self.config.browser_kind or "chromium"
        launch_kwargs = {
            "headless": not self.headed,
            "args": [
                "--start-maximized",
                "--ignore-certificate-errors",
                "--allow-insecure-localhost",
            ],
        }
        if browser_kind == "edge":
            self._browser = playwright.chromium.launch(channel="msedge", **launch_kwargs)
        else:
            self._browser = playwright.chromium.launch(**launch_kwargs)
        return self._browser.new_context(
            ignore_https_errors=True,
            viewport={"width": 1600, "height": 900},
        )

    def _inspect_portal(self, page: Page) -> dict[str, Any]:
        self.collector.record_log("portal_ui_explorer", "Opening portal URL")
        page.goto(self.config.portal_url, wait_until="domcontentloaded", timeout=45000)
        self.collector.record_checkpoint(
            "portal_opened",
            "success",
            message=self.config.portal_url,
            phase_code="phase_3",
        )

        if page.locator("#Username").count() and page.locator("#Password").count():
            self._login_if_needed(page)

        page.wait_for_load_state("networkidle", timeout=45000)
        self._save_page_artifacts(page, "landing_after_login")
        landing_tree = self._build_landing_tree(page)
        self._write_json("landing_tree.json", landing_tree)

        business_result: dict[str, Any] | None = None
        if self.open_business_module:
            business_result = self._open_business_module(page)

        summary = {
            "run_dir": str(self.run_dir.resolve()),
            "landing_page": {
                "title": page.title(),
                "url": page.url,
            },
            "landing_tree_path": str((self.run_dir / "landing_tree.json").resolve()),
            "business_module": business_result,
        }
        self._write_json("summary.json", summary)
        return summary

    def _login_if_needed(self, page: Page) -> None:
        self.collector.record_log("portal_ui_explorer", "Login form detected")
        page.fill("#Username", self.config.portal_username)
        page.fill("#Password", self.config.portal_password)
        self.collector.record_click(
            selector="input.btn.btn-blue[type='submit']",
            status="running",
            message="submit_login",
            page_url=page.url,
        )
        with page.expect_navigation(wait_until="domcontentloaded", timeout=45000):
            page.click("input.btn.btn-blue[type='submit']")
        self.collector.record_checkpoint(
            "portal_login_submitted",
            "success",
            message="Portal login submitted",
            phase_code="phase_3",
        )

    def _build_landing_tree(self, page: Page) -> dict[str, Any]:
        root = {
            "root": {
                "label": "Landing page sau login",
                "color": "green",
                "page_name": page.title(),
                "page_url": page.url,
            },
            "branches": [],
        }
        nav_branch = {
            "branch_id": "top_navigation",
            "label": "Navigation top bar",
            "color": "green",
            "leaves": [],
        }
        leaves = [
            UiNode(
                node_id="landing_danh_sach_ho_so",
                node_type="navigation_selector",
                label="Danh sach ho so xu ly",
                ui_function="dieu_huong_man_hinh",
                color="green",
                status="success",
                can_continue=True,
                retryable=True,
                selector="text=Danhsachhoso",
                page_name=page.title(),
                page_url=page.url,
            ),
            UiNode(
                node_id="landing_doanh_nghiep",
                node_type="navigation_selector",
                label="Doanh nghiep",
                ui_function="dieu_huong_sang_module_doanh_nghiep",
                color="blue",
                status="ready",
                can_continue=True,
                retryable=True,
                selector="div.btn-ent.btn-item",
                page_name=page.title(),
                page_url=page.url,
            ),
            UiNode(
                node_id="landing_ca_nhan",
                node_type="navigation_selector",
                label="Ca nhan",
                ui_function="dieu_huong_sang_module_ca_nhan",
                color="blue",
                status="ready",
                can_continue=True,
                retryable=True,
                selector="div.btn-per.btn-item",
                page_name=page.title(),
                page_url=page.url,
            ),
        ]
        nav_branch["leaves"] = [asdict(node) for node in leaves]
        root["branches"].append(nav_branch)
        return root

    def _open_business_module(self, page: Page) -> dict[str, Any]:
        selector = "div.btn-ent.btn-item"
        self.collector.record_click(
            selector=selector,
            status="running",
            message="open_business_module",
            page_url=page.url,
        )
        try:
            with page.expect_navigation(wait_until="domcontentloaded", timeout=45000):
                page.click(selector)
            status = "success"
            color = "green"
            checkpoint_status = "success"
        except TimeoutError:
            page.click(selector, timeout=10000)
            page.wait_for_timeout(2500)
            status = "success"
            color = "green"
            checkpoint_status = "success"
        except Exception as exc:
            self.collector.record_error(
                "portal_ui_explorer",
                str(exc),
                phase_code="phase_3",
                context={"selector": selector, "step": "open_business_module"},
            )
            error_result = {
                "selector": selector,
                "status": "failed",
                "color": "red",
                "page_title": page.title(),
                "page_url": page.url,
                "checkpoint": "business_module_failed",
            }
            self._write_json("business_module_result.json", error_result)
            return error_result

        page.wait_for_load_state("networkidle", timeout=45000)
        self.collector.record_checkpoint(
            "business_module_opened",
            checkpoint_status,
            message=page.url,
            phase_code="phase_3",
        )
        self._save_page_artifacts(page, "business_module")

        page_model = {
            "root": {
                "label": "Module Doanh nghiep",
                "color": color,
                "page_name": page.title(),
                "page_url": page.url,
            },
            "branches": [
                {
                    "branch_id": "search_surface",
                    "label": "Search and result surface",
                    "color": "yellow",
                    "leaves": self._scan_basic_leaves(page),
                }
            ],
        }
        self._write_json("business_module_tree.json", page_model)
        result = {
            "selector": selector,
            "status": status,
            "color": color,
            "page_title": page.title(),
            "page_url": page.url,
            "checkpoint": "business_module_opened",
            "tree_path": str((self.run_dir / "business_module_tree.json").resolve()),
        }
        self._write_json("business_module_result.json", result)
        return result

    def _scan_basic_leaves(self, page: Page) -> list[dict[str, Any]]:
        candidates: list[UiNode] = []
        for label, selector, node_type, ui_function in [
            (
                "Ma so doanh nghiep",
                "#GDTCodeSearch",
                "input_element",
                "nhap_du_lieu_tim_kiem_hoac_form",
            ),
            (
                "Ten doanh nghiep",
                "#EnterpriseNameSearch",
                "input_element",
                "nhap_du_lieu_tim_kiem_hoac_form",
            ),
            (
                "Ma so noi bo",
                "#EnterpriseCodeSearch",
                "input_element",
                "nhap_du_lieu_tim_kiem_hoac_form",
            ),
            (
                "Ma so giay chung nhan dau tu",
                "#InvestorCerNumSearch",
                "input_element",
                "nhap_du_lieu_tim_kiem_hoac_form",
            ),
            (
                "Tim kiem",
                "button[onclick*='searchListEnterprise']",
                "action_button",
                "thuc_thi_thao_tac",
            ),
            (
                "Ma so doanh nghiep",
                "input[name*='MaSo'], input[id*='MaSo'], input[placeholder*='Mã số']",
                "input_element",
                "nhap_du_lieu_tim_kiem_hoac_form",
            ),
            (
                "Ten doanh nghiep",
                "input[name*='Ten'], input[id*='Ten'], input[placeholder*='Tên']",
                "input_element",
                "nhap_du_lieu_tim_kiem_hoac_form",
            ),
            (
                "Tim kiem",
                "input[value*='Tìm'], button:has-text('Tìm kiếm'), input[type='submit']",
                "action_button",
                "thuc_thi_thao_tac",
            ),
        ]:
            locator = page.locator(selector).first
            if locator.count():
                candidates.append(
                    UiNode(
                        node_id=safe_name(label.lower()),
                        node_type=node_type,
                        label=label,
                        ui_function=ui_function,
                        color="cyan" if node_type == "input_element" else "blue",
                        status="ready",
                        can_continue=True,
                        retryable=True,
                        selector=selector,
                        page_name=page.title(),
                        page_url=page.url,
                    )
                )
        return [asdict(node) for node in candidates]

    def _save_page_artifacts(self, page: Page, prefix: str) -> None:
        screenshot_path = self.run_dir / f"{prefix}.png"
        html_path = self.run_dir / f"{prefix}.html"
        page.screenshot(path=str(screenshot_path), full_page=True)
        html_path.write_text(page.content(), encoding="utf-8")
        self.collector.record_checkpoint(
            f"{prefix}_captured",
            "success",
            message=str(screenshot_path.resolve()),
            phase_code="phase_3",
        )

    def _write_json(self, name: str, payload: Any) -> None:
        (self.run_dir / name).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Explore portal UI and collect phase-3 evidence.")
    parser.add_argument(
        "--skip-business-module",
        action="store_true",
        help="Only inspect landing page after login.",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run headless instead of visible mode.",
    )
    parser.add_argument(
        "--keep-open-seconds",
        type=float,
        default=0.0,
        help="Keep the browser window open for a few seconds before closing.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    explorer = PortalUiExplorer(
        config=load_portal_config(),
        open_business_module=not args.skip_business_module,
        keep_open_seconds=args.keep_open_seconds,
        headed=not args.headless,
    )
    summary = explorer.run()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
