@echo off
chcp 65001 >nul
title Business Violation System - Controlled ADD_WR Post-Submit Verify
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
    echo [LOI] Chua tao local runtime. Chay setup.bat truoc.
    pause
    exit /b 1
)

set "ACTION_ID="
set "ACTION_REF="
set "HOLD_SECONDS=20"
set "CONFIRM_GATE=YES"

echo ==============================================================
echo   CONTROLLED REAL ADD_WR POST-SUBMIT VERIFY (RESULT_VERIFY_GATE)
echo ==============================================================
echo.
echo [INFO] Script nay se thuc hien submit that cho 1 action ADD_WR va verify sau submit.
echo [INFO] Chi chay khi da queue/review/approve day du.
echo [INFO] Mac dinh se tu chon action ADD_WR moi nhat dang ready_for_live_submit.
echo.

set /p USER_ACTION_ID=Nhap portal_action_id [Enter = latest ready]:
if not "%USER_ACTION_ID%"=="" set "ACTION_ID=--portal-action-id %USER_ACTION_ID%"

set /p USER_ACTION_REF=Nhap action_ref [Enter = bo qua]:
if not "%USER_ACTION_REF%"=="" set "ACTION_REF=--action-ref %USER_ACTION_REF%"

set /p USER_HOLD=Nhap hold_seconds [Enter = 20]:
if not "%USER_HOLD%"=="" set "HOLD_SECONDS=%USER_HOLD%"

set /p USER_GATE=Cap nhat result_verify_gate.confirmed=true khi pass? [YES/NO, Enter=YES]:
if /I "%USER_GATE%"=="NO" set "CONFIRM_GATE=NO"

set "GATE_FLAG="
if /I "%CONFIRM_GATE%"=="NO" set "GATE_FLAG=--no-confirm-result-verify-gate"

echo.
set /p USER_LIVE=Nhap EXACT YES de cho phep live submit:
if /I not "%USER_LIVE%"=="YES" (
    echo [STOP] Chua xac nhan live submit. Dung script.
    pause
    exit /b 2
)

echo.
echo [VPN-GATE] Truoc submit that, vui long BAT VPN va dam bao dang ket noi portal.
set /p USER_VPN=Nhap EXACT VPN_ON de tiep tuc:
if /I not "%USER_VPN%"=="VPN_ON" (
    echo [STOP] VPN gate chua duoc xac nhan. Dung script.
    pause
    exit /b 3
)

echo.
"%PYTHON_PATH%" portal_submit_add_wr_controlled_verify.py %ACTION_ID% %ACTION_REF% --allow-live-submit --vpn-confirmed --hold-seconds %HOLD_SECONDS% %GATE_FLAG%

pause
