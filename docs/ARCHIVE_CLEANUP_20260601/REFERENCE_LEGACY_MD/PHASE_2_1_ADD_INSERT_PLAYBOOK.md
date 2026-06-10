# Phase 2.1 Add Insert Playbook

> YOU ARE HERE (Ban dang o day)
>
> - Current phase (Giai doan hien tai): `P2.1 ADD`
> - Current lane (Nhanh nghiep vu hien tai): `ADD_VIO`
> - Current root (Root hien tai): `BHS_<MSDN>`
> - Current test root (Root dang test gan nhat): `BHS_0313644161`
> - Current focus (Diem tap trung hien tai): `VIO_CASE -> VIO_BASIS -> date fields -> text review gate`
> - Live write status (Trang thai ghi that len portal): `DISABLED` cho den khi user review va xac nhan
> - File purpose (Muc dich file): Playbook tong hop de user/model biet dang o phase nao, lane nao, va buoc tiep theo la gi
> - Current portal fields (Truong portal dang dung):
>   - `Truong hop vi pham` -> `VIO_CASE` -> `variant_gate_select` -> `#REV_REASON_TYPE_ID`
>   - `Can cu vi pham` -> `VIO_BASIS` -> `child_select2` -> `#SOURCE_REV_ID`
>   - `Ngay bat dau thoi han` -> `VIO_START_DATE` -> `date_input` -> `#START_DATE`
>   - `Ngay ket thuc thoi han` -> `VIO_END_DATE` -> `date_input` -> `#END_DATE`
>   - `Ngay canh bao tren he thong` -> `VIO_ALERT_DATE` -> `date_input` -> `#ALERT_DATE`
>   - `Can cu` -> `VIO_SOURCE_TEXT` -> `textarea` -> `#SOURCE_REVOCATION`
>   - `Ly do/Yeu cau bao cao cu the` -> `VIO_REASON_TEXT` -> `textarea` -> `#REASON_REMOVAL`
>   - `Noi dung` -> `VIO_DECISION_TEXT` -> `textarea` -> `#DECISION_VIOLATION`
>   - `Noi nhan` -> `VIO_RECEIVED_TEXT` -> `textarea` -> `#RECEIVED_VIOLATION`

Tai lieu nay tach rieng `subphase THEM / ADD / INSERT` ra khoi flow Phase 2 chung.

Operating brain cua lane ADD:

```text
SQLite queue ADD
-> Python doc `ADD_WR / ADD_VIO / ADD_REVO`
-> Python fill/upload/submit tren portal
-> Python verify row moi tren portal
-> SQLite ghi trace / checkpoint / ket qua
```

Muc tieu:

- user nhin rieng duoc lane `add`
- de review/approve an toan truoc live submit
- de BOT COLLECTOR va model khac theo doi trace ro hon

Lane mau dang dung de nhan ban:

- `ADD_WR`: xem `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`
- `ADD_WR / Create` code standard: xem `PHASE_2_1_ADD_WR_CREATE_STANDARD.md`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md` va `PORTAL_FORM_CODEBOOK.md`
- `ADD_REVO / Create` code standard pending: xem `PHASE_2_1_ADD_REVO_CREATE_STANDARD.md`

Rule nen tang:

- trace log
- checkpoint
- fallback
- backup
- queue-first trong SQLite
- `WR / VIO / REVO` phai dem dung

## 1. Subphase nay dung cho gi

`THEM / ADD / INSERT` la lane tao moi du lieu tren portal.

Cac action core da xac nhan cho nghiep vu add:

- `add_alert`
- `add_violation_notice`
- `add_revocation_decision`

Action de du phong, chi dung khi portal co man hinh rieng da xac nhan:

- `add_alert_source`

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: phase_2_add_queue
|   |-- LEAF: add_alert
|   |-- LEAF: add_violation_notice
|   |-- LEAF: add_revocation_decision
|   `-- LEAF: add_alert_source
|
|-- BRANCH: add_review
|   |-- LEAF: draft_review
|   |-- LEAF: count_review
|   |-- LEAF: governance_review
|   `-- LEAF: live_submit_ready
|
`-- BRANCH: add_write_back
    |-- LEAF: submit_result
    |-- LEAF: verification_result
    `-- LEAF: phase_1_refresh
```

## 3. Table / View / Field can biet

| Grain | Ten | Chuc nang |
|---|---|---|
| `table` | `portal_actions` | phieu cong viec add queue |
| `table` | `portal_action_logs` | trace tung buoc add |
| `table` | `workflow_checkpoints` | checkpoint an toan cua add lane |
| `table` | `portal_evidence_uploads` | file PDF/image/html can upload |
| `view` | `v_submit_action_queue` | review tong hop toan bo Phase 2 |
| `view` | `v_submit_add_queue` | review rieng lane `add` |
| `view` | `v_submit_add_wr_queue` | review rieng action `ADD_WR` / `add_alert` |
| `view` | `v_submit_add_vio_queue` | review rieng action `ADD_VIO` / `add_violation_notice` |
| `view` | `v_submit_add_revo_queue` | review rieng action `ADD_REVO` / `add_revocation_decision` |
| `view` | `v_submit_action_logs` | xem trace log cua add action |
| `view` | `v_submit_evidence_queue` | xem evidence cua add action |

## 4. Input -> Xu ly -> Output

```text
input file
-> portal_submit_queue.py
-> portal_actions (table)
-> v_submit_add_queue (view review)
-> reviewed + approved + verified
-> live submit worker
-> verify new portal row
-> write-back ve Phase 1 / SQLite
```

Ma queue/add can doc nhu sau:

```text
queue review:
BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_05

add lane draft:
BHS_<MSDN>__PHASE_2__LANE_2D__STEP_2D_03

action_ref:
BHS_<MSDN>__PHASE_2__LANE_2D__STEP_2D_03__ACTION_<000000NN>
```

## 5. Action map cho add lane

| action_type | Row moi ky vong tren portal | Count review |
|---|---|---|
| `add_alert` | row moi trong `warning_list` | `WR +1` |
| `add_violation_notice` | row moi trong `violation_notice_list` | `VIO +1` |
| `add_revocation_decision` | row moi trong `revocation_decision_list` | `REVO +1` |
| `add_alert_source` | row moi trong `source_data` | khong bat buoc |

Rule count:

```text
add_alert -> WR +1 | VIO = | REVO =
add_violation_notice -> WR = | VIO +1 | REVO =
add_revocation_decision -> WR = | VIO = | REVO +1
```

## 5A. Field matrix cho tung action add

Rule chon action:

- uu tien user-facing selector: `hs_phase_code + hs_lane_code + hs_business_code`
- hoac `hs_action_code`
- `action_type` la fallback ky thuat, co the de trong neu da dung hs selector

6 field count review:

- `reviewed_warning_count_current`
- `reviewed_violation_count_current`
- `reviewed_revocation_count_current`
- `expected_warning_count_after`
- `expected_violation_count_after`
- `expected_revocation_count_after`

| hs_action_code | ROOT -> BRANCH -> LEAF | Nghiep vu | Bat buoc de queue draft | Khuyen nghi | Khong dung / note |
|---|---|---|---|---|---|
| `ADD_WR` | `BHS_<MSDN> -> P2_ADD -> add_alert` | them canh bao | `ma_so_dn`, `P2 + ADD + WR` hoac `ADD_WR`, `tieu_de`, `6 field count review` | `payload_note`, `mo_ta`, `evidence_files`, `governance_note` | khong dung `target_locator` |
| `ADD_VIO` | `BHS_<MSDN> -> P2_ADD -> add_violation_notice` | them vi pham | `ma_so_dn`, `P2 + ADD + VIO` hoac `ADD_VIO`, `tieu_de`, `mo_ta`, `6 field count review` | `ma_vi_pham`, `muc_do`, `payload_note`, `evidence_files`, `governance_note`, `violation_* date planner` | khong dung `target_locator` |
| `ADD_REVO` | `BHS_<MSDN> -> P2_ADD -> add_revocation_decision` | them thu hoi | `ma_so_dn`, `P2 + ADD + REVO` hoac `ADD_REVO`, `tieu_de`, `mo_ta`, `6 field count review` | `payload_note`, `evidence_files`, `governance_note` | khong dung `target_locator` |
| `ADD_SRC` | `BHS_<MSDN> -> P2_ADD -> add_alert_source` | them nguon du lieu / nguon canh bao | `ma_so_dn`, `P2 + ADD + SRC` hoac `ADD_SRC`, `payload_note` hoac it nhat 1 extra field | `tieu_de`, `mo_ta`, `evidence_files`, `governance_note` | optional / portal-dependent; chi dung khi portal co form source rieng; khong can count review; khong dung `target_locator` |

Rule nghiep vu:

- `ADD_WR / ADD_VIO / ADD_REVO` la 3 lane add chinh dang uu tien thuc hien.
- `ADD_SRC` khong phai la buoc tra cuu MSDN.
- `ADD_SRC` chi xuat hien sau khi da mo dung `BHS_<MSDN>` va portal co man hinh them nguon du lieu rieng.
- `ADD_VIO` trong workbook Excel co bo planner ngay 2 chieu an toan:
  - 3 cot ngay portal/effective van la cot chinh thuc/mac dinh
  - user nhap ngay input truc tiep hoac nhap so ngay
  - cot effective `violation_start_date`, `violation_end_date`, `violation_alert_date` la cot worker doc
  - cot `violation_term_days_calc`, `violation_alert_offset_days_calc` chi de review/checkpoint

## 5B. ADD_VIO field map da mapping tren portal that

Checkpoint test that:

```text
BHS_0313644161
-> P2_ADD
-> ADD_VIO
-> click "Them thong bao vi pham"
-> select variant gate "#REV_REASON_TYPE_ID" = "01"
-> open child field "#SOURCE_REV_ID"
```

Artifact:

```text
runtime/portal_add_vio_mapper/20260523T095729Z_add_vio_0313644161
```

Root/branch/leaf:

```text
ROOT: BHS_0313644161
|
|-- BRANCH: P2_ADD / ADD_VIO
|   |-- LEAF: VIO_CASE = Truong hop vi pham (Violation case)
|   |-- LEAF: VIO_BASIS = Can cu vi pham (Violation basis)
|   |-- LEAF: VIO_START_DATE = Ngay bat dau thoi han (Start date)
|   |-- LEAF: VIO_END_DATE = Ngay ket thuc thoi han (End date)
|   |-- LEAF: VIO_ALERT_DATE = Ngay canh bao tren he thong (System alert date)
|   |-- LEAF: VIO_SOURCE_TEXT = Can cu text (Legal/source basis text)
|   |-- LEAF: VIO_REASON_TEXT = Ly do/Yeu cau bao cao cu the text (Reason or specific reporting request text)
|   |-- LEAF: VIO_DECISION_TEXT = Noi dung text (Violation content text)
|   `-- LEAF: VIO_RECEIVED_TEXT = Noi nhan text (Recipient text)
```

Field bat buoc da quan sat:

| Portal field label | FIELD_CODE | Portal selector | Loai field ky thuat | Bat buoc | Ghi chu song ngu |
|---|---|---|---|---|---|
| `Truong hop vi pham` | `VIO_CASE` | `#REV_REASON_TYPE_ID` | `variant_gate_select` | co | O chon field cha (parent field) / cong bien the (variant gate). |
| `Can cu vi pham` | `VIO_BASIS` | `#SOURCE_REV_ID` | `child_select2` | co | O chon field con (child field), mo ra sau khi da chon `VIO_CASE`. |
| `Ngay bat dau thoi han` | `VIO_START_DATE` | `#START_DATE` | `date_input` | co | O ngay thang nam tren portal (date input / input date). |
| `Ngay ket thuc thoi han` | `VIO_END_DATE` | `#END_DATE` | `date_input` | co | O ngay thang nam tren portal (date input / input date). |
| `Ngay canh bao tren he thong` | `VIO_ALERT_DATE` | `#ALERT_DATE` | `date_input` | co | O ngay thang nam tren portal (date input / input date). |
| `Can cu` | `VIO_SOURCE_TEXT` | `#SOURCE_REVOCATION` | `textarea` | co | O nhap text dai / textarea cho can cu chi tiet. |
| `Ly do/Yeu cau bao cao cu the` | `VIO_REASON_TEXT` | `#REASON_REMOVAL` | `textarea` | co | O nhap text dai / textarea cho ly do vi pham hoac yeu cau bao cao cu the. |
| `Noi dung` | `VIO_DECISION_TEXT` | `#DECISION_VIOLATION` | `textarea` | co | O nhap text dai / textarea cho noi dung vi pham. |
| `Noi nhan` | `VIO_RECEIVED_TEXT` | `#RECEIVED_VIOLATION` | `textarea` | khong | O nhap text dai / textarea cho noi nhan, neu co nhap van phai trace. |

Khung user guide de nhap dung khi chua mo portal:

| User guide | Portal label | Input field trong file | Y nghia de user de nho |
|---|---|---|---|
| `Khung 1` | `Can cu` | `violation_source_text` | van ban can cu phap ly, cong van, so hieu, ngay thang |
| `Khung 2` | `Ly do/Yeu cau bao cao cu the` | `violation_reason_text` | ly do vi pham hoac yeu cau bao cao cu the |
| `Khung 3` | `Noi dung` | `violation_decision_text` | noi dung thong bao chinh dang hien tren portal |
| `Khung 4` | `Noi nhan` | `violation_received_text` | noi nhan, noi luu, co quan nhan |

Rule:

- Tai file input, user co the suy nghi theo `Khung 1 -> Khung 4`.
- Tai worker ky thuat, model se doi chieu theo `input field -> technical field -> selector`.
- Muc tieu la user khong can mo portal van van hieu minh dang dien vao khung nao.

Chu thich nhanh loai o (technical input type):

- `variant_gate_select` = o chon field cha, doi layout field con
- `child_select2` = o chon field con kieu Select2, co the an/hien theo option
- `date_input` = o nhap ngay/thang/nam
- `textarea` = o nhap noi dung nhieu dong
- `action_button` = nut thao tac, vi du `Luu thong tin`

Codebook option cho `VIO_BASIS`:

| OPTION_CODE | Portal value | Y nghia |
|---|---|---|
| `VIO_BASIS_001` | `001` | Ho so dang ky thanh lap moi la gia mao (fake new establishment registration dossier). |
| `VIO_BASIS_002` | `002` | Theo quyet dinh cua Toa an (by court decision). |
| `VIO_BASIS_034` | `034` | Dieu 75 Nghi dinh 01/2021/ND-CP (Article 75 Decree 01/2021/ND-CP). |
| `VIO_BASIS_045` | `045` | Ho so chi nhanh/van phong dai dien gia mao (fake branch/representative office dossier). |
| `VIO_BASIS_011` | `011` | Khac (Other). |
| `VIO_BASIS_067` | `067` | Khoan 6 Dieu 69 Nghi dinh 168/2025/ND-CP (Clause 6 Article 69). |
| `VIO_BASIS_068` | `068` | Khoan 5 Dieu 71 Nghi dinh 168/2025/ND-CP (Clause 5 Article 71). |
| `VIO_BASIS_069` | `069` | Diem a khoan 1 va diem a khoan 2 Dieu 69 Nghi dinh 168/2025/ND-CP (Point a clauses 1 and 2 Article 69). |
| `VIO_BASIS_070` | `070` | Diem a khoan 2 Dieu 71 Nghi dinh 168/2025/ND-CP (Point a clause 2 Article 71). |

Review gate bat buoc:

- Tat ca `date_input` va `textarea` cua moi row ADD_VIO phai duoc user review rieng truoc khi bam `Luu thong tin`.
- Text input khong duoc dung chung cho toan batch; moi `action_ref` phai co trace text rieng.
- `Luu thong tin` van la live-risk button, chua duoc worker bam tu dong neu chua co confirm rieng.

Queue template truoc live write:

```text
data/input/submit_actions_add_vio_template.csv
```

Checklist thuc chien truoc live-risk:

```text
ADD_VIO_REAL_CHECKLIST.md
```

Rule quan trong bo sung cho lane add:

```text
So vung input text khong co dinh.
Moi lan user doi option hoac click field ky thuat cha,
worker phai xem lai runtime surface va cap nhat checklist theo session hien tai.
```

Noi cach khac:

- khong noi `ADD_VIO co 4 input text` nhu mot su that tuyet doi
- phai noi `ADD_VIO session hien tai dang visible 4 input text`
- session khac co the visible it hon, nhieu hon, hoac doi thu tu

Cot input user can dien cho `ADD_VIO` hien tai:

- `violation_case_option_value` = ma field `Truong hop vi pham`
- `violation_basis_option_value` = ma field `Can cu vi pham`
- `violation_start_date` = portal date `Ngay bat dau thoi han`
- `violation_end_date` = portal date `Ngay ket thuc thoi han`
- `violation_alert_date` = portal date `Ngay canh bao tren he thong`
- `violation_source_text` = textarea `Can cu`
- `violation_reason_text` = textarea `Ly do/Yeu cau bao cao cu the`
- `violation_decision_text` = textarea `Noi dung`
- `violation_received_text` = textarea `Noi nhan` (optional)

Bang ma chot gon cho phien `Create`:

| Code | Nhom | Y nghia |
|---|---|---|
| `VIO_SEC_01 (DN)` | `section` | khu `Thong tin doanh nghiep` |
| `VIO_SEC_02 (VP)` | `section` | khu `Thong tin vi pham` |
| `VIO_SEC_03 (TLDK)` | `section` | khu `Tai lieu dinh kem` |
| `VIO_CASE (Case)` | `field` | field cha `Truong hop vi pham` |
| `VIO_BASIS (Basis)` | `field` | field con `Can cu vi pham` |
| `VIO_START_DATE (Start)` | `field` | date start |
| `VIO_END_DATE (End)` | `field` | date end |
| `VIO_ALERT_DATE (Alert)` | `field` | date alert |
| `VIO_TXT_01 (Can cu)` | `region` | `Can cu` |
| `VIO_TXT_02 (Ly do)` | `region` | `Ly do/Yeu cau bao cao cu the` |
| `VIO_TXT_03 (Noi dung)` | `region` | `Noi dung` |
| `VIO_TXT_04 (Noi nhan)` | `region` | `Noi nhan` |
| `VIO_UP_01 (Toa an)` | `upload` | `Ban an, quyet dinh cua Toa an` |
| `VIO_UP_02 (Thi hanh an)` | `upload` | `Van ban cua co quan thi hanh an dan su` |
| `VIO_UP_03 (Thue)` | `upload` | `Van ban cua co quan thue` |
| `VIO_UP_04 (Cong an)` | `upload` | `Van ban cua co quan cong an` |
| `VIO_UP_05 (Thanh tra)` | `upload` | `Ket luan cua co quan thanh tra` |
| `VIO_UP_06 (DKKD)` | `upload` | `Thong bao vi pham cua Phong Dang ky kinh doanh` |
| `VIO_UP_07 (Khac)` | `upload` | `Khac` |
| `VIO_SAVE (Save)` | `button` | `Luu thong tin` |

Basis alias thong nhat:

| Code | Alias | Dung khi nao |
|---|---|---|
| `VIO_BASIS_001` | `GIA_MAO_MOI` | lane `01` |
| `VIO_BASIS_002` | `TOA_AN_CHUNG` | lane `01` |
| `VIO_BASIS_034` | `ND01_D75` | lane `01` |
| `VIO_BASIS_045` | `ND01_D77` | lane `01` |
| `VIO_BASIS_011` | `KHAC` | lane `01` |
| `VIO_BASIS_067` | `ND168_K6D69` | lane `01` |
| `VIO_BASIS_068` | `ND168_K5D71` | lane `01` |
| `VIO_BASIS_069` | `ND168_DA_D69` | lane `01` |
| `VIO_BASIS_070` | `ND168_DA_D71` | lane `01` |
| `VIO_BASIS_090` | `TOA_AN_RIENG` | lane `90 / VPTH_TA` |

Rule bat buoc:

- Moi alias ngan chi la nhan de nho.
- Khi chay tool hoac ghi queue, van phai giu cay:
  `ROOT -> BRANCH -> LEAF`.
- Khong duoc dung alias de lam mo cap nghiep vu.

Tom tat cay cho phien nay:

```text
ROOT: ADD_VIO
BRANCH: VPTH_01 hoac VPTH_02 / VPTH_TA
LEAF: VIO_CASE, VIO_BASIS, VIO_*_DATE, VIO_TXT_*, VIO_UP_*, VIO_SAVE
```

Ma hoa khung nhap de tool co the hieu va dien dung cho:

| REGION_CODE | Input column | Portal label | Technical field | Selector |
|---|---|---|---|---|
| `VIO_TXT_01` | `violation_source_text` | `Can cu` | `VIO_SOURCE_TEXT` | `#SOURCE_REVOCATION` |
| `VIO_TXT_02` | `violation_reason_text` | `Ly do/Yeu cau bao cao cu the` | `VIO_REASON_TEXT` | `#REASON_REMOVAL` |
| `VIO_TXT_03` | `violation_decision_text` | `Noi dung` | `VIO_DECISION_TEXT` | `#DECISION_VIOLATION` |
| `VIO_TXT_04` | `violation_received_text` | `Noi nhan` | `VIO_RECEIVED_TEXT` | `#RECEIVED_VIOLATION` |

Rule:

- user co the noi `dien VIO_TXT_02`
- tool phai hieu day la `Khung 2`
- va resolve ve dung `technical field + selector`
- user co the chi noi ngan `dien K2`
- tool van phai resolve ve `VIO_TXT_02`

Quy tac dat ma nghiep vu gon cho `ADD_VIO` theo thu tu `ROOT -> BRANCH -> LEAF`:

```text
<ACTION_CODE>_<CASE_CODE>_<BASIS_CODE>[_<REF_CODE>]
```

De xuat:

- `ACTION_CODE`
  - `ADD_VIO` = click/action them thong bao vi pham
- `CASE_CODE`
  - `VPTH` = nhom truong hop vi pham dan den thu hoi
  - `VPTH_LDN` = dong nghiep vu thu hoi theo Luat Doanh nghiep, `REV_REASON_TYPE_ID=01`
  - `VPTH_TA` = dong nghiep vu thu hoi theo Toa an, `REV_REASON_TYPE_ID=90`
  - `CBK` = canh bao khac
  - `YCDNBC` = yeu cau doanh nghiep bao cao
  - `THUHOI` = thu hoi
- `BASIS_CODE`
  - `ND168_K6D69` = Theo quy dinh tai Khoan 6 Dieu 69 Nghi dinh 168/2025/ND-CP
- `REF_CODE`
  - tuy chon, se tinh sau theo cach user chot; khong mac dinh gan MSDN vao ma logic

Vi du de xuat chot:

```text
ADD_VIO_VPTH_LDN_ND168_K6D69
```

Khong gan MSDN vao ma logic nghiep vu. MSDN la khoa ho so/BHS rieng trong input queue va trace log, khong phai thanh phan cua `ACTION_CODE/CASE_CODE/BASIS_CODE`.

Rule:

- thanh phan nao duoc click/chon truoc thi dat truoc trong ma
- `ACTION_CODE` = root
- `CASE_CODE` = branch
- `BASIS_CODE` = leaf
- `REF_CODE` = leaf bo sung / tuy chon
- neu 2 option/text giong nhau, dung hau to `_01`, `_02` theo thu tu xuat hien/click tren portal
- voi truong hop vi pham dan den thu hoi dang co 2 option node ky thuat trung label, dung `VPTH_LDN` hoac `VPTH_TA`, khong dung `VPTH` truc tiep khi automation
- `VPTH_LDN/VPTH_TA` phai map bang `technical_node_index + portal_option_value + variant_signature`
- `VPTH_TA` da xac nhan option value `90`; van can click that de map variant con truoc batch
- automation resolve:
  `VPTH_LDN -> #REV_REASON_TYPE_ID value=01`
  `VPTH_TA -> #REV_REASON_TYPE_ID value=90`
- Live portal compare that ngay `2026-05-24` xac nhan:
  `value=90` chon duoc, label field cha van trung voi option `01`,
  nhung `VIO_BASIS` cua lane `90` chi con 1 option duy nhat `090 = Theo quyet dinh cua Toa an`
- Live portal check cung cho thay section `3. Tai lieu dinh kem` hien cac loai tai lieu mang ngu canh Toa an/thi hanh an; co the dung nhu dau hieu UX de review lai rang session dang nam o lane `VPTH_TA`

Chu giai `variant`:

```text
variant = bo field/input text portal hien ra sau khi chon mot option trong field cha.
```

Vi du:

- field cha: `Truong hop vi pham`
- option node 1: `VPTH_LDN`, value `01`
- option node 2: `VPTH_TA`, value `90`
- hai option co cung text, nhung co the mo ra bo field con khac nhau
- vi vay user phai chon dung ma `VPTH_LDN` hoac `VPTH_TA`, khong chi chon theo ten hien thi

Vi du text trung/giong:

```text
ADD_VIO_VPTH_LDN_ND168_K6D69
ADD_VIO_VPTH_TA_ND168_K6D69
```

`ADD_VIO_VPTH_TA_ND168_K6D69` la ma user-facing chot cho lane Toa an; khi trace van phai giu kem `portal_option_value=90`, `technical_node_index=2`.

Ma tom tat da chot cho lane Toa an:

```text
ADD_VIO_VPTH_TA_090
```

Y nghia:

- `ADD_VIO` = them vi pham
- `VPTH_TA` = alias nghiep vu Toa an
- `090` = basis duy nhat cua lane `REV_REASON_TYPE_ID=90`

Live verification artifact moi:

```text
runtime/portal_add_vio_mapper/20260523T165713Z_direct_vio90_0313644161/direct_vio_90_selected_add_vio_state.json
```

Tom tat artifact:

- `REV_REASON_TYPE_ID = 90`
- `visible_text_field_count = 4`
- `required_visible_text_field_count = 3`
- `VIO_BASIS` cua lane `90` chi con 1 option duy nhat: `090 = Theo quyet dinh cua Toa an`
- section `Tai lieu dinh kem` hien cac dong nhu `Ban an, quyet dinh cua Toa an`, `Van ban cua co quan thi hanh an dan su`

Current confirmed queue code values:

- lane `01`:
  `violation_case_option_value = 01`
  `violation_basis_option_value allowed = 001, 002, 034, 045, 011, 067, 068, 069, 070`
- lane `90`:
  `violation_case_option_value = 90`
  `violation_basis_option_value allowed = 090`

Variant visibility counters khi thuc hien:

- `hidden_field_count` = so field ky thuat dang bi an theo variant hien tai
- `hidden_variant_count` = so variant khac dang khong duoc chon
- `visible_field_count` = tong so field ky thuat dang duoc phep hien/nhap trong session hien tai
- `visible_text_field_count` = tong so vung input text dang hien trong session hien tai
- `required_visible_text_field_count` = so vung input text bat buoc trong session hien tai
- voi `ADD_VIO` hien tai:
  - `active variant` = `01`
  - `total mapped variants` = `1`
  - `hidden_variant_count` hien tai = `0`

Rule user-facing moi:

```text
Sau khi chon field ky thuat/option,
tool phai co cach bao cho user biet:
- dang co bao nhieu khung input text
- tung khung la gi
- khung nao bat buoc
```

Artifact de user xem nhanh:

```text
runtime/portal_add_vio_mapper/<timestamp>_add_vio_<MSDN>/<prefix>_input_text_surface_summary.md
```

Y nghia:

- user khong can doan xem can copy may doan text tu source khac
- chi can doc `visible_text_field_count`
- neu thay doi option thi phai doc lai summary moi

## 5C. ADD_VIO post-save branch

Sau `VIO_SAVE`, khong ket luan la session da xong.

Portal co the mo them branch thao tac tiep theo:

```text
ROOT: ADD_VIO
BRANCH: POST_SAVE
LEAF: VIO_POSTSAVE_PRINT_INFO
LEAF: VIO_POSTSAVE_EDIT_INFO
LEAF: VIO_POSTSAVE_PRINT_DOWNLOAD
```

Rule trace bat buoc:

- `add_vio_save_succeeded`
- `add_vio_postsave_branch_opened`
- `add_vio_print_info_clicked`
- `add_vio_print_info_download_started`
- `add_vio_print_info_download_saved`
- `add_vio_edit_info_clicked`

Rule luu artifact PDF:

- file PDF tai ve cua branch `In thong tin` phai co naming:
  `DD.MM.YY_ADD_VIO_<CO_QUAN_UPLOAD>_<MSDN>.pdf`
- khong dua `MSDN` vao ma logic nghiep vu goc
- trong file artifact/download, `MSDN` bat buoc nam o cuoi de user tim file de hon
- `<CO_QUAN_UPLOAD>` lay theo agency/row upload that, vi du `THUE`, `TOAAN`,
  `THIHANHAN`, `CONGAN`, `THANHTRA`, `DKKD`, `OTHER`

Vi du:

```text
26.05.26_ADD_VIO_THUE_0313644161.pdf
```

Lop du lieu can ghi:

| Grain | Noi ghi | Muc dich |
|---|---|---|
| `table` | `portal_action_logs` | trace click/save/download/edit |
| `table` | `workflow_checkpoints` | checkpoint branch sau save |
| `table` | `portal_snapshots` | dang ky file PDF tai ve / screenshot / html neu co |

Khuyen nghi helper:

- `portal_artifact_naming.py`
  de tao ten file user-facing on dinh cho PDF sau `In thong tin`

## 5D. Generic save-branch rule for portal

Ap dung cho moi lane portal co nut `Luu thong tin` hoac nut save tuong duong:

```text
ROOT: <ACTION_CODE>
BRANCH: INPUT
LEAF: <SAVE_BUTTON>

ROOT: <ACTION_CODE>
BRANCH: POST_SAVE
LEAF: <POST_SAVE_ACTION>
```

Rule:

- save la diem chuyen branch
- khong gop branch nhap lieu va branch sau save lam mot
- moi thao tac sau save phai duoc trace rieng
- neu co artifact tai ve, phai dat ten theo:
  `<ROOT_CODE>__<ARTIFACT_CODE>__DD.MM.YY__<MSDN>.<ext>`

Rule muc cao hon:

- neu branch sau save co `In thong tin`, `Tai file`, `Trinh that`, `ket qua xac nhan`
  ma portal co the chi cho xuat hien 1 lan
  thi branch do = `non_reproducible_high_risk`
- trong branch nay phai uu tien:
  trace -> screenshot/html -> download/register artifact -> moi duoc click tiep

## 6. View review chinh

Dung `view` nay de review lane `add`:

```sql
select *
from v_submit_add_queue
order by created_at desc, portal_action_id desc;
```

Neu batch lon, uu tien view hep theo action:

```sql
select * from v_submit_add_wr_queue;
select * from v_submit_add_vio_queue;
select * from v_submit_add_revo_queue;
```

Field quan trong:

- `add_queue_stage`
- `add_review_summary`
- `add_verify_goal`
- `count_rule_pass_flag`
- `submit_ready_flag`

Y nghia `add_queue_stage`:

- `draft_review_pending`
- `governance_pending`
- `count_review_pending`
- `count_rule_failed`
- `ready_for_live_submit`
- `rejected`
- `needs_review`

## 7. Step by step van hanh

### Step 1. Tao draft add request

```text
input row
-> action_type = add_*
-> queue vao SQLite
-> trace log
-> checkpoint
```

Checkpoint:

- `submit_action_draft_review_pending`
- `submit_add_lane_registered`

### Step 2. Review noi dung du thao

Review:

- `tieu_de`
- `mo_ta`
- `payload_note`
- `evidence_files`
- `expected_target_table_code`

Trace bat buoc:

- review ai da xem
- review ket luan gi
- con thieu truong nao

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

thi row moi co the thanh:

```text
submit_ready_flag = 1
status = queued
add_queue_stage = ready_for_live_submit
```

### Step 5. Live submit

Live worker sau nay chi nen doc:

```sql
select *
from v_submit_add_queue
where add_queue_stage = 'ready_for_live_submit'
order by created_at asc, portal_action_id asc;
```

### Step 6. Verify sau submit

Verify toi thieu:

- `add_alert` -> co row moi trong `warning_list`
- `add_violation_notice` -> co row moi trong `violation_notice_list`
- `add_revocation_decision` -> co row moi trong `revocation_decision_list`
- `add_alert_source` -> co row moi trong `source_data`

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
data/input/submit_actions_add_template.csv
```

Template locked theo lane add:

```text
data/input/submit_actions_add_wr_option_13_template.csv
data/input/submit_actions_add_wr_option_14_template.csv
data/input/submit_actions_add_wr_option_24_template.csv
data/input/submit_actions_add_vio_template.csv
data/input/submit_actions_add_revo_template.csv
```

Workbook locked sheet (dung voi --sheet-name):

```text
06_ADD_WR_OPT13
07_ADD_WR_OPT14
08_ADD_WR_OPT24
10_ADD_VIO
11_ADD_REVO
```

Runner rieng:

```text
run_portal_submit_add_queue.bat
```

## 9. Fallback

Neu co loi:

- `count_rule_failed` -> sua so dem, queue lai
- `draft_review_pending` -> review lai noi dung
- `governance_pending` -> cho duyet
- `needs_review` -> xem `v_submit_action_logs`
- `validation_failed` -> xem `dead_letters`

## 10. Handoff note

Model khac tiep quan lane nay chi can nho:

```text
1. Day la lane tao moi row tren portal.
2. Review uu tien tai v_submit_add_queue.
3. Count gate la bat buoc voi add_alert / add_violation_notice / add_revocation_decision.
4. Khong live submit neu chua co trace + checkpoint + review.
```

## 11. Subphase 1 worker guard

Subphase hien tai la `P2.1 ADD`:

```text
SQLite ready queue
-> portal_submit_add_worker.py
-> selector gate
-> live gate
-> trace/checkpoint
-> chi sau do moi noi Playwright submit that
```

File moi:

| File | Loai | Chuc nang |
|---|---|---|
| `config/portal/submit_add_selectors.json` | config | selector map rieng cho `ADD_WR / ADD_VIO / ADD_REVO` |
| `config/portal/submit_add_selectors.template.json` | config template | ban mau de reset selector |
| `config/portal/README.md` | guide | comment guide line cho portal config |
| `portal_submit_add_worker.py` | Python worker guard | doc `v_submit_add_queue`, trace, checkpoint, khoa live neu chua confirmed |
| `run_portal_submit_add_worker.bat` | runner | user chay dry-run/live-gated bang venv |

Lenh dry-run an toan:

```cmd
venv\Scripts\python.exe portal_submit_add_worker.py --mode dry-run --action-code ALL --limit 10
```

Dieu kien worker doc row:

```sql
select *
from v_submit_add_queue
where add_queue_stage = 'ready_for_live_submit'
  and submit_ready_flag = 1
  and count_rule_pass_flag = 1
  and draft_status = 'reviewed'
  and governance_status in ('approved', 'auto_approved');
```

Rule live gate:

- `dry-run` la mac dinh va khong click portal.
- `live` van bi khoa neu thieu `--allow-live-submit`.
- du co `--allow-live-submit`, worker van bi khoa neu selector config chua `confirmed`.
- selector config mac dinh `live_submit_enabled = false` de tranh submit nham.
- moi lan worker chon row se ghi `portal_action_logs` va `workflow_checkpoints`, tru khi chay test voi `--no-db-write`.
