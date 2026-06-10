# SQL Bilingual Learning Glossary

Tai lieu nay dung de hoc SQL trong chinh context cua project nay.

Muc tieu:

- vua lam project vua hieu SQL
- moi thuat ngu SQL deu co `English | Vietnamese`
- uu tien vi du dung ngay tren SQLite cua project
- giai thich ngan, de nho, de ap dung

---

## 1. Cach Doc Nhanh

Moi muc se co:

- `Term EN` = thuat ngu SQL tieng Anh
- `Term VI` = cach hieu tieng Viet
- `Data grain` = dang noi toi `table`, `view`, `field`, `row`, `cell`
- `Meaning` = y nghia ngan gon
- `Project example` = vi du ngay trong project nay

Giai thich 2 tu khoa quan trong:

- `grain` = cap du lieu dang noi toi
  vi du: dang noi toi 1 `table`, 1 `view`, 1 `field`, 1 `row`, hay 1 `cell`
- `hierarchy` = quan he cap bac cua doi tuong do
  vi du: doi tuong nay la cung cap voi doi tuong khac, hay la cha-con voi doi tuong khac

Mau hieu nhanh:

```text
companies = grain: table
ma_so_dn = grain: field
ma_so_dn thuoc companies = hierarchy: parent-child

companies va company_portal_profiles = grain: table
companies va company_portal_profiles = hierarchy: same level
```

---

## 2. Core SQL Terms

| Term EN | Term VI | Data grain | Meaning | Project example |
|---|---|---|---|---|
| `database` | co so du lieu | container | Noi chua toan bo bang/view | `business_violation.sqlite` |
| `table` | bang du lieu | table | Noi luu du lieu that | `companies`, `company_portal_detail_facts` |
| `view` | bang ao / view | view | Bang doc ra tu table de loc/sap xep/query de hon | `v_bhs_query_facts`, `v_portal_warning_list` |
| `column` | cot du lieu | field | Mot cot trong bang/view | `ma_so_dn`, `field_label`, `cell_value` |
| `field` | truong du lieu | field | Cach goi logic cua 1 thong tin | `trang_thai_hau_kiem` |
| `row` | dong du lieu | row | Mot dong trong table/view | 1 dong doanh nghiep trong `v_bhs_roots` |
| `cell` | o du lieu | cell | Giao diem giua row va column | 1 gia tri `cell_value` trong `company_portal_table_cells` |
| `query` | cau truy van | statement | Cau lenh SQL dung de lay du lieu | `SELECT ... FROM ... WHERE ...` |
| `select` | chon du lieu | statement | Chon cot muon xem | `SELECT ma_so_dn, ten_dn` |
| `from` | lay tu bang nao | statement | Chi ra table/view nguon | `FROM v_bhs_query_facts` |
| `where` | dieu kien loc | filter | Loc dong theo dieu kien | `WHERE ma_so_dn = '0313168057'` |
| `order by` | sap xep theo | sort | Sap xep ket qua | `ORDER BY row_index, col_index` |
| `group by` | nhom theo | aggregate | Gom nhom de dem/thong ke | `GROUP BY trang_thai_doanh_nghiep` |
| `count` | dem | aggregate | Dem so dong | `COUNT(*)` |
| `join` | noi bang | relation | Noi 2 bang/view theo khoa chung | noi `companies` voi `company_portal_profiles` |
| `left join` | noi trai | relation | Giu tat ca dong ben trai, ben phai co thi noi | dung khi muon giu danh sach doanh nghiep du chua co detail |
| `primary key` | khoa chinh | key | Khoa dinh danh 1 dong du lieu | `companies.id` |
| `foreign key` | khoa ngoai | key | Khoa noi sang bang khac | `company_id`, `portal_action_id` |
| `filter` | bo loc | filter | Loc ket qua theo dieu kien | loc theo `trang_thai_khoa` |
| `result set` | tap ket qua | result | Tap dong tra ve sau query | bang ket qua sau khi chay `SELECT` |

## 2A. Hierarchy Note

Phan nay rat quan trong de tranh nham cap:

| Object | Grain | Hierarchy relation |
|---|---|---|
| `table` | table | `table` la container; cung cap voi `view`, khong phai con cua `view` |
| `view` | view | `view` la container; cung cap voi `table`, khong phai field cua `table` |
| `field` / `column` | field | `field` thuoc `table` hoac `view` |
| `row` | row | `row` thuoc `table` hoac `view` |
| `cell` | cell | `cell` = 1 gia tri tai giao diem `1 row + 1 field` |
| `root` | root | `root` la cha |
| `branch` | branch | `branch` la con cua `root` |
| `leaf` | leaf | `leaf` la con cua `branch` |

Mau ghi nho:

```text
table and view = same level
field and row = deu thuoc table/view, nhung field khong la cha cua row
cell = khong cung cap voi row/field; cell la diem giao cua row va field
root -> branch -> leaf = cha con
```

Tom tat 1 cau:

```text
grain = dang noi toi cap nao
hierarchy = cap do quan he voi cap khac la gi
```

---

## 3. Query Pattern Song Ngu

### 3.1. `SELECT`

```sql
SELECT ma_so_dn, ten_dn
FROM companies;
```

- `SELECT` = chon cot can xem
- `FROM` = lay du lieu tu `table`
- Grain:
  - `companies` = `table`
  - `ma_so_dn`, `ten_dn` = `field`

### 3.2. `WHERE`

```sql
SELECT company_id, bhs_code, ma_so_dn, ten_dn
FROM v_bhs_roots
WHERE ma_so_dn = '0313168057';
```

- `WHERE` = loc `row` theo dieu kien
- Grain:
  - `v_bhs_roots` = `view`
  - moi dong tra ve = `row`

### 3.3. `ORDER BY`

```sql
SELECT company_id, ma_so_dn, ten_dn
FROM v_bhs_roots
ORDER BY ma_so_dn;
```

- `ORDER BY` = sap xep ket qua
- Grain:
  - `v_bhs_roots` = `view`
  - `ma_so_dn` = `field`
  - moi dong tra ve = `row`

### 3.4. `GROUP BY`

```sql
SELECT trang_thai_doanh_nghiep, COUNT(*) AS so_luong
FROM companies
GROUP BY trang_thai_doanh_nghiep;
```

- `GROUP BY` = nhom cac `row` theo 1 `field`
- `COUNT(*)` = dem so `row` trong moi nhom

### 3.5. `IS NULL` / `IS NOT NULL`

```sql
SELECT id, ma_so_dn, ten_viet_tat
FROM companies
WHERE ten_viet_tat IS NULL OR TRIM(ten_viet_tat) = '';
```

- `IS NULL` = truong chua co gia tri
- `TRIM(...) = ''` = gia tri rong sau khi bo khoang trang
- pattern nay rat hay dung de tim du lieu chua du

---

## 4. SQL Terms Gan Voi Project Nay

| SQL term | Viet de hieu | Data grain | Nghia trong project |
|---|---|---|---|
| `sheet-like view` | view giong sheet Excel | view | Nhu `v_portal_warning_list`, de filter/sort de hon |
| `fact table` | bang su kien/field query | table | `company_portal_detail_facts` |
| `cell table` | bang tung o du lieu | table | `company_portal_table_cells` |
| `lookup` | tra cuu | query | Tim 1 doanh nghiep theo `ma_so_dn` |
| `filterable row` | dong co the loc | row | 1 dong trong `v_bhs_detail_fields` hoac `v_portal_warning_list` |
| `lineage` | cha-con-chau du lieu | root/branch/leaf | `root_ref`, `parent_ref`, `lineage_path` |
| `append-only insert` | ghi noi tiep, khong ghi de lich su | row/event | Moi lan chay them 1 dong lich su moi vao `portal_actions`, `portal_action_logs`, `workflow_checkpoints` |
| `upsert` | neu da co thi cap nhat, neu chua co thi them moi | row | `companies` giu 1 dong hien hanh cho moi `ma_so_dn` |
| `current state` | trang thai hien hanh / moi nhat | row | Dong moi nhat cua doanh nghiep trong `companies` va `company_portal_profiles` |
| `history log` | nhat ky lich su | row/event | Can tach 2 loai: `technical history` trong `portal_action_logs` va `business history` trong `enterprise_history_logs` |
| `audit trail` | dau vet kiem toan / dau vet truy vet | log chain | Tap hop `portal_actions` + `portal_action_logs` + `workflow_checkpoints` + backup |
| `snapshot` | anh chup du lieu tai 1 thoi diem | row/file | 1 lan scrape detail cua BHS tai 1 thoi diem chay |
| `root ref` | ma tham chieu root | reference key | Khoa cha cao nhat, hien tai theo rule moi la `BHS_<MSDN>` |
| `year branch` | nhanh nam | branch key | Nhanh nam khoi tao ben duoi root, hien tai la `BHS_<YY>` |
| `delta append` | chi ghi phan chenh lech moi | row/event | Neu field/row moi hoac thay doi thi moi append vao `enterprise_history_logs` |
| `change event` | su kien thay doi | row/event | 1 dong lich su ghi `old_value -> new_value` hoac `new_row detected` |

---

## 5. Rule Hoc SQL Trong Project Nay

Tu nay khi minh dien giai:

1. Neu co thuat ngu SQL, minh se ghi `English | Vietnamese`.
2. Neu co du lieu, minh se chu thich grain:
   - `table`
   - `view`
   - `field`
   - `row`
   - `cell`
3. Neu co query, minh se giai thich ngan tung dong.
4. Neu co `JOIN`, `GROUP BY`, `WHERE`, minh se noi no dang dung de lam gi trong nghiep vu.

---

## 4A. Ghi Noi Tiep Trong SQL Cua Project Nay

Neu user noi:

```text
"ghi noi tiep du lieu doanh nghiep"
```

thi trong SQL cua project nay hieu thanh 2 lop khac nhau:

### Lop 1. Lich su noi tiep (append-only insert)

Y nghia:

- moi lan worker chay, he thong them dong moi
- khong xoa dong lich su cu
- dung de xem lai qua trinh va traceback

Bang tieu bieu:

- `portal_actions`
- `portal_action_logs`
- `workflow_checkpoints`
- ve sau co the la `enterprise_history_logs`

Tach nho them:

```text
technical append history
-> log click, retry, checkpoint, latency
-> luu trong portal_action_logs

business append history
-> log field/row moi hoac field/row thay doi
-> luu trong enterprise_history_logs
```

### Lop 2. Trang thai moi nhat (upsert current state)

Y nghia:

- moi doanh nghiep chi can 1 dong hien hanh de doc nhanh
- neu doanh nghiep da ton tai thi cap nhat lai thong tin moi nhat
- neu doanh nghiep chua ton tai thi tao moi

Bang tieu bieu:

- `companies`
- `company_portal_profiles`

Mau nho nhanh:

```text
history = append
current state = upsert
```

Vi du thuc te vua test:

```text
Truoc run:
- companies = 7
- portal_actions = 8

Sau run 3 ho so:
- companies = 8
- portal_actions = 11

Giai thich:
- co 1 doanh nghiep moi -> companies tang 1
- co 3 lan chay lookup -> portal_actions tang 3
```

Tom tat:

```text
Doanh nghiep = giu ban moi nhat
Lich su thao tac = ghi noi tiep
```

### 4B. Neu scrape chi lay thong tin moi append thi luu log the nao

Nguyen tac:

```text
Khong append lai toan bo profile moi lan scrape.
Chi append khi phat hien co field moi, row moi, hoac gia tri thay doi.
```

Hai lop can tach:

1. `current state (trang thai hien hanh)`

- luu o `companies`
- luu o `company_portal_profiles`
- luu o `company_portal_detail_facts`
- luu o `company_portal_table_cells`

2. `append history (lich su noi tiep)`

- luu o `enterprise_history_logs`
- moi dong = 1 `change event (su kien thay doi)`

Mau hieu nhanh:

```text
field khong doi
-> update last_seen_at
-> khong can append business history

field doi
-> update current state
-> append 1 dong enterprise_history_logs

row moi trong warning / violation / revocation
-> chen vao current table
-> append 1 dong enterprise_history_logs
```

Mot dong `business history append` nen co:

- `history_type (loai lich su)`
- `event_time (thoi diem phat hien)`
- `title (tieu de ngan)`
- `description (dien giai thay doi)`
- `raw_json (du lieu goc)`
- `normalized_json (du lieu chuan hoa)`

Neu muon de query hon nua, nen hieu nghia logic cua no nhu sau:

```text
ma_so_dn = doanh nghiep nao
branch_code = section nao
table_code = bang nao neu co
field_label = truong nao neu co
old_value = gia tri cu neu co
new_value = gia tri moi
change_type = new_field / changed_field / new_row / status_changed
```

---

## 6. Hoc Theo Thu Tu De Nho Nhat

Thu tu nen hoc:

1. `table` = bang du lieu that
2. `view` = bang ao de doc cho de
3. `field/column` = cot du lieu
4. `row` = dong du lieu
5. `SELECT ... FROM ... WHERE ...`
6. `ORDER BY`
7. `GROUP BY`
8. `JOIN`

---

## 7. Shortcut Ghi Nho

```text
table = bang that
view = bang ao de xem
field = cot / truong
row = dong
cell = o
SELECT = chon
FROM = tu bang nao
WHERE = loc
ORDER BY = sap xep
GROUP BY = nhom
JOIN = noi bang
```

---

## 8. Portal + Queue Terms (Dung cho phase ADD/DEL)

Giai thich nhanh cho cau hoi "alias la gi":

```text
alias = ten thay the (ten de user nhap/de nho), map vao ten ky thuat canonical.
```

Vi du:

```text
alias user nhap: xac_nhan_review_text
map vao field ky thuat: text_input_review_confirmed
```

| Term EN | Term VI | Data grain | Hierarchy | Meaning | Project example |
|---|---|---|---|---|---|
| `alias` | ten thay the | field naming | same level with canonical key | Ten de nho cho user, nhung he thong van luu theo key chuan | `xac_nhan_review_text` -> `text_input_review_confirmed` |
| `canonical key` | khoa chuan ky thuat | field naming | same level with alias | Ten on dinh dung cho code/query/storage | `warning_reason_removal` |
| `selector` | bo chon phan tu UI | ui locator | child of ui map | Chuoi de tim dung node tren DOM | `#btnSaveRemove` |
| `element` | phan tu giao dien | ui node | child under screen/form | Doi tuong co the click/fill/read | input, button, row link |
| `input element` | o nhap lieu | ui node | child of form | Element dung de type/paste text/date | o `ma_so_dn`, o ly do canh bao |
| `action button` | nut hanh dong | ui node | child of form/section | Nut trigger search/save/submit/upload | `Tim kiem`, `Them canh bao`, `Submit` |
| `OPTION_VARIANT_FIELD_GATE` | cong kiem soat bien the field theo option | validation gate | branch under queue validation | Chon option nao thi chi cho phep/yeu cau dung bo field cua option do | option `13` bat buoc bo field ngay |
| `TEXT_INPUT_REVIEW_GATE` | cong bat buoc review input text | validation gate | branch under queue validation | Co field can review thi bat buoc tick xac nhan truoc khi queue pass | `text_input_review_confirmed=checked` |
| `preflight` | kiem tra truoc khi chay that | validation stage | parent of run step | Kiem tra file/field/selector truoc live submit | preflight evidence file map |
| `trace log` | nhat ky dau vet | row/event | child under action | Log tung buoc thao tac de traceback | `portal_action_logs` |
| `checkpoint` | diem danh dau trang thai | row/event | child under workflow | Moc de tiep tuc/retry an toan | `workflow_checkpoints` |
| `fallback` | phuong an lui an toan | workflow rule | sibling of retry policy | Duong lui khi fail de tranh sai ho so | `auto -> semi -> manual` |
| `dead letter` | hang doi loi can review | row/event | child of queue governance | Noi giu item khong du dieu kien chay | `dead_letters` |
| `evidence_files_by_row` | map file theo tung dong/co quan | field | child under queue row | Dam bao upload dung file cho dung dong portal | `ATTACH_1792=>fileA|fileB` |
| `idempotency_key` | khoa tranh chay trung | field | child under queue row | Nhan dien action de khong submit trung | row queue phase 2 |
| `draft_status` | trang thai du thao | field | child under queue row | Chua cho submit that neu chua reviewed | `draft`, `reviewed` |
| `count_review_status` | trang thai review so dem WR/VIO/REVO | field | child under queue row | Xac nhan so luong truoc-sau da dung | `verified` |
| `governance_status` | trang thai phe duyet | field | child under queue row | Quyen gate cuoi truoc live submit | `approved`, `auto_approved` |

Mau doc 1 dong queue cho de:

```text
row queue = 1 action
field gate = dieu kien pass/fail
trace log + checkpoint = dau vet de retry/fallback
```
