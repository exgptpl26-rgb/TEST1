@echo off
chcp 65001 >nul
title Business Violation System - Portal Session Cleanup
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
  echo [ERROR] Missing local runtime. Run setup.bat first.
  pause
  exit /b 1
)

echo Liet ke browser/worker portal do project mo...
call "%PYTHON_PATH%" cleanup_portal_sessions.py
echo.
set /p CONFIRM=Nhap YES de dong tat ca session portal cua project, Enter de huy: 
if /I not "%CONFIRM%"=="YES" (
  echo Da huy. Khong dong session nao.
  pause
  exit /b 0
)

call "%PYTHON_PATH%" cleanup_portal_sessions.py --kill
pause
