# Project Phase Lane Step Comment Guide

Tai lieu nay la "ban do chi duong" tong hop cho toan bo project.

Muc tieu:

1. bat ky user nao cung biet dang o phase nao
2. bat ky model nao cung biet doc file nao truoc
3. khong nham giua `scrape`, `review`, `decision`, `submit`, `export`, `backup`
4. moi phase, moi lane, moi step deu co `comment guide line`

---

## 1. Cach doc tai lieu nay

Neu ban la user hoac model moi:

```text
1. Doc section "Phase tree overview"
2. Xac dinh cong viec dang thuoc phase nao
3. Vao dung lane
4. Doc step map cua lane do
5. Doc file chuyen mon duoc chi dinh
6. Moi tiep tuc thao tac
```

Neu ban chi can lam nhanh:

- muon scrape / lay thong tin moi nhat:
  - doc `PHASE_1`
- muon xem doanh nghiep nao can xu ly truoc:
  - doc `PHASE_2A surveillance`
- muon xem 1 doanh nghiep cu the truoc khi queue:
  - doc `PHASE_2B decision card`
- muon tao queue submit:
  - doc `PHASE_2C submit queue`
- muon xuat Excel / CSV / DOCX / PNG:
  - doc `PHASE_3`
- muon backup / chuyen may:
  - doc `PHASE_4`
- muon xem latency / retry / error:
  - doc `PHASE_5`

---

## 2. Comment guide line format

Moi phase/lane/step nen duoc mo ta theo khuon sau:

```text
phase_code:
phase_name:
lane_code:
lane_name:
step_code:
step_name:

when_to_use:
input:
process:
output:
storage:
command:
checkpoint:
fallback:
next_if_pass:
next_if_fail:
files_to_read:
```

Y nghia:

- `phase_code`: cap lon nhat cua flow
- `lane_code`: nhanh nghiep vu hoac nhanh ky thuat ben trong phase
- `step_code`: buoc cu the ben trong lane
- `checkpoint`: moc an toan de dung / resume / handoff
- `fallback`: cach xu ly neu step loi hoac chua du dieu kien

---

## 2A. Work ref code syntax

De user nhin nhanh giai doan cong viec, tu nay dung 2 lop ma:

```text
FULL WORK REF:
BHS_<MSDN>__PHASE_<N>__LANE_<NX>__STEP_<NX_YY>

SHORT WORK REF:
BHS_<MSDN> | P<N> | L<NX> | S<YY>
```

Vi du thuc te:

```text
FULL:
BHS_0301427204__PHASE_2__LANE_2B__STEP_2B_06

SHORT:
BHS_0301427204 | P2 | L2B | S06
```

Y nghia:

- `BHS_<MSDN>` = `ROOT` ho so dang xu ly
- `PHASE_*` = `BRANCH` cap 1 cua flow
- `LANE_*` = `BRANCH` cap 2 cua nhanh nghiep vu/ky thuat
- `STEP_*` = `LEAF` la buoc cu the dang dung
- `checkpoint_code` = moc an toan di kem, luu rieng ben canh `work_ref`

Neu khong phai 1 ho so don le:

```text
BATCH_0005_ENTERPRISES__PHASE_2__LANE_2A__STEP_2A_05
PORTFOLIO_ENTERPRISES__PHASE_2__LANE_2A__STEP_2A_05
```

Muc dich cua `work_ref`:

- de user biet ngay dang o dau
- de handoff cho model khac khong mat lane
- de trace log/checkpoint/fallback doc duoc bang mat
- de lien ket output review -> decision -> submit

## 2B. User Label Layer

Tu nay can phan biet `ma ky thuat` va `nhan user-facing`:

```text
Ma ky thuat:
- PHASE_2
- LANE_2C
- LANE_2D
- LANE_2E

Nhan user-facing:
- SUB = phase submit
- QUEUE = lane queue/review
- ADD = lane them/insert
- DEL = lane go bo/xoa
```

Rule doc nhanh:

```text
2C = lane ky thuat queue/review
2D = lane ky thuat add/insert
2E = lane ky thuat remove/delete
2F = lane ky thuat status-change
2G = lane ky thuat live-submit-writeback
```

Nhung user khong can nho so nua. User uu tien doc label:

| Phase ky thuat | Label user | Y nghia |
|---|---|---|
| `PHASE_0` | `FDN` | foundation |
| `PHASE_1` | `SC` | scrape |
| `PHASE_2` | `SUB` | submit |
| `PHASE_3` | `EXP` | export |
| `PHASE_4` | `BKP` | backup |
| `PHASE_5` | `MON` | monitor |

| Lane ky thuat | Label user | Y nghia user-facing |
|---|---|---|
| `LANE_1A` | `LOOKUP` | tra cuu portal |
| `LANE_1B` | `DETAIL` | scrape chi tiet |
| `LANE_1C` | `SYNC` | ghi/sync SQLite |
| `LANE_1D` | `RVW` | review scrape |
| `LANE_2A` | `OPS` | review dieu phoi nghiep vu |
| `LANE_2B` | `CARD` | the quyet dinh 1 ho so |
| `LANE_2C` | `QUEUE` | hang doi review/approve |
| `LANE_2D` | `ADD` | them/insert |
| `LANE_2E` | `DEL` | go bo/xoa |
| `LANE_2F` | `STAT` | doi trang thai |
| `LANE_2G` | `LIVE` | submit that + writeback |

Short ref moi de user doc:

```text
BHS_<MSDN> | SUB | ADD | DRAFT_ADD_QUEUE
BHS_<MSDN> | SUB | DEL | DRAFT_REMOVE_QUEUE
BHS_<MSDN> | SC | DETAIL | DETAIL_SCRAPE
```

Ma ky thuat cu van duoc giu o background de khong gay he thong:

```text
BHS_<MSDN> | P2 | L2D | S03
```

## 2C. Reset Number Rule

So thu tu user-facing khong dung chung toan he thong nua.

Rule moi:

```text
Number reset theo tung ROOT = BHS_<MSDN>
```

Nghia la:

- khac `BHS` thi dem lai tu dau
- trong cung 1 `BHS`, co the co 1 so dem tong va 1 so dem theo lane
- view user-facing uu tien doc `root_lane_seq_no`

Vi du:

```text
BHS_0301427204 | SUB | ADD | #001
BHS_0301427204 | SUB | ADD | #002
BHS_0314304626 | SUB | ADD | #001
```

View user-facing de xem nhanh:

```text
v_submit_action_user_labels
```

Field user nen doc:

- `action_user_ref_code`
- `action_user_ref_short`
- `root_action_seq_no`
- `root_lane_seq_no`
- `phase_label_code`
- `lane_label_code`

---

## 3. Hat nhan khong doi

Toan bo project van theo 4 hat nhan:

```text
trace
checkpoint
fallback
backup
```

Va 2 mo hinh goc:

```text
ROOT -> BRANCH -> LEAF
table/view -> field/row -> cell
```

Rule mo rong:

```text
1 BHS co the co 1 lead lane + nhieu support lanes song song.
Khong ep doanh nghiep vao 1 lane duy nhat.
```

---

## 4. Phase tree overview

```text
PHASE_0 Foundation and Config
|-- LANE_0A env-config
|-- LANE_0B sqlite-init
`-- LANE_0C quality-cleanup

PHASE_1 Latest Lookup and Scrape
|-- LANE_1A portal-lookup
|-- LANE_1B detail-scrape
|-- LANE_1C sqlite-sync
`-- LANE_1D sqlite-review

PHASE_2 Decision and Submit Workflow
|-- LANE_2A surveillance-policy-review
|-- LANE_2B single-enterprise-decision-card
|-- LANE_2C submit-queue-review
|-- LANE_2D add-insert
|-- LANE_2E remove-delete
|-- LANE_2F status-change
`-- LANE_2G live-submit-writeback

PHASE_3 Export and Reporting
|-- LANE_3A enterprise-export
`-- LANE_3B office-bundle

PHASE_4 Backup and Portability
|-- LANE_4A scheduled-backup
`-- LANE_4B portable-bundle

PHASE_5 Monitor and Collector
|-- LANE_5A runtime-monitor
`-- LANE_5B collector-analysis
```

---

## 5. PHASE_0 Foundation and Config

### PHASE_0

- `phase_code`: `PHASE_0`
- `phase_name`: `Foundation and Config`
- `muc dich`: tao nen tang chay an toan truoc khi dong vao portal hay SQLite

### LANE_0A env-config

- `lane_code`: `LANE_0A`
- `lane_name`: `env-config`
- `when_to_use`: moi khi doi URL, password, browser, DB path, export config
- `input`: file env / file JSON config
- `output`: runtime config hop le
- `files_to_read`:
  - `config/CONFIG_GUIDE.md`
  - `config/sqlite.env`
  - `config/portal.env`
  - `config/export/export_user_config.json`
  - `config/operations/operations_user_config.json`

Step map:

1. `STEP_0A_01` `read-config-guide`
2. `STEP_0A_02` `edit-target-config`
3. `STEP_0A_03` `save-and-validate`

Checkpoint:

```text
config_ready
```

Fallback:

```text
neu config loi -> quay ve template hoac default an toan
```

### LANE_0B sqlite-init

- `lane_code`: `LANE_0B`
- `lane_name`: `sqlite-init`
- `when_to_use`: khi khoi tao may moi, DB moi, schema moi
- `command`:
  - `python check_sqlite_connection.py`
  - `python check_sqlite_connection.py --init-schema`

Step map:

1. `STEP_0B_01` `load-sqlite-config`
2. `STEP_0B_02` `open-db`
3. `STEP_0B_03` `init-schema`
4. `STEP_0B_04` `verify-connection`

Checkpoint:

```text
sqlite_schema_ready
```

### LANE_0C quality-cleanup

- `lane_code`: `LANE_0C`
- `lane_name`: `quality-cleanup`
- `when_to_use`: sau moi sua code hoac truoc handoff
- `command`:
  - `quality.bat`
  - `cleanup.bat`

Step map:

1. `STEP_0C_01` `ruff-check`
2. `STEP_0C_02` `black-check`
3. `STEP_0C_03` `compile-check`
4. `STEP_0C_04` `cleanup-cache`

Checkpoint:

```text
quality_gate_passed
cleanup_completed
```

---

## 6. PHASE_1 Latest Lookup and Scrape

### PHASE_1

- `phase_code`: `PHASE_1`
- `phase_name`: `Latest Lookup and Scrape`
- `muc dich`: lay du lieu portal moi nhat va dua vao SQLite

### LANE_1A portal-lookup

- `lane_code`: `LANE_1A`
- `lane_name`: `portal-lookup`
- `when_to_use`: can tra cuu doanh nghiep theo `ma_so_dn`
- `input`: `data/input/*.csv`
- `output`: ket qua portal search va open detail page
- `files_to_read`:
  - `BUSINESS_OPERATION_PLAYBOOK.md`
  - `PORTAL_UI_AUTOMATION_RULES.md`
  - `BATCH_INPUT_1000_OPERATING_RULES.md`

Step map:

1. `STEP_1A_01` `prepare-input`
2. `STEP_1A_02` `backup-before-run`
3. `STEP_1A_03` `portal-login`
4. `STEP_1A_04` `search-fill-submit`
5. `STEP_1A_05` `search-result-gate`
6. `STEP_1A_06` `open-enterprise-detail`

Checkpoint:

```text
small_lookup_input_ready
pre_lookup_backup_done
portal_login_completed
search_result_gate
company_detail_opened
```

Fallback:

```text
retry 3-5 lan theo safe-root
neu khong co ket qua -> thong bao chua co thong tin
```

### LANE_1B detail-scrape

- `lane_code`: `LANE_1B`
- `lane_name`: `detail-scrape`
- `when_to_use`: sau khi da vao detail page doanh nghiep
- `input`: trang detail portal
- `output`: `facts`, `table_cells`, `detail_nodes`
- `files_to_read`:
  - `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`
  - `PORTAL_HISTORY_LOG_MAPPING.md`

Step map:

1. `STEP_1B_01` `scroll-top-to-bottom`
2. `STEP_1B_02` `classify-5-portal-tables`
3. `STEP_1B_03` `write-detail-facts`
4. `STEP_1B_04` `write-table-cells`
5. `STEP_1B_05` `save-runtime-results`

Checkpoint:

```text
portal_detail_full_scrape_completed
runtime_result_written
```

### LANE_1C sqlite-sync

- `lane_code`: `LANE_1C`
- `lane_name`: `sqlite-sync`
- `when_to_use`: muon ghi `results.jsonl` vao SQLite sau khi scrape
- `input`: runtime `results.jsonl`
- `output`: SQLite current state / append state
- `files_to_read`:
  - `sync_portal_results_to_sqlite.py`
  - `SQLITE_LOCAL_OPERATING_PLAN.md`

Step map:

1. `STEP_1C_01` `backup-before-sync`
2. `STEP_1C_02` `load-results-jsonl`
3. `STEP_1C_03` `write-sqlite-append-or-current-state`
4. `STEP_1C_04` `save-sync-summary`

Checkpoint:

```text
backup_before_sync_done
sqlite_sync_completed
```

### LANE_1D sqlite-review

- `lane_code`: `LANE_1D`
- `lane_name`: `sqlite-review`
- `when_to_use`: muon review DB sau scrape/sync
- `command`:
  - `run_sqlite_review.bat`
  - `python review_sqlite.py --limit 10`

Step map:

1. `STEP_1D_01` `review-counts`
2. `STEP_1D_02` `review-bhs-views`
3. `STEP_1D_03` `review-current-views`
4. `STEP_1D_04` `confirm-latest-state`

Checkpoint:

```text
sqlite_review_completed
```

---

## 7. PHASE_2 Decision and Submit Workflow

### PHASE_2

- `phase_code`: `PHASE_2`
- `phase_name`: `Decision and Submit Workflow`
- `muc dich`: quyet dinh doanh nghiep nao can xu ly, queue thao tac, review, va sau cung moi live submit

### LANE_2A surveillance-policy-review

- `lane_code`: `LANE_2A`
- `lane_name`: `surveillance-policy-review`
- `when_to_use`: muon xem tong quan nhieu doanh nghiep
- `command`:
  - `run_enterprise_operations_review.bat`
  - `python review_enterprise_operations.py --priority critical,high`
- `files_to_read`:
  - `PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md`

Output ref mau:

```text
scope review:
PORTFOLIO_ENTERPRISES__PHASE_2__LANE_2A__STEP_2A_05

case handoff:
BHS_<MSDN>__PHASE_2__LANE_2B__STEP_2B_01
```

Step map:

1. `STEP_2A_01` `open-review`
2. `STEP_2A_02` `read-priority-summary`
3. `STEP_2A_03` `read-policy-lane-summary`
4. `STEP_2A_04` `select-enterprise-group`
5. `STEP_2A_05` `hand-off-to-decision-card-or-submit`

Checkpoint:

```text
surveillance_review_completed
```

### LANE_2B single-enterprise-decision-card

- `lane_code`: `LANE_2B`
- `lane_name`: `single-enterprise-decision-card`
- `when_to_use`: muon xem 1 doanh nghiep cu the truoc Phase 2
- `command`:
  - `run_enterprise_decision_card.bat`
  - `python review_enterprise_decision_card.py --ma-so-dn <MSDN>`
- `files_to_read`:
  - `PHASE_2_DECISION_CARD_GUIDE.md`

Output ref mau:

```text
BHS_<MSDN>__PHASE_2__LANE_2B__STEP_2B_06
```

Step map:

1. `STEP_2B_01` `load-caseboard`
2. `STEP_2B_02` `derive-lead-lane`
3. `STEP_2B_03` `derive-support-lanes`
4. `STEP_2B_04` `build-target-rows`
5. `STEP_2B_05` `build-action-matrix`
6. `STEP_2B_06` `hold-go-conclusion`

Checkpoint:

```text
decision_card_ready
```

Rule rieng:

```text
lead lane = primary lane dan dau
support lanes = lane song song do hanh vi tron lan
```

### LANE_2C submit-queue-review

- `lane_code`: `LANE_2C`
- `lane_name`: `submit-queue-review`
- `when_to_use`: muon tao hoac review queue Phase 2
- `command`:
  - `run_portal_submit_queue.bat`
  - `python portal_submit_queue.py --input data/input/submit_actions_template.csv`
- `files_to_read`:
  - `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`
  - `PORTAL_SUBMIT_ACTION_CATALOG.md`
  - `PHASE_2_REVIEW_UPDATE_PLAYBOOK.md`

Step map:

1. `STEP_2C_01` `prepare-submit-csv`
2. `STEP_2C_02` `validate-action-type`
3. `STEP_2C_03` `validate-count-gate`
4. `STEP_2C_04` `validate-target-locator`
5. `STEP_2C_05` `create-portal-action`
6. `STEP_2C_06` `review-v_submit_action_queue`
7. `STEP_2C_07` `approve-or-reject`

Checkpoint:

```text
submit_action_governance_pending
submit_action_queued
submit_action_draft_review_pending
```

Fallback:

```text
validation_failed -> dead_letters
company_missing -> dead_letters
count_rule_failed -> draft_review_pending
```

Action ref o lane nay:

```text
queue review ref:
BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_05
```

### LANE_2D add-insert

- `lane_code`: `LANE_2D`
- `lane_name`: `add-insert`
- `when_to_use`: muon THEM canh bao / vi pham / thu hoi / source data
- `command`:
  - `run_portal_submit_add_queue.bat`
- `files_to_read`:
  - `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`
  - `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md` neu dang lam `ADD_WR`

Step map:

1. `STEP_2D_01` `choose-add-action`
2. `STEP_2D_02` `review-current-counts`
3. `STEP_2D_03` `draft-add-queue`
4. `STEP_2D_04` `review-v_submit_add_queue`
5. `STEP_2D_05` `approve-add`

Action-specific review views:

```text
ADD_WR -> v_submit_add_wr_queue
ADD_VIO -> v_submit_add_vio_queue
ADD_REVO -> v_submit_add_revo_queue
```

Checkpoint:

```text
submit_add_lane_registered
submit_action_count_gate_passed
```

Action ref o lane nay:

```text
BHS_<MSDN>__PHASE_2__LANE_2D__STEP_2D_03__ACTION_<000000NN>
```

### LANE_2E remove-delete

- `lane_code`: `LANE_2E`
- `lane_name`: `remove-delete`
- `when_to_use`: muon GO BO / XOA BO row dang ton tai
- `input`: target locator tu `decision card`
- `files_to_read`:
  - `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`
  - `PORTAL_SUBMIT_ACTION_CATALOG.md`

Step map:

1. `STEP_2E_01` `get-target-row`
2. `STEP_2E_02` `confirm-business-intent`
3. `STEP_2E_03` `draft-remove-queue`
4. `STEP_2E_04` `review-target-locator`
5. `STEP_2E_05` `approve-remove`

Checkpoint:

```text
portal_submit_target_confirmed
submit_action_count_gate_passed
```

Fallback:

```text
neu target row chua ro -> quay lai decision card hoac portal review
```

Action ref o lane nay:

```text
BHS_<MSDN>__PHASE_2__LANE_2E__STEP_2E_03__ACTION_<000000NN>
```

### LANE_2F status-change

- `lane_code`: `LANE_2F`
- `lane_name`: `status-change`
- `when_to_use`: muon `lock_business` hoac `unlock_business`

Step map:

1. `STEP_2F_01` `review-current-lock-state`
2. `STEP_2F_02` `confirm-business-reason`
3. `STEP_2F_03` `draft-status-action`
4. `STEP_2F_04` `approve-status-action`

Checkpoint:

```text
status_action_governance_ready
```

Action ref o lane nay:

```text
BHS_<MSDN>__PHASE_2__LANE_2F__STEP_2F_03__ACTION_<000000NN>
```

### LANE_2G live-submit-writeback

- `lane_code`: `LANE_2G`
- `lane_name`: `live-submit-writeback`
- `when_to_use`: chi khi queue da reviewed + approved
- `muc dich`: submit that len portal, verify, roi write-back ve Phase 1

Step map:

1. `STEP_2G_01` `open-approved-row`
2. `STEP_2G_02` `portal-live-submit`
3. `STEP_2G_03` `upload-evidence-if-needed`
4. `STEP_2G_04` `verify-result`
5. `STEP_2G_05` `write-back-current-state`
6. `STEP_2G_06` `append-history-log`

Checkpoint:

```text
portal_submit_created
portal_submit_written_back
portal_submit_approval_synced
portal_submit_failed
```

---

## 8. PHASE_3 Export and Reporting

### PHASE_3

- `phase_code`: `PHASE_3`
- `phase_name`: `Export and Reporting`
- `muc dich`: dua du lieu SQLite ra file user-facing hoac migration-facing

### LANE_3A enterprise-export

- `lane_code`: `LANE_3A`
- `lane_name`: `enterprise-export`
- `when_to_use`: muon xuat workbook doanh nghiep, filter/sort, review
- `files_to_read`:
  - `PHASE_EXPORT_FILE_GUIDE.md`
  - `config/export/README.md`

Step map:

1. `STEP_3A_01` `choose-format`
2. `STEP_3A_02` `choose-append-or-new`
3. `STEP_3A_03` `choose-output-dir`
4. `STEP_3A_04` `build-clean-payload`
5. `STEP_3A_05` `build-workbook`
6. `STEP_3A_06` `apply-filter-preserve-format`

Checkpoint:

```text
export_payload_ready
export_workbook_ready
```

### LANE_3B office-bundle

- `lane_code`: `LANE_3B`
- `lane_name`: `office-bundle`
- `when_to_use`: can xuat `xlsx/csv/docx/png`
- `command`:
  - `python export_office_bundle.py --formats .xlsx`

Step map:

1. `STEP_3B_01` `run-canonical-xlsx-base`
2. `STEP_3B_02` `export-requested-format-only`
3. `STEP_3B_03` `cleanup-temp-xlsx-if-needed`

Checkpoint:

```text
office_bundle_export_completed
```

---

## 9. PHASE_4 Backup and Portability

### PHASE_4

- `phase_code`: `PHASE_4`
- `phase_name`: `Backup and Portability`
- `muc dich`: giu data sach, de migrate, de chuyen may

### LANE_4A scheduled-backup

- `lane_code`: `LANE_4A`
- `lane_name`: `scheduled-backup`
- `when_to_use`: hang tuan / hang thang / hang quy
- `files_to_read`:
  - `BACKUP_AND_DATA_PORTABILITY_RULES.md`

Step map:

1. `STEP_4A_01` `weekly-backup`
2. `STEP_4A_02` `monthly-backup`
3. `STEP_4A_03` `quarterly-migration-ready-backup`

Checkpoint:

```text
backup_weekly_completed
backup_monthly_completed
backup_quarterly_completed
```

### LANE_4B portable-bundle

- `lane_code`: `LANE_4B`
- `lane_name`: `portable-bundle`
- `when_to_use`: chuyen may moi
- `command`:
  - `build_portable_bundle.bat`
  - `setup_portable.bat`

Step map:

1. `STEP_4B_01` `backup-before-bundle`
2. `STEP_4B_02` `build-secrets-safe-bundle`
3. `STEP_4B_03` `copy-template-config`
4. `STEP_4B_04` `setup-on-target-machine`

Checkpoint:

```text
portable_bundle_ready
portable_machine_setup_ready
```

---

## 10. PHASE_5 Monitor and Collector

### PHASE_5

- `phase_code`: `PHASE_5`
- `phase_name`: `Monitor and Collector`
- `muc dich`: theo doi progress, latency, loi, retry, va de xuat khung gio / cach chay

### LANE_5A runtime-monitor

- `lane_code`: `LANE_5A`
- `lane_name`: `runtime-monitor`
- `when_to_use`: muon xem mini progress dashboard
- `command`:
  - `run_monitor.bat`

Step map:

1. `STEP_5A_01` `open-monitor`
2. `STEP_5A_02` `watch-phase-progress`
3. `STEP_5A_03` `watch-web-latency`
4. `STEP_5A_04` `watch-error-state`

Checkpoint:

```text
monitor_dashboard_opened
```

### LANE_5B collector-analysis

- `lane_code`: `LANE_5B`
- `lane_name`: `collector-analysis`
- `when_to_use`: muon thong ke latency, error, retry, tab count, fallback
- `command`:
  - `python collector_bot.py --review-history`

Step map:

1. `STEP_5B_01` `collect-runtime-telemetry`
2. `STEP_5B_02` `compare-runs`
3. `STEP_5B_03` `recommend-tab-count-and-time-window`
4. `STEP_5B_04` `flag-risky-patterns`

Checkpoint:

```text
collector_review_completed
```

---

## 11. File map: doi gi thi sua o dau

| Neu muon doi | File nen sua truoc |
|---|---|
| browser/login portal | `config/portal.env`, `config/CONFIG_GUIDE.md` |
| DB path / write mode | `config/sqlite.env`, `SQLITE_LOCAL_OPERATING_PLAN.md` |
| phase/lane business rule | `PROJECT_RULE_CHANGELOG.md` + playbook lien quan |
| surveillance review behavior | `config/operations/operations_user_config.json` |
| export behavior | `config/export/export_user_config.json` |
| target action type / submit meaning | `PORTAL_SUBMIT_ACTION_CATALOG.md` |
| handoff phase hien tai | `HANDOFF.md` |
| root/branch/leaf portal meaning | `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` |

---

## 12. Neu ban la model khac

Read order khuyen nghi:

```text
1. README.md
2. HANDOFF.md
3. PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md
4. PROJECT_RULE_CHANGELOG.md
5. Playbook dung lane hien tai
```

Lane read order:

- neu dang scrape:
  - `BUSINESS_OPERATION_PLAYBOOK.md`
  - `PORTAL_UI_AUTOMATION_RULES.md`
- neu dang review nhieu doanh nghiep:
  - `PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md`
- neu dang review 1 doanh nghiep:
  - `PHASE_2_DECISION_CARD_GUIDE.md`
- neu dang queue submit:
  - `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`
- neu dang export:
  - `PHASE_EXPORT_FILE_GUIDE.md`
- neu dang backup / chuyen may:
  - `BACKUP_AND_DATA_PORTABILITY_RULES.md`

Nguyen tac:

```text
doc dung lane truoc
khong broad-reread neu chua can
khong nhay thang vao live submit neu chua qua surveillance/decision/queue gate
```
