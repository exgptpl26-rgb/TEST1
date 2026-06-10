@echo off
chcp 65001 >nul
title Business Violation System - Build Portable Bundle

set "VENV_DIR=venv"
set "PYTHON_PATH=%VENV_DIR%\Scripts\python.exe"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao venv. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUILD PORTABLE BUNDLE
echo ==============================================
echo.
echo [RULE] Script se backup SQLite truoc khi dong goi.
echo [RULE] Secret that trong config\*.env se KHONG duoc dua vao bundle.
echo [RULE] Bundle mac dinh co kem live SQLite DB + portable seed backup.
echo.

set /p WITHOUT_DB=Bo live SQLite DB khoi bundle? (y/N): 

if /I "%WITHOUT_DB%"=="Y" (
    "%PYTHON_PATH%" build_portable_bundle.py --without-sqlite-db
) else (
    "%PYTHON_PATH%" build_portable_bundle.py
)

pause
