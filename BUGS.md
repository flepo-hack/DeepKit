# DeepKit bug and issue audit

Date: 2026-12-09
Target: `m5stack-sticks3` (ESP32-S3, 8 MB flash)

This is the current audit. It separates what this branch fixed from what is a
known limitation of the hardware or of the upstream Bruce base.

## Fixed in this branch

### 1. The typing scene was removed completely
The previous home screen was a black cat typing at a laptop, with a scrolling
terminal, a rainy window, a desk and a paw that tapped once per character.
**Fix:** the whole scene is gone: the animation frames, terminal, laptop, window,
desk, paw animation and the `LOC` counter. The home screen uses the v5
boot Nyx glyph (`DK_ICON_CAT`) as a black cat with white eyes, red pupils and a white
outline. No new sprite was drawn. The small `DeepKit / S3` wordmark sits
underneath. M5 opens
the category rail; Side returns to the normal main menu. In the rail, M5 next,
Side previous, hold M5 selects and hold Side closes.

### 2. No shared icon language
The old menus used a 10x10 label-guessed glyph for lists and each module drew
its own icon in the grid, so stroke weight and visual language changed from
screen to screen.
**Fix:** `tools/gen_icons.py` generates a 16x16, 1-bit, one-stroke icon set
(`src/core/deepkit_icons_data.h`) with 56 icons. `dkIconForLabel()` maps menu
labels to icons, and `dkDrawIcon()` draws them at any size with run-length
writes. List rows, grid cards, the category rail, status-bar icons and the cat
tile all use the same set.

### 3. Menus looked flat and the list overlapped the status bar
List rows were text plus a tiny badge, and the option box could start under the
status bar on a 135 px screen.
**Fix:** each row is now a rounded card with a 14x14 icon badge, a selected
accent bar, a top gloss line and a chevron. The box is kept below the status
bar and centred in the remaining space. Carousel menus put the focused label on
a soft card with a cyan accent. Dialog buttons are pills with a clear selected
state.

### 4. The grid was a plain tile grid
Grid cells had no card, no border and no selected accent.
**Fix:** each cell is a rounded card with a border, a cyan top accent and a
white icon when selected; unselected icons are cyan. The shared icon set
replaces the per-module drawings.

### 5. The boot screen used a 24 KB bitmap
The old boot logo was a portrait bitmap and needed a 3 s still frame.
**Fix:** boot is procedural: the v5 boot Nyx sits above `DEEPKIT`, which
types itself in with a cursor, a progress bar fills and `booting nyx...`
appears. Any key skips it. The 24 KB bitmap and its generator/test are
removed, which saves flash and makes the boot animation match the home screen.

### 6. Idle power was higher than necessary
The old default idle clock was 120 MHz and the UI dropped to it after 5 s.
**Fix:** the default idle clock is 80 MHz and the drop happens after 3 s. The
home screen is static and runs at 80 MHz. `System -> Power` adds **Battery
Saver** (15 s sleep, 80 MHz, 60% brightness, 30 s dimmer) and **Balanced**
presets. Deep sleep still stops WiFi and the Bluetooth controller and puts the
panel to sleep, so the home screen cannot keep the stick awake indefinitely.

### 7. The `LOC` counter was removed
The counter only counted terminal lines. The terminal is gone, so the counter
is gone too. Deep sleep still preserves the clock and settings.

### 8. Flashing needed manual esptool commands
The old scripts assumed `/dev/ttyACM0` or a COM prompt and did not verify the
image.
**Fix:** `flash.py` auto-detects the port, downloads the image, checks its size
and `SHA256SUMS`, installs esptool, writes at `0x0` and runs `verify-flash`.
`installer.bat` and `flash.sh` are thin wrappers. A no-install Web Serial
flasher is in `flash-web/`. `tools/flash_wifi.py` serves the image to
M5Launcher for a WiFi install.

### 9. Documentation described the old cat and boot logo
`README.md`, `FEATURES.md` and `BUGS.md` referred to the yarn ball, the
supplied boot image and the old 52-screen sheet.
**Fix:** documentation and screenshots were regenerated for the static boot
cat, the shared icon set, the new menus, the power presets and the flashing
routes.

## Known limitations

- **No hardware test.** There is no physical M5StickS3 in the build
  environment. Both images build and `esptool image-info` passes; flashing,
  button wake, battery current and panel timing still need a real device.
- **No true firmware OTA over WiFi/BLE.** The application is about 4.8 MB and
  the StickS3 has 8 MB of flash. Two OTA application slots plus the filesystem
  do not fit, so the firmware has no OTA partition. The supported wireless
  route is M5Launcher (`tools/flash_wifi.py`). The ESP32-S3 ROM bootloader has
  no Bluetooth transport, so BLE cannot flash the image.
- **Android browsers do not expose Web Serial.** The browser flasher works on
  Chrome/Edge desktop and ChromeOS. On Android use USB-OTG with Termux and
  `flash.py`, or a computer.
- **Epson IR is model-dependent.** The verified table is on `83 55`; the
  `81 03` address has only its confirmed `F0 0F` power toggle. `LAN / Screen
  Mirror` only works on models that have that source. Use IR Read if a button
  does not respond.
- **External modules.** RF/Sub-GHz, NRF24, LoRa, FM, GPS, RFID/NFC, Ethernet
  and some Pin Tools need hardware that is not on the bare StickS3. The lite
  image hides those menus; the code remains reachable from serial/JS.
- **Third-party warnings.** A clean build prints warnings from Bruce and its
  libraries (`-Wodr`, `HAS_3_BUTTONS`, `CONFIG_SPIRAM` redefined, unused
  variables). They do not stop the build.
- **WebUI default credentials.** `admin` / `deepkit` is still a default.
  Change it before exposing the stick on a shared network.
- **`startWebUi` blocks the UI.** It runs until Esc; "Run in background" keeps
  the server alive. This is upstream behaviour.
- **Host-side screenshots.** `tools/deepkit_preview.py` and
  `tools/gen_menu_shots.py` draw the same layout, palette and icon bitmaps as
  the firmware, but they are renders, not device photos.
