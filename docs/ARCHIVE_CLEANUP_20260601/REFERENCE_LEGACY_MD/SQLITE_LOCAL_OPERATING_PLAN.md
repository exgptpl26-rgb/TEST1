# SQLite Local Operating Plan

Tai lieu nay la ke hoach moi cua project sau khi doi dich den chinh tu Supabase sang SQLite cuc bo.

Quyet dinh hien tai:

```text
Portal = source of truth
Python = workflow engine
SQLite local = operational database chinh
DB Browser = cong cu quan ly/kiem tra thu cong
Supabase = phuong an du phong/migration sau nay
```

Nhung rule cu van giu nguyen:

- trace log
- checkpoint
- fallback
- backup
- BOT COLLECTOR
- mini progress monitor
- ROOT -> BRANCH -> LEAF
- export sach de migrate sang database khac

## 0. Comment guide line

Doc file nay theo mo hinh:

```text
ROOT: SQLite local operating plan

BRANCH: tung lane van hanh
- Flow moi
- OneDrive operating rule
- ROOT -> BRANCH -> LEAF cho SQLite
- Phase plan
- Supabase fallback role
- DB Browser usage
- Next implementation steps

LEAF: tung doi tuong can thao tac
- table
- view
- field
- row
- cell
- write mode
- backup/export action
```

Cach hieu nhanh:

- `ROOT` = ke hoach tong cho dich den SQLite
- `BRANCH` = moi cum nghiep vu/van hanh
- `LEAF` = tung thanh phan ky thuat can sua, quan tri, hoac doi chieu

Input -> Process -> Output:

| Muc | Input lay tu dau | Process o dau | Output do sang dau |
|---|---|---|---|
| Intake data | MD / Excel / portal / API / manual | Python ingest + validate | normalized runtime payload |
| Portal result | portal search/detail/submit | normalize + trace + checkpoint | SQLite tables |
| SQLite write mode | `append` / `current_state` | sqlite adapter + sync worker | lich su hoac snapshot moi nhat |
| Review/export | SQLite DB | DB Browser / export suite / backup | CSV / JSONL / XLSX / migration package |

---

## 1. Flow moi

```text
Input MD/Excel/Portal/API
-> Python ingest
-> validate + backup
-> portal lookup/submit theo click flow cu
-> normalize
-> write SQLite local
-> quan ly bang DB Browser
-> export csv/jsonl/xlsx
-> migrate sang Supabase khi co nhu cau
```

Mermaid:

```mermaid
flowchart TD
    A["Input da nguon"] --> B["Python workflow"]
    B --> C["Validate + backup"]
    C --> D["Portal lookup/submit"]
    D --> E["Normalize portal data"]
    E --> F["SQLite local DB"]
    F --> G["DB Browser review"]
    G --> H["Export clean package"]
    H --> I{"Can cloud database?"}
    I -- "Chua can" --> F
    I -- "Can sau nay" --> J["Migrate to Supabase/Postgres"]
```

---

## 2. OneDrive operating rule

Co the dat project va file SQLite tren OneDrive, nhung phai chay theo rule:

- Phu hop cho 1 nguoi dung, 1 may chinh, lookup doanh nghiep va quan ly bang DB Browser.
- Khong mo DB Browser de sua DB cung luc Python dang ghi.
- Khong chay 2 worker ghi vao cung 1 file `.sqlite` cung luc.
- Bat `WAL mode` de ghi on dinh hon.
- Moi lan chay lon nen tao backup truoc.
- File PDF/binary khong dua vao DB; chi luu metadata, path, hash.
- Neu OneDrive bao conflict hoac sync cham, chuyen active DB ra thu muc local ngoai OneDrive, sau do export/backup ve OneDrive.

Khuyen nghi mac dinh:

```text
Active DB: data/business_violation.sqlite
Backup DB: backups/sqlite/
Clean export: backups/scheduled/
```

Fallback khi OneDrive co van de:

```text
Active DB: C:/AIAGENT_DATA/business_violation.sqlite
OneDrive: chi luu backup/export
```

---

## 3. ROOT -> BRANCH -> LEAF cho SQLite

```text
ROOT: SQLite local database
|
|-- BRANCH: Enterprise identity
|   |-- LEAF: companies
|   |-- LEAF: company_portal_profiles
|   `-- LEAF: company_portal_detail_nodes
|
|-- BRANCH: Input and batch
|   |-- LEAF: workflow_documents
|   |-- LEAF: batch_jobs
|   `-- LEAF: batch_items
|
|-- BRANCH: Portal operation
|   |-- LEAF: portal_actions
|   |-- LEAF: portal_action_logs
|   |-- LEAF: portal_snapshots
|   `-- LEAF: portal_evidence_uploads
|
|-- BRANCH: Business history
|   `-- LEAF: enterprise_history_logs
|
|-- BRANCH: Safety and recovery
|   |-- LEAF: workflow_checkpoints
|   `-- LEAF: dead_letters
|
`-- BRANCH: Export and migration
    `-- LEAF: export_runs
```

Lineage fields bat buoc:

| Field | Meaning |
|---|---|
| `lineage_level` | `root`, `branch`, hoac `leaf` |
| `root_ref` | khoa cha cao nhat, uu tien `BHS-<ma_so_dn>` cho ho so doanh nghiep |
| `parent_ref` | khoa cha truc tiep cua record |
| `lineage_path` | duong dan truy vet, vi du `bia_ho_so/BHS-0302957250/portal_action/12/log/99` |

---

## 4. Phase plan moi

| Phase | Ten de nho | Dich den moi | Ghi chu |
|---|---|---|---|
| Phase 0 | Ban do tong quan | Markdown docs | Supabase docs giu lai lam tri thuc du phong |
| Phase 1 | Bia ho so + Noi dung ho so | `sqlite_schema.sql` | Thiet ke bang SQLite local truoc |
| Phase 2 | Phieu tiep nhan dau vao | `batch_jobs`, `batch_items`, `workflow_documents` | Input MD/Excel/API/manual van giu |
| Phase 3 | Cua so tra cuu portal | `companies`, `company_portal_profiles`, `company_portal_detail_nodes`, `portal_actions`, logs | Click flow giu nguyen, sau click detail thi scroll/scrape full branch |
| Phase 4 | Ban quan tri nghiep vu | DB Browser + API local | Review/retry/approve bang SQLite |
| Phase 5 | Quay nop ho so online | `portal_actions`, `portal_evidence_uploads` | Upload PDF chi luu metadata/hash/path |
| Phase 6 | Phong dieu hanh | exports + monitor + collector | Bao cao, backup, migrate khi can |

---

## 5. Supabase fallback role

Supabase khong bi loai bo. Vai tro moi:

- backup cloud khi can
- database nhieu nguoi dung khi can team access
- API realtime khi can dashboard web
- migration target khi SQLite local da on dinh

Rule:

```text
Khong thiet ke Supabase tiep neu chua can.
Moi schema SQLite van phai migration-ready de sau nay day len Supabase/Postgres.
```

---

## 6. DB Browser usage

DB Browser dung cho:

- xem bang doanh nghiep
- loc theo `ma_so_dn`
- xem history log
- review portal action
- doi soat dead letter
- export CSV/XLSX thu cong khi can

Rule khi mo DB Browser:

- chi mo de xem khi Python dang chay
- neu can sua tay, dung worker truoc
- sau khi sua tay, ghi checkpoint `manual_db_browser_update`
- khong sua truc tiep lineage fields neu khong ro cha-con-chau

---

## 7. Next implementation steps

1. Done: Tao DB tu [sqlite_schema.sql](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/sqlite_schema.sql).
2. Done: Tao Python SQLite adapter dung `sqlite3`, bat `foreign_keys`, `WAL`, `busy_timeout`.
3. Done: Doi worker lookup ghi vao SQLite va van xuat `sqlite_ready_profiles.csv`.
4. Done: Tao backup job cho file `.sqlite` va export `csv/jsonl`.
5. Done: Tao small-run runner `run_portal_small_lookup.bat` va review runner `run_sqlite_review.bat`.
6. Next: Dien 3-5 ma_so_dn vao `data/input/small_lookup.csv`, chay small run, review bang `companies`, `portal_actions`, `workflow_checkpoints` bang DB Browser.
7. Later: Giu Supabase schema/doc nhu phuong an migrate sau.
