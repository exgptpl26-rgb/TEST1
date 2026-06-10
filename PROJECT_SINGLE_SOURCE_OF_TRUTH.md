# Project Single Source Of Truth

Tai lieu nay la file tri thuc chinh, duy nhat, uu tien cao nhat cua project.

Rule tong:

- moi noi dung `flow`
- moi noi dung `ky thuat`
- moi noi dung `cau truc`
- moi noi dung `hieu biet`
- moi noi dung `repo/skill/reference`
- moi noi dung `naming/rule/selector strategy`

deu phai duoc cap nhat vao file nay.

Noi ngan gon:

```text
Neu la tri thuc du an, update vao file nay truoc.
```

Trang thai tai lieu:

- file nay = noi luu tri thuc goc
- `README.md` = cua so vao project
- root project = chi giu file core / architecture dang dung
- `docs/ARCHIVE_CLEANUP_20260601/REFERENCE_LEGACY_MD` = noi gom file md cu/reference/legacy, khong update tri thuc moi vao do

---

## 0. Cach doc file nay

Phan loai theo nhom ban chat:

- `Group A - Project Core`
- `Group B - Business Flow`
- `Group C - ASPX Portal Technical`
- `Group D - Data / SQLite / Export`
- `Group E - Automation Rules`
- `Group F - Skills / References / Repo ideas`
- `Group G - Maintenance / Handoff / Backup`

Rule tu dong phan nhom:

- neu lien quan thao tac nghiep vu: vao `Business Flow`
- neu lien quan portal, selector, click, ASPX, field: vao `ASPX Portal Technical`
- neu lien quan DB, export, backup, current_state, append: vao `Data / SQLite / Export`
- neu lien quan retry, checkpoint, bot collector, login mode, save gate: vao `Automation Rules`
- neu lien quan skill, repo, reference, glossary ky thuat: vao `Skills / References / Repo ideas`
- neu lien quan ban giao, portable, cleanup, maintenance: vao `Maintenance / Handoff / Backup`

### 0A. User launcher rule

Rule chinh:

- User-facing entrypoint canonical de run project la `data/INPUT_USER/CONTROL CENTER.08.06.26.bat`.
- Ngoai launcher GUI chinh, co the duy tri 1 launcher BAT co dien de fallback:
  `data/INPUT_USER/CLASSIC MENU.08.06.26.bat`.
- `CONTROL CENTER.08.06.26.bat` mac dinh phai mo GUI `Control Center`, khong de user lan vao
  nhieu thu muc input hay nho qua nhieu launcher con.
- `CONTROL CENTER.08.06.26.bat` phai tu goi `launchers/setup.bat` neu may chua co
  `local runtime`, de user khong can di qua them bat launcher trung gian.
- Neu GUI tren may hien tai phan hoi cham, launcher co dien BAT duoc phep ton tai
  de user chay nhanh theo menu van ban va goi cung cac worker core.
- Control Center mac dinh la native PC GUI (`project_run_gui.py`/Tkinter) de
  phan hoi nhanh hon web UI. Web Control Center (`project_run_web.py`) chi la
  fallback/diagnostic mode khi user can browser UI hoac Tkinter khong san sang.
- `CONTROL CENTER.08.06.26.bat` khong goi `pythonw.exe` truc tiep vi neu GUI crash se im lang
  va user khong biet loi. Entry bat phai goi `launch_control_center.py`, ghi log
  vao `runtime/control_center_logs`, thu native GUI truoc va fallback sang web UI
  neu native GUI loi.
- Neu Tkinter/Tcl bao `Can't find a usable init.tcl`, khong tiep tuc ep Tkinter
  trong launcher. Launcher phai fail-fast, ghi log, va fallback web UI. Neu can
  native PC GUI that su tren may co Tcl/Tk hong, uu tien WinForms/PowerShell GUI
  hoac sua portable Python runtime thay vi tiep tuc patch Tkinter UI.
- GUI `Control Center` phai co cac khung tach ro bang mau/bo cuc:
  - `Flow dieu phoi`
  - `Nguon MSDN`
  - `Dieu khien run`
  - `Quan sat he thong`
  - `Cong cu nhanh`
  - `Log live`
- De tranh roi mat, GUI uu tien bo cuc nhe:
  - `Quan sat he thong` de tren
  - `Cong cu`, `Task`, `Log` dat trong tab, khong day het ra cung luc
  - mau nen phai nhe, khong dung nen dam trung voi header
  - log mac dinh nen sang, chi dung state color de nhan manh
- GUI khong nen block perceptual startup de quet qua nhieu status ngay luc mo.
  Uu tien hien cua so truoc, sau do moi refresh observability sau mot nhip ngan.
- Observability nhe/nhanh:
  - Tkinter main loop khong duoc tu quet filesystem/runtime nang trong chu ky refresh.
  - Phan quet status nang phai chay background thread, tra snapshot ve queue, roi main
    thread chi ap dung ket qua len `StringVar`.
  - Cac status filesystem/runtime nen di qua 1 lop cache nho theo `signature`
    (`mtime_ns`, `size`, hoac marker-target stat`) de moi chu ky chi recompute delta,
    khong quet lai toan bo neu du lieu chua doi.
- Rule launcher stamp:
  - `config/launcher_version.env` la noi giu `LAUNCHER_DAY_STAMP`
  - launcher BAT va portable references phai doc/cap nhat theo stamp nay
  - khi update project theo ngay moi, chay:
    `py -3 update_launcher_version.py --stamp dd.mm.yy`
    de rename file launcher va update references thay vi sua tay tung noi
- Runtime local rule:
  - Python runtime/Playwright/pip cache phai dat ngoai OneDrive theo
    `config/local_python_runtime.bat`
  - mac dinh runtime root la
    `%LOCALAPPDATA%\AIAGENT-PROJECT\business-violation-system`
  - moi launcher active phai goi `launchers/resolve_local_runtime.bat`
    truoc khi dung Python
  - `launchers/setup.bat` la script self-heal cho may moi:
    thieu thi tao runtime local, co roi thi dung lai va cai them package con thieu
  - khong quay lai mo hinh repo-local `venv` trong OneDrive vi de gay lag sync
    va tang rui ro loi runtime
- GUI phai giup user vua dieu khien, vua quan sat duoc workbook/runtime/artifact
  moi nhat trong cung mot man hinh.
- Rule GUI update:
  - moi khi project co feature moi co tac dong user-facing, phai danh gia xem
    feature do co can them vao `Control Center` hay khong
  - neu feature la phase chinh, lane review, export, debug, hay diem quan sat
    user thuong dung, uu tien dua vao GUI thay vi bat user lan vao file/script rieng
  - khong them feature vao GUI theo kieu chat nhoi; phai dat dung nhom
    `Flow dieu phoi`, `Quan sat he thong`, `Cong cu nhanh`, hoac nhom tuong duong
  - neu feature moi tao ra mot quyet dinh nghiep vu hay quyet dinh van hanh,
    GUI phai lo ra diem chon ro rang de user quyet dinh, khong am tham mac dinh
    theo huong co rui ro
  - moi feature moi dua vao GUI phai co wording de user hieu:
    `dang lam gi`, `anh huong den dau`, va `dung lai o buoc nao`
- `P1.5` khong nen lo ra nhu mot phase user-facing rieng tren GUI.
  User chi can thay 3 lua chon:
  - `Run P1 - Chi scrape`
  - `Run P1 - Scrape + 00_MASTER`
  - `Run P1 - Tao MS_BOOK lane`
- File nay phai giai thich ro tung nhom thao tac truoc khi chay: input/master,
  P1 scrape, tiep tuc prepare cho P2, P2 queue/submit, P3 export, SQLite review,
  debug Chromium.
- Worker mac dinh uu tien clipboard: user copy batch MSDN tu Excel/text roi bam
  `Enter`. Tool phai hieu MSDN theo dong/cot hoac text ngan cach bang dau phay,
  dau cham, hai cham, cham phay, khoang trang. Van phai ho tro file
  `.txt/.md/.csv/.json/.xlsx` va paste truc tiep. Dau vao chuan cho worker la CSV
  `ma_so_dn` sinh trong `runtime/worker_inputs`.
- Moi input user-facing tu GUI/Control Center phai normalize qua
  `prepare_worker_msdn_input.py` truoc khi dua vao import, P1 worker, hoac
  phase intake. Khong cho tung phase tu doc file `.txt`/paste rieng neu co the
  dung CSV chuan `ma_so_dn`, vi file text co the xuong dong hoac ngan cach bang
  dau phay/cham phay/dau hai cham/dau cham/khoang trang.
- Rule workbook cho flow `P1 scrape va prepare cho P2`:
  truoc khi chay `phase_intake_flow.py`, GUI/phuong thuc run phai import batch
  MSDN vao `01_QUEUE` bang `import_msdn_to_master_workbook.py`, sau do moi scrape,
  sync ket qua P1 vao workbook, va cuoi cung moi sync draft P2. Neu bo qua buoc
  import P1 ban dau, workbook co the chi lo ra action P2 va user tuong nham file
  `.txt` chi doc duoc 1 dong.
- Khong bat user phai hieu tung launcher con trong `launchers/`.
- `launchers/` la thu muc launcher ky thuat dang dung. Thu muc `run/` duplicate
  va cac root `.bat` phu da duoc archive vao `docs/ARCHIVE_CLEANUP_20260531/`
  de root project khong bi roi.
- Output folder rule: user-facing va runtime output roots phai doc tu
  `config/output/output_user_config.json` khi co the. Cac key chinh:
  `portal_output_root`, `runtime_root`, `worker_input_dir`, `debug_profile_dir`,
  `export_menu_path`. Khong hard-code them output folder moi trong `.bat`/worker
  neu da co the dua vao config nay.
- Secret isolation rule:
  - tat ca `api key`, `username`, `password`, `DB_URL`, va secret tuong tu phai
    di vao `config/private.secrets.env`
  - repo public-safe chi giu template va public config; khong giu secret that trong
    `config/portal.env`, `config/database.env`, README, hay code
  - neu public repo, file can xoa/giu private la `config/private.secrets.env`
  - loader chuan la `config/env_paths.py`: nap file config cong khai truoc, roi nap
    `private.secrets.env` de secret that ghi de len
- Headroom rule: `Headroom` la lane optional cho context/handoff. No co the lo ra
  trong GUI hoac launcher ky thuat, nhung khong duoc chen vao worker portal, SQLite
  production flow, hay export runtime lane.
- Mac dinh `Headroom` phai uu tien `repo core compact context`. Chi khi user muon
  doc lai/doc het/audit full thi moi mo profile doc sau hon.
- Phase folder runner rule: `data/INPUT_USER/<phase folder>/RUN_*.bat` duoc phep
  ton tai de user chay rieng tung phase ma khong can mo workbook. Cac file nay phai
  la shortcut mong goi ve `launchers/` hoac script trung tam, khong copy logic lon.
- Portable run rule:
  - bundle mang sang may Windows khac phai co 1 root entrypoint duy nhat la
    `data/INPUT_USER/CONTROL CENTER.08.06.26.bat`
  - tren may dich, user mo `data/INPUT_USER/CONTROL CENTER.08.06.26.bat`;
    neu chua co local runtime thi file nay tu goi `launchers/setup.bat`
  - source machine build bundle bang `BUILD_PORTABLE_BUNDLE.bat` hoac
    `build_portable_bundle.py`
  - portable bundle phai dong goi theo cau truc hien tai
    `data/INPUT_USER/CONTROL CENTER.08.06.26.bat` + `launchers/` + config/data core, khong
    dua theo root/run launcher legacy cu
- Live submit/approval phai co menu canh bao va gate rieng; khong gop vao
  default/one-click flow.

### 0B. Portal browser session rule

Rule chinh:

- Chi duoc co 1 active portal automation session cho 1 phase dang thao tac that.
- Neu thay 2 Chromium/Edge do project mo, phai cleanup session cu truoc khi tiep tuc.
- Khong kill Chrome/Edge ca nhan cua user; chi dong process co command line tro vao
  `runtime/portal_chromium_profile`, `runtime/portal_edge_profile`,
  `runtime/portal_profile_*`, hoac worker `portal_*_worker.py`.
- `--keep-open` chi dung khi can user/manual review. Sau khi xong review, phai dong
  session hoac chay `cleanup_portal_sessions.bat`.
- Worker chi duoc chon 1 browser engine theo `PORTAL_BROWSER_KIND`; khong fallback
  mo them browser engine thu hai trong cung mot run.
- Neu can do latency, chi mo nhieu tab/page trong cung 1 browser context, khong mo
  dong thoi Chromium va Edge.
- P1/P2 worker phai trace `portal_browser_engine_selected` de biet dang dung
  `chromium` hay `edge`.

Tool chuan:

- `cleanup_portal_sessions.py` = dry-run/list process project-owned.
- `cleanup_portal_sessions.py --kill` = dong session project-owned.
- `cleanup_portal_sessions.bat` = ban de user chay, co confirm `YES` truoc khi dong.

### 0C. Portal text input source rule

Rule chinh:

- Moi text input tren portal phai co source file/source row ro rang, khong hard-code
  trong worker.
- Moi action row co text rieng; khong dung 1 text chung cho tat ca WR/VIO/REVO.
- Text input phai di qua `review gate` truoc khi bam `Luu thong tin`, `In du thao`,
  hoac `Trinh duyet ho so`.
- Neu portal variant lam thay doi so text area visible, worker phai trace
  `visible_text_field_count` va chi fill field dang visible.

Nguon input hien tai:

- `data/input/add_vio_text_input_template.json` cho 1 ho so ADD_VIO dang thao tac that.
- `data/input/submit_actions_add_vio_template.csv` hoac
  `data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx` cho batch lon.
- `data/input/submit_approval_payload_example.json` cho modal trinh that
  `P2_SUBMIT_APPROVAL`, key `submit_note_text`.

ADD_VIO text mapping:

```text
CanCu_CELL_01 -> violation_source_text -> #SOURCE_REVOCATION
LyDo_CELL_02 -> violation_reason_text -> #REASON_REMOVAL
NoiDung_CELL_03 -> violation_decision_text -> #DECISION_VIOLATION
NoiNhan_CELL_04 -> violation_received_text -> #RECEIVED_VIOLATION
```

### 0D. Phase 2 control workbook rule

Workbook chuan:

```text
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Huong dan van hanh noi P1 -> P2:

```text
PHASE1_TO_PHASE2_OPERATION_GUIDE.md
```

Kien truc:

- Excel = control plane / queue UI / review UI.
- SQLite = system of record / du lieu that / tracelog / checkpoint / resume state.
- Portal worker = executor doc queue, chay portal, ghi nguoc log/checkpoint.
- `data/INPUT_USER` = noi user thao tac input chinh.
- `data/input` = legacy/reference, khong phai noi thao tac chinh sau rule input moi.
- Config input user nam tai `config/input/input_user_config.json`.

Scale-up operating model:

- `00_MASTER_CONTROL_WORKBOOK...xlsx` khong phai noi kiem tra trang thai van hanh chinh.
- `00_MASTER` chi la control workbook: bot doc lenh, phase, queue, text input,
  upload mapping, review gate, va cac batch dang dieu khien.
- Flow lane workbook `MS_BOOK` la huong van hanh A de giam do roi va giam loi khi
  `00_MASTER` qua lon. `00_MASTER` van ton tai nhu control plane nguon, nhung user co
  the thao tac tren workbook lane theo ngay thay vi nhet moi nghiep vu vao cung 1 file.
- SQLite moi la `system of record` cho trang thai that cua ho so:
  scrape, queue, review, submit, verify, failed, retry, deferred, checkpoint,
  trace, action id, va result payload.
- User can xem tinh trang ho so da trinh/chua trinh/can retry/can review thi xem
  export/report sinh tu SQLite, khong dua vao viec mo `00_MASTER`.
- Export/report tu SQLite la read-only snapshot cho user theo doi, doi chieu,
  loc, gui bao cao, hoac audit. Neu export cham/loi, chay lai export tu SQLite;
  khong sua nguoc export de thay the DB.
- User-facing Excel export khong duoc phinh thanh raw history vo han. Mac dinh export
  phai la snapshot/latest-state hoac view da curate tu SQLite; lich su/audit day du
  giu trong SQLite va chi xuat full khi user yeu cau ro.
- Workbook export `.xlsx` phai co sheet search index gon `00_Tim_kiem` neu config
  bat tinh nang nay: mot dong index cho mot dong du lieu export, gom `MSDN`, ten
  doanh nghiep, status, sheet/dong nguon, link mo dong nguon, va search text da
  gioi han do dai. Khong tao index theo tung cell neu se lam file day va kho loc.
- Dashboard/codebook rule:
  - `00_DASHBOARD` la sheet hub cho user, gop overview workflow va codebook nhanh.
  - Khong tach rieng `05_CODEBOOK_MASTER` neu noi dung chi de user tra ma/hieu flow.
  - Trong `00_DASHBOARD` phai chia khu ro rang: `workflow`, `where to enter`,
    `critical rules`, `quick links`, `operation/cell/date rules`, `ID/linking`.
  - Muc tieu la giam so sheet user phai chuyen qua lai nhung van giu `00_NAV`
    lam menu dieu huong nhanh.
- Khi scale lon, `00_MASTER` nen giu nhe theo batch dang lam; khong bien workbook
  thanh database lich su dai han.
- Quy uoc `MS_BOOK`:
  - thu muc ngay: `data/INPUT_USER/MS_BOOK__dd.mm.yy`
  - file lane:
    - `MS_BOOK_1_WR__dd.mm.yy.xlsx`
    - `MS_BOOK_2_VIO_REVO__dd.mm.yy.xlsx`
    - `MS_BOOK_3_OTHER__dd.mm.yy.xlsx`
  - neu thu muc trung ngay da ton tai thi xoa toan bo va tao lai, chi giu 1 bo moi nhat
  - lane `WR` = `ADD_WR`, `DEL_WR`
  - lane `VIO_REVO` = `ADD_VIO`, `DEL_VIO`, `ADD_REVO`, `DEL_REVO`
  - lane `OTHER` = `MIXED_REVIEW` va cac ho so khac khong thuoc 2 lane tren
  - chi tao workbook cho lane co du lieu, lane rong thi skip
  - `P1_SCRAPE` row duoc phep copy sang nhieu lane workbook neu cung MSDN can duoc
    dung lam current-state context cho lane do
- Rule van hanh `MS_BOOK`:
  - GUI `Control Center` co them flow `Run P1 - Tao MS_BOOK lane`
  - flow nay chay: normalize input -> import workbook -> `phase_intake_flow.py` ->
    `sync_worker_results_to_master_workbook.py` ->
    `sync_phase_intake_draft_to_master_workbook.py` ->
    `build_ms_lane_workbooks.py`
  - neu `00_MASTER` dang mo trong Excel, `build_ms_lane_workbooks.py` co the bi lock;
    phai bao user dong workbook truoc khi tao `MS_BOOK`
- Neu OneDrive sync cham hoac sinh conflict, uu tien de active SQLite/runtime tren
  local disk, sau do chi copy/sync backup va export/report sang OneDrive.
- `Run ID`, `Action Ref`, `MSDN`, va `SQLite action id` la khoa noi giua
  workbook control, SQLite, runtime log, va export/report.

Sheet chuan:

- `00_DASHBOARD`: huong dan nhanh + codebook nhanh trong cung 1 sheet hub.
- `01_QUEUE`: 1 row = 1 action tren 1 BHS/MSDN.
- `02_TEXT_INPUTS`: text input dang `wide`, 1 row = 1 action/text group, cac CELL portal la cac cot.
- `03_UPLOAD_FILES`: file upload theo co quan/row portal.
- `04_REVIEW_GATES`: checklist pass/block.
- `06_SQLITE_LINKS`: view/table SQLite de drill down.
- `07_TRACELOG_VIEW`: mirror/log nhanh, khong thay the SQLite/export.
- `08_DA_XU_LY`: sheet ho tro dieu phoi ho so da submit that, khong phai lich su
  chinh khi scale lon; trang thai chinh phai lay tu SQLite export/report.

ID guide cho user:

- `data/INPUT_USER/ID_CODEBOOK_GUIDE.md` = bang chu giai `MSDN`, `Run ID`,
  `Action Ref`, `Text Ref`, `Upload group ref`, `Review gate ref`,
  `SQLite action id`, va dinh huong `BHS ID` / `Work Item ID`.

Resume rule:

- Neu bi dung, khong can lam lai tu dau neu SQLite co checkpoint hop le.
- Tim bang `Run ID` + `Action Ref`, xem checkpoint cuoi, sua Excel/source neu can,
  roi rerun dung action.
- Neu portal ASPX state khong con an toan, worker phai ve safe root va replay tu
  checkpoint da trace, khong dung back/forward tuy tien.

Rule moi cho `02_TEXT_INPUTS`:

- `Text Ref` khong con chi la `TXT_001` chung chung.
- `Text Ref` co the mang thong tin so o text visible:
  - `TXT04_001`
  - `TXT03_001`
- `Portal text field count` = so o text that dang mo tren portal.
- Navigation rule:
  - `01_QUEUE` phai co cot `Mo sheet 02 (Open text inputs)` de user bam mo
    thang dong `02_TEXT_INPUTS` tuong ung theo `Action Ref`.
  - `02_TEXT_INPUTS` phai co cot `Quay lai sheet 01 (Back to queue)` de quay
    ve dong action goc trong `01_QUEUE`.
  - Link khong duoc noi theo `MSDN` don thuan; khoa bat buoc la `Action Ref`,
    vi mot MSDN co the co nhieu WR/VIO/REVO va co the vua add vua del.
  - Moi action `ADD_WR`, `ADD_VIO`, `ADD_REVO`, `DEL_WR`, `DEL_VIO`, `DEL_REVO`
    phai co mot row dai dien trong `02_TEXT_INPUTS`.
  - Neu action khong co text portal rieng, van tao row `TXT00_ACTION_CONTROL`
    voi `Portal text field count = 0` de user review/xac nhan va bot co khoa
    `Action Ref`/`Record ID` thong nhat.
  - Neu current state scrape dan den `MIXED_REVIEW` va chua co quyet dinh
    `ADD/DEL` cu the, workbook khong duoc im lang. Phai sinh row dieu phoi
    `MIXED_REVIEW` trong `01_QUEUE`, `02_TEXT_INPUTS`, va `04_REVIEW_GATES`
    de user thay ro ho so nay can chon action tiep theo.
- `Text layout variant` = ma nhom layout text, vi du `TXT04`, `TXT03`.
- Code phai doc duoc ca:
  - layout cu `long rows`
  - layout moi `wide columns`

P1 scrape trace rule:

- `P1_SCRAPE` la phase nen chay truoc `P2 ADD/DEL` khi can current state moi nhat.
- Control workbook khong tao sheet rieng cho scrape; scrape duoc quan ly trong
  `01_QUEUE` bang cac cot `Scrape required`, `Scrape sequence`, `Scrape status`,
  `Scrape checkpoint`, `Scrape completed at`, `Ready for P2`, va `Scrape trace note`.
- Neu `MSDN` bi trung trong workbook, `Scrape sequence` dem lan scrape theo thu tu row
  trong workbook. Vi du cung 1 MSDN co 2 row `P1_SCRAPE` thi row sau ghi
  `scrape lan 2 theo workbook`.
- Sau khi scrape pass, worker phai cap nhat `Scrape status=done`,
  `Scrape checkpoint=company_profile_scraped`, va cho phep gate
  `SCRAPE_READY_FOR_P2`.
- P2 text input/action queue se dung current state tu lan P1 scrape moi nhat de tiep
  tuc, khong tu y ADD/DEL neu chua co scrape/current-state verify.
- Dispatcher phai doc duoc header user-facing cua control workbook bang alias, vi du
  `MSDN (Ma so DN)` -> `ma_so_dn`, `Phase (Pha)` -> `hs_phase_code`,
  `Operation (Nghiep vu)` -> `hs_action_code`.
- Neu row P2 chua san sang (`Ready for P2` khong phai yes/pass/checked), dispatcher
  phai dua vao `deferred`, khong dua vao P2 preflight va khong ghi dead letter.

Processed sheet rule:

- `08_DA_XU_LY` chi nhan ho so da trinh that, da in/luu artifact can thiet, va da co
  post-submit verify.
- Draft, review-only, blocked, hoac failed truoc submit khong duoc dua vao sheet nay.
- De tranh verbose workbook, khong tao them sheet moi neu thong tin chi tiet co the
  link ve SQLite/log/PDF.
- Khi scale lon, user khong dung `08_DA_XU_LY` lam bao cao trang thai chinh; dung
  export/report tu SQLite de xem `submitted`, `not submitted`, `failed`, `retry`,
  `deferred`, va `needs_review`.

Workbook compatibility rule:

- Control workbook uu tien format nhe: freeze pane, autofilter, validation, style co ban.
- Rule italic workbook:
  - Text user nhap = chu dung.
  - Text portal sinh ra = chu dung.
  - Noi dung tool/project tao ra = chu nghieng.
  - Header workbook phai de doc va tach khoi data row; uu tien nen sang, chu dam vua phai.
- `01_QUEUE` phai group row cung `MSDN` lien nhau sau khi compact/sort.
  Cac row cung doanh nghiep duoc phep an bot thong tin lap lai nhu `Ten cong ty`
  de de doc hon. `MSDN` van giu tren moi row neu formula/gate dang can khoa nay.
- Khong bat buoc dung Excel Table object neu no lam file kho mo tren Excel/OneDrive.
- Truoc khi thay workbook, tao safe point trong `runtime/safe_points`.

### 0A. Document status index

#### PRIMARY

La file nen doc va nen cap nhat thuong xuyen:

- `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`
- `README.md`
- `HANDOFF.md`
- `PROJECT_RULE_CHANGELOG.md`
- `config/CONFIG_GUIDE.md`

#### REFERENCE

La file tham chieu con gia tri, co the can mo khi lam viec chi tiet:

- `ADD_VIO_REAL_CHECKLIST.md`
- `BACKUP_AND_DATA_PORTABILITY_RULES.md`
- `BATCH_INPUT_1000_OPERATING_RULES.md`
- `BILINGUAL_MODEL_DATA_DICTIONARY.md`
- `BUSINESS_OPERATION_PLAYBOOK.md`
- `BUSINESS_PHASE_TEMPLATE.md`
- `CANONICAL_INPUT_SCHEMA.md`
- `COMMENT_GUIDE_AND_STORAGE_MAP.md`
- `ENTERPRISE_SCALE_BEHAVIOR_POLICY_MODEL.md`
- `EXPORT_STRATEGY.md`
- `FULL_INSTALLATION_GUIDE_NEW_MACHINE.md`
- `MEDIA_TRACELOG.md`
- `PHASE_2_1_ADD_INSERT_PLAYBOOK.md`
- `PHASE_2_1_ADD_REVO_CREATE_STANDARD.md`
- `PHASE_2_1_ADD_WR_CREATE_STANDARD.md`
- `PHASE_2_1_ADD_WR_FORM_MAPPING.md`
- `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`
- `PHASE_2_2_DEL_REVO_STANDARD.md`
- `PHASE_2_2_DEL_VIO_STANDARD.md`
- `PHASE_2_2_DEL_WR_STANDARD.md`
- `PHASE_2_2_REMOVE_DELETE_PLAYBOOK.md`
- `PHASE_2_DECISION_CARD_GUIDE.md`
- `PHASE_2_MIXED_BHS_PDF_QUEUE_FRAMEWORK.md`
- `PHASE_2_REVIEW_UPDATE_PLAYBOOK.md`
- `PHASE_2_SUBMIT_ONLINE_PLAYBOOK.md`
- `PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md`
- `PHASE_3_STEP_BY_STEP_CASEBOOK.md`
- `PHASE_DISPATCHER_PLAYBOOK.md`
- `PHASE_EXPORT_FILE_GUIDE.md`
- `PHASE_INTAKE_FLOW_PLAYBOOK.md`
- `PORTABLE_DEPLOYMENT_GUIDE.md`
- `PORTAL_FORM_CODEBOOK.md`
- `PORTAL_HISTORY_LOG_MAPPING.md`
- `PORTAL_REAL_STRUCTURE_CHECKPOINT_20260515.md`
- `PORTAL_SCREENSHOT_ANALYSIS.md`
- `PORTAL_SUBMIT_ACTION_CATALOG.md`
- `PORTAL_UI_AUTOMATION_RULES.md`
- `PORTAL_UI_TREE_AND_COLOR_RULES.md`
- `PROFILE_SCRAPE_EXAMPLE.md`
- `PROJECT_ARCHITECTURE_MINDMAP.md`
- `PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md`
- `SQL_BILINGUAL_LEARNING_GLOSSARY.md`
- `SQL_PRACTICE_STEP_01_CURRENT_DB.md`
- `SQL_PRACTICE_STEP_02_CURRENT_DB.md`
- `SQL_PRACTICE_STEP_03_CURRENT_DB.md`
- `SQLITE_LOCAL_OPERATING_PLAN.md`

#### LEGACY

La file cu, file redirect, hoac file da bi thay the boi file chinh:

- `CLEANUP_LOG.md`
- `EVIDENCE_UPLOAD_EXAMPLE.md`
- `FLOW_EXAMPLE.md`
- `MASTER_PLAN_AND_STANDARD_FLOW.md`
- `PHASE_2_PORTAL_TO_SUPABASE_MAPPING.md`
- `PORTAL_FIELD_NAMING_STANDARD.md`
- `PORTAL_TO_SUPABASE_FIELD_MAPPING.md`
- `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`
- `PROJECT_PROGRESS_AND_NEXT_STEPS.md`
- `SUPABASE_DATA_MODEL_PHASE_1A.md`
- `SUPABASE_KNOWLEDGE_BASE.md`
- `SUPABASE_OBSIDIAN_NOTE.md`
- `SUPABASE_OPERATION_CATALOG.md`

Rule:

- `PRIMARY` = file song
- `REFERENCE` = file doc khi can chi tiet
- `LEGACY` = khong nen cap nhat noi dung goc nua, chi giu de tro link/doi chieu an toan
- Sau cleanup 2026-05-29, phan lon `REFERENCE` va `LEGACY` da duoc gom vao
  `docs/ARCHIVE_CLEANUP_20260601/REFERENCE_LEGACY_MD` de root nhe hon.
- Neu can cap nhat rule/flow/technical knowledge, cap nhat vao file nay truoc,
  khong tao them nhieu file `.md` moi o root neu khong that su can.

### 0F. Project cleanup / lightweight structure rule

Rule chinh:

- Root chi nen hien file user can mo thuong xuyen, file architecture, file code, va runner.
- File tai lieu cu/reference/legacy gom vao `docs/ARCHIVE_CLEANUP_20260601/REFERENCE_LEGACY_MD`.
- Script generator/workbook migration/history khong thuoc lane chay that gom vao
  `docs/ARCHIVE_CLEANUP_20260601/root_noncore_scripts`.
- Cache co the xoa: `.ruff_cache`, `__pycache__`, runtime smoke/test tmp.
- Browser profile cu co the xoa khi `cleanup_portal_sessions.py` bao khong co session dang chay.
- Khong xoa:
  - `data/business_violation.sqlite`
  - `data/INPUT_USER`
  - `portal_outputs`
  - `config`
  - trace that trong `runtime/portal_print_draft` va `runtime/portal_submit_approval`
- Neu cleanup lon, tao safe point trong `runtime/safe_points/cleanup_pre_<timestamp>` truoc.

---

## Group A - Project Core

### A1. Muc tieu

Project nay dung de:

- tra cuu doanh nghiep tren portal
- scrape thong tin doanh nghiep
- quan tri du lieu local
- chuan bi queue nghiep vu
- submit online add/remove warning/violation/revocation
- upload PDF/evidence
- verify ket qua
- ghi lai trace/checkpoint/log vao SQLite
- export du lieu sach de review, backup, migrate

### A2. Operating brain

```text
Python = engine thuc thi scrape / add / del / export / verify
SQLite = kho du lieu + queue + log + checkpoint + review view
Portal = nguon du lieu that + noi submit nghiep vu that
Export = lop xuat du lieu cho user, Excel/CSV/Office/reporting
```

### A3. Database strategy

```text
SQLite local = primary operational database
Supabase/Postgres = deferred fallback / migration target
```

Rule:

- hien tai van hanh chinh tren SQLite
- Supabase chi la phuong an du phong hoac chuyen doi sau nay

---

## Group B - Business Flow

### B1. Tong flow

```text
Input
-> portal lookup
-> BHS root
-> scrape / queue classification
-> review
-> add/remove/submit
-> verify
-> writeback SQLite
-> export / backup / migrate if needed
```

### B2. Flow chi tiet

```text
Input: MD / Excel / CSV / Portal / Manual
-> Python ingest
-> Validate + normalize
-> Portal login/open
-> Search enterprise
-> Neu co ket qua: click ten doanh nghiep
-> Tao / cap nhat ROOT = BHS_<MSDN>
-> Scrape / build queue / review counts
-> Neu P2: vao lane ADD hoac DEL
-> Save branch
-> Submit online
-> Verify result
-> Ghi SQLite
-> Export / Backup
```

### B3. Phase model

```text
P1 = scrape / lay thong tin
P2 = submit online / queue / review / add / del
P3 = export / writeback / review output
```

### B4. Main subphase

```text
P2.1 ADD = them canh bao / vi pham / thu hoi / nguon khac
P2.2 DEL = go bo / xoa canh bao / vi pham / thu hoi
```

### B4A. Rule quan he VIO - REVO

Rule nghiep vu:

- `VIO (Violation)` va `REVO (Revocation)` co the la 2 action rieng, nhung trong cac
  case `VPTH_*` thi `REVO` la nhanh theo sau cua `VIO`.
- Khong duoc mac dinh xem `ADD_REVO` la doc lap 100% neu `ADD_VIO` truoc do da mo ra
  nghia vu thu hoi.

Phan loai:

```text
Case 1: VIO doc lap
-> chi tao ADD_VIO / DEL_VIO

Case 2: VIO dan den thu hoi
-> tao ADD_VIO truoc
-> save / print / submit / verify
-> neu can xu ly thu hoi that
-> tao ADD_REVO co lien ket voi VIO vua tao
```

Rule lien ket:

- `VIO` = action root cua vi pham.
- `REVO` = action child/follow-up khi co nghiep vu thu hoi.
- `REVO` khong thay the `VIO`; no la action rieng nhung phai trace duoc quan he.

Gan han, khi workbook chua redesign:

- tiep tuc dung `Action Ref` lam khoa chinh
- ghi them lien ket trong `User note` hoac payload note:
  - `related_vio_action_ref=<...>`
  - `related_revo_action_ref=<...>`
  - `relation_type=vio_to_revo`

Workbook hien tai:

- da co `Ma ban ghi (Record ID)` tren `01_QUEUE`, `02_TEXT_INPUTS`,
  `03_UPLOAD_FILES`, va `04_REVIEW_GATES`.
- da co 3 field quan he tren `01_QUEUE`:
  - `Ma thao tac lien quan (Related action ref)`
  - `Loai quan he (Relation type)`
  - `Ma nhom quan he (Relation group ref)`

`Record ID` canonical:

```text
REC__<MSDN>__<BUSINESS>__<ACTION>__<SEQ>
```

Vi du:

```text
REC__0318536346__SCRAPE__P1_SCRAPE__001
REC__0318536346__WR__ADD_WR__001
REC__0313752449__VIO__ADD_VIO__001
REC__0313752449__REVO__ADD_REVO__001
```

Rule lan truyen:

- `01_QUEUE` la sheet cha tao `Record ID`.
- `02_TEXT_INPUTS`, `03_UPLOAD_FILES`, `04_REVIEW_GATES` phai mang lai dung
  `Record ID` cua action tuong ung.
- `Action Ref` la id thao tac; `Record ID` la id ban ghi nghiep vu doc duoc boi user.
- `Related action ref` noi action con ve action cha gan nhat.
- `Relation group ref` gom cac action cung mot chuoi ho so, thuong la `P1_SCRAPE`
  root action.

Rule xu ly trung:

- Khong coi `MSDN` trung la loi tuyet doi. Mot MSDN co the co nhieu lan
  `P1_SCRAPE`, nhieu action, hoac vua ADD vua DEL.
- Khi import MSDN vao `01_QUEUE`, default chi bo trung trong cung batch input
  vua nhap. Neu MSDN da co trong workbook tu batch truoc, batch moi van duoc
  append de tao lan scrape moi.
- Khi sync prepare sang P2, duplicate key khong phai chi la `MSDN + operation`.
  Tool chi update action cu khi cung `MSDN`, cung `operation`, va cung
  `source_row_ref`.
- Neu cung `MSDN + operation` nhung khac `source_row_ref`, tool phai tao action
  moi voi suffix tiep theo va `Record ID` moi.
- `phase_intake_flow` phai ghi `source_row_ref` den muc row, vi du
  `<source_file>#row=<n>`, de record duplicate co the phan biet duoc.

`Relation type` khuyen nghi:

```text
independent
vio_to_revo
revo_from_vio
parallel_review
replacement_flow
```

Case uu tien ap dung rule nay:

- `VPTH_LDN`
- `VPTH_TA`

Flow khuyen nghi:

```text
ADD_VIO
-> CASE_CODE = VPTH_LDN / VPTH_TA
-> neu nghiep vu tiep theo la thu hoi
-> ADD_REVO
-> REVO phai co lien ket ve Action Ref cua VIO
```

Rule waiting window:

- Sau khi `ADD_VIO` da execute xong, co the cho 1 khoang thoi gian `N` roi moi chuyen
  sang `ADD_REVO`.
- `N` mac dinh = `10 ngay`.
- `N` nam trong config:
  `config/input/input_user_config.json -> follow_up_defaults -> vio_to_revo_wait_days_default`
- User duoc phep doi `N`.

Rule workbook/system:

- `08_DA_XU_LY` la noi theo doi `REVO due date` va `REVO follow-up status`.
- `01_QUEUE` la noi sinh row `ADD_REVO` follow-up khi den han.
- Script he thong:
  `sync_vio_revo_followup.py`

### B5. ROOT -> BRANCH -> LEAF

```text
ROOT = BHS_<MSDN>
BRANCH = phase / lane / option / post-save branch
LEAF = field / text cell / button / row / upload / verify leaf
```

Rule:

- so thu tu reset theo moi ROOT
- moi thao tac phai gan duoc vao root dang active

---

## Group C - ASPX Portal Technical

### C1. Ban chat web

Web nay phai duoc xem la:

```text
ASPX portal / ASP.NET Web Forms / stateful business portal
```

Dau hieu:

- `.aspx`
- form lon
- hidden field
- postback / partial postback

### C2. ADD_VIO pre-save autofill rule

Rule moi cho `ADD_VIO`:

- co the dung script de `pre-fill` truoc save
- chi duoc auto-dien o lop `pre-save`
- chua bam `LuuThongTin_BUTTON` tu dong neu chua qua review

Lop autofill hien tai:

```text
ROOT: BHS_<MSDN>
-> BRANCH: P2.1 ADD
-> BRANCH: ADD_VIO
-> LEAF: VIO_START_DATE
-> LEAF: VIO_END_DATE
-> LEAF: VIO_ALERT_DATE
-> LEAF: CanCu_CELL_01
-> LEAF: LyDo_CELL_02
-> LEAF: NoiDung_CELL_03
-> LEAF: NoiNhan_CELL_04
-> CHECKPOINT: add_vio_prefill_ready_for_manual_review
```

Rule thao tac:

- script duoc phep auto-fill date/text da mapping
- script phai ghi checkpoint sau tung nhom date/text
- script phai dung truoc save de user review
- save van la `live-risk action`
- state thay doi theo option

### C2. Session model

```text
login/session
-> navigation
-> search/list
-> result row
-> detail root
-> create/edit lane
-> save branch
-> submit/verify
```

### C3. Kieu field/element chuan

| User-facing term | Technical meaning |
|---|---|
| `variant gate field` | field cha, chon xong moi mo bien the form |
| `child select field` | field con phu thuoc variant |
| `date field` | field ngay |
| `text cell` | o nhap text rieng |
| `action button` | nut thuc thi |
| `remove button` | nut xoa |
| `confirm button` | nut xac nhan |
| `result row` | dong ket qua |
| `upload field` | diem upload file |

### C4. Naming standard

#### Text input

```text
<NghiaNgan>_CELL_XX
```

Vi du:

- `CanCu_CELL_01`
- `LyDo_CELL_02`
- `NoiDung_CELL_03`
- `NoiNhan_CELL_04`

Rule:

- uu tien ten dang `CELL`
- `K1/K2/K3/K4` chi la alias cu

#### Non-text field

giu ten ky thuat + loai:

- `variant gate field`
- `child select field`
- `date field`
- `action button`
- `remove button`
- `confirm button`
- `result row`

### C5. Variant gate

```text
variant gate field
-> chon option
-> portal doi runtime surface
-> field con/date/text/upload thay doi theo
```

### C6. Mock test memory rule

Rule moi:

- khong "nho field portal that" bang hoi thoai
- phai nho bang `codebook + artifact + confirmed selector/runtime rule`
- chi field da test that moi duoc dua vao mock test fixture

Nguon chuan:

- `config/portal/portal_form_codebook.json`
- `PORTAL_FORM_CODEBOOK.md`
- artifact session that trong `runtime/portal_add_vio_mapper/...`

ADD_VIO da chot that cho mock test:

- `VIO_CASE -> #REV_REASON_TYPE_ID`
- `VIO_BASIS -> #SOURCE_REV_ID`
- `VIO_START_DATE -> #START_DATE`
- `VIO_END_DATE -> #END_DATE`
- `VIO_ALERT_DATE -> #ALERT_DATE`
- `VIO_TXT_01 -> #SOURCE_REVOCATION`
- `VIO_TXT_02 -> #REASON_REMOVAL`
- `VIO_TXT_03 -> #DECISION_VIOLATION`
- `VIO_TXT_04 -> #RECEIVED_VIOLATION`
- `VIO_SAVE -> #btnSaveRemove`

Upload mock test rule:

- alias nhu `THUE` chi la ma user-facing
- worker/mock test phai resolve theo `portal row label -> runtime attachment id`
- session that ngay `2026-05-26` xac nhan `THUE -> row_3 -> attachment_id=1800`

Man hinh sau luu `ADD_VIO` da duoc xac nhan them:

- route pattern: `/Home/DetailViolation/{violation_detail_id}`
- day la `detail view after save`
- banner da thay: `Tao moi ho so vi pham doanh nghiep thanh cong!`

Field da thay va can nho theo nhom rieng `VIO_DTL_*`:

- `VIO_DTL_ENTERPRISE_NAME_VI`
- `VIO_DTL_ENTERPRISE_TYPE`
- `VIO_DTL_ENTERPRISE_SHORT_NAME`
- `VIO_DTL_MA_SO_DN`
- `VIO_DTL_INTERNAL_CODE`
- `VIO_DTL_ENTERPRISE_STATUS`
- `VIO_DTL_POST_INSPECTION_STATUS`
- `VIO_DTL_LOCK_STATUS`
- `VIO_DTL_STATUS_HISTORY`
- `VIO_DTL_CASE_ID`
- `VIO_DTL_CASE_TYPE`
- `VIO_DTL_BASIS`
- `VIO_DTL_START_DATE`
- `VIO_DTL_END_DATE`
- `VIO_DTL_ALERT_DATE`
- `VIO_DTL_LOCK_ENTERPRISE`

Bottom action bar da thay:

- `VIO_DTL_UPDATE = Cap nhat`
- `VIO_DTL_SUBMIT = Trinh duyet ho so`
- `VIO_DTL_DELETE = Xoa ho so`
- `VIO_DTL_PRINT_DRAFT = In du thao`

Rule chot moi:

- 4 nut tren duoc danh dau `critical after-save flow`.
- Luong xu ly phase sau luu bat buoc:
  1. `VIO_DTL_PRINT_DRAFT`
- Nhung nhanh phu quan trong:
  - `VIO_DTL_UPDATE` (optional side action)
  - `VIO_DTL_DELETE` (optional side action)
  - `VIO_DTL_SUBMIT` (separate phase entry)
- Bat buoc tracelog checkpoint:
  - `post_save_detail_view_detected`
  - `post_save_action_selected`
  - `post_save_action_result_captured`
  - `post_save_print_draft_completed`
- Naming convention bat buoc cho phieu in PDF:
  `DD.MM.YY_<ADD_OR_DEL_AND_WR_VP_REVO>_<CO_QUAN_UPLOAD>_<MSDN>.pdf`
- Vi du ADD_VIO:
  `26.05.26_ADD_VIO_THUE_0313644161.pdf`
- Worker thuc hien:
  `portal_print_draft_worker.py`
- Cau truc portal that cua ADD_VIO print:
  `DetailViolation` -> `a.a-btn[href='#FormPrint']` -> modal `#FormPrint`
  -> `#FormPrint button[type='submit']` -> download `EntViolation.pdf`
  -> rename theo convention project.
- Review gate truoc khi in:
  worker phai quet modal `#FormPrint`, ghi `post_save_print_review_gate.json`,
  va mac dinh block neu khong co `--review-confirmed`. Detector default text
  chi dung de bo sung issue trong report, khong phai dieu kien duy nhat.
- Comment guide:
  `DD.MM.YY` = ngay tao phieu in; `ADD_VIO` = noi dung thuc hien;
  `THUE` = co quan upload; `0313644161` = ma so doanh nghiep.
- Fallback:
  - `retry_same_action`
  - `return_detail_root_and_replay`
  - `manual_confirm`
- Safety gates:
  - `VIO_DTL_DELETE` chi bam khi co explicit confirm cua user

Rule tach phase:

- `Trinh duyet ho so` duoc tach rieng thanh phase `P2_SUBMIT_APPROVAL`.
- Dieu kien vao phase submit:
  - `post_save_print_draft_completed`
  - `final_user_review_completed`
- Cau truc submit that:
  `DetailViolation` -> `a.a-btn[href='#SendForDecitionForm']` -> modal
  `#SendForDecitionForm` -> required fields `ProcessDecision` va
  `DecisionAssignedUser` -> `#SendForDecitionForm button[type='submit']`.
- Normal submit:
  `ProcessDecision=APPROVE`; `DecisionAssignedUser` phai do user chon ro rang.
- Leader mapping:
  worker chap nhan `LEADER_01..LEADER_15` hoac dung ma portal that, va phai
  ghi codebook vao `submit_approval_review_gate.json`.
- Lock status:
  phai trace `IsEntLock` = khoa doanh nghiep va `IsEntLockChild` = khoa chi
  nhanh/don vi con neu portal hien.
- Phieu trinh lanh dao:
  phai in va luu truoc khi submit leader; naming:
  `DX_DD.MM.YY_<NOI_DUNG_LIEN_QUAN>_<CO_QUAN_UPLOAD>_<MSDN>.pdf`.
- Field map modal submit:
  `SUBMIT_DECISION_FIELD` = `#ProcessDecision`,
  `SUBMIT_LEADER_FIELD` = `#DecisionAssignedUser`,
  `SUBMIT_LOCK_ENTERPRISE_STATUS` = `[name='IsEntLock']`,
  `SUBMIT_LOCK_CHILD_STATUS` = `[name='IsEntLockChild']` neu portal hien,
  `SUBMIT_NOTE_CELL_01` = `#DecisionReason`,
  `SUBMIT_PRINT_DX_BUTTON` = `a[href='#FormPrintProposedCard']`,
  `SUBMIT_LIVE_BUTTON` = `#SendForDecitionForm button[type='submit']`.
- Source input keys:
  `submit_decision_code`, `submit_leader_code`, `submit_note_text`,
  `submit_lock_enterprise_expected`, `submit_lock_child_expected`,
  `submit_print_dx_confirmed`, `submit_live_confirmed`.
- JSON example:
  `data/input/submit_approval_payload_example.json`.
- Safety:
  Worker `portal_submit_approval_worker.py` chi bam submit khi co
  `--proposal-print-confirmed` va `--submit-confirmed`; neu thieu assigned user
  thi gate block.

Rule:

- khong duoc gia dinh so field text la co dinh
- moi lan doi option phai quet lai field visible
- 2 option cung text nhung khac `portal_option_value` = 2 branch khac nhau
- can trace `technical_node_index`, `portal_option_value`, `variant_signature` neu co trung text

### C6. Click strategy

```text
verify root
-> verify module/mode
-> verify variant neu co
-> click/fill
-> wait DOM/postback/update
-> checkpoint
```

Retry dung:

```text
safe root
-> verify active MSDN
-> replay forward
```

Khong uu tien:

```text
browser back / forward
```

### C7. ASPX terms can nho

| Term | Nghia de hieu |
|---|---|
| `postback` | gui form ve server, render lai |
| `ViewState` | hidden state cua trang |
| `EventValidation` | hidden token xac thuc event |
| `session cookie` | cookie giu dang nhap |
| `selector` | dia chi ky thuat tim element |
| `locator` | cach tim phan tu / row muc tieu |
| `SAVE_BRANCH_GATE` | sau save thi branch tiep theo la branch moi |
| `non_reproducible_high_risk` | ket qua/file co the chi xuat hien 1 lan |

### C8. Basis codebook rule

Rule dat ma can cu:

```text
<Khoan/Diem>_<Dieu>_<VanBan>
```

Vi du:

- `K6_D69_ND168`
- `K5_D71_ND168`
- `DA_K1K2_D69_ND168`
- `DA_K2_D71_ND168`

Rule:

- uu tien viet tat theo thu tu phap ly, khong uu tien ma dai theo cau chu portal
- `K` = Khoan
- `D` = Dieu
- `DA` = Diem a
- `DB` = Diem b
- `QD_TA` = Quyet dinh Toa an
- `ND168` = Nghi dinh 168
- `ND01` = Nghi dinh 01
- neu la luat thi uu tien dang `LDN2020`

Bang ma chuan `ADD_VIO / VIO_BASIS` hien tai:

| Portal value | Option code | Basis code | Nghia ngan |
|---|---|---|---|
| `001` | `VIO_BASIS_001` | `K1_D63` | Khoan 1 Dieu 63 |
| `002` | `VIO_BASIS_002` | `QD_TA` | Quyet dinh Toa an |
| `034` | `VIO_BASIS_034` | `DA_K1K2_D75_ND01` | Diem a Khoan 1, Diem a Khoan 2 Dieu 75 ND01 |
| `045` | `VIO_BASIS_045` | `K2_D77_ND01` | Khoan 2 Dieu 77 ND01 |
| `011` | `VIO_BASIS_011` | `KHAC` | Can cu khac |
| `067` | `VIO_BASIS_067` | `K6_D69_ND168` | Khoan 6 Dieu 69 ND168 |
| `068` | `VIO_BASIS_068` | `K5_D71_ND168` | Khoan 5 Dieu 71 ND168 |
| `069` | `VIO_BASIS_069` | `DA_K1K2_D69_ND168` | Diem a Khoan 1, Diem a Khoan 2 Dieu 69 ND168 |
| `070` | `VIO_BASIS_070` | `DA_K2_D71_ND168` | Diem a Khoan 2 Dieu 71 ND168 |
| `090` | `VIO_BASIS_090` | `QD_TA_RIENG` | Quyet dinh Toa an, lane rieng VPTH_TA |

---

## Group D - Data / SQLite / Export

### D1. Storage rule

```text
raw-first
-> canonical
-> query/export layer
```

Rule:

- raw khong duoc mat
- canonical phai gon, on dinh
- display label khong duoc la khoa ky thuat duy nhat

### D2. SQLite mode

Co 2 mode:

- `append`
  giu lich su lookup / action / fact / log
- `current_state`
  chi giu snapshot moi nhat de DB nhe va de review nhanh

### D3. Export rule

Export la phase rieng:

```text
SQLite
-> cleanup
-> workbook / csv / office output
```

Rule:

- user chon format
- enterprise-only la mac dinh
- filter-preserve-format
- khong mass-export neu user khong yeu cau
- `export_enterprise_only_workbook.mjs` la Node builder chinh cho `.xlsx`.
- Node builder phai tu resolve `@oai/artifact-tool` tu local package hoac bundled
  runtime, khong duoc fail ngay chi vi workspace khong co `node_modules` rieng.
- `export_office_bundle.py` la export orchestrator user-facing. Neu Node builder
  fail thi phai auto-fallback sang `export_enterprise_only_workbook_fallback.py`
  trong cung lan run, de van xuat duoc workbook/office bundle.
- Muc tieu van hanh: `Node primary, Python fallback`, khong ep user phan biet hai lane.

### D3A. Unified portal output folder rule

Tat ca file do tool sinh ra hoac tai ve tu portal phai uu tien vao output root
thong nhat.

Config user:

```text
config/output/output_user_config.json
```

Key chinh:

- `paths.portal_output_root`: thu muc goc thong nhat, mac dinh `portal_outputs`
- `phase_folders.P1_SCRAPE`: output scrape/current-state
- `phase_folders.P2_SAVE_PRINT`: phieu sau luu thong tin/in du thao
- `phase_folders.P3_SUBMIT_APPROVAL`: phieu trinh lanh dao/ket qua trinh that
- `phase_folders.P3_EXPORT`: export/report

Folder doanh nghiep cho buoc live/save/submit:

```text
MSDN_TEN_CONG_TY_TEN_VIET_TAT
```

Rule:

- ten folder phai ASCII-safe de tranh loi Unicode/OneDrive/Windows
- neu chua doc duoc ten cong ty thi fallback `MSDN_UNKNOWN_COMPANY_NO_SHORT_NAME`
- PDF in du thao va PDF phieu trinh lanh dao cua cung MSDN phai nam trong folder
  doanh nghiep tuong ung
- runtime trace/html/png van co the giu trong `runtime/...` de debug
- file user-facing/PDF/output moi la lop can gom ve `portal_outputs/...`

### D4. Backup rule

Backup bat buoc:

- weekly
- monthly
- quarterly

Uu tien:

- du lieu doanh nghiep
- history log
- queue / trace / checkpoint

---

## Group E - Automation Rules

### E1. Trace / checkpoint / fallback / backup

Moi step phai co:

- `trace log`
- `checkpoint`
- `fallback`
- `backup` theo cap phase/batch khi can

### E2. Live-risk actions

Xem la `live-risk`:

- save
- submit
- delete/remove
- upload
- print/download

### E3. Retry rule

Retry `3-5` lan neu phu hop.

Phai log:

- `failed_step`
- `retry_attempt`
- `max_retries`
- `retry_strategy`
- `active_ma_so_dn`
- `retryable`
- `retry_exhausted`

### E4. Login fallback

Thu tu:

```text
auto -> semi -> manual
```

### E5. SSL rule

Portal noi bo co the co cert khong tin cay.

Rule:

- browser/manual open va automation phai allow insecure HTTPS cho flow nay

### E6. BOT COLLECTOR

BOT COLLECTOR dung de theo doi:

- latency
- click error
- selector error
- retry path
- session timeout
- web instability

De ra quyet dinh:

- chay 1 tab
- chay 3 tab
- chay toi da 5 tab
- downgrade neu khong on dinh
- P1 worker phai chay `portal_latency_probe_two_tabs`: mo 2 tab trong cung browser
  context de do latency, ghi `latency_probe.json`, roi dong tab probe.
- Neu latency cao, worker tu ha ve `parallel_tabs=1` va tang delay nhe de giam lag.

### E7. Upload mapping rule for large batch

Muc tieu:

- 1 ho so co the co nhieu `upload row`
- 1 batch co the co `100+ row/cell`
- file phai vao dung `row co quan`, dung `BHS`, dung `lane`, dung `action_ref`

Nguyen tac:

```text
ROOT: BHS_<MSDN>
-> BRANCH: PHASE / LANE / ACTION_REF
-> BRANCH: UP_<ROW_CODE>
-> LEAF: FILE_01 / FILE_02 / FILE_N
```

Chuan map toi thieu cho moi file:

- `ma_so_dn`
- `hs_action_code` hoac `action_ref`
- `row_code`
- `row_label_vi`
- `file_path`
- `upload_mode`
- `file_order_in_row`

Chuan du lieu user-facing khuyen nghi:

```text
evidence_files_by_row
ATTACH_1792=>C:\FILE_A.pdf|C:\FILE_B.pdf ;; ATTACH_1794=>C:\FILE_C.pdf
```

Neu can tach ra de user de nhap voi batch rat lon, uu tien bang hang ngang:

```text
upload_packet_ref | ma_so_dn | hs_action_code | row_code | row_label_vi | file_path | upload_mode | file_order_in_row
```

Quy tac doc/thi hanh:

1. gom theo `ma_so_dn`
2. gom tiep theo `action_ref`
3. trong moi `action_ref`, gom theo `row_code`
4. trong moi `row_code`, upload theo `file_order_in_row`

Quy tac chan sai:

- 1 file khong duoc map vao 2 `row_code` khac nhau trong cung 1 `action_ref`
- 1 `row_code` khong hop le -> block truoc upload
- `file_path` khong ton tai -> block truoc upload
- `row_code` co file nhung khong co `upload_mode` -> block truoc upload
- neu portal dang o sai `BHS_<MSDN>` -> khong upload, phai quay ve safe root

Trace bat buoc cho moi file:

- `trace_ref`
- `action_ref`
- `row_code`
- `file_path`
- `upload_attempt`
- `upload_result`
- `uploaded_at`
- `portal_snapshot_ref`

Khuyen nghi van hanh:

- batch nho/co ban: dung `evidence_files_by_row`
- batch lon/100+ file: dung bang hang ngang `1 file = 1 row`
- worker co the tu build lai `evidence_files_by_row` tu bang hang ngang truoc khi click portal

### E8. Simplified upload rule for user

Muc tieu moi:

- user khong can nho qua nhieu `ATTACH_xxxx`
- user chi can nhin `Muc 3. Tai lieu dinh kem` tren portal
- moi dong trong muc 3 duoc xem la `1 upload row`
- 1 upload row co the chua `1 hoac nhieu file`

Tu duy don gian:

```text
Portal Muc 3
-> Dong 1
-> Dong 2
-> Dong 3
...
```

Rule user-facing:

- `1 dong portal = 1 row upload`
- `1 row upload` co the co nhieu file
- user chi can khai bao:
  - `ten dong`
  - `danh sach file`
  - `kieu upload`

Ten goi don gian nen dung:

- `Upload Row`
  nghia la 1 dong tai lieu trong Muc 3
- `Upload Files`
  nghia la cac file thuoc dung dong do
- `Upload Mode`
  co 2 gia tri:
  - `upload_initial` = tai lan dau
  - `add_file` = them file vao dong da co

Chuan nhap don gian khuyen nghi:

```text
<TenDongPortal> => file1 | file2 | file3
```

Vi du:

```text
Van ban cua co quan thue => C:\Files\thue_01.pdf | C:\Files\thue_02.pdf
Ban an, quyet dinh cua Toa an => C:\Files\toa_an_01.pdf
Khac => C:\Files\bo_sung_01.pdf | C:\Files\bo_sung_02.pdf
```

Neu can map ky thuat ben trong, worker se tu doi:

- `Ten dong portal`
- thanh `row_code` noi bo
- roi moi click dung dong upload tren portal

Nghia la user khong can lam viec truc tiep voi:

- `ATTACH_1792`
- `ATTACH_1793`
- `ATTACH_1794`

neu khong can thiet.

Thu tu xu ly chuan:

1. doc `Ten dong portal`
2. tim dung `Upload Row` tuong ung trong Muc 3
3. tach danh sach file theo dau `|`
4. upload lan luot tung file trong cung row do
5. ghi trace tung file
6. xong row nay moi qua row khac

Rule de tranh nham:

- khong upload cheo file sang row khac
- mot file chi thuoc 1 row trong 1 action
- neu `Ten dong portal` khong tim thay trong Muc 3 thi dung ngay
- neu 1 row co nhieu file thi giu thu tu tu trai sang phai

Chuan don gian nhat cho user nen uu tien:

```text
tai_lieu_theo_dong_portal
```

Vi du 1 cell:

```text
Van ban cua co quan thue => C:\Files\thue_01.pdf | C:\Files\thue_02.pdf ;; Khac => C:\Files\khac_01.pdf
```

Tom tat:

- user nghi theo `dong portal`
- worker doi sang `row_code` ky thuat
- moi dong co the co nhieu file
- upload xong tung dong roi moi sang dong tiep theo

### E9. Standard upload flow

Flow upload duoc chot nhu sau:

```text
Step 1. Xac dinh ROOT
-> BHS_<MSDN>

Step 2. Xac dinh session nghiep vu
-> P2 / ADD / WR|VIO|REVO

Step 3. Mo dung form Create/Edit tren portal
-> dung doanh nghiep
-> dung lane
-> dung session

Step 4. Hoan tat phan thong tin truoc upload
-> variant gate
-> child select
-> date field
-> text cell

Step 5. Doc Muc 3. Tai lieu dinh kem
-> moi dong tai lieu = 1 Upload Row

Step 6. Chuan hoa input upload
-> Ten dong portal => file1 | file2 | file3

Step 7. Worker map Ten dong portal
-> doi sang row_code noi bo
-> kiem tra row co ton tai tren portal khong

Step 8. Preflight file
-> kiem tra file ton tai
-> kiem tra file dung row
-> kiem tra khong bi map cheo row
-> kiem tra upload_mode

Step 9. Upload theo tung row
-> xong tat ca file cua row A
-> moi sang row B

Step 10. Trace tung file
-> action_ref
-> upload_row
-> file_path
-> attempt
-> result
-> checkpoint

Step 11. Review sau upload
-> xac nhan row nao da co file
-> xac nhan so file da dung
-> xac nhan khong nham row

Step 12. Moi duoc qua Save/Submit
-> upload xong
-> review xong
-> trace xong
```

Root -> Branch -> Leaf:

```text
ROOT: BHS_<MSDN>
|-- BRANCH: P2_ADD or P2_DEL
|   |-- BRANCH: ADD_WR / ADD_VIO / ADD_REVO / DEL_WR / DEL_VIO / DEL_REVO
|   |   |-- BRANCH: Section_3_Upload
|   |   |   |-- BRANCH: Upload_Row_<TenDongPortal>
|   |   |   |   |-- LEAF: File_01
|   |   |   |   |-- LEAF: File_02
|   |   |   |   `-- LEAF: File_N
```

Input user-facing chuan:

```text
tai_lieu_theo_dong_portal
```

Vi du:

```text
Van ban cua co quan thue => C:\Files\thue_01.pdf | C:\Files\thue_02.pdf ;; Khac => C:\Files\khac_01.pdf
```

Quy tac thuc thi:

- uu tien doc theo `Ten dong portal`
- worker tu map sang `row_code`
- 1 row co the co nhieu file
- upload lan luot tung file trong cung row
- chi khi xong row hien tai moi qua row tiep theo

Quy tac chan loi:

- sai `BHS` -> dung
- sai lane -> dung
- khong tim thay `Ten dong portal` -> dung
- file khong ton tai -> dung
- 1 file map 2 row trong cung action -> dung
- upload fail 1 file -> log + checkpoint + quyet dinh retry theo rule 3-5 lan

Che do upload:

- `upload_initial`
  - tai lan dau cho row do
- `add_file`
  - them file vao row da co san

Nguyen tac review:

- user review theo `dong portal`
- khong review theo `row_code` ky thuat neu khong can
- ky thuat noi bo chi dung de worker click dung va trace dung

### E10. Upload file source strategy

Project chap nhan 3 nguon file upload chinh va 1 nguon khuyen nghi:

#### Option 1. Dung truc tiep duong dan tren may

Vi du:

```text
C:\Users\...\file_01.pdf
```

Uu diem:

- nhanh
- khong can copy file

Nhuoc diem:

- batch lon de roi
- file nam phan tan tren may
- de gap loi sai duong dan, doi ten, di chuyen file

Danh gia:

- hop cho test nho
- khong nen la chuan chinh cho batch lon

#### Option 2. Gom file vao mot thu muc upload rieng trong project

Vi du:

```text
data/upload_inbox/
```

Uu diem:

- de quan ly
- de batch
- cung mot noi doc file

Nhuoc diem:

- neu khong co quy tac ten file va chi muc con thi van de nham

Danh gia:

- tot hon Option 1
- nen la nen tang co ban

#### Option 3. Tool copy/move vao upload inbox

Tool rieng lam viec sau:

- cho user chon nhieu file tren PC
- copy hoac move vao thu muc upload chung
- doi ten theo naming convention
- ghi manifest map file cu -> file moi

Muc tieu:

- giam sai duong dan
- giam trung ten file
- tao dau vao on dinh cho batch

Danh gia:

- day la huong nen co
- phu hop voi user khong muon quan ly thu cong

#### Option 4. Khuyen nghi cao cap nhat

Chot huong khuyen nghi:

```text
PC file source
-> Intake tool
-> upload_inbox
-> manifest file
-> batch mapping file
-> portal worker
```

Noi dung:

- user co the chon file tu bat ky noi tren PC
- intake tool se copy file vao `upload_inbox`
- tool doi ten file theo quy tac chung
- tool tao `manifest`
- worker khong doc file goc tren PC nua
- worker chi doc file da duoc chuan hoa trong `upload_inbox`

### E11. Recommended folder model for upload

Thu muc khuyen nghi:

```text
data/
  INTAKE_FOLDER/
    upload_inbox/
    upload_manifest/
    upload_batches/
    upload_archive/
    upload_failed/
```

Y nghia:

- `upload_inbox/`
  noi chua file da duoc chuan hoa, san sang map
- `upload_manifest/`
  noi chua manifest va log doi ten/copy
- `upload_batches/`
  noi chua file mapping batch de worker doc
- `upload_archive/`
  noi chua file da dung xong
- `upload_failed/`
  noi chua file bi loi, khong map duoc, can review

### E12. Recommended naming convention for upload files

Khong nen dat ten file chi theo ten goc.

Nen dat ten file theo cau truc:

```text
<ngay>__<packet_ref>__<agency_short>__<seq>__<safe_original_name>.pdf
```

Vi du:

```text
26.05.26__PKT001__THUE__001__cong-van-thue.pdf
26.05.26__PKT001__TOAAN__002__ban-an.pdf
```

Neu can gan sat hon voi nghiep vu:

```text
<ngay>__<hs_action_code>__<msdn_optional>__<agency_short>__<seq>.pdf
```

Rule:

- ten file phai ASCII-safe neu co the
- giu phan mo rong goc
- khong de trung ten trong cung `upload_inbox`

### E13. Recommended manifest model

Moi lan intake file nen tao 1 manifest.

Manifest toi thieu:

- `packet_ref`
- `source_original_path`
- `stored_path`
- `stored_file_name`
- `file_hash_sha256`
- `file_size`
- `copied_at`
- `copy_mode` = `copy` hoac `move`
- `source_note`

Muc dich:

- truy vet file goc
- chong trung lap
- giup batch mapping de doc dung file

### E14. Recommended batch mapping model

Day la lop quan trong nhat de 1000 file van vao dung row.

Khuyen nghi:

- `1 file = 1 row`
- worker tu group lai thanh `Upload Row`

Cot de xuat:

```text
packet_ref
ma_so_dn
hs_action_code
portal_row_label
row_code_internal
file_path
file_order_in_row
upload_mode
required_flag
review_status
```

Vi du:

```text
PKT001 | 0313644161 | ADD_VIO | Van ban cua co quan thue | ATTACH_1794 | data/upload_inbox/26.05.26__PKT001__THUE__001__cong-van-thue.pdf | 1 | upload_initial | yes | reviewed
PKT001 | 0313644161 | ADD_VIO | Van ban cua co quan thue | ATTACH_1794 | data/upload_inbox/26.05.26__PKT001__THUE__002__phu-luc.pdf | 2 | add_file | yes | reviewed
```

### E15. High-accuracy strategy for 1000 files

Neu co 1000 file, project van nen doc theo quy tac nay:

1. file goc tren PC chi la nguon intake
2. chi file trong `upload_inbox` moi duoc worker doc
3. moi file phai co `manifest record`
4. moi file phai co `batch mapping row`
5. worker group theo:
   - `ma_so_dn`
   - `hs_action_code`
   - `portal_row_label`
   - `file_order_in_row`
6. worker preflight truoc upload:
   - file ton tai
   - hash hop le
   - khong trung 2 row trong cung packet
   - row portal ton tai
   - review_status = reviewed
7. chi sau do moi click upload tren portal

### E16. De xuat thuc te nhat cho project nay

Khuyen nghi chot:

- Option 1 van giu de test nhanh
- Option 2 + 3 + 4 la huong van hanh chinh

Tom tat:

```text
Nguon file bat ky tren PC
-> tool intake file
-> data/INTAKE_FOLDER/upload_inbox
-> manifest
-> batch mapping
-> portal upload worker
```

Neu batch rat lon:

- tuyet doi khong de worker doc truc tiep file phan tan tren PC
- tuyet doi khong de user nho bang ten file thu cong
- phai thong qua `upload_inbox + manifest + batch mapping`

### E17. Manual intake mode for small file count

Neu so file it, user co the lam thu cong theo mode don gian:

```text
doi ten file
-> chep file vao data/INTAKE_FOLDER/upload_inbox
-> dien upload_batch_template.csv
-> (optional) dien manual_intake_manifest_template.csv
```

File huong dan:

- `data/INTAKE_FOLDER/upload_inbox/README.md`

File mau:

- `data/INTAKE_FOLDER/upload_batches/upload_batch_template.csv`
- `data/INTAKE_FOLDER/upload_manifest/manual_intake_manifest_template.csv`

Rule:

- mode nay phu hop khi file it
- user khong can chay tool intake
- nhung van phai giu quy tac:
  - file nam trong `upload_inbox`
  - `1 file = 1 row`
  - `portal_row_label` dung theo Muc 3 portal
  - ten file theo naming convention chung

### E18. Upload intake config rule

Upload intake phai co 1 lop config rieng de user tuy chinh ma tool van doc dung.

File config:

- `config/upload/upload_intake_user_config.json`
- `config/upload/upload_intake_user_config.template.json`
- `config/upload/README.md`

Config nay duoc dung de chinh:

- thu muc intake
- naming convention file
- alias co quan
- ten/thu tu cot cua batch template
- pattern file trong hop chon file

Rule:

- user uu tien sua config, khong sua code
- neu config bi loi, tool fallback ve default an toan
- intake tool va manual intake deu phai ton trong config nay

### E19. Muc 3 portal row standard

De user dien file nhanh, project duy tri 1 bang chuan ngay trong `INTAKE FOLDER`:

- `data/INTAKE_FOLDER/MUC_3_PORTAL_ROW_STANDARD.csv`
- `data/INTAKE_FOLDER/MUC_3_PORTAL_ROW_STANDARD.md`

Bang nay quy doi:

- `Ten dong portal (VI)`
- `English`
- `agency_short`
- `row_code_internal`
- `alias ngan`

Rule:

- user uu tien nhin `Ten dong portal`
- intake/mapping lay `agency_short`
- worker upload lay `row_code_internal`
- chi dung dong `Khac / ATTACH_1964` khi khong co dong chuyen biet phu hop

### E20. File name reading strategy

Ten file co the dai, khong dau, viet tat, hoac chi co so cong van.

Vi du:

```text
560-TCS4-QLDN-ve-viec-thu-hoi-giay-chung-nhan-dkdn.pdf
```

Rule:

- khong duoc map row chi bang 1 dau hieu ten file duy nhat
- phai doc theo nhieu lop uu tien

Thu tu uu tien khuyen nghi:

1. `manual_portal_row_label`
2. `manual_agency_short`
3. `keyword_match`
4. `issuer_match`
5. `document_number_match`
6. `fallback_other`

Nguyen tac:

- neu user da chon tay `Ten dong portal`, day la quyet dinh cao nhat
- neu user da chon tay `agency_short`, day la quyet dinh tiep theo
- ten file chi dung de `goi y`, khong dung de live-submit tu dong khi chua review
- `fallback_other` chi la luoi an toan cuoi cung

Config lien quan:

- `config/upload/upload_intake_user_config.json`
- block `file_name_signal_rules`

Vi du:

- file co `TCS`, `thue`, `co quan thue` -> nghiêng ve `THUE / ATTACH_1794`
- file co `toa an`, `ban an` -> nghiêng ve `TOAAN / ATTACH_1792`
- file co `thanh tra` -> nghiêng ve `THANHTRA / ATTACH_1796`

---

## Group F - Skills / References / Repo ideas

### F1. Skills huu ich

- `aspx-portal-workflow`
  map ASPX portal, session, variant gate, save/submit risk
- `browser`
  in-app browser/local testing
- `chrome`
  dung session/cookie/profile that

### F2. Reusable files

- `README.md`
- `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`
- `PORTAL_FIELD_NAMING_STANDARD.md`
- `PORTAL_WEB_ARCHITECTURE_KNOWLEDGE.md`
- `config/portal/README.md`
- `PROJECT_RULE_CHANGELOG.md`
- `HANDOFF.md`

### F3. Repo/reference idea

Neu thay skill/repo/reference phu hop voi ASPX portal:

- update vao group nay
- tom tat xem no giup duoc phan nao:
  `session`, `variant gate`, `selector mapping`, `trace`, `workflow`, `UI automation`

---

## Group G - Maintenance / Handoff / Backup

### G1. Single source rule

File nay la:

```text
single source of truth
```

Rule:

- khong duoc chi update file le ma bo qua file nay
- neu tri thuc du an thay doi, file nay phai duoc update
- cac file tri thuc cu da duoc thu gon thanh redirect, khong xem la nguon goc nua

### G2. Technical part rule

Neu thay doi lien quan:

- thuat ngu
- cau truc
- ky thuat
- selector strategy
- naming
- ASPX workflow
- retry/fallback/checkpoint

thi phai update vao file nay.

Rule moi:

- tu gio khong duy tri nhieu file tri thuc song song cho cung 1 noi dung
- neu phat hien noi dung bi lap o file khac, file nay la ban uu tien dung

### G3. Handoff rule

`HANDOFF.md` van dung de ban giao nhanh.

Nhung tri thuc nen goc van nam o file nay.

### G4. Cleanup rule

- co the giu file cu de tham chieu
- nhung file nay la file doc chinh
- ve sau nen uu tien giam phan tan, khong tao them file tri thuc moi neu khong that su can

---

## Quick Index

Neu can tim nhanh:

- `flow` -> Group B
- `portal aspx` -> Group C
- `sqlite/export` -> Group D
- `automation rule` -> Group E
- `skill/reference` -> Group F
- `maintenance/handoff` -> Group G
