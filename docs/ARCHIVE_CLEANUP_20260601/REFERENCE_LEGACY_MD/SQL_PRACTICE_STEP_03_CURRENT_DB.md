# SQL Practice Step 03 - Current DB

Tai lieu nay la bai thuc hanh SQL buoc 3, noi tiep truc tiep tu `Step 02`.

Muc tieu:

- hoc `WHERE` nhieu dieu kien
- hoc `AND / OR`
- hoc `GROUP BY + HAVING`
- hoc `JOIN + WHERE` tren du lieu that cua project

Note trinh bay:

- bang ket qua viet gon theo kieu ASCII hoa de tranh loi font/encoding
- gia tri goc trong SQLite van duoc giu nguyen theo text portal

---

## 1. Working Set Hien Tai

Working set cho `Step 03`:

- `companies` = `table`, `5 row`
- `company_portal_profiles` = `table`, `5 row`
- `v_bhs_roots` = `view`, `5 row`

Y nghia:

- buoc nay van hoc tren lop root/profile vi detail scrape branch chua co row
- day la lop tot nhat de hoc `WHERE`, `AND`, `OR`, `HAVING`, `JOIN`

---

## 2. ROOT -> BRANCH -> LEAF Cho Bai Hoc Nay

```text
ROOT: SQL Practice Step 03
|
|-- BRANCH: Multi-condition WHERE
|   |-- LEAF: AND voi dieu kien text + short name
|   `-- LEAF: AND voi prefix ma + ma noi bo portal
|
|-- BRANCH: OR logic
|   `-- LEAF: row co short name rong hoac ten chua SHIPPER
|
|-- BRANCH: GROUP BY + HAVING
|   |-- LEAF: thong ke theo trang_thai_khoa
|   `-- LEAF: thong ke theo profile_status
|
`-- BRANCH: JOIN + WHERE
    `-- LEAF: company joined voi profile da co ma noi bo
```

---

## 3. `WHERE` Nhieu Dieu Kien - Multi-condition Filter

### 3.1. `AND` voi text + short name

Muc tieu:

- hoc `AND` = tat ca dieu kien deu phai dung

Grain:

- `companies` = `table`
- `ten_dn`, `ten_viet_tat` = `field`
- moi dong ket qua = `row`

Query 1:

```sql
SELECT id, ma_so_dn, ten_dn, ten_viet_tat
FROM companies
WHERE ten_dn LIKE '%SHIPPER%'
  AND TRIM(COALESCE(ten_viet_tat, '')) <> ''
ORDER BY id;
```

Ket qua that hien tai:

| id | ma_so_dn | ten_dn | ten_viet_tat |
|---:|---|---|---|
| `4` | `0313314974` | `CONG TY TNHH SHIPPER` | `SHIPPER` |

Giai thich:

- `LIKE '%SHIPPER%'` = ten doanh nghiep co chua `SHIPPER`
- `AND` = phai dong thoi co `ten_viet_tat` khong rong
- `COALESCE(..., '')` = neu `NULL` thi doi thanh chuoi rong de de kiem tra

### 3.2. `AND` voi prefix ma + ma noi bo portal

Grain:

- `companies` = `table`
- `company_portal_profiles` = `table`
- ket qua sau join = `row`

Query 2:

```sql
SELECT c.id, c.ma_so_dn, c.ten_dn, p.portal_ma_noi_bo
FROM companies c
LEFT JOIN company_portal_profiles p ON c.id = p.company_id
WHERE c.ma_so_dn LIKE '03133%'
  AND p.portal_ma_noi_bo IS NOT NULL
  AND TRIM(p.portal_ma_noi_bo) <> ''
ORDER BY c.id;
```

Ket qua that hien tai:

| id | ma_so_dn | ten_dn | portal_ma_noi_bo |
|---:|---|---|---|
| `4` | `0313314974` | `CONG TY TNHH SHIPPER` | `0012230389` |
| `5` | `0313347218` | `CONG TY TNHH MOT THANH VIEN THUC PHAM DUC LOC` | `0012505272` |

Giai thich:

- dieu kien 1 = ma_so_dn bat dau bang `03133`
- dieu kien 2 = profile da co `portal_ma_noi_bo`
- chi nhung `row` nao dung ca 3 dieu kien moi duoc giu lai

---

## 4. `OR` - Mot Trong Hai Dieu Kien Dung

Muc tieu:

- hoc `OR` = chi can 1 trong cac dieu kien dung

Grain:

- `companies` = `table`
- `ten_viet_tat`, `ten_dn` = `field`

Query 3:

```sql
SELECT id, ma_so_dn, ten_dn, ten_viet_tat
FROM companies
WHERE TRIM(COALESCE(ten_viet_tat, '')) = ''
   OR ten_dn LIKE '%SHIPPER%'
ORDER BY id;
```

Ket qua that hien tai:

| id | ma_so_dn | ten_dn | ten_viet_tat |
|---:|---|---|---|
| `1` | `0313168057` | `CONG TY TNHH THUONG MAI DIEN LANH PHUC LONG` | `''` |
| `2` | `0313253270` | `CONG TY TNHH MOT THANH VIEN BLUE ANGEL` | `''` |
| `4` | `0313314974` | `CONG TY TNHH SHIPPER` | `SHIPPER` |

Giai thich:

- nhom 1 = short name rong
- nhom 2 = ten co chua `SHIPPER`
- `OR` lam cho ket qua mo rong hon `AND`

Doc nhanh:

```text
AND = chat hon
OR = rong hon
```

---

## 5. `GROUP BY + HAVING` - Nhom Roi Moi Loc

Khac nhau:

- `WHERE` = loc `row` truoc khi nhom
- `HAVING` = loc ket qua sau khi da `GROUP BY`

### 5.1. Thong ke theo `trang_thai_khoa`

Grain:

- `companies` = `table`
- `trang_thai_khoa` = `field`
- moi dong ket qua = `1 group row`

Query 4:

```sql
SELECT trang_thai_khoa, COUNT(*) AS so_luong
FROM companies
GROUP BY trang_thai_khoa
HAVING COUNT(*) >= 1
ORDER BY so_luong DESC, trang_thai_khoa;
```

Ket qua that hien tai:

| trang_thai_khoa | so_luong |
|---|---:|
| `Khong` | `5` |

Giai thich:

- `GROUP BY` = nhom theo `trang_thai_khoa`
- `HAVING COUNT(*) >= 1` = chi giu nhom co it nhat 1 dong
- vi hien tai chi co 1 nhom, query tra ve 1 dong

### 5.2. Thong ke theo `profile_status`

Grain:

- `company_portal_profiles` = `table`
- `profile_status` = `field`

Query 5:

```sql
SELECT profile_status, COUNT(*) AS so_luong
FROM company_portal_profiles
GROUP BY profile_status
HAVING COUNT(*) >= 1
ORDER BY so_luong DESC, profile_status;
```

Ket qua that hien tai:

| profile_status | so_luong |
|---|---:|
| `Khong con hoat dong tai dia chi da dang ky` | `5` |

Giai thich:

- day la cach thong ke tren lop `profile`
- sau nay khi co nhieu trang thai hon, `HAVING` se rat huu ich de loc nhom co tan suat lon

---

## 6. `JOIN + WHERE` - Noi Bang Roi Moi Loc

Muc tieu:

- hoc cach doc query theo thu tu nghiep vu

Hierarchy:

- `companies` va `company_portal_profiles` = `table`, same level
- `c.id = p.company_id` = quan he noi bang

Query 6:

```sql
SELECT c.id, c.ma_so_dn, c.ten_dn, p.portal_ma_noi_bo, p.profile_status
FROM companies c
LEFT JOIN company_portal_profiles p ON c.id = p.company_id
WHERE p.portal_ma_noi_bo IS NOT NULL
  AND TRIM(p.portal_ma_noi_bo) <> ''
ORDER BY c.id;
```

Ket qua that hien tai:

- tra ve `5 row`
- ca `5 doanh nghiep` deu co `portal_ma_noi_bo`

Giai thich:

```text
FROM / JOIN
-> tao tap row lien hop company + profile
-> WHERE loc nhung row co ma noi bo
-> ORDER BY sap xep ket qua
```

---

## 7. Grain + Hierarchy Nho Nhanh

| Object | Grain | Hierarchy |
|---|---|---|
| `companies` | `table` | same level voi `company_portal_profiles` |
| `company_portal_profiles` | `table` | same level voi `companies` |
| `v_bhs_roots` | `view` | same level voi `table` |
| `ma_so_dn` | `field` | thuoc `table/view` |
| `1 dong ket qua sau join` | `row` | row cua result set |
| `portal_ma_noi_bo` trong 1 dong | `cell` | giao diem cua `row + field` |

---

## 8. Bai Tap Nho

1. Doi `LIKE '%SHIPPER%'` thanh `LIKE '%GLOBAL%'`.
2. Doi `03133%` thanh `03132%`.
3. Doi `HAVING COUNT(*) >= 1` thanh `HAVING COUNT(*) >= 2`.
4. Thu bo `TRIM(...) <> ''` de xem ket qua co doi khong.

Neu ban muon, buoc tiep theo minh se lam `SQL Step 04` theo 1 trong 3 huong:

1. `CASE WHEN` de phan loai du lieu
2. `subquery` de hoc query long query
3. `detail facts/cells` ngay khi portal scrape co du lieu
