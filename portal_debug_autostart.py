"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  PORTAL DEBUG AUTOSTART                                                    ║
║  Tự động gắn PortalDeepDebugger vào MỌI trang Playwright                  ║
║  Auto-attach PortalDeepDebugger to EVERY Playwright page                   ║
╚══════════════════════════════════════════════════════════════════════════════╝

🇻🇳  Module này được gọi một lần duy nhất sau khi BrowserContext mở.
     Sau đó, mọi tab/trang được tạo ra (dù từ bat nào) đều TỰ ĐỘNG
     có debugger gắn vào — ghi log network, lỗi, actions, ASPX state.

     Cách bật/tắt: set PORTAL_DEBUG=true/false trong config/portal.env

🇬🇧  This module is called once after BrowserContext opens.
     After that, every tab/page created (from any bat file) AUTOMATICALLY
     has the debugger attached — logging network, errors, actions, ASPX state.

     Toggle on/off: set PORTAL_DEBUG=true/false in config/portal.env

Kiến trúc / Architecture:
    BrowserContext.on("page")  ←── hook điểm này / hook this point
         ↓ mỗi page mới / every new page
    PortalDeepDebugger.attach()
         ↓
    runtime/portal_debug/<timestamp>_<worker>/
        actions.jsonl   — mọi hành động / all actions
        network.jsonl   — mọi request/response / all requests
        errors.jsonl    — mọi lỗi / all errors
        aspx_state.jsonl— ViewState snapshots
        screenshots/    — ảnh chụp khi lỗi / error screenshots
"""

from __future__ import annotations

import os
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ── Biến toàn cục lưu các debugger đang chạy / Global registry of active debuggers ──
# Dùng để finalize tất cả khi kết thúc session
_active_debuggers: list[Any] = []
_lock = threading.Lock()


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


_configure_stdout()


def _utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _debug_enabled() -> bool:
    """
    🇻🇳 Kiểm tra xem debug có được bật không.
        Đọc từ biến môi trường PORTAL_DEBUG (được load từ portal.env).
        Mặc định: bật (true).
    🇬🇧 Check if debug is enabled.
        Read from PORTAL_DEBUG env var (loaded from portal.env).
        Default: on (true).
    """
    val = os.getenv("PORTAL_DEBUG", "true").strip().lower()
    return val in ("1", "true", "yes", "y", "on")


def _get_run_name() -> str:
    """
    🇻🇳 Tạo tên phiên debug từ biến môi trường hoặc timestamp.
    🇬🇧 Generate debug session name from env var or timestamp.
    """
    return os.getenv("PORTAL_DEBUG_RUN_NAME", "").strip() or f"auto_{_utc_stamp()}"


def _on_new_page(page: Any, run_name: str) -> None:
    """
    🇻🇳 Callback: được gọi mỗi khi có tab/page mới trong BrowserContext.
         Tự động attach PortalDeepDebugger vào page đó.
    🇬🇧 Callback: called every time a new tab/page opens in BrowserContext.
         Automatically attaches PortalDeepDebugger to that page.
    """
    try:
        from portal_deep_debug import AspxFixHelper, PortalDeepDebugger

        dbg = PortalDeepDebugger(
            page,
            run_name=run_name,
            base_dir="runtime/portal_debug",
            screenshot_on_error=True,
            skip_static=True,
        )
        dbg.attach()

        # Inject HUD debug overlay lên trang / Inject debug HUD onto page
        # Dùng page.once("load") để đợi trang load xong rồi mới inject
        # Use page.once("load") to wait for page load before injecting
        def _inject_after_load() -> None:
            try:
                fix = AspxFixHelper(page, dbg)
                fix.dong_hop_thoai_dismiss_dialog()
                fix.tiem_overlay_debug_inject()
            except Exception:
                pass

        try:
            page.once("load", lambda: _inject_after_load())
        except Exception:
            pass

        with _lock:
            _active_debuggers.append(dbg)

        print(f"[AutoDebug] ✓ Debugger gắn vào tab mới / attached to new tab: {page.url or 'about:blank'}")

    except ImportError:
        print("[AutoDebug][WARN] portal_deep_debug.py không tìm thấy / not found — bỏ qua debug / skipping debug")
    except Exception as exc:
        print(f"[AutoDebug][WARN] Không thể gắn debugger / Could not attach debugger: {exc}")


def setup_debug_autostart(context: Any, run_name: str | None = None) -> bool:
    """
    🇻🇳  Gọi hàm này MỘT LẦN sau khi BrowserContext mở.
         Sau đó debugger tự động gắn vào mọi page mới.

         Tham số:
           context  = BrowserContext từ Playwright
           run_name = tên tùy chọn cho phiên debug (để đặt tên thư mục log)

         Trả về:
           True  = đã setup thành công
           False = debug bị tắt (PORTAL_DEBUG=false) hoặc có lỗi

         Ví dụ:
           context = playwright.chromium.launch_persistent_context(...)
           setup_debug_autostart(context, run_name="bulk_lookup")

    🇬🇧  Call this ONCE after BrowserContext opens.
         After that, the debugger auto-attaches to every new page.

         Parameters:
           context  = BrowserContext from Playwright
           run_name = optional name for the debug session (used for log folder)

         Returns:
           True  = setup successful
           False = debug disabled (PORTAL_DEBUG=false) or error

         Example:
           context = playwright.chromium.launch_persistent_context(...)
           setup_debug_autostart(context, run_name="bulk_lookup")
    """
    if not _debug_enabled():
        print("[AutoDebug] Debug bị tắt / disabled (PORTAL_DEBUG=false). Bỏ qua / Skipping.")
        return False

    ten_phien = run_name or _get_run_name()

    try:
        # Hook vào context: mỗi page mới → gọi _on_new_page
        # Hook into context: every new page → call _on_new_page
        context.on("page", lambda page: _on_new_page(page, ten_phien))

        # Gắn ngay vào các page đang mở sẵn / Attach to already-open pages
        for page in context.pages:
            _on_new_page(page, ten_phien)

        print(f"[AutoDebug] ✓ Auto-debug BẬT / enabled — phiên / session: {ten_phien}")
        print(f"[AutoDebug]   Logs → runtime/portal_debug/{ten_phien}*/")
        return True

    except Exception as exc:
        print(f"[AutoDebug][ERROR] setup_debug_autostart thất bại / failed: {exc}")
        return False


def finalize_all() -> None:
    """
    🇻🇳  Kết thúc tất cả debugger đang chạy và lưu báo cáo.
         Gọi hàm này khi script kết thúc (trong finally block).
    🇬🇧  Finalize all active debuggers and save reports.
         Call this when the script ends (in finally block).

    Ví dụ / Example:
        try:
            # ... chạy automation / run automation ...
        finally:
            from portal_debug_autostart import finalize_all
            finalize_all()
    """
    with _lock:
        danh_sach = list(_active_debuggers)

    if not danh_sach:
        return

    print(f"\n[AutoDebug] Đang kết thúc / Finalizing {len(danh_sach)} debugger(s)...")
    for dbg in danh_sach:
        try:
            dbg.finalize()
        except Exception as exc:
            print(f"[AutoDebug][WARN] finalize thất bại / failed: {exc}")

    with _lock:
        _active_debuggers.clear()
