@echo off
setlocal EnableExtensions
title TinyASR for OpenWhisper - Stop
cd /d "%~dp0"

set "FOUND="
for /f "tokens=5" %%p in ('netstat -ano ^| findstr /r /c:":8001 .*LISTENING"') do (
    echo Stopping server process %%p ...
    taskkill /pid %%p /f >nul 2>nul
    set "FOUND=1"
)
if defined FOUND (
    echo Server stopped. / سرور متوقف شد.
) else (
    echo No server was running on port 8001. / سروری روی پورت 8001 در حال اجرا نبود.
)
pause
exit /b 0
