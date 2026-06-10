# Phase 2.2 DEL_VIO Standard

Tai lieu nay chot khung ma hoa cho session `DEL_VIO`.

Trang thai:

- `queue_standard_confirmed`
- `portal_live_mapping_pending`

## 1. ROOT -> BRANCH -> LEAF

```text
ROOT: DEL_VIO
BRANCH: VIO
LEAF: target row violation can xoa
```

Doc theo cay:

```text
ROOT: DEL_VIO
|
|-- BRANCH: DEL_VIO_SEC_01 (DN)
|-- BRANCH: DEL_VIO_SEC_02 (VP_LIST)
|   |-- LEAF: DEL_VIO_TARGET_TABLE (violation_notice_list)
|   |-- LEAF: DEL_VIO_TARGET_LOCATOR (locator field)
|   |-- LEAF: DEL_VIO_TARGET_ROW (result row)
|   |-- LEAF: DEL_VIO_REMOVE_BTN (remove button)
|   `-- LEAF: DEL_VIO_CONFIRM (confirm button)
`-- BRANCH: DEL_VIO_SEC_03 (VERIFY)
    |-- LEAF: DEL_VIO_RESULT_ROW (result row)
    `-- LEAF: DEL_VIO_WRITEBACK (Writeback)
```

## 1A. User-facing naming standard

| Technical field | Technical type | User-facing label |
|---|---|---|
| `DEL_VIO_TARGET_TABLE` | `target table` | `ViPhamTable_TARGET` |
| `DEL_VIO_TARGET_LOCATOR` | `locator field` | `BoLoc_FIELD` |
| `DEL_VIO_TARGET_ROW` | `result row` | `DongMucTieu_ROW` |
| `DEL_VIO_REMOVE_BTN` | `remove button` | `Xoa_BUTTON` |
| `DEL_VIO_CONFIRM` | `confirm button` | `XacNhanXoa_BUTTON` |
| `DEL_VIO_RESULT_ROW` | `result row` | `DongKetQua_ROW` |
| `DEL_VIO_WRITEBACK` | `writeback action` | `GhiLaiKetQua_ACTION` |

## 2. Target locator contract

It nhat 1 locator phai co:

- `target_table_code`
- `target_row_code`
- `target_portal_event_id`
- `target_title_match`

Target table chuan:

```text
DEL_VIO_TARGET_TABLE = violation_notice_list
```

## 3. Mau ma nghiep vu

```text
DEL_VIO_<CASE_CODE>_<TARGET_CODE>
```

Vi du:

```text
DEL_VIO_VPTH_TARGET
DEL_VIO_CBK_TARGET
```

## 4. Rule count va verify

- count rule:
  `WR = | VIO -1 | REVO =`
- verify toi thieu:
  target row trong `violation_notice_list` bien mat hoac duoc danh dau da go bo

## 5. Guardrail

- Chua co selector live chot cho nut xoa/xac nhan xoa.
- Khong duoc tu suy doan selector hay popup confirm.
- Muon nang cap sang `live_mapping_confirmed` phai co artifact portal that.
