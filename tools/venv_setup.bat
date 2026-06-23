@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0.."
set "UV=%ROOT%\.install\uv\uv.exe"
set "VENV=%ROOT%\.venv"
set "PYTHON=%VENV%\Scripts\python.exe"

if not exist "%UV%" (
    echo [ERROR] Project uv not found: %UV%
    echo Run tools\setup_uv.bat first.
    exit /b 1
)

cd /d "%ROOT%"

if not exist "%PYTHON%" (
    echo [INFO] Creating .venv in project folder...
    "%UV%" venv "%VENV%"
    if errorlevel 1 exit /b 1
)

echo [INFO] Syncing dependencies into project .venv ...
"%UV%" sync --group dev
if errorlevel 1 exit /b 1

echo [PASS] Project venv ready: %VENV%
endlocal
