# Portal Real Structure Checkpoint 2026-05-15

## Purpose

This file records the real portal detail-page structure confirmed by live test runs.
It exists to help future models and operators understand how the portal should be scraped
and how data should be written into SQLite.

## Live Test Input

- `0317120666`
- `0314304626`

## Runtime Result

```text
run_dir = runtime/portal_bulk_lookup/20260515T021748Z_portal_bulk_lookup
processed = 2
found = 2
sqlite_written = 2
detail_tree_nodes = 157
detail_leaf_nodes = 119
```

## Main Conclusion

```text
Portal detail is a hybrid structure.
It does not render only as "box/panel" and it does not render only as "rows".
It contains both.
```

## Real Structure

### 1. Panel / Frame Layer

Business meaning:

- Each major portal business block appears as a frame/panel.
- This layer is best mapped to `BRANCH`.

Technical signs:

- `section.panel_custome`
- heading/caption blocks

### 2. Field / Value Layer

Business meaning:

- Enterprise profile information is shown as field/value pairs.
- This layer is best mapped to `LEAF` facts under `enterprise_information`.

Technical signs:

- `.label-info-input`
- `.label-detail`

Examples confirmed:

- `Ten doanh nghiep viet bang tieng Viet`
- `Ma so doanh nghiep`
- `Ma so noi bo`
- `Trang thai doanh nghiep`
- `Trang thai hau kiem`
- `Trang thai khoa`
- `Lich su trang thai`

### 3. Table / Row / Cell Layer

Business meaning:

- Warning, violation, revocation, and data-standardization content is shown as table-like data.
- This layer is best mapped to `table_code -> row_index -> col_index`.

Technical signs:

- `table.table-custom`
- real header row
- real body rows

Examples confirmed:

- `warning_list`
- `violation_notice_list`
- `revocation_decision_list`
- `data_standardization_list`

### 4. Empty-State / Message Layer

Business meaning:

- Some portal sections have no real table rows and only show a message.
- These messages must still be stored as queryable rows.

Examples confirmed:

- `Chua co quyet dinh thu hoi cho doanh nghiep`
- `Chua co ho so chuan hoa du lieu cho doanh nghiep`

## Best Storage Strategy

```text
Do not choose only one storage style.
The correct design is to write all 3 layers at the same time.
```

### A. Tree Layer

Table:

- `company_portal_detail_nodes`

Use:

- preserve `ROOT -> BRANCH -> LEAF`
- preserve UI/business hierarchy
- support collapse/expand review logic

### B. Fact Layer

Table:

- `company_portal_detail_facts`

Use:

- store `field_label -> field_value`
- support `SELECT / FROM / WHERE / GROUP BY`
- best for enterprise information queries

### C. Cell Layer

Table:

- `company_portal_table_cells`

Use:

- store table cells by row/column
- support sort/filter like Excel sheet
- best for warnings, violations, revocations, and similar lists

## ROOT -> BRANCH -> LEAF Mapping

```text
ROOT
-> BHS dossier cover for one enterprise

BRANCH
-> portal section / business frame

LEAF
-> field/value fact
-> or one row/cell item
```

## Practical Mapping Rule

```text
panel/frame -> BRANCH
field/value row -> fact leaf
html table -> table_code
portal row -> row_index
portal cell -> col_index + column_name + cell_value
```

## Current Parser Status

### Working well

- enterprise profile fields are now being written
- warning rows/cells are being written
- violation rows/cells are being written
- empty-state sections are being written as fallback rows
- temporary punctuation labels such as `.` are cleaned from enterprise field labels
- `status_history` is now its own separate branch
- `status_history` is no longer nested under `violation_notice_list`
- main violation table now keeps only the real parent business row
- duplicate enterprise layout rows are now skipped
- audit-note text such as `Đối chiếu với thông tin...` is removed from cleaned field values
- raw source still stays in `raw_json` for traceability

### Still needs cleanup

- some layout rows duplicate real HTML table rows
- some heading/message lines still leak into table sections
- live validation should be rerun on a fresh portal batch to confirm the same headings/captions outside saved payload

## Rule Confirmed After Real Test

```text
If a real HTML table exists, prefer the HTML table as the primary source.
Use layout rows only as fallback or supplement.
Use panel fallback only for empty-state or status-message sections.
```

## Suggested Next Cleanup Step

```text
1. Keep HTML table rows as primary source.
2. Reduce duplicate layout rows when table rows already exist.
3. Rerun live scrape on a fresh batch and confirm the same portal headings/captions map to the same table codes.
4. If live scrape stays stable, continue dedup cleanup for layout fallback rows.
```

## Cleanup Round 1 Result

Code cleanup was applied in `portal_bulk_lookup_worker.py`.

Confirmed rule:

```text
html table = primary source
panel fallback = secondary source
layout fallback = use only when primary/secondary source is missing
```

Observed runtime improvement on the same 3-code test batch:

```text
Before cleanup:
- detail_tree_nodes = 221
- detail_leaf_nodes = 164

After cleanup:

## Live Validation Round 2

Saved runtime:

```text
run_dir = runtime/portal_bulk_lookup/20260515T085229Z_portal_bulk_lookup
processed = 5
found = 5
sqlite_written = 0
sqlite_mode = deferred_offline_sync
detail_tree_nodes = 275
detail_leaf_nodes = 190
```

Confirmed on the 5-code live batch:

- `enterprise_information` no longer emits temporary `.` field labels
- `violation_notice_list` main table no longer leaks nested status-history rows
- each tested dossier kept one separate `status_history` branch directly under `portal_detail_full_scrape`
- scrape-only lane stayed stable and wrote runtime evidence for later SQLite sync
- detail_tree_nodes = 178
- detail_leaf_nodes = 133
```

## Live Validation Round 3

Saved runtime:

```text
run_dir = runtime/portal_bulk_lookup/20260515T091917Z_portal_bulk_lookup
processed = 1
found = 1
sqlite_written = 0
sqlite_mode = deferred_offline_sync
detail_tree_nodes = 54
detail_leaf_nodes = 36
```

Confirmed on the cleaned live dossier:

- `enterprise_information` no longer keeps the duplicated trailing layout block
- `Thông tin Người đại diện pháp luật` is cleaned to the value `LÊ CAO ANH`
- `status_history` keeps only the true status field `Lịch sử trạng thái = Trình duyệt vi phạm`
- the audit note remains preserved only in `raw_json`, not in the cleaned business field value

Practical effect:

- sections with real HTML tables now keep only `html_table`
- empty-state sections now keep only `panel_fallback`
- noisy layout duplication was reduced
