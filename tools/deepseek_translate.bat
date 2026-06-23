@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0.."
set "PYTHON=%ROOT%\.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo [ERROR] .venv not found. Run tools\setup_uv.bat first.
    exit /b 1
)

set "PYTHONPATH=%ROOT%\src"
echo [INFO] DeepSeek batch translate (UI + log)...
"%PYTHON%" "%ROOT%\tools\deepseek_translate.py" --module all --qa --write-log-po
if errorlevel 1 exit /b 1

echo [PASS] deepseek_translate complete.
endlocal
