@echo off
chcp 65001 >nul
title Business Violation System - run.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\run.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\run.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\run.bat"
pause
