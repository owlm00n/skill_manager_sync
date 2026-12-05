@echo off
setlocal EnableExtensions
title Stop Skills Sync Manager

cd /d "%~dp0"
set "PORT=8780"

echo.
echo  Skills Sync Manager - Stop
echo  ==========================
echo.

set "FOUND=0"
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr ":%PORT% " ^| findstr "LISTENING"') do (
    echo  [i] Killing PID %%a
    taskkill /PID %%a /F >nul 2>&1
    set "FOUND=1"
)

if "%FOUND%"=="0" (
    echo  [i] No service on port %PORT%
) else (
    echo  [i] Stopped
)
echo.
timeout /t 2 >nul
