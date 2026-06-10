# Upload Inbox Guide

File nay dung cho truong hop it file va user muon lam thu cong.

## Muc tieu

- user tu doi ten file
- user tu chep file vao `data/INTAKE_FOLDER/upload_inbox/`
- worker doc file trong project, khong doc lung tung tren PC

## Cach lam don gian

### Bước 1. Chon packet_ref

Vi du:

```text
PKT001
```

### Bước 2. Doi ten file truoc khi chep vao inbox

Quy tac ten file:

```text
<dd.mm.yy>__<packet_ref>__<agency_short>__<seq>__<safe_original_name>.pdf
```

Vi du:

```text
26.05.26__PKT001__THUE__001__cong-van-thue.pdf
26.05.26__PKT001__THUE__002__phu-luc.pdf
26.05.26__PKT001__KHAC__001__bo-sung.pdf
```

### Bước 3. Chep file vao thu muc nay

Thu muc dich:

```text
data/INTAKE_FOLDER/upload_inbox/
```

### Bước 4. Dien mapping batch

Mo file:

```text
data/INTAKE_FOLDER/upload_batches/upload_batch_template.csv
```

Moi file = 1 row.

### Bước 5. Dien manifest tay neu muon truy vet ro hon

Mo file:

```text
data/INTAKE_FOLDER/upload_manifest/manual_intake_manifest_template.csv
```

Manifest tay khong bat buoc cho batch nho, nhung rat nen co.

## Agency short goi y

- `THUE` = Van ban cua co quan thue
- `TOAAN` = Ban an, quyet dinh cua Toa an
- `THIHANHAN` = Van ban cua co quan thi hanh an dan su
- `CONGAN` = Van ban cua co quan cong an
- `THANHTRA` = Ket luan cua co quan thanh tra
- `DKKD` = Thong bao vi pham cua Phong Dang ky kinh doanh
- `KHAC` = Khac

## Rule de worker doc dung

- chi dung file trong `data/INTAKE_FOLDER/upload_inbox/`
- `1 file = 1 row` trong batch mapping
- `portal_row_label` phai dung ten dong tren Muc 3 portal
- `file_order_in_row` phai dung thu tu upload trong cung 1 dong
- cung 1 file khong duoc gan 2 dong khac nhau trong cung 1 packet
