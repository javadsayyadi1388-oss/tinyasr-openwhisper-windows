@echo off
setlocal EnableExtensions
title TinyASR for OpenWhisper - Server (127.0.0.1:8001)
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Not installed yet. Double-click install.bat first.
    echo [خطا] هنوز نصب نشده است. اول install.bat را اجرا کنید.
    pause
    exit /b 1
)
if not exist "models\en-fa.tzf.gz" goto :no_models
if not exist "models\silero_vad.onnx.gz" goto :no_models

echo Starting TinyASR server on http://127.0.0.1:8001
echo Keep this window open while you use OpenWhisper.
echo برای بستن سرور این پنجره را ببندید یا stop.bat را اجرا کنید.
echo.
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8001
echo.
echo Server stopped. / سرور متوقف شد.
pause
exit /b 0

:no_models
echo [ERROR] Model files are missing in the models folder.
echo         Run install.bat again to download them.
echo [خطا] فایل‌های مدل در پوشه models نیستند. دوباره install.bat را اجرا کنید.
pause
exit /b 1
