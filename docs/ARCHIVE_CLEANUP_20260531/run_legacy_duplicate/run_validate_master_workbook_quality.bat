@echo off
chcp 65001 >nul
title Business Violation System - run_validate_master_workbook_quality.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\run_validate_master_workbook_quality.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\run_validate_master_workbook_quality.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\run_validate_master_workbook_quality.bat"
pause
