# SQL Practice Step 01 - Current DB

Tai lieu nay la bai thuc hanh SQL buoc 1, bam dung vao SQLite hien tai cua project.

Muc tieu:

- hoc SQL bang du lieu that cua project
- moi query deu co song ngu `English | Vietnamese`
- moi doi tuong deu duoc chu thich grain: `table`, `view`, `field`, `row`, `cell`
- copy query la co the chay duoc trong DB Browser hoac SQLite tool

---

## 1. Hien Trang DB

Trang thai hien tai cua SQLite:

- `companies` = `table`, co `5 row`
- `company_portal_profiles` = `table`, co `5 row`
- `company_portal_detail_facts` = `table`, co `0 row`
- `company_portal_table_cells` = `table`, co `0 row`
- `v_bhs_roots` = `view`, co `5 row`
- `v_bhs_query_facts` = `view`, co `0 row`
- `v_bhs_query_table_cells` = `view`, co `0 row`

Y nghia:

- hien tai minh hoc SQL tot nhat tren:
  - `companies` = `table`
  - `company_portal_profiles` = `table`
  - `v_bhs_roots` = `view`
- 2 lop detail query:
  - `v_bhs_query_facts` = `view`
  - `v_bhs_query_table_cells` = `view`
  dang chua co du lieu vi batch detail scrape that chua chay duoc do portal timeout

---

## 2. Table 1 - `companies`

Grain:

- `companies` = `table`
- moi dong = `row`
- moi cot = `field`

Field chinh hien tai:

| Field | English | Vietnamese | Grain | Meaning |
|---|---|---|---|---|
| `id` | identifier | ma dinh danh noi bo | field | khoa chinh cua `table` |
| `ma_so_dn` | enterprise registration number | ma so doanh nghiep | field | khoa tra cuu chinh |
| `ten_dn` | enterprise legal name | ten doanh nghiep | field | ten doanh nghiep |
| `ten_viet_tat` | enterprise short name | ten viet tat | field | ten viet tat |
| `trang_thai_doanh_nghiep` | enterprise status | trang thai doanh nghiep | field | tinh trang hoat dong |
| `trang_thai_hau_kiem` | post-inspection status | trang thai hau kiem | field | tinh trang hau kiem |
| `trang_thai_khoa` | lock status | trang thai khoa | field | khoa hay khong |
| `root_ref` | root reference | tham chieu root | field | ma root cua BHS |
| `lineage_path` | lineage path | duong dan cay du lieu | field | duong dan `root` |

Query 1:

```sql
SELECT id, ma_so_dn, ten_dn
FROM companies;
```

Giai thich:

- `SELECT` = chon `field`
- `FROM companies` = lay du lieu tu `table`
- ket qua moi dong tra ve = `row`

---

## 3. Table 2 - `company_portal_profiles`

Grain:

- `company_portal_profiles` = `table`
- moi dong = `row`
- moi cot = `field`

Field chinh hien tai:

| Field | English | Vietnamese | Grain | Meaning |
|---|---|---|---|---|
| `company_id` | company id | ma lien ket doanh nghiep | field | noi sang `companies.id` |
| `portal_ma_so_dn` | portal registration number | ma so DN tren portal | field | ma DN theo portal |
| `portal_ma_noi_bo` | portal internal code | ma noi bo portal | field | ma noi bo |
| `profile_status` | profile status | trang thai profile | field | trang thai dong bo profile |
| `root_ref` | root reference | tham chieu root | field | root BHS |
| `lineage_path` | lineage path | duong dan cay du lieu | field | duong dan du lieu |

Query 2:

```sql
SELECT company_id, portal_ma_so_dn, portal_ma_noi_bo, profile_status
FROM company_portal_profiles;
```

Giai thich:

- day la doc 4 `field` tu 1 `table`
- moi dong tra ve = 1 `row profile`

---

## 4. View 1 - `v_bhs_roots`

Grain:

- `v_bhs_roots` = `view`
- moi dong = `row`
- moi cot = `field`

`view` nay tot cho hoc SQL vi no da noi san nhieu thong tin de doc de hon.

Field chinh hien tai:

| Field | English | Vietnamese | Grain | Meaning |
|---|---|---|---|---|
| `company_id` | company id | ma doanh nghiep noi bo | field | lien ket ve `companies` |
| `bhs_code` | BHS code | ma BIA HO SO | field | ma root de doc theo nghiep vu |
| `ma_so_dn` | enterprise registration number | ma so doanh nghiep | field | ma doanh nghiep |
| `ten_dn` | enterprise legal name | ten doanh nghiep | field | ten doanh nghiep |
| `portal_ma_noi_bo` | portal internal code | ma noi bo portal | field | ma noi bo |
| `portal_ma_so_dn` | portal registration number | ma so DN tren portal | field | ma portal |
| `detail_node_count` | detail node count | so node chi tiet | field | dem `root/branch/leaf` |
| `lineage_path` | lineage path | duong dan cay du lieu | field | duong dan root |

Query 3:

```sql
SELECT company_id, bhs_code, ma_so_dn, ten_dn
FROM v_bhs_roots;
```

Giai thich:

- `v_bhs_roots` = `view`
- `view` nay giong 1 `sheet` tong hop
- rat hop de `filter`, `sort`, `review`

---

## 5. `WHERE` - Loc Du Lieu

Muc tieu:

- hoc `WHERE | dieu kien loc`
- loc `row` theo 1 `field`

Query 4:

```sql
SELECT company_id, bhs_code, ma_so_dn, ten_dn
FROM v_bhs_roots
WHERE ma_so_dn = '0313168057';
```

Giai thich:

- `WHERE` = chi giu lai nhung `row` thoa dieu kien
- `ma_so_dn` = `field`
- ket qua thuong se la 1 `row` neu ma la duy nhat

---

## 6. `ORDER BY` - Sap Xep

Muc tieu:

- hoc `ORDER BY | sap xep`

Query 5:

```sql
SELECT company_id, ma_so_dn, ten_dn
FROM v_bhs_roots
ORDER BY ma_so_dn;
```

Giai thich:

- `ORDER BY ma_so_dn` = sap xep cac `row` theo `field ma_so_dn`

---

## 7. `COUNT(*)` - Dem So Dong

Muc tieu:

- hoc `COUNT(*) | dem so row`

Query 6:

```sql
SELECT COUNT(*) AS so_luong_doanh_nghiep
FROM companies;
```

Giai thich:

- `COUNT(*)` = dem tong so `row`
- `AS so_luong_doanh_nghiep` = dat ten hien thi cho cot ket qua

---

## 8. `JOIN` - Noi 2 Bang

Muc tieu:

- hoc `JOIN | noi bang`
- noi `companies` = `table` voi `company_portal_profiles` = `table`

Query 7:

```sql
SELECT
    c.id,
    c.ma_so_dn,
    c.ten_dn,
    p.portal_ma_so_dn,
    p.portal_ma_noi_bo,
    p.profile_status
FROM companies AS c
LEFT JOIN company_portal_profiles AS p
    ON c.id = p.company_id
ORDER BY c.id;
```

Giai thich:

- `companies AS c` = dat ten ngan cho `table companies`
- `company_portal_profiles AS p` = dat ten ngan cho `table company_portal_profiles`
- `LEFT JOIN` = giu tat ca `row` cua bang trai `c`
- `ON c.id = p.company_id` = dieu kien noi 2 `table`

Grain:

- `companies` = `table`
- `company_portal_profiles` = `table`
- moi dong tra ve sau `JOIN` = `row`

---

## 9. Cac View Detail Se Dung Sau

Hien tai chua co du lieu detail that, nhung sau khi portal scrape chay thanh cong thi se hoc tiep tren:

| Object | Grain | Dung de hoc gi |
|---|---|---|
| `v_bhs_query_facts` | view | doc `field/value` chi tiet |
| `v_bhs_query_table_cells` | view | doc `row/cell` cua bang portal |
| `v_portal_warning_list` | view | filter `row` canh bao |
| `v_portal_violation_notice_list` | view | filter `row` thong bao vi pham |

Query mau cho giai doan sau:

```sql
SELECT ma_so_dn, branch_code, field_label, field_value
FROM v_bhs_query_facts
WHERE ma_so_dn = '0313168057';
```

Grain:

- `v_bhs_query_facts` = `view`
- moi dong = `row`
- `field_label`, `field_value` = `field`

---

## 10. Bai Tap Nho

1. Tim tat ca `row` trong `v_bhs_roots`.
2. Loc 1 `row` theo `ma_so_dn`.
3. Dem so `row` trong `companies`.
4. Noi 2 `table`: `companies` va `company_portal_profiles`.

Neu ban muon, buoc tiep theo minh se lam:

- `SQL Practice Step 02`
- hoc `GROUP BY`
- hoc `LIKE`
- hoc `NULL`
- hoc filter tren `view` giong sheet Excel
