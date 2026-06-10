@echo off
chcp 65001 >nul
title Business Violation System - run_portal_submit_add_wr_controlled_verify.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\run_portal_submit_add_wr_controlled_verify.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\run_portal_submit_add_wr_controlled_verify.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\run_portal_submit_add_wr_controlled_verify.bat"
pause
