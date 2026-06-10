@echo off
chcp 65001 >nul
title Business Violation System - run_import_msdn_to_master_workbook.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\run_import_msdn_to_master_workbook.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\run_import_msdn_to_master_workbook.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\run_import_msdn_to_master_workbook.bat"
pause
