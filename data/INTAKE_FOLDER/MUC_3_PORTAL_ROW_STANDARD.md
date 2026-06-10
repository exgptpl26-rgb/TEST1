# Muc 3 Portal Row Standard

Day la bang tra nhanh de user map file vao dung dong cua `Muc 3. Tai lieu dinh kem`.

## Cach dung nhanh

1. Nhin dong that tren portal
2. Tim dong trung trong bang nay
3. Lay `agency_short`
4. Lay `row_code_internal`
5. Dien vao batch mapping

Luu y quan trong:

- `row_code_internal` o day duoc xem la `legacy alias` de user nho va nhap.
- Khi chay that, worker phai resolve lai theo `portal row label -> runtime attachment id` cua phien dang mo.
- Khong duoc tin tuyet doi vao so `1792/1793/...` vi `ADD_VIO` co the doi runtime id theo session.

## Bang chuan

| STT | Ten dong portal (VI) | English | agency_short | row_code_internal | alias ngan | Khi nao dung |
|---|---|---|---|---|---|---|
| 1 | `Ban an, quyet dinh cua Toa an` | `Court judgment / decision` | `TOAAN` | `ATTACH_1792` | `UP_01` | file thuoc nhom Toa an |
| 2 | `Van ban cua co quan thi hanh an dan su` | `Civil enforcement agency document` | `THIHANHAN` | `ATTACH_1793` | `UP_02` | file thuoc nhom Thi hanh an dan su |
| 3 | `Van ban cua co quan thue` | `Tax authority document` | `THUE` | `ATTACH_1794` | `UP_03` | file thuoc nhom Co quan thue |
| 4 | `Van ban cua co quan cong an` | `Police authority document` | `CONGAN` | `ATTACH_1795` | `UP_04` | file thuoc nhom Co quan cong an |
| 5 | `Ket luan cua co quan thanh tra` | `Inspection conclusion` | `THANHTRA` | `ATTACH_1796` | `UP_05` | file thuoc nhom Thanh tra |
| 6 | `Thong bao vi pham cua Phong Dang ky kinh doanh` | `Business registration office violation notice` | `DKKD` | `ATTACH_1797` | `UP_06` | file thuoc nhom DKKD |
| 7 | `Khac` | `Other` | `KHAC` | `ATTACH_1964` | `UP_07` | chi dung khi khong map duoc vao 6 dong tren |

## Vi du dien nhanh

Neu thay tren portal la:

```text
Van ban cua co quan thue
```

thi dien:

```text
agency_short = THUE
row_code_internal = ATTACH_1794
```

va worker se tu hieu:

```text
THUE / ATTACH_1794 / UP_03 -> "Van ban cua co quan thue" -> runtime attachment id hien tai tren portal
```

## Rule

- `portal_row_label_vi` la ten user nhin tren portal
- `agency_short` la ma ngan de doi ten file/intake
- `row_code_internal` la ma ky thuat dang alias de user nhap batch
- worker se doi alias nay thanh `runtime attachment id` o phien portal hien tai roi moi upload
- uu tien map vao dong chuyen biet
- chi dung `KHAC / ATTACH_1964` khi that su khong co dong phu hop

## File lien quan

- `upload_inbox/README.md`
- `upload_batches/upload_batch_template.csv`
- `upload_manifest/manual_intake_manifest_template.csv`
