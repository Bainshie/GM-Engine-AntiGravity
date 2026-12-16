@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

set "PY_CMD="

:: Check python on PATH (ignore Windows Store stub which fails -c)
where python >nul 2>&1
if %errorlevel%==0 (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if !errorlevel!==0 (
        set "PY_CMD=python"
    )
)

:: Fallback check: py -3 launcher
if not defined PY_CMD (
    where py >nul 2>&1
    if !errorlevel!==0 (
        py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
        if !errorlevel!==0 (
            set "PY_CMD=py -3"
        )
    )
)

if defined PY_CMD (
    for /f "delims=" %%v in ('%PY_CMD% -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"') do set "PY_VER=%%v"
    echo [OK] Python !PY_VER! found ^(%PY_CMD%^).
    goto :verify_engine
)

echo [!] Python 3.10+ was not found on PATH. Attempting install via winget...
where winget >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] winget is not available on this system.
    echo         Please install Python 3.10+ manually from: https://www.python.org/downloads/
    echo         Make sure to check "Add python.exe to PATH" during installation.
    set "EXIT_CODE=1"
    goto :done
)

winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
if %errorlevel% neq 0 (
    echo [ERROR] winget install failed. Please install Python 3.10+ from: https://www.python.org/downloads/
    set "EXIT_CODE=1"
    goto :done
)

echo.
echo [OK] Python installed! Close and reopen your terminal (or Antigravity) so PATH refreshes,
echo      then re-run setup.bat to verify the engine.
set "EXIT_CODE=0"
goto :done

:verify_engine
%PY_CMD% -m py_compile engine\gm.py
if %errorlevel% neq 0 (
    echo [ERROR] Engine syntax check failed.
    set "EXIT_CODE=1"
    goto :done
)

:: Bootstrap blank local override files from templates if missing
if not exist "generic-character.md" if exist "templates\overrides\generic-character.md" (
    copy /y "templates\overrides\generic-character.md" "generic-character.md" >nul
)
if not exist "generic-world.md" if exist "templates\overrides\generic-world.md" (
    copy /y "templates\overrides\generic-world.md" "generic-world.md" >nul
)
if not exist "seed-overrides.json" if exist "templates\overrides\seed-overrides.json" (
    copy /y "templates\overrides\seed-overrides.json" "seed-overrides.json" >nul
)

if not "%PY_CMD%"=="python" (
    echo [NOTE] "python" command did not resolve to 3.10+ directly, only "py -3".
    echo        Antigravity hooks invoke "python", so ensure python.exe is on PATH.
)

echo [OK] GM Engine ready.
echo.
%PY_CMD% engine\gm.py guide
set "EXIT_CODE=0"

:done
if /i not "%~1"=="--no-pause" (
    echo %cmdcmdline% | find /i "/c" >nul && pause
)
exit /b %EXIT_CODE%
