# Full Installation Guide - New Machine

Tai lieu nay la huong dan cai dat day du project tren may tinh moi.

Muc tieu:

- tao `venv` moi rieng biet tren may moi
- cai day du `requirements`
- cai Playwright Chromium
- tao va kiem tra SQLite local
- tao `config` moi tu template
- chay duoc project day du

---

## 1. Grain + Hierarchy

- `FULL_INSTALLATION_GUIDE_NEW_MACHINE.md`
  - `grain: guide file`
  - `hierarchy: root installation guide`
- `setup_portable.bat`
  - `grain: installer script`
  - `hierarchy: child under project root`
- `venv`
  - `grain: folder`
  - `hierarchy: child under project root; local-only environment for the target machine`
- `requirements.txt`
  - `grain: dependency file`
  - `hierarchy: child under project root; source for package install`
- `config/*.template.env`
  - `grain: template files`
  - `hierarchy: children under config folder`
- `config/*.env`
  - `grain: runtime config files`
  - `hierarchy: children created from templates on the target machine`

---

## 2. Ban Can Chuan Bi Gi Tren May Moi

Can co:

1. Windows co quyen ghi file trong thu muc du an
2. Python da cai san
3. Python da them vao `PATH`
4. Internet de cai `requirements` va Playwright Chromium

Kiem tra nhanh:

```cmd
python --version
```

Neu thay version Python hien ra thi OK.

Khuyen nghi:

- Python `3.11+`
- co quyen mo terminal `cmd` hoac `powershell`

---

## 3. Cach Nhan Ban Project Sang May Moi

Co 2 cach:

### Cach A. Dung portable bundle

- copy file `.zip` portable sang may moi
- giai nen
- vao thu muc project

### Cach B. Copy source code thu cong

- copy nguyen folder project
- nhung khong can copy `venv`
- nhung nen copy:
  - source code
  - `sqlite_schema.sql`
  - `requirements.txt`
  - `config/*.template.env`
  - docs va scripts `.bat`

Rule:

- `venv` = `grain: folder`
  - `hierarchy: local child of each machine`
  - khong nen copy `venv` cu sang may moi
- moi may phai tao `venv` moi rieng

---

## 4. Buoc Cai Dat Day Du

### Buoc 1. Mo thu muc project

Vi du:

```cmd
cd D:\portable\business-violation-system
```

### Buoc 2. Chay script cai dat portable

```cmd
setup_portable.bat
```

Y nghia:

- `setup_portable.bat`
  - `grain: installer script`
  - `hierarchy: child under project root`
- script nay se:
  - tao `venv`
  - cai `requirements.txt`
  - cai Playwright Chromium
  - tao `config/*.env` tu template neu chua co
  - chay `check_sqlite_connection.py --init-schema`

### Buoc 3. Xac nhan `venv` da duoc tao

Kiem tra:

```cmd
dir venv
dir venv\Scripts
```

Neu thay `venv\Scripts\python.exe` thi OK.

`venv`
- `grain: folder`
- `hierarchy: child under project root`

### Buoc 4. Xac nhan package da cai du

Kiem tra:

```cmd
venv\Scripts\python.exe -m pip list
```

Can co toi thieu:

- `fastapi`
- `uvicorn`
- `playwright`
- `python-dotenv`
- `openpyxl`
- `black`
- `ruff`

`requirements.txt`
- `grain: dependency file`
- `hierarchy: child under project root`

### Buoc 5. Xac nhan Playwright Chromium da cai

Kiem tra:

```cmd
venv\Scripts\python.exe -m playwright install chromium
```

Neu script bao da cai roi thi OK.

### Buoc 6. Xac nhan SQLite da san sang

Kiem tra:

```cmd
venv\Scripts\python.exe check_sqlite_connection.py
venv\Scripts\python.exe check_sqlite_connection.py --init-schema
```

Y nghia:

- `business_violation.sqlite`
  - `grain: file`
  - `hierarchy: child under data folder`
- `sqlite_schema.sql`
  - `grain: schema file`
  - `hierarchy: child under project root`

### Buoc 7. Dien file config tren may moi

Can sua:

- `config\sqlite.env`
- `config\portal.env`
- `config\database.env` neu can Supabase fallback

File template goc:

- `config\sqlite.template.env`
- `config\portal.template.env`
- `config\database.template.env`

Rule:

- secret that chi dien tren may dich
- khong hard-code secret trong Python

---

## 5. Giai Thich Tung File Can Sua

### 5.1. `config\sqlite.env`

- `grain: config file`
- `hierarchy: child under config folder`

Dung de:

- chi duong dan file SQLite
- chon backup dir
- bat WAL, timeout, foreign keys

Mau:

```env
SQLITE_DB_PATH=data/business_violation.sqlite
SQLITE_BACKUP_DIR=backups/sqlite
SQLITE_JOURNAL_MODE=WAL
SQLITE_SYNCHRONOUS=NORMAL
SQLITE_BUSY_TIMEOUT_MS=10000
SQLITE_FOREIGN_KEYS=ON
SQLITE_ONEDRIVE_MODE=false
```

### 5.2. `config\portal.env`

- `grain: config file`
- `hierarchy: child under config folder`

Dung de:

- URL portal
- user/pass portal
- browser kind

Mau:

```env
PORTAL_BROWSER_KIND=chromium
PORTAL_URL=https://your-real-portal-login-url
PORTAL_USERNAME=
PORTAL_PASSWORD=
PORTAL_BROWSER_PATH=
PORTAL_PROFILE_DIR=
PORTAL_HEADLESS=false
PORTAL_AUTO_LOGIN_TIMEOUT_SECONDS=10
PORTAL_SEMI_AUTO_TIMEOUT_SECONDS=60
PORTAL_MANUAL_TIMEOUT_SECONDS=300
PORTAL_POST_LOGIN_HOLD_SECONDS=20
```

### 5.3. `config\database.env`

- `grain: config file`
- `hierarchy: child under config folder`

Chi dung khi:

- can Supabase/Postgres fallback
- can migrate sau nay

Mau:

```env
DB_URL=
```

---

## 6. Kiem Tra Sau Cai Dat

### Kiem tra 1. Quality

```cmd
quality.bat
```

### Kiem tra 2. SQLite review

```cmd
run_sqlite_review.bat
```

### Kiem tra 3. API server

```cmd
run.bat
```

Sau do mo:

```text
http://localhost:8000/docs
```

### Kiem tra 4. Portal browser

```cmd
open_portal_browser.bat
```

Neu portal can mang noi bo/VPN thi phai dam bao may moi vao duoc mang do truoc.

---

## 7. Neu Muon Chay Bang Lenh Thu Cong

### Tao `venv`

```cmd
python -m venv venv
```

### Cai package

```cmd
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Cai Chromium

```cmd
venv\Scripts\python.exe -m playwright install chromium
```

### Tao config thu cong

```cmd
copy config\sqlite.template.env config\sqlite.env
copy config\portal.template.env config\portal.env
copy config\database.template.env config\database.env
```

### Init SQLite

```cmd
venv\Scripts\python.exe check_sqlite_connection.py --init-schema
```

### Chay API

```cmd
venv\Scripts\python.exe -m uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

---

## 8. Troubleshooting

### Loi 1. `python` khong ton tai

Nguyen nhan:

- chua cai Python
- hoac chua them vao `PATH`

Xu ly:

- cai lai Python
- tick `Add Python to PATH`

### Loi 2. Khong tao duoc `venv`

Nguyen nhan:

- Python loi
- quyen folder khong du

Xu ly:

- doi thu muc project
- mo terminal voi quyen phu hop

### Loi 3. Cai `requirements` that bai

Nguyen nhan:

- mat mang
- pip loi

Xu ly:

```cmd
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Loi 4. Playwright Chromium that bai

Nguyen nhan:

- mang loi
- firewall

Xu ly:

```cmd
venv\Scripts\python.exe -m playwright install chromium
```

### Loi 5. Portal khong vao duoc

Nguyen nhan:

- may moi chua vao VPN/mang noi bo
- portal host timeout

Xu ly:

- kiem tra VPN
- kiem tra route noi bo
- test lai browser thu cong

### Loi 6. SQLite bi khoa

Nguyen nhan:

- DB Browser dang mo va sua
- OneDrive sync conflict

Xu ly:

- dong DB Browser khi Python dang ghi
- neu can, doi active DB ra thu muc local ngoai OneDrive

---

## 9. Checklist Cai Dat Thanh Cong

- [ ] Python chay duoc
- [ ] `venv\Scripts\python.exe` ton tai
- [ ] `requirements.txt` da cai xong
- [ ] Playwright Chromium da cai
- [ ] `config\sqlite.env` ton tai
- [ ] `config\portal.env` ton tai
- [ ] `check_sqlite_connection.py --init-schema` chay OK
- [ ] `quality.bat` chay OK
- [ ] `run.bat` mo duoc API docs

---

## 10. Lenh Tieu Chuan Nhanh Nhat

Neu ban muon cach nhanh nhat tren may moi:

```cmd
setup_portable.bat
quality.bat
run.bat
```

Do la luong cai dat chuan hien tai.
