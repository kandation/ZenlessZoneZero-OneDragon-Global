@echo off
chcp 65001 >nul 2>&1
setlocal

set "ROOT=%~dp0.."
set "PYTHON=%ROOT%\.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo [ERROR] .venv not found. Run tools\setup_uv.bat first, or debug.bat option 5.
    exit /b 1
)

set "PYTHONPATH=%ROOT%\src"

if not "%~1"=="" (
    call :RUN_CMD %*
    exit /b %errorlevel%
)

:GAME_OCR_MENU
echo.
echo === Game OCR i18n (in-game screenshot matching) ===
echo.
echo  1. Scan game_data YAML (--summary)
echo  2. AI translate YAML (DeepSeek - needs .env.local)
echo  3. Sync cache -^> assets\text\ocr\*.po
echo  4. Compile ocr.mo
echo  5. Full YAML pipeline (scan + translate + sync + compile)
echo  6. Build ocr_key_map.json (registry)
echo  7. Registry run (build + migrate-po + compile)
echo  8. Scan Python OCR refs (ocr_i18n.py --summary)
echo  9. Test OCR category (offline)
echo 10. Back
echo.
echo Manual edit:
echo   TH/EN strings - translations\game_ocr_cache.json  (then option 3+4)
echo   or            - assets\text\ocr\th.po / en.po     (then option 4 only)
echo   never edit    - assets\text\output\*\ocr.mo
echo.
set /p ocr_choice=Enter option number:

if "%ocr_choice%"=="1" call :RUN_CMD scan --summary & goto :GAME_OCR_DONE
if "%ocr_choice%"=="2" call :RUN_CMD translate & goto :GAME_OCR_DONE
if "%ocr_choice%"=="3" call :RUN_CMD sync-po & goto :GAME_OCR_DONE
if "%ocr_choice%"=="4" call :RUN_CMD compile & goto :GAME_OCR_DONE
if "%ocr_choice%"=="5" call :RUN_CMD run --summary & goto :GAME_OCR_DONE
if "%ocr_choice%"=="6" call :RUN_REGISTRY build & goto :GAME_OCR_DONE
if "%ocr_choice%"=="7" call :RUN_REGISTRY run & goto :GAME_OCR_DONE
if "%ocr_choice%"=="8" call :RUN_OCR_I18N scan --summary & goto :GAME_OCR_DONE
if "%ocr_choice%"=="9" goto :GAME_OCR_TEST
if "%ocr_choice%"=="10" exit /b 0
echo [ERROR] Invalid option.
goto :GAME_OCR_MENU

:GAME_OCR_TEST
set /p ocr_cat=Category (e.g. operation.enter_game): 
if "%ocr_cat%"=="" (
    echo [ERROR] Category required.
    goto :GAME_OCR_DONE
)
set /p ocr_locale=Locale [zh/en/th] (default zh): 
if "%ocr_locale%"=="" set "ocr_locale=zh"
call :RUN_OCR_I18N test %ocr_cat% --locale %ocr_locale%
goto :GAME_OCR_DONE

:RUN_CMD
echo.
echo [INFO] translate_game_yaml.py %*
"%PYTHON%" "%ROOT%\tools\translate_game_yaml.py" %*
exit /b %errorlevel%

:RUN_REGISTRY
echo.
echo [INFO] ocr_key_registry.py %*
"%PYTHON%" "%ROOT%\tools\ocr_key_registry.py" %*
exit /b %errorlevel%

:RUN_OCR_I18N
echo.
echo [INFO] ocr_i18n.py %*
"%PYTHON%" "%ROOT%\tools\ocr_i18n.py" %*
exit /b %errorlevel%

:GAME_OCR_DONE
echo.
if %errorlevel% equ 0 (
    echo [PASS] Game OCR i18n step finished.
) else (
    echo [FAIL] See output above.
)
pause
goto :GAME_OCR_MENU
