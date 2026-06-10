# Phase 2.1 ADD_WR Create Standard

Tai lieu nay chot bo ma chuan cho session `ADD_WR / Create`.

Trang thai:

- `live_form_confirmed`
- `upload_runtime_confirmed`
- `controlled_verify_confirmed`

## 1. ROOT -> BRANCH -> LEAF

```text
ROOT: ADD_WR
BRANCH: WR
LEAF: WR_CASE_13 / WR_CASE_14 / WR_CASE_24
```

Doc theo cay:

```text
ROOT: ADD_WR
|
|-- BRANCH: WR_SEC_01 (DN)
|-- BRANCH: WR_SEC_02 (CB)
|   |-- LEAF: WR_CASE (Case)
|   |-- LEAF: WR_START_DATE (Start)
|   |-- LEAF: WR_END_DATE (End)
|   |-- LEAF: WR_ALERT_DATE (Alert)
|   |-- LEAF: WR_TXT_01 (LyDo_CELL_01)
|   |-- LEAF: WR_TXT_02 (CanCu_CELL_02)
|   |-- LEAF: WR_TXT_03 (NoiDung_CELL_03)
|   `-- LEAF: WR_TXT_04 (NoiNhan_CELL_04)
`-- BRANCH: WR_SEC_03 (TLDK)
    |-- LEAF: WR_UP_01 (Toa an)
    |-- LEAF: WR_UP_02 (Thi hanh an)
    |-- LEAF: WR_UP_03 (Thue)
    |-- LEAF: WR_UP_04 (Cong an)
    |-- LEAF: WR_UP_05 (Thanh tra)
    |-- LEAF: WR_UP_06 (DKKD)
    |-- LEAF: WR_UP_07 (Khac)
    `-- LEAF: WR_SAVE (Save)
```

## 2. Branch option chot

```text
WR_CASE_13 (YCDNBC)
WR_CASE_14 (CBK)
WR_CASE_24 (TAMNGUNG_CDDK)
```

Ghi chu:

- `YCDNBC` = Yeu cau doanh nghiep bao cao
- `CBK` = Canh bao khac
- `TAMNGUNG_CDDK` = Tam ngung/cham dut kinh doanh nganh nghe co dieu kien

## 3. Option variant gate

Rule:

- `WR_CASE` la `OPTION_VARIANT_FIELD_GATE` = `variant gate field`.
- Chi field thuoc option dang chon moi duoc fill.
- Alias trong ngoac chi de user nho, khong doi cap cay.

Leaf set theo option:

- `WR_CASE_13 (YCDNBC)`:
  `WR_START_DATE`, `WR_END_DATE`, `WR_ALERT_DATE`, `WR_TXT_01`, `WR_TXT_02`, `WR_TXT_03`, `WR_TXT_04`
- `WR_CASE_14 (CBK)`:
  `WR_TXT_01`, `WR_TXT_02`, `WR_TXT_04`
- `WR_CASE_24 (TAMNGUNG_CDDK)`:
  `WR_TXT_01`, `WR_TXT_02`, `WR_TXT_04`

## 4. Selector xac nhan that

```text
WR_CASE = #REV_REASON_TYPE_ID
WR_START_DATE = #START_DATE
WR_END_DATE = #END_DATE
WR_ALERT_DATE = #ALERT_DATE
WR_TXT_01 = #REASON_REMOVAL
WR_TXT_02 = #SOURCE_VIOLATION
WR_TXT_03 = #DECISION_VIOLATION
WR_TXT_04 = #RECEIVED_VIOLATION
WR_SAVE = #btnSaveRemove
```

## 4A. User-facing naming standard

| Technical field | Technical type | User-facing label |
|---|---|---|
| `WR_CASE` | `variant gate field` | `TruongHopCanhBao_FIELD` |
| `WR_START_DATE` | `date field` | `NgayBatDau_DATE` |
| `WR_END_DATE` | `date field` | `NgayKetThuc_DATE` |
| `WR_ALERT_DATE` | `date field` | `NgayCanhBao_DATE` |
| `WR_TXT_01` | `text cell` | `LyDo_CELL_01` |
| `WR_TXT_02` | `text cell` | `CanCu_CELL_02` |
| `WR_TXT_03` | `text cell` | `NoiDung_CELL_03` |
| `WR_TXT_04` | `text cell` | `NoiNhan_CELL_04` |
| `WR_SAVE` | `action button` | `LuuThongTin_BUTTON` |

## 5. Upload row map xac nhan that

```text
WR_UP_01 (Toa an) = ATTACH_1792
WR_UP_02 (Thi hanh an) = ATTACH_1793
WR_UP_03 (Thue) = ATTACH_1794
WR_UP_04 (Cong an) = ATTACH_1795
WR_UP_05 (Thanh tra) = ATTACH_1796
WR_UP_06 (DKKD) = ATTACH_1797
WR_UP_07 (Khac) = ATTACH_1964
```

## 6. Review gate bat buoc

- Truoc khi `WR_SAVE`, user phai review lai toan bo text input.
- Row queue co text input phai co:
  `text_input_review_confirmed = checked`
- Neu sai option gate hoac field khong thuoc option dang chon:
  `sanitize` loai field sai
  hoac `strict` chan queue.

## 6A. Save branch gate

Rule chung cho `WR_SAVE`:

- `WR_SAVE` la `SAVE_BRANCH_GATE`
- sau khi save thanh cong, phai xem day la `BRANCH: POST_SAVE`
- neu man hinh sau save hien:
  `In thong tin`, `Sua thong tin`, `Tai file`, `Trinh that`, hay nut tuong duong
  thi moi nut la 1 `LEAF` rieng can trace

Trace toi thieu:

- `add_wr_save_succeeded`
- `add_wr_postsave_branch_opened`
- `<action>_clicked`
- neu co file tai ve:
  `<action>_download_started`
  `<action>_download_saved`

Rule naming artifact:

- mau chung:
  `ADD_WR_<CASE_CODE>__<ARTIFACT_CODE>__DD.MM.YY__<MSDN>.<ext>`
- neu chua live-map that branch sau save thi khong tu suy doan selector

## 7. Artifact tham chieu

- `PHASE_2_1_ADD_WR_FORM_MAPPING.md`
- `PHASE_2_1_ADD_WR_LANE_PLAYBOOK.md`
- `config/portal/submit_add_selectors.json`
- `runtime/portal_add_wr_mapper/20260520T132220Z_add_wr_0317120666`
- `runtime/portal_add_wr_mapper/20260520T163231Z_add_wr_0317120666/add_wr_upload_popup_map_summary.json`
