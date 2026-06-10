# Business Operation Playbook

Tai lieu nay dua project quay lai goc nhin nghiep vu. Phan ky thuat van ton tai, nhung o day minh goi ten theo cach user van hanh ho so.

Quyet dinh hien tai:

```text
Portal = nguon du lieu that
Python = engine thuc thi scrape / add / del / export
SQLite local = kho du lieu + queue + log + checkpoint + review view
DB Browser = man hinh xem/chinh co kiem soat
Supabase = du phong/migration sau nay
```

## 0A. Bo nao van hanh cua project

Rule goc:

```text
Python thuc thi
SQLite quan tri / luu tru
Portal la noi thao tac that
```

Y nghia:

| Thanh phan | Vai tro | Khong lam gi |
|---|---|---|
| `Python` | doc input, mo portal, scrape, add, del, upload, verify, export | khong giu vai tro kho du lieu chinh |
| `SQLite` | luu du lieu, queue, log, checkpoint, backup, review view | khong tu click portal, khong tu scrape, khong tu add/del |
| `Portal` | nguon du lieu that va noi submit nghiep vu that | khong phai noi luu queue noi bo |

Mo hinh van hanh:

```text
Input
-> Python xu ly
-> Portal thao tac that
-> Python verify ket qua
-> SQLite ghi du lieu / log / checkpoint
-> Review / Export / Backup
```

Ap dung cho Phase 2:

```text
SQLite queue
-> Python doc action can lam
-> Python thao tac portal
-> Python verify ket qua
-> SQLite ghi log / checkpoint / ket qua
```

Rule khong doi:

- moi buoc phai co trace log
- moi buoc phai co checkpoint
- moi buoc phai co fallback
- truoc batch lon phai co backup
- du lieu xuat ra phai theo ROOT -> BRANCH -> LEAF
- neu nghiep vu lien quan `WR / VIO / REVO` thi phai review du 3 nhom so dem `current -> after`, chi nhom muc tieu moi duoc `+1/-1`, va phai qua buoc `draft/review` truoc live submit
- click flow portal van giu nguyen

---

## 0. Mo hinh 2 phase nghiep vu chinh

Tu nay user-facing flow cua project duoc chot theo 2 phase lon:

```text
Phase 1 = Lay thong tin (moi nhat)
Phase 2 = Trinh ho so online -> approval -> ghi noi tiep ve Phase 1
```

Y nghia:

- `Phase 1 - Lay thong tin (moi nhat)`:
  - tra cuu portal
  - click vao doanh nghiep
  - scrape toan bo detail
  - sap xep du lieu theo `BHS root -> branch -> leaf`
  - ghi vao SQLite
  - canonical layer phai uu tien gia tri moi nhat

- `Phase 2 - Trinh ho so online`:
  - gom 2 sub-phase user-facing: `THÊM` va `GỠ/XÓA`
  - tao moi thao tac nghiep vu tren portal
  - co approval / governance truoc khi submit
  - co the `add warning`, `add violation notice`, `add revocation decision`
  - co the `remove warning`, `remove violation notice`, `remove revocation decision`
  - co the xoa muc san co trong `warning_list`, `violation_notice_list`, `revocation_decision_list`
  - sau khi submit / approval / delete / create xong, ket qua phai tu dong ghi noi tiep ve `Phase 1`
  - nghia la `Phase 1` luon giu trang thai moi nhat cua ho so

Queue-first rule moi:

```text
Phase 2 khong live submit truc tiep tu chat hay file tay.
Moi request phai queue vao SQLite truoc qua portal_submit_queue.py
-> review/approve tren v_submit_action_queue
-> roi moi den live submit worker.
```

```text
Neu la sub-phase GỠ/XÓA thi bat buoc phai co target locator de xac dinh dung row can go/xoa.
```

Rule lien ket 2 phase:

```text
Phase 1 = latest read model
Phase 2 = write / change workflow
Phase 2 xong -> auto refresh / auto write-back -> Phase 1
```

Support lane moi:

```text
Giua Phase 1 va Phase 2 co them 1 lane dieu phoi:
Phase 1 current state
-> surveillance / behavior / policy review
-> moi chot doanh nghiep nao can vao Phase 2
```

Tai lieu thao tac:

```text
PHASE_2_SURVEILLANCE_POLICY_PLAYBOOK.md
run_enterprise_operations_review.bat
review_enterprise_operations.py
```

Comment guide line tong hop:

```text
PROJECT_PHASE_LANE_STEP_COMMENT_GUIDE.md
```

Tai lieu nay dung de bat ky user/model nao cung biet:

- dang o phase nao
- lane nao
- step nao
- doc file nao truoc
- fallback/checkpoint nam o dau

---

## 1. Ten nghiep vu cua cac nhom du lieu

| Ten user-facing | Ten ky thuat | Bang SQLite | Y nghia |
|---|---|---|---|
| Bia ho so doanh nghiep | enterprise_identity | `companies` | dinh danh chinh cua doanh nghiep |
| Noi dung ho so portal | portal_profile | `company_portal_profiles` | thong tin profile doc tu portal |
| Phieu cong viec | work_ticket | `portal_actions` | moi lan tra cuu/submit/upload/verify |
| Nhat ky xu ly | operation_log | `portal_action_logs` | log tung thao tac, loi, latency |
| Moc kiem soat | checkpoint | `workflow_checkpoints` | diem dung an toan truoc khi qua step |
| Lich su doanh nghiep | enterprise_history | `enterprise_history_logs` | history log doc tu portal |
| Bang loi can xem lai | review_queue | `dead_letters` | loi can xu ly lai hoac needs_review |
| Bang xuat/backup | export_package | `export_runs` + `backups/sqlite` | goi backup/migration sach |
| Bang dieu hanh doanh nghiep | enterprise_caseboard | `v_enterprise_caseboard` | 1 row dieu hanh / 1 doanh nghiep |
| Nhom hanh vi doanh nghiep | enterprise_behavior_tags | `v_enterprise_behavior_tags` | 1 doanh nghiep co the co nhieu nhan hanh vi |
| Hang doi chinh sach | enterprise_policy_queue | `v_enterprise_policy_queue` | goi y lane xu ly va muc uu tien |

Comment guide:

```text
Bia ho so = ROOT
Phieu cong viec = BRANCH
Nhat ky / checkpoint / history = LEAF
```

Rule moi da chot:

```text
Sau khi input vao Ma so doanh nghiep hoac bat ky truong tra cuu nao,
neu portal tra ve thong tin doanh nghiep,
thi du lieu scrape duoc phai duoc gan la BIA HO SO.
```

Y nghia:

- `BIA HO SO` la lop ROOT cua ho so doanh nghiep.
- Du lieu nay ghi chinh vao `companies`.
- Du lieu profile portal chi tiet ghi vao `company_portal_profiles`.
- Moi phieu cong viec/log/checkpoint sau do phai tro ve BIA HO SO bang `root_ref` va `lineage_path`.

---

## 2. ROOT -> BRANCH -> LEAF nghiep vu

```text
ROOT: Ho so doanh nghiep
|
|-- BRANCH: Bia ho so
|   |-- LEAF: ma_so_dn
|   |-- LEAF: ten_dn
|   |-- LEAF: trang_thai_doanh_nghiep
|   `-- LEAF: trang_thai_hau_kiem
|
|-- BRANCH: Noi dung ho so portal
|   |-- LEAF: portal_ma_so_dn
|   |-- LEAF: portal_ma_noi_bo
|   |-- LEAF: raw_profile_json
|   `-- LEAF: normalized_profile_json
|
|-- BRANCH: Phieu cong viec tra cuu
|   |-- LEAF: search_input_filled
|   |-- LEAF: search_submitted
|   |-- LEAF: search_result_gate
|   `-- LEAF: company_detail_opened
|
|-- BRANCH: Nhat ky va checkpoint
|   |-- LEAF: portal_action_logs
|   |-- LEAF: workflow_checkpoints
|   `-- LEAF: sqlite_lookup_result_written
|
`-- BRANCH: Backup va export
    |-- LEAF: business_violation.sqlite snapshot
    |-- LEAF: csv/jsonl export
    `-- LEAF: manifest.json
```

---

## 3. Phase nghiep vu hien tai

Phase hien tai:

```text
Phase 1 - Lay thong tin (moi nhat)
```

Ten de nho:

```text
Tra cuu doanh nghiep, mo detail, sap xep du lieu, va giu trang thai moi nhat
```

Muc tieu:

- nhan `ma_so_dn`
- vao module `Doanh nghiep`
- dien vao input `Ma so doanh nghiep`
- bam `Tim kiem`
- neu co ket qua: doc tat ca truong ket qua, click ten doanh nghiep, mo chi tiet
- ghi du lieu vao SQLite local
- tao checkpoint va log de BOT COLLECTOR doi soat
- review bang DB Browser truoc khi chay batch lon

Phase tiep theo sau khi Phase 1 on dinh:

```text
Phase 2 - Trinh ho so online -> approval -> write-back ve Phase 1
```

---

## 4. Step-by-step nghiep vu

### Step A. Chuan bi phieu tra cuu nho

Input:

```text
data/input/small_lookup.csv
```

User dien:

```csv
ma_so_dn
0302957250
...
```

Rule:

- chi dien 3-5 ma so doanh nghiep lan dau
- moi dong la 1 ho so can tra cuu
- khong chay 500-1000 ma neu small run chua pass

Checkpoint:

```text
small_lookup_input_ready
```

### Step B. Backup truoc khi chay

Cong cu:

```cmd
backup_sqlite.py --purpose backup
```

Y nghia nghiep vu:

```text
chup lai so quan tri truoc khi ghi them ho so moi
```

Checkpoint:

```text
pre_lookup_backup_done
```

### Step C. Tra cuu portal

User-facing:

```text
vao Doanh nghiep -> nhap ma so doanh nghiep -> tim kiem
```

Technical translation:

```text
Action: fill + click
Element: input Ma so doanh nghiep + button Tim kiem
Node type: input_element + action_button
Selector: #GDTCodeSearch + button[onclick*='searchListEnterprise']
Checkpoint: search_submitted
```

Business rule:

```text
Input vao bat ky truong tra cuu
-> portal tra ve doanh nghiep
-> scrape thong tin doanh nghiep
-> gan vai tro BIA HO SO
-> ghi ROOT vao companies
```

### Step D. Danh gia ket qua

| Case | Nghiep vu | Xu ly | Checkpoint |
|---|---|---|---|
| A | Co ket qua | doc tat ca truong, sau do click ten doanh nghiep | `company_detail_opened` |
| B | Khong co ket qua | thong bao `chua co thong tin, kiem tra lai` | `search_result_not_found` |
| C | Ket qua mo ho | danh dau `needs_review` | `search_result_needs_review` |

### Step E. Ghi vao so quan tri SQLite

Bang ghi chinh:

| Nhom | Bang |
|---|---|
| Bia ho so | `companies` |
| Noi dung ho so | `company_portal_profiles` |
| Phieu cong viec | `portal_actions` |
| Nhat ky | `portal_action_logs` |
| Checkpoint | `workflow_checkpoints` |

Checkpoint:

```text
sqlite_lookup_result_written
```

Fallback:

```text
sqlite_lookup_result_write_failed
```

Neu SQLite ghi loi, worker van giu:

- `results.jsonl`
- `results.csv`
- `sqlite_ready_profiles.csv`
- `sqlite_write_error`

### Step F. Review nghiep vu sau small run

Cong cu:

```cmd
run_sqlite_review.bat
```

Hoac mo DB Browser:

```text
data/business_violation.sqlite
```

Can xem:

- `companies`
- `company_portal_profiles`
- `portal_actions`
- `portal_action_logs`
- `workflow_checkpoints`

Exit gate:

```text
small_run_sqlite_review_passed
```

---

## 5. Mau dien giai khi user click tay

Neu user noi:

```text
click vao ten doanh nghiep
```

Assistant phai dien giai:

```text
Action: click
Element: ten doanh nghiep trong bang ket qua
Node type: result_row
UI function: mo_ho_so_chi_tiet_doanh_nghiep
ROOT: Ho so doanh nghiep
BRANCH: Phieu cong viec tra cuu
LEAF: company_detail_opened
Expected checkpoint: company_detail_opened
Storage impact: sau khi doc se ghi SQLite vao companies/company_portal_profiles
Color: Green neu mo thanh cong, Red neu loi, Orange neu retry
```

---

## 6. Dieu kien duoc qua batch lon

Chi chay 500-1000 ma khi small run dat du:

- portal login on dinh
- `Doanh nghiep` module mo duoc
- input `Ma so doanh nghiep` fill dung
- search result gate dung case A/B/C
- neu co ket qua thi mo duoc chi tiet
- SQLite co record trong `companies`
- co `portal_actions`
- co `workflow_checkpoints`
- backup da tao truoc run
- khong co loi OneDrive/DB lock

Neu thieu bat ky muc nao, dung lai o small run va sua truoc.
