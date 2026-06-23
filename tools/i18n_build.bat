@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0.."
set "UV=%ROOT%\.install\uv\uv.exe"
set "PYTHON=%ROOT%\.venv\Scripts\python.exe"

if not exist "%UV%" (
    echo [ERROR] Project uv not found: %UV%
    echo Run tools\setup_uv.bat first, then retry.
    exit /b 1
)

if not exist "%PYTHON%" (
    echo [INFO] .venv missing - creating via tools\venv_setup.bat ...
    call "%~dp0venv_setup.bat"
    if errorlevel 1 exit /b 1
)

set "PYTHONPATH=%ROOT%\src"

echo [INFO] Qt Linguist scan + translate + compile...
"%PYTHON%" "%ROOT%\tools\qt_translate.py"
if errorlevel 1 exit /b 1

echo [PASS] Thai i18n build complete.
endlocal
