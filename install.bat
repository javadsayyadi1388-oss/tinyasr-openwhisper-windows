@echo off
setlocal EnableExtensions
title TinyASR for OpenWhisper - Install
cd /d "%~dp0"

echo ============================================================
echo  TinyASR for OpenWhisper - one-time install
echo  نصب یک‌باره - فقط همین یک بار به اینترنت نیاز است
echo ============================================================
echo.

rem --- 1) Find Python 3.12+ (64-bit) -----------------------------------
set "PYLAUNCHER="
py -3.12 -c "import sys" >nul 2>nul && set "PYLAUNCHER=py -3.12"
if not defined PYLAUNCHER (
    py -3 -c "import sys" >nul 2>nul && set "PYLAUNCHER=py -3"
)
if not defined PYLAUNCHER (
    python -c "import sys" >nul 2>nul && set "PYLAUNCHER=python"
)
if not defined PYLAUNCHER goto :no_python

%PYLAUNCHER% -c "import struct,sys; sys.exit(0 if sys.version_info>=(3,12) and struct.calcsize('P')==8 else 1)"
if errorlevel 1 goto :no_python
for /f "delims=" %%v in ('%PYLAUNCHER% -c "import sys; print(sys.version.split()[0])"') do set "PYVER=%%v"
echo Python %PYVER% found. / پایتون پیدا شد.
echo.

rem --- 2) Create the virtual environment (idempotent) ------------------
if not exist ".venv\Scripts\python.exe" (
    echo Creating .venv ...
    %PYLAUNCHER% -m venv .venv
    if errorlevel 1 goto :fail
) else (
    echo .venv already exists, reusing it.
)
set "VPY=.venv\Scripts\python.exe"

rem --- 3) Install packages ---------------------------------------------
echo Upgrading pip ...
"%VPY%" -m pip install --upgrade pip
if errorlevel 1 goto :fail

echo Installing server packages ...
"%VPY%" -m pip install -r requirements.txt
if errorlevel 1 goto :fail

echo Installing TinyASR (Windows wheel) ...
"%VPY%" -m pip install "https://github.com/javadsayyadi1388-oss/tinyasr-openwhisper-windows/releases/latest/download/tinyasr-0.2.0-cp312-abi3-win_amd64.whl"
if errorlevel 1 goto :fail

rem --- 4) Download model files (verified by SHA-256) -------------------
echo Downloading model files (about 32 MB, one time only) ...
"%VPY%" scripts\download_models.py
if errorlevel 1 goto :fail

echo.
echo ============================================================
echo  Install finished. / نصب تمام شد.
echo.
echo  Next steps:
echo    1. Double-click start.bat  (keep that window open)
echo    2. In OpenWhisper choose: Custom server
echo         Base URL : http://127.0.0.1:8001/v1
echo         Model    : tinyasr-en-fa
echo         API key  : leave blank
echo         Language : Auto   (do NOT pick English)
echo    3. Optional: double-click test.bat to check everything.
echo ============================================================
pause
exit /b 0

:no_python
echo.
echo [ERROR] Python 3.12 or newer (64-bit) was not found.
echo         Please install it from https://www.python.org/downloads/windows/
echo         and tick "Add python.exe to PATH", then run install.bat again.
echo.
echo [خطا] پایتون 3.12 یا جدیدتر (64 بیتی) پیدا نشد.
echo        از https://www.python.org/downloads/windows/ نصبش کنید،
echo        گزینه Add python.exe to PATH را بزنید و دوباره install.bat را اجرا کنید.
pause
exit /b 1

:fail
echo.
echo [ERROR] Install failed. Check your internet connection and run
echo         install.bat again - it is safe to re-run.
echo [خطا] نصب کامل نشد. اینترنت را بررسی کنید و دوباره install.bat را اجرا کنید؛
echo        اجرای دوباره امن است.
pause
exit /b 1
