# Project Rule Changelog

File nÃ y lÃ  sá»• ghi rule vÃ  yÃªu cáº§u váº­n hÃ nh cá»§a project.

Má»¥c tiÃªu:

- Má»i yÃªu cáº§u quan trá»ng trong trao Ä‘á»•i pháº£i Ä‘Æ°á»£c chuyá»ƒn thÃ nh rule cÃ³ thá»ƒ Ä‘á»c láº¡i.
- Má»—i rule pháº£i cÃ³ nhÃ³m phÃ¢n loáº¡i, lÃ½ do, tÃ¡c Ä‘á»™ng, file cáº§n sá»­a, checkpoint/log cáº§n cÃ³.
- Model khÃ¡c Ä‘á»c file nÃ y pháº£i hiá»ƒu Ä‘Æ°á»£c project Ä‘ang Æ°u tiÃªn Ä‘iá»u gÃ¬ vÃ  khÃ´ng láº·p láº¡i lá»—i cÅ©.
- KhÃ´ng Ä‘á»ƒ rule chá»‰ náº±m trong chat.

---

## 1. Rule Báº¯t Buá»™c Khi CÃ³ YÃªu Cáº§u Má»›i

Khi user Ä‘Æ°a ra má»™t yÃªu cáº§u, cáº£nh bÃ¡o, thay Ä‘á»•i hÆ°á»›ng thiáº¿t káº¿, hoáº·c rule váº­n hÃ nh má»›i:

```text
1. XÃ¡c Ä‘á»‹nh yÃªu cáº§u thuá»™c loáº¡i nÃ o.
2. Chuyá»ƒn yÃªu cáº§u thÃ nh rule rÃµ rÃ ng.
3. Cáº­p nháº­t tÃ i liá»‡u Ä‘Ãºng nhÃ³m.
4. Náº¿u cÃ³ thay Ä‘á»•i code thÃ¬ cáº­p nháº­t code + cháº¡y quality gate.
5. Náº¿u cÃ³ thay Ä‘á»•i flow thÃ¬ cáº­p nháº­t handoff/checkpoint/fallback.
6. Ghi láº¡i vÃ o PROJECT_RULE_CHANGELOG.md.
7. Cleanup cache trÆ°á»›c khi káº¿t thÃºc.
```

KhÃ´ng Ä‘Æ°á»£c chá»‰ tráº£ lá»i trong chat náº¿u rule Ä‘Ã³ áº£nh hÆ°á»Ÿng tá»›i váº­n hÃ nh lÃ¢u dÃ i.

---

## 2. NhÃ³m PhÃ¢n Loáº¡i Rule

| NhÃ³m | Khi nÃ o dÃ¹ng | File chÃ­nh cáº§n cáº­p nháº­t |
|---|---|---|
| `business_rule` | Quy táº¯c nghiá»‡p vá»¥, vÃ­ dá»¥ `BÃŒA Há»’ SÆ `, phiáº¿u cÃ´ng viá»‡c, submit | `BUSINESS_OPERATION_PLAYBOOK.md`, `PHASE_3_STEP_BY_STEP_CASEBOOK.md` |
| `portal_ui_rule` | Selector, element, input, click, ASPX, UI tree | `PORTAL_UI_AUTOMATION_RULES.md`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` |
| `batch_rule` | Batch 1000, parallel tabs, retry, input file | `BATCH_INPUT_1000_OPERATING_RULES.md`, `data/input/README.md` |
| `data_rule` | SQLite schema, ROOT/BRANCH/LEAF, export/migration | `SQLITE_LOCAL_OPERATING_PLAN.md`, `CANONICAL_INPUT_SCHEMA.md`, `EXPORT_STRATEGY.md` |
| `export_rule` | Export package, Office output, migration package, raw/canonical split | `EXPORT_STRATEGY.md`, `BACKUP_AND_DATA_PORTABILITY_RULES.md` |
| `safety_rule` | Trace log, checkpoint, fallback, backup, no wrong-click | `HANDOFF.md`, `PORTAL_UI_AUTOMATION_RULES.md`, `BACKUP_AND_DATA_PORTABILITY_RULES.md` |
| `collector_rule` | BOT COLLECTOR telemetry, latency, retry decision, click error | `collector_bot.py`, `monitor_dashboard.py`, `BATCH_INPUT_1000_OPERATING_RULES.md` |
| `config_rule` | `.env`, browser, login, password, SSL | `config/CONFIG_GUIDE.md`, `README.md` |
| `handoff_rule` | CÃ¡ch bÃ n giao cho model khÃ¡c | `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| `quality_rule` | venv, ruff, black, cleanup, no destructive edits | `README.md`, `quality.bat`, `cleanup.bat` |

---

## 3. Comment Guide Template Cho Má»—i Rule

```text
Rule ID:
Date:
Category:
User request:
Canonical rule:
Why it matters:
Applies to:
Files updated:
Trace/checkpoint required:
Fallback:
Model handoff note:
Status:
```

---

## 4. Current Active Rules Summary

## 4A10. User-Facing Start Project Launcher - 2026-05-31

```text
Category: handoff_rule + ux_rule + safety_rule
User request:
- Create one .bat file to run the project.
- Explain every phase before user chooses it.
- Audit and simplify the old start project launcher because it was hard to understand.

Canonical rule:
- `START_PROJECT.bat` is the main user-facing launcher at project root.
- Pressing Enter in `START_PROJECT.bat` opens the default Worker P1 lookup/scrape flow.
- Default Worker input supports file, clipboard, and direct paste, then normalizes
  MSDN into `data/INPUT_USER/WORKER_INPUTS/*.csv`.
- Menu must group actions by operating workflow:
  guidance/health check, input/master workbook, P1 scrape, P2 submit, P3 export,
  SQLite review/backup, and debug/dev tools.
- The launcher must explain that 00_MASTER is the control plane and SQLite/export
  is the status source.
- Live submit actions must stay behind explicit warning/gate prompts and must not
  be part of a default one-click run.
- Individual launchers in `launchers/` remain technical helpers; user should start
  from `START_PROJECT.bat` when unsure.
- 2026-05-31 cleanup update: duplicate `run/` wrappers and old root BAT helpers
  were archived to `docs/ARCHIVE_CLEANUP_20260531/`; active technical launchers
  now live in `launchers/`.
- 2026-05-31 output config update: `config/output/output_user_config.json` now
  owns `runtime_root`, `worker_input_dir`, `debug_profile_dir`, and
  `export_menu_path`. `START_PROJECT.bat` and core workers should read these
  paths instead of hard-coding output folders.
- 2026-05-31 phase runner update: each main `data/INPUT_USER` phase folder may
  contain a thin `RUN_*.bat` shortcut for users who want to run that phase without
  opening the master workbook. Shortcut files must call central launchers/scripts
  instead of duplicating core logic.
- 2026-05-31 worker input update: default Worker input method is clipboard.
  User can copy large MSDN batches from Excel as rows/columns or punctuation-separated
  text; parser extracts valid MSDN tokens and writes normalized CSV for the worker.

Applies to:
- START_PROJECT.bat
- README.md
- PROJECT_SINGLE_SOURCE_OF_TRUTH.md
- config/output/output_user_config.json
- config/output_settings.py

Status:
- active
```

## 4A11. Export Canonical XLSX Fallback Without Node Artifact Runtime - 2026-05-31

```text
Category: export_rule + safety_rule
User request:
- Fix export failures so user can always generate workbook/report files.

Canonical rule:
- `export_office_bundle.py` must try canonical Node xlsx builder first.
- `export_enterprise_only_workbook.mjs` must auto-resolve `@oai/artifact-tool`
  from local package first, then bundled runtime path if local package is missing.
- If Node builder fails (for example missing `@oai/artifact-tool`), system must
  auto-fallback to Python builder `export_enterprise_only_workbook_fallback.py`
  in the same run, without requiring manual intervention.
- Fallback builder must keep same output naming convention, same source payload
  (`export_enterprise_only_data.py`), include `00_Tim_kiem`, and run
  `apply_excel_filters.py` post-process so navigation/filter/freeze behavior
  remains consistent for user.
- Export menu should continue to produce `.xlsx/.csv/.docx/.png` from the same
  command path, even when Node runtime is unavailable.

Applies to:
- export_office_bundle.py
- export_enterprise_only_workbook_fallback.py

Status:
- active
```

## 4A12. Portable Bundle Must Ship Current Root Entry Points - 2026-05-31

```text
Category: handoff_rule + portability_rule + safety_rule
User request:
- Nho tao mot ban portable run de mang sang may khac chay.

Canonical rule:
- May dich phai co 1 root entrypoint duy nhat la `PORTABLE_RUN.bat`.
- `PORTABLE_RUN.bat` la file user double-click tren may dich; neu chua co venv thi
  file nay goi `launchers/setup.bat` truoc, sau do mo `START_PROJECT.bat`.
- Source machine phai co `BUILD_PORTABLE_BUNDLE.bat` de build zip portable nhanh.
- `build_portable_bundle.py` phai dong goi theo cau truc current project:
  `START_PROJECT.bat`, `launchers/`, config folders hien tai, `data/INPUT_USER`,
  export menu, va seed backup/export. Khong tiep tuc dua vao root/run BAT legacy cu.
- Portable bundle khong duoc kem secret env that; chi template env va config an toan.
- Bundle phai bo qua file tam nhu `~$*.xlsx` va `.pyc`.
- `launchers/setup_portable.bat`, `PORTABLE_SETUP.bat`, `launchers/run_project_user.bat`,
  va `launchers/run.bat` la launcher cu trung vai tro, phai duoc loai bo de giam roi.

Applies to:
- PORTABLE_RUN.bat
- launchers/setup.bat
- BUILD_PORTABLE_BUNDLE.bat
- build_portable_bundle.py

Status:
- active
```

## 4A13. Root Surface Cleanup And Legacy Archive - 2026-06-01

```text
Category: handoff_rule + maintenance_rule + cleanup_rule
User request:
- Don tiep lop docs legacy va script generator/history de repo gon hon.

Canonical rule:
- `docs/REFERENCE_LEGACY_MD` khong con o top-level `docs/`; phai duoc dua vao
  `docs/ARCHIVE_CLEANUP_20260601/REFERENCE_LEGACY_MD`.
- Script workbook generator/migration/standardize/repair/history khong thuoc lane
  chay that phai dua vao `docs/ARCHIVE_CLEANUP_20260601/root_noncore_scripts`.
- Root project chi giu file core runtime, worker, export, launcher, va architecture
  dang dung.
- Khong giu launcher trung vai tro. Sau cleanup portable/current entrypoints la:
  `START_PROJECT.bat`, `PORTABLE_RUN.bat`, `BUILD_PORTABLE_BUNDLE.bat`, va
  `launchers/setup.bat`.

Applies to:
- docs/ARCHIVE_CLEANUP_20260601
- README.md
- PROJECT_SINGLE_SOURCE_OF_TRUTH.md
- PROJECT_RULE_CHANGELOG.md

Status:
- active
```

## 4A14. Monitor Launcher Must Not Depend On Legacy Demo Files - 2026-06-01

```text
Category: collector_rule + handoff_rule + cleanup_rule
User request:
- Sau cleanup docs/script, repo van phai sach ma khong gay launcher active.

Canonical rule:
- `launchers/run_monitor.bat` khong duoc hard-code file demo/legacy nhu
  `FLOW_EXAMPLE.md`.
- `monitor_dashboard.py` chi nhan `--file` theo co che optional; neu user can theo doi
  workflow thi tu chon file that trong UI hoac truyen `--file` luc run.
- Portable bundle khong duoc phu thuoc vao archive docs de monitor lane van mo duoc.

Applies to:
- launchers/run_monitor.bat
- monitor_dashboard.py
- build_portable_bundle.py

Status:
- active
```

## 4A15. Active Markdown In INPUT_USER Must Stay Consolidated - 2026-06-01

```text
Category: handoff_rule + cleanup_rule + ux_rule
User request:
- Ra tiep cac file Markdown active va gop cac tai lieu trung noi dung de repo gon hon.

Canonical rule:
- Trong `data/INPUT_USER`, chi giu:
  - `README.md` = landing page ngan cho user
  - `RUN_PROJECT_AND_INPUT_GUIDE.md` = huong dan chi tiet van hanh
  - `ID_CODEBOOK_GUIDE.md` = chu giai ma
- Khong tao them mot file README rieng neu noi dung chi lap lai phase runner map hoac
  huong dan run co san trong 2 file tren.
- Tai lieu active khong duoc tro vao helper script/workbook formatter/date-applier da
  archive; neu helper khong con nam trong lane chay that thi doc phai noi ro da archive.

Applies to:
- data/INPUT_USER/README.md
- data/INPUT_USER/RUN_PROJECT_AND_INPUT_GUIDE.md
- PROJECT_RULE_CHANGELOG.md

Status:
- active
```

## 4A16. Optional Headroom Lane For Context And Agent Wrap - 2026-06-05

```text
Category: handoff_rule + cleanup_rule + tooling_rule
User request:
- Tich hop repo chopratejas/headroom vao project.

Canonical rule:
- Headroom duoc tich hop theo lane optional cho context/handoff, khong chen vao
  worker portal, SQLite runtime, hay export production flow.
- File core cua lane nay:
  - `headroom_context_bridge.py`
  - `launchers/run_headroom_context_bridge.bat`
  - `config/headroom/headroom_user_config.json`
  - `requirements-headroom.txt`
- Chuc nang chinh:
  - tao `runtime/headroom/project_context_pack.md` tu tai lieu active
  - kiem tra Headroom CLI co san hay khong
  - wrap `codex` / `claude` neu may da cai `headroom-ai`
- `setup.bat` chi cai Headroom khi user dong y; khong bien no thanh dependency bat buoc.
- Context pack mac dinh phai compact: uu tien file active co gia tri cao, giam
  `max_files`, giam `max_chars_per_file`, va co phan tom tat nhanh o dau pack de
  agent khong nuot nhieu token vao tai lieu lon/nhieu.
- Phai co 2 profile ro rang:
  - `core` = mac dinh, chi doc repo core compact context
  - `full` = doc sau hon khi user yeu cau ro

Applies to:
- headroom_context_bridge.py
- launchers/run_headroom_context_bridge.bat
- config/headroom
- START_PROJECT.bat
- launchers/setup.bat

Status:
- active
```

## 4A8. SQLite Export Is Operational Status Source - 2026-05-31

```text
Category: data_rule + export_rule + batch_rule
User request:
- Scale up safely when OneDrive sync can lag and 00_MASTER workbook grows large.

Canonical rule:
- 00_MASTER is only the control workbook for current batch commands, review gates,
  text input, upload mapping, and phase dispatch.
- SQLite is the system of record for real operational status: scrape, queue, review,
  submit, verify, failed, retry, deferred, checkpoint, trace, action id, and result.
- Users should read submitted/not-submitted/error/retry/deferred/needs-review status
  from SQLite export/report files, not from 00_MASTER as a long-term status database.
- When scale grows, keep 00_MASTER light and archive/rotate working batches.
- If OneDrive sync is slow or conflict-prone, active SQLite/runtime should be local;
  OneDrive receives backups and generated exports/reports.

Why it matters:
- Prevents Excel filter/range/sync/lock issues from becoming data integrity issues.
- Keeps the workflow resumable from SQLite even when Excel is stale or opened wrong.

Applies to:
- PROJECT_SINGLE_SOURCE_OF_TRUTH.md
- PHASE1_TO_PHASE2_OPERATION_GUIDE.md
- data/INPUT_USER/README.md
- data/input/README.md

Trace/checkpoint required:
- Every phase writes status/checkpoint/log to SQLite or runtime manifest.

Fallback:
- Regenerate export/report from SQLite if user-facing Excel report is stale or wrong.

Status:
- active
```

## 4A9. Bounded Excel Export + Search Index - 2026-05-31

```text
Category: export_rule + data_rule + ux_rule
User request:
- Excel export should stay useful for status lookup as SQLite grows.
- Avoid redundant data that makes the workbook heavy and hard to search.
- Add fast search across all exported sheets for one enterprise.

Canonical rule:
- SQLite remains the full system of record and audit store.
- User-facing Excel export is a curated snapshot/latest-state workbook by default,
  not an infinite raw-history workbook.
- Full audit/history export is optional and explicit; it should not be the default
  status workbook for daily review.
- `.xlsx` export should include `00_Tim_kiem` when enabled. This sheet indexes
  all exported sheets with one row per exported data row, not one row per cell.
- Search index columns include enterprise code, enterprise name, status, source
  sheet, source row, open-source-row link, and bounded search text.
- Search text length is controlled by `config/export/export_user_config.json`
  via `excel.search_index_max_text_chars`.

Applies to:
- export_enterprise_only_workbook.mjs
- apply_excel_filters.py
- config/export/export_user_config.json
- export_files/README.md

Trace/checkpoint required:
- Export result should include the actual sheet list so `00_Tim_kiem` presence is visible.
- If search index is disabled by config, export should still complete and report generated sheets.

Status:
- active
```

## 4A7. ADD_VIO Mapper Network Gate - 2026-05-23

```text
Category: safety_rule + portal_ui_rule + collector_rule
User request:
- Continue ADD_VIO portal mapping after timeout/hanging portal run.

Canonical rule:
- ADD_VIO mapper must use a short guarded navigation path.
- If portal network/VPN check fails, stop at checkpoint and do not open extra browser sessions.
- Mapping script may click only:
  - BHS search/open result
  - ADD_VIO action button
  - SOURCE_REV_ID / Can cu vi pham field
- Mapping script must not click save/submit/upload.
- Collector log and runtime artifact are mandatory for retry/fallback review.

Files updated:
- portal_open_add_vio_mapper.py
- PROJECT_RULE_CHANGELOG.md

Why it matters:
- Portal network can suspend or become unreachable, causing long hangs.
- Wrong retry timing can create duplicated browser sessions and confuse live mapping.
- ADD_VIO is a live-risk lane, so field mapping must stop cleanly when network is unstable.
```

## 4A6. Preserve Agreed Excel Format - 2026-05-22

```text
Category: export_rule + data_rule + handoff_rule
User request:
- "luu y ve format excel giong format excel nhu minh va ban da trao doi"

Canonical rule:
- Moi thay doi lien quan workbook/template/export Excel phai giu dung format da duoc user va project chot truoc do.
- Khong duoc vo tinh reset hoac lam mat:
  - bo cuc cot/dong
  - freeze pane
  - font family / font size
  - autofit / row height / wrap text
  - filter
  - hyperlink / menu dieu huong
  - grouped styling / highlighted review styling
- Khi them cot moi, phai chen theo format hien co va co comment guide ro rang.

Files updated:
- data/input/README.md
- PROJECT_RULE_CHANGELOG.md

Why it matters:
- User dang van hanh workbook nhu mot giao dien lam viec that, khong chi la file ky thuat.
- Neu mat format se gay roi mat theo doi va tang nguy co thao tac sai.
```

## 4A5. ADD_VIO Date Planner Workbook Rule - 2026-05-22

```text
Category: business_rule + data_rule + safety_rule
User request:
- them cot tinh toan ngay/thang cho ADD_VIO de user co the nhap ngay hoac nhap so ngay va doi chieu nhanh truoc khi submit

Canonical rule:
- Workbook Excel cho `ADD_VIO` phai co bo cot planner ngay:
  - violation_start_date_input
  - violation_end_date_input
  - violation_alert_date_input
  - violation_term_days_input
  - violation_alert_offset_days_input
  - violation_start_date
  - violation_end_date
  - violation_alert_date
  - violation_term_days_calc
  - violation_alert_offset_days_calc
- Direct date input duoc uu tien hon day-offset input.
- 3 cot ngay portal/effective van la cot chinh thuc/mac dinh.
- Planner chi la lop ho tro khi user chu dong muon thay doi ngay.
- Worker/queue phai uu tien doc 3 cot effective:
  - violation_start_date
  - violation_end_date
  - violation_alert_date
- 2 cot calc chi de review/checkpoint, khong phai cot nhap chinh.
- Khong dung macro/VBA; uu tien cong thuc workbook + data validation + comment guide.

Files updated:
- build_submit_queue_excel_template.mjs
- build_phase_dispatcher_excel_template.mjs
- apply_vio_date_planner_to_workbook.py
- portal_submit_queue.py
- data/input/submit_actions_add_vio_template.csv
- data/input/README.md
- PHASE_2_1_ADD_INSERT_PLAYBOOK.md
- PROJECT_RULE_CHANGELOG.md

Why it matters:
- Giam nham lan khi user can canh ngay theo thoi han va ngay canh bao.
- Giu duoc trace/checkpoint truoc live submit.
- Khong dua logic nguy hiem vao portal that; xu ly review truoc o workbook.
```

## 4A4. Portal Codebook Memory/Info Layer - 2026-05-22

```text
Category: portal_ui_rule + handoff_rule + business_rule
User request:
- "ban co the co chu thich hay info lien quan den cac codebook tao ra, vi nguoi dung co the khong nho het cac cau chu tren portal that"

Canonical rule:
- Moi codebook portal phai co lop chu giai/ghi nho de user khong can nho nguyen van text portal.
- It nhat voi moi ma quan trong (action/variant/field/button) phai uu tien co:
  - label_vi
  - label_en
  - portal_text_exact
  - user_hint_vi
  - when_to_use
  - memory_tag
  - info_note_vi
- Codebook phai co them `glossary` cho cac cap ma:
  - ACTION_CODE
  - VARIANT_CODE
  - FIELD_CODE
  - BUTTON_CODE
  - VARIANT_GATE
- Python helper duoc phep co ham tra cuu nhanh de model/user UI khac doc ma va hien giai nghia.

Files updated:
- config/portal/portal_form_codebook.json
- config/portal/portal_form_codebook.template.json
- portal_form_codebook.py
- PORTAL_FORM_CODEBOOK.md
- config/portal/README.md
- PROJECT_RULE_CHANGELOG.md

Why it matters:
- User van hanh that khong the nho het cau chu portal.
- Giam nham khi portal co nhieu field/option dai, giong nhau.
- Tang kha nang handoff cho model khac va UI khac sau nay.
```

## 4A0. Recent VPN Gate Update - 2026-05-21

```text
Category: safety_rule + portal_ui_rule + handoff_rule
Change:
- Da bo sung VPN reminder gate truoc live submit that cho P2.1 ADD_WR:
  - run_portal_submit_add_wr_controlled_verify.bat:
    - nhac bat VPN
    - bat buoc nhap EXACT VPN_ON truoc khi goi python live submit
  - portal_submit_add_wr_controlled_verify.py:
    - them VPN_GATE interactive (nhap EXACT VPN_OK) khi chay truc tiep
    - ho tro --vpn-confirmed de xac nhan truoc cho non-interactive flow
    - luu thong tin vpn_gate vao preflight artifact
    - them checkpoint fail: submit_add_wr_controlled_verify_vpn_gate_not_confirmed

Rule:
- Truoc moi submit that (live submit), phai co thong bao nhac bat VPN va co xac nhan ro rang.
- Neu VPN gate khong duoc xac nhan thi dung run va ghi trace/checkpoint fallback.

Why it matters:
- Portal noi bo ASPX phu thuoc network/VPN, neu khong bat VPN de gay fail hoac submit sai ngu canh.
- Rule nay giam sai sot van hanh khi chay batch that.
```

## 4A1. Recent ADD_WR Locked Template Update - 2026-05-21

```text
Category: business_rule + data_rule + handoff_rule
Change:
- Da bo sung che do template lock theo option cho ADD_WR de user chi thay dung field duoc phep:
  - 06_ADD_WR_OPT13
  - 07_ADD_WR_OPT14
  - 08_ADD_WR_OPT24
- Header tren sheet locked duoc gan nhan portal theo dang:
  - field_key__portal_hint
- Runner queue da duoc cap nhat normalize header:
  - tu dong lay field_key truoc "__"
  - giu nguyen kha nang import khi user dung header co chu thich portal
- Da bo sung template CSV locked:
  - submit_actions_add_wr_option_13_template.csv
  - submit_actions_add_wr_option_14_template.csv
  - submit_actions_add_wr_option_24_template.csv
- Da cap nhat run_portal_submit_add_queue.bat:
  - them prompt --sheet-name de chay truc tiep sheet locked

Rule:
- User uu tien dung sheet/template locked theo option de tranh nham field.
- Neu can chay workbook locked, truyen dung sheet-name tuong ung.
- Header co chu thich portal duoc phep, runner phai auto normalize ve key ky thuat.

Why it matters:
- Giam nham lan khi doi option 13/14/24 co field hien thi khac nhau.
- User khong ranh ky thuat van biet ro field nao map vao khung nao tren portal.
```

## 4A2. Locked Template Expansion for ADD_VIO/ADD_REVO/DEL_* - 2026-05-22

```text
Category: business_rule + data_rule + handoff_rule + safety_rule
User request:
- "tuong tu voi cac add vi pham, thu hoi va del canh bao, vi pham, thu hoi. Day la rule project."

Canonical rule:
- Mo rong cung mot chuan locked template (field_key__portal_hint + trace/review/count gate) cho:
  - ADD_VIO
  - ADD_REVO
  - DEL_WR
  - DEL_VIO
  - DEL_REVO
- Workbook locked sheets moi:
  - 10_ADD_VIO
  - 11_ADD_REVO
  - 12_DEL_WR
  - 13_DEL_VIO
  - 14_DEL_REVO
- Remove runner phai ho tro --sheet-name de chay truc tiep sheet locked.
- Template CSV locked moi:
  - data/input/submit_actions_add_vio_template.csv
  - data/input/submit_actions_add_revo_template.csv
  - data/input/submit_actions_del_wr_template.csv
  - data/input/submit_actions_del_vio_template.csv
  - data/input/submit_actions_del_revo_template.csv

Files updated:
- build_submit_queue_excel_template.mjs
- run_portal_submit_add_queue.bat
- run_portal_submit_remove_queue.bat
- data/input/submit_actions_remove_template.csv
- data/input/submit_actions_add_vio_template.csv
- data/input/submit_actions_add_revo_template.csv
- data/input/submit_actions_del_wr_template.csv
- data/input/submit_actions_del_vio_template.csv
- data/input/submit_actions_del_revo_template.csv
- data/input/README.md
- PHASE_2_1_ADD_INSERT_PLAYBOOK.md
- PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md
- HANDOFF.md
- PROJECT_RULE_CHANGELOG.md

Trace/checkpoint required:
- Khi queue ADD_VIO/ADD_REVO/DEL_* phai co:
  - text_input_review_confirmed (neu co text input)
  - count review fields cho WR/VIO/REVO
  - target locator (it nhat 1 field) cho DEL_*

Why it matters:
- Giam nham field giua cac lane add/remove khi user thao tac batch lon.
- Chot mot pattern nhat quan cho model khac tiep quan: locked sheet -> queue -> review -> submit.
```

## 4A3. CSV Template Sync with TEXT_INPUT_REVIEW_GATE - 2026-05-22

```text
Category: data_rule + safety_rule + quality_rule
User request context:
- tiep tuc phase sau khi mo rong locked template, uu tien template mau phai chay on dinh, khong validation_failed do thieu cot review.

Canonical rule:
- Tat ca template CSV dang huong dan user phai dong bo voi gate:
  - text_input_review_confirmed
  - text_input_review_note
  - text_input_review_ref
  - text_input_review_actor
  - text_input_review_method
- Mau ADD_WR trong template tong khong duoc de thieu option gate; neu template gon khong co warning option fields thi khong dung add_alert cho row mau.
- Duong dan evidence mac dinh trong template mau uu tien file co san trong repo:
  - evidence/sample_notice.pdf

Files updated:
- data/input/submit_actions_template.csv
- data/input/submit_actions_add_template.csv
- data/input/submit_actions_user_friendly_template.csv
- data/input/submit_actions_mixed_bhs_pdf_template.csv
- data/input/submit_actions_mixed_bhs_pdf_user_friendly_template.csv
- data/input/submit_actions_hs_label_test_3_codes_20260520.csv
- data/input/submit_actions_add_vio_template.csv
- data/input/submit_actions_add_revo_template.csv
- data/input/README.md
- HANDOFF.md
- PROJECT_RULE_CHANGELOG.md

Validation note:
- Da chay check validator cap ham (khong ghi DB) cho toan bo template tren va pass.

Why it matters:
- User copy template mau se vao queue duoc ngay, tranh fail do gate moi.
- Giam tai support khi van hanh batch lon.
```

## 4A. Recent Runtime Update - 2026-05-20

```text
Category: quality_rule + data_rule + handoff_rule
Change:
- Da tao file test thuc te: data/input/submit_actions_mixed_bhs_pdf_test_20260520.csv
- Da queue thanh cong 6 draft actions cho 2 BHS:
  - 0317120666
  - 0314304626
- Da xac nhan ROOT -> BRANCH -> LEAF cho packet:
  - ROOT = BHS_<MSDN>
  - BRANCH = case_packet_ref
  - LEAF = portal action + PDF evidence
- Da fix bug count-review: gia tri 0 khong duoc bi xem la blank
  trong sqlite_store.py -> _parse_non_negative_count()

Checkpoint:
- safe point: runtime/safe_points/phase2_mixed_bhs_pdf_test_20260520T104050
- queue run: runtime/portal_submit_queue/20260520T034757Z_portal_submit_queue

Why it matters:
- Neu khong fix bug nay, moi action WR/VIO/REVO co count = 0 se validation fail
- Packet draft hon hop se khong vao duoc lane review/approval
```

## 4B. Recent UX Update - 2026-05-20

```text
Category: business_rule + data_rule + handoff_rule
Change:
- User khong can nho action_type ky thuat nua khi queue Phase 2
- Ho tro 3 cach chon action:
  1. action_type
  2. user_phase_code + user_business_code
  3. user_action_code
- Da mo rong them mode label ho so:
  - hs_phase_code + hs_lane_code + hs_business_code
  - hs_action_code
- Da them template user-facing:
  - data/input/submit_actions_user_friendly_template.csv
  - data/input/submit_actions_mixed_bhs_pdf_user_friendly_template.csv
  - data/input/WORKFLOW/20_REFERENCE_P2_SUBMIT_QUEUE__ADD_DEL_WR_VIO_REVO__LEGACY.xlsx

Excel rule:
- User co the nhap truc tiep vao workbook Excel, khong can doi sang CSV
- Sheet runner doc mac dinh hien tai la `01_QUEUE` trong workbook chinh
- Template workbook co guide + codebook + examples + source paste

Rule:
- User-facing selector la lop uu tien cho user/business operator
- action_type la lop ky thuat de backward-compatible
- Neu user-facing selector va action_type mau thuan nhau -> fail validation de tranh thao tac sai
```

## 4C. Recent Dispatcher Update - 2026-05-20

```text
Category: business_rule + data_rule + handoff_rule + quality_rule
Change:
- Da tao phase dispatcher workbook runner:
  - phase_excel_dispatcher.py
  - run_phase_excel_dispatcher.bat
  - build_phase_dispatcher_excel_template.mjs
  - data/input/WORKFLOW/10_REFERENCE_PHASE_DISPATCHER__P1_P2_P3__LEGACY.xlsx
- 1 workbook nay co the tron 3 phase:
  - P1 = scrape
  - P2 = submit queue
  - P3 = export
- Dispatcher khong sua runner cu.
- Dispatcher tach row theo hs_phase_code, sinh routed input rieng, roi goi lai:
  - portal_bulk_lookup_worker.py
  - portal_submit_queue.py
  - export_office_bundle.py

Rule:
- Thu tu chay co dinh = P1 -> P2 -> P3
- Neu co P1/P2 thi backup SQLite truoc khi chay
- Neu mot phase fail thi dung lai, khong chay phase sau
- Moi run phai co:
  - dispatch_routes.jsonl
  - phase_commands.jsonl
  - summary.json
  - run_manifest.json
  - RUN_INDEX.md

Why it matters:
- User/operator khong can tach thu cong nhieu file input nua
- Model khac handoff se biet ngay row nao dang thuoc phase nao
- Van giu duoc trace + checkpoint + fallback + backup nhu rule goc
```

## 4D. Recent Dispatcher Preflight Update - 2026-05-20

```text
Category: safety_rule + business_rule + data_rule
Change:
- phase_excel_dispatcher.py gio da co preflight validation truoc khi goi sub-runner
- P2 row duoc kiem:
  - action selector
  - required fields
  - target locator cho DEL
  - count review gate cho WR/VIO/REVO
- P3 row duoc kiem:
  - export_formats
  - export_mode
- Da them artifact:
  - dispatch_preflight.jsonl

Rule:
- Row preflight fail thi khong duoc dua vao routed input cua phase
- Row preflight fail phai vao dispatch_dead_letters.csv de review
- Chi row preflight pass moi duoc qua sub-runner

Why it matters:
- Chan loi som ngay tu dispatcher
- Giam truong hop backup/chay phase sau roi moi phat hien input sai
- Tao nen tang an toan hon truoc khi sau nay build giao dien van hanh
```

## 4E. Recent Phase 2 Business Split Update - 2026-05-20

```text
Category: business_rule + handoff_rule
Change:
- Da tach ro 2 subphase nghiep vu chinh cua Phase 2:
  - P2.1 ADD
  - P2.2 DEL
- Da them lane tai lieu/input/runner rieng cho DEL:
  - PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md
  - data/input/submit_actions_remove_template.csv
  - run_portal_submit_remove_queue.bat

Rule:
- Khi user hoi "dang o subphase nao", neu dang lam lop queue/preflight chung thi tra loi:
  - dang o layer foundation chung truoc khi vao ADD hay DEL
- STAT la lane ky thuat bo sung, khong tinh la 1 trong 2 subphase nghiep vu chinh user dang doi chieu

Why it matters:
- Pha nghiep vu ro hon cho user khong ranh ky thuat
- Sau nay build workbook/GUI co the bam thang vao 2 nhanh chinh ADD va DEL
- Handoff cho model khac de biet lane DEL co tai lieu va template rieng
```

## 4F. Recent P2.1 ADD Field Matrix Update - 2026-05-20

```text
Category: business_rule + batch_rule + handoff_rule
Change:
- Da chot field matrix cho subphase `P2.1 ADD`
- 3 action core dang uu tien:
  - `ADD_WR`
  - `ADD_VIO`
  - `ADD_REVO`
- `ADD_SRC` duoc giu lai nhung danh dau:
  - optional
  - portal-dependent
  - khong duoc nham voi buoc tra cuu `MSDN`
- Da cap nhat tai lieu va template:
  - PHASE_2_1_ADD_INSERT_PLAYBOOK.md
  - PORTAL_SUBMIT_ACTION_CATALOG.md
  - data/input/README.md
  - data/input/submit_actions_add_template.csv
  - build_submit_queue_excel_template.mjs
  - build_phase_dispatcher_excel_template.mjs

Rule:
- `ADD_WR` can `tieu_de + 6 field count review`
- `ADD_VIO` can `tieu_de + mo_ta + 6 field count review`
- `ADD_REVO` can `tieu_de + mo_ta + 6 field count review`
- `ADD_SRC` can `payload_note` hoac extra field, chi dung khi portal co form source rieng
- Uu tien user-facing selector:
  - hs_phase_code + hs_lane_code + hs_business_code
  - hoac hs_action_code
- `action_type` la fallback ky thuat

Checkpoint:
- safe point: runtime/safe_points/phase2_add_field_matrix_20260520T145316Z

Why it matters:
- User dang lam viec theo nhan nghiep vu `ADD/DEL/WR/VIO/REVO`, khong theo ten ham ky thuat
- Neu khong chot matrix som thi workbook input va lane review se de bi dien sai field
- `ADD_SRC` truoc do de gay nham voi lookup/search, gio da duoc tach nghia ro rang
```

## 4G. Recent P2.1 ADD_WR Lane Foundation - 2026-05-20

```text
Category: business_rule + data_rule + safety_rule + handoff_rule
Change:
- Da chot thiet ke hybrid cho Phase 2:
  - queue/table loi dung chung
  - lane nghiep vu rieng
  - validator theo action
  - review view rieng
  - portal selector rieng
  - trace/checkpoint/fallback chung
- Da tao lane mau `ADD_WR`:
  - PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md
- Da them view hep cho batch lon:
  - v_submit_add_wr_queue
  - v_submit_add_vio_queue
  - v_submit_add_revo_queue

Rule:
- Khi batch lon, khong bat user doc chung `v_submit_add_queue` neu dang review 1 action cu the
- `ADD_WR` dung `v_submit_add_wr_queue`
- `ADD_VIO` dung `v_submit_add_vio_queue`
- `ADD_REVO` dung `v_submit_add_revo_queue`
- Tat ca van lay tu queue loi chung `portal_actions`

Checkpoint:
- safe point: runtime/safe_points/phase2_add_wr_lane_foundation_20260520T172938Z

Why it matters:
- Moi action tren portal co field/selector khac nhau
- View hep giup operator khong nham field/action khi batch lon
- Model khac co the dung `ADD_WR` lam mau de nhan ban sang `ADD_VIO` va `ADD_REVO`
```

## 4H. Recent Operating Brain Rule - 2026-05-20

```text
Category: business_rule + data_rule + safety_rule + handoff_rule
Change:
- Da chot bo nao van hanh cua project:
  - Python = engine thuc thi scrape / add / del / export
  - SQLite = kho du lieu + queue + log + checkpoint + review view
  - Portal = nguon du lieu that va noi submit nghiep vu that
- Da cap nhat:
  - BUSINESS_OPERATION_PLAYBOOK.md
  - README.md
  - PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md
  - PHASE_2_1_ADD_INSERT_PLAYBOOK.md
  - HANDOFF.md

Rule:
- SQLite khong tu scrape, khong tu click, khong tu add/del tren portal
- Python doc input hoac SQLite queue, thao tac portal, verify ket qua, roi ghi nguoc ve SQLite
- Portal la source of truth cho du lieu va submit nghiep vu that

Canonical flow:
Input -> Python -> Portal -> Python verify -> SQLite log/checkpoint/result -> Review/Export/Backup

Checkpoint:
- safe point: runtime/safe_points/operating_brain_rule_20260520T174721Z

Why it matters:
- Giu ro ranh gioi giua engine thuc thi va kho du lieu
- Tranh hieu nham rang SQLite co the tu lam scrape/add/del
- Giup thiet ke P2 ADD/DEL theo dung mo hinh: queue truoc, Python thuc thi, SQLite ghi nhan
```

### 4.1. Safety Core

```text
trace log + checkpoint + fallback + backup
```

Má»i thao tÃ¡c portal quan trá»ng pháº£i cÃ³ trace log, checkpoint, fallback, vÃ  backup trÆ°á»›c batch lá»›n.

### 4.2. Portal UI Language

```text
User command -> Action -> Element -> Selector -> Node type -> UI function -> ROOT/BRANCH/LEAF -> Checkpoint
```

### 4.3. ASPX/Legacy Portal Safety

```text
KhÃ´ng dÃ¹ng browser back/forward lÃ m retry máº·c Ä‘á»‹nh.
Retry = restart safe root -> clear form -> verify active_ma_so_dn -> replay forward.
```

Chá»‰ click há»“ sÆ¡ náº¿u result row khá»›p Ä‘Ãºng mÃ£ Ä‘ang xá»­ lÃ½.

### 4.4. BÃŒA Há»’ SÆ 

```text
Input vÃ o báº¥t ká»³ trÆ°á»ng search nÃ o -> náº¿u cÃ³ doanh nghiá»‡p -> scrape thÃ nh BÃŒA Há»’ SÆ .
```

Field báº¯t buá»™c:

- `portal_ma_so_dn`
- `portal_ma_noi_bo`
- `ten_dn`
- `ten_viet_tat`
- `trang_thai_doanh_nghiep`
- `trang_thai_hau_kiem`
- `trang_thai_khoa`

### 4.5. Batch 1000

```text
Input chuáº©n = CSV/TXT danh sÃ¡ch ma_so_dn.
Má»™t dÃ²ng = má»™t doanh nghiá»‡p.
Default sequential = 1 tab.
Parallel controlled = 3-5 tab khi BOT COLLECTOR cho phÃ©p.
```

Náº¿u mismatch/retry/session timeout tÄƒng thÃ¬ háº¡ vá» `1` tab.

### 4.6. BOT COLLECTOR

BOT COLLECTOR pháº£i ghi dá»¯ liá»‡u quyáº¿t Ä‘á»‹nh:

- latency
- click error
- retry attempt
- failed step
- mismatch
- session timeout
- checkpoint restored
- DB write health
- recommendation vá» khung giá»/sá»‘ tab/chiáº¿n lÆ°á»£c cháº¡y

### 4.7. Lean + Raw-First + Bilingual Data Rule

```text
Tat ca input deu phai giu duoc lop raw data.
Tat ca lop query/export/migration deu phai co lop canonical tinh gon.
Khong phu thuoc vao duy nhat nhan tieng Viet cua portal.
```

Quy tac dien giai:

- `raw` = giu nguyen van input goc, portal text goc, row/cell goc, payload goc
- `lean canonical` = field ma hoa gon, on dinh, uu tien key tieng Anh ky thuat
- `bilingual display` = khi can cho user doc, hien thi `English | Vietnamese`
- `no VN-only dependency` = classify/query/mapping khong duoc khoa vao 1 caption tieng Viet duy nhat
- `migration ready` = raw + canonical phai du de chuyen sang SQLite/CSV/JSONL/Office/Supabase sau nay

### 4.8. Work Ref Rule

```text
User-facing output phai co ma giai doan cong viec gan voi ho so hoac batch scope.

Full:
BHS_<MSDN>__PHASE_<N>__LANE_<NX>__STEP_<NX_YY>

Short:
BHS_<MSDN> | P<N> | L<NX> | S<YY>
```

Muc dich:

- user nhin phat biet dang o dau
- handoff sang model khac khong mat lane
- trace/checkpoint/fallback co ma chung
- review output co huong di tiep sang lane tiep theo

Phase 2 queue action mo rong:

```text
queue review work ref:
BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_05

final action_ref:
BHS_<MSDN>__PHASE_2__LANE_<2D|2E|2F>__STEP_<.._03>__ACTION_<000000NN>
```

---

## 5. Rule Log

### R-20260519-WORK-REF-CODE

| Field | Value |
|---|---|
| Date | 2026-05-19 |
| Category | `handoff_rule`, `business_rule`, `safety_rule` |
| User request | Can tom tat va ma hoa phase/step lam viec theo ma so ho so de user de nhan biet giai doan cong viec |
| Canonical rule | Moi output review quan trong phai hien thi `work_ref` dang full + short. Mau full = `BHS_<MSDN>__PHASE_<N>__LANE_<NX>__STEP_<NX_YY>`. Mau short = `BHS_<MSDN> | P<N> | L<NX> | S<YY>`. Neu la batch/portfolio thi dung `BATCH_<COUNT>_ENTERPRISES` hoac `PORTFOLIO_ENTERPRISES` lam scope root |
| Why it matters | Giam roi context, giup user biet dang o lane nao, va giup handoff/trace/checkpoint doc thong nhat |
| Applies to | `review_enterprise_operations.py`, `review_enterprise_decision_card.py`, `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `PHASE_2_*` guides, `HANDOFF.md`, `README.md` |
| Files updated | `work_ref.py`, `review_enterprise_operations.py`, `review_enterprise_decision_card.py`, `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `PHASE_2_DECISION_CARD_GUIDE.md`, `PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md`, `HANDOFF.md`, `README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | `work_ref_code`, `work_ref_short`, `checkpoint_code`, va neu co `next lane` thi them `entry lane/step ref` |
| Fallback | Neu chua co case root don le thi dung `BATCH_<COUNT>_ENTERPRISES` hoac `PORTFOLIO_ENTERPRISES` |
| Model handoff note | Doc `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md` va `work_ref.py` truoc khi sua them output phase/lane/step |
| Status | active |

---

PHASE-2-ADD-WR-REAL-FORM-MAPPING

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `portal_mapping_rule`, `selector_rule`, `submit_safety_rule` |
| User request | User click `Them canh bao`; can xac dinh element/selector/action button va thuat ngu web de toi uu automation |
| Canonical rule | Form ADD_WR thuc te la `form#create-form` tren route `/EntWarning/Create/{enterprise_id}`. Cac field chinh: `#REV_REASON_TYPE_ID`, `#START_DATE`, `#END_DATE`, `#ALERT_DATE`, `#REASON_REMOVAL`; nut luu that la `#btnSaveRemove` va phai coi la `live_write_action_button` |
| Why it matters | Day la buoc ghi du lieu len portal that. Selector phai dung thuat ngu web va phai tach ro fill field, upload file, save/submit |
| Applies to | `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md` |
| Files updated | `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi field fill/upload/save phai co `portal_action_logs` + `workflow_checkpoints`; upload popup chua map xong nen khong bat live submit |
| Fallback | Neu form thay doi, dung artifact snapshot trong `runtime/portal_add_wr_mapper/...` de doi chieu; neu selector fail thi stop tai checkpoint va map lai |
| Model handoff note | Khong hard-code `ENTERPRISE_ATTACHMENT_ID` khi chua can; uu tien locate upload theo row label + link `Tai len` |
| Status | active |

### R-20260520-PHASE2-ACTION-REF

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `business_rule`, `handoff_rule`, `safety_rule`, `data_rule` |
| User request | Lam tiep phan submit/add/remove de moi queue action cung co chuan ma `BHS -> PHASE -> LANE -> STEP -> ACTION_REF` |
| Canonical rule | Moi Phase 2 queue action phai co 3 lop ma: `queue_review_work_ref = BHS_<MSDN>__PHASE_2__LANE_2C__STEP_2C_05`, `action_draft_work_ref = BHS_<MSDN>__PHASE_2__LANE_<2D|2E|2F>__STEP_<.._03>`, va `action_ref = BHS_<MSDN>__PHASE_2__LANE_<2D|2E|2F>__STEP_<.._03>__ACTION_<000000NN>` |
| Why it matters | User va model khac nhin queue action la biet ngay dang nam o lane add/remove/status nao, de trace/checkpoint/fallback ro hon |
| Applies to | `portal_submit_queue.py`, `sqlite_store.py`, `sqlite_schema.sql`, `v_submit_action_queue`, playbook Phase 2, action catalog, handoff |
| Files updated | `work_ref.py`, `sqlite_store.py`, `portal_submit_queue.py`, `sqlite_schema.sql`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `HANDOFF.md`, `README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Ket qua queue va dead letter phai co `queue_review_work_ref_*`, `action_draft_work_ref_*`, `action_ref`, `action_ref_short` neu tao action thanh cong |
| Fallback | Neu action chua insert duoc thi van giu `queue_review_work_ref` va `action_draft_work_ref`; `ACTION_REF` chi duoc finalize sau khi co `portal_action_id` |
| Model handoff note | Khi sua queue/live-submit worker, uu tien doc `work_ref.py` va `v_submit_action_queue` truoc de giu dung he ma hoa |
| Status | active |

### R-20260520-PHASE2-REVIEW-UPDATE-LANE

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `business_rule`, `handoff_rule`, `safety_rule`, `workflow_rule` |
| User request | Lam tiep lane review/update sau queue action |
| Canonical rule | Lane review/update cua Phase 2 phai di bang runner rieng, khong sua tay im lang trong DB. Moi thay doi `draft_status`, `count_review_status`, `governance_status` phai recalc `submit_ready_flag`, append `portal_action_logs`, append `workflow_checkpoints`, va cap nhat `latest_queue_review_work_ref = STEP_2C_06`, `latest_queue_approval_work_ref = STEP_2C_07` khi co approve/reject |
| Why it matters | Giu trace log ro rang, de user biet action da duyet toi dau, va de live submit worker nhin dung queue state |
| Applies to | `portal_submit_review_update.py`, `sqlite_store.py`, `v_submit_action_queue`, `PHASE_2_REVIEW_UPDATE_PLAYBOOK.md`, `data/input/submit_action_review_template.csv` |
| Files updated | `work_ref.py`, `sqlite_store.py`, `portal_submit_review_update.py`, `run_portal_submit_review_update.bat`, `sqlite_schema.sql`, `PHASE_2_REVIEW_UPDATE_PLAYBOOK.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md`, `data/input/README.md` |
| Trace/checkpoint required | Moi update thanh cong phai sinh `submit_action_review_update` hoac `submit_action_approve_or_reject`, them `submit_action_review_updated`, va them checkpoint stage moi nhu `submit_action_queued`/`submit_action_governance_pending`/`submit_action_rejected` |
| Fallback | Neu input sai hoac action khong ton tai thi vao `dead_letters`; neu action count-sensitive ma count khong hop le thi khong duoc len `verified` |
| Model handoff note | Truoc khi sua lane nay, doc `PHASE_2_REVIEW_UPDATE_PLAYBOOK.md` va xem `v_submit_action_queue` cac cot `latest_queue_review_work_ref_*`, `latest_queue_approval_work_ref_*` |
| Status | active |

### R-20260514-DOC-RULE-LOG

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `handoff_rule`, `safety_rule`, `quality_rule` |
| User request | Má»i yÃªu cáº§u vÃ  trao Ä‘á»•i pháº£i cÃ³ log/rule/comment guide theo tá»«ng loáº¡i Ä‘á»ƒ model khÃ¡c Ä‘á»c hiá»ƒu |
| Canonical rule | Tá»« nay yÃªu cáº§u quan trá»ng pháº£i Ä‘Æ°á»£c cáº­p nháº­t vÃ o rule log hoáº·c tÃ i liá»‡u Ä‘Ãºng nhÃ³m, khÃ´ng chá»‰ náº±m trong chat |
| Why it matters | Giá»¯ tri thá»©c project bá»n vá»¯ng, giáº£m rá»§i ro model khÃ¡c máº¥t context |
| Applies to | Táº¥t cáº£ phase, Ä‘áº·c biá»‡t Phase 3 portal/batch |
| Files updated | `PROJECT_RULE_CHANGELOG.md`, `README.md`, `HANDOFF.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md` |
| Trace/checkpoint required | Khi thay Ä‘á»•i flow/code pháº£i cÃ³ checkpoint vÃ  handoff note |
| Fallback | Náº¿u chÆ°a biáº¿t cáº­p nháº­t file nÃ o, ghi vÃ o `PROJECT_RULE_CHANGELOG.md` trÆ°á»›c rá»“i phÃ¢n loáº¡i sau |
| Model handoff note | Má»Ÿ file nÃ y sau `README.md` vÃ  `HANDOFF.md` Ä‘á»ƒ hiá»ƒu cÃ¡c rule má»›i nháº¥t |
| Status | active |

### R-20260516-EXPORT-MODE-APPEND-NEW

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `storage_rule`, `handoff_rule` |
| User request | Khi ghi tiep phai giu dung grouped format, cac row cung ma so doanh nghiep nam canh nhau, va can co mode `append` hoac `new` |
| Canonical rule | User-facing Excel export phai co 2 mode ro rang: `new` va `append`. `new` = xuat file moi cho mot run. `append` = rebuild workbook tich luy tu SQLite latest state, khong noi row truc tiep vao file `.xlsx` cu |
| Why it matters | Giu format nguoi dung on dinh, tranh vo group/order, va dam bao cac row cung doanh nghiep luon nam canh nhau tren moi business sheet |
| Applies to | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `export_files/`, handoff tai lieu, README huong dan |
| Files updated | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `README.md`, `HANDOFF.md`, `EXPORT_STRATEGY.md`, `export_files/README.md`, `PROJECT_PROGRESS_AND_NEXT_STEPS.md` |
| Trace/checkpoint required | Moi lan export phai log ro `export_mode`, `source_scope`, `requested_output_path`, `output_path`, `company_count`, `sheet_count` |
| Fallback | Neu file `append` dang bi lock thi sinh sibling file fallback thay vi fail; neu `new` trung ten thi sinh file sibling moi |
| Model handoff note | Khi user noi `ghi noi tiep file Excel`, mac dinh hieu la rebuild cumulative workbook tu SQLite latest state; khong append row truc tiep neu chua co co che giu group/order an toan |
| Status | active |

### R-20260516-FILTER-PRESERVE-FORMAT

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `ui_rule`, `quality_rule` |
| User request | Tat ca cot tren cac sheet deu can co filter, nhung khong duoc xoa format nguoi dung |
| Canonical rule | Moi sheet trong user-facing workbook phai co filter tren header cua tat ca cac cot. Filter phai duoc gan theo co che `filter-preserve-format`, tuc la them sau khi workbook da render xong de giu nguyen grouped styling, fill, border, va freeze panes |
| Why it matters | Vua cho user loc du lieu linh hoat, vua bao toan format grouped da chot va tranh hoi quy ve layout |
| Applies to | `apply_excel_filters.py`, `export_enterprise_only_workbook.mjs`, `export_files/`, handoff tai lieu, README huong dan |
| Files updated | `apply_excel_filters.py`, `export_enterprise_only_workbook.mjs`, `README.md`, `HANDOFF.md`, `EXPORT_STRATEGY.md`, `export_files/README.md`, `PROJECT_PROGRESS_AND_NEXT_STEPS.md` |
| Trace/checkpoint required | Moi lan export phai log them `filter_summary` va `filter_ref` theo tung sheet |
| Fallback | Neu buoc gan filter that bai thi giu workbook da export, log loi ro rang, va khong duoc silently xoa grouped styling de doi lay filter |
| Model handoff note | Khi user noi `filter` cho Excel, uu tien co che post-process workbook thay vi doi generator format goc |
| Status | active |

### R-20260516-GROUPED-EXPORT-LOCKED

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `handoff_rule`, `ui_rule` |
| User request | Chot format grouped hien tai va luu lai lam chuan van hanh |
| Canonical rule | User-facing workbook chuan cho doanh nghiep duoc khoa theo `grouped enterprise format`: chi giu sheet nghiep vu doanh nghiep, khong chen dong trong, tach nhom theo `Ma so doanh nghiep (enterprise registration code)` bang alternating fill + top border, va giu freeze panes de de theo doi/filter/sort |
| Why it matters | Giup file xuat on dinh, de doc, de handoff, va khong quay lai layout non-grouped cu |
| Applies to | `export_files/` workbook hien tai, cac lan export doanh nghiep sau nay, handoff tai lieu, README huong dan |
| Files updated | `README.md`, `EXPORT_STRATEGY.md`, `HANDOFF.md`, `export_files/README.md`, `PROJECT_PROGRESS_AND_NEXT_STEPS.md`, `CLEANUP_LOG.md` |
| Trace/checkpoint required | Moi lan export phai log duong dan file chuan duoc tao; neu sinh them sibling file do lock/EBUSY thi phai ghi ro file nao la canonical file de user mo |
| Fallback | Neu khong ghi de duoc file hien co thi sinh sibling file `grouped` moi; neu can doi chieu layout cu thi giu artifact cu tam thoi nhung khong coi la chuan |
| Model handoff note | Khi user noi `format hien tai` thi hieu la workbook grouped enterprise dang duoc chot, khong quay ve layout non-grouped truoc day |
| Status | active |

### R-20260516-EXPORT-EXCEL-SKILL-GUIDE

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `handoff_rule` |
| User request | Nho cap nhat guideline cac chinh sua va cac skill cua file Excel de user biet muon doi gi thi vao dung cho |
| Canonical rule | Phase export phai co tai lieu ro rang cho `Excel skills / workbook capabilities` va `safe edit guide`. Tai lieu nay phai noi ro skill nao dang duoc workbook ho tro, input lay tu dau, output do sang dau, va file nao la diem sua dung |
| Why it matters | Giam roi, giam sua nham, va giup user/model khac tiep quan nhanh khi can doi header, filter, freeze panes, review summary, hyperlink, hay mode export |
| Applies to | `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `README.md`, `HANDOFF.md` |
| Files updated | `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi them skill moi cho workbook, phai cap nhat luon skill map va safe edit guide trong tai lieu export |
| Fallback | Neu chua biet sua file nao, mo `PHASE_EXPORT_FILE_GUIDE.md` truoc; neu van mo ho thi check tiep `export_files/README.md` |
| Model handoff note | Khi user noi `doi file Excel`, can xac dinh ho dang doi logic data, doi format workbook, hay doi bo loc/hyperlink, roi sua dung file theo skill map thay vi sua lan sang nhieu cho |
| Status | active |

### R-20260516-EXPORT-OUTPUT-DIR-SELECTOR

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `config_rule`, `handoff_rule` |
| User request | Them tuy chinh duong dan xuat file cho file `.bat`, co the browse bang Tkinter, paste path, hoac bam Enter de dung thu muc gan nhat |
| Canonical rule | `run_export_files.bat` phai ho tro 3 cach chon thu muc xuat: `Enter/default = thu muc gan nhat`, `Browse folder (Tkinter)`, va `manual paste path`. Fallback/canonical folder van la `export_files/`, nhung last-used path phai duoc nho lai de lan sau user bam Enter la chay nhanh |
| Why it matters | Giup user xuat file dung noi can dung, giam thao tac di chuyen file thu cong, va van giu duoc mot fallback an toan neu chua co path lich su |
| Applies to | `run_export_files.bat`, `export_output_dir_helper.py`, tai lieu export, handoff |
| Files updated | `export_output_dir_helper.py`, `export_files/run_export_files.bat`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan export bang `.bat` nen echo ro `selected_output_dir` truoc khi chay exporter; path gan nhat duoc luu tai `runtime/export_last_output_dir.txt` |
| Fallback | Neu browse Tkinter khong mo duoc hoac user huy, quay lai `thu muc gan nhat`; neu chua co lich su thi dung `export_files/` |
| Model handoff note | Khi user noi `doi folder xuat`, khong sua hard-code trong exporter truoc; uu tien cap nhat lane `.bat + helper` de giu default, browse, va remember-path behavior nhat quan |
| Status | active |

### R-20260516-EXPORT-BODY-FONT-MINUS-ONE

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `ui_rule` |
| User request | Font size header giu nguyen, con cac dong du lieu `row/cell` nho hon 1 size |
| Canonical rule | Trong user-facing workbook, `header` giu nguyen baseline hien tai. Tat ca `body rows/cells` phai giam xuong `1 size` so voi `header thuc te` cua tung sheet, bao gom ca o `NEED REVIEW` va o nhan manh identity trong block doanh nghiep vi chung van la du lieu, khong phai header |
| Why it matters | Tang mat do hien thi ma van giu do de doc, dong thoi tach ro logic `header style` va `body style` de user de dieu chinh sau nay |
| Applies to | `export_enterprise_only_workbook.mjs`, tai lieu export, handoff |
| Files updated | `export_enterprise_only_workbook.mjs`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export layout nen check lai toi thieu 3 diem: font header, font body, font `NEED REVIEW`; voi detail sheet 1-header phai la `10 -> 9`, voi overview phai la `9 -> 8` o dong body |
| Fallback | Neu co sheet/le format nao bi lech, uu tien dong bo theo rule `header fixed / body minus one` thay vi sua tung cell thu cong |
| Model handoff note | Khi user noi `font nho hon`, mac dinh hieu la giam font body data truoc; khong dong vao header neu user chua noi ro |
| Status | active |

### R-20260516-EXPORT-STATUS-COLUMNS-AFTER-MSDN

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `ui_rule` |
| User request | Dua `Trạng thái doanh nghiệp` va `Trạng thái hậu kiểm` vao giua `Mã số doanh nghiệp` va `Loại hình doanh nghiệp` |
| Canonical rule | Trong sheet `01_Ho_so_doanh_nghiep`, thu tu cot phai la: `Mã số doanh nghiệp -> Trạng thái doanh nghiệp -> Trạng thái hậu kiểm -> Loại hình doanh nghiệp` |
| Why it matters | Giup user review nhanh tinh trang doanh nghiep ngay tai cum thong tin nhan dien chinh, khong phai lia mat qua cuoi block thong tin |
| Applies to | `export_enterprise_only_data.py`, tai lieu export, handoff |
| Files updated | `export_enterprise_only_data.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export layout nen check lai sequence header quanh cum `Mã số doanh nghiệp` |
| Fallback | Neu layout bi troi, uu tien sua `preferred` column order trong `build_enterprise_sheet()` thay vi sua tay tren file Excel da xuat |
| Model handoff note | Day la rule sap xep cot cua overview sheet, khong phai doi SQLite schema |
| Status | active |

### R-20260517-EXPORT-OVERVIEW-UVW-MOVED

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `ui_rule` |
| User request | Dua cum cot `U/V/W` vao sau `Trạng thái hậu kiểm` |
| Canonical rule | Trong sheet `01_Ho_so_doanh_nghiep`, cum `Trạng thái khóa -> Lịch sử trạng thái -> Lần cập nhật gần nhất` phai nam ngay sau `Trạng thái hậu kiểm`, truoc `Loại hình doanh nghiệp` |
| Why it matters | Gom cum nhan dien + cum trang thai vao mot nhom lien mach de user review nhanh hon |
| Applies to | `export_enterprise_only_data.py`, workbook export docs |
| Files updated | `export_enterprise_only_data.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export overview phai check lai header row 2 theo thu tu moi |
| Fallback | Neu thu tu bi troi, sua `preferred` column order trong `build_enterprise_sheet()` |
| Model handoff note | Day la rule layout overview, khong doi bang SQLite |
| Status | active |

### R-20260517-EXPORT-WIDTH-HEIGHT-SYNC

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `ui_rule` |
| User request | Cap nhat theo file Excel canh tay cua user: fit cot va row height nhung khong mat thong tin |
| Canonical rule | Workbook tay cua user chi la reference de tinh chinh. User-facing workbook khong khoa cung column width/row height theo file tay; thay vao do, export phai dung `content-aware auto-fit` cho cot va `wrap-aware auto-fit` cho dong de tranh clip text, nhung khong bung qua muc can thiet |
| Why it matters | Bao ton cach canh user da duyet va giam rui ro mat thong tin khi export lai |
| Applies to | `apply_excel_filters.py`, workbook export verification |
| Files updated | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi verify layout phai check it nhat 3 diem: width theo header, row height overview, row height detail |
| Fallback | Neu auto-fit van chua dung y user, dung workbook tay moi nhat lam reference de tinh chinh he so auto-fit, khong quay lai map khoa cung |
| Model handoff note | Ban canh tay cua user la reference de tune he so, khong phai source de khoa width co dinh |
| Status | active |

### R-20260517-EXPORT-AUTOFIT-NOT-LOCKED

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `ui_rule` |
| User request | Khong can khoa co dinh nhu file canh tay; chi can lam tuong tu, auto fit row/column/cell nhung van wrap text va day du |
| Canonical rule | User-facing workbook phai uu tien `auto-fit thong minh`, khong hard-lock width/height theo workbook tay. Workbook tay cua user chi dong vai tro reference de tune he so |
| Why it matters | Giu tinh linh hoat khi du lieu batch thay doi, tranh layout bi co dinh qua muc va van ton trong cach canh user da duyet |
| Applies to | `export_enterprise_only_workbook.mjs`, `apply_excel_filters.py`, tai lieu export |
| Files updated | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export phai check it nhat: 1 cot dai, 1 row dai, 1 cell need-review, 1 hyperlink detail |
| Fallback | Neu auto-fit chua dep, tinh chinh he so wrap/height thay vi dong bang width map |
| Model handoff note | Uu tien tune heuristic thay vi them map override moi |
| Status | active |

### R-20260517-EXPORT-NEED-REVIEW-FONT-COMPACT

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `ui_rule` |
| User request | Cot `NEED REVIEW` van con qua to, can gon hon |
| Canonical rule | Trong overview sheet, font o cot `COT THEO DOI (NEED REVIEW)` duoc phep nho hon body them 1 size nua; baseline hien tai = `7`, trong khi body overview = `8` |
| Why it matters | Giu cot tong hop gon mat va de doc khi summary dai |
| Applies to | `export_enterprise_only_workbook.mjs`, workbook verification |
| Files updated | `export_enterprise_only_workbook.mjs`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify overview phai check `B3` hoac mot cell need-review mau xem font co = `7` khong |
| Fallback | Neu user thay nho qua, co the nang lai cung boi so 1 size ma khong doi body font |
| Model handoff note | Day la ngoai le co chu dich so voi rule `body = header - 1` |
| Status | active |

### R-20260517-EXPORT-HYPERLINK-FONT-PRESERVE

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `quality_rule` |
| User request | Kiem tra font size overview, phat hien cot link chi tiet bi reset font |
| Canonical rule | Khi gan hyperlink vao overview detail columns, phai preserve font size/font family hien tai cua cell; chi doi `color`, `underline`, va `bold`, khong reset ve default `11` |
| Why it matters | Tranh co mot vai cell bi phong font lech khoi layout chuan |
| Applies to | `apply_excel_filters.py`, export verification |
| Files updated | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify phai check it nhat 1 cell hyperlink overview, vi du cot `Violation`, xem font co giu = body size khong |
| Fallback | Neu font hyperlink lai bi nhay, check buoc `apply_enterprise_navigation_links()` truoc |
| Model handoff note | Day la bug layout nho nhung de nhin thay ngay trong file xuat |
| Status | active |

### R-20260514-BHS-DETAIL-BRANCH

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `business_rule`, `portal_ui_rule`, `data_rule`, `safety_rule` |
| User request | Sau khi click vÃ o doanh nghiá»‡p vÃ  má»Ÿ trang chÃ­nh, scrape toÃ n bá»™ ná»™i dung tá»« Ä‘áº§u Ä‘áº¿n cuá»‘i trang; dá»¯ liá»‡u Ä‘Ã³ lÃ  branch con cá»§a BHS root vÃ  pháº£i tá»± thu gá»n khi chuyá»ƒn vá» root khÃ¡c |
| Canonical rule | `BHS-<ma_so_dn>` lÃ  ROOT; trang chi tiáº¿t sau khi click lÃ  `portal_detail_full_scrape` BRANCH; toÃ n bá»™ text/heading/table/input/key-value lÃ  LEAF con; branch máº·c Ä‘á»‹nh `collapsed`, root Ä‘ang xem lÃ  `expanded` |
| Why it matters | Giá»¯ dá»¯ liá»‡u chi tiáº¿t theo Ä‘Ãºng cha-con-chÃ¡u, trÃ¡nh trá»™n thÃ´ng tin doanh nghiá»‡p nÃ y sang doanh nghiá»‡p khÃ¡c, vÃ  chuáº©n bá»‹ UI expand/collapse sau nÃ y |
| Applies to | Phase 3 lookup/detail scrape, SQLite storage, export, BOT COLLECTOR |
| Files updated | `portal_bulk_lookup_worker.py`, `sqlite_schema.sql`, `sqlite_store.py`, `review_sqlite.py`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`, `PHASE_3_STEP_BY_STEP_CASEBOOK.md`, `README.md`, `HANDOFF.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md` |
| Trace/checkpoint required | `company_detail_opened`, `company_detail_scroll_started`, `company_detail_scroll_completed`, `company_profile_scraped`, `company_profile_scrape_failed` |
| Fallback | Náº¿u scrape detail lá»—i thÃ¬ giá»¯ BHS gá»‘c, ghi `failed_step=company_profile_scraped`, retry safe-root/replay 3-5 láº§n; háº¿t retry thÃ¬ `needs_review` |
| Model handoff note | Äá»c `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` má»¥c `BHS Detail Branch Full Scrape Rule` trÆ°á»›c khi sá»­a detail scrape |
| Status | active |

### R-20260514-SQL-SHEET-VIEWS

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `data_rule`, `export_rule`, `business_rule` |
| User request | Scrape full text nhÆ°ng pháº£i táº¡o thÃ nh table dá»… filter/sort; giá»‘ng Excel cÃ³ nhiá»u sheet, há»i SQL cÃ³ thá»ƒ cÃ³ nhiá»u sheet khÃ´ng |
| Canonical rule | SQLite database giá»‘ng Excel workbook; SQLite `table/view` giá»‘ng sheet. Dá»¯ liá»‡u gá»‘c lÆ°u trong table, cÃ²n view lÃ  sheet áº£o Ä‘á»ƒ user filter/sort/review |
| Why it matters | TrÃ¡nh lÆ°u full text thÃ nh má»™t cá»¥c khÃ³ dÃ¹ng; giÃºp DB Browser/Excel/Office Ä‘á»c dá»¯ liá»‡u theo tá»«ng loáº¡i rÃµ rÃ ng |
| Applies to | BHS detail scrape, SQLite review, backup/export, Office 365 export |
| Files updated | `sqlite_schema.sql`, `review_sqlite.py`, `backup_sqlite.py`, `README.md`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`, `EXPORT_STRATEGY.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md` |
| Trace/checkpoint required | Khi batch cháº¡y xong, `review_sqlite.py` pháº£i hiá»ƒn thá»‹ `view_counts`; backup/export pháº£i xuáº¥t cáº£ table vÃ  view |
| Fallback | Náº¿u view lá»—i thÃ¬ váº«n giá»¯ table gá»‘c `company_portal_detail_nodes`; sá»­a view mÃ  khÃ´ng lÃ m máº¥t dá»¯ liá»‡u gá»‘c |
| Model handoff note | Khi user nÃ³i `sheet`, hiá»ƒu lÃ  `SQLite view/table` hoáº·c file Excel sheet khi export Office |
| Status | active |

### R-20260514-PORTAL-RELATIONAL-QUERY

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `data_rule`, `business_rule`, `export_rule` |
| User request | Táº¥t cáº£ dá»¯ liá»‡u trÃªn portal Ä‘á»u pháº£i cÃ³ quan há»‡ Ä‘á»ƒ search/truy váº¥n kiá»ƒu `select, from, where` vÃ  thá»‘ng kÃª theo table |
| Canonical rule | Má»i portal detail sau scrape pháº£i cÃ³ 2 lá»›p song song: `company_portal_detail_nodes` cho ROOT/BRANCH/LEAF vÃ  `company_portal_detail_facts` + `company_portal_table_cells` cho truy váº¥n SQL quan há»‡ |
| Why it matters | Giá»¯ Ä‘Æ°á»£c cáº£ ngá»¯ cáº£nh mÃ n hÃ¬nh láº«n kháº£ nÄƒng query/report/join/group by vá» sau |
| Applies to | Detail scrape, SQLite schema, DB Browser review, backup/export, Office review |
| Files updated | `sqlite_schema.sql`, `sqlite_store.py`, `review_sqlite.py`, `README.md`, `PROJECT_RULE_CHANGELOG.md`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `HANDOFF.md`, `EXPORT_STRATEGY.md` |
| Trace/checkpoint required | Sau má»—i run cáº§n review Ä‘Æ°á»£c counts cá»§a `company_portal_detail_facts`, `company_portal_table_cells`, `v_bhs_query_facts`, `v_bhs_query_table_cells` |
| Fallback | Náº¿u view/query layer lá»—i váº«n giá»¯ data gá»‘c á»Ÿ `company_portal_detail_nodes`; náº¿u fact/cell layer lá»—i thÃ¬ váº«n giá»¯ `detail_scrape` JSON Ä‘á»ƒ tÃ¡i chuáº©n hÃ³a |
| Model handoff note | Khi user nÃ³i `thá»‘ng kÃª theo table`, hiá»ƒu lÃ  Æ°u tiÃªn query vÃ o `facts/cells/views`, khÃ´ng Ä‘á»c JSON thÃ´ náº¿u trÃ¡nh Ä‘Æ°á»£c |
| Status | active |

### R-20260515-EXPORT-FOLDER-NAMING

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `export_rule`, `handoff_rule`, `quality_rule` |
| User request | Sau nÃ y file xuáº¥t pháº£i Ä‘á»ƒ trong thÆ° má»¥c `export file` vÃ  naming convention theo nguyÃªn táº¯c `dd.mm.yy.content relating or phase` |
| Canonical rule | Táº¥t cáº£ user-facing export file pháº£i Ä‘áº·t trong thÆ° má»¥c `export_files/`. TÃªn file pháº£i theo máº«u `DD.MM.YY.<content-or-phase>.ext`; pháº§n `content-or-phase` dÃ¹ng ASCII kebab-case á»•n Ä‘á»‹nh, vÃ­ dá»¥ `15.05.26.phase-3-enterprise-data-grouped.xlsx` |
| Why it matters | Giáº£m rá»‘i thÆ° má»¥c runtime, giÃºp user luÃ´n biáº¿t nÆ¡i má»Ÿ file xuáº¥t, vÃ  táº¡o naming Ä‘á»“ng nháº¥t Ä‘á»ƒ tÃ¬m/lá»c/sao lÆ°u dá»… hÆ¡n |
| Applies to | Excel export, Markdown export, SQLite review export, Office export, future report package |
| Files updated | `README.md`, `EXPORT_STRATEGY.md`, `HANDOFF.md`, `export_files/README.md` |
| Trace/checkpoint required | Khi táº¡o export má»›i pháº£i log rÃµ `export_path`, `export_purpose`, `export_name`, vÃ  náº¿u cÃ³ runtime nguá»“n thÃ¬ giá»¯ `source_run_dir` |
| Fallback | Náº¿u file ká»¹ thuáº­t táº¡m thá»i váº«n sinh trong `runtime/` thÃ¬ sau Ä‘Ã³ pháº£i move/copy báº£n user-facing sang `export_files/` theo Ä‘Ãºng tÃªn chuáº©n |
| Model handoff note | Khi user há»i `file xuáº¥t náº±m á»Ÿ Ä‘Ã¢u`, Æ°u tiÃªn tráº£ vá» file trong `export_files/` thay vÃ¬ artifact ká»¹ thuáº­t trong `runtime/` |
| Status | active |

### R-20260515-ENTERPRISE-ONLY-EXPORT

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `export_rule`, `business_rule`, `handoff_rule` |
| User request | File export cÅ© quÃ¡ rá»‘i, khÃ´ng tháº¥y thÃ´ng tin cá»¥ thá»ƒ cá»§a doanh nghiá»‡p; chá»‰ cáº§n dá»¯ liá»‡u doanh nghiá»‡p, khÃ´ng cáº§n cÃ¡c pháº§n khÃ¡c |
| Canonical rule | Default user-facing export pháº£i lÃ  `enterprise-only`: chá»‰ gá»“m sheet dá»¯ liá»‡u doanh nghiá»‡p vÃ  cÃ¡c báº£ng portal nghiá»‡p vá»¥ nhÆ° cáº£nh bÃ¡o, vi pháº¡m, thu há»“i, chuáº©n hÃ³a dá»¯ liá»‡u, lá»‹ch sá»­ tráº¡ng thÃ¡i. KhÃ´ng trá»™n collector/runtime/tree/log ká»¹ thuáº­t náº¿u user khÃ´ng yÃªu cáº§u |
| Why it matters | GiÃºp file ngáº¯n gá»n, Ä‘á»c Ä‘Ãºng trá»ng tÃ¢m, dá»… lá»c theo doanh nghiá»‡p vÃ  giáº£m nhiá»…u tá»« artifact ká»¹ thuáº­t |
| Applies to | Excel export, SQLite review export, user-facing report package |
| Files updated | `README.md`, `EXPORT_STRATEGY.md`, `HANDOFF.md`, `export_files/README.md`, `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs` |
| Trace/checkpoint required | Náº¿u export láº¥y theo run hiá»‡n táº¡i, pháº£i log rÃµ `run_ref`, `company_count`, `sheet_count`, `output_path` |
| Fallback | Náº¿u cáº§n audit ká»¹ thuáº­t thÃ¬ xuáº¥t riÃªng gÃ³i `technical export`, khÃ´ng nhá»“i chung vÃ o file doanh nghiá»‡p |
| Model handoff note | Khi user nÃ³i `xuáº¥t file cho xem`, máº·c Ä‘á»‹nh hiá»ƒu lÃ  xuáº¥t `enterprise-only` trÆ°á»›c |
| Status | active |

### R-20260515-ENTERPRISE-GROUP-FORMAT

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `export_rule`, `business_rule`, `handoff_rule` |
| User request | 1 mÃ£ sá»‘ doanh nghiá»‡p cÃ³ thá»ƒ cÃ³ nhiá»u dÃ²ng cáº£nh bÃ¡o/vi pháº¡m nÃªn cáº§n ngÄƒn cÃ¡ch Ä‘á»ƒ ngÆ°á»i dÃ¹ng dá»… quan sÃ¡t vÃ  lá»c |
| Canonical rule | Workbook doanh nghiá»‡p pháº£i phÃ¢n tÃ¡ch theo nhÃ³m `MÃ£ sá»‘ doanh nghiá»‡p` báº±ng format, khÃ´ng báº±ng dÃ²ng trá»‘ng. Má»—i nhÃ³m nÃªn cÃ³ alternating fill nháº¹ vÃ  top border Ä‘áº­m á»Ÿ dÃ²ng Ä‘áº§u tiÃªn cá»§a doanh nghiá»‡p Ä‘Ã³ |
| Why it matters | Giá»¯ Ä‘Æ°á»£c kháº£ nÄƒng filter/sort liÃªn tá»¥c trong Excel nhÆ°ng váº«n giÃºp máº¯t ngÆ°á»i dÃ¹ng tÃ¡ch nhanh tá»«ng khá»‘i doanh nghiá»‡p cÃ³ nhiá»u record |
| Applies to | `enterprise-only` workbook, warning/violation/history sheets, future user-facing Excel exports |
| Files updated | `README.md`, `EXPORT_STRATEGY.md`, `export_enterprise_only_workbook.mjs` |
| Trace/checkpoint required | Khi export láº¡i workbook nÃªn log rÃµ output file path; náº¿u file cÅ© Ä‘ang má»Ÿ/lock thÃ¬ pháº£i fallback sang file tÃªn má»›i thay vÃ¬ fail im láº·ng |
| Fallback | Náº¿u file export cÅ© bá»‹ khÃ³a (`EBUSY`) thÃ¬ xuáº¥t sang file sibling má»›i cÃ¹ng naming chuáº©n, thÃªm háº­u tá»‘ ná»™i dung nhÆ° `grouped` |
| Model handoff note | Khi user muá»‘n `dá»… nhÃ¬n hÆ¡n`, Æ°u tiÃªn format theo group MSDN trÆ°á»›c khi nghÄ© tá»›i chÃ¨n spacer rows |
| Status | active |

### R-20260514-PORTAL-FIVE-TABLES

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `business_rule`, `portal_ui_rule`, `data_rule` |
| User request | Sau khi báº¥m vÃ o tÃªn doanh nghiá»‡p vÃ  má»Ÿ trang chi tiáº¿t, scrape pháº£i phÃ¢n chia theo 5 table portal cá»¥ thá»ƒ |
| Canonical rule | Detail page pháº£i Ä‘Æ°á»£c phÃ¢n loáº¡i theo 5 table nghiá»‡p vá»¥: `THONG TIN DOANH NGHIEP (tren portal)`, `Danh sach canh bao (tren portal)`, `Danh sach thong bao vi pham (tren portal)`, `Danh sach quyet dinh thu hoi`, `Danh sach chuan hoa du lieu` |
| Why it matters | GiÃºp scrape bÃ¡m Ä‘Ãºng ngá»¯ cáº£nh portal, dá»¯ liá»‡u Ä‘á»c ra rÃµ rÃ ng, query/report sau nÃ y Ä‘Ãºng nghÄ©a nghiá»‡p vá»¥ |
| Applies to | Detail scrape, tree nodes, fact rows, table cells, view/query/export |
| Files updated | `portal_bulk_lookup_worker.py`, `sqlite_store.py`, `sqlite_schema.sql`, `review_sqlite.py`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`, `PHASE_3_STEP_BY_STEP_CASEBOOK.md`, `README.md`, `HANDOFF.md` |
| Trace/checkpoint required | `company_detail_opened`, `company_detail_scroll_completed`, `company_profile_scraped` |
| Fallback | Náº¿u chÆ°a match Ä‘Æ°á»£c heading/caption cá»§a má»™t báº£ng portal thÃ¬ Ä‘á»ƒ trá»‘ng section Ä‘Ã³, khÃ´ng gÃ¡n nháº§m sang báº£ng khÃ¡c |
| Model handoff note | `THONG TIN DOANH NGHIEP` = field/row style; 4 báº£ng danh sÃ¡ch cÃ²n láº¡i = header/row/cell style |
| Status | active |

### R-20260514-LEAN-RAW-BILINGUAL

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `data_rule`, `export_rule`, `business_rule`, `handoff_rule` |
| User request | Tat ca du lieu phai lean, dau vao phai la raw data, khong chay theo tieng Viet qua, va nen co ban dich/chuan tieng Anh chuyen nganh ben canh |
| Canonical rule | Preserve `raw` source data first, then derive a lean canonical layer with stable English-oriented codes/keys; keep Vietnamese business labels as side-by-side display/context labels where useful |
| Why it matters | Giu du lieu sach, tai su dung duoc cho nhieu cong cu, giam phu thuoc vao caption portal, va de migrate/export/query an toan hon |
| Applies to | Intake schema, portal scrape, SQLite storage, backup/export, handoff docs, future Supabase migration |
| Files updated | `README.md`, `PROJECT_RULE_CHANGELOG.md`, `HANDOFF.md`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `EXPORT_STRATEGY.md`, `CANONICAL_INPUT_SCHEMA.md`, `portal_bulk_lookup_worker.py` |
| Trace/checkpoint required | Trace log phai giu `raw_json/raw_data` truoc khi normalize; review/export phai the hien duoc lop canonical tach rieng |
| Fallback | Neu chua map duoc canonical field thi van giu raw va danh dau `needs_review`, khong duoc lam mat source goc |
| Model handoff note | Khi thay doi schema/worker, uu tien giu `raw`, sau do moi them/sua canonical fields; khong dung nhan tieng Viet lam khoa ky thuat duy nhat |
| Status | active |

### R-20260514-BILINGUAL-MODEL-DICTIONARY

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `data_rule`, `handoff_rule`, `business_rule` |
| User request | Hinh thanh bang du lieu kieu song ngu de dung cho model khac |
| Canonical rule | Duy tri 1 dictionary layer rieng cho model khac voi `canonical_key`, `label_en`, `label_vi`, `layer`, `node_type`, `relation_level`, `target_storage`, va `usage_rule` |
| Why it matters | Giam sai lech khi handoff sang model khac, giup model khac hieu dung nghia field va vi tri cua no trong flow |
| Applies to | Tai lieu tri thuc, field mapping, future export/dictionary layer, model handoff |
| Files updated | `BILINGUAL_MODEL_DATA_DICTIONARY.md`, `data/reference/bilingual_model_data_dictionary.csv`, `README.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khong co checkpoint runtime rieng; nhung field moi phat sinh nen duoc bo sung vao dictionary cung luc cap nhat mapping |
| Fallback | Neu field moi chua ro nghia, tam thoi them vao dictionary voi `required_flag=optional` va giu `raw_label_example` de review sau |
| Model handoff note | Model moi nen doc dictionary nay som de dung `canonical_key` lam khoa ky thuat chinh thay vi bam truc tiep vao nhan portal |
| Status | active |

### R-20260514-ROW-FILTER-SEARCH

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `data_rule`, `business_rule`, `handoff_rule` |
| User request | Tat ca viec tim kiem du lieu se duoc thuc hien tren cac table row va cac filter de tim kiem cung su dung chung co che nay |
| Canonical rule | Search, filter, review, and future automation lookup phai uu tien tren `table rows`, `company_portal_detail_facts`, `company_portal_table_cells`, va `v_bhs_*` views; khong uu tien quet text blob neu da co du lieu quan he |
| Why it matters | Giu truy van on dinh, de sort/filter, giam sai lech do caption/text free-form, va de model khac dung lai duoc cung co che |
| Applies to | SQLite review, DB Browser usage, export, handoff, future analytics/search UI |
| Files updated | `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md`, `BILINGUAL_MODEL_DATA_DICTIONARY.md`, `data/reference/bilingual_model_data_dictionary.csv` |
| Trace/checkpoint required | Khi them field moi vao scrape/query layer, phai xac dinh no se duoc search qua row nao, table nao, view nao |
| Fallback | Neu chua co row/filter canon thi tam thoi giu raw, danh dau review, sau do bo sung field vao facts/cells/views |
| Model handoff note | Khi user noi tim kiem/filter/chon loc, model nen tim trong facts/cells/views truoc, khong grep text blob neu khong can |
| Status | active |

### R-20260514-DATA-GRAIN-ANNOTATION

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `handoff_rule`, `data_rule`, `business_rule` |
| User request | Nho chu thich cho tung thoi diem thuc hien, vi du dau la table, dau la field, dau la row, can chu thich day du |
| Canonical rule | Moi giai thich, trace, mapping, playbook, va handoff phai ghi ro cap du lieu dang noi toi: `table`, `view`, `field`, `row`, `cell`, `root`, `branch`, `leaf` |
| Why it matters | Giam mo ho cho user va model khac, tranh nham lan giua tang UI, tang du lieu, va tang truy van |
| Applies to | Markdown guide, field mapping, trace note, run review, future analytics/search explanation |
| Files updated | `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md`, `BILINGUAL_MODEL_DATA_DICTIONARY.md`, `data/reference/bilingual_model_data_dictionary.csv` |
| Trace/checkpoint required | Moi output review/thiet ke quan trong nen kem chu thich grain neu co nhieu tang du lieu xuat hien cung luc |
| Fallback | Neu chua ro grain, tam thoi danh dau `grain=needs_clarification` thay vi mo ta mo ho |
| Model handoff note | Khi tiep quan, uu tien doc dictionary de dung dung tu `table/view/field/row/cell/root/branch/leaf` thay vi noi chung chung la du lieu |
| Status | active |

### R-20260514-DATA-HIERARCHY-ANNOTATION

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `handoff_rule`, `data_rule`, `business_rule` |
| User request | Can biet luon `table`, `view`, `field`, `row` la cung cap hay cha con; can chu thich ro rang |
| Canonical rule | Moi giai thich phai chi ro ca `data grain` va `hierarchy relation`: doi tuong nao la container, doi tuong nao thuoc container, doi tuong nao la cung cap, va doi tuong nao la cha-con |
| Why it matters | Giup user hoc SQL va mo hinh du lieu khong bi nham lan giua cap cau truc va cap ban ghi |
| Applies to | SQL learning, SQLite explanation, portal tree explanation, handoff, review docs |
| Files updated | `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md`, `BILINGUAL_MODEL_DATA_DICTIONARY.md`, `SQL_BILINGUAL_LEARNING_GLOSSARY.md` |
| Trace/checkpoint required | Moi output hoc SQL/thiet ke du lieu quan trong nen ghi ro `same level` hay `parent-child` neu co nhieu grain xuat hien cung luc |
| Fallback | Neu chua chac quan he, tam thoi ghi `hierarchy=needs_clarification` thay vi noi mo ho |
| Model handoff note | Khi mo ta 1 doi tuong, uu tien format `grain + hierarchy`, vi du `companies = table (same level with company_portal_profiles); ma_so_dn = field under companies` |
| Status | active |

### R-20260514-SQL-BILINGUAL-LEARNING

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `business_rule`, `handoff_rule`, `data_rule` |
| User request | Chu yeu vua muon hoc SQL vua lam, nen can song ngu de hieu thuat ngu SQL la gi |
| Canonical rule | Khi giai thich SQL trong project, uu tien song ngu `English | Vietnamese`, kem chu thich grain du lieu va vi du bang/view/field/row/cell ngay trong SQLite cua project |
| Why it matters | Giup user hoc SQL ngay trong luc lam viec, giam mo ho thuat ngu, va tao cach giao tiep nhat quan cho model khac |
| Applies to | Moi giai thich SQL, review query, DB Browser guidance, handoff, va playbook query/filter |
| Files updated | `SQL_BILINGUAL_LEARNING_GLOSSARY.md`, `README.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khong co checkpoint runtime rieng; nhung query huong dan quan trong nen kem giai thich song ngu |
| Fallback | Neu co thuat ngu moi chua giai thich, them vao glossary truoc hoac giai thich ngan trong cau tra loi hien tai |
| Model handoff note | Khi tiep quan, neu dung SQL thi uu tien giai thich `table/view/field/row/cell` song ngu thay vi chi dua query thuan ky thuat |
| Status | active |

### R-20260514-SQL-PRACTICE-CURRENT-DB

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `business_rule`, `data_rule`, `handoff_rule` |
| User request | Continue theo huong vua hoc SQL vua lam, va can bam vao DB hien tai de hoc query that |
| Canonical rule | Bai hoc SQL thuc chien phai uu tien dung `table/view/field/row` that trong SQLite hien tai cua project, tranh dua vi du khong khop schema dang co |
| Why it matters | Giup user copy query la chay duoc ngay, hoc SQL nhanh hon, va tranh nham lan giua schema logic va schema dang van hanh that |
| Applies to | SQL learning docs, DB Browser practice, query guidance, handoff |
| Files updated | `SQL_PRACTICE_STEP_01_CURRENT_DB.md`, `README.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Neu schema thay doi, can refresh lai bai thuc hanh de vi du va ten field van chay duoc |
| Fallback | Neu mot view/table chua co row, van duoc dung de hoc structure; ghi ro `row_count=0` thay vi dua vi du gia |
| Model handoff note | Khi day SQL cho user, uu tien xem `PRAGMA table_info(...)` va row count truoc roi moi viet query minh hoa |
| Status | active |

### R-20260514-SQL-PRACTICE-STEP-02

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `business_rule`, `data_rule`, `handoff_rule` |
| User request | Tiep tuc phien lam viec `sql step 02` va can hoc tiep tung buoc bang DB hien tai |
| Canonical rule | `SQL Step 02` phai dung ket qua that cua SQLite hien tai de day `GROUP BY`, `LIKE`, `NULL`, va filter tren `view`; neu vi du nao khong khop schema that thi phai sua lai |
| Why it matters | Giup user hoc SQL bang ket qua copy-chay duoc ngay, dong thoi giam rui ro vi du lech schema hoac lech row count |
| Applies to | SQL learning docs, DB Browser practice, handoff cho model khac |
| Files updated | `SQL_PRACTICE_STEP_02_CURRENT_DB.md`, `SQL_BILINGUAL_LEARNING_GLOSSARY.md`, `README.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Neu schema thay doi, phai refresh lai query mau va ket qua tham chieu trong `Step 02` |
| Fallback | Neu `facts/cells` detail van `0 row`, tiep tuc day tren `companies`, `company_portal_profiles`, `v_bhs_roots` va ghi ro pham vi hoc hien tai |
| Model handoff note | Khi tiep quan, neu user noi `sql step 02`, mo `SQL_PRACTICE_STEP_02_CURRENT_DB.md` truoc; neu can search text tieng Viet co dau, nho canh bao rui ro `LIKE`/Unicode normalization trong SQLite |
| Status | active |

### R-20260514-PORTABLE-DEPLOYMENT

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `quality_rule`, `config_rule`, `handoff_rule`, `data_rule` |
| User request | Nho backup va tao 1 ban portable chuan de co the chay va cai dat tren may tinh khac |
| Canonical rule | Chuyen may phai theo flow `backup truoc -> build portable bundle -> khong mang secret that -> cai bang setup_portable.bat tren may moi` |
| Why it matters | Giam rui ro mat du lieu, khong lo secret bi dong goi nham, va tao 1 chuan tai su dung de move/clone project sang may moi |
| Applies to | Backup flow, packaging, config, setup, handoff |
| Files updated | `PORTABLE_DEPLOYMENT_GUIDE.md`, `build_portable_bundle.py`, `build_portable_bundle.bat`, `setup_portable.bat`, `config/*.template.env`, `README.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `HANDOFF.md`, `BACKUP_AND_DATA_PORTABILITY_RULES.md`, `config/CONFIG_GUIDE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Truoc moi portable build phai co backup artifact; manifest bundle phai ghi ro che do co/khong co live SQLite DB |
| Fallback | Neu khong muon mang live DB thi build voi che do `--without-sqlite-db` va chi mang portable seed backup/export |
| Model handoff note | Khi user noi chuyen may, deploy may khac, portable, clone workstation, model nen mo `PORTABLE_DEPLOYMENT_GUIDE.md` truoc |
| Status | active |

### R-20260514-FULL-NEW-MACHINE-INSTALL

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `config_rule`, `quality_rule`, `handoff_rule` |
| User request | Huong dan cai dat day du de khi cai tai may moi se co venv moi rieng biet va requirement day du de chay project |
| Canonical rule | May moi phai tao `venv` moi rieng, cai lai `requirements`, cai Playwright Chromium, tao `config/*.env` tu template, va kiem tra SQLite truoc khi run project |
| Why it matters | Dam bao moi may co moi truong doc lap, giam loi copy `venv` cu, va giu quy trinh cai dat lap lai duoc |
| Applies to | New-machine setup, portable deployment, workstation clone |
| Files updated | `FULL_INSTALLATION_GUIDE_NEW_MACHINE.md`, `README.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Sau setup nen check: Python, venv, requirements, Playwright, SQLite init, quality, API docs |
| Fallback | Neu `setup_portable.bat` that bai, chuyen sang cai thu cong bang lenh Python/pip/playwright/copy env template trong guide |
| Model handoff note | Khi user hoi cai tren may moi, mo `FULL_INSTALLATION_GUIDE_NEW_MACHINE.md` truoc roi moi dieu chinh theo tinh huong thuc te |
| Status | active |

### R-20260514-CORE-READ-ONLY

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `cost_rule`, `handoff_rule`, `quality_rule` |
| User request | Tranh viec doc lai qua nhieu, toi uu hoa chi phi, tranh lang phi tai nguyen; chi `read core`, khong verbose |
| Canonical rule | Moi phien lam viec chi duoc doc context cot loi can thiet cho task hien tai. Uu tien `targeted read`, tranh `broad reread`, tranh quet lai nhieu file neu checkpoint/schema/rule chua thay doi |
| Why it matters | Giam token cost, giam thoi gian doc lap, giam lap lai khong can thiet, va giu workflow gon hon |
| Applies to | Handoff, code exploration, doc tri thuc, SQL learning, portal workflow review |
| Files updated | `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Neu can doc rong hon binh thuong, nen co ly do ro rang nhu `schema changed`, `checkpoint changed`, `new rule added`, hoac `task crossed domain boundary` |
| Fallback | Neu chua du context, doc them theo tung file core nho nhat thay vi mo rong mot lan toan bo |
| Model handoff note | Khi tiep quan, doc `README.md`, `HANDOFF.md`, va file domain gan nhat voi task truoc; chi mo them file khac neu thieu thong tin thuc su |
| Status | active |

### R-20260514-SQL-PRACTICE-STEP-03

| Field | Value |
|---|---|
| Date | 2026-05-14 |
| Category | `business_rule`, `data_rule`, `handoff_rule` |
| User request | Tiep tuc sau `SQL Step 02` de hoc them `WHERE` nhieu dieu kien, `AND/OR`, va `GROUP BY + HAVING` |
| Canonical rule | `SQL Step 03` phai day tren DB hien tai, uu tien query chac chan co ket qua that; neu gap rui ro so khop Unicode/co dau thi uu tien vi du ASCII on dinh va ghi chu ly do |
| Why it matters | Giup user hoc SQL nang cao hon ma van bam sat du lieu that va tranh query dep nhung ket qua khong on dinh |
| Applies to | SQL learning docs, DB Browser practice, handoff cho model khac |
| Files updated | `SQL_PRACTICE_STEP_03_CURRENT_DB.md`, `README.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_PROGRESS_AND_NEXT_STEPS.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Neu du lieu scrape detail xuat hien, can mo rong bai hoc sang `facts/cells/views` thay vi chi root/profile |
| Fallback | Neu query co dau cho ket qua khong on dinh, doi sang `ma_so_dn`, `portal_ma_noi_bo`, hoac keyword ASCII de day logic SQL truoc |
| Model handoff note | Khi user noi `continue SQL`, mo file step moi nhat trong chuoi `SQL_PRACTICE_STEP_*` thay vi doc lai toan bo bo tai lieu SQL |
| Status | active |

### R-20260515-ENTERPRISE-HISTORY-VIOLATION-FIELD

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `business_rule`, `portal_ui_rule`, `data_rule` |
| User request | Nho co 1 truong trong phan dau tien ten la `Lich su vi pham` |
| Canonical rule | Trong branch `enterprise_information` cua trang chi tiet doanh nghiep, field `Lich su vi pham` / `Lá»‹ch sá»­ vi pháº¡m` la field uu tien. Neu portal chi hien label, hien theo layout row, hoac value tam thoi rong, parser van phai giu dau vet field nay thay vi bo qua |
| Why it matters | Day la field nghiep vu de user quan tam, neu bo sot thi branch thong tin doanh nghiep se khong phan anh dung trang detail |
| Applies to | Detail scrape parser, enterprise field extraction, model handoff, portal architecture knowledge |
| Files updated | `portal_bulk_lookup_worker.py`, `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi review 1 ho so detail that, nen kiem tra field nay co duoc scrape vao branch `enterprise_information` hay khong |
| Fallback | Neu chi bat duoc label ma chua bat duoc value, van ghi field voi dau vet label va de value rong de tranh mat ngu canh |
| Model handoff note | Khi user nhac den `Lich su vi pham`, hieu no la `field` thuoc branch `enterprise_information`, khong phai mot bang danh sach doc lap |
| Status | active |

### R-20260515-ENTERPRISE-HISTORY-VIOLATION-LIVE-STATUS

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `business_rule`, `data_rule`, `portal_ui_rule` |
| User request | `Lich su vi pham` se luon duoc update tinh trang |
| Canonical rule | Field `Lich su vi pham` / `Lá»‹ch sá»­ vi pháº¡m` la field trang thai dong trong branch `enterprise_information`. Moi lan scrape detail phai cap nhat gia tri moi nhat cua field nay vao lop canonical hien hanh, dong thoi van giu trace/checkpoint/raw theo tung lan chay |
| Why it matters | Day la field nghiep vu co the thay doi theo thoi gian; neu xem no la field tinh thi du lieu quan tri se lech hien trang portal |
| Applies to | Detail scrape parser, enterprise_information branch, facts layer, trace/history review |
| Files updated | `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi rerun 1 BHS, can doi chieu field nay giua lan scrape truoc va lan scrape sau neu co thay doi |
| Fallback | Neu field tam thoi rong hoac portal chua tra gia tri, van giu dau vet label va danh dau la trang thai chua xac nhan trong lan scrape do |
| Model handoff note | Khi nhin `Lich su vi pham`, mac dinh hieu day la field can refresh theo thoi gian, khong phai gia tri once-only |
| Status | active |

### R-20260515-VIEW-HIERARCHY-EXPLAINER

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `data_rule`, `handoff_rule`, `business_rule` |
| User request | Muon them tieng Viet va chi dan cha-con cho `v_bhs_roots`, `v_bhs_detail_tree`, `v_bhs_detail_fields`, `v_bhs_detail_table_rows`, `v_bhs_query_facts`, `v_bhs_query_table_cells` vi chua hieu |
| Canonical rule | Cac `view` chinh cua BHS phai duoc giai thich bang tieng Viet de hieu, kem `grain` va quan he `cha / con / cung cap`, de user phan biet ro root list, detail tree, field layer, row layer, facts layer, va cells layer |
| Why it matters | Neu chi ghi ten ky thuat `view` thi user rat de nham giua danh sach root, cay detail, field/value, row/table, va lop query |
| Applies to | Guide doc SQLite, DB Browser review, SQL learning, handoff cho model khac |
| Files updated | `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khong co checkpoint runtime rieng; day la rule giai thich va handoff |
| Fallback | Neu user chi can rat nhanh, uu tien giai thich theo thu tu `root -> tree -> fields/rows -> facts/cells` |
| Model handoff note | Khi user hoi `view nay la gi`, uu tien tra loi theo 3 lop: `tieng Viet de hieu`, `grain`, `cha-con/cung cap` |
| Status | active |

### R-20260515-VIEW-INPUT-OUTPUT-EXPLAINER

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `data_rule`, `handoff_rule`, `business_rule` |
| User request | Muon bang `view -> input lay tu dau -> output do sang dau` co chu thich ro |
| Canonical rule | Moi `view` chinh trong lop BHS nen co giai thich theo luong `input source table -> output view row -> dung khi nao`, kem `grain` va quan he `cha / con / cung cap` |
| Why it matters | Giup user hieu view khong tu sinh ra du lieu, ma luon doc tu 1 hay nhieu `table` nguon va phuc vu 1 muc dich review/query cu the |
| Applies to | SQLite guide, DB Browser review, SQL learning, handoff cho model khac |
| Files updated | `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khong co checkpoint runtime rieng; day la lop giai thich / huong dan |
| Fallback | Neu can giai thich nhanh, uu tien format `input table -> output view -> use case` |
| Model handoff note | Khi user hoi ve 1 `view`, mac dinh tra loi theo thu tu: `lay tu table nao`, `tra ra row gi`, `mo khi nao` |
| Status | active |

### R-20260515-TABLE-VIEW-SQL-EXPLAINER

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `data_rule`, `business_rule`, `handoff_rule` |
| User request | Muon bang `table goc -> view con -> vi du cau SQL nen dung` |
| Canonical rule | Khi user hoc DB Browser/SQL trong project nay, nen co bang dan duong tu `table goc` sang `view con`, kem 1 cau SQL mau de user biet mo view nao va query theo kieu nao |
| Why it matters | Giup user khong bi lac giua tang `table` va tang `view`, dong thoi hoc SQL theo dung doi tuong nghiep vu cua project |
| Applies to | SQLite learning guide, DB Browser review, SQL handoff, onboarding model khac |
| Files updated | `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khong co checkpoint runtime rieng; day la lop huong dan doc/query |
| Fallback | Neu detail views chua co row, van giu cau SQL mau nhung ghi ro la se phat huy sau khi run detail thanh cong |
| Model handoff note | Khi user hoi `nen query gi`, uu tien dua ra `view` truoc, sau do moi dua `SQL` thay vi day vao table goc neu da co view query-friendly |
| Status | active |

### R-20260515-TWO-PHASE-OPERATING-MODEL

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `business_rule`, `data_rule`, `handoff_rule` |
| User request | Muon chia nghiep vu thanh 2 phase lon: `Phase lay thong tin (moi nhat)` va `Phase trinh ho so (submit online) -> approval -> automatically write noi tiep vao 1` |
| Canonical rule | User-facing flow cua project duoc chia thanh 2 phase lon: `Phase 1 = Lay thong tin (moi nhat)` va `Phase 2 = Trinh ho so online`. `Phase 1` giu latest read model; `Phase 2` thuc hien create/delete/submit/approval/verify tren portal; sau moi thay doi thanh cong, ket qua phai auto write-back/refresh ve `Phase 1` |
| Why it matters | Giup user van hanh theo 2 muc tieu ro rang: mot phase de doc/giu trang thai moi nhat, mot phase de thay doi/submit tren portal va dong bo lai |
| Applies to | Playbook nghiep vu, phase guide, handoff, future submit workflow, governance rules |
| Files updated | `BUSINESS_OPERATION_PLAYBOOK.md`, `MASTER_PLAN_AND_STANDARD_FLOW.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Phase 1 can co checkpoint scrape/write; Phase 2 can co checkpoint create/delete/approval/submit/verify/write-back |
| Fallback | Neu Phase 2 chua san sang, van co the tiep tuc hoan thien va review Phase 1 doc lap; khong duoc cap nhat tay latest state ma bo qua trace |
| Model handoff note | Khi user noi `phase 1` mac dinh hieu la latest information capture; khi user noi `phase 2` mac dinh hieu la submit/change workflow co approval va write-back |
| Status | active |

### R-20260515-APPEND-UPSERT-BILINGUAL-RULE

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `data_rule`, `handoff_rule`, `business_rule` |
| User request | Dam bao viec ghi noi tiep du lieu doanh nghiep, can giai thich thuat ngu SQL song ngu va uu tien hien thi English trong ngoac de doc khi loi |
| Canonical rule | Trong project nay phai tach 2 lop ro rang: `ghi noi tiep (append-only insert)` cho lich su thao tac va `trang thai moi nhat (upsert current state)` cho doanh nghiep hien hanh. Khi giai thich cho user, hien thi dang `tieng Viet (English version)` hoac chen English trong ngoac |
| Why it matters | Giup user khong nham giua lich su va current state; giup doc duoc khi text tieng Viet gay kho hieu hoac can doi chieu khi loi |
| Applies to | SQLite design, review query, docs song ngu, future submit/write-back flow |
| Files updated | `SQL_BILINGUAL_LEARNING_GLOSSARY.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi run quan trong phai cho thay duoc current state va append history bang count hoac action lineage |
| Fallback | Neu khong biet nen dung `append` hay `upsert`, mac dinh: log/history/checkpoint = `append`; company/profile latest = `upsert` |
| Model handoff note | Khi user noi `ghi noi tiep`, uu tien dien giai: `history = append`, `latest state = upsert`; tranh dung 1 tu mo ho duy nhat |
| Status | active |

### R-20260515-HTML-TABLE-PRIMARY-DEDUP

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `portal_ui_rule`, `data_rule`, `quality_rule` |
| User request | Lam sach trung lap detail scrape, uu tien `html table` va giam `layout fallback` |
| Canonical rule | Trong detail scrape parser, `html table` la `primary source`. Neu section da co `html table` thi khong them `layout fallback`. Neu section chi co empty-state/message thi `panel fallback` la `secondary source` va khong can them `layout fallback` nua |
| Why it matters | Giam row/cell nhieu, tranh ghi trung heading/message, giu data sach hon de query SQL va review DB Browser |
| Applies to | `portal_bulk_lookup_worker.py`, runtime `results.jsonl`, `company_portal_detail_facts`, `company_portal_table_cells` |
| Files updated | `portal_bulk_lookup_worker.py`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Sau khi sua parser phai so sanh runtime truoc/sau bang `detail_tree_nodes`, `detail_leaf_nodes`, va kiem tra `portal_sections` cua run moi |
| Fallback | Neu portal section khong co `html table` that thi van duoc dung `panel fallback` hoac `layout fallback` de khong mat du lieu |
| Model handoff note | Khi debug section table, uu tien doc `table_source`: `html_table` > `panel_fallback` > `layout_fallback` |
| Status | active |

### R-20260515-BHS-MSDN-THEN-BHS-YY

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `business_rule`, `data_rule`, `handoff_rule` |
| User request | Muon cau truc khoi tao theo `BHS_MSDN -> BHS_YY -> roi moi den cac thong tin`; neu trung MSDN thi dua tiep vao BHS nay |
| Canonical rule | `root_ref` cua doanh nghiep = `BHS_<MSDN>`. Ben duoi root co 1 nhanh nam khoi tao = `BHS_<YY>`. Toan bo detail scrape / portal action / checkpoint moi phai nam duoi `bia_ho_so/BHS_<MSDN>/BHS_<YY>/...` |
| Why it matters | Giup gom toan bo lan chay cua cung 1 doanh nghiep vao 1 BHS goc, de xoa/giam tai va phan loai de hon; dong thoi van co nhanh nam khoi tao de user nhin nhanh |
| Applies to | `portal_bulk_lookup_worker.py`, `sqlite_store.py`, `purge_bhs.py`, CSV outputs, lineage paths |
| Files updated | `portal_bulk_lookup_worker.py`, `sqlite_store.py`, `purge_bhs.py`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Sau khi run phai thay duoc: `root_ref = BHS_<MSDN>`, `bhs_year_code = BHS_<YY>`, `lineage_path = bia_ho_so/BHS_<MSDN>/BHS_<YY>/...` |
| Fallback | Du lieu lich su cu co the van con `root_ref` format cu; khong xoa ngay. Tu run moi tro di ap dung format moi, va co the migration sau neu can dong bo lich su |
| Model handoff note | Khi user noi `BHS`, mac dinh hieu 2 tang: `BHS_<MSDN>` la root cha, `BHS_<YY>` la branch nam khoi tao ben duoi |
| Status | active |

### R-20260515-DELTA-SCRAPE-APPEND-HISTORY

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `data_rule`, `business_rule`, `handoff_rule` |
| User request | Ve nguyen tac scrape chi can lay thong tin moi append, nhung khi lay thong tin append thi phai luu dong lich su nhu the nao |
| Canonical rule | Sau moi lan scrape, he thong phai tach `current state` va `append history`. Neu du lieu khong doi thi chi update `last_seen_at`/current state. Neu co field moi, row moi, hoac gia tri thay doi thi moi append 1 dong `business history` vao `enterprise_history_logs` |
| Why it matters | Tranh lap toan bo du lieu moi lan scrape, giam tai DB, nhung van giu duoc day du dau vet thay doi cua doanh nghiep |
| Applies to | Scrape phase, SQLite storage design, future history mapping, reporting/query layer |
| Files updated | `SQL_BILINGUAL_LEARNING_GLOSSARY.md`, `COMMENT_GUIDE_AND_STORAGE_MAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi run can phan biet ro `technical log` va `business history append`; khi can review phai biet thay doi nao la do click/process, thay doi nao la do du lieu doanh nghiep |
| Fallback | Neu chua co delta comparator day du, tam thoi van co the giu full current state + technical logs; nhung khi implement business history thi khong duoc append lai toan bo profile moi lan |
| Model handoff note | `portal_action_logs` = technical history; `enterprise_history_logs` = business append history. Khi user noi `append`, uu tien hieu la chi ghi phan chenh lech moi |
| Status | active |

### R-20260515-PORTAL-SCRAPE-LANE-SPLIT-FROM-SQLITE-SYNC

| Field | Value |
|---|---|
| Date | 2026-05-15 |
| Category | `workflow_rule`, `data_rule`, `handoff_rule` |
| User request | Muon tach phan cap nhat du lieu tren portal vao SQLite doc lap, de khong can luc nao cung chay portal |
| Canonical rule | Phase scrape phai ho tro 2 lane doc lap: `portal scrape lane` va `SQLite sync lane`. `portal_bulk_lookup_worker.py --skip-sqlite-write` chi scrape portal va luu `results.jsonl`/runtime artifacts. `sync_portal_results_to_sqlite.py` doc runtime do de ghi/replay vao SQLite sau. Moi `run_dir` phai co `run_manifest.json` + `RUN_INDEX.md` + `sqlite_sync_summary.json` + `sqlite_sync_history.jsonl` de biet raw nao da co, file nao sync-ready, va sync SQLite lan cuoi ra sao |
| Why it matters | Giam phu thuoc vao portal, cho phep replay/import lai du lieu da scrape, de debug/sync mÆ°á»£t hÆ¡n va tranh phai login portal moi lan cap nhat SQLite |
| Applies to | `portal_bulk_lookup_worker.py`, `sync_portal_results_to_sqlite.py`, runtime `results.jsonl`, batch/offline operating flow |
| Files updated | `portal_bulk_lookup_worker.py`, `sync_portal_results_to_sqlite.py`, `runtime_manifest.py`, `run_sqlite_sync_from_runtime.bat`, `README.md`, `HANDOFF.md`, `PROJECT_PROGRESS_AND_NEXT_STEPS.md`, `build_portable_bundle.py`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Runtime scrape-only phai danh dau `sqlite_write_status = skipped_offline_sync`; offline sync phai tra ve `sqlite_written/sqlite_failed` ro rang |
| Fallback | Neu can van hanh don gian, van duoc dung inline mode cu: scrape xong ghi SQLite ngay trong cung worker |
| Model handoff note | Uu tien giu `results.jsonl` lam raw replay source. Khi can doi soat lai SQLite, replay tu runtime nay truoc khi mo portal lai |
| Status | active |

---

ENTERPRISE-EXPORT-CANONICAL-LABEL-CLEANUP

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `data_quality_rule`, `scrape_rule`, `handoff_rule` |
| User request | User thay enterprise `CHAU LAN` bi lay nham ghi chu thanh header export va nghi truong nguoi dai dien theo phap luat bi miss |
| Canonical rule | Truoc khi mot `field_label` cua `enterprise_information` duoc ghi vao SQLite hoac duoc dung lam header user-facing Excel, he thong phai chay canonical cleanup. `Punctuation-only label` nhu `.` khong duoc di thang ra export; neu context khop nhom nguoi dai dien thi phai map vao truong chuan `Thong tin Nguoi dai dien phap luat`. `Audit-note label` hoac `audit-note suffix` nhu text doi chieu/ghi chu portal khong duoc phep tro thanh header export va khong duoc chen vao gia tri field nghiep vu sau cung |
| Why it matters | Giu du lieu doanh nghiep sach, tranh user thay cot rac, tranh miss truong nguoi dai dien, va giu workbook on dinh de filter/sort hoc SQL |
| Applies to | `portal_bulk_lookup_worker.py`, `export_enterprise_only_data.py`, SQLite `company_portal_detail_facts`, enterprise-only Excel export |
| Files updated | `portal_bulk_lookup_worker.py`, `export_enterprise_only_data.py`, `README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi phat hien label can cleanup, phai co hanh vi xac dinh ro: map ve canonical label hoac bo qua; khong duoc silently dua label rac ra workbook cuoi |
| Fallback | Neu portal doi layout va khong xac dinh duoc context, uu tien bo qua label rac thay vi tao header sai; sau do review lai runtime/raw trace de cap nhat rule |
| Model handoff note | Khi user bao `header la ghi chu` hoac `truong doanh nghiep bi miss`, can kiem tra `enterprise_information` va pipeline canonical cleanup truoc khi nghi do portal mat du lieu |
| Status | active |

---

SQLITE-TWO-STORAGE-MODES-CURRENT-STATE-AND-APPEND

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `sqlite_rule`, `storage_rule`, `workflow_rule`, `handoff_rule` |
| User request | User muon SQLite co 2 mode: `current_state` = lay trang thai moi nhat va don het du lieu cu; `append` = giu lich su, nhung van uu tien text/row gon nhe |
| Canonical rule | SQLite phai ho tro 2 `storage mode` cho lane lookup portal. `append` = giu toan bo lookup history lien quan den doanh nghiep, bao gom `portal_actions`, `company_portal_detail_facts`, `company_portal_table_cells`, `enterprise_history_logs`. `current_state` = sau khi ghi thanh cong snapshot moi, he thong phai don lookup snapshot cu cua chinh doanh nghiep do, chi giu snapshot moi nhat + trace/checkpoint cua lan moi nhat de DB nhe va van kiểm tra duoc |
| Why it matters | Cho phep user chon giua DB nhe de van hanh nhanh va DB lich su de doi chieu; khong can luu du lieu qua nhieu neu chi can text/row moi nhat |
| Applies to | `sqlite_store.py`, `portal_bulk_lookup_worker.py`, `sync_portal_results_to_sqlite.py`, `runtime_manifest.py`, `config/sqlite.env`, `config/sqlite.template.env`, `config/CONFIG_GUIDE.md`, `README.md` |
| Files updated | `sqlite_store.py`, `portal_bulk_lookup_worker.py`, `sync_portal_results_to_sqlite.py`, `runtime_manifest.py`, `config/sqlite.env`, `config/sqlite.template.env`, `config/CONFIG_GUIDE.md`, `README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi run phai ghi ro `sqlite_storage_mode`; `current_state` phai tra ve prune summary de biet da xoa bao nhieu lookup snapshot cu cua doanh nghiep |
| Fallback | Neu chua chac can xoa lich su, de `SQLITE_WRITE_MODE=append`. Khi can DB nhe thi doi sang `current_state` bang env hoac CLI ma khong can sua code |
| Model handoff note | Dung `sqlite_write_mode` de biet lane inline/deferred; dung `sqlite_storage_mode` de biet DB dang chay `append` hay `current_state` |
| Status | active |

---

EXPORT-PHASE-SEPARATION-AND-NEED-REVIEW-CURRENT-STATE

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `phase_rule`, `current_state_rule`, `handoff_rule` |
| User request | User muon tach phase export thanh phase rieng, co knowledge/user guide rieng, va cot `COT THEO DOI (NEED REVIEW)` phai luon bam theo `current state` |
| Canonical rule | Export workbook la 1 phase rieng, khong tron voi phase scrape portal hay phase submit portal. Tai lieu phase nay phai neo trong `PHASE_EXPORT_FILE_GUIDE.md` theo flow `SQLite -> cleanup -> workbook`. Trong moi workbook user-facing, cot `COT THEO DOI (NEED REVIEW)` phai chi tinh tu `current state` moi nhat cua doanh nghiep, khong duoc dem theo append history cu. Summary nay chi gom `warning`, `violation`, `revocation` cua snapshot moi nhat |
| Why it matters | Giup user khong nham giua du lieu lich su va tinh trang hien hanh, giu workbook gon, de review, va de model khac tiep quan dung phase nhanh hon |
| Applies to | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `HANDOFF.md`, user-facing workbook trong `export_files/` |
| Files updated | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan export phai cho thay `export_mode`, `run_ref` (neu co), workbook output path, va bang chung rang `NEED REVIEW` dang doc tu current-state lane |
| Fallback | Neu current-state lane chua du du lieu cho 1 doanh nghiep, workbook duoc phep hien `OK` hoac `0` tam thoi, nhung phai log ro doanh nghiep do can re-sync truoc khi dung de quyet dinh nghiep vu |
| Model handoff note | Khi user bao `need review`, uu tien kiem tra `load_latest_actions_for_company_ids()`, `count_sheet_issues()`, `merge_review_counts()`, va `build_need_review_summary()` truoc khi xem den format workbook |
| Status | active |

---

USER-FACING-BILINGUAL-LABELS-VI-EN

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `ux_rule`, `export_rule`, `documentation_rule`, `handoff_rule` |
| User request | User muon sau nhan tieng Viet phai co English version trong dau ngoac de neu loi font/header thi van hieu duoc y nghia |
| Canonical rule | Moi `header`, `review summary`, va `system message` user-facing do project tao ra phai uu tien dang `Tieng Viet (English)`. Key ky thuat/noi bo trong code, SQLite, log, va join logic van giu on dinh theo key chuan; bilingual layer duoc ap vao lop user-facing de khong vo pipeline. `Sheet tab` Excel co the giu ten ngan gon de tranh vuot gioi han ten sheet |
| Why it matters | Giam rui ro do encoding/font, giup user hoc thuat ngu va van hieu workbook khi co loi hien thi, dong thoi khong lam roi logic ky thuat ben duoi |
| Applies to | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `HANDOFF.md`, user-facing workbook trong `export_files/` |
| Files updated | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan export can cho thay workbook path va sample header/song ngu trong preview hoac verification |
| Fallback | Neu co field moi chua co English gloss, tam thoi giu label goc va them vao backlog mapping song ngu; khong sua key noi bo theo cam tinh |
| Model handoff note | Khi them cot moi vao export, phai cap nhat `USER_FACING_LABELS` hoac co gloss song ngu tuong duong truoc khi chot workbook user-facing |
| Status | active |

---

EXPORT-BILINGUAL-REVIEW-TABS-AND-EXTENSION-SELECTOR

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `ux_rule`, `documentation_rule`, `handoff_rule` |
| User request | `CB` can co English version trong ngoac va cac nhom `canh bao`, `vi pham`, `thu hoi` can song ngu; viec xuat file phai cho user chon theo extension de phuc vu Power BI, bao cao, mindmap, canvas |
| Canonical rule | Lop user-facing cua export phase phai giu song ngu cho 3 nhom review chinh: `Canh bao (Warning)`, `Vi pham (Violation)`, `Thu hoi (Revocation)`. Dieu nay ap dung cho `sheet tab` chinh va cac cot chi tiet nhu `CB (Warning)`, `VP (Violation)`, `REVO (Revocation)`. Export suite phai nhan format theo ten hoac extension, vi du `xlsx` hoac `.xlsx`, de user chon output linh hoat |
| Why it matters | Giup user doc workbook de hon, giam nham lan khi chia se cho model/tool khac, va lam lane export than thien hon cho Excel, Power BI, doc, image, va cac cong cu trinh bay/phan tich |
| Applies to | `export_enterprise_only_data.py`, `apply_excel_filters.py`, `export_office_bundle.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `README.md`, `HANDOFF.md` |
| Files updated | `export_enterprise_only_data.py`, `apply_excel_filters.py`, `export_office_bundle.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan export can log `requested_formats`, `normalized_formats`, `sheet_names`, `output_path`, va sample header/summary cua workbook moi |
| Fallback | Neu user chi chon 1 format phu nhu `csv` hoac `png`, van duoc phep sinh `xlsx` goc noi bo lam base, nhung chi coi file user yeu cau la dau ra chinh |
| Model handoff note | Neu user noi `chon extension`, uu tien sua `parse_formats()` thay vi doi ten key noi bo; neu user noi `CB/VP/REVO`, kiem tra cot detail code, summary, va ten sheet review cung luc |
| Status | active |

---

EXPORT-USER-SELECTS-FORMAT-NO-MASS-DEFAULT

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `ux_rule`, `handoff_rule` |
| User request | Loai file xuat do user quyet dinh, khong phai xuat hang loat mac dinh |
| Canonical rule | Lane export chi duoc sinh dung format user chon. `all` khong duoc coi la mac dinh; chi duoc dung khi user noi ro muon xuat full bundle. Neu user khong chi dinh gi, safe default la `.xlsx` duy nhat |
| Why it matters | Tranh tao du file du thua, giam dung luong, giam roi thu muc export, va phu hop voi workflow chon dung dinh dang cho tung muc dich |
| Applies to | `export_office_bundle.py`, `export_files/run_export_files.bat`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `README.md`, `HANDOFF.md` |
| Files updated | `export_office_bundle.py`, `export_files/run_export_files.bat`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan export phai log `requested_formats`, `normalized_formats`, va ghi ro co dung che do `all` hay khong |
| Fallback | Neu user khong dua format, chi xuat `.xlsx` de user review truoc; khong tu dong sinh `csv/docx/png` |
| Model handoff note | Khi user noi `xuat file`, can hoi/nhan format mong muon neu chua ro, hoac safe default `.xlsx` duy nhat; khong duoc tu suy ra `all` |
| Status | active |

---

EXPORT-BILINGUAL-HEADER-NORMALIZATION-PRESERVE-D

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `data_quality_rule`, `handoff_rule` |
| User request | Muon chuan hoa not toan bo header export con lai sang cung mot style song ngu thong nhat de phong truong hop loi tieng Viet |
| Canonical rule | User-facing export header phai theo mot style thong nhat `Tieng Viet (English)`. Lop normalize key dung de map header song ngu khong duoc lam roi ky tu `đ`; phai normalize theo huong `đ -> d` de cac truong nhu `thay doi` van map dung sang English version |
| Why it matters | Neu normalize sai ky tu `đ`, mot so header se bi rot khoi lop song ngu du mapping da co san, gay mat dong bo giua cac sheet va kho hieu khi loi font/encoding |
| Applies to | `export_enterprise_only_data.py`, workbook user-facing, phase export verification, handoff tai lieu |
| Files updated | `export_enterprise_only_data.py`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan review export header, co the quet nhanh danh sach cot user-facing va bao cao cot nao chua co English trong ngoac |
| Fallback | Neu gap 1 header moi van chua map, bo sung alias key vao `USER_FACING_LABELS` nhung khong duoc sua tay workbook da xuat |
| Model handoff note | Neu thay mot vai cot bi rot khoi song ngu trong khi nhung cot khac van dung, uu tien kiem tra `norm_key()` truoc khi nghi do portal doi field |
| Status | active |

---

EXPORT-BAT-MENU-SUPPORTED-FORMATS

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `ux_rule`, `handoff_rule` |
| User request | User khong co thong tin ve file xuat, muon khi run file `.bat` thi thay duoc danh sach file co the xuat de chon |
| Canonical rule | `run_export_files.bat` phai hoat dong nhu menu huong dan: liet ke cac dinh dang exporter hien dang ho tro, giai thich ngan muc dich su dung, va cho user chon bang so hoac tu nhap extension. He thong phai noi ro day khong phai moi extension bat ky deu duoc xuat |
| Why it matters | Giup user khong can nho cu phap command, khong can nho ten file output, va tranh hieu nham rang exporter da ho tro moi dinh dang |
| Applies to | `export_files/run_export_files.bat`, `export_files/README.md`, `PHASE_EXPORT_FILE_GUIDE.md`, `HANDOFF.md` |
| Files updated | `export_files/run_export_files.bat`, `export_files/README.md`, `PHASE_EXPORT_FILE_GUIDE.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi export, log van phai giu `requested_formats` va `normalized_formats`; menu `.bat` chi la lop dieu huong user-facing |
| Fallback | Neu user khong nhap gi, mac dinh `.xlsx`; neu nhap custom khong hop le thi exporter Python se bao loi ro rang |
| Model handoff note | Khi user hoi `co xuat duoc file nay khong`, uu tien check `VALID_FORMATS` truoc; khong duoc tra loi la ho tro moi extension neu chua implement |
| Status | active |

---

EXPORT-OVERVIEW-TWO-ROW-HEADER-FREEZE-AND-COMPACT-SUMMARY

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `ux_rule`, `workbook_rule`, `handoff_rule` |
| User request | Muon sheet Excel tong quan bo cum `Can xem lai` trong moi cell, gom 3 cot chi tiet vao 1 nhom header, freeze den `Ten doanh nghiep viet tat`, font gon hon, va giu format nguoi dung |
| Canonical rule | Sheet `01_Ho_so_doanh_nghiep` phai dung `2 dong header`: dong 1 la nhom header, dong 2 la header de filter/sort. Nhom `Theo doi chi tiet (Detailed review)` gom 3 cot con `Warning / Violation / Revocation`. Freeze pane cua sheet tong quan phai la `H3` de giu cot `A` den `Ten doanh nghiep viet tat (Short name)`. Trong cot `COT THEO DOI (NEED REVIEW)`, khong lap lai `Can xem lai (Need review)` trong tung cell; giu cell gon, uu tien summary count va `OK` khi sach |
| Why it matters | Giup file tong quan gon hon, de loc/sort hon, nhin duoc ten doanh nghiep khi cuon ngang, va tranh summary bi lap du text khong can thiet |
| Applies to | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `apply_excel_filters.py`, user-facing workbook xuat tu `export_files/` |
| Files updated | `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi verify workbook, can kiem tra `filter_ref`, `freeze_ref`, `merged header ranges`, va sample row summary de chac chan layout moi dung |
| Fallback | Neu layout 2 dong header gay loi filter, uu tien giu dong 2 lam header filter va row 1 lam group row; khong duoc quay lai chen dong trong hay pha grouped format |
| Model handoff note | Neu user bao sai link/sai filter sau khi doi header 2 tang, uu tien kiem tra `ENTERPRISE_HEADER_ROW`, `ENTERPRISE_DATA_START_ROW`, va hyperlink mapping cua sheet tong quan |
| Status | active |

---

EXPORT-SELECTED-FORMAT-ONLY-WITH-TEMP-XLSX-CLEANUP

| Field | Value |
|---|---|
| Date | 2026-05-16 |
| Category | `export_rule`, `cleanup_rule`, `ux_rule`, `handoff_rule` |
| User request | Neu user chi chon 1 format thi khong muon bi sinh them file du; dong thoi khi xuat lai vao cung cho thi phai cap nhat file cu theo `append` |
| Canonical rule | Export suite duoc phep dung `.xlsx` lam base ky thuat tam thoi cho `csv/docx/png`, nhung neu user khong chon `.xlsx` thi khong giu lai file `.xlsx` trong thu muc xuat. Thu muc `-csv` va `-png` phai duoc don truoc khi ghi lai de tranh file cu bi sot. O `append`, neu file dich khong bi khoa thi exporter cap nhat lai cung duong dan cu; neu bi khoa thi fallback sang sibling file an toan |
| Why it matters | Giu thu muc xuat gon, dung voi format user chon, va tranh stale files khi xuat lai nhieu lan |
| Applies to | `export_office_bundle.py`, `export_files/run_export_files.bat`, `export_files/README.md`, `PHASE_EXPORT_FILE_GUIDE.md`, `HANDOFF.md` |
| Files updated | `export_office_bundle.py`, `export_files/run_export_files.bat`, `export_files/README.md`, `PHASE_EXPORT_FILE_GUIDE.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan export can ghi `requested_formats`, `base_xlsx_retained`, va output path cua tung format duoc giu lai |
| Fallback | Neu file dich dang bi khoa, giu fallback sibling nhu hien tai thay vi fail hard |
| Model handoff note | Khi user bao `chi muon csv/docx/png`, uu tien kiem tra `base_xlsx_retained = false` va dam bao khong con file `.xlsx` du sau export |
| Status | active |

---

BACKUP-CADENCE-WEEKLY-MONTHLY-QUARTERLY

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `backup_rule`, `retention_rule`, `handoff_rule` |
| User request | Nho rule backup du lieu thuong xuyen theo chu ky hang tuan, hang thang, hang quy |
| Canonical rule | Backup clean-data cua project khong duoc chi dung o muc ad-hoc. He thong phai duy tri it nhat 3 chu ky: `weekly`, `monthly`, `quarterly`, trong do uu tien du lieu nghiep vu + history log, khong lay file binary vao goi migration mac dinh |
| Why it matters | Giu kha nang rollback, doi soat, migration, va chuyen doi he thong ma khong phu thuoc vao portal hay file binary |
| Applies to | `BACKUP_AND_DATA_PORTABILITY_RULES.md`, `README.md`, `HANDOFF.md`, `run_sqlite_backup.bat`, `backup_sqlite.py` |
| Files updated | `BACKUP_AND_DATA_PORTABILITY_RULES.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi backup job can ghi `backup_cadence`, `exported_at`, `schema_version`, row count, va output package path |
| Fallback | Neu chua tu dong hoa du chu ky, toi thieu phai giu rule van hanh tay co trace log ro `weekly/monthly/quarterly` cho den khi co scheduler |
| Model handoff note | Khi user nhac backup, mac dinh hieu la backup sach `data-only` + history log va phai nho ca moc `hang tuan / hang thang / hang quy` |
| Status | active |

---

EXPORT-ATTENTION-ROW-HIGHLIGHT-FOR-CB-VP-THU-HOI

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `excel_rule`, `review_rule`, `handoff_rule` |
| User request | Trong workbook Excel, dong nao co xuat hien CB, VP, hoac Thu hoi thi can to do ca dong de user nhin thay ngay |
| Canonical rule | O phase export workbook, neu enterprise overview row cho thay `Warning / Violation / Revocation` o latest `current state` thi to mau do nhat ca dong. Cot `NEED REVIEW` van giu logic tong hop rieng, nhung them 1 lop visual row-level de review nhanh |
| Why it matters | Giup user loc mat nhanh ho so can chu y truoc khi vao tung sheet chi tiet warning/violation/revocation |
| Applies to | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `HANDOFF.md` |
| Files updated | `apply_excel_filters.py`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi ban export verify can kiem tra it nhat 1 row co issue va 1 row khong issue de xac nhan mau row-level da ap dung dung latest current state |
| Fallback | Neu row-level highlight gay xung dot voi format khac, uu tien giu `NEED REVIEW` logic dung truoc, sau do dieu chinh sac do/opacity cua row fill thay vi bo visual warning |
| Model handoff note | Khong duoc tinh row highlight tu append history cu. Uu tien current state, sau do moi xet den code Warning/Violation/Revocation tren row tong quan |
| Status | active |

---

EXPORT-BUSINESS-SORT-BY-REVIEW-AND-STATUS-GROUPS

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `sorting_rule`, `review_rule`, `handoff_rule` |
| User request | Muon co logic sap xep theo nhom de cac ho so tuong tu nam gan nhau, vi du theo trang thai doanh nghiep, trang thai hau kiem, cot theo doi |
| Canonical rule | User-facing export khong duoc chi sap xep theo `MSDN`. Sheet tong quan phai co `business sort` theo thu tu: `trang thai khoa -> trang thai hau kiem -> trang thai doanh nghiep -> ten/MSDN`. Sau do cac sheet chi tiet phai bam theo cung thu tu doanh nghiep de user chuyen sheet van giu duoc context |
| Why it matters | Giam cam giac roi, de review theo nhom nghiep vu, va giup warning/violation/status-history cua cung cum doanh nghiep de doi chieu hon |
| Applies to | `export_enterprise_only_data.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `HANDOFF.md` |
| Files updated | `export_enterprise_only_data.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export can kiem tra it nhat 1 cum `co issue` o dau workbook va 1 cum `OK` o sau workbook; cac sheet chi tiet phai co doanh nghiep dau trang khop voi group order cua sheet tong quan |
| Fallback | Neu user muon thu tu khac, chi doi `business sort key` trong phase build data; khong sua tay file `.xlsx` vi se vo tinh nhat quan giua cac format export |
| Model handoff note | Uu tien sap xep o `export_enterprise_only_data.py` de csv/docx/png/xlsx cung huong chung 1 thu tu, thay vi sap xep rieng trong Excel post-process |
| Status | active |

---

EXPORT-USER-CONFIG-FOLDER-FOR-SORTING-NAMING-EXCEL-BEHAVIOR

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `config_rule`, `export_rule`, `handoff_rule` |
| User request | Muon co file config trong mot folder doc lap de user co the tuy chinh sort order, output dir, naming convention, va cach xu ly Excel |
| Canonical rule | Phase export phai co lane config rieng tai `config/export/`. File user sua truc tiep la `config/export/export_user_config.json`. Python exporter, Node workbook builder, va output-dir helper deu phai doc chung lane config nay de tranh moi file mot quy tac |
| Why it matters | Cho phep user doi behavior export ma khong sua code, giam roi, de handoff, va an toan hon khi doi rule theo tung giai doan van hanh |
| Applies to | `config/export/export_user_config.json`, `config/export/README.md`, `config/export_settings.py`, `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `apply_excel_filters.py`, `export_office_bundle.py`, `export_output_dir_helper.py` |
| Files updated | `config/export/export_user_config.json`, `config/export/export_user_config.template.json`, `config/export/README.md`, `config/export_settings.py`, `export_enterprise_only_data.py`, `export_enterprise_only_workbook.mjs`, `apply_excel_filters.py`, `export_office_bundle.py`, `export_output_dir_helper.py`, `README.md`, `config/CONFIG_GUIDE.md`, `HANDOFF.md`, `PHASE_EXPORT_FILE_GUIDE.md`, `export_files/README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan doi sort/naming/output dir trong config can chay lai 1 ban verify export va ghi ro config file nao dang duoc dung |
| Fallback | Neu config export loi JSON hoac thieu field, code phai fallback ve default an toan trong code, khong fail hard toan bo export lane |
| Model handoff note | Neu user muon doi behavior export ma khong doi nghiep vu cot loi, uu tien sua `config/export/export_user_config.json` truoc khi sua code |
| Status | active |

---

EXPORT-STATUS-HISTORY-OVERVIEW-INTERNAL-LINK

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `excel_rule`, `navigation_rule`, `handoff_rule` |
| User request | Muon cot `Lich su trang thai` trong sheet ho so doanh nghiep bam duoc sang sheet `06_Lich_su_trang_thai`; neu cell rong thi hien `Mo` |
| Canonical rule | Trong sheet `01_Ho_so_doanh_nghiep`, cot `Lich su trang thai (Status history)` phai la internal hyperlink sang sheet `06_Lich_su_trang_thai`. Neu cell overview dang rong thi exporter tu dien `Mo (Open)`; neu cell da co text thi giu nguyen text va chi them hyperlink |
| Why it matters | Giup user tu sheet tong quan nhay thang vao lich su xu ly doanh nghiep ma khong can cuon tim tay |
| Applies to | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md` |
| Files updated | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Sau moi lan export verify can kiem tra it nhat 1 row cell rong da duoc dien `Mo` va 1 row cell co text van giu nguyen noi dung nhung bam duoc sang sheet `06_Lich_su_trang_thai` |
| Fallback | Neu khong tim thay row doanh nghiep trong sheet `06`, hyperlink van duoc phep tro ve dau sheet lich su de user loc tay |
| Model handoff note | Day la logic Excel post-process, khong sua truc tiep payload scrape hay SQLite schema chi de tao link noi bo |
| Status | active |

---

EXPORT-DETAIL-SHEET-RETURN-LINKS-TO-OVERVIEW

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `excel_rule`, `navigation_rule`, `handoff_rule` |
| User request | Khi dang o sheet chi tiet va muon quay lai sheet ban dau thi khong muon phai tim tab sheet bang tay |
| Canonical rule | Tren cac sheet chi tiet `02..06`, cac cell `Ma so doanh nghiep (Enterprise registration code)` va `Ten doanh nghiep (Enterprise name)` phai la hyperlink quay nguoc ve dung dong doanh nghiep trong sheet `01_Ho_so_doanh_nghiep` |
| Why it matters | Cho phep di chuyen 2 chieu nhanh giua tong quan va chi tiet ma khong phai tim tab sheet |
| Applies to | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md` |
| Files updated | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export can kiem tra it nhat 1 dong trong sheet `Warning` va 1 dong trong sheet `Status history` bam nguoc ve dung row doanh nghiep tren sheet tong quan |
| Fallback | Neu khong tim thay `Ma so doanh nghiep` trong sheet tong quan, hyperlink duoc phep fallback ve dong dau du lieu cua sheet `01_Ho_so_doanh_nghiep` |
| Model handoff note | Day la co che dieu huong workbook, khong tac dong schema SQLite hay payload scrape |
| Status | active |

---

EXPORT-FIXED-NAVIGATION-MENU-ROW

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `excel_rule`, `navigation_rule`, `handoff_rule` |
| User request | Muon co menu dieu huong co dinh de khong phai tim tab sheet bang tay khi di chuyen trong workbook |
| Canonical rule | Moi sheet phai co 1 dong `MENU` co dinh o tren cung, gom cac link `01 Ho so`, `02 CB`, `03 VP`, `04 TH`, `05 CH`, `06 LS`. Sheet hien tai duoc to mau active, cac muc con lai la hyperlink noi bo |
| Why it matters | Tang toc do review, giam viec keo thanh sheet ben duoi, va giu dieu huong nhat quan tren moi sheet |
| Applies to | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md` |
| Files updated | `apply_excel_filters.py`, `PHASE_EXPORT_FILE_GUIDE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export can kiem tra row MENU xuat hien o tat ca sheet, freeze pane van giu MENU tren cung, va bam it nhat 2 link khac nhau de doi chieu dieu huong |
| Fallback | Neu mot sheet khong ton tai trong workbook, muc MENU do khong can gan hyperlink; cac muc con lai van phai hoat dong binh thuong |
| Model handoff note | Dong MENU duoc chen o post-process Excel, vi vay moi chi so header/data/freeze cua overview va detail phai tinh sau khi chen them row nay |
| Status | active |

---

EXPORT-UNIFORM-FONT-SIZE-ALL-SHEETS

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `excel_rule`, `format_rule`, `config_rule`, `handoff_rule` |
| User request | Muon tat ca cac sheet thong nhat ve font size, dung mot co chu co dinh |
| Canonical rule | Toan bo workbook user-facing phai dung 1 `uniform_font_size` duy nhat tren tat ca sheet, bao gom header, body, menu, va hyperlink. Gia tri hien tai nam trong `config/export/export_user_config.json -> excel.uniform_font_size`, baseline mac dinh = `9` |
| Why it matters | Giam cam giac roi mat, thong nhat trai nghiem review, va giup user canh chinh workbook de dang hon |
| Applies to | `apply_excel_filters.py`, `config/export/export_user_config.json`, `config/export/export_user_config.template.json`, `config/export/README.md`, `PHASE_EXPORT_FILE_GUIDE.md` |
| Files updated | `apply_excel_filters.py`, `config/export/export_user_config.json`, `config/export/export_user_config.template.json`, `config/export/README.md`, `PHASE_EXPORT_FILE_GUIDE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export can kiem tra it nhat 1 cell header, 1 cell body, 1 cell MENU, va 1 hyperlink de xac nhan cung chung mot font size |
| Fallback | Neu user muon doi co chu sau nay, chi sua `excel.uniform_font_size` trong lane config export, khong sua tay tung sheet |
| Model handoff note | Font size thong nhat duoc ap o Excel post-process sau khi chen MENU, vi vay width/height phai duoc tinh lai theo cung co chu nay |
| Status | active |

---

EXPORT-UNIFORM-FONT-FAMILY-ALL-SHEETS

| Field | Value |
|---|---|
| Date | 2026-05-17 |
| Category | `export_rule`, `excel_rule`, `format_rule`, `config_rule`, `handoff_rule` |
| User request | Muon thong nhat toan bo workbook ve font family, chi can on dinh va khong pha format |
| Canonical rule | Toan bo workbook user-facing phai dung 1 `uniform_font_family` duy nhat tren tat ca sheet, bao gom header, body, menu, va hyperlink. Gia tri hien tai nam trong `config/export/export_user_config.json -> excel.uniform_font_family`, baseline mac dinh = `Calibri` |
| Why it matters | Giu workbook on dinh tren Excel Windows, dong nhat giao dien, va giam loi font khi chia se giua may |
| Applies to | `apply_excel_filters.py`, `export_enterprise_only_workbook.mjs`, `config/export/export_user_config.json`, `config/export/export_user_config.template.json`, `config/export/README.md`, `PHASE_EXPORT_FILE_GUIDE.md` |
| Files updated | `apply_excel_filters.py`, `export_enterprise_only_workbook.mjs`, `config/export_settings.py`, `config/export/export_user_config.json`, `config/export/export_user_config.template.json`, `config/export/README.md`, `PHASE_EXPORT_FILE_GUIDE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi lan verify export can kiem tra it nhat 1 cell MENU, 1 header, 1 body, va 1 hyperlink de xac nhan cung chung mot font family |
| Fallback | Neu user muon doi font sau nay, chi sua `excel.uniform_font_family` trong lane config export; neu font do khong on dinh tren may dich thi fallback ve `Calibri` |
| Model handoff note | Font family thong nhat duoc ap o builder va post-process, nhung post-process la lop dam bao cuoi cung cho workbook xuat ra |
| Status | active |

---

PHASE-2-SUBMIT-QUEUE-FIRST-SQLITE

| Field | Value |
|---|---|
| Date | 2026-05-18 |
| Category | `business_rule`, `data_rule`, `safety_rule`, `handoff_rule` |
| User request | Tiep tuc phase lam viec truoc sau khi scrape da xong, quay sang phase trinh ho so online nhung van phai on dinh, co trace/checkpoint/fallback/backup |
| Canonical rule | User-facing Phase 2 duoc bat dau theo mo hinh `queue first in SQLite`: moi request submit phai vao `portal_submit_queue.py` truoc, tao `action_ref`, `idempotency_key`, `requires_pdf_upload`, `source_lookup_action_id`, log, checkpoint, evidence registration, va review bang `v_submit_action_queue` truoc khi lam live submit |
| Why it matters | Tach ro lane review/approval voi lane submit that, giam rui ro thao tac sai tren portal, va giu context Phase 2 query-friendly trong DB Browser |
| Applies to | `sqlite_schema.sql`, `sqlite_store.py`, `portal_submit_queue.py`, `run_portal_submit_queue.bat`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `data/input/README.md`, `review_sqlite.py` |
| Files updated | `sqlite_schema.sql`, `sqlite_store.py`, `portal_submit_queue.py`, `run_portal_submit_queue.bat`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `data/input/README.md`, `data/input/submit_actions_template.csv`, `review_sqlite.py`, `check_sqlite_connection.py`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Queue phase phai tao it nhat `portal_action_logs`, `workflow_checkpoints`, `dead_letters` neu loi, va `run_manifest.json`/`RUN_INDEX.md` cho moi run_dir |
| Fallback | Neu row input sai hoac `ma_so_dn` chua co trong SQLite thi khong live submit, dua vao `dead_letters` va review lai; neu chua approved thi giu o `governance_pending` |
| Model handoff note | Khi tiep tuc Phase 2, doc `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md` va review `v_submit_action_queue` truoc; khong duoc nhay thang vao live submit worker neu chua chot form mapping va approval lane |
| Status | active |

---

PHASE-2-ADD-REMOVE-SUBPHASES

| Field | Value |
|---|---|
| Date | 2026-05-18 |
| Category | `business_rule`, `portal_ui_rule`, `data_rule`, `handoff_rule` |
| User request | Trong phase nghiep vu online can chot 2 sub-phase lon: `THÊM` va `GỠ BỎ - XOÁ BỎ` cho canh bao, vi pham, thu hoi, va nguon du lieu khac |
| Canonical rule | User-facing Phase 2 duoc chia thanh `Phase 2.1 = THÊM (Add/Insert)` va `Phase 2.2 = GỠ BỎ - XOÁ BỎ (Remove/Delete)`. Queue SQLite va catalog phai ho tro ca `add_*` va `remove_*`. Moi action `remove_*` bat buoc co `target locator` de tranh xoa nham row tren portal |
| Why it matters | Chot ro mo hinh nghiep vu Phase 2, giup user/model khac hieu duoc thao tac nao la tao moi va thao tac nao la go/xoa, dong thoi dat guard ky thuat cho delete workflow |
| Applies to | `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `portal_submit_queue.py`, `sqlite_store.py`, `HANDOFF.md`, `README.md`, `BUSINESS_OPERATION_PLAYBOOK.md`, `data/input/README.md`, `data/input/submit_actions_template.csv` |
| Files updated | `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `portal_submit_queue.py`, `sqlite_store.py`, `HANDOFF.md`, `README.md`, `BUSINESS_OPERATION_PLAYBOOK.md`, `data/input/README.md`, `data/input/submit_actions_template.csv`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Action `remove_*` phai co trace target confirmation, queue log, checkpoint governance, va checkpoint `portal_submit_target_confirmed` truoc buoc xoa that |
| Fallback | Neu khong xac dinh duoc dung row muc tieu thi dua `needs_review`, khong duoc cho live submit worker click xoa |
| Model handoff note | Khi thay user noi `go bo` hoac `xoa bo`, map vao `remove_*` action thay vi `add_*`; doc target locator trong payload truoc khi tiep tuc |
| Status | active |

---

PHASE-2-WR-VIO-REVO-COUNT-REVIEW-GATE

| Field | Value |
|---|---|
| Date | 2026-05-18 |
| Category | `business_rule`, `data_rule`, `governance_rule`, `handoff_rule` |
| User request | Phase nghiep vu online phai xac dinh dung so `WR / VIO / REVO`, khong duoc sai sot, va phai co buoc du thao/review truoc khi submit online |
| Canonical rule | Moi action lien quan `WR / VIO / REVO` phai review du 3 nhom so dem `current -> after`. Chi nhom muc tieu duoc thay doi `+1/-1`, 2 nhom con lai phai giu nguyen. Live submit chi duoc phep khi `draft_status=reviewed`, `count_review_status=verified`, va `governance_status in ('approved', 'auto_approved')` |
| Why it matters | Day la gate tranh submit sai so luong canh bao, vi pham, thu hoi; dong thoi tao lane `draft/review` ro rang truoc live submit |
| Applies to | `portal_submit_queue.py`, `sqlite_store.py`, `sqlite_schema.sql`, `review_sqlite.py`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `data/input/README.md`, `run_portal_submit_queue.bat`, `README.md`, `HANDOFF.md` |
| Files updated | `portal_submit_queue.py`, `sqlite_store.py`, `sqlite_schema.sql`, `review_sqlite.py`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `data/input/README.md`, `run_portal_submit_queue.bat`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Truoc live submit phai co trace xac nhan count review, checkpoint governance, checkpoint draft review, va checkpoint count gate pass |
| Fallback | Neu count rule sai thi dua row ve `draft_review_pending` hoac `dead_letters`, khong duoc cho worker live submit doc row do |
| Model handoff note | Uu tien review `v_submit_action_queue.count_rule_pass_flag` va `count_rule_expected_change` truoc khi tiep tuc Phase 2 |
| Status | active |

---

TRACELOG-ALL-EXECUTION-DECISIONS

| Field | Value |
|---|---|
| Date | 2026-05-18 |
| Category | `safety_rule`, `collector_rule`, `handoff_rule` |
| User request | Moi thong tin khi thuc hien deu phai co tracelog theo rule da yeu cau trong project |
| Canonical rule | Khong chi action portal, ma moi diem quyet dinh trong luc thuc hien deu phai vao trace log: `continue`, `stop`, `retry`, `fallback`, `review result`, `verify result`, `approval gate`, `submit gate`, `error point`, `resume point` |
| Why it matters | Giup BOT COLLECTOR hoc du lieu that, giup handoff an toan, va tranh viec model sau tiep tuc ma khong biet buoc nao da chay hay vi sao dung |
| Applies to | `README.md`, `HANDOFF.md`, `PORTAL_UI_AUTOMATION_RULES.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, runtime logs, collector telemetry |
| Files updated | `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi phase phai log du `action + decision + outcome + fallback + checkpoint + resume point` |
| Fallback | Neu chua co trace ro cho mot quyet dinh quan trong thi khong coi buoc do la da hoan tat; uu tien dua ve `needs_review` hoac log bo sung truoc khi qua step tiep theo |
| Model handoff note | Khi tiep quan, neu thay thieu trace cho mot quyet dinh quan trong thi dung suy doan; phai review log/checkpoint truoc khi tiep tuc |
| Status | active |

---

PHASE-2-1-ADD-INSERT-LANE

| Field | Value |
|---|---|
| Date | 2026-05-18 |
| Category | `business_rule`, `data_rule`, `handoff_rule` |
| User request | Tiep tuc den subphase `insert/add` va can mot lane ro rang de van hanh rieng |
| Canonical rule | Phase 2.1 `THEM / ADD / INSERT` phai co lane review rieng: playbook rieng, input template rieng, runner rieng, va `view` rieng `v_submit_add_queue`. Moi add action van phai di qua `draft/review`, governance, count gate neu lien quan `WR / VIO / REVO`, roi moi den live submit |
| Why it matters | Giup user va model khac khong bi roi khi flow chung gom ca `add/remove/status`; dong thoi tao mot diem review ro rang cho lane tao moi du lieu portal |
| Applies to | `sqlite_schema.sql`, `sqlite_store.py`, `review_sqlite.py`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `data/input/README.md`, `data/input/submit_actions_add_template.csv`, `run_portal_submit_add_queue.bat`, `README.md`, `HANDOFF.md` |
| Files updated | `sqlite_schema.sql`, `sqlite_store.py`, `review_sqlite.py`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `data/input/README.md`, `data/input/submit_actions_add_template.csv`, `run_portal_submit_add_queue.bat`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Add lane phai co trace dang ky lane, checkpoint `submit_add_lane_registered`, trace draft review, governance review, count review, va live submit gate |
| Fallback | Neu add action chua ro thi review trong `v_submit_add_queue`; neu validation sai thi dua `dead_letters`; neu chua ready thi giu `draft_review_pending` |
| Model handoff note | Khi user noi `them moi`, `insert`, `tao canh bao`, `tao vi pham`, `tao thu hoi`, uu tien lane `add` va doc `PHASE_2_1_ADD_INSERT_PLAYBOOK.md` truoc |
| Status | active |

---

ENTERPRISE-SCALE-BEHAVIOR-POLICY-LAYER

| Field | Value |
|---|---|
| Date | 2026-05-19 |
| Category | `business_rule`, `data_rule`, `handoff_rule`, `collector_rule` |
| User request | Can mot phuong an toi uu de vua quan ly doanh nghiep scale lon, vua submit/review/surveil/add/remove, khong miss du lieu, dong thoi thong ke va nhom hanh vi de de ra chinh sach phu hop |
| Canonical rule | Khong tron current/history/workflow/policy vao mot lop. Du lieu goc giu theo `master + current + append history + workflow logs/checkpoints`; lop phan tich hanh vi/policy chi duoc xay bang `view derive` nhu `v_enterprise_caseboard`, `v_enterprise_behavior_tags`, `v_enterprise_policy_queue` |
| Why it matters | Giam roi khi scale, giu duoc du lieu raw de audit, va van co mot bang dieu hanh + nhom hanh vi + hang doi chinh sach de review nhanh |
| Applies to | `sqlite_schema.sql`, `review_sqlite.py`, `ENTERPRISE_SCALE_BEHAVIOR_POLICY_MODEL.md`, `BUSINESS_OPERATION_PLAYBOOK.md`, `README.md`, `HANDOFF.md` |
| Files updated | `sqlite_schema.sql`, `review_sqlite.py`, `ENTERPRISE_SCALE_BEHAVIOR_POLICY_MODEL.md`, `BUSINESS_OPERATION_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Lop policy/behavior la derive-only; khi can truy nguoc phai quay ve `portal_action_logs`, `workflow_checkpoints`, `enterprise_history_logs`, va current views |
| Fallback | Neu lop phan loai/policy chua du hoac sai logic, khong sua raw data; review lai `v_enterprise_caseboard` + raw/current/history goc truoc |
| Model handoff note | Neu user hoi `nen xu ly doanh nghiep nao truoc` hoac `nhom hanh vi nao`, uu tien doc `v_enterprise_policy_queue` va `v_enterprise_behavior_tags`, sau do moi drill-down vao raw tables/views |
| Status | active |

---

SURVEILLANCE-OPERATING-LANE-CASEBOARD-POLICY

| Field | Value |
|---|---|
| Date | 2026-05-19 |
| Category | `business_rule`, `config_rule`, `handoff_rule`, `workflow_rule` |
| User request | Can cach van hanh thuc te de quan ly nhieu doanh nghiep ma khong roi, nhom hanh vi ro rang, va biet doanh nghiep nao can vao add/remove/review truoc |
| Canonical rule | Tao mot lane dieu phoi rieng `surveillance / behavior / policy` nam giua `Phase 1 current state` va `Phase 2 submit`. Lane nay doc `v_enterprise_caseboard`, `v_enterprise_behavior_tags`, `v_enterprise_policy_queue`; khong ghi de len raw/current/history. Runner user-facing la `run_enterprise_operations_review.bat` / `review_enterprise_operations.py`, va config user-facing nam tai `config/operations/operations_user_config.json` |
| Why it matters | Bien lop derive thanh routine van hanh hang ngay, giup user khong bi roi khi scale, va tao diem quyet dinh truoc khi di vao lane ghi thay doi tren portal |
| Applies to | `review_enterprise_operations.py`, `run_enterprise_operations_review.bat`, `config/operations/*`, `PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `BUSINESS_OPERATION_PLAYBOOK.md`, `config/CONFIG_GUIDE.md` |
| Files updated | `review_enterprise_operations.py`, `run_enterprise_operations_review.bat`, `config/operations/operations_user_config.json`, `config/operations/operations_user_config.template.json`, `config/operations/README.md`, `config/operations_settings.py`, `PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `BUSINESS_OPERATION_PLAYBOOK.md`, `config/CONFIG_GUIDE.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Truoc khi vao live add/remove lane, phai review caseboard/policy lane va ghi ro quyet dinh `monitor / add / remove / archive / backlog-clear`; neu co submit that van quay lai trace/checkpoint cu cua Phase 2 |
| Fallback | Neu lop policy/tag chua du de quyet dinh, khong submit vo; quay lai `v_enterprise_caseboard`, `portal_action_logs`, `workflow_checkpoints`, `enterprise_history_logs` de drill-down roi moi chot lane |
| Model handoff note | Khi user noi `continue` sau bai toan scale/hanh vi/chinh sach, uu tien mo lane nay truoc; day la diem vao thuc te de quyet dinh doanh nghiep nao nen xu ly tiep |
| Status | active |

---

PHASE-2-SINGLE-ENTERPRISE-DECISION-CARD

| Field | Value |
|---|---|
| Date | 2026-05-19 |
| Category | `business_rule`, `workflow_rule`, `handoff_rule` |
| User request | Can mot cach thuc te hon de xem 1 doanh nghiep cu the truoc khi vao Phase 2, biet duoc dang o lane nao, duoc lam gi, chua nen lam gi, va row nao la target neu can remove |
| Canonical rule | Truoc khi queue/review Phase 2 cho 1 doanh nghiep cu the, uu tien mo `decision card` qua `review_enterprise_decision_card.py` hoac `run_enterprise_decision_card.bat`. Card phai doc `v_enterprise_caseboard`, `v_enterprise_behavior_tags`, `v_enterprise_policy_queue`, `v_current_portal_table_row_summary`, `v_current_portal_table_cells`, va `enterprise_history_logs` de tra ve `hold/go`, target rows, va action matrix |
| Why it matters | Bien current/policy/history thanh mot the quyet dinh gon, giup user khong queue sai row remove, va nhin duoc `draft queue` khac `live submit` |
| Applies to | `review_enterprise_decision_card.py`, `run_enterprise_decision_card.bat`, `PHASE_2_DECISION_CARD_GUIDE.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md` |
| Files updated | `review_enterprise_decision_card.py`, `run_enterprise_decision_card.bat`, `PHASE_2_DECISION_CARD_GUIDE.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Decision card khong live submit, nhung phai xac dinh ro `draft queue allowed`, `live submit allowed`, `recommended lane`, `target locator ready`, va `recent history` |
| Fallback | Neu target rows chua ro hoac policy lane chua du, khong queue vo; quay lai surveillance lane hoac portal review de xac nhan row muc tieu |
| Model handoff note | Khi user dua 1 MSDN cu the va hoi `lam gi tiep`, uu tien mo decision card truoc khi de xuat add/remove/status action |
| Status | active |

---

MULTI-LANE-BHS-BEHAVIOR-MIX

| Field | Value |
|---|---|
| Date | 2026-05-19 |
| Category | `business_rule`, `behavior_rule`, `handoff_rule` |
| User request | Mot ho so co the di dong thoi 2-3 lane vi hanh vi tron lan, khong chi 1 lane duy nhat |
| Canonical rule | `primary_policy_lane_code` chi duoc xem la `lead lane`. Ho so doanh nghiep co the dong thoi mang nhieu `support lanes` duoc suy ra tu `v_enterprise_behavior_tags` va `workflow counts`. Decision card va playbook phai hien ca `lead lane` va `active parallel lanes` |
| Why it matters | Neu ep ho so vao 1 lane duy nhat thi se mat hanh vi phu, dan den queue sai hoac bo sot buoc theo doi |
| Applies to | `review_enterprise_decision_card.py`, `PHASE_2_DECISION_CARD_GUIDE.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md` |
| Files updated | `review_enterprise_decision_card.py`, `PHASE_2_DECISION_CARD_GUIDE.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi review 1 BHS, phai ghi ro `lead lane`, `support lanes`, `source_codes`, va ly do lane nao dang duoc kich hoat |
| Fallback | Neu chua xac dinh du lane, giu ho so o `surveillance/policy review`, khong ep vao 1 lane duy nhat |
| Model handoff note | Khi thay 1 doanh nghiep co `locked + violation + backlog` hoac cac to hop tuong tu, dung mo ta theo mo hinh nhieu lane song song, khong rut gon thanh 1 label duy nhat |
| Status | active |

---

PROJECT-WIDE-PHASE-LANE-STEP-COMMENT-GUIDE

| Field | Value |
|---|---|
| Date | 2026-05-19 |
| Category | `documentation_rule`, `handoff_rule`, `model_read_rule` |
| User request | Can comment guide line cho tung phase, tung lane, tung step de bat ky ai, ke ca model khac, doc vao cung hieu |
| Canonical rule | Toan project phai co 1 ban do tong hop `phase -> lane -> step` gom `when_to_use`, `input`, `output`, `command`, `checkpoint`, `fallback`, `files_to_read`. Tai lieu canonical la `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md` |
| Why it matters | Giam roi, giam broad-reread, va giup handoff nhanh giua user/model/worker |
| Applies to | `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `README.md`, `HANDOFF.md`, `BUSINESS_OPERATION_PLAYBOOK.md` |
| Files updated | `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `README.md`, `HANDOFF.md`, `BUSINESS_OPERATION_PLAYBOOK.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi mo ta mot cong viec moi, phai xac dinh duoc no thuoc `phase nao`, `lane nao`, `step nao`, va checkpoint/fallback la gi |
| Fallback | Neu chua ro dang o dau trong flow, quay lai doc `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md` truoc khi tiep tuc |
| Model handoff note | Model khac vao project nen doc theo thu tu `README -> HANDOFF -> PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE -> rule changelog -> playbook dung lane` |
| Status | active |

---

## 6. Handoff Note For Other Models

Náº¿u báº¡n lÃ  model khÃ¡c tiáº¿p quáº£n:

```text
1. Äá»c README.md Ä‘á»ƒ biáº¿t map file.
2. Äá»c HANDOFF.md Ä‘á»ƒ biáº¿t tráº¡ng thÃ¡i hiá»‡n táº¡i.
3. Äá»c PROJECT_RULE_CHANGELOG.md Ä‘á»ƒ biáº¿t rule má»›i nháº¥t.
4. Äá»c PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md náº¿u Ä‘á»¥ng tá»›i portal.
5. Äá»c BATCH_INPUT_1000_OPERATING_RULES.md náº¿u Ä‘á»¥ng tá»›i batch.
```

---

PHASE-2-USER-LABEL-LAYER-AND-ROOT-RESET-SEQUENCE

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `workflow_rule`, `user_label_rule`, `handoff_rule` |
| User request | Khong de user phai hieu `2C / 2D / 2E` nua; can gan nhan nghiep vu de nhin vao la biet dang o phase/lane nao, va so thu tu phai reset theo tung `BHS_<MSDN>` |
| Canonical rule | Giu `PHASE_2 / LANE_2C / 2D / 2E / 2F / 2G` lam ma ky thuat on dinh, nhung bo sung lop user-facing label: `SUB`, `QUEUE`, `ADD`, `DEL`, `STAT`, `LIVE`. Tai Phase 1 dung `SC`; so thu tu user-facing phai reset theo tung `ROOT = BHS_<MSDN>` thay vi dung mot chuoi so chung toan he thong |
| Why it matters | User se nhin ho so nhanh hon, biet ngay dang o lane nghiep vu nao, va khong bi roi boi ma so ky thuat |
| Applies to | `work_ref.py`, `sqlite_schema.sql`, `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md` |
| Files updated | `work_ref.py`, `sqlite_schema.sql`, `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi ref moi phai doc duoc ca lop ky thuat va lop user-facing; view user-facing chuan de review la `v_submit_action_user_labels` |
| Fallback | Neu can truy vet ky thuat sau cung, quay ve `work_ref_code`, `action_ref_code`, va `LANE_2*` goc; neu can user doc nhanh, uu tien `action_user_ref_short` |
| Model handoff note | Khi user hoi `2C la gi` hoac `2D la gi`, tra loi bang label nghiep vu truoc: `QUEUE / ADD / DEL / STAT / LIVE`; chi lui ve ma ky thuat khi debug |
| Status | active |

---

PHASE-2-MIXED-BHS-PDF-PACKET-FRAMEWORK

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `workflow_rule`, `evidence_rule`, `queue_rule`, `handoff_rule` |
| User request | Can framework/template cho 1 `BHS` vua `ADD` vua `DEL` cac `WR / VIO / REVO`, kem flow de dua `PDF` vao hang cho dung chuan |
| Canonical rule | Trong packet hon hop, `1 row = 1 action`, khong gom nhieu action vao 1 row. `BHS` la `ROOT`, `case_packet_ref` la `BRANCH`, `portal_action` la `LEAF`, va `portal_evidence_uploads` la `LEAF` con cua action. Muon shared PDF cho nhieu action thi van phai lap lai `evidence_files` tren tung row lien quan va dung chung `shared_evidence_ref` de nhan dien nghiep vu |
| Why it matters | Giu duoc trace/fallback/chot review tung action, dong thoi van cho user thao tac 1 ho so hon hop khong roi |
| Applies to | `sqlite_schema.sql`, `PHASE_2_MIXED_BHS_PDF_QUEUE_FRAMEWORK.md`, `data/input/submit_actions_mixed_bhs_pdf_template.csv`, `run_portal_submit_mixed_bhs_queue.bat`, `data/input/README.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `README.md`, `HANDOFF.md` |
| Files updated | `sqlite_schema.sql`, `PHASE_2_MIXED_BHS_PDF_QUEUE_FRAMEWORK.md`, `data/input/submit_actions_mixed_bhs_pdf_template.csv`, `run_portal_submit_mixed_bhs_queue.bat`, `data/input/README.md`, `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`, `PORTAL_SUBMIT_ACTION_CATALOG.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Review tong hop tai `v_submit_mixed_bhs_queue`; review file tai `v_submit_evidence_queue`; moi action van phai giu draft/count/governance gate rieng |
| Fallback | Neu packet hon hop bi roi, quay ve 3 lop: `BHS` -> `case_packet_ref` -> `portal_action_id`; neu PDF khong thay thi kiem tra `evidence_files`, `shared_evidence_ref`, va `portal_evidence_uploads` |
| Model handoff note | Khi user noi `1 ho so vua xoa vua them`, dung framework packet hon hop thay vi tim cach nhet nhieu nghiep vu vao 1 action |
| Status | active |

Náº¿u user Ä‘Æ°a rule má»›i:

```text
Ghi rule Ä‘Ã³ vÃ o PROJECT_RULE_CHANGELOG.md
-> cáº­p nháº­t file chuyÃªn mÃ´n tÆ°Æ¡ng á»©ng
-> náº¿u cÃ³ code thÃ¬ cháº¡y quality gate
-> cleanup
-> tráº£ lá»i ngáº¯n gá»n rule Ä‘Ã£ Ä‘Æ°á»£c lÆ°u á»Ÿ Ä‘Ã¢u.
```

---

PHASE-2-ADD-WORKER-SELECTOR-GATE

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `workflow_rule`, `selector_rule`, `submit_safety_rule`, `handoff_rule` |
| User request | Bat dau buoc ADD subphase 1 va tiep tuc xay dung nghiep vu submit/add an toan |
| Canonical rule | `P2.1 ADD` phai di qua worker guard: SQLite ready queue -> selector gate -> live gate -> trace/checkpoint -> moi duoc noi Playwright submit that. `dry-run` la mac dinh; live submit bi khoa neu selector config chua confirmed |
| Why it matters | ADD/WR/VIO/REVO la thao tac ghi du lieu len portal that, nen khong duoc click/fill/submit khi chua co selector map va review gate ro rang |
| Applies to | `portal_submit_add_worker.py`, `run_portal_submit_add_worker.bat`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md` |
| Files updated | `portal_submit_add_worker.py`, `run_portal_submit_add_worker.bat`, `config/portal/README.md`, `config/portal/submit_add_selectors.json`, `config/portal/submit_add_selectors.template.json`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi row duoc worker chon phai ghi `portal_action_logs` va `workflow_checkpoints`; chi test moi duoc dung `--no-db-write` |
| Fallback | Neu selector chua map: giu queue tai `ready_for_live_submit`, sua `config/portal/submit_add_selectors.json`, chay lai dry-run, sau do moi chuyen live |
| Model handoff note | Model khac khong duoc viet live submit truc tiep. Phai di qua selector config va worker guard truoc |
| Status | active |

---

PHASE-2-ADD-WR-OPTION-VARIANT-MAP

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `selector_rule`, `workflow_rule`, `trace_rule`, `handoff_rule` |
| User request | Trong muc Thong tin canh bao co 3 option va moi option hien thi field khac nhau; can click tung option de map that |
| Canonical rule | Bat buoc map theo `option_value` cua `#REV_REASON_TYPE_ID`. Option `13` yeu cau date range + alert date + reason; option `14`/`24` chi bat buoc `REV_REASON_TYPE_ID` + `REASON_REMOVAL`. Tuyet doi khong hardcode 1 flow chung cho ca 3 option |
| Why it matters | Neu khong tach variant, worker ADD_WR se fill sai field, sai validation, de loi submit hoac sai nghiep vu |
| Applies to | `portal_open_add_wr_mapper.py`, `run_portal_open_add_wr_mapper.bat`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `HANDOFF.md` |
| Files updated | `portal_open_add_wr_mapper.py`, `run_portal_open_add_wr_mapper.bat`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Artifact option map bat buoc luu: `runtime/portal_add_wr_mapper/20260520T132220Z_add_wr_0317120666/add_wr_option_variants.json` |
| Fallback | Neu option layout thay doi: dung ngay live submit, chay lai mapper `--map-warning-options`, cap nhat variant matrix roi moi cho submit |
| Model handoff note | Model khac tiep quan phai doc variant matrix truoc khi code fill Section 2 |
| Status | active |

---

PHASE-2-ADD-WR-UPLOAD-RUNTIME-MAP-AND-RESULT-VERIFY-GATE

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `selector_rule`, `upload_rule`, `verification_rule`, `fallback_rule` |
| User request | Chot tiep lane ADD_WR theo huong gate-based, can map popup Tai len va chot gate verify truoc/sau submit |
| Canonical rule | Upload cua ADD_WR dang chay theo inline runtime surface tren cung page (`#createView`), khong mo tab moi. Selector da map that va dong nhat cho ATTACH_1792,1793,1794,1795,1796,1797,1964: `#UploadedFiles`, `#Submit_btn`, `#Cancel_btn`. Moi lane ADD_* phai co `RESULT_VERIFY_GATE` rieng de chot pre-submit/post-submit checklist truoc khi mo live |
| Why it matters | ASPX portal de bi che click boi overlay/blockUI va de miss verification neu khong co gate; mapping nay giup worker co retry/fallback va co contract verify ro rang |
| Applies to | `portal_open_add_wr_mapper.py`, `run_portal_open_add_wr_mapper.bat`, `config/portal/submit_add_selectors.json`, `portal_submit_add_worker.py`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md` |
| Files updated | `portal_open_add_wr_mapper.py`, `run_portal_open_add_wr_mapper.bat`, `config/portal/submit_add_selectors.json`, `portal_submit_add_worker.py`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Artifact upload map summary: `runtime/portal_add_wr_mapper/20260520T163231Z_add_wr_0317120666/add_wr_upload_popup_map_summary.json`; worker dry-run output co them trang thai `result_verify_gate_status` |
| Fallback | Neu upload link bi chan boi `.blockUI.blockOverlay`: retry -> force click -> js click; neu van fail thi stop checkpoint va khong submit |
| Model handoff note | Map all upload rows da xong; buoc tiep theo la test post-submit that de confirm `result_verify_gate` roi moi mo live submit |
| Status | active |

---

PHASE-2-OPTION-VARIANT-FIELD-GATE-CUSTOMIZABLE

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `workflow_rule`, `validation_rule`, `input_rule`, `trace_rule` |
| User request | Muon kiem soat/tuy chinh OPTION_VARIANT_FIELD_GATE de tranh nham field khi 3 option ADD_WR hien thi khac nhau; tat ca buoc phai trace va ghi SQLite |
| Canonical rule | OPTION_VARIANT_FIELD_GATE duoc chay ngay tai queue runner (`portal_submit_queue.py`) cho action `ADD_WR`, doc rule tu `config/portal/submit_add_selectors.json`. Ho tro mode `off`, `sanitize` (mac dinh), `strict`. `sanitize` tu dong loai field khong hop option; `strict` chan queue neu co field sai option |
| Why it matters | Giam nham lan khi user copy/type text input, dam bao payload phu hop option truoc khi den live submit worker |
| Applies to | `portal_submit_queue.py`, `run_portal_submit_queue.bat`, `data/input/submit_actions_add_template.csv`, `build_submit_queue_excel_template.mjs`, `data/input/README.md`, `HANDOFF.md` |
| Files updated | `portal_submit_queue.py`, `run_portal_submit_queue.bat`, `data/input/submit_actions_add_template.csv`, `build_submit_queue_excel_template.mjs`, `data/input/README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Gate report luu trong `payload.option_variant_field_gate`; ket qua CSV co cot `option_variant_gate_status`, `option_variant_value`, `option_variant_sanitized_fields` |
| Fallback | Neu rules option doi: cap nhat `warning_case_option_variants` trong config, queue lai voi `--option-gate-mode strict` de bat loi som |
| Model handoff note | Khuyen nghi workbook Excel (`submit_queue_hs_label_template.xlsx`) cho user operations; Access chi can khi doi hoi form desktop relation phuc tap va IT policy cho phep |
| Status | active |

---

PHASE-2-UPLOAD-SEMANTICS-AND-TRACE-STATUS

| Field | Value |
|---|---|
| Date | 2026-05-20 |
| Category | `upload_rule`, `trace_rule`, `input_rule` |
| User request | Phan biet ro `them file` va `tai file lan dau`, va buoc nay phai co tracelog thanh cong/that bai |
| Canonical rule | `evidence_upload_mode` duoc khai bao trong input: `upload_initial` (tai lan dau), `add_file` (them bo sung). Queue runner luu mode vao payload, evidence queue, va phat sinh trace step tuong ung |
| Why it matters | Tranh nham thao tac upload theo nghiep vu, va co dau vet de audit/rollback khi loi |
| Applies to | `portal_submit_queue.py`, `sqlite_store.py`, `build_submit_queue_excel_template.mjs`, `data/input/submit_actions_add_template.csv`, `data/input/README.md`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md` |
| Files updated | `portal_submit_queue.py`, `sqlite_store.py`, `build_submit_queue_excel_template.mjs`, `data/input/submit_actions_add_template.csv`, `data/input/README.md`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Success: `evidence_upload_initial_registered` / `evidence_add_file_registered`; Failure: `dead_letters` + run result `sqlite_failed`/`validation_failed` |
| Fallback | Neu mode khong hop le hoac file loi: dung queue item, sua input, queue lai; neu strict gate bat loi thi khong cho vao live |
| Model handoff note | Khi user noi “them file”, set `evidence_upload_mode=add_file`; khi user noi “tai file lan dau”, set `upload_initial` |
| Status | active |

---

PHASE-2-SECTION3-MULTI-AGENCY-ROW-MAPPED-UPLOAD

| Field | Value |
|---|---|
| Date | 2026-05-21 |
| Category | `upload_rule`, `validation_rule`, `trace_rule`, `input_rule` |
| User request | Muc 3 co the upload nhieu file cung luc cua nhieu co quan; can map chinh xac tung file vao tung co quan va trace thanh cong/that bai |
| Canonical rule | Bo sung input `evidence_files_by_row` cho `ADD_WR` de map theo row `ATTACH_xxxx`, ho tro syntax `ATTACH_1792=>file1|file2 ;; ATTACH_1793=>file3` (hoac JSON). Queue runner validate row code + file ton tai, luu map vao payload, va sqlite dang ky evidence theo tung row code |
| Why it matters | Tranh upload nham file giua cac co quan/row attachment khi batch lon |
| Applies to | `portal_submit_queue.py`, `sqlite_store.py`, `build_submit_queue_excel_template.mjs`, `data/input/submit_actions_add_template.csv`, `data/input/README.md`, `run_portal_submit_queue.bat`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md` |
| Files updated | `portal_submit_queue.py`, `sqlite_store.py`, `build_submit_queue_excel_template.mjs`, `data/input/submit_actions_add_template.csv`, `data/input/README.md`, `run_portal_submit_queue.bat`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi evidence row co context `attachment_row_code` trong `portal_response_json`; success step `evidence_upload_initial_registered`/`evidence_add_file_registered`; fail vao `dead_letters` + run `validation_failed/sqlite_failed` |
| Fallback | Neu row code sai hoac file khong ton tai: queue item bi block validation, sua input, queue lai |
| Model handoff note | Uu tien `evidence_files_by_row` thay vi `evidence_files` khi ho so co nhieu co quan tai lieu |
| Status | active |

---

PHASE-2-ADD-WR-WORKER-UPLOAD-PREFLIGHT-STRICT-MODE

| Field | Value |
|---|---|
| Date | 2026-05-21 |
| Category | `upload_rule`, `worker_rule`, `trace_rule`, `fallback_rule` |
| User request | Muc 3 can upload nhieu file cung luc cho nhieu co quan va phai map chinh xac tung file vao tung row co quan |
| Canonical rule | `portal_submit_add_worker.py` bo sung `evidence upload preflight` truoc live submit. Mac dinh `ADD_WR` co file dinh kem bat buoc map theo `evidence_files_by_row`; mac dinh chan 1 file bi map qua nhieu `ATTACH_xxxx` de tranh nham co quan. |
| Why it matters | Dam bao input upload chuan truoc khi live click, giam rui ro sai row upload trong batch lon |
| Applies to | `portal_submit_add_worker.py`, `run_portal_submit_add_worker.bat`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md` |
| Files updated | `portal_submit_add_worker.py`, `run_portal_submit_add_worker.bat`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `PHASE_2_1_ADD_WR_FORM_MAPPING.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Worker ghi trace/checkpoint theo cap global/row/file: `evidence_upload_preflight_*`, `evidence_upload_row_preflight_*`, `evidence_upload_file_preflight_*`; cap nhat `portal_evidence_uploads.portal_response_json.trace_status = preflight_passed|preflight_failed` |
| Fallback | Neu preflight fail: block live submit, review `v_submit_evidence_queue`, sua mapping/file path roi queue/review lai |
| Model handoff note | Runner co 2 co bat/tat bo sung: `--allow-flat-evidence-for-add-wr`, `--allow-cross-row-duplicate-file` (mac dinh khong bat) |
| Status | active |

---

PHASE-2-ADD-WR-USER-FRIENDLY-INPUT-ALIASES

| Field | Value |
|---|---|
| Date | 2026-05-21 |
| Category | `input_rule`, `template_rule`, `validation_rule` |
| User request | User khong thay/khong de nhap ro text “ly do, can cu” trong flow input; can cot nhap ro rang cho operator |
| Canonical rule | Queue parser ho tro alias input cho `ADD_WR`: `ly_do_canh_bao` -> `warning_reason_removal`, `can_cu_canh_bao` -> `warning_source_violation`, `noi_dung_quyet_dinh` -> `warning_decision_violation`, `noi_nhan` -> `warning_received_violation`. Ho tro alias upload row-map: `tai_lieu_theo_co_quan` -> `evidence_files_by_row`. |
| Why it matters | Giam nham lan khi user khong quen ten field ky thuat, de nhap lieu nhanh hon va de review de hieu hon |
| Applies to | `portal_submit_queue.py`, `build_submit_queue_excel_template.mjs`, `build_phase_dispatcher_excel_template.mjs`, `data/input/README.md`, `PHASE_DISPATCHER_PLAYBOOK.md` |
| Files updated | `portal_submit_queue.py`, `build_submit_queue_excel_template.mjs`, `build_phase_dispatcher_excel_template.mjs`, `data/input/README.md`, `PHASE_DISPATCHER_PLAYBOOK.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Alias duoc normalize ve canonical payload truoc gate validate, do do trace/checkpoint van giu theo field canonical nhu cu |
| Fallback | Neu user dien ca alias va canonical, parser uu tien canonical de tranh ambiguity |
| Model handoff note | Template moi da co them cot alias de user nhap truc tiep, khong can sua engine live worker |
| Status | active |

---

PHASE-2-WR-TEXT-INPUT-PER-ROW-TRACELOG

| Field | Value |
|---|---|
| Date | 2026-05-21 |
| Category | `trace_rule`, `input_rule`, `audit_rule` |
| User request | Text input co the copy tu source khac hoac AI ghi; can co tracelog rieng cho tung WR, khong dung 1 text cho toan bo WR |
| Canonical rule | Moi row `ADD_WR` sinh trace text input rieng theo `portal_action_id/action_ref`, gom text fields va metadata nguon nhap (`source/method/actor/trace_ref/note`). |
| Why it matters | Audit ro text nao thuoc WR nao, tranh nham noi dung giua nhieu WR trong batch lon |
| Applies to | `portal_submit_queue.py`, `sqlite_store.py`, `sqlite_schema.sql`, `build_submit_queue_excel_template.mjs`, `build_phase_dispatcher_excel_template.mjs`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `data/input/README.md`, `HANDOFF.md` |
| Files updated | `portal_submit_queue.py`, `sqlite_store.py`, `sqlite_schema.sql`, `build_submit_queue_excel_template.mjs`, `build_phase_dispatcher_excel_template.mjs`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `data/input/README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Log/checkpoint step: `wr_text_input_trace_registered` / `wr_text_input_trace_updated`; context scope: `per_wr_action_row`; review views: `v_submit_wr_text_trace`, `v_submit_action_logs` |
| Fallback | Neu thieu trace metadata thi van queue duoc, nhung khuyen nghi update row va requeue/review de day du audit |
| Model handoff note | Ho tro alias user-friendly cho metadata: `nguon_nhap_text`, `tham_chieu_nguon_text`, `cach_nhap_text`, `nguoi_nhap_text`, `ma_trace_nhap_text`, `ghi_chu_nhap_text` |
| Status | active |

---

PHASE-2-MANDATORY-TEXT-REVIEW-GATE

| Field | Value |
|---|---|
| Date | 2026-05-21 |
| Category | `validation_rule`, `trace_rule`, `template_rule`, `queue_rule` |
| User request | Neu co truong input text thi user phai check/review lai moi duoc di tiep |
| Canonical rule | Khi row co text input, bat buoc `text_input_review_confirmed` (hoac alias `xac_nhan_review_text`) = `checked` (hoac `true/1/yes`). Neu khong, queue runner block `validation_failed`. Rieng `ADD_WR option=13`, checklist review truoc trinh bat buoc phai cover `warning_case_option_value`, `warning_start_date`, `warning_end_date`, `warning_alert_date`, `warning_reason_removal` (va cac text input da nhap). |
| Why it matters | Giam sai sot nhap lieu text va tao checkpoint review ro rang truoc khi submit online |
| Applies to | `portal_submit_queue.py`, `sqlite_store.py`, `sqlite_schema.sql`, `build_submit_queue_excel_template.mjs`, `build_phase_dispatcher_excel_template.mjs`, `data/input/README.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `review_sqlite.py` |
| Files updated | `portal_submit_queue.py`, `sqlite_store.py`, `sqlite_schema.sql`, `build_submit_queue_excel_template.mjs`, `build_phase_dispatcher_excel_template.mjs`, `data/input/README.md`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `review_sqlite.py`, `PROJECT_RULE_CHANGELOG.md`, `HANDOFF.md` |
| Trace/checkpoint required | Queue success: `text_input_review_gate_passed` / `text_input_review_gate_skipped`; review view: `v_submit_text_review_gate`; results.csv fields: `text_review_gate_status`, `text_review_confirmed`, `text_review_required_fields` |
| Fallback | Neu bi block: user tick lai cot review text + ghi note review, sau do queue lai row |
| Model handoff note | Mac dinh su dung dropdown checkbox trong template (`checked`/`unchecked`) de user non-tech thao tac nhanh |
| Status | active |

---

PHASE-2-ADD-WR-CONTROLLED-REAL-POST-SUBMIT-VERIFY

| Field | Value |
|---|---|
| Date | 2026-05-21 |
| Category | `live_verify_rule`, `checkpoint_rule`, `fallback_rule`, `trace_rule` |
| User request | Chay controlled real post-submit verify checklist de chot `result_verify_gate` |
| Canonical rule | Bo sung runner rieng `portal_submit_add_wr_controlled_verify.py` (bat buoc `--allow-live-submit`) de chay 1 action `ADD_WR` that: preflight -> search/open BHS -> fill option fields -> upload evidence row-map -> click submit -> quay lai detail verify sau submit -> ghi trace/checkpoint vao SQLite -> cap nhat `portal_actions.status` (`submitted_verified`/`verification_failed`). |
| Why it matters | Tach live verify lane khoi queue worker guard, cho phep test that co kiem soat va co dau vet day du truoc khi mo rong live lane |
| Applies to | `portal_submit_add_wr_controlled_verify.py`, `run_portal_submit_add_wr_controlled_verify.bat`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md`, `README.md` |
| Files updated | `portal_submit_add_wr_controlled_verify.py`, `run_portal_submit_add_wr_controlled_verify.bat`, `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`, `HANDOFF.md`, `README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Log/checkpoint moi khi network fail: `submit_add_wr_controlled_verify_network_failed`; khi pass: `submit_action_post_submit_verified`; runtime artifacts nam o `runtime/portal_submit_add_wr_controlled_verify/<run_dir>` |
| Fallback | Neu portal timeout/unreachable (vi du `ERR_CONNECTION_TIMED_OUT` den `10.1.242.163`): dung live submit, ghi checkpoint failed, bat VPN/route noi bo, rerun controlled verify |
| Model handoff note | Khong bypass trace khi that bai mang; luon ghi SQLite checkpoint de BOT COLLECTOR va handoff khong mat ngu canh |
| Status | active |

---

PHASE-INTAKE-FLOW-STEP1-TO-STEP5

| Field | Value |
|---|---|
| Date | 2026-05-22 |
| Category | `workflow_rule`, `routing_rule`, `trace_rule`, `checkpoint_rule`, `backup_rule` |
| User request | User muon 1 flow intake thong nhat: nhap MSDN + classify -> auto route add/del/info/mixed -> draft -> review -> ghi ket qua vao SQLite voi trace/checkpoint ro rang |
| Canonical rule | Su dung `phase_intake_flow.py` lam orchestrator rieng (khong pha engine cu): Step 1 normalize input, Step 2 backup+optional scrape+auto route, Step 3 tao draft P2, Step 4 review gate, Step 5 ghi trace/checkpoint/manifest. Neu mixed chua resolve thi tao template quyet dinh va deferred row. |
| Why it matters | Gom duoc P1 scrape + P2 draft prepare vao mot dau vao gon nhe, giam roi khi scale batch lon ma van giu audit/fallback |
| Applies to | `phase_intake_flow.py`, `run_phase_intake_flow.bat`, `data/input/phase_intake_flow_template.csv`, `data/input/phase_intake_mixed_decision_template.csv`, `PHASE_INTAKE_FLOW_PLAYBOOK.md`, `data/input/README.md`, `README.md`, `HANDOFF.md` |
| Files updated | `phase_intake_flow.py`, `run_phase_intake_flow.bat`, `data/input/phase_intake_flow_template.csv`, `data/input/phase_intake_mixed_decision_template.csv`, `PHASE_INTAKE_FLOW_PLAYBOOK.md`, `data/input/README.md`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Runtime artifacts: `trace.log`, `summary.json`, manifest files. SQLite checkpoints: `intake_step2_route_resolved`, `intake_step3_draft_prepared`. |
| Fallback | Backup fail/scrape fail => run `failed`; mixed unresolved => `step2_mixed_decision_template.csv`; company missing => `step2_company_missing.csv`. |
| Model handoff note | Khi user can flow intake nhanh, uu tien `run_phase_intake_flow.bat`; sau review thi dua file draft sang lane queue P2. |
| Status | active |

---

PHASE-STEP3-TO-P2-QUEUE-REVIEW-BRIDGE

| Field | Value |
|---|---|
| Date | 2026-05-22 |
| Category | `workflow_rule`, `queue_rule`, `review_rule`, `fallback_rule`, `trace_rule` |
| User request | Noi thang output `step3_draft_prepare_p2.csv` vao lane P2 queue de chay review/draft theo batch that |
| Canonical rule | Dung `phase_step3_to_p2_bridge.py` de chay chuoi: `step3 draft -> portal_submit_queue.py -> portal_submit_review_update.py`. Bridge cho phep queue draft batch an toan: auto check text review token, auto fill toi thieu cho `ADD_WR` neu thieu option, va defer `DEL_*` neu current count = 0. |
| Why it matters | Giam thao tac tay, giu batch flow lien mach, van co fallback ro rang cho row khong hop le |
| Applies to | `phase_step3_to_p2_bridge.py`, `run_phase_step3_to_p2_bridge.bat`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Files updated | `phase_step3_to_p2_bridge.py`, `run_phase_step3_to_p2_bridge.bat`, `README.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Runtime bridge artifact bat buoc: `queue_input_bridge.csv`, `deferred_rows.csv`, `queue_results_mirror.csv`, `review_update_input.csv`, `summary.json`, `trace.log` |
| Fallback | Row `DEL_*` current count = 0 -> defer vao `deferred_rows.csv`; queue/review tiep tuc voi phan con lai |
| Model handoff note | Khi can chay nhanh tu Step3 sang P2, uu tien `run_phase_step3_to_p2_bridge.bat`; sau do review `deferred_rows.csv` va `summary.json` |
| Status | active |

---

REAL-PORTAL-ACTION-FLOW-STANDARDIZATION

| Field | Value |
|---|---|
| Date | 2026-05-22 |
| Category | `portal_rule`, `workflow_rule`, `trace_rule`, `handoff_rule` |
| User request | Chuan hoa tat ca thao tac tren portal that thanh flow de de dang chinh sua khi can thiet |
| Canonical rule | Moi thao tac tren portal that phai duoc mo ta thanh flow chuan co the sua duoc, thay vi chi ghi nho thao tac tay. Mau toi thieu: `phase -> lane -> step -> action -> element -> selector -> checkpoint -> fallback -> next_step`. Khi selector chua xac nhan, van phai luu flow voi `selector=pending_confirm`. |
| Why it matters | Giu duoc tri nho du an, de model khac tiep quan nhanh, va de sua automation khi portal doi layout/selector |
| Applies to | `PROJECT_ARCHITECTURE_MINDMAP.md`, `PORTAL_UI_AUTOMATION_RULES.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Files updated | `PROJECT_ARCHITECTURE_MINDMAP.md`, `PORTAL_UI_AUTOMATION_RULES.md`, `HANDOFF.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi buoc that tren portal phai co `expected_checkpoint`, `status`, va neu loi thi co `fallback_strategy` |
| Fallback | Neu chua map xong selector, van tiep tuc bang flow tay co huong dan; sau do bo sung selector khi xac nhan duoc tren portal |
| Model handoff note | Tu nay khi user noi 1 buoc tren portal, uu tien tra lai duoi dang flow chuan va cap nhat vao tai lieu chung |
| Status | active |

---

REAL-PORTAL-CLICK-BLOCK-SEPARATION

| Field | Value |
|---|---|
| Date | 2026-05-22 |
| Category | `portal_rule`, `selector_rule`, `maintenance_rule` |
| User request | Tach bach tung thao tac click tren portal de de dang chinh sua thao tac portal |
| Canonical rule | Moi thao tac `click` tren portal phai duoc quan ly thanh block doc lap (`click_id`, `portal_page`, `phase`, `lane`, `step`, `action`, `element`, `selector`, `selector_status`, `expected_checkpoint`, `fallback_strategy`, `next_click`). Flow tong chi la chuoi lien ket cac click block nay. |
| Why it matters | Khi portal doi 1 nut/tab/link, chi can sua block click lien quan thay vi sua toan bo flow |
| Applies to | `PORTAL_UI_AUTOMATION_RULES.md`, `HANDOFF.md`, `PROJECT_ARCHITECTURE_MINDMAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Files updated | `PORTAL_UI_AUTOMATION_RULES.md`, `HANDOFF.md`, `PROJECT_ARCHITECTURE_MINDMAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Moi click block phai co `expected_checkpoint`; khi fail phai ghi `failed_click_id` va `fallback_strategy` |
| Fallback | Neu selector chua xac nhan, dat `selector=pending_confirm`, `selector_status=needs_mapping`, van giu click block de map sau |
| Model handoff note | Tu nay neu user noi “click vao dau”, uu tien tra lai bang `click block` truoc, roi moi ghep thanh flow lon |
| Status | active |

---

PORTAL-FORM-CODEBOOK-STANDARD

| Field | Value |
|---|---|
| Date | 2026-05-22 |
| Category | `portal_rule`, `input_rule`, `maintenance_rule`, `ux_rule` |
| User request | Cu the hoa field/option/button tren portal bang ky hieu hoac ma so co chu thich de user chi can nhap ma la tool chon dung truong ky thuat |
| Canonical rule | Tach rieng lop `codebook` khoi `selector map`. User-facing se dung `ACTION_CODE`, `VARIANT_CODE`, `FIELD_CODE`, `BUTTON_CODE`. Tool phai resolve theo thu tu `action -> variant -> field/button`. Selector doi thi sua selector, khong doi ma user-facing. |
| Why it matters | Giam roi cho user, giu duoc ten on dinh khi portal doi label/selector, va de tu dong hoa theo ma thay vi text dai |
| Applies to | `config/portal/portal_form_codebook.json`, `config/portal/portal_form_codebook.template.json`, `portal_form_codebook.py`, `PORTAL_FORM_CODEBOOK.md`, `config/portal/README.md` |
| Files updated | `config/portal/portal_form_codebook.json`, `config/portal/portal_form_codebook.template.json`, `portal_form_codebook.py`, `PORTAL_FORM_CODEBOOK.md`, `config/portal/README.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi worker thao tac theo code, trace nen ghi ca ma user-facing va selector thuc te da resolve |
| Fallback | Neu code da co nhung selector chua map, dat `selector=pending_confirm`, `selector_status=needs_mapping`, van giu nguyen codebook |
| Model handoff note | Uu tien huong dan user bang ma ngan (`ADD_VIO`, `VIO01`, `VIO_START_DATE`, `VIO_SAVE`) thay vi text label dai |
| Status | active |

Update note 2026-05-22:

```text
ADD_VIO / VIO01:
- VIO_BASIS (Can cu vi pham) da duoc xac nhan la field lua chon duoc
- input_kind cap nhat thanh select_element
```

---

PORTAL-TECHNICAL-FIELD-MANAGEMENT-SUGGESTION-RULE

| Field | Value |
|---|---|
| Date | 2026-05-22 |
| Category | `portal_rule`, `ux_rule`, `field_rule`, `maintenance_rule` |
| User request | Neu portal co cac truong ky thuat tuong tu nhau thi he thong nen goi y phuong an quan ly hay phuong an toi uu de su dung dung truong ky thuat |
| Canonical rule | Khi portal co nhieu field ky thuat giong nhau hoac gan giong nhau, he thong phai goi y cach quan ly field theo 3 lop: `field_code on dinh`, `field_group/field_role`, va `recommended usage`. Khong chi map ten field; phai chi ro field nao la field cha, field nao la field con, field nao la field variant gate, field nao la field date/text/select/upload/save. |
| Why it matters | Giam nham lan giua cac field tuong tu, de user thao tac dung ngay ca khi khong biet ten ky thuat, va de sua automation ve sau it roi hon |
| Applies to | `PORTAL_FORM_CODEBOOK.md`, `config/portal/portal_form_codebook.json`, `PROJECT_ARCHITECTURE_MINDMAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Files updated | `PORTAL_FORM_CODEBOOK.md`, `config/portal/portal_form_codebook.json`, `PROJECT_ARCHITECTURE_MINDMAP.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Khi field duoc chon theo codebook, trace nen ghi them `field_group`, `field_role`, `recommended_usage` neu co |
| Fallback | Neu chua du thong tin de khuyen nghi, giu `recommended_usage = needs_mapping` va bo sung sau khi quan sat portal that |
| Model handoff note | Khi gap field moi, khong chi hoi “day la field gi”; phai tra them “nen dung no nhu the nao trong flow” |
| Status | active |

---

ADD-VIO-VARIANT-GATE-MAPPING-2026-05-23

| Field | Value |
|---|---|
| Date | 2026-05-23 |
| Category | `portal_rule`, `add_vio_rule`, `selector_rule`, `review_gate_rule` |
| User request | Mo ho so `0313644161`, vao `Them vi pham`, click `Can cu vi pham`, va chuan hoa field ky thuat bang codebook de user nhap ma |
| Canonical rule | Trong `ADD_VIO`, bat buoc chon field cha `VIO_CASE` (`#REV_REASON_TYPE_ID`) truoc, sau do moi duoc thao tac field con `VIO_BASIS` (`#SOURCE_REV_ID`). Day la `OPTION_VARIANT_FIELD_GATE` vi portal ASPX an/hien field con theo option cha. |
| Why it matters | Neu click/fill field con khi field cha chua duoc chon, automation co the click nham/field hidden, dan den sai ho so hoac fail selector |
| Applies to | `portal_open_add_vio_mapper.py`, `config/portal/portal_form_codebook.json`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md` |
| Files updated | `portal_open_add_vio_mapper.py`, `config/portal/portal_form_codebook.json`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `PROJECT_RULE_CHANGELOG.md` |
| Trace/checkpoint required | Ghi checkpoint `add_vio_variant_case_selected` truoc `add_vio_basis_field_clicked`; trace phai ghi `field_code`, `selector`, `portal_value`, va `action_ref` |
| Fallback | Neu `#SOURCE_REV_ID` hidden, dung fallback `visible_selector` Select2 sau khi chon variant; neu van hidden thi stop at checkpoint, khong back/forward browser tuy tien |
| Review gate | Tat ca date input va textarea cua ADD_VIO phai co user review rieng truoc khi bam `Luu thong tin`; `Luu thong tin` van la live-risk button |
| Latest artifact | `runtime/portal_add_vio_mapper/20260523T095729Z_add_vio_0313644161` |
| Status | active |

---

USER-LOCATION-COMMENT-RULE

| Field | Value |
|---|---|
| Date | 2026-05-23 |
| Category | `ux_rule`, `documentation_rule`, `handoff_rule` |
| User request | Nho co chu thich tren file de user biet dang o dau khi thao tac voi file |
| Canonical rule | Cac file playbook, config guide, handoff, hoac template chinh phai co block `YOU ARE HERE` hoac `CURRENT POSITION MARKER` de user nhin vao la biet phase, lane, root, muc dich file, va buoc tiep theo |
| Why it matters | Giam lac ngu canh khi user/model mo nhieu file cung luc va de handoff nhanh giua cac phien |
| Applies to | `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `config/portal/README.md`, `HANDOFF.md`, va cac file huong dan trung tam khac |
| Trace/checkpoint required | Khi doi phase/lane trong phien lam viec, nen cap nhat marker nay neu file dang duoc dung lam diem neo |
| Fallback | Neu chua biet chinh xac step tiep theo, van phai ghi toi thieu `phase`, `lane`, `live_write_status`, `file_purpose` |
| Status | active |

---

PORTAL-FIELD-LABEL-TO-TECHNICAL-FIELD-RULE

| Field | Value |
|---|---|
| Date | 2026-05-23 |
| Category | `ux_rule`, `portal_rule`, `documentation_rule` |
| User request | Kem chu thich la o gi (ky thuat), truong nao tren portal |
| Canonical rule | O cac file user-facing chinh, moi buoc portal quan trong phai ghi song song `portal field label -> technical field code -> technical input type -> selector` de user nhin portal that va file huong dan van noi duoc voi nhau |
| Why it matters | Giam nham lan giua ten hien thi tren portal va ten ky thuat trong code/SQLite, dac biet voi user khong ranh code |
| Applies to | `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `config/portal/README.md`, `HANDOFF.md`, va cac playbook portal nghiep vu khac |
| Trace/checkpoint required | Khi handoff marker duoc cap nhat theo field hien tai, nen ghi them `portal_label`, `technical_field`, `technical_type`, `selector` neu da biet |
| Fallback | Neu selector chua map xong, van phai ghi toi thieu `portal_label`, `technical_field`, `technical_type`, va dat `selector=pending_confirm` |
| Status | active |

---

ADD-VIO-QUEUE-GATE-RULE

| Field | Value |
|---|---|
| Date | 2026-05-23 |
| Category | `queue_rule`, `add_vio_rule`, `review_gate_rule`, `trace_rule` |
| User request | Update rule luon va tiep tuc buoc ke tiep sau khi map portal ADD_VIO |
| Canonical rule | `ADD_VIO` phai co queue/template rieng truoc live write. Cac cot user-facing hien tai bat buoc/uu tien gom `violation_case_option_value`, `violation_basis_option_value`, `violation_start_date`, `violation_end_date`, `violation_alert_date`, `violation_source_text`, `violation_decision_text`, va neu co thi `violation_received_text`. |
| Why it matters | De field portal da map duoc noi thang vao SQLite queue/trace/review gate, khong bi doc mo ho hay nho tay |
| Applies to | `portal_submit_queue.py`, `data/input/submit_actions_add_vio_template.csv`, `data/input/README.md`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `config/portal/submit_add_selectors.json` |
| Trace/checkpoint required | Queue gate phai ghi `OPTION_VARIANT_FIELD_GATE` va `TEXT_INPUT_REVIEW_GATE`; text trace cua VIO phai co `trace_kind=vio_text_input` theo tung `action_ref` |
| Fallback | Neu chua map duoc selector/option moi, van queue theo cot hien tai va dat option moi vao `pending_confirm`; khong live write option chua xac nhan |
| Verified smoke | Row mau `data/input/submit_actions_add_vio_template.csv` da pass in-memory validation ngay 2026-05-23 voi `action_type=add_violation_notice`, `option_value=01`, `basis_value=067` |
| Status | active |

---

VARIANT-HIDDEN-COUNT-RULE

| Field | Value |
|---|---|
| Date | 2026-05-23 |
| Category | `ux_rule`, `trace_rule`, `variant_rule` |
| User request | Co the hien thi so field an ky thuat duoc khong, so variant an khi thuc hien khong |
| Canonical rule | Gate report cua `OPTION_VARIANT_FIELD_GATE` nen hien `hidden_field_count` va `hidden_variant_count` de user/model thay ngay variant hien tai dang an bao nhieu field ky thuat va bao nhieu variant khac |
| Why it matters | Giup review nhanh, giam nham lan, va de user thay ro tac dong cua variant gate trong qua trinh chay |
| Applies to | `portal_submit_queue.py`, `config/portal/submit_add_selectors.json`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, `data/input/README.md` |
| Trace/checkpoint required | Neu gate duoc tao, ket qua nen co them `option_variant_hidden_field_count` va `option_variant_hidden_variant_count` trong result/report neu co |
| Fallback | Neu chua map du variant/hidden fields day du, van hien so luong theo phan da xac nhan; phan chua map dat ve `0` hoac bo trong mot cach ro rang |
| Status | active |

---

LIVE-RISK-CHECKLIST-RULE

| Field | Value |
|---|---|
| Date | 2026-05-23 |
| Category | `ux_rule`, `safety_rule`, `portal_rule`, `review_gate_rule` |
| User request | Tao bang checklist khi tick het roi moi du co so chay tiep |
| Canonical rule | Truoc moi live-risk button tren portal that, phai co checklist user-facing de tick du root/session/variant/date/text/review gate. Chi khi checklist duoc tick day du moi du dieu kien di tiep. |
| Why it matters | Giam sai sot khi submit that, dac biet voi portal ASPX stateful va ho so nghiep vu nhay cam |
| Applies to | `ADD_VIO_REAL_CHECKLIST.md`, `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`, va cac live-risk checklist khac sau nay cho `ADD_WR`, `ADD_REVO`, `DEL_*` |
| Trace/checkpoint required | Neu bat dau live-risk phase, phai co checkpoint `checklist_ready` hoac equivalent trong log/trace |
| Fallback | Neu con 1 muc chua tick, coi la `NO-GO`; dung lai, sua field, review lai, khong bam tiep |
| Status | active |

---

SKILL-SELECTION-RULE-FOR-ASPX-PORTAL

| Field | Value |
|---|---|
| Date | 2026-05-23 |
| Category | `skill_rule`, `portal_rule`, `automation_rule` |
| User request | Xem `openai/skills` va goi y skill phu hop voi web va cau truc web nay; cap nhat len rule khi co skill phu hop |
| Canonical rule | Voi portal ASPX stateful co `List -> Detail -> Create/Edit -> Save/Submit`, uu tien skill theo nhom: `browser/chrome` de thao tac va nghien cuu state web; `spreadsheets` de quan ly template queue/checklist workbook; `documents` neu can tao playbook/huong dan .docx; `skill-creator` neu can dong goi tri thuc/flow rieng cho portal nay thanh skill tai su dung; `skill-installer` neu can cai curated skills phu hop. |
| Why it matters | Giu cho cong cu dung viec: browser cho stateful portal, spreadsheet cho queue Excel, skill-creator cho reusable know-how, tranh tron lung tung trong cac phien sau |
| Applies to | Toan bo project portal ASPX nay, dac biet `P1 scrape`, `P2 add/del/submit`, `P3 export`, `checklist`, `dispatcher workbook` |
| Preferred skills now | `browser:browser`, `chrome:Chrome`, `spreadsheets:Spreadsheets`, `documents:documents`, `.system/skill-creator`, `.system/skill-installer` |
| Recommended custom skill next | Tao 1 custom skill noi bo cho `ASPX portal workflow` gom: module/mode/entity-id mapping, variant gate, live-risk checklist, retry-from-root, trace/checkpoint/fallback, va codebook field mapping |
| Fallback | Neu khong co skill phu hop ngay, tiep tuc bang Python worker + playbook hien co, nhung ghi ro `skill_gap` de bo sung sau |
| Status | active |

Update note 2026-05-23:

```text
Custom skill da duoc tao va validate:
- C:\Users\VAIAGENT\.codex\skills\aspx-portal-workflow
- references/session-model.md
- references/variant-gate.md
- references/add-vio-current.md
- references/live-risk-checklist.md
```
# 2026-05-23 - ADD_VIO four-text-field rule

- Rule update:
  `ADD_VIO` khong duoc gia dinh co 3 textarea co dinh.
  Thuc te portal variant hien tai da xac nhan `04 input text fields`:
  `VIO_SOURCE_TEXT (#SOURCE_REVOCATION)`,
  `VIO_REASON_TEXT (#REASON_REMOVAL)`,
  `VIO_DECISION_TEXT (#DECISION_VIOLATION)`,
  `VIO_RECEIVED_TEXT (#RECEIVED_VIOLATION)`.
- Rule update:
  `Ly do/Yeu cau bao cao cu the` la field portal bat buoc va phai duoc trace, review, checkpoint rieng truoc live-risk button.
- Rule update:
  Moi lan vao `ADD_VIO` phai ra soat field thuc te dang hien tren portal, khong hard-code so luong input text theo tri nho phien truoc.

# 2026-05-23 - Dynamic input-text surface rule

- Rule update:
  Tat ca lane portal co `input text` deu phai xem la `dynamic runtime surface`, khong phai layout tinh.
- Rule update:
  Vung input text co the thay doi khi click/chon field ky thuat khac nhau, nhat la tai portal ASPX co variant gate va postback.
- Rule update:
  Tu nay khi log/handoff/checklist phai noi theo mau:
  `session hien tai dang visible N input text`
  thay vi noi nhu mot su that co dinh cua ca form.

# 2026-05-23 - Visible input-text count rule

- Rule update:
  Sau khi chon `field ky thuat` hoac `option`, tool phai co thong tin cho user biet:
  `visible_text_field_count`, `required_visible_text_field_count`, va danh sach cac khung dang hien.
- Rule update:
  User co the dua vao so dem nay de chuan bi text tu source khac ma khong can mo portal that lien tuc.

# 2026-05-23 - Region code for input-text surfaces

- Rule update:
  Moi vung input text user-facing nen co them `REGION_CODE` on dinh de user nhap ma ngan ma tool van resolve duoc dung cho.
- Rule update:
  `REGION_CODE` la lop de user nho `khung`, con `FIELD_CODE` la lop ky thuat de worker thao tac.
- Rule update:
  Voi `ADD_VIO / VIO01`, da chot:
  `VIO_TXT_01`, `VIO_TXT_02`, `VIO_TXT_03`, `VIO_TXT_04`.
- Rule update:
  Alias ngan `K1/K2/K3/K4` cung co the duoc dung trong user-facing instruction, nhung tool phai resolve ve `REGION_CODE` chinh thuc.

# 2026-05-25 - CELL naming for visible input text

- Rule update:
  Tu goc nhin user-facing, 4 o nhap text cua `ADD_VIO` uu tien goi la `CELL_01`, `CELL_02`, `CELL_03`, `CELL_04`, khong uu tien goi `K1..K4` nua.
- Rule update:
  Ly do: day la tung o nhap rieng le tren portal, nen `CELL` de hieu hon `ROW`.
- Rule update:
  `K1/K2/K3/K4` chi giu lai lam alias cu de tuong thich tai lieu/queue cu.
- Rule update:
  Mapping chuan:
  `CELL_01 -> VIO_TXT_01 -> VIO_SOURCE_TEXT`,
  `CELL_02 -> VIO_TXT_02 -> VIO_REASON_TEXT`,
  `CELL_03 -> VIO_TXT_03 -> VIO_DECISION_TEXT`,
  `CELL_04 -> VIO_TXT_04 -> VIO_RECEIVED_TEXT`.

# 2026-05-25 - Global portal naming standard

- Rule update:
  Chot 1 logic dat ten dung chung cho toan bo portal tai `PORTAL_FIELD_NAMING_STANDARD.md`.
- Rule update:
  Text input user-facing phai uu tien dang:
  `<NghiaNgan>_CELL_XX`.
- Rule update:
  Field click/chon/ngay khong doi sang `CELL`; giu nhom ky thuat + chu giai:
  `variant gate field`, `child select field`, `date field`, `action button`, `remove button`, `confirm button`, `result row`.
- Rule update:
  `ADD_WR` duoc chot theo logic:
  `LyDo_CELL_01`, `CanCu_CELL_02`, `NoiDung_CELL_03`, `NoiNhan_CELL_04`.
- Rule update:
  `ADD_REVO` duoc chot khung user-facing pending live map:
  `TieuDe_FIELD_01`, `MoTa_CELL_01`, `TaiLieuDinhKem_UPLOAD`, `LuuThongTin_BUTTON`.
- Rule update:
  `DEL_WR`, `DEL_VIO`, `DEL_REVO` duoc chot logic:
  `target table`, `locator field`, `result row`, `remove button`, `confirm button`, `writeback action`.
- Rule update:
  Neu lane con `pending_live_mapping`, duoc chot `logic dat ten` nhung khong duoc tu suy doan selector that.

# 2026-05-25 - README technical part maintenance rule

- Rule update:
  Part `Reusable ASPX Portal Part` trong `README.md` duoc chot la `single user-facing technical entry point` cho cac van de ky thuat portal.
- Rule update:
  Moi thay doi ve:
  `thuat ngu`, `cau truc`, `ky thuat`, `selector strategy`, `automation semantics`, `retry/fallback/checkpoint`, `ASPX workflow skill/process`
  deu phai duoc update vao part nay truoc hoac dong thoi voi file chuyen sau khac.
- Rule update:
  Khong duoc chi update file chi tiet ma bo qua `README technical part`.

# 2026-05-25 - Single source of truth file

- Rule update:
  Chot `PROJECT_SINGLE_SOURCE_OF_TRUTH.md` la file tri thuc chinh, duy nhat, uu tien cao nhat cua project.
- Rule update:
  Moi noi dung lien quan `flow`, `ky thuat`, `cau truc`, `hieu biet`, `reference`, `naming`, `selector strategy`, `automation rule`, `backup/handoff rule`
  deu phai duoc cap nhat vao file nay.
- Rule update:
  Cac file khac co the ton tai de tham chieu, nhung khong duoc thay the vai tro cua `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`.

# 2026-05-25 - Cleanup to one main knowledge file

- Rule update:
  `README.md` duoc rut gon thanh cua so vao project, khong con giu vai tro kho tri thuc chinh.
- Rule update:
  `PORTAL_FIELD_NAMING_STANDARD.md` va `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md` duoc thu gon thanh redirect note.
- Rule update:
  Tu gio khong duy tri nhieu file tri thuc song song cho cung 1 chu de neu da co `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`.

# 2026-05-25 - Deep cleanup with document labels

- Rule update:
  Da chot 3 nhan tai lieu:
  `PRIMARY`, `REFERENCE`, `LEGACY`.
- Rule update:
  Bang phan loai tong hop duoc giu trong `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`, muc `0A. Document status index`.
- Rule update:
  Mot so file trung y ro rang da duoc rut gon thanh redirect/legacy note de giam roi:
  `FLOW_EXAMPLE.md`,
  `MASTER_PLAN_AND_STANDARD_FLOW.md`,
  `PROJECT_PROGRESS_AND_NEXT_STEPS.md`,
  `SUPABASE_KNOWLEDGE_BASE.md`,
  `SUPABASE_OBSIDIAN_NOTE.md`,
  `SUPABASE_OPERATION_CATALOG.md`,
  `SUPABASE_DATA_MODEL_PHASE_1A.md`,
  `PHASE_2_PORTAL_TO_SUPABASE_MAPPING.md`,
  `PORTAL_TO_SUPABASE_FIELD_MAPPING.md`.
- Rule update:
  Khong dong den live checklist/playbook dang phuc vu thao tac that neu chua co thay the ro rang.

# 2026-05-25 - Basis codebook abbreviation standard

- Rule update:
  `basis code` phai duoc chuan hoa theo dang viet tat phap ly:
  `<Khoan/Diem>_<Dieu>_<VanBan>`.
- Rule update:
  Uu tien:
  `K6_D69_ND168`,
  `K5_D71_ND168`,
  `DA_K1K2_D69_ND168`,
  `DA_K2_D71_ND168`
  thay cho kieu cu `ND168_K6D69`, `ND168_K5D71`, `ND168_DA_D69`, `ND168_DA_D71`.
- Rule update:
  Phan nghiep vu va phan can cu phai tach rieng trong action code:
  `ADD_VIO_<CASE_CODE>_<BASIS_CODE>`.

# 2026-05-23 - Compact business code for ADD_VIO

- Rule update:
  Ho so nghiep vu gon cho `ADD_VIO` phai uu tien dat theo thu tu thao tac `ROOT -> BRANCH -> LEAF`.
- Rule update:
  Mau chot:
  `<ACTION_CODE>_<CASE_CODE>_<BASIS_CODE>[_<REF_CODE>]`.
- Rule update:
  Vi du khuyen nghi:
  `ADD_VIO_VPTH_K6_D69_ND168`.
- Rule update:
  Khong gan MSDN vao ma logic nghiep vu. MSDN la khoa BHS/input queue/trace log rieng.

# 2026-05-23 - Global ROOT BRANCH LEAF coding rule for portal technical fields

- Rule update:
  Tat ca `field ky thuat` cua portal phai duoc chuan hoa theo thu tu thao tac that `ROOT -> BRANCH -> LEAF`, khong chi rieng `ADD_VIO`.
- Rule update:
  Rule nay ap dung cho:
  `ACTION_CODE`, `VARIANT_CODE`, `FIELD_CODE`, `REGION_CODE`, `BUTTON_CODE`, va ma nghiep vu gon cua ho so.

# 2026-05-23 - Global CASE_CODE standard

- Rule update:
  Chot bang `CASE_CODE` chuan ban dau:
  `VPTH`, `CBK`, `YCDNBC`, `THUHOI`.
- Rule update:
  `Yeu cau doanh nghiep bao cao` phai ma hoa la `YCDNBC`, khong dung `YCBDN`, vi lay theo ten viet tat cua text tren field.
- Rule update:
  Neu co 2 option/text giong nhau hoac de nham, dung hau to `_01`, `_02` theo thu tu xuat hien/click tren portal, vi du `VPTH_01`, `VPTH_02`.
- Rule update:
  Cac ma co hau to phan biet bat buoc phai co artifact/portal option value kem theo de tranh user chon nham variant.

# 2026-05-23 - ADD/DEL WR VIO REVO shared coding rule

- Rule update:
  Moi nghiep vu them/xoa doi voi `WR`, `VIO`, `REVO` deu dung cung nguyen tac ma hoa `ROOT -> BRANCH -> LEAF`.
- Rule update:
  Mau chung:
  `<ACTION_CODE>_<CASE_CODE>_<DETAIL_CODE>`.
- Rule update:
  `ADD_*` dung `DETAIL_CODE` la can cu/input/leaf can them.
  `DEL_*` dung `DETAIL_CODE` la target/can cu/row can xoa.
- Rule update:
  Chua gan so thu tu hay MSDN vao ma logic; phan danh so se chot sau.

# 2026-05-23 - VPTH duplicate variant rule

- Rule update:
  `Truong hop vi pham` dan den thu hoi co 2 option node ky thuat trung label/ten hien thi nhung la 2 dong rieng va click ra variant khac, nen khong dung `VPTH` truc tiep khi automation.
- Rule update:
  Dung `VPTH_01` va `VPTH_02` de phan biet theo `technical_node_index` trong field cha.
- Rule update:
  Moi ma `VPTH_01/VPTH_02` bat buoc phai map `technical_node_index`, `portal_option_value`, va `variant_signature` truoc khi chay batch that.
- Evidence update:
  Artifact HTML xac nhan `#REV_REASON_TYPE_ID` co 2 option node cung label:
  `VPTH_01 -> value=01`, `VPTH_02 -> value=90`.
- Pending:
  `VPTH_02` can click/map that de chot `variant_signature`.

# 2026-05-23 - User-facing variant explanation rule

- Rule update:
  Moi noi co `variant` phai co chu giai de user hieu:
  `variant = nhanh form portal mo ra sau khi chon 1 dong trong field cha`.
- Rule update:
  Voi `VPTH_01/VPTH_02`, tai lieu phai noi ro day la 2 dong ky thuat khac nhau trong `Truong hop vi pham`, du co cung ten hien thi.

# 2026-05-23 - VPTH_TA court decision case code

- Rule update:
  Them `VPTH_TA` de ma hoa dong/option trong field cha `Truong hop vi pham` lien quan `Theo quyet dinh cua Toa an`.
- Rule update:
  `VPTH_TA` la `CASE_CODE`/branch, khong phai `BASIS_CODE` cua field con `Can cu vi pham`.
- Rule update:
  Khong tu tao ma `TA` rieng neu chua map live tren portal; can bam va trace dung option that truoc khi chot ma.

# 2026-05-23 - VPTH_02 equals VPTH_TA

- Rule update:
  User chot `VPTH_02 = VPTH_TA`.
- Rule update:
  `VPTH_02` la technical code de trace option node thu hai trong `Truong hop vi pham`, `#REV_REASON_TYPE_ID value=90`.
- Rule update:
  `VPTH_TA` la user-facing/business alias de nguoi dung hieu day la nhom Toa an.
- Rule update:
  Khi input queue nhap `VPTH_TA`, tool phai resolve ve `VPTH_02` de click dung technical node.

# 2026-05-23 - Live portal verification for REV_REASON_TYPE_ID=90

- Evidence update:
  Da mo truc tiep `/EntViolation/Create/2823598` va chon `#REV_REASON_TYPE_ID = 90`.
- Evidence update:
  Portal xac nhan technical node `value=90` ton tai va chon duoc.
- Evidence update:
  Trong live check nay, text hien thi cua option `90` o field cha van trung voi option `01`, khong hien truc tiep cum `Theo quyet dinh cua Toa an`.
- Evidence update:
  Test compare that `01` va `90` ngay `2026-05-24` xac nhan lane `90` co `VIO_BASIS` chi con 1 option duy nhat: `090 = Theo quyet dinh cua Toa an`.
- Evidence update:
  Trong cung session live `value=90`, section `Tai lieu dinh kem` hien cac loai file mang ngu canh Toa an/thi hanh an, tang do tin cay cho business alias `VPTH_TA`.
- Guardrail:
  `VPTH_TA` duoc xem la business alias/user-facing alias cua `VPTH_02`, khong phai label portal that dang hien tren field cha.

# 2026-05-24 - User summary code for VPTH_TA lane

- Rule update:
  Chot ma tom tat user-facing:
  `ADD_VIO_VPTH_TA_090`.
- Rule update:
  Ma nay phai duoc resolve noi bo thanh:
  `VPTH_TA -> VPTH_02 -> REV_REASON_TYPE_ID=90 -> VIO_BASIS=090`.
- Rule update:
  Queue/playbook phai tach ro lane `01` va lane `90`, khong duoc de `violation_basis_option_value allowed` cua lane `90` lẫn voi lane `01`.

# 2026-05-24 - Canonical code list for ADD_VIO Create session

- Rule update:
  Chot danh sach ma ky thuat gon cho phien `ADD_VIO / Create` gom:
  `VIO_SEC_01..03`, `VIO_CASE`, `VIO_BASIS`, `VIO_START_DATE`, `VIO_END_DATE`, `VIO_ALERT_DATE`, `VIO_TXT_01..04`, `VIO_UP_01..07`, `VIO_SAVE`.
- Rule update:
  Tu gio user/model co the goi theo ma nay thay vi mo ta dai dong.
- Rule update:
  Cac ma upload duoc phep kem chu thich nho nhanh trong ngoac:
  `VIO_UP_01 (Toa an)`, `VIO_UP_02 (Thi hanh an)`, `VIO_UP_03 (Thue)`, `VIO_UP_04 (Cong an)`, `VIO_UP_05 (Thanh tra)`, `VIO_UP_06 (DKKD)`, `VIO_UP_07 (Khac)`.
- Rule update:
  Ap dung cung kieu chu thich trong ngoac cho toan bo session code con lai:
  `VIO_SEC_*`, `VIO_CASE`, `VIO_BASIS`, `VIO_*_DATE`, `VIO_TXT_*`, `VIO_SAVE`.
- Rule update:
  Basis option duoc chot them alias nho nhanh de user de nho va phan biet lane `01` voi lane `90`.

# 2026-05-24 - ADD_WR Create standardized

- Rule update:
  Chot bo ma thong nhat cho `ADD_WR / Create`:
  `WR_SEC_*`, `WR_CASE`, `WR_*_DATE`, `WR_TXT_*`, `WR_UP_*`, `WR_SAVE`.
- Rule update:
  Chot 3 branch option:
  `WR_CASE_13 (YCDNBC)`, `WR_CASE_14 (CBK)`, `WR_CASE_24 (TAMNGUNG_CDDK)`.
- Evidence update:
  `ADD_WR` da co form mapping that, upload row mapping that, va controlled verify pass.

# 2026-05-24 - ADD_REVO Create standardized skeleton

- Rule update:
  Chot khung ma thong nhat cho `ADD_REVO / Create`:
  `REVO_SEC_*`, `REVO_TAB`, `REVO_ADD_BTN`, `REVO_TITLE`, `REVO_DESC`, `REVO_UPLOAD`, `REVO_SAVE`, `REVO_RESULT_ROW`.
- Guardrail:
  `ADD_REVO / Create` hien chi o muc `pending_live_mapping`; khong duoc coi selector rong la da xac nhan.

# 2026-05-24 - DEL lane standardized

- Rule update:
  Chot bo ma session cho `DEL_WR`, `DEL_VIO`, `DEL_REVO` theo cung nguyen tac `ROOT -> BRANCH -> LEAF`.
- Rule update:
  `DEL_WR`:
  `DEL_WR_SEC_*`, `DEL_WR_TARGET_TABLE`, `DEL_WR_TARGET_LOCATOR`, `DEL_WR_TARGET_ROW`, `DEL_WR_REMOVE_BTN`, `DEL_WR_CONFIRM`, `DEL_WR_RESULT_ROW`, `DEL_WR_WRITEBACK`.
- Rule update:
  `DEL_VIO`:
  `DEL_VIO_SEC_*`, `DEL_VIO_TARGET_TABLE`, `DEL_VIO_TARGET_LOCATOR`, `DEL_VIO_TARGET_ROW`, `DEL_VIO_REMOVE_BTN`, `DEL_VIO_CONFIRM`, `DEL_VIO_RESULT_ROW`, `DEL_VIO_WRITEBACK`.
- Rule update:
  `DEL_REVO`:
  `DEL_REVO_SEC_*`, `DEL_REVO_TARGET_TABLE`, `DEL_REVO_TARGET_LOCATOR`, `DEL_REVO_TARGET_ROW`, `DEL_REVO_REMOVE_BTN`, `DEL_REVO_CONFIRM`, `DEL_REVO_RESULT_ROW`, `DEL_REVO_WRITEBACK`.
- Guardrail:
  Ca 3 lane `DEL_*` hien la `queue_standard_confirmed` nhung van `portal_live_mapping_pending`; khong duoc tu suy doan selector xoa/xac nhan xoa khi chua co artifact live.

# 2026-05-24 - ADD_WR Create standard doc propagation

- Rule update:
  Tach rieng tai lieu chuan session `PHASE_2_1_ADD_WR_CREATE_STANDARD.md` de user/model doc nhanh bo ma `ADD_WR / Create`.
- Evidence update:
  Tai lieu nay gom trung tam 3 lop:
  bo ma session,
  option variant gate,
  upload row map da xac nhan.

# 2026-05-24 - ADD_VIO post-save trace and PDF naming

- Rule update:
  Sau `VIO_SAVE`, phai xem day la branch moi `POST_SAVE`, khong gop chung voi branch fill field.
- Rule update:
  Branch `POST_SAVE` cua `ADD_VIO` co toi thieu 3 leaf:
  `VIO_POSTSAVE_PRINT_INFO`,
  `VIO_POSTSAVE_EDIT_INFO`,
  `VIO_POSTSAVE_PRINT_DOWNLOAD`.
- Rule update:
  Trace/checkpoint bat buoc cho branch nay:
  `add_vio_save_succeeded`,
  `add_vio_postsave_branch_opened`,
  `add_vio_print_info_clicked`,
  `add_vio_print_info_download_started`,
  `add_vio_print_info_download_saved`,
  `add_vio_edit_info_clicked`.
- Rule update:
  PDF tai ve sau `In thong tin` phai dung naming:
  `DD.MM.YY_ADD_VIO_<CO_QUAN_UPLOAD>_<MSDN>.pdf`.
- Files updated:
  `portal_artifact_naming.py`,
  `ADD_VIO_REAL_CHECKLIST.md`,
  `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`,
  `PORTAL_FORM_CODEBOOK.md`,
  `README.md`,
  `PROJECT_RULE_CHANGELOG.md`

# 2026-05-24 - Generic portal save-branch gate

- Rule update:
  Moi buoc `Luu thong tin / Save information` tren portal deu duoc xem la `SAVE_BRANCH_GATE`.
- Rule update:
  Sau `SAVE`, phai tach `BRANCH: POST_SAVE` rieng, khong gop chung voi branch nhap input truoc do.
- Rule update:
  Moi hanh dong sau save nhu:
  `In thong tin`,
  `Sua thong tin`,
  `Tai file`,
  `Trinh that`,
  `Xoa ho so`
  deu phai duoc trace thanh leaf rieng neu xuat hien tren portal.
- Rule update:
  Mau naming artifact chung sau save:
  `<ROOT_CODE>__<ARTIFACT_CODE>__DD.MM.YY__<MSDN>.<ext>`.
- Applies to:
  `ADD_WR`,
  `ADD_VIO`,
  `ADD_REVO`,
  va cac session portal khac co save branch tuong tu.

# 2026-05-24 - Non-reproducible high-risk branch from save to submit

- Rule update:
  Tu `SAVE_BRANCH_GATE` tro di, neu portal co the phat sinh `PDF`, `print view`, `man hinh ket qua`, hoac `submit result` chi xuat hien 1 lan, thi branch do duoc danh dau `non_reproducible_high_risk`.
- Rule update:
  Trong branch `non_reproducible_high_risk`, thu tu bat buoc la:
  `trace -> screenshot/html -> download/save artifact -> register portal_snapshots -> click tiep`.
- Rule update:
  Dac biet ap dung cho:
  `In thong tin`,
  `Tai file PDF`,
  `Trinh that / Submit online`,
  `man hinh ket qua sau submit`.
- Why it matters:
  Co phien portal chi cho xuat hien file/PDF/man hinh 1 lan; neu khong bat tai thoi diem do thi khong tai tao lai duoc.

# 2026-05-24 - Rename duplicate VPTH branches by business meaning

- Rule update:
  Tai field `Truong hop vi pham`, 2 dong trung text khong con uu tien goi la `VPTH_01/VPTH_02` trong user-facing/business layer.
- Rule update:
  Doi ten business code thanh:
  `VPTH_LDN` = dong 1, `REV_REASON_TYPE_ID=01`, thu hoi theo Luat Doanh nghiep.
  `VPTH_TA` = dong 2, `REV_REASON_TYPE_ID=90`, thu hoi theo Toa an.
- Trace rule:
  Van phai giu them `technical_node_index` va `portal_option_value` trong trace/checkpoint:
  `VPTH_LDN -> index=1, value=01`
  `VPTH_TA -> index=2, value=90`
- Why it matters:
  Hai dong co text hien thi giong nhau, nen ma user-facing phai phan biet theo nghia vu thay vi chi theo thu tu ky thuat.

# 2026-05-24 - Root branch leaf precedence over aliases

- Rule update:
  Tat ca alias ngan trong ngoac chi la nhan user-facing, khong duoc thay doi cap `ROOT -> BRANCH -> LEAF`.
- Rule update:
  Khi model/user doc ma, phai resolve ve cay goc truoc:
  `ROOT = action/session`,
  `BRANCH = case/section/lane`,
  `LEAF = field/region/upload/button`.

# 2026-05-24 - Reusable skill for portal taxonomy

- Rule update:
  Tach rieng bo ky nang portal thanh skill tai:
  `skills/portal-root-branch-leaf/`.
- Rule update:
  Skill nay dung de tai su dung cho project khac khi can:
  `ROOT -> BRANCH -> LEAF`,
  variant gate,
  duplicate visible label,
  short alias trong ngoac,
  upload row,
  live-risk leaf.

# 2026-05-24 - Portal keep-open mode

- Rule update:
  Bo sung `PORTAL_KEEP_OPEN` vao cau hinh portal.
- Rule update:
  Khi `PORTAL_KEEP_OPEN=true`, `open_portal_browser.py` khong duoc tu dong dong browser sau login thanh cong.
- Rule update:
  Trong keep-open mode, user se tu dong thao tac tren portal va tu dong dong cua so khi xong.

# 2026-05-24 - Portal auto-close after 2 minutes

- Rule update:
  Khi user yeu cau portal tu dong dong sau `2 phut`, dat:
  `PORTAL_POST_LOGIN_HOLD_SECONDS=120`
  va `PORTAL_KEEP_OPEN=false`.

# 2026-05-26 - Print draft PDF naming convention

- Rule update:
  Moi phieu in/draft PDF sau buoc `Luu thong tin` tren portal bat buoc dung naming:
  `DD.MM.YY_<NOI_DUNG_THUC_HIEN>_<CO_QUAN_UPLOAD>_<MSDN>.pdf`.
- Vi du ADD_VIO:
  `26.05.26_ADD_VIO_THUE_0313644161.pdf`.
- Comment guide:
  `DD.MM.YY` = ngay tao phieu in,
  `<NOI_DUNG_THUC_HIEN>` = `ADD_WR`, `ADD_VIO`, `ADD_REVO`, `DEL_WR`,
  `DEL_VIO`, `DEL_REVO`,
  `<CO_QUAN_UPLOAD>` = agency short code nhu `THUE`, `TOAAN`, `THIHANHAN`,
  `CONGAN`, `THANHTRA`, `DKKD`, `OTHER`,
  `<MSDN>` = ma so doanh nghiep.
- Trace rule:
  Khi download/rename PDF, phai ghi checkpoint `post_save_print_draft_completed`
  kem `original_download_name`, `final_pdf_name`, `operation_code`,
  `agency_code`, `ma_so_dn`, va `download_path`.
- Implementation:
  Them worker rieng `portal_print_draft_worker.py` va batch runner
  `run_portal_print_draft_worker.bat` de xu ly nhanh sau `Luu thong tin`.
- Real portal confirmation:
  `VIO_DTL_PRINT_DRAFT` khong download truc tiep. No mo modal
  `#FormPrint`; nut thuc su de tai PDF la `#FormPrint button[type='submit']`.
  Portal suggested filename la `EntViolation.pdf`, project rename thanh
  `27.05.26_ADD_VIO_THUE_0313644161.pdf` trong real run.

# 2026-05-27 - Print draft review gate

- Issue found:
  PDF co the van chua text default cua portal neu user chua review/cap nhat cac CELL
  truoc khi in.
- Rule update:
  Truoc khi bam nut `In` trong modal `#FormPrint`, bat buoc co
  `VIO_PRINT_REVIEW_GATE`.
- Gate behavior:
  Worker quet modal, ghi `post_save_print_review_gate.json`, va mac dinh block
  neu user chua xac nhan review bang `--review-confirmed`. Marker text default
  chi la thong tin phu trong report.
- User override:
  Chi cho in khi user da review va chay voi `--review-confirmed`; file `.bat`
  yeu cau user go `YES`.
- Trace checkpoint:
  `post_save_print_review_gate_blocked` hoac `post_save_print_review_gate_passed`.

# 2026-05-27 - P2 submit approval worker

- Phase update:
  Bat dau phase rieng `P2_SUBMIT_APPROVAL` cho nut `Trinh duyet ho so`.
- Real portal confirmation:
  `VIO_DTL_SUBMIT` mo modal `#SendForDecitionForm`.
  Form action that la `/EntViolation/SendApprove`.
- Required fields:
  `ProcessDecision` bat buoc; normal submit = `APPROVE`.
  `DecisionAssignedUser` bat buoc; user phai chon dung ma nguoi nhan trinh.
  `DecisionReason` la ghi chu optional.
- Implementation:
  Them `portal_submit_approval_worker.py` va `run_portal_submit_approval_worker.bat`.
- Safety:
  Worker mac dinh chi mo modal, fill/capture, ghi `submit_approval_review_gate.json`,
  va block neu thieu `--submit-confirmed` hoac thieu `DecisionAssignedUser`.

# 2026-05-27 - Leadership proposal sheet before submit

- Rule update:
  Truoc khi submit leader, bat buoc in va luu `Phieu trinh lanh dao`.
- Naming:
  `DX_DD.MM.YY_<NOI_DUNG_LIEN_QUAN>_<CO_QUAN_UPLOAD>_<MSDN>.pdf`.
- Mapping update:
  `DecisionAssignedUser` duoc ma hoa thanh `LEADER_01..LEADER_15` trong
  `submit_approval_review_gate.json`; worker chap nhan ca alias va ma portal that.
- Lock trace:
  Submit gate phai trace `IsEntLock` va `IsEntLockChild` neu portal hien thi.
- Safety:
  Worker block neu thieu `--proposal-print-confirmed`, `--submit-confirmed`,
  hoac thieu `DecisionAssignedUser`.

# 2026-05-27 - Submit modal field map from live screenshot

- Mapping update:
  `SUBMIT_DECISION_FIELD` = `De xuat quyet dinh` = `#ProcessDecision`.
  `SUBMIT_LEADER_FIELD` = `Truong phong` = `#DecisionAssignedUser`.
  `SUBMIT_LOCK_ENTERPRISE_STATUS` = `Khoa doanh nghiep` = `[name='IsEntLock']`.
  `SUBMIT_LOCK_CHILD_STATUS` = `Khoa chi nhanh/don vi con` =
  `[name='IsEntLockChild']` neu portal hien.
  `SUBMIT_NOTE_CELL_01` = `Ghi chu` = `#DecisionReason`.
  `SUBMIT_PRINT_DX_BUTTON` = `In phieu de xuat` =
  `a[href='#FormPrintProposedCard']`.
  `SUBMIT_LIVE_BUTTON` = `Trinh duyet` =
  `#SendForDecitionForm button[type='submit']`.
- Real screenshot note:
  User selected `LEADER_11 = Lienntn_HCM1`; `Khoa doanh nghiep = Co`.

# 2026-05-27 - Submit external source payload mapping

- Rule update:
  Modal submit that phai co source-key mapping de doc tu Excel/JSON/AI source.
- Source keys:
  `submit_decision_code`, `submit_leader_code`, `submit_note_text`,
  `submit_lock_enterprise_expected`, `submit_lock_child_expected`,
  `submit_print_dx_confirmed`, `submit_live_confirmed`.
- Worker update:
  `portal_submit_approval_worker.py` doc duoc `--submit-payload-json` va merge
  vao CLI args.
- Example:
  `data/input/submit_approval_payload_example.json`.

# 2026-05-27 - Single active portal browser session

- Issue found:
  Co the xuat hien 2 Chromium/Edge do nhieu worker `--keep-open` va nhieu
  Playwright profile chay song song.
- Canonical rule:
  Mot phase portal that chi nen co 1 active browser automation session. Truoc khi
  mo session moi, neu thay cua so cu/stale thi cleanup session project-owned.
- Safety:
  Chi dong process co command line thuoc project/profile `runtime/portal_*` hoac
  worker `portal_*_worker.py`; khong dong Chrome/Edge ca nhan cua user.
- Tool:
  Them `cleanup_portal_sessions.py` va `cleanup_portal_sessions.bat`.
  Script mac dinh dry-run; chi dong khi co `--kill` hoac user go `YES` trong bat.

# 2026-05-27 - Portal text input source flow

- Rule update:
  Moi text input tren portal phai co source file/source row rieng va trace rieng.
- ADD_VIO source:
  Them `data/input/add_vio_text_input_template.json` lam file nguon cho 1 ho so that.
- Batch source:
  Batch lon dung `submit_actions_add_vio_template.csv` hoac
  `submit_queue_hs_label_template.xlsx`.
- Review gate:
  `text_input_review_confirmed=checked` moi du dieu kien di tiep; neu portal hien
  text area ma source rong thi block tai checkpoint.
- Mapping:
  `CanCu_CELL_01 -> violation_source_text -> #SOURCE_REVOCATION`;
  `LyDo_CELL_02 -> violation_reason_text -> #REASON_REMOVAL`;
  `NoiDung_CELL_03 -> violation_decision_text -> #DECISION_VIOLATION`;
  `NoiNhan_CELL_04 -> violation_received_text -> #RECEIVED_VIOLATION`.

# 2026-05-28 - Phase 2 portal control workbook

- User need:
  Gom input text, file upload, queue action, review gate va tracelog vao 1 workbook de
  user khong can doc SQLite truoc.
- Artifact:
  Tao workbook chinh, hien nam tai
  `data/input/WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx`.
- Architecture:
  Excel = control plane/review UI; SQLite = system of record/tracelog/checkpoint;
  Python worker = executor.
- Resume rule:
  Chay toi dau log toi do; neu dung/lỗi thi dung `Run ID` + `Action Ref` +
  checkpoint cuoi de chay tiep.
- Sheet standard:
  `00_DASHBOARD`, `01_QUEUE`, `02_TEXT_INPUTS`, `03_UPLOAD_FILES`,
  `04_REVIEW_GATES`, `05_CODEBOOK`, `06_SQLITE_LINKS`, `07_TRACELOG_VIEW`.

# 2026-05-28 - Processed sheet after live submit

- Rule update:
  Them sheet `08_DA_XU_LY` trong control workbook de gom ho so da submit that.
- Entry gate:
  Chi dua row vao `08_DA_XU_LY` khi live submit da chay, artifact quan trong da luu,
  va post-submit verify co ket qua.
- Anti-verbose rule:
  Khong tao them qua nhieu sheet cho chi tiet trace; chi tiet sau van link ve
  SQLite/log/PDF.

# 2026-05-28 - Safe-open workbook rebuild

- Issue:
  User khong mo duoc `phase2_portal_control_workbook_template.xlsx`.
- Action:
  Tao safe point, rebuild workbook theo cau truc nhe hon, bo Excel Table object,
  giu freeze pane/filter/validation/style co ban.
- Rule:
  Control workbook uu tien mo on dinh tren Excel/OneDrive hon la format nang.

# 2026-05-28 - P1 scrape trace in control workbook

- User need:
  Khi chay phase scrape bang Excel, neu MSDN trung thi user thay duoc da scrape lan
  thu may va co trace/checkpoint de chay tiep P2.
- Workbook update:
  `01_QUEUE` them cot `Scrape required`, `Scrape sequence`, `Scrape status`,
  `Scrape checkpoint`, `Scrape completed at`, `Ready for P2`, `Scrape trace note`.
- Gate update:
  `04_REVIEW_GATES` them gate `SCRAPE_READY_FOR_P2`.
- Rule:
  `P2 ADD/DEL` chi nen chay sau khi P1 scrape done/pass hoac SQLite current state da
  verify. Duplicate MSDN trong workbook phai co note nho `scrape lan N theo workbook`.

# 2026-05-28 - Control workbook smoke test + dispatcher alias

- Smoke result:
  `phase_excel_dispatcher.py --input data/input/WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx --sheet-name 01_QUEUE --dry-run --skip-backup`
  doc duoc 2 row mau, route `P1=1`, `dead_letter_count=0`, `deferred_count=1`.
- Fix:
  Dispatcher doc duoc header user-facing/song ngu, khong bat user doi header thanh
  key ky thuat.
- P2 defer rule:
  Row P2 chua `Ready for P2=yes/pass/checked` se vao `dispatch_deferred.csv`, khong
  dua vao P2 preflight va khong tinh la loi.
- Workbook fix:
  Sua header/ghi chu tieng Viet bi mojibake bang Unicode-safe write.

# 2026-05-28 - Phase 1 to Phase 2 operation guide

- User need:
  Can huong dan ro bot noi P1 scrape sang P2 nhu the nao.
- Artifact:
  Them `PHASE1_TO_PHASE2_OPERATION_GUIDE.md`.
- Rule:
  P2 chi chay khi `Ready for P2=yes/pass/checked`; neu chua pass thi vao
  `dispatch_deferred.csv`, khong xem la loi.

# 2026-05-28 - WORKFLOW folder for Excel workbooks

- User need:
  Gom cac file Excel workflow vao 1 thu muc rieng de user khong nham lan.
- Folder:
  `data/input/WORKFLOW`.
- Master workbook:
  `00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx`.
- Reference/legacy:
  `10_REFERENCE_PHASE_DISPATCHER__P1_P2_P3__LEGACY.xlsx`;
  `20_REFERENCE_P2_SUBMIT_QUEUE__ADD_DEL_WR_VIO_REVO__LEGACY.xlsx`.
- Rule:
  User thao tac tren `00_MASTER...`; file reference chi dung de doi chieu.
