# Phase 2 Decision Card Guide

Tai lieu nay giai thich lane `decision card` truoc khi vao `Phase 2 queue`.

## 1. Muc dich

Decision card dung de tra loi 4 cau hoi cho `1 BHS_<MSDN>`:

1. doanh nghiep nay dang o trang thai nao
2. lane chinh sach hien tai la gi
3. neu can `remove`, row muc tieu dang nam o dau
4. co nen vao live submit ngay hay phai dung o buoc review

Rule moi:

```text
1 BHS co the dong thoi mang nhieu lane.
Khong ep ho so vao duy nhat 1 lane.

Can phan biet:
- lead lane = lane dan dau o thoi diem hien tai
- support lanes = lane di kem do hanh vi tron lan
```

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: caseboard
|   `-- LEAF: v_enterprise_caseboard
|
|-- BRANCH: behavior
|   `-- LEAF: v_enterprise_behavior_tags
|
|-- BRANCH: policy
|   `-- LEAF: v_enterprise_policy_queue
|
|-- BRANCH: current targets
|   |-- LEAF: warning rows
|   |-- LEAF: violation rows
|   `-- LEAF: revocation rows
|
`-- BRANCH: history
    `-- LEAF: enterprise_history_logs
```

## 3. Chay lane nay

```cmd
run_enterprise_decision_card.bat
```

Hoac:

```cmd
python review_enterprise_decision_card.py --ma-so-dn 0301427204
python review_enterprise_decision_card.py --ma-so-dn 0301427204 --format json
```

## 3A. Work ref quick read

Decision card lane nay tu nay phai hien ro `work ref`.

Mau:

```text
FULL:
BHS_0301427204__PHASE_2__LANE_2B__STEP_2B_06

SHORT:
BHS_0301427204 | P2 | L2B | S06
```

Y nghia:

- `BHS_0301427204` = ROOT ho so dang xem
- `P2` = dang o Phase 2
- `L2B` = lane `single-enterprise-decision-card`
- `S06` = dang o buoc ket luan `hold-go-conclusion`

Ngoai ra action matrix phai co `entry lane/step ref` de user biet:

- `add_*` thuong vao `LANE_2D`
- `remove_*` thuong vao `LANE_2E`
- `lock/unlock` thuong vao `LANE_2F`

## 4. Cach doc

### `Decision summary`

- `draft_queue_allowed_flag`
  - co the tao draft queue trong SQLite
- `live_submit_allowed_flag`
  - co duoc nhay vao submit that ngay hay khong

Rule:

- `queue-first` van luon bat buoc
- nen doc `live_submit_allowed_flag = false` nhu mot gate an toan, khong phai loi
- `lead_phase2_lane` la lane dan dau, khong co nghia la lane duy nhat
- `active_parallel_lanes` moi la tap lane thuc te cua ho so

### `Active parallel lanes`

Day la phan moi quan trong:

- `lane_code`
- `lane_role`
- `source_codes`
- `reasons`

Y nghia:

- `lead` = lane dan dau uu tien
- `support` = lane nghiep vu di kem
- `workflow_support` = lane ho tro do backlog / queue dang ton tai

### `Action matrix`

Day la bang user xem nhanh:

- action nao dang la candidate
- action nao khong phu hop hien tai
- action nao da co `target locator`

### `Current targets`

Neu co `remove_*` thi day la phan quan trong nhat:

- `target_table_code`
- `target_row_code`
- `target_title_match`
- `target_code`
- `target_status`

Day la du lieu de draft `target locator`, nhung truoc live submit van phai review lai tren portal.

## 5. Rule can nho

- decision card la lane `pre-Phase-2`
- khong duoc xem no la approval cuoi cung
- no chi giup user/model biet:
  - nen vao lane nao
  - target row nao dang ton tai
  - co nhung rui ro gi truoc live submit
