# Input User Config

Thu muc nay cau hinh noi user dien Excel/CSV/JSON dau vao.

File user sua:

```text
config/input/input_user_config.json
```

Mac dinh:

```text
data/INPUT_USER
```

Y nghia:

- `input_user_root`: thu muc input lam viec chinh cua user.
- `external_input_root`: neu user muon tool doc/tao input tu duong dan khac.
- `phase_folders`: chia folder theo phase de tranh roi.
- `master_workbook.file_name`: workbook tong de dieu khien P1/P2/P3.

Rule:

- User uu tien thao tac trong `data/INPUT_USER`.
- `data/input` la legacy/reference, khong phai noi thao tac chinh sau rule nay.
- Tool co the doc input tu duong dan ngoai neu user dien `external_input_root`.
