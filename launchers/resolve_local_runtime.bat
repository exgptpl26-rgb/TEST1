@echo off
REM Shared local runtime resolver for all active launchers.
REM Khong dung setlocal de bien duoc export ra caller.

for %%I in ("%~dp0..") do set "ROOT_DIR=%%~fI"

if exist "%ROOT_DIR%\config\local_python_runtime.bat" (
  call "%ROOT_DIR%\config\local_python_runtime.bat"
)

if not defined LOCAL_RUNTIME_ROOT set "LOCAL_RUNTIME_ROOT=%LOCALAPPDATA%\AIAGENT-PROJECT\business-violation-system"
if not defined LOCAL_VENV_DIR set "LOCAL_VENV_DIR=%LOCAL_RUNTIME_ROOT%\venv"
if not defined LOCAL_PLAYWRIGHT_BROWSERS_DIR set "LOCAL_PLAYWRIGHT_BROWSERS_DIR=%LOCAL_RUNTIME_ROOT%\ms-playwright"
if not defined LOCAL_PIP_CACHE_DIR set "LOCAL_PIP_CACHE_DIR=%LOCAL_RUNTIME_ROOT%\pip-cache"

set "PYTHON_PATH=%LOCAL_VENV_DIR%\Scripts\python.exe"
set "PLAYWRIGHT_BROWSERS_PATH=%LOCAL_PLAYWRIGHT_BROWSERS_DIR%"
set "PIP_CACHE_DIR=%LOCAL_PIP_CACHE_DIR%"
