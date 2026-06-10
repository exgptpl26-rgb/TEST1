# Enterprise Scale Behavior Policy Model

Tai lieu nay chot phuong an toi uu cho bai toan:

1. vua quan ly ho so doanh nghiep scale lon
2. vua submit / review / surveil / add / remove
3. vua giu du lieu khong miss
4. vua phan loai hanh vi de de ra chinh sach xu ly

## 1. Nguyen tac toi uu

Khong tron tat ca vao mot lop.

He thong nen tach thanh 5 lop:

```text
Lop 1. ROOT master
-> 1 doanh nghiep = 1 ROOT BHS

Lop 2. Current state (trang thai moi nhat)
-> dung de quan ly va ra quyet dinh nhanh

Lop 3. Operational workflow
-> submit / review / add / remove / verify / upload

Lop 4. Append history
-> giu lich su thay doi nghiep vu va log su kien

Lop 5. Analytics / behavior / policy
-> khong ghi de len du lieu goc
-> chi doc tu current + history + workflow de xep nhom
```

Y nghia:

- du lieu goc van sach
- lop operational khong lam roi lop history
- lop policy chi la lop suy luan, khong duoc phep sua raw data

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: master profile
|   |-- LEAF: companies
|   `-- LEAF: company_portal_profiles
|
|-- BRANCH: current state
|   |-- LEAF: v_current_company_snapshot
|   |-- LEAF: v_current_portal_detail_facts
|   `-- LEAF: v_current_portal_table_cells
|
|-- BRANCH: operational workflow
|   |-- LEAF: portal_actions
|   |-- LEAF: portal_action_logs
|   |-- LEAF: workflow_checkpoints
|   `-- LEAF: portal_evidence_uploads
|
|-- BRANCH: append history
|   `-- LEAF: enterprise_history_logs
|
`-- BRANCH: behavior + policy
    |-- LEAF: v_current_portal_issue_counts
    |-- LEAF: v_enterprise_caseboard
    |-- LEAF: v_enterprise_behavior_tags
    `-- LEAF: v_enterprise_policy_queue
```

## 3. Khong miss du lieu bang cach nao

No-miss rule:

```text
raw = giu
current = upsert / refresh
history = append
workflow = trace + checkpoint + retry/fallback
analytics = derive only
```

Dieu nay co nghia:

- `companies` + `company_portal_profiles` = latest master
- `enterprise_history_logs` = append lich su nghiep vu
- `portal_action_logs` = technical trace log
- `workflow_checkpoints` = moc an toan de resume
- `v_enterprise_*` = chi la view phan tich, xoa/rebuild duoc

## 4. View moi de scale-up

### 4.1. `view` tong quan doanh nghiep

`v_enterprise_caseboard`

Dung de:

- 1 row = 1 doanh nghiep
- xem nhanh issue hien tai
- xem backlog submit
- xem do phuc tap hanh vi
- xem lane chinh sach uu tien

Field chinh:

- `current_warning_count`
- `current_violation_count`
- `current_revocation_count`
- `current_standardization_count`
- `history_log_count`
- `history_type_diversity_count`
- `pending_review_action_count`
- `queued_action_count`
- `monitor_priority_code`
- `behavior_complexity_code`
- `primary_policy_lane_code`

### 4.2. `view` nhan dien hanh vi

`v_enterprise_behavior_tags`

1 doanh nghiep co the co nhieu `behavior tags`.

Vi du:

- `issue_warning_present`
- `issue_violation_present`
- `issue_revocation_present`
- `status_locked`
- `workflow_pending_review`
- `workflow_ready_submit`
- `history_dense`
- `history_diverse`
- `data_standardization_present`
- `status_inactive_or_closed`

Muc dich:

- gop nhom doanh nghiep theo hanh vi giong nhau
- khong bi ep 1 doanh nghiep chi duoc 1 loai

### 4.3. `view` chinh sach / queue uu tien

`v_enterprise_policy_queue`

Dung de chot:

- doanh nghiep nay nen xu ly theo lane nao
- tan suat theo doi de xuat
- next step nghiep vu

Vi du `primary_policy_lane_code`:

- `revocation_control`
- `lock_control`
- `violation_remediation`
- `submit_review_backlog`
- `submit_execution_ready`
- `warning_watch`
- `data_standardization_watch`
- `inactive_or_closed`
- `clean_monitor`

## 5. Cach nhom hanh vi de bot va user cung de hieu

De tranh roi, khong nhom theo text free-form.

Hay nhom theo 4 truc:

### 5.1. Truc issue hien tai (current issue axis)

- warning
- violation
- revocation
- standardization

### 5.2. Truc workflow (operational axis)

- draft review pending
- queued ready
- rejected
- pdf required

### 5.3. Truc history (history axis)

- log it
- log day
- it loai hanh vi
- nhieu loai hanh vi

### 5.4. Truc status (status axis)

- dang hoat dong
- khong con hoat dong
- bi khoa
- dang hau kiem / canh bao / vi pham

## 6. Chinh sach de xuat (policy suggestion)

| Policy lane | Khi nao vao lane nay | Huong xu ly |
|---|---|---|
| `revocation_control` | co thu hoi | uu tien cao nhat, review bang chung va quyet dinh kiem soat |
| `lock_control` | dang bi khoa | xac dinh ly do khoa, co cho tiep tuc workflow hay khong |
| `violation_remediation` | co vi pham | gop nhom vi pham va lap ke hoach khac phuc |
| `submit_review_backlog` | nhieu phieu cho duyet | clear backlog truoc khi them intake moi |
| `submit_execution_ready` | da duyet xong, cho submit | thuc thi co giam sat + write-back |
| `warning_watch` | moi co canh bao | theo doi va ngan leo thang len vi pham |
| `data_standardization_watch` | co van de chuan hoa | lam sach du lieu va chuan hoa field/table |
| `inactive_or_closed` | khong con hoat dong | luu archive sach, theo doi thap |
| `clean_monitor` | sach, khong issue | chi monitor dinh ky |

## 7. SQL query nen dung

### 7.1. Lay bang dieu hanh tong quan

```sql
select *
from v_enterprise_caseboard
order by
    case monitor_priority_code
        when 'critical' then 1
        when 'high' then 2
        when 'medium' then 3
        else 4
    end,
    ma_so_dn;
```

### 7.2. Lay nhom doanh nghiep co hanh vi giong nhau

```sql
select behavior_tag_code, count(*) as enterprise_count
from v_enterprise_behavior_tags
group by behavior_tag_code
order by enterprise_count desc, behavior_tag_code;
```

### 7.3. Lay queue chinh sach uu tien

```sql
select *
from v_enterprise_policy_queue
order by
    case monitor_priority_code
        when 'critical' then 1
        when 'high' then 2
        when 'medium' then 3
        else 4
    end,
    ma_so_dn;
```

### 7.4. Lay doanh nghiep co backlog can clear truoc

```sql
select *
from v_enterprise_caseboard
where pending_review_action_count > 0
order by pending_review_action_count desc, ma_so_dn;
```

## 8. Cach van hanh de khong roi

Trinh tu khuyen nghi:

```text
Buoc 1. Xem v_enterprise_caseboard
-> biet doanh nghiep nao dang critical/high/medium/low

Buoc 2. Xem v_enterprise_policy_queue
-> biet nen xu ly theo lane nao truoc

Buoc 3. Neu can gop nhom
-> xem v_enterprise_behavior_tags

Buoc 4. Neu can thao tac chi tiet
-> quay lai portal_actions / enterprise_history_logs / current tables
```

## 9. Ket luan

Phuong an toi uu nhat cho giai doan nay khong phai la them that nhieu bang moi.

Phuong an toi uu la:

```text
giu data goc gon va sach
+ tach current / history / workflow
+ them lop view dieu hanh + view hanh vi + view policy
```

Nhu vay:

- scale lon van de xem
- khong miss raw data
- khong roi khi submit/add/remove
- co the thong ke hanh vi va dua ra chinh sach
- de handoff cho model khac va de migrate sau nay
