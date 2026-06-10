# Public Release Findings

Ngay quet: 10.06.26

Muc dich:

- ghi lai mot vong quet public-safe cleanup cu the cho repo hien tai
- khong doi logic project
- khong tu dong xoa file

## 1. Co the dua ra ngoai repo truoc khi push

Nhung muc sau la artifact van hanh hoac du lieu local, khong nen dua len GitHub:

- `config/private.secrets.env`
- `data/business_violation.sqlite`
- `runtime/`
- `export_files/`
- `portal_outputs/`
- `backups/`
- `data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx`
- `data/INPUT_USER/MS_BOOK__07.06.26/`
- `evidence/raw/`

Neu muon repo public gon hon nua, can xem xet dua ra ngoai repo:

- file batch/test input that trong `data/input/`
- file reference workbook trong `data/input/WORKFLOW/`

## 2. Dang co du lieu van hanh that trong repo

### Input user-facing workbook

- [00_MASTER workbook](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx)
- [MS_BOOK summary](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/data/INPUT_USER/MS_BOOK__07.06.26/ms_book_summary.json)

### Runtime artifacts

- `runtime/control_center_logs/`
- `runtime/portal_bulk_lookup/`
- `runtime/portal_submit_queue/`
- `runtime/portal_submit_add_worker/`
- `runtime/portal_submit_add_wr_controlled_verify/`
- `runtime/portal_submit_approval/`
- `runtime/portal_add_wr_mapper/`
- `runtime/portal_add_vio_mapper/`
- `runtime/portal_chromium_profile/`
- `runtime/safe_points/`
- `runtime/worker_inputs/`

### Export / output

- `export_files/31.05.26.phase-3-enterprise-data-grouped-csv/`
- `export_files/31.05.26.phase-3-enterprise-data-grouped-png/`
- `export_files/17.05.26.phase-3-enterprise-data-grouped.xlsx`
- `export_files/31.05.26.phase-3-enterprise-data-grouped.docx`
- `export_files/31.05.26.phase-3-enterprise-data-grouped.xlsx`
- `portal_outputs/PHASE_2_SAVE_PRINT/`
- `portal_outputs/PHASE_3_SUBMIT_APPROVAL/`

### Upload / evidence

- `evidence/raw/`
- nhieu file batch trong `data/input/` co tham chieu du lieu van hanh that

## 3. Cac file docs/config can scrub tay truoc khi public

Nhung file sau khong phai secret auth, nhung dang lo:

- duong dan `runtime/...`
- ten workbook van hanh that
- `portal_outputs`
- `data/business_violation.sqlite`
- IP noi bo `10.1.242.163`
- username van hanh `vuql_hcm1`

Uu tien scrub:

- [HANDOFF.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/HANDOFF.md)
- [PROJECT_SINGLE_SOURCE_OF_TRUTH.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_SINGLE_SOURCE_OF_TRUTH.md)
- [PROJECT_RULE_CHANGELOG.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_RULE_CHANGELOG.md)
- [README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/README.md)
- [config/CONFIG_GUIDE.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/CONFIG_GUIDE.md)
- [config/portal/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/portal/README.md)
- [data/input/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/data/input/README.md)
- [data/input/WORKFLOW/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/data/input/WORKFLOW/README.md)

## 4. Co the giu lai trong repo public

Nen giu:

- source code `.py`, `.mjs`, `.bat`
- `requirements*.txt`
- `sqlite_schema.sql`, `supabase_schema.sql`
- `config/*.template.*`
- `config/*.json` public-safe
- launcher user-facing
- docs da scrub

## 5. Nhan dinh hien tai

Repo hien tai chua san sang de public ngay.

Ly do chinh:

- con file secret private that
- con DB local that
- con workbook van hanh that
- con output/export/runtime artifact that
- con tai lieu ghi ro IP noi bo, username van hanh, va duong dan artifact that

## 6. Thu tu cleanup de xuat

1. Dua `config/private.secrets.env` ra ngoai repo
2. Dua `data/business_violation.sqlite` ra ngoai repo
3. Dua `runtime/`, `backups/`, `portal_outputs/`, `export_files/` ra ngoai repo
4. Dua workbook that trong `data/INPUT_USER/` ra ngoai repo
5. Rà tay `HANDOFF.md`, `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`, `PROJECT_RULE_CHANGELOG.md`, `README.md`
6. Chay lai `PUBLIC_RELEASE_CHECK.bat`

## 7. Boundaries

File nay la bao cao quet.

- khong xoa file
- khong doi source code core
- khong doi flow chay bot
