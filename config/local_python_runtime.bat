@echo off
REM User-editable local machine runtime paths.
REM Mac dinh dat ngoai OneDrive de giam lag/sync conflict.

if not defined LOCAL_RUNTIME_ROOT set "LOCAL_RUNTIME_ROOT=%LOCALAPPDATA%\AIAGENT-PROJECT\business-violation-system"
if not defined LOCAL_VENV_DIR set "LOCAL_VENV_DIR=%LOCAL_RUNTIME_ROOT%\venv"
if not defined LOCAL_PLAYWRIGHT_BROWSERS_DIR set "LOCAL_PLAYWRIGHT_BROWSERS_DIR=%LOCAL_RUNTIME_ROOT%\ms-playwright"
if not defined LOCAL_PIP_CACHE_DIR set "LOCAL_PIP_CACHE_DIR=%LOCAL_RUNTIME_ROOT%\pip-cache"
