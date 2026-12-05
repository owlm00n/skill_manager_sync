@echo off
setlocal EnableExtensions
title Skills Sync Manager

cd /d "%~dp0"
set "PORT=8780"
set "URL=http://127.0.0.1:%PORT%"

echo.
echo  Skills Sync Manager - Launcher
echo  ==============================
echo.

rem -- 1. Already running? Just open the browser --
netstat -ano 2>nul | findstr ":%PORT% " | findstr "LISTENING" >nul
if not errorlevel 1 (
    echo  [i] Service already running. Opening browser...
    start "" "%URL%"
    echo  [i] URL: %URL%
    echo.
    pause
    exit /b 0
)

rem -- 2. Detect Python 3.8+ (prefer py -3, then python) --
set "PY="
where py >nul 2>&1
if not errorlevel 1 (
    py -3 -c "import sys; assert sys.version_info >= (3,8)" >nul 2>&1
    if not errorlevel 1 set "PY=py -3"
)
if not defined PY (
    where python >nul 2>&1
    if not errorlevel 1 (
        python -c "import sys; assert sys.version_info >= (3,8)" >nul 2>&1
        if not errorlevel 1 set "PY=python"
    )
)
if not defined PY (
    echo  [x] Python 3.8+ not found.
    echo      Install Python and check "Add Python to PATH", then retry.
    echo.
    pause
    exit /b 1
)

rem -- 3. Open browser after 2s (wait for server) --
start "" /B powershell -NoProfile -Command "Start-Sleep -Seconds 2; Start-Process '%URL%'"

rem -- 4. Run server in foreground: this window shows logs, close it to stop --
echo  [i] Python: %PY%
echo  [i] Starting server: %URL%
echo  [i] Close this window or press Ctrl+C to stop
echo.
%PY% web-ui.py %PORT%

echo.
echo  [i] Server stopped.
exit /b 0
