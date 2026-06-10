# Phase 2.1 ADD_WR Lane Playbook

Tai lieu nay la lane mau cho nghiep vu `ADD_WR`: them canh bao moi tren portal.

Muc tieu:

- tach rieng field, selector, review, verify cho canh bao
- giu queue loi chung de batch lon van doc duoc
- giam nham lan giua `ADD_WR`, `ADD_VIO`, `ADD_REVO`
- giu du trace log, checkpoint, fallback, backup

## 1. Dinh nghia lane

| Muc | Gia tri |
|---|---|
| Phase | `P2` submit online |
| Subphase | `P2.1 ADD` |
| Lane | `ADD` |
| Business object | `WR` warning / canh bao |
| User action code | `ADD_WR` |
| Technical action_type | `add_alert` |
| SQLite review view | `v_submit_add_wr_queue` |
| Portal table expected | `warning_list` |
| Count rule | `WR +1 | VIO = | REVO =` |

## 2. ROOT -> BRANCH -> LEAF

```text
ROOT: BHS_<MSDN>
|
|-- BRANCH: P2_SUBMIT_ONLINE
|   |
|   |-- BRANCH: P2_1_ADD
|   |   |
|   |   `-- LEAF: ADD_WR
|   |       |-- field_contract
|   |       |-- portal_selector_map
|   |       |-- draft_review
|   |       |-- count_review
|   |       |-- governance_approval
|   |       |-- live_submit
|   |       `-- verify_write_back
```

Giai thich grain:

| Loai | Y nghia |
|---|---|
| `ROOT` | 1 ho so doanh nghiep `BHS_<MSDN>` |
| `BRANCH` | phase/lane nghiep vu cua ho so |
| `LEAF` | 1 action cu the can thao tac tren portal |
| `table` | noi luu row queue/log/checkpoint trong SQLite |
| `view` | lop doc/review/filter tu table |
| `field` | cot du lieu can dien hoac can verify |
| `row` | 1 action queue, 1 canh bao, hoac 1 log event |
| `cell` | gia tri tai giao diem `row + field` |

## 3. Field contract

Field bat buoc de queue draft:

| Field | Loai | Y nghia | Vi du |
|---|---|---|---|
| `ma_so_dn` | input field | ma so doanh nghiep de gan dung `BHS` | `0317120666` |
| `hs_phase_code` | selector field | phase user-facing | `P2` |
| `hs_lane_code` | selector field | lane thao tac | `ADD` |
| `hs_business_code` | selector field | doi tuong nghiep vu | `WR` |
| `hs_action_code` | shortcut field | ma action user-facing | `ADD_WR` |
| `tieu_de` | payload field | tieu de canh bao tren portal | `Canh bao bo sung ho so` |
| `reviewed_warning_count_current` | review field | so canh bao hien tai truoc khi add | `3` |
| `reviewed_violation_count_current` | review field | so vi pham hien tai truoc khi add | `7` |
| `reviewed_revocation_count_current` | review field | so thu hoi hien tai truoc khi add | `1` |
| `expected_warning_count_after` | review field | so canh bao ky vong sau khi add | `4` |
| `expected_violation_count_after` | review field | so vi pham ky vong sau khi add | `7` |
| `expected_revocation_count_after` | review field | so thu hoi ky vong sau khi add | `1` |

Field khuyen nghi:

| Field | Y nghia |
|---|---|
| `mo_ta` | noi dung/ly do canh bao, giup reviewer va portal operator hieu nhanh |
| `payload_note` | ghi chu noi bo, giu trong SQLite trace |
| `evidence_files` | duong dan PDF/image/HTML neu portal yeu cau upload |
| `governance_note` | ly do duyet hoac ghi chu review |
| `case_packet_ref` | gom nhieu action cung 1 BHS neu ho so phuc tap |
| `action_sort_index` | thu tu thao tac neu 1 BHS co nhieu action |

Field khong dung cho `ADD_WR`:

| Field | Ly do |
|---|---|
| `target_table_code` | chi dung cho `DEL_*` |
| `target_row_code` | chi dung khi can xoa/gỡ row da ton tai |
| `target_portal_event_id` | chi dung khi dinh danh row can xoa |
| `target_title_match` | chi dung khi match row can xoa |

## 4. Input -> xu ly -> output

```text
INPUT row: P2 + ADD + WR
-> portal_submit_queue.py
-> table portal_actions
-> table portal_action_logs
-> table workflow_checkpoints
-> view v_submit_add_wr_queue
-> review draft + count + governance
-> live submit worker
-> portal warning_list them row moi
-> scrape/verify current state
-> write-back Phase 1 SQLite
```

## 5. SQL review

Xem toan bo queue `ADD_WR`:

```sql
select *
from v_submit_add_wr_queue
order by created_at desc, portal_action_id desc;
```

Xem cac row chua san sang submit:

```sql
select
    portal_action_id,
    ma_so_dn,
    ten_dn,
    add_queue_stage,
    draft_status,
    governance_status,
    count_review_status,
    count_rule_pass_flag,
    add_review_summary
from v_submit_add_wr_queue
where add_queue_stage <> 'ready_for_live_submit'
order by created_at desc;
```

Xem cac row da san sang live submit:

```sql
select
    portal_action_id,
    action_ref,
    ma_so_dn,
    ten_dn,
    count_rule_expected_change,
    submit_ready_flag
from v_submit_add_wr_queue
where add_queue_stage = 'ready_for_live_submit'
order by created_at asc, portal_action_id asc;
```

Xem tracelog text input theo tung WR (per row):

```sql
select
    portal_action_id,
    action_ref,
    ma_so_dn,
    text_input_source_type,
    text_input_source_ref,
    text_input_capture_method,
    text_input_capture_actor,
    text_input_trace_ref,
    wr_text_field_count,
    wr_text_total_chars,
    wr_reason_text,
    wr_basis_text,
    created_at
from v_submit_wr_text_trace
order by created_at desc, log_id desc;
```

Xem tracelog ban de doc nhanh cho user (bilingual + field presence):

```sql
select
    portal_action_id,
    action_ref,
    ma_so_dn,
    trace_time,
    trace_step_vi,
    warning_case_option_value,
    warning_case_option_label_bilingual,
    wr_text_field_count,
    wr_text_total_chars,
    text_fields_presence_code,
    ly_do_canh_bao__warning_reason_removal,
    can_cu_canh_bao__warning_source_violation,
    noi_dung_quyet_dinh__warning_decision_violation,
    noi_nhan__warning_received_violation,
    trace_summary_short
from v_submit_wr_text_trace_user_readable
order by trace_time desc, log_id desc;
```

Xem gate bat buoc review text (must-check before continue):

```sql
select
    portal_action_id,
    action_ref,
    ma_so_dn,
    gate_step_vi,
    gate_status,
    review_confirmed,
    required_text_field_count,
    required_text_fields_json,
    text_input_review_actor,
    text_input_review_method,
    text_input_review_ref,
    text_input_review_note,
    created_at
from v_submit_text_review_gate
order by created_at desc, log_id desc;
```

Ma tran field text cho `ADD_WR`:

| Option | Bat buoc (required text field) | Tu chon (optional text fields) | Tong so text field co the nhap |
|---|---|---|---|
| `13` | `warning_reason_removal` | `warning_source_violation`, `warning_decision_violation`, `warning_received_violation` | min `1`, max `4` |
| `14` | `warning_reason_removal` | `warning_source_violation`, `warning_received_violation` | min `1`, max `3` |
| `24` | `warning_reason_removal` | `warning_source_violation`, `warning_received_violation` | min `1`, max `3` |

Luu y:

- Option `13` co them 3 truong ngay bat buoc (khong phai text): `warning_start_date`, `warning_end_date`, `warning_alert_date`.
- Option `14/24` khong duoc nhap cac truong ngay tren.

## 6. Portal selector map can nghien cuu

Trang portal thuc te can chot cac selector sau:

| Node | Loai | Muc dich | Trang thai |
|---|---|---|---|
| `enterprise_search_input` | input element | nhap `ma_so_dn` de mo BHS | da co pattern tu P1 |
| `enterprise_search_button` | action button | tim kiem BHS | da co pattern tu P1 |
| `enterprise_result_name_link` | clickable element | mo detail BHS | da co pattern tu P1 |
| `warning_tab_or_section` | selector/element | vao khu vuc canh bao | can map portal |
| `add_warning_button` | action button | mo form them canh bao | can map portal |
| `warning_title_input` | input element | dien `tieu_de` | can map portal |
| `warning_description_input` | input/textarea | dien `mo_ta` neu co | can map portal |
| `warning_file_upload_input` | file input | upload PDF neu co | can map portal |
| `warning_save_draft_button` | action button | luu du thao tren portal neu co | can map portal |
| `warning_submit_button` | action button | submit that | can map portal |
| `warning_result_row` | table row | row canh bao moi sau submit | can verify |

Rule selector:

- moi selector phai co ten nghiep vu on dinh
- moi click/fill/upload phai trace vao `portal_action_logs`
- neu selector doi, worker khong doan; chuyen `needs_review`
- retry 3-5 lan tuy collector latency/error, sau do stop tai checkpoint gan nhat

## 7. Checkpoint va fallback

| Step | Checkpoint | Fallback |
|---|---|---|
| queue draft | `submit_add_lane_registered` | review `v_submit_add_wr_queue` |
| draft review | `submit_action_draft_review_pending` | edit input row, queue lai neu can |
| count review | `count_review_pending` | scrape current state lai de lay so dem moi |
| governance | `governance_pending` | cap nhat bang review-update runner |
| live submit | `ready_for_live_submit` | chi worker live submit moi doc row nay |
| portal error | `portal_failed` | collector log selector/latency/error, retry theo policy |
| verify fail | `verification_failed` | scrape lai `warning_list`, doi chieu `WR +1` |

## 8. Batch rule

Voi batch lon:

- `1 row = 1 action ADD_WR`
- `1 BHS` co the co nhieu row neu vua `ADD_WR` vua `ADD_VIO/ADD_REVO`
- cung 1 BHS thi dung `case_packet_ref` va `action_sort_index`
- luon queue vao SQLite truoc, review xong moi live submit
- khong live submit neu `count_rule_pass_flag = 0`
- khong live submit neu `submit_ready_flag = 0`

## 9. Handoff nhanh

```text
phase_hien_tai: P2.1 ADD
lane_hien_tai: ADD_WR
root: BHS_<MSDN>
view_review: v_submit_add_wr_queue
runner_queue: run_portal_submit_add_queue.bat
input_template: data/input/submit_actions_add_template.csv
input_template_locked:
- data/input/submit_actions_add_wr_option_13_template.csv
- data/input/submit_actions_add_wr_option_14_template.csv
- data/input/submit_actions_add_wr_option_24_template.csv
input_sheet_locked:
- 06_ADD_WR_OPT13
- 07_ADD_WR_OPT14
- 08_ADD_WR_OPT24
header_rule_locked: field_key__portal_hint (runner auto lay field_key)
must_verify: WR +1 | VIO = | REVO =
next_step: run controlled post-submit verify checklist de chot result_verify_gate
```

Runner controlled verify that:

```text
run_portal_submit_add_wr_controlled_verify.bat
```

## 10. Worker/config guard da them

`ADD_WR` hien da co selector config rieng:

```text
config/portal/submit_add_selectors.json
```

Node trong config phai dung ten nghiep vu:

```text
enterprise_search_input
enterprise_search_button
enterprise_result_name_link
warning_tab_or_section
add_warning_button
warning_title_input
warning_description_input
warning_file_upload_input
warning_save_draft_button
warning_submit_button
warning_result_row
```

Worker guard:

```text
portal_submit_add_worker.py
run_portal_submit_add_worker.bat
```

Y nghia:

- `selector_gate` = cua kiem tra selector da confirmed chua.
- `live_gate` = cua cuoi cung truoc khi cho click/fill/upload/submit that.
- `dry-run` = chi doc queue + ghi trace, khong submit portal.
- `live` = chi duoc tiep tuc khi user xac nhan va config da bat.
- `order=newest` = uu tien action moi nhat trong queue khi test batch hien tai.

Trang thai dung hien tai:

```text
ADD_WR queue/review da co.
ADD_WR selector config da co.
ADD_WR option-variant map da co.
ADD_WR upload runtime map da co cho ATTACH_1792..1964.
ADD_WR controlled live submit da verify pass tren portal that.
result_verify_gate da duoc confirm=true.
```

Fallback neu portal timeout/network unreachable:

```text
checkpoint co the gap:
- submit_add_wr_controlled_verify_network_failed
- submit_add_wr_controlled_verify_search_no_match_failed
- submit_add_wr_controlled_verify_submit_click_timeout_failed
- submit_add_wr_controlled_verify_artifact_capture_failed
- submit_add_wr_controlled_verify_vpn_gate_not_confirmed
action: ghi trace/checkpoint vao SQLite, dung live submit, bat fallback restart_from_safe_root_then_replay_forward, roi rerun controlled verify.
```

Lenh dry-run de test dung batch moi nhat:

```text
venv\Scripts\python.exe portal_submit_add_worker.py --mode dry-run --action-code ADD_WR --limit 2 --order newest --config config/portal/submit_add_selectors.json
```

## 11. Form mapping thuc te sau khi click Them canh bao

Tai lieu chi tiet:

```text
PHASE_2_1_ADD_WR_FORM_MAPPING.md
```

Ket qua da xac dinh:

- route form: `/EntWarning/Create/{enterprise_id}`
- main form: `form#create-form`
- case select: `#REV_REASON_TYPE_ID`
- date inputs: `#START_DATE`, `#END_DATE`, `#ALERT_DATE`
- required reason textarea: `#REASON_REMOVAL`
- optional generated notice textareas: `#SOURCE_VIOLATION`, `#DECISION_VIOLATION`, `#RECEIVED_VIOLATION`
- upload links: `table.table a[data-ajax='true'][href*='/Uploader/UplodMultiple']`
- live save button: `#btnSaveRemove`

Safety:

- `#btnSaveRemove` la `live_write_action_button`, khong click neu chua review.
- `live_submit_enabled` van de `false` cho den khi `result_verify_gate` duoc confirm bang test post-submit that.
- Trước submit that phai qua `VPN_GATE`:
  - Neu chay `.bat`: user phai nhap EXACT `VPN_ON`
  - Neu chay Python truc tiep: user phai nhap EXACT `VPN_OK` hoac truyen `--vpn-confirmed`

Cap nhat moi:

- Da map upload runtime surface cho tat ca rows `ATTACH_1792,1793,1794,1795,1796,1797,1964`:
  - file input: `#UploadedFiles`
  - confirm button: `#Submit_btn`
  - close button: `#Cancel_btn`
  - ajax update surface: `#createView`
- Da them mapper mode `--map-upload-popup-all` de replay map nhieu row trong 1 run.
- Semantic rule cho upload:
  - `upload_initial` = tai file lan dau
  - `add_file` = them file bo sung
- Rule map chinh xac theo co quan:
  - dung field `evidence_files_by_row` de map file vao dung `ATTACH_xxxx`
  - 1 row co the co nhieu file: `ATTACH_1792=>file1|file2`
  - nhieu co quan: tach bang `;;` hoac xuong dong trong cell
- Trace rule cho upload:
  - thanh cong: `evidence_upload_initial_registered` hoac `evidence_add_file_registered`
  - that bai: ghi `dead_letters` / checkpoint failed voi chi tiet file
- Trace rule cho text input WR (ly do/can cu/...):
  - moi row `ADD_WR` co text trace rieng, khong dung chung cho toan batch
  - metadata field de nhap: `nguon_nhap_text`, `tham_chieu_nguon_text`, `cach_nhap_text`, `nguoi_nhap_text`, `ma_trace_nhap_text`, `ghi_chu_nhap_text`
  - step trace: `wr_text_input_trace_registered` (new queue) / `wr_text_input_trace_updated` (reused queue)
  - review view: `v_submit_action_logs`
- Rule gate bat buoc review text (new):
  - neu row co text input, bat buoc tick `text_input_review_confirmed` (alias `xac_nhan_review_text`) = `checked`
  - neu khong tick, runner chan row ngay tai queue validation (`validation_failed`)
  - voi option `13`, checklist review se bao gom ca:
    - `warning_case_option_value`
    - `warning_start_date`
    - `warning_end_date`
    - `warning_alert_date`
    - `warning_reason_removal`
  - trace/checkpoint sau khi queue:
    - `text_input_review_gate_passed`
    - `text_input_review_gate_skipped` (khong co text input)
  - review nhanh tai view: `v_submit_text_review_gate`
- Worker preflight rule (truoc live submit):
  - mac dinh bat `strict upload row-map` cho `ADD_WR`: co file thi phai map `evidence_files_by_row`
  - mac dinh chan `cross-row duplicate file` (1 file map nhieu `ATTACH_xxxx`)
  - row/file preflight se ghi trace/checkpoint theo tung muc:
    - `evidence_upload_preflight_passed|failed|not_needed`
    - `evidence_upload_row_preflight_passed|failed`
    - `evidence_upload_file_preflight_passed|failed`
  - cap nhat `portal_evidence_uploads.portal_response_json.trace_status` = `preflight_passed|preflight_failed`
- Da bo sung `RESULT_VERIFY_GATE` checklist vao config de chot pre-submit/post-submit.
- Da bo sung controlled verify trace:
  - `form_field_state_before_submit`
  - `submit_request_capture` (POST payload preview)
- Da chot thu tu submit on dinh cho ADD_WR:
  - `upload evidence -> fill text/date -> submit`
  - tranh mat gia tri date/text do partial refresh sau upload.
- Da chot ket qua live verify that:
  - run pass: `runtime/portal_submit_add_wr_controlled_verify/20260521T043126Z_action_55_0317120666`
  - `post_submit_passed = true`, `row_count_delta = expected_delta = 1`
  - `portal_actions.status` cua action `55` = `submitted_verified`
  - `config/portal/submit_add_selectors.json` -> `lanes.ADD_WR.selectors.result_verify_gate.confirmed = true`
