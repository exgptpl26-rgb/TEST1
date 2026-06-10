@echo off
chcp 65001 >nul
title Business Violation System - setup_portable.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\setup_portable.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\setup_portable.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\setup_portable.bat"
pause
