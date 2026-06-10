# Portable Deployment Guide

Tai lieu nay chot quy trinh `backup + portable package + setup tren may khac`.

Muc tieu:

- co 1 ban portable chuan de mang sang may khac
- khong mang secret that
- van giu duoc SQLite-first flow
- co backup seed de khoi phuc va migrate khi can

---

## 1. Muc Tieu Portable

Portable package nay phai dam bao:

- `source code` = day du de chay
- `setup_portable.bat` = cai dat tren may moi
- `config template` = co san, nhung khong kem secret that
- `portable_seed_backup` = backup de khoi phuc va doi chieu
- `optional live SQLite DB` = co the kem hoac khong kem

---

## 2. Grain + Hierarchy

- `portable bundle` = package container
- `business_violation.sqlite` = `file`, child of package data folder
- `portable_seed_backup` = `folder`, same level with source folders inside package
- `config/*.template.env` = `template files`, child of config folder
- `setup_portable.bat` = `installer script`, child of package root

---

## 3. Rule Portable

1. Luon backup truoc khi dong goi.
2. Khong dua `config/database.env`, `config/portal.env`, `config/sqlite.env` that vao bundle.
3. Chi dua `*.template.env`.
4. Khong dua `venv`, cache, runtime tam, hoac secret logs vao bundle.
5. Co `PORTABLE_MANIFEST.json` de may moi biet can lam gi.
6. SQLite van la `primary operational layer`.
7. Supabase/Postgres chi la `fallback`.

---

## 4. Cach Tao Bundle

### Cach 1. Bundle day du kem live SQLite DB

```cmd
build_portable_bundle.bat
```

Lua chon:

- Enter / `N` = giu live SQLite DB trong bundle
- `Y` = bo live SQLite DB, chi giu portable backup/export seed

### Cach 2. Chay bang Python

```cmd
venv\Scripts\python.exe build_portable_bundle.py
venv\Scripts\python.exe build_portable_bundle.py --without-sqlite-db
```

Ket qua:

- zip bundle nam trong `backups/portable/`

---

## 5. Ben Trong Bundle Co Gi

| Item | Grain | Hierarchy | Purpose |
|---|---|---|---|
| `business-violation-system/` | folder | root container | package goc |
| `setup_portable.bat` | file | child under package root | cai tren may moi |
| `PORTABLE_MANIFEST.json` | file | child under package root | huong dan bundle |
| `config/*.template.env` | file | child under `config/` | template cau hinh |
| `data/business_violation.sqlite` | file | child under `data/` | live SQLite DB, neu bundle co kem |
| `portable_seed_backup/business_violation.sqlite` | file | child under `portable_seed_backup/` | DB backup seed |
| `portable_seed_backup/exports/` | folder | child under `portable_seed_backup/` | csv/jsonl backup seed |

---

## 6. Cai Tren May Khac

### Buoc 1. Giai nen zip

Vi du:

```text
D:\portable\business-violation-system\
```

### Buoc 2. Chay setup

```cmd
setup_portable.bat
```

Script se:

- tao `venv`
- cai `requirements.txt`
- cai `playwright chromium`
- tao `config/*.env` tu `config/*.template.env` neu chua co
- chay `check_sqlite_connection.py --init-schema`

### Buoc 3. Dien config

Sua:

- `config/sqlite.env`
- `config/portal.env`
- `config/database.env` neu can

Rule:

- may moi tu dien secret that
- khong copy secret that qua chat/email neu khong can

### Buoc 4. Chay quality va run

```cmd
quality.bat
run.bat
```

---

## 7. Backup Rule Truoc Moi Lan Mang Di

Truoc khi tao bundle:

```cmd
venv\Scripts\python.exe backup_sqlite.py --purpose migration
```

Builder portable da tu dong lam buoc nay.

Y nghia:

- `migration` backup = data-only export seed
- phu hop de chuyen may, doi chieu, va migrate

---

## 8. Khi Nao Nen Bundle Co Live SQLite DB

### Nen co

- ban muon mang nguyen trang thai dang lam sang may khac
- ban muon tiep tuc DB Browser/SQLite tu diem dang co

### Nen bo live DB

- ban chi muon mang source + backup clean
- ban muon may moi tu khoi tao DB rieng
- ban muon giam rui ro copy nham data dang mo

---

## 9. Fallback

Neu may moi gap loi:

1. Xem `PORTABLE_MANIFEST.json`
2. Chay lai `setup_portable.bat`
3. Kiem tra `config/sqlite.env`
4. Chay:

```cmd
venv\Scripts\python.exe check_sqlite_connection.py --init-schema
venv\Scripts\python.exe review_sqlite.py --limit 10
```

5. Neu can seed lai:
   - dung `portable_seed_backup/exports`
   - hoac dung `portable_seed_backup/business_violation.sqlite`

---

## 10. Rule Chot

```text
Backup truoc
Portable khong mang secret
Template co san
SQLite-first
Seed backup co san
May moi tu dien secret va tu cai venv
```
