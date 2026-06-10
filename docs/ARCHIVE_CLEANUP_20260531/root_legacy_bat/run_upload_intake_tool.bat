@echo off
chcp 65001 >nul
title Business Violation System - Upload Intake Tool

set "VENV_DIR=venv"
set "PYTHON_PATH=%VENV_DIR%\Scripts\python.exe"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao venv. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo =============================================
echo   BUSINESS VIOLATION SYSTEM - UPLOAD INTAKE
echo =============================================
echo.
echo [INFO] Tool nay cho phep chon nhieu file tren may tinh.
echo [INFO] File se duoc copy/move vao data\INTAKE_FOLDER\upload_inbox.
echo [INFO] Tool se doi ten file theo packet_ref + agency_short + so thu tu.
echo [INFO] Sau khi chay xong, tool tao manifest trong data\INTAKE_FOLDER\upload_manifest.
echo [INFO] Batch lon nen doc file tu upload_inbox thay vi doc truc tiep khap PC.
echo.

set "COPY_MODE=copy"
set /p USER_COPY_MODE=Nhap copy_mode [Enter = copy | move]:
if not "%USER_COPY_MODE%"=="" set "COPY_MODE=%USER_COPY_MODE%"

"%PYTHON_PATH%" upload_intake_tool.py --choose-files --copy-mode "%COPY_MODE%"

pause
