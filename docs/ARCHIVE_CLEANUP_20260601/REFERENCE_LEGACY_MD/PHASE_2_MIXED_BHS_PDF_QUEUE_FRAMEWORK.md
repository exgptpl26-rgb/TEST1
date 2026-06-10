# Phase 2 Mixed BHS PDF Queue Framework

Tai lieu nay dung cho truong hop `1 BHS` co nghiep vu hon hop:

- vua `ADD / INSERT`
- vua `DEL / REMOVE`
- co the kem `WR / VIO / REVO`
- moi action co the co `PDF` rieng
- hoac nhieu action dung chung 1 bo `PDF`

Muc tieu:

- queue duoc dung chuan cho 1 ho so hon hop
- khong nham giua action xoa va action them
- PDF vao dung hang cho
- trace + checkpoint + fallback + backup ro rang
- model khac/user khong ranh code van doc duoc

---

## 1. Nguyen tac tong quat

Khong queue theo kieu:

```text
1 BHS = 1 action duy nhat
```

Ma theo kieu:

```text
1 BHS = 1 ROOT
-> co 1 hoac nhieu packet nghiep vu
-> moi packet co nhieu action
-> moi action la 1 row queue rieng
-> moi action co evidence/PDF rieng hoac shared PDF
```

Y nghia:

- `BHS` la cha
- `packet` la branch nghiep vu
- `action` la leaf queue
- `PDF evidence` la leaf con cua action

---

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: case_packet_ref
|   |-- LEAF: action_01 = DEL WR
|   |   `-- LEAF: PDF evidence cua action_01
|   |
|   |-- LEAF: action_02 = DEL VIO
|   |   `-- LEAF: PDF evidence cua action_02
|   |
|   |-- LEAF: action_03 = ADD WR
|   |   `-- LEAF: PDF evidence cua action_03
|   |
|   `-- LEAF: action_04 = ADD REVO
|       `-- LEAF: shared hoac private PDF evidence
|
`-- BRANCH: write-back sau live submit
    |-- LEAF: portal_action_logs
    |-- LEAF: workflow_checkpoints
    |-- LEAF: portal_evidence_uploads
    `-- LEAF: enterprise_history_logs
```

---

## 3. Grain hierarchy

| Grain | Ten | Vai tro |
|---|---|---|
| `root` | `BHS_<MSDN>` | 1 ho so doanh nghiep |
| `branch` | `case_packet_ref` | 1 goi nghiep vu hon hop trong ho so |
| `leaf` | `portal_action` | 1 action add/del/stat cu the |
| `leaf` | `portal_evidence_uploads` | file PDF gan voi action |
| `view` | `v_submit_mixed_bhs_queue` | view review packet hon hop |

---

## 4. Tu dien nhan user-facing

| Label | Nghia vu |
|---|---|
| `SC` | scrape |
| `SUB` | submit |
| `ADD` | them/insert |
| `DEL` | go bo/xoa |
| `STAT` | doi trang thai |
| `LIVE` | submit that + writeback |

Vi du:

```text
BHS_0301427204 | SUB | DEL | #001
BHS_0301427204 | SUB | ADD | #002
```

---

## 5. Cac field framework can dien

Ngoai cac cot queue mac dinh, mixed framework dung them nhom field sau:

| Field | Y nghia |
|---|---|
| `case_packet_ref` | ma goi nghiep vu trong 1 BHS |
| `queue_packet_ref` | ma cua lan queue vao he thong |
| `bhs_mixture_mode` | loai packet, vi du `mixed_wr_vio_revo_pdf` |
| `action_sort_index` | thu tu thuc thi trong packet |
| `execution_priority` | muc uu tien |
| `requires_same_session` | co can chay cung 1 session portal khong |
| `shared_evidence_ref` | ma bo PDF dung chung neu co |
| `evidence_packet_code` | ma nhom evidence |
| `evidence_group_role` | vai tro cua PDF: `primary_pdf`, `support_pdf`, `shared_pdf` |
| `pdf_policy` | chinh sach PDF: `required_per_action`, `shared_allowed`, `shared_required` |

Rule:

- 1 row = 1 action
- 1 action = 0..n file PDF
- neu dung chung file PDF cho nhieu action thi lap lai `evidence_files` tren tung row va dung cung `shared_evidence_ref`
- `action_sort_index` la thu tu user mong muon worker di qua
- user khong bat buoc phai dien `action_type`
- co the dien:
  - `hs_phase_code + hs_lane_code + hs_business_code`
  - hoac `hs_action_code`
- vi du:
  - `P2 + DEL + WR`
  - `P2 + DEL + VIO`
  - `P2 + ADD + REVO`

---

## 6. Input -> Xu ly -> Output

```text
CSV mixed packet
-> portal_submit_queue.py
-> portal_actions
-> portal_evidence_uploads
-> v_submit_mixed_bhs_queue
-> review draft/count/target/pdf
-> approve
-> live submit worker
-> verify ket qua
-> write-back SQLite current state + history
```

---

## 7. Flow van hanh de dua PDF vao hang cho

### Step 1. Chuan bi packet

Tao `case_packet_ref` cho 1 ho so:

```text
BHS_0301427204__PKT_001
```

Neu la lan queue cu the:

```text
QUEUE_20260520_001
```

### Step 2. Tach tung action thanh tung row

Vi du trong cung 1 `BHS`:

1. `remove_alert`
2. `remove_violation_notice`
3. `add_alert`
4. `add_revocation_decision`

Moi action la 1 row rieng trong CSV.

### Step 3. Gan PDF cho tung row

3 truong hop:

1. `private PDF`
   moi action co file rieng
2. `shared PDF`
   nhieu action dung chung 1 file
3. `hybrid PDF`
   vua co file chung vua co file rieng

Rule queue:

- file nao can upload cho action nao thi phai nam trong `evidence_files` cua row do
- neu 1 file dung chung cho nhieu row thi lap lai duong dan file o nhieu row
- `shared_evidence_ref` chi dung de nhan dien nghiep vu, khong thay the `evidence_files`

### Step 4. Queue vao SQLite

Dung runner:

```text
run_portal_submit_mixed_bhs_queue.bat
```

hoac:

```text
python portal_submit_queue.py --input data/input/submit_actions_mixed_bhs_pdf_template.csv
```

### Step 5. Review queue

Review trong:

```sql
select *
from v_submit_mixed_bhs_queue
order by case_packet_ref, action_sort_index, portal_action_id;
```

Can xem:

- `mixed_queue_stage`
- `target_locator_ready_flag`
- `evidence_queue_ready_flag`
- `requires_pdf_upload`
- `evidence_registered_count`
- `case_packet_ref`
- `shared_evidence_ref`

### Step 6. Review evidence

```sql
select *
from v_submit_evidence_queue
where action_ref = ?
order by evidence_id;
```

### Step 7. Approve roi moi live submit

Chi duoc qua live submit khi:

1. `draft_status = reviewed`
2. `governance_status in ('approved', 'auto_approved')`
3. action `WR / VIO / REVO` thi `count_review_status = verified`
4. action `remove_*` thi `target_locator_ready_flag = 1`
5. neu can PDF thi `evidence_queue_ready_flag = 1`

---

## 8. Rule cho WR / VIO / REVO hon hop

1 packet co the vua `DEL` vua `ADD`.

Nhung rule van tinh theo tung action row, khong tinh gom ca packet.

Vi du:

| Action | Rule |
|---|---|
| `remove_alert` | `WR -1` |
| `remove_violation_notice` | `VIO -1` |
| `add_alert` | `WR +1` |
| `add_revocation_decision` | `REVO +1` |

Y nghia:

- moi row tu review so dem rieng
- packet la vo gom nghiep vu, khong thay the validation cua tung row

---

## 9. View user nen dung

### 9.1. Tong quan packet hon hop

```text
v_submit_mixed_bhs_queue
```

### 9.2. Tong quan queue

```text
v_submit_action_queue
```

### 9.3. Queue rieng lane add

```text
v_submit_add_queue
```

### 9.4. Evidence/PDF

```text
v_submit_evidence_queue
```

---

## 10. Template can dung

Template chuan:

```text
data/input/submit_actions_mixed_bhs_pdf_template.csv
```

---

## 11. Fallback

Neu co loi:

- `target_locator_pending`
  -> bo sung `target_table_code / target_row_code / target_title_match`
- `evidence_queue_pending`
  -> kiem tra lai `evidence_files`
- `count_rule_failed`
  -> sua lai current/after count
- `draft_review_pending`
  -> review noi dung draft
- `governance_pending`
  -> cho approve

---

## 12. Handoff note

Model khac chi can nho:

```text
1. 1 BHS co the co nhieu action hon hop.
2. 1 row = 1 action, khong queue gom nhieu action vao 1 row.
3. PDF di theo action row.
4. Muon shared PDF thi lap lai evidence_files tren cac row lien quan va dung chung shared_evidence_ref.
5. Review tong hop tai v_submit_mixed_bhs_queue.
```
