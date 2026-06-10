@echo off
chcp 65001 >nul
title Business Violation System - SQLite Review
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - SQLITE REVIEW
echo ==============================================
echo.

"%PYTHON_PATH%" review_sqlite.py --limit 10

pause
