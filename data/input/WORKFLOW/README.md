# WORKFLOW Excel Workbooks

Thu muc nay hien la legacy/reference.

Noi user thao tac chinh moi la:

```text
data/INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Config input user:

```text
config/input/input_user_config.json
```

Thu muc nay chi giu file cu de doi chieu, khong nen sua truc tiep neu khong co ly do.
Workbook trung ten voi file chinh da duoc doi ten thanh `__LEGACY_DO_NOT_USE` de tranh nham.

## File Chinh Nen Dung

```text
../../INPUT_USER/00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Vai tro:

- `P1_SCRAPE`: scrape current state doanh nghiep.
- `P1_5_PREP`: user/AI/source dien text, file upload, review gate.
- `P2_SUBMIT`: bot doc workbook va thao tac portal.
- `P3_EXPORT`: export khi can.

Sheet chinh:

- `01_QUEUE`: dieu phoi toan bo phase/action.
- `02_TEXT_INPUTS`: noi user/AI/source dien text input.
- `03_UPLOAD_FILES`: khai bao file upload.
- `04_REVIEW_GATES`: tick/pass checklist.
- `07_TRACELOG_VIEW`: xem nhanh checkpoint/log.
- `08_DA_XU_LY`: ho so da submit that va verify.

## File Tham Chieu / Legacy

```text
10_REFERENCE_PHASE_DISPATCHER__P1_P2_P3__LEGACY.xlsx
```

File dispatcher cu, giu de tham chieu cau truc P1/P2/P3.

```text
20_REFERENCE_P2_SUBMIT_QUEUE__ADD_DEL_WR_VIO_REVO__LEGACY.xlsx
```

File P2 queue cu, giu de tham chieu cac sheet ADD/DEL WR/VIO/REVO.

## Rule

- User nen thao tac tren file `00_MASTER...`.
- Khong sua file `10_REFERENCE...` / `20_REFERENCE...` neu khong co ly do.
- Excel chi la control workbook; SQLite van la system of record cho data/log/checkpoint.
- Neu row P2 chua `Ready for P2=yes/pass/checked`, dispatcher se dua vao deferred, khong coi la loi.
