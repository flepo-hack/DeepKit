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

- **Nyx** - 18 hand-built **4-bit colour** frames at **64x64**: a full-body
  2D pixel-art cat (head, body, legs, paws, tail) with a purple face, pink
  ears/eyes, white whiskers, magenta stripes and a pink nose. Poses: sit,
  breathe, blink, walk, play, chase, sleep curled, stretch, yawn, groom.
  The cat **moves on its own**: it walks, bats the ball, chases it, grooms,
  stretches, yawns and sleeps. It runs at 80 MHz, 90 ms ticks and skips
  redraws when nothing moves.
- **Boot** - the cat walks in, a glowing ball rolls in, Nyx bats it, then it
  settles into a glowing purple, breathing cat with orbiting sparks. Any key
  skips. No text overlays.
- **Web UI** - start it from **System -> Web UI** or **WiFi -> Web UI**.
  AP: `DeepKitNet` / `deepkitnet`, open `http://172.0.0.1` or
  `http://deepkit.local`. Live screen mirror, terminal, file manager,
  upload, system info and reboot from a browser.
- **Epson projector IR** - **IR -> Epson Projector** has the full IRDB
  profile (36 NECext codes) for both `83 55` and `81 03`, a
  `Shutdown (all codes)` blast, and power/freeze/A/V mute shortcuts. HDMI 1
  is `73 8C`; `70 8F` is Video (the old label was wrong).
- **All Bruce modules** - WiFi, Bluetooth, RF, NRF24, LoRa, FM, IR, Ethernet,
  GPS, RFID, Files, Scripts, Clock, Others, Wire Tools and System.
- **Power** - 30 s idle enters real deep sleep (display and radios off; wakes
  on M5 or Side). After 5 s without a key the CPU drops to 120 MHz (half); any
  key restores 240 MHz. Both are in **System -> Power -> Auto Sleep / Idle
  CPU**. Charging keeps it awake.
- **Purple/white UI** - dark purple menu, white text, purple selected row,
  DEEPKIT status bar, System quick row (Clock, Brightness, Web UI, Deep Sleep,
  Flip Screen). Every submenu row is a rounded button with a category icon
  (WiFi, Bluetooth, IR, files, scripts, clock, sleep, power, gear, arrows...);
  the selected button is purple with white text. The Nyx home screen has a
  starfield and a full-body pixel-art cat.

Full list: [`FEATURES.md`](FEATURES.md).
Bugs and limits: [`BUGS.md`](BUGS.md).

## Full vs lite

`installer.bat` and `flash.sh` ask which image to flash:

- **Full** (`DeepKit-M5StickS3-8MB.bin`) - every menu.
- **Lite** (`DeepKit-M5StickS3-8MB-lite.bin`) - RF, NRF24, LoRa, FM, GPS,
  RFID and Ethernet menus are removed from the main menu. Everything else is identical.
  Lite is the default because a bare StickS3 has no external modules.

Current: full **4.85 MB**, lite **4.55 MB** (309 KB smaller).

## Build from source

```bash
source /workspace/.venv-pio/bin/activate   # or install PlatformIO
pio run -e m5stack-sticks3
pio run -e m5stack-sticks3 -t upload
```

The merged 8 MB image is `DeepKit-M5StickS3-8MB.bin`.

## Tests and previews

```bash
python3 tools/test_deepkit_assets.py   # 18 colour frames + 4-bit palette
python3 tools/deepkit_preview.py       # renders screenshots/deepkit_preview.png
python3 tools/gen_menu_shots.py        # renders every menu (52 screens) + contact sheet
python3 tools/gen_deepkit_cat.py       # regenerates the cat assets
```

## License

AGPL-3.0. Based on Bruce (`BruceDevices/firmware`, formerly `pr3y/Bruce`).
See [`LICENSE`](LICENSE).

Use the wireless testing tools only on equipment you own or have permission
to test.
