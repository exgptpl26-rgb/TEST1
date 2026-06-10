@echo off
chcp 65001 >nul
title Business Violation System - open_portal_browser.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\open_portal_browser.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\open_portal_browser.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\open_portal_browser.bat"
pause
