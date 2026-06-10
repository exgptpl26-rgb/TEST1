# Input Folder

Thu muc nay dung cho file input nho truoc khi chay batch lon.

Thuat ngu song ngu nhanh (EN|VI), bao gom `alias`, `selector`, `review gate`, `preflight`:

```text
SQL_BILINGUAL_LEARNING_GLOSSARY.md
```

## Small lookup test

File:

```text
data/input/small_lookup.csv
```

## Bulk lookup up to 1000

File khuyến nghị:

```text
data/input/bulk_lookup_1000.csv
```

Cấu trúc:

```csv
ma_so_dn
0313168057
0313253270
...
```

Rule vận hành:

- Mỗi dòng là 1 mã số doanh nghiệp.
- Tối đa mặc định `1000` doanh nghiệp cho một run.
- Worker vẫn xử lý tuần tự từng mã vì portal chỉ search 1 mã mỗi lần.
- Trước batch lớn phải chạy backup SQLite.
- Không dùng browser `back/forward` làm retry mặc định.
- Nếu lỗi, worker restart về safe root, clear form, verify `active_ma_so_dn`, rồi replay forward.
- Chỉ click tên doanh nghiệp nếu result row khớp đúng `active_ma_so_dn`.
- Nếu không khớp thì log `search_result_code_mismatch`, không click nhầm hồ sơ.
- Sau batch phải review `results.csv`, `sqlite_ready_profiles.csv`, và SQLite.

Tài liệu chi tiết:

- [BATCH_INPUT_1000_OPERATING_RULES.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/BATCH_INPUT_1000_OPERATING_RULES.md)

Cau truc:

```csv
ma_so_dn
0302957250
...
```

Rule:

- Chi dien 3-5 ma so doanh nghiep cho lan test dau.
- Moi lan portal van chi search 1 `ma_so_dn`.
- Sau khi chay, review SQLite truoc khi tang len batch lon.
- Khong mo DB Browser de sua DB khi Python dang ghi.

ROOT -> BRANCH -> LEAF:

```text
ROOT: data/input/small_lookup.csv
|
|-- BRANCH: danh sach ma_so_dn test nho
|   |-- LEAF: dong 1
|   |-- LEAF: dong 2
|   `-- LEAF: dong 3-5
|
`-- BRANCH: ket qua ghi SQLite
    |-- LEAF: companies
    |-- LEAF: portal_actions
    |-- LEAF: portal_action_logs
    `-- LEAF: workflow_checkpoints
```

## Phase intake flow (Step1 -> Step5)

File template:

```text
data/input/phase_intake_flow_template.csv
```

Mixed decision template (optional):

```text
data/input/phase_intake_mixed_decision_template.csv
```

Runner:

```text
run_phase_intake_flow.bat
```

Core columns:

```csv
ma_so_dn,intake_flow_code,intake_business_code,intake_action_code,mixed_decision_code,source_ref,note,evidence_files
```

Routing rule:

- `intake_action_code` co gia tri -> uu tien route theo action code.
- `intake_flow_code=info` -> info only.
- `intake_flow_code=add|del` -> route theo business code.
- `auto`:
  - current `WR+VIO+REVO = 0` -> `ADD_PREP`
  - current `WR+VIO+REVO > 0` -> `MIXED_REVIEW`
- `MIXED_REVIEW` se tao `step2_mixed_decision_template.csv` de user chon `selected_action_code` roi rerun.

Output artifacts:

- `step1_intake_normalized.csv`
- `step2_lookup_input.csv`
- `step2_caseboard_enriched.csv`
- `step2_mixed_pending.csv` (neu co)
- `step2_mixed_decision_template.csv` (neu co)
- `step3_draft_prepare_p2.csv`
- `step3_dispatcher_input.csv`
- `trace.log`, `summary.json`, manifest files

SQLite checkpoint:

- `intake_step2_route_resolved`
- `intake_step3_draft_prepared`

Bridge Step3 -> P2 queue/review batch:

```text
run_phase_step3_to_p2_bridge.bat
```

Hoac chay truc tiep:

```cmd
venv\Scripts\python.exe phase_step3_to_p2_bridge.py --step3-input runtime\phase_intake_flow\<run_dir>\step3_draft_prepare_p2.csv
```

Bridge output:

- `queue_input_bridge.csv`
- `deferred_rows.csv` (neu co row DEL khong hop current count)
- `queue_results_mirror.csv`
- `review_update_input.csv`
- `summary.json`

## Phase 2 submit queue

File khuyen nghi:

```text
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Control workbook khuyen nghi cho van hanh that:

```text
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Huong dan noi P1 scrape sang P2 submit:

```text
PHASE1_TO_PHASE2_OPERATION_GUIDE.md
```

Vai tro:

- Excel = bang dieu phoi de user nhap/review lenh cho batch dang lam.
- SQLite = noi luu du lieu that, tracelog, checkpoint, history va resume state.
- Export/report tu SQLite = noi user xem trang thai tong hop khi scale lon.
- Worker doc Excel/CSV -> ghi queue vao SQLite -> chay portal -> cap nhat checkpoint/log.

Sheet chinh:

- `00_DASHBOARD`: huong dan nhanh + codebook nhanh trong cung 1 sheet hub.
- `01_QUEUE`: moi row = 1 action tren 1 BHS/MSDN.
- `02_TEXT_INPUTS`: text dai theo tung CELL portal, vi du `CanCu_CELL_01`.
- `03_UPLOAD_FILES`: file upload theo co quan/row portal.
- `04_REVIEW_GATES`: checklist bat buoc truoc khi save/print/submit.
- `06_SQLITE_LINKS`: view/table SQLite nen tra khi can xem sau.
- `07_TRACELOG_VIEW`: noi mirror tracelog/checkpoint de user doc nhanh.
- `08_DA_XU_LY`: noi gom ho so da submit that va da co ket qua verify sau submit.

ROOT -> BRANCH -> LEAF:

```text
ROOT: 01_QUEUE.Action Ref = BHS_<MSDN>__<OPERATION>__<SEQ>
|
|-- BRANCH: 02_TEXT_INPUTS.Text Ref
|   `-- LEAF: CanCu_CELL_01 / LyDo_CELL_02 / NoiDung_CELL_03 / NoiNhan_CELL_04
|
|-- BRANCH: 03_UPLOAD_FILES.Upload group ref
|   `-- LEAF: Agency row / file path / upload status
|
|-- BRANCH: 04_REVIEW_GATES.Review gate ref
|   `-- LEAF: TEXT_REVIEW_GATE / UPLOAD_REVIEW_GATE / PRINT_DRAFT_GATE / LIVE_SUBMIT_GATE
|
`-- BRANCH: SQLite deep detail
    `-- LEAF: portal_actions / portal_action_logs / workflow_checkpoints / evidence_queue
```

Rule quan trong:

- Excel khong thay the SQLite; Excel chi la control plane.
- User xem ho so da trinh/chua trinh/loi/retry/deferred bang export/report tu
  SQLite, khong dung workbook lam database trang thai dai han.
- Neu Excel bi loi format, van co the resume tu SQLite bang `run_id` va `action_ref`.
- Neu checkpoint `FAILED/BLOCKED`, user sua dung row trong Excel hoac sua source file,
  sau do rerun theo `Action Ref`.
- Trinh that phai co `LIVE_SUBMIT_GATE=pass` va xac nhan user; khong auto submit neu
  checklist chua pass.
- Sheet `08_DA_XU_LY` chi nhan row sau khi submit that va post-submit verify co ket
  qua. Khong dua ho so draft/review-only vao sheet nay.
- Khong tao them nhieu sheet neu thong tin chi la chi tiet trace; chi tiet trace nen
  nam trong SQLite/PDF/log va duoc link tu workbook.

### P1 scrape trace trong control workbook

Trong `01_QUEUE`, phase scrape duoc quan ly bang cac cot:

```text
Scrape required? (Can scrape?)
Scrape sequence (Lan scrape)
Scrape status (Trang thai scrape)
Scrape checkpoint (Checkpoint scrape)
Scrape completed at (Hoan tat scrape luc)
Ready for P2? (San sang P2?)
Scrape trace note (Ghi chu scrape)
```

Nguyen tac:

- `P1_SCRAPE` la buoc nen chay truoc `P2 ADD/DEL` neu chua co current state moi nhat.
- Neu cung `MSDN` xuat hien nhieu lan trong workbook, cot `Scrape sequence` se tu dem
  day la lan scrape thu may theo workbook.
- `Scrape trace note` chi la ghi chu nho de user biet vi du:
  `scrape lan 2 theo workbook`.
- Sau khi scrape xong, worker cap nhat `Scrape status=done`,
  `Scrape checkpoint=company_profile_scraped`, va `Ready for P2?=yes`.
- `P2 ADD/DEL` chi nen chay khi gate `SCRAPE_READY_FOR_P2` da pass hoac SQLite da co
  current state moi nhat duoc verify.
- Dispatcher smoke rule:
  - Workbook user-facing co the dung header song ngu nhu `MSDN (Ma so DN)`,
    `Phase (Pha)`, `Operation (Nghiep vu)`; dispatcher se map ve key ky thuat.
  - Neu row `P2` chua `Ready for P2? = yes/pass/checked`, dispatcher dua vao
    `dispatch_deferred.csv`, khong coi la loi.
  - Dry-run tot can co `dead_letter_count=0`, `P1` routed, va `P2` deferred cho den
    khi scrape/review gate pass.

ROOT -> BRANCH -> LEAF:

```text
ROOT: 01_QUEUE.Action Ref = BHS_<MSDN>__P1_SCRAPE__<SEQ>
|
|-- BRANCH: P1 scrape latest state
|   |-- LEAF: Scrape sequence
|   |-- LEAF: Scrape checkpoint
|   `-- LEAF: Scrape trace note
|
`-- BRANCH: P2 continuation
    |-- LEAF: 02_TEXT_INPUTS
    |-- LEAF: 03_UPLOAD_FILES
    `-- LEAF: 04_REVIEW_GATES / SCRAPE_READY_FOR_P2
```

File ky thuat cu van duoc ho tro:

```text
data/input/submit_actions_template.csv
```

Sheet runner doc mac dinh:

```text
INPUT_QUEUE
```

Template rieng cho subphase `THEM / ADD / INSERT`:

```text
data/input/submit_actions_add_template.csv
```

Template locked rieng cho `ADD_WR` theo option (chi hien field dung option):

```text
data/input/submit_actions_add_wr_option_13_template.csv
data/input/submit_actions_add_wr_option_14_template.csv
data/input/submit_actions_add_wr_option_24_template.csv
```

Tai lieu chuan session tham chieu nhanh:

```text
PHASE_2_1_ADD_WR_CREATE_STANDARD.md
PHASE_2_1_ADD_WR_FORM_MAPPING.md
PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md
```

Template locked rieng cho `ADD_VIO` va `ADD_REVO`:

```text
data/input/submit_actions_add_vio_template.csv
data/input/submit_actions_add_revo_template.csv
```

`ADD_VIO` current portal field bridge:

```text
Portal "Truong hop vi pham" -> input column "violation_case_option_value" -> technical field VIO_CASE -> selector #REV_REASON_TYPE_ID
Portal "Can cu vi pham" -> input column "violation_basis_option_value" -> technical field VIO_BASIS -> selector #SOURCE_REV_ID
Portal "Ngay bat dau thoi han" -> input column "violation_start_date" -> technical field VIO_START_DATE -> selector #START_DATE
Portal "Ngay ket thuc thoi han" -> input column "violation_end_date" -> technical field VIO_END_DATE -> selector #END_DATE
Portal "Ngay canh bao tren he thong" -> input column "violation_alert_date" -> technical field VIO_ALERT_DATE -> selector #ALERT_DATE
Portal "Can cu" -> input column "violation_source_text" -> technical field VIO_SOURCE_TEXT -> selector #SOURCE_REVOCATION
Portal "Noi dung" -> input column "violation_decision_text" -> technical field VIO_DECISION_TEXT -> selector #DECISION_VIOLATION
Portal "Noi nhan" -> input column "violation_received_text" -> technical field VIO_RECEIVED_TEXT -> selector #RECEIVED_VIOLATION
```

### ADD_VIO text input source flow

File dien text cho 1 ho so that:

```text
data/input/add_vio_text_input_template.json
```

File nay dung khi minh dang thao tac tung ho so that tren portal va muon paste/lay text tu
nguon khac truoc khi worker fill vao portal.

Batch lon thi text input di theo workbook/CSV queue:

```text
data/input/submit_actions_add_vio_template.csv
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Mapping text input:

```text
ROOT: BHS_<MSDN>
|
`-- BRANCH: ADD_VIO / Create
    |
    |-- LEAF: CanCu_CELL_01 -> violation_source_text -> #SOURCE_REVOCATION
    |-- LEAF: LyDo_CELL_02 -> violation_reason_text -> #REASON_REMOVAL
    |-- LEAF: NoiDung_CELL_03 -> violation_decision_text -> #DECISION_VIOLATION
    `-- LEAF: NoiNhan_CELL_04 -> violation_received_text -> #RECEIVED_VIOLATION
```

Review gate:

- `text_input_review_confirmed = checked` moi du dieu kien di tiep.
- Neu field text dang hien tren portal ma input trong file rong thi block tai checkpoint.
- Neu option/variant portal lam thay doi so CELL hien thi, worker phai trace
  `visible_text_field_count` va chi fill dung CELL dang visible.
- Khong duoc dung chung 1 text cho tat ca WR/VIO/REVO; moi action row phai co text
  rieng va trace rieng.

Trace output:

- Portal fill step ghi checkpoint dang `add_vio_<cell_code>_filled`.
- SQLite queue payload giu `text_input_trace`.
- Review nhanh bang view queue/action log cua phase P2, rieng WR co
  `v_submit_wr_text_trace_user_readable`; VIO can doc payload/action log cho den khi
  tao view rieng `v_submit_vio_text_trace_user_readable`.

Submit approval text rieng:

```text
data/input/submit_approval_payload_example.json
```

Key can dien cho modal trinh that:

```text
submit_note_text -> SUBMIT_NOTE_CELL_01 -> #DecisionReason
```

Counter khi chay queue/gate:

- `option_variant_hidden_field_count` = so field ky thuat dang bi an theo variant dang chon
- `option_variant_hidden_variant_count` = so variant khac dang bi an/khong duoc chon

Template rieng cho subphase `GO BO / XOA BO / REMOVE / DELETE`:

```text
data/input/submit_actions_remove_template.csv
```

Template locked rieng cho `DEL_WR / DEL_VIO / DEL_REVO`:

```text
data/input/submit_actions_del_wr_template.csv
data/input/submit_actions_del_vio_template.csv
data/input/submit_actions_del_revo_template.csv
```

Tai lieu chuan session tham chieu nhanh:

```text
PHASE_2_2_DEL_WR_STANDARD.md
PHASE_2_2_DEL_VIO_STANDARD.md
PHASE_2_2_DEL_REVO_STANDARD.md
PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md
```

Cau truc:

```csv
ma_so_dn,hs_phase_code,hs_lane_code,hs_business_code,hs_action_code,action_type,tieu_de,mo_ta,warning_case_option_value,warning_start_date,warning_end_date,warning_alert_date,warning_reason_removal,ly_do_canh_bao,warning_source_violation,can_cu_canh_bao,warning_decision_violation,noi_dung_quyet_dinh,warning_received_violation,noi_nhan,text_input_source_type,nguon_nhap_text,text_input_source_ref,tham_chieu_nguon_text,text_input_capture_method,cach_nhap_text,text_input_capture_actor,nguoi_nhap_text,text_input_trace_ref,ma_trace_nhap_text,text_input_capture_note,ghi_chu_nhap_text,ma_vi_pham,muc_do,payload_note,evidence_files,evidence_files_by_row,tai_lieu_theo_co_quan,evidence_upload_mode,governance_status,governance_note,draft_status,count_review_status,reviewed_warning_count_current,reviewed_violation_count_current,reviewed_revocation_count_current,expected_warning_count_after,expected_violation_count_after,expected_revocation_count_after,target_table_code,target_row_code,target_portal_event_id,target_title_match,text_input_review_confirmed,xac_nhan_review_text,text_input_review_note,ghi_chu_review_text,text_input_review_ref,ma_review_text,text_input_review_actor,nguoi_review_text,text_input_review_method,cach_review_text
0301427204,P2,ADD,WR,,,EXAMPLE TITLE,EXAMPLE DESCRIPTION,13,20/05/2026,18/08/2026,02/09/2026,Ly do canh bao,,Can cu nguon,,,,,copy_source,,portal://evidence/row-01,,copy_paste,,operator_01,,WR-TEXT-TRACE-001,,copied from legal source,, , ,Example business note,,ATTACH_1792=>C:\EVIDENCE\toa_an_01.pdf|C:\EVIDENCE\toa_an_02.pdf;;ATTACH_1794=>C:\EVIDENCE\thue_01.pdf,,upload_initial,draft,Example review note,reviewed,verified,3,7,1,4,7,1,,,,checked,,Reviewed text fields before queue,,REVIEW-001,,reviewer_01,,manual_checkbox,
```

Rule:

- Queue vao SQLite truoc, chua live submit ngay.
- Moi row `ADD_WR` co trace text input rieng (khong dung chung cho toan batch WR).
- Rule bat buoc moi: neu row co text input thi phai xac nhan review text truoc khi queue.
  - dung `text_input_review_confirmed` hoac alias `xac_nhan_review_text` = `checked` (hoac `true/1/yes`)
  - neu khong xac nhan, row se bi `validation_failed` va khong duoc di tiep
- Template CSV mac dinh da duoc dong bo theo rule nay:
  - tat ca file mau add/remove/mixed deu co cot `text_input_review_confirmed` va metadata review
  - file mau mac dinh de `checked` de user thay dung form queue hop le ngay tu ban dau
- Runner da doc truc tiep `.xlsx` / `.xlsm`.
- Neu dung Excel, uu tien workbook:
  - `data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx`
  - sheet chay: `01_QUEUE`
  - sheet locked cho ADD_WR:
    - `06_ADD_WR_OPT13` (Yeu cau doanh nghiep bao cao)
    - `07_ADD_WR_OPT14` (Canh bao khac)
    - `08_ADD_WR_OPT24` (Thong bao tam ngung/cham dut NNKD co dieu kien)
  - sheet locked action bo sung:
    - `10_ADD_VIO` (Them vi pham)
    - `11_ADD_REVO` (Them thu hoi)
    - `12_DEL_WR` (Xoa canh bao)
    - `13_DEL_VIO` (Xoa vi pham)
    - `14_DEL_REVO` (Xoa thu hoi)
  - catalog sheet:
    - `09_ADD_WR_LOCKED_GUIDE` (danh muc tat ca sheet locked va lane/action tuong ung)
  - header tren sheet locked co dang: `field_key__portal_hint`
    - runner se tu dong doc `field_key`
    - phan `portal_hint` de user biet field nay thuoc khung nao tren portal
  - `ADD_VIO` co them bo cot planner ngay:
    - `violation_case_option_value`
    - `violation_basis_option_value`
    - `violation_start_date_input`
    - `violation_end_date_input`
    - `violation_alert_date_input`
    - `violation_term_days_input`
    - `violation_alert_offset_days_input`
    - `violation_start_date`
    - `violation_end_date`
    - `violation_alert_date`
    - `violation_term_days_calc`
    - `violation_alert_offset_days_calc`
  - Rule planner ngay `ADD_VIO`:
    - `violation_case_option_value` = ma field cha `Truong hop vi pham`
    - `violation_basis_option_value` = ma field con `Can cu vi pham`
    - hien tai variant da xac nhan la `01`
    - basis option da xac nhan: `001, 002, 034, 045, 011, 067, 068, 069, 070`
    - 3 cot ngay portal/effective van la cot chinh thuc/mac dinh:
      - `violation_start_date`
      - `violation_end_date`
      - `violation_alert_date`
    - planner chi la lop ho tro khi user chu dong muon thay doi/nghien cuu ngay
    - user co the nhap ngay truc tiep vao `*_input`
    - hoac nhap so ngay vao `violation_term_days_input` / `violation_alert_offset_days_input`
    - neu cung co ngay input va so ngay, ngay input duoc uu tien
    - worker doc 3 cot effective: `violation_start_date`, `violation_end_date`, `violation_alert_date`
    - 2 cot `*_calc` dung de review so ngay, khong phai cot nhap chinh
    - sau khi nhap xong trong Excel, can `Save` workbook de cong thuc duoc tinh/cache truoc khi Python runner doc file
- Uu tien mode than thien voi user:
  - `hs_phase_code` + `hs_lane_code` + `hs_business_code`
  - hoac `hs_action_code`
- `action_type` la mode ky thuat cu, van duoc ho tro de backward-compatible.
- Rule format Excel bat buoc:
  - giu dung format Excel da duoc user + project thong nhat trong cac phien truoc
  - khong duoc pha bo cuc, freeze pane, font family, font size, autofit, wrap text, filter, hyperlink/menu dieu huong va grouped styling neu khong co yeu cau moi
  - moi nang cap workbook/template moi phai them theo format hien co, khong reset ve format mac dinh
  - neu can them cot moi, phai chen theo logic format hien tai va uu tien comment guide ro rang
- Rule map user-facing:
  - `P2 + ADD + WR` -> `add_alert`
  - `P2 + DEL + WR` -> `remove_alert`
  - `P2 + ADD + VIO` -> `add_violation_notice`
  - `P2 + DEL + VIO` -> `remove_violation_notice`
  - `P2 + ADD + REVO` -> `add_revocation_decision`
  - `P2 + DEL + REVO` -> `remove_revocation_decision`
- `P2 + ADD + SRC` -> `add_alert_source`
- `P2 + DEL + SRC` -> `remove_alert_source`
- `P2 + STAT + LOCK` -> `lock_business`
- `P2 + STAT + UNLOCK` -> `unlock_business`
- Quick matrix cho `P2.1 ADD`:
  - `ADD_WR` = canh bao: can `tieu_de` + 6 field count review
  - `ADD_VIO` = vi pham: can `tieu_de` + `mo_ta` + 6 field count review
  - `ADD_VIO` current mapped required portal inputs:
    - `violation_case_option_value`
    - `violation_basis_option_value`
    - `violation_start_date`
    - `violation_end_date`
    - `violation_alert_date`
    - `violation_source_text`
    - `violation_decision_text`
  - `ADD_REVO` = thu hoi: can `tieu_de` + `mo_ta` + 6 field count review
  - `ADD_SRC` = nguon du lieu: can `payload_note` hoac extra field; optional / portal-dependent
  - `ADD_VIO` co bo date planner an toan trong workbook Excel; CSV khong co cong thuc nen neu dung CSV hay dien truc tiep 3 cot ngay effective
- `OPTION_VARIANT_FIELD_GATE` cho `ADD_WR`:
  - bat buoc `warning_case_option_value` = `13` hoac `14` hoac `24`
  - option `13`: can them `warning_start_date`, `warning_end_date`, `warning_alert_date`, `warning_reason_removal`
  - option `14/24`: can `warning_reason_removal`; cac field ngay khong duoc dung
  - review gate truoc khi trinh:
    - neu option `13`, checklist review bat buoc se gom it nhat: `warning_case_option_value`, `warning_start_date`, `warning_end_date`, `warning_alert_date`, `warning_reason_removal`
    - checklist nay chi duoc pass khi tick `text_input_review_confirmed` (alias `xac_nhan_review_text`) = `checked`
  - so field text theo option:
    - option `13`: min `1` (bat buoc `warning_reason_removal`), max `4` (`warning_reason_removal`, `warning_source_violation`, `warning_decision_violation`, `warning_received_violation`)
    - option `14`: min `1`, max `3` (`warning_reason_removal`, `warning_source_violation`, `warning_received_violation`)
    - option `24`: min `1`, max `3` (`warning_reason_removal`, `warning_source_violation`, `warning_received_violation`)
  - co the nhap bang alias user-friendly:
    - `ly_do_canh_bao` -> `warning_reason_removal`
    - `can_cu_canh_bao` -> `warning_source_violation`
    - `noi_dung_quyet_dinh` -> `warning_decision_violation`
    - `noi_nhan` -> `warning_received_violation`
  - field khong hop option se bi sanitize (hoac block neu chay `--option-gate-mode strict`)
- Rule file upload:
  - `evidence_upload_mode = upload_initial` = tai file lan dau
  - `evidence_upload_mode = add_file` = them file bo sung
  - moi file duoc queue se co trace log/checkpoint dang ky evidence trong SQLite
  - worker preflight (`portal_submit_add_worker.py`) mac dinh strict:
    - `ADD_WR` co file dinh kem phai map `evidence_files_by_row`
    - chan 1 file map qua nhieu `ATTACH_xxxx` (tranh nham co quan)
    - co the mo long bang flag: `--allow-flat-evidence-for-add-wr`, `--allow-cross-row-duplicate-file`
  - de map chinh xac theo tung co quan/hang tai lieu (muc 3), dung `evidence_files_by_row`:
    - alias: `tai_lieu_theo_co_quan` (map cung nghia voi `evidence_files_by_row`)
    - syntax text: `ATTACH_1792=>path1|path2 ;; ATTACH_1793=>path3`
    - hoac JSON object: `{"ATTACH_1792":["path1","path2"],"ATTACH_1793":["path3"]}`
    - chi ap dung cho `ADD_WR`; neu row code khong hop le se bi validation_failed
  - trong file mau, duong dan evidence mac dinh dang dung:
    - `evidence/sample_notice.pdf`
    - user co the thay bang duong dan file thuc te cua minh truoc khi queue
- Rule quan trong:
  - `ADD_SRC` khong phai la buoc tra cuu `MSDN`
  - `ADD_SRC` chi dung sau khi da mo dung `BHS_<MSDN>` va portal co form nguon du lieu rieng
- `governance_status` mac dinh nen la `draft` de buoc du thao/review xuat hien tu dau.
- Nhieu file evidence tach bang dau `|`.
- Neu `ma_so_dn` chua co trong SQLite thi item se vao `dead_letters`.
- Review bang `v_submit_action_queue`, `v_submit_action_logs`, `v_submit_evidence_queue`.
- Review tracelog WR de doc nhanh cho user: `v_submit_wr_text_trace_user_readable`.
- Rieng lane `THEM / ADD / INSERT`, uu tien review bang `v_submit_add_queue`.
- Khi batch lon, uu tien view hep theo action:
  - `v_submit_add_wr_queue` cho `ADD_WR`
  - `v_submit_add_vio_queue` cho `ADD_VIO`
  - `v_submit_add_revo_queue` cho `ADD_REVO`
- Trong lane `THEM / ADD / INSERT`, uu tien 3 nghiep vu core:
  - `ADD_WR`
  - `ADD_VIO`
  - `ADD_REVO`
- `ADD_SRC` de o trang thai du phong cho den khi xac nhan portal thuc te co man hinh source rieng.
- `Phase 2` hien tai co 2 sub-phase nghiep vu chinh:
  - `THÊM (Add)` = `add_alert`, `add_violation_notice`, `add_revocation_decision`, `add_alert_source`
  - `GỠ/XÓA (Remove/Delete)` = `remove_alert`, `remove_violation_notice`, `remove_revocation_decision`, `remove_alert_source`
- Neu la action `remove_*` thi phai co `target locator`: dien it nhat 1 trong 4 cot `target_table_code`, `target_row_code`, `target_portal_event_id`, `target_title_match` de tranh xoa nham.
- Trong template remove moi, `text_input_review_confirmed` duoc khuyen nghi dat `checked` truoc khi queue de pass text review gate.
- Moi action deu phai co `draft_status`: thong thuong bat dau tu `draft`, sau khi xem du thao thi doi sang `reviewed`.
- Rieng cac action lien quan `WR / VIO / REVO` phai co `count_review_status` va so dem truoc-sau:
  - `reviewed_warning_count_current`
  - `reviewed_violation_count_current`
  - `reviewed_revocation_count_current`
  - `expected_warning_count_after`
  - `expected_violation_count_after`
  - `expected_revocation_count_after`
- Rule kiem soat so dem cho `WR / VIO / REVO`:
  - `add_alert` -> `WR +1`, `VIO =`, `REVO =`
  - `remove_alert` -> `WR -1`, `VIO =`, `REVO =`
  - `add_violation_notice` -> `WR =`, `VIO +1`, `REVO =`
  - `remove_violation_notice` -> `WR =`, `VIO -1`, `REVO =`
  - `add_revocation_decision` -> `WR =`, `VIO =`, `REVO +1`
  - `remove_revocation_decision` -> `WR =`, `VIO =`, `REVO -1`
- Nghia la voi action co anh huong `WR / VIO / REVO`, ca 3 nhom so dem deu phai duoc review. Chi nhom dang thao tac moi duoc thay doi `+1/-1`; 2 nhom con lai phai giu nguyen.
- Live submit chi duoc phep khi:
  - `draft_status = reviewed`
  - `count_review_status = verified` doi voi `WR / VIO / REVO`
  - `governance_status = approved` hoac `auto_approved`

Runner goi y:

```text
run_portal_submit_queue.bat
run_portal_submit_add_queue.bat
run_portal_submit_remove_queue.bat
run_portal_submit_review_update.bat
```

Chay truc tiep sheet locked (vi du):

```text
venv\Scripts\python.exe portal_submit_queue.py --input data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx --sheet-name 01_QUEUE
```

## Phase 2 mixed BHS + PDF packet

File khuyen nghi:

```text
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

File ky thuat cu van duoc ho tro:

```text
data/input/submit_actions_mixed_bhs_pdf_template.csv
```

Sheet runner doc mac dinh:

```text
INPUT_QUEUE
```

Doc them:

```text
PHASE_2_MIXED_BHS_PDF_QUEUE_FRAMEWORK.md
```

Dung cho truong hop:

- 1 `BHS` co nhieu action hon hop
- vua `ADD` vua `DEL`
- co `WR / VIO / REVO`
- co file `PDF` rieng hoac dung chung

Rule:

- `1 row = 1 action`
- `1 BHS = nhieu row`
- User co the dien `hs_phase_code + hs_lane_code + hs_business_code` thay cho `action_type`.
- `PDF` di theo tung row action
- neu nhieu action dung chung 1 file, van phai lap lai `evidence_files` tren tung row lien quan
- dung them field packet:
  - `case_packet_ref`
  - `queue_packet_ref`
  - `bhs_mixture_mode`
  - `action_sort_index`
  - `shared_evidence_ref`
  - `evidence_packet_code`
  - `evidence_group_role`
  - `pdf_policy`

View review:

```text
v_submit_mixed_bhs_queue
v_submit_evidence_queue
```

Runner:

```text
run_portal_submit_mixed_bhs_queue.bat
```

## Phase dispatcher workbook

File khuyen nghi:

```text
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Sheet runner doc mac dinh:

```text
01_QUEUE
```

Y nghia:

- 1 workbook co the tron `P1 + P2 + P3`
- `P1` = scrape thong tin moi nhat
- `P2` = queue submit/review action
- `P3` = export office/report file

Rule:

- `1 row = 1 leaf`
- `hs_phase_code` la khoa route uu tien
- dispatcher chay theo thu tu an toan:
  - `P1`
  - `P2`
  - `P3`
- phase blank co the duoc infer tu field, nhung explicit `P1/P2/P3` van an toan hon
- neu co row `P1` hoac `P2`, dispatcher se backup SQLite truoc khi chay
- `P2` row duoc preflight validation ngay tai dispatcher truoc khi goi `portal_submit_queue.py`
- `P3` row duoc preflight validation ngay tai dispatcher truoc khi goi `export_office_bundle.py`
- neu phase nao fail thi dung lai, khong nhay tiep phase sau

Trace artifact moi:

```text
dispatch_preflight.jsonl
```

Y nghia:

- `passed` = row hop le de dua vao routed input cua phase do
- `failed` = row bi chan ngay tai dispatcher va dua vao `dispatch_dead_letters.csv`

Field co ban:

```text
ma_so_dn
hs_phase_code
hs_lane_code
hs_business_code
hs_action_code
export_formats
export_output_dir
export_mode
export_run_ref
export_output_name
```

Runner:

```text
run_phase_excel_dispatcher.bat
python phase_excel_dispatcher.py --input data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx --sheet-name 01_QUEUE
```

Doc them:

```text
PHASE_DISPATCHER_PLAYBOOK.md
```

## Phase 2 review/update lane

File khuyen nghi:

```text
data/input/submit_action_review_template.csv
```

Cau truc:

```csv
action_ref,portal_action_id,draft_status,count_review_status,governance_status,governance_note,review_actor,review_note
BHS_0301427204__PHASE_2__LANE_2D__STEP_2D_03__ACTION_00000022,,reviewed,verified,approved,Example governance approval note,business_owner_1,Example review note
```

Rule:

- uu tien `action_ref`; `portal_action_id` chi la fallback
- dung lane nay de doi `draft_status`, `count_review_status`, `governance_status`
- khi `governance_status = approved/auto_approved/rejected` thi phai co `review_actor`
- runner nay chi review/update queue action, chua live submit

Runner:

```text
run_portal_submit_review_update.bat
python portal_submit_review_update.py --input data/input/submit_action_review_template.csv
```

