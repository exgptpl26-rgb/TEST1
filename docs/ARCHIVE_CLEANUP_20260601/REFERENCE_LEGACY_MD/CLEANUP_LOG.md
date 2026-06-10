# Cleanup Log

## 2026-05-12

Mục tiêu: giảm rối và giảm dung lượng sau khi tạo schema hợp nhất `supabase_schema.sql`.

## File giữ lại

| File | Lý do |
|---|---|
| `supabase_schema.sql` | Schema hợp nhất duy nhất để chạy trên Supabase |
| `README.md` | Hướng dẫn ngắn mới |
| `MASTER_PLAN_AND_STANDARD_FLOW.md` | Kế hoạch và flow chuẩn |
| `SUPABASE_DATA_MODEL_PHASE_1A.md` | Thiết kế data model hiện tại |
| `SUPABASE_KNOWLEDGE_BASE.md` | Tri thức vận hành |
| `SUPABASE_OBSIDIAN_NOTE.md` | Note Obsidian |
| `SUPABASE_OPERATION_CATALOG.md` | Catalog nghiệp vụ |
| `operation_catalog.json` | Catalog machine-readable |
| `MEDIA_TRACELOG.md` | Truy vết media |
| `PORTAL_SCREENSHOT_ANALYSIS.md` | Phân tích portal screenshots |
| `api.py`, `workflow_runner.py`, `playwright_automation.py` | Python runtime code |
| `setup.bat`, `run.bat`, `requirements.txt`, `config/database.env`, `config/portal.env` | Setup/run config |
| `evidence/raw/` | Screenshot evidence người dùng cung cấp |

## File/thư mục xoá

| Path | Lý do |
|---|---|
| `supabase_migration.sql` | Đã hợp nhất vào `supabase_schema.sql` |
| `supabase_workflow_schema.sql` | Đã hợp nhất vào `supabase_schema.sql` |
| `supabase_workflow_schema_v2.sql` | Đã hợp nhất vào `supabase_schema.sql` |
| `setup_db.sql` | Schema local cũ, không dùng trong flow Supabase hiện tại |
| `GUIDE.md` | Hướng dẫn cũ/trùng/lỗi encoding |
| `HUONGDAN.md` | Hướng dẫn cũ/trùng/lỗi encoding |
| `WORKFLOW_DESIGN.md` | Đã được thay bởi master plan và data model phase doc |
| `venv/` | Generated dependency folder, có thể tạo lại bằng `setup.bat`; giảm khoảng 143MB |
| `__pycache__/` | Generated Python cache |

## Cách khôi phục môi trường Python

```cmd
setup.bat
```

## 2026-05-16

Muc tieu: dong bo cleanup theo rule export moi, giu lai dung artifact user-facing dang duoc chot.

## File/thu muc xoa bo sung

| Path | Ly do |
|---|---|
| `export_files/15.05.26.phase-3-enterprise-data-20260515T125902Z_portal_bulk_lookup.xlsx` | Ban `non-grouped` cu, da duoc thay the boi workbook `grouped enterprise format` va xoa de tranh roi thu muc `export_files/` |
