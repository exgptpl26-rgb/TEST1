"""Open the portal with visible login fallback: auto -> semi -> manual.

Priority:
1. Auto login: fill and submit automatically, verify within timeout.
2. Semi-auto: fill credentials and wait for user to submit.
3. Manual: keep the browser open for the user to finish directly.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from collector_bot import CollectorBot, ProbeTarget
from portal_config import PortalConfig, load_portal_config

# ── AUTO DEBUG: gắn debugger vào mọi page khi context mở ──────────────────
# 🇻🇳 Import này cho phép debug+log tự động chạy cùng mọi bat file
# 🇬🇧 This import enables debug+log to auto-run with every bat file
try:
    from portal_debug_autostart import finalize_all, setup_debug_autostart
    _DEBUG_AVAILABLE = True
except ImportError:
    _DEBUG_AVAILABLE = False
    def setup_debug_autostart(*a, **k): return False  # type: ignore[misc]
    def finalize_all(): pass  # type: ignore[misc]

try:
    from playwright.sync_api import BrowserContext, Page, TimeoutError, sync_playwright
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("Playwright is not installed. Run setup.bat first.") from exc

LOGIN_USER_SELECTOR = "#Username"
LOGIN_PASSWORD_SELECTOR = "#Password"
LOGIN_SUBMIT_SELECTOR = "input.btn.btn-blue[type='submit']"
BUSINESS_TAB_SELECTOR = "div.btn-ent.btn-item"


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def looks_logged_in(page: Page) -> bool:
    if page.locator(BUSINESS_TAB_SELECTOR).count():
        return True
    title = (page.title() or "").lower()
    if "hậu kiểm" in title or "hau kiem" in title:
        return True
    return False


class PortalLoginOrchestrator:
    def __init__(self, config: PortalConfig) -> None:
        self.config = config
        self.run_dir = Path("runtime") / "portal_login" / f"{utc_stamp()}_portal_login"
        self.run_dir.mkdir(parents=True, exist_ok=False)
        self.collector = CollectorBot(
            run_name="portal_login",
            base_dir=self.run_dir,
            probe_targets=[ProbeTarget(name="portal", url=self.config.portal_url)],
            probe_interval_seconds=5.0,
            checkpoint_interval_seconds=4.0,
        )

    def run(self) -> int:
        self.collector.start()
        self.collector.record_phase(
            "phase_3",
            "Phase 3 - Cua so tra cuu portal",
            "started",
            5,
            "Portal login orchestrator started",
        )
        self.collector.record_log(
            "portal_login",
            "Login fallback order: auto(10s default) -> semi -> manual",
        )

        with sync_playwright() as playwright:
            context = self._open_context(playwright)
            # 🇻🇳 Gắn auto-debug vào context — từ đây mọi page đều được log
            # 🇬🇧 Attach auto-debug to context — every page from here is logged
            setup_debug_autostart(context, run_name="portal_login")
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(self.config.portal_url, wait_until="domcontentloaded", timeout=45000)
            self.collector.record_checkpoint(
                "portal_opened",
                "success",
                message=page.url,
                phase_code="phase_3",
            )

            if looks_logged_in(page):
                self._finish("session_reused", page)
                self._hold_browser_open(page, "session_reused")
                if not self.config.keep_open:
                    context.close()
                return 0

            if self._auto_login(page):
                self._finish("auto_login_success", page)
                self._hold_browser_open(page, "auto_login_success")
                if not self.config.keep_open:
                    context.close()
                return 0

            if self._semi_auto_login(page):
                self._finish("semi_auto_login_success", page)
                self._hold_browser_open(page, "semi_auto_login_success")
                if not self.config.keep_open:
                    context.close()
                return 0

            self._manual_login(page)
            if not self.config.keep_open:
                context.close()
        return 0

    def _open_context(self, playwright: Any) -> BrowserContext:
        kwargs: dict[str, Any] = {
            "user_data_dir": str(self.config.profile_dir),
            "headless": False,
            "ignore_https_errors": True,
            "args": [
                "--start-maximized",
                "--ignore-certificate-errors",
                "--allow-insecure-localhost",
            ],
        }
        if self.config.browser_kind == "edge":
            kwargs["channel"] = "msedge"
        return playwright.chromium.launch_persistent_context(**kwargs)

    def _auto_login(self, page: Page) -> bool:
        if not self._has_login_form(page):
            return looks_logged_in(page)
        if not self.config.portal_username or not self.config.portal_password:
            self.collector.record_log(
                "portal_login",
                "Auto login skipped because portal credentials are missing in env.",
                level="warning",
            )
            return False

        self.collector.record_checkpoint(
            "auto_login_started",
            "running",
            message=f"timeout={self.config.auto_login_timeout_seconds}s",
            phase_code="phase_3",
        )
        page.fill(LOGIN_USER_SELECTOR, self.config.portal_username)
        page.fill(LOGIN_PASSWORD_SELECTOR, self.config.portal_password)
        page.click(LOGIN_SUBMIT_SELECTOR)
        try:
            page.wait_for_load_state("domcontentloaded", timeout=10000)
        except TimeoutError:
            pass

        if self._wait_until_logged_in(page, self.config.auto_login_timeout_seconds):
            self.collector.record_checkpoint(
                "auto_login_completed",
                "success",
                message=page.url,
                phase_code="phase_3",
            )
            return True

        self.collector.record_checkpoint(
            "auto_login_completed",
            "failed",
            message="Auto login was not confirmed in time. Fallback to semi-auto.",
            phase_code="phase_3",
        )
        return False

    def _semi_auto_login(self, page: Page) -> bool:
        if not self._has_login_form(page):
            return looks_logged_in(page)

        self.collector.record_checkpoint(
            "semi_auto_login_started",
            "running",
            message=f"timeout={self.config.semi_auto_timeout_seconds}s",
            phase_code="phase_3",
        )
        if self.config.portal_username:
            page.fill(LOGIN_USER_SELECTOR, self.config.portal_username)
        if self.config.portal_password:
            page.fill(LOGIN_PASSWORD_SELECTOR, self.config.portal_password)
        page.locator(LOGIN_SUBMIT_SELECTOR).focus()
        print("[INFO] Semi-auto mode: credentials are filled. User can press Enter or click login.")

        if self._wait_until_logged_in(page, self.config.semi_auto_timeout_seconds):
            self.collector.record_checkpoint(
                "semi_auto_login_completed",
                "success",
                message=page.url,
                phase_code="phase_3",
            )
            return True

        self.collector.record_checkpoint(
            "semi_auto_login_completed",
            "failed",
            message="Semi-auto login was not confirmed in time. Fallback to manual.",
            phase_code="phase_3",
        )
        return False

    def _manual_login(self, page: Page) -> None:
        self.collector.record_checkpoint(
            "manual_login_started",
            "running",
            message=f"timeout={self.config.manual_timeout_seconds}s",
            phase_code="phase_3",
        )
        print("[INFO] Manual mode: finish login directly in the visible browser window.")

        if self._wait_until_logged_in(page, self.config.manual_timeout_seconds):
            self._finish("manual_login_success", page)
            return

        self.collector.record_checkpoint(
            "manual_login_completed",
            "failed",
            message="Manual login timeout reached without confirmation.",
            phase_code="phase_3",
        )
        self._save_artifacts("manual_timeout", page)

    def _finish(self, mode: str, page: Page) -> None:
        self.collector.record_log("portal_login", f"Portal login success via {mode}")
        self.collector.record_checkpoint(
            "portal_login_completed",
            "success",
            message=f"{mode} -> {page.url}",
            phase_code="phase_3",
        )
        self._save_artifacts(mode, page)

    def _hold_browser_open(self, page: Page, mode: str) -> None:
        if self.config.keep_open:
            self.collector.record_log(
                "portal_login",
                f"Keep-open mode is enabled after {mode}; browser stays open until user closes it.",
            )
            print("[INFO] Keep-open mode enabled. Browser will remain open for user interaction.")
            return
        if self.config.post_login_hold_seconds <= 0:
            return
        self.collector.record_log(
            "portal_login",
            f"Holding visible browser for {self.config.post_login_hold_seconds:.1f}s after {mode}.",
        )
        print(
            f"[INFO] Browser will stay open for {self.config.post_login_hold_seconds:.1f}s after {mode}."
        )
        page.wait_for_timeout(int(self.config.post_login_hold_seconds * 1000))

    def _save_artifacts(self, prefix: str, page: Page) -> None:
        screenshot_path = self.run_dir / f"{prefix}.png"
        html_path = self.run_dir / f"{prefix}.html"
        page.screenshot(path=str(screenshot_path), full_page=True)
        html_path.write_text(page.content(), encoding="utf-8")

    def _has_login_form(self, page: Page) -> bool:
        return (
            page.locator(LOGIN_USER_SELECTOR).count() > 0
            and page.locator(LOGIN_PASSWORD_SELECTOR).count() > 0
        )

    def _wait_until_logged_in(self, page: Page, seconds: float) -> bool:
        remaining_ms = int(seconds * 1000)
        step_ms = 500
        while remaining_ms > 0:
            if looks_logged_in(page):
                return True
            try:
                page.wait_for_timeout(step_ms)
            except Exception:
                return looks_logged_in(page)
            remaining_ms -= step_ms
        return looks_logged_in(page)


def main() -> int:
    config = load_portal_config()
    orchestrator = PortalLoginOrchestrator(config)
    try:
        return orchestrator.run()
    finally:
        orchestrator.collector.stop(finalize=True)
        # 🇻🇳 Kết thúc tất cả debugger, lưu báo cáo cuối
        # 🇬🇧 Finalize all debuggers, save final reports
        finalize_all()
        print(f"[OK] Run dir: {orchestrator.run_dir.resolve()}")


if __name__ == "__main__":
    sys.exit(main())
