# Business Phase Template

Tai lieu nay dung de tach rieng `phase nghiep vu` ra khoi project cu the.

Muc tieu:

- dung nhu `template phase` cho project hien tai
- co the copy sang project khac
- giu duoc comment guide line de user khong ranh code van biet sua o dau
- tach phan `logic nghiep vu` khoi phan `portal/tech implementation`
- giu lai duoc `rule van hanh`, `chi dan`, va `yeu cau user` khi copy sang project khac

---

## 1. Cach dung tai lieu nay

Moi project moi co the giu nguyen khung sau:

```text
Phase code
-> Ten phase
-> Muc tieu nghiep vu
-> Dau vao
-> Xu ly
-> Dau ra
-> Checkpoint
-> Fallback
-> Backup
-> File can sua
```

Rule:

- `Ten phase` phai de user hieu duoc ngay
- `Phase code` phai on dinh de code/log/monitor cung doc duoc
- `Checkpoint` phai co ten ky thuat ngan, de worker dung lai
- `File can sua` phai ghi ro de user execute nhanh

---

## 1A. Operational rules that travel with the phase

Day la nhung rule phai di theo phase nay khi tai su dung cho project khac.

### 1A.1. Safety rule

Khong duoc qua step tiep theo neu chua co du 4 thu:

```text
trace log
checkpoint
fallback
backup
```

Rule nay la bat buoc cho moi phase.

### 1A.2. Clean-data rule

- du lieu phai sach, de doi soat, de migrate
- backup migration uu tien du lieu tho sach
- file binary la tuy chon retention, khong mac dinh bat buoc di cung
- history log va operational data phai xuat duoc de doi sang he thong khac

### 1A.3. Execution hygiene rule

- luon chay trong `venv`
- luon `ruff + black` truoc khi chuyen phase neu co code Python
- luon cleanup cache/rac ky thuat sau khi hoan thanh mot dot sua
- neu co frontend/React thi uu tien UI muot, khong block, va theo doi desktop + mobile

### 1A.4. Source-of-truth rule

- he thong nguon nghiep vu la `source of truth`
- layer database van hanh chi la `operational layer`
- worker tu dong hoa la `workflow engine`

### 1A.5. Natural-language operation rule

User co the noi theo ngon ngu tu nhien:

- `click vao ...`
- `nhap vao ...`
- `chon ...`
- `doc ...`

He thong phai tu dong dich sang:

```text
action
element
selector
node_type
ui_function
ROOT / BRANCH / LEAF
checkpoint
```

### 1A.6. Naming rule

- ten canonical phai la `snake_case`
- ten technical phai ngan, on dinh
- ten user-facing phai de hieu
- khong uu tien naming roi ren nhu `portal_ui__tree`
- naming mac dinh nen theo mau:

```text
canonical_name -> user_label -> context_meaning
```

### 1A.7. UI modeling rule

- phai phan biet `selector != element != input text`
- phai mo hinh UI bang:

```text
ROOT -> BRANCH -> LEAF
```

- moi node nen co:
  - `node_type`
  - `ui_function`
  - `color`
  - `status`
  - `can_continue`

### 1A.8. Login fallback rule

Neu phase co dang nhap vao he thong nguon:

```text
auto -> semi -> manual
```

Mac dinh timeout uu tien:

- `auto = 10s`
- `semi = 60s`
- `manual = 300s`

### 1A.9. SSL / internal portal rule

Neu he thong nguon la portal noi bo hoac SSL khong trust san:

- browser mo tay phai co co che bo qua certificate warning
- automation phai ignore HTTPS errors
- SSL warning khong duoc phep pha vo thiet ke workflow

### 1A.10. Export and portability rule

He thong phase khi hoan thien nen co kha nang xuat:

- `csv`
- `json`
- `jsonl`
- `xlsx`
- `docx`
- `pptx`

Nhung migration sach van uu tien:

```text
csv + json/jsonl
```

### 1A.11. Always-ready handoff rule

Moi phase phai ban giao duoc ngay, bat ky thoi diem nao.

Toi thieu handoff pack:

```text
phase_hien_tai
step_hien_tai
checkpoint_hien_tai
next_step
case_A_B_C
fallback
evidence_path
```

Neu thieu 1 muc tren, chua du dieu kien handoff.

---

## 2. Comment guide line cho phase nghiep vu

### 2.1. Mau comment chuan

```text
Phase code: phase_3
Ten phase: Cua so tra cuu portal
Muc tieu: tra cuu va lay du lieu nghiep vu tu he thong nguon
Dau vao: ma_so_dn / input request / search payload
Xu ly: mo nguon -> tim kiem -> mo chi tiet -> doc field -> ghi log
Dau ra: profile da doc / history da doc / evidence / trace
Checkpoint: search_form_ready, search_submitted, result_found, detail_opened
Fallback: retry co kiem soat -> needs_review
Backup: screenshot/html/json trace truoc khi qua step tiep theo
Sua logic o dau: worker portal / mapping doc / checkpoint map
```

### 2.2. Rule dat ten

| Loai | Rule |
|---|---|
| Phase code | `phase_1`, `phase_2`, ... |
| Phase ten ky thuat | `portal_lookup_phase`, `governance_phase` |
| Phase ten user-facing | `Cua so tra cuu portal`, `Ban quan tri nghiep vu` |
| Checkpoint | `snake_case`, ngan, mo ta ket qua da xac nhan |
| Fallback status | `retrying`, `needs_review`, `failed` |

### 2.3. Mau comment guide line mo rong

Dung mau nay neu muon phase co day du rule cua user:

```text
Phase code: phase_3
Ten phase: Cua so tra cuu portal
Business meaning: day la cua so lay du lieu that tu he thong nguon
Technical meaning: source_lookup_phase / portal_lookup_worker
User can say: click / nhap / chon / doc
System must translate to: action / element / selector / node_type / ui_function / checkpoint
Safety contract: trace + checkpoint + fallback + backup
Naming rule: snake_case canonical, user-facing label ro nghia
UI rule: ROOT -> BRANCH -> LEAF
Backup rule: giu du lieu sach, binary la tuy chon retention
Export rule: csv/json/jsonl la uu tien migration
```

---

## 3. Khung phase nghiep vu co the tai su dung

### Phase 1. Identity and profile foundation

| Muc | Noi dung |
|---|---|
| Phase code | `phase_1` |
| Ten phase | `Bia ho so + Noi dung ho so` |
| Muc tieu | xac dinh entity chinh va profile can quan tri |
| Dau vao | du lieu goc tu source of truth |
| Dau ra | schema profile, field mapping, identity rule |
| Checkpoint | `profile_model_defined` |
| Fallback | `needs_review` neu chua ro field |

### Phase 2. Intake normalization

| Muc | Noi dung |
|---|---|
| Phase code | `phase_2` |
| Ten phase | `Phieu tiep nhan dau vao` |
| Muc tieu | chuan hoa moi loai input ve mot request chung |
| Dau vao | markdown, excel, api, manual |
| Dau ra | canonical request |
| Checkpoint | `input_normalized` |
| Fallback | `dead_letter` neu input loi |

### Phase 3. Source lookup

| Muc | Noi dung |
|---|---|
| Phase code | `phase_3` |
| Ten phase | `Cua so tra cuu nguon` |
| Muc tieu | tra cuu he thong nguon va lay du lieu ve |
| Dau vao | search key, search payload |
| Dau ra | profile, history, status, evidence |
| Checkpoint | `source_opened`, `search_submitted`, `detail_opened`, `profile_scraped` |
| Fallback | `retrying` -> `needs_review` |

### Phase 4. Governance review

| Muc | Noi dung |
|---|---|
| Phase code | `phase_4` |
| Ten phase | `Ban quan tri nghiep vu` |
| Muc tieu | quyet dinh co cho di tiep hay khong |
| Dau vao | du lieu da scrape / action queue |
| Dau ra | approve, reject, retry, hold |
| Checkpoint | `governance_decided` |
| Fallback | quay lai phase truoc neu thieu du lieu |

### Phase 5. Execution / submit

| Muc | Noi dung |
|---|---|
| Phase code | `phase_5` |
| Ten phase | `Quay nop ho so online` |
| Muc tieu | dua du lieu vao he thong dich va xac nhan ket qua |
| Dau vao | action da duyet, file can upload |
| Dau ra | submit result, evidence, response |
| Checkpoint | `submit_started`, `upload_done`, `submit_done`, `submit_verified` |
| Fallback | retry co kiem soat, manual gate, needs_review |

### Phase 6. Monitoring and recovery

| Muc | Noi dung |
|---|---|
| Phase code | `phase_6` |
| Ten phase | `Phong dieu hanh` |
| Muc tieu | theo doi, doi soat, retry, audit, backup |
| Dau vao | trace, checkpoint, report, latency |
| Dau ra | decision, audit trail, backup package |
| Checkpoint | `monitor_updated`, `backup_completed`, `report_ready` |
| Fallback | pause run, recovery, rollback theo rule |

---

## 4. Bang tach `nghiep vu` va `ky thuat`

| Lop | Dung de lam gi | Vi du |
|---|---|---|
| `business_phase` | mo ta y nghia nghiep vu | `Cua so tra cuu nguon` |
| `technical_phase` | mo ta worker/module code | `portal_lookup_worker` |
| `checkpoint` | moc xac nhan may doc duoc | `profile_scraped` |
| `trace` | log theo tung thao tac | `portal_action_trace` |
| `fallback` | huong xu ly khi loi | `needs_review` |

Rule:

```text
Tai lieu cho user = uu tien business phase
Tai lieu cho code/log = uu tien technical phase + checkpoint
```

---

## 4A. Requirement pack from the current user

Day la goi yeu cau van hanh da duoc chot trong project hien tai, va nen di cung phase khi tai su dung:

| Requirement | Rule |
|---|---|
| Traceability | moi thao tac quan trong phai co tracelog |
| Stability | khong qua phase neu chua co checkpoint/fallback/backup |
| Collector support | phai co du metadata de BOT COLLECTOR hoc lai va doi chieu |
| User-friendly execution | user khong ranh code van phai biet click gi, sua dau |
| Naming clarity | ten phase, ten node, ten artifact phai ro context |
| Config isolation | password/url/browser/login rule nen de trong env/config rieng |
| Portal-first operation | profile, history, submit result uu tien doc tu portal nguon |
| Reusability | phase nghiep vu phai tach duoc khoi worker cu the |
| Data portability | backup/export phai de chuyen doi sang DB khac |
| Optional file retention | PDF/binary co the giu hoac xoa, metadata van phai giu |

---

## 5. Cach tai su dung cho project khac

Neu project khac khong dung portal nay, van giu duoc:

- Phase 1: identity/profile
- Phase 2: input normalization
- Phase 3: source lookup
- Phase 4: governance
- Phase 5: execution/submit
- Phase 6: monitoring/recovery

Chi can doi:

- ten he thong nguon
- field mapping
- worker cu the
- schema cu the
- retention/export rule

Khong can doi:

- phase framework
- checkpoint mindset
- fallback mindset
- backup truoc khi qua step tiep theo
- natural-language to technical translation mindset
- naming discipline
- ROOT / BRANCH / LEAF mindset
- trace-first va collector-friendly mindset

---

## 6. Ket luan

Tai lieu nay la:

```text
phase nghiep vu template + rule pack + guide line
```

de project hien tai dung,
va cung la khung co the tach ra de dung lai cho project khac ma khong phai viet lai tu dau.
