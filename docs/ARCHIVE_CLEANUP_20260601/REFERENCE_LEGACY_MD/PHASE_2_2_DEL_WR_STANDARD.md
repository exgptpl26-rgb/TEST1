# Phase 2.2 DEL_WR Standard

Tai lieu nay chot khung ma hoa cho session `DEL_WR`.

Trang thai:

- `queue_standard_confirmed`
- `portal_live_mapping_pending`

## 1. ROOT -> BRANCH -> LEAF

```text
ROOT: DEL_WR
BRANCH: WR
LEAF: target row warning can xoa
```

Doc theo cay:

```text
ROOT: DEL_WR
|
|-- BRANCH: DEL_WR_SEC_01 (DN)
|-- BRANCH: DEL_WR_SEC_02 (CB_LIST)
|   |-- LEAF: DEL_WR_TARGET_TABLE (warning_list)
|   |-- LEAF: DEL_WR_TARGET_LOCATOR (locator field)
|   |-- LEAF: DEL_WR_TARGET_ROW (result row)
|   |-- LEAF: DEL_WR_REMOVE_BTN (remove button)
|   `-- LEAF: DEL_WR_CONFIRM (confirm button)
`-- BRANCH: DEL_WR_SEC_03 (VERIFY)
    |-- LEAF: DEL_WR_RESULT_ROW (result row)
    `-- LEAF: DEL_WR_WRITEBACK (Writeback)
```

## 1A. User-facing naming standard

| Technical field | Technical type | User-facing label |
|---|---|---|
| `DEL_WR_TARGET_TABLE` | `target table` | `CanhBaoTable_TARGET` |
| `DEL_WR_TARGET_LOCATOR` | `locator field` | `BoLoc_FIELD` |
| `DEL_WR_TARGET_ROW` | `result row` | `DongMucTieu_ROW` |
| `DEL_WR_REMOVE_BTN` | `remove button` | `Xoa_BUTTON` |
| `DEL_WR_CONFIRM` | `confirm button` | `XacNhanXoa_BUTTON` |
| `DEL_WR_RESULT_ROW` | `result row` | `DongKetQua_ROW` |
| `DEL_WR_WRITEBACK` | `writeback action` | `GhiLaiKetQua_ACTION` |

## 2. Target locator contract

It nhat 1 locator phai co:

- `target_table_code`
- `target_row_code`
- `target_portal_event_id`
- `target_title_match`

Target table chuan:

```text
DEL_WR_TARGET_TABLE = warning_list
```

## 3. Mau ma nghiep vu

```text
DEL_WR_<CASE_CODE>_<TARGET_CODE>
```

Vi du:

```text
DEL_WR_CBK_TARGET
DEL_WR_YCDNBC_TARGET
DEL_WR_TAMNGUNG_CDDK_TARGET
```

## 4. Rule count va verify

- count rule:
  `WR -1 | VIO = | REVO =`
- verify toi thieu:
  target row trong `warning_list` bien mat hoac duoc danh dau da go bo

## 5. Guardrail

- Chua co selector live chot cho nut xoa/xac nhan xoa.
- Khong duoc tu suy doan selector hay popup confirm.
- Muon nang cap sang `live_mapping_confirmed` phai co artifact portal that.
