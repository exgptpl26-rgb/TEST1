@echo off
chcp 65001 >nul
title Business Violation System - Enterprise Decision Card

set "VENV_DIR=venv"
set "PYTHON_PATH=%VENV_DIR%\Scripts\python.exe"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao venv. Chay setup.bat truoc.
    pause
    exit /b 1
)

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - DECISION CARD
echo ==============================================
echo.
echo [INFO] Lane nay dung de review 1 doanh nghiep truoc khi vao Phase 2 queue.
echo [INFO] Output = current state + policy + target rows + history + action matrix.
echo.

set /p USER_MA_SO_DN=Nhap ma so doanh nghiep:
if "%USER_MA_SO_DN%"=="" (
    echo [LOI] Bat buoc nhap ma so doanh nghiep.
    pause
    exit /b 1
)

set /p USER_HISTORY_LIMIT=Nhap history limit [Enter = 8]:
set /p USER_FORMAT=Nhap output format text/json [Enter = text]:

set "ARGS=--ma-so-dn %USER_MA_SO_DN%"
if not "%USER_HISTORY_LIMIT%"=="" set "ARGS=%ARGS% --history-limit %USER_HISTORY_LIMIT%"
if not "%USER_FORMAT%"=="" set "ARGS=%ARGS% --format %USER_FORMAT%"

echo.
"%PYTHON_PATH%" review_enterprise_decision_card.py %ARGS%

pause
