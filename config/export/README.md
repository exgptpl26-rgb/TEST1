# Export Config Guide

Thu muc nay la lane config rieng cho phase export file.

File user sua truc tiep:

- [export_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/export/export_user_config.json)

File template:

- [export_user_config.template.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/export/export_user_config.template.json)

## 1. Muc dich

File nay cho phep user tu sua cac rule export ma khong can sua code:

- duong dan mac dinh de xuat file
- naming convention cua workbook
- thu tu sap xep group nghiep vu
- mot so hanh vi Excel nhu autofit, freeze, highlight

## 1A. Comment guide line

Day la cach doc lane `config/export/` theo mo hinh `ROOT -> BRANCH -> LEAF`:

```text
ROOT: config/export/

BRANCH: export_user_config.json
- file cau hinh user sua truc tiep

BRANCH: export_user_config.template.json
- file mau de copy sang may moi

BRANCH: README.md
- file giai thich/comment guide line cho tung key

LEAF: paths / naming / sorting / excel
- tung nhom key ma user co the sua
```

Quy tac hieu nhanh:

- `ROOT` = folder config export
- `BRANCH` = moi file trong folder config export
- `LEAF` = moi nhom key cau hinh ben trong file JSON

Quy tac thao tac:

- muon doi hanh vi export ma khong sua code: sua `export_user_config.json`
- muon hieu y nghia cua key truoc khi sua: doc file `README.md` nay
- muon chuyen sang may khac: copy tu `export_user_config.template.json`

## 1B. Input -> Process -> Output

| Muc | Input lay tu dau | Process o dau | Output do sang dau |
|---|---|---|---|
| `paths.default_output_dir` | user config JSON | helper chon thu muc + export suite | thu muc xuat mac dinh |
| `naming.*` | user config JSON | workbook builder / export suite | ten file xuat |
| `sorting.enterprise_overview_order` | user config JSON | exporter sort logic | thu tu doanh nghiep tren sheet tong quan |
| `excel.*` | user config JSON | workbook builder + Excel post-process | autofit / freeze / highlight / font |

## 2. Cac nhom chinh

### `paths`

- `default_output_dir`
  - thu muc xuat mac dinh neu user khong truyen `--output-dir`
  - co the de dang tuong doi nhu `export_files`
  - hoac dang tuyet doi nhu `D:/enterprise_exports`
  - input: user sua trong JSON
  - output: file `.bat` va export suite dung lam default/fallback

### `naming`

- `append_workbook_name`
  - ten file workbook khi xuat che do `append`
- `new_workbook_name_with_run_ref`
  - ten file workbook khi xuat `new` va co `run_ref`
- `new_workbook_name_without_run_ref`
  - ten file workbook khi xuat `new` nhung khong co `run_ref`

Placeholder dang ho tro:

- `{date_prefix}`
- `{run_ref}`

Comment guide line:

- `append_workbook_name`
  - input: user config
  - output: ten file che do `append`
- `new_workbook_name_with_run_ref`
  - input: user config + `run_ref`
  - output: ten file cho 1 run cu the
- `new_workbook_name_without_run_ref`
  - input: user config
  - output: ten file che do `new` khi chua co `run_ref`

### `sorting`

- `enterprise_overview_order`
  - thu tu group cua sheet tong quan
  - cac key dang ho tro hien tai:
    - `lock_status`
    - `post_inspection_status`
    - `enterprise_status`
    - `need_review_attention`
    - `name_or_msdn`
- `detail_sheets_follow_overview_order`
  - `true` = sheet chi tiet bam theo cung thu tu doanh nghiep cua sheet tong quan
  - `false` = sheet chi tiet tu di thu tu rieng

Comment guide line:

- `enterprise_overview_order`
  - input: user config
  - process: sort doanh nghiep theo nghiep vu review
  - output: thu tu row tren sheet tong quan
- `detail_sheets_follow_overview_order`
  - input: user config
  - process: dong bo enterprise order giua tong quan va sheet chi tiet
  - output: detail sheets de doi chieu nhanh

### `excel`

- `highlight_attention_rows`
  - `true` = to do ca dong neu row tong quan co issue
- `auto_fit_columns`
  - `true` = fit cot theo noi dung
- `auto_fit_rows`
  - `true` = fit dong theo wrap/noi dung
- `preserve_wrap_text`
  - `true` = giu wrap text
- `freeze_overview_until_short_name`
  - `true` = freeze den cot `Ten doanh nghiep viet tat`
- `uniform_font_family`
  - font mac dinh dung chung cho toan bo workbook user-facing
- `uniform_font_size`
  - co chu mac dinh dung chung cho toan bo workbook user-facing

Comment guide line:

- `highlight_attention_rows`
  - output: to mau row co `Warning/Violation/Revocation`
- `auto_fit_columns`
  - output: fit width theo noi dung
- `auto_fit_rows`
  - output: fit height theo wrap text + content
- `preserve_wrap_text`
  - output: giu xuong dong, khong mat text
- `freeze_overview_until_short_name`
  - output: dong bang cot quan trong de review
- `uniform_font_family`
  - output: tat ca sheet, header, body, menu, hyperlink deu dung chung 1 font family
- `uniform_font_size`
  - output: tat ca sheet, header, body, menu, hyperlink deu dung chung 1 co chu

## 3. Rule sua config

- sua file JSON bang UTF-8
- khong xoa dau phay/dau ngoac sai cau truc
- neu sua xong, chay lai export de thay doi co hieu luc
- neu file config loi, system se fallback ve default an toan trong code
- neu user chi muon doi behavior export, khong nen sua truc tiep vao `.py`, `.mjs`, hay `.bat`

## 4. Goi y thao tac

- doi thu muc xuat mac dinh: sua `paths.default_output_dir`
- doi ten file workbook: sua `naming.*`
- doi thu tu group nghiep vu: sua `sorting.enterprise_overview_order`
- tat highlight row do: sua `excel.highlight_attention_rows = false`
