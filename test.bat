@echo off
setlocal EnableExtensions
title TinyASR for OpenWhisper - Test
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Not installed yet. Double-click install.bat first.
    echo [خطا] هنوز نصب نشده است. اول install.bat را اجرا کنید.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" scripts\test_client.py
pause
exit /b %errorlevel%
