# DeepKit

Unofficial firmware for the **M5StickS3** (ESP32-S3, 8 MB flash, 240x135),
built from the real Bruce firmware source (AGPL-3.0) with a line-art cat
home screen, a browser Web UI and an Epson projector remote.

DeepKit is the cat: **Nyx**, a simple line-art cat head drawn with pixels - a
black cat with a white outline, pointed ears, slightly angry slanted white
eyes, a tiny nose and grumpy mouth, and short whiskers. Nyx is a 35x30 pixel
glyph drawn at 3x (105x90) from `tools/gen_nyx.py`; the same glyph drives the
boot screen, the home screen, the deep-sleep screen and the host previews.
Nyx is static: no animation loop and no tail. The home screen shows
the clock and battery in the top corners, the **DeepKit / S3** wordmark under
the cat and key hints in the footer. The UI uses one 16x16 icon set and a dark
plum palette with a lilac menu accent and pink highlights, so every menu,
status icon, tool screen and button belongs to the same system.

## Download

Latest release: <https://github.com/flepo-hack/DeepKit/releases/latest>

- **Full** image: `DeepKit-M5StickS3-8MB.bin`
- **Lite** image: `DeepKit-M5StickS3-8MB-lite.bin`
- **Windows flasher pack**: `DeepKit-Flasher-v5.10.1.zip` (both images + installer + `flash.py` + checksums)
- **SD card bundle**: `DeepKit-SDFiles-v5.10.1.zip` (IR libraries, Evil Portal templates, sample JS scripts, BadUSB scripts, themes and a starter wordlist; unzip to the SD card root)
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

`flash.py` auto-detects the port, checks the image size and SHA256 (the release
`SHA256SUMS` for downloads, the local one for local files), installs `esptool`
if it is missing, writes the image and verifies it. There is also a no-install
browser flasher (`flash-web/index.html`, Chrome/Edge on desktop or ChromeOS):
it checks the image against `SHA256SUMS`, writes it, reads the flash back and
compares the SHA256 of the read-back. The esptool-js bundle is vendored in
`flash-web/vendor/`, so the page does not load code from a CDN. A WiFi route
through M5Launcher is available with `python3 tools/flash_wifi.py --mode lite`.

Full guide, phone/Termux steps, recovery and the 8 MB partition limit:
[`FLASHING.md`](FLASHING.md).

## What is inside

- **Boot** - the portrait splash (135x240) shows the Nyx cat head above
  `DEEPKIT`, which types itself in with a cursor, followed by `hacker cat
  firmware`, `booting nyx...` and a filling progress bar. Any key skips it. The
  whole splash is the generated glyph and primitives, so the boot layer stays
  small.
- **Home / Nyx** - Nyx lives in the landscape home screen (240x135).
  - The clock sits top-left and the battery percentage and bar top-right; both
    refresh twice a second while you stay on the home screen.
  - Nyx is a calm, static scene: the clock and battery are the only elements
    that redraw while you stay on the home screen.
  - **M5** short or long: slide the category rail in from the right.
  - **Side** short or long: leave Nyx and open the normal main menu.
  - In the rail: **M5** next, **Side** previous, **hold M5** selects, **hold
    Side** closes. **Nyx** closes the rail (the home screen already shows the
    cat); **All apps** opens the classic grid.
  - Modules open in the rotation saved in Flip Screen; the home screen itself
    is always drawn in landscape.
  - The configured idle timeout still enters real deep sleep; the idle timer
    is reset by every key press.
- **Category rail** - **Wireless** (WiFi, Bluetooth, RF, NRF24, LoRa, FM,
  Ethernet), **IR Remote** (TV-B-Gone, Epson, Custom IR, IR Read, Jammer),
  **Files** (LittleFS/SD, Scripts), **Hardware** (Extras, Games & Tools, Clock,
  Pin Tools, GPS, RFID), **Nyx**, **System** and **All apps**. Each row has its
  own icon and a clear selected state.
- **All apps grid** - six rounded cards in a 3x2 grid, each with the shared
  icon and a label. The selected card gets a lilac border, top accent and icon;
  the other icons are pink. Each tile opens a one-level submenu and returns to
  the grid on Back.
- **Menus** - every list row is a rounded card with a 14x14 icon badge, a
  selected accent bar and a chevron. Carousel menus put the focused label on a
  soft card. Dialog buttons are pills with a visible selected state. Status
  icons (SD, GPS, WiFi, Web UI, BLE, WireGuard) use the same icon set.
- **Web UI** - **System -> Web UI** or **WiFi -> Web UI**. AP:
  `DeepKitNet` / `deepkitnet`, open `http://172.0.0.1` or
  `http://deepkit.local`. Live screen mirror, terminal, file manager, upload,
  system info and reboot from a browser. The **Scripts** button on the storage
  bar opens the scripts folder on the stick: a phone can upload a script
  (`Upload script`), run it (play icon, or open it, edit and `Save & Run`) and
  remove several scripts at once (`Select` -> tick the scripts -> `Delete (n)`).
  Upload goes to the folder on screen and unsafe paths (`..`, `\`) are
  rejected. The Web UI HTML, CSS and JS are minified and stored
  gzip-compressed inside the firmware. The login is rate limited (5 bad
  tries pause logins for 30 s), the session cookie is `HttpOnly; SameSite=Strict`,
  there is no wildcard CORS header, and the credentials endpoint is POST only
  and no longer echoes the password. A banner in the Web UI warns while the
  default `admin` / `deepkit` login and the default AP password `deepkitnet`
  are active; change them in the Web UI Settings dialog.
- **Epson projector IR** - **IR -> Epson Projector** has the verified EB-695Wi
  table (34 NECext codes) on `83 55`, the confirmed `81 03` power toggle
  (`F0 0F`), and a safe discrete-off shutdown (`91 6E` on `83 55` only).
  HDMI 1 is `73 8C`; `70 8F` is Video / HDMI.
- **Games & Tools** - **Hardware -> Games & Tools** has six built-in apps that
  need no SD card: **Snake** (M5 up, Side down, hold M5 to pause), **Dino Run**
  (M5 jumps, best score kept for the session), **Dice** (two dice, total),
  **Stopwatch** (M5 run/stop, Side lap/reset, screen stays lit), **Flashlight**
  (white panel at 100% backlight, restores brightness on exit) and **Password Gen**
  (8/12/16/24 characters with upper, lower, digit and symbol, using the hardware
  RNG). All six are in the lite image too. The bigger Bruce sample
  scripts (arcade games, calculator, racer, pong, ...) stay in
  `sd_files/scripts/` and run from **Scripts**.
- **All Bruce modules** - WiFi, Bluetooth, RF, NRF24, LoRa, FM, IR, Ethernet,
  GPS, RFID, Files, Scripts, Clock, Extras, Games & Tools, Pin Tools and System.
  Every upstream Bruce menu for M5StickS3 is present; the full list per menu is
  in [`FEATURES.md`](FEATURES.md).
- **Power** - 30 s idle enters real deep sleep. Everything is shut down first:
  the LCD panel sleeps, the backlight pin is driven low, WiFi is stopped, the
  Bluetooth controller is disabled, the audio codec and speaker amplifier are
  off, the IMU is put into suspend, the SD card is unmounted, the Grove 5V
  boost is cut and the IR LED and module chip-select lines are idle. One press
  of **M5** or **Side** wakes the stick (EXT1 low-level wake on GPIO11/12).
  The Deep Sleep screen shows only the static Nyx cat head, no text, then the
  screen goes dark. The home screen runs at 80 MHz. After 3 s without a key
  the rest of the UI drops to the configured idle clock (80 MHz by default);
  any key restores 240 MHz. **System -> Power** adds one-press **Battery
  Saver** (15 s sleep, 80 MHz, 60% brightness, 30 s dimmer) and **Balanced**
  presets.

Full list: [`FEATURES.md`](FEATURES.md). Bugs and limits: [`BUGS.md`](BUGS.md).

## Full vs lite

`installer.bat`, `flasher-lite.bat`, `flasher-full.bat`, `flash.sh`, `flash.py`
and the browser flasher let you choose:

- **Full** (`DeepKit-M5StickS3-8MB.bin`) - every menu.
- **Lite** (`DeepKit-M5StickS3-8MB-lite.bin`) - built for a bare StickS3:
  RF, NRF24, LoRa, FM, GPS, RFID and Ethernet are removed from the main menu,
  pin settings, startup apps, file actions and serial CLI. Everything the
  stock hardware supports stays, including host scanning (`Scan Hosts`),
  ARP spoofing and poisoning, per-host station deauth, the `arp` serial
  command, Bluetooth, IR and Scripts. Lite is the default because a bare
  StickS3 has no external modules.

Both images share the same UI, cat, icons and flashing tools. Current sizes:
full **4,841,696 B**, lite **4,371,664 B**. `SHA256SUMS` contains the checksums.
The release page carries both images, the checksum file, the Windows flasher
pack and the SD card bundle.

## Build from source

### Windows: lite builder

Double-click **`build-lite.bat`**. It checks Python 3, offers to install
PlatformIO if it is missing, builds `m5stack-sticks3-lite`, copies the merged
image to `DeepKit-M5StickS3-8MB-lite.bin` and updates `SHA256SUMS`.

```bat
build-lite.bat                    :: build + package
build-lite.bat --check            :: build + verify
build-lite.bat --flash --port COM7
build-lite.bat --mode both        :: build lite and full
build-lite.bat --no-build         :: package an existing build
```

The same core works on Linux and macOS:

```bash
python3 tools/build_lite.py --mode both --check
```

`pick_source()` refuses to package a stale image after a failed build; it only
accepts an image written by the current build (or an existing one with
`--no-build`).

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

### Release pack

```bash
python3 tools/package_flasher.py --version 5.10.1  # -> dist/DeepKit-Flasher-v5.10.1.zip
python3 tools/package_flasher.py --check-only      # verify both images against SHA256SUMS
```

The zip holds both images, `installer.bat`, `flasher-lite.bat`,
`flasher-full.bat`, `flash.py`, `SHA256SUMS` and `FLASHING.md`. The script
refuses to package when an image does not match `SHA256SUMS`. The release job
also zips `sd_files/` into `DeepKit-SDFiles-v<version>.zip`; unzip it at the
root of the SD card to get `/BruceIR`, `/portals`, `/scripts`, `/wordlists`
and the rest of the sample files.

## Tests and previews

The GitHub Actions workflow `.github/workflows/ci.yml` runs every test below
and builds the lite firmware on each push and pull request.

```bash
python3 tools/test_deepkit_assets.py  # icons, static Nyx glyph, layout constants (stdlib only)
python3 tools/test_epson_codes.py     # Epson table, inverse pairs, raw NECext match
python3 tools/test_lite_scope.py      # lite image has no external-module UI
python3 tools/test_release_tools.py   # flash.py, build_lite.py, package_flasher.py, web flasher, docs
python3 -m pip install -r requirements-dev.txt
python3 tools/test_preview_pixels.py  # Nyx home/boot/rail/menu/deep-sleep pixels
```

Regenerators (Pillow needed for the PNG output):

```bash
python3 tools/gen_nyx.py              # static Nyx cat-head glyph (35x30)
python3 tools/gen_icons.py            # regenerate the 16x16 icon set + contact sheet
python3 tools/deepkit_preview.py      # boot, home, rail, grid, menus, dialog, deep sleep
python3 tools/gen_menu_shots.py       # every menu + deepkit_all_menus.png contact sheet
```

The previews use the same generated Nyx glyph, layout, palette and icon
bitmaps as the firmware; they are host-side renders, not device photos.

## Screenshots

- Boot (portrait 135x240): `screenshots/deepkit_boot.png`
- Home (landscape 240x135): `screenshots/deepkit_home.png`
- Nyx close-up: `screenshots/deepkit_nyx.png`
- Review sheet (boot, home, rail, all apps, deep sleep): `screenshots/deepkit_boot_review.png`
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
