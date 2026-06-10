@echo off
setlocal EnableExtensions
chcp 65001 >nul
for /f "usebackq tokens=1,* delims==" %%A in ("config\launcher_version.env") do set "%%A=%%B"
title Business Violation System - Worker P1 Lookup

cd /d "%~dp0\.."
call "%~dp0resolve_local_runtime.bat"

set "ROOT_DIR=%CD%\"
set "WORKER_DEFAULT_INPUT=%ROOT_DIR%data\input\bulk_lookup_1000.csv"
set "WORKER_INPUT_DIR=%ROOT_DIR%data\INPUT_USER\WORKER_INPUTS"
set "RUNTIME_ROOT=%ROOT_DIR%runtime"
set "WORKER_LAST_INPUT_FILE=%RUNTIME_ROOT%\last_worker_input_path.txt"

if not exist "%PYTHON_PATH%" (
  echo [LOI] Chua co local Python runtime:
  echo %PYTHON_PATH%
  echo Hay mo data\INPUT_USER\%CONTROL_CENTER_BAT% de setup tu dong truoc.
  pause
  exit /b 1
)

for /f "usebackq delims=" %%L in (`"%PYTHON_PATH%" print_start_project_paths.py`) do %%L

cls
echo ================================================================
echo   WORKER MAC DINH - P1 BULK LOOKUP / SCRAPE
echo ================================================================
echo.
echo Muc dich:
echo - Nhap MSDN bang nhieu cach, tao input CSV gon cho worker.
echo - Worker search portal, scrape Bia Ho So, ghi ket qua vao SQLite/runtime.
echo - Sau khi chay xong, xem ket qua bang SQLite Review hoac P3 Export.
echo.
echo Cach nhap MSDN:
echo   [Enter] Clipboard ^(khuyen nghi: copy cot/dong MSDN tu Excel truoc^)
echo   [1] Clipboard ^(copy danh sach MSDN tu Excel/text truoc khi chon^)
echo   [2] File input ^(.txt/.md/.csv/.json/.xlsx^)
echo   [3] Paste truc tiep nhieu dong ^(ket thuc bang 2 dong rong^)
echo   [4] Dung file mac dinh: %WORKER_DEFAULT_INPUT%
echo   [0] Thoat
echo.
echo Ghi chu:
echo - Clipboard/paste co the la nhieu dong Excel hoac text ngan cach bang dau
echo   phay, cham, hai cham, cham phay, khoang trang...
echo - Tool se tu quet chuoi 10 so hoac 10 so-3 so, vi du 0104958950-001.
echo - Co the dan thang batch MSDN tai chinh dong prompt ben duoi.
echo.
set "WORKER_INPUT_FILE="
set /p "WORKER_INPUT_MODE=Chon cach nhap [Enter = clipboard]: "
if "%WORKER_INPUT_MODE%"=="" set "WORKER_INPUT_MODE=1"
if "%WORKER_INPUT_MODE%"=="0" exit /b 0
if "%WORKER_INPUT_MODE%"=="1" goto worker_input_clipboard
if "%WORKER_INPUT_MODE%"=="2" goto worker_input_file
if "%WORKER_INPUT_MODE%"=="3" goto worker_input_paste
if "%WORKER_INPUT_MODE%"=="4" goto worker_input_default
goto worker_input_inline_text

:worker_input_file
set /p "WORKER_SOURCE=Dan duong dan file input: "
if "%WORKER_SOURCE%"=="" (
  echo [LOI] Chua nhap file input.
  pause
  exit /b 2
)
"%PYTHON_PATH%" prepare_worker_msdn_input.py --source "%WORKER_SOURCE%" --path-file "%WORKER_LAST_INPUT_FILE%"
if errorlevel 1 goto fail
call :load_worker_input_path || goto fail
goto worker_run_options

:worker_input_clipboard
"%PYTHON_PATH%" prepare_worker_msdn_input.py --clipboard --path-file "%WORKER_LAST_INPUT_FILE%"
if errorlevel 1 goto fail
call :load_worker_input_path || goto fail
goto worker_run_options

:worker_input_paste
"%PYTHON_PATH%" prepare_worker_msdn_input.py --path-file "%WORKER_LAST_INPUT_FILE%"
if errorlevel 1 goto fail
call :load_worker_input_path || goto fail
goto worker_run_options

:worker_input_inline_text
"%PYTHON_PATH%" prepare_worker_msdn_input.py --text "%WORKER_INPUT_MODE%" --path-file "%WORKER_LAST_INPUT_FILE%"
if errorlevel 1 goto fail
call :load_worker_input_path || goto fail
goto worker_run_options

:worker_input_default
set "WORKER_INPUT_FILE=%WORKER_DEFAULT_INPUT%"
if not exist "%WORKER_INPUT_FILE%" (
  echo [LOI] Khong tim thay file mac dinh:
  echo %WORKER_INPUT_FILE%
  pause
  exit /b 2
)
goto worker_run_options

:worker_run_options
if not exist "%WORKER_INPUT_FILE%" (
  echo [LOI] Khong tim thay worker input:
  echo %WORKER_INPUT_FILE%
  pause
  exit /b 2
)
echo.
echo [OK] Worker input: %WORKER_INPUT_FILE%
echo [INFO] Dong bo batch MSDN vao 00_MASTER (skip duplicate)...
"%PYTHON_PATH%" import_msdn_to_master_workbook.py --source "%WORKER_INPUT_FILE%" --duplicate-mode input
if errorlevel 1 goto fail
echo.
set "MAX_ITEMS=1000"
set "MAX_RETRIES=3"
set "DELAY_SECONDS=0.8"
set "PARALLEL_TABS=1"
set /p "USER_MAX_ITEMS=So luong toi da [Enter = 1000]: "
if not "%USER_MAX_ITEMS%"=="" set "MAX_ITEMS=%USER_MAX_ITEMS%"
set /p "USER_MAX_RETRIES=Max retries [Enter = 3]: "
if not "%USER_MAX_RETRIES%"=="" set "MAX_RETRIES=%USER_MAX_RETRIES%"
set /p "USER_DELAY_SECONDS=Delay seconds [Enter = 0.8]: "
if not "%USER_DELAY_SECONDS%"=="" set "DELAY_SECONDS=%USER_DELAY_SECONDS%"
echo Parallel tabs: 1 = an toan, 3 = pilot, 5 = chi khi portal on dinh.
set /p "USER_PARALLEL_TABS=Parallel tabs [Enter = 1]: "
if not "%USER_PARALLEL_TABS%"=="" set "PARALLEL_TABS=%USER_PARALLEL_TABS%"
echo.
echo [INFO] Backup SQLite truoc khi Worker chay...
"%PYTHON_PATH%" backup_sqlite.py --purpose backup
if errorlevel 1 goto fail
echo.
echo [RUN] portal_bulk_lookup_worker.py
"%PYTHON_PATH%" portal_bulk_lookup_worker.py --input "%WORKER_INPUT_FILE%" --max-items "%MAX_ITEMS%" --delay-seconds "%DELAY_SECONDS%" --max-retries "%MAX_RETRIES%" --parallel-tabs "%PARALLEL_TABS%"
if errorlevel 1 goto fail
echo.
echo [INFO] Dong bo ket qua scrape vao 00_MASTER...
"%PYTHON_PATH%" sync_worker_results_to_master_workbook.py
if errorlevel 1 goto fail
echo [INFO] Phuc hoi control-plane workbook + gate P1 scrape...
"%PYTHON_PATH%" restore_master_workbook_control_plane.py
if errorlevel 1 goto fail
echo.
echo [INFO] Review nhanh SQLite sau Worker...
set "PYTHONIOENCODING=utf-8"
"%PYTHON_PATH%" review_sqlite.py --limit 20
pause
exit /b 0

:load_worker_input_path
set "WORKER_INPUT_FILE="
if not exist "%WORKER_LAST_INPUT_FILE%" exit /b 1
set /p "WORKER_INPUT_FILE="<"%WORKER_LAST_INPUT_FILE%"
if "%WORKER_INPUT_FILE%"=="" exit /b 1
exit /b 0

:fail
echo.
echo [LOI] Worker dung lai. Kiem tra output/log trong runtime.
pause
exit /b 1
