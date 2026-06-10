@echo off
chcp 65001 >nul
title Business Violation System - Phase Intake Flow
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

set "INPUT_PATH=data\input\phase_intake_flow_template.csv"
set "MIXED_DECISION_INPUT="
set "DEFAULT_FLOW=auto"
set "P1_SQLITE_WRITE_MODE=append"
set "P1_MAX_ITEMS=1000"
set "P1_DELAY_SECONDS=0.8"
set "P1_MAX_RETRIES=3"
set "P1_PARALLEL_TABS=1"
set "SKIP_SCRAPE_FLAG="
set "SKIP_BACKUP_FLAG="

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - PHASE INTAKE FLOW
echo ==============================================
echo.
echo [INFO] Step 1: Nhap MSDN + phan loai (add/del/info/mixed/auto).
echo [INFO] Step 2: Tu dong scrape P1 + route vao ADD/DEL/INFO/MIXED.
echo [INFO] Step 3: Tao draft P2 de user review.
echo [INFO] Step 4: User review gate truoc queue/submit.
echo [INFO] Step 5: Ghi trace/checkpoint + SQLite checkpoint.
echo [INFO] Mac dinh input: %INPUT_PATH%
echo [INFO] Mixed decision file la tuy chon.
echo.

set /p USER_INPUT_PATH=Nhap duong dan input [Enter = mac dinh]:
if not "%USER_INPUT_PATH%"=="" set "INPUT_PATH=%USER_INPUT_PATH%"

set /p USER_MIXED_INPUT=Nhap mixed decision file [Enter = bo qua]:
if not "%USER_MIXED_INPUT%"=="" set "MIXED_DECISION_INPUT=%USER_MIXED_INPUT%"

set /p USER_DEFAULT_FLOW=Default flow neu row de trong [auto/mixed/info/add/del, Enter = auto]:
if not "%USER_DEFAULT_FLOW%"=="" set "DEFAULT_FLOW=%USER_DEFAULT_FLOW%"

set /p USER_SQLITE_MODE=P1 SQLite write mode [append/current_state, Enter = append]:
if not "%USER_SQLITE_MODE%"=="" set "P1_SQLITE_WRITE_MODE=%USER_SQLITE_MODE%"

set /p USER_MAX_ITEMS=P1 max items [Enter = 1000]:
if not "%USER_MAX_ITEMS%"=="" set "P1_MAX_ITEMS=%USER_MAX_ITEMS%"

set /p USER_DELAY=P1 delay seconds [Enter = 0.8]:
if not "%USER_DELAY%"=="" set "P1_DELAY_SECONDS=%USER_DELAY%"

set /p USER_RETRIES=P1 max retries [Enter = 3]:
if not "%USER_RETRIES%"=="" set "P1_MAX_RETRIES=%USER_RETRIES%"

set /p USER_TABS=P1 parallel tabs [Enter = 1]:
if not "%USER_TABS%"=="" set "P1_PARALLEL_TABS=%USER_TABS%"

set /p USER_SKIP_SCRAPE=Bo qua scrape portal P1? [y/N]:
if /I "%USER_SKIP_SCRAPE%"=="y" set "SKIP_SCRAPE_FLAG=--skip-scrape"

set /p USER_SKIP_BACKUP=Bo qua backup truoc khi chay? [y/N]:
if /I "%USER_SKIP_BACKUP%"=="y" set "SKIP_BACKUP_FLAG=--skip-backup"

echo.
if "%MIXED_DECISION_INPUT%"=="" (
    "%PYTHON_PATH%" phase_intake_flow.py --input "%INPUT_PATH%" --default-flow-if-blank "%DEFAULT_FLOW%" --p1-sqlite-write-mode "%P1_SQLITE_WRITE_MODE%" --p1-max-items "%P1_MAX_ITEMS%" --p1-delay-seconds "%P1_DELAY_SECONDS%" --p1-max-retries "%P1_MAX_RETRIES%" --p1-parallel-tabs "%P1_PARALLEL_TABS%" %SKIP_SCRAPE_FLAG% %SKIP_BACKUP_FLAG%
) else (
    "%PYTHON_PATH%" phase_intake_flow.py --input "%INPUT_PATH%" --mixed-decision-input "%MIXED_DECISION_INPUT%" --default-flow-if-blank "%DEFAULT_FLOW%" --p1-sqlite-write-mode "%P1_SQLITE_WRITE_MODE%" --p1-max-items "%P1_MAX_ITEMS%" --p1-delay-seconds "%P1_DELAY_SECONDS%" --p1-max-retries "%P1_MAX_RETRIES%" --p1-parallel-tabs "%P1_PARALLEL_TABS%" %SKIP_SCRAPE_FLAG% %SKIP_BACKUP_FLAG%
)
if errorlevel 1 goto end

echo.
echo [INFO] Dong bo draft P1.5 vao 00_MASTER...
"%PYTHON_PATH%" sync_phase_intake_draft_to_master_workbook.py
if errorlevel 1 goto end

:end
pause
