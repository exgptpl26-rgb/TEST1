@echo off
chcp 65001 >nul
title Business Violation System - cleanup_portal_sessions.bat

set "ROOT_DIR=%~dp0.."
if not exist "%ROOT_DIR%\launchers\cleanup_portal_sessions.bat" (
    echo [LOI] Khong tim thay file goc: %ROOT_DIR%\launchers\cleanup_portal_sessions.bat
    pause
    exit /b 1
)
call "%~dp0..\launchers\cleanup_portal_sessions.bat"
pause
