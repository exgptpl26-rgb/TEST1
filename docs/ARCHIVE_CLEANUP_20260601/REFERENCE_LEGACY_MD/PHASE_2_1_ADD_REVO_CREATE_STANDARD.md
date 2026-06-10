# Phase 2.1 ADD_REVO Create Standard

Tai lieu nay chot khung ma hoa cho `ADD_REVO / Create`.

Trang thai:

- `pending_live_mapping`
- chi chot cac node da co trong selector config
- khong suy doan selector chua test that

## 1. ROOT -> BRANCH -> LEAF

```text
ROOT: ADD_REVO
BRANCH: THUHOI
LEAF: REVO_TITLE / REVO_DESC / REVO_UPLOAD / REVO_SAVE
```

## 2. Canonical code list

| Code | Loai | Y nghia | Trang thai |
|---|---|---|---|
| `REVO_SEC_01 (DN)` | `section_code` | khu thong tin doanh nghiep | pending live section label |
| `REVO_SEC_02 (TH)` | `section_code` | khu thong tin thu hoi | pending live section label |
| `REVO_SEC_03 (TLDK)` | `section_code` | khu tai lieu dinh kem | pending live section label |
| `REVO_TAB (Thu hoi)` | `branch_code / selector field` | mo khu/thanh Thu hoi | pending selector |
| `REVO_ADD_BTN (Add)` | `action button` | mo form them thu hoi | pending selector |
| `REVO_TITLE (Title)` | `field_code / title field` | tieu de thu hoi | pending selector |
| `REVO_DESC (Desc)` | `field_code / text cell` | noi dung/mo ta thu hoi | pending selector |
| `REVO_UPLOAD (Upload)` | `leaf_code / upload field` | upload file/evidence | pending selector |
| `REVO_SAVE (Save)` | `button_code / action button` | luu thong tin thu hoi | pending selector |
| `REVO_RESULT_ROW (Verify)` | `leaf_code / result row` | row verify sau submit | pending selector |

## 2A. User-facing naming standard

| Technical field | Technical type | User-facing label |
|---|---|---|
| `REVO_TAB` | `selector field` | `ThuHoiTab_FIELD` |
| `REVO_ADD_BTN` | `action button` | `ThemThuHoi_BUTTON` |
| `REVO_TITLE` | `title field` | `TieuDe_FIELD_01` |
| `REVO_DESC` | `text cell` | `MoTa_CELL_01` |
| `REVO_UPLOAD` | `upload field` | `TaiLieuDinhKem_UPLOAD` |
| `REVO_SAVE` | `action button` | `LuuThongTin_BUTTON` |
| `REVO_RESULT_ROW` | `result row` | `KetQua_ROW_01` |

## 3. Queue contract da xac nhan

```text
hs_action_code = ADD_REVO
action_type = add_revocation_decision
count_rule = WR = | VIO = | REVO +1
```

Field bat buoc da xac nhan trong queue:

- `ma_so_dn`
- `tieu_de`
- `mo_ta`
- `reviewed_warning_count_current`
- `reviewed_violation_count_current`
- `reviewed_revocation_count_current`
- `expected_warning_count_after`
- `expected_violation_count_after`
- `expected_revocation_count_after`

## 4. Guardrail

- Chua co artifact form live tuong duong `ADD_WR` hay `ADD_VIO`.
- Tu gio chi duoc coi day la `khung chuan`.
- Muon chot selector that phai test live portal lane `ADD_REVO / Create`.

## 4A. Save branch gate

Rule chung cho `REVO_SAVE`:

- `REVO_SAVE` la `SAVE_BRANCH_GATE`
- sau khi save thanh cong, phai xem day la `BRANCH: POST_SAVE`
- neu man hinh sau save hien:
  `In thong tin`, `Sua thong tin`, `Tai file`, `Trinh that`, hay nut tuong duong
  thi moi nut la 1 `LEAF` rieng can trace

Trace toi thieu:

- `add_revo_save_succeeded`
- `add_revo_postsave_branch_opened`
- `<action>_clicked`
- neu co file tai ve:
  `<action>_download_started`
  `<action>_download_saved`

Rule naming artifact:

- mau chung:
  `ADD_REVO_<CASE_CODE>__<ARTIFACT_CODE>__DD.MM.YY__<MSDN>.<ext>`
- hien tai van `pending_live_mapping`, nen khong duoc tu suy doan selector that cua branch sau save
