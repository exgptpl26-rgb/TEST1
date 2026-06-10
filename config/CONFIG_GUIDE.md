# Config Guide

Tat ca file cau hinh nguoi dung can sua deu nam trong thu muc `config/`.

## 1. SQLite config

File: [sqlite.env](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/sqlite.env)

Muc dich:
- cau hinh file SQLite cuc bo
- chon thu muc backup
- bat cac rule on dinh khi Python ghi DB
- giu Supabase thanh phuong an du phong sau nay

Mau:

```env
SQLITE_DB_PATH=data/business_violation.sqlite
SQLITE_BACKUP_DIR=backups/sqlite
SQLITE_JOURNAL_MODE=WAL
SQLITE_SYNCHRONOUS=NORMAL
SQLITE_BUSY_TIMEOUT_MS=10000
SQLITE_FOREIGN_KEYS=ON
SQLITE_ONEDRIVE_MODE=true
SQLITE_WRITE_MODE=append
```

Write mode rule:
- `SQLITE_WRITE_MODE=append`
  - giu lich su lookup, facts, rows, portal actions de doi chieu sau nay
  - phu hop khi can history log, delta compare, retry review
- `SQLITE_WRITE_MODE=current_state`
  - chi giu snapshot lookup moi nhat cua tung doanh nghiep trong SQLite
  - tu dong don cac lookup snapshot cu cua doanh nghiep sau khi ghi thanh cong snapshot moi
  - phu hop khi uu tien DB gon, chi can text/row moi nhat

CLI override:

```cmd
python portal_bulk_lookup_worker.py --input input.xlsx --sqlite-write-mode append
python portal_bulk_lookup_worker.py --input input.xlsx --sqlite-write-mode current_state
python sync_portal_results_to_sqlite.py --results-jsonl runtime/.../results.jsonl --sqlite-write-mode append
python sync_portal_results_to_sqlite.py --results-jsonl runtime/.../results.jsonl --sqlite-write-mode current_state
```

OneDrive rule:
- co the de DB trong OneDrive neu chi 1 may/1 worker ghi tai mot thoi diem
- khong mo DB Browser de sua DB khi Python dang ghi
- neu OneDrive tao conflict hoac sync cham, doi active DB ra thu muc local ngoai OneDrive va chi backup/export ve OneDrive

Kiem tra:

```cmd
python check_sqlite_connection.py
python check_sqlite_connection.py --init-schema
```

Backup:

```cmd
run_sqlite_backup.bat
python backup_sqlite.py --purpose backup
python backup_sqlite.py --purpose migration
```

Review sau khi lookup:

```cmd
run_sqlite_review.bat
python review_sqlite.py --limit 10
```

## 1A. Private secrets config

File private duy nhat:

- [private.secrets.env](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/private.secrets.env)
- [private.secrets.template.env](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/private.secrets.template.env)

Muc dich:

- gom toan bo `api key`, `username`, `password`, `DB_URL`, va secret nhay cam vao 1 noi
- giup repo co the public an toan hon
- cho phep user chi can xoa hoac khong commit 1 file truoc khi public

Rule:

- `config/private.secrets.env` = file private, khong commit
- neu muon public repo, xoa file nay hoac de file nay nam ngoai ban publish
- `.gitignore` da bo qua file nay
- `config/portal.env` va `config/database.env` gio chi giu public-safe config
- loader se nap `portal.env` / `database.env` truoc, sau do nap `private.secrets.env`
  de secret that ghi de gia tri trong file cong khai

Noi dung nen dat trong file nay:

- `PORTAL_URL`
- `PORTAL_USERNAME`
- `PORTAL_PASSWORD`
- `DB_URL`
- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- cac API key phat sinh sau nay nhu `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`

## 2. Supabase fallback config

File: [database.env](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/database.env)

Muc dich:
- ket noi Supabase/Postgres khi can migrate/sync sau nay
- khong bat buoc trong phase SQLite local hien tai
- file nay da duoc rut ve public-safe; secret that nam trong `private.secrets.env`

Nguyen tac:
- luon dung `Session pooler (IPv4)` neu may hien tai khong vao duoc direct host
- neu password co ky tu `@` thi doi thanh `%40`
- khong dat password trong dau `[]`

Mau:

```env
DB_URL=postgresql://postgres.<project_ref>:YOUR_PASSWORD@aws-0-<region>.pooler.supabase.com:5432/postgres
```

## 3. Portal config

File: [portal.env](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/portal.env)

Muc dich:
- luu URL dang nhap portal
- luu user/password portal
- chon browser mo portal
- file nay da duoc rut ve public-safe; secret that nam trong `private.secrets.env`

Quy tac browser:
- `PORTAL_BROWSER_KIND=chromium` la mac dinh khuyen nghi
- `chromium` la lua chon uu tien cho automation on dinh va de theo doi thao tac
- `auto` = tu detect browser kha dung
- co the ep thang `edge` hoac `chromium` neu can

Mau:

```env
PORTAL_BROWSER_KIND=chromium
PORTAL_BROWSER_PATH=
PORTAL_PROFILE_DIR=
PORTAL_HEADLESS=false
PORTAL_AUTO_LOGIN_TIMEOUT_SECONDS=10
PORTAL_SEMI_AUTO_TIMEOUT_SECONDS=60
PORTAL_MANUAL_TIMEOUT_SECONDS=300
PORTAL_POST_LOGIN_HOLD_SECONDS=20
PORTAL_KEEP_OPEN=false
```

Rule login fallback:

- mac dinh thu `auto login` trong `10s`
- neu khong xac nhan duoc thi fallback sang `semi-auto`
- neu van chua vao duoc thi fallback sang `manual`
- `semi-auto` = script tu dien user/pass, user co the bam Enter hoac click login
- `manual` = user tu thao tac truc tiep tren browser
- `post login hold` = giu browser mo them vai giay sau khi login thanh cong de user quan sat
- `PORTAL_KEEP_OPEN=true` = script khong tu dong dong browser sau login; user tu thao tac va tu dong cua so khi xong
- neu muon tu dong dong sau `2 phut`, dat:
  - `PORTAL_POST_LOGIN_HOLD_SECONDS=120`
  - `PORTAL_KEEP_OPEN=false`

## 4. Rule van hanh

- Khi URL / username / password portal doi: sua `private.secrets.env`
- Khi duong dan SQLite doi: sua `sqlite.env`
- Khi DB_URL / DB password doi sau nay: sua `private.secrets.env`
- Khi can doi sort export / output dir / naming convention / Excel behavior: sua `config/export/export_user_config.json`
- Khi can browser on dinh cho automation: giu `PORTAL_BROWSER_KIND=chromium`
- Khong sua gia tri secret trong code Python
- Luon chay `quality.bat` sau khi sua config lien quan den flow

## 5. Export config

File:

- [config/export/export_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/export/export_user_config.json)
- [config/export/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/export/README.md)

Muc dich:

- chinh thu muc xuat mac dinh
- chinh naming convention cua workbook
- chinh group sort cua sheet tong quan
- chinh mot so rule Excel co the bat/tat
- lane nay co `comment guide line` rieng tai `config/export/README.md` de user biet key nao sua o dau, input lay tu dau, output do sang dau

Thu tu sort hien tai trong config:

- `lock_status`
- `post_inspection_status`
- `enterprise_status`
- `name_or_msdn`

Rule:

- user sua trong file JSON, khong sua truc tiep trong code neu chi doi behavior
- neu file config export loi, code se fallback ve default an toan
- Python exporter, Node workbook builder, va helper chon thu muc xuat deu doc chung config nay

## 6. Operations review config

File:

- [config/operations/operations_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/operations/operations_user_config.json)
- [config/operations/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/operations/README.md)

Muc dich:

- chinh lane review doanh nghiep quy mo lon
- chinh priority mac dinh, lane mac dinh, row limit, output format
- gom mot config rieng cho `caseboard / behavior / policy`

Rule:

- user sua trong file JSON, khong sua code neu chi doi behavior review
- neu config loi, script review se fallback ve default an toan
- lane nay duoc dung boi `review_enterprise_operations.py` va `run_enterprise_operations_review.bat`

## 7. Portable config rule

Khi dong goi sang may khac:

- khong copy secret that neu khong can
- uu tien dung:
  - `sqlite.template.env`
  - `portal.template.env`
  - `database.template.env`
- tren may moi:
  - chay `data\INPUT_USER\CONTROL CENTER.08.06.26.bat`
  - file nay se tu goi `launchers/setup.bat` neu chua co local runtime
  - script setup se tao `sqlite.env`, `portal.env`, `database.env`, `private.secrets.env` neu chua co
  - sau do user tu dien secret that vao `private.secrets.env` tai may dich

## 7A. Local runtime config

File:

- [config/local_python_runtime.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/local_python_runtime.bat)

Muc dich:

- tach Python runtime, Playwright browsers, va pip cache ra khoi OneDrive
- giu code/data core trong repo, con moi truong chay duoc dat tren may local
- giup giam lag do sync va tranh loi khi mang project sang may Windows khac

Mac dinh:

```cmd
LOCAL_RUNTIME_ROOT=%LOCALAPPDATA%\AIAGENT-PROJECT\business-violation-system
LOCAL_VENV_DIR=%LOCAL_RUNTIME_ROOT%\venv
LOCAL_PLAYWRIGHT_BROWSERS_DIR=%LOCAL_RUNTIME_ROOT%\ms-playwright
LOCAL_PIP_CACHE_DIR=%LOCAL_RUNTIME_ROOT%\pip-cache
```

Rule:

- user uu tien sua file nay neu muon doi vi tri local runtime
- `launchers/resolve_local_runtime.bat` la lop resolve chung cho tat ca launcher active
- `launchers/setup.bat` co che do self-heal: thieu thi tao, co roi thi tai su dung va cai them package con thieu
- khong dat local runtime trong OneDrive neu muon giam lag va tranh sync conflict

## 8. Upload intake config

File:

- [config/upload/upload_intake_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/upload/upload_intake_user_config.json)
- [config/upload/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/upload/README.md)

Muc dich:

- chinh thu muc intake upload
- chinh naming convention file intake
- chinh alias co quan
- chinh file template batch upload
- chinh pattern file trong hop chon file

Rule:

- user sua file JSON, tool van doc dung theo config
- neu config loi, tool se fallback ve default an toan
- dung cho ca mode tool intake va mode intake thu cong
- mac dinh hien tai tat ca intake upload nam duoi `data/INTAKE_FOLDER/`

## 9. Headroom config

File:

- [config/headroom/headroom_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/headroom/headroom_user_config.json)
- [config/headroom/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/headroom/README.md)

Muc dich:

- tao `context pack` gon tu tai lieu active cua project
- wrap `codex` / `claude` bang `headroom wrap ...`
- giu lane nay optional, khong dong vao worker portal/SQLite flow

Rule:

- cai dat thong qua `requirements-headroom.txt`, khong them vao dependency bat buoc
- neu Headroom chua duoc cai, project core van chay binh thuong
- mac dinh profile la `core`, chi doc repo core compact context
- profile `full` chi dung khi user muon doc lai/doc sau/audit full
- output mac dinh nam tai `runtime/headroom/`
