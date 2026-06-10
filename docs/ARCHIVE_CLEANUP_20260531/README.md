# Archive Cleanup 2026-05-31

This folder keeps non-core launcher files moved out of the project root.

Current launcher rule:

- User-facing entrypoint: `START_PROJECT.bat`
- Active technical launchers: `launchers/`
- Archived duplicate wrappers: `run_legacy_duplicate/`
- Archived old root BAT helpers: `root_legacy_bat/`

These files were archived instead of deleted so they can be restored if a legacy handoff needs them.
