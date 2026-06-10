@echo off
chcp 65001 >nul
title Business Violation System - Monitor
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if exist "%PYTHON_PATH%" (
    set "PYTHON_CMD=%PYTHON_PATH%"
) else (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - MONITOR
echo ==============================================
echo.
echo Opening Tkinter dashboard...
echo.

"%PYTHON_CMD%" monitor_dashboard.py

pause
