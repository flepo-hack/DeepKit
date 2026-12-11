@echo off
setlocal EnableExtensions
title DeepKit Installer - M5StickS3
color 0B
echo ============================================================
echo   DeepKit installer for M5StickS3 (ESP32-S3, 8 MB flash)
echo ============================================================
echo.
echo Select the firmware:
echo   1 = Full  - every menu (RF, NRF24, LoRa, FM, GPS, RFID, Ethernet)
echo   2 = Lite  - bare StickS3; external-module menus removed (default)
echo.
set "MODE="
if /i "%~1"=="--lite" set "MODE=lite"
if /i "%~1"=="--full" set "MODE=full"
if defined MODE goto have_mode
set "MODE=lite"
set /p "CHOICE=Choose [1/2] (default 2): "
if "%CHOICE%"=="1" set "MODE=full"
:have_mode

set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
    where python >nul 2>nul
    if not errorlevel 1 set "PY=python"
)
if not defined PY (
    echo Python 3 was not found.
    echo Install it from https://www.python.org/downloads/windows/
    echo Tick "Add Python to PATH" during setup, then run this file again.
    start "" "https://www.python.org/downloads/windows/"
    pause
    exit /b 1
)

echo.
echo Plug the stick in with a USB-C data cable.
echo.
%PY% "%~dp0flash.py" --mode %MODE%
if errorlevel 1 (
    echo.
    echo Flashing failed. Hold the power button while plugging the stick in,
    echo then run this installer again.
    pause
    exit /b 1
)
echo.
echo All done. Unplug the stick and press the power button.
pause
