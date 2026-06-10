# Run Folder Index

Folder nay la noi user mo launcher chinh. Moi file `.bat` trong day la wrapper
goi ve file thuc thi trong `launchers/`.

| File | Mo ta |
|---|---|
| [cleanup.bat](cleanup.bat) | Cleanup generated artifacts / temp files. |
| [cleanup_portal_sessions.bat](cleanup_portal_sessions.bat) | Close/cleanup portal sessions. |
| [open_portal_browser.bat](open_portal_browser.bat) | Open the portal browser session. |
| [quality.bat](quality.bat) | Run quality checks / lint-style checks. |
| [run.bat](run.bat) | Run the API server / default project runtime. |
| [run_collector_review.bat](run_collector_review.bat) | Run collector review flow. |
| [run_import_msdn_to_master_workbook.bat](run_import_msdn_to_master_workbook.bat) | Import MSDN batch into master workbook. |
| [run_monitor.bat](run_monitor.bat) | Run dashboard/monitor process. |
| [run_phase_excel_dispatcher.bat](run_phase_excel_dispatcher.bat) | Dispatcher workbook runner. |
| [run_phase_intake_flow.bat](run_phase_intake_flow.bat) | Phase intake flow: scrape + route + review. |
| [run_phase_step3_to_p2_bridge.bat](run_phase_step3_to_p2_bridge.bat) | Bridge Step 3 output into P2 queue. |
| [run_portal_bulk_lookup.bat](run_portal_bulk_lookup.bat) | Bulk lookup portal worker. |
| [run_portal_explorer.bat](run_portal_explorer.bat) | Portal explorer / UI probing helper. |
| [run_portal_open_add_wr_mapper.bat](run_portal_open_add_wr_mapper.bat) | Open ADD_WR mapping helper. |
| [run_portal_print_draft_worker.bat](run_portal_print_draft_worker.bat) | Print draft / PDF generation worker. |
| [run_portal_scrape_only.bat](run_portal_scrape_only.bat) | Scrape-only portal run. |
| [run_portal_small_lookup.bat](run_portal_small_lookup.bat) | Small lookup helper for quick tests. |
| [run_portal_submit_add_queue.bat](run_portal_submit_add_queue.bat) | Queue ADD actions. |
| [run_portal_submit_add_worker.bat](run_portal_submit_add_worker.bat) | Run ADD submit worker. |
| [run_portal_submit_add_wr_controlled_verify.bat](run_portal_submit_add_wr_controlled_verify.bat) | Controlled verify for ADD_WR. |
| [run_portal_submit_approval_worker.bat](run_portal_submit_approval_worker.bat) | Approval/leader submit worker. |
| [run_portal_submit_mixed_bhs_queue.bat](run_portal_submit_mixed_bhs_queue.bat) | Mixed BHS submit queue. |
| [run_portal_submit_queue.bat](run_portal_submit_queue.bat) | Queue submit actions with batch limit/resume. |
| [run_portal_submit_remove_queue.bat](run_portal_submit_remove_queue.bat) | Queue DEL actions. |
| [run_portal_submit_review_update.bat](run_portal_submit_review_update.bat) | Review/update submit queue items. |
| [run_portal_worker.bat](run_portal_worker.bat) | General portal worker. |
| [run_project_user.bat](run_project_user.bat) | Launcher menu for non-technical users. |
| [run_sqlite_backup.bat](run_sqlite_backup.bat) | Backup SQLite database. |
| [run_sqlite_review.bat](run_sqlite_review.bat) | Review SQLite data / status. |
| [run_sqlite_sync_from_runtime.bat](run_sqlite_sync_from_runtime.bat) | Sync runtime changes back to SQLite. |
| [run_sync_vio_revo_followup.bat](run_sync_vio_revo_followup.bat) | Generate VIO -> REVO follow-up queue. |
| [run_validate_master_workbook_quality.bat](run_validate_master_workbook_quality.bat) | Validate workbook quality for reporting. |
| [setup.bat](setup.bat) | Standard setup for the project environment. |
| [setup_portable.bat](setup_portable.bat) | Portable setup: create venv, install packages, init config. |
| [build_portable_bundle.bat](build_portable_bundle.bat) | Build a portable project bundle. |
| [run_enterprise_decision_card.bat](run_enterprise_decision_card.bat) | Review a single enterprise decision card. |
| [run_enterprise_operations_review.bat](run_enterprise_operations_review.bat) | Review enterprise operations queue. |
| [run_upload_intake_tool.bat](run_upload_intake_tool.bat) | Upload/select intake files into the intake folder. |

Mo file `run_project_user.bat` de vao menu tong.
