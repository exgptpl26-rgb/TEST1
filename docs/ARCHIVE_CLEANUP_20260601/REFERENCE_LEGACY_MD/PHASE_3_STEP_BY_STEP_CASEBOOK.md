# Phase 3 Step-by-Step Casebook

Tai lieu nay la playbook thao tac thuc te cho:

```text
Phase 3 - Cua so tra cuu portal
```

Muc tieu:

- di tung buoc ro rang
- moi buoc co case A/B/C
- user click tay, assistant dien giai ky thuat + checkpoint
- khong di tiep neu chua qua duoc gate cua buoc truoc

## 0. Comment guide line

Doc file nay theo mo hinh:

```text
ROOT: Phase 3 - Cua so tra cuu portal

BRANCH: tung step nghiep vu
- Step 1 = login
- Step 2 = vao module Doanh nghiep
- Step 3 = target input
- Step 4 = fill input
- Step 5 = submit search
- Step 6 = danh gia ket qua
- Step 7 = mo detail
- Step 8 = scrape detail -> ghi SQLite

LEAF: chi tiet ky thuat trong tung step
- action
- element
- node_type
- selector
- ui_function
- checkpoint
- status_color
- retry/fallback
```

Cach doc nhanh:

- `ROOT` = toan bo phase scrape portal
- `BRANCH` = moi buoc user thuc hien tren portal
- `LEAF` = thong so ky thuat can log, retry, va handoff

Input -> Process -> Output:

| Muc | Input lay tu dau | Process o dau | Output do sang dau |
|---|---|---|---|
| Search input | user/manual/batch `ma_so_dn` | portal search form | search result gate |
| Result row | portal tra ve ket qua | click ten doanh nghiep | company detail page |
| Detail page | portal company profile | scroll + scrape + classify | SQLite tables/views |
| Retry/fallback | BOT COLLECTOR + trace log | safe-root replay | checkpoint/evidence/needs_review |

---

## 1. Rule chung cua casebook

Moi buoc deu phai co:

```text
action
element
node_type
selector (neu biet)
ui_function
checkpoint
status_color
```

Safety contract bat buoc:

```text
trace + checkpoint + fallback + backup
```

Retry contract bat buoc:

```text
Neu loi UI/web/click/fill/detail:
-> retry toi thieu 3 lan
-> retry toi da 5 lan
-> khong dung browser back/forward lam mac dinh
-> moi lan retry phai restart ve safe root: module Doanh nghiep/Search form sach
-> clear cac input search da biet
-> verify `active_ma_so_dn` dung truoc khi submit
-> verify result row khop `active_ma_so_dn` truoc khi click ten doanh nghiep
-> replay forward dung steps tu safe root
-> neu het retry thi log `safe_root_replay_exhausted` va danh `needs_review`
```

BOT COLLECTOR phai biet loi o step nao thong qua:

```text
failed_step
retry_attempt
max_retries
retry_strategy
active_ma_so_dn
retryable
retry_exhausted
checkpoint
```

---

## 2. Flow step-by-step

### Step 1. Mo portal va dang nhap

Ky thuat:

```text
Flow: auto -> semi -> manual
Checkpoint: portal_login_completed
```

Case:

| Case | Dieu kien | Xu ly |
|---|---|---|
| A | vao thang portal | qua Step 2 |
| B | dung o login form | fallback theo thu tu auto -> semi -> manual |
| C | dung o SSL warning | proceed SSL roi moi dang nhap |

---

### Step 2. Vao module Doanh nghiep

Ky thuat:

```text
Action: click
Element: tab Doanh nghiep
Node type: navigation_selector
Selector: div.btn-ent.btn-item
Checkpoint: business_module_opened
```

Case:

| Case | Dieu kien | Xu ly |
|---|---|---|
| A | click thanh cong, vao module | qua Step 3 |
| B | click khong doi man hinh | wait + retry 3-5 lan theo safe-root restart/replay |
| C | khong tim thay tab | chup evidence + needs_review |

---

### Step 3. Chon dung input Ma so doanh nghiep

Ky thuat:

```text
Action: focus
Element: input Ma so doanh nghiep
Node type: input_element
Selector: #GDTCodeSearch
Checkpoint: search_input_targeted
```

Case:

| Case | Dieu kien | Xu ly |
|---|---|---|
| A | form co nhieu input | bat buoc target theo business label "Ma so doanh nghiep" |
| B | khong chac field nao | dung lai, inspect label/placeholder truoc khi fill |
| C | field bi disable | retry 3-5 lan sau wait/safe-root restart, neu van disable -> needs_review |

---

### Step 4. Fill ma so doanh nghiep

Ky thuat:

```text
Action: fill
Input text: 0302957250 (hoac ma runtime)
Checkpoint: search_input_filled
Business meaning: bat dau lap BIA HO SO neu portal tra ve doanh nghiep
```

Case:

| Case | Dieu kien | Xu ly |
|---|---|---|
| A | gia tri giu nguyen trong o input | qua Step 5 |
| B | gia tri bi mat sau blur | clear + fill lai |
| C | khong fill duoc | ghi `failed_step=search_input_filled`, safe-root restart/replay 3-5 lan |

---

### Step 5. Click Tim kiem

Ky thuat:

```text
Action: click
Element: button Tim kiem
Node type: action_button
Selector: button[onclick*='searchListEnterprise']
Checkpoint: search_submitted
```

Case:

| Case | Dieu kien | Xu ly |
|---|---|---|
| A | submit thanh cong | qua Step 6 |
| B | bam nhung khong phan hoi | wait + safe-root restart/replay 3-5 lan |
| C | button khong click duoc | fallback + evidence + needs_review |

---

### Step 6. Danh gia ket qua tim kiem (search result gate)

Ky thuat:

```text
Decision gate: search_result_gate
```

Case:

| Case | Dieu kien | Xu ly | Checkpoint |
|---|---|---|---|
| A | co ket qua | thong bao day du tat ca truong trong ket qua, sau do click vao ten doanh nghiep | company_detail_opened |
| B | khong co ket qua | thong bao "chua co thong tin, kiem tra lai" | search_result_not_found |
| C | ket qua mo ho/khong chac | chup evidence + needs_review | search_result_needs_review |

Rule nghiep vu da chot:

```text
Neu co ket qua -> thong bao day du tat ca truong -> click vao ten doanh nghiep
Neu khong co ket qua -> thong bao: chua co thong tin, kiem tra lai
Neu co ket qua tu bat ky input search nao -> scrape va gan vai tro BIA HO SO
```

---

### Step 7. Mo trang chi tiet doanh nghiep

Ky thuat:

```text
Action: click
Element: ten doanh nghiep trong result_row
Node type: result_row
Checkpoint: company_detail_opened
```

Case:

| Case | Dieu kien | Xu ly |
|---|---|---|
| A | mo duoc trang chi tiet | qua Step 8 |
| B | click nhung khong mo duoc detail | ghi `failed_step=company_detail_opened`, safe-root restart/replay 3-5 lan + evidence |
| C | result/detail khong khop ma dang xu ly | dung click, ghi `search_result_code_mismatch`, restart neu con retry |

---

### Step 8. Doc field chi tiet va map ve schema

Ky thuat:

```text
Action: read
Node type: detail_field
Checkpoint: company_profile_scraped
Storage target: SQLite local
Business layer: BIA HO SO
```

Rule detail branch:

```text
Sau khi `company_detail_opened`, trang chi tiet la branch con cua BHS root.
Worker phai scroll tu dau den cuoi trang truoc khi scrape.
Tat ca du lieu phai duoc phan vao 5 table portal:
1. THONG TIN DOANH NGHIEP (tren portal)
2. Danh sach canh bao (tren portal)
3. Danh sach thong bao vi pham (tren portal)
4. Danh sach quyet dinh thu hoi
5. Danh sach chuan hoa du lieu
```

Case:

| Case | Dieu kien | Xu ly |
|---|---|---|
| A | doc day du field can thiet | ghi SQLite local vao `companies` + `company_portal_profiles` + `company_portal_detail_nodes` |
| B | thieu field phu | luu raw + danh dau partial |
| C | thieu field quan trong | needs_review |
| D | scroll/scrape detail loi | giu BHS goc, ghi `failed_step=company_profile_scraped`, retry safe-root/replay |

ROOT -> BRANCH -> LEAF cua Step 8:

```text
ROOT: BHS-<ma_so_dn>
|
`-- BRANCH: portal_detail_full_scrape
    |-- BRANCH: THONG TIN DOANH NGHIEP (tren portal)
    |   `-- LEAF: tung field/value
    |-- BRANCH: Danh sach canh bao (tren portal)
    |   `-- LEAF: tung row/cell
    |-- BRANCH: Danh sach thong bao vi pham (tren portal)
    |   `-- LEAF: tung row/cell
    |-- BRANCH: Danh sach quyet dinh thu hoi
    |   `-- LEAF: tung row/cell
    `-- BRANCH: Danh sach chuan hoa du lieu
        `-- LEAF: tung row/cell
```

Checkpoint bat buoc:

| Checkpoint | Y nghia |
|---|---|
| `company_detail_scroll_started` | Bat dau cuon tu dau den cuoi trang detail |
| `company_detail_scroll_completed` | Da cuon xong, co thong tin `scroll_steps` |
| `company_profile_scraped` | Da scrape xong va sinh tree node |
| `company_profile_scrape_failed` | Mo duoc detail nhung scrape loi |

SQLite write gate:

| Case | Dieu kien | Xu ly | Checkpoint |
|---|---|---|---|
| D | ghi SQLite thanh cong | review bang DB Browser hoac `review_sqlite.py` | `sqlite_lookup_result_written` |
| E | ghi SQLite loi | giu JSONL/CSV fallback, xem `sqlite_write_error` | `sqlite_lookup_result_write_failed` |

---

## 3. Template tra loi nhanh cho thao tac click tay

Assistant phai tra theo mau:

```text
User command: ...
Action: ...
Element: ...
Node type: ...
Selector: ... (hoac can inspect DOM)
UI function: ...
ROOT: ...
BRANCH: ...
LEAF: ...
Expected checkpoint: ...
Status: ready/success/failed
Color: blue/green/red/...
```

---

## 4. Exit gate cua Phase 3

Phase 3 chi duoc coi la dat khi:

- vao duoc module Doanh nghiep
- tim kiem theo ma so doanh nghiep thanh cong
- xu ly dung nhanh co ket qua/khong co ket qua
- mo duoc chi tiet doanh nghiep neu co ket qua
- co trace + checkpoint + evidence cho cac buoc chinh

---

## 5. Ket luan

Tai lieu nay la:

```text
step-by-step + case-by-case operation playbook cho Phase 3
```

de user click tay cung van execute dung theo rule va de sau nay chuyen sang automation nhanh hon.
