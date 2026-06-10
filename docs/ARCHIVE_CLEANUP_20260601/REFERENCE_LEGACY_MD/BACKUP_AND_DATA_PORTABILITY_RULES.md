# Backup And Data Portability Rules

Tai lieu nay chot rule van hanh bat buoc cho backup, retention va migration.

## 1. Rule tong

He thong phai luon dam bao:

- du lieu sach
- de migrate sang co so du lieu khac
- khong bi phu thuoc vao file binary de giu nghiep vu cot loi
- backup dinh ky chi tap trung vao du lieu nghiep vu va history log

Rule tong quat:

```text
Thong tin nghiep vu va history log = phai backup dinh ky
PDF/file binary = tuy chon giu hoac xoa theo retention rule
Backup migration = khong bao gom file
Portable package = khong bao gom secret that, chi bao gom config template
```

## 2. Nguyen tac source of truth va migration

- Portal van la `source of truth` cho profile, submit va history.
- SQLite local la `operational layer` chinh trong phase hien tai.
- Supabase/Postgres la phuong an du phong hoac migration target sau nay.
- Backup migration khong nham thay the portal, ma nham giu bo du lieu van hanh sach de chuyen doi he thong khi can.

Muc tieu cua backup migration:

1. Co bo du lieu thuan text/json/csv de nhap vao database moi.
2. Tach rieng du lieu nghiep vu voi file binary.
3. Han che field du thua, field tam, field phu thuoc UI.
4. Giu du metadata de doi soat va reconstruct khi can.
5. Giua cac case nghiep vu (`found/not_found/needs_review`) phai giu schema profile dong nhat de khong vo ETL khi import sang SQLite, Supabase hoac DB khac.
6. Moi goi export migration phai co lineage `ROOT -> BRANCH -> LEAF` de xac dinh du lieu cha-con-chau khi nhap sang he thong moi.

Rule bo sung cho worker lookup:

- Luon xuat `sqlite_ready_profiles.csv` lam lop du lieu chuan de nap lai SQLite/DB Browser.
- Co the giu them `supabase_ready_profiles.csv` lam alias migration neu can day len Supabase/Postgres sau nay.
- Moi dong ket qua phai co `storage_profile` (ke ca loi/khong tim thay).

Rule portable package:

- truoc khi dong goi portable phai chay backup
- bundle khong duoc kem `config/database.env`, `config/portal.env`, `config/sqlite.env` that
- bundle chi duoc kem:
  - `config/database.template.env`
  - `config/portal.template.env`
  - `config/sqlite.template.env`
- bundle nen co `portable_seed_backup`
- may dich cai bang `setup_portable.bat`

Rule OneDrive + SQLite:

- Co the luu file `.sqlite` trong OneDrive khi chi co 1 worker ghi tai mot thoi diem.
- Khong mo DB Browser de sua DB khi Python dang ghi.
- Backup truoc moi batch lon.
- Neu OneDrive bao conflict, lock, hoac sync cham: chuyen active DB ra thu muc local ngoai OneDrive va chi export/backup ve OneDrive.

Rule lineage bat buoc:

- `lineage_level`: `root` | `branch` | `leaf`
- `root_ref`: khoa cha cap cao nhat (vi du `company_id` hoac `ma_so_dn`)
- `parent_ref`: khoa cap cha truc tiep (branch tro ve root, leaf tro ve branch)
- `lineage_path`: duong dan quan he (vi du `company/{ma_so_dn}/action/{portal_action_id}/log/{id}`)

## 2.1. Rule export dinh dang Office 365 va file trao doi

He thong duoc phep xuat cac dinh dang sau:

- `csv`
- `tsv`
- `json`
- `jsonl`
- `xlsx`
- `docx`
- `pptx`

Chia thanh 2 nhom:

### Nhom A. Data-only export

Dung cho:

- backup sach
- migration
- doi soat
- nap vao database/data warehouse he thong moi

Dinh dang uu tien:

- `csv`
- `json`
- `jsonl`
- `tsv`
- `xlsx` neu nguoi dung can xem bang du lieu bang Excel

Rule:

- day la nhom export uu tien cao nhat
- phai khong chua file binary
- phai doc lap voi storage cu
- phai de parse lai bang Python/ETL/database khac

### Nhom B. Report/user-facing export

Dung cho:

- bao cao cho nguoi dung
- trinh bay noi bo
- bien ban nghiep vu
- tai lieu tong hop de doc

Dinh dang duoc phep:

- `xlsx`
- `docx`
- `pptx`

Rule:

- nhom nay phuc vu con nguoi doc
- khong duoc xem la goi backup migration chinh
- neu can tai tao he thong moi, van uu tien `csv/json/jsonl`

### Rule uu tien dinh dang

```text
Migration / backup sach -> uu tien csv + json/jsonl
Van hanh bang bieu -> uu tien xlsx
Bien ban / mo ta nghiep vu -> uu tien docx
Slide tong hop / trinh bay -> uu tien pptx
```

## 3. Rule doi voi PDF va file tren Supabase

PDF/evidence upload khong phai luc nao cung phai giu lau dai.

Rule:

- `portal_evidence_uploads` van luu metadata cua file.
- File binary trong storage co the:
  - giu lai
  - archive
  - xoa
- Quyet dinh giu/xoa la `tuy chon retention`, khong duoc lam mat metadata nghiep vu.

Toi thieu phai giu duoc:

- `portal_action_id`
- `workflow_document_id`
- `company_id`
- `evidence_type`
- `file_hash`
- `portal_file_name`
- `upload_status`
- `portal_response`
- `uploaded_at`
- `verified_at`
- `last_error`

Neu xoa file binary, van phai giu:

- hash file
- ten file
- trang thai upload
- dau vet action lien quan
- checkpoint va trace log

## 4. Rule backup dinh ky

### 4.1. Backup hang tuan

Muc tieu:

- backup operational data gan nhat
- phuc vu doi soat, rollback logic, doi chieu nghiep vu

Noi dung:

- `companies`
- `company_portal_profiles`
- `enterprise_history_logs`
- `workflow_documents` chi lay metadata, khong lay binary
- `batch_jobs`
- `batch_items`
- `portal_actions`
- `portal_evidence_uploads` chi lay metadata, khong lay binary
- `portal_action_logs`
- `portal_snapshots` chi lay metadata/path, khong copy binary
- `workflow_checkpoints`
- `dead_letters`

### 4.2. Backup hang thang

Muc tieu:

- tao bo du lieu sach de migration
- de chuyen sang PostgreSQL khac, MySQL, SQL Server, warehouse, hoac data lake

Noi dung uu tien:

- `companies`
- `company_portal_profiles`
- `enterprise_history_logs`
- `portal_actions`
- `workflow_checkpoints`
- `dead_letters`

Khuyen nghi:

- xuat `jsonl`, `json`, hoac `csv`
- co the xuat them `xlsx` neu can ban de doc cho user
- moi bang 1 file rieng
- co them `manifest.json`
- co `schema_version`
- co `exported_at`
- co row count

### 4.3. Backup hang quy

Muc tieu:

- chot 1 moc backup migration sach de luu lau dai
- san sang cho truong hop doi he thong, doi database, hoac phuc hoi sau su co lon

Noi dung uu tien:

- tat ca goi monthly clean-data quan trong nhat cua quy
- `companies`
- `company_portal_profiles`
- `enterprise_history_logs`
- `portal_actions`
- `workflow_checkpoints`
- `dead_letters`
- `manifest.json`
- `schema_version.json`
- `data_dictionary` hoac tai lieu mapping neu co

Rule thuc thi:

- quarterly backup phai tach rieng thanh 1 goi `migration-ready`
- uu tien `csv` + `jsonl` + `json`
- co summary ve row count, field count, va lineage level `root -> branch -> leaf`
- co checksum hoac hash cho tung file data-only export
- khong bao gom PDF/file binary trong goi quarterly clean-data mac dinh

## 5. Rule "backup khong bao gom file"

Backup migration hang tuan/hang thang mac dinh:

- khong export PDF
- khong export image binary
- khong export video binary
- khong export html binary dump full-size neu khong can
- khong xem `docx`/`pptx` la goi migration chinh

Chi giu:

- metadata
- path
- hash/checksum
- portal response
- checkpoint
- trace ref

Dieu nay giup:

- giam dung luong
- de chuyen doi DB
- du lieu sach hon
- tranh le thuoc storage cu

Neu co xuat `xlsx`, `docx`, `pptx`:

- chi xem la lop phu de doc/bao cao
- khong thay the goi `csv/json/jsonl`

## 6. Rule du lieu sach

De du lieu de migrate, can ap dung:

1. Key chuan hoa
   - snake_case
   - field date/time ro rang
2. Khong tron binary vao bang nghiep vu
3. Field raw va normalized phai tach ro
4. Co the xuat theo bang doc lap
5. Co hash/idempotency key cho event quan trong
6. Co mapping ro giua field portal va field Supabase

## 7. Bang uu tien giu lai khi migrate

| Nhom du lieu | Bat buoc giu | Ghi chu |
|---|---|---|
| Identity doanh nghiep | Co | `companies` |
| Profile portal mirror | Co | `company_portal_profiles` |
| History log doanh nghiep | Co | `enterprise_history_logs` |
| Workflow va queue | Co | `batch_jobs`, `batch_items`, `portal_actions` |
| Checkpoint | Co | `workflow_checkpoints` |
| Dead letter | Co | de review lai sau migration |
| Evidence metadata | Co | `portal_evidence_uploads`, `portal_snapshots` metadata |
| File binary | Khong bat buoc | tuy retention va nhu cau phap ly/nghiep vu |

## 8. Export package de xuat

```text
backups/
└── scheduled/
    └── 2026-05/
        ├── weekly-2026-05-01/
        │   ├── manifest.json
        │   ├── companies.jsonl
        │   ├── company_portal_profiles.jsonl
        │   ├── enterprise_history_logs.jsonl
        │   ├── portal_actions.jsonl
        │   ├── workflow_checkpoints.jsonl
        │   └── ...
        └── monthly-2026-05/
            ├── manifest.json
            ├── schema_version.json
            ├── companies.csv
            ├── company_portal_profiles.csv
            ├── enterprise_history_logs.csv
            ├── portal_actions.csv
            ├── workflow_checkpoints.csv
            ├── companies.xlsx
            └── summary.docx
        └── quarterly-2026-Q2/
            ├── manifest.json
            ├── schema_version.json
            ├── companies.csv
            ├── company_portal_profiles.csv
            ├── enterprise_history_logs.jsonl
            ├── portal_actions.jsonl
            ├── workflow_checkpoints.csv
            └── migration-summary.md
```

## 9. Rule cho worker va automation sau nay

Moi worker/backfill/backup job sau nay phai tuan thu:

- khong coi file binary la du lieu cot loi de migration
- luon co che do export "data only"
- metadata file phai ton tai du file con hay da xoa
- backup hang tuan/hang thang/hang quy phai uu tien data clean package
- neu export Office 365 thi phai tach ro:
  - `xlsx` co the thuoc data-only hoac report
  - `docx` va `pptx` chi thuoc lop report/presentation
- moi job export phai biet ro `muc dich = migration` hay `muc dich = report`

## 10. Ket luan

Rule bat buoc tu nay:

```text
1. PDF/file tren Supabase la tuy chon giu hay xoa theo retention.
2. Backup hang tuan/hang thang/hang quy phai uu tien du lieu nghiep vu + history log.
3. Backup migration mac dinh khong bao gom file.
4. He thong duoc phep xuat csv/xlsx/docx/pptx/json/jsonl, nhung migration van uu tien csv + json/jsonl.
5. Moi thiet ke phai huong toi du lieu sach va de chuyen doi database.
```
