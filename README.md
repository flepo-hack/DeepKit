# DeepKit

Unofficial firmware for the **M5StickS3** (ESP32-S3, 8 MB flash, 240x135),
built from the real Bruce firmware source (AGPL-3.0) with a pixel-art cat
mascot, a browser Web UI and an Epson projector remote.

## Quick start (Windows)

1. Plug the stick into the PC with a USB-C **data** cable.
2. Double-click **`installer.bat`**.
3. Enter the COM port when asked (for example `COM3`).

The installer installs `esptool`, downloads `DeepKit-M5StickS3-8MB.bin` and
flashes it at `0x0`. No Arduino IDE, no manual board selection.

## Manual flash (any OS)

```bash
python3 -m esptool --chip esp32s3 --port /dev/ttyACM0 --baud 921600 \
  write-flash 0x0 DeepKit-M5StickS3-8MB.bin
```

## What is inside

- **Nyx** - 18 hand-built 64x64 pixel-art frames (sit, breathe, blink, walk,
  play, chase, sleep, stretch, yawn, groom). The cat **moves on its own**: it
  walks with a bouncing ball, bats it, chases it, grooms, stretches, yawns and
  sleeps. It runs at 80 MHz, 90 ms ticks and skips redraws when nothing moves.
- **Boot** - the cat walks in, a glowing ball rolls in, the cat bats it, then
  it settles into a glowing, breathing logo with orbiting sparks. Any key
  skips. No text overlays.
- **Web UI** - start it from **System -> Web UI** or **WiFi -> Web UI**.
  AP: `DeepKitNet` / `deepkitnet`, open `http://172.0.0.1` or
  `http://deepkit.local`. Live screen mirror, terminal, file manager,
  upload, system info and reboot from a browser.
- **Epson projector IR** - **IR -> Epson Projector** has 29 real NECext
  codes: power, power off, HDMI, USB, LAN/screen mirror, menu, arrows,
  freeze, mute, zoom and more.
- **All Bruce modules** - WiFi, Bluetooth, RF, NRF24, LoRa, FM, IR, Ethernet,
  GPS, RFID, Files, Scripts, Clock, Others, Wire Tools and System.
- **Deep sleep** - 30 s idle on the main menu enters real deep sleep and
  wakes on M5 or Side. Charging keeps it awake.
- **Navy/cyan UI** - icon grid with a filled rounded selection, DEEPKIT
  status bar, System quick row (Clock, Brightness, Web UI, Deep Sleep,
  Flip Screen).

Full list: [`FEATURES.md`](FEATURES.md).
Bugs and limits: [`BUGS.md`](BUGS.md).

## Full vs lite

`installer.bat` and `flash.sh` ask which image to flash:

- **Full** (`DeepKit-M5StickS3-8MB.bin`) - every menu.
- **Lite** (`DeepKit-M5StickS3-8MB-lite.bin`) - RF, NRF24, LoRa, FM, GPS,
  RFID and Ethernet menus are removed from the main menu. Everything else is identical.
  Lite is the default because a bare StickS3 has no external modules.

## Build from source

```bash
source /workspace/.venv-pio/bin/activate   # or install PlatformIO
pio run -e m5stack-sticks3
pio run -e m5stack-sticks3 -t upload
```

The merged 8 MB image is `DeepKit-M5StickS3-8MB.bin`.

## Tests and previews

```bash
python3 tools/test_deepkit_assets.py   # 18 frames + decoder round-trip
python3 tools/deepkit_preview.py       # renders screenshots/deepkit_preview.png
python3 tools/gen_menu_shots.py        # renders every menu + contact sheet
python3 tools/gen_deepkit_cat.py       # regenerates the cat assets
```

## License

AGPL-3.0. Based on Bruce (`BruceDevices/firmware`, formerly `pr3y/Bruce`).
See [`LICENSE`](LICENSE).

Use the wireless testing tools only on equipment you own or have permission
to test.
