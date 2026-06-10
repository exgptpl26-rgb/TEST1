@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Business Violation System - Build Portable Bundle

cd /d "%~dp0"
call "launchers\resolve_local_runtime.bat"

if not exist "%PYTHON_PATH%" (
  echo [LOI] Chua co local runtime:
  echo %PYTHON_PATH%
  echo Hay mo data\INPUT_USER\CONTROL CENTER.08.06.26.bat de setup tu dong truoc.
  pause
  exit /b 1
)

echo ================================================================
echo   BUILD PORTABLE BUNDLE
echo ================================================================
echo.
echo Mac dinh se dong goi:
echo - source code core hien tai
echo - %CONTROL_CENTER_BAT% + launchers core
echo - data/INPUT_USER va config an toan
echo - SQLite backup/export seed
echo - live SQLite DB neu ban khong chon mode khong-kem-db
echo.
echo   [Enter] Gom kem live SQLite DB
echo   [1]     Gom kem live SQLite DB
echo   [2]     Khong gom live SQLite DB ^(chi seed backup/export^)
echo   [0]     Thoat
echo.
set /p "CHOICE=Chon [Enter/0/1/2]: "

if "%CHOICE%"=="" set "CHOICE=1"
if "%CHOICE%"=="0" exit /b 0
if "%CHOICE%"=="1" goto with_db
if "%CHOICE%"=="2" goto without_db

echo [LOI] Lua chon khong hop le.
pause
exit /b 1

:with_db
"%PYTHON_PATH%" build_portable_bundle.py
goto done

:without_db
"%PYTHON_PATH%" build_portable_bundle.py --without-sqlite-db
goto done

:done
echo.
pause
exit /b %errorlevel%
