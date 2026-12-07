@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title DeepKit lite builder

set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
    where python >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    echo.
    echo Python 3 was not found.
    echo Install it from https://www.python.org/downloads/ and enable "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

echo DeepKit lite builder
echo Repository: %CD%
echo Python:     %PY%
echo.

%PY% "%~dp0tools\build_lite.py" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="3" goto after_pio

echo.
echo PlatformIO is not installed.
choice /C YN /M "Install PlatformIO now with pip"
if errorlevel 2 goto failed
%PY% -m pip install -U platformio
if errorlevel 1 goto failed
%PY% "%~dp0tools\build_lite.py" %*
set "RC=%ERRORLEVEL%"

:after_pio
if not "%RC%"=="0" goto failed

echo.
echo Lite build finished. Image: DeepKit-M5StickS3-8MB-lite.bin
if "%~1"=="" pause
exit /b 0

:failed
echo.
echo Lite build failed with exit code %RC%.
pause
exit /b %RC%
