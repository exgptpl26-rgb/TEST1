# Output Config

Thu muc nay cau hinh noi luu file sinh ra tu portal va export.

## File Chinh

```text
config/output/output_user_config.json
```

## Rule

- `paths.portal_output_root`: thu muc goc thong nhat cho file sinh ra tu tool.
- `paths.runtime_root`: thu muc goc cho log/checkpoint/runtime artifacts cua worker.
- `paths.worker_input_dir`: thu muc sinh CSV dau vao worker khi user nhap MSDN tu file/clipboard/paste.
- `paths.debug_profile_dir`: profile Chrome/Chromium dung cho debug/live bot view.
- `paths.export_menu_path`: duong dan menu export user-facing.
- `phase_folders.P1_SCRAPE`: file scrape/export current-state.
- `phase_folders.P2_SAVE_PRINT`: file sau buoc luu thong tin va in du thao.
- `phase_folders.P3_SUBMIT_APPROVAL`: file phieu trinh lanh dao va ket qua trinh that.
- Folder doanh nghiep dung format ASCII-safe:

```text
MSDN_TEN_CONG_TY_TEN_VIET_TAT
```

Neu chua lay duoc ten doanh nghiep, tool fallback:

```text
MSDN_UNKNOWN_COMPANY_NO_SHORT_NAME
```

Khong sua file template neu khong can. User nen sua `output_user_config.json`.

## Current Path Config

```json
{
  "paths": {
    "portal_output_root": "portal_outputs",
    "runtime_root": "runtime",
    "worker_input_dir": "data/INPUT_USER/WORKER_INPUTS",
    "debug_profile_dir": "runtime/portal_chromium_profile",
    "export_menu_path": "export_files/run_export_files.bat"
  }
}
```

Rule:

- Neu user muon doi noi tool sinh file/log, sua `config/output/output_user_config.json` truoc.
- Khong hard-code them folder output moi trong `.bat` neu co the doc tu config nay.
- Runtime log co the de local; user-facing export/report van di qua config export rieng.
