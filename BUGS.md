# DeepKit bug and issue audit

Date: 2026-12-22
Target: `m5stack-sticks3` (ESP32-S3, 8 MB flash)

This is the current audit. It separates what this branch fixed from what is a
known limitation of the hardware or of the upstream Bruce base.

## Fixed in this branch

### 1. Nyx is a clean line-art cat head now
The home screen used a 16x16 menu glyph scaled to 64 px, where the black eyes
were invisible on the black face, and the page itself was static.
**Fix:** `tools/gen_nyx.py` generates one static 35x30 line-art cat head
(`src/core/deepkit_nyx_data.cpp`): a black cat with a white outline, pointed
ears, slightly angry slanted white eyes, a tiny nose and grumpy mouth, and
short whiskers. No animation frames, no tail, no hearts; it is drawn at 3x
(105x90) on the home and boot screens and at 2x on the deep-sleep screen. The
home HUD shows the clock and battery and refreshes them twice a second. The
small `DeepKit / S3` wordmark sits under the cat. M5 opens the category rail;
Side returns to the normal main menu. In the rail, M5 next, Side previous, hold
M5 selects and hold Side closes.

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
**Fix:** boot is procedural: the generated Nyx cat head sits above `DEEPKIT`,
which types itself in with a cursor, a progress bar fills and `booting nyx...`
appears. Any key skips it. The 24 KB bitmap and its generator/test are removed,
which saves flash and makes the boot splash match the home screen.

### 6. Idle power was higher than necessary
The old default idle clock was 120 MHz and the UI dropped to it after 5 s.
**Fix:** the default idle clock is 80 MHz and the drop happens after 3 s. The
home screen runs at 80 MHz and redraws only the HUD when the clock or battery
actually changes. The Deep Sleep screen shows only the centered Nyx cat head
and no text. Before deep sleep the firmware turns the screen off first, then
stops the speaker and mic, shuts the ES8311 codec and PA, suspends the BMI270
IMU, unmounts the SD card, cuts the Grove 5V boost, drives the IR LED low,
parks the module chip selects, detaches the backlight PWM and drives its pin
low, stops WiFi and disables the Bluetooth controller. Both buttons are armed
as EXT1 wake sources (RTC pull-ups), so one press of M5 or Side wakes the
stick. `System -> Power` adds **Battery Saver** (15 s sleep,
80 MHz, 60% brightness, 30 s dimmer) and **Balanced** presets. Deep sleep still
stops WiFi and the Bluetooth controller and puts the panel to sleep, so the
home screen cannot keep the stick awake indefinitely.

### 7. The `LOC` counter was removed
The counter only counted terminal lines. The terminal is gone, so the counter
is gone too. Deep sleep still preserves the clock and settings.

### 8. Flashing needed manual esptool commands
The old scripts assumed `/dev/ttyACM0` or a COM prompt and did not verify the
image.
**Fix:** `flash.py` auto-detects the port, downloads the image, checks its size
and SHA256 (release `SHA256SUMS` for downloads, local `SHA256SUMS` for local
files), installs esptool, writes at `0x0` and runs `verify-flash`. `flash.sh`
passes extra options through. A no-install Web Serial flasher is in
`flash-web/`: it checks the image against `SHA256SUMS`, writes it, reads the
flash back and compares the read-back SHA256, and it uses the vendored
esptool-js bundle instead of a CDN. `tools/flash_wifi.py` serves the image to
M5Launcher for a WiFi install.

### 9. Documentation described the old cat and boot logo
`README.md`, `FEATURES.md` and `BUGS.md` referred to the yarn ball, the
supplied boot image and the old 52-screen sheet.
**Fix:** documentation and screenshots were regenerated for the static
line-art Nyx cat head (boot, home, rail, deep sleep), the shared icon set, the
new menus, the power presets and the flashing routes. The Epson section and
count (34 codes, discrete-off shutdown on `83 55`) match the code again.

### 10. Web UI, flasher and tooling fixes
- **Web UI:** removed the wildcard CORS header, set the session cookie to
  `HttpOnly; SameSite=Strict`, switched session tokens to the ESP32 hardware
  RNG, added a login lockout (5 bad tries -> 30 s), made `/wifi` POST only and
  stopped it from echoing the password, and added a banner that warns while
  the default login or the default AP password is active.
- **Web flasher:** now really verifies (read-back + SHA256), checks the
  downloaded image against `SHA256SUMS`, vendors esptool-js 0.5.4 locally and
  removes the outdated "hack burst / pet" help text. The serial port is
  released after success or error so a retry works. Erasing the whole flash is
  now an optional checkbox (off by default, like `flash.py`).
- **Tools:** `flash.py` prefers the release checksum for downloads, fails with
  a clear message on a missing `--file` and no longer loops forever on closed
  stdin; `tools/build_lite.py` supports `--mode lite|full|both`, rejects
  `--flash` with `--mode both` and refuses to package a stale image after a
  failed build; the checksum helpers live in `flash.py` only;
  `tools/test_deepkit_assets.py` runs without Pillow; CI runs every test and
  builds the lite image.
- **Docs:** removed Bruce-branded leftovers from the Web UI login/title and
  PR template; fixed the Epson code count and shutdown text; documented the
  static Nyx glyph, the deep-sleep text and the security behaviour.

### 11. Web UI uploads, phone-to-stick scripts and script delete
- **Upload:** the server took the target folder and drive only from a global
  that the last list call had set, so an upload could land in the previous
  folder or the wrong drive, and `/upload` jumped back to the retry path
  instead of reporting a failure. `handleUpload()` now reads `fs` and `folder`
  from the request (the Web UI sends them before the file), checks every path
  (`..`, `\` and absolute names are rejected), writes to the selected drive
  and returns HTTP 500 `Upload failed` on error. `/rename`, `/file`, `/edit`
  and `/listfiles` reject unsafe paths too, `/rename` answers a missing
  argument with HTTP 400, and `listFiles()` returns an empty list for a
  missing folder.
- **Scripts from a phone:** the Web UI has a `Scripts` button on the storage
  bar and a `scripts-bar` toolbar: `Upload script` copies a script from the
  phone into the folder shown; play runs it (`js run_from_file`); the name
  opens the editor and `Save & Run` saves then runs; `Select` switches the
  list into pick mode (checkboxes for `.js`, `.bjs` and `.bin` only, `Select
  all` / `Clear`), and `Delete (n)` removes the ticked scripts after one
  confirmation. `GET /scripts` returns the folder used by the on-device
  Scripts menu (SD first, then LittleFS) and creates `/scripts` on LittleFS on
  first use. On the phone layout the action icons stay on one line and the
  page has no horizontal scroll.
- **On-device script delete:** `Scripts -> Delete...` lists the same script
  files, asks `Keep` / `Delete` and deletes the chosen file. `deleteFromSd()`
  now collects directory entries before removing them, because removing files
  while a directory iterator is open is unreliable on LittleFS and FAT, and it
  refuses to delete `/`.
- **BLE menu:** `Disconnect` called the HID disconnect only and left the BLE
  stack running. It now calls `stopBLEStack()`.
- **Checked in a browser:** the Web UI was run against a mock of the firmware
  API at a 390x844 phone viewport and a 1200x900 desktop viewport: home,
  Scripts view, upload twice with the same file input, run, edit + run, select
  two + delete, select all / clear / cancel, empty-folder hint and reload. No
  console errors and no horizontal overflow.

### 12. Missing programs compared with Bruce, and built-in Games & Tools
The menu tree was compared with upstream Bruce `main` for the M5StickS3. Every
Bruce menu and tool is present. What was missing were small programs that
make a bare stick useful without an SD card: Bruce keeps Dino, Snake,
Calculator, Pong, Space Shooter, Highway Racer and the arcade collection as
JavaScript files in `sd_files/interpreter/`, and has no built-in dice,
stopwatch, flashlight or password generator.
**Fix:** **Hardware -> Games & Tools** adds six native C++ apps in
`src/modules/others/mini_apps.cpp` (in both the full and the lite image):

- **Snake:** wrap-around snake on an 8 px grid. M5 moves one row up, Side one
  row down, hold M5 pauses, hold Side exits. Score on the top bar, step time
  ramps from 230 ms to 110 ms, game-over card with `M5 = retry`.
- **Dino Run:** one-button endless runner. M5 jumps, hold Side exits. Cacti
  are 16-25 px tall (a jump peaks at about 33 px), speed ramps from 2.2 to
  4.6 px per 22 ms frame, the session best is kept on the game-over card.
- **Dice:** two white rounded dice with black pips, an 8-frame tumble, then
  the faces and `TOTAL n`.
- **Stopwatch:** `MM:SS.cc` at text size 3 with `RUNNING` / `STOPPED`, M5
  run/stop, Side lap or reset, last lap line. The idle timer is refreshed
  while it runs so the screen stays lit.
- **Flashlight:** white panel at 100% backlight. The exit hint fades after
  4 s; leaving restores the saved brightness. It refreshes the idle timer
  and reapplies 100% if the panel was dimmed.
- **Password Gen:** 8/12/16/24 characters, at least one uppercase, lowercase,
  digit and symbol, shuffled with `esp_random()`, ambiguous characters left
  out, shown in size-2 lines of 8.

`GamesMenu` is wired into the Hardware group and the Hide/Show Apps list;
`dkIconForLabel()` and the host preview map **Games & Tools** and its apps to
the shared icon set. The menu catalog was regenerated (73 screens, including
`screenshots/menu_games_tools_p1.png` and `_p2.png`). The larger Bruce JS
programs stay in `sd_files/interpreter/` and run from **Scripts** when copied
to the stick. **Not hardware-tested:** no physical stick was available, so
button feel and frame timing still need a real device.

### 13. Red default theme replaced with lilac/pink, and theme leaks fixed
The default UI was red (`0xE1C6`) with mint/cyan home accents. Several tools
bypassed the theme: the deauth tools cleared their counters and the
"Attack stopped" box with pure black (`TFT_BLACK`) instead of the theme
background, confirm dialogs and status stripes always used `TFT_RED`, the
grid drew unselected icons in cyan, SD progress arcs and the `> Back` entry
used `ALCOLOR` (`TFT_RED`), the Web UI used a different pink (`#ff3ec8`) and
the Web UI "press Esc to stop" hint was red.
**Fix:** the default theme is now **lilac on dark plum**: primary `0xE4BF`
(lilac-pink), secondary `0xFF3F` (pale lilac), background `0x1063`. Old
defaults (`0xE1C6`/`0xFFFF`, `0xB81F`/`0xFFFF`/`0x0802` and
`0x269D`/`0x3DFF`/`0x0884`) migrate to it on first boot; custom colours are
untouched. The "Default" colour preset and the "Default" theme entry now
restore the same three values.

- **Home, boot and rail:** dark plum panels, lilac accent (`0xE4BF`), dim
  lilac boot status, pink brand dot and SIDE keycap. Low battery (15% or
  less) keeps a red bar as a warning.
- **Games & Tools:** the shared palette constants match the new theme (lilac
  snake/dino/timer, pink highlights).
- **Menus and dialogs:** the grid idle icons are pink (`0xFCFC`); the Power
  Off, Factory Reset, script Delete and system I2C confirm dialogs use
  `bruceConfig.priColor`.
- **Status stripes:** `displayRedStripe()` with no colours now draws the
  theme primary with contrasting text, so `Scanning..`, `Listening...`,
  `Capturing...` and error stripes are lilac instead of red. `ALCOLOR`
  (SD progress arcs, `> Back`) follows `DEFAULT_PRICOLOR`; progress text on
  the theme stripe uses the complementary colour.
- **Web UI:** CSS accent `#e695ff` on `#17111f` (the default-creds warning
  keeps its pink/red warning colours).
- **Deauth tools:** Station Deauth, Deauth All, Deauth List and the target
  scan clear their overlays with `bruceConfig.bgColor`, so the fps/Total,
  `STORM`, `MULTI-BAND`, scan and "Attack stopped" text sit on the plum
  background instead of a black box. The handshake tracker keeps green/red
  only as OK/missing markers.

All host screenshots and the 73-screen menu catalog were regenerated in the
new palette. **Checked:** the pixel test confirms no pure red remains on the
home, boot, rail, grid, list, carousel or dialog renders, all five test
scripts pass, and both images build. **Not hardware-tested:** the real panel
colours and button flow still need a physical stick.

### 14. Lite image dropped host scanning, ARP poisoning and the `arp` command
The lite image targets a bare StickS3, and host scanning needs no add-on: it
runs over the built-in WiFi. It was gated with `DEEPKIT_NO_MODULES` next to
the RF/NRF24/Ethernet menus, so the lite image lost `Scan Hosts` and with it
ARP spoofing, ARP poisoning, per-host station deauth entries and the `arp`
serial CLI command. The ARP scan also said "Ethernet not ready" when no
interface had an IP.
**Fix:** `Scan Hosts` in `WifiMenu.cpp` and the `arp` command in
`wifi_commands.cpp` are no longer gated, so both images carry the full WiFi
tool set (TCP, Telnet, SSH, host scan, ARP, deauth, portal, beacon spam,
channel analyzer, handshake capture, pass recovery), BLE, IR and Scripts.
The ARP scan error now reads "No network IP". `tools/test_lite_scope.py`
checks a `REQUIRED_IN_BOTH` list of 37 labels (WiFi tools, BLE, IR, Scripts,
BadUSB) in both images, so a lite build cannot drop them again.

The SD card sample tree now matches the paths the firmware opens by itself:
`sd_files/BruceIR` (was `infrared`) and `sd_files/scripts` (was
`interpreter`), plus a starter `sd_files/wordlists/common.txt`. The release
ships the tree as `DeepKit-SDFiles-v5.10.1.zip`.

**Checked:** both images build, all five test scripts pass, and the label
scan finds every required feature string in both images. **Not
hardware-tested:** WiFi host scanning, ARP poisoning and the IR/BLE flows
still need a real stick and network.

## Known limitations

- **No hardware test.** There is no physical M5StickS3 in the build
  environment. Both images build and `esptool image-info` passes; flashing,
  button wake, battery current, panel timing, the real Web UI access point,
  phone uploads, Bluetooth pairing and the new Games & Tools apps (Snake,
  Dino Run, Dice, Stopwatch, Flashlight, Password Gen) still need a real
  device. The Web UI flow itself was checked in a browser against a mock API,
  and the menu catalog was rendered on the host.
- **Files move over WiFi, not BLE.** Uploads from a phone work in the browser
  over the stick's access point; there is no BLE file transfer, and the ROM
  bootloader has no Bluetooth transport for flashing.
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
  image hides those menus; the code remains reachable from serial/JS. Host
  scanning, ARP poisoning and station deauth use the built-in WiFi and stay
  in both images; Wardriving needs a GPS module and is in the full image
  only.
- **Third-party warnings.** A clean build prints warnings from Bruce and its
  libraries (`-Wodr`, `HAS_3_BUTTONS`, `CONFIG_SPIRAM` redefined, unused
  variables). They do not stop the build.
- **WebUI default credentials.** `admin` / `deepkit` is still a default. The
  Web UI shows a warning banner while it is active and logins are rate
  limited, but change it in the Web UI Settings dialog before exposing the
  stick on a shared network. The AP password `deepkitnet` is also a default.
- **Epson `81 03` address.** Only the `F0 0F` power toggle is confirmed for
  `81 03`; it has no verified off code, so shutdown only uses `91 6E` on
  `83 55`.
- **`startWebUi` blocks the UI.** It runs until Esc; "Run in background" keeps
  the server alive. This is upstream behaviour.
- **Host-side screenshots.** `tools/deepkit_preview.py` and
  `tools/gen_menu_shots.py` draw the same layout, palette and icon bitmaps as
  the firmware, but they are renders, not device photos.
