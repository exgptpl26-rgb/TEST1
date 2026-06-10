# Portal Screenshot Analysis

Nguồn ảnh: 4 screenshot người dùng cung cấp ngày 2026-05-10, đã copy vào `evidence/raw/`.

## 0. Nguyên tắc nguồn dữ liệu enterprise

Theo yêu cầu vận hành: toàn bộ trường thông tin enterprise được lấy từ cổng portal; submit online cũng thực hiện trên cổng portal; history log enterprise cũng lấy từ cổng portal.

Vì vậy, trong thiết kế này:

| Thành phần | Vai trò đúng |
|---|---|
| Portal | Source of Truth cho enterprise profile, submit online, history log |
| Python/Playwright | Worker đọc portal, thao tác submit, xác minh kết quả, chụp evidence |
| Supabase | Mirror/cache dữ liệu, queue việc cần làm, checkpoint, trace log, backup, evidence index |
| Swagger/API | Công cụ vận hành nội bộ, không thay thế dữ liệu gốc từ portal |

Không nên coi dữ liệu nhập tay trong Supabase là bản gốc của enterprise profile. Nếu có nhập tay, đó chỉ là dữ liệu yêu cầu xử lý hoặc override có kiểm soát, cần trace rõ nguồn.

Flow cơ bản:

```mermaid
flowchart TD
    A["Input<br/>ma_so_dn / Excel / Markdown / API"] --> B["Tra cứu cổng portal"]
    B --> C["Portal trả về enterprise profile<br/>status / history / action state"]
    C --> D["Python map dữ liệu"]
    D --> E["Supabase schema<br/>companies / portal profiles / logs / actions"]
    E --> F["Quản trị dữ liệu<br/>review / retry / report / dashboard"]
    F --> G["Dữ liệu đã duyệt trở thành input submit online"]
    G --> H["Portal worker mở form submit"]
    H --> I["Upload PDF vào portal nếu nghiệp vụ yêu cầu"]
    I --> J["Submit online trên portal"]
    J --> K["Verify kết quả + lấy history log"]
    K --> L["Ghi kết quả/evidence/checkpoint về Supabase"]
    L --> F
```

## 1. Danh sách media

| Mã media | File trong workspace | Kích thước | Vai trò trong flow |
|---|---|---:|---|
| `MEDIA-IMG-002` | `evidence/raw/MEDIA-IMG-002_search_empty.png` | 1897 x 741 | Màn hình tìm kiếm doanh nghiệp khi chưa có kết quả |
| `MEDIA-IMG-003` | `evidence/raw/MEDIA-IMG-003_search_result.png` | 1919 x 643 | Màn hình tìm kiếm theo mã số doanh nghiệp và trả về 1 kết quả |
| `MEDIA-IMG-004` | `evidence/raw/MEDIA-IMG-004_company_detail_top.png` | 1886 x 641 | Màn hình chi tiết doanh nghiệp, phần thông tin đầu |
| `MEDIA-IMG-005` | `evidence/raw/MEDIA-IMG-005_company_detail_actions.png` | 1911 x 912 | Màn hình chi tiết doanh nghiệp đầy đủ hơn, có thanh hành động dưới |

## 2. Nhận diện hệ thống portal

Tên hệ thống hiển thị:

```text
HỆ THỐNG QUẢN LÝ DOANH NGHIỆP SAU ĐĂNG KÝ
```

Các khu vực điều hướng chính:

| Khu vực | Nội dung quan sát được | Ý nghĩa workflow |
|---|---|---|
| Top bar | `Xử lý`, `Báo cáo`, user `vuql_hcm1` | Portal đã đăng nhập, có menu xử lý/báo cáo |
| Tab phải | `Danh sách hồ sơ xử lý`, `Doanh nghiệp`, `Cá nhân` | Đang ở tab doanh nghiệp |
| Sidebar chi tiết | `Thông tin doanh nghiệp`, `Cảnh báo`, `Vi phạm`, `Thu hồi`, `Chuẩn hóa`, `Nguồn dữ liệu từ cơ quan khác` | Các module nghiệp vụ cần map sang `portal_actions` |
| Bottom action bar | `Thêm cảnh báo`, `Thêm thông báo vi phạm`, `Thêm quyết định thu hồi`, `Thêm nguồn cảnh báo` | Các hành động portal chính cần tự động hóa |

## 3. Màn hình tìm kiếm doanh nghiệp

Screenshot: `MEDIA-IMG-002`, `MEDIA-IMG-003`.

Các trường tìm kiếm:

| Label trên portal | Mapping dữ liệu đề xuất | Bảng/cột Supabase |
|---|---|---|
| `Tên doanh nghiệp` | `ten_dn` | `companies.ten_dn` |
| `Mã số doanh nghiệp` | `ma_so_dn` | `companies.ma_so_dn` |
| `Mã số nội bộ` | `portal_ma_noi_bo` | `portal_actions.portal_ma_noi_bo` hoặc thêm vào company profile mở rộng |
| `Mã số giấy chứng nhận đầu tư` | `investment_certificate_no` | cần thêm nếu nghiệp vụ cần |

Kết quả tìm kiếm quan sát được:

| Trường | Giá trị quan sát |
|---|---|
| Tên doanh nghiệp | `CÔNG TY CỔ PHẦN THƯƠNG MẠI VẬN TẢI NHẬT HẢI ĐĂNG` |
| Tên viết tắt | `N.H.D CO` |
| Mã số nội bộ | `0003921980` |
| Mã số doanh nghiệp | `0302957250` |
| Trạng thái doanh nghiệp | `Đang hoạt động` |
| Trạng thái hậu kiểm | `Không có cảnh báo/vi phạm/thu hồi` |
| Trạng thái khóa | `Không` |

## 4. Màn hình chi tiết doanh nghiệp

Screenshot: `MEDIA-IMG-004`, `MEDIA-IMG-005`.

Thông tin doanh nghiệp quan sát được:

| Trường portal | Giá trị quan sát | Mapping đề xuất |
|---|---|---|
| Tên doanh nghiệp viết bằng tiếng Việt | `CÔNG TY CỔ PHẦN THƯƠNG MẠI VẬN TẢI NHẬT HẢI ĐĂNG` | `companies.ten_dn` |
| Loại hình doanh nghiệp | `Công ty cổ phần` | `companies.metadata.loai_hinh` hoặc cột riêng nếu cần |
| Tên doanh nghiệp viết tắt | `N.H.D CO` | `companies.metadata.ten_viet_tat` |
| Mã số doanh nghiệp | `0302957250` | `companies.ma_so_dn` |
| Mã số nội bộ | `0003921980` | `companies.metadata.portal_ma_noi_bo` |
| Trạng thái doanh nghiệp | `Đang hoạt động` | `companies.metadata.trang_thai_doanh_nghiep` |
| Trạng thái hậu kiểm | `Không có cảnh báo/vi phạm/thu hồi` | `companies.metadata.trang_thai_hau_kiem` |
| Trạng thái khóa | `Không` | `companies.metadata.trang_thai_khoa` |

Thông tin người đại diện pháp luật quan sát được:

| Trường portal | Giá trị quan sát | Ghi chú bảo mật |
|---|---|---|
| Họ và tên | `BÙI THỊ LỆ THỦY` | Dữ liệu cá nhân |
| Số CCCD/DDCN | Có hiển thị trong ảnh | Dữ liệu nhạy cảm, không nên lưu plaintext nếu không thật sự cần |
| Ngày sinh | `1980-10-28` | Dữ liệu cá nhân |
| Giới tính | `Nữ` | Dữ liệu cá nhân |
| Địa chỉ thường trú | Có hiển thị trong ảnh | Dữ liệu cá nhân nhạy cảm |

Khuyến nghị: thông tin cá nhân từ portal nên lưu vào bảng riêng hoặc JSON `metadata` có policy bảo mật chặt, không đưa vào log công khai.

## 5. Các danh sách nghiệp vụ trong chi tiết doanh nghiệp

| Section trên portal | Trạng thái ảnh hiện tại | Mapping workflow |
|---|---|---|
| `DANH SÁCH CẢNH BÁO` | Chưa có cảnh báo | `portal_actions.action_type = add_alert` |
| `DANH SÁCH THÔNG BÁO VI PHẠM` | Chưa có thông báo vi phạm | `portal_actions.action_type = add_violation_notice` |
| `DANH SÁCH QUYẾT ĐỊNH THU HỒI` | Chưa có quyết định thu hồi | `portal_actions.action_type = add_revocation_decision` |
| `Nguồn dữ liệu từ cơ quan khác` | Có menu/sidebar | `portal_actions.action_type = add_alert_source` |

## 6. Flow portal đề xuất cho Python/Playwright

```mermaid
flowchart TD
    A["IN-PORTAL: Nhận ma_so_dn"] --> B["Mở tab Doanh nghiệp"]
    B --> C["Nhập Mã số doanh nghiệp"]
    C --> D["Click Tìm kiếm"]
    D --> E{"Có kết quả?"}
    E -- "Không" --> F["Ghi portal_action_logs: not_found"]
    E -- "Có" --> G["Đọc row kết quả"]
    G --> H["Click mở chi tiết doanh nghiệp"]
    H --> I["Scrape thông tin chi tiết"]
    I --> J["Chụp screenshot/html snapshot"]
    J --> K["Ghi companies + workflow_documents/portal_snapshots"]
    K --> L{"Action cần làm?"}
    L -- "add_alert" --> M["Click Thêm cảnh báo"]
    L -- "add_violation_notice" --> N["Click Thêm thông báo vi phạm"]
    L -- "add_revocation_decision" --> O["Click Thêm quyết định thu hồi"]
    M --> P["Verify kết quả + checkpoint"]
    N --> P
    O --> P
    F --> Q["dead_letters nếu cần review"]
    P --> R["portal_actions.status = success hoặc needs_review"]
```

## 7. Checkpoint đề xuất cho portal worker

| Checkpoint | Khi nào ghi | Bảng |
|---|---|---|
| `portal_opened` | Mở portal thành công | `workflow_checkpoints`, `portal_action_logs` |
| `search_form_ready` | Nhận diện form tìm kiếm | `workflow_checkpoints`, `portal_action_logs` |
| `search_submitted` | Đã nhập mã số và bấm tìm kiếm | `portal_action_logs` |
| `search_result_found` | Có row kết quả | `workflow_checkpoints` |
| `company_detail_opened` | Mở chi tiết doanh nghiệp | `workflow_checkpoints` |
| `company_profile_scraped` | Đọc được dữ liệu chi tiết | `workflow_checkpoints` |
| `evidence_captured` | Đã lưu screenshot/html | `portal_snapshots`, `portal_action_logs` |
| `action_form_opened` | Mở form thêm cảnh báo/vi phạm/thu hồi | `workflow_checkpoints` |
| `action_submitted` | Submit form thành công | `portal_action_logs` |
| `action_verified` | Xác minh action đã xuất hiện trong danh sách | `workflow_checkpoints` |
| `needs_review` | Không xác minh được hoặc UI khác dự kiến | `portal_actions`, `dead_letters` |

## 8. Mapping vào Supabase hiện tại

| Dữ liệu/ảnh quan sát | Bảng hiện tại | Cần bổ sung? |
|---|---|---|
| Hồ sơ doanh nghiệp | `companies` | Nên thêm `metadata jsonb` hoặc bảng `company_portal_profiles` |
| Trạng thái hậu kiểm/khóa | `companies` hoặc metadata | Nên có field rõ nếu cần filter |
| Người đại diện pháp luật | Chưa có bảng riêng | Nên cân nhắc bảng riêng có bảo mật |
| Action cảnh báo/vi phạm/thu hồi | `portal_actions` | Đã có action type phù hợp |
| Screenshot/html evidence | `portal_snapshots` | Đã có bảng lưu path, cần storage policy |
| Log thao tác portal | `portal_action_logs` | Đã có |
| Dòng lỗi/cần review | `dead_letters` | Đã có |

## 9. Rủi ro và lưu ý bảo mật

| Rủi ro | Lý do | Khuyến nghị |
|---|---|---|
| Lộ thông tin cá nhân | Ảnh có CCCD/DDCN, ngày sinh, địa chỉ | Không commit public, lưu private bucket, hạn chế log plaintext |
| UI portal thay đổi | Selector Playwright có thể hỏng | Lưu screenshot/html khi lỗi, fallback `needs_review` |
| Submit trùng action | Worker retry có thể tạo trùng | Dùng `idempotency_key`, verify trước khi submit |
| Không xác minh được kết quả | Portal có thể delay hoặc phân trang | Sau submit phải scrape lại danh sách và chụp evidence |
| Mất bằng chứng | Screenshot/video không lưu vào workspace/storage | Copy vào `evidence/raw` và sau này Supabase Storage |
