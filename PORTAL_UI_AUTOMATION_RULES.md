# Portal UI Automation Rules

Tai lieu nay chot rule giao tiep va thuc thi cho automation Python tren portal.

Muc tieu:

- phan biet ro `selector`, `element`, `input text`
- thong nhat cach goi ten khi phan tich snapshot
- thong nhat cach viet worker Playwright/Python
- giam nham lan giua UI navigation va du lieu nghiep vu
- ghi ro `node nay dung de lam gi`

---

## 1. Rule tong

Tu nay khi noi ve portal, phai tach ro 3 lop:

1. `Selector`
   cach de may tim thay mot doi tuong tren UI

2. `Element`
   doi tuong UI ma selector tim thay

3. `Input text`
   gia tri duoc dien vao element nhap lieu

Rule ngan:

```text
Selector != Element != Input text
```

Rule van hanh bo sung:

```text
User noi thao tac theo ngon ngu tu nhien
-> assistant tu dong dich sang ngon ngu ky thuat
-> gan nhan ro de user khong ranh code van sua duoc
```

Flow-first rule:

```text
Moi thao tac tren portal that phai duoc chuan hoa thanh flow co the sua duoc:

phase
-> lane
-> step
-> action
-> element
-> selector
-> expected_checkpoint
-> fallback_strategy
-> next_step
```

Technical-field naming rule:

```text
Tat ca field ky thuat cua portal phai duoc chuan hoa theo thu tu thao tac that:
ROOT -> BRANCH -> LEAF
```

Ap dung thuc te:

- action/nut mo form = root
- field cha / variant gate = branch
- field con / basis / input text / upload row = leaf
- them/xoa `WR/VIO/REVO` deu dung cung nguyen tac nay

Dynamic text-region rule:

```text
Do not treat portal input text regions as fixed layout.
Treat them as dynamic runtime surfaces.
```

Every text input must be classified per current session as:

- `visible_now`
- `hidden_by_variant`
- `not_present_in_this_session`

If the user clicks or selects another technical field, the worker must expect that the portal may change:

- number of text inputs
- order of text inputs
- required text inputs
- placeholder text
- default generated content

Required worker behavior:

```text
1. click/select parent technical field
2. rescan visible inputs
3. rebuild current input map
4. fill only visible fields
5. trace visible/hidden field counts when possible
```

Required handoff/log behavior:

- record `visible_text_fields`
- record `hidden_text_fields`
- record `required_visible_text_fields`
- never state a fixed text-field count unless you also say `for this session`

Neu selector chua xac nhan:

```text
selector = pending_confirm
status = needs_mapping
```

Click-first rule:

```text
Khong chi mo ta flow tong.
Phai tach rieng tung thao tac click tren portal thanh 1 block co the sua doc lap.
```

Mau block click chuan:

```text
click_id
portal_page
phase
lane
step
action
element
selector
selector_status
expected_checkpoint
fallback_strategy
next_click
```

Vi du:

```text
click_id = CLICK_OPEN_ENTERPRISE_MODULE
portal_page = post_login_home
phase = P2
lane = ADD_VIO
step = open_business_module
action = click
element = navigation_selector
selector = div.btn-ent.btn-item
selector_status = confirmed
expected_checkpoint = business_module_opened
fallback_strategy = relogin_then_retry
next_click = CLICK_SEARCH_ENTERPRISE
```

Rule sua de dang:

```text
Neu portal doi 1 nut click
-> chi sua block click tuong ung
-> khong sua ca flow neu cac click khac van dung
```

---

## 2. Dinh nghia de user hieu

### 2.1. Selector

Selector la "cach tim".

Vi du:

- text `Doanh nghiệp`
- css selector
- xpath
- role
- label

Selector khong phai la du lieu nghiep vu.

No la du lieu ky thuat de automation tim dung cho tren man hinh.

### 2.2. Element

Element la "doi tuong UI that" tren man hinh.

Vi du:

- nut `Doanh nghiệp`
- o nhap `Mã số doanh nghiệp`
- nut `Tìm kiếm`
- 1 row trong bang ket qua

Element la doi tuong bi click, fill, read text, wait, verify.

### 2.3. Input text

Input text la "gia tri duoc dien vao o nhap".

Vi du:

- `0302957250`
- `CÔNG TY ABC`
- `Lý do xử lý`

Input text la du lieu nghiep vu/runtime, khong phai selector.

---

## 3. Cac nhom UI object tren portal

| Nhom | Y nghia | Vi du |
|---|---|---|
| `navigation_selector` | dieu huong module/man hinh | `Doanh nghiệp`, `Cá nhân`, `Danh sách hồ sơ xử lý` |
| `input_element` | o nhap text/so | `Mã số doanh nghiệp` |
| `select_element` | dropdown | `Loại xử lý`, `Trạng thái xử lý` |
| `action_button` | nut thuc thi | `Tìm kiếm`, `Thêm cảnh báo` |
| `result_row` | dong ket qua | row doanh nghiep tim thay |
| `detail_field` | field chi tiet hien thi | `Trạng thái doanh nghiệp` |
| `section_container` | khu vuc nghiep vu | `Danh sách cảnh báo` |
| `status_badge` | trang thai hien thi | `Đang hoạt động`, `Không` |

### 3.1. Function label bat buoc

Moi node UI khi phan tich hoac log nen co them:

- `ui_function`

Vi du:

| Node type | ui_function de user hieu |
|---|---|
| `navigation_selector` | `dieu_huong_man_hinh` |
| `input_element` | `nhap_du_lieu_tim_kiem_hoac_form` |
| `select_element` | `chon_dieu_kien_loc_hoac_gia_tri_form` |
| `action_button` | `thuc_thi_thao_tac` |
| `result_row` | `chon_ket_qua_hoac_doc_ket_qua` |
| `detail_field` | `doc_du_lieu_hien_thi` |
| `section_container` | `gom_nhom_nghiep_vu` |
| `status_badge` | `doc_trang_thai_hien_tai` |

---

## 4. Rule dat ten trong automation

### 4.1. Dat ten bien selector

Selector phai co hau to:

```text
_selector
```

Vi du:

- `business_tab_selector`
- `company_code_input_selector`
- `search_button_selector`

### 4.2. Dat ten bien element

Element phai co hau to:

```text
_element
```

Vi du:

- `business_tab_element`
- `search_button_element`
- `result_row_element`

### 4.3. Dat ten bien input text

Input text phai the hien no la gia tri runtime:

```text
*_value
*_text
*_input
```

Vi du:

- `ma_so_dn_value`
- `portal_note_text`
- `search_name_input`

---

## 5. Rule thao tac UI

### 5.1. Click navigation selector

Vi du:

```text
click selector "Doanh nghiệp"
```

Y nghia dung:

- dang click 1 `navigation_selector`
- muc dich la doi module/man hinh

Khong nen noi:

```text
lay du lieu Doanh nghiệp
```

vi day la navigation, khong phai field data.

### 5.2. Fill input element

Vi du:

```text
fill input "Mã số doanh nghiệp" bằng "0302957250"
```

Y nghia dung:

- `input_element` = o nhap
- `input_text` = `0302957250`

### 5.3. Read detail field

Vi du:

```text
doc field "Trạng thái doanh nghiệp"
```

Y nghia dung:

- day la `detail_field`
- worker lay text hien thi de map vao Supabase

---

## 6. Mapping snapshot sang ngon ngu automation

### 6.1. Snapshot landing page sau login

Tren snapshot:

- `Danh sách hồ sơ xử lý`
- `Doanh nghiệp`
- `Cá nhân`

Mapping dung:

| Text tren UI | Loai dung | Ghi chu |
|---|---|---|
| `Danh sách hồ sơ xử lý` | `navigation_selector` | module dang active |
| `Doanh nghiệp` | `navigation_selector` | click de vao module doanh nghiep |
| `Cá nhân` | `navigation_selector` | click de vao module ca nhan |

### 6.2. Snapshot search page doanh nghiep

Tren snapshot:

- `Mã số doanh nghiệp`
- `Tìm kiếm`

Mapping dung:

| Text tren UI | Loai dung | Ghi chu |
|---|---|---|
| `Mã số doanh nghiệp` | `input_element` | o nhap |
| `0302957250` | `input_text` | gia tri duoc dien |
| `Tìm kiếm` | `action_button` | nut submit form |

---

### 6.3. Selector da xac nhan tren module Doanh nghiep

Selector da xac nhan ngay `2026-05-14`:

| UI label | Selector | Node type | UI function |
|---|---|---|---|
| `Ten doanh nghiep` | `#EnterpriseNameSearch` | `input_element` | nhap dieu kien tim theo ten |
| `Ma so doanh nghiep` | `#GDTCodeSearch` | `input_element` | nhap ma so doanh nghiep de tra cuu |
| `Ma so noi bo` | `#EnterpriseCodeSearch` | `input_element` | nhap ma noi bo neu can |
| `Ma so giay chung nhan dau tu` | `#InvestorCerNumSearch` | `input_element` | nhap ma giay chung nhan dau tu |
| `Tim kiem` | `button[onclick*='searchListEnterprise']` | `action_button` | thuc thi tra cuu |

ROOT -> BRANCH -> LEAF:

```text
ROOT: Module Doanh nghiep
|
|-- BRANCH: Search form
|   |-- LEAF: #EnterpriseNameSearch
|   |-- LEAF: #GDTCodeSearch
|   |-- LEAF: #EnterpriseCodeSearch
|   |-- LEAF: #InvestorCerNumSearch
|   `-- LEAF: button[onclick*='searchListEnterprise']
```

Business scrape rule:

```text
Input vao bat ky LEAF trong Search form
-> click Tim kiem
-> neu portal tra ve doanh nghiep
-> scrape thong tin doanh nghiep
-> gan du lieu do la BIA HO SO
```

Mapping vao SQLite:

| Business layer | SQLite table | ROOT/BRANCH/LEAF |
|---|---|---|
| `BIA HO SO` | `companies` | `ROOT` |
| `Noi dung ho so portal` | `company_portal_profiles` | `ROOT detail` |
| `Chi tiet BHS sau click` | `company_portal_detail_nodes` | `BRANCH/LEAF collapsible tree` |
| `Phieu cong viec tra cuu` | `portal_actions` | `BRANCH` |
| `Nhat ky/checkpoint` | `portal_action_logs`, `workflow_checkpoints` | `LEAF` |

## 7. Rule cho Playwright/Python

### 7.1. Thu tu thao tac chuan

```text
1. xac dinh navigation selector
2. wait element xuat hien
3. click navigation neu can
4. xac dinh input/select/button
5. fill input text
6. click action button
7. doc result row
8. mo detail page
9. scroll detail tu dau den cuoi trang
10. doc full detail field/text/table/input
11. map vao SQLite `company_portal_detail_nodes`
12. checkpoint
```

### 7.2. Thu tu ghi log chuan

Moi thao tac UI nen ghi ro:

- `selector_name`
- `selector_type`
- `ui_function`
- `action`
- `input_text` neu co
- `result`
- `latency_ms`

Vi du:

```json
{
  "selector_name": "business_tab_selector",
  "selector_type": "navigation_selector",
  "ui_function": "dieu_huong_man_hinh",
  "action": "click",
  "result": "success"
}
```

---

## 8. Rule trace log

Trong trace log, phai tach ro:

| Truong | Y nghia |
|---|---|
| `selector_name` | ten ky thuat cua selector |
| `selector_type` | navigation/input/button/result/detail |
| `ui_function` | node nay dung de lam gi |
| `input_text` | gia tri da dien, neu co |
| `element_text` | text doc duoc tu UI |
| `page_name` | ten man hinh |
| `checkpoint` | moc workflow |
| `collector_ready` | co du metadata cho BOT COLLECTOR hay chua |

Rule bat buoc:

- moi thao tac portal quan trong deu phai co trace log
- khong chi log loi, ma log ca click thanh cong
- khong chi log click, ma log ca fill, read, wait, verify, redirect
- trace log phai du de BOT COLLECTOR hoc lai latency, click-failure, retry pattern

Toi thieu moi trace portal nen co:

- `selector_name`
- `selector_type`
- `ui_function`
- `action`
- `status`
- `latency_ms`
- `page_name`
- `page_url`
- `checkpoint`
- `collector_ready=true`

---

## 9. Rule fallback

| Tinh huong | Fallback dung |
|---|---|
| selector khong thay | chup screenshot, retry 3-5 lan, `needs_review` neu van loi |
| element thay nhung khong click duoc | ghi click error, retry 3-5 lan |
| input fill xong nhung mat gia tri | clear + fill lai |
| button click xong khong doi man hinh | wait them, chup evidence, safe-root restart/replay 3-5 lan |
| result row khong thay | ghi `not_found` neu nghiep vu hop le |

Rule retry chuan:

```text
retry_min = 3
retry_max = 5
retry_default = 3
retry_strategy = restart_from_safe_root_then_replay_forward
```

Rule an toan cho web ASPX/legacy:

```text
Khong dung browser back/forward lam retry mac dinh.
Neu loi, restart ve safe root (module Doanh nghiep/Search form sach),
clear input,
verify `active_ma_so_dn`,
roi moi replay forward.
```

Moi lan retry phai log cho BOT COLLECTOR:

| Truong | Y nghia |
|---|---|
| `failed_step` | Loi o buoc nao: input, submit, result gate, detail |
| `retry_attempt` | Lan retry hien tai |
| `max_retries` | Tong so retry cho phep |
| `retry_strategy` | Chien luoc retry dang dung |
| `active_ma_so_dn` | Ma so doanh nghiep dang xu ly de chong click nham ho so |
| `retryable` | Co duoc replay hay khong |
| `retry_exhausted` | Da het retry chua |
| `checkpoint` | Checkpoint truoc/sau retry |

Checkpoint retry bat buoc:

```text
safe_root_replay_requested
safe_root_restart_started
search_form_cleared
safe_root_checkpoint_restored
safe_root_checkpoint_restore_failed
search_input_verified
search_result_code_verified
search_result_code_mismatch
safe_root_replay_exhausted
```

Khong retry cho case nghiep vu `not_found`, vi `khong co ket qua` co the la ket qua dung cua portal.

---

## 10. Rule cho user khi phan tich snapshot

Tu nay khi user va agent phan tich man hinh, nen noi theo mau:

```text
1. Day la navigation selector hay man hinh data?
2. Day la input element hay detail field?
3. Gia tri nhap vao la input text nao?
4. Sau thao tac nay phai doi checkpoint gi?
```

Vi du:

```text
"Doanh nghiệp" = navigation selector
"Mã số doanh nghiệp" = input element
"0302957250" = input text
"Tìm kiếm" = action button
```

---

## 11. Root - Branch - Leaf

```text
ROOT: Portal UI Automation Rule
|
|-- BRANCH: UI Concepts
|   |-- LEAF: selector
|   |-- LEAF: element
|   `-- LEAF: input text
|
|-- BRANCH: UI Object Types
|   |-- LEAF: navigation_selector
|   |-- LEAF: input_element
|   |-- LEAF: select_element
|   |-- LEAF: action_button
|   |-- LEAF: result_row
|   `-- LEAF: detail_field
|
|-- BRANCH: Execution
|   |-- LEAF: click
|   |-- LEAF: fill
|   |-- LEAF: read text
|   `-- LEAF: verify
|
`-- BRANCH: Safety
    |-- LEAF: trace
    |-- LEAF: checkpoint
    |-- LEAF: fallback
    `-- LEAF: retry
```

## 12. Ket luan

Rule bat buoc tu nay:

```text
Selector = cach tim
Element = doi tuong UI
Input text = gia tri runtime duoc dien vao
Moi node UI phai co them mo ta chuc nang de user hieu no dung de lam gi
```

Va khi lam automation Python cho portal:

```text
phai goi dung ten
phai log dung loai
phai tach navigation voi data field
```

Rule bo sung de mo hinh hoa man hinh va trang thai click:

- Xem [PORTAL_UI_TREE_AND_COLOR_RULES.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PORTAL_UI_TREE_AND_COLOR_RULES.md)
- Moi snapshot/man hinh nen co cay `ROOT -> BRANCH -> LEAF`
- Moi node nen co mau trang thai de quyet dinh co di tiep, retry hay fallback

---

## 13. Rule user command -> technical translation

Tu nay, neu user noi theo kieu:

- `click vao Doanh nghiep`
- `bam nut Tim kiem`
- `chon dong ket qua`
- `nhap vao ma so doanh nghiep`

thi assistant phai tu dong dien giai ra 2 lop:

### 13.1. Lop user hieu

- dang thao tac cai gi
- dang o khu vuc nao
- muc dich nghiep vu la gi

### 13.2. Lop ky thuat hieu

- `action`
- `node_type`
- `element`
- `selector`
- `ui_function`
- `checkpoint_du_kien`

Template mac dinh:

```text
User command: click vao Doanh nghiep
Action: click
Element: nut/tab Doanh nghiep tren thanh dieu huong
Node type: navigation_selector
Selector: div.btn-ent.btn-item
UI function: dieu_huong_sang_module_doanh_nghiep
Checkpoint du kien: business_module_opened
```

Neu chua biet selector that, van phai dien giai theo dang:

```text
Action: click
Element: tab Doanh nghiep
Node type: navigation_selector
Selector: chua xac nhan, can inspect DOM
UI function: dieu_huong_sang_module_doanh_nghiep
Checkpoint du kien: business_module_opened
```

Bang dich nhanh:

| Cach user noi | Action | Node type mac dinh | Cach giai thich ngan |
|---|---|---|---|
| `click vao ...` | `click` | `navigation_selector` hoac `action_button` hoac `result_row` | dang bam vao mot node UI |
| `nhap vao ...` | `fill` | `input_element` | dang dien gia tri vao o nhap |
| `chon ...` | `select` hoac `click` | `select_element` hoac `result_row` | dang chon mot lua chon |
| `doc ...` | `read` | `detail_field` hoac `status_badge` | dang lay gia tri hien thi |
| `upload file ...` | `upload` | `input_file_element` | dang nap file vao form portal |
| `bam submit ...` | `submit` | `action_button` | dang gui form/lenh nghiep vu |

Rule tra loi mac dinh cua assistant:

```text
1. Noi gon user vua tac dong vao cai gi
2. Gan nhan ky thuat cho no
3. Neu da biet selector thi neu selector
4. Neu chua biet selector thi ghi ro can inspect DOM
5. Noi checkpoint du kien sau thao tac
```

---

## 14. Step-by-step and case-by-case execution rule

Tu nay, khi van hanh live theo kieu user click tay:

```text
moi buoc phai co gate
moi gate phai co case xu ly
```

Mau gate:

```text
Step X
-> Expected checkpoint
-> Case A (success path)
-> Case B (fallback path)
-> Case C (needs_review path)
```

Rule nghiep vu da chot cho gate ket qua tim kiem:

```text
Neu co ket qua -> thong bao day du tat ca truong -> click vao ten doanh nghiep
Neu khong co ket qua -> thong bao: chua co thong tin, kiem tra lai
```

Checkpoint map:

| Tinh huong | Checkpoint | Status |
|---|---|---|
| co ket qua | `company_detail_opened` | `success` |
| khong co ket qua | `search_result_not_found` | `needs_review` hoac `not_found` |
| ket qua mo ho | `search_result_needs_review` | `needs_review` |

Tai lieu thao tac day du:

- Xem [PHASE_3_STEP_BY_STEP_CASEBOOK.md](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/PHASE_3_STEP_BY_STEP_CASEBOOK.md)
