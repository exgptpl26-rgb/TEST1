# Phase 2 Surveillance Policy Playbook

Tai lieu nay la lane van hanh de:

1. quan ly nhieu doanh nghiep ma khong roi
2. nhom hanh vi doanh nghiep de de ra chinh sach
3. quyet dinh doanh nghiep nao can vao `add/remove/review` truoc

Lane nay khong thay the `Phase 1 scrape` va khong thay the `Phase 2 submit`.

No dung o giua de dieu phoi.

## 1. Vi tri trong chuoi van hanh

```text
Phase 1 scrape/current state
-> Surveillance / behavior / policy lane
-> quyet dinh monitor / review / add / remove / archive
-> Phase 2 queue-first submit lane
-> portal live submit sau khi approved
-> write-back ve current state + history
-> quay lai surveillance lane
```

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: current state review
|   |-- LEAF: v_current_portal_issue_counts
|   `-- LEAF: v_current_portal_table_row_summary
|
|-- BRANCH: enterprise caseboard
|   `-- LEAF: v_enterprise_caseboard
|
|-- BRANCH: behavior grouping
|   `-- LEAF: v_enterprise_behavior_tags
|
|-- BRANCH: policy decision
|   `-- LEAF: v_enterprise_policy_queue
|
`-- BRANCH: execution follow-up
    |-- LEAF: v_submit_action_queue
    `-- LEAF: v_submit_add_queue
```

Y nghia:

- `ROOT` = 1 doanh nghiep
- `BRANCH` = 1 nhom nghiep vu van hanh
- `LEAF` = view cu the de doc/loc/sort

Them lop ma hoa de user nhin nhanh:

```text
portfolio review full ref:
PORTFOLIO_ENTERPRISES__PHASE_2__LANE_2A__STEP_2A_05

batch review full ref:
BATCH_0005_ENTERPRISES__PHASE_2__LANE_2A__STEP_2A_05

case handoff full ref:
BHS_<MSDN>__PHASE_2__LANE_2B__STEP_2B_01

short ref:
BHS_<MSDN> | P2 | L2A | S05
```

## 3. Table / View / Field / Row / Cell / Grain hierarchy

```text
table va view = container cung cap
field = cot thuoc table/view
row = dong thuoc table/view
cell = giao diem row + field

root = doanh nghiep cha
branch = nhom nghiep vu con
leaf = diem doc/ghi cu the
```

`grain hierarchy` co nghia la do chi tiet cua du lieu.

Vi du trong lane nay:

- `v_enterprise_caseboard` = grain `1 row / 1 doanh nghiep`
- `v_enterprise_policy_queue` = grain `1 row / 1 doanh nghiep`
- `v_enterprise_behavior_tags` = grain `nhieu row / 1 doanh nghiep`

Do do:

- muon xem tong quan: vao `caseboard`
- muon biet doanh nghiep thuoc nhung nhom hanh vi nao: vao `behavior_tags`
- muon biet nen xu ly theo lane nao: vao `policy_queue`

## 4. 3 view can doc dau tien

| View | Grain | Input lay tu dau | Output dung de lam gi | Nen dung khi nao |
|---|---|---|---|---|
| `v_enterprise_caseboard` | `1 row / 1 enterprise` | current state + history + workflow | bang dieu hanh tong quan | muon biet doanh nghiep nao can xu ly truoc |
| `v_enterprise_behavior_tags` | `many rows / 1 enterprise` | caseboard + issue/status/history logic | nhom hanh vi doanh nghiep | muon gop nhom hanh vi de chinh sach hoa |
| `v_enterprise_policy_queue` | `1 row / 1 enterprise` | caseboard derive rules | lane xu ly + next step | muon chot lane add/remove/review/archive |

## 5. Step-by-step van hanh thuc te

### Step 1. Mo lane review

Chay:

```cmd
run_enterprise_operations_review.bat
```

Hoac:

```cmd
python review_enterprise_operations.py
python review_enterprise_operations.py --priority critical,high
python review_enterprise_operations.py --lane lock_control
python review_enterprise_operations.py --ma-so-dn 0301427204,0302441339
```

### Step 2. Doc `Priority summary`

Muc dich:

- biet dang co bao nhieu doanh nghiep `critical/high/medium/low`
- tranh nhay ngay vao doanh nghiep sach trong khi backlog nong chua clear

### Step 3. Doc `Policy lane summary`

Muc dich:

- biet du lieu dang nghieng ve lane nao
- vi du:
  - nhieu `lock_control`
  - nhieu `warning_watch`
  - nhieu `submit_review_backlog`

### Step 4. Doc `Selected caseboard`

Day la bang dieu hanh chinh:

- `monitor_priority_code` = muc uu tien
- `primary_policy_lane_code` = lane xu ly chinh
- `current_warning_count / current_violation_count / current_revocation_count` = issue hien tai
- `pending_review_action_count / queued_action_count` = ton dong workflow

### Step 5. Doc `Selected behavior groups`

Day la bang nhom hanh vi:

- doanh nghiep nao bi `status_locked`
- doanh nghiep nao co `issue_violation_present`
- doanh nghiep nao `history_diverse`

Bang nay giup:

- gop nhom doanh nghiep co hanh vi giong nhau
- lap chinh sach thay vi xu ly tung ho so roi rac

### Step 6. Neu can thao tac, moi di tiep sang Phase 2

Quy tac:

- surveillance lane = lane doc + dieu phoi
- Phase 2 add/remove = lane ghi thay doi

Neu can thao tac:

```text
surveillance lane
-> chot lane
-> queue request vao SQLite
-> draft/review
-> approval
-> live submit sau cung
```

## 6. Case-by-case operating rule

| Case | Dau hieu | Xu ly |
|---|---|---|
| `lock_control` | `trang_thai_khoa = Co` | uu tien review khoa truoc khi add/remove |
| `violation_remediation` | co `violation` | lap lane khac phuc vi pham, khong chi monitor |
| `warning_watch` | co `warning` nhung chua len vi pham | theo doi de tranh leo thang |
| `submit_review_backlog` | pending review action cao | clear backlog review truoc khi intake moi |
| `submit_execution_ready` | da reviewed + approved | dua sang live submit worker |
| `inactive_or_closed` | khong con hoat dong / giai the | archive sach, theo doi thap |
| `clean_monitor` | khong issue hien tai | monitor dinh ky, khong can chen vao lane nong |

## 7. Config lane nay o dau

Folder config rieng:

- [config/operations/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/operations/README.md)
- [config/operations/operations_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/operations/operations_user_config.json)

User co the sua:

- priority mac dinh
- lane mac dinh
- row limit
- output `text/json`
- so behavior tags hien thi

## 8. Rule can nho

- lane nay chi doc, khong ghi de len raw/current/history
- moi quyet dinh quan trong van phai co trace log
- neu chua chac lane xu ly, dung o `review/policy` truoc, khong nhay thang vao submit
- neu can drill-down, quay lai `portal_action_logs`, `workflow_checkpoints`, `enterprise_history_logs`, va current views
