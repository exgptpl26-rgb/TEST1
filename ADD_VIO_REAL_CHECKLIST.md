# ADD_VIO Real Checklist

> YOU ARE HERE (Ban dang o day)
>
> - Business root (Root nghiep vu): `BHS_0313644161`
> - Portal module (Module portal): `EntViolation`
> - Portal mode (Che do portal): `Create`
> - Portal URL pattern: `/EntViolation/Create/{enterprise_id}`
> - Current live page (Trang dang thao tac): `/EntViolation/Create/2823598`
> - Phase (Giai doan): `P2.1 ADD`
> - Lane (Nhanh nghiep vu): `ADD_VIO`
> - Rule: Chi duoc di tiep khi tick du checklist bat buoc
> - Dynamic rule: so o input text ben duoi chi dung cho session hien tai, co the doi neu doi option/field ky thuat

## 1. Session identity checklist

| Tick | User nhin tren portal | Technical note | Status |
|---|---|---|---|
| `[ ]` | Dang dung ho so `0313644161` | `ROOT = BHS_0313644161` | bat buoc |
| `[ ]` | Dang o trang them vi pham | `module = EntViolation`, `mode = Create` | bat buoc |
| `[ ]` | URL dung enterprise id | `/EntViolation/Create/2823598` | bat buoc |
| `[ ]` | VPN dang on dinh | network pre-submit gate | bat buoc |

## 2. Variant gate checklist

Chu giai `variant` cho user:

```text
Variant = nhanh form portal mo ra sau khi chon 1 dong trong "Truong hop vi pham".
```

Luu y rieng:

- Portal co 2 dong cung ten `V/v vi pham cua doanh nghiep thuoc truong hop phai thu hoi GCN DKDN`.
- Dong 1 la `VPTH_LDN`, gia tri ky thuat `REV_REASON_TYPE_ID=01`, `technical_node_index=1`.
- Dong 2 la `VPTH_TA`, gia tri ky thuat `REV_REASON_TYPE_ID=90`, `technical_node_index=2`.
- Hai dong nay khong duoc xem la mot, vi click co the ra field/input text khac nhau.

| Tick | Portal field | Technical field | Technical type | Selector | Gia tri can chot | Status |
|---|---|---|---|---|---|---|
| `[ ]` | `Truong hop vi pham` | `VIO_CASE` | `variant_gate_select (field cha mo bien the form)` | `#REV_REASON_TYPE_ID` | `01` hoac variant dang dung | bat buoc |
| `[ ]` | `Can cu vi pham` | `VIO_BASIS` | `child_select2 (field con phu thuoc variant)` | `#SOURCE_REV_ID` | chon 1 ma basis hop le | bat buoc |

Basis options da xac nhan hien tai:

```text
001, 002, 034, 045, 011, 067, 068, 069, 070
```

## 3. Date field checklist

| Tick | Portal field | Technical field | Technical type | Selector | Gia tri thuc te | Review |
|---|---|---|---|---|---|---|
| `[ ]` | `Ngay bat dau thoi han` | `VIO_START_DATE` | `date_input (date field bat dau)` | `#START_DATE` | `____/____/________` | user review |
| `[ ]` | `Ngay ket thuc thoi han` | `VIO_END_DATE` | `date_input (date field ket thuc)` | `#END_DATE` | `____/____/________` | user review |
| `[ ]` | `Ngay canh bao tren he thong` | `VIO_ALERT_DATE` | `date_input (date field canh bao)` | `#ALERT_DATE` | `____/____/________` | user review |

Rule review:

- `VIO_END_DATE - VIO_START_DATE` phai khop logic nghiep vu
- `VIO_ALERT_DATE` phai dung voi muc dich hien thi canh bao tren he thong
- Neu user thay doi ngay, phai review lai toan bo 3 ngay

## 4. Text field checklist

### 4A. User guide theo khung nhap tren portal

| Thu tu user nhin | Khung nhap user thay tren portal | Day la o nao | Technical field | Selector | User nen dien gi vao day |
|---|---|---|---|---|---|
| `CanCu_CELL_01` | `Can cu` | o nhap can cu phap ly / van ban can cu | `VIO_SOURCE_TEXT` | `#SOURCE_REVOCATION` | Luat, Nghi dinh, Thong tu, Cong van, so hieu van ban, ngay ban hanh |
| `LyDo_CELL_02` | `Ly do/Yeu cau bao cao cu the` | o nhap ly do vi pham / yeu cau bao cao cu the | `VIO_REASON_TEXT` | `#REASON_REMOVAL` | 1 cau hoac 1 doan tom tat doanh nghiep vi pham theo truong hop nao |
| `NoiDung_CELL_03` | `Noi dung` | o nhap noi dung thong bao se hien tren portal | `VIO_DECISION_TEXT` | `#DECISION_VIOLATION` | Cau thong bao chinh, noi dung yeu cau, noi dung dang tai |
| `NoiNhan_CELL_04` | `Noi nhan` | o nhap danh sach noi nhan / don vi nhan | `VIO_RECEIVED_TEXT` | `#RECEIVED_VIOLATION` | Danh sach co quan, ca nhan, noi luu |

Rule user-facing:

- User co the nhin theo `CanCu_CELL_01 -> LyDo_CELL_02 -> NoiDung_CELL_03 -> NoiNhan_CELL_04`, khong can nho selector.
- Neu muon noi ngan hon, user co the goi `CELL_01 -> CELL_02 -> CELL_03 -> CELL_04`.
- Khi model/noi bo ky thuat lam viec thi van doi chieu bang `technical field + selector`.
- Neu chi co file Excel/CSV ma chua mo portal, user van co the hieu:
  - `violation_source_text` = `CanCu_CELL_01`
  - `violation_reason_text` = `LyDo_CELL_02`
  - `violation_decision_text` = `NoiDung_CELL_03`
  - `violation_received_text` = `NoiNhan_CELL_04`

Bang ma hoa khung:

| REGION_CODE | CELL | User co the goi |
|---|---|---|
| `VIO_TXT_01` | `CanCu_CELL_01` | `CanCu_CELL_01`, `CELL_01`, `K1` |
| `VIO_TXT_02` | `LyDo_CELL_02` | `LyDo_CELL_02`, `CELL_02`, `K2` |
| `VIO_TXT_03` | `NoiDung_CELL_03` | `NoiDung_CELL_03`, `CELL_03`, `K3` |
| `VIO_TXT_04` | `NoiNhan_CELL_04` | `NoiNhan_CELL_04`, `CELL_04`, `K4` |

Rule:

- user co the noi theo `REGION_CODE`
- uu tien noi theo `CanCu_CELL_01/LyDo_CELL_02/NoiDung_CELL_03/NoiNhan_CELL_04`
- co the noi ngan hon theo `CELL_01/CELL_02/CELL_03/CELL_04`
- `K1/K2/K3/K4` chi la alias cu de tuong thich
- tool phai doi chieu ve dung `FIELD_CODE + selector`

| Tick | Portal field | Technical field | Technical type | Selector | Bat buoc | Noi dung da nhap / da review |
|---|---|---|---|---|---|---|
| `[ ]` | `Can cu` | `VIO_SOURCE_TEXT` | `textarea` | `#SOURCE_REVOCATION` | co | `................................` |
| `[ ]` | `Ly do/Yeu cau bao cao cu the` | `VIO_REASON_TEXT` | `textarea` | `#REASON_REMOVAL` | co | `................................` |
| `[ ]` | `Noi dung` | `VIO_DECISION_TEXT` | `textarea` | `#DECISION_VIOLATION` | co | `................................` |
| `[ ]` | `Noi nhan` | `VIO_RECEIVED_TEXT` | `textarea` | `#RECEIVED_VIOLATION` | khong | `................................` |

Rule review:

- `Can cu`, `Ly do/Yeu cau bao cao cu the`, va `Noi dung` la 3 field text bat buoc
- Moi text input phai duoc user review rieng truoc khi luu
- Neu co `Noi nhan`, van phai trace text theo `action_ref`

## 5. Review gate checklist

| Tick | Dieu kien review | Status |
|---|---|---|
| `[ ]` | Da doi chieu dung `MSDN` va dung ho so | bat buoc |
| `[ ]` | Da doi chieu dung `Truong hop vi pham` | bat buoc |
| `[ ]` | Da doi chieu dung `Can cu vi pham` | bat buoc |
| `[ ]` | Da review lai 3 field ngay | bat buoc |
| `[ ]` | Da review lai 3 field text bat buoc | bat buoc |
| `[ ]` | Neu co `Noi nhan`, da review them | conditional |
| `[ ]` | User xac nhan san sang cho live-risk button | bat buoc |

## 6. Live-risk button checkpoint

| Tick | Portal button | Technical code | Technical type | Risk level | Dieu kien moi duoc bam |
|---|---|---|---|---|---|
| `[ ]` | `Luu thong tin` | `VIO_SAVE` | `action_button` | `live-risk` | Chi bam khi tat ca checklist tren da duoc tick |

## 7. Final go / no-go

| Tick | Ket luan | Hanh dong |
|---|---|---|
| `[ ]` | `GO` | Du dieu kien de bam `Luu thong tin` |
| `[ ]` | `NO-GO` | Dung lai, sua field thieu/sai, khong bam tiep |

## 7A. Post-save branch checklist

Sau khi bam `Luu thong tin`, session co the mo ra 1 branch moi.

Branch nay phai duoc trace rieng, khong xem chung voi branch fill input.

```text
ROOT: BHS_0313644161
-> BRANCH: P2.1 ADD / ADD_VIO / POST_SAVE
-> LEAF: VIO_POSTSAVE_PRINT_INFO
-> LEAF: VIO_POSTSAVE_EDIT_INFO
```

Leaf can trace:

| Tick | Portal item | Technical code | Technical type | Trace step bat buoc |
|---|---|---|---|---|
| `[ ]` | `Luu thong tin` vua thanh cong | `VIO_SAVE_RESULT` | `post_save_state` | `add_vio_save_succeeded` |
| `[ ]` | `In thong tin` | `VIO_POSTSAVE_PRINT_INFO` | `action_link` | `add_vio_print_info_clicked` |
| `[ ]` | Da review text trong modal in | `VIO_PRINT_REVIEW_GATE` | `review_gate` | `post_save_print_review_gate_passed` |
| `[ ]` | PDF bat dau tai ve | `VIO_POSTSAVE_PRINT_DOWNLOAD` | `download_artifact` | `add_vio_print_info_download_started` |
| `[ ]` | PDF da luu xong | `VIO_POSTSAVE_PRINT_DOWNLOAD` | `download_artifact` | `add_vio_print_info_download_saved` |
| `[ ]` | `Sua thong tin` | `VIO_POSTSAVE_EDIT_INFO` | `action_link` | `add_vio_edit_info_clicked` |

Rule naming file PDF:

```text
DD.MM.YY_ADD_VIO_<CO_QUAN_UPLOAD>_<MSDN>.pdf
```

Vi du phien nay:

```text
26.05.26_ADD_VIO_THUE_0313644161.pdf
```

Comment guide:

- `DD.MM.YY` = ngay tao phieu in / print created date
- `ADD_VIO` = noi dung thuc hien / operation code
- `<CO_QUAN_UPLOAD>` = co quan upload, vi du `THUE`, `TOAAN`, `THIHANHAN`
- `<MSDN>` = ma so doanh nghiep

Rule review truoc khi in:

- Neu modal `#FormPrint` con text default/chua review, worker phai block truoc khi bam nut `In`.
- Report bat buoc: `post_save_print_review_gate.json`.
- Mac dinh luon block neu chua co xac nhan review, ke ca khi detector khong thay marker default.
- Chi duoc tiep tuc khi user da review va chay voi flag `--review-confirmed`.
- File `.bat` chi cho qua khi user go dung `YES` tai cau hoi review.

Worker / runner:

- Python: `portal_print_draft_worker.py`
- BAT: `run_portal_print_draft_worker.bat`
- Input toi thieu: `detail_url`, `MSDN`, `operation_code`, `agency_code`

Rule trace sau save:

- Phai ghi `portal_action_logs`
- Phai ghi `workflow_checkpoints`
- Neu co file PDF tai ve, phai dang ky them artifact vao `portal_snapshots`
- Metadata artifact toi thieu:
  `root_code`, `artifact_code`, `ma_so_dn`, `downloaded_at`, `file_name`, `file_path`

## 8. Root -> Branch -> Leaf

```text
ROOT: BHS_0313644161
|
`-- BRANCH: P2.1 ADD / ADD_VIO
    |-- LEAF: VIO_CASE
    |-- LEAF: VIO_BASIS
    |-- LEAF: VIO_START_DATE
    |-- LEAF: VIO_END_DATE
    |-- LEAF: VIO_ALERT_DATE
    |-- LEAF: VIO_SOURCE_TEXT
    |-- LEAF: VIO_REASON_TEXT
    |-- LEAF: VIO_DECISION_TEXT
    |-- LEAF: VIO_RECEIVED_TEXT
    `-- LEAF: VIO_SAVE
```
