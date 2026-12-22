# Flashing DeepKit

DeepKit is a single image for the **M5StickS3** (ESP32-S3, 8 MB flash,
240x135). There is no Arduino IDE step and no board selection.

## Latest release

<https://github.com/flepo-hack/DeepKit/releases/latest>

| Asset | Use |
| --- | --- |
| `DeepKit-M5StickS3-8MB.bin` | full image, every module |
| `DeepKit-M5StickS3-8MB-lite.bin` | lite image, bare StickS3 |
| `DeepKit-Flasher-v5.10.1.zip` | Windows: both images, `installer.bat`, `flasher-lite.bat`, `flasher-full.bat`, `flash.py`, `SHA256SUMS` |
| `DeepKit-SDFiles-v5.10.1.zip` | SD card bundle: `BruceIR` `.ir` libraries, Evil Portal templates, `scripts` JS samples, BadUSB scripts, `wordlists`, themes. Unzip to the SD card root. |
| `SHA256SUMS` | checksums for both images |

`flash.py` downloads the latest release images automatically. The SD card
bundle is optional and only needed for the sample files; the firmware works
without a card.

## Pick a route

| Route | Works on | Notes |
| --- | --- | --- |
| `installer.bat` | Windows | Double-click, choose full/lite. Installs esptool automatically. |
| `flasher-lite.bat` / `flasher-full.bat` | Windows | One-click lite or full flash. |
| `./flash.sh` | Linux, macOS | `./flash.sh [port] [full|lite]` |
| `python3 flash.py` | Windows, Linux, macOS, Termux | Auto-detects the port, verifies the image, verifies the flash. |
| `flash-web/index.html` | Chrome / Edge on desktop or ChromeOS | No install. Web Serial. |
| `tools/flash_wifi.py` + M5Launcher | Any device already running M5Launcher | Serves the image over your LAN; install it from the device. |
| Android phone + USB-OTG | Termux or a serial app | `python flash.py --port /dev/ttyACM0` |

## Build a lite image on Windows

Double-click **`build-lite.bat`** in the repository root. It builds the lite
environment, copies `DeepKit-M5StickS3-8MB-lite.bin` and updates
`SHA256SUMS`. Python 3 is required; if PlatformIO is missing the script offers
to install it with pip.

```bat
build-lite.bat
build-lite.bat --check
build-lite.bat --flash --port COM7
```

On Linux/macOS use `python3 tools/build_lite.py` with the same flags. Add
`--mode full` or `--mode both` to build the full image as well.

## USB in one command

```bash
python3 flash.py                 # asks full/lite
python3 flash.py --mode lite     # bare StickS3 (recommended)
python3 flash.py --port COM7     # Windows
python3 flash.py --file my.bin   # flash a local build
python3 flash.py --check         # verify lite (add --mode full)
```

The script downloads the latest release image when needed, checks the size and
SHA256 (release `SHA256SUMS` for downloads, local `SHA256SUMS` for local
files), installs `esptool` if it is missing, auto-detects the port, writes the
image at `0x0` and runs `verify-flash`. `./flash.sh` passes extra options
through to `flash.py`.

## Browser flasher

Open `flash-web/index.html` in Chrome or Edge on a desktop or ChromeOS. The
page uses Web Serial and the vendored esptool-js 0.5.4 bundle
(`flash-web/vendor/`), downloads the image and `SHA256SUMS`, checks the SHA256,
writes the image, reads the flash back and compares the read-back SHA256. It
needs HTTPS or `localhost` (open it from GitHub Pages or run
`python3 -m http.server` in `flash-web/`). "Erase the whole flash first" is an
optional checkbox and is off by default, like `flash.py` without `--erase`.

Android browsers do not expose Web Serial. Use a USB-OTG cable with Termux and
`flash.py`, or use a computer.

## WiFi with M5Launcher

The StickS3 has 8 MB of flash. The DeepKit application is about 4.8 MB, so two
OTA application slots plus the filesystem do not fit; the firmware therefore
has no OTA partition. True in-firmware WiFi/BLE OTA is not possible on this
hardware without removing most of the firmware.

The supported wireless route is **M5Launcher**:

1. Install M5Launcher once over USB (its own installer).
2. On a computer on the same WiFi, run:

   ```bash
   python3 tools/flash_wifi.py --mode lite
   ```

3. Open M5Launcher on the stick, choose **OTA / Install from URL**, and enter
   the URL the script prints (for example `http://192.168.1.20:8000/firmware.bin`).
4. Keep the script running until the install finishes.

`pip install qrcode` adds a QR image at `screenshots/deepkit_flash_qr.png`.

Bluetooth is not used for firmware flashing: the ESP32-S3 ROM bootloader has
no Bluetooth transport. BLE is used by the Web UI/serial features, not by the
flasher.

## Recovery

If the stick does not boot:

1. Unplug it.
2. Hold the power button while plugging the USB-C cable back in.
3. Run the flasher again, or erase first:

   ```bash
   python3 flash.py --erase --mode lite
   ```

If the port does not appear:

- Use a USB-C **data** cable, not a charge-only cable.
- On Linux add yourself to `dialout` and log in again:
  `sudo usermod -aG dialout $USER`.
- Try a lower baud: `python3 flash.py --baud 115200`.
- Close anything else that holds the port (serial monitor, Arduino IDE).

## Images

| Image | Size | Notes |
| --- | --- | --- |
| [`DeepKit-M5StickS3-8MB.bin`](https://github.com/flepo-hack/DeepKit/releases/latest/download/DeepKit-M5StickS3-8MB.bin) | 4,841,696 B | full, every module |
| [`DeepKit-M5StickS3-8MB-lite.bin`](https://github.com/flepo-hack/DeepKit/releases/latest/download/DeepKit-M5StickS3-8MB-lite.bin) | 4,371,664 B | lite, bare-StickS3 scope |

`SHA256SUMS` contains the checksums of both images. To rebuild the Windows
flasher pack, run `python3 tools/package_flasher.py` (version in `VERSION`); it
verifies both images against `SHA256SUMS` before writing the zip.
