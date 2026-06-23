@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0.."
set "PYTHON=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo [ERROR] .venv not found. Run tools\setup_uv.bat first.
    exit /b 1
)

rem 默认显示真实窗口；仅 --headless 时用 offscreen
echo %* | findstr /i "\-\-headless" >nul
if %errorlevel% equ 0 (
    set "QT_QPA_PLATFORM=offscreen"
) else (
    set "QT_QPA_PLATFORM="
)

"%PYTHON%" "%~dp0ui_automation_runner.py" %*
exit /b %ERRORLEVEL%
