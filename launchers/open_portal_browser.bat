@echo off
chcp 65001 >nul
title Business Violation System - Portal Browser
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - PORTAL BROWSER
echo ==============================================
echo.
echo Opening portal login orchestrator...
echo Fallback order: auto -^> semi -^> manual
echo Browser kind and timeouts are loaded from config\portal.env
echo.

"%PYTHON_PATH%" open_portal_browser.py
pause
