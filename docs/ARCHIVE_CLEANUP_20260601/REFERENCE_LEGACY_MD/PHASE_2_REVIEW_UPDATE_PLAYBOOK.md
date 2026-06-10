# Phase 2 Review Update Playbook

Tai lieu nay tach rieng lane `review/update/approve` cua `submit queue`.

Muc tieu:

1. doi `draft_status`
2. doi `count_review_status`
3. doi `governance_status`
4. giu trace log + checkpoint + fallback + action ref

## 1. Vi tri trong flow

```text
decision card
-> queue action vao SQLite
-> review/update lane
-> approval/reject lane
-> live submit worker
-> verify
-> write-back
```

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: queue review
|   `-- LEAF: BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_06
|
|-- BRANCH: queue approval
|   `-- LEAF: BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_07
|
`-- BRANCH: action lane
    |-- LEAF: add    -> BHS_<MSDN>__PHASE_2__LANE_2D__STEP_2D_03__ACTION_<NN>
    |-- LEAF: remove -> BHS_<MSDN>__PHASE_2__LANE_2E__STEP_2E_03__ACTION_<NN>
    `-- LEAF: status -> BHS_<MSDN>__PHASE_2__LANE_2F__STEP_2F_03__ACTION_<NN>
```

## 3. Input -> Process -> Output

```text
review input file
-> portal_submit_review_update.py
-> update portal_actions.payload_json + status fields
-> append portal_action_logs
-> append workflow_checkpoints
-> refresh v_submit_action_queue
```

## 4. Input file

Template:

```text
data/input/submit_action_review_template.csv
```

Header:

```csv
action_ref,portal_action_id,draft_status,count_review_status,governance_status,governance_note,review_actor,review_note
```

Rule:

- uu tien dung `action_ref`
- `portal_action_id` la fallback neu can
- `review_actor` bat buoc khi `approved/auto_approved/rejected`
- co the doi tung phan, khong bat buoc doi ca 3 status mot luc

## 5. Runner

```text
run_portal_submit_review_update.bat
python portal_submit_review_update.py --input data/input/submit_action_review_template.csv
```

## 6. Trang thai review can hieu

### Draft

- `draft`
- `reviewed`

### Count review

- `not_required`
- `pending`
- `verified`

### Governance

- `draft`
- `not_reviewed`
- `approved`
- `auto_approved`
- `rejected`

## 7. Rule tinh lai submit_ready_flag

Chi khi cung luc dung:

```text
draft_status = reviewed
governance_status in (approved, auto_approved)
neu la WR/VIO/REVO thi count_review_status = verified
```

thi:

```text
status = queued
submit_ready_flag = 1
```

Neu khong:

```text
status = draft_review_pending
hoac rejected
submit_ready_flag = 0
```

## 8. View can review

```sql
select
    portal_action_id,
    action_ref,
    action_ref_short,
    ma_so_dn,
    action_type,
    draft_status,
    count_review_status,
    governance_status,
    queue_review_work_ref_short,
    latest_queue_review_work_ref_short,
    latest_queue_approval_work_ref_short,
    submit_ready_flag,
    status
from v_submit_action_queue
order by portal_action_id desc;
```

## 9. Trace va checkpoint

Moi lan update phai tao:

- `portal_action_logs.step_name = submit_action_review_update` hoac `submit_action_approve_or_reject`
- `workflow_checkpoints.checkpoint_name = submit_action_review_updated`
- them 1 checkpoint/tracelog cho stage moi, vi du:
  - `submit_action_governance_pending`
  - `submit_action_count_review_pending`
  - `submit_action_draft_review_pending`
  - `submit_action_queued`
  - `submit_action_rejected`

## 10. Fallback

- `validation_failed` -> `dead_letters`
- `action_missing` -> `dead_letters`
- `sqlite_failed` -> `dead_letters`
- count sai -> khong cho `verified`
- governance approve nhung chua `reviewed` -> van khong duoc `submit_ready`
