# Batch Input 1000 Operating Rules

Tài liệu này chốt phương án input và batch file để lookup tới `1000` doanh nghiệp.

Mục tiêu:

- User chỉ cần chuẩn bị file danh sách `ma_so_dn`.
- Python xử lý tuần tự từng mã vì portal chỉ search được 1 mã mỗi lần.
- Không click nhầm hồ sơ khi portal giữ state cũ.
- Có backup, trace log, checkpoint, fallback, review, export.

---

## 1. Quyết Định Chốt

```text
Input chuẩn cho batch lớn = CSV hoặc TXT chứa danh sách mã số doanh nghiệp.
Mặc định dùng CSV có header `ma_so_dn`.
Batch lớn tối đa mặc định = 1000 doanh nghiệp/lần.
Worker vẫn xử lý one-by-one, không search song song trên portal.
```

File khuyến nghị:

```text
data/input/bulk_lookup_1000.csv
```

Format chuẩn:

```csv
ma_so_dn
0313168057
0313253270
0313287953
```

Format TXT cũng được:

```text
0313168057
0313253270
0313287953
```

---

## 2. Vì Sao Chỉ Cần Một Cột `ma_so_dn`

Phase hiện tại là:

```text
Tra cứu portal -> lập BÌA HỒ SƠ -> ghi SQLite.
```

Ở phase này, `ma_so_dn` là khóa tra cứu chính.

Các field khác như tên doanh nghiệp, trạng thái, mã nội bộ sẽ được scrape từ portal và ghi vào SQLite.

Không nên nhập sẵn tên doanh nghiệp trong batch lookup nếu mục tiêu là lấy dữ liệu thật từ portal, vì có thể gây lệch nguồn sự thật.

Các cột `BÌA HỒ SƠ` bắt buộc phải xuất hiện trong output/review:

| Cột portal | Cột output chuẩn | Ghi chú |
|---|---|---|
| Mã số doanh nghiệp | `portal_ma_so_dn` | Phải khớp `active_ma_so_dn` trước khi click hồ sơ |
| Mã số nội bộ | `portal_ma_noi_bo` | Mã nội bộ của portal |
| Tên doanh nghiệp | `ten_dn` | Tên chính thức scrape từ portal |
| Tên doanh nghiệp viết tắt | `ten_viet_tat` | Có thể rỗng nếu portal rỗng, nhưng cột vẫn phải có |
| Trạng thái doanh nghiệp | `trang_thai_doanh_nghiep` | Trạng thái hoạt động |
| Trạng thái hậu kiểm | `trang_thai_hau_kiem` | Cảnh báo/vi phạm/thu hồi |
| Trạng thái khóa | `trang_thai_khoa` | Có bị khóa thao tác hay không |

Rule:

```text
Không chỉ lưu các field này trong JSON.
`results.csv`, `sqlite_ready_profiles.csv`, và `review_sqlite.py` phải hiển thị trực tiếp các cột này.
```

---

## 3. ROOT -> BRANCH -> LEAF Cho Batch

```text
ROOT: Batch lookup file
|
|-- BRANCH: Input source
|   |-- LEAF: data/input/bulk_lookup_1000.csv
|   |-- LEAF: header ma_so_dn
|   `-- LEAF: row 1..1000
|
|-- BRANCH: Portal execution
|   |-- LEAF: portal_login_completed
|   |-- LEAF: business_module_opened
|   |-- LEAF: search_form_cleared
|   |-- LEAF: search_input_verified
|   |-- LEAF: search_submitted
|   |-- LEAF: search_result_code_verified
|   |-- LEAF: company_detail_opened
|   |-- LEAF: company_detail_scroll_completed
|   `-- LEAF: company_profile_scraped
|
|-- BRANCH: Safety and retry
|   |-- LEAF: safe_root_replay_requested
|   |-- LEAF: safe_root_restart_started
|   |-- LEAF: safe_root_checkpoint_restored
|   |-- LEAF: search_result_code_mismatch
|   `-- LEAF: safe_root_replay_exhausted
|
`-- BRANCH: SQLite output
    |-- LEAF: companies
    |-- LEAF: company_portal_profiles
    |-- LEAF: company_portal_detail_nodes
    |-- LEAF: portal_actions
    |-- LEAF: portal_action_logs
    `-- LEAF: workflow_checkpoints
```

---

## 4. Batch Size Strategy

Không nhảy thẳng từ 5 lên 1000 nếu chưa ổn định.

| Gate | Số dòng | Mục tiêu |
|---|---:|---|
| Small test | 3-5 | Kiểm tra login, selector, safe-root retry, SQLite write |
| Pilot batch | 20-50 | Kiểm tra latency, session, result mismatch, DB lock |
| Medium batch | 100-200 | Kiểm tra độ ổn định theo thời gian |
| Full batch | 500-1000 | Chạy vận hành thực tế |

Chỉ tăng batch khi gate trước có:

```text
needs_review = 0 hoặc tỷ lệ lỗi chấp nhận được
sqlite_failed = 0
dead_letters = 0 hoặc đã hiểu nguyên nhân
không có thao tác nhầm active_ma_so_dn
```

---

## 5. Parallel Tabs Strategy

Khi số lượng hồ sơ `>10`, có thể dùng nhiều tab để giảm thời gian chạy.

Nhưng đây là web ASPX/legacy, nên parallel phải có kiểm soát:

```text
parallel_tabs_default = 1
parallel_tabs_pilot = 3
parallel_tabs_max = 5
parallel_trigger = chỉ xét khi số dòng > 10
```

Rule chốt:

```text
1. Mặc định vẫn là 1 tab để an toàn.
2. Chỉ bật 3-5 tab sau khi small/pilot run pass.
3. BOT COLLECTOR phải theo dõi latency, mismatch, retry, session timeout, click error.
4. Mỗi tab/page vẫn phải restart safe root riêng, clear form riêng, verify active_ma_so_dn riêng.
5. Không tab nào được click tên doanh nghiệp nếu result row không khớp active_ma_so_dn.
6. Nếu mismatch/retry/session timeout tăng, hạ parallel_tabs về 1.
```

Điều kiện đề xuất số tab:

| Điều kiện BOT COLLECTOR | parallel_tabs đề xuất |
|---|---:|
| Chưa có history hoặc mới test 3-5 dòng | 1 |
| Batch >10, latency ổn, không DB lock, không session timeout | 3 |
| Batch >100, nhiều lần chạy ổn, mismatch thấp và tự recover tốt | 4 |
| Hệ thống rất ổn định, latency thấp, không click error, không timeout | 5 |
| Có `search_result_code_mismatch` liên tục hoặc retry cao | 1 |
| Có session timeout/ViewState lỗi/SQLite lock | 1 |

Checkpoint parallel:

| Checkpoint | Ý nghĩa |
|---|---|
| `parallel_lanes_enabled` | Worker đã bật nhiều tab |
| `parallel_lane_assigned` | Một mã được gán vào một tab/lane |
| `parallel_lane_safe_retry_requested` | Lane phát hiện rủi ro và quay về safe-root retry |
| `search_input_verified` | Lane đã verify input đúng mã |
| `search_result_code_verified` | Lane đã verify result đúng mã |
| `search_result_code_mismatch` | Lane không được click vì result không khớp |

Command ví dụ:

```cmd
.\venv\Scripts\python.exe portal_bulk_lookup_worker.py --input data\input\bulk_lookup_1000.csv --max-items 1000 --delay-seconds 0.8 --max-retries 3 --parallel-tabs 3
```

Lưu ý:

```text
Parallel tabs là tối ưu tốc độ, không phải rule bắt buộc.
Nếu ưu tiên an toàn tuyệt đối hoặc portal đang không ổn định, dùng --parallel-tabs 1.
```

---

## 6. Rule Validate Input

Trước khi chạy batch:

| Rule | Hành vi |
|---|---|
| Header phải là `ma_so_dn` | Nếu CSV thiếu header thì dừng |
| Mỗi dòng một mã | Không nhét nhiều mã trong một ô |
| Mã rỗng | Bỏ qua hoặc báo lỗi validate |
| Mã trùng | Worker tự deduplicate theo thứ tự xuất hiện |
| Khoảng trắng | Worker tự trim |
| Ký tự lạ | Nên làm sạch trước; nếu nghi ngờ thì đưa vào `needs_review` |
| Số dòng > 1000 | Mặc định chỉ chạy 1000 dòng đầu hoặc tách file |

Khuyến nghị:

```text
Không mở/sửa file input khi worker đang chạy.
Không mở DB Browser để sửa SQLite khi worker đang ghi.
```

---

## 7. Batch Execution Flow

```mermaid
flowchart TD
    A["Prepare bulk_lookup_1000.csv"] --> B["Backup SQLite"]
    B --> C["Worker relogin/session check"]
    C --> D["Open safe root: Module Doanh nghiệp"]
    D --> E["For each ma_so_dn"]
    E --> F["Clear search form"]
    F --> G["Fill + verify active_ma_so_dn"]
    G --> H["Click Tìm kiếm"]
    H --> I{"Result row khớp mã?"}
    I -- "Khớp" --> J["Click tên doanh nghiệp"]
    J --> K["Scroll detail từ đầu đến cuối"]
    K --> L["Scrape BHS detail tree"]
    L --> P["Write SQLite"]
    I -- "Không khớp" --> M["Do not click"]
    M --> N["safe-root restart/replay 3-5 lần"]
    N --> E
    I -- "Không có kết quả" --> O["not_found + checkpoint"]
    P --> Q["Review SQLite"]
    O --> Q
```

---

## 8. Retry Và Chống Nhầm Hồ Sơ

Rule bắt buộc:

```text
Không dùng browser back/forward làm retry mặc định.
Retry = restart từ safe root -> clear form -> verify active_ma_so_dn -> replay forward.
```

Trước khi click tên doanh nghiệp:

```text
Result row phải chứa đúng active_ma_so_dn.
Nếu không khớp: không click.
```

Retry config:

```text
retry_min = 3
retry_default = 3
retry_max = 5
retry_strategy = restart_from_safe_root_then_replay_forward
```

BOT COLLECTOR phải thấy:

| Field/checkpoint | Ý nghĩa |
|---|---|
| `active_ma_so_dn` | Mã đang xử lý |
| `search_input_verified` | Input thật sự đã là mã này |
| `search_result_code_verified` | Result row khớp mã này |
| `search_result_code_mismatch` | Portal đang hiển thị/giữ kết quả không khớp |
| `safe_root_replay_requested` | Worker quyết định retry |
| `safe_root_checkpoint_restored` | Đã quay về search form sạch |
| `safe_root_replay_exhausted` | Hết retry, cần review |

---

## 9. Batch Command Chuẩn

Chạy bằng batch file:

```cmd
run_portal_bulk_lookup.bat
```

Khi được hỏi input path, nhập:

```text
data\input\bulk_lookup_1000.csv
```

Hoặc chạy trực tiếp:

```cmd
.\venv\Scripts\python.exe backup_sqlite.py --purpose backup
.\venv\Scripts\python.exe portal_bulk_lookup_worker.py --input data\input\bulk_lookup_1000.csv --max-items 1000 --delay-seconds 0.8 --max-retries 3 --parallel-tabs 1
set PYTHONIOENCODING=utf-8
.\venv\Scripts\python.exe review_sqlite.py --limit 20
```

---

## 10. Output Sau Mỗi Run

Worker tạo thư mục:

```text
runtime/portal_bulk_lookup/<timestamp>_portal_bulk_lookup/
```

File quan trọng:

| File | Ý nghĩa |
|---|---|
| `results.jsonl` | Log kết quả từng mã, dễ resume/audit |
| `results.csv` | Bảng kết quả tổng hợp |
| `sqlite_ready_profiles.csv` | Dữ liệu sạch để review/import/migrate |
| `supabase_ready_profiles.csv` | Alias migration cho Supabase/Postgres sau này |
| `detail_tree_nodes.jsonl` | Cây full detail sau khi click doanh nghiệp, giữ ROOT/BRANCH/LEAF |
| `detail_leaf_nodes.csv` | Các leaf chi tiết dạng bảng phẳng để mở bằng Excel/Office |
| `summary.json` | Tổng kết processed/found/not_found/needs_review/sqlite |
| `collector_trace.jsonl` | Trace BOT COLLECTOR |

---

## 11. Exit Gate Cho Batch 1000

Batch được coi là pass nếu:

```text
processed = số dòng hợp lệ
sqlite_failed = 0
không có click nhầm mã
mọi found record có search_result_code_verified
mọi not_found record có checkpoint search_result_not_found
dead_letters = 0 hoặc đã phân loại nguyên nhân
backup trước batch tồn tại
```

Nếu batch có lỗi:

```text
1. Không chạy tiếp batch lớn hơn.
2. Review `results.csv`.
3. Review `collector_trace.jsonl`.
4. Lọc các dòng `needs_review`.
5. Tạo file retry riêng chỉ gồm các mã lỗi.
6. Chạy lại với cùng rule safe-root.
```
