@echo off
chcp 65001 >nul
title Business Violation System - Validate Master Workbook Quality
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   VALIDATE MASTER WORKBOOK QUALITY
echo ==============================================
echo.
echo [INFO] Kiem tra workbook nhu file control + data mart sach.
echo [INFO] Bao cao nam trong runtime\master_workbook_quality.
echo.

"%PYTHON_PATH%" validate_master_workbook_quality.py

pause
