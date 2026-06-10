# Portal History Log Mapping

Tai lieu nay chot mapping chi tiet cho `history log portal`.

Muc tieu:

- xac dinh portal co nhung loai event nao
- moi event map vao `enterprise_history_logs` ra sao
- event nao la lookup history
- event nao la submit result history
- dedup bang `portal_event_id` hay `event_hash`
- checkpoint/fallback/backup nao lien quan

Tai lieu nay la phase tiep theo sau:

- [PORTAL_TO_SUPABASE_FIELD_MAPPING.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PORTAL_TO_SUPABASE_FIELD_MAPPING.md)
- [SUPABASE_DATA_MODEL_PHASE_1A.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/SUPABASE_DATA_MODEL_PHASE_1A.md)

---

## 1. Tong quan

### 1.1. History log portal dung de lam gi

History log portal la noi ghi nhan:

- bien dong trang thai doanh nghiep
- canh bao
- thong bao vi pham
- quyet dinh thu hoi
- du lieu/nguon canh bao tu co quan khac
- ket qua submit online
- cac lan dong bo profile

No khong chi dung de xem lich su.

No con dung de:

- verify sau submit
- audit nghiep vu
- retry va doi soat
- backup sach de migration

### 1.2. Bang Supabase nhan du lieu

Bang chinh:

- `enterprise_history_logs`

Bang ho tro:

- `portal_actions`
- `portal_action_logs`
- `portal_snapshots`
- `workflow_checkpoints`

---

## 2. Cau truc bang dich

Bang dich hien tai:

| Cot `enterprise_history_logs` | Y nghia |
|---|---|
| `company_id` | doanh nghiep nao |
| `portal_action_id` | action nao tao/lay event nay |
| `history_type` | loai event |
| `portal_event_id` | ma event tren portal neu co |
| `event_hash` | hash dedup neu khong co id |
| `event_title` | tieu de event |
| `event_status` | trang thai event |
| `event_at` | thoi diem event tren portal |
| `raw_data` | du lieu goc |
| `normalized_data` | du lieu chuan hoa |
| `evidence_snapshot_id` | bang chung screenshot/html/trace |
| `created_at` | luc ghi vao Supabase |

---

## 3. Loai event portal can luu

Schema hien tai cho phep:

```text
profile
alert
violation_notice
revocation
status
submit_result
source_data
other
```

## 4. Mapping chi tiet tung loai history

### 4.1. `profile`

| Thuoc tinh | Mapping |
|---|---|
| Nguon | company detail page / profile sync |
| `history_type` | `profile` |
| `event_title` | `dong_bo_ho_so_doanh_nghiep` hoac tieu de profile snapshot |
| `event_status` | `synced` |
| `event_at` | thoi diem scrape |
| `raw_data` | field text goc tren portal |
| `normalized_data` | profile da chuan hoa |
| `portal_action_id` | action `scrape_profile` |
| `evidence_snapshot_id` | snapshot detail page neu co |

Dung de:

- giu dau moc moi lan sync profile
- doi soat profile truoc/sau khi portal thay doi

### 4.2. `status`

| Thuoc tinh | Mapping |
|---|---|
| Nguon | `Lich su trang thai`, `Trang thai doanh nghiep`, `Trang thai khoa` |
| `history_type` | `status` |
| `event_title` | VD: `dang_hoat_dong`, `khoa_doanh_nghiep`, `mo_khoa_doanh_nghiep` |
| `event_status` | gia tri status hien thi tren portal |
| `event_at` | ngay gio portal ghi nhan neu co |
| `raw_data` | text/history row goc |
| `normalized_data` | status code, old/new status, note |

Dung de:

- theo doi bien dong doanh nghiep
- verify action `lock_business` / `unlock_business`

### 4.3. `alert`

| Thuoc tinh | Mapping |
|---|---|
| Nguon | `Danh sach canh bao` |
| `history_type` | `alert` |
| `event_title` | tieu de canh bao |
| `event_status` | moi / da ghi nhan / da xu ly neu portal co |
| `event_at` | ngay tao/ban hanh |
| `raw_data` | row goc canh bao |
| `normalized_data` | ma canh bao, noi dung, nguon, trang thai |

Dung de:

- scrape lich su canh bao da co
- verify action `add_alert`

### 4.4. `violation_notice`

| Thuoc tinh | Mapping |
|---|---|
| Nguon | `Danh sach thong bao vi pham` |
| `history_type` | `violation_notice` |
| `event_title` | tieu de thong bao vi pham |
| `event_status` | moi / da gui / da xac nhan neu portal co |
| `event_at` | ngay thong bao |
| `raw_data` | row goc vi pham |
| `normalized_data` | ma vi pham, noi dung, severity, trang thai |

Dung de:

- scrape lich su thong bao vi pham
- verify action `add_violation_notice`

### 4.5. `revocation`

| Thuoc tinh | Mapping |
|---|---|
| Nguon | `Danh sach quyet dinh thu hoi` |
| `history_type` | `revocation` |
| `event_title` | tieu de/so quyet dinh thu hoi |
| `event_status` | moi / co hieu luc / huy / khac neu portal co |
| `event_at` | ngay quyet dinh |
| `raw_data` | row goc thu hoi |
| `normalized_data` | so quyet dinh, noi dung, trang thai, nguoi ky neu co |

Dung de:

- scrape lich su thu hoi
- verify action `add_revocation_decision`

### 4.6. `source_data`

| Thuoc tinh | Mapping |
|---|---|
| Nguon | `Nguon du lieu tu co quan khac` |
| `history_type` | `source_data` |
| `event_title` | ten nguon / tieu de nguon canh bao |
| `event_status` | active / inactive / da tiep nhan neu portal co |
| `event_at` | ngay ghi nhan |
| `raw_data` | row goc source data |
| `normalized_data` | co quan nguon, ma tham chieu, noi dung |

Dung de:

- verify action `add_alert_source`
- giu nguon canh bao de doi chieu

### 4.7. `submit_result`

| Thuoc tinh | Mapping |
|---|---|
| Nguon | ket qua submit form online |
| `history_type` | `submit_result` |
| `event_title` | ten action da submit |
| `event_status` | `submitted`, `verified`, `verify_failed`, `needs_review` |
| `event_at` | luc portal ghi nhan submit |
| `raw_data` | response/raw text tren portal sau submit |
| `normalized_data` | action_type, result_code, result_message, verification_summary |

Dung de:

- audit submit online
- verify action thanh cong hay khong
- backup migration cho nghiep vu submit

### 4.8. `other`

Dung cho:

- event chua phan loai kip
- event phat sinh tu portal trong tuong lai

Rule:

- phai co `raw_data`
- phai co `normalized_data.note`
- sau nay neu dung nhieu thi tach thanh `history_type` rieng

---

## 5. Mapping field event chi tiet

| Truong logic | Luu vao dau | Bat buoc | Ghi chu |
|---|---|---|---|
| `history_type` | `enterprise_history_logs.history_type` | Co | loai event |
| `portal_event_id` | `enterprise_history_logs.portal_event_id` | Khuyen nghi | neu portal co ma event |
| `event_hash` | `enterprise_history_logs.event_hash` | Co khi khong co `portal_event_id` | dung dedup |
| `event_title` | `enterprise_history_logs.event_title` | Co | tieu de de nguoi dung doc |
| `event_status` | `enterprise_history_logs.event_status` | Khong nhung rat nen co | cho verify/report |
| `event_at` | `enterprise_history_logs.event_at` | Khuyen nghi | ngay su kien that tren portal |
| `raw_row_text` | `raw_data.row_text` | Khong | giu nguyen text neu scrape bang table |
| `raw_html_fragment` | `raw_data.html_fragment` | Khong | phuc vu traceback |
| `normalized_code` | `normalized_data.code` | Khong | ma nghiep vu/event neu co |
| `normalized_summary` | `normalized_data.summary` | Khong | tom tat event |
| `source_screen` | `normalized_data.source_screen` | Khong | VD: `company_detail.alert_list` |
| `related_action_type` | `normalized_data.related_action_type` | Khong | lien ket submit/lookup |

---

## 6. Rule dedup

### 6.1. Neu portal co event id

Dung:

```text
company_id + history_type + portal_event_id
```

### 6.2. Neu portal khong co event id

Tao:

```text
event_hash = hash(company_id + history_type + normalized_data)
```

### 6.3. Rule van hanh

- uu tien `portal_event_id` neu co
- fallback sang `event_hash`
- khong duoc ghi trung event chi vi worker chay lai

---

## 7. Rule raw vs normalized cho history

### Raw data nen giu

- label goc tren portal
- text goc cua row/history item
- html fragment neu can
- portal_event_id goc neu co
- tieu de/so van ban goc

### Normalized data nen giu

- `history_type`
- `event_code`
- `event_summary`
- `related_action_type`
- `source_screen`
- `verification_result`
- field date da doi ve format chuan

---

## 8. Checkpoint cho history sync

| Checkpoint | Y nghia |
|---|---|
| `history_lookup_started` | bat dau doc lich su |
| `history_section_opened` | mo duoc section lich su/danh sach |
| `history_row_scraped` | da doc duoc row/event |
| `history_dedup_checked` | da check trung event |
| `history_synced` | da ghi vao `enterprise_history_logs` |
| `history_partial` | chi doc duoc mot phan |
| `history_needs_review` | UI/du lieu bat thuong, can xem tay |

---

## 9. Fallback cho history

| Tinh huong | Fallback |
|---|---|
| Khong mo duoc section lich su | `needs_review` + screenshot/html |
| Event khong co id va du lieu thieu | tao `event_hash` tu phan con lai, neu qua thieu thi `other` |
| UI thay doi | ghi `portal_action_logs`, chup evidence, khong ghi event doan mò |
| Scrape duoc mot phan | ghi `history_partial` checkpoint |
| Verify submit khong thay event moi | `verify_failed` hoac `needs_review` |

---

## 10. Mapping event -> action verify

| action_type | History can thay sau submit | Ket qua verify toi thieu |
|---|---|---|
| `add_alert` | 1 event `alert` moi | event moi xuat hien trong danh sach canh bao |
| `add_violation_notice` | 1 event `violation_notice` moi | event moi xuat hien trong danh sach vi pham |
| `add_revocation_decision` | 1 event `revocation` moi | event moi xuat hien trong danh sach thu hoi |
| `add_alert_source` | 1 event `source_data` moi | source moi xuat hien trong danh sach nguon |
| `lock_business` | 1 event `status` moi | trang thai khoa doi va co dau vet |
| `unlock_business` | 1 event `status` moi | trang thai mo khoa doi va co dau vet |
| `scrape_profile` | 1 event `profile` moi hoac update profile snapshot | profile sync thanh cong |

---

## 11. Visualization

```mermaid
flowchart TD
    A["Portal history section"] --> B["Scrape raw event row"]
    B --> C["Normalize event"]
    C --> D{"Co portal_event_id?"}
    D -- "Co" --> E["Dedup bang portal_event_id"]
    D -- "Khong" --> F["Tao event_hash"]
    E --> G["Write enterprise_history_logs"]
    F --> G
    G --> H["Link portal_action_id + evidence_snapshot_id"]
    H --> I["Checkpoint history_synced"]
```

## 12. Root - Branch - Leaf

```text
ROOT: Portal History Log
|
|-- BRANCH: Lookup History
|   |-- LEAF: profile
|   |-- LEAF: status
|   |-- LEAF: alert
|   |-- LEAF: violation_notice
|   |-- LEAF: revocation
|   `-- LEAF: source_data
|
|-- BRANCH: Submit Verification History
|   |-- LEAF: submit_result
|   |-- LEAF: related action verify
|   `-- LEAF: status change verify
|
|-- BRANCH: Dedup
|   |-- LEAF: portal_event_id
|   `-- LEAF: event_hash
|
`-- BRANCH: Safety
    |-- LEAF: raw_data
    |-- LEAF: normalized_data
    |-- LEAF: checkpoint
    |-- LEAF: fallback
    `-- LEAF: evidence snapshot
```

## 13. Ket luan

File nay chot:

- portal history co nhung event nao
- moi event vao `enterprise_history_logs` ra sao
- submit verify can thay event gi
- dedup theo cach nao

Buoc tiep theo hop ly nhat la:

```text
chot action submit
-> required input
-> required PDF
-> expected verify
```
