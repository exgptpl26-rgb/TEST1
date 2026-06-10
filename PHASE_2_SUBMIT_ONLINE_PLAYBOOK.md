# Phase 2 Submit Online Playbook

Tai lieu nay chot flow `Phase 2 = Trinh ho so online (Submit online)`.

Operating brain cho Phase 2:

```text
SQLite queue
-> Python doc action can lam
-> Python thao tac portal
-> Python verify ket qua
-> SQLite ghi log / checkpoint / ket qua
```

Rule:

- `SQLite` la noi quan tri queue/review/log/checkpoint, khong tu thao tac portal.
- `Python` la engine thuc thi add/remove/status/upload/verify.
- `Portal` la noi submit nghiep vu that va la nguon verify cuoi cung.

Rule nen tang:

- trace log
- checkpoint
- fallback
- backup
- SQLite la trung tam van hanh
- khong live submit truc tiep tu chat
- moi request phai queue vao SQLite truoc
- `WR / VIO / REVO` phai review so dem truoc-sau, khong duoc sai
- tu `SAVE_BRANCH_GATE` tro di phai uu tien che do `non_reproducible_high_risk` neu portal co the phat sinh file/PDF/man hinh chi xuat hien 1 lan

Tai lieu packet hon hop + PDF:

- `PHASE_2_MIXED_BHS_PDF_QUEUE_FRAMEWORK.md`
- `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`
- `PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md`

## 1. Mo hinh tong quan

```text
Phase 1 = Lay thong tin moi nhat (Latest read model)
Phase 2 = Trinh ho so online (Write / change workflow)

Phase 2 xong
-> verify
-> write-back
-> refresh lai Phase 1
```

Technical split:

```text
Technical Phase 4 = governance / review / approve
Technical Phase 5 = portal submit / upload / verify
```

Sub-phase user-facing:

```text
Phase 2.1 = THEM (Add / Insert)
Phase 2.2 = GO BO - XOA BO (Remove / Delete)
```

Luu y build status hien tai:

```text
Layer chung dang xay:
- P2 foundation / QUEUE / preflight

Hai subphase nghiep vu chinh cho user:
- P2.1 ADD
- P2.2 DEL

STAT = lane ky thuat bo sung, khong xem la 1 trong 2 subphase chinh user dang hoi
```

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: submit_queue
|   |-- LEAF: add_alert
|   |-- LEAF: add_violation_notice
|   |-- LEAF: add_revocation_decision
|   |-- LEAF: add_alert_source
|   |-- LEAF: remove_alert
|   |-- LEAF: remove_violation_notice
|   |-- LEAF: remove_revocation_decision
|   |-- LEAF: remove_alert_source
|   |-- LEAF: lock_business
|   `-- LEAF: unlock_business
|
|-- BRANCH: governance
|   |-- LEAF: draft
|   |-- LEAF: reviewed
|   |-- LEAF: approved
|   `-- LEAF: rejected
|
|-- BRANCH: evidence_upload
|   |-- LEAF: registered
|   |-- LEAF: uploaded
|   `-- LEAF: verified
|
`-- BRANCH: write_back
    |-- LEAF: submit_result
    |-- LEAF: verification_result
    `-- LEAF: phase_1_refresh
```

## 2A. Queue action ref syntax

Moi `portal_action` cua Phase 2 tu nay phai co 3 lop ma:

```text
queue review work ref:
BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_05

action lane draft work ref:
- add    -> BHS_<MSDN>__PHASE_2__LANE_2D__STEP_2D_03
- remove -> BHS_<MSDN>__PHASE_2__LANE_2E__STEP_2E_03
- status -> BHS_<MSDN>__PHASE_2__LANE_2F__STEP_2F_03

final action_ref:
BHS_<MSDN>__PHASE_2__LANE_<NX>__STEP_<NX_03>__ACTION_<000000NN>
```

Vi du:

```text
BHS_0301427204__PHASE_2__LANE_2E__STEP_2E_03__ACTION_00000001
```

Ban rut gon de doc nhanh:

```text
BHS_0301427204 | P2 | L2E | S03 | A00000001
```

## 2C. High-risk non-reproducible branch

Ap dung tu buoc `Luu thong tin` tro di va dac biet nghiem ngat o `Trinh that / Submit online`.

```text
ROOT: BHS_<MSDN>
BRANCH: POST_SAVE or LIVE_SUBMIT
LEAF: print / download / submit / confirm / result screen
```

Rule:

- neu portal tao `PDF`, `print view`, `ket qua trinh that`, hoac `man hinh xac nhan` chi xuat hien 1 lan
  thi branch do = `non_reproducible_high_risk`
- khong duoc click tiep neu chua ghi xong trace/checkpoint/artifact cua buoc vua xay ra

Trace toi thieu moi leaf:

- click started
- click succeeded
- screenshot saved
- html saved
- download started (neu co)
- download saved (neu co)
- artifact registered vao `portal_snapshots`
- fallback note neu that bai

Rule file/PDF:

- neu `In thong tin` hoac download sau submit chi xuat hien 1 lan, phai tai va luu ngay tai thoi diem xuat hien
- khong duoc de sang step sau moi quay lai tai
- naming theo:
  `<ROOT_CODE>__<ARTIFACT_CODE>__DD.MM.YY__<MSDN>.<ext>`

## 2B. Label user-facing de thay cho 2C / 2D / 2E

`2C / 2D / 2E / 2F / 2G` la `ma lane ky thuat`.

User-facing label moi:

| Ma ky thuat | Label user | Y nghia |
|---|---|---|
| `LANE_2C` | `QUEUE` | review/approve queue |
| `LANE_2D` | `ADD` | them/insert |
| `LANE_2E` | `DEL` | go bo/xoa |
| `LANE_2F` | `STAT` | doi trang thai |
| `LANE_2G` | `LIVE` | submit that + writeback |

Short ref user-facing:

```text
BHS_<MSDN> | SUB | QUEUE | ...
BHS_<MSDN> | SUB | ADD | ...
BHS_<MSDN> | SUB | DEL | ...
BHS_<MSDN> | SUB | STAT | ...
BHS_<MSDN> | SUB | LIVE | ...
```

Rule dem so moi:

```text
So user-facing reset theo tung ROOT = BHS_<MSDN>
```

View de user xem nhanh:

```text
v_submit_action_user_labels
```

Cot nen uu tien:

- `action_user_ref_code`
- `action_user_ref_short`
- `root_action_seq_no`
- `root_lane_seq_no`
- `phase_label_code`
- `lane_label_code`

## 3. Grain hierarchy

| Term | English | Vai tro | Quan he |
|---|---|---|---|
| `table` | table | bang goc luu du lieu | cha cua `field` va `row` |
| `view` | view | lop doc/sort/filter | cung cap voi `table` |
| `field` | field | cot du lieu | con cua `table/view` |
| `row` | row | dong du lieu | con cua `table/view` |
| `cell` | cell | giao diem dong-cot | con cua `row + field` |
| `root` | root | goc nghiep vu | cha cua `branch` |
| `branch` | branch | nhom thao tac | con cua `root`, cha cua `leaf` |
| `leaf` | leaf | diem thao tac/chi tiet | con cua `branch` |

## 4. SQLite table/view cho Phase 2

### 4.1 Table goc (table)

| Table | Chuc nang |
|---|---|
| `portal_actions` | phieu cong viec queue submit/verify |
| `portal_action_logs` | trace log tung step |
| `workflow_checkpoints` | checkpoint an toan |
| `portal_evidence_uploads` | file PDF/image/html can upload |
| `dead_letters` | input loi, can review |
| `enterprise_history_logs` | lich su sau khi verify xong |

### 4.2 View review (view)

| View | Input lay tu dau | Output dung de lam gi |
|---|---|---|
| `v_submit_action_queue` | `portal_actions` + `companies` + `company_portal_profiles` | review queue, governance, count gate, target locator |
| `v_submit_action_user_labels` | `v_submit_action_queue` | nhin theo label user-facing + so thu tu reset theo tung `BHS_<MSDN>` |
| `v_submit_mixed_bhs_queue` | `v_submit_action_user_labels` + `portal_evidence_uploads` | review packet hon hop cua 1 `BHS`: ADD + DEL + PDF |
| `v_submit_add_queue` | `v_submit_action_queue` | review rieng subphase `THEM / ADD / INSERT` |
| `v_submit_add_wr_queue` | `v_submit_add_queue` | review rieng `ADD_WR` / them canh bao |
| `v_submit_add_vio_queue` | `v_submit_add_queue` | review rieng `ADD_VIO` / them vi pham |
| `v_submit_add_revo_queue` | `v_submit_add_queue` | review rieng `ADD_REVO` / them thu hoi |
| `v_submit_action_logs` | `portal_action_logs` + `portal_actions` | xem trace log theo action |
| `v_submit_evidence_queue` | `portal_evidence_uploads` + `portal_actions` | xem file upload dang o step nao |

Field ref moi trong `v_submit_action_queue`:

- `queue_review_work_ref_code`
- `queue_review_work_ref_short`
- `action_lane_code`
- `action_step_code`
- `action_draft_work_ref_code`
- `action_draft_work_ref_short`
- `action_ref`
- `action_ref_short`

### 4.3 Parent-child map

```text
companies (ROOT table)
-> portal_actions (BRANCH table)
-> portal_action_logs / workflow_checkpoints / portal_evidence_uploads (LEAF tables)

portal_actions (table goc)
-> v_submit_action_queue (view review)
```

## 5. Rule gate truoc live submit

Live submit chi duoc phep khi cung luc dung ca 4 dieu kien:

1. `draft_status = reviewed`
2. `governance_status in ('approved', 'auto_approved')`
3. Neu la action `WR / VIO / REVO` thi `count_review_status = verified`
4. Neu la action `remove_*` thi phai co `target locator`

Neu thieu 1 trong 4 dieu kien tren:

```text
status = draft_review_pending
submit_ready_flag = false
```

## 6. Rule dem dung WR / VIO / REVO

Day la rule quan trong nhat cua phase nay. Khong duoc submit neu so dem sai.

### 6.1 Review scope

Voi cac action lien quan `WR / VIO / REVO`, phai review du ca 3 nhom:

- `WR (Warning)`
- `VIO (Violation)`
- `REVO (Revocation)`

Field bat buoc:

- `reviewed_warning_count_current`
- `reviewed_violation_count_current`
- `reviewed_revocation_count_current`
- `expected_warning_count_after`
- `expected_violation_count_after`
- `expected_revocation_count_after`

### 6.2 Cong thuc bat buoc

| Action | Rule |
|---|---|
| `add_alert` | `WR +1`, `VIO =`, `REVO =` |
| `remove_alert` | `WR -1`, `VIO =`, `REVO =` |
| `add_violation_notice` | `WR =`, `VIO +1`, `REVO =` |
| `remove_violation_notice` | `WR =`, `VIO -1`, `REVO =` |
| `add_revocation_decision` | `WR =`, `VIO =`, `REVO +1` |
| `remove_revocation_decision` | `WR =`, `VIO =`, `REVO -1` |

Y nghia:

- chi nhom dang thao tac moi duoc thay doi `+1` hoac `-1`
- 2 nhom con lai phai giu nguyen
- action `remove_*` khong hop le neu current count cua nhom muc tieu dang = `0`

### 6.3 View ho tro review

`v_submit_action_queue` da co them:

- `count_rule_pass_flag`
- `count_rule_expected_change`

Dung 2 field nay de loc nhanh cac row count sai truoc khi live submit.

## 7. Input file cho queue

Runner:

```text
portal_submit_queue.py
run_portal_submit_queue.bat
portal_submit_review_update.py
run_portal_submit_review_update.bat
```

Template:

```text
data/input/WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Template rieng cho lane `add`:

```text
data/input/submit_actions_add_template.csv
```

Template review/update:

```text
data/input/submit_action_review_template.csv
```

Header:

```csv
ma_so_dn,hs_phase_code,hs_lane_code,hs_business_code,hs_action_code,action_type,tieu_de,mo_ta,ma_vi_pham,muc_do,payload_note,evidence_files,governance_status,governance_note,draft_status,count_review_status,reviewed_warning_count_current,reviewed_violation_count_current,reviewed_revocation_count_current,expected_warning_count_after,expected_violation_count_after,expected_revocation_count_after,target_table_code,target_row_code,target_portal_event_id,target_title_match
```

Excel mode:

```text
Runner co the doc truc tiep workbook Excel:
- file: data/input/WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
- sheet mac dinh: INPUT_QUEUE
```

Selector priority:

```text
1. Neu co action_type -> dung mode ky thuat cu
2. Neu khong co action_type -> dung hs_phase_code + hs_lane_code + hs_business_code
3. Hoac dung hs_action_code neu muon viet gon 1 ma
```

Bang map user-facing:

| hs_phase_code | hs_lane_code | hs_business_code | action_type duoc suy ra |
|---|---|---|---|
| `P2` | `ADD` | `WR` | `add_alert` |
| `P2` | `DEL` | `WR` | `remove_alert` |
| `P2` | `ADD` | `VIO` | `add_violation_notice` |
| `P2` | `DEL` | `VIO` | `remove_violation_notice` |
| `P2` | `ADD` | `REVO` | `add_revocation_decision` |
| `P2` | `DEL` | `REVO` | `remove_revocation_decision` |
| `P2` | `ADD` | `SRC` | `add_alert_source` |
| `P2` | `DEL` | `SRC` | `remove_alert_source` |
| `P2` | `STAT` | `LOCK` | `lock_business` |
| `P2` | `STAT` | `UNLOCK` | `unlock_business` |

## 8. Step-by-step flow

### Step 0. Mo decision card cho 1 doanh nghiep

Truoc khi queue action cho 1 doanh nghiep cu the, uu tien mo:

```cmd
python review_enterprise_decision_card.py --ma-so-dn 0301427204
```

Muc dich:

- biet `lane` hien tai cua doanh nghiep
- biet `live submit` dang nen dung hay co the di tiep
- biet `target row` nao dang ton tai neu sau nay can `remove_*`
- biet ho so nay dang co `1 lane` hay `nhieu lane song song`

### Step 0A. Nguon doc cua decision card

| View / table | Vai tro |
|---|---|
| `v_enterprise_caseboard` | bang tong quan 1 row / 1 doanh nghiep |
| `v_enterprise_behavior_tags` | nhan hanh vi cua doanh nghiep |
| `v_enterprise_policy_queue` | lane chinh sach va next step |
| `v_current_portal_table_row_summary` | xac dinh row current state nao la row issue that |
| `v_current_portal_table_cells` | ghep lai target row / target locator |
| `enterprise_history_logs` | lich su gan nhat de ra quyet dinh an toan |

Rule:

```text
primary_policy_lane_code = lead lane
behavior tags + workflow counts = support lanes
1 doanh nghiep co the dong thoi di 2-3 lane neu hanh vi tron lan
```

### Step 1. Queue vao SQLite

```text
input file
-> validate row
-> validate count rule neu lien quan WR/VIO/REVO
-> validate target locator neu la remove
-> tao portal_action
-> tao trace log
-> tao checkpoint
-> register evidence neu co
```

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
sqlite_failed -> dead_letters
count_rule_failed -> dead_letters
```

### Step 2. Review / draft

Review tai:

```sql
select
    portal_action_id,
    ma_so_dn,
    action_type,
    governance_status,
    draft_status,
    count_review_status,
    count_rule_pass_flag,
    count_rule_expected_change,
    submit_ready_flag
from v_submit_action_queue
order by created_at desc, portal_action_id desc;
```

Dung khi nao:

- xem row nao van con `draft`
- xem row nao count rule dang sai
- xem row nao chua co target locator
- xem row nao da du dieu kien de live submit

Neu muon cap nhat batch:

```cmd
python portal_submit_review_update.py --input data/input/submit_action_review_template.csv
```

Lane rieng cua buoc nay:

- `STEP_2C_06` = review/update
- `STEP_2C_07` = approve/reject

### Step 3. Live submit worker

Queue builder khong submit that.

Live worker sau nay chi duoc phep doc:

```sql
select *
from v_submit_action_queue
where governance_status in ('approved', 'auto_approved')
  and draft_status = 'reviewed'
  and submit_ready_flag = 1
  and count_rule_pass_flag = 1
  and status = 'queued';
```

Flow:

```text
queued
-> open_company_detail
-> open_action_form
-> fill_form or select target row
-> upload_pdf_if_required
-> submit_form
-> verify_result
-> sync_history_log
-> write_back_phase_1
```

### Step 4. Write-back ve Phase 1

```text
portal submit result
-> enterprise_history_logs
-> workflow_checkpoints
-> portal_action_logs
-> scrape lai current state
-> refresh latest state cua BHS_<MSDN>
```

## 9. Review query nhanh

### 9.1 Xem action chua duoc review

```sql
select *
from v_submit_action_queue
where draft_status <> 'reviewed'
order by created_at desc;
```

### 9.2 Xem action count sai

```sql
select *
from v_submit_action_queue
where count_verification_required = 1
  and count_rule_pass_flag = 0
order by created_at desc;
```

### 9.3 Xem action da san sang live submit

```sql
select *
from v_submit_action_queue
where submit_ready_flag = 1
  and status = 'queued'
order by created_at desc;
```

## 10. Handoff note

Model khac tiep quan chi can nho:

```text
1. Phase 2 la queue-first trong SQLite.
2. WR / VIO / REVO phai dung cong thuc dem truoc-sau.
3. Remove action phai co target locator.
4. Khong duoc live submit neu chua reviewed + approved + verified.
```
