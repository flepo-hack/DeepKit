# DeepKit

Unofficial firmware for the **M5StickS3** (ESP32-S3, 8 MB flash, 240x135),
built from the real Bruce firmware source (AGPL-3.0) with a procedural 2.5D
cat mascot (Nyx), a browser Web UI and an Epson projector remote.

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

- **Boot logo** - the supplied boot image (**DeepKit** + front cat head +
  **BOOTING...** on a purple starfield) shown portrait (135x240) at boot.
  The cat is the original art, not redrawn. Any key skips it.
- **Home / Nyx** - a 2.5D cat drawn entirely from primitives (no sprite or
  image assets): she breathes, blinks, chases a bouncing yarn ball, hisses in
  a spray of dots, licks her paw, curls up with Zzz and talks in speech
  bubbles ("Hi! Hold = menu" on entry, then "Funny, right?", "Nice night."
  and other random lines). **M5**
  throws the yarn, **Side** cycles the mood, and **holding either button**
  slides the category rail in from the right. The yarn score (0-9, drawn as
  `3/9` next to a yarn ball) survives deep sleep (RTC memory).
- **Category rail** - slides over the cat scene from the right: **Wireless**
  (WiFi, Bluetooth, RF, NRF24, LoRa, FM, Ethernet), **IR Remote** (TV-B-Gone,
  Epson, Custom IR, IR Read, Jammer), **Files** (LittleFS/SD, Scripts),
  **Tools** (Others, Clock, Wire Tools, GPS, RFID), **Nyx**, **System** and
  **All apps**. M5/Side move the highlight, holding M5 opens the category,
  holding Side backs out, and All apps opens the classic 3x2 tile grid.
- **All apps grid** - the original category view: six tiles in a 3x2 grid
  with a footer line (M5 next, Side prev). Each tile opens a one-level
  submenu and returns to the grid on Back.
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
- **Power** - 30 s idle enters real deep sleep: the display and backlight go
  off, WiFi is stopped and the Bluetooth controller is disabled before
  `esp_deep_sleep_start()`, and the stick wakes on M5 or Side. Nyx runs at
  80 MHz and repaints only dirty rectangles. After 5 s without a key the rest
  of the UI drops to 120 MHz (half); any key restores 240 MHz. Both are in
  **System -> Power -> Auto Sleep / Idle CPU**. Charging keeps it awake.
- **Purple/white UI** - dark purple menu, white text, purple selected row,
  DEEPKIT status bar, System quick row (Clock, Brightness, Web UI, Deep Sleep,
  Flip Screen). Every submenu row is a rounded button with a category icon
  (WiFi, Bluetooth, IR, files, scripts, clock, sleep, power, gear, arrows...);
  the selected button is purple with white text. The home screen is the Nyx
  cat scene over a night-sky backdrop.

Full list: [`FEATURES.md`](FEATURES.md).
Bugs and limits: [`BUGS.md`](BUGS.md).

## Full vs lite

`installer.bat` and `flash.sh` ask which image to flash:

- **Full** (`DeepKit-M5StickS3-8MB.bin`) - every menu.
- **Lite** (`DeepKit-M5StickS3-8MB-lite.bin`) - RF, NRF24, LoRa, FM, GPS,
  RFID and Ethernet menus are removed from the main menu. Everything else is identical.
  Lite is the default because a bare StickS3 has no external modules.

Current: full **4.86 MB**, lite **4.55 MB** (308 KB smaller). The Nyx scene is
drawn from primitives, so the whole cat and its category rail cost only a few
kilobytes of flash; there are no sprite assets in the image. The boot logo
keeps the supplied art in a 256-colour palette (24 KB instead of 49 KB), which
is why both images are about 24 KB smaller than earlier builds. The full app
uses 95% of its 5 MB partition and the lite app 89%, which is why lite exists.

## Build from source

```bash
python3 -m venv .venv
.venv/bin/pip install platformio
.venv/bin/pio run -e m5stack-sticks3
.venv/bin/pio run -e m5stack-sticks3 -t upload
```

The merge step writes `Bruce-m5stack-sticks3.bin`; the shipped
`DeepKit-M5StickS3-8MB.bin` is a copy of that file (the lite build writes
`Bruce-m5stack-sticks3-lite.bin`, copied to `DeepKit-M5StickS3-8MB-lite.bin`).

## Tests and previews

```bash
python3 tools/deepkit_preview.py   # Nyx states + rail + cut-outs -> screenshots/nyx/
python3 tools/gen_menu_shots.py    # every menu -> deepkit_all_menus.png contact sheet
python3 tools/test_boot_logo.py    # boot logo palette/index check
```

These need Pillow (`pip install pillow`). The previews draw the same
primitives and palette as `src/core/deepkit_ui.cpp`; they are a host-side
render, not proof of on-device output.

## Screenshots

Every cat state, the side category rail and the boot/deep-sleep screens are
in one sheet: [`screenshots/nyx_gallery.png`](screenshots/nyx_gallery.png).
The individual 2x panels are in [`screenshots/nyx/`](screenshots/nyx/) and the
1x firmware-sized renders in `screenshots/deepkit_nyx_*.png`. All of them are
host-side previews of the same drawing code, not device photos.

## License

AGPL-3.0. Based on Bruce (`BruceDevices/firmware`, formerly `pr3y/Bruce`).
See [`LICENSE`](LICENSE).

Use the wireless testing tools only on equipment you own or have permission
to test.
