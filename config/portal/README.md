# Portal Config Guide

> YOU ARE HERE (Ban dang o day)
>
> - Folder role (Vai tro thu muc): Cau hinh portal cho Python worker
> - Current business phase (Phase nghiep vu hien tai): `P2.1 ADD`
> - Current lane (Nhanh hien tai): `ADD_VIO`
> - What to edit here (Nen sua gi o day): Selector, codebook, variant gate rule, field mapping
> - What not to do here (Khong nen lam o day): Khong doi logic nghiep vu tong, khong ghi password, khong bat live submit khi chua review
> - Portal field bridge (Cau noi giua portal va ky thuat):
>   - Portal `Truong hop vi pham` = technical `VIO_CASE` = `variant gate field`
>   - Portal `Can cu vi pham` = technical `VIO_BASIS` = `child select field`
>   - Portal `Ngay bat dau thoi han` = technical `VIO_START_DATE` = `date field`
>   - Portal `Can cu` = technical `VIO_SOURCE_TEXT` = `CanCu_CELL_01`

Folder nay gom cac file cau hinh rieng cho thao tac tren portal.

Rule chung:

- Khong ghi password vao file nay. Password nam trong `config/private.secrets.env`.
- Moi selector phai co ten nghiep vu on dinh de user/model khac doc duoc.
- Moi field ky thuat va ma codebook phai di theo thu tu thao tac that `ROOT -> BRANCH -> LEAF`.
- Moi click/fill/upload/submit phai co trace log, checkpoint, fallback.
- Live submit chi duoc bat khi queue da review va selector da confirmed.
- Neu portal thay doi giao dien, khong doan selector. Chuyen action ve `needs_review`.

## P2.1 ADD Selector Config

File chinh:

- `submit_add_selectors.json`

File mau de reset/copy:

- `submit_add_selectors.template.json`
- `portal_form_codebook.template.json`

Y nghia:

- `lane` = nhanh nghiep vu (business lane), vi du `ADD_WR`.
- `action_type` = ten ky thuat Python/SQLite, vi du `add_alert`.
- `selector` = CSS selector hoac locator dung de tim element tren portal.
- `confirmed` = chi set `true` sau khi da test tren portal that.
- `live_submit_enabled` = khoa an toan, mac dinh `false`.
- `field_code / variant_code / button_code` = ma user-facing on dinh de user chi can nhap ma ngan.
- `region_code` = ma vung nhap text, uu tien goi theo dang `TenNghia_CELL_XX`.

Codebook bo sung:

- `portal_form_codebook.json`

Y nghia:

- tach rieng `selector map` va `user-facing code map`
- selector doi thi sua selector, khong doi ma user-facing
- codebook phai co them lop `glossary + info_note` de user quen cau chu portal van tra cuu lai duoc
- moi ma quan trong nen co:
  - `label_vi`
  - `label_en`
  - `portal_text_exact`
  - `user_hint_vi`
  - `when_to_use`
  - `memory_tag`
  - `info_note_vi`

Quick lookup:

- `ACTION_CODE` = ma nghiep vu chinh
- `VARIANT_CODE` = ma truong hop con
- `FIELD_CODE` = ma field can thao tac
- `BUTTON_CODE` = ma nut can bam
- `VARIANT_GATE` = field cha mo layout field con

ROOT -> BRANCH -> LEAF:

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: P2_SUBMIT_ONLINE
|   `-- BRANCH: P2_1_ADD
|       |-- LEAF: ADD_WR  -> warning_list
|       |-- LEAF: ADD_VIO -> violation_notice_list
|       `-- LEAF: ADD_REVO -> revocation_decision_list
```

## ADD_VIO Variant Gate Rule

`ADD_VIO` co field cha/con:

- `VIO_CASE` (`#REV_REASON_TYPE_ID`) = Truong hop vi pham (Violation case), field cha / variant gate.
- `VIO_BASIS` (`#SOURCE_REV_ID`) = Can cu vi pham (Violation basis), field con / child select.
- `VIO_BASIS` chi duoc click sau khi da chon `VIO_CASE`, vi portal ASPX an/hien field con theo option cha.

Field map nhanh de user doc:

| User nhin tren portal | Technical field | Loai o ky thuat | Selector |
|---|---|---|---|
| `Truong hop vi pham` | `VIO_CASE` | `variant gate field` | `#REV_REASON_TYPE_ID` |
| `Can cu vi pham` | `VIO_BASIS` | `child select field` | `#SOURCE_REV_ID` |
| `Ngay bat dau thoi han` | `VIO_START_DATE` | `date field` | `#START_DATE` |
| `Ngay ket thuc thoi han` | `VIO_END_DATE` | `date field` | `#END_DATE` |
| `Ngay canh bao tren he thong` | `VIO_ALERT_DATE` | `date field` | `#ALERT_DATE` |
| `Can cu` | `VIO_SOURCE_TEXT` | `CanCu_CELL_01` | `#SOURCE_REVOCATION` |
| `Ly do/Yeu cau bao cao cu the` | `VIO_REASON_TEXT` | `LyDo_CELL_02` | `#REASON_REMOVAL` |
| `Noi dung` | `VIO_DECISION_TEXT` | `NoiDung_CELL_03` | `#DECISION_VIOLATION` |
| `Noi nhan` | `VIO_RECEIVED_TEXT` | `NoiNhan_CELL_04` | `#RECEIVED_VIOLATION` |

Codebook option cho `VIO_BASIS` nam trong:

```text
config/portal/portal_form_codebook.json
```

Artifact mapping moi nhat:

```text
runtime/portal_add_vio_mapper/20260523T095729Z_add_vio_0313644161
```

Live-risk:

- `Luu thong tin` la nut ghi du lieu that, khong bam tu dong neu chua co review/confirm.
- Moi date input va textarea phai co trace rieng theo `action_ref`.
- Chuan dat ten tong nam trong `PORTAL_FIELD_NAMING_STANDARD.md`.

## Mock Test Contract

Rule moi:

- Field portal that da map duoc phai duoc "nho bang cau truc", khong nho bang hoi thoai.
- Nguon nho chuan:
  - `config/portal/portal_form_codebook.json`
  - `PORTAL_FORM_CODEBOOK.md`
  - artifact run that trong `runtime/portal_add_vio_mapper/...`
- Mock test chi duoc dung lai field co `selector_status = confirmed` hoac `runtime_resolution_required = true` da co artifact that.

ADD_VIO da chot that:

- `VIO_CASE` = `#REV_REASON_TYPE_ID`
- `VIO_BASIS` = `#SOURCE_REV_ID`
- `VIO_START_DATE` = `#START_DATE`
- `VIO_END_DATE` = `#END_DATE`
- `VIO_ALERT_DATE` = `#ALERT_DATE`
- `VIO_TXT_01` = `#SOURCE_REVOCATION`
- `VIO_TXT_02` = `#REASON_REMOVAL`
- `VIO_TXT_03` = `#DECISION_VIOLATION`
- `VIO_TXT_04` = `#RECEIVED_VIOLATION`
- `VIO_SAVE` = `#btnSaveRemove`

Upload row rule:

- User-facing alias vi du `THUE` chi la alias.
- Mock test va worker that phai resolve `THUE -> portal row label -> runtime attachment id`.
- Session that ngay `2026-05-26` xac nhan `THUE -> row_3 -> attachment_id=1800`.

Post-save detail view rule:

- Sau `VIO_SAVE`, lane `ADD_VIO` di vao man hinh detail:
  - route pattern: `/Home/DetailViolation/{violation_detail_id}`
- Man hinh nay phai duoc xem la `detail view after save`, khong phai `create form`.
- Field da thay tren man hinh nay da duoc ma hoa theo nhom `VIO_DTL_*`.
- Bottom action bar da thay:
  - `VIO_DTL_UPDATE` = `Cap nhat`
  - `VIO_DTL_SUBMIT` = `Trinh duyet ho so`
  - `VIO_DTL_DELETE` = `Xoa ho so`
  - `VIO_DTL_PRINT_DRAFT` = `In du thao`

Critical post-save flow rule:

- Luong xu ly phase sau luu thong tin:
  1. `VIO_DTL_PRINT_DRAFT`
- Nhung nut quan trong khac:
  - `VIO_DTL_UPDATE` (optional side action)
  - `VIO_DTL_DELETE` (optional side action)
  - `VIO_DTL_SUBMIT` (separate phase entry)
- Bat buoc tracelog:
  - `post_save_detail_view_detected`
  - `post_save_action_selected`
  - `post_save_action_result_captured`
  - `post_save_print_draft_completed`
- Fallback:
  - `retry_same_action`
  - `return_detail_root_and_replay`
  - `manual_confirm`
- Safety gates:
  - `VIO_DTL_DELETE` requires explicit user confirm

Submit phase separation:

- `Trinh duyet ho so` tach rieng thanh `P2_SUBMIT_APPROVAL`.
- Dieu kien vao phase submit:
  - `post_save_print_draft_completed`
  - `final_user_review_completed`
