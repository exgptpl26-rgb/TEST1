# Media Tracelog

Tài liệu này dùng để traceback các hình ảnh/video người dùng đã cung cấp hoặc đã nhắc tới trong quá trình thiết kế hệ thống. Mục tiêu là không mất dấu bằng chứng, screen recording, screenshot và các file media dùng để thiết kế workflow.

## Trạng thái hiện tại

| Mã media | Loại | Đường dẫn/nguồn đã biết | Trạng thái truy cập | Nội dung đã biết | Cần làm tiếp |
|---|---|---|---|---|---|
| `MEDIA-VID-001` | Video | `C:/Users/vuldp/Videos/Screen Recordings/Recording 2026-05-10 221627.mp4` | Không truy cập được trong session hiện tại | Screen recording do người dùng nhắc trong handoff | Cần người dùng upload lại hoặc copy vào workspace |
| `MEDIA-VID-002` | Video | `C:/Users/vuldp/Videos/Screen Recordings/Screen Recording 2026-05-10 221624.mp4` | Không truy cập được trong session hiện tại | Screen recording do người dùng nhắc trong handoff | Cần người dùng upload lại hoặc copy vào workspace |
| `MEDIA-IMG-001` | Hình ảnh | User image trong hội thoại trước | Chỉ còn mô tả trong `HANDOFF.md` | Màn hình Supabase API Keys, có publishable key và secret key sections | Nếu cần phân tích chi tiết UI/key/security, cần upload lại ảnh |
| `MEDIA-IMG-002` | Hình ảnh | `C:/Users/VAIAGENT/OneDrive/Pictures/Screenshots/Screenshot 2026-05-10 221500.png` | Đã copy vào `evidence/raw/MEDIA-IMG-002_search_empty.png` | Màn hình tìm kiếm doanh nghiệp chưa có kết quả | Đã phân tích trong `PORTAL_SCREENSHOT_ANALYSIS.md` |
| `MEDIA-IMG-003` | Hình ảnh | `C:/Users/VAIAGENT/OneDrive/Pictures/Screenshots/Screenshot 2026-05-10 221509.png` | Đã copy vào `evidence/raw/MEDIA-IMG-003_search_result.png` | Màn hình tìm kiếm theo mã số doanh nghiệp có 1 kết quả | Đã phân tích trong `PORTAL_SCREENSHOT_ANALYSIS.md` |
| `MEDIA-IMG-004` | Hình ảnh | `C:/Users/VAIAGENT/OneDrive/Pictures/Screenshots/Screenshot 2026-05-10 221521.png` | Đã copy vào `evidence/raw/MEDIA-IMG-004_company_detail_top.png` | Màn hình chi tiết doanh nghiệp phần đầu | Đã phân tích trong `PORTAL_SCREENSHOT_ANALYSIS.md` |
| `MEDIA-IMG-005` | Hình ảnh | `C:/Users/VAIAGENT/OneDrive/Pictures/Screenshots/Screenshot 2026-05-10 221535.png` | Đã copy vào `evidence/raw/MEDIA-IMG-005_company_detail_actions.png` | Màn hình chi tiết doanh nghiệp có thanh hành động | Đã phân tích trong `PORTAL_SCREENSHOT_ANALYSIS.md` |

## Kết quả kiểm tra ngày 2026-05-11

Đã kiểm tra các đường dẫn video được ghi trong `HANDOFF.md`.

```text
C:\Users\vuldp\Videos\Screen Recordings\Recording 2026-05-10 221627.mp4
→ Không tồn tại/không truy cập được từ session hiện tại.

C:\Users\vuldp\Videos\Screen Recordings\Screen Recording 2026-05-10 221624.mp4
→ Không tồn tại/không truy cập được từ session hiện tại.
```

Workspace hiện tại đã có 4 screenshot portal nghiệp vụ trong `evidence/raw/`.

## Screenshot portal đã phân tích

| Media | Kích thước | Vai trò |
|---|---:|---|
| `MEDIA-IMG-002_search_empty.png` | 1897 x 741 | Form tìm kiếm doanh nghiệp |
| `MEDIA-IMG-003_search_result.png` | 1919 x 643 | Kết quả tìm kiếm theo mã số doanh nghiệp |
| `MEDIA-IMG-004_company_detail_top.png` | 1886 x 641 | Chi tiết hồ sơ doanh nghiệp |
| `MEDIA-IMG-005_company_detail_actions.png` | 1911 x 912 | Chi tiết hồ sơ và các action: thêm cảnh báo, thông báo vi phạm, quyết định thu hồi, nguồn cảnh báo |

Xem phân tích chi tiết tại `PORTAL_SCREENSHOT_ANALYSIS.md`.

## Quy tắc lưu media từ bước sau

Mỗi file media dùng cho thiết kế/kiểm chứng nên được copy vào workspace theo cấu trúc:

```text
evidence/
├── raw/
│   ├── MEDIA-VID-001.mp4
│   ├── MEDIA-IMG-001.png
│   └── ...
├── extracted/
│   ├── MEDIA-VID-001_frame_0001.png
│   └── ...
└── notes/
    └── MEDIA-VID-001_analysis.md
```

## Chuẩn metadata cần ghi

| Trường | Ý nghĩa |
|---|---|
| `media_id` | Mã định danh như `MEDIA-VID-001` |
| `source_path` | Đường dẫn gốc hoặc nơi người dùng upload |
| `workspace_path` | Đường dẫn đã copy vào workspace |
| `media_type` | image/video/pdf/html |
| `captured_at` | Thời điểm trong tên file hoặc metadata nếu biết |
| `purpose` | Dùng để hiểu flow nào |
| `related_phase` | Phase thiết kế liên quan |
| `related_tables` | Bảng Supabase liên quan |
| `trace_status` | accessible / missing / analyzed / archived |

## Mapping vào thiết kế Supabase

| Media | Có thể liên quan tới | Bảng/workflow liên quan |
|---|---|---|
| Screen recording portal | Thiết kế `portal_worker.py`, thao tác Playwright, checkpoint theo từng màn hình | `portal_actions`, `portal_action_logs`, `portal_snapshots` |
| Screenshot Supabase API Keys | Cấu hình `config/database.env`, `DB_URL`, publishable/secret key, security note | `config/database.env`, deployment config, security checklist |
| Evidence PDF/screenshot | Xác minh kết quả submit portal | `workflow_documents`, `portal_snapshots`, future `portal_evidence_uploads` |

## Cần người dùng cung cấp lại

Nếu muốn mình phân tích nội dung hình/video thật, hãy copy/upload lại các file vào workspace, ưu tiên:

```text
C:\Users\VAIAGENT\OneDrive\Documents\AIAGENT-PROJECT\business-violation-system\evidence\raw\
```

Sau đó mình có thể:

1. Đọc metadata file.
2. Trích frame từ video.
3. Tóm tắt thao tác người dùng trong video.
4. Map từng thao tác sang `portal_actions`.
5. Thiết kế checkpoint và trace log tương ứng.
6. Đề xuất bảng evidence trong Supabase.
