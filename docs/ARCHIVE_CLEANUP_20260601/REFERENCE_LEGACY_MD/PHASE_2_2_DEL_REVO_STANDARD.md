# Phase 2.2 DEL_REVO Standard

Tai lieu nay chot khung ma hoa cho session `DEL_REVO`.

Trang thai:

- `queue_standard_confirmed`
- `portal_live_mapping_pending`

## 1. ROOT -> BRANCH -> LEAF

```text
ROOT: DEL_REVO
BRANCH: THUHOI
LEAF: target row revocation can xoa
```

Doc theo cay:

```text
ROOT: DEL_REVO
|
|-- BRANCH: DEL_REVO_SEC_01 (DN)
|-- BRANCH: DEL_REVO_SEC_02 (TH_LIST)
|   |-- LEAF: DEL_REVO_TARGET_TABLE (revocation_decision_list)
|   |-- LEAF: DEL_REVO_TARGET_LOCATOR (locator field)
|   |-- LEAF: DEL_REVO_TARGET_ROW (result row)
|   |-- LEAF: DEL_REVO_REMOVE_BTN (remove button)
|   `-- LEAF: DEL_REVO_CONFIRM (confirm button)
`-- BRANCH: DEL_REVO_SEC_03 (VERIFY)
    |-- LEAF: DEL_REVO_RESULT_ROW (result row)
    `-- LEAF: DEL_REVO_WRITEBACK (Writeback)
```

## 1A. User-facing naming standard

| Technical field | Technical type | User-facing label |
|---|---|---|
| `DEL_REVO_TARGET_TABLE` | `target table` | `ThuHoiTable_TARGET` |
| `DEL_REVO_TARGET_LOCATOR` | `locator field` | `BoLoc_FIELD` |
| `DEL_REVO_TARGET_ROW` | `result row` | `DongMucTieu_ROW` |
| `DEL_REVO_REMOVE_BTN` | `remove button` | `Xoa_BUTTON` |
| `DEL_REVO_CONFIRM` | `confirm button` | `XacNhanXoa_BUTTON` |
| `DEL_REVO_RESULT_ROW` | `result row` | `DongKetQua_ROW` |
| `DEL_REVO_WRITEBACK` | `writeback action` | `GhiLaiKetQua_ACTION` |

## 2. Target locator contract

It nhat 1 locator phai co:

- `target_table_code`
- `target_row_code`
- `target_portal_event_id`
- `target_title_match`

Target table chuan:

```text
DEL_REVO_TARGET_TABLE = revocation_decision_list
```

## 3. Mau ma nghiep vu

```text
DEL_REVO_<CASE_CODE>_<TARGET_CODE>
```

Vi du:

```text
DEL_REVO_THUHOI_TARGET
```

## 4. Rule count va verify

- count rule:
  `WR = | VIO = | REVO -1`
- verify toi thieu:
  target row trong `revocation_decision_list` bien mat hoac duoc danh dau da go bo

## 5. Guardrail

- Chua co selector live chot cho nut xoa/xac nhan xoa.
- Khong duoc tu suy doan selector hay popup confirm.
- Muon nang cap sang `live_mapping_confirmed` phai co artifact portal that.
