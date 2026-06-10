@echo off
chcp 65001 >nul
title Business Violation System - Portal Submit Queue
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

set "INPUT_PATH=data\INPUT_USER\00_MASTER_WORKFLOW\00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx"
set "DEFAULT_GOVERNANCE_STATUS=draft"
set "SHEET_NAME=INPUT_QUEUE"
set "OPTION_GATE_MODE=sanitize"

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - SUBMIT QUEUE
echo ==============================================
echo.
echo [INFO] Queue Phase 2 action vao SQLite, chua live submit portal.
echo [INFO] Mac dinh input: %INPUT_PATH%
echo [INFO] Mac dinh sheet: %SHEET_NAME%
echo [INFO] Mac dinh governance_status: %DEFAULT_GOVERNANCE_STATUS%
echo [INFO] User-friendly mode: co the nhap hs_phase_code + hs_lane_code + hs_business_code thay cho action_type.
echo [INFO] Vi du: P2 + ADD + WR, P2 + DEL + VIO, P2 + ADD + REVO, P2 + STAT + LOCK.
echo [INFO] Rule: draft/review truoc, sau do moi approval/submit.
echo [INFO] Rule WR/VIO/REVO: phai review du 3 nhom so dem current/after va chi duoc verified khi cong thuc +/-1 khop.
echo [INFO] OPTION_VARIANT_FIELD_GATE (ADD_WR): sanitize field khong hop option theo mac dinh.
echo [INFO] Upload semantics: evidence_upload_mode = upload_initial (tai lan dau) hoac add_file (them file).
echo [INFO] Moi file evidence se co trace step success/fail trong SQLite log/checkpoint.
echo [INFO] Upload chinh xac theo tung co quan: dung evidence_files_by_row (VD ATTACH_1792=>file1^|file2 ;; ATTACH_1794=>file3).
echo.

set /p USER_INPUT_PATH=Nhap duong dan input [Enter = mac dinh]:
if not "%USER_INPUT_PATH%"=="" set "INPUT_PATH=%USER_INPUT_PATH%"

set /p USER_SHEET_NAME=Nhap ten sheet [Enter = INPUT_QUEUE]:
if not "%USER_SHEET_NAME%"=="" set "SHEET_NAME=%USER_SHEET_NAME%"

set /p USER_GOVERNANCE_STATUS=Nhap governance_status [Enter = draft]:
if not "%USER_GOVERNANCE_STATUS%"=="" set "DEFAULT_GOVERNANCE_STATUS=%USER_GOVERNANCE_STATUS%"

set /p USER_OPTION_GATE=Nhap option gate mode [off/sanitize/strict, Enter = sanitize]:
if not "%USER_OPTION_GATE%"=="" set "OPTION_GATE_MODE=%USER_OPTION_GATE%"

set "BATCH_SIZE=0"
set /p USER_BATCH_SIZE=Nhap so luong row pending muon chay [Enter = tat ca pending, vi du 50/100]:
if not "%USER_BATCH_SIZE%"=="" set "BATCH_SIZE=%USER_BATCH_SIZE%"

set "BATCH_SCOPE=pending"
set /p USER_BATCH_SCOPE=Nhap batch scope [pending/all, Enter = pending]:
if not "%USER_BATCH_SCOPE%"=="" set "BATCH_SCOPE=%USER_BATCH_SCOPE%"

echo.
"%PYTHON_PATH%" portal_submit_queue.py --input "%INPUT_PATH%" --sheet-name "%SHEET_NAME%" --default-governance-status "%DEFAULT_GOVERNANCE_STATUS%" --option-gate-mode "%OPTION_GATE_MODE%" --batch-size "%BATCH_SIZE%" --batch-scope "%BATCH_SCOPE%"

pause
