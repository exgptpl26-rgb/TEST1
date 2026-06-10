@echo off
setlocal EnableExtensions
chcp 65001 >nul

cd /d "%~dp0\..\.."
for /f "usebackq tokens=1,* delims==" %%A in ("config\launcher_version.env") do set "%%A=%%B"
call "launchers\resolve_local_runtime.bat"
title Business Violation System - CLASSIC MENU %LAUNCHER_DAY_STAMP%

set "ROOT_DIR=%CD%"
set "LAUNCHERS=%ROOT_DIR%\launchers"
set "EXPORT_MENU=%ROOT_DIR%\export_files\run_export_files.bat"
set "MASTER_WORKBOOK=%ROOT_DIR%\data\INPUT_USER\00_MASTER_WORKFLOW\00_MASTER_CONTROL_WORKBOOK__P1_SCRAPE__P1_5_PREP__P2_SUBMIT__P3_EXPORT.xlsx"

if not exist "%PYTHON_PATH%" (
  echo [INFO] Chua co Python local runtime. Se chay setup tu dong...
  if not exist "%LAUNCHERS%\setup.bat" (
    echo [LOI] Khong tim thay launchers\setup.bat
    pause
    exit /b 1
  )
  call "%LAUNCHERS%\setup.bat"
  if errorlevel 1 (
    echo [LOI] Setup that bai.
    pause
    exit /b 1
  )
)

:menu
cls
echo ================================================================
echo   BUSINESS VIOLATION SYSTEM - CLASSIC MENU
echo ================================================================
echo.
echo   [1] Worker P1 - Bulk lookup / scrape
echo   [2] GUI Control Center
echo   [3] Mo 00_MASTER workbook
echo   [4] Import MSDN vao 00_MASTER
echo   [5] P1 scrape + prepare cho P2
echo   [6] P2 tao submit queue
echo   [7] P3 export tu SQLite
echo   [8] SQLite review
echo   [9] Mo portal browser
echo   [10] Portal explorer
echo   [11] Monitor dashboard
echo   [12] SQLite backup
echo   [13] Validate workbook
echo   [0] Thoat
echo.
set /p "CHOICE=Chon [0-13]: "

if "%CHOICE%"=="0" goto end
if "%CHOICE%"=="1" call "%LAUNCHERS%\run_worker_lookup_input.bat" & goto done
if "%CHOICE%"=="2" call "%ROOT_DIR%\data\INPUT_USER\%CONTROL_CENTER_BAT%" & goto end
if "%CHOICE%"=="3" goto open_master
if "%CHOICE%"=="4" call "%LAUNCHERS%\run_import_msdn_to_master_workbook.bat" & goto done
if "%CHOICE%"=="5" call "%LAUNCHERS%\run_phase_intake_flow.bat" & goto done
if "%CHOICE%"=="6" call "%LAUNCHERS%\run_portal_submit_queue.bat" & goto done
if "%CHOICE%"=="7" goto export_sqlite
if "%CHOICE%"=="8" call "%LAUNCHERS%\run_sqlite_review.bat" & goto done
if "%CHOICE%"=="9" call "%LAUNCHERS%\open_portal_browser.bat" & goto done
if "%CHOICE%"=="10" call "%LAUNCHERS%\run_portal_explorer.bat" & goto done
if "%CHOICE%"=="11" call "%LAUNCHERS%\run_monitor.bat" & goto done
if "%CHOICE%"=="12" call "%LAUNCHERS%\run_sqlite_backup.bat" & goto done
if "%CHOICE%"=="13" call "%LAUNCHERS%\run_validate_master_workbook_quality.bat" & goto done

echo.
echo [LOI] Lua chon khong hop le.
goto done

:open_master
if not exist "%MASTER_WORKBOOK%" (
  echo [LOI] Khong tim thay workbook:
  echo %MASTER_WORKBOOK%
  goto done
)
start "" "%MASTER_WORKBOOK%"
goto done

:export_sqlite
if not exist "%EXPORT_MENU%" (
  echo [LOI] Khong tim thay export menu:
  echo %EXPORT_MENU%
  goto done
)
call "%EXPORT_MENU%"
goto done

:done
echo.
echo Bam phim bat ky de quay lai menu.
pause >nul
goto menu

:end
endlocal
