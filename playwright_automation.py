"""
Playwright Automation Script - Tự động phát hiện & ghi nhận vi phạm doanh nghiệp
Cài đặt: pip install playwright requests && playwright install chromium
Chạy: python playwright_automation.py
"""

import logging
import time
from typing import Any, Dict, List, Optional, Protocol

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)


class CollectorLike(Protocol):
    def record_log(self, source: str, message: str, level: str = "info") -> None: ...
    def record_error(
        self,
        source: str,
        message: str,
        phase_code: str | None = None,
        context: dict[str, Any] | None = None,
    ) -> None: ...
    def record_click(
        self,
        selector: str,
        status: str,
        message: str = "",
        latency_ms: float | None = None,
        page_url: str | None = None,
    ) -> None: ...
    def record_latency(
        self,
        target: str,
        url: str,
        latency_ms: float,
        ok: bool,
        status_code: int | None = None,
        error: str | None = None,
    ) -> None: ...
    def record_checkpoint(
        self,
        checkpoint: str,
        status: str,
        message: str | None = None,
        phase_code: str | None = None,
    ) -> None: ...


async def safe_click(
    page: Any,
    selector: str,
    collector: CollectorLike | None = None,
    timeout_ms: int = 15000,
    description: str = "",
) -> None:
    started = time.perf_counter()
    try:
        await page.click(selector, timeout=timeout_ms)
        elapsed_ms = (time.perf_counter() - started) * 1000
        if collector:
            collector.record_click(
                selector=selector,
                status="success",
                message=description or "click success",
                latency_ms=elapsed_ms,
                page_url=getattr(page, "url", None),
            )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000
        if collector:
            collector.record_click(
                selector=selector,
                status="failed",
                message=f"{description} | {exc}" if description else str(exc),
                latency_ms=elapsed_ms,
                page_url=getattr(page, "url", None),
            )
            collector.record_error(
                source="playwright_click",
                message=str(exc),
                phase_code="phase_3",
                context={"selector": selector, "description": description},
            )
        raise


class ViolationAutoReporter:
    """
    Gửi vi phạm từ Playwright vào hệ thống qua API.
    Có thể dùng độc lập hoặc import vào script Playwright của bạn.
    """

    def __init__(
        self,
        api_base_url: str = "http://localhost:8000",
        collector: CollectorLike | None = None,
        request_timeout_seconds: float = 15.0,
    ):
        self.api_base = api_base_url
        self.collector = collector
        self.request_timeout_seconds = max(3.0, request_timeout_seconds)
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        url = f"{self.api_base}{path}"
        kwargs.setdefault("timeout", self.request_timeout_seconds)
        started = time.perf_counter()
        try:
            resp = self.session.request(method=method, url=url, **kwargs)
            elapsed_ms = (time.perf_counter() - started) * 1000
            if self.collector:
                self.collector.record_latency(
                    target="internal_api",
                    url=url,
                    latency_ms=elapsed_ms,
                    ok=resp.status_code < 500,
                    status_code=resp.status_code,
                    error=None if resp.status_code < 500 else f"HTTP {resp.status_code}",
                )
            return resp
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - started) * 1000
            if self.collector:
                self.collector.record_latency(
                    target="internal_api",
                    url=url,
                    latency_ms=elapsed_ms,
                    ok=False,
                    status_code=None,
                    error=str(exc),
                )
                self.collector.record_error(
                    source="internal_api",
                    message=str(exc),
                    phase_code="phase_6",
                    context={"method": method, "url": url},
                )
            raise

    # ==== Companies ====

    def get_or_create_company(self, ma_so_dn: str, ten_dn: str, **kwargs) -> int:
        """Tìm công ty theo mã số, nếu không có thì tạo mới. Trả về company_id."""
        resp = self._request("GET", "/api/companies", params={"search": ma_so_dn})
        if resp.status_code == 200:
            companies = resp.json()
            for c in companies:
                if c["ma_so_dn"] == ma_so_dn:
                    return c["id"]

        # Không tìm thấy -> tạo mới
        payload = {"ma_so_dn": ma_so_dn, "ten_dn": ten_dn, **kwargs}
        resp = self._request("POST", "/api/companies", json=payload)
        if resp.status_code in (200, 201):
            log.info(f"Created company: {ten_dn} ({ma_so_dn})")
            if self.collector:
                self.collector.record_log("auto_reporter", f"Created company {ma_so_dn}")
            return resp.json()["id"]

        log.error(f"Failed to create company: {resp.text}")
        if self.collector:
            self.collector.record_error(
                source="auto_reporter",
                message=f"Failed to create company: {resp.status_code} {resp.text}",
                phase_code="phase_1",
                context={"ma_so_dn": ma_so_dn},
            )
        raise Exception(f"API error: {resp.status_code}")

    # ==== Violations ====

    def report_violation(
        self,
        company_id: int,
        tieu_de: str,
        muc_do: str = "medium",
        ma_vi_pham: Optional[str] = None,
        mo_ta: Optional[str] = None,
        nguon: str = "auto_playwright",
        ngay_vi_pham: Optional[str] = None,
    ) -> int:
        """Ghi nhận một vi phạm vào hệ thống. Trả về violation_id."""
        payload = {
            "company_id": company_id,
            "tieu_de": tieu_de,
            "muc_do": muc_do,
            "nguon": nguon,
        }
        if ma_vi_pham:
            payload["ma_vi_pham"] = ma_vi_pham
        if mo_ta:
            payload["mo_ta"] = mo_ta
        if ngay_vi_pham:
            payload["ngay_vi_pham"] = ngay_vi_pham

        resp = self._request("POST", "/api/violations", json=payload)
        if resp.status_code in (200, 201):
            vid = resp.json()["id"]
            log.info(f"Reported violation #{vid}: {tieu_de} [{muc_do}]")
            if self.collector:
                self.collector.record_log("auto_reporter", f"Reported violation #{vid}")
            return vid

        log.error(f"Failed to report violation: {resp.text}")
        if self.collector:
            self.collector.record_error(
                source="auto_reporter",
                message=f"Failed to report violation: {resp.status_code} {resp.text}",
                phase_code="phase_3",
                context={"company_id": company_id, "title": tieu_de},
            )
        raise Exception(f"API error: {resp.status_code}")

    def batch_report(self, violations: List[Dict]) -> List[int]:
        """Ghi nhận nhiều vi phạm cùng lúc."""
        ids = []
        for v in violations:
            ids.append(self.report_violation(**v))
            time.sleep(0.05)  # tránh quá tải API
        return ids

    # ==== Checkpoints ====

    def create_checkpoint(self, company_id: int) -> int:
        """Tạo checkpoint cho công ty. Trả về checkpoint_id."""
        resp = self._request("POST", f"/api/checkpoints/{company_id}")
        if resp.status_code == 200:
            cpid = resp.json()["checkpoint_id"]
            log.info(f"Checkpoint #{cpid} created for company #{company_id}")
            if self.collector:
                self.collector.record_checkpoint(
                    checkpoint="api_checkpoint_created",
                    status="success",
                    message=f"Checkpoint #{cpid} for company #{company_id}",
                    phase_code="phase_6",
                )
            return cpid
        log.error(f"Failed to create checkpoint: {resp.text}")
        if self.collector:
            self.collector.record_error(
                source="auto_reporter",
                message=f"Failed checkpoint create: {resp.status_code} {resp.text}",
                phase_code="phase_6",
                context={"company_id": company_id},
            )
        raise Exception(f"API error: {resp.status_code}")

    def compare_checkpoint(self, checkpoint_id: int) -> List[Dict]:
        """So sánh checkpoint với dữ liệu hiện tại."""
        resp = self._request("GET", f"/api/checkpoints/{checkpoint_id}/compare")
        if resp.status_code == 200:
            return resp.json()
        log.error(f"Failed to compare checkpoint: {resp.text}")
        if self.collector:
            self.collector.record_error(
                source="auto_reporter",
                message=f"Failed checkpoint compare: {resp.status_code} {resp.text}",
                phase_code="phase_6",
                context={"checkpoint_id": checkpoint_id},
            )
        raise Exception(f"API error: {resp.status_code}")


# ============================================================
# Ví dụ sử dụng với Playwright thực tế
# ============================================================


async def crawl_and_report_example(collector: CollectorLike | None = None):
    """
    Ví dụ: dùng Playwright để crawl một trang web cảnh báo vi phạm,
    sau đó tự động ghi nhận vào hệ thống.
    Yêu cầu: pip install playwright
    """
    from playwright.async_api import async_playwright

    reporter = ViolationAutoReporter(collector=collector)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        try:
            # Ví dụ: crawl trang cảnh báo vi phạm (thay URL thật của bạn)
            portal_url = "https://example.com/violations"
            started = time.perf_counter()
            await page.goto(portal_url, timeout=30000)
            if collector:
                collector.record_latency(
                    target="portal_page",
                    url=portal_url,
                    latency_ms=(time.perf_counter() - started) * 1000,
                    ok=True,
                    status_code=None,
                    error=None,
                )

            # --- Cách 1: Lấy danh sách vi phạm từ bảng HTML ---
            rows = await page.query_selector_all("table.violations tbody tr")
            violations_found = []

            for row in rows:
                cells = await row.query_selector_all("td")
                if len(cells) >= 4:
                    ma_so_dn = await cells[0].inner_text()
                    ten_dn = await cells[1].inner_text()
                    mo_ta = await cells[2].inner_text()
                    muc_do_raw = await cells[3].inner_text()

                    # Map mức độ
                    muc_do_map = {
                        "thấp": "low",
                        "trung bình": "medium",
                        "cao": "high",
                        "nghiêm trọng": "critical",
                    }
                    muc_do = muc_do_map.get(muc_do_raw.strip().lower(), "medium")

                    # Tự động tạo/tìm company
                    cid = reporter.get_or_create_company(
                        ma_so_dn=ma_so_dn.strip(),
                        ten_dn=ten_dn.strip(),
                    )

                    violations_found.append(
                        {
                            "company_id": cid,
                            "tieu_de": mo_ta.strip()[:200],
                            "mo_ta": mo_ta.strip(),
                            "muc_do": muc_do,
                            "nguon": "auto_playwright",
                        }
                    )

            # Ghi nhận tất cả vi phạm
            if violations_found:
                ids = reporter.batch_report(violations_found)
                log.info(f"Total violations reported: {len(ids)}")

                # Tạo checkpoint cho từng công ty
                company_ids = set(v["company_id"] for v in violations_found)
                for cid in company_ids:
                    reporter.create_checkpoint(cid)

        except Exception as e:
            log.error(f"Error during crawl: {e}")
            if collector:
                collector.record_error(
                    source="crawl_and_report_example",
                    message=str(e),
                    phase_code="phase_3",
                )
        finally:
            await browser.close()


# ============================================================
# Hàm tiện ích: Gửi vi phạm thủ công nhanh từ Python
# ============================================================


def quick_report(
    ma_so_dn: str,
    ten_dn: str,
    tieu_de: str,
    muc_do: str = "medium",
    mo_ta: str = "",
    collector: CollectorLike | None = None,
):
    """Ghi nhận nhanh 1 vi phạm mà không cần Playwright."""
    reporter = ViolationAutoReporter(collector=collector)
    cid = reporter.get_or_create_company(ma_so_dn, ten_dn)
    vid = reporter.report_violation(
        company_id=cid,
        tieu_de=tieu_de,
        muc_do=muc_do,
        mo_ta=mo_ta,
        nguon="manual",
    )
    return vid


# ============================================================
# Entry point
# ============================================================

if __name__ == "__main__":

    # Ví dụ gửi nhanh 1 vi phạm
    vid = quick_report(
        ma_so_dn="DN001",
        ten_dn="Công ty TNHH ABC",
        tieu_de="Không nộp báo cáo thuế tháng 4/2026",
        muc_do="high",
        mo_ta="Phát hiện qua hệ thống cảnh báo tự động",
    )
    print(f"Reported violation ID: {vid}")

    # Chạy Playwright crawl (bỏ comment để chạy)
    # asyncio.run(crawl_and_report_example())
