# SQL Practice Step 02 - Current DB

Tai lieu nay la bai thuc hanh SQL buoc 2, tiep tuc bam vao SQLite hien tai cua project.

Muc tieu:

- hoc `GROUP BY`, `LIKE`, `NULL`, va filter tren `view`
- moi query deu dung du lieu that dang co trong DB hien tai
- moi doi tuong deu duoc chu thich grain: `table`, `view`, `field`, `row`, `cell`
- moi query deu co giai thich song ngu `English | Vietnamese`

Note trinh bay:

- bang ket qua trong tai lieu nay viet gon theo kieu ASCII hoa de tranh loi font/encoding
- gia tri goc trong SQLite van duoc giu nguyen theo text portal

---

## 1. Working Set Hien Tai

Trang thai dung de hoc `Step 02`:

- `companies` = `table`, co `5 row`
- `company_portal_profiles` = `table`, co `5 row`
- `v_bhs_roots` = `view`, co `5 row`
- `company_portal_detail_facts` = `table`, co `0 row`
- `company_portal_table_cells` = `table`, co `0 row`
- `v_bhs_query_facts` = `view`, co `0 row`
- `v_bhs_query_table_cells` = `view`, co `0 row`

Y nghia:

- `Step 02` se hoc thuc chien tren 3 doi tuong chinh:
  - `companies` = `table`
  - `company_portal_profiles` = `table`
  - `v_bhs_roots` = `view`
- Lop detail `facts/cells` se hoc sau khi detail scrape that co du lieu.

---

## 2. ROOT -> BRANCH -> LEAF Cho Bai Hoc Nay

```text
ROOT: SQL Practice Step 02
|
|-- BRANCH: GROUP BY
|   `-- LEAF: thong ke doanh nghiep theo trang thai
|
|-- BRANCH: LIKE
|   |-- LEAF: tim ten doanh nghiep co chuoi TNHH
|   `-- LEAF: tim tren view theo ma prefix / keyword ASCII
|
|-- BRANCH: NULL / empty
|   |-- LEAF: tim ten viet tat trong
|   `-- LEAF: xac nhan ma noi bo portal khong bi trong
|
`-- BRANCH: View filter
    |-- LEAF: loc 1 BHS theo ma_so_dn
    `-- LEAF: loc view theo prefix ma_so_dn
```

---

## 3. `GROUP BY` - Grouping | Nhom Du Lieu

Muc tieu:

- hoc `GROUP BY | group rows by one field | nhom cac dong theo 1 truong`
- hoc `COUNT(*) | count rows | dem so dong`

Grain:

- `companies` = `table`
- `trang_thai_doanh_nghiep` = `field`
- moi dong ket qua sau khi nhom = `row`

Query 1:

```sql
SELECT trang_thai_doanh_nghiep, COUNT(*) AS so_luong
FROM companies
GROUP BY trang_thai_doanh_nghiep
ORDER BY so_luong DESC, trang_thai_doanh_nghiep;
```

Ket qua that hien tai:

| trang_thai_doanh_nghiep | so_luong |
|---|---:|
| `Khong con hoat dong tai dia chi da dang ky` | `5` |

Giai thich:

- `GROUP BY` = gom nhieu `row` co cung gia tri vao 1 nhom
- `COUNT(*)` = dem so `row` trong tung nhom
- hien tai ca `5 row` trong `companies` deu cung 1 trang thai doanh nghiep

Doc nhanh:

```text
1 field de nhom
-> nhieu row duoc gom lai
-> tra ve 1 row ket qua cho moi nhom
```

---

## 4. `LIKE` - Pattern Match | Tim Chuoi Giong

Muc tieu:

- hoc `LIKE | pattern matching | tim chuoi theo mau`
- hoc `%` = wildcard, nghia la "bat ky chuoi nao"

Grain:

- `companies` = `table`
- `ten_dn` = `field`
- moi dong tra ve = `row`

Query 2:

```sql
SELECT ma_so_dn, ten_dn
FROM companies
WHERE ten_dn LIKE '%TNHH%'
ORDER BY ma_so_dn;
```

Ket qua that hien tai:

| ma_so_dn | ten_dn |
|---|---|
| `0313168057` | `CONG TY TNHH THUONG MAI DIEN LANH PHUC LONG` |
| `0313253270` | `CONG TY TNHH MOT THANH VIEN BLUE ANGEL` |
| `0313287953` | `CONG TY TNHH GLOBAL TOURIST` |
| `0313314974` | `CONG TY TNHH SHIPPER` |
| `0313347218` | `CONG TY TNHH MOT THANH VIEN THUC PHAM DUC LOC` |

Giai thich:

- `%TNHH%` = ten co chua chuoi `TNHH`
- ket qua hien tai la `5 row`, vi ca 5 doanh nghiep deu co chuoi `TNHH`

Doc nhanh:

```text
LIKE '%abc%' = co chua abc
LIKE 'abc%' = bat dau bang abc
LIKE '%abc' = ket thuc bang abc
```

---

## 5. `NULL` Va Empty String - Gia Tri Trong / Chua Co

Muc tieu:

- hoc `IS NULL | chua co gia tri`
- hoc cach phan biet `NULL` va chuoi rong `''`

### 5.1. Empty short name tren `companies`

Grain:

- `companies` = `table`
- `ten_viet_tat` = `field`
- moi dong ket qua = `row`

Query 3:

```sql
SELECT id, ma_so_dn, ten_dn, ten_viet_tat
FROM companies
WHERE ten_viet_tat IS NULL OR TRIM(ten_viet_tat) = ''
ORDER BY id;
```

Ket qua that hien tai:

| id | ma_so_dn | ten_dn | ten_viet_tat |
|---:|---|---|---|
| `1` | `0313168057` | `CONG TY TNHH THUONG MAI DIEN LANH PHUC LONG` | `''` |
| `2` | `0313253270` | `CONG TY TNHH MOT THANH VIEN BLUE ANGEL` | `''` |

Giai thich:

- `IS NULL` = truong chua co gia tri that
- `TRIM(ten_viet_tat) = ''` = gia tri co the la chuoi rong hoac chi toan khoang trang
- trong DB hien tai, co `2 row` short name dang rong

### 5.2. Kiem tra ma noi bo portal khong bi trong

Grain:

- `company_portal_profiles` = `table`
- `portal_ma_noi_bo` = `field`

Query 4:

```sql
SELECT company_id, portal_ma_so_dn, portal_ma_noi_bo
FROM company_portal_profiles
WHERE portal_ma_noi_bo IS NOT NULL AND TRIM(portal_ma_noi_bo) <> ''
ORDER BY company_id;
```

Ket qua that hien tai:

- tra ve `5 row`
- nghia la ca `5 profile` deu da co `portal_ma_noi_bo`

Giai thich:

- `IS NOT NULL` = co gia tri
- `<> ''` = khong phai chuoi rong
- query nay thuong dung de kiem tra du lieu bat buoc da day du chua

---

## 6. Filter Tren `view` - View Filter | Loc Tren Bang Ao

Muc tieu:

- hoc loc tren `view`
- hieu `view` co the dung giong "sheet de doc" trong DB Browser

Hierarchy:

- `companies` va `company_portal_profiles` = `table`, same level
- `v_bhs_roots` = `view`, same level voi `table`
- `field` luon thuoc `table` hoac `view`

### 6.1. Loc 1 BHS theo `ma_so_dn`

Grain:

- `v_bhs_roots` = `view`
- `ma_so_dn` = `field`
- dong ket qua = `row`

Query 5:

```sql
SELECT bhs_code, ma_so_dn, ten_dn, portal_ma_so_dn, portal_ma_noi_bo, detail_node_count
FROM v_bhs_roots
WHERE ma_so_dn = '0313168057';
```

Ket qua that hien tai:

| bhs_code | ma_so_dn | ten_dn | portal_ma_so_dn | portal_ma_noi_bo | detail_node_count |
|---|---|---|---|---|---:|
| `0313168057` | `0313168057` | `CONG TY TNHH THUONG MAI DIEN LANH PHUC LONG` | `0313168057` | `0011813577` | `0` |

Giai thich:

- day la cach loc 1 `row BHS` cu the
- `detail_node_count = 0` hien tai co nghia la profile root da co, nhung detail scrape branch chua duoc ghi vao DB

### 6.2. Loc `view` theo prefix ma so doanh nghiep

Query 6:

```sql
SELECT ma_so_dn, ten_dn
FROM v_bhs_roots
WHERE ma_so_dn LIKE '03133%'
ORDER BY ma_so_dn;
```

Ket qua that hien tai:

| ma_so_dn | ten_dn |
|---|---|
| `0313314974` | `CONG TY TNHH SHIPPER` |
| `0313347218` | `CONG TY TNHH MOT THANH VIEN THUC PHAM DUC LOC` |

Giai thich:

- `03133%` = bat dau bang `03133`
- query nay rat hop de loc nhanh theo nhom ma

### 6.3. Loc `view` theo keyword ASCII trong ten

Query 7:

```sql
SELECT ma_so_dn, ten_dn, portal_ma_noi_bo
FROM v_bhs_roots
WHERE ten_dn LIKE '%SHIPPER%'
ORDER BY ma_so_dn;
```

Ket qua that hien tai:

| ma_so_dn | ten_dn | portal_ma_noi_bo |
|---|---|---|
| `0313314974` | `CONG TY TNHH SHIPPER` | `0012230389` |

Giai thich:

- day la pattern filter tren `view`
- user co the xem `view` nhu 1 `sheet` tong hop de `filter/sort`

---

## 7. `LEFT JOIN` Nho Lai Trong Context Step 02

Muc tieu:

- on lai quan he giua 2 `table`
- thay `JOIN` van dung de kiem tra du lieu truoc khi hoc detail tables

Query 8:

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

Ket qua that hien tai:

- tra ve `5 row`
- ca `5 row` deu noi duoc voi profile portal

Giai thich:

- `companies` = `table` cha nghiep vu cho root doanh nghiep
- `company_portal_profiles` = `table` profile portal lien ket
- `LEFT JOIN` = giu tat ca doanh nghiep o ben trai, du ben phai co hoac chua co du lieu

---

## 8. Luu Y Thuc Te Ve `LIKE` Va Tieng Viet Co Dau

Kiem tra thuc te tren DB hien tai:

```sql
SELECT ma_so_dn, ten_dn
FROM companies
WHERE ten_dn LIKE '%THỰC PHẨM%';
```

Va:

```sql
SELECT ma_so_dn, ten_dn
FROM companies
WHERE ten_dn LIKE '%ĐỨC LỘC%';
```

deu tra ve `0 row` trong environment hien tai.

Y nghia:

- SQLite co the gap van de ve Unicode normalization / collation / uppercase co dau
- vi vay khi tim kiem van hanh that, nen uu tien:
  - `ma_so_dn`
  - `portal_ma_noi_bo`
  - keyword ASCII on dinh nhu `TNHH`, `SHIPPER`
  - hoac bo sung field normalized o lop canonical sau nay

Rule thuc chien:

```text
Search reliable truoc bang ma ky thuat
-> sau do moi search text tieng Viet co dau
```

---

## 9. Grain + Hierarchy Nho Nhanh

| Object | Grain | Hierarchy |
|---|---|---|
| `companies` | `table` | same level voi `company_portal_profiles`, `v_bhs_roots` |
| `company_portal_profiles` | `table` | same level voi `companies` |
| `v_bhs_roots` | `view` | same level voi `table`; khong phai con cua `companies` |
| `ma_so_dn` | `field` | thuoc `table/view` |
| `1 dong doanh nghiep` | `row` | thuoc `table/view` |
| `1 gia tri ten_dn` | `cell` | giao diem giua `1 row + 1 field` |

Tom tat 1 cau:

```text
table/view = container cung cap
field/row = thuoc container
cell = gia tri tai giao diem row + field
```

---

## 10. Bai Tap Nho

1. Dung `GROUP BY` de thong ke theo `trang_thai_doanh_nghiep`.
2. Dung `LIKE '%TNHH%'` de tim ten doanh nghiep.
3. Dung `IS NULL OR = ''` de tim `ten_viet_tat` trong.
4. Dung `v_bhs_roots` de loc 1 `ma_so_dn`.
5. Dung `LIKE '03133%'` de loc view theo prefix.

Neu ban muon, buoc tiep theo minh se lam `SQL Practice Step 03` theo 1 trong 3 huong:

1. `JOIN + alias + multi-condition WHERE`
2. `GROUP BY + HAVING + aggregate`
3. `detail table/view query` ngay khi portal detail scrape co du lieu
