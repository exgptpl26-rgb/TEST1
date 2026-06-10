@echo off
setlocal
chcp 65001 >nul

REM User-facing launcher mac dinh mo Native PC Control Center de phan hoi nhanh.
REM Neu can web UI cu, dat bien moi truong BVS_CONTROL_CENTER_MODE=web truoc khi chay.

cd /d "%~dp0\..\.."
for /f "usebackq tokens=1,* delims==" %%A in ("config\launcher_version.env") do set "%%A=%%B"
call "launchers\resolve_local_runtime.bat"
title Business Violation System - CONTROL CENTER %LAUNCHER_DAY_STAMP%
if not exist "%PYTHON_PATH%" (
  echo [INFO] Chua co Python local runtime. Se chay setup tu dong...
  if not exist "launchers\setup.bat" (
    echo [LOI] Khong tim thay launchers\setup.bat
    pause
    exit /b 1
  )
  call "launchers\setup.bat"
  if errorlevel 1 (
    echo [LOI] Setup that bai.
    pause
    exit /b 1
  )
)
if not exist "launch_control_center.py" (
  echo [LOI] Khong tim thay launch_control_center.py
  pause
  exit /b 1
)

echo [INFO] Dang mo Control Center...
echo [INFO] Launcher se thu Native GUI truoc; neu Tcl/Tk tren may loi thi tu fallback sang Web UI.
echo [INFO] Log: runtime\control_center_logs
"%PYTHON_PATH%" "launch_control_center.py"
if errorlevel 1 (
  echo.
  echo [LOI] Control Center khong khoi dong duoc.
  echo Vui long xem log trong runtime\control_center_logs.
  pause
  exit /b 1
)
endlocal
