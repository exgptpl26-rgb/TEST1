# ID Codebook Guide

Tai lieu nay la bang huong dan va chu giai cho cac ma ID khi van hanh project.

Rule:

- Uu tien doc file nay khi can biet mot ma ID dung de lam gi.
- Tat ca ID duoc viet theo chuan song ngu: Tieng Viet (English).
- Neu mo rong them ID moi, phai cap nhat file nay va cap nhat code doc workbook neu can.

## 1. Tong quan

Project hien tai dang dung nhieu lop ID khac nhau:

```text
MSDN = doanh nghiep nao
Run ID = lan chay nao
Action Ref = cong viec/ho so nao trong lan chay do
Text Ref = nhom text input nao
Upload group ref = nhom file upload nao
Review gate ref = nhom checklist/review nao
SQLite action id = ban ghi thao tac nao trong SQLite
```

Noi ngan gon:

```text
MSDN = object doanh nghiep
Action Ref = object cong viec trong workbook
Run ID = object lan chay
```

## 2. Bang chu giai ID dang dung that

| Ten header | Ten ky thuat | Muc dich | Dung o dau | Vi du |
| --- | --- | --- | --- | --- |
| `Ma so DN (MSDN)` | `ma_so_dn` | Xac dinh doanh nghiep goc | `01_QUEUE`, `02_TEXT_INPUTS`, `03_UPLOAD_FILES`, `04_REVIEW_GATES`, SQLite | `0313644161` |
| `Ma lan chay (Run ID)` | `run_id` | Xac dinh mot lan chay tool/workflow | `01_QUEUE`, `07_TRACELOG_VIEW`, `08_DA_XU_LY` | `RUN_20260529_001` |
| `Ma tham chieu thao tac (Action Ref)` | `action_ref` | Xac dinh 1 cong viec/1 ho so nghiep vu trong workbook | `01_QUEUE`, `02_TEXT_INPUTS`, `03_UPLOAD_FILES`, `04_REVIEW_GATES`, `07_TRACELOG_VIEW`, `08_DA_XU_LY` | `BHS_0313644161__ADD_VIO__001` |
| `Tham chieu text (Text Ref)` | `text_ref` | Noi 1 nhom text input voi 1 action | `02_TEXT_INPUTS`, lien ket ve `01_QUEUE` qua `Text source ref` | `TXT_001` |
| `Tham chieu nhom file (Upload group ref)` | `upload_group_ref` | Noi 1 nhom file upload voi 1 action | `01_QUEUE`, `03_UPLOAD_FILES` | `UP_001` |
| `Tham chieu checklist (Review gate ref)` | `review_gate_ref` | Noi 1 nhom review gate/checklist voi 1 action | `01_QUEUE`, `04_REVIEW_GATES` | `RG_001` |
| `Ma thao tac SQLite (SQLite action id)` | `sqlite_action_id` | Xac dinh ban ghi action sau khi da queue/ghi vao SQLite | `01_QUEUE`, `08_DA_XU_LY`, SQLite | `152` |

## 3. ID nao la goc, ID nao la con

Hierarchy khuyen nghi hien tai:

```text
MSDN
-> Run ID
-> Action Ref
-> Text Ref / Upload group ref / Review gate ref
-> SQLite action id
```

Y nghia:

- `MSDN` la root doanh nghiep.
- `Action Ref` la root cong viec trong workbook.
- `Run ID` la root lan chay de trace.
- `Text Ref`, `Upload group ref`, `Review gate ref` la branch de noi sheet con.
- `SQLite action id` la khoa he thong sau khi da ghi vao SQLite.

## 4. Cach doc tung ID khi van hanh

### 4.1. MSDN

Dung khi:

- Can loc tat ca cac row cua cung 1 doanh nghiep.
- Can group mau, sort, export, thong ke.
- Can xem lich su cac cong viec cua 1 doanh nghiep.

Khong du:

- Khong du de phan biet 2 cong viec khac nhau tren cung 1 doanh nghiep.

### 4.2. Run ID

Dung khi:

- Can biet lan chay nao tao ra log/checkpoint nay.
- Can resume/doi chieu trace theo thoi diem.

Vi du:

```text
RUN_20260529_001
```

Rule:

- 1 `Run ID` co the chua nhieu `Action Ref`.

### 4.3. Action Ref

Dung khi:

- Can theo doi 1 ho so/nghiep vu cu the.
- Can noi giua `01_QUEUE` va cac sheet con.
- Can tim log/checkpoint nhanh nhat.

Vi du:

```text
BHS_0313644161__P1_SCRAPE__001
BHS_0313644161__ADD_VIO__001
```

Rule:

- Day la ID quan trong nhat trong workbook hien tai.
- Moi `Action Ref` chi nen dai dien cho 1 cong viec.
- Cac sheet con deu nen quay ve `Action Ref`.

### 4.4. Text Ref

Dung khi:

- 1 action can nhieu text input tren portal.
- Muon tach noi dung text ra khoi `01_QUEUE`.

Vi du:

```text
TXT_001
```

Rule:

- `02_TEXT_INPUTS.Action Ref` la lien ket chinh.
- `Text Ref` la ID nhom phu de user nhin nhanh.

### 4.5. Upload group ref

Dung khi:

- 1 action co nhieu file can upload.
- Can gom nhieu row upload thanh 1 nhom de trace.

Vi du:

```text
UP_001
```

### 4.6. Review gate ref

Dung khi:

- 1 action can checklist review truoc khi queue/submit.

Vi du:

```text
RG_001
```

### 4.7. SQLite action id

Dung khi:

- Cong viec da duoc dua vao SQLite.
- Can drill down tu workbook sang SQLite.

Vi du:

```text
152
```

## 5. Cach noi cac sheet voi nhau

### 5.1. 01_QUEUE -> 02_TEXT_INPUTS

Noi theo:

```text
01_QUEUE.Ma tham chieu thao tac (Action Ref)
==
02_TEXT_INPUTS.Ma tham chieu thao tac (Action Ref)
```

Ho tro them:

```text
01_QUEUE.Tham chieu nguon text (Text source ref)
==
02_TEXT_INPUTS.Tham chieu text (Text Ref)
```

### 5.2. 01_QUEUE -> 03_UPLOAD_FILES

Noi theo:

```text
01_QUEUE.Ma tham chieu thao tac (Action Ref)
==
03_UPLOAD_FILES.Ma tham chieu thao tac (Action Ref)
```

Ho tro them:

```text
01_QUEUE.Tham chieu nhom file (Upload group ref)
==
03_UPLOAD_FILES.Tham chieu nhom file (Upload group ref)
```

### 5.3. 01_QUEUE -> 04_REVIEW_GATES

Noi theo:

```text
01_QUEUE.Ma tham chieu thao tac (Action Ref)
==
04_REVIEW_GATES.Ma tham chieu thao tac (Action Ref)
```

Ho tro them:

```text
01_QUEUE.Tham chieu checklist (Review gate ref)
==
04_REVIEW_GATES.Tham chieu checklist (Review gate ref)
```

### 5.4. Workbook -> SQLite

Noi theo:

```text
Ma so DN (MSDN)
Ma tham chieu thao tac (Action Ref)
Ma thao tac SQLite (SQLite action id)
```

## 6. Khuyen nghi dung khi scale lon

Neu batch lon va nhieu nghiep vu:

- Sort theo `MSDN` truoc.
- Trong cung `MSDN`, sort theo `Action Ref`.
- Dung `Run ID` de tach cac dot chay.
- Khi resume, tim theo `Run ID` + `Action Ref`.
- Khi mo rong workbook, khong dung text tay de lien ket sheet; chi dung ID.

## 7. ID khuyen nghi tiep theo

Day la nhom ID khuyen nghi, chua phai toan bo da active trong code hien tai:

| Ten de xuat | Muc dich | Ghi chu |
| --- | --- | --- |
| `BHS ID (BHS ID)` | Root doanh nghiep cap ho so | Co the dat = `BHS_<MSDN>` |
| `Ma cong viec noi bo (Work Item ID)` | Root cong viec on dinh xuyen sheet va xuyen run | Manh hon `Action Ref` neu sau nay redesign workbook |
| `Ma ban ghi noi bo (Internal Record ID)` | Ma noi bo tong quat de report | Co the dung nhu alias user-facing cua `Work Item ID` |

Khuyen nghi:

```text
Gan han: tiep tuc dung Action Ref la khoa chinh workbook
Trung han: nang cap Action Ref thanh Work Item ID on dinh
Dai han: tach BHS ID / Work Item ID / Run ID ro rang
```

## 8. Vi du hoan chinh

```text
Ma so DN (MSDN): 0313644161
Ma lan chay (Run ID): RUN_20260529_001
Ma tham chieu thao tac (Action Ref): BHS_0313644161__ADD_VIO__001
Tham chieu text (Text Ref): TXT_001
Tham chieu nhom file (Upload group ref): UP_001
Tham chieu checklist (Review gate ref): RG_001
Ma thao tac SQLite (SQLite action id): 152
```

Doc vi du nay:

- Day la doanh nghiep `0313644161`.
- Lan chay nay la `RUN_20260529_001`.
- Cong viec dang xu ly la `ADD_VIO`.
- Text can dien nam trong nhom `TXT_001`.
- File can upload nam trong nhom `UP_001`.
- Checklist review nam trong nhom `RG_001`.
- Sau khi queue/ghi DB, action nay co `SQLite action id = 152`.

