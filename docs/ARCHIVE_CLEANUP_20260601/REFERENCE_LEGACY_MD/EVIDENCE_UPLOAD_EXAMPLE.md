---
job_name: Portal evidence upload example
source_type: manual
---

# Flow upload PDF evidence vao portal

Chay:

```cmd
python workflow_runner.py EVIDENCE_UPLOAD_EXAMPLE.md --dry-run
python workflow_runner.py EVIDENCE_UPLOAD_EXAMPLE.md --commit
run_portal_worker.bat
```

| ma_so_dn | ten_dn | ma_vi_pham | tieu_de | muc_do | mo_ta | action_type | evidence_files | payload_note |
|---|---|---|---|---|---|---|---|---|
| DN-EVID-001 | Cong ty Upload PDF Mau | VP-UP-001 | Upload ho so PDF de nop portal | high | Mo phong phase upload chung tu PDF vao portal worker | add_violation_notice | evidence/sample_notice.pdf | Yeu cau upload file PDF truoc khi xac nhan ket qua |
