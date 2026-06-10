# Portal Submit Action Catalog

Tai lieu nay mo ta contract cho tung `action submit online`.

Muc tieu:

- biet action nao dung cho nghiep vu nao
- biet input nao bat buoc
- biet action nao can target locator
- biet action nao can review `WR / VIO / REVO`
- biet verify va fallback toi thieu

Tai lieu lien quan:

- `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`
- `data/input/README.md`
- `CANONICAL_INPUT_SCHEMA.md`

## 1. Tong quan

### 1.1. Danh sach action hien tai

```text
scrape_profile
add_alert
add_violation_notice
add_revocation_decision
add_alert_source
remove_alert
remove_violation_notice
remove_revocation_decision
remove_alert_source
lock_business
unlock_business
```

### 1.2. Nhom action

| Nhom | Action |
|---|---|
| Lookup | `scrape_profile` |
| THEM (Add / Insert) | `add_alert`, `add_violation_notice`, `add_revocation_decision`, `add_alert_source` |
| GO BO - XOA BO (Remove / Delete) | `remove_alert`, `remove_violation_notice`, `remove_revocation_decision`, `remove_alert_source` |
| DOI TRANG THAI (Status change) | `lock_business`, `unlock_business` |

## 2. Contract chung cho moi action

Moi action submit online phai co:

1. `ma_so_dn`
2. `action_type` hoac selector user-facing
3. `payload` canonical
4. `queue_review_work_ref`
5. `action_draft_work_ref`
6. `action_ref`
7. `idempotency_key`
8. `trace log`
9. `checkpoint`
10. `fallback`
11. `verify result`

Selector user-facing duoc uu tien cho user khong ranh code:

```text
Mode A:
hs_phase_code + hs_lane_code + hs_business_code

Mode B:
hs_action_code

Mode C:
action_type (mode ky thuat cu)
```

Bang map user-facing:

| hs_phase_code | hs_lane_code | hs_business_code | hs_action_code goi y | action_type ky thuat |
|---|---|---|---|---|
| `P2` | `ADD` | `WR` | `ADD_WR` | `add_alert` |
| `P2` | `DEL` | `WR` | `DEL_WR` | `remove_alert` |
| `P2` | `ADD` | `VIO` | `ADD_VIO` | `add_violation_notice` |
| `P2` | `DEL` | `VIO` | `DEL_VIO` | `remove_violation_notice` |
| `P2` | `ADD` | `REVO` | `ADD_REVO` | `add_revocation_decision` |
| `P2` | `DEL` | `REVO` | `DEL_REVO` | `remove_revocation_decision` |
| `P2` | `ADD` | `SRC` | `ADD_SRC` | `add_alert_source` |
| `P2` | `DEL` | `SRC` | `DEL_SRC` | `remove_alert_source` |
| `P2` | `STAT` | `LOCK` | `STAT_LOCK` | `lock_business` |
| `P2` | `STAT` | `UNLOCK` | `STAT_UNLOCK` | `unlock_business` |

Mau:

```text
queue_review_work_ref:
BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_05

action_draft_work_ref:
BHS_<MSDN>__PHASE_2__LANE_<2D|2E|2F>__STEP_<.._03>

action_ref:
BHS_<MSDN>__PHASE_2__LANE_<2D|2E|2F>__STEP_<.._03>__ACTION_<000000NN>
```

Gate truoc live submit:

1. `draft_status = reviewed`
2. `governance_status in ('approved', 'auto_approved')`
3. Neu la action `WR / VIO / REVO` thi `count_review_status = verified`
4. Neu la action `remove_*` thi phai co `target locator`

Neu la action `remove_*`, phai co them:

- `target_table_code` hoac
- `target_row_code` hoac
- `target_portal_event_id` hoac
- `target_title_match`

## 3. Rule count review cho WR / VIO / REVO

Count-sensitive actions:

- `add_alert`
- `remove_alert`
- `add_violation_notice`
- `remove_violation_notice`
- `add_revocation_decision`
- `remove_revocation_decision`

Field bat buoc:

- `reviewed_warning_count_current`
- `reviewed_violation_count_current`
- `reviewed_revocation_count_current`
- `expected_warning_count_after`
- `expected_violation_count_after`
- `expected_revocation_count_after`

Cong thuc:

| Action | Rule |
|---|---|
| `add_alert` | `WR +1`, `VIO =`, `REVO =` |
| `remove_alert` | `WR -1`, `VIO =`, `REVO =` |
| `add_violation_notice` | `WR =`, `VIO +1`, `REVO =` |
| `remove_violation_notice` | `WR =`, `VIO -1`, `REVO =` |
| `add_revocation_decision` | `WR =`, `VIO =`, `REVO +1` |
| `remove_revocation_decision` | `WR =`, `VIO =`, `REVO -1` |

Rule bo sung:

- Chi nhom dang thao tac moi duoc thay doi.
- Hai nhom con lai phai giu nguyen.
- `remove_*` khong hop le neu current count cua nhom muc tieu = `0`.

## 4. Bang action catalog tong hop

| Action | Sub-phase | Muc dich | Input bat buoc | Count review | Verify toi thieu | Fallback chinh |
|---|---|---|---|---|---|---|
| `scrape_profile` | lookup | lay profile doanh nghiep | `ma_so_dn` | khong | mo duoc detail page + sync profile | `needs_review` |
| `add_alert` | add | tao canh bao moi | `ma_so_dn`, `tieu_de` | bat buoc | co event `alert` moi | `retrying` / `needs_review` |
| `add_violation_notice` | add | tao thong bao vi pham moi | `ma_so_dn`, `tieu_de`, `mo_ta` | bat buoc | co event `violation_notice` moi | `retrying` / `needs_review` |
| `add_revocation_decision` | add | tao quyet dinh thu hoi moi | `ma_so_dn`, `tieu_de`, `mo_ta` | bat buoc | co event `revocation` moi | `retrying` / `needs_review` |
| `add_alert_source` | add | them nguon canh bao / nguon du lieu (optional / portal-dependent) | `ma_so_dn`, `payload_note` hoac `extra_fields` | khong | co event `source_data` moi | `retrying` / `needs_review` |
| `remove_alert` | remove | go bo canh bao dang ton tai | `ma_so_dn`, `target_locator` | bat buoc | row `alert` muc tieu bien mat hoac bi danh dau da xoa | `retrying` / `needs_review` |
| `remove_violation_notice` | remove | go bo thong bao vi pham dang ton tai | `ma_so_dn`, `target_locator` | bat buoc | row `violation_notice` muc tieu bien mat hoac bi danh dau da xoa | `retrying` / `needs_review` |
| `remove_revocation_decision` | remove | go bo quyet dinh thu hoi dang ton tai | `ma_so_dn`, `target_locator` | bat buoc | row `revocation` muc tieu bien mat hoac bi danh dau da xoa | `retrying` / `needs_review` |
| `remove_alert_source` | remove | go bo nguon du lieu / canh bao dang ton tai | `ma_so_dn`, `target_locator` | khong | row `source_data` bien mat hoac bi danh dau da xoa | `retrying` / `needs_review` |
| `lock_business` | status | khoa doanh nghiep | `ma_so_dn`, ly do nghiep vu | khong | `trang_thai_khoa` doi sang khoa | `verify_failed` / `needs_review` |
| `unlock_business` | status | mo khoa doanh nghiep | `ma_so_dn`, ly do nghiep vu | khong | `trang_thai_khoa` doi sang mo khoa | `verify_failed` / `needs_review` |

## 5. Chi tiet tung action

### 5.0. Quick field matrix cho P2.1 ADD

Rule chon action:

- User-facing uu tien: `hs_phase_code + hs_lane_code + hs_business_code`
- Shortcut user-facing: `hs_action_code`
- `action_type` la fallback ky thuat, co the de trong neu da dung 1 trong 2 cach tren

6 field count review:

- `reviewed_warning_count_current`
- `reviewed_violation_count_current`
- `reviewed_revocation_count_current`
- `expected_warning_count_after`
- `expected_violation_count_after`
- `expected_revocation_count_after`

| hs_action_code | action_type | Nghiep vu | Bat buoc de queue draft | Khuyen nghi | Rule / note |
|---|---|---|---|---|---|
| `ADD_WR` | `add_alert` | them canh bao | `ma_so_dn`, `tieu_de`, `6 field count review` | `payload_note`, `mo_ta`, `evidence_files`, `governance_note` | khong dung `target_locator`; count review bat buoc |
| `ADD_VIO` | `add_violation_notice` | them vi pham | `ma_so_dn`, `tieu_de`, `mo_ta`, `6 field count review` | `ma_vi_pham`, `muc_do`, `payload_note`, `evidence_files`, `governance_note` | khong dung `target_locator`; count review bat buoc |
| `ADD_REVO` | `add_revocation_decision` | them thu hoi | `ma_so_dn`, `tieu_de`, `mo_ta`, `6 field count review` | `payload_note`, `evidence_files`, `governance_note` | khong dung `target_locator`; count review bat buoc |
| `ADD_SRC` | `add_alert_source` | them nguon du lieu / nguon canh bao | `ma_so_dn`, `payload_note` hoac `extra_fields` | `tieu_de`, `mo_ta`, `evidence_files`, `governance_note` | optional / portal-dependent; chi dung khi portal co form source rieng; khong can count review |

### 5.1. `add_alert`

- Bat buoc: `ma_so_dn`, `tieu_de`
- Khuyen nghi: `mo_ta`, `payload_note`, `evidence_files`
- Count review: co
- Verify: phai co row `alert` moi xuat hien sau submit

### 5.2. `add_violation_notice`

- Bat buoc: `ma_so_dn`, `tieu_de`, `mo_ta`
- Khuyen nghi: `ma_vi_pham`, `muc_do`, `payload_note`, `evidence_files`
- Count review: co
- Verify: phai co row `violation_notice` moi xuat hien sau submit

### 5.3. `add_revocation_decision`

- Bat buoc: `ma_so_dn`, `tieu_de`, `mo_ta`
- Khuyen nghi: `payload_note`, `evidence_files`
- Count review: co
- Verify: phai co row `revocation` moi xuat hien sau submit

### 5.4. `add_alert_source`

- Bat buoc: `ma_so_dn`, `payload_note` hoac `payload.extra_fields`
- Tinh chat: optional / portal-dependent, tam de du phong neu portal co man hinh them nguon rieng
- Count review: khong
- Verify: phai co row `source_data` moi xuat hien sau submit

### 5.5. `remove_alert`

- Bat buoc: `ma_so_dn`, `target_locator`
- Khuyen nghi: `payload_note`, `target_portal_event_id`, `target_row_code`, `target_title_match`
- Count review: co
- Verify: row `alert` muc tieu bien mat hoac bi danh dau da xoa

### 5.6. `remove_violation_notice`

- Bat buoc: `ma_so_dn`, `target_locator`
- Khuyen nghi: `payload_note`, `target_portal_event_id`, `target_row_code`, `target_title_match`
- Count review: co
- Verify: row `violation_notice` muc tieu bien mat hoac bi danh dau da xoa

### 5.7. `remove_revocation_decision`

- Bat buoc: `ma_so_dn`, `target_locator`
- Khuyen nghi: `payload_note`, `target_portal_event_id`, `target_row_code`, `target_title_match`
- Count review: co
- Verify: row `revocation` muc tieu bien mat hoac bi danh dau da xoa

### 5.8. `remove_alert_source`

- Bat buoc: `ma_so_dn`, `target_locator`
- Count review: khong
- Verify: row `source_data` muc tieu bien mat hoac bi danh dau da xoa

### 5.9. `lock_business`

- Bat buoc: `ma_so_dn`, `payload_note` hoac `extra_fields`
- Count review: khong
- Verify: `trang_thai_khoa = khoa`

### 5.10. `unlock_business`

- Bat buoc: `ma_so_dn`, `payload_note` hoac `extra_fields`
- Count review: khong
- Verify: `trang_thai_khoa = mo khoa`

## 6. Review truoc submit that

Review tai `view`:

- `v_submit_action_queue`
- `v_submit_add_queue` cho lane `THEM / ADD / INSERT`
- `v_submit_add_wr_queue` cho `ADD_WR`
- `v_submit_add_vio_queue` cho `ADD_VIO`
- `v_submit_add_revo_queue` cho `ADD_REVO`
- `v_submit_action_logs`
- `v_submit_evidence_queue`

SQL mau:

```sql
select
    portal_action_id,
    ma_so_dn,
    action_type,
    draft_status,
    governance_status,
    count_review_status,
    count_rule_pass_flag,
    target_table_code,
    target_row_code,
    submit_ready_flag
from v_submit_action_queue
order by created_at desc, portal_action_id desc;
```

## 7. Handoff rule

Model khac chi can nho:

```text
1. Queue truoc, submit sau.
2. WR / VIO / REVO phai dung cong thuc so dem.
3. Remove action phai co target locator.
4. Khong duoc bo qua draft/review.
```

## 8. Mixed BHS + PDF packet

1 `BHS` co the gom nhieu action hon hop:

- `remove_alert`
- `remove_violation_notice`
- `add_alert`
- `add_revocation_decision`

Rule packet:

- `1 row = 1 action`
- `1 packet = nhieu row`
- `PDF` di theo tung action row
- neu `shared PDF` thi lap lai `evidence_files` tren cac row lien quan
- dung cac field packet trong `payload.extra_fields`:
  - `case_packet_ref`
  - `queue_packet_ref`
  - `bhs_mixture_mode`
  - `action_sort_index`
  - `shared_evidence_ref`
  - `evidence_packet_code`
  - `evidence_group_role`
  - `pdf_policy`

View review packet:

```sql
select *
from v_submit_mixed_bhs_queue
order by case_packet_ref, action_sort_index, portal_action_id;
```
