# Operations Config Guide

Thu muc nay la lane config rieng cho phase `surveillance / behavior / policy`.

File user sua truc tiep:

- [operations_user_config.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/operations/operations_user_config.json)

File template:

- [operations_user_config.template.json](C:/Users/VAIAGENT/OneDrive/Documents/AIAGENT-PROJECT/business-violation-system/config/operations/operations_user_config.template.json)

## 1. Muc dich

File nay cho phep user doi hanh vi review hieu qua ma khong sua code:

- muc uu tien mac dinh khi review
- so row mac dinh can hien thi
- output `text` hay `json`
- co bat behavior tags / policy queue hay khong

## 1A. Comment guide line

Doc lane `config/operations/` theo mo hinh `ROOT -> BRANCH -> LEAF`:

```text
ROOT: config/operations/

BRANCH: operations_user_config.json
- file cau hinh user sua truc tiep

BRANCH: operations_user_config.template.json
- file mau de chuyen may

BRANCH: README.md
- file giai thich/comment guide line cho tung key

LEAF: review.*
- tung key dieu khien man hinh review caseboard/policy
```

Quy tac thao tac:

- muon doi hanh vi review ma khong sua code: sua `operations_user_config.json`
- muon hieu y nghia tung key truoc khi sua: doc file `README.md` nay
- muon chuyen sang may khac: copy tu `operations_user_config.template.json`

## 1B. Input -> Process -> Output

| Muc | Input lay tu dau | Process o dau | Output do sang dau |
|---|---|---|---|
| `review.default_priority_filter` | user config JSON | `review_enterprise_operations.py` | loc doanh nghiep uu tien mac dinh |
| `review.default_limit` | user config JSON | `review_enterprise_operations.py` | so row mac dinh hien tren terminal/JSON |
| `review.default_output_format` | user config JSON | `review_enterprise_operations.py` | kieu output `text/json` |
| `review.priority_order` | user config JSON | `review_enterprise_operations.py` | thu tu `critical -> high -> medium -> low` |
| `review.behavior_tag_limit_per_enterprise` | user config JSON | `review_enterprise_operations.py` | so tag toi da tren moi doanh nghiep |

## 2. Cac nhom key chinh

### `review.default_limit`

- so doanh nghiep mac dinh tren man hinh review
- input: user config
- output: row limit cho `caseboard`, `policy queue`, `behavior groups`

### `review.default_output_format`

- `text` = de nguoi van hanh doc nhanh tren terminal
- `json` = de model khac, script khac, hoac handoff may/doc tiep

### `review.default_priority_filter`

- danh sach muc uu tien mac dinh
- vi du: `critical`, `high`, `medium`
- de trong `[]` neu muon mac dinh xem tat ca

### `review.default_lane_filter`

- lane nghiep vu mac dinh
- vi du: `lock_control`, `warning_watch`, `submit_review_backlog`
- de trong `[]` neu muon mac dinh xem tat ca lane

### `review.priority_order`

- thu tu xep hang priority
- script dung thu tu nay de sort summary va detail

### `review.behavior_tag_limit_per_enterprise`

- so `behavior tags` toi da hien cho moi doanh nghiep trong lane review
- giup output gon, de doc

### `review.global_behavior_summary_limit`

- gioi han so dong summary `behavior tag` toan cuc

### `review.include_policy_queue`

- `true` = hien section `policy queue`
- `false` = chi xem `caseboard`

### `review.include_behavior_tags`

- `true` = hien section `behavior groups`
- `false` = output gon hon, chi xem `caseboard/policy`

## 3. Rule sua config

- sua file JSON bang UTF-8
- khong xoa sai dau phay/dau ngoac
- neu sua xong, chay lai `run_enterprise_operations_review.bat`
- neu config loi, system se fallback ve default an toan trong code

## 4. Goi y thao tac

- muon chi review nhanh doanh nghiep nong: giu `critical,high,medium`
- muon review full backlog: de `default_priority_filter = []`
- muon model khac doc du lieu: doi `default_output_format = json`
- muon output gon hon: giam `behavior_tag_limit_per_enterprise`
