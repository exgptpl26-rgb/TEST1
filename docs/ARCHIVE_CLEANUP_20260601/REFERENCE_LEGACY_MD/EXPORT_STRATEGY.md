# Export Strategy

Tai lieu nay chot bang chien luoc export:

```text
SQLite table / future Supabase table
-> dinh dang file phu hop
-> muc dich su dung
-> uu tien migration hay report
```

Rule nen tang da duoc ke thua tu:

- [BACKUP_AND_DATA_PORTABILITY_RULES.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/BACKUP_AND_DATA_PORTABILITY_RULES.md)

Nguyen tac tong:

- `migration / backup sach` uu tien `csv + json/jsonl`
- `report / van hanh` co the dung `xlsx`, `docx`, `pptx`
- `docx` va `pptx` khong phai goi migration chinh
- `pdf`, `image`, `video` khong di theo goi backup data-only mac dinh
- SQLite local la dich van hanh chinh hien tai
- Supabase/Postgres la dich migration/du phong sau nay
- `raw-first`: moi export package nen giu duoc lop raw neu bang do co raw payload/text/history
- `lean canonical`: csv/xlsx/view nen uu tien lop field gon, on dinh, de query va chuyen DB
- `bilingual display`: neu xuat cho user doc, co the hien thi `English | Vietnamese`; nhung key ky thuat van nen giu on dinh

12. User-facing export phai co 2 mode ro rang: `new` va `append`
   - `new` = xuat file moi cho 1 run_ref, khong ghi de file user-facing cu
   - `append` = khong noi row truc tiep vao file `.xlsx` cu; thay vao do rebuild workbook tu SQLite latest state de giu format/grouping on dinh
   - ca 2 mode deu phai giu cac row cung `Ma so doanh nghiep` nam lien nhau tren moi business sheet
   - neu ten file `new` bi trung, sinh sibling file moi thay vi de ghi de
   - `append` nen uu tien ten canonical grouped workbook de user tiep tuc theo doi cung 1 file tich luy

13. Filter tren Excel phai dung co che `filter-preserve-format`
   - tat ca sheet user-facing deu phai co header filter cho moi cot
   - filter duoc gan sau khi workbook da render xong
   - khong dung co che lam thay doi alternating fill, top border, freeze panes, hoac grouped styling da chot
   - khi can review trace, log them `filter_ref` theo tung sheet

---

## 1. Bang chien luoc export tong hop

| SQLite/Supabase table / nhom du lieu | Dinh dang uu tien | Dinh dang phu | Muc dich su dung | Uu tien chinh |
|---|---|---|---|---|
| `companies` | `csv`, `jsonl` | `xlsx` | identity doanh nghiep, doi soat, migration, report bang bieu | Migration |
| `company_portal_profiles` | `jsonl`, `csv` | `xlsx` | mirror profile portal, data sync, doi soat, migration | Migration |
| `company_portal_detail_nodes` | `jsonl`, `csv` | `xlsx` | cay BHS detail sau click, expand/collapse theo ROOT/BRANCH/LEAF | Migration |
| `company_portal_detail_facts` | `csv`, `jsonl` | `xlsx sheet` | query field/value cho SQL va thong ke | Migration |
| `company_portal_table_cells` | `csv`, `jsonl` | `xlsx sheet` | query tung o bang portal theo row/column | Migration |
| `v_bhs_roots` | `csv`, `jsonl` | `xlsx sheet` | sheet review BHS root, loc/sort danh sach doanh nghiep | Operations |
| `v_bhs_detail_fields` | `csv`, `jsonl` | `xlsx sheet` | sheet field chi tiet dang label/value de filter/sort | Operations |
| `v_bhs_detail_table_rows` | `csv`, `jsonl` | `xlsx sheet` | sheet cac row scrape tu bang portal | Operations |
| `v_bhs_detail_tree` | `jsonl`, `csv` | `xlsx sheet` | sheet cay ROOT/BRANCH/LEAF day du | Operations |
| `enterprise_history_logs` | `jsonl` | `csv`, `xlsx` | history log, event timeline, audit, migration | Migration |
| `workflow_documents` metadata | `jsonl`, `csv` | `xlsx` | metadata file nguon, doi soat file, migration | Migration |
| `batch_jobs` | `csv`, `jsonl` | `xlsx` | thong ke lan chay, van hanh queue, migration | Migration |
| `batch_items` | `jsonl`, `csv` | `xlsx` | raw/normalized intake rows, debug, migration | Migration |
| `portal_actions` | `jsonl`, `csv` | `xlsx` | queue submit/lookup, governance, retry, migration | Migration |
| `portal_evidence_uploads` metadata | `jsonl`, `csv` | `xlsx` | theo doi metadata file upload, retention, migration | Migration |
| `portal_action_logs` | `jsonl` | `csv` | trace ky thuat, debug, forensic review | Technical |
| `portal_snapshots` metadata | `jsonl`, `csv` | `xlsx` | metadata screenshot/html/trace, doi soat, migration metadata | Migration |
| `workflow_checkpoints` | `jsonl`, `csv` | `xlsx` | moc tien do workflow, audit, migration | Migration |
| `dead_letters` | `jsonl`, `csv` | `xlsx` | loi can xu ly lai, retry backlog, migration | Migration |
| `violations` | `csv`, `jsonl` | `xlsx`, `docx` | nghiep vu vi pham noi bo, report, migration | Migration |
| `audit_logs`, `audit_violations` | `jsonl` | `csv` | audit thay doi du lieu, forensic, migration | Technical |
| `checkpoints` snapshot nghiep vu cu | `jsonl`, `csv` | `xlsx` | doi soat snapshot cu, migration | Migration |

### 1.1. Rule ROOT -> BRANCH -> LEAF cho export

Khi xuat du lieu de migration, phai xac dinh ro quan he cha-con-chau:

- `ROOT` (cha): du lieu dinh danh goc, thuong la `companies`
- `BRANCH` (con): du lieu nghiep vu phat sinh tu ROOT, vi du `portal_actions`, `workflow_documents`, `batch_items`
- `LEAF` (chau): log/snapshot/history/evidence gan voi BRANCH, vi du `portal_action_logs`, `portal_snapshots`, `enterprise_history_logs`, `portal_evidence_uploads`

Moi record trong goi export nen co toi thieu 4 truong lineage:

- `lineage_level` (`root|branch|leaf`)
- `root_ref`
- `parent_ref`
- `lineage_path`

Bang mapping nhanh:

| Nhom bang | Lineage level | root_ref | parent_ref |
|---|---|---|---|
| `companies`, `company_portal_profiles` | `root` | `company_id`/`ma_so_dn` | `null` hoac `company_id` |
| `company_portal_detail_nodes` | `root/branch/leaf` | `BHS-<ma_so_dn>` | `lineage_path` cua node cha |
| `company_portal_detail_facts` | `leaf query` | `BHS-<ma_so_dn>` | `lineage_path` cua fact cha |
| `company_portal_table_cells` | `leaf query` | `BHS-<ma_so_dn>` | `lineage_path` cua table cha |
| `portal_actions`, `workflow_documents`, `batch_items` | `branch` | `company_id` | `company_id` |
| `portal_action_logs`, `portal_snapshots`, `enterprise_history_logs`, `portal_evidence_uploads` | `leaf` | `company_id` | `portal_action_id` hoac `batch_item_id` |

---

## 2. Chien luoc theo muc dich

### 2.1. Muc dich A - Backup sach de migration

Dinh dang uu tien:

- `csv`
- `json`
- `jsonl`

Dung cho:

- chuyen sang PostgreSQL khac
- chuyen sang MySQL / SQL Server
- nap vao data warehouse
- ETL sang he thong moi

Bang nen xuat:

- `companies`
- `company_portal_profiles`
- `enterprise_history_logs`
- `portal_actions`
- `workflow_checkpoints`
- `dead_letters`
- `batch_jobs`
- `batch_items`

Khuyen nghi:

- `csv` cho bang du lieu phang
- `jsonl` cho bang co `jsonb`, history, payload, raw/normalized
- neu co ca raw va canonical, nen xuat song song:
  - `*.jsonl` cho raw/flexible payload
  - `*.csv` hoac `*.xlsx` cho canonical/filterable fields

### 2.2. Muc dich B - Van hanh va doi soat

Dinh dang uu tien:

- `xlsx`
- `csv`

Dung cho:

- user can mo bang tren Excel
- doi soat danh sach doanh nghiep
- xem queue action
- theo doi dead letters

Bang nen xuat:

- `companies`
- `portal_actions`
- `dead_letters`
- `workflow_checkpoints`
- `batch_jobs`

### 2.3. Muc dich C - Bao cao de doc

Dinh dang uu tien:

- `docx`
- `pptx`
- `xlsx`

Dung cho:

- bao cao tong hop
- bien ban nghiep vu
- slide trinh bay
- dashboard pack cho cap quan ly

Nguon du lieu nen lay tu:

- `companies`
- `company_portal_profiles`
- `enterprise_history_logs`
- `portal_actions`
- `workflow_checkpoints`

Luu y:

- `docx` va `pptx` la lop tong hop sau khi da co export data-only
- khong dung `docx/pptx` lam nguon de import tro lai he thong

---

## 3. Goi y dinh dang theo tung bang

### 3.1. `companies`

- `csv`
  dung cho migration nhanh va clean import
- `jsonl`
  dung khi can giu them metadata rong hon
- `xlsx`
  dung cho user doi soat bang doanh nghiep

### 3.2. `company_portal_profiles`

- `jsonl`
  uu tien cao nhat vi co `raw_data`, `normalized_data`, `legal_representative_data`
- `csv`
  dung khi flatten field can thiet
- `xlsx`
  dung cho user xem profile tong hop

### 3.3. `enterprise_history_logs`

- `jsonl`
  uu tien cao nhat vi event co cau truc phuc tap
- `csv`
  dung cho timeline da flatten
- `xlsx`
  dung cho doi soat theo thang/doanh nghiep

### 3.4. `portal_actions`

- `jsonl`
  uu tien cao nhat vi co `payload`, `submit_result`, `verification_data`
- `csv`
  dung cho queue va governance report
- `xlsx`
  dung cho user van hanh xem danh sach action

### 3.5. `workflow_checkpoints`

- `csv`
  phu hop vi cau truc kha phang
- `jsonl`
  dung khi can giu `state_data`
- `xlsx`
  dung cho van hanh theo doi tien do

### 3.6. `dead_letters`

- `jsonl`
  uu tien vi `payload` va `last_error` co the dai
- `csv`
  dung cho retry backlog
- `xlsx`
  dung cho nguoi dung review lai

### 3.7. `portal_action_logs`

- `jsonl`
  uu tien cao nhat
- `csv`
  chi dung cho bang tong hop log ngan

Luu y:

- bang nay nghien ve debug ky thuat
- khong can uu tien `xlsx/docx/pptx`

### 3.8. `portal_evidence_uploads`

- `jsonl`
  de giu metadata phong phu
- `csv`
  de doi soat retention
- `xlsx`
  de user xem danh sach file upload

Luu y:

- chi export metadata
- khong export file binary trong goi backup data-only

### 3.9. `workflow_documents`

- `jsonl`
  de giu metadata file nguon
- `csv`
  de doi soat danh sach file
- `xlsx`
  de user xem inventory file

Luu y:

- chi export metadata
- khong kem file binary mac dinh

---

## 4. Bang chon dinh dang nhanh

| Nhu cau | Dinh dang nen dung |
|---|---|
| Chuyen database | `csv`, `jsonl` |
| ETL / data warehouse | `jsonl`, `csv` |
| Doi soat bang du lieu | `xlsx`, `csv` |
| Log ky thuat | `jsonl` |
| Bao cao de doc | `docx`, `xlsx` |
| Slide trinh bay | `pptx` |

---

## 5. Export package de xuat theo muc dich

### 5.1. Weekly operational export

```text
weekly/
├── manifest.json
├── companies.jsonl
├── company_portal_profiles.jsonl
├── enterprise_history_logs.jsonl
├── portal_actions.jsonl
├── workflow_checkpoints.csv
├── dead_letters.jsonl
└── operations.xlsx
```

### 5.2. Monthly migration package

```text
monthly/
├── manifest.json
├── schema_version.json
├── companies.csv
├── company_portal_profiles.jsonl
├── enterprise_history_logs.jsonl
├── portal_actions.jsonl
├── workflow_checkpoints.csv
└── dead_letters.jsonl
```

### 5.3. User report package

```text
report/
├── enterprise_summary.xlsx
├── governance_status.xlsx
├── monthly_summary.docx
└── executive_brief.pptx
```

---

## 6. Rule bat buoc khi sau nay viet export job

1. Moi export job phai khai bao `purpose`
   - `migration`
   - `backup`
   - `operations`
   - `report`

2. Neu `purpose=migration`
   - uu tien `csv/json/jsonl`
   - khong dung `docx/pptx` lam output chinh

3. Neu bang co nhieu `jsonb`
   - uu tien `jsonl`

4. Neu user can doc bang bang Office
   - them `xlsx` la lop phu

5. Metadata file va evidence
   - chi export metadata
   - khong export binary mac dinh

6. Lineage cha-con-chau la bat buoc
   - moi dataset phai co `lineage_level`, `root_ref`, `parent_ref`, `lineage_path`
   - khong dong nhat lineage => khong duoc coi la migration-ready

7. Raw-first la bat buoc cho data portability
   - neu bang co `raw_json`, `raw_data`, `payload`, `history`, nen uu tien them ban `jsonl`
   - khong duoc chi xuat ban da bien doi ma bo mat dau vao goc

8. Canonical output phai lean
   - ten cot xuat cho query/migration nen gon, on dinh, uu tien key ky thuat tieng Anh
   - nhan nghiep vu tieng Viet co the de o cot display/ghi chu, khong dung lam khoa ky thuat duy nhat

9. User-facing export folder + naming phai co chuan co dinh
   - tat ca file xuat de user mo/xem phai dua vao `export_files/`
   - ten file phai theo mau `DD.MM.YY.<content-or-phase>.ext`
   - phan `<content-or-phase>` nen dung ASCII kebab-case on dinh, vi du:
     - `15.05.26.phase-3-portal-bulk-lookup-export-preview.xlsx`
      - `15.05.26.sqlite-production-review.md`
   - canonical user-facing workbook example hien tai = `15.05.26.phase-3-enterprise-data-grouped.xlsx`
   - khong de user-facing export file nam rac o `runtime/`, tru khi do la artifact ky thuat noi bo

10. Default user-facing export phai la `enterprise-only`
   - uu tien workbook chi gom sheet du lieu doanh nghiep va cac bang portal nghiep vu
   - khong tron `collector`, `runtime summary`, `tree raw`, `trace log`, hoac artifact ky thuat neu user khong yeu cau
   - chi xuat goi ky thuat day du khi user noi ro can review/debug/audit technical

11. Phan tach doanh nghiep trong user-facing workbook phai dung `format group`, khong dung dong trong
   - van giu moi row lien tuc de user filter/sort bang Excel
   - moi khi doi `Mã số doanh nghiệp` thi nen co top border dam hon o dong dau nhom
   - nen co alternating group fill nhe de user nhin nhanh cac khoi doanh nghiep co nhieu dong canh bao/vi pham
   - day la format chuan da duoc chot cho project hien tai
   - nen giu freeze header row va cac cot khoa de user de review/filter

---

## 7. Ket luan

Noi ngan gon:

```text
Bang phang -> csv
Bang co json/raw/history -> jsonl
Bang review nhu sheet -> SQLite view + csv/xlsx sheet
Bang cho user doc -> xlsx
Bao cao van ban -> docx
Slide tong hop -> pptx
```

Va rule quan trong nhat van la:

```text
Migration truoc het phai de bang csv/json/jsonl.
Office 365 la lop ho tro cho nguoi dung doc va van hanh.
Raw data phai con, canonical data phai gon, va display label khong duoc khoa chat vao 1 ngon ngu.
```
