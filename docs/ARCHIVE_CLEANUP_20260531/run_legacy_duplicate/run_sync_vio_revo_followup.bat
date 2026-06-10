@echo off
chcp 65001 >nul
title Business Violation System - run_sync_vio_revo_followup.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\run_sync_vio_revo_followup.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\run_sync_vio_revo_followup.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\run_sync_vio_revo_followup.bat"
pause
