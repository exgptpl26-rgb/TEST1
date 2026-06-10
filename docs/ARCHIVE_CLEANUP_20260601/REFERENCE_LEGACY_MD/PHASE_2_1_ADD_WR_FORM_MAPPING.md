# P2.1 ADD_WR Form Mapping

Tai lieu nay ghi lai mapping thuc te sau khi click `Them canh bao` tren portal.

## 1. Scope

```text
ROOT: BHS_<MSDN>
BRANCH: P2.1_ADD
LEAF: ADD_WR
Portal route: /EntWarning/Create/{enterprise_id}
Form: form#create-form
Live action: #btnSaveRemove
```

Artifact da dung:

```text
runtime/portal_add_wr_mapper/20260520T132220Z_add_wr_0317120666
```

Rule an toan:

- Day la form ghi du lieu that len portal.
- `#btnSaveRemove` la `live_write_action_button`, khong click neu chua review.
- Upload popup chua duoc map day du, nen live submit van disabled.
- Moi lan fill/click/upload phai ghi trace log + checkpoint + fallback.

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_0317120666
|
`-- BRANCH: P2_SUBMIT_ONLINE
    `-- BRANCH: P2_1_ADD
        `-- LEAF: ADD_WR
            |-- warning_create_form
            |-- warning_case_select
            |-- warning_date_inputs
            |-- warning_textareas
            |-- warning_attachment_rows
            `-- warning_submit_button
```

## 3. Element / selector / action map

| Node | Web term | Selector | Required | Chuc nang |
|---|---|---|---|---|
| `add_warning_button` | `action_button` | `a.a-btn[href^='/EntWarning/Create/']` | yes | Mo form them canh bao |
| `warning_create_form` | `form_element` | `form#create-form` | yes | Form POST `/EntWarning/Create/{enterprise_id}` |
| `warning_case_select` | `select_element` | `#REV_REASON_TYPE_ID` | yes | Chon truong hop canh bao |
| `warning_start_date_input` | `date_input_element` | `#START_DATE` | yes | Ngay bat dau thoi han |
| `warning_end_date_input` | `date_input_element` | `#END_DATE` | yes | Ngay ket thuc thoi han |
| `warning_alert_date_input` | `date_input_element` | `#ALERT_DATE` | yes | Ngay canh bao tren he thong |
| `warning_description_input` | `textarea_element` | `#REASON_REMOVAL` | yes | Ly do / yeu cau bao cao cu the |
| `warning_source_violation_textarea` | `textarea_element` | `#SOURCE_VIOLATION` | no | Can cu / nguon vi pham trong mau thong bao |
| `warning_decision_violation_textarea` | `textarea_element` | `#DECISION_VIOLATION` | no | Noi dung he qua / quyet dinh trong mau thong bao |
| `warning_received_violation_textarea` | `textarea_element` | `#RECEIVED_VIOLATION` | no | Noi nhan |
| `warning_file_upload_input` | `ajax_upload_link_group` | `table.table a[data-ajax='true'][href*='/Uploader/UplodMultiple']` | optional | Mo popup/link upload PDF/image |
| `warning_attachment_count_inputs` | `numeric_input_group` | `input[name^='listAttachFia'][name$='.itemCount']` | optional | So ban/so file cua tung dong tai lieu |
| `warning_submit_button` | `live_write_action_button` | `#btnSaveRemove` | yes | Luu thong tin, goi `JPostReg.CoreSubmit('create-form', event)` |

## 4. Option observed + field variant map

`#REV_REASON_TYPE_ID`:

| Value | Label |
|---|---|
| `13` | Yeu cau doanh nghiep bao cao |
| `14` | Canh bao khac |
| `24` | Thong bao yeu cau doanh nghiep tam ngung/cham dut kinh doanh nganh nghe co dieu kien |

Artifact option map:

```text
runtime/portal_add_wr_mapper/20260520T132220Z_add_wr_0317120666/add_wr_option_variants.json
```

Option matrix (Section 2):

| Option | Required visible fields | Optional visible fields | Hidden fields |
|---|---|---|---|
| `13` | `REV_REASON_TYPE_ID`, `START_DATE`, `END_DATE`, `ALERT_DATE`, `REASON_REMOVAL` | `SOURCE_VIOLATION`, `DECISION_VIOLATION`, `RECEIVED_VIOLATION` | `ObjectOther_*` |
| `14` | `REV_REASON_TYPE_ID`, `REASON_REMOVAL` | `SOURCE_VIOLATION`, `RECEIVED_VIOLATION` | `START_DATE`, `END_DATE`, `ALERT_DATE`, `DECISION_VIOLATION`, `ObjectOther_*` |
| `24` | `REV_REASON_TYPE_ID`, `REASON_REMOVAL` | `SOURCE_VIOLATION`, `RECEIVED_VIOLATION` | `START_DATE`, `END_DATE`, `ALERT_DATE`, `DECISION_VIOLATION`, `ObjectOther_*` |

Fill order by option:

| Option | Fill order |
|---|---|
| `13` | `#REV_REASON_TYPE_ID -> #START_DATE -> #END_DATE -> #ALERT_DATE -> #REASON_REMOVAL -> #SOURCE_VIOLATION -> #DECISION_VIOLATION -> #RECEIVED_VIOLATION` |
| `14` | `#REV_REASON_TYPE_ID -> #REASON_REMOVAL -> #SOURCE_VIOLATION -> #RECEIVED_VIOLATION` |
| `24` | `#REV_REASON_TYPE_ID -> #REASON_REMOVAL -> #SOURCE_VIOLATION -> #RECEIVED_VIOLATION` |

## 5. Upload rows observed

| Attachment | Count input | Upload route hint |
|---|---|---|
| Ban an, quyet dinh cua Toa an | `#NumberPage-1792` | `/Uploader/UplodMultiple?...ENTERPRISE_ATTACHMENT_ID=1792...` |
| Van ban cua co quan thi hanh an dan su | `#NumberPage-1793` | `/Uploader/UplodMultiple?...ENTERPRISE_ATTACHMENT_ID=1793...` |
| Van ban cua co quan thue | `#NumberPage-1794` | `/Uploader/UplodMultiple?...ENTERPRISE_ATTACHMENT_ID=1794...` |
| Van ban cua co quan cong an | `#NumberPage-1795` | `/Uploader/UplodMultiple?...ENTERPRISE_ATTACHMENT_ID=1795...` |
| Ket luan cua co quan thanh tra | `#NumberPage-1796` | `/Uploader/UplodMultiple?...ENTERPRISE_ATTACHMENT_ID=1796...` |
| Thong bao vi pham cua Phong Dang ky kinh doanh | `#NumberPage-1797` | `/Uploader/UplodMultiple?...ENTERPRISE_ATTACHMENT_ID=1797...` |
| Khac | `#NumberPage-1964` | `/Uploader/UplodMultiple?...ENTERPRISE_ATTACHMENT_ID=1964...` |

Note:

- `ENTERPRISE_ATTACHMENT_ID` co the thay doi theo portal/config, nen selector toi uu la theo row label + link `Tải lên`, khong hard-code ID neu chua can.
- File input that co the chi xuat hien sau khi click `Tải lên`; can map popup o buoc tiep theo.

## 6. Next mapping step

```text
Click 1 link Tai len an toan
-> capture upload popup
-> identify file input / confirm button / close button
-> update selector config
-> dry-run fill only
-> review
-> moi tinh den live submit
```

## 7. Focus scope: Section 2 and Section 3

Ban dang focus dung tam nghiep vu:

- `Section 2. THONG TIN CANH BAO` = payload business data
- `Section 3. TAI LIEU DINH KEM` = evidence attachment rows + upload actions

Section 2 fill contract (conditional by option):

| Option | Order | Field | Selector | Rule |
|---|---|---|---|---|
| `13` | 1 | Truong hop canh bao | `#REV_REASON_TYPE_ID` | required |
| `13` | 2 | Ngay bat dau thoi han | `#START_DATE` | required, `dd/MM/yyyy` |
| `13` | 3 | Ngay ket thuc thoi han | `#END_DATE` | required, `dd/MM/yyyy` |
| `13` | 4 | Ngay canh bao tren he thong | `#ALERT_DATE` | required, `dd/MM/yyyy` |
| `13` | 5 | Ly do/Yeu cau bao cao cu the | `#REASON_REMOVAL` | required |
| `13` | 6 | Source/legal text | `#SOURCE_VIOLATION` | optional |
| `13` | 7 | Decision text | `#DECISION_VIOLATION` | optional |
| `13` | 8 | Noi nhan | `#RECEIVED_VIOLATION` | optional |
| `14`, `24` | 1 | Truong hop canh bao | `#REV_REASON_TYPE_ID` | required |
| `14`, `24` | 2 | Ly do canh bao | `#REASON_REMOVAL` | required |
| `14`, `24` | 3 | Source/legal text | `#SOURCE_VIOLATION` | optional |
| `14`, `24` | 4 | Noi nhan | `#RECEIVED_VIOLATION` | optional |

Section 3 attachment contract:

| Row code | Label | Count input | Upload action |
|---|---|---|---|
| `ATTACH_1792` | Ban an, quyet dinh cua Toa an | `#NumberPage-1792` | `multipleFiles_addMode(1792,'EntWarning')` |
| `ATTACH_1793` | Van ban cua co quan thi hanh an dan su | `#NumberPage-1793` | `multipleFiles_addMode(1793,'EntWarning')` |
| `ATTACH_1794` | Van ban cua co quan thue | `#NumberPage-1794` | `multipleFiles_addMode(1794,'EntWarning')` |
| `ATTACH_1795` | Van ban cua co quan cong an | `#NumberPage-1795` | `multipleFiles_addMode(1795,'EntWarning')` |
| `ATTACH_1796` | Ket luan cua co quan thanh tra | `#NumberPage-1796` | `multipleFiles_addMode(1796,'EntWarning')` |
| `ATTACH_1797` | Thong bao vi pham cua Phong Dang ky kinh doanh | `#NumberPage-1797` | `multipleFiles_addMode(1797,'EntWarning')` |
| `ATTACH_1964` | Khac | `#NumberPage-1964` | `multipleFiles_addMode(1964,'EntWarning')` |

Upload popup/runtime mapping da xac nhan (all attachment rows):

| Node | Selector | Ghi chu |
|---|---|---|
| upload_file_input | `#UploadedFiles` | input file hien inline tren cung page cho ATTACH_1792..1964 |
| upload_confirm_button | `#Submit_btn` | nut xac nhan tai len cho ATTACH_1792..1964 |
| upload_close_button | `#Cancel_btn` | nut dong popup/runtime cho ATTACH_1792..1964 |
| runtime_surface | `#createView` | vung update AJAX sau click `Tai len` |

Artifact:

```text
runtime/portal_add_wr_mapper/20260520T163231Z_add_wr_0317120666/add_wr_upload_popup_map_summary.json
```

Rule:

- Upload popup selector da chot cho ATTACH_1792,1793,1794,1795,1796,1797,1964.
- Khi upload xong phai verify lai count input + trace checkpoint.
- Upload semantics:
  - `upload_initial` = tai file lan dau
  - `add_file` = them file bo sung
- Upload mapping theo tung co quan/hang:
  - input field: `evidence_files_by_row`
  - syntax: `ATTACH_1792=>path1|path2 ;; ATTACH_1793=>path3`
  - row code phai thuoc tap da map: `ATTACH_1792,1793,1794,1795,1796,1797,1964`
- Upload trace contract:
  - success trace step: `evidence_upload_initial_registered` hoac `evidence_add_file_registered`
  - failure trace signal: `dead_letters` / checkpoint failed voi noi dung loi file
  - worker preflight trace step (truoc live):
    - `evidence_upload_preflight_passed|failed|not_needed`
    - `evidence_upload_row_preflight_passed|failed`
    - `evidence_upload_file_preflight_passed|failed`
  - preflight context duoc ghi vao `portal_evidence_uploads.portal_response_json.trace_status`

Result verify gate checklist (draft):

- Pre-submit: xac nhan dung BHS, dung option, dung required fields theo option, dung row attachment.
- Post-submit: quay lai warning list, check count rule `WR +1 | VIO = | REVO =`, verify row moi, luu screenshot/html + trace.
