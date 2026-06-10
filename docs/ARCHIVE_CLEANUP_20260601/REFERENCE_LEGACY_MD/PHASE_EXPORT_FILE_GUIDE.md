# Phase Export File Guide

## 1. Phase name

`User-facing Phase Export File - Xuat workbook de review`

## 2. Muc dich

Phase nay dung de:

- doc du lieu da scrape va da ghi vao SQLite
- lam sach du lieu truoc khi xuat
- gom du lieu thanh workbook Excel de user filter/sort/review
- tao 1 diem nhin tong quan o sheet ho so doanh nghiep

Phase nay khong scrape portal.

Phase nay khong submit online.

Phase nay chi doc SQLite -> xu ly export -> xuat workbook.

## 3. Dau vao -> xu ly -> dau ra

```text
ROOT: SQLite export phase
BRANCH: Input
- SQLite current data
- run_ref (neu can)
- export_mode = new | append

BRANCH: Process
- doc action rows
- lam sach enterprise facts
- lam sach warning / violation / revocation rows
- tinh COT THEO DOI (NEED REVIEW) theo current state
- dung workbook builder de tao .xlsx
- gan filter + freeze panes

BRANCH: Output
- user-facing export trong thu muc user chon
- mac dinh/fallback = `export_files/`
- thu muc xuat gan nhat duoc nho lai cho lan chay `.bat` sau
```

## 4. Rule khoa cua phase nay

- `enterprise-only` la workbook mac dinh user-facing.
- `COT THEO DOI (NEED REVIEW)` luon tinh theo `current state`.
- `NEED REVIEW` khong duoc dem theo append history cu.
- neu row tong quan co `Warning`, `Violation`, hoac `Revocation` trong latest `current state` thi phai co visual `to do ca dong` de review nhanh
- row export user-facing khong chi di theo `MSDN`; phai co `business sort` de gom nhom ho so tuong tu
- header va system message user-facing phai uu tien dang `Tieng Viet (English)`.
- `sheet tab` review chinh phai giu dang song ngu gon: `Canh bao (Warning)`, `Vi pham (Violation)`, `Thu hoi (Revocation)`.
- dong thong bao `chua co ...` / `khong co ...` chi la `no data message`, khong duoc dem thanh canh bao/vi pham/thu hoi.
- neu sheet chi tiet co row header lap lai, row do phai bi bo truoc khi xuat.
- neu warning/violation bi dinh nested `status history`, nested row do khong duoc chui vao sheet canh bao/vi pham.
- format grouped theo `Ma so doanh nghiep` phai duoc giu.
- filter phai giu nguyen style cua user.
- phase export suite phai cho phep user chon format bang ten hoac extension, vi du `xlsx` hoac `.xlsx`.
- phase export suite phai cho phep user chon thu muc xuat khi chay `run_export_files.bat`: `Enter = thu muc gan nhat`, `browse Tkinter`, hoac `paste path`
- khong duoc mac dinh xuat hang loat. Chi xuat cac format user chon; `all` chi duoc dung khi user noi ro.
- `run_export_files.bat` phai co danh sach dinh dang dang ho tro de user chon duoc ma khong can biet truoc ten file hay syntax command.
- `run_export_files.bat` phai nho `thu muc xuat gan nhat` de lan sau user bam Enter la chay ngay
- sheet tong quan `01_Ho_so_doanh_nghiep` phai dung `2 dong header`:
  - dong 1 = nhom header
  - dong 2 = header de filter/sort
- trong sheet tong quan, `Trạng thái doanh nghiệp (Enterprise status)` va `Trạng thái hậu kiểm (Post-inspection status)` phai nam ngay sau `Mã số doanh nghiệp (Enterprise registration code)`, truoc `Loại hình doanh nghiệp (Enterprise type)`
- trong sheet tong quan, cum cot cu `U/V/W` duoc doi vi tri thanh:
  - `Trạng thái khóa (Lock status)`
  - `Lịch sử trạng thái (Status history)`
  - `Lần cập nhật gần nhất (Last updated at)`
  va phai nam ngay sau `Trạng thái hậu kiểm (Post-inspection status)`
- cot `Lich su trang thai (Status history)` tren sheet tong quan phai co hyperlink noi bo sang sheet `06_Lich_su_trang_thai`
  - neu cell rong thi tu them `Mo (Open)` de user bam
  - neu cell da co noi dung thi giu nguyen noi dung do, chi them hyperlink
- trong cot `COT THEO DOI (NEED REVIEW)`, khong lap lai cum `Can xem lai (Need review)` trong moi cell; chi giu `OK` khi can, con lai uu tien summary count
- 3 cot chi tiet review phai nam duoi nhom `Theo doi chi tiet (Detailed review)` va dung header ngan: `Warning`, `Violation`, `Revocation`
- sheet tong quan phai freeze tu cot `A` den `Ten doanh nghiep viet tat (Short name)`, tuong ung `H3` sau khi co 2 dong header
- moi sheet phai co `1 dong MENU dieu huong co dinh` o tren cung de user nhay nhanh giua `01 Ho so / 02 CB / 03 VP / 04 TH / 05 CH / 06 LS`
- font workbook user-facing phai dung `1 font family thong nhat` + `1 co chu thong nhat` tren tat ca cac sheet, bao gom header, body, menu, va hyperlink
- baseline hien tai:
  - `excel.uniform_font_family = Calibri`
  - `excel.uniform_font_size = 9`
- hyperlink o cot chi tiet review phai giu nguyen font size body hien tai, khong duoc bi reset ve font mac dinh
- workbook tay cua user chi la `reference` de tinh chinh logic; khong khoa cung column width/row height theo file tay
- column width phai `content-aware auto fit`
- row height phai `auto fit` theo width + wrap text + noi dung thuc te, uu tien khong mat thong tin va khong bung qua muc can thiet
- config export nguoi dung sua truc tiep tai `config/export/export_user_config.json`
- business sort hien tai:
  - `Trạng thái khóa (Lock status)`
  - `Trạng thái hậu kiểm (Post-inspection status)`
  - `Trạng thái doanh nghiệp (Enterprise status)`
  - `Tên doanh nghiệp / MSDN`
- cac sheet chi tiet (`Warning / Violation / Revocation / Status history`) phai bam theo cung thu tu doanh nghiep cua sheet tong quan
- neu user chi chon `csv` / `docx` / `png`, khong giu lai `.xlsx` du trong thu muc export

### Excel skills / workbook capabilities

| Excel skill | Dien giai nghiep vu | Input lay tu dau | Output do sang dau | File chinh de sua |
|---|---|---|---|---|
| `grouped_enterprise_layout` | Giup cac row cung `Ma so doanh nghiep (Enterprise registration code)` nam lien nhau, de filter/sort ma van de theo doi | payload da lam sach tu SQLite | sheet `01_Ho_so_doanh_nghiep` va cac sheet chi tiet | [export_enterprise_only_workbook.mjs](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_workbook.mjs) |
| `two_row_overview_header` | Tao 2 dong header: dong 1 la nhom cot, dong 2 la header that su de filter/sort | cau hinh header cua workbook builder | sheet tong quan Excel | [export_enterprise_only_workbook.mjs](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_workbook.mjs), [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) |
| `need_review_summary` | Tong hop nhanh `Canh bao (Warning)`, `Vi pham (Violation)`, `Thu hoi (Revocation)` theo `current state` | `company_portal_table_cells` + latest current-state actions | cot `COT THEO DOI (NEED REVIEW)` | [export_enterprise_only_data.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_data.py) |
| `detailed_review_links` | Tao link tu sheet tong quan sang sheet `Warning/Violation/Revocation` de user click doi chieu nhanh | row map cua workbook sau khi da group | hyperlink trong 3 cot chi tiet review | [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) |
| `status_history_open_link` | Tao link noi bo tu cot `Lich su trang thai (Status history)` sang sheet `06_Lich_su_trang_thai`; neu cell rong thi them `Mo (Open)` de user bam | `Ma so doanh nghiep (Enterprise registration code)` + row map cua sheet lich su | hyperlink trong cot `Lich su trang thai (Status history)` | [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) |
| `detail_return_links` | Tao link nguoc tu cac sheet chi tiet ve dung dong doanh nghiep trong sheet `01_Ho_so_doanh_nghiep` khi user bam vao `Ma so doanh nghiep` hoac `Ten doanh nghiep` | row map cua sheet tong quan + `Ma so doanh nghiep` tren tung sheet chi tiet | hyperlink quay ve sheet tong quan | [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) |
| `filter_preserve_format` | Gan filter ma khong lam vo fill, border, grouping, freeze panes | workbook `.xlsx` da render xong | workbook da gan filter/freeze | [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) |
| `freeze_key_columns` | Giu STT -> `Ten doanh nghiep viet tat (Short name)` luon nhin thay khi cuon ngang | workbook overview sau khi co 2 dong header | `freeze pane = H3` | [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) |
| `content_aware_width` | Tu dong can do rong cot theo noi dung de tiet kiem dien tich | text da duoc lam sach | width tung cot trong `.xlsx` | [export_enterprise_only_workbook.mjs](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_workbook.mjs) |
| `bilingual_headers` | Hien thi header theo dang `Tieng Viet (English)` de user va model khac deu de hieu | label da curate trong code export | header, sheet title, summary text | [export_enterprise_only_data.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_data.py), [export_enterprise_only_workbook.mjs](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_workbook.mjs) |
| `selective_export_suite` | User chon 1 hoac nhieu format can xuat, khong xuat hang loat mac dinh | `--formats` hoac `run_export_files.bat` | `xlsx/csv/docx/png` trong `export_files/` | [export_office_bundle.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_office_bundle.py), [export_files/run_export_files.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_files/run_export_files.bat) |
| `append_or_new_mode` | Cho user quyet dinh `append` hay `new`, trong do `append` la mac dinh | menu `.bat` hoac CLI args | file xuat moi hoac file tich luy | [export_office_bundle.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_office_bundle.py), [export_files/run_export_files.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_files/run_export_files.bat) |
| `output_dir_selector` | User chon thu muc xuat bang `Enter`, browse Tkinter, hoac paste path; he thong nho thu muc gan nhat | `.bat` prompt + remembered path file | `--output-dir` cuoi cung dua vao export suite | [export_output_dir_helper.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_output_dir_helper.py), [export_files/run_export_files.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_files/run_export_files.bat) |
| `export_user_config` | User doi thu muc xuat mac dinh, naming, sort, va mot so rule Excel ma khong sua code | `config/export/export_user_config.json` | duoc doc boi Python + Node export lane | [config/export/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/export/README.md), [config/export/export_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/export/export_user_config.json) |

### Safe edit guide / vung chinh sua an toan

| Neu muon doi | Nen sua o dau | Khong nen sua o dau |
|---|---|---|
| text trong cot `NEED REVIEW` | [export_enterprise_only_data.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_data.py) | khong sua truc tiep trong file `.xlsx` da xuat |
| ten header, ten nhom cot, bilingual label | [export_enterprise_only_workbook.mjs](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_workbook.mjs) | khong sua trong SQLite schema neu chi doi cach hien thi |
| filter, freeze pane, hyperlink sang sheet chi tiet | [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) | khong chen thu cong bang Excel neu muon giu tu dong hoa |
| them/bot format xuat `csv/docx/png` | [export_office_bundle.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_office_bundle.py) | khong chen logic dinh dang vao workbook builder neu do khong phai `.xlsx` |
| menu file `.bat`, default `append`, huong dan user chon format | [export_files/run_export_files.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_files/run_export_files.bat) | khong hard-code vao README roi bo qua script |
| logic chon thu muc xuat, nho thu muc gan nhat, browse Tkinter | [export_output_dir_helper.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_output_dir_helper.py), [export_files/run_export_files.bat](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_files/run_export_files.bat) | khong hard-code 1 output dir duy nhat neu user dang can doi folder xuat |
| doi default output dir / naming / sort / freeze / autofit / highlight | [config/export/export_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/export/export_user_config.json) | khong sua tung file code neu chi doi behavior nguoi dung |

## 5. File nao lam gi

| File | Vai tro |
|---|---|
| [export_enterprise_only_data.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_data.py) | Doc SQLite, lam sach row/field, tinh data export trung gian |
| [export_enterprise_only_workbook.mjs](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_workbook.mjs) | Dung workbook `.xlsx`, style, group row, verify, save file |
| [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py) | Gan filter + freeze panes ma khong lam vo format user-facing |
| [export_office_bundle.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_office_bundle.py) | Export suite da dang: `xlsx/csv/docx/png`, phuc vu Excel, Power BI, bao cao, image review |
| [export_output_dir_helper.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_output_dir_helper.py) | Giai quyet thu muc xuat cho `.bat`: preview path gan nhat, browse Tkinter, paste path, remember last path |
| [export_files/README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_files/README.md) | Huong dan thu muc file xuat |

## 6. Ham chinh trong tung file

### 6.1 `export_enterprise_only_data.py`

| Ham | Chuc nang |
|---|---|
| `get_latest_run_ref()` | Lay `run_ref` lookup moi nhat trong SQLite |
| `fetch_action_rows()` | Join `portal_actions` + `companies` + `company_portal_profiles` |
| `load_run_actions()` | Lay action cua 1 `run_ref` cu the |
| `load_latest_actions_all_companies()` | Lay latest lookup action cua tat ca doanh nghiep |
| `load_latest_actions_for_company_ids()` | Lay latest lookup action theo danh sach doanh nghiep de tinh current state |
| `sanitize_enterprise_fact()` | Lam sach field doanh nghiep, bo label rac, chuan hoa truong nguoi dai dien |
| `build_clean_table_row()` | Lam sach row export cua warning/violation/revocation/status history |
| `count_sheet_issues()` | Dem so dong can review theo tung doanh nghiep |
| `build_need_review_summary()` | Tao text tong quat cho cot `COT THEO DOI (NEED REVIEW)` |
| `build_enterprise_sheet()` | Dung sheet `01_Ho_so_doanh_nghiep` |
| `build_table_sheet()` | Dung cac sheet chi tiet tu `company_portal_table_cells` |
| `build_export_payload()` | Gom toan bo sheet thanh payload trung gian de workbook builder dung |

### 6.2 `export_enterprise_only_workbook.mjs`

| Ham | Chuc nang |
|---|---|
| `parseArgs()` | Nhan tham so chay export |
| `makeOutputName()` | Dat ten file theo naming convention |
| `loadEnterpriseData()` | Goi Python de lay payload data export |
| `buildWorksheet()` | Dung 1 worksheet tu payload |
| `applyEnterpriseGrouping()` | To mau group theo `Ma so doanh nghiep` |
| `applyNeedReviewFormatting()` | Lam noi bat cot `NEED REVIEW` |
| `buildHeaderLayout()` | Dung layout header 1 tang hoac 2 tang cho tung sheet |
| `verifyWorkbook()` | Preview/render workbook truoc khi save |
| `main()` | Chay toan bo phase export |

### 6.3 `apply_excel_filters.py`

| Ham | Chuc nang |
|---|---|
| `worksheet_filter_ref()` | Tao vung filter cho moi sheet |
| `worksheet_freeze_ref()` | Tao vung freeze panes |
| `merge_enterprise_group_headers()` | Merge nhom header o dong 1 cua sheet tong quan |
| `apply_enterprise_navigation_links()` | Gan hyperlink noi bo cho cac cot review va cot `Lich su trang thai (Status history)` tren sheet tong quan |
| `apply_detail_sheet_return_links()` | Gan hyperlink nguoc o cac cot `Ma so doanh nghiep` / `Ten doanh nghiep` tren sheet chi tiet de quay ve sheet tong quan |
| `main()` | Mo workbook, gan filter/freeze, save lai |

### 6.4 `export_office_bundle.py`

| Ham | Chuc nang |
|---|---|
| `parse_formats()` | Nhan format user muon theo ten hoac extension, vi du `xlsx,.csv,.docx` |
| `run_canonical_xlsx_export()` | Tao workbook `.xlsx` goc cho ca export suite |
| `reset_output_dir()` | Don thu muc output cu truoc khi ghi de tranh file du/stale file |
| `export_csv_bundle()` | Xuat `.csv` theo tung sheet cho Power BI va data tools |
| `export_docx_bundle()` | Xuat `.docx` de review/bao cao van ban |
| `export_png_bundle()` | Xuat `.png` theo tung sheet de xem nhanh/chia se |
| `main()` | Dieu phoi export suite theo danh sach format user chon |

## 7. User nen sua gi o dau

- muon doi logic data export: sua [export_enterprise_only_data.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_data.py)
- muon doi format workbook, do rong cot, mau, group style: sua [export_enterprise_only_workbook.mjs](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/export_enterprise_only_workbook.mjs)
- muon doi filter/freeze panes: sua [apply_excel_filters.py](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/apply_excel_filters.py)

## 8. Cach van hanh phase nay

```cmd
node .\export_enterprise_only_workbook.mjs --python-path .\venv\Scripts\python.exe --output-dir export_files --export-mode append
```

Neu can 1 file cho 1 run:

```cmd
node .\export_enterprise_only_workbook.mjs --python-path .\venv\Scripts\python.exe --output-dir export_files --export-mode new --run-ref <run_ref>
```

Neu can export da dinh dang theo nhu cau user:

```cmd
venv\Scripts\python.exe export_office_bundle.py --output-dir export_files --export-mode append --formats .xlsx,.csv,.docx,.png
```

Neu user chi muon 1 loai file:

```cmd
venv\Scripts\python.exe export_office_bundle.py --output-dir export_files --export-mode append --formats .csv
```

Neu user muon chay bang file `.bat`:

```text
1. Mo run_export_files.bat
2. Chon che do `append` hoac `new` (`append` = mac dinh neu bam Enter)
3. Xem danh sach dinh dang dang ho tro
4. Chon thu muc xuat: `Enter = thu muc gan nhat`, `Browse folder (Tkinter)`, hoac `paste path`
5. Chon bang so hoac nhap extension
6. He thong tu dat ten file xuat trong thu muc da chon
```

## 9. Current state vs append trong export

- `append` trong export = rebuild workbook tich luy tu latest state cua tat ca doanh nghiep trong SQLite
- `new` trong export = xuat 1 workbook cho pham vi 1 run
- `COT THEO DOI (NEED REVIEW)` van phai bam theo `current state` cua doanh nghiep, khong bam theo append history
- visual highlight row cho `CB / VP / Thu hoi` cung phai bam theo `current state`, khong bam theo append history

## 10. Sheet nao de xem truoc

- `01_Ho_so_doanh_nghiep`
  - xem tong quan
  - xem `COT THEO DOI (NEED REVIEW)`
- `02_Canh_bao_(Warning)`
  - xem chi tiet canh bao
- `03_Vi_pham_(Violation)`
  - xem chi tiet vi pham
- `04_Thu_hoi_(Revocation)`
  - xem chi tiet thu hoi neu co

## 11. Handoff note

Neu model khac tiep quan phase nay:

- doc file nay truoc
- sau do doc [README.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/README.md)
- neu user bao `export sai`, uu tien check `build_clean_table_row()` va `build_need_review_summary()`
- neu user bao `format sai`, uu tien check `buildWorksheet()` va `applyNeedReviewFormatting()`
