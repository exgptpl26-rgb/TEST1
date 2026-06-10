# Canonical Input Schema

Tai lieu nay chot `phieu tiep nhan dau vao` chung cho toan bo he thong.

Muc tieu:

- moi nguon input deu map ve cung 1 schema
- Python worker nao cung dung chung 1 khung payload
- de trace log, checkpoint, fallback, backup duoc dong bo
- giu duoc `raw input` truoc khi normalize
- sau normalize phai ra lop `lean canonical` de query/export/migrate

## 1. Nguyen tac

Tat ca input deu di qua chuoi:

```text
Ingest
-> Validate
-> Normalize
-> Backup
-> Batch item
-> Portal action
-> Governance
-> Submit/Verify
```

Rule bo sung:

```text
Raw-first:
- luu input goc truoc
- normalize sau
- khong duoc lam mat source row/payload goc

Lean canonical:
- key ky thuat uu tien tieng Anh/on dinh
- value da lam sach de query/export
- nhan nghiep vu co the de song ngu VI/EN
```

## 2. Nguon input duoc ho tro

| Source | source_type canonical | Ghi chu |
|---|---|---|
| Markdown | `markdown` | file `.md`, `.markdown` |
| CSV / TSV | `csv` | import bang |
| Excel | `excel` | `.xlsx`, `.xls` |
| API ngoai | `api` | payload tu he thong ngoai |
| Nhap tay | `manual` | Swagger/admin/manual fill |
| Portal | `portal` | du lieu den truc tiep tu portal worker |

## 3. Canonical envelope

Moi item sau khi normalize se co 2 lop:

1. `envelope`
   de quan ly workflow
2. `canonical_payload`
   de phuc vu nghiep vu portal va SQLite local

Raw source note:

- Lop `envelope`/`batch_items` phai co du thong tin de truy nguoc raw source row/payload
- Lop `canonical_payload` la ban da tinh gon cho worker/query/export
- Khi khong map het field, van giu raw va danh dau review, khong xoa dau vao goc

### 3.1. Envelope

```json
{
  "row_number": 1,
  "source_type": "markdown",
  "source_ref": "C:/path/to/file.md",
  "requested_action": "add_violation_notice",
  "action_type": "add_violation_notice",
  "ma_so_dn": "0302957250",
  "ten_dn": "Cong ty ABC",
  "dia_chi": "Dia chi doanh nghiep",
  "linh_vuc": "Linh vuc",
  "ghi_chu": "Ghi chu noi bo",
  "ma_vi_pham": "VP-2026-001",
  "tieu_de": "Tieu de nghiep vu",
  "mo_ta": "Mo ta nghiep vu",
  "muc_do": "medium",
  "evidence_files": [
    "evidence/a.pdf"
  ],
  "canonical_payload": {}
}
```

### 3.2. Canonical payload

```json
{
  "ma_so_dn": "0302957250",
  "ten_dn": "Cong ty ABC",
  "tieu_de": "Tieu de nghiep vu",
  "mo_ta": "Mo ta nghiep vu",
  "muc_do": "medium",
  "ma_vi_pham": "VP-2026-001",
  "payload_note": "Ghi chu nghiep vu cho worker",
  "ten_viet_tat": "ABC",
  "loai_hinh": "Cong ty co phan",
  "trang_thai_doanh_nghiep": "Dang hoat dong",
  "trang_thai_hau_kiem": "Canh bao",
  "trang_thai_khoa": "Chua khoa",
  "portal_ma_noi_bo": "PORTAL-001",
  "legal_representative_data": {
    "full_name": "Nguyen Van A",
    "id_number": "012345678901",
    "birth_date": "1988-01-01",
    "gender": "Nam",
    "address": "Dia chi dai dien",
    "province": "TP.HCM",
    "district": "Quan 1",
    "ward": "Phuong 1"
  },
  "extra_fields": {}
}
```

## 4. Field bat buoc

| Field | Bat buoc | Y nghia |
|---|---|---|
| `ma_so_dn` | Co | khoa tra cuu doanh nghiep |
| `requested_action` | Co | loai nghiep vu can xu ly |
| `source_type` | Co | biet input den tu dau |

Ghi chu:

- Trong implementation hien tai, `requested_action` duoc map tu `action_type` neu co.
- Neu input khong khai bao ro, he thong dang fallback ve `add_violation_notice`.

### 4.1. Batch lookup profile tối giản

Với phase tra cứu portal và lập `BIA HO SO`, input tối giản được phép chỉ có:

```csv
ma_so_dn
0313168057
0313253270
```

Ý nghĩa:

- `ma_so_dn` là khóa tra cứu.
- Các field như `ten_dn`, trạng thái, mã nội bộ sẽ được scrape từ portal.
- Đây là schema khuyến nghị cho batch 500-1000 doanh nghiệp.

Rule:

```text
Một dòng = một doanh nghiệp.
Không search song song trên portal.
Chỉ click hồ sơ nếu result row khớp đúng active_ma_so_dn.
```

Output bắt buộc sau scrape `BIA HO SO`:

| Output field | Ý nghĩa |
|---|---|
| `portal_ma_so_dn` | Mã số doanh nghiệp portal trả về |
| `portal_ma_noi_bo` | Mã số nội bộ portal |
| `ten_dn` | Tên doanh nghiệp |
| `ten_viet_tat` | Tên doanh nghiệp viết tắt |
| `trang_thai_doanh_nghiep` | Trạng thái doanh nghiệp |
| `trang_thai_hau_kiem` | Trạng thái hậu kiểm |
| `trang_thai_khoa` | Trạng thái khóa |

Các field này phải có mặt trong output dạng cột, không chỉ nằm trong `fields_json`.

## 5. Field nghiep vu chinh

| Field | Y nghia | Dung cho |
|---|---|---|
| `ten_dn` | ten doanh nghiep | mirror profile / display |
| `dia_chi` | dia chi doanh nghiep | identity support |
| `linh_vuc` | linh vuc hoat dong | governance / report |
| `ghi_chu` | ghi chu noi bo | admin note |
| `ma_vi_pham` | ma nghiep vu vi pham | theo doi case |
| `tieu_de` | tieu de yeu cau | display / submit |
| `mo_ta` | mo ta yeu cau | display / submit |
| `muc_do` | `low`, `medium`, `high`, `critical` | xep muc uu tien |
| `evidence_files` | danh sach file can upload | phase submit / evidence |
| `payload_note` | ghi chu cho worker | portal worker |

## 6. Field profile portal

| Field | Y nghia | Bang dich |
|---|---|---|
| `ten_viet_tat` | ten viet tat DN | `company_portal_profiles` |
| `loai_hinh` | loai hinh DN | `company_portal_profiles` |
| `trang_thai_doanh_nghiep` | trang thai hoat dong | `company_portal_profiles` |
| `trang_thai_hau_kiem` | status hau kiem / canh bao | `company_portal_profiles` |
| `trang_thai_khoa` | status khoa/mo | `company_portal_profiles` |
| `portal_ma_noi_bo` | ma noi bo tren portal | `companies`, `company_portal_profiles` |

## 7. Field dai dien phap luat

Nhom nay nhay cam, can luu y khong log plain text qua muc can thiet.

| Field | Noi luu |
|---|---|
| `legal_representative_data.full_name` | `company_portal_profiles.legal_representative_data` |
| `legal_representative_data.id_number` | `company_portal_profiles.legal_representative_data` |
| `legal_representative_data.birth_date` | `company_portal_profiles.legal_representative_data` |
| `legal_representative_data.gender` | `company_portal_profiles.legal_representative_data` |
| `legal_representative_data.address` | `company_portal_profiles.legal_representative_data` |
| `legal_representative_data.province` | `company_portal_profiles.legal_representative_data` |
| `legal_representative_data.district` | `company_portal_profiles.legal_representative_data` |
| `legal_representative_data.ward` | `company_portal_profiles.legal_representative_data` |

## 8. Requested action hop le

He thong hien tai dang chap nhan:

```text
scrape_profile
add_alert
add_violation_notice
add_revocation_decision
add_alert_source
lock_business
unlock_business
```

## 9. Mapping sang bang Supabase

### 9.1. Intake layer

| Canonical field | Bang/cot |
|---|---|
| `source_type` | `workflow_documents.source_type` |
| `source_ref` | `workflow_documents.onedrive_path` hoac metadata |
| input raw | `batch_items.raw_data` |
| normalized item | `batch_items.normalized_data` |

### 9.2. Portal action layer

| Canonical field | Bang/cot |
|---|---|
| `action_type` | `portal_actions.action_type` |
| `requested_action` | `portal_actions.payload.requested_action` |
| `ma_so_dn` | `portal_actions.portal_ma_so_dn` |
| `canonical_payload` | `portal_actions.payload` |
| `evidence_files` | `portal_evidence_uploads` sau khi dang ky file |

### 9.3. Company/profile layer

| Canonical field | Bang/cot |
|---|---|
| `ma_so_dn` | `companies.ma_so_dn` |
| `ten_dn` | `companies.ten_dn` / `company_portal_profiles.ten_dn` |
| `portal_ma_noi_bo` | `companies.portal_ma_noi_bo`, `company_portal_profiles.portal_ma_noi_bo` |
| profile status fields | `company_portal_profiles.*` |
| `legal_representative_data` | `company_portal_profiles.legal_representative_data` |

## 10. Rule validate

| Rule | Hanh vi |
|---|---|
| `ma_so_dn` rong | fail item ngay |
| `muc_do` sai | fallback ve `medium` |
| `requested_action` la gia tri la | fallback ve `add_violation_notice` |
| file input khong co row hop le | fail ca batch |
| file evidence khong ton tai | khong submit, dua vao `needs_review` |

## 11. Rule trace, checkpoint, fallback, backup

### 11.1. Trace

- intake trace vao `backups/<run_id>/trace.log`
- portal trace vao `portal_action_logs`

### 11.2. Checkpoint

Checkpoint khuyen nghi cho intake:

```text
row_received
row_validated
row_normalized
row_backed_up
row_written_batch_item
portal_action_created
```

### 11.3. Fallback

- item loi -> `dead_letters`
- batch khong vo duoc DB -> dung batch, khong commit nua
- action khong hop le -> fallback action mac dinh hoac `needs_review`

### 11.4. Backup

- copy file nguon vao `backups/<run_id>/source`
- luu `raw_rows.json`
- luu `normalized_rows.json`
- export `db_before/*.json` truoc commit

## 12. Muc tieu cho worker Python tiep theo

Khi quay lai code Python, moi worker phai nhan duoc item theo canonical schema nay.

Thu tu uu tien:

1. `workflow_runner.py`
   chot output normalize dung 100% spec nay
2. `excel_import_worker.py`
   map cot Excel ve spec nay
3. `portal_submit_worker.py`
   doc `portal_actions.payload` theo spec nay
4. `api.py`
   neu co tao action thu cong thi cung phai gui theo spec nay

## 13. Vi du ngan

### 13.1. Markdown/Excel row

```json
{
  "ma_so_dn": "0302957250",
  "ten_dn": "Cong ty ABC",
  "muc_do": "high",
  "action_type": "add_alert",
  "tieu_de": "Cham cap nhat thong tin",
  "mo_ta": "Can doi soat tren portal",
  "evidence_files": "evidence/a.pdf;evidence/b.pdf"
}
```

### 13.2. Sau normalize

```json
{
  "row_number": 1,
  "source_type": "markdown",
  "source_ref": "FLOW_EXAMPLE.md",
  "requested_action": "add_alert",
  "action_type": "add_alert",
  "ma_so_dn": "0302957250",
  "ten_dn": "Cong ty ABC",
  "muc_do": "high",
  "evidence_files": [
    "evidence/a.pdf",
    "evidence/b.pdf"
  ],
  "canonical_payload": {
    "ma_so_dn": "0302957250",
    "ten_dn": "Cong ty ABC",
    "tieu_de": "Cham cap nhat thong tin",
    "mo_ta": "Can doi soat tren portal",
    "muc_do": "high",
    "legal_representative_data": {},
    "extra_fields": {}
  }
}
```

## 14. Ket luan

`Canonical input schema` la diem bat dau cua phase worker.

Neu chua chot schema nay, worker Python rat de bi:

- moi file input mot kieu
- mapping lech bang
- trace/checkpoint khong dong bo
- submit portal sai payload

Sau buoc nay, chung ta da co "phieu tiep nhan dau vao" chung cho toan he thong.
