# Phase Dispatcher Playbook

Tai lieu nay mo ta workbook dispatcher moi cho user/operator/model khac.

## 1. Scope

Muc tieu:

- 1 workbook chung
- 1 sheet input chinh
- route duoc `P1 -> P2 -> P3`
- giu nguyen runner cu dang on dinh
- co trace log + checkpoint + fallback + backup

## 2. Phase Meaning

| Phase code | Meaning | Root -> Branch -> Leaf |
|---|---|---|
| `P1` | scrape latest portal information | `ROOT workbook -> BRANCH P1 -> LEAF 1 ma_so_dn` |
| `P2` | queue submit/review action | `ROOT workbook -> BRANCH P2 -> LEAF 1 action row` |
| `P3` | export office/report file | `ROOT workbook -> BRANCH P3 -> LEAF 1 export request row` |

## 3. Input Workbook

File mac dinh:

```text
data/input/WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx
```

Sheet runner doc mac dinh:

```text
01_QUEUE
```

Rule:

- `1 row = 1 leaf`
- `hs_phase_code` la khoa route uu tien
- phase blank co the duoc infer, nhung explicit phase van an toan hon
- dispatcher luon chay theo thu tu:
  - `P1`
  - `P2`
  - `P3`

## 4. P1 Rule

Toi thieu:

```text
ma_so_dn + hs_phase_code = P1
```

Y nghia:

- scrape current state moi nhat tu portal
- ghi runtime raw
- ghi SQLite theo mode cua sub-runner

Sub-runner:

```text
portal_bulk_lookup_worker.py
```

## 5. P2 Rule

Toi thieu:

```text
ma_so_dn + hs_phase_code = P2 + hs_lane_code + hs_business_code
```

Hoac:

```text
ma_so_dn + hs_phase_code = P2 + hs_action_code
```

Y nghia:

- queue draft/review action vao SQLite
- chua live submit portal
- giu nguyen rule review/approval/count gate
- voi `ADD_WR` co the dien text theo 2 cach:
  - technical fields: `warning_reason_removal`, `warning_source_violation`
  - user-friendly alias: `ly_do_canh_bao`, `can_cu_canh_bao`
- moi row `ADD_WR` co text trace rieng theo action:
  - metadata fields: `nguon_nhap_text`, `tham_chieu_nguon_text`, `cach_nhap_text`, `nguoi_nhap_text`, `ma_trace_nhap_text`
  - trace ghi vao `portal_action_logs` + `workflow_checkpoints` voi scope `per_wr_action_row`
- rule bat buoc review text:
  - neu row co text input thi phai tick `text_input_review_confirmed` (alias: `xac_nhan_review_text`) = `checked`
  - neu `ADD_WR` chon option `13`, checklist review bat buoc gom `warning_case_option_value`, `warning_start_date`, `warning_end_date`, `warning_alert_date`, `warning_reason_removal`
  - neu khong tick, row se bi chan ngay tai queue (`validation_failed`)
  - trace gate xem tai `v_submit_text_review_gate`
- voi tai lieu dinh kem theo co quan:
  - technical field: `evidence_files_by_row`
  - alias: `tai_lieu_theo_co_quan`

Sub-runner:

```text
portal_submit_queue.py
```

## 6. P3 Rule

Toi thieu:

```text
hs_phase_code = P3
```

Field tuy chon:

- `export_formats`
- `export_output_dir`
- `export_mode`
- `export_run_ref`
- `export_output_name`

Sub-runner:

```text
export_office_bundle.py
```

## 7. Trace Artifacts

Moi run dispatcher phai co:

- `routed_inputs/`
- `dispatch_routes.jsonl`
- `dispatch_preflight.jsonl`
- `dispatch_dead_letters.csv` neu co row loi
- `phase_commands.jsonl`
- `summary.json`
- `run_manifest.json`
- `RUN_INDEX.md`

## 8. Safety

Rule:

- neu co `P1` hoac `P2` row thi tu dong backup SQLite truoc khi chay
- `P2` row duoc preflight validation ngay tai dispatcher:
  - resolve action selector
  - kiem required fields
  - kiem target locator neu la `DEL`
  - kiem count gate neu la `WR / VIO / REVO`
- `P3` row duoc preflight validation:
  - kiem `export_formats`
  - kiem `export_mode`
- neu 1 phase fail thi mac dinh dung lai, khong nhay sang phase sau
- dispatcher khong sua engine cu
- dispatcher chi tach row va goi lai sub-runner on dinh

## 9. Runner

Batch user-facing:

```text
run_phase_excel_dispatcher.bat
```

Python direct:

```text
venv\Scripts\python.exe phase_excel_dispatcher.py --input data/input/WORKFLOW/00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx --sheet-name 01_QUEUE
```
