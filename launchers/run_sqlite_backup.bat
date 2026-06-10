@echo off
chcp 65001 >nul
title Business Violation System - SQLite Backup
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - SQLITE BACKUP
echo ==============================================
echo.
echo Purpose mac dinh: backup
echo Cac lua chon: backup, migration, operations
set /p PURPOSE=Nhap purpose hoac Enter de dung backup: 

if "%PURPOSE%"=="" set "PURPOSE=backup"

"%PYTHON_PATH%" backup_sqlite.py --purpose "%PURPOSE%"

pause
