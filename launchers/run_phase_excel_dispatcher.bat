@echo off
chcp 65001 >nul
title Business Violation System - Phase Excel Dispatcher
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

set "INPUT_PATH=data\INPUT_USER\00_MASTER_WORKFLOW\00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx"
set "SHEET_NAME=01_QUEUE"
set "DEFAULT_GOVERNANCE_STATUS=draft"
set "DEFAULT_EXPORT_FORMATS=xlsx"
set "DEFAULT_EXPORT_MODE=append"
set "DEFAULT_P1_PARALLEL_TABS=1"

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - PHASE DISPATCHER
echo ==============================================
echo.
echo [INFO] 1 workbook = co the tron P1 scrape + P2 submit queue + P3 export.
echo [INFO] Dispatcher se route theo hs_phase_code va chay theo thu tu an toan: P1 ^> P2 ^> P3.
echo [INFO] Backup SQLite tu dong chay truoc P1/P2 neu co row can ghi du lieu.
echo [INFO] Mac dinh input: %INPUT_PATH%
echo [INFO] Mac dinh sheet: %SHEET_NAME%
echo.

set /p USER_INPUT_PATH=Nhap duong dan input [Enter = mac dinh]:
if not "%USER_INPUT_PATH%"=="" set "INPUT_PATH=%USER_INPUT_PATH%"

set /p USER_SHEET_NAME=Nhap ten sheet [Enter = INPUT_QUEUE]:
if not "%USER_SHEET_NAME%"=="" set "SHEET_NAME=%USER_SHEET_NAME%"

set /p USER_GOV_STATUS=Nhap default governance_status cho P2 [Enter = draft]:
if not "%USER_GOV_STATUS%"=="" set "DEFAULT_GOVERNANCE_STATUS=%USER_GOV_STATUS%"

set /p USER_EXPORT_FORMATS=Nhap default P3 export formats [Enter = xlsx]:
if not "%USER_EXPORT_FORMATS%"=="" set "DEFAULT_EXPORT_FORMATS=%USER_EXPORT_FORMATS%"

set /p USER_EXPORT_MODE=Nhap default P3 export mode [Enter = append]:
if not "%USER_EXPORT_MODE%"=="" set "DEFAULT_EXPORT_MODE=%USER_EXPORT_MODE%"

set /p USER_P1_TABS=Nhap P1 parallel tabs [Enter = 1]:
if not "%USER_P1_TABS%"=="" set "DEFAULT_P1_PARALLEL_TABS=%USER_P1_TABS%"

echo.
"%PYTHON_PATH%" phase_excel_dispatcher.py --input "%INPUT_PATH%" --sheet-name "%SHEET_NAME%" --default-governance-status "%DEFAULT_GOVERNANCE_STATUS%" --p3-default-formats "%DEFAULT_EXPORT_FORMATS%" --p3-default-export-mode "%DEFAULT_EXPORT_MODE%" --p1-parallel-tabs "%DEFAULT_P1_PARALLEL_TABS%"

pause
