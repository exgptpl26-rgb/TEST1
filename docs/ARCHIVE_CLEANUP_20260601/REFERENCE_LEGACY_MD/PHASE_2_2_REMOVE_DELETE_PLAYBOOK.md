# Phase 2.2 Remove Delete Playbook

Tai lieu nay tach rieng `subphase GO BO / XOA BO / REMOVE / DELETE` ra khoi flow Phase 2 chung.

Tai lieu chuan session di kem:

- `PHASE_2_2_DEL_WR_STANDARD.md`
- `PHASE_2_2_DEL_VIO_STANDARD.md`
- `PHASE_2_2_DEL_REVO_STANDARD.md`

Muc tieu:

- user nhin rieng duoc lane `DEL`
- de review/approve an toan truoc live submit
- de BOT COLLECTOR va model khac theo doi trace ro hon

Rule nen tang:

- trace log
- checkpoint
- fallback
- backup
- queue-first trong SQLite
- `WR / VIO / REVO` phai dem dung
- `remove_*` bat buoc phai co `target locator`
- ma hoa delete/remove phai theo cung nguyen tac voi add: `ROOT -> BRANCH -> LEAF`

## 1. Subphase nay dung cho gi

`GO BO / XOA BO / REMOVE / DELETE` la lane xoa bo du lieu dang ton tai tren portal.

Cac action hien tai:

- `remove_alert`
- `remove_violation_notice`
- `remove_revocation_decision`
- `remove_alert_source`

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: phase_2_remove_queue
|   |-- LEAF: remove_alert
|   |-- LEAF: remove_violation_notice
|   |-- LEAF: remove_revocation_decision
|   `-- LEAF: remove_alert_source
|
|-- BRANCH: remove_review
|   |-- LEAF: draft_review
|   |-- LEAF: target_locator_review
|   |-- LEAF: count_review
|   |-- LEAF: governance_review
|   `-- LEAF: live_submit_ready
|
`-- BRANCH: remove_write_back
    |-- LEAF: submit_result
    |-- LEAF: verification_result
    `-- LEAF: phase_1_refresh
```

## 3. Table / View / Field can biet

| Grain | Ten | Chuc nang |
|---|---|---|
| `table` | `portal_actions` | phieu cong viec remove queue |
| `table` | `portal_action_logs` | trace tung buoc remove |
| `table` | `workflow_checkpoints` | checkpoint an toan cua remove lane |
| `table` | `portal_evidence_uploads` | file PDF/image/html can upload |
| `view` | `v_submit_action_queue` | review tong hop toan bo Phase 2 |
| `view` | `v_submit_action_logs` | xem trace log cua remove action |
| `view` | `v_submit_evidence_queue` | xem evidence cua remove action |
| `view` | `v_submit_action_user_labels` | xem nhan user-facing theo `DEL` |

## 4. Input -> Xu ly -> Output

```text
input file
-> portal_submit_queue.py
-> portal_actions (table)
-> v_submit_action_queue (view review)
-> reviewed + approved + verified
-> live submit worker
-> verify target row da bien mat hoac bi danh dau da xoa
-> write-back ve Phase 1 / SQLite
```

Ma queue/remove can doc nhu sau:

```text
queue review:
BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_05

remove lane draft:
BHS_<MSDN>__PHASE_2__LANE_2E__STEP_2E_03

action_ref:
BHS_<MSDN>__PHASE_2__LANE_2E__STEP_2E_03__ACTION_<000000NN>
```

## 5. Action map cho remove lane

| action_type | Target row ky vong tren portal | Count review |
|---|---|---|
| `remove_alert` | row muc tieu trong `warning_list` | `WR -1` |
| `remove_violation_notice` | row muc tieu trong `violation_notice_list` | `VIO -1` |
| `remove_revocation_decision` | row muc tieu trong `revocation_decision_list` | `REVO -1` |
| `remove_alert_source` | row muc tieu trong `source_data` | khong bat buoc |

Rule count:

```text
remove_alert -> WR -1 | VIO = | REVO =
remove_violation_notice -> WR = | VIO -1 | REVO =
remove_revocation_decision -> WR = | VIO = | REVO -1
```

Rule target locator:

```text
it nhat 1 trong 4 field phai co:
- target_table_code
- target_row_code
- target_portal_event_id
- target_title_match
```

## 5A. Ma hoa remove/delete theo ROOT -> BRANCH -> LEAF

Mau chung:

```text
<ACTION_CODE>_<CASE_CODE>_<TARGET_CODE>
```

Trong do:

- `ACTION_CODE` = thao tac xoa/go dau tien, vi du `DEL_WR`, `DEL_VIO`, `DEL_REVO`
- `CASE_CODE` = nhom/case cua row can xoa, vi du `CBK`, `YCDNBC`, `VPTH`, `THUHOI`
- `TARGET_CODE` = ma target row/can cu/doi tuong can xoa, se chot sau theo rule target locator

Vi du tam thoi:

```text
DEL_VIO_VPTH_TARGET
DEL_WR_CBK_TARGET
DEL_REVO_THUHOI_TARGET
```

Rule:

- chua gan so thu tu vao ma logic
- chua mac dinh gan MSDN vao ma logic
- target thuc te van phai review bang `target_locator`
- neu co 2 option/text giong nhau, dung hau to `_01`, `_02` nhu add lane

Session standard theo tung lane:

- `DEL_WR`:
  `ROOT: DEL_WR -> BRANCH: WR -> LEAF: DEL_WR_TARGET_ROW`
- `DEL_VIO`:
  `ROOT: DEL_VIO -> BRANCH: VIO -> LEAF: DEL_VIO_TARGET_ROW`
- `DEL_REVO`:
  `ROOT: DEL_REVO -> BRANCH: THUHOI -> LEAF: DEL_REVO_TARGET_ROW`

Trang thai mapping:

- `DEL_WR` = `queue_standard_confirmed`, `portal_live_mapping_pending`
- `DEL_VIO` = `queue_standard_confirmed`, `portal_live_mapping_pending`
- `DEL_REVO` = `queue_standard_confirmed`, `portal_live_mapping_pending`

## 6. View review chinh

Dung `view` nay de review lane `remove`:

```sql
select *
from v_submit_action_queue
where action_type like 'remove_%'
order by created_at desc, portal_action_id desc;
```

Field quan trong:

- `action_type`
- `draft_status`
- `governance_status`
- `count_review_status`
- `count_rule_pass_flag`
- `target_table_code`
- `target_row_code`
- `target_portal_event_id`
- `target_title_match`
- `submit_ready_flag`

Y nghia stage remove lane:

- `draft_review_pending`
- `target_locator_missing`
- `count_review_pending`
- `count_rule_failed`
- `governance_pending`
- `ready_for_live_submit`
- `rejected`
- `needs_review`

## 7. Step by step van hanh

### Step 1. Tao draft remove request

```text
input row
-> action_type = remove_*
-> queue vao SQLite
-> trace log
-> checkpoint
```

Checkpoint:

- `submit_action_draft_review_pending`
- `submit_remove_lane_registered`

### Step 2. Review target locator

Review:

- `target_table_code`
- `target_row_code`
- `target_portal_event_id`
- `target_title_match`

Rule:

- khong duoc live submit neu chua xac dinh ro target row
- neu target mo ho, dua ve `needs_review`

### Step 3. Review count neu la WR/VIO/REVO

Review:

- `reviewed_*_count_current`
- `expected_*_count_after`
- `count_rule_pass_flag`

Chi khi `count_rule_pass_flag = 1` moi duoc qua step tiep theo.

### Step 4. Governance approve

Chi khi:

- `draft_status = reviewed`
- `count_review_status = verified` neu co count gate
- `governance_status = approved` hoac `auto_approved`
- `target locator` da day du

thi row moi co the thanh:

```text
submit_ready_flag = 1
status = queued
remove_queue_stage = ready_for_live_submit
```

### Step 5. Live submit

Live worker sau nay chi nen doc:

```sql
select *
from v_submit_action_queue
where action_type like 'remove_%'
  and submit_ready_flag = 1
order by created_at asc, portal_action_id asc;
```

### Step 6. Verify sau submit

Verify toi thieu:

- `remove_alert` -> row muc tieu trong `warning_list` bien mat hoac bi danh dau da xoa
- `remove_violation_notice` -> row muc tieu trong `violation_notice_list` bien mat hoac bi danh dau da xoa
- `remove_revocation_decision` -> row muc tieu trong `revocation_decision_list` bien mat hoac bi danh dau da xoa
- `remove_alert_source` -> row muc tieu trong `source_data` bien mat hoac bi danh dau da xoa

### Step 7. Write-back

```text
portal submit result
-> portal_action_logs
-> workflow_checkpoints
-> enterprise_history_logs
-> scrape lai current state
-> refresh Phase 1
```

## 8. Template va runner

Template rieng:

```text
data/input/submit_actions_remove_template.csv
```

Template locked theo lane remove:

```text
data/input/submit_actions_del_wr_template.csv
data/input/submit_actions_del_vio_template.csv
data/input/submit_actions_del_revo_template.csv
```

Workbook locked sheet (dung voi --sheet-name):

```text
12_DEL_WR
13_DEL_VIO
14_DEL_REVO
```

Runner rieng:

```text
run_portal_submit_remove_queue.bat
```

## 9. Fallback

Neu co loi:

- `target_locator_missing` -> bo sung target locator, queue lai
- `count_rule_failed` -> sua so dem, queue lai
- `draft_review_pending` -> review lai noi dung
- `governance_pending` -> cho duyet
- `needs_review` -> xem `v_submit_action_logs`
- `validation_failed` -> xem `dead_letters`

## 10. Handoff note

Model khac tiep quan lane nay chi can nho:

```text
1. Day la lane xoa bo row dang ton tai tren portal.
2. Bat buoc review target locator truoc.
3. Count gate la bat buoc voi remove_alert / remove_violation_notice / remove_revocation_decision.
4. Khong live submit neu chua co trace + checkpoint + review.
```
