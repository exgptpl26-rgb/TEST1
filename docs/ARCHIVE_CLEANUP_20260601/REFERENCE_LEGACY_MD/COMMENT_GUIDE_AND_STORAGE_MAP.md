# Comment Guide And Storage Map

Tai lieu nay dung de huong dan user:

- phase nao la gi
- sua file nao khi muon thay doi
- tung muc luu tru co y nghia gi
- muc nao la source of truth
- muc nao chi la metadata, trace, backup, hoac evidence

Muc tieu:

```text
doc 1 file -> biet dang o phase nao
doc 1 dong -> biet sua file nao
doc 1 bang -> biet luu gi, khong luu gi
```

---

## 1. Rule doc va sua

### 1.1. Doc nhu the nao

- `Phase` = muc viec lon
- `Storage item` = noi luu du lieu cu the
- `Edit here` = file can sua khi thay doi logic
- `Do not edit here` = khong sua truc tiep neu chi la file ghi chu

### 1.2. Rule nhat quan

- Portal la `source of truth`
- SQLite local la `primary operational layer`
- Supabase/Postgres la `fallback migration layer`
- Python la `workflow engine`
- File binary/evidence co the giu hoac xoa theo retention
- Tat ca intake va scrape phai `giu raw truoc`, sau do moi tach lop `lean canonical`
- Code/schema/query uu tien key ky thuat tieng Anh on dinh; nhan tieng Viet dung cho user-facing context
- Data backup/migration phai uu tien du lieu sach, khong kèm binary

---

## 2. Phase guide cho user

User-facing 2-phase model:

| User-facing phase | User hieu don gian | Du lieu di ve dau |
|---|---|---|
| Phase 1 - `Lay thong tin (moi nhat)` | Tra cuu, mo detail, sap xep du lieu, cap nhat trang thai moi nhat | `companies`, `company_portal_profiles`, `company_portal_detail_nodes`, `company_portal_detail_facts`, `company_portal_table_cells` |
| Phase 2 - `Trinh ho so online` | Tao moi / xoa / submit / approval / verify tren portal | ket qua duoc ghi ve `portal_actions`, `portal_action_logs`, `workflow_checkpoints`, va auto refresh lai Phase 1 |

| Phase | Ten de nho | User hieu don gian | Sua logic o dau | Sua schema o dau | Sua report/guide o dau |
|---|---|---|---|---|---|
| Phase 0 | Ban do tong quan | Gom tri thuc, screenshot, flow tong | khong can worker | `SUPABASE_KNOWLEDGE_BASE.md`, `SUPABASE_OBSIDIAN_NOTE.md`, `MEDIA_TRACELOG.md` | `MASTER_PLAN_AND_STANDARD_FLOW.md` |
| Phase 1 | Bia ho so + Noi dung ho so | Map du lieu portal vao profile doanh nghiep | `SUPABASE_DATA_MODEL_PHASE_1A.md` | `supabase_schema.sql` | `MASTER_PLAN_AND_STANDARD_FLOW.md` |
| Phase 2 | Phieu tiep nhan dau vao | Nhan MD/Excel/API va chuan hoa input | `workflow_runner.py`, `CANONICAL_INPUT_SCHEMA.md` | `supabase_schema.sql` | `PROJECT_PROGRESS_AND_NEXT_STEPS.md` |
| Phase 3 | Cua so tra cuu portal | Technical sub-phase thuoc Phase 1 | `PORTAL_TO_SUPABASE_FIELD_MAPPING.md`, `PORTAL_HISTORY_LOG_MAPPING.md`, future lookup worker | `supabase_schema.sql` | `MASTER_PLAN_AND_STANDARD_FLOW.md` |
| Phase 4 | Ban quan tri nghiep vu | Technical sub-phase thuoc Phase 2, dung cho approval/review/retry | `api.py`, governance view/rules | `supabase_schema.sql` | `PROJECT_PROGRESS_AND_NEXT_STEPS.md` |
| Phase 5 | Quay nop ho so online | Technical sub-phase thuoc Phase 2, dung cho submit/upload/verify | future submit worker, `PORTAL_TO_SUPABASE_FIELD_MAPPING.md` | `portal_evidence_uploads`, `portal_actions`, `portal_action_logs` | `MASTER_PLAN_AND_STANDARD_FLOW.md` |
| Phase 6 | Phong dieu hanh | Monitor, report, retry, audit | `monitor_dashboard.py`, `collector_bot.py` | views/query layer | `PROJECT_PROGRESS_AND_NEXT_STEPS.md` |

Ghi chu tai su dung:

- neu muon tach phase nghiep vu de dung cho project khac, mo [BUSINESS_PHASE_TEMPLATE.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/BUSINESS_PHASE_TEMPLATE.md)
- file do la khung phase tai su dung, khong bi dinh chat vao portal hien tai
- file nay van la guide cho project hien tai

---

## 3. Storage map cho user

### 3.1. Nhom identity va profile

| Storage item | Dung de lam gi | Co nen sua tay khong | Sua file nao |
|---|---|---|---|
| `companies` | Identity doanh nghiep | Co, nhung can can than | `supabase_schema.sql`, `SUPABASE_DATA_MODEL_PHASE_1A.md` |
| `company_portal_profiles` | Mirror profile lay tu portal | Co khi thay field portal | `supabase_schema.sql`, `SUPABASE_DATA_MODEL_PHASE_1A.md`, `PORTAL_TO_SUPABASE_FIELD_MAPPING.md` |
| `company_portal_detail_nodes` | Cay chi tiet BHS sau khi click ten doanh nghiep, branch mac dinh collapsed | Co khi doi cach scrape/expand-collapse | `sqlite_schema.sql`, `portal_bulk_lookup_worker.py`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` |
| `company_portal_detail_facts` | Bang query field/value de dung `select/from/where/group by` | Co khi doi quy tac tach field detail | `sqlite_schema.sql`, `sqlite_store.py`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` |
| `company_portal_table_cells` | Bang query tung o cua cac table portal theo row/column | Co khi doi quy tac tach bang portal | `sqlite_schema.sql`, `sqlite_store.py`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` |
| `enterprise_history_logs` | Lich su nghiep vu cua du lieu moi/du lieu thay doi sau moi lan scrape | Co khi them history event | `supabase_schema.sql`, `SUPABASE_DATA_MODEL_PHASE_1A.md`, `PORTAL_HISTORY_LOG_MAPPING.md` |

Sheet/view cho user review:

| User goi la | SQLite object | Dung de lam gi |
|---|---|---|
| Sheet BHS | `v_bhs_roots` | Loc/sort danh sach BHS/doanh nghiep |
| Sheet field chi tiet | `v_bhs_detail_fields` | Loc/sort tung field detail theo label/value |
| Sheet bang portal | `v_bhs_detail_table_rows` | Loc/sort cac dong scrape tu bang portal |
| Sheet cay BHS | `v_bhs_detail_tree` | Xem day du ROOT/BRANCH/LEAF |
| Sheet query facts | `v_bhs_query_facts` | Query field/value da join voi company |
| Sheet query cells | `v_bhs_query_table_cells` | Query tung o bang portal da join voi company |
| Sheet thong tin doanh nghiep | `v_portal_enterprise_information` | Xem field/value cua THONG TIN DOANH NGHIEP |
| Sheet danh sach canh bao | `v_portal_warning_list` | Xem row/cell cua Danh sach canh bao |
| Sheet thong bao vi pham | `v_portal_violation_notice_list` | Xem row/cell cua Danh sach thong bao vi pham |
| Sheet quyet dinh thu hoi | `v_portal_revocation_decision_list` | Xem row/cell cua Danh sach quyet dinh thu hoi |
| Sheet chuan hoa du lieu | `v_portal_data_standardization_list` | Xem row/cell cua Danh sach chuan hoa du lieu |

Giai thich 6 view chinh theo kieu de hieu:

| SQLite object | Tieng Viet de hieu | Grain | Cha / Con / Cung cap | Ban nen hieu no la gi |
|---|---|---|---|---|
| `v_bhs_roots` | Danh sach goc BIA HO SO | `view` | `view` cung cap voi cac `view` khac; moi `row` ben trong la cha nghiep vu cua 1 BHS | 1 dong = 1 doanh nghiep / 1 BHS root |
| `v_bhs_detail_tree` | Cay chi tiet BHS | `view` | doc tu `company_portal_detail_nodes`; ben trong no co quan he `root -> branch -> leaf` | dung de xem toan bo cay detail sau khi click vao ten doanh nghiep |
| `v_bhs_detail_fields` | Danh sach field chi tiet | `view` | con query cua detail tree; moi `row` la 1 field/value thuoc 1 branch | dung khi muon doc cac truong kieu `label -> value` |
| `v_bhs_detail_table_rows` | Danh sach dong bang portal | `view` | con query cua detail tree; moi `row` la 1 dong nghiep vu doc ra tu bang/list tren portal | dung khi muon xem tung dong trong canh bao/vi pham/thu hoi/chuan hoa |
| `v_bhs_query_facts` | Lop facts de truy van | `view` | doc tu `company_portal_detail_facts`; cung cap voi `v_bhs_query_table_cells` | dung cho `SELECT / FROM / WHERE` tren field/value da chuan hoa |
| `v_bhs_query_table_cells` | Lop cell de truy van | `view` | doc tu `company_portal_table_cells`; cung cap voi `v_bhs_query_facts` | dung khi can query tung o, tung cot, tung dong cua cac bang portal |

Cach doc cha-con cho 6 view nay:

```text
Cap 1: v_bhs_roots
-> day la danh sach cha nghiep vu cua moi BHS

Cap 2: v_bhs_detail_tree
-> day la cay con cua 1 BHS root
-> trong cay nay moi node co the la root / branch / leaf

Cap 3A: v_bhs_detail_fields
-> day la mot cach "cat" cay detail theo field/value
-> no la con query cua detail tree

Cap 3B: v_bhs_detail_table_rows
-> day la mot cach "cat" cay detail theo dong bang
-> no la con query cua detail tree

Cap 4A: v_bhs_query_facts
-> day la lop truy van toi uu cho field/value
-> no doc tu table goc company_portal_detail_facts

Cap 4B: v_bhs_query_table_cells
-> day la lop truy van toi uu cho row/cell
-> no doc tu table goc company_portal_table_cells
```

Mau nho nhanh:

```text
v_bhs_roots = nhin root
v_bhs_detail_tree = nhin cay
v_bhs_detail_fields = nhin field/value
v_bhs_detail_table_rows = nhin dong bang
v_bhs_query_facts = query field/value
v_bhs_query_table_cells = query row/cell
```

View -> vi du 1 row thuc te -> nen dung khi nao:

| View | Vi du 1 row thuc te hien tai | Nen dung khi nao |
|---|---|---|
| `v_bhs_roots` | `ma_so_dn=0313168057`, `ten_dn=CONG TY TNHH THUONG MAI DIEN LANH PHUC LONG`, `portal_ma_noi_bo=0011813577`, `detail_node_count=0` | Dung dau tien khi muon xem danh sach tong quan doanh nghiep/BHS da co trong DB |
| `v_bhs_detail_tree` | Hien tai `0 row` | Dung khi muon xem cay `root -> branch -> leaf` sau khi detail scrape da ghi thanh cong |
| `v_bhs_detail_fields` | Hien tai `0 row` | Dung khi muon doc cac field kieu `label -> value`, vi du `Ma so doanh nghiep -> 0313...`, `Lich su vi pham -> ...` |
| `v_bhs_detail_table_rows` | Hien tai `0 row` | Dung khi muon xem tung dong nghiep vu doc ra tu cac nhom `Canh bao / Vi pham / Thu hoi / Chuan hoa` |
| `v_bhs_query_facts` | Hien tai `0 row` | Dung khi muon query field/value da chuan hoa bang `SELECT / FROM / WHERE` |
| `v_bhs_query_table_cells` | Hien tai `0 row` | Dung khi muon query tung `row / col / cell` cua cac bang portal |

Ghi chu quan trong cho DB hien tai:

```text
Hien tai chi v_bhs_roots da co row that.
5 view con lai dang 0 row vi phase click detail -> scrape -> ghi nodes/facts/cells
chua duoc xac nhan chay xong tren run moi.
```

View -> input lay tu dau -> output do sang dau:

| View | Input lay tu dau | Grain input | Output no tra ra | Grain output | Cha / Con / Cung cap | Chu thich ro |
|---|---|---|---|---|---|---|
| `v_bhs_roots` | `companies` + `company_portal_profiles` + tong hop dem tu `company_portal_detail_nodes` | `table` | 1 dong tong hop cho moi BHS/doanh nghiep | `view row` | Lop root cha nghiep vu; cung cap voi cac `view` khac | Mo view nay de xem doanh nghiep nao da co trong DB va ho so nao da co/chu a co detail |
| `v_bhs_detail_tree` | `company_portal_detail_nodes` | `table` | Cay chi tiet dang `root / branch / leaf` | `view row` | La con cua 1 BHS root | Mo view nay khi muon nhin toan bo cau truc detail sau khi click Ten doanh nghiep |
| `v_bhs_detail_fields` | `company_portal_detail_nodes` | `table` | Cac dong field/value doc de hon | `view row` | La mot lat cat con cua `v_bhs_detail_tree` | Mo view nay khi muon xem cac truong kieu `label -> value`, nhat la branch `enterprise_information` |
| `v_bhs_detail_table_rows` | `company_portal_detail_nodes` | `table` | Cac dong bang/list doc ra tu portal | `view row` | La mot lat cat con cua `v_bhs_detail_tree` | Mo view nay khi muon xem tung dong nghiep vu cua `canh bao / vi pham / thu hoi / chuan hoa` |
| `v_bhs_query_facts` | `company_portal_detail_facts` + join voi `companies` | `table` | Lop field/value da chuan hoa, query de hon | `view row` | Cung cap voi `v_bhs_query_table_cells`; la lop query sau detail | Mo view nay khi can `SELECT / FROM / WHERE / GROUP BY` tren cac field nghiep vu |
| `v_bhs_query_table_cells` | `company_portal_table_cells` + join voi `companies` | `table` | Lop row/col/cell da chuan hoa, query de hon | `view row` | Cung cap voi `v_bhs_query_facts`; la lop query sau detail | Mo view nay khi can loc theo ten cot, dong, o du lieu cua cac bang portal |

Flow doc nhanh theo cha-con:

```text
Portal search result
-> companies + company_portal_profiles
-> v_bhs_roots

Portal detail page sau khi click Ten doanh nghiep
-> company_portal_detail_nodes
-> v_bhs_detail_tree
-> v_bhs_detail_fields
-> v_bhs_detail_table_rows

Portal detail page sau khi parser tach field/value va row/cell
-> company_portal_detail_facts
-> v_bhs_query_facts

Portal detail page sau khi parser tach row/col/cell cua bang
-> company_portal_table_cells
-> v_bhs_query_table_cells
```

Mot cau de nho:

```text
roots = nhin BHS nao da co
detail_tree = nhin cay detail
detail_fields = nhin field/value
detail_table_rows = nhin dong bang
query_facts = query field/value
query_table_cells = query row/cell
```

Table goc -> view con -> vi du cau SQL nen dung:

| Table goc | View con | Khi nao mo view nay | Vi du SQL nen dung |
|---|---|---|---|
| `companies` + `company_portal_profiles` | `v_bhs_roots` | Khi muon xem tong quan danh sach doanh nghiep/BHS da co | `SELECT ma_so_dn, ten_dn, portal_ma_noi_bo FROM v_bhs_roots ORDER BY ma_so_dn;` |
| `companies` + `company_portal_profiles` | `v_bhs_roots` | Khi muon loc 1 BHS cu the | `SELECT * FROM v_bhs_roots WHERE ma_so_dn = '0313168057';` |
| `company_portal_detail_nodes` | `v_bhs_detail_tree` | Khi muon xem day du cay `root -> branch -> leaf` cua 1 BHS | `SELECT node_kind, node_label, node_value, lineage_path FROM v_bhs_detail_tree WHERE ma_so_dn = '0313168057' ORDER BY display_order;` |
| `company_portal_detail_nodes` | `v_bhs_detail_fields` | Khi muon xem cac field/value cua branch `enterprise_information` | `SELECT sheet_group, field_label, field_value FROM v_bhs_detail_fields WHERE ma_so_dn = '0313168057' ORDER BY detail_node_id;` |
| `company_portal_detail_nodes` | `v_bhs_detail_table_rows` | Khi muon xem cac dong trong cac bang nghiep vu tren portal | `SELECT sheet_group, row_label, row_value FROM v_bhs_detail_table_rows WHERE ma_so_dn = '0313168057' ORDER BY detail_node_id;` |
| `company_portal_detail_facts` + `companies` | `v_bhs_query_facts` | Khi muon query field/value theo kieu SQL hoc thuat va bao cao | `SELECT branch_code, field_label, field_value FROM v_bhs_query_facts WHERE ma_so_dn = '0313168057' ORDER BY fact_id;` |
| `company_portal_detail_facts` + `companies` | `v_bhs_query_facts` | Khi muon tim 1 field cu the, vi du `Lich su vi pham` | `SELECT ma_so_dn, field_label, field_value FROM v_bhs_query_facts WHERE field_label LIKE '%Lịch sử vi phạm%';` |
| `company_portal_table_cells` + `companies` | `v_bhs_query_table_cells` | Khi muon query tung o du lieu cua bang portal | `SELECT table_code, row_index, col_index, column_name, cell_value FROM v_bhs_query_table_cells WHERE ma_so_dn = '0313168057' ORDER BY table_code, row_index, col_index;` |
| `company_portal_table_cells` + `companies` | `v_portal_warning_list` | Khi muon xem rieng nhom `Danh sach canh bao` | `SELECT * FROM v_portal_warning_list WHERE ma_so_dn = '0313168057' ORDER BY row_index, col_index;` |
| `company_portal_table_cells` + `companies` | `v_portal_violation_notice_list` | Khi muon xem rieng nhom `Danh sach thong bao vi pham` | `SELECT * FROM v_portal_violation_notice_list WHERE ma_so_dn = '0313168057' ORDER BY row_index, col_index;` |
| `company_portal_table_cells` + `companies` | `v_portal_revocation_decision_list` | Khi muon xem rieng nhom `Danh sach quyet dinh thu hoi` | `SELECT * FROM v_portal_revocation_decision_list WHERE ma_so_dn = '0313168057' ORDER BY row_index, col_index;` |
| `company_portal_table_cells` + `companies` | `v_portal_data_standardization_list` | Khi muon xem rieng nhom `Danh sach chuan hoa du lieu` | `SELECT * FROM v_portal_data_standardization_list WHERE ma_so_dn = '0313168057' ORDER BY row_index, col_index;` |

Ghi chu thuc te:

```text
Nhung cau SQL tren v_bhs_roots chay duoc ngay vi DB hien tai da co row.
Nhung cau SQL tren v_bhs_detail_tree / v_bhs_detail_fields / v_bhs_detail_table_rows /
v_bhs_query_facts / v_bhs_query_table_cells se phat huy sau khi phase click detail -> scrape -> ghi SQLite
duoc xac nhan chay xong tren run moi.
```

### 3.2. Nhom intake va workflow

| Storage item | Dung de lam gi | Co nen sua tay khong | Sua file nao |
|---|---|---|---|
| `workflow_documents` | File nguon + metadata | Co, neu doi input source | `supabase_schema.sql`, `CANONICAL_INPUT_SCHEMA.md` |
| `batch_jobs` | Lan chay import/workflow | It khi sua tay | `supabase_schema.sql`, `workflow_runner.py` |
| `batch_items` | Tung dong input | It khi sua tay | `supabase_schema.sql`, `workflow_runner.py` |
| `portal_actions` | Queue action lookup/submit/verify | Co khi doi action lifecycle | `supabase_schema.sql`, `PORTAL_TO_SUPABASE_FIELD_MAPPING.md`, `PORTAL_HISTORY_LOG_MAPPING.md` |
| `workflow_checkpoints` | Moc tien do workflow | Khong sua tay neu khong can | `supabase_schema.sql`, `workflow_runner.py`, portal worker |
| `dead_letters` | Loi can review/retry | Chi khi can xuly lai | `supabase_schema.sql`, worker retry logic |

Nguyen tac log can tach ro:

```text
portal_action_logs
-> technical log
-> log click, retry, checkpoint, latency, browser/process

enterprise_history_logs
-> business append log
-> chi ghi khi co field moi, row moi, hoac gia tri thay doi
-> khong append lai toan bo profile neu du lieu khong doi
```

### 3.3. Nhom evidence va trace

| Storage item | Dung de lam gi | Co nen sua tay khong | Sua file nao |
|---|---|---|---|
| `portal_action_logs` | Trace tung action, du lieu hoc lai cho BOT COLLECTOR | Khong nen sua tay | `supabase_schema.sql`, worker log logic, `PORTAL_UI_AUTOMATION_RULES.md` |
| `portal_snapshots` | Screenshot/html/video/trace metadata | Co, neu doi retention/metadata | `supabase_schema.sql`, `BACKUP_AND_DATA_PORTABILITY_RULES.md` |
| `portal_evidence_uploads` | Metadata PDF/evidence upload | Co, neu doi retention/status | `supabase_schema.sql`, `BACKUP_AND_DATA_PORTABILITY_RULES.md` |

### 3.4. Nhom backup/export

| Storage item | Dung de lam gi | Co nen sua tay khong | Sua file nao |
|---|---|---|---|
| `backups/<run_id>/` | Backup run hien tai | Khong nen sua tay | worker backup logic |
| `backups/scheduled/` | Weekly/monthly clean export | Khong nen sua tay | `BACKUP_AND_DATA_PORTABILITY_RULES.md`, `EXPORT_STRATEGY.md` |

---

## 4. Comment guide line cho user

### 4.0. Neu user dua rule/yeu cau moi

| Loai yeu cau | Ghi vao dau | File chuyen mon can cap nhat |
|---|---|---|
| Rule nghiep vu | `PROJECT_RULE_CHANGELOG.md` | `BUSINESS_OPERATION_PLAYBOOK.md` |
| Rule portal UI/selector/click | `PROJECT_RULE_CHANGELOG.md` | `PORTAL_UI_AUTOMATION_RULES.md`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` |
| Rule batch/input 1000 | `PROJECT_RULE_CHANGELOG.md` | `BATCH_INPUT_1000_OPERATING_RULES.md`, `data/input/README.md` |
| Rule backup/export/migration | `PROJECT_RULE_CHANGELOG.md` | `BACKUP_AND_DATA_PORTABILITY_RULES.md`, `EXPORT_STRATEGY.md` |
| Rule BOT COLLECTOR/monitor | `PROJECT_RULE_CHANGELOG.md` | `collector_bot.py`, `monitor_dashboard.py`, batch docs |
| Rule handoff/model khac | `PROJECT_RULE_CHANGELOG.md` | `HANDOFF.md`, `README.md` |

Mau comment guide bat buoc:

```text
Rule ID:
Category:
User request:
Canonical rule:
Why it matters:
Files updated:
Trace/checkpoint required:
Fallback:
Model handoff note:
Status:
```

Rule:

```text
Khong de rule quan trong chi nam trong chat.
Neu chua biet phan loai, ghi vao PROJECT_RULE_CHANGELOG.md truoc.
```

Data handling rule:

```text
Raw source data la lop nen.
Canonical data la lop query/export tinh gon.
Display label co the la English | Vietnamese.
```

### 4.1. Neu muon sua phase

| Muon sua gi | Mo file nao |
|---|---|
| Chuc nang tong | `MASTER_PLAN_AND_STANDARD_FLOW.md` |
| Handoff bat ky luc nao | `HANDOFF.md` |
| Khung phase nghiep vu de tai su dung project khac | `BUSINESS_PHASE_TEMPLATE.md` |
| Huong dan thao tac live Phase 3 theo tung buoc/tung case | `PHASE_3_STEP_BY_STEP_CASEBOOK.md` |
| Bang du lieu song ngu cho model khac | `BILINGUAL_MODEL_DATA_DICTIONARY.md`, `data/reference/bilingual_model_data_dictionary.csv` |
| Hoc SQL song ngu trong context project | `SQL_BILINGUAL_LEARNING_GLOSSARY.md` |
| Bai thuc hanh SQL buoc 1 tren DB hien tai | `SQL_PRACTICE_STEP_01_CURRENT_DB.md` |
| Bai thuc hanh SQL buoc 2 tren DB hien tai | `SQL_PRACTICE_STEP_02_CURRENT_DB.md` |
| Bai thuc hanh SQL buoc 3 tren DB hien tai | `SQL_PRACTICE_STEP_03_CURRENT_DB.md` |
| Chuyen may / dong goi portable chuan | `PORTABLE_DEPLOYMENT_GUIDE.md`, `build_portable_bundle.py`, `build_portable_bundle.bat`, `setup_portable.bat` |
| Huong dan cai dat day du tren may moi | `FULL_INSTALLATION_GUIDE_NEW_MACHINE.md` |
| Lookup nhieu ma so DN (500-1000) theo kieu moi lan 1 ma | `portal_bulk_lookup_worker.py`, `run_portal_bulk_lookup.bat` |
| Data model chi tiet | `SUPABASE_DATA_MODEL_PHASE_1A.md` |
| Input schema | `CANONICAL_INPUT_SCHEMA.md` |
| Rule UI automation portal | `PORTAL_UI_AUTOMATION_RULES.md` |
| Rule cay UI + mau trang thai | `PORTAL_UI_TREE_AND_COLOR_RULES.md` |
| Tu dien chuc nang node UI | `PORTAL_UI_AUTOMATION_RULES.md`, `PORTAL_UI_TREE_AND_COLOR_RULES.md` |
| Portal field mapping | `PORTAL_TO_SUPABASE_FIELD_MAPPING.md` |
| Portal history mapping | `PORTAL_HISTORY_LOG_MAPPING.md` |
| Backup/retention | `BACKUP_AND_DATA_PORTABILITY_RULES.md` |
| Export format | `EXPORT_STRATEGY.md` |
| Progress noi tiep | `PROJECT_PROGRESS_AND_NEXT_STEPS.md` |

### 4.2. Neu muon sua storage

| Muon sua gi | Mo file nao |
|---|---|
| Them cot profile portal | `SUPABASE_DATA_MODEL_PHASE_1A.md` + `supabase_schema.sql` |
| Them/sua cay detail BHS sau khi click doanh nghiep | `sqlite_schema.sql` + `portal_bulk_lookup_worker.py` + `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` |
| Them/sua sheet de filter/sort nhu Excel | `sqlite_schema.sql` views `v_bhs_*` + `review_sqlite.py` + `EXPORT_STRATEGY.md` |
| Them loai history event | `PORTAL_HISTORY_LOG_MAPPING.md` + `supabase_schema.sql` |
| Doi rule selector/element/input text | `PORTAL_UI_AUTOMATION_RULES.md` |
| Doi retention PDF/file | `BACKUP_AND_DATA_PORTABILITY_RULES.md` |
| Doi format export | `EXPORT_STRATEGY.md` |
| Doi input source | `CANONICAL_INPUT_SCHEMA.md` |

---

## 5. Root - Branch - Leaf

```text
ROOT: Project Guide
|
|-- BRANCH: Phase Guide
|   |-- LEAF: Phase 0
|   |-- LEAF: Phase 1
|   |-- LEAF: Phase 2
|   |-- LEAF: Phase 3
|   |-- LEAF: Phase 4
|   |-- LEAF: Phase 5
|   `-- LEAF: Phase 6
|
|-- BRANCH: Storage Guide
|   |-- LEAF: identity/profile
|   |-- LEAF: intake/workflow
|   |-- LEAF: evidence/trace
|   `-- LEAF: backup/export
|
`-- BRANCH: Edit Guide
    |-- LEAF: edit phase
    |-- LEAF: edit schema
    |-- LEAF: edit export
    `-- LEAF: edit backup
```

---

## 6. Ket luan

Neu user khong biet bat dau sua o dau:

```text
1. Tim phase can doi.
2. Tim storage item lien quan.
3. Mo file trong cot "Sua file nao".
4. Sua xong thi noi tiep vao PROJECT_PROGRESS_AND_NEXT_STEPS.md.
```
