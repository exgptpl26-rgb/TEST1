# Bilingual Model Data Dictionary

Tai lieu nay la bang du lieu song ngu `English | Vietnamese` de model khac co the doc, hieu, va su dung lai dung context cua project.

Muc tieu:

- giu `canonical technical key` on dinh cho code, SQLite, export, va model-to-model handoff
- giu `business label` song ngu de user va model khac khong bi phu thuoc vao mot ngon ngu duy nhat
- giu ro `ROOT -> BRANCH -> LEAF`, `node_type`, `layer`, `target_storage`
- de sau nay co the doi tu Markdown sang CSV / JSON / SQLite dictionary table ma khong doi nghia

---

## 1. Canonical Rule

```text
raw source -> canonical key -> bilingual display label -> storage/query/export
```

Rule su dung:

- `canonical_key` = khoa ky thuat chuan, snake_case, uu tien tieng Anh
- `label_en` = nhan chuyen nganh tieng Anh
- `label_vi` = nhan nghiep vu tieng Viet
- `raw_label_example` = nhan goc co the xuat hien tren portal hoac input
- `layer` = input / portal_search / portal_result / portal_detail / workflow / ui / export
- `node_type` = loai doi tuong ky thuat
- `relation_level` = `root`, `branch`, `leaf`, hoac `n/a`
- `hierarchy_note` = ghi ro doi tuong nay la cung cap hay cha-con voi doi tuong nao

Giai thich nhanh:

- `grain` = cap du lieu dang mo ta
- `hierarchy` = quan he cung cap hay cha-con cua cap do

---

## 2. Dictionary Column Meaning

| Column | Meaning |
|---|---|
| `group_name` | Nhom logic de model khac loc nhanh |
| `canonical_key` | Khoa ky thuat chuan de code/query/export |
| `label_en` | Ten tieng Anh chuyen nganh |
| `label_vi` | Ten tieng Viet nghiep vu |
| `raw_label_example` | Cach nhan co the xuat hien tren portal/input |
| `layer` | Lop du lieu/vi tri trong flow |
| `node_type` | Loai doi tuong ky thuat |
| `relation_level` | Vai tro trong `ROOT -> BRANCH -> LEAF` |
| `hierarchy_note` | Ghi chu quan he cung cap / cha-con |
| `data_type` | Kieu du lieu ky vong |
| `source_system` | Nguon goc chinh |
| `target_storage` | Noi nen luu/query chinh |
| `required_flag` | `required` / `recommended` / `optional` |
| `usage_rule` | Cach dung cho model/automation/query |

## 2A. Data Grain Annotation Rule

Khi mo ta bat ky doi tuong nao trong project, phai chu thich ro no thuoc cap nao:

| Grain | Meaning |
|---|---|
| `table` | Bang du lieu goc hoac bang chi tiet trong SQL/SQLite |
| `view` | Bang ao de filter/sort/review, thuong dung cho DB Browser va export |
| `field` | Ten truong du lieu logic, thuong la 1 cot hoac 1 key-value |
| `row` | 1 dong du lieu trong table/view |
| `cell` | 1 o du lieu tai giao diem `row` va `column` |
| `root` | Doi tuong cha cap cao nhat trong lineage, vi du `BHS-<ma_so_dn>` |
| `branch` | Nhom con cua root, vi du 1 section detail portal |
| `leaf` | Nut cuoi cung, vi du 1 field value, 1 cell, 1 checkpoint |
| `needs_clarification` | Tam thoi danh dau khi chua xac dinh ro grain |

## 2B. Hierarchy Annotation Rule

Khi mo ta bat ky doi tuong nao, phai noi ro quan he cua no:

| Pattern | Meaning |
|---|---|
| `same level` | Hai doi tuong cung cap, khong phai cha-con |
| `parent -> child` | Doi tuong sau thuoc doi tuong truoc |
| `container -> member` | 1 doi tuong chua nhieu phan tu ben trong |
| `row + field -> cell` | `cell` la giao diem cua `row` va `field` |

Mau dien giai nen dung:

```text
companies = table, same level with company_portal_profiles
ma_so_dn = field under companies
one record in companies = row under companies
one value of ma_so_dn in one row = cell
BHS root = root
warning_list = branch under BHS root
field_value = leaf under warning_list branch
```

---

## 3. Bilingual Core Dictionary

| group_name | canonical_key | label_en | label_vi | raw_label_example | layer | node_type | relation_level | hierarchy_note | data_type | source_system | target_storage | required_flag | usage_rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| business_object | `enterprise_dossier_cover` | Enterprise Dossier Cover | Bia ho so doanh nghiep | BIA HO SO | portal_result | dossier_root | root | parent of portal detail branches | object | portal | `companies`, `company_portal_profiles` | required | Root business object after a matched enterprise is found |
| business_object | `bhs_root_ref` | BHS Root Reference | Ma tham chieu root BHS | `BHS-<ma_so_dn>` | workflow | reference_key | root | same level as other root references; parent of branch paths | string | derived | `company_portal_detail_nodes.root_ref` | required | Parent reference for all detail branches and leaves |
| portal_section | `enterprise_information` | Enterprise Information | Thong tin doanh nghiep | THONG TIN DOANH NGHIEP (tren portal) | portal_detail | detail_section | branch | child of BHS root; same level with other portal sections | object | portal | `company_portal_detail_facts`, `v_portal_enterprise_information` | required | Field/value branch on the enterprise detail page |
| portal_section | `warning_list` | Warning List | Danh sach canh bao | Danh sach canh bao (tren portal) | portal_detail | detail_section | branch | child of BHS root; same level with other portal sections | table | portal | `company_portal_table_cells`, `v_portal_warning_list` | required | Row/cell branch for warning records |
| portal_section | `violation_notice_list` | Violation Notice List | Danh sach thong bao vi pham | Danh sach thong bao vi pham (tren portal) | portal_detail | detail_section | branch | child of BHS root; same level with other portal sections | table | portal | `company_portal_table_cells`, `v_portal_violation_notice_list` | required | Row/cell branch for violation notices |
| portal_section | `revocation_decision_list` | Revocation Decision List | Danh sach quyet dinh thu hoi | Danh sach quyet dinh thu hoi | portal_detail | detail_section | branch | child of BHS root; same level with other portal sections | table | portal | `company_portal_table_cells`, `v_portal_revocation_decision_list` | required | Row/cell branch for revocation decisions |
| portal_section | `data_standardization_list` | Data Standardization List | Danh sach chuan hoa du lieu | Danh sach chuan hoa du lieu | portal_detail | detail_section | branch | child of BHS root; same level with other portal sections | table | portal | `company_portal_table_cells`, `v_portal_data_standardization_list` | required | Row/cell branch for standardization records |
| search_field | `ma_so_dn` | Enterprise Registration Number | Ma so doanh nghiep | Ma so doanh nghiep | input, portal_search | input_element | leaf | child input under search form; same level with other search fields | string | input, portal | `companies.ma_so_dn`, `portal_actions.portal_ma_so_dn` | required | Primary lookup key, one enterprise per search |
| search_field | `ten_dn_search` | Enterprise Name Search | Tim theo ten doanh nghiep | Ten doanh nghiep | portal_search | input_element | leaf | child input under search form; same level with other search fields | string | portal | `portal_actions.payload.search.ten_dn` | optional | Secondary search field when code is unavailable |
| search_field | `portal_ma_noi_bo_search` | Portal Internal Code Search | Tim theo ma noi bo portal | Ma so noi bo | portal_search | input_element | leaf | child input under search form; same level with other search fields | string | portal | `portal_actions.payload.search.portal_ma_noi_bo` | optional | Search by internal portal code |
| search_field | `investment_certificate_no_search` | Investment Certificate Search | Tim theo giay chung nhan dau tu | Ma so giay chung nhan dau tu | portal_search | input_element | leaf | child input under search form; same level with other search fields | string | portal | `portal_actions.payload.search.investment_certificate_no` | optional | Raw payload should be preserved even if not normalized further |
| company_field | `portal_ma_so_dn` | Portal Enterprise Registration Number | Ma so doanh nghiep tren portal | Ma so doanh nghiep | portal_result, portal_detail | detail_field | leaf | child field under result/detail container; same level with other company fields | string | portal | `company_portal_profiles.portal_ma_so_dn` | required | Must match the active enterprise being processed |
| company_field | `portal_ma_noi_bo` | Portal Internal Enterprise Code | Ma noi bo portal | Ma so noi bo | portal_result, portal_detail | detail_field | leaf | child field under result/detail container; same level with other company fields | string | portal | `companies.portal_ma_noi_bo`, `company_portal_profiles.portal_ma_noi_bo` | recommended | Important for stable re-entry and cross-check |
| company_field | `ten_dn` | Enterprise Legal Name | Ten doanh nghiep | Ten doanh nghiep viet bang tieng Viet | portal_result, portal_detail | detail_field | leaf | child field under result/detail container; same level with other company fields | string | portal | `companies.ten_dn`, `company_portal_profiles.ten_dn` | required | Legal/official enterprise name |
| company_field | `ten_viet_tat` | Enterprise Short Name | Ten doanh nghiep viet tat | Ten doanh nghiep viet tat | portal_result, portal_detail | detail_field | leaf | child field under result/detail container; same level with other company fields | string | portal | `company_portal_profiles.ten_viet_tat` | recommended | Useful for cross-check and display |
| company_field | `loai_hinh` | Enterprise Type | Loai hinh doanh nghiep | Loai hinh doanh nghiep | portal_detail | detail_field | leaf | child field under detail branch; same level with other company fields | string | portal | `company_portal_profiles.loai_hinh` | recommended | Supports filtering and reporting |
| company_field | `trang_thai_doanh_nghiep` | Enterprise Status | Trang thai doanh nghiep | Trang thai doanh nghiep | portal_result, portal_detail | status_badge | leaf | child field under result/detail container; same level with other company fields | string | portal | `company_portal_profiles.trang_thai_doanh_nghiep` | required | Core eligibility and governance status |
| company_field | `trang_thai_hau_kiem` | Post-Inspection Status | Trang thai hau kiem | Trang thai hau kiem | portal_result, portal_detail | status_badge | leaf | child field under result/detail container; same level with other company fields | string | portal | `company_portal_profiles.trang_thai_hau_kiem` | required | Indicates warning/violation/revocation exposure |
| company_field | `trang_thai_khoa` | Lock Status | Trang thai khoa | Trang thai khoa | portal_result, portal_detail | status_badge | leaf | child field under result/detail container; same level with other company fields | string | portal | `company_portal_profiles.trang_thai_khoa` | required | Must be checked before submit actions |
| legal_rep | `legal_representative_data.full_name` | Legal Representative Full Name | Ho ten nguoi dai dien phap luat | Ho va Ten | portal_detail | sensitive_detail_field | leaf | child field under legal representative branch | string | portal | `company_portal_profiles.legal_representative_data` | recommended | Sensitive data: preserve raw carefully and avoid verbose logs |
| legal_rep | `legal_representative_data.id_number` | Legal Representative ID Number | So dinh danh nguoi dai dien phap luat | So CCCD/DDCN | portal_detail | sensitive_detail_field | leaf | child field under legal representative branch | string | portal | `company_portal_profiles.legal_representative_data` | optional | Sensitive field, should be masked in reports and logs |
| legal_rep | `legal_representative_data.birth_date` | Legal Representative Birth Date | Ngay sinh nguoi dai dien phap luat | Ngay thang nam sinh | portal_detail | sensitive_detail_field | leaf | child field under legal representative branch | date | portal | `company_portal_profiles.legal_representative_data` | optional | Keep raw and canonical date when possible |
| ui_node | `navigation_selector` | Navigation Selector | Selector dieu huong | click vao Doanh nghiep | ui | navigation_selector | branch | child navigation node under portal UI root | string | portal_ui | `operation_catalog.json`, trace logs | required | Use for top-level module navigation |
| ui_node | `input_element` | Input Element | O nhap lieu | nhap vao ma so doanh nghiep | ui | input_element | leaf | child input under form branch; same level with other inputs | string | portal_ui | trace logs, selector catalog | required | Any text, date, select input target |
| ui_node | `action_button` | Action Button | Nut hanh dong | Tim kiem, Submit | ui | action_button | leaf | child action under form/detail branch; same level with other actions | string | portal_ui | trace logs, selector catalog | required | Button that triggers search, submit, upload, confirm |
| ui_node | `result_row` | Result Row | Dong ket qua | dong doanh nghiep tim thay | ui | result_row | leaf | child row under result table; same level with other result rows | object | portal_ui | trace logs, evidence | required | Candidate row in search results |
| workflow | `search_result_found` | Search Result Found | Tim thay ket qua | `search_result_found` | workflow | checkpoint | leaf | child checkpoint under workflow branch; same level with other checkpoints | string | derived | `workflow_checkpoints`, `portal_action_logs` | required | Checkpoint after result row is confirmed |
| workflow | `company_detail_opened` | Company Detail Opened | Da mo trang chi tiet doanh nghiep | `company_detail_opened` | workflow | checkpoint | leaf | child checkpoint under workflow branch; same level with other checkpoints | string | derived | `workflow_checkpoints`, `portal_action_logs` | required | Checkpoint after clicking the enterprise name |
| workflow | `company_profile_scraped` | Company Profile Scraped | Da scrape xong ho so doanh nghiep | `company_profile_scraped` | workflow | checkpoint | leaf | child checkpoint under workflow branch; same level with other checkpoints | string | derived | `workflow_checkpoints`, `portal_action_logs` | required | Checkpoint after full detail scrape completes |
| workflow | `needs_review` | Needs Review | Can xem xet thu cong | `needs_review` | workflow | fallback_status | leaf | child status under workflow branch; same level with other workflow states | string | derived | `dead_letters`, `portal_action_logs` | required | Fallback when canonical mapping is incomplete or portal state is unsafe |
| query_rule | `table_row_search` | Table Row Search | Tim kiem theo dong du lieu bang | row-based search | query, review | filterable_row | leaf | applies to row grain under table/view containers | rule | derived | `company_portal_detail_facts`, `company_portal_table_cells`, `v_bhs_*` | required | Preferred search mode for structured portal data |
| query_rule | `filterable_view` | Filterable View | View co the loc sap xep | SQLite view filter/sort | query, review | filterable_view | branch | same level with other review views; child rows live inside it | rule | derived | `v_bhs_*`, `v_portal_*` | required | Preferred filter/sort layer for DB Browser, export, and model-assisted review |
| annotation_rule | `data_grain_annotation` | Data Grain Annotation | Chu thich cap du lieu | table/view/field/row/cell/root/branch/leaf | handoff, review | annotation_rule | rule | applies across all explanation layers | rule | derived | all docs and handoff outputs | required | Every explanation should state the grain explicitly when relevant |
| storage | `raw_json` | Raw JSON Payload | Payload JSON goc | raw_json | workflow, portal_detail | raw_payload | n/a | child payload under a row/object; not peer of table/view | json | input, portal, derived | JSON columns across SQLite tables | required | Never remove source payload before canonical mapping is stable |
| storage | `field_code` | Canonical Field Code | Ma truong chuan | field_code | portal_detail | canonical_field | leaf | field identifier under fact rows/branches | string | derived | `company_portal_detail_facts.field_code` | required | Preferred technical key for model/query logic |
| storage | `table_code` | Canonical Table Code | Ma bang chuan | table_code | portal_detail | canonical_table | branch | identifier for a table-like branch; parent of rows/cells | string | derived | `company_portal_table_cells.table_code` | required | Preferred technical key for table-level query logic |
| lineage | `root_ref` | Root Reference | Tham chieu root | root_ref | workflow, portal_detail | lineage_reference | root | parent reference for branches and leaves | string | derived | all lineage-aware tables/views | required | Required for parent-child-grandchild tracking |
| lineage | `parent_ref` | Parent Reference | Tham chieu cha | parent_ref | workflow, portal_detail | lineage_reference | branch, leaf | child points to parent object | string | derived | all lineage-aware tables/views | required | Required for replay and collapse/expand logic |
| lineage | `lineage_path` | Lineage Path | Duong dan cay du lieu | lineage_path | workflow, portal_detail | lineage_reference | root, branch, leaf | path showing parent-child chain | string | derived | all lineage-aware tables/views | required | Stable path for `ROOT -> BRANCH -> LEAF` reconstruction |

---

## 4. Suggested Machine-Readable Shape

Neu sau nay chuyen sang JSON hoac SQLite dictionary table, moi record nen co shape toi thieu:

```json
{
  "group_name": "portal_section",
  "canonical_key": "warning_list",
  "label_en": "Warning List",
  "label_vi": "Danh sach canh bao",
  "raw_label_example": "Danh sach canh bao (tren portal)",
  "layer": "portal_detail",
  "node_type": "detail_section",
  "relation_level": "branch",
  "data_type": "table",
  "source_system": "portal",
  "target_storage": "company_portal_table_cells",
  "required_flag": "required",
  "usage_rule": "Use canonical_key for query logic and label_en/label_vi for display."
}
```

---

## 5. How Other Models Should Use This File

1. Dung `canonical_key` lam khoa ky thuat chinh.
2. Dung `label_en` khi can giao tiep voi model/tool khac theo ky thuat.
3. Dung `label_vi` khi can doi chieu voi portal va nghiep vu thuc te.
4. Dung `target_storage` de biet field nay nen tim o bang/view nao.
5. Dung `relation_level` + `node_type` de biet field do nam o `ROOT`, `BRANCH`, hay `LEAF`.
6. Neu portal doi nhan hien thi, uu tien sua `raw_label_example` va bo sung alias, khong doi `canonical_key` neu chua bat buoc.

---

## 6. Edit Guide

Neu can noi tiep bang song ngu nay:

- them field moi vao bang o muc 3
- giu `canonical_key` on dinh
- neu doi ten display, chi doi `label_en`, `label_vi`, `raw_label_example`
- neu doi noi luu, cap nhat `target_storage`
- neu field rat nhay cam, ghi ro trong `usage_rule`
