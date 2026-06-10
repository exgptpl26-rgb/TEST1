# Project Architecture Mindmap (Sơ đồ kiến trúc dự án)

Updated: 2026-05-22

## 1) Mindmap tổng quan (Overview mindmap)

```mermaid
mindmap
  root(("Business Violation System (Hệ thống quản lý vi phạm doanh nghiệp)"))
    "Foundation (Nền tảng)"
      "Python engine (Bộ máy Python)"
      "SQLite-first database (CSDL ưu tiên SQLite)"
      "ASPX Portal automation (Tự động hóa cổng ASPX)"
    "P1 Data Collection (P1 Thu thập dữ liệu)"
      "Portal lookup by MSDN (Tra cứu cổng theo mã số DN)"
      "Profile and table scraping (Thu thập hồ sơ và bảng)"
      "Write raw + normalized to SQLite (Ghi thô + chuẩn hóa vào SQLite)"
    "P2 Online Operations (P2 Nghiệp vụ online)"
      "Queue-first model (Mô hình hàng chờ trước)"
      "ADD WR/VIO/REVO (Thêm cảnh báo/vi phạm/thu hồi)"
      "DEL WR/VIO/REVO (Xóa cảnh báo/vi phạm/thu hồi)"
      "Review gate before submit (Cổng rà soát trước khi trình)"
      "Controlled live verify (Xác thực trình thật có kiểm soát)"
    "P3 Export (P3 Xuất dữ liệu)"
      "Excel/CSV/Office formats (Định dạng Excel/CSV/Office)"
      "Filter-preserve-format (Lọc nhưng giữ nguyên định dạng)"
      "Bilingual headers (Tiêu đề song ngữ)"
    "Operations Control (Điều hành vận hành)"
      "Tracelog + checkpoint (Nhật ký vết + điểm kiểm)"
      "Fallback + retry (Phương án dự phòng + thử lại)"
      "Weekly/Monthly/Quarterly backup (Sao lưu tuần/tháng/quý)"
      "BOT Collector + Monitor (BOT thu thập + giám sát)"
    "Automation additions (Bổ sung tự động hóa)"
      "Phase intake flow Step1-5 (Luồng intake 5 bước)"
      "Bridge Step3 -> P2 queue -> review (Cầu nối Step3 -> P2 hàng chờ -> rà soát)"
```

## 2) Quy trình vận hành (Operational flow)

```mermaid
flowchart TD
    A["Input sources (Nguồn đầu vào): Excel/CSV/MD/API/Portal list"] --> B["Step 1 Intake (Bước 1 Tiếp nhận): phase_intake_flow.py"]
    B --> C["Step 2 Auto scrape + route (Bước 2 Tự scrape + phân luồng)"]
    C --> C1["ADD_PREP (Chuẩn bị luồng thêm)"]
    C --> C2["DEL_PREP (Chuẩn bị luồng xóa)"]
    C --> C3["INFO_ONLY (Chỉ lấy thông tin)"]
    C --> C4["MIXED_REVIEW (Luồng hỗn hợp cần phân loại)"]
    C4 --> C5["User selects action code (Người dùng chọn mã nghiệp vụ)"]

    C1 --> D["Step 3 P2 Draft (Bước 3 Tạo nháp P2): step3_draft_prepare_p2.csv"]
    C2 --> D
    C5 --> D

    D --> E["Step3->P2 Bridge (Cầu nối Step3->P2): phase_step3_to_p2_bridge.py"]
    E --> F["P2 Queue (Hàng chờ P2): portal_submit_queue.py"]
    F --> G["P2 Review Update (Cập nhật rà soát P2): portal_submit_review_update.py"]
    G --> H["Live submit worker (Bộ trình thật) when eligible (khi đủ điều kiện)"]

    H --> I["Step 5 Persist results (Bước 5 Ghi kết quả): SQLite + logs + checkpoints + manifests"]
    I --> J["Export phase (Pha xuất dữ liệu): Excel/CSV/Office reports"]
```

## 3) Kiến trúc hệ thống (System architecture)

```mermaid
flowchart LR
    U["User / Operator (Người dùng / Vận hành)"] --> UI["Batch runners + templates (File chạy + mẫu nhập)"]
    UI --> ORCH["Orchestrators (Bộ điều phối): intake / dispatcher / bridge"]

    ORCH --> ENG1["P1 Engine (Bộ máy P1): portal_bulk_lookup_worker.py"]
    ORCH --> ENG2["P2 Queue Engine (Bộ máy hàng chờ P2): portal_submit_queue.py"]
    ORCH --> ENG3["P2 Review Engine (Bộ máy rà soát P2): portal_submit_review_update.py"]
    ORCH --> ENG4["P2 Live Engine (Bộ máy trình thật P2): add/remove workers"]

    ENG1 --> PORTAL["ASPX Portal (Cổng ASPX)"]
    ENG4 --> PORTAL

    ENG1 --> DB["SQLite primary storage (Kho dữ liệu chính SQLite)"]
    ENG2 --> DB
    ENG3 --> DB
    ENG4 --> DB

    DB --> VIEW["SQL Views (Các view SQL): caseboard / queue / trace / facts / table cells"]
    DB --> BK["Backup engine (Bộ sao lưu): backup_sqlite.py"]
    DB --> EXP["Export engine (Bộ xuất): Excel/CSV/Office"]
    DB --> OBS["Observability (Quan sát): trace.log / workflow_checkpoints / BOT Collector"]
```

## 4) ROOT -> BRANCH -> LEAF (Mô hình cha-con-lá)

```mermaid
flowchart TD
    R["ROOT: BHS_MSDN (Hồ sơ gốc theo mã số DN)"] --> B1["BRANCH: Intake run (Phiên intake)"]
    R --> B2["BRANCH: P1 scrape (Nhánh thu thập P1)"]
    R --> B3["BRANCH: P2 queue/review/live (Nhánh P2 hàng chờ/rà soát/trình thật)"]
    R --> B4["BRANCH: Export (Nhánh xuất dữ liệu)"]

    B1 --> L1["LEAF: step1/step2/step3 files (Tệp từng bước)"]
    B2 --> L2["LEAF: enterprise/warning/violation/revocation tables (Bảng dữ liệu nghiệp vụ)"]
    B3 --> L3["LEAF: action_ref by lane (Mã hành động theo lane)"]
    B3 --> L4["LEAF: review gates + checkpoints + logs (Cổng rà soát + checkpoint + nhật ký)"]
    B4 --> L5["LEAF: workbook/report outputs (Tệp báo cáo xuất ra)"]
```

## 5) Project timeline (Dòng thời gian dự án)

```mermaid
timeline
    title Business Violation System timeline (Dòng thời gian hệ thống)
    2026-05-12 : SQLite-first foundation (Nền tảng ưu tiên SQLite)
               : Core schema and local runtime setup (Schema lõi và thiết lập runtime cục bộ)
    2026-05-13 : Supabase knowledge and migration notes (Tri thức Supabase và ghi chú chuyển đổi)
               : Portal structure and ASPX architecture notes (Ghi chú cấu trúc portal và kiến trúc ASPX)
    2026-05-14 : Portal lookup and batch rules (Tra cứu portal và quy tắc batch)
               : Backup and portability rules (Quy tắc sao lưu và di chuyển)
    2026-05-15 : P1 scrape stabilization (Ổn định phase scrape P1)
               : Retry, collector, checkpoint patterns (Mẫu retry, collector, checkpoint)
    2026-05-16 : Enterprise review and policy views (View rà soát doanh nghiệp và lane chính sách)
               : SQLite review tooling (Công cụ rà soát SQLite)
    2026-05-17 : Export phase hardening (Củng cố phase xuất dữ liệu)
               : Excel grouped workbook and bilingual headers (Workbook Excel nhóm và header song ngữ)
    2026-05-20 : Phase dispatcher introduced (Đưa vào bộ điều phối phase)
               : Mixed BHS PDF queue framework (Framework packet hồ sơ hỗn hợp có PDF)
    2026-05-21 : P2 ADD_WR lane mapping and controlled verify (Mapping lane ADD_WR và xác thực có kiểm soát)
               : Text review gate and upload row mapping (Cổng review text và map upload theo dòng)
    2026-05-22 : Phase intake flow Step1-5 (Luồng intake 5 bước)
               : Step3 to P2 bridge with real batch test (Cầu nối Step3 sang P2 đã test batch thật)
```

## 6) Current operating state (Trạng thái vận hành hiện tại)

```text
Current architecture state (Trạng thái kiến trúc hiện tại):

- P1 scrape lane (Luồng scrape P1):
  stable for lookup + detail capture + SQLite write

- P2 queue/review lane (Luồng hàng chờ/rà soát P2):
  stable for ADD/DEL queue creation, review update, trace/checkpoint

- P2 live submit lane (Luồng trình thật P2):
  partially controlled; strongest lane currently is ADD_WR with guarded workflow

- P3 export lane (Luồng xuất dữ liệu P3):
  stable for grouped bilingual enterprise workbook and office-friendly outputs

- Intake orchestration (Điều phối intake):
  available via phase_intake_flow.py

- Step3 -> P2 bridge (Cầu nối Step3 -> P2):
  available via phase_step3_to_p2_bridge.py
  latest real result: 3 queued + 3 reviewed, 1 deferred invalid DEL row
```

## 7) Main runnable layers (Các lớp chạy chính)

```text
Layer 1: Input intake (Lớp tiếp nhận đầu vào)
- workflow_runner.py
- phase_intake_flow.py

Layer 2: Portal scrape (Lớp scrape portal)
- portal_bulk_lookup_worker.py
- sync_portal_results_to_sqlite.py

Layer 3: Queue and review (Lớp hàng chờ và rà soát)
- portal_submit_queue.py
- portal_submit_review_update.py
- phase_step3_to_p2_bridge.py

Layer 4: Live execution (Lớp thực thi thật)
- portal_submit_add_worker.py
- portal_submit_add_wr_controlled_verify.py

Layer 5: Export and reporting (Lớp xuất dữ liệu và báo cáo)
- export_enterprise_only_data.py
- export_office_bundle.py

Layer 6: Control and observability (Lớp điều hành và quan sát)
- backup_sqlite.py
- collector_bot.py
- monitor_dashboard.py
```

## 8) Phase map (Bản đồ phase vận hành)

| Phase / Lane | Meaning (Ý nghĩa) | Main runner | Main input | Main output | Current state (Trạng thái hiện tại) |
|---|---|---|---|---|---|
| `P1 / LOOKUP` | Portal lookup and profile scrape (Tra cứu portal và scrape hồ sơ) | `portal_bulk_lookup_worker.py` | `ma_so_dn` list from csv/xlsx/md (danh sách mã số DN) | runtime raw files + SQLite company/profile/detail rows | stable |
| `P1 / SYNC` | Replay runtime scrape into SQLite (Ghi lại kết quả scrape vào SQLite) | `sync_portal_results_to_sqlite.py` | `results.jsonl` from runtime | SQLite writes + sync summary | stable |
| `P2 / QUEUE` | Build action queue only, not live submit (Tạo hàng chờ nghiệp vụ, chưa trình thật) | `portal_submit_queue.py` | submit csv/xlsx template | queued `portal_actions` + evidence queue + trace/checkpoint | stable |
| `P2 / REVIEW` | Update draft/count/governance review state (Cập nhật trạng thái rà soát nháp/đếm/phê duyệt) | `portal_submit_review_update.py` | review csv/jsonl | updated queue states + action logs + workflow checkpoints | stable |
| `P2 / ADD` | Add warning/violation/revocation flow (Luồng thêm cảnh báo/vi phạm/thu hồi) | `portal_submit_add_worker.py` | reviewed queued actions | live portal interaction + result logs | partial / guarded |
| `P2 / ADD_WR_VERIFY` | Controlled real submit verify for ADD_WR (Xác thực trình thật có kiểm soát cho ADD_WR) | `portal_submit_add_wr_controlled_verify.py` | approved ADD_WR queue row | post-submit verification trace | partial / strongest live lane |
| `P2 / DEL` | Remove warning/violation/revocation flow (Luồng xóa cảnh báo/vi phạm/thu hồi) | future / shared queue-first path | reviewed queued actions with target locator | live delete result logs | queue-ready, live not fully expanded |
| `P2 / MIXED_PACKET` | One BHS carries mixed add+del+pdf actions (Một hồ sơ có packet hỗn hợp thêm+xóa+pdf) | `portal_submit_queue.py` + mixed framework | mixed action template | grouped queue packet in SQLite | framework-ready |
| `P3 / EXPORT` | Export enterprise-only and report files (Xuất dữ liệu doanh nghiệp và tệp báo cáo) | `export_enterprise_only_data.py`, `export_office_bundle.py` | SQLite latest/current-state data | xlsx/csv/office outputs | stable |
| `INTAKE / STEP1-5` | Input -> route -> draft prepare orchestration (Điều phối đầu vào -> phân luồng -> tạo nháp) | `phase_intake_flow.py` | intake csv/xlsx/md/jsonl | step1/step2/step3 artifacts + summaries | stable |
| `BRIDGE / STEP3_TO_P2` | Direct bridge from Step3 draft into P2 queue/review (Cầu nối trực tiếp từ Step3 sang P2 hàng chờ/rà soát) | `phase_step3_to_p2_bridge.py` | `step3_draft_prepare_p2.csv` | queue input bridge + review update input + summary | stable |

## 9) Quick run map (Bản đồ chạy nhanh)

```text
If you want intake first (Nếu muốn intake trước):
- run_phase_intake_flow.bat

If you already have step3 draft and want queue/review immediately
(Nếu đã có step3 draft và muốn vào queue/review ngay):
- run_phase_step3_to_p2_bridge.bat

If you want to queue actions manually
(Nếu muốn tự nhập tay hàng chờ nghiệp vụ):
- run_portal_submit_queue.bat

If you want to review/update queued actions
(Nếu muốn rà soát/cập nhật action đã queue):
- run_portal_submit_review_update.bat

If you want to scrape portal data only
(Nếu chỉ muốn scrape dữ liệu từ portal):
- run_portal_bulk_lookup.bat

If you want to export workbook/report
(Nếu muốn xuất workbook/báo cáo):
- export_files/run_export_files.bat
```

## 10) One-screen navigation logic (Logic điều hướng một màn hình)

```text
Need latest enterprise info only?
(Cần thông tin doanh nghiệp mới nhất?)
-> P1 / LOOKUP

Need to classify work from raw enterprise list?
(Cần phân loại công việc từ danh sách doanh nghiệp thô?)
-> INTAKE / STEP1-5

Need draft actions to enter Phase 2 queue?
(Cần đưa nháp nghiệp vụ vào hàng chờ Phase 2?)
-> BRIDGE / STEP3_TO_P2

Need to manually review or approve actions already queued?
(Cần rà soát hoặc phê duyệt action đã queue?)
-> P2 / REVIEW

Need real portal submit for ADD_WR?
(Cần trình thật ADD_WR lên portal?)
-> P2 / ADD_WR_VERIFY

Need report/output files?
(Cần tệp báo cáo/xuất dữ liệu?)
-> P3 / EXPORT
```

## 11) Glossary map (Bản đồ thuật ngữ cốt lõi)

| Term | Vietnamese meaning (Ý nghĩa tiếng Việt) | Level / Hierarchy | Example in this project |
|---|---|---|---|
| `phase` | giai đoạn công việc lớn | high-level business stage | `P1`, `P2`, `P3` |
| `lane` | luồng nghiệp vụ con trong một phase | child of `phase` | `ADD`, `DEL`, `QUEUE`, `REVIEW` |
| `step` | bước thao tác cụ thể trong lane | child of `lane` | `Step 1 Intake`, `Step 3 Draft` |
| `root` | nút cha gốc | highest node in tree | `BHS_<MSDN>` |
| `branch` | nhánh con của root | child of `root` | `P1 scrape`, `P2 queue`, `Export` |
| `leaf` | nút lá, điểm dữ liệu/thao tác cuối | child of `branch` | `action_ref`, `step3_draft_prepare_p2.csv` |
| `table` | bảng dữ liệu vật lý trong SQLite | storage object | `portal_actions`, `companies` |
| `view` | bảng nhìn logic sinh từ query | read/query layer | `v_enterprise_caseboard`, `v_submit_action_queue` |
| `field` | tên cột / thuộc tính dữ liệu | child of `table` or `view` | `ma_so_dn`, `draft_status` |
| `row` | một dòng dữ liệu | child of `table/view` | 1 doanh nghiệp, 1 action, 1 fact |
| `cell` | một ô dữ liệu giao giữa row và field | child of `row` | giá trị `ma_so_dn=0317120666` |
| `selector` | cách định vị phần tử web | web technical locator | `#REV_REASON_TYPE_ID` |
| `element` | phần tử giao diện web | UI object | input, button, dropdown |
| `input_element` | ô/khung nhập liệu | specialized element | textbox nhập `ma_so_dn` |
| `action_button` | nút thực hiện thao tác | specialized element | `Tìm kiếm`, `Thêm cảnh báo`, `Lưu` |
| `checkpoint` | điểm kiểm soát giữa chừng | control marker | `intake_step2_route_resolved` |
| `tracelog` | nhật ký dấu vết chi tiết | audit trail | `trace.log`, `portal_action_logs` |
| `fallback` | phương án rơi về an toàn khi lỗi | recovery strategy | defer row, retry, safe root replay |
| `current_state` | trạng thái mới nhất đang dùng | latest active snapshot | export/review latest counts |
| `append` | ghi nối tiếp lịch sử cũ + mới | history-preserving write mode | scrape history, queue history |
| `recommended_usage` | gợi ý cách dùng tối ưu của field | field guidance layer | field dùng để chọn variant, nhập ngày, chọn căn cứ |

## 12) Data grain map (Bản đồ cấp hạt dữ liệu)

```text
Business hierarchy (Phân cấp nghiệp vụ):
phase -> lane -> step

Tree hierarchy (Phân cấp cây):
root -> branch -> leaf

Database hierarchy (Phân cấp dữ liệu):
table/view -> field -> row -> cell

Execution hierarchy (Phân cấp thực thi):
input -> runner -> runtime artifact -> SQLite write -> review/export
```

## 13) Naming logic quick guide (Hướng dẫn logic đặt tên nhanh)

```text
BHS_<MSDN>
= root ho so doanh nghiep

BHS_<MSDN>__PHASE_2__LANE_2D__STEP_2D_03__ACTION_<id>
= 1 action cu the trong phase 2

v_*
= SQLite view dung de doc/query/review

step*.csv
= artifact trung gian theo buoc xu ly

run_*.bat
= file chay than thien cho user

phase_*.py
= runner dieu phoi / orchestration

portal_*.py
= runner lien quan den portal that
```

## 14) Click block model (Mô hình block click)

```text
Portal maintenance unit (Đơn vị bảo trì portal):
1 click = 1 block

Block structure:
click_id
portal_page
phase
lane
step
action
element
selector
selector_status
expected_checkpoint
fallback_strategy
next_click
```

Ví dụ:

```text
CLICK_OPEN_ENTERPRISE_MODULE
-> portal_page = post_login_home
-> phase = P2
-> lane = ADD_VIO
-> step = open_business_module
-> action = click
-> element = navigation_selector
-> selector = div.btn-ent.btn-item
-> selector_status = confirmed
-> expected_checkpoint = business_module_opened
-> fallback_strategy = relogin_then_retry
-> next_click = CLICK_SEARCH_ENTERPRISE
```
