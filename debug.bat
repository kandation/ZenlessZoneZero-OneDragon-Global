@echo off
chcp 65001 >nul 2>&1

rem Check if running with administrator privileges
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo -------------------------------
    echo Requesting administrator privileges...
    echo -------------------------------
    rem Short delay; stop the script here if elevation loops forever
    timeout /t 2
    PowerShell -Command "Start-Process '%~dpnx0' -Verb RunAs"
    exit /b
)

rem Warn if the install path contains CJK characters or spaces
powershell -command "if ('%~dp0' -match '[\u4e00-\u9fff]') { exit 1 } else { exit 0 }"
if %errorlevel% equ 1 echo [WARN] Install path contains CJK (Chinese) characters

set "path_check=%~dp0"
if "%path_check%" neq "%path_check: =%" echo [WARN] Install path contains spaces

:MENU
echo -------------------------------
echo Running with administrator privileges...
echo -------------------------------
echo.&echo 1. Configure Python environment&echo 2. Add Git safe directory&echo 3. Reinstall PyAutoGUI libraries&echo 4. Check PowerShell PATH&echo 5. Recreate virtual environment&echo 6. Install onnxruntime&echo 7. Configure Git SSL backend&echo 8. Run OneDragon in DEBUG mode&echo 9. Check supported version&echo 10. Delete logs and cache files&echo 11. Build i18n translations (.po / .mo)&echo 12. Run Qt UI automation test&echo 13. Game OCR i18n (YAML / th.po / ocr.mo)&echo 14. Exit

echo.
set /p choice=Enter option number and press Enter:

if "%choice%"=="1" goto :CONFIG_PYTHON_ENV
if "%choice%"=="2" goto :ADD_GIT_SAFE_DIR
if "%choice%"=="3" goto :REINSTALL_PY_LIBS_CHOOSE_SOURCE
if "%choice%"=="4" goto :CHECK_PS_PATH
if "%choice%"=="5" goto :VENV
if "%choice%"=="6" goto :ONNX_CHOOSE_SOURCE
if "%choice%"=="7" goto :CONFIG_GIT_SSL
if "%choice%"=="8" goto :DEBUG
if "%choice%"=="9" goto :CHECK_VERSION
if "%choice%"=="10" goto :CLEAN_FILES
if "%choice%"=="11" goto :I18N_BUILD
if "%choice%"=="12" goto :UI_AUTOMATION
if "%choice%"=="13" goto :GAME_OCR_I18N
if "%choice%"=="14" exit /b
echo [ERROR] Invalid option. Please try again.

goto :MENU

:CONFIG_PYTHON_ENV
echo -------------------------------
echo Configuring Python environment...
echo -------------------------------

set "MAINPATH=zzz_od\gui\app.py"
set "ENV_DIR=%~dp0.install"

rem Load environment variables from env.bat
call "%~dp0env.bat"
setx "PYTHON" "%~dp0.venv\scripts\python.exe"
setx "PYTHONPATH" "%~dp0src"

set "PYTHON=%~dp0.venv\scripts\python.exe"
set "PYTHONPATH=%~dp0src"
set "APPPATH=%PYTHONPATH%\%MAINPATH%"

if not exist "%PYTHON%" echo [WARN] Python.exe not configured & pause & exit /b 1
if not exist "%PYTHONPATH%" echo [WARN] PYTHONPATH is not set & pause & exit /b 1
if not exist "%APPPATH%" echo [WARN] PYTHONPATH misconfigured; cannot find %APPPATH% & pause & exit /b 1

goto :END

:ADD_GIT_SAFE_DIR
echo -------------------------------
echo Adding Git safe directory...
echo -------------------------------
setlocal enabledelayedexpansion
set "GIT_PATH=%~dp0.install\MinGit\bin\git.exe"
set "DIR_PATH=%~dp0"
set "DIR_PATH=%DIR_PATH:\=/%"
set "DIR_PATH=%DIR_PATH:\\=/%"
if "%DIR_PATH:~-1%"=="/" set "DIR_PATH=%DIR_PATH:~0,-1%"
"%GIT_PATH%" config --global --add safe.directory %DIR_PATH%
if %errorlevel% neq 0 echo [ERROR] Failed to add safe directory & pause & exit /b 1
echo [PASS] Git safe directory added successfully

goto :END

:REINSTALL_PY_LIBS_CHOOSE_SOURCE
echo.&echo 1. Tsinghua mirror&echo 2. Aliyun mirror&echo 3. Official PyPI&echo 4. Back to main menu
echo.
set /p pip_choice=Choose a pip index URL and press Enter:
if /i "%pip_choice%"=="1" (
set "PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple"
    set "PIP_TRUSTED_HOST_CMD="
    goto :REINSTALL_PY_LIBS
)
if /i "%pip_choice%"=="2" (
    set "PIP_INDEX_URL=http://mirrors.aliyun.com/pypi/simple"
    set "PIP_TRUSTED_HOST_CMD=--trusted-host mirrors.aliyun.com"
    goto :REINSTALL_PY_LIBS
)
if /i "%pip_choice%"=="3" (
    set "PIP_INDEX_URL=https://pypi.org/simple"
    set "PIP_TRUSTED_HOST_CMD="
goto :REINSTALL_PY_LIBS
)
if /i "%pip_choice%"=="4" goto :MENU
echo [ERROR] Invalid option. Please try again.
goto :REINSTALL_PY_LIBS_CHOOSE_SOURCE

:REINSTALL_PY_LIBS
echo -------------------------------
echo Reinstalling PyAutoGUI libraries...
echo -------------------------------

call "%~dp0env.bat"

set "PYTHON=%~dp0.venv\scripts\python.exe"
set "PYTHONPATH=%~dp0src"
set "APPPATH=%PYTHONPATH%\%MAINPATH%"
set "UV=%~dp0.install\uv\uv.exe"

if not exist "%PYTHON%" echo [WARN] Python.exe not configured & pause & exit /b 1
if not exist "%PYTHONPATH%" echo [WARN] PYTHONPATH is not set & pause & exit /b 1
if not exist "%APPPATH%" echo [WARN] PYTHONPATH misconfigured; cannot find %APPPATH% & pause & exit /b 1
if not exist "%UV%" echo [ERROR] uv not found at .install\uv\uv.exe & pause & exit /b 1

%UV% pip uninstall pyautogui -y
%UV% pip install -i %PIP_INDEX_URL% %PIP_TRUSTED_HOST_CMD% pyautogui
%UV% pip uninstall pygetwindow -y
%UV% pip install -i %PIP_INDEX_URL% %PIP_TRUSTED_HOST_CMD% pygetwindow
echo Installation complete.
goto :END

:CHECK_PS_PATH
echo -------------------------------
echo Checking and updating PowerShell PATH...
echo -------------------------------

set PS_PATH=C:\Windows\System32\WindowsPowerShell\v1.0\
where powershell >nul 2>&1
if %errorlevel% neq 0 (
    echo PowerShell not found on PATH; attempting to add it...
    setx PATH "%PATH%;C:\Windows\System32\WindowsPowerShell\v1.0\"
    echo PowerShell path added to system PATH.
) else (
    echo PowerShell is already on PATH.
)

goto :END

:VENV
echo -------------------------------
echo Recreating virtual environment...
echo -------------------------------

set "PYTHON=%~dp0.install\python\python.exe"
if not exist "%PYTHON%" echo [WARN] Python.exe not configured & pause & exit /b 1

set "UV=%~dp0.install\uv\uv.exe"
if not exist "%UV%" echo [ERROR] uv not found at .install\uv\uv.exe & pause & exit /b 1

%UV% venv "%~dp0.venv" --python="%~dp0.install\python\python.exe"
echo Virtual environment created at .venv
goto :END

:ONNX_CHOOSE_SOURCE
echo.&echo 1. Tsinghua mirror&echo 2. Aliyun mirror&echo 3. Official PyPI&echo 4. Back to main menu
echo.
set /p pip_choice=Choose a pip index URL and press Enter:
if /i "%pip_choice%"=="1" (
set "PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple"
    set "PIP_TRUSTED_HOST_CMD="
    goto :ONNX
)
if /i "%pip_choice%"=="2" (
    set "PIP_INDEX_URL=http://mirrors.aliyun.com/pypi/simple"
    set "PIP_TRUSTED_HOST_CMD=--trusted-host mirrors.aliyun.com"
    goto :ONNX
)
if /i "%pip_choice%"=="3" (
    set "PIP_INDEX_URL=https://pypi.org/simple"
    set "PIP_TRUSTED_HOST_CMD="
goto :ONNX
)
if /i "%pip_choice%"=="4" goto :MENU
echo [ERROR] Invalid option. Please try again.
goto :ONNX_CHOOSE_SOURCE

:ONNX
echo -------------------------------
echo Installing onnxruntime...
echo -------------------------------

call "%~dp0env.bat"

set "PYTHON=%~dp0.venv\scripts\python.exe"
if not exist "%PYTHON%" echo [WARN] Python.exe not configured & pause & exit /b 1

set "UV=%~dp0.install\uv\uv.exe"
if not exist "%UV%" echo [ERROR] uv not found at .install\uv\uv.exe & pause & exit /b 1

%UV% pip install onnxruntime==1.18.0 -i %PIP_INDEX_URL% %PIP_TRUSTED_HOST_CMD%


echo Installation complete.

goto :END

:DEBUG
set "MAINPATH=zzz_od\gui\app.py"
set "ENV_DIR=%~dp0.install"

rem Load environment variables from env.bat
call "%~dp0env.bat"
set "PYTHON=%~dp0.venv\scripts\python.exe"
set "PYTHONPATH=%~dp0src"
set "APPPATH=%PYTHONPATH%\%MAINPATH%"

rem Print resolved paths
echo [PASS] PYTHON: %PYTHON%
echo [PASS] PYTHONPATH: %PYTHONPATH%
echo [PASS] APPPATH: %APPPATH%

rem Verify Python executable
if not exist "%PYTHON%" (
    echo [WARN] Python.exe not configured
    pause
    exit /b 1
)

rem Verify PYTHONPATH directory
if not exist "%PYTHONPATH%" (
    echo [WARN] PYTHONPATH is not set
    pause
    exit /b 1
)

rem Verify application entry script
if not exist "%APPPATH%" (
    echo [WARN] PYTHONPATH misconfigured; cannot find %APPPATH%
    pause
    exit /b 1
)

echo [INFO] Starting app in DEBUG mode...

%PYTHON% %APPPATH%

goto :END

:CONFIG_GIT_SSL
echo -------------------------------
echo Configuring Git SSL backend to schannel...
echo -------------------------------
"%ProgramFiles%\Git\bin\git.exe" config --global http.sslBackend schannel
echo Git SSL backend set to schannel.
goto :MENU

:CHECK_VERSION
echo -------------------------------
echo Checking installed version...
echo -------------------------------
echo.

set "is_old_version=false"
set "is_uv_exist=false"
set "is_mingit_exist=false"

rem --- Check OneDragon-Launcher.exe ---
if not exist "%~dp0OneDragon-Launcher.exe" (
    if exist "%~dp0OneDragon Launcher.exe" (
        echo [WARN] Found legacy launcher "OneDragon Launcher.exe"; expected "OneDragon-Launcher.exe".
        set "is_old_version=true"
    ) else (
        echo [WARN] "OneDragon-Launcher.exe" not found; this may not be the correct directory.
        set "is_old_version=true"
    )
) else (
    echo Found "OneDragon-Launcher.exe".
)

echo.
echo --- Checking .install folder ---
if exist "%~dp0.install\uv" (
    echo [PASS] Found "uv" folder.
    set "is_uv_exist=true"
) else (
    echo [WARN] "uv" folder not found under .install.
)

if exist "%~dp0.install\MinGit" (
    echo [PASS] Found "MinGit" folder.
    set "is_mingit_exist=true"
) else (
    echo [WARN] "MinGit" folder not found under .install.
)

rem Treat missing uv as an unsupported legacy layout
if "%is_uv_exist%"=="false" (
    set "is_old_version=true"
)

echo.
echo --- Summary ---
if "%is_old_version%"=="true" (
    echo.
    echo ------------------------------------------
    echo.
    echo Result: This looks like an unsupported legacy install. Please download the latest package.
    echo ------------------------------------------
    
    rem --- Open download page in browser ---
    echo.
    echo Opening download page...
    start "" "https://one-dragon.com/zzz/zh/quickstart.html#%E5%AE%89%E8%A3%85"
    
) else (
    echo.
    echo Result: No legacy markers found; you may be on version 2.0 or newer.
    echo.
    echo ------------------------------------------
)

rem Note when uv exists but MinGit does not
if "%is_uv_exist%"=="true" if "%is_mingit_exist%"=="false" (
    echo.
    echo [NOTE] MinGit not found. If you use your own Git install, the version check may still be OK.
)

goto :END

:CLEAN_FILES
echo -------------------------------
echo Deleting logs and cache files...
echo -------------------------------
echo.

set /p confirm=This will delete logs and cache files. Continue? (Y/N):

if /i "%confirm%"=="Y" (
    echo Cleaning...
    
    rem Clear .debug/images/ contents (keep the folder)
    if exist "%~dp0.debug\images\" (
        del /q "%~dp0.debug\images\*"
        for /d %%d in ("%~dp0.debug\images\*") do rmdir /s /q "%%d"
        echo [PASS] Cleared .debug\images\ contents.
    ) else (
        echo [INFO] .debug\images\ not found; skipped.
    )

    rem Clear .log/ contents (keep the folder)
    if exist "%~dp0.log\" (
        del /q "%~dp0.log\*"
        for /d %%d in ("%~dp0.log\*") do rmdir /s /q "%%d"
        echo [PASS] Cleared .log\ contents.
    ) else (
        echo [INFO] .log\ not found; skipped.
    )

    rem Delete zip archives under .install/
    if exist "%~dp0.install\" (
        del /q "%~dp0.install\*.zip"
        echo [PASS] Removed leftover zip files from .install\.
    ) else (
        echo [INFO] .install\ not found; skipped zip cleanup.
    )

    rem Delete all .temp_clone* folders
    for /d %%i in ("%~dp0.temp_clone*") do (
        if exist "%%i\" (
            rmdir /s /q "%%i\"
            if not exist "%%i\" (
                echo [PASS] Deleted folder %%i\
            ) else (
                echo [ERROR] Failed to delete folder %%i\
            )
        )
    )
    
    echo.
    echo Cleanup complete.
) else (
    echo Operation cancelled.
)

goto :END

:I18N_BUILD
echo -------------------------------
echo Building i18n translations (.po / .mo)...
echo -------------------------------
echo.

set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo [ERROR] .venv not found. Run tools\setup_uv.bat first, or use menu option 5.
    pause
    goto :MENU
)

echo.&echo 1. Scan + compile only (qt_translate)&echo 2. AI translate + scan + compile (DeepSeek)&echo 3. Back to main menu
echo.
set /p i18n_choice=Enter option number and press Enter:
if "%i18n_choice%"=="1" goto :I18N_BUILD_RUN
if "%i18n_choice%"=="2" goto :I18N_BUILD_AI
if "%i18n_choice%"=="3" goto :MENU
echo [ERROR] Invalid option.
pause
goto :I18N_BUILD

:I18N_BUILD_AI
echo.
echo [INFO] Running DeepSeek translator (may take several minutes)...
call "%~dp0tools\deepseek_translate.bat"
if %errorlevel% neq 0 (
    echo [ERROR] DeepSeek translation failed.
    pause
    goto :MENU
)

:I18N_BUILD_RUN
call "%~dp0tools\i18n_build.bat"
if %errorlevel% neq 0 (
    echo [ERROR] i18n build failed.
    pause
    goto :MENU
)

echo.
echo [PASS] i18n build finished. Restart the app to apply UI language changes.
echo [NOTE] Edit translations: .venv\Scripts\pyside6-linguist.exe translations\ui_th.ts

goto :END

:UI_AUTOMATION
echo -------------------------------
echo UI i18n audit (visible window, nav + submenu only)
echo -------------------------------
echo.
echo - Shows window with click highlights
echo - Scans Chinese / untranslated text
echo - Git sync DISABLED during run
echo - Report: .debug\ui_automation\latest_report.txt
echo.
set /p ui_lang=UI language [th]: 
set /p ui_delay=Step delay ms [800]: 
set "UI_ARGS=--lang th"
if not "%ui_lang%"=="" set "UI_ARGS=--lang %ui_lang%"
if not "%ui_delay%"=="" set "UI_ARGS=%UI_ARGS% --step-delay-ms %ui_delay%"
call "%~dp0tools\ui_automation.bat" %UI_ARGS%
echo.
if %errorlevel% equ 0 (
    echo [PASS] UI automation finished with no errors.
) else (
    echo [FAIL] See .debug\ui_automation\latest_report.txt
)
pause
goto :MENU

:GAME_OCR_I18N
echo -------------------------------
echo Game OCR i18n (in-game text matching)
echo -------------------------------
echo.
call "%~dp0tools\game_ocr_i18n.bat"
goto :MENU

:END
echo Done.
pause
cls
goto :MENU
