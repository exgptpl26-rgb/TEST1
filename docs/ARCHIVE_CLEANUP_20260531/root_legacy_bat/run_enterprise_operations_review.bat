@echo off
chcp 65001 >nul
title Business Violation System - Enterprise Operations Review

set "VENV_DIR=venv"
set "PYTHON_PATH=%VENV_DIR%\Scripts\python.exe"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao venv. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - OPERATIONS REVIEW
echo ==============================================
echo.
echo [INFO] Lane nay doc bang dieu hanh doanh nghiep, nhom hanh vi, va hang doi chinh sach.
echo [INFO] Config user-facing: config\operations\operations_user_config.json
echo [INFO] Enter de dung default trong config.
echo.

set /p USER_PRIORITY=Nhap priority filter [Enter = config default]:
set /p USER_LANE=Nhap policy lane filter [Enter = all/config default]:
set /p USER_MA_SO_DN=Nhap ma_so_dn filter [Enter = all]:
set /p USER_LIMIT=Nhap row limit [Enter = config default]:
set /p USER_FORMAT=Nhap output format text/json [Enter = config default]:

set "ARGS="
if not "%USER_PRIORITY%"=="" set "ARGS=%ARGS% --priority %USER_PRIORITY%"
if not "%USER_LANE%"=="" set "ARGS=%ARGS% --lane %USER_LANE%"
if not "%USER_MA_SO_DN%"=="" set "ARGS=%ARGS% --ma-so-dn %USER_MA_SO_DN%"
if not "%USER_LIMIT%"=="" set "ARGS=%ARGS% --limit %USER_LIMIT%"
if not "%USER_FORMAT%"=="" set "ARGS=%ARGS% --format %USER_FORMAT%"

echo.
"%PYTHON_PATH%" review_enterprise_operations.py %ARGS%

pause
