@echo off
setlocal
call "%~dp0resolve_local_runtime.bat"
cd /d "%ROOT_DIR%"

if not exist "%PYTHON_PATH%" (
  echo [ERROR] Missing local runtime. Run setup.bat first.
  exit /b 1
)

echo [REMINDER] Before real submit, make sure VPN is ON and draft PDF/text were reviewed.
set /p DETAIL_URL=Detail URL after save/print:
set /p MSDN=MSDN:
set /p AGENCY_CODE=Agency code [THUE]:
set /p DECISION=ProcessDecision [APPROVE]:
set /p ASSIGNED_USER=DecisionAssignedUser or LEADER_xx required:
set /p REASON=DecisionReason/Ghi chu optional:
set /p PROPOSAL_CONFIRMED=Print leadership proposal DX first? Type PRINT [NO]:
set /p SUBMIT_CONFIRMED=Type SUBMIT to click real submit [NO]:

if "%AGENCY_CODE%"=="" set AGENCY_CODE=THUE
if "%DECISION%"=="" set DECISION=APPROVE

set PROPOSAL_FLAG=
if /I "%PROPOSAL_CONFIRMED%"=="PRINT" set PROPOSAL_FLAG=--proposal-print-confirmed

set SUBMIT_FLAG=
if /I "%SUBMIT_CONFIRMED%"=="SUBMIT" set SUBMIT_FLAG=--submit-confirmed

"%PYTHON_PATH%" portal_submit_approval_worker.py ^
  --detail-url "%DETAIL_URL%" ^
  --ma-so-dn "%MSDN%" ^
  --agency-code "%AGENCY_CODE%" ^
  --decision "%DECISION%" ^
  --assigned-user "%ASSIGNED_USER%" ^
  --reason "%REASON%" ^
  %PROPOSAL_FLAG% ^
  %SUBMIT_FLAG%

pause
