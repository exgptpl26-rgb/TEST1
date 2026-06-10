@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Business Violation System - Setup

cd /d "%~dp0\.."
for /f "usebackq tokens=1,* delims==" %%A in ("config\launcher_version.env") do set "%%A=%%B"
call "%~dp0resolve_local_runtime.bat"

set "CONFIG_DIR=config"
set "SQLITE_ENV=%CONFIG_DIR%\sqlite.env"
set "PORTAL_ENV=%CONFIG_DIR%\portal.env"
set "DB_ENV=%CONFIG_DIR%\database.env"
set "PRIVATE_SECRETS_ENV=%CONFIG_DIR%\private.secrets.env"
set "SQLITE_TEMPLATE=%CONFIG_DIR%\sqlite.template.env"
set "PORTAL_TEMPLATE=%CONFIG_DIR%\portal.template.env"
set "DB_TEMPLATE=%CONFIG_DIR%\database.template.env"
set "PRIVATE_SECRETS_TEMPLATE=%CONFIG_DIR%\private.secrets.template.env"
set "CONFIG_GUIDE=%CONFIG_DIR%\CONFIG_GUIDE.md"

echo ==============================================
echo   BUSINESS VIOLATION SYSTEM - SETUP
echo ==============================================
echo.
echo Muc dich:
echo - Tao local venv ngoai OneDrive
echo - Cai Python packages + Playwright Chromium
echo - Tao file config tu template neu chua co
echo - Kiem tra SQLite/schema de project chay duoc tren may nay
echo - Tu chua tren may moi: thieu thi cai, co roi thi dung lai
echo.

set "BOOTSTRAP_MODE="
py -3 --version >nul 2>&1
if %errorlevel% equ 0 set "BOOTSTRAP_MODE=py"
if not defined BOOTSTRAP_MODE (
    python --version >nul 2>&1
    if %errorlevel% equ 0 set "BOOTSTRAP_MODE=python"
)
if not defined BOOTSTRAP_MODE (
    echo [LOI] Python chua duoc cai dat hoac chua co trong PATH.
    echo [NEXT] Cai Python tu https://www.python.org/downloads/ va tick "Add Python to PATH".
    pause
    exit /b 1
)

echo [1/6] Python version
if /I "%BOOTSTRAP_MODE%"=="py" (
    py -3 --version
) else (
    python --version
)

echo.
echo [2/6] Tao local virtual environment...
echo [INFO] Runtime local root: %LOCAL_RUNTIME_ROOT%
echo [INFO] Local venv: %LOCAL_VENV_DIR%
if not exist "%LOCAL_RUNTIME_ROOT%" mkdir "%LOCAL_RUNTIME_ROOT%" >nul 2>&1
if not exist "%LOCAL_PIP_CACHE_DIR%" mkdir "%LOCAL_PIP_CACHE_DIR%" >nul 2>&1
if not exist "%LOCAL_PLAYWRIGHT_BROWSERS_DIR%" mkdir "%LOCAL_PLAYWRIGHT_BROWSERS_DIR%" >nul 2>&1
if exist "%PYTHON_PATH%" (
    echo [OK] Local venv da ton tai.
) else (
    if /I "%BOOTSTRAP_MODE%"=="py" (
        py -3 -m venv "%LOCAL_VENV_DIR%"
    ) else (
        python -m venv "%LOCAL_VENV_DIR%"
    )
    if %errorlevel% neq 0 (
        echo [LOI] Tao local venv that bai.
        pause
        exit /b 1
    )
    echo [OK] Da tao local venv.
)

echo.
echo [3/6] Cai Python packages...
"%PYTHON_PATH%" -m pip install --upgrade pip
if %errorlevel% neq 0 (
    echo [LOI] Nang cap pip that bai.
    pause
    exit /b 1
)
"%PYTHON_PATH%" -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [LOI] Cai packages that bai.
    pause
    exit /b 1
)

echo.
echo [4/6] Cai Playwright Chromium...
set "PLAYWRIGHT_BROWSERS_PATH=%LOCAL_PLAYWRIGHT_BROWSERS_DIR%"
"%PYTHON_PATH%" -m playwright install chromium
if %errorlevel% neq 0 (
    echo [LOI] Cai Playwright Chromium that bai.
    pause
    exit /b 1
)

echo.
echo [5/6] Tao file config tu template neu chua co...
if not exist "%SQLITE_ENV%" (
    copy /Y "%SQLITE_TEMPLATE%" "%SQLITE_ENV%" >nul
    echo [OK] Da tao %SQLITE_ENV%
)
if not exist "%PORTAL_ENV%" (
    copy /Y "%PORTAL_TEMPLATE%" "%PORTAL_ENV%" >nul
    echo [OK] Da tao %PORTAL_ENV%
)
if not exist "%DB_ENV%" (
    copy /Y "%DB_TEMPLATE%" "%DB_ENV%" >nul
    echo [OK] Da tao %DB_ENV%
)
if not exist "%PRIVATE_SECRETS_ENV%" (
    copy /Y "%PRIVATE_SECRETS_TEMPLATE%" "%PRIVATE_SECRETS_ENV%" >nul
    echo [OK] Da tao %PRIVATE_SECRETS_ENV%
)

echo.
echo [6/6] Kiem tra SQLite va schema...
"%PYTHON_PATH%" check_sqlite_connection.py --init-schema
if %errorlevel% neq 0 (
    echo [LOI] Khoi tao/kiem tra SQLite that bai.
    pause
    exit /b 1
)

echo.
echo ==============================================
echo   SETUP HOAN TAT
echo ==============================================
echo.
echo [NEXT] Kiem tra/cap nhat neu can:
echo    - config\sqlite.env
echo    - config\portal.env
echo    - config\database.env
echo [LOCAL] Local runtime root: %LOCAL_RUNTIME_ROOT%
echo [LOCAL] Local venv python: %PYTHON_PATH%
echo [GUIDE] %CONFIG_GUIDE%
echo [RUN]   data\INPUT_USER\%CONTROL_CENTER_BAT%
echo.
set "INSTALL_HEADROOM="
set /p "INSTALL_HEADROOM=Co cai them Headroom cho lane context/handoff khong? [y/N]: "
if /I "%INSTALL_HEADROOM%"=="Y" goto install_headroom
if /I "%INSTALL_HEADROOM%"=="YES" goto install_headroom
goto setup_done

:install_headroom
echo.
echo [OPTIONAL] Cai Headroom...
"%PYTHON_PATH%" -m pip install -r requirements-headroom.txt
if %errorlevel% neq 0 (
    echo [WARN] Cai Headroom that bai. Project core van co the chay binh thuong.
    echo [NEXT] Thu lai sau bang: "%PYTHON_PATH%" -m pip install -r requirements-headroom.txt
    pause
    exit /b 1
)
echo [OK] Da cai Headroom.

:setup_done
pause
endlocal
