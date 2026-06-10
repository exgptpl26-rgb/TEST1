# Phase 1 -> Phase 2 Operation Guide

Tai lieu nay huong dan cach bot noi `P1_SCRAPE` sang `P2_SUBMIT` bang workbook chinh.

Rule scale-up:

- Workbook chinh la control workbook de bot doc lenh va user review batch dang lam.
- SQLite la system of record cho trang thai that cua ho so.
- User can xem ho so da trinh/chua trinh/loi/retry/deferred thi dung export/report
  sinh tu SQLite, khong dung workbook lam database trang thai dai han.

Workbook chinh:

```text
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

## 1. Muc tieu

`P1_SCRAPE` lay current state moi nhat cua doanh nghiep tu portal.

`P2_SUBMIT` chi duoc chay sau khi P1 da co du lieu moi nhat va user da review cac thong tin can thao tac.

Nguyen tac:

```text
P1 scrape xong -> ghi trace/checkpoint -> Ready for P2 = yes -> user dien/review P2 -> bot chay P2
```

## 2. Flow Van Hanh

```text
ROOT: 01_QUEUE / BHS_<MSDN>
|
|-- BRANCH: P1_SCRAPE
|   |-- LEAF: Scrape status = done
|   |-- LEAF: Scrape checkpoint = company_profile_scraped
|   |-- LEAF: Scrape sequence = scrape lan N theo workbook
|   `-- LEAF: Ready for P2 = yes
|
`-- BRANCH: P2_SUBMIT
    |-- LEAF: 02_TEXT_INPUTS reviewed
    |-- LEAF: 03_UPLOAD_FILES mapped
    |-- LEAF: 04_REVIEW_GATES pass
    `-- LEAF: P2 worker chay draft/save/print/submit theo mode
```

## 3. Bot Doc Cot Nao

Sheet `01_QUEUE`:

| Cot | Bot dung de lam gi |
|---|---|
| `MSDN (Ma so DN)` | Ma doanh nghiep can scrape/submit |
| `Phase (Pha)` | `P1_SCRAPE`, `P2_SUBMIT`, `P3_EXPORT` |
| `Operation (Nghiep vu)` | `SCRAPE_ONLY`, `ADD_WR`, `ADD_VIO`, `ADD_REVO`, `DEL_WR`, `DEL_VIO`, `DEL_REVO` |
| `Action Ref` | Ma tham chieu de noi log/checkpoint |
| `Scrape status` | Trang thai scrape: `pending`, `running`, `done`, `failed`, `skipped` |
| `Scrape checkpoint` | Checkpoint P1, thuong la `company_profile_scraped` |
| `Ready for P2?` | Gate chinh de bot cho P2 chay |
| `Text source ref` | Noi row P2 voi sheet `02_TEXT_INPUTS` |
| `Upload group ref` | Noi row P2 voi sheet `03_UPLOAD_FILES` |
| `Review gate ref` | Noi row P2 voi sheet `04_REVIEW_GATES` |

Sheet `02_TEXT_INPUTS`:

| Cot | Bot dung de lam gi |
|---|---|
| `Text Ref` | Khop voi `Text source ref` trong `01_QUEUE` |
| `Cell code` | Ma o portal, vi du `CanCu_CELL_01` |
| `Portal selector` | Selector ky thuat tren portal |
| `Input text` | Noi dung se dien vao portal |
| `Reviewed?` | Phai `checked` truoc khi di tiep |

Sheet `03_UPLOAD_FILES`:

| Cot | Bot dung de lam gi |
|---|---|
| `Upload group ref` | Khop voi `Upload group ref` trong `01_QUEUE` |
| `Row code` | Dong/co quan tren portal |
| `File path` | Duong dan file can upload |
| `Required?` | File co bat buoc khong |
| `Uploaded status` | Trace ket qua upload |

Sheet `04_REVIEW_GATES`:

| Gate code | Y nghia |
|---|---|
| `SCRAPE_READY_FOR_P2` | P1 da scrape xong, du dieu kien chuyen sang P2 |
| `TEXT_REVIEW_GATE` | User da review text input |
| `UPLOAD_REVIEW_GATE` | User da review file upload |
| `PRINT_DRAFT_GATE` | User da review truoc khi in du thao |
| `LIVE_SUBMIT_GATE` | User da xac nhan truoc khi trinh that |

## 4. Dieu Kien De Noi P1 Sang P2

Mot row P2 chi duoc chay khi:

```text
Ready for P2? = yes/pass/checked
```

Va can co toi thieu:

```text
MSDN
Operation
Action Ref
Text source ref neu action co text input
Upload group ref neu action co file upload
Review gate ref
```

Neu `Ready for P2?` chua pass, dispatcher se dua row vao:

```text
runtime/phase_dispatcher/<run_id>/dispatch_deferred.csv
```

`deferred` nghia la:

```text
chua loi, chi la chua du dieu kien chay P2
```

## 5. Cach Chay

Smoke test an toan, khong mo portal:

```cmd
venv\Scripts\python.exe phase_excel_dispatcher.py --input data\INPUT_USER\00_MASTER_WORKFLOW\00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx --sheet-name 01_QUEUE --dry-run --skip-backup
```

Chay that theo dispatcher:

```cmd
run_phase_excel_dispatcher.bat
```

Khi bat file `.bat`:

```text
Input path: data\INPUT_USER\00_MASTER_WORKFLOW\00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
Sheet name: 01_QUEUE
P1 parallel tabs: 1 truoc, chi tang khi collector cho thay on dinh
```

## 6. Bot Ghi Gi Sau P1

Sau khi P1 scrape pass, bot/worker can cap nhat:

```text
Scrape status = done
Scrape checkpoint = company_profile_scraped
Scrape completed at = timestamp
Ready for P2? = yes
Scrape trace note = scrape lan N theo workbook
```

SQLite/log can co:

```text
portal_action_logs
workflow_checkpoints
collector_trace.jsonl
runtime/portal_bulk_lookup/<run_id>
```

## 7. Neu Bi Loi Thi Lam Gi

Neu `P1 failed`:

```text
1. Xem Scrape checkpoint va Last result trong 01_QUEUE
2. Xem runtime/phase_dispatcher/<run_id>/summary.json
3. Xem runtime/portal_bulk_lookup/<run_id>/results/log neu co
4. Sua VPN/portal/input MSDN
5. Rerun P1 row do
```

Neu `P2 deferred`:

```text
1. Khong coi la loi
2. Kiem tra Ready for P2?
3. Kiem tra P1 da done chua
4. Kiem tra 04_REVIEW_GATES / SCRAPE_READY_FOR_P2
5. Sau khi pass, rerun dispatcher
```

Neu `P2 blocked`:

```text
1. Kiem tra 02_TEXT_INPUTS Reviewed? = checked
2. Kiem tra 03_UPLOAD_FILES file path dung
3. Kiem tra 04_REVIEW_GATES gate can thiet da pass
4. Khong submit that neu LIVE_SUBMIT_GATE chua pass
```

## 8. Rule Van Hanh

- Excel la control workbook, khong phai database chinh.
- SQLite la system of record cho data, trace, checkpoint va resume.
- Export/report tu SQLite la noi user xem trang thai tong hop khi scale lon.
- `00_MASTER` chi nen giu batch dang dieu khien; khong nen phinh thanh lich su
  van hanh dai han.
- P2 khong duoc chay neu chua co current state moi nhat tu P1 hoac SQLite verify.
- Duplicate MSDN phai co `Scrape sequence` de biet da scrape lan may.
- Neu portal ASPX mat state, khong dung browser back/forward tuy tien; ve safe root va replay theo checkpoint.
- Truoc live submit phai co user review gate va xac nhan.
