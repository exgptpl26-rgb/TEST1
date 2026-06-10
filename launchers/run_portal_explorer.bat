@echo off
chcp 65001 >nul
title Business Violation System - Portal UI Explorer
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - PORTAL EXPLORER
echo ==============================================
echo.

"%PYTHON_PATH%" portal_ui_explorer.py --keep-open-seconds 10

pause
