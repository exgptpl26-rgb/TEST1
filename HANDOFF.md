# Live Handoff

Tai lieu nay la handoff truc chien, dung de ban giao bat ky luc nao.

Muc tieu:

- nguoi moi vao la tiep tuc duoc ngay
- khong mat context phase dang lam
- co du rule, gate, fallback, backup
- co ROOT -> BRANCH -> LEAF de nhin nhanh trang thai

## 0. Latest Hot Checkpoint (2026-05-22)

```text
phase_hien_tai: P2.1 ADD_WR controlled live verify
step_hien_tai: post-submit verify da pass tren du lieu that
checkpoint_hien_tai:
- action 55 (MSDN 0317120666) = submitted_verified
- action 56 (MSDN 0314304626) = retry_later (search_no_match)
- result_verify_gate.confirmed = true
- ADD_WR template lock theo option da san sang:
  - 06_ADD_WR_OPT13 / 07_ADD_WR_OPT14 / 08_ADD_WR_OPT24
  - header format: field_key__portal_hint (runner auto normalize)
- Locked template da mo rong cho toan bo lane core:
  - 10_ADD_VIO / 11_ADD_REVO
  - 12_DEL_WR / 13_DEL_VIO / 14_DEL_REVO
  - remove runner da ho tro --sheet-name de chay truc tiep sheet locked
- run_dir_pass = runtime/portal_submit_add_wr_controlled_verify/20260521T043126Z_action_55_0317120666

next_step:
- tiep tuc action retry_later (vd action 56) theo fallback restart_from_safe_root_then_replay_forward
- giu lane ADD_WR theo flow: upload evidence -> fill text/date -> submit -> verify -> write-back

case_A_B_C:
- A pass: submit_action_post_submit_verified
- B verify_fail: submit_action_post_submit_verify_failed
- C hard_fail: network/search_no_match/submit_click_timeout/artifact_capture_failed

fallback:
- view_review: v_submit_add_wr_queue
- trace_log: portal_action_logs
- checkpoint: workflow_checkpoints

evidence_path:
- run pass artifacts: runtime/portal_submit_add_wr_controlled_verify/20260521T043126Z_action_55_0317120666
```

## 0A. Latest Doc Checkpoint (2026-05-24)

```text
phase_hien_tai: P2 session standardization sync
step_hien_tai: chot bo ma cho ADD_WR + DEL_WR/DEL_VIO/DEL_REVO
checkpoint_hien_tai:
- ADD_WR da co doc chuan rieng: PHASE_2_1_ADD_WR_CREATE_STANDARD.md
- DEL_WR da co doc chuan rieng: PHASE_2_2_DEL_WR_STANDARD.md
- DEL_VIO da co doc chuan rieng: PHASE_2_2_DEL_VIO_STANDARD.md
- DEL_REVO da co doc chuan rieng: PHASE_2_2_DEL_REVO_STANDARD.md
- PORTAL_FORM_CODEBOOK.md da dong bo session add/remove moi
- PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md da gan link session standard

confirmed_vs_pending:
- ADD_WR = live_form_confirmed + upload_runtime_confirmed + controlled_verify_confirmed
- ADD_REVO = pending_live_mapping
- DEL_WR = queue_standard_confirmed + portal_live_mapping_pending
- DEL_VIO = queue_standard_confirmed + portal_live_mapping_pending
- DEL_REVO = queue_standard_confirmed + portal_live_mapping_pending

next_step:
- neu tiep tuc add lane: uu tien live-map ADD_REVO
- neu tiep tuc del lane: phai map portal live cho nut xoa/xac nhan xoa tren 3 lane DEL_*

fallback:
- doc nhanh codebook: PORTAL_FORM_CODEBOOK.md
- doc add_wr: PHASE_2_1_ADD_WR_CREATE_STANDARD.md
- doc remove: PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md

evidence_path:
- safe point doc: runtime/safe_points/del_add_standard_sync_20260524T010018Z
```

## 0B. Latest ADD_VIO Post-Save Checkpoint (2026-05-24)

```text
phase_hien_tai: P2.1 ADD_VIO post-save standardization
step_hien_tai: chot branch sau VIO_SAVE
checkpoint_hien_tai:
- sau VIO_SAVE, xem day la BRANCH moi: POST_SAVE
- leaf da chot:
  - VIO_POSTSAVE_PRINT_INFO
  - VIO_POSTSAVE_EDIT_INFO
  - VIO_POSTSAVE_PRINT_DOWNLOAD
- trace bat buoc:
  - add_vio_save_succeeded
  - add_vio_postsave_branch_opened
  - add_vio_print_info_clicked
  - add_vio_print_info_download_started
  - add_vio_print_info_download_saved
  - add_vio_edit_info_clicked
- naming helper da tao:
  - portal_artifact_naming.py
- PDF naming rule:
  - DD.MM.YY_ADD_VIO_<CO_QUAN_UPLOAD>_<MSDN>.pdf
  - example: 26.05.26_ADD_VIO_THUE_0313644161.pdf

next_step:
- live-map that selector cua branch `In thong tin` va `Sua thong tin` tren portal
- neu co tai PDF that, dang ky artifact vao `portal_snapshots`

fallback:
- doc checklist: ADD_VIO_REAL_CHECKLIST.md
- doc codebook: PORTAL_FORM_CODEBOOK.md
- doc playbook: PHASE_2_1_ADD_INSERT_PLAYBOOK.md

evidence_path:
- safe point doc: runtime/safe_points/add_vio_postsave_trace_20260524T013939Z
```

## 0C. Latest irreversible-branch checkpoint (2026-05-24)

```text
phase_hien_tai: P2 save-to-submit high-risk rule lock
step_hien_tai: chot nguyen tac tu save -> submit online
checkpoint_hien_tai:
- tu SAVE_BRANCH_GATE tro di co the roi vao branch `non_reproducible_high_risk`
- dac biet nghiem ngat voi:
  - In thong tin
  - Tai file PDF
  - Trinh that / Submit online
  - man hinh ket qua / xac nhan chi xuat hien 1 lan
- trong branch nay phai lam theo thu tu:
  trace -> screenshot/html -> download/save file -> register portal_snapshots -> moi click tiep

why_it_matters:
- co nhung file/PDF/man hinh tren portal chi xuat hien 1 lan
- neu bo lo o thoi diem do thi sau nay khong tai tao lai duoc

next_step:
- live-map that leaf `In thong tin`, `Tai file`, `Trinh that`, `result screen`
- dua trace contract nay vao worker live sau
```

---

## 1. Handoff Rule (Always Ready)

Moi lan handoff phai co toi thieu:

```text
phase_hien_tai
step_hien_tai
checkpoint_hien_tai
next_step
case_A_B_C
fallback
evidence_path
```

Rule bo sung:

```text
Moi thong tin thuc thi quan trong deu phai co trace log:
- action dang chay
- quyet dinh continue / stop / retry / fallback
- ket qua review / verify / approve
- diem loi va diem co the tiep tuc
```

Safety contract:

```text
trace + checkpoint + fallback + backup
```

Context-read contract:

```text
read core only
targeted files only
avoid broad rereads unless checkpoint/schema changed
```

Neu thieu mot trong 4 phan tren, chua du dieu kien handoff.

Rule log contract:

```text
Neu user dua yeu cau/rule moi co anh huong lau dai,
phai cap nhat PROJECT_RULE_CHANGELOG.md va file chuyen mon lien quan.
Khong de rule chi nam trong chat.
```

---

## 2. Current Runtime Snapshot

| Muc | Gia tri hien tai |
|---|---|
| Phase hien tai | `phase_2_submit_foundation_in_progress` |
| Ten phase | `User-facing Phase 2 - Trinh ho so online - dang dung lane queue/approval SQLite truoc khi live submit` |
| Trang thai login | da vao portal thanh cong |
| Dich den du lieu chinh | SQLite local + DB Browser |
| Operating brain | `Python = engine thuc thi`; `SQLite = kho du lieu + queue + log + checkpoint + review view`; `Portal = noi thao tac/nghiep vu that` |
| SQLite DB | `data/business_violation.sqlite` da init schema |
| SQLite backup | `backup_sqlite.py` + `run_sqlite_backup.bat` da san sang |
| Latest SQLite backup | `backups/sqlite/20260518T083714Z_backup` |
| SQLite storage mode | van con 2 mode: `append` va `current_state` |
| Backup cadence rule | bat buoc duy tri backup clean-data `hang tuan / hang thang / hang quy` |
| Small lookup runner | `run_portal_small_lookup.bat` dung `data/input/small_lookup.csv` |
| Submit queue runner | `run_portal_submit_queue.bat` dung `data/input/submit_actions_template.csv` |
| Submit review-update runner | `run_portal_submit_review_update.bat` dung `data/input/submit_action_review_template.csv` |
| Latest submit queue ref test run | `runtime/portal_submit_queue/20260520T034757Z_portal_submit_queue` |
| Latest mixed BHS test input | `data/input/submit_actions_mixed_bhs_pdf_test_20260520.csv` |
| Latest mixed BHS safe point | `runtime/safe_points/phase2_mixed_bhs_pdf_test_20260520T104050` |
| Latest mixed BHS draft queue result | `2 BHS x 3 actions = 6 draft queue rows da vao SQLite thanh cong` |
| Latest count-review bug fix | `sqlite_store.py` da fix truong hop count = `0` bi xem la blank trong `_parse_non_negative_count()` |
| Latest queue UX update | `portal_submit_queue.py` da ho tro `user_phase_code + user_business_code` hoac `user_action_code`, khong con bat buoc user phai nho `action_type` |
| Latest HS label update | `portal_submit_queue.py` da ho tro them `hs_phase_code + hs_lane_code + hs_business_code` hoac `hs_action_code`; smoke test 3 ma so da chay tai `runtime/portal_submit_queue/20260520T042056Z_portal_submit_queue` |
| Latest Excel input update | Workbook chinh nam tai `data/input/WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx`; workbook cu da chuyen thanh reference/legacy trong `data/input/WORKFLOW` |
| Latest locked sheet expansion | workbook submit queue da co them `10_ADD_VIO`, `11_ADD_REVO`, `12_DEL_WR`, `13_DEL_VIO`, `14_DEL_REVO`; remove runner da ho tro `--sheet-name` de chay dung locked sheet |
| Latest CSV gate sync | toan bo template CSV huong dan user da dong bo `TEXT_INPUT_REVIEW_GATE` + evidence sample path; validator cap ham pass tren bo template |
| Latest safe point | `runtime/safe_points/phase2_locked_templates_add_vio_revo_del_20260522T021000Z` |
| Latest safe point (csv sync) | `runtime/safe_points/phase2_csv_gate_sync_20260522T023000Z` |
| Latest phase dispatcher update | `phase_excel_dispatcher.py` route workbook chung `P1/P2/P3`; batch runner `run_phase_excel_dispatcher.bat` mac dinh dung workbook chinh trong `data/input/WORKFLOW` |
| Latest P2.1 ADD field-matrix update | da chot field matrix cho `ADD_WR / ADD_VIO / ADD_REVO`; `ADD_SRC` duoc danh dau `optional / portal-dependent`; safe point = `runtime/safe_points/phase2_add_field_matrix_20260520T145316Z` |
| Latest P2.1 ADD_WR lane foundation | da them playbook lane mau `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md` va view hep `v_submit_add_wr_queue`; safe point = `runtime/safe_points/phase2_add_wr_lane_foundation_20260520T172938Z` |
| Latest bilingual terminology update | `SQL_BILINGUAL_LEARNING_GLOSSARY.md` da bo sung nhom term Phase 2 (`alias`, `selector`, `OPTION_VARIANT_FIELD_GATE`, `TEXT_INPUT_REVIEW_GATE`, `preflight`, `trace/checkpoint/fallback`) + link nhanh trong `data/input/README.md` |
| Latest submit review-update run | `runtime/portal_submit_review_update/20260520T015553Z_portal_submit_review_update` |
| Offline SQLite sync runner | `run_sqlite_sync_from_runtime.bat` dung cho `results.jsonl` da scrape san |
| SQLite review | `run_sqlite_review.bat` hoac `python review_sqlite.py --limit 10` |
| Surveillance review | `run_enterprise_operations_review.bat` hoac `python review_enterprise_operations.py --priority critical,high` |
| Surveillance playbook | `PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md` |
| Surveillance config | `config/operations/operations_user_config.json` |
| Decision card | `run_enterprise_decision_card.bat` hoac `python review_enterprise_decision_card.py --ma-so-dn 0301427204` |
| Decision card guide | `PHASE_2_DECISION_CARD_GUIDE.md` |
| Runtime manifest/index | moi `run_dir` phai co `run_manifest.json` va `RUN_INDEX.md` de xem nhanh raw/sync-ready/sync-state |
| Latest verified real run | `runtime/portal_bulk_lookup/20260515T125902Z_portal_bulk_lookup` |
| Supabase | du phong/migration sau nay |
| OneDrive rule | duoc dung, nhung khong sua DB Browser khi Python dang ghi |
| Browser login flow | `auto -> semi -> manual` |
| Auto timeout | `10s` |
| Post-login hold | `20s` |
| Vi tri thao tac | module `Doanh nghiep` |
| Rule gate dang dung | `search_result_gate` |
| Gate chuyen doi du lieu | moi ket qua phai co `storage_profile`, ghi SQLite, va co file `sqlite_ready_profiles.csv` |
| Rule lineage export | `ROOT -> BRANCH -> LEAF` + `root_ref/parent_ref/lineage_level/lineage_path` |
| Rule export folder | `export_files/` la folder canonical/fallback; `run_export_files.bat` co the xuat sang folder user chon khi can |
| Rule export config folder | lane config export rieng nam o `config/export/`; file user sua truc tiep = `config/export/export_user_config.json` |
| Rule export output-dir selector | `run_export_files.bat` cho phep `Enter = thu muc gan nhat`, `Browse folder (Tkinter)`, hoac `paste path`; last-used path duoc nho lai trong `runtime/export_last_output_dir.txt` |
| Rule export naming | `DD.MM.YY.<content-or-phase>.ext` + phan content dung ASCII kebab-case |
| Rule export default | user-facing export mac dinh = `enterprise-only`, bo cac sheet/log ky thuat |
| Rule export grouped standard | workbook user-facing hien tai da chot theo `grouped enterprise format`: khong chen dong trong, tach nhom theo `Ma so doanh nghiep (enterprise registration code)` bang alternating fill + top border dam, giu freeze panes de de filter/sort |
| Rule export mode | `new` = xuat file moi cho 1 run; `append` = rebuild file tich luy tu SQLite latest state de giu format/group on dinh |
| Rule export append grouping | moi row cung `Ma so doanh nghiep` phai nam canh nhau tren tung business sheet; khong append truc tiep vao `.xlsx` neu co nguy co vo group/order |
| Rule export filters | moi sheet user-facing phai co filter tren header cua tat ca cac cot; filter duoc gan sau khi render workbook de giu nguyen grouped format/freeze panes |
| Rule export review summary | `COT THEO DOI (NEED REVIEW)` phai luon tinh theo `current state`, khong dem `append history`; dong `khong co du lieu`/`chua co ...` khong duoc bi dem thanh issue |
| Rule export review summary text | trong moi cell `NEED REVIEW`, bo cum `Can xem lai (Need review)` du thua; uu tien `OK | ...` hoac summary count truc tiep |
| Rule export attention row | neu row tong quan co `Warning / Violation / Revocation` o latest current state thi to mau do nhat ca dong de user nhin thay ngay |
| Rule export business sort | sheet tong quan phai sap xep theo `trang thai khoa -> trang thai hau kiem -> trang thai doanh nghiep -> ten/MSDN`; cac sheet chi tiet phai bam theo cung thu tu doanh nghiep nay |
| Rule export bilingual labels | header va system message user-facing phai uu tien dang `Tieng Viet (English)`; key ky thuat/noi bo van giu on dinh trong code va SQLite; lop normalize header phai giu duoc `đ -> d` de map song ngu on dinh |
| Rule export bilingual tabs | 3 sheet review chinh phai hien song ngu dang ngan: `02_Canh_bao_(Warning)`, `03_Vi_pham_(Violation)`, `04_Thu_hoi_(Revocation)` |
| Rule export overview header | sheet `01_Ho_so_doanh_nghiep` dung `2 dong header`: dong 1 = nhom, dong 2 = filter/sort header; `Theo doi chi tiet (Detailed review)` nhom 3 cot `Warning / Violation / Revocation` |
| Rule export overview status-column order | trong sheet tong quan, `Trạng thái doanh nghiệp` + `Trạng thái hậu kiểm` phai nam sau `Mã số doanh nghiệp`, truoc `Loại hình doanh nghiệp` |
| Rule export overview U-V-W move | cum `Trạng thái khóa` + `Lịch sử trạng thái` + `Lần cập nhật gần nhất` phai nam ngay sau `Trạng thái hậu kiểm`, khong de o cuoi block nua |
| Rule export overview freeze | sheet tong quan co `MENU` o dong 1, nhom header o dong 2, filter header o dong 3; freeze tu cot `A` den `Ten doanh nghiep viet tat (Short name)`, tuong ung `H4` |
| Rule export navigation menu | moi sheet co `1 dong MENU dieu huong co dinh` o tren cung, gom `01 Ho so / 02 CB / 03 VP / 04 TH / 05 CH / 06 LS`; sheet hien tai duoc to mau active, cac muc con lai la hyperlink noi bo |
| Rule export body font | toan bo workbook user-facing da chot dung `uniform_font_family + uniform_font_size` tren tat ca sheet, header, body, menu, va hyperlink |
| Rule export current font baseline | `uniform_font_family = Calibri`, `uniform_font_size = 9` qua lane config `config/export/export_user_config.json` |
| Rule export hyperlink font | hyperlink trong overview detail columns phai giu font size body, khong reset ve 11 |
| Rule export width-height sync | workbook tay cua user chi la reference; export chinh thuc dung `content-aware auto-fit` cho column width va `wrap-aware auto-fit` cho row height de khong clip text |
| Rule export format selector | export suite phai nhan format theo ten hoac extension: `xlsx`/`.xlsx`, `csv`/`.csv`, `docx`/`.docx`, `png`/`.png` |
| Rule export selective only | khong xuat hang loat mac dinh; chi xuat dung format user chon, `all` chi dung khi user yeu cau ro |
| Rule export temp xlsx cleanup | neu user chi xuat `csv` / `docx` / `png`, file `.xlsx` base chi duoc dung tam va khong giu lai trong thu muc xuat |
| Rule export bat menu | `run_export_files.bat` phai liet ke ro cac dinh dang dang ho tro va cho user chon bang so hoac nhap extension truc tiep |
| Rule export bat mode menu | `run_export_files.bat` phai co menu chon `append` hay `new`; `append` la default neu user bam Enter |
| Rule export excel skill map | huong dan workbook skill + vung chinh sua an toan phai duoc giu trong `PHASE_EXPORT_FILE_GUIDE.md` va `export_files/README.md` de user/model khac biet doi header, filter, freeze, review summary, hyperlink, hay mode export o dau |
| Rule phase dispatcher workbook | 1 workbook chung co the tron `P1 scrape + P2 submit queue + P3 export`; route bang `hs_phase_code`; dispatcher luon chay theo thu tu `P1 -> P2 -> P3`; trace artifact nam trong `runtime/phase_dispatcher/...` |
| Rule phase dispatcher safety | neu co row `P1` hoac `P2` thi backup SQLite tu dong truoc khi chay; neu 1 phase fail thi dung lai, khong chay phase sau |
| Rule phase dispatcher preflight | truoc khi goi sub-runner, dispatcher phai preflight `P2` row bang rule `portal_submit_queue` va preflight `P3` row bang rule export; row fail bi dua vao `dispatch_dead_letters.csv`, row pass moi duoc route tiep |
| Latest canonical export workbook | `export_files/17.05.26.phase-3-enterprise-data-grouped.xlsx` |
| Latest verified export bundle | `export_files/17.05.26.phase-3-enterprise-data-grouped.xlsx` |
| Playbook nghiep vu | `BUSINESS_OPERATION_PLAYBOOK.md` |
| Canonical phase-lane-step map | `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md` |
| Rule work ref full | `BHS_<MSDN>__PHASE_<N>__LANE_<NX>__STEP_<NX_YY>` |
| Rule work ref short | `BHS_<MSDN> | P<N> | L<NX> | S<YY>` |
| Rule batch/portfolio ref | `BATCH_<COUNT>_ENTERPRISES__PHASE_<N>__LANE_<NX>__STEP_<NX_YY>` hoac `PORTFOLIO_ENTERPRISES__...` |
| Rule phase-2 action ref | `BHS_<MSDN>__PHASE_2__LANE_<2D|2E|2F>__STEP_<.._03>__ACTION_<000000NN>` |
| Rule phase-2 lane labels | `QUEUE = 2C`, `ADD = 2D`, `DEL = 2E`, `STAT = 2F`, `LIVE = 2G` |
| Rule user-facing submit sequence | xem `v_submit_action_user_labels`; so thu tu reset theo tung `BHS_<MSDN>` |
| Rule mixed BHS packet | 1 `BHS` co the co nhieu row queue hon hop `ADD + DEL + WR/VIO/REVO + PDF`; review tai `v_submit_mixed_bhs_queue` |
| Rule shared PDF packet | muon 1 file dung cho nhieu action thi van lap lai `evidence_files` tren tung row va dung chung `shared_evidence_ref` |
| Latest verified action refs | `add = ...LANE_2D...ACTION_00000022`, `remove = ...LANE_2E...ACTION_00000023`, `status = ...LANE_2F...ACTION_00000024` |
| Latest verified review-update lane | `action 22` va `action 24` da len `approved + queued`; `latest_queue_review_work_ref = ...L2C/S06`, `latest_queue_approval_work_ref = ...L2C/S07` |
| Rule BIA HO SO | input bat ky truong search -> co ket qua -> scrape thanh `BHS_<MSDN>` |
| Rule detail branch | click ten doanh nghiep -> scroll detail tu dau den cuoi -> scrape thanh `portal_detail_full_scrape` branch con cua `bia_ho_so/BHS_<MSDN>/BHS_<YY>` |
| Rule runtime split | co 2 lane doc lap: `portal scrape lane` va `SQLite sync lane` |
| Rule 2-phase model | `Phase 1 = latest read model`, `Phase 2 = submit/approval/write workflow`, `Phase 2 xong -> auto write-back ve Phase 1` |
| Rule phase-2 queue first | moi submit request phai vao SQLite queue truoc qua `portal_submit_queue.py`; live worker sau nay chi doc row `approved` trong `v_submit_action_queue` |
| Rule Python-SQLite-Portal boundary | SQLite khong tu scrape/click/add/del; Python doc input/queue, thao tac portal, verify, roi ghi nguoc ve SQLite; portal la source of truth cho thao tac that |
| Rule phase-2 sub-phases | `Phase 2.1 = THEM (Add/Insert)`, `Phase 2.2 = GO BO - XOA BO (Remove/Delete)` cho `warning/violation/revocation/source-data`; action `remove_*` phai co `target locator` |
| Rule P2.1 ADD field matrix | `ADD_WR` can `tieu_de + 6 count fields`; `ADD_VIO` can `tieu_de + mo_ta + 6 count fields`; `ADD_REVO` can `tieu_de + mo_ta + 6 count fields`; `ADD_SRC` can `payload_note` hoac extra field va hien dang de `optional / portal-dependent` |
| Latest remove subphase packaging | da them `PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md`, `data/input/submit_actions_remove_template.csv`, `run_portal_submit_remove_queue.bat` de dong bo voi lane `ADD` |
| Rule WR-VIO-REVO count gate | action lien quan `WR / VIO / REVO` phai review du 3 nhom so dem `current -> after`; chi nhom muc tieu duoc `+1/-1`, 2 nhom con lai phai giu nguyen; chi khi `draft_status=reviewed`, `count_review_status=verified`, `governance_status=approved/auto_approved` moi duoc live submit |
| Rule submit review views | dung `v_submit_action_queue`, `v_submit_add_queue`, `v_submit_action_logs`, `v_submit_evidence_queue` de review Phase 2 trong DB Browser; lane `THEM / ADD / INSERT` uu tien `v_submit_add_queue` |
| Rule action-specific add views | batch lon cua `P2.1 ADD` uu tien view hep: `v_submit_add_wr_queue`, `v_submit_add_vio_queue`, `v_submit_add_revo_queue` de khong doc nham field/action |
| Rule scale behavior views | de scale quan ly doanh nghiep ma khong roi, uu tien doc `v_enterprise_caseboard`, `v_enterprise_behavior_tags`, `v_enterprise_policy_queue`; day la lop phan loai/policy derive, khong thay the raw/current/history goc |
| Rule multi-lane enterprise | `primary_policy_lane_code` chi la lead lane; 1 `BHS` co the dong thoi co nhieu support lanes tu `behavior_tags` va `workflow` |
| Rule SQL sheet | user noi `sheet` thi hieu la SQLite `table/view`; dung `v_bhs_*` de filter/sort nhu Excel |
| Rule relational query | user noi `select/from/where/group by` thi uu tien `v_current_*` neu muon du lieu moi nhat, va uu tien `company_portal_detail_facts`, `company_portal_table_cells`, `v_bhs_query_*` neu muon xem raw/history day du |
| Rule row/filter search | tim kiem va filter uu tien tren `table row`, `facts`, `table_cells`, va `v_bhs_*`; khong uu tien do text blob neu da co du lieu quan he |
| Rule annotation grain | moi luc dien giai phai ghi ro doi tuong dang noi la `table`, `view`, `field`, `row`, `cell`, `root`, `branch`, hay `leaf` |
| Rule annotation hierarchy | moi luc dien giai phai ghi ro quan he cung cap hay cha-con, vi du `table/view` la container cung cap, `field` thuoc `table/view`, `row` thuoc `table/view`, `cell` thuoc giao diem `row + field`, `branch` thuoc `root`, `leaf` thuoc `branch` |
| Rule delta append history | scrape lai cung du lieu thi khong append them `enterprise_history_logs`; chi append khi co `new_field`, `changed_field`, `new_row`, hoac `status_changed` |
| Rule portable package | chuyen may phai backup truoc, bundle khong mang secret that, co `config template`, co `portable_seed_backup`, va tren may dich chi can chay `PORTABLE_RUN.bat` |
| Rule portal five tables | detail page phai phan loai theo 5 table portal da chot truoc khi ghi facts/cells |
| Rule lean/raw/bilingual | giu raw input va raw portal data; lop canonical phai gon, query-friendly, uu tien ma ky thuat tieng Anh + nhan nghiep vu VI/EN |

Current real-batch checkpoint:

```text
latest run_dir = runtime/portal_bulk_lookup/20260515T125902Z_portal_bulk_lookup
input = data/input/batch_6_real_run.csv
processed = 6
found = 6
not_found = 0
needs_review = 0
retry_rate = 1/6 = 0.1667
avg_code_seconds_to_detail_scroll = 7.07s
collector_portal_avg_latency = 116.15ms
collector_portal_error_rate = 0.0
sqlite_write_mode = deferred_offline_sync

comparison_vs_older_baseline_20260515T092809Z:
- retry_rate: 0.8333 -> 0.1667
- avg_code_seconds_to_detail_scroll: 9.75s -> 7.07s
- collector_portal_avg_latency: 448.07ms -> 116.15ms
- collector_portal_error_rate: 1.0 -> 0.0
```

Current production SQLite checkpoint:

```text
backup_before_sync = completed
backup_dir = backups/sqlite/20260515T130910Z_backup
runtime_source = runtime/portal_bulk_lookup/20260515T125902Z_portal_bulk_lookup/results.jsonl
sync_completed_at = 2026-05-15T13:09:19Z
sqlite_written = 6
sqlite_failed = 0

post_sync_counts:
- companies = 13
- company_portal_profiles = 13
- company_portal_detail_nodes = 934
- company_portal_detail_facts = 2610
- company_portal_table_cells = 1700
- portal_actions = 21
- workflow_checkpoints = 21
- enterprise_history_logs = 126
- v_bhs_roots = 13

note:
- production lane da chay theo huong scrape runtime -> offline SQLite sync
- khong can mo portal lai de ghi SQLite cho batch nay
```

---

## 3. Next Operational Step

Phase scrape thong tin da hoan tat.

Step nghiep vu tiep theo:

```text
Phase 2 - Trinh ho so (submit online)
-> truoc live add/remove, mo surveillance lane de xep uu tien doanh nghiep
-> review caseboard / behavior tags / policy queue
-> queue submit action vao SQLite
-> governance/review tren v_submit_action_queue
-> tach nghiep vu theo 2 sub-phase THEM va GO/XOA
-> chot action submit dau tien de map form portal that
-> live submit worker
-> auto write-back ve SQLite current state + history log
-> export / review lai neu can
```

Case-by-case:

| Case | Dieu kien | Xu ly | Checkpoint |
|---|---|---|---|
| A | co file input submit | queue vao SQLite qua `portal_submit_queue.py` | `submit_action_governance_pending` hoac `submit_action_queued` |
| B | action thuoc sub-phase `THEM` | form tao moi warning/violation/revocation/source-data | `portal_submit_created` |
| C | action thuoc sub-phase `GO/XOA` | xac dinh dung row muc tieu roi moi cho xoa | `portal_submit_target_confirmed` |
| D | action chua duoc duyet | review trong `v_submit_action_queue` roi cap nhat governance | `submit_action_governance_pending` |
| E | submit thanh cong | ghi trace + checkpoint + write-back SQLite | `portal_submit_written_back` |
| F | submit loi | retry theo safe-root/replay, giu evidence, danh `needs_review` | `portal_submit_failed` |
| G | approval / xu ly tiep theo xong | dong bo lai current state + history log | `portal_submit_approval_synced` |

---

## 4. ROOT -> BRANCH -> LEAF Model

```text
ROOT: Phase 3 - Cua so tra cuu portal
|
|-- BRANCH: Login and Portal Access
|   |-- LEAF: ssl_proceed
|   |-- LEAF: portal_login_completed
|   `-- LEAF: visible_browser_session_ready
|
|-- BRANCH: Enterprise Search
|   |-- LEAF: business_module_opened
|   |-- LEAF: search_input_targeted
|   |-- LEAF: search_input_filled
|   |-- LEAF: search_submitted
|   `-- LEAF: search_result_gate
|
|-- BRANCH: Enterprise Detail
|   |-- LEAF: company_detail_opened
|   |-- LEAF: company_detail_scroll_started
|   |-- LEAF: company_detail_scroll_completed
|   `-- LEAF: company_profile_scraped
|
`-- BRANCH: BHS Detail Tree Storage
    |-- LEAF: company_portal_detail_nodes.root
    |-- LEAF: company_portal_detail_nodes.branch_collapsed
    |-- LEAF: company_portal_detail_nodes.leaf_value
    |-- LEAF: company_portal_detail_facts
    |-- LEAF: company_portal_table_cells
    |-- LEAF: v_bhs_roots
    |-- LEAF: v_bhs_detail_fields
    |-- LEAF: v_bhs_detail_table_rows
    |-- LEAF: v_bhs_detail_tree
    |-- LEAF: v_bhs_query_facts
    |-- LEAF: v_bhs_query_table_cells
    |-- LEAF: v_portal_enterprise_information
    |-- LEAF: v_portal_warning_list
    |-- LEAF: v_portal_violation_notice_list
    |-- LEAF: v_portal_revocation_decision_list
    `-- LEAF: v_portal_data_standardization_list
```

---

## 5. Comment Guide Line For Handoff

Mau comment nhanh khi ban giao:

```text
Phase code: phase_3
Step hien tai: search_result_gate
Trang thai: cho xac nhan co ket qua / khong co ket qua
Checkpoint vua qua: search_submitted
Checkpoint tiep theo: company_detail_opened hoac search_result_not_found
Fallback: search_result_needs_review
Evidence: screenshot/html cua ket qua tim kiem
```

Mau response ky thuat cho thao tac click tay:

```text
User command: ...
Action: ...
Element: ...
Node type: ...
Selector: ...
UI function: ...
ROOT: ...
BRANCH: ...
LEAF: ...
Expected checkpoint: ...
Status: ...
Color: ...
```

---

## 6. Source Files To Open First

Neu tiep quan/ban giao, mo theo thu tu:

1. [PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md)
2. [README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/README.md)
3. [HANDOFF.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/HANDOFF.md)
4. [PROJECT_RULE_CHANGELOG.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_RULE_CHANGELOG.md)
5. [BUSINESS_OPERATION_PLAYBOOK.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/BUSINESS_OPERATION_PLAYBOOK.md)
6. [PHASE_3_STEP_BY_STEP_CASEBOOK.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PHASE_3_STEP_BY_STEP_CASEBOOK.md)
7. [PORTAL_UI_AUTOMATION_RULES.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PORTAL_UI_AUTOMATION_RULES.md)
8. [BUSINESS_PHASE_TEMPLATE.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/BUSINESS_PHASE_TEMPLATE.md)

Rule:

```text
Chi doc file can thiet nhat cho task hien tai.
Khong doc lai toan bo bo tai lieu neu handoff/checkpoint chua doi.
Neu can mo rong context, uu tien doc them theo tung lop nho.
```

---

## 7. Run Commands

```cmd
setup.bat
quality.bat
cleanup.bat
open_portal_browser.bat
run_portal_explorer.bat
run_portal_bulk_lookup.bat
```

---

## 8. Handoff Checklist

Truoc khi dung/ban giao:

- [ ] da ghi checkpoint moi nhat
- [ ] da ghi case dang gap (A/B/C)
- [ ] da co fallback neu loi
- [ ] da co evidence path neu can review
- [ ] da cap nhat step tiep theo

Neu tick du 5 dong tren, handoff san sang bat ky luc nao.

---

## 9. Current P2.1 ADD Handoff

Trang thai hien tai:

```text
phase_hien_tai: P2.1 ADD
subphase_hien_tai: subphase 1 - ADD worker guard / selector mapping
lane_mau: ADD_WR
SQLite_role: queue + review + trace + checkpoint
Python_role: worker guard, sau nay la portal click/fill/upload/verify
Portal_role: noi submit that sau khi selector da confirmed
```

File moi can doc khi tiep tuc ADD:

```text
PHASE_2_1_ADD_INSERT_PLAYBOOK.md
PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md
config/portal/README.md
config/portal/submit_add_selectors.json
portal_submit_add_worker.py
```

Lenh an toan de xem queue ADD ready:

```cmd
venv\Scripts\python.exe portal_submit_add_worker.py --mode dry-run --action-code ADD_WR --limit 2 --order newest
```

Checkpoint rule:

```text
Khong live submit neu selector config chua confirmed.
Khong live submit neu queue row chua ready_for_live_submit.
Khong dung browser back/forward lam retry mac dinh tren ASPX portal.
Neu loi, quay lai safe root BHS_<MSDN>, replay forward bang trace.
```

ADD_WR latest mapping:

```text
mapped_form: /EntWarning/Create/{enterprise_id}
form_selector: form#create-form
required_fields(option=13): #REV_REASON_TYPE_ID, #START_DATE, #END_DATE, #ALERT_DATE, #REASON_REMOVAL
required_fields(option=14/24): #REV_REASON_TYPE_ID, #REASON_REMOVAL
option_variant_artifact: runtime/portal_add_wr_mapper/20260520T132220Z_add_wr_0317120666/add_wr_option_variants.json
upload_popup_artifact: runtime/portal_add_wr_mapper/20260520T163231Z_add_wr_0317120666/add_wr_upload_popup_map_summary.json
upload_surface_selectors: #createView, #UploadedFiles, #Submit_btn, #Cancel_btn
upload_rows_mapped: ATTACH_1792, ATTACH_1793, ATTACH_1794, ATTACH_1795, ATTACH_1796, ATTACH_1797, ATTACH_1964
upload_semantics: upload_initial=first upload, add_file=append extra file
upload_row_mapping_input: evidence_files_by_row (ATTACH_1792=>path1|path2 ;; ATTACH_1793=>path3)
upload_trace_steps: evidence_upload_initial_registered | evidence_add_file_registered
upload_preflight_worker:
  - strict default: ADD_WR co file dinh kem phai map evidence_files_by_row
  - strict default: block same file mapped across multiple ATTACH_xxxx rows
  - trace steps: evidence_upload_preflight_* / evidence_upload_row_preflight_* / evidence_upload_file_preflight_*
  - sqlite evidence trace: portal_evidence_uploads.portal_response_json.trace_status=preflight_passed|preflight_failed
  - optional overrides: --allow-flat-evidence-for-add-wr, --allow-cross-row-duplicate-file
result_verify_gate: added (pre-submit/post-submit checklist), status=not_confirmed
live_write_button: #btnSaveRemove
latest_queue_batch_gated: data/input/21.05.26.p2-add_wr-real-text-trace-batch-gated.csv
latest_queue_run: runtime/portal_submit_queue/20260521T030854Z_portal_submit_queue
latest_worker_dry_run_newest: runtime/portal_submit_add_worker/20260521T031419Z_portal_submit_add_worker
latest_worker_gate_result: selector/evidence map passed at required nodes; live still blocked by policy gate (global+lane live=false) and result_verify_gate.not_confirmed
controlled_verify_runner: portal_submit_add_wr_controlled_verify.py + run_portal_submit_add_wr_controlled_verify.bat
latest_controlled_verify_run: runtime/portal_submit_add_wr_controlled_verify/20260521T034724Z_action_56_0314304626
latest_controlled_verify_state: network_timeout (ERR_CONNECTION_TIMED_OUT to 10.1.242.163)
latest_controlled_verify_checkpoint: submit_add_wr_controlled_verify_network_failed (workflow_checkpoints.id=182, portal_action_id=56)
details: PHASE_2_1_ADD_WR_FORM_MAPPING.md
next_step: enable VPN/network route to 10.1.242.163, then rerun controlled verify script to finish post-submit check and confirm result_verify_gate
safe_point_latest: runtime/safe_points/post_controlled_verify_attempt_20260521T105437Z
```

OPTION_VARIANT_FIELD_GATE runtime (queue side):

```text
runner: portal_submit_queue.py
mode: --option-gate-mode off|sanitize|strict (default: sanitize)
selector_rules_source: config/portal/submit_add_selectors.json -> ADD_WR.warning_case_option_variants
input_columns_add_wr:
  warning_case_option_value
  warning_start_date
  warning_end_date
  warning_alert_date
  warning_reason_removal
  ly_do_canh_bao (alias -> warning_reason_removal)
  warning_source_violation
  can_cu_canh_bao (alias -> warning_source_violation)
  warning_decision_violation
  noi_dung_quyet_dinh (alias -> warning_decision_violation)
  warning_received_violation
  noi_nhan (alias -> warning_received_violation)
  text_input_source_type / nguon_nhap_text
  text_input_source_ref / tham_chieu_nguon_text
  text_input_capture_method / cach_nhap_text
  text_input_capture_actor / nguoi_nhap_text
  text_input_trace_ref / ma_trace_nhap_text
  text_input_capture_note / ghi_chu_nhap_text
  evidence_files_by_row (ATTACH_1792=>file1|file2 ;; ATTACH_1794=>file3)
  tai_lieu_theo_co_quan (alias -> evidence_files_by_row)
behavior:
  - option 13: require START_DATE, END_DATE, ALERT_DATE, REASON_REMOVAL
  - option 14/24: require REASON_REMOVAL; date fields are sanitized (or blocked in strict mode)
  - multi-agency upload: row-mapped files validated by known ATTACH codes before queue
trace:
  - payload.option_variant_field_gate
  - payload.text_input_trace (per_wr_action_row)
  - payload.evidence_row_mapping_gate
  - view v_submit_wr_text_trace
  - portal_action_logs.step_name = wr_text_input_trace_registered|wr_text_input_trace_updated
  - workflow_checkpoints.checkpoint_name = wr_text_input_trace_registered|wr_text_input_trace_updated
  - portal_evidence_uploads.portal_response_json.attachment_row_code
  - results.csv columns: option_variant_gate_status, option_variant_value, option_variant_sanitized_fields
```

MANDATORY TEXT REVIEW GATE (new):

```text
goal: neu co text input thi phai user-review-confirm truoc khi queue tiep
input fields:
  text_input_review_confirmed (alias: xac_nhan_review_text)
  text_input_review_note (alias: ghi_chu_review_text)
  text_input_review_ref (alias: ma_review_text)
  text_input_review_actor (alias: nguoi_review_text)
  text_input_review_method (alias: cach_review_text)
accepted confirm token: checked | true | 1 | yes
blocked token: unchecked | false | 0 | no | blank
validation behavior:
  - co text input + chua confirm => validation_failed
  - co text input + confirm => queue tiep
  - ADD_WR option=13: checklist review bat buoc bao gom warning_case_option_value + warning_start_date + warning_end_date + warning_alert_date + warning_reason_removal (va cac text input da nhap)
trace behavior:
  - results.csv: text_review_gate_status, text_review_confirmed, text_review_required_fields
  - portal_action_logs / workflow_checkpoints:
      text_input_review_gate_passed
      text_input_review_gate_skipped
  - review view: v_submit_text_review_gate
latest real test:
  - fail case option13: runtime/portal_submit_queue/20260521T024526Z_portal_submit_queue (unchecked => validation_failed)
  - pass case option13: runtime/portal_submit_queue/20260521T024538Z_portal_submit_queue (checked => queued)
  - pass case option13 (with reviewer meta): runtime/portal_submit_queue/20260521T024809Z_portal_submit_queue
```

CURRENT POSITION MARKER (Danh dau vi tri hien tai):

```text
ban_dang_o_day:
  root: BHS_0313644161
  phase: P2.1 ADD
  lane: ADD_VIO
  step_now: mo form them vi pham + map field Can cu vi pham
  live_write: disabled
  next_expected_step: review/fill field matrix truoc khi xem xet bam Luu thong tin
  portal_field_now:
    - portal_label: Truong hop vi pham
      technical_field: VIO_CASE
      technical_type: variant_gate_select
      selector: #REV_REASON_TYPE_ID
    - portal_label: Can cu vi pham
      technical_field: VIO_BASIS
      technical_type: child_select2
      selector: #SOURCE_REV_ID
    - portal_label: Can cu
      technical_field: VIO_SOURCE_TEXT
      technical_type: textarea
      selector: #SOURCE_REVOCATION
    - portal_label: Noi dung
      technical_field: VIO_DECISION_TEXT
      technical_type: textarea
      selector: #DECISION_VIOLATION
```

PHASE-INTAKE-FLOW-STEP1-TO-STEP5 (new):

```text
phase_hien_tai: intake orchestration (input -> route -> draft)
main_runner: phase_intake_flow.py
batch_runner: run_phase_intake_flow.bat
template_input: data/input/phase_intake_flow_template.csv
template_mixed_decision: data/input/phase_intake_mixed_decision_template.csv
playbook: PHASE_INTAKE_FLOW_PLAYBOOK.md

step model:
  1) intake input (ma_so_dn + optional classify)
  2) auto backup + optional scrape + caseboard route
  3) generate draft rows for P2 queue
  4) user review gate (fields/count/target locator)
  5) write trace/checkpoint/summary/manifest

output artifacts per run:
  - step1_intake_normalized.csv
  - step2_lookup_input.csv
  - step2_caseboard_enriched.csv
  - step2_mixed_pending.csv (if any)
  - step2_mixed_decision_template.csv (if any)
  - step3_draft_prepare_p2.csv
  - step3_dispatcher_input.csv
  - trace.log
  - summary.json

sqlite checkpoints:
  - intake_step2_route_resolved
  - intake_step3_draft_prepared

fallback notes:
  - backup fail => execution_status=failed
  - scrape fail => execution_status=failed
  - mixed unresolved => row deferred to mixed decision template
  - not found in sqlite => step2_company_missing.csv
```

PHASE-STEP3-TO-P2-BRIDGE (new):

```text
goal: noi thang output step3_draft_prepare_p2.csv vao lane P2 queue + review update
main_runner: phase_step3_to_p2_bridge.py
batch_runner: run_phase_step3_to_p2_bridge.bat

bridge behavior:
  - auto tick text_input_review_confirmed=checked de pass text review gate cho draft batch
  - ADD_WR neu thieu option thi auto set default option (mac dinh 14) + auto reason
  - DEL_* neu current count = 0 thi defer (khong queue) de tranh sai nghiep vu

latest real run:
  - bridge run dir:
    runtime/phase_step3_to_p2_bridge/20260522T073101Z_phase_step3_to_p2_bridge
  - source step3:
    runtime/phase_intake_flow/20260522T030441Z_phase_intake_flow/step3_draft_prepare_p2.csv
  - queue summary: processed=3, queued=3, validation_failed=0
  - review summary: processed=3, updated=3, validation_failed=0
  - deferred rows: 1 (DEL_REVO current_revocation_count_is_zero)

key artifacts:
  - queue_input_bridge.csv
  - deferred_rows.csv
  - queue_results_mirror.csv
  - review_update_input.csv
  - summary.json
  - trace.log

new action refs (latest batch):
  - BHS_0317120666__PHASE_2__LANE_2D__STEP_2D_03__ACTION_00000061
  - BHS_0314304626__PHASE_2__LANE_2D__STEP_2D_03__ACTION_00000062
  - BHS_0302441339__PHASE_2__LANE_2D__STEP_2D_03__ACTION_00000063
```

REAL PORTAL FLOW STANDARD (new):

```text
Moi thao tac tren portal that phai duoc luu thanh flow co the sua:
phase -> lane -> step -> action -> element -> selector -> expected_checkpoint -> fallback_strategy -> next_step

Neu selector chua xac nhan:
selector = pending_confirm
status = needs_mapping
```

REAL PORTAL CLICK BLOCK STANDARD (new):

```text
Moi thao tac click tren portal that phai co block rieng:
click_id -> portal_page -> phase -> lane -> step -> action -> element -> selector -> selector_status -> expected_checkpoint -> fallback_strategy -> next_click

Flow tong = chuoi lien ket cua nhieu click block.
Khi 1 nut thay doi, sua 1 click block thay vi sua ca flow.
```

ADD_VIO CURRENT HANDOFF (2026-05-23):

```text
current_phase: P2.1 ADD
current_lane: ADD_VIO / add_violation_notice
latest_msdn: 0313644161
latest_safe_artifact: runtime/portal_add_vio_mapper/20260523T095729Z_add_vio_0313644161

confirmed flow:
  1) open portal and login
  2) open business module
  3) search MSDN 0313644161
  4) click enterprise name -> /Home/DetailEnt/2823598
  5) click "Them thong bao vi pham" -> /EntViolation/Create/2823598
  6) select VIO_CASE (#REV_REASON_TYPE_ID) = 01
  7) open VIO_BASIS (#SOURCE_REV_ID)

confirmed selectors:
  add_violation_button: a.a-btn[href^='/EntViolation/Create/']
  add_vio_form: form#create-form[action^='/EntViolation/Create/']
  VIO_CASE: #REV_REASON_TYPE_ID
  VIO_BASIS: #SOURCE_REV_ID
  VIO_BASIS visible shell: span.select2-selection[aria-labelledby='select2-SOURCE_REV_ID-container']
  VIO_START_DATE: #START_DATE
  VIO_END_DATE: #END_DATE
  VIO_ALERT_DATE: #ALERT_DATE
  VIO_SOURCE_TEXT: #SOURCE_REVOCATION
  VIO_DECISION_TEXT: #DECISION_VIOLATION
  VIO_RECEIVED_TEXT: #RECEIVED_VIOLATION

important rule:
  VIO_BASIS is hidden/empty until VIO_CASE is selected. Always treat this as OPTION_VARIANT_FIELD_GATE.
  Do not click "Luu thong tin", upload, or submit unless user explicitly authorizes live write.
  Portal now supports keep-open mode via PORTAL_KEEP_OPEN=true, so login browser can stay alive for user thao tac thay vi auto-close.
```
