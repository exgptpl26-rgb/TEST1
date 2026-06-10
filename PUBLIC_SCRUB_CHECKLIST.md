# Public Scrub Checklist

Muc dich:

- giup public repo len GitHub ma khong lo secret, workbook van hanh, DB local, log, export, hay file upload that
- khong doi logic chay cua project

## 1. Secret auth

Can xac nhan:

- `config/private.secrets.env` khong duoc commit
- file private nay hoac khong ton tai, hoac nam ngoai ban push
- `config/portal.env` va `config/database.env` chi con public-safe config

File private duy nhat hien tai:

- [config/private.secrets.env](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/private.secrets.env)

File mau de giu lai trong repo:

- [config/private.secrets.template.env](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/private.secrets.template.env)

## 2. Generated data khong nen public

`.gitignore` da chan san:

- `runtime/`
- `backups/`
- `portal_outputs/`
- `export_files/`
- `data/business_violation.sqlite*`
- `data/INPUT_USER/00_MASTER_WORKFLOW/*.xlsx`
- `data/INPUT_USER/MS_BOOK__*/`
- `data/upload_archive/`
- `data/upload_batches/`
- `data/upload_failed/`
- `data/upload_inbox/`
- `data/upload_manifest/`
- `evidence/raw/`

## 3. Manual review bat buoc truoc khi push

Can mo va doc lai nhanh cac file sau vi chung co the chua:

- IP noi bo
- portal URL that
- username van hanh
- note nghiep vu noi bo
- huong dan live submit khong nen public nguyen trang

Danh sach uu tien review:

- [HANDOFF.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/HANDOFF.md)
- [README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/README.md)
- [PROJECT_SINGLE_SOURCE_OF_TRUTH.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_SINGLE_SOURCE_OF_TRUTH.md)
- [PROJECT_RULE_CHANGELOG.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PROJECT_RULE_CHANGELOG.md)
- [config/CONFIG_GUIDE.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/CONFIG_GUIDE.md)

## 4. Git caveat quan trong

`.gitignore` chi chan file chua duoc track.

Neu mot file nhay cam da tung `git add` hoac da tung commit, thi:

- them vao `.gitignore` la chua du
- ban van phai `git rm --cached <file>` neu muon ngung track
- neu secret da tung len history, can rotate secret

## 5. Repo public-safe toi thieu nen con

Nen giu:

- source code `.py`, `.mjs`, `.bat`
- config template
- docs da duoc scrub
- schema, requirements, launcher, guide

Khong nen giu:

- DB local
- workbook van hanh that
- export that
- runtime trace
- upload file that
- portal artifact that
- secret file

## 6. Lenh review nhanh khuyen nghi

Tim chuoi nhay cam:

```powershell
rg -n -i "password|token|secret|api[_-]?key|username|DB_URL|PORTAL_PASSWORD|PORTAL_USERNAME|10\\." .
```

Tim file van hanh/generate:

```powershell
rg -n "business_violation.sqlite|MS_BOOK__|00_MASTER_WORKFLOW|portal_outputs|export_files|runtime" .gitignore README.md PROJECT_SINGLE_SOURCE_OF_TRUTH.md
```

## 7. Ket luan cho repo nay

Hien tai repo da co lop bao ve Git cho:

- secret auth
- runtime local
- SQLite local
- export/output
- workbook van hanh
- upload payload

Nhung truoc khi public that, van nen scrub tay cac file doc/knowledge lon nhu
`HANDOFF.md` va `PROJECT_SINGLE_SOURCE_OF_TRUTH.md` neu ban muon repo public sach hon.
