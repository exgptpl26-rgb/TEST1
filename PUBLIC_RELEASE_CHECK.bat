@echo off
setlocal EnableExtensions
chcp 65001 >nul
title Business Violation System - Public Release Check

cd /d "%~dp0"

echo ================================================================
echo   PUBLIC RELEASE CHECK
echo ================================================================
echo.
echo Muc dich:
echo - Quet nhanh repo truoc khi public len GitHub
echo - Khong sua file, khong doi logic project
echo - Chi canh bao cac diem can review
echo.

where rg >nul 2>&1
if errorlevel 1 (
  echo [LOI] Khong tim thay rg ^(ripgrep^) trong PATH.
  echo [GOI Y] Cai rg hoac chay review thu cong theo PUBLIC_SCRUB_CHECKLIST.md
  pause
  exit /b 1
)

set "HAS_WARN=0"

echo [1/5] Kiem tra file secret private...
if exist "config\private.secrets.env" (
  echo [CANH BAO] Con ton tai config\private.secrets.env
  set "HAS_WARN=1"
) else (
  echo [OK] Khong thay config\private.secrets.env
)
echo.

echo [2/5] Kiem tra artifact/runtime du lieu van hanh...
if exist "runtime" (
  echo [CANH BAO] Thu muc runtime dang ton tai
  set "HAS_WARN=1"
)
if exist "export_files" (
  echo [CANH BAO] Thu muc export_files dang ton tai
  set "HAS_WARN=1"
)
if exist "portal_outputs" (
  echo [CANH BAO] Thu muc portal_outputs dang ton tai
  set "HAS_WARN=1"
)
if exist "backups" (
  echo [CANH BAO] Thu muc backups dang ton tai
  set "HAS_WARN=1"
)
if exist "data\business_violation.sqlite" (
  echo [CANH BAO] Con ton tai data\business_violation.sqlite
  set "HAS_WARN=1"
)
echo.

echo [3/5] Quet chuoi nhay cam trong file text...
rg -n -i "password|token|secret|api[_-]?key|username|DB_URL|PORTAL_PASSWORD|PORTAL_USERNAME|10\\." . ^
  -g "!backups/**" ^
  -g "!runtime/**" ^
  -g "!export_files/**" ^
  -g "!portal_outputs/**" ^
  -g "!venv/**" ^
  -g "!.git/**" ^
  -g "!config/private.secrets.env" > "%TEMP%\bvs_public_release_sensitive_hits.txt"
for %%I in ("%TEMP%\bvs_public_release_sensitive_hits.txt") do set "SENSITIVE_SIZE=%%~zI"
if not "%SENSITIVE_SIZE%"=="0" (
  echo [CANH BAO] Tim thay chuoi can review:
  type "%TEMP%\bvs_public_release_sensitive_hits.txt"
  set "HAS_WARN=1"
) else (
  echo [OK] Khong thay chuoi nhay cam trong cac file text da quet
)
echo.

echo [4/5] Quet duong dan/workbook/output van hanh lo trong file text...
rg -n "business_violation\\.sqlite|MS_BOOK__|00_MASTER_WORKFLOW|portal_outputs|export_files|runtime/|runtime\\\\" . ^
  -g "!backups/**" ^
  -g "!runtime/**" ^
  -g "!export_files/**" ^
  -g "!portal_outputs/**" ^
  -g "!venv/**" ^
  -g "!.git/**" > "%TEMP%\bvs_public_release_operational_hits.txt"
for %%I in ("%TEMP%\bvs_public_release_operational_hits.txt") do set "OP_SIZE=%%~zI"
if not "%OP_SIZE%"=="0" (
  echo [CANH BAO] Tim thay noi dung van hanh/noi bo can review:
  type "%TEMP%\bvs_public_release_operational_hits.txt"
  set "HAS_WARN=1"
) else (
  echo [OK] Khong thay noi dung van hanh/noi bo trong cac file text da quet
)
echo.

echo [5/5] Kiem tra file huong dan scrub...
if exist "PUBLIC_SCRUB_CHECKLIST.md" (
  echo [OK] Co PUBLIC_SCRUB_CHECKLIST.md
) else (
  echo [CANH BAO] Thieu PUBLIC_SCRUB_CHECKLIST.md
  set "HAS_WARN=1"
)
echo.

if "%HAS_WARN%"=="0" (
  echo ================================================================
  echo [OK] Khong thay canh bao ro rang trong luot quet nhanh.
  echo ================================================================
) else (
  echo ================================================================
  echo [CANH BAO] Repo can review thu cong truoc khi public.
  echo Xem them: PUBLIC_SCRUB_CHECKLIST.md
  echo ================================================================
)

if exist "%TEMP%\bvs_public_release_sensitive_hits.txt" del "%TEMP%\bvs_public_release_sensitive_hits.txt" >nul 2>&1
if exist "%TEMP%\bvs_public_release_operational_hits.txt" del "%TEMP%\bvs_public_release_operational_hits.txt" >nul 2>&1

echo.
pause
exit /b 0
