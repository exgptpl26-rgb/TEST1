# Portal UI Tree And Color Rules

Tai lieu nay chot rule mo hinh hoa portal bang cay du lieu:

```text
ROOT -> BRANCH -> LEAF
```

va gan mau cho tung node de user va automation biet:

- click nao da thanh cong
- click nao dang cho
- click nao loi
- click nao co the tiep tuc

---

## 1. Rule tong

Tu nay khi mo ta 1 man hinh portal, uu tien mo ta bang cay:

```text
ROOT = man hinh hoac workflow cha
BRANCH = nhom UI hoac nhom thao tac
LEAF = selector/element/action cu the
```

Rule:

- 1 snapshot nen co it nhat 1 `ROOT`
- moi vung chuc nang lon la 1 `BRANCH`
- moi nut/o nhap/row/click point la 1 `LEAF`

---

## 2. Dinh nghia ROOT / BRANCH / LEAF

### 2.1. ROOT

ROOT la man hinh cap cao nhat hoac workflow cap cao nhat.

Vi du:

- `ROOT: Landing page sau login`
- `ROOT: Module Doanh nghiệp`
- `ROOT: Company detail page`
- `ROOT: Portal submit action flow`

### 2.2. BRANCH

BRANCH la nhom chuc nang ben trong ROOT.

Vi du:

- `BRANCH: Navigation top bar`
- `BRANCH: Search form`
- `BRANCH: Result table`
- `BRANCH: Action toolbar`

### 2.3. LEAF

LEAF la diem thao tac cu the.

Vi du:

- `LEAF: Selector "Doanh nghiệp"`
- `LEAF: Input "Mã số doanh nghiệp"`
- `LEAF: Button "Tìm kiếm"`
- `LEAF: Result row doanh nghiệp`

---

## 3. Rule mau sac

### 3.1. Bang mau chuan

| Mau | Trang thai | Y nghia |
|---|---|---|
| `Blue` | `navigation` | node dieu huong/module/tab |
| `Cyan` | `input-ready` | o nhap/dropdown san sang de dien |
| `Green` | `success` | thao tac thanh cong, co the di tiep |
| `Yellow` | `waiting` | dang cho, chua xac nhan thanh cong/that bai |
| `Orange` | `retry` | co the thu lai co kiem soat |
| `Red` | `failed` | loi, khong duoc di tiep ngay |
| `Gray` | `disabled` | khong click duoc/khong ap dung |
| `Purple` | `data-read` | field da doc duoc du lieu, khong phai nut click |

### 3.2. Rule su dung mau

- `Blue` chi dung cho navigation selector
- `Cyan` dung cho input/select element
- `Green` dung cho node da xac nhan ok
- `Yellow` dung cho node chua co ket qua cuoi
- `Orange` dung cho node co the retry
- `Red` dung cho node loi phai fallback
- `Gray` dung cho node bi khoa/khong active
- `Purple` dung cho detail field da scrape xong

---

## 4. Rule quyet dinh co duoc click tiep hay khong

| Mau/trang thai node | Co duoc click tiep? | Rule |
|---|---|---|
| `Green` | Co | buoc truoc da ok |
| `Yellow` | Chua nen | can cho timeout hoac verify them |
| `Orange` | Co the | chi retry neu trong nguong cho phep |
| `Red` | Khong | phai fallback hoac needs_review |
| `Gray` | Khong | node khong kha dung |
| `Blue` | Co | node dieu huong co the click |
| `Cyan` | Co | co the fill/chon |
| `Purple` | Khong phai click | day la node doc du lieu |

Rule ngan:

```text
Green = di tiep
Yellow = cho
Orange = retry co kiem soat
Red = dung va fallback
```

---

## 5. Rule dat status cho node

Moi node trong cay nen co:

- `node_id`
- `node_type`
- `label`
- `ui_function`
- `color`
- `status`
- `can_continue`
- `retryable`

Mau JSON:

```json
{
  "node_id": "business_tab",
  "node_type": "navigation_selector",
  "label": "Doanh nghiệp",
  "ui_function": "dieu_huong_sang_module_doanh_nghiep",
  "color": "blue",
  "status": "ready",
  "can_continue": true,
  "retryable": true
}
```

---

## 6. Rule mapping node type -> mau mac dinh

| Node type | Mau mac dinh |
|---|---|
| `navigation_selector` | `Blue` |
| `input_element` | `Cyan` |
| `select_element` | `Cyan` |
| `action_button` | `Blue` truoc click, `Green` sau click thanh cong |
| `result_row` | `Green` neu tim thay, `Gray` neu rong |
| `detail_field` | `Purple` neu doc duoc |
| `status_badge` | theo trang thai business, nhung trong tree automation co the danh `Purple` |
| `error_node` | `Red` |

---

## 7. Vi du tren snapshot landing page

```text
ROOT: Landing page sau login [Green]
|
|-- BRANCH: Navigation top bar [Green]
|   |-- LEAF: "Danh sách hồ sơ xử lý" [Blue/Green]
|   |-- LEAF: "Doanh nghiệp" [Blue]
|   `-- LEAF: "Cá nhân" [Blue]
|
`-- BRANCH: Search form danh sách hồ sơ [Yellow]
    |-- LEAF: input "Tên cá nhân/doanh nghiệp" [Cyan]
    |-- LEAF: input "Mã số cá nhân/doanh nghiệp" [Cyan]
    |-- LEAF: input "Mã số nội bộ" [Cyan]
    |-- LEAF: select "Loại hình doanh nghiệp" [Cyan]
    |-- LEAF: select "Loại xử lý" [Cyan]
    |-- LEAF: select "Trạng thái xử lý" [Cyan]
    `-- LEAF: button "Tìm kiếm" [Blue]
```

Neu click `Doanh nghiệp` thanh cong:

```text
LEAF: "Doanh nghiệp" [Green]
```

Neu click that bai:

```text
LEAF: "Doanh nghiệp" [Red]
```

Neu click loi nhung co the thu lai:

```text
LEAF: "Doanh nghiệp" [Orange]
```

---

## 8. Rule cho trace log va monitor

Monitor/Tkinter hoac log JSON nen doc theo logic mau nay:

| Status runtime | Mau hien thi |
|---|---|
| `ready` | `Blue` hoac `Cyan` |
| `running` | `Yellow` |
| `success` | `Green` |
| `retrying` | `Orange` |
| `failed` | `Red` |

---

## 9. Rule dien giai khi user noi thao tac click

Tu nay, neu user noi:

```text
click vao Doanh nghiep
```

thi ngoai viec gan `selector` va `element`, assistant con phai gan vao cay UI:

```text
ROOT: man hinh hien tai
BRANCH: khu vuc dieu huong hoac khu vuc nghiep vu
LEAF: node Doanh nghiep
```

Mau dien giai:

```text
Action: click
ROOT: Landing page sau login
BRANCH: Navigation top bar
LEAF: Doanh nghiep
Node type: navigation_selector
Color truoc click: Blue
Color sau click thanh cong: Green
Checkpoint du kien: business_module_opened
```

Rule nay giup:

- user khong ranh code van biet dang thao tac vao node nao
- khi selector thay doi, van giu nguyen duoc nghia ROOT/BRANCH/LEAF
- BOT COLLECTOR biet node nao dang loi, node nao cho, node nao da thanh cong
| `disabled` | `Gray` |
| `read_only_success` | `Purple` |

Rule bo sung:

- moi node doi mau phai co trace log di kem
- `Green` phai co log success
- `Yellow` phai co log waiting/loading
- `Orange` phai co log retry intent hoac retry result
- `Red` phai co log loi + fallback context

---

## 9. Rule fallback theo mau

| Mau | Hanh dong |
|---|---|
| `Green` | cho phep sang node tiep theo |
| `Yellow` | wait them / timeout / check loading |
| `Orange` | retry co limit |
| `Red` | chup screenshot + html + log loi + `needs_review` neu can |
| `Gray` | bo qua hoac doi dieu kien |
| `Purple` | ghi data vao Supabase, khong click tiep tren node nay |

---

## 10. Rule cho user khi phan tich snapshot

Mau phan tich:

```text
ROOT: ten man hinh [mau]
BRANCH: ten nhom chuc nang [mau]
LEAF: selector/element/action [mau]
```

Va phai tra loi du 4 cau:

1. Node nay la `ROOT`, `BRANCH` hay `LEAF`?
2. Node nay thuoc loai UI nao?
3. Chuc nang cua node nay la gi?
4. Mau hien tai cua no la gi?
5. Co duoc click/fill/di tiep khong?

---

## 11. Root - Branch - Leaf mau tong quat

```text
ROOT [Green] = man hinh da vao duoc
|
|-- BRANCH [Green] = nhom UI da san sang
|   |-- LEAF [Blue] = navigation co the click
|   |-- LEAF [Cyan] = input co the dien
|   |-- LEAF [Purple] = field da doc duoc
|   |-- LEAF [Yellow] = dang cho
|   |-- LEAF [Orange] = co the retry
|   `-- LEAF [Red] = loi, dung lai
```

## 12. Ket luan

Rule bat buoc tu nay:

```text
1. Moi man hinh portal nen duoc mo hinh hoa bang ROOT -> BRANCH -> LEAF.
2. Moi node nen co mau trang thai.
3. Moi node nen co mo ta chuc nang (`ui_function`).
4. Mau node quyet dinh co duoc click tiep hay khong.
5. Green = di tiep, Yellow = cho, Orange = retry, Red = fallback.
```
