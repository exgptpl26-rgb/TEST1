@echo off
chcp 65001 >nul
title Business Violation System - run_phase_step3_to_p2_bridge.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\run_phase_step3_to_p2_bridge.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\run_phase_step3_to_p2_bridge.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\run_phase_step3_to_p2_bridge.bat"
pause
