# DeepKit

Unofficial firmware for the **M5StickS3** (ESP32-S3, 8 MB flash, 240x135),
built from the real Bruce firmware source (AGPL-3.0) with a boot-cat home
screen, a browser Web UI and an Epson projector remote.

DeepKit is the cat: **Nyx**, the v5 boot Nyx glyph: a black cat with black eyes and a
white outline. The same static cat is the boot screen and the home
screen; the small **DeepKit / S3** wordmark sits under it. **M5** opens the category rail;
**Side** leaves the home screen and returns to the normal main menu. The UI
uses one 16x16 icon set, a near-black navy palette, a red menu accent and
mint/cyan highlights, so every menu, status icon and button belongs to the
same system.

## Download

Latest release: <https://github.com/flepo-hack/DeepKit/releases/latest>

- **Full** image: `DeepKit-M5StickS3-8MB.bin`
- **Lite** image: `DeepKit-M5StickS3-8MB-lite.bin`
- **Windows flasher pack**: `DeepKit-Flasher-v5.7.6.zip` (both images + installer + `flash.py` + checksums)
- **Checksums**: `SHA256SUMS`

## Quick start (Windows)

1. Plug the stick into the PC with a USB-C **data** cable.
2. Download the flasher pack from the latest release and extract it.
3. Double-click **`installer.bat`**, or use **`flasher-lite.bat`** / **`flasher-full.bat`** for a one-click choice.
4. Choose **Full** or **Lite** (Lite is the default).

The installer installs `esptool` if needed, downloads the image, flashes it at
`0x0`, verifies it and tells you when to press the power button. No Arduino
IDE, no board selection.

## Flash (any OS)

```bash
python3 flash.py                 # interactive full/lite choice
python3 flash.py --mode lite     # bare StickS3
./flash.sh /dev/ttyACM0 lite     # Linux/macOS shortcut
```

`flash.py` auto-detects the port, checks the image and SHA256, installs
`esptool` if it is missing, writes the image and verifies it. There is also a
no-install browser flasher (`flash-web/index.html`, Chrome/Edge on desktop or
ChromeOS) and a WiFi route through M5Launcher
(`python3 tools/flash_wifi.py --mode lite`).

Full guide, phone/Termux steps, recovery and the 8 MB partition limit:
[`FLASHING.md`](FLASHING.md).

## What is inside

- **Boot** - the v5 boot Nyx sits above the DeepKit wordmark, which types
  itself in with a cursor, and a progress bar fills. Any key skips it. The cat
  is the `DK_ICON_CAT` glyph drawn at 64px with a white outline and black eyes;
  the rest of the screen is drawn from primitives, so the boot layer stays
  small.
- **Home / Nyx** - the same v5 boot Nyx, with the small **DeepKit / S3**
  wordmark underneath. There is no typing scene, laptop, terminal or paw
  animation.
  - **M5** short or long: slide the category rail in from the right.
  - **Side** short or long: leave Nyx and open the normal main menu.
  - In the rail: **M5** next, **Side** previous, **hold M5** selects, **hold Side** closes.
  - The configured idle timeout still enters real deep sleep; the home screen
    is static, so it cannot keep the stick awake on its own.
- **Category rail** - **Wireless** (WiFi, Bluetooth, RF, NRF24, LoRa, FM,
  Ethernet), **IR Remote** (TV-B-Gone, Epson, Custom IR, IR Read, Jammer),
  **Files** (LittleFS/SD, Scripts), **Hardware** (Extras, Clock, Pin Tools, GPS,
  RFID), **Nyx**, **System** and **All apps**. M5 next, Side previous, hold M5
  opens, hold Side backs out. Each row has its own icon and a clear selected
  state.
- **All apps grid** - six rounded cards in a 3x2 grid, each with the shared
  icon, a label and a cyan top accent on the selected card. Each tile opens a
  one-level submenu and returns to the grid on Back.
- **Menus** - every list row is a rounded card with a 14x14 icon badge, a
  selected accent bar and a chevron. Carousel menus put the focused label on a
  soft card. Dialog buttons are pills with a visible selected state. Status
  icons (SD, GPS, WiFi, Web UI, BLE, WireGuard) use the same icon set.
- **Web UI** - **System -> Web UI** or **WiFi -> Web UI**. AP:
  `DeepKitNet` / `deepkitnet`, open `http://172.0.0.1` or
  `http://deepkit.local`. Live screen mirror, terminal, file manager, upload,
  system info and reboot from a browser.
- **Epson projector IR** - **IR -> Epson Projector** has the verified
  EB-695Wi table (34 NECext codes) on `83 55`, the confirmed `81 03` power
  toggle (`F0 0F`), and a safe discrete-off shutdown. HDMI 1 is `73 8C`;
  `70 8F` is Video / HDMI.
- **All Bruce modules** - WiFi, Bluetooth, RF, NRF24, LoRa, FM, IR, Ethernet,
  GPS, RFID, Files, Scripts, Clock, Extras, Pin Tools and System.
- **Power** - 30 s idle enters real deep sleep: display and backlight off,
  WiFi stopped, Bluetooth controller disabled, wake on M5 or Side. The home
  screen is static and runs at 80 MHz. After 3 s without a key the rest of the
  UI drops to the configured idle clock (80 MHz by default); any key restores
  240 MHz. **System -> Power** adds one-press **Battery Saver** (15 s sleep,
  80 MHz, 60% brightness, 30 s dimmer) and **Balanced** presets.

Full list: [`FEATURES.md`](FEATURES.md). Bugs and limits: [`BUGS.md`](BUGS.md).

## Full vs lite

`installer.bat`, `flasher-lite.bat`, `flasher-full.bat`, `flash.sh`, `flash.py`
and the browser flasher let you choose:

- **Full** (`DeepKit-M5StickS3-8MB.bin`) - every menu.
- **Lite** (`DeepKit-M5StickS3-8MB-lite.bin`) - built for a bare StickS3:
  RF, NRF24, LoRa, FM, GPS, RFID and Ethernet are removed from the main menu,
  pin settings, startup apps, file actions and serial CLI. Everything the
  stock hardware supports stays. Lite is the default because a bare StickS3
  has no external modules.

Both images share the same UI, cat, icons and flashing tools. Current sizes:
full **4,820,320 B**, lite **4,333,776 B**. `SHA256SUMS` contains the checksums.
The release page carries both images, the checksum file and the Windows flasher
pack.

## Build from source

### Windows: lite builder

Double-click **`build-lite.bat`**. It checks Python 3, offers to install
PlatformIO if it is missing, builds `m5stack-sticks3-lite`, copies the merged
image to `DeepKit-M5StickS3-8MB-lite.bin` and updates `SHA256SUMS`.

```bat
build-lite.bat                    :: build + package
build-lite.bat --check            :: build + verify
build-lite.bat --flash --port COM7
build-lite.bat --no-build         :: package an existing build
```

The same core works on Linux and macOS:

```bash
python3 tools/build_lite.py --check
```

### Manual PlatformIO build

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
python3 tools/gen_icons.py            # regenerate the 16x16 icon set + contact sheet
python3 tools/deepkit_preview.py      # boot, home, rail, grid, menus, dialog
python3 tools/gen_menu_shots.py       # every menu + deepkit_all_menus.png contact sheet
python3 tools/test_deepkit_assets.py  # icons, v5 Nyx glyph, layout constants
python3 tools/test_preview_pixels.py  # boot/home pixels, black eyes, caption, rail
python3 tools/test_epson_codes.py      # Epson table, inverse pairs, raw NECext match
python3 tools/test_lite_scope.py      # lite image has no external-module UI
```

These need Pillow (`pip install pillow`). The previews use the same layout,
palette and icon bitmaps as the firmware; they are host-side renders, not
device photos.

## Screenshots

- Boot (portrait 135x240): `screenshots/deepkit_boot.png`
- Home (landscape 240x135): `screenshots/deepkit_home.png`
- Boot cat icon: `screenshots/deepkit_boot_cat.png`
- Playwright review sheet: `screenshots/deepkit_boot_review.png`
- Category rail: `screenshots/deepkit_rail.png`
- All apps grid: `screenshots/deepkit_grid.png`
- Menus: `screenshots/deepkit_list.png`, `deepkit_carousel.png`, `deepkit_dialog.png`
- Deep sleep: `screenshots/deepkit_deep_sleep.png`
- Icon set: `screenshots/deepkit_icons.png`
- Full catalog: [`screenshots/deepkit_all_menus.png`](screenshots/deepkit_all_menus.png)

## License

AGPL-3.0. Based on Bruce (`BruceDevices/firmware`, formerly `pr3y/Bruce`).
See [`LICENSE`](LICENSE).

Use the wireless testing tools only on equipment you own or have permission to
test.
