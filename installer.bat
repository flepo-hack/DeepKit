@echo off
setlocal EnableExtensions EnableDelayedExpansion
title DeepKit Installer - M5StickS3
color 0B

set "BASE=https://raw.githubusercontent.com/flepo-hack/DeepKit/deepkit-custom-firmware"

echo ============================================================
echo   DeepKit installer for M5StickS3 (ESP32-S3, 8 MB flash)
echo ============================================================
echo.
echo Select the firmware:
echo   1 = Full  - every menu (RF, NRF24, LoRa, FM, GPS, RFID, Ethernet)
echo   2 = Lite  - bare StickS3; external-module menus removed (default)
echo.
echo The installer cannot detect modules over USB. Choose Lite unless you
echo really have RF / NRF24 / LoRa / FM / GPS / RFID / Ethernet hardware.
echo.
set "MODE="
set /p "MODE=Choose [1/2] (default 2): "
if not defined MODE set "MODE=2"
if "%MODE%"=="1" (
    set "FW=DeepKit-M5StickS3-8MB.bin"
) else (
    set "FW=DeepKit-M5StickS3-8MB-lite.bin"
)
set "URL=%BASE%/%FW%"
echo Using %FW%

rem ---- Python -------------------------------------------------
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
echo Using Python: %PY%

rem ---- esptool ------------------------------------------------
echo Installing or updating esptool...
%PY% -m pip install --upgrade --quiet esptool
if errorlevel 1 (
    echo Could not install esptool. Check your internet connection.
    pause
    exit /b 1
)

rem ---- firmware -----------------------------------------------
if exist "%FW%" (
    echo Found local %FW%
) else (
    echo Downloading %FW% ...
    where curl >nul 2>nul
    if not errorlevel 1 (
        curl -L --fail --output "%FW%" "%URL%"
    )
    if not exist "%FW%" (
        powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri '%URL%' -OutFile '%FW%'"
    )
)
if not exist "%FW%" (
    echo Download failed.
    pause
    exit /b 1
)
for %%A in ("%FW%") do set "SIZE=%%~zA"
if %SIZE% LSS 3000000 (
    echo The firmware file looks too small (%SIZE% bytes^).
    pause
    exit /b 1
)
echo Firmware: %FW% (%SIZE% bytes)

rem ---- COM port -----------------------------------------------
echo.
echo Available serial ports:
powershell -NoProfile -Command "Get-WmiObject Win32_SerialPort | ForEach-Object { '  ' + $_.DeviceID + '  ' + $_.Name }" 2>nul
echo.
set "PORT="
set /p "PORT=Enter the M5StickS3 COM port (for example COM3): "
if not defined PORT set "PORT=COM3"

rem ---- flash --------------------------------------------------
echo.
echo Flashing %PORT% ...
%PY% -m esptool --chip esp32s3 --port %PORT% --baud 921600 write-flash 0x0 "%FW%"
if errorlevel 1 (
    echo.
    echo Retrying at 115200 baud...
    %PY% -m esptool --chip esp32s3 --port %PORT% --baud 115200 write-flash 0x0 "%FW%"
)
if errorlevel 1 (
    echo.
    echo Retrying with the esptool 4.x command name...
    %PY% -m esptool --chip esp32s3 --port %PORT% --baud 115200 write_flash 0x0 "%FW%"
)
if errorlevel 1 (
    echo.
    echo Flash failed. Please check:
    echo   1. Use a USB-C data cable, not a charge-only cable.
    echo   2. Close other serial monitors.
    echo   3. Hold the M5 button while plugging the stick in, then run again.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   Done! DeepKit is installed.
echo   Unplug the stick and press the power button.
echo ============================================================
pause
endlocal
