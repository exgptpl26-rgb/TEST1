# Business Violation Portal-SQLite System

Tai lieu user nen doc dau tien:

- [PROJECT_SINGLE_SOURCE_OF_TRUTH.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_SINGLE_SOURCE_OF_TRUTH.md)

Rule:

- file tren la `single source of truth`
- moi tri thuc du an phai cap nhat vao file do
- `README` nay chi giu vai tro cua so vao project, khong phai noi luu tri thuc chinh nua

## Project Summary

```text
Input
-> portal lookup
-> SQLite local
-> review / queue
-> add / del / submit online
-> verify
-> export / backup
```

Operating brain:

```text
Python = scrape / add / del / export / verify
SQLite = queue + data + log + checkpoint
Portal = nguon du lieu that + noi submit that
Supabase = fallback / migrate later
```

Export runtime rule:

- `export_enterprise_only_workbook.mjs` la builder `.xlsx` chinh khi Node runtime san sang.
- Node builder phai tu tim `@oai/artifact-tool` tu local package hoac bundled runtime.
- `export_office_bundle.py` giu co che fallback sang
  `export_enterprise_only_workbook_fallback.py` neu Node builder fail, de user van
  export duoc `.xlsx/.csv/.docx/.png` trong cung workflow.
- Tat ca secret that de public-safe gio nam trong `config/private.secrets.env`.
  Day la file private duy nhat ban can xoa hoac khong commit truoc khi public repo.
- `headroom_context_bridge.py` la lane optional de gom/nem context handoff cho
  `codex` / `claude`; khong chen vao bot portal production.
  Mac dinh lane nay da duoc chinh `core-only` de han che token lang phi; chi khi
  user muon doc sau moi dung profile `full-read`.

## File User Nen Mo

- [PROJECT_SINGLE_SOURCE_OF_TRUTH.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_SINGLE_SOURCE_OF_TRUTH.md)
- [HANDOFF.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/HANDOFF.md)
- [config/CONFIG_GUIDE.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/CONFIG_GUIDE.md)
- [PROJECT_ARCHITECTURE_MINDMAP.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_ARCHITECTURE_MINDMAP.md)
- [PORTAL_FORM_CODEBOOK.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PORTAL_FORM_CODEBOOK.md)

## File Redirect / Legacy

Root project chi giu file core va kien truc dang dung. Cac playbook cu, mapping cu,
Supabase fallback note, SQL learning note, va reference chi tiet da duoc gom vao:

- [docs/ARCHIVE_CLEANUP_20260601/REFERENCE_LEGACY_MD](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/docs/ARCHIVE_CLEANUP_20260601/REFERENCE_LEGACY_MD)

Rule cleanup:

- khong update tri thuc moi vao `docs/ARCHIVE_CLEANUP_20260601/REFERENCE_LEGACY_MD`
- neu can dung lai noi dung cu, copy/merge y chinh vao `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`
- khong xoa `data/business_violation.sqlite`, `data/INPUT_USER`, `portal_outputs`, `config`

## Run Basics

```cmd
data\INPUT_USER\CONTROL CENTER.08.06.26.bat
```

User-facing launcher:

- [data/INPUT_USER/CONTROL CENTER.08.06.26.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/data/INPUT_USER/CONTROL%20CENTER.08.06.26.bat)
- [data/INPUT_USER/CLASSIC MENU.08.06.26.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/data/INPUT_USER/CLASSIC%20MENU.08.06.26.bat)
- [BUILD_PORTABLE_BUNDLE.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/BUILD_PORTABLE_BUNDLE.bat)

Rule:

- User khong can mo tung launcher con neu khong ro phase.
- `data\INPUT_USER\CONTROL CENTER.08.06.26.bat` la cong vao chinh va mac dinh mo GUI:
  user co the dan truc tiep MSDN, doc clipboard, hoac browse file ma khong can
  lan vao nhieu thu muc input.
- File nay tu setup local runtime ngoai OneDrive neu may chua co moi truong, roi tu mo `Control Center`.
- Neu user thay GUI phan hoi cham tren may hien tai, co the dung
  `data\INPUT_USER\CLASSIC MENU.08.06.26.bat` de chay theo menu BAT co dien.
- GUI nay da duoc nang cap thanh `Control Center`:
  - co khung mau tach ro `Flow dieu phoi`, `Nguon MSDN`, `Dieu khien run`,
    `Quan sat he thong`, `Cong cu nhanh`, va `Log live`
  - giup user vua chay, vua nhin duoc trang thai workbook/runtime/artifact moi nhat
  - van dung lai engine production cu, khong doi logic backend
- Rule mo rong:
  - moi feature user-facing moi cua project phai duoc xem xet dua vao GUI
    `Control Center`
  - neu feature do can user ra quyet dinh, GUI phai co diem chon ro rang cho user
    thay vi an sau launcher/script rieng
- `launchers/` da duoc rut gon chi con cac wrapper core phuc vu GUI,
  portable setup, export, SQLite review/backup, va cac phase dang su dung that.
- Trong GUI cua `CONTROL CENTER.08.06.26.bat`, user co the:
  - dan truc tiep MSDN,
  - doc clipboard,
  - hoac browse file `.txt/.csv/.xlsx`,
  - chon `Run P1 - Chi scrape`,
  - hoac `Run P1 - Scrape + 00_MASTER`,
  - hoac `Run P1 - Tao MS_BOOK lane`.
- `P1.5` khong con la mot phase user-facing tach rieng trong GUI.
  User chi can hieu:
  - `P1 = scrape current state`
  - sau do quyet dinh `dung tai day` hoac `di tiep prepare cho P2`
- `MS_BOOK` la huong workbook lane theo ngay de user thao tac gon hon:
  - thu muc: `data/INPUT_USER/MS_BOOK__dd.mm.yy`
  - file lane:
    - `MS_BOOK_1_WR__dd.mm.yy.xlsx`
    - `MS_BOOK_2_VIO_REVO__dd.mm.yy.xlsx`
    - `MS_BOOK_3_OTHER__dd.mm.yy.xlsx`
- `00_MASTER` dung `Record ID` canonical de noi cac sheet:
  - format: `REC__<MSDN>__<BUSINESS>__<ACTION>__<SEQ>`
  - `01_QUEUE` tao record; `02_TEXT_INPUTS`, `03_UPLOAD_FILES`,
    `04_REVIEW_GATES` mang lai dung record theo `Action Ref`
  - quan he nghiep vu nam o `Related action ref`, `Relation type`,
    `Relation group ref`
- `launchers/` la launcher phu cho ky thuat/handoff; khi user khong chac, uu tien
  mo `data\INPUT_USER\CONTROL CENTER.08.06.26.bat`.
- `data\INPUT_USER` da duoc rut gon de tranh roi: user chu yeu chi thay
  `CONTROL CENTER.08.06.26.bat`, `CLASSIC MENU.08.06.26.bat`,
  `00_MASTER_WORKFLOW`, va `ID_CODEBOOK_GUIDE.md`.
- Worker input CSV tam duoc chuyen sang `runtime/worker_inputs`, khong de lo ra
  trong thu muc input cua user.
- Neu can mang project sang may Windows khac, build zip portable bang
  `BUILD_PORTABLE_BUNDLE.bat`. Tren may dich, chay
  `data\INPUT_USER\CONTROL CENTER.08.06.26.bat`; file nay se
  tu goi `launchers/setup.bat` neu chua co local runtime.
- Neu muon giam token/context khi handoff cho agent, cai optional
  `requirements-headroom.txt` va chay `launchers\run_headroom_context_bridge.bat`.

## Core Rules

1. Luon dung local runtime do `launchers/setup.bat` quan ly, khong chay `venv` trong OneDrive.
2. Luon `ruff + black` truoc khi qua phase khac.
3. Luon `trace log + checkpoint + fallback + backup`.
4. Portal la web `ASPX/stateful`, khong uu tien `back/forward`.
5. Retry theo `safe root -> verify active MSDN -> replay forward`.
6. Moi thay doi tri thuc du an phai update vao `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`.
7. User-facing entrypoint canonical de run project la `data\INPUT_USER\CONTROL CENTER.08.06.26.bat`; launcher BAT co dien fallback la `data\INPUT_USER\CLASSIC MENU.08.06.26.bat`.

Rule update launcher:
- stamp launcher duoc giu tai `config/launcher_version.env`
- neu can doi stamp theo ngay update, chay:
  `py -3 update_launcher_version.py --stamp dd.mm.yy`
