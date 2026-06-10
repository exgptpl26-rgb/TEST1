# Portal Form Codebook

Tai lieu nay dung de ma hoa field/option/button tren portal that bang ma ngan.

Muc tieu:

- user chi can nhap ma
- tool tu chon dung field ky thuat
- khi portal doi selector thi giu nguyen ma user-facing
- de model khac tiep quan nhanh
- co chu thich/ghi nho de user khong can nho nguyen cau chu tren portal

Nguyen tac tong cho toan bo field ky thuat portal:

```text
Tat ca ma hoa phai di theo thu tu thao tac that:
ROOT -> BRANCH -> LEAF
```

Noi cach khac:

- user click/chon gi truoc thi ma dat truoc
- user click/chon gi sau thi ma dat sau
- action code la lop root
- field cha / variant gate la lop branch
- field con / can cu / input region la lop leaf

## 0. Nguyen tac nho nhanh cho user

Moi ma trong codebook nen doc theo 4 lop:

| Lop | User can nho gi | Vi du |
|---|---|---|
| `CODE` | ma ngan de nhap | `ADD_VIO` |
| `LABEL` | ten nghiep vu de doc | `Them thong bao vi pham` |
| `PORTAL TEXT` | cau chu that tren portal | `Them vi pham` |
| `INFO NOTE` | ghi chu ngan de tranh nham | `Nut live-risk, phai review truoc khi bam` |
| `REGION CODE` | ma ngan cho khung nhap user thay | `VIO_TXT_01` |

Neu user quen cau chu tren portal, uu tien tra 4 thong tin tren truoc khi thao tac.

## 1. Cau truc ma

```text
ACTION_CODE
VARIANT_CODE
FIELD_CODE
REGION_CODE
BUTTON_CODE
```

Vi du:

```text
ADD_VIO
VIO01
VIO_START_DATE
VIO_SAVE
```

## 2. File cau hinh

File that:

```text
config/portal/portal_form_codebook.json
```

File mau:

```text
config/portal/portal_form_codebook.template.json
```

Helper Python:

```text
portal_form_codebook.py
```

## 2A. Lop thong tin goi nho (memory/info layer)

Moi action/variant/field/button co the co them:

| Thuoc tinh | Y nghia |
|---|---|
| `portal_text_exact` | cau chu hien thi that tren portal |
| `user_hint_vi` | chu thich ngan de user nho nhanh |
| `when_to_use` | dung khi nao |
| `memory_tag` | cau nho ngan bang ma |

Muc tieu:

- user khong can nho nguyen van cau dai tren portal
- chi can nho ma ngan + ghi chu ngan
- tool van giu duoc lien ket voi text that cua portal

## 2B. Glossary (bang chu giai ma)

Bang chu giai nam trong `config/portal/portal_form_codebook.json`.

| Ma | Nghia VI | Nghia EN | Portal example |
|---|---|---|---|
| `ACTION_CODE` | ma hanh dong | Action code | `ADD_VIO` |
| `VARIANT_CODE` | ma bien the | Variant code | `VIO01` |
| `CASE_CODE` | ma truong hop | Case code | `VPTH` |
| `FIELD_CODE` | ma truong ky thuat | Field code | `VIO_BASIS` |
| `REGION_CODE` | ma vung nhap | Input region code | `VIO_TXT_01` |
| `BUTTON_CODE` | ma nut thao tac | Button code | `VIO_SAVE` |
| `VARIANT_GATE` | cong bien the / field cha | Variant gate | `VIO_CASE` |

## 3. Variant ADD_VIO da quan sat

## 2C. CASE_CODE chuan toan project

`CASE_CODE` la ma viet tat cua text tren `field cha / variant gate`.
No nam o lop `BRANCH` trong `ROOT -> BRANCH -> LEAF`.

Chu giai de user hieu `variant`:

```text
Variant = nhanh hien thi/thao tac ma portal mo ra sau khi user chon 1 dong trong field cha.
```

Noi de hieu:

- cung mot ten hien thi van co the la 2 dong ky thuat khac nhau
- moi dong co the lam portal hien ra bo field/input text khac nhau
- do do tool phai chon theo `portal_option_value` va `variant_signature`, khong chi nhin text

Trong project nay:

- `VPTH_LDN` = dong thu nhat trong `Truong hop vi pham`, value `01`, nghia vu thu hoi theo Luat Doanh nghiep
- `VPTH_TA` = dong thu hai trong `Truong hop vi pham`, value `90`, nghia vu thu hoi theo Toa an
- user thay 2 dong cung ten, nhung automation phai xem la 2 variant khac nhau

Bang chot hien tai:

| CASE_CODE | Text portal / nguon dat ten | Dung cho | Ghi chu |
|---|---|---|---|
| `VPTH` | `V/v vi pham cua doanh nghiep thuoc truong hop thu hoi GCN DKDN` | `ADD_VIO` | nhom cha, khong dung truc tiep neu co option trung |
| `VPTH_LDN` | option node thu nhat, `value=01` | `ADD_VIO` | user-facing/business code cho thu hoi theo Luat Doanh nghiep |
| `VPTH_TA` | option node thu hai, `value=90` | `ADD_VIO` | user-facing/business code cho thu hoi theo Toa an |
| `CBK` | `Canh bao khac` | `ADD_WR` hoac lane co canh bao khac | lay theo text field |
| `YCDNBC` | `Yeu cau doanh nghiep bao cao` | `ADD_WR` hoac lane yeu cau bao cao | dung `YCDNBC`, khong dung `YCBDN` |
| `THUHOI` | `Thu hoi` | `ADD_REVO/DEL_REVO` hoac lane thu hoi | dung khi nghiep vu la thu hoi |

Rule rieng cho `VPTH_LDN` va `VPTH_TA`:

- `VPTH_LDN` la `CASE_CODE`/branch cua dong 1, nghia vu thu hoi theo Luat Doanh nghiep.
- `VPTH_TA` la `CASE_CODE`/branch cua dong 2, nghia vu thu hoi theo Toa an.
- Khi can trace node ky thuat, van phai giu them:
  - `VPTH_LDN -> technical_node_index=1, portal_option_value=01`
  - `VPTH_TA -> technical_node_index=2, portal_option_value=90`
- Live check ngay `2026-05-23` xac nhan `value=90` chon duoc tren portal that, nhung label hien thi o field cha van trung voi `value=01`.
- Test doi chieu that `01` va `90` ngay `2026-05-24` xac nhan:
  `01` co nhieu basis option (`001, 002, 034, 045, 011, 067, 068, 069, 070`),
  con `90` chi con 1 basis option duy nhat: `090 = Theo quyet dinh cua Toa an`.
- Cung session live do, muc `3. Tai lieu dinh kem` hien cac dong nhu `Ban an, quyet dinh cua Toa an`, `Van ban cua co quan thi hanh an dan su`; day la dau hieu giao dien ung ho branch `VPTH_TA`.
- Tool phai doc theo thu tu click that: action truoc, field cha sau, field con tiep theo.

Ma tom tat user-facing da chot:

```text
ADD_VIO_VPTH_TA_090
```

Rule resolve:

```text
ADD_VIO_VPTH_TA_090
-> VPTH_TA
-> REV_REASON_TYPE_ID = 90
-> VIO_BASIS = 090
```

## Create session code list

Danh sach ma chot gon cho phien `ADD_VIO / Create`:

| Code | Loai | Portal label / muc | Selector / meaning |
|---|---|---|---|
| `VIO_SEC_01 (DN)` | `section_code` | `1. Thong tin doanh nghiep` | khu thong tin doanh nghiep |
| `VIO_SEC_02 (VP)` | `section_code` | `2. Thong tin vi pham` | khu field nhap vi pham |
| `VIO_SEC_03 (TLDK)` | `section_code` | `3. Tai lieu dinh kem` | khu upload file |
| `VIO_CASE (Case)` | `variant_gate field` | `Truong hop vi pham` | `#REV_REASON_TYPE_ID` |
| `VIO_BASIS (Basis)` | `child_select field` | `Can cu vi pham` | `#SOURCE_REV_ID` |
| `VIO_START_DATE (Start)` | `date field` | `Ngay bat dau thoi han` | `#START_DATE` |
| `VIO_END_DATE (End)` | `date field` | `Ngay ket thuc thoi han` | `#END_DATE` |
| `VIO_ALERT_DATE (Alert)` | `date field` | `Ngay canh bao tren he thong` | `#ALERT_DATE` |
| `VIO_TXT_01 (CanCu_CELL_01)` | `text cell` | `Can cu` | `#SOURCE_REVOCATION` |
| `VIO_TXT_02 (LyDo_CELL_02)` | `text cell` | `Ly do/Yeu cau bao cao cu the` | `#REASON_REMOVAL` |
| `VIO_TXT_03 (NoiDung_CELL_03)` | `text cell` | `Noi dung` | `#DECISION_VIOLATION` |
| `VIO_TXT_04 (NoiNhan_CELL_04)` | `text cell` | `Noi nhan` | `#RECEIVED_VIOLATION` |
| `VIO_UP_01 (Toa an)` | `upload_row_code` | `Ban an, quyet dinh cua Toa an` | row upload 1 |
| `VIO_UP_02 (Thi hanh an)` | `upload_row_code` | `Van ban cua co quan thi hanh an dan su` | row upload 2 |
| `VIO_UP_03 (Thue)` | `upload_row_code` | `Van ban cua co quan thue` | row upload 3 |
| `VIO_UP_04 (Cong an)` | `upload_row_code` | `Van ban cua co quan cong an` | row upload 4 |
| `VIO_UP_05 (Thanh tra)` | `upload_row_code` | `Ket luan cua co quan thanh tra` | row upload 5 |
| `VIO_UP_06 (DKKD)` | `upload_row_code` | `Thong bao vi pham cua Phong Dang ky kinh doanh` | row upload 6 |
| `VIO_UP_07 (Khac)` | `upload_row_code` | `Khac` | row upload 7 |
| `VIO_SAVE (Save)` | `button_code` | `Luu thong tin` | live-risk save button |
| `VIO_POSTSAVE_PRINT_INFO (Print)` | `post_save_leaf_code` | `In thong tin` | branch sau save; chua chot selector that |
| `VIO_POSTSAVE_EDIT_INFO (Edit)` | `post_save_leaf_code` | `Sua thong tin` | branch sau save; chua chot selector that |
| `VIO_POSTSAVE_PRINT_DOWNLOAD (Download)` | `post_save_leaf_code` | `Tai file PDF in thong tin` | artifact download sau khi bam `In thong tin` |

## 3A. Mock Test Rule cho portal that

Muc tieu:

- khong "nho bang hoi thoai"
- chi nho bang `codebook + artifact + fixture`
- field nao da test that thi mock test duoc phep dung lai

Contract mock test:

| Lop | Bat buoc luu |
|---|---|
| `Action` | `ACTION_CODE`, route, artifact run tham chieu |
| `Variant gate` | `portal_text_exact`, `selector`, `portal_option_value`, `variant_signature` |
| `Field` | `field_code`, `input_kind`, `selector`, `required`, `visible_when_variant_codes` |
| `Text region` | `region_code`, `portal label`, `selector`, `review_required` |
| `Upload row` | `upload_code`, `portal_row_label_vi`, `agency_short`, `row_order`, `runtime_resolution_required` |
| `Save button` | `button_code`, `selector`, `live-risk note` |

Test levels:

| Level | Y nghia |
|---|---|
| `L1_SELECTOR_EXISTENCE` | field/nut co ton tai trong HTML/session |
| `L2_VARIANT_GATE_SURFACE` | chon field cha xong thi field con hien dung |
| `L3_TEXT_REGION_BINDING` | text vao dung `CELL/REGION` |
| `L4_UPLOAD_ROW_RUNTIME_RESOLVE` | alias upload duoc doi dung sang runtime attachment id |
| `L5_SAVE_GATE_REVIEW` | nut save chi duoc bam sau checklist review |

Nguon fixture that hien tai cho `ADD_VIO`:

- `runtime/portal_add_vio_mapper/20260526T080203Z_add_vio_0313644161`
- `runtime/portal_add_vio_mapper/20260526T075429Z_add_vio_0313644161`

Rule:

- mock test khong duoc hard-code upload theo `ATTACH_1794` neu session that da resolve thanh id dong khac
- uu tien `portal_row_label_vi / agency_short`
- `THUE` la alias user-facing; runtime session `2026-05-26` resolve thanh `attachment_id=1800`
- `VIO_SAVE` da xac nhan that la `#btnSaveRemove`

## 3B. Bang nho field portal that da chot cho ADD_VIO

| Nhom | Code | Portal label | Selector | Trang thai |
|---|---|---|---|---|
| Variant gate | `VIO_CASE` | `Truong hop vi pham` | `#REV_REASON_TYPE_ID` | confirmed |
| Child select | `VIO_BASIS` | `Can cu vi pham` | `#SOURCE_REV_ID` | confirmed |
| Date field | `VIO_START_DATE` | `Ngay bat dau thoi han` | `#START_DATE` | confirmed |
| Date field | `VIO_END_DATE` | `Ngay ket thuc thoi han` | `#END_DATE` | confirmed |
| Date field | `VIO_ALERT_DATE` | `Ngay canh bao tren he thong` | `#ALERT_DATE` | confirmed |
| Text region | `VIO_TXT_01` | `Can cu` | `#SOURCE_REVOCATION` | confirmed |
| Text region | `VIO_TXT_02` | `Ly do/Yeu cau bao cao cu the` | `#REASON_REMOVAL` | confirmed |
| Text region | `VIO_TXT_03` | `Noi dung` | `#DECISION_VIOLATION` | confirmed |
| Text region | `VIO_TXT_04` | `Noi nhan` | `#RECEIVED_VIOLATION` | confirmed |
| Upload row | `VIO_UP_03 / THUE` | `Van ban cua co quan thue` | runtime-resolve | confirmed |
| Save button | `VIO_SAVE` | `Luu thong tin` | `#btnSaveRemove` | confirmed |

## 3C. Man hinh sau luu `Chi tiet Vi pham doanh nghiep`

Route that da thay:

```text
/Home/DetailViolation/{violation_detail_id}
```

Y nghia:

- day la `detail view after save`
- khong phai form `Create`
- dung de review ket qua sau khi `VIO_SAVE` thanh cong

Banner thanh cong da thay:

```text
Tao moi ho so vi pham doanh nghiep thanh cong!
```

### Section 1. Thong tin doanh nghiep

| Field code | Portal label |
|---|---|
| `VIO_DTL_ENTERPRISE_NAME_VI` | `Ten doanh nghiep viet bang tieng Viet` |
| `VIO_DTL_ENTERPRISE_TYPE` | `Loai hinh doanh nghiep` |
| `VIO_DTL_ENTERPRISE_SHORT_NAME` | `Ten doanh nghiep viet tat` |
| `VIO_DTL_MA_SO_DN` | `Ma so doanh nghiep` |
| `VIO_DTL_INTERNAL_CODE` | `Ma so noi bo` |
| `VIO_DTL_ENTERPRISE_STATUS` | `Trang thai doanh nghiep` |
| `VIO_DTL_POST_INSPECTION_STATUS` | `Trang thai hau kiem` |
| `VIO_DTL_LOCK_STATUS` | `Trang thai khoa` |
| `VIO_DTL_STATUS_HISTORY` | `Lich su trang thai` |

### Section 2. Thong tin vi pham

| Field code | Portal label |
|---|---|
| `VIO_DTL_CASE_ID` | `Ma ho so` |
| `VIO_DTL_CASE_TYPE` | `Truong hop Vi pham` |
| `VIO_DTL_BASIS` | `Can cu` |
| `VIO_DTL_START_DATE` | `Ngay bat dau thoi han` |
| `VIO_DTL_END_DATE` | `Ngay ket thuc thoi han` |
| `VIO_DTL_ALERT_DATE` | `Ngay canh bao tren He thong` |
| `VIO_DTL_LOCK_ENTERPRISE` | `Khoa doanh nghiep` |

### Action bar cuoi man hinh

| Button code | Portal label | Loai |
|---|---|---|
| `VIO_DTL_UPDATE` | `Cap nhat` | action button |
| `VIO_DTL_SUBMIT` | `Trinh duyet ho so` | live submit button |
| `VIO_DTL_DELETE` | `Xoa ho so` | live delete button |
| `VIO_DTL_PRINT_DRAFT` | `In du thao` | draft print button |

## VIO_DTL_PRINT_DRAFT real portal structure

| Node | Portal surface | Technical selector / route | Meaning |
|---|---|---|---|
| `ROOT` | `DetailViolation` | `/Home/DetailViolation/{violation_detail_id}` | Trang chi tiet sau `Luu thong tin` |
| `BRANCH` | `In du thao` | `a.a-btn[href='#FormPrint']` | Mo modal ban in |
| `LEAF` | Modal in | `#FormPrint` | Khung xac nhan noi dung in |
| `GATE` | Review text truoc khi in | `post_save_print_review_gate.json` | Chan neu con text default/chua review |
| `LEAF` | Nut `In` trong modal | `#FormPrint button[type='submit']` | POST `/Print/PrintEntViolation/{violation_detail_id}` |
| `ARTIFACT` | PDF tai ve | suggested name `EntViolation.pdf` | Phai rename theo convention project |

Naming PDF bat buoc:

```text
DD.MM.YY_ADD_VIO_<CO_QUAN_UPLOAD>_<MSDN>.pdf
```

Vi du real run:

```text
27.05.26_ADD_VIO_THUE_0313644161.pdf
```

Rule:

- Khong bam `#FormPrint button[type='submit']` neu user chua xac nhan review.
- `VIO_PRINT_REVIEW_GATE` phai quet modal `#FormPrint` va ghi report
  `post_save_print_review_gate.json`.
- Mac dinh gate = `blocked` neu thieu `--review-confirmed`; default text marker chi la
  thong tin phu de user biet co dau hieu can sua.

### Critical after-save flow

Sau `Luu thong tin`, phase hien tai chi xu ly:

1. `VIO_DTL_PRINT_DRAFT = In du thao`

Nhung nut quan trong khac (nhanh phu):

1. `VIO_DTL_UPDATE = Cap nhat` (optional side action)
2. `VIO_DTL_DELETE = Xoa ho so` (optional side action, live-risk cao)
3. `VIO_DTL_SUBMIT = Trinh duyet ho so` (separate phase entry)

### Tach phase submit

`Trinh duyet ho so` duoc tach sang phase rieng:

- `phase_code`: `P2_SUBMIT_APPROVAL`
- `entry_button`: `VIO_DTL_SUBMIT`
- dieu kien vao phase submit:
  - `post_save_print_draft_completed`
  - `final_user_review_completed`

Rule van hanh:

- phai ghi `tracelog` theo thu tu bat buoc `In du thao`
- moi lan chon 1 nut phai co `post_save_action_selected` + `post_save_action_result_captured`
- truoc khi bam submit phai co them:
  - `post_save_print_draft_completed`
  - `post_save_submit_ready_gate`
- fallback:
  - `retry_same_action`
  - `return_detail_root_and_replay`
  - `manual_confirm`
- safety gate:
  - `VIO_DTL_SUBMIT` chi dung nhu diem vao phase submit rieng
  - `VIO_DTL_DELETE` bat buoc xac nhan ro rang tu user

### P2_SUBMIT_APPROVAL real portal structure

| Node | Portal surface | Technical selector / route | Meaning |
|---|---|---|---|
| `ROOT` | `DetailViolation` | `/Home/DetailViolation/{violation_detail_id}` | Trang chi tiet sau save/in |
| `BRANCH` | `Trinh duyet ho so` | `a.a-btn[href='#SendForDecitionForm']` | Mo modal trinh duyet |
| `LEAF` | Modal trinh duyet | `#SendForDecitionForm` | Khung review truoc submit that |
| `FIELD` | De xuat quyet dinh | `#SendForDecitionForm #ProcessDecision` | Bat buoc; normal submit = `APPROVE` |
| `FIELD` | Truong phong/Nguoi nhan trinh | `#SendForDecitionForm #DecisionAssignedUser` | Bat buoc; user phai chon dung ma |
| `FIELD` | Ghi chu | `#SendForDecitionForm #DecisionReason` | Optional, nhung phai trace length/noi dung neu dien |
| `FIELD` | Khoa doanh nghiep | `#SendForDecitionForm [name='IsEntLock']` | Bat buoc trace; real observed = `true / Co` |
| `FIELD` | Khoa chi nhanh/don vi con | `#SendForDecitionForm [name='IsEntLockChild']` | Conditional; chi visible neu portal hien |
| `ARTIFACT` | Phieu trinh lanh dao | `#FormPrintProposedCard` | Bat buoc in va luu truoc khi submit leader |
| `LEAF` | Nut submit that | `#SendForDecitionForm button[type='submit']` | POST `/EntViolation/SendApprove` |

User-facing submit modal field map:

| User label tren portal | Code chuan | Web type | Selector | Required | Gia tri real session |
|---|---|---|---|---|---|
| `De xuat quyet dinh` | `SUBMIT_DECISION_FIELD` | `select_element` | `#SendForDecitionForm #ProcessDecision` | yes | `APPROVE = Chap thuan` |
| `Truong phong` | `SUBMIT_LEADER_FIELD` | `select_element` | `#SendForDecitionForm #DecisionAssignedUser` | yes | `LEADER_11 = Lienntn_HCM1` trong anh user |
| `Khoa doanh nghiep` | `SUBMIT_LOCK_ENTERPRISE_STATUS` | `hidden/display field` | `#SendForDecitionForm [name='IsEntLock']` | trace required | `true / Co` |
| `Khoa chi nhanh/don vi con` | `SUBMIT_LOCK_CHILD_STATUS` | `conditional hidden/display field` | `#SendForDecitionForm [name='IsEntLockChild']` | conditional | hidden trong session nay |
| `Ghi chu` | `SUBMIT_NOTE_CELL_01` | `textarea_element` | `#SendForDecitionForm #DecisionReason` | optional, review if filled | noi dung user nhap truoc khi in DX/submit |
| `Trinh duyet` | `SUBMIT_LIVE_BUTTON` | `action_button` | `#SendForDecitionForm button[type='submit']` | live-risk | chi bam sau checklist |
| `In phieu de xuat` | `SUBMIT_PRINT_DX_BUTTON` | `action_button` | `#SendForDecitionForm a[href='#FormPrintProposedCard']` | required before submit | tai PDF DX |
| `Dong` | `SUBMIT_CLOSE_BUTTON` | `action_button` | `#SendForDecitionForm button[data-dismiss='modal']` | fallback/manual | dong modal |

External source input mapping:

| Source key | Portal label | Field code | Web type | Selector | Required | Accepted values / format |
|---|---|---|---|---|---|---|
| `submit_decision_code` | `De xuat quyet dinh` | `SUBMIT_DECISION_FIELD` | `select_element` | `#SendForDecitionForm #ProcessDecision` | yes | `APPROVE`, `REJECT` |
| `submit_leader_code` | `Truong phong` | `SUBMIT_LEADER_FIELD` | `select_element` | `#SendForDecitionForm #DecisionAssignedUser` | yes | `LEADER_01..LEADER_15` or portal user code |
| `submit_note_text` | `Ghi chu` | `SUBMIT_NOTE_CELL_01` | `textarea_element` | `#SendForDecitionForm #DecisionReason` | no, review if filled | plain text, multiline allowed |
| `submit_lock_enterprise_expected` | `Khoa doanh nghiep` | `SUBMIT_LOCK_ENTERPRISE_STATUS` | `hidden/display field` | `#SendForDecitionForm [name='IsEntLock']` | trace required | `true/false`, `Co/Khong` |
| `submit_lock_child_expected` | `Khoa chi nhanh/don vi con` | `SUBMIT_LOCK_CHILD_STATUS` | `conditional hidden/display field` | `#SendForDecitionForm [name='IsEntLockChild']` | conditional | `true/false`, `Co/Khong`, blank if hidden |
| `submit_print_dx_confirmed` | `In phieu de xuat` | `SUBMIT_PRINT_DX_BUTTON` | `action_button gate` | `#SendForDecitionForm a[href='#FormPrintProposedCard']` | yes before live submit | `PRINT`, `YES`, `true` |
| `submit_live_confirmed` | `Trinh duyet` | `SUBMIT_LIVE_BUTTON` | `live-risk action_button gate` | `#SendForDecitionForm button[type='submit']` | yes for live submit | `SUBMIT`, `YES`, `true` |

Example JSON payload:

```json
{
  "ma_so_dn": "0313644161",
  "operation_code": "ADD_VIO",
  "agency_code": "THUE",
  "submit_decision_code": "APPROVE",
  "submit_leader_code": "LEADER_11",
  "submit_note_text": "Doanh nghiệp vi phạm thuộc trường hợp quy định tại Điểm đ Khoản 1 Điều 212 Luật Doanh nghiệp ngày 17 tháng 06 năm 2020.\nKính trình lãnh đạo xem xét chấp thuận.",
  "submit_lock_enterprise_expected": "true",
  "submit_lock_child_expected": "",
  "submit_print_dx_confirmed": "PRINT",
  "submit_live_confirmed": "SUBMIT"
}
```

Review rule:

- Tool phai trace `submit_note_text` theo `length`, `hash`, va snapshot modal; khong nen log thieu noi dung khi user can audit.
- Neu source co `submit_lock_enterprise_expected`, tool phai doi chieu voi gia tri portal that truoc khi in DX/submit.
- Neu source co `submit_leader_code=LEADER_xx`, tool phai resolve sang portal user code truoc khi fill.
- Neu source thieu `submit_print_dx_confirmed`, chi duoc dung o review-only.
- Neu source thieu `submit_live_confirmed`, tuyet doi khong bam `SUBMIT_LIVE_BUTTON`.

Decision codebook:

| Code | Vietnamese | English |
|---|---|---|
| `APPROVE` | Chap thuan | Approve |
| `REJECT` | Tu choi/Bo sung thong tin | Reject / Request additional information |

Observed `DecisionAssignedUser` options:

```text
LEADER_01 = Hoadt_VTU1
LEADER_02 = CamTu_HCM1
LEADER_03 = Hanh_BDG1
LEADER_04 = Hong_HCM1
LEADER_05 = Huyen_HCM1
LEADER_06 = Duc_HCM1
LEADER_07 = Tho_HCM1
LEADER_08 = Chanh_HCM1
LEADER_09 = HoanhSon_HCM1
LEADER_10 = Hienptn_BDG1
LEADER_11 = Lienntn_HCM1
LEADER_12 = Ha_HCM1
LEADER_13 = truong_HCM1
LEADER_14 = Minhnq_VTU1
LEADER_15 = trinh_HCM1
```

Rule:

- Mac dinh worker chi mo modal + ghi `submit_approval_review_gate.json`.
- Worker chap nhan `LEADER_01..LEADER_15` hoac dung `portal_value` that.
- Phai trace `IsEntLock` va `IsEntLockChild` neu co.
- Phai in va luu Phieu trinh lanh dao truoc submit leader.
- Naming phieu trinh lanh dao:
  `DX_DD.MM.YY_<NOI_DUNG_LIEN_QUAN>_<CO_QUAN_UPLOAD>_<MSDN>.pdf`.
- Chi bam submit that khi co `--submit-confirmed`.
- Neu thieu `DecisionAssignedUser`, gate bat buoc block.

Rule:

- tu gio field o man hinh `DetailViolation` se duoc nho rieng, khong gop chung voi form create
- mock test sau luu phai doi chieu theo `detail view after save`
- neu co them field khi cuon xuong, se bo sung tiep vao nhom `VIO_DTL_*`

Alias nho nhanh cho basis:

| Code | Alias | Y nghia |
|---|---|---|
| `VIO_BASIS_001` | `K1_D63` | Khoan 1 Dieu 63, ho so thanh lap moi gia mao |
| `VIO_BASIS_002` | `QD_TA` | theo quyet dinh cua Toa an trong lane `01` |
| `VIO_BASIS_034` | `DA_K1K2_D75_ND01` | Diem a Khoan 1, Diem a Khoan 2 Dieu 75 ND 01/2021 |
| `VIO_BASIS_045` | `K2_D77_ND01` | Khoan 2 Dieu 77 ND 01/2021 |
| `VIO_BASIS_011` | `KHAC` | can cu khac |
| `VIO_BASIS_067` | `K6_D69_ND168` | Khoan 6 Dieu 69 ND 168 |
| `VIO_BASIS_068` | `K5_D71_ND168` | Khoan 5 Dieu 71 ND 168 |
| `VIO_BASIS_069` | `DA_K1K2_D69_ND168` | Diem a Khoan 1, Diem a Khoan 2 Dieu 69 ND 168 |
| `VIO_BASIS_070` | `DA_K2_D71_ND168` | Diem a Khoan 2 Dieu 71 ND 168 |
| `VIO_BASIS_090` | `QD_TA_RIENG` | basis duy nhat cua lane `90 / VPTH_TA` |

Rule ngan:

- `SEC` = section
- `FIELD` = field ky thuat chinh
- `TXT` = textarea region
- `UP` = upload row
- `SAVE` = nut live-risk
- alias trong ngoac = ten nho nhanh cho user
- alias trong ngoac khong doi cap cay nghiep vu; van phai doc theo `ROOT -> BRANCH -> LEAF`

Rule cay bat buoc:

```text
ROOT
-> session / action
-> BRANCH
-> section / case / basis lane
-> LEAF
-> field / region / upload row / button
```

Rule chung cho moi `SAVE` leaf:

```text
SAVE leaf = SAVE_BRANCH_GATE
```

Y nghia:

- sau khi bam `SAVE`, session co the mo `BRANCH: POST_SAVE`
- cac nut/hanh dong hien ra sau save phai duoc ma hoa thanh leaf rieng
- mau artifact tai ve neu co:
  <ROOT_CODE>__<ARTIFACT_CODE>__DD.MM.YY__<MSDN>.<ext>
- neu leaf sau save chi xuat hien 1 lan hoac phat sinh file/PDF khong the tai tao de dang:
  danh dau `non_reproducible_high_risk`

Vi du phien nay:

```text
ROOT: ADD_VIO
BRANCH: VPTH_TA
LEAF: VIO_BASIS_090
```

Vi du branch sau save:

```text
ROOT: ADD_VIO
BRANCH: POST_SAVE
LEAF: VIO_POSTSAVE_PRINT_INFO
```

Vi du khac:

```text
ROOT: ADD_VIO
BRANCH: VIO_SEC_03 (TLDK)
LEAF: VIO_UP_01 (Toa an)
```

## ADD_WR Create session

```text
ROOT: ADD_WR
BRANCH: WR_SEC_02 (CB)
LEAF: WR_CASE_13 / WR_CASE_14 / WR_CASE_24
```

Danh sach ma chot:

```text
WR_SEC_01 (DN)
WR_SEC_02 (CB)
WR_SEC_03 (TLDK)

WR_CASE (Case)
WR_START_DATE (Start)
WR_END_DATE (End)
WR_ALERT_DATE (Alert)

WR_TXT_01 (Ly do)
WR_TXT_02 (Can cu)
WR_TXT_03 (Noi dung)
WR_TXT_04 (Noi nhan)

WR_UP_01 (Toa an)
WR_UP_02 (Thi hanh an)
WR_UP_03 (Thue)
WR_UP_04 (Cong an)
WR_UP_05 (Thanh tra)
WR_UP_06 (DKKD)
WR_UP_07 (Khac)

WR_SAVE (Save)
```

Case alias chot:

```text
WR_CASE_13 (YCDNBC)
WR_CASE_14 (CBK)
WR_CASE_24 (TAMNGUNG_CDDK)
```

Rule option:

- `WR_CASE_13 (YCDNBC)`:
  `WR_START_DATE`, `WR_END_DATE`, `WR_ALERT_DATE`, `WR_TXT_01`, `WR_TXT_02`, `WR_TXT_03`, `WR_TXT_04`
- `WR_CASE_14 (CBK)`:
  `WR_TXT_01`, `WR_TXT_02`, `WR_TXT_04`
- `WR_CASE_24 (TAMNGUNG_CDDK)`:
  `WR_TXT_01`, `WR_TXT_02`, `WR_TXT_04`

Selector map that da xac nhan:

```text
WR_CASE = #REV_REASON_TYPE_ID
WR_START_DATE = #START_DATE
WR_END_DATE = #END_DATE
WR_ALERT_DATE = #ALERT_DATE
WR_TXT_01 = #REASON_REMOVAL
WR_TXT_02 = #SOURCE_VIOLATION
WR_TXT_03 = #DECISION_VIOLATION
WR_TXT_04 = #RECEIVED_VIOLATION
WR_SAVE = #btnSaveRemove
```

Upload row map that da xac nhan:

```text
WR_UP_01 (Toa an) = ATTACH_1792
WR_UP_02 (Thi hanh an) = ATTACH_1793
WR_UP_03 (Thue) = ATTACH_1794
WR_UP_04 (Cong an) = ATTACH_1795
WR_UP_05 (Thanh tra) = ATTACH_1796
WR_UP_06 (DKKD) = ATTACH_1797
WR_UP_07 (Khac) = ATTACH_1964
```

## ADD_REVO Create session

```text
ROOT: ADD_REVO
BRANCH: THUHOI
LEAF: REVO_TITLE / REVO_DESC / REVO_UPLOAD / REVO_SAVE
```

Danh sach ma khung chuan da chot:

```text
REVO_SEC_01 (DN)
REVO_SEC_02 (TH)
REVO_SEC_03 (TLDK)

REVO_TAB (Thu hoi)
REVO_ADD_BTN (Add)
REVO_TITLE (Title)
REVO_DESC (Desc)
REVO_UPLOAD (Upload)
REVO_SAVE (Save)
REVO_RESULT_ROW (Verify)
```

Rule trang thai:

- `ADD_REVO / Create` hien la `pending_live_mapping`
- chi duoc xem la khung chuan
- chua co selector that de chot live submit

## DEL_WR Remove session

```text
ROOT: DEL_WR
BRANCH: WR
LEAF: DEL_WR_TARGET_ROW
```

Danh sach ma khung chuan da chot:

```text
DEL_WR_SEC_01 (DN)
DEL_WR_SEC_02 (CB_LIST)
DEL_WR_SEC_03 (VERIFY)

DEL_WR_TARGET_TABLE (warning_list)
DEL_WR_TARGET_LOCATOR (Locator)
DEL_WR_TARGET_ROW (Row)
DEL_WR_REMOVE_BTN (Remove)
DEL_WR_CONFIRM (Confirm)
DEL_WR_RESULT_ROW (Verify)
DEL_WR_WRITEBACK (Writeback)
```

Rule trang thai:

- `DEL_WR` hien la `queue_standard_confirmed`
- `portal_live_mapping_pending`
- khong duoc coi `REMOVE_BTN/CONFIRM` la selector that khi chua co artifact portal

## DEL_VIO Remove session

```text
ROOT: DEL_VIO
BRANCH: VIO
LEAF: DEL_VIO_TARGET_ROW
```

Danh sach ma khung chuan da chot:

```text
DEL_VIO_SEC_01 (DN)
DEL_VIO_SEC_02 (VP_LIST)
DEL_VIO_SEC_03 (VERIFY)

DEL_VIO_TARGET_TABLE (violation_notice_list)
DEL_VIO_TARGET_LOCATOR (Locator)
DEL_VIO_TARGET_ROW (Row)
DEL_VIO_REMOVE_BTN (Remove)
DEL_VIO_CONFIRM (Confirm)
DEL_VIO_RESULT_ROW (Verify)
DEL_VIO_WRITEBACK (Writeback)
```

Rule trang thai:

- `DEL_VIO` hien la `queue_standard_confirmed`
- `portal_live_mapping_pending`
- khong duoc coi `REMOVE_BTN/CONFIRM` la selector that khi chua co artifact portal

## DEL_REVO Remove session

```text
ROOT: DEL_REVO
BRANCH: THUHOI
LEAF: DEL_REVO_TARGET_ROW
```

Danh sach ma khung chuan da chot:

```text
DEL_REVO_SEC_01 (DN)
DEL_REVO_SEC_02 (TH_LIST)
DEL_REVO_SEC_03 (VERIFY)

DEL_REVO_TARGET_TABLE (revocation_decision_list)
DEL_REVO_TARGET_LOCATOR (Locator)
DEL_REVO_TARGET_ROW (Row)
DEL_REVO_REMOVE_BTN (Remove)
DEL_REVO_CONFIRM (Confirm)
DEL_REVO_RESULT_ROW (Verify)
DEL_REVO_WRITEBACK (Writeback)
```

Rule trang thai:

- `DEL_REVO` hien la `queue_standard_confirmed`
- `portal_live_mapping_pending`
- khong duoc coi `REMOVE_BTN/CONFIRM` la selector that khi chua co artifact portal

Rule text trung/giong nhau:

```text
Neu field cha co 2 option node ky thuat giong label/ten hien thi,
nhung la 2 dong rieng va click ra variant khac,
them hau to _01, _02 theo technical_node_index.
```

Vi du:

```text
VPTH_01
VPTH_02
```

Y nghia:

- `VPTH_01` = option node ky thuat thu nhat co label thu hoi, `portal_option_value=01`
- `VPTH_02` = option node ky thuat thu hai co label thu hoi, `portal_option_value=90`, business alias `VPTH_TA`
- ghi chu bat buoc: moi ma co hau to phai co `technical_node_index`, `portal_option_value`, va artifact mapping kem theo

Rule rieng cho `VPTH`:

- `VPTH` la nhom cha de doc hieu.
- Neu field cha co 2 option node ky thuat cung label thu hoi nhung click ra variant khac, khong dung `VPTH` truc tiep khi chay automation.
- Khi thao tac that, dung `VPTH_01` hoac `VPTH_02`.
- `VPTH_01` hien da co `portal_option_value=01`.
- `VPTH_02` hien da co `portal_option_value=90` va duoc user chot la `VPTH_TA`, nhung van can click that de chot `variant_signature`.
- Artifact live moi:
  `runtime/portal_add_vio_mapper/20260523T165713Z_direct_vio90_0313644161/direct_vio_90_selected_add_vio_state.json`
  xac nhan `REV_REASON_TYPE_ID=90`, `visible_text_field_count=4`, `required_visible_text_field_count=3`.
- Artifact compare chot nghia:
  `runtime/portal_add_vio_mapper/20260523T170245Z_compare_vio01_vio90_0313644161/compare_vio01_vio90.json`
- Artifact confirm chot basis:
  `runtime/portal_add_vio_mapper/20260523T170544Z_confirm_vio90_basis_0313644161/confirm_vio90_basis.json`
- Khi user khong chac dang chon dong nao, dung mo ta `dong thu nhat` / `dong thu hai` tren portal kem `value 01/90`.

## 3. Variant ADD_VIO da quan sat

Action:

```text
ADD_VIO = Them thong bao vi pham (Add Violation Notice)
```

Info layer:

```text
portal_text_exact = Thêm vi phạm
user_hint_vi = Dung khi can tao moi 1 thong bao vi pham cho doanh nghiep
memory_tag = ADD_VIO = Them vi pham
info_note_vi = Day la action thuoc P2.1 ADD, mo bang nut Them vi pham o thanh action cuoi BHS
```

Variant:

```text
VIO01
= v/v vi pham cua doanh nghiep thuoc truong hop phai thu hoi GCN DKDN
= Violation case requiring enterprise registration certificate revocation
```

Info layer:

```text
user_hint_vi = Chon variant nay khi vi pham dan den truong hop phai thu hoi GCN DKDN
memory_tag = VIO01 = Vi pham dan den thu hoi GCN DKDN
portal_heading_hint_vi = Truong hop Vi pham
```

Field codes cho `VIO01`:

| Field code | Label VI | Label EN | Ghi chu |
|---|---|---|---|
| `VIO_CASE` | Truong hop vi pham | Violation case | field cha / variant gate |
| `VIO_BASIS` | Can cu vi pham | Violation basis | field con theo variant, co the chon |
| `VIO_START_DATE` | Ngay bat dau thoi han | Start date | bat buoc |
| `VIO_END_DATE` | Ngay ket thuc thoi han | End date | bat buoc |
| `VIO_ALERT_DATE` | Ngay canh bao tren he thong | System alert date | bat buoc |

Button codes:

| Button code | Label VI | Label EN | Ghi chu |
|---|---|---|---|
| `VIO_SAVE` | Luu thong tin | Save information | can xac nhan them la save draft hay live write |

Goi nho nhanh:

```text
VIO_CASE = field cha chon loai vi pham
VIO_BASIS = field chon can cu
VIO_START_DATE = ngay bat dau
VIO_END_DATE = ngay ket thuc
VIO_ALERT_DATE = ngay canh bao he thong
VIO_SAVE = nut luu cuoi form
```

Bang nho nhanh cho user:

| Ma | Doc nho cho user | Portal text that | Luu y |
|---|---|---|---|
| `VIO_CASE` | chon truong hop vi pham | `Truong hop Vi pham` | field cha, chon dau tien |
| `VIO_BASIS` | chon can cu vi pham | `Can cu Vi pham` | field chon, can doi chieu nguon |
| `VIO_START_DATE` | ngay bat dau | `Ngay bat dau thoi han` | review ngay |
| `VIO_END_DATE` | ngay ket thuc | `Ngay ket thuc thoi han` | review ngay |
| `VIO_ALERT_DATE` | ngay canh bao he thong | `Ngay canh bao tren he thong` | review ngay |
| `VIO_SAVE` | nut luu thong tin | `Luu thong tin` | live-risk button cho den khi xac minh xong |

## 3A. Region code cho khung nhap

Bang ma hoa khung nhap cho `ADD_VIO / VIO01`:

| REGION_CODE | Khung user thay | FIELD_CODE | Selector | Ghi chu ngan |
|---|---|---|---|---|
| `VIO_TXT_01` | `CanCu_CELL_01` | `VIO_SOURCE_TEXT` | `#SOURCE_REVOCATION` | can cu phap ly, cong van, van ban nguon |
| `VIO_TXT_02` | `LyDo_CELL_02` | `VIO_REASON_TEXT` | `#REASON_REMOVAL` | 1 cau/1 doan tom tat ly do vi pham |
| `VIO_TXT_03` | `NoiDung_CELL_03` | `VIO_DECISION_TEXT` | `#DECISION_VIOLATION` | noi dung thong bao chinh |
| `VIO_TXT_04` | `NoiNhan_CELL_04` | `VIO_RECEIVED_TEXT` | `#RECEIVED_VIOLATION` | danh sach noi nhan/noi luu |

Alias user co the goi:

- `VIO_TXT_01` = `CanCu_CELL_01` = `CELL_01` = `KHUNG_VIO_01` = `K1`
- `VIO_TXT_02` = `LyDo_CELL_02` = `CELL_02` = `KHUNG_VIO_02` = `K2`
- `VIO_TXT_03` = `NoiDung_CELL_03` = `CELL_03` = `KHUNG_VIO_03` = `K3`
- `VIO_TXT_04` = `NoiNhan_CELL_04` = `CELL_04` = `KHUNG_VIO_04` = `K4`

## 3B. Business compact code cho ADD/DEL WR/VIO/REVO

Muc tieu:

- user nhin 1 ma la biet loai nghiep vu
- tool co the tach ma de dua vao dung action/lane/variant/can cu/target
- de batch input gon hon khi so luong ho so lon

Mau de xuat theo thu tu thao tac `ROOT -> BRANCH -> LEAF`:

```text
<ACTION_CODE>_<CASE_CODE>_<DETAIL_CODE>
```

Trong do:

- `ACTION_CODE` = buoc click/action dau tien
- `CASE_CODE` = field cha / branch tiep theo
- `DETAIL_CODE` = field con / can cu / target / input region tiep theo

Ap dung chung cho:

| Action | Nghia | Mau |
|---|---|---|
| `ADD_WR` | them canh bao | `ADD_WR_<CASE_CODE>_<DETAIL_CODE>` |
| `DEL_WR` | xoa/go canh bao | `DEL_WR_<CASE_CODE>_<TARGET_CODE>` |
| `ADD_VIO` | them vi pham | `ADD_VIO_<CASE_CODE>_<BASIS_CODE>` |
| `DEL_VIO` | xoa/go vi pham | `DEL_VIO_<CASE_CODE>_<TARGET_CODE>` |
| `ADD_REVO` | them thu hoi | `ADD_REVO_<CASE_CODE>_<BASIS_CODE>` |
| `DEL_REVO` | xoa/go thu hoi | `DEL_REVO_<CASE_CODE>_<TARGET_CODE>` |

Rule bat buoc:

- them hay xoa deu theo cung mot logic ma hoa
- thao tac nao click/chon truoc thi nam truoc
- khong mac dinh them MSDN vao ma logic
- phan so/sequence se tinh sau theo rule rieng

Quy uoc de xuat cho vi pham:

| Phan ma | Y nghia | Vi du |
|---|---|---|
| `ADD_VIO` | action them vi pham | root |
| `VPTH_LDN` | vi pham thu hoi theo Luat Doanh nghiep | nhom/truong hop vi pham dan den thu hoi, variant 1 |
| `VPTH_TA` | vi pham thu hoi theo Toa an | nhom/truong hop vi pham dan den thu hoi, variant 2 |
| `K6_D69_ND168` | Khoan 6 Dieu 69 Nghi dinh 168 | ma can cu theo thu tu khoan -> dieu -> van ban |
| `REF_CODE` | so/moc truy vet se tinh sau | khong mac dinh la MSDN |

Vi du:

```text
ADD_VIO_VPTH_LDN_K6_D69_ND168
```

Rule quan trong:

```text
click truoc dat truoc
click sau dat sau
```

Ví du theo thao tac that:

1. click `Them thong bao vi pham` -> `ADD_VIO`
2. click `Truong hop vi pham` nhom thu hoi theo Luat Doanh nghiep -> `VPTH_LDN`
3. click `Can cu vi pham = Theo quy dinh tai Khoan 6 Dieu 69 Nghi dinh 168/2025/ND-CP` -> `K6_D69_ND168`

=> ma ho so:

```text
ADD_VIO_VPTH_LDN_K6_D69_ND168
```

## 4. Cach user nhap

User co the nhap:

```text
action = ADD_VIO
variant = VIO01
fill VIO_TXT_01 = doan Can cu
fill VIO_TXT_02 = doan Ly do/Yeu cau bao cao cu the
fill VIO_TXT_03 = doan Noi dung
fill VIO_TXT_04 = doan Noi nhan
fill VIO_START_DATE = 22/05/2026
fill VIO_END_DATE = 06/07/2026
fill VIO_ALERT_DATE = 21/07/2026
click VIO_SAVE
```

Rule artifact naming sau `In thong tin`:

```text
DD.MM.YY_ADD_VIO_<CO_QUAN_UPLOAD>_<MSDN>.pdf
```

Vi du:

```text
26.05.26_ADD_VIO_THUE_0313644161.pdf
```

Y nghia:

- `DD.MM.YY` = ngay tao phieu in
- `ADD_VIO` = noi dung thuc hien
- `<CO_QUAN_UPLOAD>` = co quan upload / agency short code
- `<MSDN>` = ma so doanh nghiep

Neu can tra cuu bang Python/helper:

```python
from portal_form_codebook import codebook_help

codebook_help("ADD_VIO")
codebook_help("VIO01", action_token="ADD_VIO")
codebook_help("VIO_BASIS", action_token="ADD_VIO")
codebook_help("VIO_TXT_01", action_token="ADD_VIO")
codebook_help("VIO_SAVE", action_token="ADD_VIO")
```

## 5. Rule mapping

Rule:

- ma user-facing phai on dinh
- selector co the thay doi
- field label portal co the dai/ngan khac nhau
- tool phai uu tien resolve theo `ACTION_CODE -> VARIANT_CODE -> FIELD_CODE`
- neu nhieu field ky thuat tuong tu nhau, tool phai goi y cach dung field:
  - `field_group` = nhom field
  - `field_role` = vai tro field trong form
  - `recommended_usage` = nen dung field do de lam gi

Neu selector chua xac nhan:

```text
selector = pending_confirm
selector_status = needs_mapping
```

## 6. Field management suggestion rule

Khi quan sat field moi tren portal, uu tien ghi them 3 thong tin:

| Thuoc tinh | Y nghia |
|---|---|
| `field_group` | nhom field, vd `variant_gate`, `date_range`, `legal_basis`, `upload`, `save_action` |
| `field_role` | vai tro field, vd `parent_field`, `child_field`, `required_date`, `supporting_select`, `final_action_button` |
| `recommended_usage` | goi y cach dung dung field trong flow |

Vi du voi `ADD_VIO / VIO01`:

| Field code | field_group | field_role | recommended_usage |
|---|---|---|---|
| `VIO_CASE` | `variant_gate` | `parent_field` | chon truoc de mo dung layout field con |
| `VIO_BASIS` | `legal_basis` | `child_select_field` | chon can cu phu hop sau khi da chon variant |
| `VIO_START_DATE` | `date_range` | `required_date` | dien moc bat dau hieu luc |
| `VIO_END_DATE` | `date_range` | `required_date` | dien moc ket thuc hieu luc |
| `VIO_ALERT_DATE` | `system_alert` | `required_date` | dien ngay canh bao hien thi tren he thong |
