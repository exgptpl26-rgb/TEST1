"""
╔══════════════════════════════════════════════════════════════════════════════╗
║         PORTAL DEEP DEBUG — ASPX BROWSER AUTOMATION INSPECTOR              ║
║         Phiên bản Song Ngữ: Tiếng Việt + English                          ║
║         Dành cho: Người mới học + Developer làm việc song song             ║
║         For: Beginners studying + Developers working in parallel           ║
╚══════════════════════════════════════════════════════════════════════════════╝

╔══════════════════════════════════════════════════════════════════════════════╗
║  FILE NÀY LÀM GÌ? / WHAT DOES THIS FILE DO?                               ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                            ║
║  🇻🇳 TIẾNG VIỆT                                                             ║
║  File này là "hộp đen" ghi lại MỌI THỨ xảy ra trong trình duyệt          ║
║  khi bot tự động thao tác trên cổng thông tin (portal).                   ║
║                                                                            ║
║  Nó ghi lại:                                                               ║
║    1. Mọi yêu cầu mạng (request) — trình duyệt hỏi server cái gì         ║
║    2. Mọi phản hồi (response) — server trả lời gì                        ║
║    3. Lỗi JavaScript trên trang                                           ║
║    4. Mọi hành động tự động: bấm nút, điền form, chuyển trang            ║
║    5. Trạng thái nội bộ của ASP.NET (ViewState, EventValidation)          ║
║    6. Tự chụp ảnh màn hình khi có lỗi                                    ║
║                                                                            ║
║  🇬🇧 ENGLISH                                                                ║
║  This file is a "black box recorder" that captures EVERYTHING happening   ║
║  in the browser while the bot automates actions on the portal.            ║
║                                                                            ║
║  It records:                                                               ║
║    1. Every network request — what the browser asks the server            ║
║    2. Every response — what the server answers back                       ║
║    3. JavaScript errors on the page                                       ║
║    4. Every automated action: click, fill, navigate                       ║
║    5. ASP.NET internal state (ViewState, EventValidation)                 ║
║    6. Auto-screenshots when errors occur                                  ║
║                                                                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

╔══════════════════════════════════════════════════════════════════════════════╗
║  CÁCH CHẠY / HOW TO RUN                                                    ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                            ║
║  Cách 1 — File bat (dễ nhất / easiest):                                   ║
║    Bấm đúp vào: launchers\\run_portal_deep_debug.bat                       ║
║                                                                            ║
║  Cách 2 — Dòng lệnh / Command line:                                       ║
║    venv\\Scripts\\python.exe portal_deep_debug.py                           ║
║    venv\\Scripts\\python.exe portal_deep_debug.py --cdp-url http://...     ║
║    venv\\Scripts\\python.exe portal_deep_debug.py --print-arch             ║
║                                                                            ║
║  Cách 3 — Nhúng vào code khác / Embed in other scripts:                   ║
║    from portal_deep_debug import PortalDeepDebugger, AspxFixHelper        ║
║    debugger = PortalDeepDebugger(page).attach()                           ║
║                                                                            ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

# ══════════════════════════════════════════════════════════════════════════════
#  IMPORT CÁC THƯ VIỆN / IMPORT LIBRARIES
#  ─────────────────────────────────────────────────────────────────────────────
#  🇻🇳 "Import" nghĩa là "mượn công cụ từ thư viện khác".
#     Giống như bạn mượn máy tính từ phòng kế toán trước khi tính toán.
#
#  🇬🇧 "Import" means borrowing tools from other libraries.
#     Like borrowing a calculator from accounting before doing math.
# ══════════════════════════════════════════════════════════════════════════════

from __future__ import annotations  # Cho phép dùng kiểu dữ liệu mới hơn / Allow newer type hints

import argparse    # Đọc tham số từ dòng lệnh / Read command-line arguments
import json        # Xử lý dữ liệu JSON (định dạng trao đổi dữ liệu phổ biến) / Handle JSON data
import re          # Tìm kiếm văn bản theo mẫu (regex) / Pattern-based text search
import sys         # Tương tác với hệ thống / Interact with the OS
import time        # Đo thời gian, tạm dừng / Measure time, pause
import traceback   # In thông tin lỗi chi tiết / Print detailed error info
from datetime import datetime, timezone  # Làm việc với ngày giờ / Work with dates/times
from pathlib import Path                 # Làm việc với đường dẫn file / Work with file paths
from typing import Any                   # Kiểu dữ liệu bất kỳ / Any data type


def _configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


_configure_stdout()


# ══════════════════════════════════════════════════════════════════════════════
#  HƯỚNG DẪN HỌC CHO NGƯỜI MỚI BẮT ĐẦU
#  BEGINNER LEARNING GUIDE
# ══════════════════════════════════════════════════════════════════════════════

BEGINNER_GUIDE: dict[str, Any] = {

    # ── BÀI 1: WEB HOẠT ĐỘNG NHƯ THẾ NÀO? / LESSON 1: HOW DOES THE WEB WORK? ──
    "bai_1_web_hoat_dong": {
        "vi": """
        Khi bạn mở một trang web, máy tính của bạn làm 4 bước:
        1. GỬI YÊU CẦU (Request): Trình duyệt hỏi server "Cho tôi xem trang này"
        2. SERVER XỬ LÝ: Server chạy code, đọc database, chuẩn bị câu trả lời
        3. NHẬN PHẢN HỒI (Response): Server gửi lại HTML (bộ khung trang web)
        4. HIỂN THỊ: Trình duyệt vẽ trang từ HTML nhận được

        Ví dụ thực tế:
        Bạn gõ "nộp đơn" → Browser POST form lên server
        → Server lưu vào database → Server trả về trang "thành công"
        """,
        "en": """
        When you open a web page, your computer does 4 steps:
        1. SEND REQUEST: Browser asks server "Give me this page"
        2. SERVER PROCESSES: Server runs code, reads database, prepares answer
        3. RECEIVE RESPONSE: Server sends back HTML (the page skeleton)
        4. DISPLAY: Browser draws the page from the received HTML

        Real example:
        You click "submit form" → Browser POSTs form to server
        → Server saves to database → Server returns "success" page
        """,
    },

    # ── BÀI 2: ASP.NET WEBFORMS LÀ GÌ? / LESSON 2: WHAT IS ASP.NET WEBFORMS? ──
    "bai_2_aspnet_webforms": {
        "vi": """
        ASP.NET WebForms là một công nghệ web CŨ của Microsoft (ra đời ~2002).
        Cổng thông tin này dùng WebForms. Đặc điểm:

        ▸ POSTBACK: Mỗi lần bạn bấm nút hoặc chọn dropdown → toàn bộ trang
          được GỬI LẠI lên server (gọi là "postback"), server tạo lại trang mới.
          Giống như: mỗi lần chỉnh 1 câu trong văn bản, bạn in lại toàn bộ tài liệu!

        ▸ VIEWSTATE: Server phải "nhớ" trạng thái trang (ô nào đang chọn,
          grid đang ở trang mấy...). Nó làm bằng cách nhúng một trường ẩn
          khổng lồ tên __VIEWSTATE vào HTML. Trường này chứa toàn bộ trạng thái
          được mã hóa Base64.

        ▸ UPDATE PANEL: Phiên bản "nhanh hơn" — chỉ cập nhật một phần trang
          thay vì tải lại toàn bộ. Nhưng vẫn dùng cơ chế PostBack phía sau.

        Tại sao quan trọng với bot?
        → Bot phải hiểu PostBack để biết khi nào trang đã "sẵn sàng"
        → Bot không được bấm nút 2 lần trước khi PostBack hoàn tất
        → Bot phải đọc ViewState mới nhất trước mỗi lần submit form
        """,
        "en": """
        ASP.NET WebForms is an OLD Microsoft web technology (born ~2002).
        This portal uses WebForms. Key characteristics:

        ▸ POSTBACK: Every time you click a button or change a dropdown → the
          entire page is SENT BACK to the server (called a "postback"), and
          the server builds a brand-new page.
          Like: every time you change one sentence, you reprint the whole document!

        ▸ VIEWSTATE: The server must "remember" the page state (which checkbox
          is checked, which page the grid is on...). It does this by embedding
          a huge hidden field called __VIEWSTATE in the HTML. This field contains
          the entire state encoded in Base64.

        ▸ UPDATE PANEL: The "faster" version — only updates part of the page
          instead of reloading everything. But still uses PostBack mechanism
          under the hood.

        Why this matters for bots?
        → The bot must understand PostBack to know when the page is "ready"
        → The bot must not click a button twice before PostBack completes
        → The bot must read fresh ViewState before every form submission
        """,
    },

    # ── BÀI 3: PLAYWRIGHT LÀ GÌ? / LESSON 3: WHAT IS PLAYWRIGHT? ─────────────
    "bai_3_playwright": {
        "vi": """
        Playwright là thư viện Python/JavaScript để điều khiển trình duyệt
        bằng code — giống như có người ngồi trước máy tính và làm thay bạn.

        Playwright có thể:
        ▸ Mở trang web:         page.goto("https://example.com")
        ▸ Bấm nút:             page.click("#btnSearch")
        ▸ Điền vào ô text:     page.fill("#txtName", "Công ty ABC")
        ▸ Chọn dropdown:       page.select_option("#ddlStatus", "1")
        ▸ Chờ trang tải xong:  page.wait_for_load_state("networkidle")
        ▸ Chụp màn hình:       page.screenshot(path="anh.png")
        ▸ Chạy JavaScript:     page.evaluate("document.title")
        ▸ Đọc nội dung trang:  page.content()

        Trong dự án này Playwright dùng Chromium (trình duyệt giống Chrome)
        để mở portal, đăng nhập, tìm kiếm công ty, điền form, nộp hồ sơ.
        """,
        "en": """
        Playwright is a Python/JavaScript library to control a browser with
        code — like having someone sit at the computer doing things for you.

        Playwright can:
        ▸ Open a page:          page.goto("https://example.com")
        ▸ Click a button:       page.click("#btnSearch")
        ▸ Fill a text box:      page.fill("#txtName", "Company ABC")
        ▸ Choose dropdown:      page.select_option("#ddlStatus", "1")
        ▸ Wait for page load:   page.wait_for_load_state("networkidle")
        ▸ Take screenshot:      page.screenshot(path="img.png")
        ▸ Run JavaScript:       page.evaluate("document.title")
        ▸ Read page content:    page.content()

        In this project Playwright uses Chromium (a Chrome-like browser)
        to open the portal, log in, search companies, fill forms, submit records.
        """,
    },

    # ── BÀI 4: SELECTOR LÀ GÌ? / LESSON 4: WHAT IS A SELECTOR? ──────────────
    "bai_4_selector": {
        "vi": """
        Selector là "địa chỉ" để tìm một phần tử trên trang web.
        Giống như địa chỉ nhà: "Số 5, đường Lê Lợi, quận 1".

        Các loại selector phổ biến:
        ▸ #id          → Tìm phần tử có id cụ thể.   VD: #btnSearch
        ▸ .class       → Tìm phần tử có class.        VD: .btn-blue
        ▸ input[name]  → Tìm input theo tên.          VD: input[name="txtSearch"]
        ▸ div > span   → Span ngay trong div.          VD: .panel > h3

        Trong ASP.NET, ID thường rất dài vì có tiền tố:
          ctl00_ContentPlaceHolder1_btnSearch
          ↑ MasterPage  ↑ Content area      ↑ Tên control bạn đặt

        Mẹo: Dùng F12 trong trình duyệt, click vào phần tử, xem "id" hoặc "name"
        trong tab Elements. Đó là selector bạn cần.
        """,
        "en": """
        A selector is an "address" to find an element on a web page.
        Like a home address: "5 Le Loi Street, District 1".

        Common selector types:
        ▸ #id          → Find element with specific id.   Ex: #btnSearch
        ▸ .class       → Find element by class.           Ex: .btn-blue
        ▸ input[name]  → Find input by name.              Ex: input[name="txtSearch"]
        ▸ div > span   → Span directly inside div.        Ex: .panel > h3

        In ASP.NET, IDs are often long because they have a prefix:
          ctl00_ContentPlaceHolder1_btnSearch
          ↑ MasterPage  ↑ Content area         ↑ Control name you set

        Tip: Press F12 in browser, click an element, see "id" or "name" in
        the Elements tab. That is the selector you need.
        """,
    },

    # ── BÀI 5: JSON / JSONL LÀ GÌ? / LESSON 5: WHAT IS JSON/JSONL? ──────────
    "bai_5_json_jsonl": {
        "vi": """
        JSON (JavaScript Object Notation) là định dạng lưu dữ liệu có cấu trúc.
        Đọc được bởi cả con người lẫn máy tính.

        Ví dụ JSON:
        {
            "ten": "Công ty ABC",
            "ma_so": "0123456789",
            "trang_thai": "hoat_dong",
            "so_vi_pham": 3
        }

        JSONL (JSON Lines) = mỗi dòng là một JSON riêng. File actions.jsonl:
        {"ts": "2026-05-30T...", "action": "click", "selector": "#btnSearch"}
        {"ts": "2026-05-30T...", "action": "fill",  "selector": "#txtName"}
        {"ts": "2026-05-30T...", "action": "error", "note": "timeout"}

        Tại sao dùng JSONL? Vì dễ đọc từng dòng một, tiện cho log ghi liên tục.
        """,
        "en": """
        JSON (JavaScript Object Notation) is a structured data format.
        Readable by both humans and computers.

        JSON example:
        {
            "name": "Company ABC",
            "tax_id": "0123456789",
            "status": "active",
            "violations": 3
        }

        JSONL (JSON Lines) = each line is a separate JSON. File actions.jsonl:
        {"ts": "2026-05-30T...", "action": "click", "selector": "#btnSearch"}
        {"ts": "2026-05-30T...", "action": "fill",  "selector": "#txtName"}
        {"ts": "2026-05-30T...", "action": "error", "note": "timeout"}

        Why JSONL? Easy to read line by line, convenient for continuous logging.
        """,
    },

    # ── BÀI 6: CDP LÀ GÌ? / LESSON 6: WHAT IS CDP? ──────────────────────────
    "bai_6_cdp": {
        "vi": """
        CDP = Chrome DevTools Protocol
        Là "cổng kết nối bí mật" vào trình duyệt Chrome/Chromium.

        Khi bạn mở Chrome với --remote-debugging-port=9222, Chrome mở một
        "cửa sổ" cho phép các chương trình bên ngoài kết nối vào và:
        → Đọc nội dung trang
        → Xem request/response mạng
        → Chạy JavaScript
        → Chụp màn hình
        → Điều khiển mọi thứ

        Mở http://localhost:9222 trong trình duyệt khác để xem các tab đang mở.
        Đây là cách Playwright và PortalDeepDebugger kết nối vào browser của bạn.

        Lưu ý: Port 9222 chỉ hoạt động trên máy local, không bị lộ ra internet
        trừ khi bạn cố tình cấu hình như vậy.
        """,
        "en": """
        CDP = Chrome DevTools Protocol
        It's a "secret backdoor" into the Chrome/Chromium browser.

        When you open Chrome with --remote-debugging-port=9222, Chrome opens a
        "window" that allows external programs to connect and:
        → Read page content
        → View network requests/responses
        → Execute JavaScript
        → Take screenshots
        → Control everything

        Open http://localhost:9222 in another browser to see currently open tabs.
        This is how Playwright and PortalDeepDebugger connect to your browser.

        Note: Port 9222 only works locally, not exposed to the internet
        unless you deliberately configure it that way.
        """,
    },

    # ── BÀI 7: CÁC LỖI THƯỜNG GẶP / LESSON 7: COMMON ERRORS ─────────────────
    "bai_7_loi_thuong_gap": {
        "vi": """
        Các lỗi phổ biến khi tự động hóa ASPX và cách nhận biết:

        LỖI 1: "Element not found" / "Không tìm thấy phần tử"
          → Selector sai, hoặc trang chưa tải xong, hoặc UpdatePanel vừa làm mới DOM
          → FIX: Chờ thêm, dùng wait_for_selector trước khi tìm

        LỖI 2: "Invalid viewstate"
          → ViewState đã hết hạn hoặc bị sai
          → FIX: Tải lại trang, đọc ViewState mới, rồi submit

        LỖI 3: Trang chuyển về trang đăng nhập
          → Session đã hết (thường sau 20-30 phút không hoạt động)
          → FIX: Kiểm tra URL sau mỗi hành động, nếu về login → đăng nhập lại

        LỖI 4: Form nộp 2 lần → tạo dữ liệu trùng
          → Click quá nhanh, PostBack chưa hoàn tất
          → FIX: Sau khi click Submit, chờ networkidle rồi mới làm tiếp

        LỖI 5: Chữ tiếng Việt bị lỗi (mojibake)
          → Encoding không phải UTF-8
          → FIX: Thêm chcp 65001 vào bat file, dùng encoding='utf-8' trong Python
        """,
        "en": """
        Common errors when automating ASPX and how to recognize them:

        ERROR 1: "Element not found"
          → Wrong selector, page not loaded yet, or UpdatePanel just refreshed DOM
          → FIX: Add wait, use wait_for_selector before interacting

        ERROR 2: "Invalid viewstate"
          → ViewState expired or corrupted
          → FIX: Reload page, read fresh ViewState, then submit

        ERROR 3: Page redirects to login page
          → Session expired (usually after 20-30 min of inactivity)
          → FIX: Check URL after each action, if login page → re-login

        ERROR 4: Form submitted twice → duplicate records created
          → Clicked too fast, PostBack not completed
          → FIX: After clicking Submit, wait for networkidle before continuing

        ERROR 5: Vietnamese characters garbled (mojibake)
          → Encoding is not UTF-8
          → FIX: Add chcp 65001 to bat files, use encoding='utf-8' in Python
        """,
    },
}


# ══════════════════════════════════════════════════════════════════════════════
#  KIẾN TRÚC CỔng THÔNG TIN ASPX / ASPX PORTAL ARCHITECTURE REFERENCE
#  ─────────────────────────────────────────────────────────────────────────────
#  🇻🇳 Dict này là nguồn thông tin duy nhất về portal. Khi bạn phát hiện
#     trang mới, selector mới, lỗi mới → thêm vào đây.
#
#  🇬🇧 This dict is the single source of truth about the portal. When you
#     discover a new page, selector, or error → add it here.
# ══════════════════════════════════════════════════════════════════════════════

ASPX_ARCHITECTURE: dict[str, Any] = {

    # ── CÔNG NGHỆ SỬ DỤNG / TECHNOLOGY STACK ────────────────────────────────
    # 🇻🇳 Danh sách công nghệ mà cổng thông tin sử dụng
    # 🇬🇧 List of technologies the portal is built on
    "stack": {
        "framework":        "ASP.NET WebForms (ASPX) — công nghệ web cũ của Microsoft / Old Microsoft web tech",
        "render_model":     "Server-side HTML — server tạo toàn bộ HTML / Server generates all HTML",
        "ajax":             "Microsoft ScriptManager + UpdatePanel — cập nhật 1 phần trang / Partial page update",
        "viewstate":        "__VIEWSTATE — trường ẩn lưu trạng thái trang / Hidden field storing page state",
        "event_validation": "__EVENTVALIDATION — bảo vệ chống giả mạo form / Anti-CSRF for form controls",
        "session":          "ASP.NET_SessionId cookie — phiên làm việc phía server / Server-side session",
        "auth":             ".ASPXAUTH cookie — xác thực đăng nhập / Login authentication",
        "encoding":         "UTF-8 — cần chcp 65001 trên Windows / Required chcp 65001 on Windows",
        "js_framework":     "jQuery (legacy) + MS AJAX Library",
    },

    # ── CÁC TRANG TRONG PORTAL / KNOWN PORTAL PAGES ──────────────────────────
    # 🇻🇳 Mô tả các trang đã biết: URL, selector quan trọng, lỗi có thể gặp
    # 🇬🇧 Describes known pages: URL, key selectors, possible errors
    "pages": {
        "dang_nhap_login": {
            "mo_ta_vi":     "Trang đăng nhập vào hệ thống",
            "description":  "System login page",
            "url_pattern":  "/Account/Login",
            "title_hint":   "Đăng nhập",
            "selectors": {
                "username": "#Username    ← ô nhập tên đăng nhập / username input",
                "password": "#Password    ← ô nhập mật khẩu / password input",
                "submit":   "input.btn.btn-blue[type='submit']  ← nút đăng nhập / login button",
            },
            "notes_vi": "Sau khi đăng nhập thành công, server tạo cookie .ASPXAUTH",
            "notes_en": "On success, server creates .ASPXAUTH cookie for session",
        },
        "trang_chu_dashboard": {
            "mo_ta_vi":    "Trang chủ sau khi đăng nhập",
            "description": "Main dashboard after login",
            "url_pattern": "/Home/Index",
            "title_hint":  "Hậu kiểm",
            "selectors": {
                "tab_doanh_nghiep": "div.btn-ent.btn-item  ← tab Doanh nghiệp / Business tab",
            },
        },
        "tim_kiem_doanh_nghiep_search": {
            "mo_ta_vi":    "Trang tìm kiếm và danh sách doanh nghiệp",
            "description": "Business search and listing page",
            "url_pattern": "/Enterprise",
            "selectors": {
                "o_tim_kiem":    "#ctl00_ContentPlaceHolder1_txtSearch   ← ô tìm kiếm",
                "nut_tim":       "#ctl00_ContentPlaceHolder1_btnSearch   ← nút Tìm",
                "bang_ket_qua":  "#ctl00_ContentPlaceHolder1_gvEnterprise ← bảng kết quả",
                "hang_ket_qua":  "#ctl00_ContentPlaceHolder1_gvEnterprise tr.gridrow",
            },
            "su_kien_postback_vi": {
                "tim_kiem":    "Bấm nút Tìm → PostBack gửi từ khóa lên server",
                "trang_tiep":  "Bấm trang tiếp → PostBack với Page$Next",
                "chon_hang":   "Bấm vào dòng → PostBack với Select$N",
            },
            "postback_events_en": {
                "search":      "Click Search → PostBack sends keyword to server",
                "page_next":   "Click next page → PostBack with Page$Next",
                "select_row":  "Click row → PostBack with Select$N",
            },
        },
        "chi_tiet_doanh_nghiep_detail": {
            "mo_ta_vi":    "Trang chi tiết một doanh nghiệp cụ thể",
            "description": "Detail page for one specific company",
            "url_pattern": "/Enterprise/Detail",
            "selectors": {
                "ma_so_dn":   "#ctl00_ContentPlaceHolder1_lblMaSoDN   ← mã số doanh nghiệp",
                "ten_dn":     "#ctl00_ContentPlaceHolder1_lblTenDN    ← tên doanh nghiệp",
                "them_vi_pham":"#ctl00_ContentPlaceHolder1_btnAddViolation  ← nút Thêm vi phạm",
                "them_wr":    "#ctl00_ContentPlaceHolder1_btnAddWarningRevoke ← nút Thêm WR",
            },
            "updatepanel_vi": "Phần tab trong trang này dùng UpdatePanel — không reload toàn trang",
            "updatepanel_en": "Tab sections use UpdatePanel — no full page reload",
        },
        "them_vi_pham_add_violation": {
            "mo_ta_vi":    "Form thêm vi phạm mới cho doanh nghiệp",
            "description": "Form to add a new violation for a company",
            "url_pattern": "/Enterprise/AddViolation",
            "selectors": {
                "ngay_vi_pham": "#ctl00_ContentPlaceHolder1_txtVioDate  ← ngày vi phạm (dd/mm/yyyy)",
                "can_cu":       "#ctl00_ContentPlaceHolder1_ddlBasis    ← dropdown căn cứ pháp lý",
                "noi_dung":     "#ctl00_ContentPlaceHolder1_txtContent  ← nội dung vi phạm",
                "luu":          "#ctl00_ContentPlaceHolder1_btnSave     ← nút Lưu",
                "huy":          "#ctl00_ContentPlaceHolder1_btnCancel   ← nút Hủy",
            },
            "loi_thuong_gap_vi": [
                "Bạn chưa nhập ngày vi phạm → điền ngày trước",
                "Bạn chưa chọn căn cứ → chọn dropdown trước",
                "Không thể lưu → session hết hạn hoặc dữ liệu sai",
            ],
            "common_errors_en": [
                "Date not entered → fill date first",
                "Basis not selected → pick from dropdown first",
                "Cannot save → session expired or invalid data",
            ],
        },
        "hang_doi_duyet_approval_queue": {
            "mo_ta_vi":    "Hàng đợi phê duyệt hồ sơ",
            "description": "Record approval queue",
            "url_pattern": "/Approval",
            "selectors": {
                "bang_duyet":  "#ctl00_ContentPlaceHolder1_gvApproval",
                "nut_duyet":   "#ctl00_ContentPlaceHolder1_btnApprove",
                "nut_tu_choi": "#ctl00_ContentPlaceHolder1_btnReject",
            },
        },
    },

    # ── CƠ CHẾ POSTBACK / POSTBACK MECHANISM ─────────────────────────────────
    # 🇻🇳 Giải thích kỹ cơ chế PostBack — quan trọng để debug
    # 🇬🇧 Detailed PostBack explanation — critical for debugging
    "co_che_postback": {
        "giai_thich_vi": """
            PostBack là cơ chế cốt lõi của ASP.NET WebForms.
            Mỗi khi user bấm nút / chọn dropdown → hàm JavaScript
            __doPostBack(eventTarget, eventArgument) được gọi.
            Hàm này SUBMIT toàn bộ form về server qua POST request.
            Server xử lý, tạo trang mới, gửi lại. Trình duyệt hiển thị trang mới.
            Toàn bộ quá trình này mất 0.5 → 5 giây tùy server.
        """,
        "explanation_en": """
            PostBack is the core mechanism of ASP.NET WebForms.
            Every time a user clicks a button or selects a dropdown → the JS function
            __doPostBack(eventTarget, eventArgument) is called.
            This function SUBMITS the entire form to the server via POST request.
            Server processes, creates new page, sends it back. Browser shows new page.
            This whole process takes 0.5 → 5 seconds depending on server speed.
        """,
        "cac_truong_an_key_fields": {
            "__VIEWSTATE": {
                "vi": "Lưu toàn bộ trạng thái trang (mã hóa Base64). Rất dài.",
                "en": "Stores entire page state (Base64 encoded). Very long.",
            },
            "__EVENTVALIDATION": {
                "vi": "Danh sách các sự kiện hợp lệ (chống gian lận form)",
                "en": "List of valid events (prevents form forgery)",
            },
            "__EVENTTARGET": {
                "vi": "ID của control đã kích hoạt sự kiện",
                "en": "ID of the control that triggered the event",
            },
            "__EVENTARGUMENT": {
                "vi": "Tham số đi kèm sự kiện (VD: 'Page$Next' để sang trang tiếp)",
                "en": "Event argument (e.g. 'Page$Next' to go to next page)",
            },
            "__ASYNCPOST": {
                "vi": "Bằng 'true' khi là UpdatePanel async PostBack",
                "en": "Set to 'true' when it's an UpdatePanel async PostBack",
            },
        },
        "meo_tu_dong_hoa_vi": [
            "Luôn chờ networkidle sau mỗi PostBack",
            "Sau UpdatePanel refresh → query lại tất cả selector vì DOM đã bị thay",
            "ViewState mới mỗi trang → đọc lại trước khi submit",
            "Nếu trang trắng sau PostBack → session đã hết, đăng nhập lại",
        ],
        "automation_tips_en": [
            "Always wait for networkidle after every PostBack",
            "After UpdatePanel refresh → re-query all selectors, DOM was replaced",
            "New ViewState on every page → read fresh before submitting",
            "Blank page after PostBack → session expired, re-login",
        ],
    },

    # ── UPDATE PANEL / AJAX ───────────────────────────────────────────────────
    "updatepanel_ajax": {
        "giai_thich_vi": """
            UpdatePanel là cải tiến của PostBack — chỉ làm mới một phần trang.
            Phản hồi từ server là chuỗi đặc biệt:
            <độ_dài>|updatePanel|<id_panel>|<html_mới>|
            Playwright nhận biết bằng header: X-MicrosoftAjax: Delta=true
        """,
        "explanation_en": """
            UpdatePanel is an improvement over PostBack — refreshes only part of the page.
            The server response is a special string:
            <length>|updatePanel|<panel_id>|<new_html>|
            Playwright detects it by header: X-MicrosoftAjax: Delta=true
        """,
        "meo_vi": [
            "Sau khi UpdatePanel xong → chờ selector cụ thể trong panel đó xuất hiện",
            "Lỗi UpdatePanel: xem console browser tìm 'PageRequestManagerServerErrorException'",
            "Nếu spinner không dừng → UpdatePanel bị treo → reload trang và thử lại",
        ],
        "tips_en": [
            "After UpdatePanel completes → wait for a specific selector inside that panel",
            "UpdatePanel error: check browser console for 'PageRequestManagerServerErrorException'",
            "If spinner never stops → UpdatePanel hung → reload page and retry",
        ],
    },

    # ── LỖI & CÁCH SỬA / ERRORS & FIXES ──────────────────────────────────────
    "loi_va_cach_sua": {
        "ViewState_khong_hop_le": {
            "trieu_chung_vi": "Server trả về 500 hoặc thông báo 'Invalid viewstate'",
            "symptom_en":     "Server returns 500 or 'Invalid viewstate' message",
            "nguyen_nhan_vi": "ViewState đã hết hạn hoặc không khớp session hiện tại",
            "cause_en":       "ViewState expired or doesn't match current session",
            "cach_sua_vi": [
                "Luôn GET trang mới trước khi submit form",
                "Không dùng lại ViewState từ session cũ",
                "Nếu session hết → đăng nhập lại rồi thử tiếp",
            ],
            "fix_en": [
                "Always do a fresh GET of the page before submitting a form",
                "Never reuse a ViewState from a previous session",
                "If session expired → re-login then retry",
            ],
        },
        "session_het_han": {
            "trieu_chung_vi": "Trang tự chuyển về /Account/Login giữa chừng",
            "symptom_en":     "Page redirects to /Account/Login mid-session",
            "nguyen_nhan_vi": "Phiên ASP.NET hết hạn (mặc định 20 phút không hoạt động)",
            "cause_en":       "ASP.NET session timeout (default 20 min idle)",
            "cach_sua_vi": [
                "Sau mỗi navigation → kiểm tra URL có chứa '/Login' không",
                "Dùng profile browser cố định để giữ cookie",
                "Thêm hàm looks_logged_in() kiểm tra trước mỗi lô",
            ],
            "fix_en": [
                "After every navigation → check if URL contains '/Login'",
                "Use persistent browser profile to keep cookies",
                "Add looks_logged_in() check before every batch",
            ],
        },
        "selector_khong_tim_thay": {
            "trieu_chung_vi": "ElementHandle detached; element not found",
            "symptom_en":     "ElementHandle is detached; element not found after action",
            "nguyen_nhan_vi": "DOM bị thay thế bởi PostBack/UpdatePanel",
            "cause_en":       "DOM was replaced by PostBack or UpdatePanel",
            "cach_sua_vi": [
                "Không lưu ElementHandle qua PostBack — luôn query lại",
                "Dùng page.locator() (lazy) thay vì page.query_selector() (eager)",
                "Sau PostBack → chờ selector ổn định rồi mới tương tác",
            ],
            "fix_en": [
                "Never store ElementHandle across postbacks — always re-query",
                "Use page.locator() (lazy) instead of page.query_selector() (eager)",
                "After PostBack → wait for stable selector before interacting",
            ],
        },
        "submit_2_lan": {
            "trieu_chung_vi": "Tạo bản ghi trùng; form nộp 2 lần",
            "symptom_en":     "Duplicate records; form submitted twice",
            "nguyen_nhan_vi": "Click Submit 2 lần trước khi PostBack xong",
            "cause_en":       "Clicked submit twice before PostBack completed",
            "cach_sua_vi": [
                "Sau click Submit → chờ networkidle rồi mới làm tiếp",
                "Kiểm tra nút Submit có bị disable sau click không",
            ],
            "fix_en": [
                "After clicking Submit → wait for networkidle before continuing",
                "Check if Submit button gets disabled after clicking",
            ],
        },
        "encoding_loi_chu_viet": {
            "trieu_chung_vi": "Chữ tiếng Việt bị lỗi (ÃÆÃ...)",
            "symptom_en":     "Vietnamese characters garbled (mojibake)",
            "nguyen_nhan_vi": "Terminal/file không dùng UTF-8",
            "cause_en":       "Terminal/file not using UTF-8 encoding",
            "cach_sua_vi": [
                "Thêm 'chcp 65001' vào đầu tất cả file .bat",
                "Đặt PYTHONIOENCODING=utf-8 trong môi trường",
                "Dùng open(file, encoding='utf-8') trong Python",
            ],
            "fix_en": [
                "Add 'chcp 65001' to top of all .bat files",
                "Set PYTHONIOENCODING=utf-8 environment variable",
                "Use open(file, encoding='utf-8') in Python",
            ],
        },
        "khong_co_ket_qua_tim_kiem": {
            "trieu_chung_vi": "Tìm kiếm trả về bảng rỗng dù dữ liệu tồn tại",
            "symptom_en":     "Search returns empty grid even though data exists",
            "nguyen_nhan_vi": "Ô tìm kiếm chưa điền đúng, hoặc filter ẩn đang bật",
            "cause_en":       "Search field not properly filled, or hidden filter active",
            "cach_sua_vi": [
                "Xác minh giá trị trong ô sau khi fill: page.input_value(selector)",
                "Thử nhấn Enter thay vì click nút nếu PostBack không kích hoạt",
                "Kiểm tra mã số DN: 10 hoặc 13 chữ số, không có khoảng trắng",
            ],
            "fix_en": [
                "Verify input value after fill: page.input_value(selector)",
                "Try pressing Enter instead of clicking button if PostBack doesn't fire",
                "Check MSDN format: 10 or 13 digits, no spaces",
            ],
        },
    },

    # ── CHIẾN LƯỢC SELECTOR / SELECTOR STRATEGY ───────────────────────────────
    "chien_luoc_selector": {
        "thu_tu_uu_tien_vi": [
            "1. #ID — ổn định nhất trong ASPX, server gán cố định",
            "2. input[name='ctl00$CP1$fieldName'] — thuộc tính name",
            "3. CSS class + ngữ cảnh: .grid-panel td:nth-child(2)",
            "4. text: page.get_by_text('Lưu', exact=True)",
            "5. XPath — chỉ dùng khi không còn cách nào khác",
        ],
        "priority_order_en": [
            "1. #ID — most stable in ASPX, server assigns it",
            "2. input[name='ctl00$CP1$fieldName'] — name attribute",
            "3. CSS class + context: .grid-panel td:nth-child(2)",
            "4. text: page.get_by_text('Save', exact=True)",
            "5. XPath — last resort only",
        ],
        "quy_tac_id_aspx_vi": """
            ASP.NET tạo ID theo mẫu: ctl00_<MasterPage>_<ContentArea>_<TenControl>
            Trong HTML:     id="ctl00_ContentPlaceHolder1_btnSave"
            Trong PostBack: ctl00$ContentPlaceHolder1$btnSave  (dùng $ thay _)
        """,
        "aspx_id_rule_en": """
            ASP.NET generates IDs as: ctl00_<MasterPage>_<ContentArea>_<ControlName>
            In HTML:     id="ctl00_ContentPlaceHolder1_btnSave"
            In PostBack: ctl00$ContentPlaceHolder1$btnSave  (uses $ instead of _)
        """,
    },

    # ── DẤU HIỆU NHẬN BIẾT LOẠI REQUEST / NETWORK FINGERPRINTS ───────────────
    "dau_hieu_request": {
        "full_postback": {
            "vi": "PostBack toàn trang: method=POST, có __VIEWSTATE trong body",
            "en": "Full page PostBack: method=POST, __VIEWSTATE in body",
            "method": "POST",
            "body_contains": ["__VIEWSTATE", "__EVENTTARGET"],
            "response_type": "text/html",
        },
        "updatepanel_ajax": {
            "vi": "UpdatePanel AJAX: header X-MicrosoftAjax:Delta=true, body có __ASYNCPOST=true",
            "en": "UpdatePanel AJAX: header X-MicrosoftAjax:Delta=true, body has __ASYNCPOST=true",
            "method": "POST",
            "request_header": "X-MicrosoftAjax: Delta=true",
            "response_prefix": r"^\d+\|updatePanel\|",
        },
        "tai_nguyen_tinh_static": {
            "vi": "Tài nguyên tĩnh (.js, .css, .png) — bỏ qua trong log",
            "en": "Static assets (.js, .css, .png) — skip in log",
            "extensions": [".js", ".css", ".png", ".gif", ".ico"],
        },
    },
}


# ══════════════════════════════════════════════════════════════════════════════
#  CÁC HÀM TIỆN ÍCH / UTILITY FUNCTIONS
#  ─────────────────────────────────────────────────────────────────────────────
#  🇻🇳 Các hàm nhỏ dùng đi dùng lại nhiều lần trong code
#  🇬🇧 Small helper functions used repeatedly throughout the code
# ══════════════════════════════════════════════════════════════════════════════

def utc_now() -> str:
    """
    🇻🇳 Trả về thời gian hiện tại theo UTC dạng: 20260530T143000Z
         Dùng để đặt tên thư mục log theo thời gian.
    🇬🇧 Returns current UTC time as: 20260530T143000Z
         Used to name log folders by time.
    """
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def utc_iso() -> str:
    """
    🇻🇳 Trả về thời gian ISO đầy đủ: 2026-05-30T14:30:00.123456+00:00
         Dùng trong từng dòng log JSON.
    🇬🇧 Returns full ISO time: 2026-05-30T14:30:00.123456+00:00
         Used in each JSON log line.
    """
    return datetime.now(timezone.utc).isoformat()


def safe_name(s: str) -> str:
    """
    🇻🇳 Chuyển chuỗi thành tên file an toàn (bỏ ký tự đặc biệt).
         VD: "Tìm kiếm / lỗi!" → "Tim_kiem___loi_"
    🇬🇧 Convert string to safe file name (remove special characters).
         E.g.: "Search / error!" → "Search___error_"
    """
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", s).strip("_") or "unknown"


def is_static_asset(url: str) -> bool:
    """
    🇻🇳 Kiểm tra URL có phải là file tĩnh không (.js, .css, .png...).
         File tĩnh không cần log vì không chứa thông tin hữu ích.
    🇬🇧 Check if URL is a static asset (.js, .css, .png...).
         Static assets don't need logging as they contain no useful info.
    """
    return any(url.split("?")[0].endswith(ext)
               for ext in (".js", ".css", ".png", ".gif", ".ico", ".woff", ".woff2", ".svg"))


def parse_updatepanel_response(body: str) -> list[dict]:
    """
    🇻🇳 Phân tích phản hồi UpdatePanel dạng pipe-delimited của ScriptManager.
         Định dạng: <độ_dài>|<loại>|<id>|<nội_dung>|
         VD: "145|updatePanel|ctl00_CP1_Panel1|<div>...</div>|4|..."
    🇬🇧 Parse the ScriptManager pipe-delimited UpdatePanel response.
         Format: <length>|<type>|<id>|<content>|
         E.g.: "145|updatePanel|ctl00_CP1_Panel1|<div>...</div>|4|..."
    """
    segments = []
    i = 0
    text = body
    while i < len(text):
        try:
            pipe1   = text.index("|", i)
            length  = int(text[i:pipe1])
            pipe2   = text.index("|", pipe1 + 1)
            seg_type = text[pipe1 + 1:pipe2]
            pipe3   = text.index("|", pipe2 + 1)
            seg_id  = text[pipe2 + 1:pipe3]
            content = text[pipe3 + 1:pipe3 + 1 + length]
            segments.append({
                "loai_type":    seg_type,
                "id":           seg_id,
                "do_dai_len":   length,
                "xem_truoc_preview": content[:200],
            })
            i = pipe3 + 1 + length + 1  # bỏ qua dấu | cuối / skip trailing pipe
        except (ValueError, IndexError):
            break
    return segments


def extract_aspx_fields(html: str) -> dict[str, str]:
    """
    🇻🇳 Trích xuất các trường ẩn ASP.NET từ HTML thô.
         Tìm: __VIEWSTATE, __VIEWSTATEGENERATOR, __EVENTVALIDATION, __ASYNCPOST
    🇬🇧 Extract ASP.NET hidden fields from raw HTML.
         Looks for: __VIEWSTATE, __VIEWSTATEGENERATOR, __EVENTVALIDATION, __ASYNCPOST
    """
    fields = {}
    for field in ("__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION", "__ASYNCPOST"):
        m = re.search(
            rf'<input[^>]+name="{field}"[^>]+value="([^"]*)"',
            html,
            re.IGNORECASE
        )
        if m:
            val = m.group(1)
            # Rút gọn nếu quá dài / Truncate if too long
            fields[field] = f"{val[:80]}…(tong={len(val)} ky_tu)" if len(val) > 80 else val
    return fields


# ══════════════════════════════════════════════════════════════════════════════
#  LỚP CHÍNH: PORTAL DEEP DEBUGGER
#  MAIN CLASS: PORTAL DEEP DEBUGGER
#  ─────────────────────────────────────────────────────────────────────────────
#  🇻🇳 "Lớp" (Class) là bản thiết kế tạo ra các "đối tượng" (object) có
#     hành vi và dữ liệu riêng. Giống như bản vẽ nhà — từ một bản vẽ
#     bạn có thể xây nhiều ngôi nhà.
#
#  🇬🇧 A "class" is a blueprint to create "objects" with their own behavior
#     and data. Like a house blueprint — from one blueprint you can build
#     many houses.
# ══════════════════════════════════════════════════════════════════════════════

class PortalDeepDebugger:
    """
    🇻🇳  Gắn vào bất kỳ trang Playwright nào và ghi lại MỌI THỨ.

    Cách dùng đơn giản nhất:
        debugger = PortalDeepDebugger(page, run_name="phien_lam_viec")
        debugger.attach()          # bắt đầu lắng nghe sự kiện
        # ... chạy automation ...
        debugger.log_action("click", selector="#btnSearch", status="ok")
        debugger.finalize()        # kết thúc, lưu báo cáo

    🇬🇧  Attach to any Playwright page and record EVERYTHING.

    Simplest usage:
        debugger = PortalDeepDebugger(page, run_name="my_session")
        debugger.attach()          # start listening to events
        # ... run automation ...
        debugger.log_action("click", selector="#btnSearch", status="ok")
        debugger.finalize()        # end, save report
    """

    def __init__(
        self,
        page: Any,
        run_name: str = "debug",
        base_dir: str | Path = "runtime/portal_debug",
        log_request_bodies: bool = True,
        log_response_bodies: bool = True,
        screenshot_on_error: bool = True,
        skip_static: bool = True,
    ) -> None:
        """
        🇻🇳  Khởi tạo debugger.
             page              = đối tượng trang Playwright
             run_name          = tên để đặt cho thư mục log
             base_dir          = thư mục gốc chứa log
             log_request_bodies = ghi nội dung request không
             log_response_bodies = ghi nội dung response không
             screenshot_on_error = chụp ảnh khi có lỗi không
             skip_static        = bỏ qua file .js/.css/.png không

        🇬🇧  Initialize the debugger.
             page              = Playwright page object
             run_name          = name used for log folder
             base_dir          = root directory for logs
             log_request_bodies = log request body content
             log_response_bodies = log response body content
             screenshot_on_error = take screenshot on error
             skip_static        = skip .js/.css/.png files
        """
        self.page                = page
        self.log_request_bodies  = log_request_bodies
        self.log_response_bodies = log_response_bodies
        self.screenshot_on_error = screenshot_on_error
        self.skip_static         = skip_static

        # Tạo thư mục log với timestamp / Create log folder with timestamp
        ts = utc_now()
        self.run_dir = Path(base_dir) / f"{ts}_{safe_name(run_name)}"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / "screenshots").mkdir(exist_ok=True)

        # Mở các file log / Open log files
        # 🇻🇳 Mỗi loại sự kiện được ghi vào file riêng để dễ lọc sau
        # 🇬🇧 Each event type goes to its own file for easy filtering later
        self._actions_file    = open(self.run_dir / "actions.jsonl",    "w", encoding="utf-8")
        self._network_file    = open(self.run_dir / "network.jsonl",    "w", encoding="utf-8")
        self._console_file    = open(self.run_dir / "console.jsonl",    "w", encoding="utf-8")
        self._errors_file     = open(self.run_dir / "errors.jsonl",     "w", encoding="utf-8")
        self._aspxstate_file  = open(self.run_dir / "aspx_state.jsonl", "w", encoding="utf-8")

        # Thống kê session / Session statistics
        self._stats: dict[str, int] = {
            "so_hanh_dong_actions":   0,
            "so_request_requests":    0,
            "so_postback_postbacks":  0,
            "so_updatepanel":         0,
            "loi_console_errors":     0,
            "loi_trang_page_errors":  0,
            "anh_chup_screenshots":   0,
        }
        self._start_ts = time.perf_counter()
        self._pending_requests: dict[str, Any] = {}

        print(f"\n[PortalDeepDebugger] ✓ Bắt đầu phiên / Session started")
        print(f"[PortalDeepDebugger]   Log tại / Logs at: {self.run_dir}\n")

    # ── GẮN / THÁO SỰ KIỆN — ATTACH / DETACH EVENTS ─────────────────────────

    def attach(self) -> "PortalDeepDebugger":
        """
        🇻🇳  Đăng ký tất cả các listener (bộ lắng nghe) lên trang Playwright.
             Sau khi gọi hàm này, mọi sự kiện trên trang đều được ghi lại.
             Trả về chính đối tượng này (để dùng chain: PortalDeepDebugger(page).attach())

        🇬🇧  Register all event listeners on the Playwright page.
             After calling this, every event on the page is recorded.
             Returns self (for chaining: PortalDeepDebugger(page).attach())
        """
        # 🇻🇳 "on" nghĩa là "khi xảy ra sự kiện X, gọi hàm Y"
        # 🇬🇧 "on" means "when event X happens, call function Y"
        self.page.on("request",        self._on_request)
        self.page.on("response",       self._on_response)
        self.page.on("requestfailed",  self._on_request_failed)
        self.page.on("console",        self._on_console)
        self.page.on("pageerror",      self._on_page_error)
        self.page.on("dialog",         self._on_dialog)
        self.page.on("framenavigated", self._on_frame_navigated)
        self.log_action("bat_dau_session_start", note=f"Debugger gắn vào / attached to: {self.page.url}")
        return self

    def detach(self) -> None:
        """
        🇻🇳  Gỡ tất cả listener. Dùng khi muốn ngưng ghi log nhưng chưa kết thúc.
        🇬🇧  Remove all listeners. Use when you want to stop logging but not finish.
        """
        self.page.remove_listener("request",        self._on_request)
        self.page.remove_listener("response",       self._on_response)
        self.page.remove_listener("requestfailed",  self._on_request_failed)
        self.page.remove_listener("console",        self._on_console)
        self.page.remove_listener("pageerror",      self._on_page_error)
        self.page.remove_listener("dialog",         self._on_dialog)
        self.page.remove_listener("framenavigated", self._on_frame_navigated)

    # ── SỰ KIỆN MẠNG / NETWORK EVENT HANDLERS ────────────────────────────────

    def _on_request(self, request: Any) -> None:
        """
        🇻🇳  Được gọi MỖI KHI trình duyệt gửi một request đến server.
             Phân tích xem đây có phải PostBack hay UpdatePanel không.
        🇬🇧  Called EVERY TIME the browser sends a request to the server.
             Analyzes whether this is a PostBack or UpdatePanel request.
        """
        try:
            url = request.url
            # Bỏ qua file tĩnh nếu cài đặt đó bật / Skip static if configured
            if self.skip_static and is_static_asset(url):
                return

            self._stats["so_request_requests"] += 1

            entry: dict[str, Any] = {
                "ts":        utc_iso(),
                "su_kien_event": "request",
                "phuong_thuc_method": request.method,
                "url":       url,
                "headers":   dict(request.headers),
            }

            la_postback      = False  # có phải PostBack không / is this a PostBack
            la_updatepanel   = False  # có phải UpdatePanel không / is this an UpdatePanel
            post_data: str | None = None

            if request.method == "POST":
                try:
                    post_data = request.post_data or ""
                except Exception:
                    post_data = ""

                # Nhận ra PostBack: body chứa __VIEWSTATE
                # Recognize PostBack: body contains __VIEWSTATE
                if "__VIEWSTATE" in post_data:
                    la_postback = True
                    self._stats["so_postback_postbacks"] += 1
                    entry["la_postback_is_postback"] = True

                    # Trích xuất các trường ASPX quan trọng từ body POST
                    # Extract important ASPX fields from POST body
                    cac_truong_aspx: dict[str, str] = {}
                    for truong in ("__EVENTTARGET", "__EVENTARGUMENT", "__ASYNCPOST"):
                        m = re.search(rf"(?:^|&){re.escape(truong)}=([^&]*)", post_data)
                        if m:
                            import urllib.parse
                            cac_truong_aspx[truong] = urllib.parse.unquote_plus(m.group(1))
                    entry["cac_truong_aspx_fields"] = cac_truong_aspx

                    # Nhận ra UpdatePanel: header hoặc __ASYNCPOST=true
                    # Recognize UpdatePanel: header or __ASYNCPOST=true
                    if "__ASYNCPOST=true" in post_data or request.headers.get("x-microsoftajax"):
                        la_updatepanel = True
                        self._stats["so_updatepanel"] += 1
                        entry["la_updatepanel_is_updatepanel"] = True

                if self.log_request_bodies and post_data:
                    entry["noi_dung_post_post_data_preview"] = post_data[:500]

            entry["la_postback_is_postback"]    = la_postback
            entry["la_updatepanel_is_updatepanel"] = la_updatepanel

            # Lưu request đang chờ response / Save pending request
            self._pending_requests[url + str(id(request))] = {
                "entry": entry,
                "bat_dau_start": time.perf_counter(),
            }

        except Exception as exc:
            self._write_error("xu_ly_request_hook", str(exc))

    def _on_response(self, response: Any) -> None:
        """
        🇻🇳  Được gọi khi server gửi phản hồi về. Ghi status code, latency,
             phân tích body nếu là PostBack/UpdatePanel/JSON.
        🇬🇧  Called when the server sends a response back. Records status code,
             latency, analyzes body if PostBack/UpdatePanel/JSON.
        """
        try:
            url = response.url
            if self.skip_static and is_static_asset(url):
                return

            key     = url + str(id(response.request))
            pending = self._pending_requests.pop(key, None)

            # Tính thời gian phản hồi / Calculate response latency
            bat_dau_start = pending["bat_dau_start"] if pending else time.perf_counter()
            latency_ms    = round((time.perf_counter() - bat_dau_start) * 1000, 1)

            entry: dict[str, Any] = {
                "ts":                   utc_iso(),
                "su_kien_event":        "response",
                "url":                  url,
                "ma_trang_thai_status": response.status,
                "thanh_cong_ok":        response.ok,
                "kieu_noi_dung_type":   response.headers.get("content-type", ""),
                "tre_thoi_gian_ms":     latency_ms,
            }

            # Gắn thông tin từ request tương ứng / Attach info from matching request
            if pending:
                entry["phuong_thuc_method"] = pending["entry"].get("phuong_thuc_method")
                entry["la_postback"]        = pending["entry"].get("la_postback_is_postback", False)
                entry["la_updatepanel"]     = pending["entry"].get("la_updatepanel_is_updatepanel", False)
                entry["cac_truong_aspx"]    = pending["entry"].get("cac_truong_aspx_fields", {})

            # Đọc và phân tích body / Read and analyze body
            try:
                ct = entry["kieu_noi_dung_type"]
                if ("text/html" in ct or "text/plain" in ct or "json" in ct) and self.log_response_bodies:
                    body = response.body().decode("utf-8", errors="replace")
                    entry["do_dai_body_len"] = len(body)

                    # Phân tích UpdatePanel segments / Parse UpdatePanel segments
                    if entry.get("la_updatepanel") and body[:1].isdigit():
                        entry["updatepanel_phan_doan_segments"] = parse_updatepanel_response(body)

                    # Trích xuất trạng thái ASPX / Extract ASPX state
                    if "text/html" in ct:
                        trang_thai_aspx = extract_aspx_fields(body)
                        entry["trang_thai_aspx_state"] = trang_thai_aspx
                        if trang_thai_aspx:
                            self._write_jsonl(self._aspxstate_file, {
                                "ts":  utc_iso(),
                                "url": url,
                                **trang_thai_aspx,
                            })

                    # Log JSON response / Log JSON response
                    if "json" in ct:
                        try:
                            entry["du_lieu_json_data"] = json.loads(body)
                        except Exception:
                            entry["xem_truoc_body_preview"] = body[:300]

                    # Log lỗi HTTP / Log HTTP errors
                    if not response.ok:
                        entry["xem_truoc_loi_error_preview"] = body[:500]

            except Exception:
                pass

            # Ghi lỗi HTTP vào file errors / Write HTTP errors to errors file
            if not response.ok:
                self._write_jsonl(self._errors_file, {
                    "ts":          utc_iso(),
                    "loai_type":   "loi_http_http_error",
                    "ma_trang_thai": response.status,
                    "url":         url,
                    "ghi_chu_note": entry.get("xem_truoc_loi_error_preview", ""),
                })

            self._write_jsonl(self._network_file, entry)

        except Exception as exc:
            self._write_error("xu_ly_response_hook", str(exc))

    def _on_request_failed(self, request: Any) -> None:
        """
        🇻🇳  Được gọi khi một request thất bại hoàn toàn (timeout, network error...).
        🇬🇧  Called when a request fails completely (timeout, network error...).
        """
        try:
            entry = {
                "ts":                   utc_iso(),
                "loai_type":            "request_that_bai_failed",
                "phuong_thuc_method":   request.method,
                "url":                  request.url,
                "ly_do_failure":        request.failure,
            }
            self._write_jsonl(self._errors_file, entry)
            self._write_jsonl(self._network_file, {**entry, "su_kien_event": "requestfailed"})
        except Exception as exc:
            self._write_error("xu_ly_requestfailed_hook", str(exc))

    # ── SỰ KIỆN CONSOLE VÀ LỖI / CONSOLE AND ERROR HANDLERS ──────────────────

    def _on_console(self, msg: Any) -> None:
        """
        🇻🇳  Được gọi với MỌI thông báo console từ trang.
             console.log(), console.warn(), console.error() trong JavaScript.
             Lỗi console (error) → chụp ảnh màn hình tự động.
        🇬🇧  Called for EVERY console message from the page.
             console.log(), console.warn(), console.error() in JavaScript.
             Console errors → auto screenshot.
        """
        try:
            cap_do_level = msg.type  # "log", "warn", "error", "info", "debug"
            entry = {
                "ts":              utc_iso(),
                "cap_do_level":    cap_do_level,
                "noi_dung_text":   msg.text,
            }
            self._write_jsonl(self._console_file, entry)

            if cap_do_level == "error":
                self._stats["loi_console_errors"] += 1
                self._write_jsonl(self._errors_file, {
                    "loai_type": "loi_console_error",
                    **entry,
                })
                print(f"[PortalDeepDebugger][CONSOLE LỖI/ERROR] {msg.text}")
                if self.screenshot_on_error:
                    self._take_screenshot(f"console_error_{self._stats['loi_console_errors']}")
        except Exception as exc:
            self._write_error("xu_ly_console_hook", str(exc))

    def _on_page_error(self, error: Any) -> None:
        """
        🇻🇳  Được gọi khi có lỗi JavaScript không bắt được (uncaught exception).
             Đây thường là lỗi nghiêm trọng làm hỏng chức năng trang.
        🇬🇧  Called when there's an uncaught JavaScript exception.
             These are usually serious errors that break page functionality.
        """
        try:
            self._stats["loi_trang_page_errors"] += 1
            entry = {
                "ts":          utc_iso(),
                "loai_type":   "loi_trang_page_error",
                "chi_tiet_error": str(error),
            }
            self._write_jsonl(self._errors_file, entry)
            print(f"[PortalDeepDebugger][LỖI TRANG/PAGE ERROR] {error}")
            if self.screenshot_on_error:
                self._take_screenshot(f"page_error_{self._stats['loi_trang_page_errors']}")
        except Exception as exc:
            self._write_error("xu_ly_pageerror_hook", str(exc))

    def _on_dialog(self, dialog: Any) -> None:
        """
        🇻🇳  Được gọi khi trang mở popup alert/confirm/prompt.
             Tự động đóng để bot không bị treo.
        🇬🇧  Called when the page opens an alert/confirm/prompt popup.
             Auto-dismisses to prevent the bot from hanging.
        """
        try:
            entry = {
                "ts":             utc_iso(),
                "loai_type":      "hop_thoai_dialog",
                "kieu_kind":      dialog.type,
                "thong_bao_message": dialog.message,
            }
            self._write_jsonl(self._errors_file, entry)
            self.log_action("phat_hien_dialog_detected",
                            note=f"{dialog.type}: {dialog.message}")
            print(f"[PortalDeepDebugger][DIALOG] {dialog.type}: {dialog.message}")

            # Tự đóng dialog để không bị treo / Auto-dismiss to prevent hang
            try:
                dialog.dismiss()
            except Exception:
                try:
                    dialog.accept()
                except Exception:
                    pass
        except Exception as exc:
            self._write_error("xu_ly_dialog_hook", str(exc))

    def _on_frame_navigated(self, frame: Any) -> None:
        """
        🇻🇳  Được gọi khi frame chính điều hướng sang URL mới.
        🇬🇧  Called when the main frame navigates to a new URL.
        """
        try:
            if frame == self.page.main_frame:
                self.log_action("dieu_huong_navigation", note=f"→ {frame.url}")
        except Exception:
            pass

    # ── GHI HÀNH ĐỘNG THỦ CÔNG / PUBLIC ACTION LOGGER ────────────────────────

    def log_action(
        self,
        hanh_dong_action: str,
        *,
        selector: str | None = None,
        value: str | None = None,
        status: str = "ok",
        note: str = "",
        latency_ms: float | None = None,
        extra: dict | None = None,
    ) -> None:
        """
        🇻🇳  Gọi hàm này từ code automation để ghi lại hành động bạn đang làm.

             Tham số:
               hanh_dong_action = loại hành động ("click", "fill", "navigate", "error"...)
               selector         = CSS selector của phần tử (nếu có)
               value            = giá trị điền vào (nếu có)
               status           = "ok" hoặc "failed"
               note             = ghi chú thêm bằng ngôn ngữ tự nhiên
               latency_ms       = thời gian thực hiện (ms)

             Ví dụ cách gọi:
               debugger.log_action("click",    selector="#btnSearch",  status="ok")
               debugger.log_action("fill",     selector="#txtMSN",     value="0123456789")
               debugger.log_action("navigate", note="chuyển sang trang chi tiết")
               debugger.log_action("error",    note="không tìm thấy nút Lưu", status="failed")

        🇬🇧  Call this from automation code to record what you are doing.

             Parameters:
               hanh_dong_action = action type ("click", "fill", "navigate", "error"...)
               selector         = CSS selector of the element (if any)
               value            = value being entered (if any)
               status           = "ok" or "failed"
               note             = additional plain-language note
               latency_ms       = how long the action took (ms)
        """
        self._stats["so_hanh_dong_actions"] += 1
        entry: dict[str, Any] = {
            "ts":          utc_iso(),
            "thu_tu_seq":  self._stats["so_hanh_dong_actions"],
            "hanh_dong_action": hanh_dong_action,
            "trang_thai_status": status,
        }
        if selector:   entry["selector"]   = selector
        if value:      entry["gia_tri_value"] = value
        if note:       entry["ghi_chu_note"] = note
        if latency_ms: entry["thoi_gian_ms_latency"] = latency_ms
        if extra:      entry.update(extra)

        self._write_jsonl(self._actions_file, entry)

        # In ra console để theo dõi trực tiếp / Print to console for live monitoring
        bieu_tuong = "✓" if status == "ok" else "✗" if status == "failed" else "→"
        phan_tu_parts = [f"[{bieu_tuong}] {hanh_dong_action}"]
        if selector: phan_tu_parts.append(f"sel={selector}")
        if value:    phan_tu_parts.append(f"val={value!r}")
        if note:     phan_tu_parts.append(note)
        print(f"[PortalDeepDebugger] " + " | ".join(phan_tu_parts))

        # Chụp ảnh nếu có lỗi / Screenshot on failure
        if status == "failed" and self.screenshot_on_error:
            self._take_screenshot(
                f"hanh_dong_loi_{self._stats['so_hanh_dong_actions']}_{safe_name(hanh_dong_action)}"
            )

    def chup_anh_take_screenshot(self, nhan_label: str = "") -> Path:
        """
        🇻🇳  Chụp ảnh màn hình thủ công từ code automation.
             Ảnh được lưu vào thư mục screenshots/ trong run dir.
        🇬🇧  Manually take a screenshot from your automation code.
             Image saved to screenshots/ folder inside the run dir.
        """
        return self._take_screenshot(nhan_label or f"thu_cong_manual_{self._stats['anh_chup_screenshots'] + 1}")

    def chup_trang_thai_aspx_snapshot(self) -> dict[str, str]:
        """
        🇻🇳  Đọc ViewState/EventValidation hiện tại từ trang và ghi log.
             Gọi hàm này trước khi submit form để xác nhận đã lấy state mới nhất.
        🇬🇧  Read current ViewState/EventValidation from page and log it.
             Call before submitting a form to confirm you have the freshest state.
        """
        try:
            html    = self.page.content()
            trang_thai = extract_aspx_fields(html)
            self._write_jsonl(self._aspxstate_file, {
                "ts":          utc_iso(),
                "url":         self.page.url,
                "kich_hoat_trigger": "thu_cong_manual_snapshot",
                **trang_thai,
            })
            return trang_thai
        except Exception as exc:
            self._write_error("chup_trang_thai_snapshot", str(exc))
            return {}

    def lay_loi_console_get_console_errors(self) -> list[str]:
        """
        🇻🇳  Trả về danh sách tất cả lỗi console đã ghi được.
        🇬🇧  Return list of all console errors recorded so far.
        """
        errors = []
        try:
            self._console_file.flush()
            with open(self.run_dir / "console.jsonl", encoding="utf-8") as f:
                for line in f:
                    obj = json.loads(line)
                    if obj.get("cap_do_level") == "error":
                        errors.append(obj.get("noi_dung_text", ""))
        except Exception:
            pass
        return errors

    def lay_log_postback_get_postback_log(self) -> list[dict]:
        """
        🇻🇳  Trả về danh sách tất cả PostBack/UpdatePanel đã ghi được.
        🇬🇧  Return list of all PostBack/UpdatePanel entries recorded.
        """
        postbacks = []
        try:
            self._network_file.flush()
            with open(self.run_dir / "network.jsonl", encoding="utf-8") as f:
                for line in f:
                    obj = json.loads(line)
                    if obj.get("la_postback") or obj.get("la_updatepanel"):
                        postbacks.append(obj)
        except Exception:
            pass
        return postbacks

    # ── KẾT THÚC PHIÊN / FINALIZE SESSION ────────────────────────────────────

    def finalize(self) -> dict[str, Any]:
        """
        🇻🇳  Đóng tất cả file log, viết báo cáo tổng kết, trả về dict báo cáo.
             Luôn gọi hàm này khi kết thúc automation để file log đóng đúng cách.
        🇬🇧  Close all log files, write summary report, return report dict.
             Always call this at the end of automation to properly close log files.
        """
        thoi_gian_elapsed = round(time.perf_counter() - self._start_ts, 2)

        tom_tat_summary = {
            "thu_muc_run_dir":      str(self.run_dir),
            "thoi_gian_elapsed_s":  thoi_gian_elapsed,
            "thong_ke_stats":       self._stats,
            "url_cuoi_final_url":   self._safe_page_url(),
            "cac_file_log_files": {
                "hanh_dong_actions":    str(self.run_dir / "actions.jsonl"),
                "mang_network":         str(self.run_dir / "network.jsonl"),
                "console":              str(self.run_dir / "console.jsonl"),
                "loi_errors":           str(self.run_dir / "errors.jsonl"),
                "trang_thai_aspx":      str(self.run_dir / "aspx_state.jsonl"),
                "anh_chup_screenshots": str(self.run_dir / "screenshots"),
            },
        }

        # Viết file summary.json / Write summary.json
        with open(self.run_dir / "summary.json", "w", encoding="utf-8") as f:
            json.dump(tom_tat_summary, f, ensure_ascii=False, indent=2)

        # Đóng tất cả file / Close all files
        for fh in (self._actions_file, self._network_file, self._console_file,
                   self._errors_file, self._aspxstate_file):
            try:
                fh.flush()
                fh.close()
            except Exception:
                pass

        # In báo cáo cuối / Print final report
        print("\n" + "═" * 65)
        print(f"  [PortalDeepDebugger] PHIÊN KẾT THÚC / SESSION COMPLETE")
        print(f"  Thu mục log / Log folder : {self.run_dir}")
        print(f"  Thời gian / Elapsed      : {thoi_gian_elapsed}s")
        print(f"  Hành động / Actions      : {self._stats['so_hanh_dong_actions']}")
        print(f"  Request mạng / Network   : {self._stats['so_request_requests']}"
              f"  (postback={self._stats['so_postback_postbacks']},"
              f" updatepanel={self._stats['so_updatepanel']})")
        print(f"  Lỗi JS / JS errors       : {self._stats['loi_console_errors']}"
              f"  page_errors={self._stats['loi_trang_page_errors']}")
        print(f"  Ảnh chụp / Screenshots   : {self._stats['anh_chup_screenshots']}")
        print("═" * 65 + "\n")

        return {"tom_tat_summary": tom_tat_summary}

    # ── NỘI BỘ / INTERNAL HELPERS ────────────────────────────────────────────

    def _write_jsonl(self, fh: Any, obj: dict) -> None:
        """🇻🇳 Ghi một dòng JSON vào file. 🇬🇧 Write one JSON line to file."""
        try:
            fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
            fh.flush()
        except Exception:
            pass

    def _write_error(self, nguon_source: str, msg: str) -> None:
        """🇻🇳 Ghi lỗi nội bộ của debugger. 🇬🇧 Write internal debugger error."""
        try:
            self._write_jsonl(self._errors_file, {
                "ts":           utc_iso(),
                "loai_type":    "loi_noi_bo_debugger_internal_error",
                "nguon_source": nguon_source,
                "loi_error":    msg,
            })
        except Exception:
            pass

    def _take_screenshot(self, nhan_label: str) -> Path:
        """
        🇻🇳 Chụp ảnh màn hình và lưu vào thư mục screenshots/.
        🇬🇧 Take a screenshot and save to the screenshots/ folder.
        """
        self._stats["anh_chup_screenshots"] += 1
        duong_dan_path = (
            self.run_dir / "screenshots"
            / f"{utc_now()}_{safe_name(nhan_label)}.png"
        )
        try:
            self.page.screenshot(path=str(duong_dan_path), full_page=True)
            self.log_action("chup_anh_screenshot", note=str(duong_dan_path))
        except Exception as exc:
            print(f"[PortalDeepDebugger][CẢNH BÁO/WARN] Chụp ảnh thất bại / Screenshot failed: {exc}")
        return duong_dan_path

    def _safe_page_url(self) -> str:
        """🇻🇳 Lấy URL hiện tại an toàn. 🇬🇧 Safely get current page URL."""
        try:
            return self.page.url
        except Exception:
            return "unknown"


# ══════════════════════════════════════════════════════════════════════════════
#  LỚP HỖ TRỢ SỬA LỖI ASPX / ASPX FIX HELPER CLASS
#  ─────────────────────────────────────────────────────────────────────────────
#  🇻🇳 Tập hợp các phương pháp sửa lỗi phổ biến khi làm việc với ASPX.
#     Import lớp này vào bất kỳ worker nào khi gặp vấn đề.
#
#  🇬🇧 Collection of common fix methods when working with ASPX.
#     Import this class into any worker when you hit problems.
# ══════════════════════════════════════════════════════════════════════════════

class AspxFixHelper:
    """
    🇻🇳  Các phương pháp sửa lỗi ASPX phổ biến.

    Cách dùng:
        from portal_deep_debug import AspxFixHelper
        fix = AspxFixHelper(page, debugger=debugger)

        if fix.da_het_session_is_session_expired():
            fix.tai_lai_trang_reload()

        fix.cho_sau_postback_wait()        # luôn gọi sau PostBack
        vs = fix.lay_viewstate()           # lấy ViewState hiện tại
        fix.tiem_overlay_debug()           # hiện HUD debug trên trang

    🇬🇧  Common ASPX automation fix methods.

    Usage:
        from portal_deep_debug import AspxFixHelper
        fix = AspxFixHelper(page, debugger=debugger)

        if fix.da_het_session_is_session_expired():
            fix.tai_lai_trang_reload()

        fix.cho_sau_postback_wait()        # always call after PostBack
        vs = fix.lay_viewstate()           # get current ViewState
        fix.tiem_overlay_debug()           # show debug HUD on page
    """

    def __init__(self, page: Any, debugger: PortalDeepDebugger | None = None) -> None:
        """
        🇻🇳 page     = trang Playwright đang làm việc
            debugger = PortalDeepDebugger (tùy chọn, để ghi log)
        🇬🇧 page     = current Playwright page
            debugger = PortalDeepDebugger (optional, for logging)
        """
        self.page = page
        self.dbg  = debugger

    def da_het_session_is_session_expired(self) -> bool:
        """
        🇻🇳  Kiểm tra xem session đã hết chưa (trang đã về trang đăng nhập).
             Trả về True nếu đang ở trang login.
        🇬🇧  Check if the session has expired (redirected to login page).
             Returns True if currently on the login page.
        """
        try:
            url   = self.page.url.lower()
            title = (self.page.title() or "").lower()
            return "/account/login" in url or "đăng nhập" in title or "login" in title
        except Exception:
            return False

    def cho_sau_postback_wait(self, timeout_ms: int = 15000) -> None:
        """
        🇻🇳  Chờ mạng ổn định sau PostBack hoặc UpdatePanel.
             QUAN TRỌNG: Luôn gọi sau khi bấm nút/chọn dropdown ASPX.
             Không chờ đủ → selector sẽ thất bại vì DOM chưa được cập nhật.
        🇬🇧  Wait for network to settle after a PostBack or UpdatePanel.
             IMPORTANT: Always call after clicking buttons/selecting dropdowns in ASPX.
             Not waiting enough → selectors will fail because DOM isn't updated yet.
        """
        try:
            self.page.wait_for_load_state("networkidle", timeout=timeout_ms)
        except Exception:
            try:
                self.page.wait_for_timeout(2000)  # chờ 2 giây backup / 2-second backup wait
            except Exception:
                pass
        if self.dbg:
            self.dbg.log_action("cho_sau_postback_wait", note="networkidle settled")

    def tai_lai_trang_reload(self) -> None:
        """
        🇻🇳  Tải lại toàn bộ trang. Dùng khi UpdatePanel bị treo hoặc trang bị lỗi.
        🇬🇧  Force a full page reload. Use when UpdatePanel is stuck or page is broken.
        """
        try:
            self.page.reload(wait_until="networkidle", timeout=20000)
            if self.dbg:
                self.dbg.log_action("tai_lai_trang_reload", note="buộc tải lại / forced reload")
        except Exception as exc:
            if self.dbg:
                self.dbg.log_action("tai_lai_trang_reload", status="failed", note=str(exc))

    def lay_viewstate(self) -> str:
        """
        🇻🇳  Lấy giá trị __VIEWSTATE hiện tại từ trang.
             Dùng để xác minh ViewState đã được tải mới trước khi submit.
        🇬🇧  Get the current __VIEWSTATE value from the page.
             Use to verify ViewState is fresh before submitting.
        """
        try:
            return self.page.evaluate(
                "() => (document.querySelector('[name=\"__VIEWSTATE\"]') || {}).value || ''"
            ) or ""
        except Exception:
            return ""

    def lay_event_validation(self) -> str:
        """
        🇻🇳  Lấy giá trị __EVENTVALIDATION hiện tại từ trang.
        🇬🇧  Get the current __EVENTVALIDATION value from the page.
        """
        try:
            return self.page.evaluate(
                "() => (document.querySelector('[name=\"__EVENTVALIDATION\"]') || {}).value || ''"
            ) or ""
        except Exception:
            return ""

    def click_an_toan_safe_click(self, selector: str, timeout_ms: int = 10000) -> bool:
        """
        🇻🇳  Bấm vào phần tử an toàn. Trả về True nếu thành công, False nếu thất bại.
             Tự động ghi log kết quả vào debugger.
        🇬🇧  Click an element safely. Returns True on success, False on failure.
             Automatically logs result to debugger.
        """
        bat_dau = time.perf_counter()
        try:
            self.page.click(selector, timeout=timeout_ms)
            ms = round((time.perf_counter() - bat_dau) * 1000, 1)
            if self.dbg:
                self.dbg.log_action("click", selector=selector, status="ok", latency_ms=ms)
            return True
        except Exception as exc:
            if self.dbg:
                self.dbg.log_action("click", selector=selector, status="failed", note=str(exc))
            return False

    def dien_an_toan_safe_fill(self, selector: str, value: str, timeout_ms: int = 5000) -> bool:
        """
        🇻🇳  Điền giá trị vào ô text an toàn. Xác minh giá trị sau khi điền.
             Trả về True nếu điền đúng, False nếu thất bại.
        🇬🇧  Fill a text input safely. Verifies the value after filling.
             Returns True if filled correctly, False if failed.
        """
        try:
            self.page.wait_for_selector(selector, timeout=timeout_ms)
            self.page.fill(selector, value)

            # Xác minh / Verify
            thuc_te = self.page.input_value(selector)
            if thuc_te != value:
                if self.dbg:
                    self.dbg.log_action("fill", selector=selector, value=value,
                                        status="failed",
                                        note=f"Không khớp / Mismatch: got {thuc_te!r}")
                return False
            if self.dbg:
                self.dbg.log_action("fill", selector=selector, value=value, status="ok")
            return True
        except Exception as exc:
            if self.dbg:
                self.dbg.log_action("fill", selector=selector, value=value,
                                    status="failed", note=str(exc))
            return False

    def kich_hoat_postback_trigger(self, event_target: str, event_argument: str = "") -> None:
        """
        🇻🇳  Kích hoạt __doPostBack thủ công qua JavaScript.
             Dùng khi nút bấm không có selector rõ ràng nhưng biết UniqueID.
             event_target   = UniqueID của control (dùng $ thay _)
             event_argument = tham số (thường để trống hoặc 'Page$Next')
        🇬🇧  Manually trigger __doPostBack via JavaScript.
             Use when a button has no clear selector but you know its UniqueID.
             event_target   = control UniqueID (use $ instead of _)
             event_argument = argument (usually empty or 'Page$Next')
        """
        try:
            self.page.evaluate(
                f"() => __doPostBack('{event_target}', '{event_argument}')"
            )
            if self.dbg:
                self.dbg.log_action("kich_hoat_postback_trigger",
                                    note=f"{event_target} / {event_argument}")
            self.cho_sau_postback_wait()
        except Exception as exc:
            if self.dbg:
                self.dbg.log_action("kich_hoat_postback_trigger",
                                    status="failed", note=str(exc))

    def dong_hop_thoai_dismiss_dialog(self) -> None:
        """
        🇻🇳  Ghi đè alert/confirm/prompt bằng JavaScript để ngăn hiện hộp thoại.
             Gọi ngay đầu phiên làm việc.
        🇬🇧  Override alert/confirm/prompt with JavaScript to prevent dialog popups.
             Call at the start of each session.
        """
        try:
            self.page.evaluate("""() => {
                window.alert   = (msg) => console.warn('[DIALOG-ALERT] ' + msg);
                window.confirm = (msg) => { console.warn('[DIALOG-CONFIRM] ' + msg); return true; };
                window.prompt  = (msg) => { console.warn('[DIALOG-PROMPT] ' + msg);  return ''; };
            }""")
        except Exception:
            pass

    def tiem_overlay_debug_inject(self) -> None:
        """
        🇻🇳  Nhúng một HUD (màn hình thông tin) trực tiếp lên trang web.
             HUD hiển thị: mỗi PostBack đang chạy, lỗi UpdatePanel.
             Rất hữu ích để nhìn tận mắt điều gì đang xảy ra trong browser.

             HUD màu xanh lá = bình thường
             HUD màu đỏ     = UpdatePanel gặp lỗi

        🇬🇧  Inject a HUD (heads-up display) directly onto the web page.
             HUD shows: each running PostBack, UpdatePanel errors.
             Very useful to visually see what's happening in the browser.

             HUD green = normal
             HUD red   = UpdatePanel has error
        """
        try:
            self.page.evaluate("""() => {
                if (document.getElementById('__pdd_hud')) return;

                // Tạo HUD / Create HUD
                const hud = document.createElement('div');
                hud.id = '__pdd_hud';
                hud.style.cssText = [
                    'position:fixed', 'top:0', 'right:0', 'z-index:2147483647',
                    'background:rgba(0,20,0,0.88)', 'color:#00ff88',
                    'font:12px/1.5 monospace', 'padding:8px 12px',
                    'max-width:360px', 'word-break:break-all',
                    'border-left:3px solid #00ff88', 'border-bottom:3px solid #00ff88',
                    'box-shadow:0 2px 12px #000'
                ].join(';');

                function cap_nhat_hud(msg, is_error) {
                    hud.style.background = is_error
                        ? 'rgba(140,0,0,0.92)' : 'rgba(0,20,0,0.88)';
                    hud.style.borderColor = is_error ? '#ff4444' : '#00ff88';
                    hud.style.color       = is_error ? '#ffaaaa' : '#00ff88';
                    hud.innerHTML = '<b>🔍 PortalDeepDebug HUD</b><br>' + msg
                        + '<br><small>' + new Date().toLocaleTimeString() + '</small>';
                }

                cap_nhat_hud('Đang theo dõi... / Monitoring...', false);
                document.body.appendChild(hud);

                // Hook __doPostBack
                const orig_postback = window.__doPostBack;
                if (orig_postback) {
                    window.__doPostBack = function(target, arg) {
                        cap_nhat_hud(
                            'PostBack:<br>' + target + '<br>Arg: ' + (arg || '(none)'),
                            false
                        );
                        return orig_postback(target, arg);
                    };
                }

                // Hook UpdatePanel errors (ScriptManager)
                if (window.Sys && window.Sys.WebForms && window.Sys.WebForms.PageRequestManager) {
                    try {
                        var prm = Sys.WebForms.PageRequestManager.getInstance();
                        prm.add_initializeRequest(function(s, e) {
                            cap_nhat_hud('UpdatePanel → đang gửi... / Sending...', false);
                        });
                        prm.add_endRequest(function(s, e) {
                            if (e.get_error()) {
                                cap_nhat_hud(
                                    'UpdatePanel LỖI/ERROR:<br>' + e.get_error().message,
                                    true
                                );
                                e.set_errorHandled(true);
                            } else {
                                cap_nhat_hud('UpdatePanel OK ✓', false);
                            }
                        });
                    } catch(err) {
                        cap_nhat_hud('Sys hook thất bại: ' + err.message, true);
                    }
                }
            }""")
            if self.dbg:
                self.dbg.log_action("tiem_overlay_debug_inject",
                                    note="HUD đã nhúng / HUD injected into page DOM")
        except Exception as exc:
            if self.dbg:
                self.dbg.log_action("tiem_overlay_debug_inject",
                                    status="failed", note=str(exc))


# ══════════════════════════════════════════════════════════════════════════════
#  CHẾ ĐỘ ĐỘC LẬP — KẾT NỐI QUA CDP
#  STANDALONE MODE — CONNECT VIA CDP
#  ─────────────────────────────────────────────────────────────────────────────
#  🇻🇳 Chạy độc lập: kết nối vào Chromium đang chạy qua port 9222
#     và theo dõi mọi thứ xảy ra trong browser đó.
#
#  🇬🇧 Run standalone: connect to a running Chromium via port 9222
#     and monitor everything happening in that browser.
# ══════════════════════════════════════════════════════════════════════════════

def chay_doc_lap_run_standalone(
    cdp_url: str = "http://localhost:9222",
    run_name: str = "standalone",
) -> None:
    """
    🇻🇳  Kết nối vào Chromium đang chạy qua CDP và gắn debugger.

         Yêu cầu: Chromium phải được mở với flag --remote-debugging-port=9222.
         Dùng START_PROJECT.bat → menu D để mở Chromium đúng cách.

         Sau khi kết nối: thực hiện hành động trên browser, mọi thứ được ghi lại.
         Nhấn Ctrl+C để dừng và xem báo cáo.

    🇬🇧  Connect to a running Chromium via CDP and attach the debugger.

         Requirement: Chromium must be launched with --remote-debugging-port=9222.
         Use START_PROJECT.bat → menu D to open Chromium correctly.

         After connecting: perform actions in the browser, everything is recorded.
         Press Ctrl+C to stop and see the report.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[LỖI/ERROR] Playwright chưa cài. Chạy: venv\\Scripts\\python.exe -m pip install playwright")
        sys.exit(1)

    print(f"\n[PortalDeepDebugger] Đang kết nối / Connecting to CDP: {cdp_url}")
    print(f"[PortalDeepDebugger] Hãy chắc Chromium đang chạy với --remote-debugging-port=9222")
    print(f"[PortalDeepDebugger] Make sure Chromium is running with --remote-debugging-port=9222\n")

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(cdp_url)
        except Exception as exc:
            print(f"\n[LỖI/ERROR] Không thể kết nối vào {cdp_url}: {exc}")
            print("  → Chạy START_PROJECT.bat → menu D để mở Chromium")
            print("  → Or run START_PROJECT.bat → menu D to open Chromium")
            sys.exit(1)

        # Lấy trang đầu tiên / Get first available page
        contexts = browser.contexts
        if not contexts:
            print("[LỖI/ERROR] Không có browser context nào / No browser contexts found.")
            sys.exit(1)

        context = contexts[0]
        pages   = context.pages
        page    = pages[0] if pages else context.new_page()

        print(f"[PortalDeepDebugger] ✓ Kết nối được tab / Connected to tab: {page.url}")
        print(f"[PortalDeepDebugger]   Tiêu đề / Title: {page.title()}\n")

        # Gắn debugger và fix helper
        debugger = PortalDeepDebugger(page, run_name=run_name)
        debugger.attach()

        fix = AspxFixHelper(page, debugger)
        fix.dong_hop_thoai_dismiss_dialog()   # ngăn popup / prevent popups
        fix.tiem_overlay_debug_inject()        # hiện HUD / show HUD

        # Chụp trạng thái ASPX hiện tại / Snapshot current ASPX state
        trang_thai = debugger.chup_trang_thai_aspx_snapshot()
        if trang_thai:
            print("[Trạng thái ASPX / ASPX State Snapshot]")
            for k, v in trang_thai.items():
                print(f"  {k}: {v}")
            print()

        print("═" * 65)
        print("  Debugger đang CHẠY / Debugger is LIVE")
        print("  Thực hiện thao tác trên browser, mọi thứ được ghi lại.")
        print("  Perform actions in the browser — everything is being logged.")
        print("  Nhấn Ctrl+C để dừng và xem báo cáo.")
        print("  Press Ctrl+C to stop and see the final report.")
        print("═" * 65 + "\n")

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass

        bao_cao = debugger.finalize()
        print(f"[PortalDeepDebugger] Log đã lưu tại / Logs saved at: {bao_cao['tom_tat_summary']['thu_muc_run_dir']}")


# ══════════════════════════════════════════════════════════════════════════════
#  IN KIẾN TRÚC / PRINT ARCHITECTURE REFERENCE
# ══════════════════════════════════════════════════════════════════════════════

def in_kien_truc_print_architecture(output_file: str | None = None) -> None:
    """
    🇻🇳  In toàn bộ tài liệu kiến trúc ASPX ra màn hình hoặc file.
    🇬🇧  Print the full ASPX architecture reference to screen or file.
    """
    lines: list[str] = []
    lines.append("=" * 70)
    lines.append("  TÀI LIỆU KIẾN TRÚC PORTAL ASPX / PORTAL ASPX ARCHITECTURE")
    lines.append("  Tạo lúc / Generated: " + utc_iso())
    lines.append("=" * 70)

    def _in(obj: Any, indent: int = 0) -> None:
        pad = "  " * indent
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, (dict, list)):
                    lines.append(f"\n{pad}▸ [{k}]")
                    _in(v, indent + 1)
                else:
                    lines.append(f"{pad}  {k}: {v}")
        elif isinstance(obj, list):
            for item in obj:
                if isinstance(item, str):
                    lines.append(f"{pad}  • {item}")
                else:
                    _in(item, indent)

    lines.append("\n── HƯỚNG DẪN HỌC / BEGINNER GUIDE ──")
    _in(BEGINNER_GUIDE)
    lines.append("\n── KIẾN TRÚC KỸ THUẬT / TECHNICAL ARCHITECTURE ──")
    _in(ASPX_ARCHITECTURE)

    noi_dung_text = "\n".join(lines)

    if output_file:
        Path(output_file).write_text(noi_dung_text, encoding="utf-8")
        print(f"[Kiến trúc / Architecture] Đã xuất ra / Written to: {output_file}")
    else:
        print(noi_dung_text)


# ══════════════════════════════════════════════════════════════════════════════
#  ĐIỂM VÀO CHÍNH / MAIN ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Portal Deep Debug — Ghi lại mọi thứ trên browser ASPX / "
            "Record everything on the ASPX portal browser"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--cdp-url", default="http://localhost:9222",
        help="URL CDP của Chromium (mặc định: http://localhost:9222) / "
             "CDP URL of running Chromium (default: http://localhost:9222)",
    )
    parser.add_argument(
        "--run-name", default="debug",
        help="Tên phiên làm việc (dùng đặt tên thư mục log) / Session name (used for log folder)",
    )
    parser.add_argument(
        "--print-arch", action="store_true",
        help="In tài liệu kiến trúc ASPX ra màn hình / Print ASPX architecture to screen",
    )
    parser.add_argument(
        "--arch-file", default=None,
        help="Xuất tài liệu kiến trúc ra file / Export architecture to file",
    )
    parser.add_argument(
        "--huong-dan", "--guide", action="store_true",
        help="In hướng dẫn học cho người mới / Print beginner learning guide",
    )
    args = parser.parse_args()

    if args.huong_dan:
        print("\n" + "=" * 70)
        print("  HƯỚNG DẪN HỌC CHO NGƯỜI MỚI / BEGINNER LEARNING GUIDE")
        print("=" * 70)
        for bai, noi_dung in BEGINNER_GUIDE.items():
            print(f"\n▸ {bai.upper()}")
            print(f"  🇻🇳 {noi_dung.get('vi', '').strip()}")
            print(f"  🇬🇧 {noi_dung.get('en', '').strip()}")
        sys.exit(0)

    if args.print_arch or args.arch_file:
        in_kien_truc_print_architecture(args.arch_file)
        sys.exit(0)

    chay_doc_lap_run_standalone(cdp_url=args.cdp_url, run_name=args.run_name)
