@echo off
setlocal EnableExtensions
title DeepKit Flasher - M5StickS3 (8 MB)
cd /d "%~dp0"

set "ROOT=%~dp0"
set "BIN=%ROOT%dist\DeepKit-M5StickS3-8MB.bin"
set "SKETCH=%ROOT%firmware\MomentumS3"
set "WORK=%LOCALAPPDATA%\DeepKit"
set "FQBN=esp32:esp32:esp32s3:FlashSize=8M,PSRAM=enabled,PartitionScheme=default_8MB,USBMode=default,CDCOnBoot=default"
set "ACLI=%WORK%\arduino-cli.exe"
set "ESPTOOL="
set "ESPTOOL_ARGS="
set "PORT="

if not exist "%WORK%" mkdir "%WORK%" >nul 2>nul

echo ============================================================
echo   DeepKit BIOS 5.2  -  M5StickS3 8 MB firmware flasher
echo ============================================================
echo.

if /I "%~1"=="--build" goto BUILD
if /I "%~1"=="build" goto BUILD
if not exist "%BIN%" goto BUILD

echo [1/3] Using bundled firmware:
echo       %BIN%
echo.
goto FIND_ESPTOOL

:BUILD
echo [1/3] Building from source (this can take several minutes)...
call :GET_ARDUINO_CLI
if errorlevel 1 goto FAIL
"%ACLI%" config init --overwrite >nul 2>nul
"%ACLI%" config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json >nul 2>nul
"%ACLI%" core update-index
"%ACLI%" core install esp32:esp32@3.3.0
if errorlevel 1 goto FAIL
"%ACLI%" lib install M5Unified@0.3.1
"%ACLI%" lib install M5GFX@0.3.1
"%ACLI%" lib install IRremoteESP8266@2.9.0
if errorlevel 1 goto FAIL
echo Compiling...
"%ACLI%" compile --fqbn "%FQBN%" --build-property upload.maximum_size=6291456 --output-dir "%WORK%\build" "%SKETCH%"
if errorlevel 1 goto FAIL
set "BIN=%WORK%\build\MomentumS3.ino.merged.bin"
if not exist "%BIN%" (
  echo       Merged image not produced; the build is incomplete.
  goto FAIL
)
echo.
goto FIND_ESPTOOL

:FIND_ESPTOOL
echo [2/3] Looking for esptool...
where esptool >nul 2>nul
if not errorlevel 1 (
  set "ESPTOOL=esptool"
  goto ESPTOOL_OK
)
if exist "%WORK%\esptool\esptool-windows-amd64\esptool.exe" (
  set "ESPTOOL=%WORK%\esptool\esptool-windows-amd64\esptool.exe"
  goto ESPTOOL_OK
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import esptool" >nul 2>nul
  if not errorlevel 1 (
    set "ESPTOOL=py"
    set "ESPTOOL_ARGS=-3 -m esptool"
    goto ESPTOOL_OK
  )
)
where python >nul 2>nul
if not errorlevel 1 (
  python -c "import esptool" >nul 2>nul
  if not errorlevel 1 (
    set "ESPTOOL=python"
    set "ESPTOOL_ARGS=-m esptool"
    goto ESPTOOL_OK
  )
)
echo       Downloading portable esptool (about 64 MB, once)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri 'https://github.com/espressif/esptool/releases/download/v5.7.0/esptool-v5.7.0-windows-amd64.zip' -OutFile '%TEMP%\deepkit-esptool.zip'"
if errorlevel 1 (
  echo       Download failed. Install Python 3 and run: python -m pip install esptool
  goto FAIL
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Force '%TEMP%\deepkit-esptool.zip' '%WORK%\esptool'"
if not exist "%WORK%\esptool\esptool-windows-amd64\esptool.exe" (
  echo       Could not unpack esptool.
  goto FAIL
)
set "ESPTOOL=%WORK%\esptool\esptool-windows-amd64\esptool.exe"

:ESPTOOL_OK
echo       esptool: %ESPTOOL% %ESPTOOL_ARGS%
echo.
echo [3/3] Detecting the M5StickS3...
set "PS1=%TEMP%\deepkit_port.ps1"
> "%PS1%" echo $p = [System.IO.Ports.SerialPort]::GetPortNames()
>>"%PS1%" echo if (-not $p) { exit 1 }
>>"%PS1%" echo $p
set /a NPORTS=0
for /f "usebackq delims=" %%P in (`powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" 2^>nul`) do (
  set /a NPORTS+=1
  if not defined PORT set "PORT=%%P"
  echo       found %%P
)
if not defined PORT (
  echo.
  echo   No serial port found.
  echo   1. Use a USB-C *data* cable (not charge-only).
  echo   2. Plug the stick into the PC and wait a few seconds.
  echo   3. On Windows 10/11 no driver is needed (native USB-Serial/JTAG).
  echo   4. Run this file again.
  goto FAIL
)
if %NPORTS% GTR 1 (
  echo.
  set /p PORT=Multiple ports found. Type the M5StickS3 port, e.g. COM5: 
)
echo.
echo Flashing %PORT% ... do not unplug the device.
"%ESPTOOL%" %ESPTOOL_ARGS% --chip esp32s3 --port "%PORT%" --baud 921600 --before default_reset --after hard_reset write_flash -z 0x0 "%BIN%"
if not errorlevel 1 goto DONE
echo.
echo First attempt failed - retrying at 460800 baud...
"%ESPTOOL%" %ESPTOOL_ARGS% --chip esp32s3 --port "%PORT%" --baud 460800 --before default_reset --after hard_reset write_flash -z 0x0 "%BIN%"
if not errorlevel 1 goto DONE
echo.
echo Still failing. Try this:
echo   - Hold the side button while plugging in (download mode), then run again.
echo   - Close other programs that use %PORT% (Arduino IDE, serial monitors).
echo   - Try another USB-C cable / port.
goto FAIL

:DONE
echo.
echo ============================================================
echo   Done! DeepKit BIOS 5.2 is on the stick.
echo   It reboots and shows the DeepKit BIOS splash, then Nyx.
echo   Press M5 = menu, side = down, long-press = back.
echo ============================================================
echo.
pause
exit /b 0

:GET_ARDUINO_CLI
if exist "%ACLI%" exit /b 0
echo       Downloading arduino-cli...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri 'https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Windows_64bit.zip' -OutFile '%TEMP%\deepkit-acli.zip'"
if errorlevel 1 exit /b 1
powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -Force '%TEMP%\deepkit-acli.zip' '%WORK%'"
if not exist "%ACLI%" exit /b 1
exit /b 0

:FAIL
echo.
echo Flash failed. Nothing was damaged; the stick still works.
pause
exit /b 1
