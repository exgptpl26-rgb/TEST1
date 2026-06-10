# INPUT_USER

Day la be mat user toi gian.

Chi nen con 4 diem user can thay:

- `CONTROL CENTER.08.06.26.bat`
- `CLASSIC MENU.08.06.26.bat`
- `00_MASTER_WORKFLOW/`
- `MS_BOOK__dd.mm.yy/` (neu user chon flow lane workbook)
- `ID_CODEBOOK_GUIDE.md`

## Entry Point

```text
CONTROL CENTER.08.06.26.bat
```

Rule:

- User nen mo `data/INPUT_USER/CONTROL CENTER.08.06.26.bat`.
- File nay mac dinh mo GUI `Control Center`.
- Neu may chua co local runtime, file nay se tu goi `launchers/setup.bat` truoc.
- Neu user muon menu BAT co dien de phan hoi nhanh hon, mo
  `data/INPUT_USER/CLASSIC MENU.08.06.26.bat`.
- GUI cho phep:
  - dan truc tiep MSDN,
  - doc clipboard,
  - browse file,
  - chay `P1 scrape only`,
  - hoac `P1 scrape + 00_MASTER`,
  - hoac `P1 scrape + tao MS_BOOK lane`.
- GUI duoc chia thanh cac khung mau de de theo doi:
  - `Flow dieu phoi`
  - `Nguon MSDN`
  - `Dieu khien run`
  - `Quan sat he thong`
  - `Cong cu nhanh`
  - `Log live`
- Rule:
  - khi project co feature user-facing moi, GUI `Control Center` se la noi uu tien
    de bo sung thay vi mo them be mat thao tac roi rac
  - neu feature do can user quyet dinh, GUI phai co diem chon ro rang de user thao tac
- `P1.5` khong con la phase rieng cho user tren GUI.
  Cach hieu dung la:
  - `P1 = scrape current state`
  - sau do chon `chi scrape` hoac `scrape va prepare cho P2`
- Day la entrypoint `.bat` duy nhat de run project.

## Workbook Chinh

```text
00_MASTER_WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Rule van hanh:

- `P1` luon scrape current state truoc.
- Sau `P1`, user quyet dinh:
  - dung tai scrape,
  - hoac di tiep prepare cho `P2`.
- Workbook nay chi la control plane cho batch dang thao tac.
- SQLite moi la noi luu trang thai that, checkpoint, trace, queue, submit va verify.
- Workbook dung `Record ID` canonical de noi 4 sheet chinh:
  - `01_QUEUE`
  - `02_TEXT_INPUTS`
  - `03_UPLOAD_FILES`
  - `04_REVIEW_GATES`
- Format `Record ID`: `REC__<MSDN>__<BUSINESS>__<ACTION>__<SEQ>`.
- `Action Ref` la ma thao tac; `Record ID` la ma ban ghi nghiep vu de user trace
  xuyen sheet.

## MS_BOOK Lane

Flow A:

- Sau khi scrape + prepare, user co the sinh bo workbook lane theo ngay:
  - `MS_BOOK__dd.mm.yy/`
  - `MS_BOOK_1_WR__dd.mm.yy.xlsx`
  - `MS_BOOK_2_VIO_REVO__dd.mm.yy.xlsx`
  - `MS_BOOK_3_OTHER__dd.mm.yy.xlsx`
- Rule:
  - chi tao file neu lane co du lieu
  - neu thu muc trung ngay da ton tai thi xoa va tao lai, chi giu 1 bo moi nhat
  - `WR` = `ADD_WR`, `DEL_WR`
  - `VIO_REVO` = `ADD_VIO`, `DEL_VIO`, `ADD_REVO`, `DEL_REVO`
  - `OTHER` = `MIXED_REVIEW` va cac ho so khac
- Luu y:
  - neu `00_MASTER` dang mo trong Excel thi flow sinh `MS_BOOK` co the bi khoa file
  - uu tien dong workbook truoc khi bam flow `MS_BOOK`

## Cleanup Rule

- Khong de file input tam, file test, hay worker CSV trong `data/INPUT_USER`.
- Worker input trung gian duoc dua ve `runtime/worker_inputs`.
- Cac launcher phase rieng va reference legacy da duoc rut khoi be mat user.

## Config

Muon doi root input, sua:

```text
config/input/input_user_config.json
```
