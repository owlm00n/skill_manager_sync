@echo off
setlocal
cd /d "%~dp0"
python vault_server.py
if errorlevel 1 pause
