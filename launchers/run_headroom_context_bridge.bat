@echo off
chcp 65001 >nul
title Business Violation System - Headroom Bridge
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - HEADROOM
echo ==============================================
echo.
echo 1. Xem trang thai Headroom
echo 2. Tao core context pack mac dinh
echo 3. Tao full-read context pack
echo 4. Headroom wrap codex
echo 5. Headroom wrap claude
echo 0. Thoat
echo.
set /p "CHOICE=Chon so [Enter = 1]: "
if "%CHOICE%"=="" set "CHOICE=1"

if "%CHOICE%"=="1" (
    "%PYTHON_PATH%" headroom_context_bridge.py --mode status
    pause
    exit /b %errorlevel%
)
if "%CHOICE%"=="2" (
    "%PYTHON_PATH%" headroom_context_bridge.py --mode pack
    pause
    exit /b %errorlevel%
)
if "%CHOICE%"=="3" (
    "%PYTHON_PATH%" headroom_context_bridge.py --mode pack-full
    pause
    exit /b %errorlevel%
)
if "%CHOICE%"=="4" (
    "%PYTHON_PATH%" headroom_context_bridge.py --mode wrap --agent codex
    pause
    exit /b %errorlevel%
)
if "%CHOICE%"=="5" (
    "%PYTHON_PATH%" headroom_context_bridge.py --mode wrap --agent claude
    pause
    exit /b %errorlevel%
)

exit /b 0
