@echo off
chcp 65001 >nul
title Business Violation System - Import MSDN To Master Workbook
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - IMPORT MSDN
echo ==============================================
echo.
echo Nguon dau vao ho tro:
echo - txt / md / csv / json / xlsx
echo - clipboard
echo - dan truc tiep vao console
echo.
echo Output:
echo - tu dong them row khoi tao P1_SCRAPE vao sheet 01_QUEUE
echo - chi can MSDN de hinh thanh workflow ban dau
echo.

set /p INPUT_SOURCE=Nhap duong dan file nguon [Enter = clipboard/paste mode]:
echo Che do trung MSDN:
echo - input   : mac dinh, chi bo trung trong batch vua nhap
echo - workbook: bo qua MSDN da co P1_SCRAPE trong workbook
echo - append  : luon them row moi
set /p DUP_MODE=Che do trung MSDN [Enter = input]:
if "%DUP_MODE%"=="" set "DUP_MODE=input"

echo.
if not "%INPUT_SOURCE%"=="" (
    "%PYTHON_PATH%" import_msdn_to_master_workbook.py --source "%INPUT_SOURCE%" --duplicate-mode "%DUP_MODE%"
) else (
    set /p INPUT_MODE=Nhap 1 de doc clipboard, 2 de dan text truc tiep [Enter = 1]:
    if "%INPUT_MODE%"=="" set "INPUT_MODE=1"
    if "%INPUT_MODE%"=="2" (
        "%PYTHON_PATH%" import_msdn_to_master_workbook.py --duplicate-mode "%DUP_MODE%"
    ) else (
        "%PYTHON_PATH%" import_msdn_to_master_workbook.py --clipboard --duplicate-mode "%DUP_MODE%"
    )
)

pause
