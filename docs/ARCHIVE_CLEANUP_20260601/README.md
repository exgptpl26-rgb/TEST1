# Archive Cleanup 20260601

Muc dich:

- Giam be mat repo de user nhin thay lop file core gon hon.
- Doi `docs/REFERENCE_LEGACY_MD` thanh archive sau cleanup 2026-06-01.
- Dua cac script workbook generator/migration/history ra khoi root project.

Noi dung:

- `REFERENCE_LEGACY_MD/`
  - tai lieu cu/reference/legacy
  - khong cap nhat tri thuc moi vao day
- `root_noncore_scripts/`
  - script mot-lan, generator, migration, standardize, optimize, repair lich su
  - khong thuoc lane chay that hieu tai

Rule:

- Neu la tri thuc song: cap nhat `PROJECT_SINGLE_SOURCE_OF_TRUTH.md`
- Neu la runner/worker dang chay that: giu o root project hoac `launchers/`
- Neu la script cleanup/generator lich su da xong vai tro: dua vao archive nay
