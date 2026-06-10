# Upload Intake Config

Day la noi user chinh config cho intake upload ma khong can sua code.

## File can sua

- `config/upload/upload_intake_user_config.json`

## User co the chinh gi

### 1. Thu muc

Block:

```json
"directories"
```

Dung de doi:

- `upload_inbox`
- `upload_manifest`
- `upload_batches`
- `upload_archive`
- `upload_failed`

Mac dinh hien tai, tat ca deu nam duoi:

```text
data/INTAKE_FOLDER/
```

### 2. Naming convention

Block:

```json
"naming"
```

Key:

- `date_prefix_format`
- `stored_file_name_pattern`

Pattern hien tai:

```text
{date_prefix}__{packet_ref}__{agency_short}__{seq:03d}__{safe_original_name}{ext}
```

### 3. Agency alias

Block:

```json
"agency_aliases"
```

Dung de map cach user go vao thanh ma ngan noi bo:

- `thue` -> `THUE`
- `toa_an` -> `TOAAN`

### 4. Batch template

Block:

```json
"batch_template"
```

User co the doi:

- ten file template
- thu tu / ten cot template

Rule:

- neu doi ten cot, worker batch sau nay phai doc theo config nay hoac alias da duoc map

### 5. File name signal rules

Block:

```json
"file_name_signal_rules"
```

Muc dich:

- goi y doc ten file gan dung row upload
- dung cho truong hop ten file co mau nhu:
  - `560-TCS4-QLDN-ve-viec-thu-hoi...pdf`
  - `ban-an-toa-an...pdf`
  - `ket-luan-thanh-tra...pdf`

Rule uu tien:

1. `manual_portal_row_label`
2. `manual_agency_short`
3. `keyword_match`
4. `issuer_match`
5. `document_number_match`
6. `fallback_other`

Khuyen nghi:

- chi dung file name signal de `goi y`
- neu user da dien tay `portal_row_label` hoac `agency_short`, tool phai uu tien tay
- khong de worker tu suy doan file-name-only roi submit that ma khong co review

### 6. Dialog file type

Block:

```json
"dialog"
```

Dung de them/bot pattern file khi mo hop chon file.

## Rule

- uu tien sua file json, khong sua code neu chi doi behavior
- neu config loi, tool se fallback ve default an toan
- sau khi doi config, nen chay lai tool intake de kiem tra output
