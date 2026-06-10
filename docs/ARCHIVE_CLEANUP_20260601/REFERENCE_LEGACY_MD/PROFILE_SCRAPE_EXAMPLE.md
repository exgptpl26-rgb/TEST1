---
job_name: Portal profile scrape example
source_type: manual
---

# Flow scrape profile doanh nghiep tu portal

Chay:

```cmd
python workflow_runner.py PROFILE_SCRAPE_EXAMPLE.md --dry-run
python workflow_runner.py PROFILE_SCRAPE_EXAMPLE.md --commit
run_portal_worker.bat
```

| ma_so_dn | ten_dn | dia_chi | linh_vuc | action_type | ten_viet_tat | loai_hinh | trang_thai_doanh_nghiep | trang_thai_hau_kiem | trang_thai_khoa | ma_so_noi_bo | legal_full_name | legal_id_number | legal_birth_date | legal_gender | legal_address | legal_province |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0302957250 | CONG TY CO PHAN THUONG MAI VAN TAI NHAT HAI DANG | 131 Duong so 8, Khu dan cu Nam Long, Phuong Tan Thuan, Thanh pho Ho Chi Minh, Viet Nam | Van tai | scrape_profile | N.H.D CO | Cong ty co phan | Dang hoat dong | Khong co canh bao/vi pham/thu hoi | Khong | 0003921980 | BUI THI LE THUY | 077180003065 | 1980-10-28 | Nu | 131 Duong so 8, Khu dan cu Nam Long, Phuong Tan Thuan, Thanh pho Ho Chi Minh, Viet Nam | Thanh pho Ho Chi Minh |
